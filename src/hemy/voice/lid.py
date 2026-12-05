"""Language of a turn: acoustic language ID, text checks, the Apertus request judge, and the sticky session state
(docs/voice/VOICE.md 2 stages 3-9, 4.3, 4.6).

`Listener.listen` runs one turn: decode -> VAD (G1) -> Whisper encoder + language step -> provisional rule on the
acoustic fields (stage 5, picks the decoding language, 4.5) -> transcript from the same encoder output -> text
checks (G2, G3, spoken requests, Swiss words, optional GlotLID) -> Apertus judge only for a language name without
a request form -> rule v1 on the real session state (stage 9). The rule itself lives in decide.py.

Privacy (VOICE.md 7): the audio and the transcript live only in this call's local variables; the session state
keeps the language and its source, never text or probabilities; the log line has no session id and no text.
"""
from __future__ import annotations

import asyncio
import logging
import math
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path

import httpx
from anyio import to_thread

from . import strings
from .asr import EngineError, EngineHost
from .audio import decode
from .decide import (MIN_SPEECH_ANY, SUPPORTED, SessionState, Turn, content_free, decide, explicit_request, garbage,
                     mentioned_languages, swiss_flag, words)
from .settings import VoiceSettings
from .vad import VAD

log = logging.getLogger("hemy.voice")
THINK_OFF = {"enable_thinking": False}


# ---------------------------------------------------------------------------------------------- session states (4.3)
class SessionStore:
    """RAM only: one SessionState per random session id, 10 minutes idle TTL, at most 32 (the oldest is dropped)."""

    def __init__(self, ttl_s: float = 600.0, max_sessions: int = 32, clock=time.monotonic):
        self.ttl_s, self.max_sessions, self.clock = ttl_s, max_sessions, clock
        self._d: OrderedDict[str, SessionState] = OrderedDict()
        self._lock = threading.Lock()

    def get(self, sid: str) -> SessionState:
        now = self.clock()
        with self._lock:
            self._expire(now)
            st = self._d.get(sid)
            if st is None:
                st = SessionState()
                self._d[sid] = st
                while len(self._d) > self.max_sessions:
                    self._d.popitem(last=False)
            self._d.move_to_end(sid)
            st.seen = now
            return st

    def peek(self, sid: str) -> SessionState | None:
        with self._lock:
            self._expire(self.clock())
            return self._d.get(sid)

    def end(self, sid: str) -> bool:
        with self._lock:
            return self._d.pop(sid, None) is not None

    def _expire(self, now: float) -> None:
        for k in [k for k, v in self._d.items() if now - v.seen > self.ttl_s]:
            del self._d[k]

    def __len__(self) -> int:
        with self._lock:
            return len(self._d)


# ---------------------------------------------------------------------------------------------- Apertus judge (4.6)
JUDGE_SYSTEM = ("You decide whether a hotel guest asks to change the language of the conversation. "
                "Answer with one letter.")
JUDGE_USER = ("The guest said (speech-to-text, may contain errors): «{text}»\n"
              "The conversation is in: {current}.\n"
              "Does the guest ask Hemy to speak another language?\n"
              "A) yes, English  B) yes, Deutsch  C) yes, Français  D) yes, Italiano  E) no")
JUDGE_LETTERS = {"A": "en", "B": "de", "C": "fr", "D": "it", "E": None}
JUDGE_MIN_P = 0.8


