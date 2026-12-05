"""Silero VAD v6.3 (ONNX, MIT) with exactly the benchmark's settings (docs/voice/VOICE.md 2 stage 3, 4.1).

`SileroVAD` is the code of src/tools/voice/bench.py, so `speech_s` here equals the bench's within one 32 ms frame:
threshold 0.5 (hysteresis to 0.35), minimum speech 250 ms, minimum silence 100 ms, 30 ms padding. faster-whisper's
own VAD options pad by 400 ms and would shrink a "1 s" window to 0.6-0.7 s of speech (bench.md 6): never use them.
The speech parts are joined; Whisper sees only them.
"""
from __future__ import annotations

import math
import threading
from dataclasses import dataclass
from pathlib import Path

import numpy as np

SR = 16000


class SileroVAD:
    """Silero VAD v5/v6 ONNX: input [1, 64 context + 512 samples], state [2, 1, 128], sr int64 -> prob, state."""

    def __init__(self, path: Path):
        import onnxruntime as ort
        so = ort.SessionOptions()
        so.intra_op_num_threads = 1
        so.inter_op_num_threads = 1
        self.sess = ort.InferenceSession(str(path), sess_options=so, providers=["CPUExecutionProvider"])

    def probs(self, audio: np.ndarray) -> np.ndarray:
        state = np.zeros((2, 1, 128), dtype=np.float32)
        ctx = np.zeros((1, 64), dtype=np.float32)
        sr = np.array(SR, dtype=np.int64)
        n = len(audio) // 512
        out = np.empty(n, dtype=np.float32)
        for i in range(n):
            x = np.concatenate([ctx, audio[i * 512:(i + 1) * 512][None, :]], axis=1)
            p, state = self.sess.run(None, {"input": x, "state": state, "sr": sr})
            out[i] = p.reshape(-1)[0]
            ctx = x[:, -64:]
        return out

    def segments(self, audio: np.ndarray, threshold=0.5, min_speech_ms=250, min_silence_ms=100, pad_ms=30):
        """Simplified silero get_speech_timestamps: hysteresis (threshold, threshold - 0.15), pad 30 ms."""
        probs = self.probs(audio)
        neg = max(threshold - 0.15, 0.01)
        segs, start, last = [], None, 0
        for i, p in enumerate(probs):
            pos = i * 512
            if p >= threshold:
                if start is None:
                    start = pos
                last = pos + 512
            elif start is not None and p < neg and pos - last >= min_silence_ms * SR / 1000:
                segs.append([start, last])
                start = None
        if start is not None:
            segs.append([start, last])
        segs = [s for s in segs if s[1] - s[0] >= min_speech_ms * SR / 1000]
        pad = int(pad_ms * SR / 1000)
        return [[max(0, s - pad), min(len(audio), e + pad)] for s, e in segs]


@dataclass
class Speech:
    audio: np.ndarray            # the speech parts, joined (what Whisper sees)
    speech_s: float
    segments: list
    snr_db: float | None         # speech against non-speech energy; logged, not a gate in v1 (VOICE.md 4.2)


def snr_db(audio: np.ndarray, segs: list) -> float | None:
    if not segs:
        return None
    mask = np.zeros(len(audio), dtype=bool)
    for s, e in segs:
        mask[s:e] = True
    if mask.all() or not mask.any():
        return None
    sp = float(np.mean(audio[mask] ** 2))
    ns = float(np.mean(audio[~mask] ** 2))
    if sp <= 0:
        return None
    return round(10 * math.log10(sp / max(ns, 1e-10)), 1)


class VAD:
    """One lazily loaded Silero session for the process (2.2 MB, loads in milliseconds)."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self._vad: SileroVAD | None = None
        self._lock = threading.Lock()

    @property
    def available(self) -> bool:
        return self._vad is not None or self.path.exists()

    def _get(self) -> SileroVAD:
        if self._vad is None:
            with self._lock:
                if self._vad is None:
                    self._vad = SileroVAD(self.path)
        return self._vad

    def speech(self, audio: np.ndarray) -> Speech:
        segs = self._get().segments(audio)
        joined = np.concatenate([audio[s:e] for s, e in segs]) if segs else audio[:0]
        return Speech(joined.astype(np.float32, copy=False), len(joined) / SR, segs, snr_db(audio, segs))
