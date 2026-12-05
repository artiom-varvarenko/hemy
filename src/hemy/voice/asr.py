"""Whisper large-v3-turbo engines (docs/voice/VOICE.md 2 stages 4 and 6, 3.1, 5.8).

One encoder pass per turn: the speech (joined VAD parts) becomes log-Mel features zero-padded to the 30 s window,
the encoder runs once, the language step gives all 100 language probabilities, and the decoder writes the
transcript from the same encoder output in the language the rule chose (4.5). The 30 s window cannot be skipped:
unpadded features make Whisper answer English for almost everything (bench.md 3.6).

Engines (HEMY_VOICE_ENGINE):
- cpu   faster-whisper 1.2.1 / CTranslate2 4.9.2, int8, 8 threads (P0). Set OMP_WAIT_POLICY=PASSIVE, never
        CT2_USE_MKL (4.5-5 times slower on this AMD CPU, bench.md 3.6).
- igpu  whisper.cpp on the Radeon 780M (P1). Not built into ~/models/hemy-voice yet: it falls back to cpu, as 5.8
        says for a worker that fails its self-test, and the log says so.
- fake  fixed results for tests (no model): a queue of FakeTurn, else the default turn (HEMY_VOICE_FAKE as JSON).

The engine is loaded lazily (or in the background with HEMY_VOICE_PRELOAD=1) and stays warm; the load time, the
warm-up pass and the first real turn are logged once.
"""
from __future__ import annotations

import json
import logging
import threading
import time
import zlib
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from .settings import VoiceSettings, mem_available_mb

log = logging.getLogger("hemy.voice")
SR = 16000


@dataclass
class Transcript:
    text: str
    lang: str
    avg_logprob: float
    no_speech_prob: float
    compression_ratio: float


def _ratio(text: str) -> float:
    b = text.encode("utf-8")
    return len(b) / len(zlib.compress(b)) if b else 0.0


class EngineError(Exception):
    """code: voice_loading | low_memory | voice_offline (all 503)."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code, self.message = code, message


class WhisperCPU:
    """faster-whisper / CTranslate2 int8 on the CPU: the code of src/tools/voice/bench.py's Whisper class."""
    name = "cpu"

    def __init__(self, model_dir: Path, threads: int = 8, beam: int = 5):
        self.model_dir, self.threads, self.beam = Path(model_dir), threads, beam
        self.m = None
        self.encoder_passes = 0
        self._tok_cache: dict = {}

    def load(self) -> None:
        from faster_whisper import WhisperModel
        from faster_whisper.audio import pad_or_trim
        from faster_whisper.tokenizer import Tokenizer
        self._pad_or_trim, self._Tokenizer = pad_or_trim, Tokenizer
        self.m = WhisperModel(str(self.model_dir), device="cpu", compute_type="int8", cpu_threads=self.threads,
                              num_workers=1, local_files_only=True)

    def encode(self, audio: np.ndarray):
        feats = self._pad_or_trim(self.m.feature_extractor(audio[:SR * 30]))
        self.encoder_passes += 1
        return self.m.encode(feats)

    def detect(self, enc) -> list[tuple[str, float]]:
        return [(tok[2:-2], float(p)) for tok, p in self.m.model.detect_language(enc)[0]]

    def _tokenizer(self, lang: str):
        tok = self._tok_cache.get(lang)
        if tok is None:
            tok = self._tok_cache[lang] = self._Tokenizer(self.m.hf_tokenizer, True, task="transcribe",
                                                          language=lang)
        return tok

    def transcribe(self, enc, lang: str) -> Transcript:
        tok = self._tokenizer(lang)
        prompt = tok.sot_sequence + [tok.no_timestamps]
        res = self.m.model.generate(enc, [prompt], beam_size=self.beam, patience=1, length_penalty=1,
                                    max_length=224, return_scores=True, return_no_speech_prob=True,
                                    suppress_blank=True, suppress_tokens=[-1] + list(tok.non_speech_tokens))[0]
        ids = res.sequences_ids[0]
        text = tok.decode([t for t in ids if t < tok.eot]).strip()
        # faster-whisper's own recovery of the average log probability from the length-normalised score
        avg = (res.scores[0] * (len(ids) ** 1)) / (len(ids) + 1) if res.scores else 0.0
        return Transcript(text, lang, float(avg), float(res.no_speech_prob), _ratio(text))

    def warm(self) -> None:
        noise = np.random.default_rng(0).normal(0, 0.01, SR * 2).astype(np.float32)
        enc = self.encode(noise)
        self.detect(enc)
        self.transcribe(enc, "en")
        self.encoder_passes = 0


