"""Voice service settings, from the environment only (docs/voice/VOICE.md 5.8)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

SRC = Path(__file__).resolve().parents[2]          # hemy/src
WEB = SRC / "web"

# Pinned model identities (VOICE.md 3.1), reported by /api/voice/health.
WHISPER_ID = "large-v3-turbo@0a363e91"
VAD_ID = "silero-v6.3"
TEXTLID_ID = "glotlid-v4@e9592e0a"
VOICES = {"de": "de_DE-kerstin-medium", "fr": "fr_FR-siwis-medium", "it": "it_IT-paola-medium",
          "en": "en_GB-cori-medium",
          # 5 Dec 2026, 12:20: Russian and Ukrainian (rhasspy/piper-voices @0e65c26a, both CC0; MANIFEST.txt)
          "ru": "ru_RU-dmitri-medium", "uk": "uk_UA-ukrainian_tts-medium"}

# ElevenLabs engine (stage only; off unless HEMY_ELEVENLABS_ENV names a key file). Defaults: since 5 Dec 13:45 the
# account's young, bright voice "Jessica" (the captain: "choose a younger female voice. Because Hemy should be
# cute"); until then the film's Hemy voice "Alice", Xb7hH8MSUJpSbSDYk0k2, whose settings are kept. The film and the
# guided deck's recorded lines still have Alice. Model eleven_v4_turbo, measured 5 Dec 12:20: 0.65 s for a
# 100-character line from here (eleven_v4 1.7-2.0 s, flash_v2_5 0.27 s, multilingual_v2 0.45 s); one voice speaks
# every language below.
ELEVEN_VOICE_ID = "cgSgspJ2msm6clMCkdW9"
ELEVEN_MODEL = "eleven_v4_turbo"
ELEVEN_VOICE_SETTINGS = {"stability": 0.5, "similarity_boost": 0.75, "style": 0.0, "use_speaker_boost": True,
                         "speed": 1.0}
# The six languages of the local voices, and since 5 Dec 13:45 five more for the "say hello in your language"
# opening (web/kiosk/kiosk.js, HELLO). No local voice stands behind those five: with the local voices chosen they
# are silent (422 no_voice), and when this engine fails for one of them the line is not spoken (503).
ELEVEN_LANGS = ("en", "de", "fr", "it", "ru", "uk", "es", "pt", "nl", "pl", "tr")


def _flag(name: str, default: str = "0") -> bool:
    return (os.environ.get(name, default) or "").strip().lower() in ("1", "true", "yes", "on")


def _int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, "") or default)
    except ValueError:
        return default


def _float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, "") or default)
    except ValueError:
        return default


def _json_obj(name: str, default: dict) -> dict:
    import json
    try:
        v = json.loads(os.environ.get(name, "") or "null")
    except ValueError:
        v = None
    return dict(v) if isinstance(v, dict) else dict(default)


@dataclass
class VoiceSettings:
    engine: str = "cpu"                            # cpu | igpu | fake
    models: Path = field(default_factory=lambda: Path.home() / "models" / "hemy-voice")
    threads: int = 8
    min_mem_mb: int = 2600                         # memory guard before the Whisper model is loaded
    api_url: str = "http://127.0.0.1:8000"         # main server (porter) for /reply
    piper_url: str = "http://127.0.0.1:8012"
    llm_base_url: str = "http://127.0.0.1:18080/v1"
    llm_name: str = "apertus"
    llm_api_key: str = "none"
    mode: str = "live"                             # live | replay (replay: no model at all)
    dev: bool = False                              # serve src/web at /static
    preload: bool = False                          # load Whisper in the background at start (run_voice.sh sets 1)
    tts_warm: bool | None = None                   # HEMY_VOICE_TTS_WARM: load the four Piper voices at start;
                                                   # None (unset) = the same as preload
    reply_mode: str = "porter"                     # porter | auto | apertus (5.3; see reply.py)
    textlid: bool = False                          # GlotLID v4 transcript check (P1, about 0.1 GB more RAM)
    judge: bool = False                            # HEMY_VOICE_JUDGE=1: Apertus judges a language name without a
                                                   # request form. Off: it failed A5 (EVAL.md: 'breakfast menu in
                                                   # German?' read as a request at p 1.0); patterns only: 19/20, 0 false
    ffmpeg: bool = False                           # HEMY_VOICE_FFMPEG=1: also accept non-WAV uploads (ffmpeg pipe)
    fake_turn: str = ""                            # HEMY_VOICE_FAKE: JSON of the fake engine's default turn
    piper_dir: Path | None = None                  # HEMY_PIPER_DIR: Piper's voice folder (run_voice.sh sets it);
                                                   # None: the voices are not checked on disk (a Piper elsewhere)
    max_body: int = 1024 * 1024                    # 5 Dec: 30 s of WAV PCM16 16 kHz is 960 044 bytes (was 512 KB)
    max_audio_s: float = 30.0                      # 5 Dec: Ask Hemy listens up to 30 s per turn (was 12 s)
    busy_wait_s: float = 6.0
    session_ttl_s: float = 600.0
    max_sessions: int = 32
    beam: int = 5
    eleven_env: Path | None = None                 # HEMY_ELEVENLABS_ENV: file with ELEVENLABS_API_KEY (and _BASE_URL)
    eleven_voice_id: str = ELEVEN_VOICE_ID         # HEMY_ELEVENLABS_VOICE
    eleven_model: str = ELEVEN_MODEL               # HEMY_ELEVENLABS_MODEL
    eleven_settings: dict = field(default_factory=lambda: dict(ELEVEN_VOICE_SETTINGS))   # HEMY_ELEVENLABS_SETTINGS (JSON)
    eleven_timeout_s: float = 3.0                  # HEMY_ELEVENLABS_TIMEOUT_S: a normal line; longer lines get more

    @classmethod
    def from_env(cls) -> "VoiceSettings":
        e = os.environ.get
        engine = (e("HEMY_VOICE_ENGINE") or "cpu").strip().lower()
        mode = (e("HEMY_MODE") or "live").strip().lower()
        reply = (e("HEMY_VOICE_REPLY") or "porter").strip().lower()
        return cls(
            engine=engine if engine in ("cpu", "igpu", "fake") else "cpu",
            models=Path(e("HEMY_VOICE_MODELS") or (Path.home() / "models" / "hemy-voice")).expanduser(),
            threads=max(1, _int("HEMY_VOICE_THREADS", 8)),
            min_mem_mb=_int("HEMY_VOICE_MIN_MEM_MB", 2600),
            api_url=(e("HEMY_API_URL") or "http://127.0.0.1:8000").rstrip("/"),
            piper_url=(e("HEMY_PIPER_URL") or "http://127.0.0.1:8012").rstrip("/"),
            llm_base_url=(e("LLM_BASE_URL") or "http://127.0.0.1:18080/v1").rstrip("/"),
            llm_name=e("LLM_NAME") or "apertus",
            llm_api_key=e("LLM_API_KEY") or "none",
            mode="replay" if mode == "replay" else "live",
            dev=_flag("HEMY_VOICE_DEV"),
            preload=_flag("HEMY_VOICE_PRELOAD"),
            tts_warm=_flag("HEMY_VOICE_TTS_WARM") if (e("HEMY_VOICE_TTS_WARM") or "").strip() else None,
            reply_mode=reply if reply in ("porter", "auto", "apertus") else "porter",
            textlid=_flag("HEMY_VOICE_TEXTLID"),
            judge=_flag("HEMY_VOICE_JUDGE", "0"),
            ffmpeg=_flag("HEMY_VOICE_FFMPEG", "0"),
            fake_turn=e("HEMY_VOICE_FAKE") or "",
            piper_dir=Path(e("HEMY_PIPER_DIR")).expanduser() if e("HEMY_PIPER_DIR") else None,
            beam=max(1, _int("HEMY_VOICE_BEAM", 5)),
            eleven_env=Path(e("HEMY_ELEVENLABS_ENV")).expanduser() if e("HEMY_ELEVENLABS_ENV") else None,
            eleven_voice_id=(e("HEMY_ELEVENLABS_VOICE") or ELEVEN_VOICE_ID).strip(),
            eleven_model=(e("HEMY_ELEVENLABS_MODEL") or ELEVEN_MODEL).strip(),
            eleven_settings=_json_obj("HEMY_ELEVENLABS_SETTINGS", ELEVEN_VOICE_SETTINGS),
            eleven_timeout_s=_float("HEMY_ELEVENLABS_TIMEOUT_S", 3.0),
        )

    @property
    def whisper_dir(self) -> Path:
        return self.models / "faster-whisper-large-v3-turbo"

    @property
    def vad_path(self) -> Path:
        return self.models / "silero-vad-v6.3" / "silero_vad.onnx"

    @property
    def glotlid_path(self) -> Path:
        return self.models / "glotlid" / "model_v4.ftz"


def mem_available_mb() -> int | None:
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) // 1024
    except OSError:
        pass
    return None