class ApertusJudge:
    """One label call (CONTRACT 4): max_tokens 4, temperature 0, logprobs with top 8, thinking off, 4 s timeout.
    A-D count only at p >= 0.8; anything else, a timeout or an error means 'no request'."""

    def __init__(self, base_url: str, model: str, api_key: str = "none", live: bool = True, timeout: float = 4.0,
                 transport=None):
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.model, self.api_key, self.live, self.timeout = model, api_key, live, timeout
        self.transport = transport          # tests: an httpx.MockTransport
        self.calls = 0

    def body(self, text: str, current: str | None) -> dict:
        cur = strings.lang_name(current) if current else "not chosen yet"
        return {"model": self.model, "max_tokens": 4, "temperature": 0, "logprobs": True, "top_logprobs": 8,
                "chat_template_kwargs": THINK_OFF,
                "messages": [{"role": "system", "content": JUDGE_SYSTEM},
                             {"role": "user", "content": JUDGE_USER.format(text=text[:300], current=cur)}]}

    @staticmethod
    def parse(resp: dict) -> tuple[str | None, float]:
        """-> (letter, probability) from the first answer token's top_logprobs."""
        try:
            content = resp["choices"][0]["logprobs"]["content"]
        except (KeyError, IndexError, TypeError):
            return None, 0.0
        for tok in content[:2]:
            mass: dict[str, float] = {}
            for alt in tok.get("top_logprobs") or [{"token": tok.get("token"), "logprob": tok.get("logprob")}]:
                t = (alt.get("token") or "").strip().upper()
                if t[:1] in JUDGE_LETTERS and (len(t) == 1 or not t[1:2].isalpha()):
                    try:
                        mass[t[:1]] = mass.get(t[:1], 0.0) + math.exp(float(alt.get("logprob")))
                    except (TypeError, ValueError):
                        continue
            if mass:
                letter = max(mass, key=mass.get)
                return letter, mass[letter]
            if (tok.get("token") or "").strip():
                break
        return None, 0.0

    async def judge(self, text: str, current: str | None) -> str | None:
        if not self.live:
            return None
        self.calls += 1
        try:
            async with httpx.AsyncClient(timeout=self.timeout, transport=self.transport) as c:
                r = await c.post(self.url, json=self.body(text, current),
                                 headers={"Authorization": f"Bearer {self.api_key}"})
                r.raise_for_status()
                letter, p = self.parse(r.json())
        except Exception as e:  # noqa: BLE001  (timeouts, refused, bad JSON: no request)
            log.info("voice judge: no answer (%s)", type(e).__name__)
            return None
        lang = JUDGE_LETTERS.get(letter) if letter else None
        return lang if lang and p >= JUDGE_MIN_P else None


# ---------------------------------------------------------------------------------------------- text LID (P1)
GLOT_FAMILY = {"deu_Latn": "de", "gsw_Latn": "de", "bar_Latn": "de", "ltz_Latn": "de", "fra_Latn": "fr",
               "ita_Latn": "it", "eng_Latn": "en"}


class TextLID:
    """GlotLID v4 through fasttext-turbo (Apache-2.0 + notices / MIT). Off unless HEMY_VOICE_TEXTLID=1."""

    def __init__(self, path: Path, enabled: bool):
        self.path, self.enabled = Path(path), enabled
        self._m = None
        self._lock = threading.Lock()

    @property
    def active(self) -> bool:
        return self.enabled and self.path.exists()

    def top(self, text: str) -> tuple[str, float]:
        if self._m is None:
            with self._lock:
                if self._m is None:
                    import fasttext  # fasttext-turbo
                    self._m = fasttext.load_model(str(self.path))
        labels, probs = self._m.predict(" ".join(text.split()), k=1)
        return labels[0].replace("__label__", ""), float(probs[0])


# ---------------------------------------------------------------------------------------------- one turn
@dataclass
class _Acoustic:
    probs: list
    provisional: object
    tr: object
    lid_ms: int
    asr_ms: int


