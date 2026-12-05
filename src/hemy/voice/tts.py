"""Text-to-speech through Piper's HTTP server (docs/voice/VOICE.md 3.1, 4.8, 5.4).

Four Piper voices of one family (all fine-tuned from hifi_tts_92, rhasspy/piper-voices @0e65c26a):
de_DE-kerstin-medium (CC0), fr_FR-siwis-medium (CC BY 4.0), it_IT-paola-medium (CC0), en_GB-cori-medium (CC BY 4.0).
The Piper engine (piper-tts[http] 1.9.0, GPL-3.0-or-later, with espeak-ng) runs unmodified in its own venv and
process on 127.0.0.1:8012; Hemy only posts {"text", "voice"} to its /synthesize. Only the four pinned voice names are
ever sent, so Piper never downloads anything. Any server with the same /synthesize JSON can replace it.

Fixed lines (strings.py) are cached in RAM after their first synthesis; guest-specific replies are never cached.
"""
from __future__ import annotations

import asyncio
import logging
import re
import threading
import time
from collections import OrderedDict
from pathlib import Path

import httpx

from .settings import VOICES
from .strings import fixed_texts, line

log = logging.getLogger("hemy.voice")
MAX_CHARS = 400
PIPER_VOICE_ID = {"uk": 2}       # 5 Dec: uk_UA-ukrainian_tts holds three voices (0 lada, 1 mykyta, 2 tetiana)

# 4.8 (P2): the display text keeps ss; before synthesis these long-vowel words get their sharp s back, so espeak
# does not shorten the vowel ("Strasse" would be read with a short a).
_SHARP = {"strasse": "straße", "strassen": "straßen", "gross": "groß", "grosse": "große", "grossen": "großen",
          "grosser": "großer", "grosses": "großes", "grossem": "großem", "grösser": "größer", "grössere": "größere",
          "grösseren": "größeren", "grüsse": "grüße", "grüssen": "grüßen", "gruss": "gruß", "fuss": "fuß",
          "füsse": "füße", "füssen": "füßen", "spass": "spaß", "mass": "maß", "mässig": "mäßig",
          "massnahme": "maßnahme", "massnahmen": "maßnahmen", "heiss": "heiß", "heisse": "heiße",
          "heissen": "heißen", "heisser": "heißer", "weiss": "weiß", "weisse": "weiße", "weissen": "weißen",
          "weisser": "weißer", "weisses": "weißes", "zu fuss": "zu fuß"}
_SHARP_RE = re.compile(r"\b(" + "|".join(sorted(map(re.escape, _SHARP), key=len, reverse=True)) + r")\b",
                       re.IGNORECASE)


# docs/night/FR-IT.md defect 8 (5 Dec 2026): Piper read the Wi-Fi details unintelligibly in French and Italian
# ("Rhein2026" came back as "R1 2026" / "RAIN 2026"). In every language, letters glued to a number (a password such
# as config.WIFI_PASSWORD) are spelled letter by letter and the number is read as a number, and the network name
# (config.WIFI_NETWORK) loses its hyphen. Only the spoken text changes; the screen keeps the written form.
_GLUED_RE = re.compile(r"\b([^\W\d_]{2,})(\d{2,})\b")
_SPOKEN_AS = {"Apertus-Guest": "Apertus Guest"}


def _spoken_forms(text: str) -> str:
    for written, spoken in _SPOKEN_AS.items():
        text = text.replace(written, spoken)
    return _GLUED_RE.sub(lambda m: ", ".join(m.group(1).upper()) + ", " + m.group(2), text)


def pronounce(text: str, lang: str) -> str:
    """Every language: spoken forms of the Wi-Fi details (above). German also: map the long-vowel words of 4.8 back
    to sharp s for espeak (case kept on the first letter)."""
    text = _spoken_forms(text)
    if lang == "uk":
        # 5 Dec: uk_UA-ukrainian_tts reads letters, not phonemes, and knows only lower-case Cyrillic, the
        # apostrophe and punctuation: "З" would be dropped (Latin letters and digits still are; see the result notes)
        return text.lower().replace("\u2019", "'").replace("\u02bc", "'")
    if lang != "de":
        return text

    def sub(m: re.Match) -> str:
        w = m.group(0)
        r = _SHARP[w.lower()]
        return r[0].upper() + r[1:] if w[0].isupper() else r
    return _SHARP_RE.sub(sub, text)


class TTSError(Exception):
    """tts_offline (503): Piper is down or failed."""


# 5 Dec 2026 (speech on the robot, R8): what /api/voice/health says about speech must be true per language.
# Piper's own /health answers "healthy" without any voice loaded, and Piper silently falls back to its default
# (German) voice when a voice file is missing. So a language counts as speakable only when its two voice files are
# on disk (when the folder is known) and its last synthesis did not fail; at start every voice is synthesised once
# in the background (which also loads it into Piper: the first line then takes ~60 ms instead of ~320 ms).
WARM_KEY = "confirm"          # strings.LINES key: a short fixed line per language, cached by the warm-up
RECHECK_S = 30.0              # a failed language is tried again at most this often (from /health)


def _wav_seconds(wav: bytes) -> float | None:
    """Length of a PCM WAV from its header (the log line of the warm-up), None if unreadable."""
    try:
        import struct
        rate = struct.unpack("<I", wav[24:28])[0]
        align = struct.unpack("<H", wav[32:34])[0] or 2
        return round((len(wav) - 44) / (rate * align), 2) if rate else None
    except Exception:  # noqa: BLE001
        return None


