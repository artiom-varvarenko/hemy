"""ElevenLabs text-to-speech, a second engine for the stage (5 Dec 2026), and the choice between the two engines.

- Off unless HEMY_ELEVENLABS_ENV names a file with ELEVENLABS_API_KEY (and optionally ELEVENLABS_BASE_URL). Only this
  process reads it; the key is sent in the xi-api-key header and never logged, returned or written anywhere.
- Sent: the line Hemy speaks (as text), the voice id, the model, the voice settings and the language code. Nothing
  else: never sound, never what a guest said or typed (the page never speaks names, numbers or options).
- The answer is raw PCM 16-bit mono at 22 050 Hz, wrapped here in the same WAV format Piper returns.
- Never makes the stage wait: a time limit per line (about 3 s for a normal line), and after a timeout, an error or a
  refused request the same line is spoken by Piper at once; a failure is remembered for 30 s, so the next lines go
  straight to Piper. Sounds are cached in RAM per language and text; when the engine is first chosen, the lines
  spoken recently (Hemy's greeting and questions repeat) are rendered in the background.
- Each request logs the number of characters sent (never the text).
"""
from __future__ import annotations

import asyncio
import logging
import re
import struct
import time
from collections import OrderedDict
from pathlib import Path

import httpx

from .settings import ELEVEN_LANGS, VOICES, VoiceSettings
from .tts import TTS, TTSError, _spoken_forms

log = logging.getLogger("hemy.voice")
RATE = 22050                       # Piper's rate for all six voices: the page gets one format whichever engine spoke
BACKOFF_S = 30.0
CACHE_SIZE = 128
WARM_MAX = 24                      # recent lines rendered when the engine is first chosen
_EN_SAY_AS = {"Apertus": "Ah-PER-tus"}   # the film's respelling (pitch notes: heard right by Whisper)
LANG_RE = re.compile(r"^[a-z]{2,3}$")


class ElevenError(Exception):
    pass


class NoVoice(Exception):
    """No engine has a voice for this language (the page then stays silent)."""


def spoken_lang(text: str, lang: str) -> str:
    """The language a line is spoken in: the one the page names, unless the line's own letters say otherwise.
    5 Dec 13:10 (the captain: a Russian answer after English was read aloud as gibberish): an English voice given
    Cyrillic text spells it letter by letter (measured: 14 s of letter names for a 4.7 s line), and a Cyrillic voice
    given Latin text does the same. So a line written mostly in Cyrillic is spoken by the Russian or the Ukrainian
    voice whatever code came with it (the letters і ї є ґ / ы э ъ ё decide between the two; without them the given
    code if it is one of the two, else Russian), and a line without Cyrillic is never given to those two voices."""
    letters = [ch for ch in str(text or "") if ch.isalpha()]
    if not letters:
        return lang
    cyr = sum(1 for ch in letters if "Ѐ" <= ch <= "ӿ") / len(letters)
    if cyr >= 0.5:
        low = str(text).lower()
        uk = any(ch in low for ch in "іїєґ")
        ru = any(ch in low for ch in "ыэъё")
        if uk != ru:
            return "uk" if uk else "ru"
        return lang if lang in ("ru", "uk") else "ru"
    if cyr < 0.1 and lang in ("ru", "uk"):
        return "en"
    return lang


def wav_from_pcm(pcm: bytes, rate: int = RATE) -> bytes:
    n = len(pcm)
    return (b"RIFF" + struct.pack("<I", 36 + n) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16)
            + b"data" + struct.pack("<I", n) + pcm)


