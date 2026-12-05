"""The answer to a spoken question (docs/voice/VOICE.md 5.3).

Order:
1. A pure language request ("English please": the turn's reason was `explicit` and the text has at most 6 words)
   gets the fixed confirm line of 6.4 (`source: "fixed"`); Apertus is not called.
2. Otherwise the porter answers: POST {HEMY_API_URL}/api/assistant/ask with {"text", "lang", "room": null,
   "context"}. Apertus writes the answer there, grounded in the hotel facts (info.yaml), with the porter's language
   check and its code fallback (`source: "porter"`). No room, cid or session id is ever sent.
3. HEMY_VOICE_REPLY=auto: when the main server cannot be reached at all (connection refused), Apertus answers
   directly on its OpenAI-compatible endpoint (thinking off, short and warm, no hotel facts: for those it points to
   the reception) (`source: "apertus"`). HEMY_VOICE_REPLY=apertus uses only this path (standalone voice demos
   without the main server). The default, `porter`, follows VOICE.md exactly and skips it.
4. Anything else (timeout, error, empty answer): the fixed line "Please ask at the reception" (`source: "fallback"`).
Every German reply gets Swiss spelling (ß -> ss).
"""
from __future__ import annotations

import logging
import time

import httpx

from .decide import short_request, swiss_spelling
from .settings import VoiceSettings
from .strings import line

log = logging.getLogger("hemy.voice")
THINK_OFF = {"enable_thinking": False}
LANG_NAMES_EN = {"en": "English", "de": "German (Swiss Standard German: write ss, never ß)",
                 "fr": "French (always vous)",
                 # real e2e review, 5 Dec: 'al reception', 'la sua' next to 'La Sua' in Apertus's Italian replies
                 "it": "Italian (always the courtesy form, capitalised: Lei, Sua, La, Le; 'la reception' is feminine: "
                       "'alla reception', 'dalla reception'; 'all'hotel')"}
DIRECT_SYSTEM = (
    "You are Hemy, the friendly reception robot of Hotel Apertus Basel. A guest speaks to you in the lobby; their "
    "words come from speech-to-text and may contain errors. Answer in {lang}, in one or two short, warm sentences, "
    "politely (Sie / vous / Lei). You cannot see any booking and you do not know hotel details such as opening "
    "hours, prices, room numbers or the Wi-Fi password: never guess them; say kindly that the reception will help "
    "with that. No lists, no emojis.")


def _clean(text: str, lang: str) -> str:
    t = " ".join((text or "").split()).strip()
    return swiss_spelling(t) if lang == "de" else t


class Replier:
    def __init__(self, settings: VoiceSettings, porter_timeout: float = 13.0, direct_timeout: float = 8.0,
                 transport=None):
        self.s = settings
        self.porter_timeout, self.direct_timeout = porter_timeout, direct_timeout
        self.transport = transport          # tests: an httpx.MockTransport

    async def reply(self, text: str, lang: str, context: str = "lobby", last_reason: str | None = None) -> dict:
        t0 = time.perf_counter()
        text = (text or "").strip()[:500]

        def done(reply: str, source: str) -> dict:
            return {"reply": _clean(reply, lang), "lang": lang, "source": source,
                    "ms": int((time.perf_counter() - t0) * 1000)}

        if short_request(text) and last_reason in (None, "explicit"):
            return done(line("confirm", lang), "fixed")
        if not text:
            return done(line("fallback", lang), "fallback")
        if self.s.reply_mode != "apertus":
            try:
                ans = await self._porter(text, lang, context)
                if ans:
                    return done(ans, "porter")
            except httpx.ConnectError:
                if self.s.reply_mode == "auto" and self.s.mode == "live":
                    ans = await self._direct(text, lang)
                    if ans:
                        return done(ans, "apertus")
            except Exception as e:  # noqa: BLE001
                log.info("voice reply: porter gave no answer (%s)", type(e).__name__)
            return done(line("fallback", lang), "fallback")
        ans = await self._direct(text, lang) if self.s.mode == "live" else None
        return done(ans, "apertus") if ans else done(line("fallback", lang), "fallback")

    async def _porter(self, text: str, lang: str, context: str) -> str | None:
        body = {"text": text, "lang": lang, "room": None, "context": context if context in ("lobby", "checkin")
                else "lobby"}
        async with httpx.AsyncClient(timeout=self.porter_timeout, transport=self.transport) as c:
            r = await c.post(self.s.api_url + "/api/assistant/ask", json=body)
        if r.status_code != 200:
            log.info("voice reply: porter answered %d", r.status_code)
            return None
        ans = r.json().get("answer")
        return ans.strip() if isinstance(ans, str) and ans.strip() else None

    async def _direct(self, text: str, lang: str) -> str | None:
        body = {"model": self.s.llm_name, "max_tokens": 120, "temperature": 0.3, "chat_template_kwargs": THINK_OFF,
                "messages": [{"role": "system", "content": DIRECT_SYSTEM.format(lang=LANG_NAMES_EN[lang])},
                             {"role": "user", "content": text}]}
        try:
            async with httpx.AsyncClient(timeout=self.direct_timeout, transport=self.transport) as c:
                r = await c.post(self.s.llm_base_url + "/chat/completions", json=body,
                                 headers={"Authorization": f"Bearer {self.s.llm_api_key}"})
                r.raise_for_status()
                msg = r.json()["choices"][0]["message"].get("content") or ""
        except Exception as e:  # noqa: BLE001
            log.info("voice reply: Apertus gave no answer (%s)", type(e).__name__)
            return None
        msg = msg.strip().strip('"').strip()
        return msg or None