class TTS:
    def __init__(self, piper_url: str, timeout: float = 8.0, cache_size: int = 48, transport=None,
                 voice_dir: Path | None = None):
        self.url = piper_url.rstrip("/")
        self.transport = transport          # tests: an httpx.MockTransport
        self.timeout = timeout
        self.cache_size = cache_size
        self.voice_dir = Path(voice_dir) if voice_dir else None   # Piper's --data-dir, when this process knows it
        self._cache: OrderedDict[tuple[str, str], bytes] = OrderedDict()
        self._fixed = fixed_texts()
        self._lock = threading.Lock()
        self.lang_ok: dict[str, bool | None] = {lang: None for lang in VOICES}   # None: not tried yet
        self._last_try: dict[str, float] = {}
        self._checking = False
        self._was_up: bool | None = None     # Piper's state at the last status(): a restart re-warms the voices

    def voice(self, lang: str) -> str:
        return VOICES[lang]

    def on_disk(self, lang: str) -> bool:
        if self.voice_dir is None:
            return True
        v = VOICES[lang]
        return (self.voice_dir / f"{v}.onnx").is_file() and (self.voice_dir / f"{v}.onnx.json").is_file()

    async def health(self, timeout: float = 0.8) -> bool:
        """Piper's process answers (says nothing about the voices: see status())."""
        try:
            async with httpx.AsyncClient(timeout=timeout, transport=self.transport) as c:
                r = await c.get(self.url + "/health")
                return r.status_code == 200
        except Exception:  # noqa: BLE001
            return False

    async def status(self) -> dict:
        """-> {"ok": every language can be spoken, "up": Piper answers, "langs": the languages that can be spoken,
        "missing": languages whose voice files are not on disk, "failed": languages whose last synthesis failed}.
        A failed language is tried again in the background (at most every RECHECK_S), so a passing fault heals."""
        up = await self.health()
        missing = [lang for lang in VOICES if not self.on_disk(lang)]
        failed = [lang for lang in VOICES if self.lang_ok.get(lang) is False and lang not in missing]
        langs = [lang for lang in VOICES if up and lang not in missing and lang not in failed]
        if up and self._was_up is False:
            self.recheck([lang for lang in VOICES if lang not in missing], force=True)   # Piper came back: re-warm
        elif up and failed:
            self.recheck(failed)
        self._was_up = up
        return {"ok": up and len(langs) == len(VOICES), "up": up, "langs": langs, "missing": missing,
                "failed": failed}

    def recheck(self, langs: list[str], force: bool = False) -> None:
        now = time.monotonic()
        due = [lang for lang in langs if force or now - self._last_try.get(lang, 0.0) >= RECHECK_S]
        if not due or self._checking:
            return
        try:
            self._checking = True            # set now, so two health calls in a row start one check
            self._task = asyncio.get_running_loop().create_task(self.warm(due))   # a reference keeps it alive
        except RuntimeError:
            self._checking = False

    async def warm(self, langs: list[str] | None = None) -> dict:
        """Synthesise the short fixed line of each language once (loads the voice into Piper, fills the cache,
        records whether the language works). -> {lang: ms or None}."""
        out: dict[str, int | None] = {}
        self._checking = True
        try:
            for lang in langs or list(VOICES):
                if not self.on_disk(lang):
                    out[lang] = None
                    continue
                t0 = time.perf_counter()
                try:
                    wav, _ = await self.synthesize(line(WARM_KEY, lang), lang, use_cache=False)
                    out[lang] = int((time.perf_counter() - t0) * 1000)
                    log.info("voice tts: %s voice ready in %d ms (%s s of audio)", lang, out[lang], _wav_seconds(wav))
                except TTSError as e:
                    out[lang] = None
                    log.warning("voice tts: %s voice failed: %s", lang, e)
        finally:
            self._checking = False
        return out

    async def warm_when_up(self, wait_s: float = 120.0, every_s: float = 2.0) -> dict | None:
        """At start: wait for Piper (it loads after this service starts) for at most wait_s, then warm every voice.
        Returns None when Piper never answered (health then says tts_ok false, as before)."""
        t_end = time.monotonic() + wait_s
        while time.monotonic() < t_end:
            if await self.health():
                return await self.warm()
            await asyncio.sleep(every_s)
        log.info("voice tts: Piper did not answer at %s within %d s; speech is off until it does", self.url, wait_s)
        return None

    async def synthesize(self, text: str, lang: str, use_cache: bool = True) -> tuple[bytes, bool]:
        """-> (WAV bytes, served from cache). Raises TTSError."""
        text = " ".join((text or "").split())
        key = (lang, text)
        if use_cache:
            with self._lock:
                wav = self._cache.get(key)
                if wav is not None:
                    self._cache.move_to_end(key)
                    return wav, True
        if not self.on_disk(lang):
            self.lang_ok[lang] = False
            raise TTSError(f"the {lang} voice is not installed")   # Piper would read it in its default voice
        body = {"text": pronounce(text, lang), "voice": VOICES[lang]}
        if lang in PIPER_VOICE_ID:
            body["speaker_id"] = PIPER_VOICE_ID[lang]
        self._last_try[lang] = time.monotonic()
        try:
            async with httpx.AsyncClient(timeout=self.timeout, transport=self.transport) as c:
                r = await c.post(self.url + "/synthesize", json=body)
        except Exception as e:  # noqa: BLE001
            self.lang_ok[lang] = False
            raise TTSError(f"Piper unreachable ({type(e).__name__})") from e
        if r.status_code != 200 or r.content[:4] != b"RIFF" or len(r.content) <= 44:
            self.lang_ok[lang] = False
            raise TTSError(f"Piper answered {r.status_code}")
        self.lang_ok[lang] = True
        wav = r.content
        if text in self._fixed:
            with self._lock:
                self._cache[key] = wav
                while len(self._cache) > self.cache_size:
                    self._cache.popitem(last=False)
        return wav, False