class Listener:
    def __init__(self, settings: VoiceSettings, host: EngineHost, vad: VAD, sessions: SessionStore,
                 judge: ApertusJudge, textlid: TextLID):
        self.s, self.host, self.vad, self.sessions, self.judge, self.textlid = (
            settings, host, vad, sessions, judge, textlid)
        self._turn_lock = asyncio.Lock()
        self.busy = False
        self.vetoes = 0

    def _whisper(self, speech, speech_s: float, st: SessionState, ui_lang: str, ui_source: str,
                 decode_heard: bool = False) -> _Acoustic:
        """Stages 4-6 in a worker thread, holding the one Whisper instance."""
        self.host.ensure_loaded()
        eng = self.host.engine
        t0 = time.perf_counter()
        enc = eng.encode(speech)
        probs = eng.detect(enc)
        t1 = time.perf_counter()
        top, p = probs[0]
        prov = decide(Turn(speech_s, top, p, dict(probs)), st, ui_lang, ui_source)   # st is a copy
        lang = heard_decode_lang(top, p, speech_s) if decode_heard else None
        tr = eng.transcribe(enc, lang or prov.decode_lang)
        t2 = time.perf_counter()
        return _Acoustic(probs, prov, tr, int((t1 - t0) * 1000), int((t2 - t1) * 1000))

    async def listen(self, data: bytes, sid: str, ui_lang: str, ui_source: str = "default",
                     decode_mode: str = "rule") -> dict:
        """decode_mode: 'rule' (default, the identity check and everything before 5 Dec: the transcript is decoded in the
        language the rule chose) or 'heard' (Ask Hemy, 5 Dec: decoded in the language Whisper heard when it is sure,
        see heard_decode_lang; the decision, reply_lang and the session language are the same as with 'rule')."""
        t0 = time.perf_counter()
        ms = {"wav": 0, "vad": 0, "lid": 0, "asr": 0, "checks": 0, "judge": 0, "total": 0}
        audio = await to_thread.run_sync(lambda: decode(data, allow_ffmpeg=self.s.ffmpeg, max_s=self.s.max_audio_s))
        t1 = time.perf_counter()
        ms["wav"] = int((t1 - t0) * 1000)
        sp = await to_thread.run_sync(self.vad.speech, audio)
        del audio
        t2 = time.perf_counter()
        ms["vad"] = int((t2 - t1) * 1000)
        st = self.sessions.get(sid)
        st.turns += 1

        if sp.speech_s < MIN_SPEECH_ANY:                                   # G1: Whisper is not called
            d = decide(Turn(sp.speech_s), st, ui_lang, ui_source)
            st.last_reason = d.reason
            ms["total"] = int((time.perf_counter() - t0) * 1000)
            out = self._response(None, [], d, "", None, ms, sp, st)
            if decode_mode == "heard":
                out["transcript_lang"] = None
            return out

        if self.host.state == "loading":
            raise EngineError("voice_loading", "The voice model is still loading.")
        try:
            await asyncio.wait_for(self._turn_lock.acquire(), timeout=self.s.busy_wait_s)
        except (asyncio.TimeoutError, TimeoutError):
            raise BusyError() from None
        self.busy = True
        try:
            ac = await to_thread.run_sync(self._whisper, sp.audio, sp.speech_s, st.copy(), ui_lang, ui_source,
                                          decode_mode == "heard")
        finally:
            self.busy = False
            self._turn_lock.release()
        ms["lid"], ms["asr"] = ac.lid_ms, ac.asr_ms
        if not self.host.first_turn_logged:
            self.host.first_turn_logged = True
            log.info("voice: first turn on engine %s: lid %d ms, asr %d ms (load %s ms)", self.host.name,
                     ac.lid_ms, ac.asr_ms, self.host.load_ms)

        # stage 7: text checks
        t3 = time.perf_counter()
        tr = ac.tr
        text = tr.text
        g2 = garbage(text, tr.avg_logprob, tr.no_speech_prob, tr.compression_ratio)
        if g2:
            text = ""
        req = explicit_request(text) if text else None
        cf = content_free(text) if text else False
        dialect = "gsw" if text and swiss_flag(text, tr.lang) else None
        veto = False
        if text and self.textlid.active:
            try:
                label, tp = await to_thread.run_sync(self.textlid.top, text)
            except Exception as e:  # noqa: BLE001
                log.warning("voice: text language ID failed: %s", type(e).__name__)
                label, tp = "", 0.0
            fam = GLOT_FAMILY.get(label)
            if label == "gsw_Latn" and tp >= 0.9 and tr.lang == "de":
                dialect = "gsw"
            if (req is None and ac.provisional.decision == "switch" and fam in SUPPORTED
                    and fam != ac.provisional.reply_lang and tp >= 0.9 and len(words(text)) >= 4):
                veto = True
                self.vetoes += 1
        t4 = time.perf_counter()
        ms["checks"] = int((t4 - t3) * 1000)

        # stage 8: Apertus judges a language name without a request form
        if text and req is None and (mentioned_languages(text) - {st.lang}):
            req = await self.judge.judge(text, st.lang)
            ms["judge"] = int((time.perf_counter() - t4) * 1000)

        # stage 9: the rule on the real session state
        top, p = ac.probs[0]
        d = decide(Turn(sp.speech_s, top, p, dict(ac.probs), garbage=g2, content_free=cf or veto, request=req),
                   st, ui_lang, ui_source)
        st.last_reason = d.reason
        ms["total"] = int((time.perf_counter() - t0) * 1000)
        out = self._response(ac.probs, ac.probs[1:4], d, text, dialect, ms, sp, st)
        if decode_mode == "heard":
            out["transcript_lang"] = ac.tr.lang
        return out

    def _response(self, probs, alts, d, text, dialect, ms, sp, st) -> dict:
        top, p = (probs[0] if probs else (None, None))
        out = {
            "lang": top, "lang_name": strings.lang_name(top),
            "confidence": round(float(p), 3) if p is not None else None,
            "dialect": dialect,
            "alternatives": [{"lang": l, "p": round(float(q), 4)} for l, q in alts],
            "decision": d.decision, "reply_lang": d.reply_lang, "transcript": text, "ms": ms,
            "speech_ms": int(round(sp.speech_s * 1000)), "reason": d.reason, "buttons": list(d.buttons),
            "offer": d.offer, "heard": strings.heard(d.heard) if d.heard else None, "locked": st.locked,
            "turn": st.turns, "engine": self.host.name,
        }
        # One line per turn, numbers only: no session id, no transcript (VOICE.md 7, P5).
        log.info("voice turn: decision=%s reason=%s lang=%s p=%s speech_ms=%d ms=%s engine=%s snr_db=%s",
                 d.decision, d.reason, top, "%.2f" % p if p is not None else "-", out["speech_ms"],
                 ",".join(f"{k}:{v}" for k, v in ms.items()), self.host.name, sp.snr_db)
        return out