@dataclass
class FakeTurn:
    probs: dict = field(default_factory=lambda: {"en": 0.95, "de": 0.03, "fr": 0.01, "it": 0.01})
    text: str = "When is breakfast served, please?"
    avg_logprob: float = -0.2
    no_speech_prob: float = 0.01


class FakeEngine:
    """Tests: results come from `queue` (FakeTurn per turn), else `default`. No model, no I/O."""
    name = "fake"

    def __init__(self, default: FakeTurn | None = None):
        self.default = default or FakeTurn()
        self.queue: deque[FakeTurn] = deque()
        self.encoder_passes = 0
        self.decoded_in: list[str] = []
        self._cur: FakeTurn | None = None

    @classmethod
    def from_json(cls, spec: str) -> "FakeEngine":
        d = json.loads(spec) if spec else {}
        turn = FakeTurn()
        if "top" in d:
            p = float(d.get("p", 0.95))
            turn.probs = {d["top"]: p, **({"en": (1 - p) / 2} if d["top"] != "en" else {"de": (1 - p) / 2})}
        if "probs" in d:
            turn.probs = {str(k): float(v) for k, v in d["probs"].items()}
        if "transcript" in d:
            turn.text = str(d["transcript"])
        return cls(turn)

    def load(self) -> None:
        return None

    def warm(self) -> None:
        return None

    def encode(self, audio: np.ndarray):
        self.encoder_passes += 1
        self._cur = self.queue.popleft() if self.queue else self.default
        return self._cur

    def detect(self, enc) -> list[tuple[str, float]]:
        return sorted(((k, float(v)) for k, v in enc.probs.items()), key=lambda kv: -kv[1])

    def transcribe(self, enc, lang: str) -> Transcript:
        self.decoded_in.append(lang)
        return Transcript(enc.text, lang, enc.avg_logprob, enc.no_speech_prob, _ratio(enc.text))


@dataclass
class Acoustic:
    probs: list[tuple[str, float]]        # all labels, best first
    lid_ms: int


class EngineHost:
    """Owns the one Whisper instance: lazy load, memory guard, one turn at a time (VOICE.md 5.7)."""

    def __init__(self, settings: VoiceSettings):
        self.settings = settings
        self.state = "idle"                  # idle | loading | ready | failed
        self.error: EngineError | None = None
        self.first_turn_logged = False
        self.load_ms: int | None = None
        self._load_lock = threading.Lock()
        if settings.engine == "fake":
            self.engine = FakeEngine.from_json(settings.fake_turn)
        else:
            if settings.engine == "igpu":
                log.warning("voice: the iGPU engine (whisper.cpp worker) is not built in %s; using the CPU engine",
                            settings.models)
            self.engine = WhisperCPU(settings.whisper_dir, settings.threads, settings.beam)

    @property
    def name(self) -> str:
        return self.engine.name

    @property
    def loaded(self) -> bool:
        return self.state == "ready"

    def ensure_loaded(self) -> None:
        """Load (and warm) the engine once. Raises EngineError when it cannot."""
        if self.state == "ready":
            return
        with self._load_lock:
            if self.state == "ready":
                return
            if self.state == "failed" and self.error and self.error.code != "low_memory":
                raise self.error
            if self.name != "fake":
                if not (self.settings.whisper_dir / "model.bin").exists():
                    self.state, self.error = "failed", EngineError(
                        "voice_offline", f"Whisper model missing in {self.settings.whisper_dir}")
                    raise self.error
                avail = mem_available_mb()
                if avail is not None and avail < self.settings.min_mem_mb:
                    self.state, self.error = "failed", EngineError(
                        "low_memory", f"Only {avail} MB of memory available; voice needs "
                                      f"{self.settings.min_mem_mb} MB to load (HEMY_VOICE_MIN_MEM_MB).")
                    log.warning("voice: not loading Whisper: %s", self.error.message)
                    raise self.error
            self.state = "loading"
            t0 = time.perf_counter()
            try:
                self.engine.load()
                t1 = time.perf_counter()
                self.engine.warm()
            except Exception as e:  # noqa: BLE001
                self.state, self.error = "failed", EngineError("voice_offline", f"engine failed to load: {e}")
                log.error("voice: engine %s failed to load: %s", self.name, e)
                raise self.error from e
            t2 = time.perf_counter()
            self.load_ms = int((t2 - t0) * 1000)
            self.state, self.error = "ready", None
            log.info("voice: engine %s loaded in %d ms (warm-up pass %d ms), MemAvailable %s MB", self.name,
                     int((t1 - t0) * 1000), int((t2 - t1) * 1000), mem_available_mb())

    def start_background_load(self) -> None:
        def run():
            try:
                self.ensure_loaded()
            except EngineError:
                pass
        threading.Thread(target=run, name="hemy-voice-load", daemon=True).start()