def level_to_piper(pcm: bytes, target_rms: float = 4500.0, max_gain: float = 3.0) -> bytes:
    """ElevenLabs speaks about 7 dB softer than the Piper voices (measured 5 Dec: RMS ~2300 vs ~5000): raise it to
    Piper's level, never above 95 % of full scale, so switching the engine does not change the loudness on stage."""
    import numpy as np
    a = np.frombuffer(pcm, dtype="<i2").astype(np.float32)
    if not a.size:
        return pcm
    rms = float(np.sqrt(np.mean(a * a)))
    peak = float(np.max(np.abs(a)))
    if rms < 1.0 or peak < 1.0:
        return pcm
    gain = min(target_rms / rms, 0.95 * 32767.0 / peak, max_gain)
    if gain <= 1.0:
        return pcm
    return np.clip(a * gain, -32768, 32767).astype("<i2").tobytes()


def _read_env(path: Path | None) -> dict:
    out: dict[str, str] = {}
    if path is None:
        return out
    try:
        with open(path, encoding="utf-8") as fh:
            for raw in fh:
                raw = raw.strip()
                if "=" in raw and not raw.startswith("#"):
                    k, _, v = raw.partition("=")
                    out[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return out


class ElevenTTS:
    def __init__(self, s: VoiceSettings, transport=None):
        self.env_path = s.eleven_env
        self.voice_id = s.eleven_voice_id
        self.model = s.eleven_model
        self.voice_settings = dict(s.eleven_settings)
        self.timeout_s = max(0.5, s.eleven_timeout_s)
        self.transport = transport                  # tests: an httpx.MockTransport
        self.langs = list(ELEVEN_LANGS)
        self._cache: OrderedDict[tuple[str, str], bytes] = OrderedDict()
        self.failed_until = 0.0
        self.last_error = ""
        self.chars_sent = 0
        self.requests = 0
        self._warm_task: asyncio.Task | None = None
        self._inflight: dict[tuple[str, str], asyncio.Future] = {}   # one request per line, even with the warm-up
        self.key_ok: bool | None = None             # None: not known; False: ElevenLabs said the key is invalid
        self.chars_left: int | None = None          # the plan's characters left, from the last check
        self._check_at = -1e9
        self._check_task: asyncio.Task | None = None

    def _creds(self) -> tuple[str | None, str]:
        env = _read_env(self.env_path)
        return env.get("ELEVENLABS_API_KEY") or None, (env.get("ELEVENLABS_BASE_URL") or "https://api.elevenlabs.io").rstrip("/")

    def state(self) -> dict:
        """-> {"ready", "langs", "why_not", "chars_sent", "requests"} (health; never the key or the address)."""
        why = ""
        if self.env_path is None:
            why = "HEMY_ELEVENLABS_ENV is not set on the voice service."
        elif self._creds()[0] is None:
            why = "No ElevenLabs key in the file named by HEMY_ELEVENLABS_ENV."
        elif self.key_ok is False:
            why = "ElevenLabs refused the key (invalid_api_key)."
        elif time.monotonic() < self.failed_until:
            why = (f"The last ElevenLabs request failed ({self.last_error}); Piper speaks until "
                   f"{int(self.failed_until - time.monotonic()) + 1} s from now.")
        return {"ready": not why, "langs": list(self.langs), "why_not": why, "chars_sent": self.chars_sent,
                "requests": self.requests, "chars_left": self.chars_left}

    def maybe_check(self, every_s: float = 120.0) -> None:
        """From health: ask ElevenLabs about the key and the characters left (no text is sent), at most every
        every_s seconds, in the background."""
        if self.env_path is None or time.monotonic() - self._check_at < every_s:
            return
        if self._check_task is not None and not self._check_task.done():
            return
        self._check_at = time.monotonic()
        try:
            self._check_task = asyncio.get_running_loop().create_task(self.check())
        except RuntimeError:
            self._check_task = None

    async def check(self) -> None:
        api_key, base = self._creds()
        if api_key is None:
            return
        try:
            async with httpx.AsyncClient(timeout=3.0, transport=self.transport) as c:
                r = await c.get(f"{base}/v1/user/subscription", headers={"xi-api-key": api_key})
            d = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
        except Exception:  # noqa: BLE001
            return                                   # unknown: the next line shows whether it works
        if r.status_code == 200 and isinstance(d, dict):
            self.key_ok = True
            try:
                self.chars_left = int(d["character_limit"]) - int(d["character_count"])
            except (KeyError, TypeError, ValueError):
                self.chars_left = None
        elif r.status_code == 401 and isinstance(d, dict) and isinstance(d.get("detail"), dict) \
                and d["detail"].get("status") == "invalid_api_key":
            self.key_ok = False                      # a key without the user permission is not "invalid"

    def usable(self, lang: str) -> bool:
        return (lang in self.langs and time.monotonic() >= self.failed_until and self.key_ok is not False
                and self._creds()[0] is not None)

    def time_limit(self, text: str) -> float:
        return min(8.0, self.timeout_s + max(0, len(text) - 150) / 100.0)

    def cached(self, text: str, lang: str) -> bytes | None:
        return self._cache.get((lang, " ".join((text or "").split())))

    def _fail(self, why: str) -> ElevenError:
        self.failed_until = time.monotonic() + BACKOFF_S
        self.last_error = why
        log.warning("voice tts elevenlabs: %s; Piper speaks for the next %d s", why, int(BACKOFF_S))
        return ElevenError(why)

    async def synthesize(self, text: str, lang: str) -> tuple[bytes, bool]:
        """-> (WAV bytes, served from cache). Raises ElevenError (the caller lets Piper speak)."""
        text = " ".join((text or "").split())
        key = (lang, text)
        wav = self._cache.get(key)
        if wav is not None:
            self._cache.move_to_end(key)
            return wav, True
        if lang not in self.langs:
            raise ElevenError(f"no ElevenLabs voice for {lang}")
        running = self._inflight.get(key)
        if running is not None:                      # the same line is on its way (warm-up): wait for that one
            try:
                return await asyncio.shield(running), True
            except ElevenError:
                raise
            except Exception as e:  # noqa: BLE001
                raise ElevenError("the shared request failed") from e
        fut = asyncio.get_running_loop().create_future()
        self._inflight[key] = fut
        try:
            wav = await self._render(text, lang)
            fut.set_result(wav)
            return wav, False
        except BaseException as e:
            fut.set_exception(e if isinstance(e, ElevenError) else ElevenError("cancelled"))
            fut.exception()                          # retrieved: no "never retrieved" warning
            raise
        finally:
            self._inflight.pop(key, None)

    async def _render(self, text: str, lang: str) -> bytes:
        key = (lang, text)
        if time.monotonic() < self.failed_until:
            raise ElevenError("backing off after a failure")
        api_key, base = self._creds()
        if api_key is None:
            raise ElevenError("no key")
        said = _spoken_forms(text)
        if lang == "en":
            for a, b in _EN_SAY_AS.items():
                said = said.replace(a, b)
        body = {"text": said, "model_id": self.model, "voice_settings": self.voice_settings}
        if not self.model.startswith("eleven_multilingual"):
            body["language_code"] = lang       # helps short lines; multilingual_v2 refuses the field
        t0 = time.perf_counter()
        self.requests += 1
        try:
            # httpx's timeout is per read, not per request: the whole request has the limit (asyncio.wait_for)
            async with httpx.AsyncClient(timeout=self.time_limit(said), transport=self.transport) as c:
                r = await asyncio.wait_for(
                    c.post(f"{base}/v1/text-to-speech/{self.voice_id}", params={"output_format": f"pcm_{RATE}"},
                           json=body, headers={"xi-api-key": api_key, "accept": "audio/pcm"}),
                    self.time_limit(said))
        except (httpx.TimeoutException, asyncio.TimeoutError):
            raise self._fail(f"no answer within {self.time_limit(said):.1f} s") from None
        except Exception as e:  # noqa: BLE001
            raise self._fail(f"unreachable ({type(e).__name__})") from None
        ms = int((time.perf_counter() - t0) * 1000)
        if r.status_code != 200:
            detail = ""
            try:
                d = r.json().get("detail")
                detail = " " + str(d.get("status") or d.get("code") or "")[:60] if isinstance(d, dict) else ""
            except Exception:  # noqa: BLE001
                pass
            raise self._fail(f"HTTP {r.status_code}{detail}")
        pcm = r.content
        if len(pcm) < 400 or pcm[:4] == b"RIFF" or pcm[:1] in (b"{", b"<"):
            raise self._fail("the answer was not PCM audio")
        if len(pcm) % 2:
            pcm = pcm[:-1]
        self.chars_sent += len(said)
        self.key_ok = True
        if self.chars_left is not None:
            self.chars_left -= len(said)
        log.info("voice tts elevenlabs: lang=%s chars=%d ms=%d audio_s=%.2f total_chars=%d requests=%d",
                 lang, len(said), ms, len(pcm) / (2 * RATE), self.chars_sent, self.requests)
        wav = wav_from_pcm(level_to_piper(pcm))
        self._cache[key] = wav
        while len(self._cache) > CACHE_SIZE:
            self._cache.popitem(last=False)
        return wav

    def start_warm(self, lines: list[tuple[str, str]]) -> None:
        """Render these (lang, text) lines in the background, newest first; stops at the first failure."""
        if self._warm_task is not None and not self._warm_task.done():
            return
        todo = [(lang, t) for lang, t in lines if lang in self.langs and (lang, t) not in self._cache][:WARM_MAX]
        if not todo:
            return

        async def run():
            n = 0
            for lang, t in todo:
                try:
                    await self.synthesize(t, lang)
                    n += 1
                except ElevenError:
                    break
            log.info("voice tts elevenlabs: warmed %d of %d recent lines", n, len(todo))
        try:
            self._warm_task = asyncio.get_running_loop().create_task(run())
        except RuntimeError:
            self._warm_task = None


class Speech:
    """Chooses the engine per request (the app adds "engine"; missing or unknown: piper) and falls back to Piper."""

    RECENT = 32

    def __init__(self, piper: TTS, eleven: ElevenTTS):
        self.piper = piper
        self.eleven = eleven
        self.recent: OrderedDict[tuple[str, str], None] = OrderedDict()   # lines spoken lately (warm-up list)
        self.last_engine: str | None = None
        self._eleven_on = False

    def _remember(self, text: str, lang: str) -> None:
        key = (lang, " ".join(text.split()))
        if len(key[1]) > 300:
            return
        self.recent[key] = None
        self.recent.move_to_end(key)
        while len(self.recent) > self.RECENT:
            self.recent.popitem(last=False)

    async def speak(self, text: str, lang: str, engine: str | None) -> tuple[bytes, bool, str]:
        """-> (WAV, cached, the engine that produced the sound). Raises NoVoice or TTSError."""
        want = "elevenlabs" if engine == "elevenlabs" else "piper"
        if want == "elevenlabs":
            if not self._eleven_on:
                self._eleven_on = True
                now = (lang, " ".join(text.split()))       # this line is rendered by this request itself
                self.eleven.start_warm([k for k in reversed(self.recent.keys()) if k != now])
            if lang in self.eleven.langs and (self.eleven.cached(text, lang) is not None or self.eleven.usable(lang)):
                try:
                    wav, cached = await self.eleven.synthesize(text, lang)
                    self._remember(text, lang)
                    self.last_engine = "elevenlabs"
                    return wav, cached, "elevenlabs"
                except ElevenError:
                    pass                        # the same line by Piper, at once
        else:
            self._eleven_on = False
        if lang not in VOICES:
            if want == "elevenlabs" and lang in self.eleven.langs:
                raise TTSError("ElevenLabs failed and Piper has no voice for this language")
            raise NoVoice(lang)
        wav, cached = await self.piper.synthesize(text, lang)
        self._remember(text, lang)
        self.last_engine = "piper"
        return wav, cached, "piper"

    def langs(self, engine: str) -> list[str]:
        return list(self.eleven.langs) if engine == "elevenlabs" else list(VOICES)