class BusyError(Exception):
    """429 busy: another turn held Whisper for more than busy_wait_s."""


# 5 Dec 2026 (R1: Hemy answers a question in the language it was asked in). With the screen's language locked by a
# tap, the transcript used to be decoded in that language, and Whisper then translates or garbles. Measured 5 Dec with
# Piper lines and the real Whisper on this laptop, 24 turns spoken in another language than the locked screen (12
# questions of 3.4-4.1 s, 12 two-word ones of 1.3-1.4 s): 5 of 24 came back in the wrong language or mixed (Italian
# as English, as broken German "Ich habe einen Ascensoren bis zum 4.000", "La password du wifi", "Il mot de passe
# wifi"); with decode=heard 0 of 24 (every transcript in the spoken language, the decision unchanged).
# For Ask Hemy (decode=heard) the transcript is decoded in the heard language when Whisper is sure: one of the four
# with p >= 0.80, any other language with p >= 0.90 and at least 2 s of speech (Russian, Ukrainian testers). Below
# that the rule's language is kept: the public test had English one-word answers labelled Icelandic at p 0.85.
HEARD_P_OWN = 0.80
HEARD_P_OTHER = 0.90
HEARD_MIN_S_OTHER = 2.0


# 5 Dec 13:22 (the captain: "it translates everything i say in russian to english ... and then answers in english"):
# his Russian questions are 1.3 to 2.0 s of speech (today's log: 13 turns heard as Russian at p 0.97 to 1.00 with
# 0.9 to 2.0 s), so the 2 s gate sent every one of them to the screen's language, and Whisper, told to write English,
# translates. Russian and Ukrainian are the two languages beyond the four that Hemy answers and speaks in: for them
# the gate is the label's certainty, not the length. The other labels keep 2 s (today's wrong labels on short English
# were Icelandic at p 0.85 and 0.94, Turkish at 0.83; the Russian ones on noise were at p 0.14 to 0.59).
HEARD_SLAVIC = ("ru", "uk")
HEARD_P_SLAVIC = 0.95
HEARD_MIN_S_SLAVIC = 1.0
HEARD_P_SLAVIC_SHORT = 0.98
HEARD_MIN_S_SLAVIC_SHORT = 0.6


def heard_decode_lang(top: str | None, p: float | None, speech_s: float) -> str | None:
    if not top or p is None:
        return None
    if top in SUPPORTED:
        return top if p >= HEARD_P_OWN else None
    if top in HEARD_SLAVIC and ((p >= HEARD_P_SLAVIC and speech_s >= HEARD_MIN_S_SLAVIC)
                                or (p >= HEARD_P_SLAVIC_SHORT and speech_s >= HEARD_MIN_S_SLAVIC_SHORT)):
        return top
    return top if p >= HEARD_P_OTHER and speech_s >= HEARD_MIN_S_OTHER else None
