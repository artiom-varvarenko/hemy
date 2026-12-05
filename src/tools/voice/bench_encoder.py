#!/usr/bin/env python3
"""Micro-benchmark: one Whisper large-v3-turbo encoder pass (+ language step) on the CPU with CTranslate2.

The encoder always sees a 30 s window, so its cost does not depend on how long the guest spoke; it dominates both
language ID and transcription. This script times it under different settings (threads, compute type, and the
environment variables OMP_WAIT_POLICY / CT2_USE_MKL that change CTranslate2's behaviour on AMD CPUs). It also tries
the encoder on unpadded short features (no 30 s window) to show why that shortcut is not used: it is faster but the
language step then goes wrong.

Run from hemy/ (one line per setting):
  .venv/bin/python -I src/tools/voice/bench_encoder.py 8 int8 src/data/eval/voice/audio/fleurs/de_de/10004059102127011984.wav 3
  OMP_WAIT_POLICY=PASSIVE .venv/bin/python -I src/tools/voice/bench_encoder.py 8 int8 <wav> 3
  CT2_USE_MKL=1 .venv/bin/python -I src/tools/voice/bench_encoder.py 8 int8 <wav> 3
Arguments: threads compute_type wav [repeats]. Prints one JSON line.
"""
import json
import os
import statistics
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf
from faster_whisper import WhisperModel
from faster_whisper.audio import pad_or_trim

MODEL = Path(os.environ.get("HEMY_VOICE_MODELS", Path.home() / "models" / "hemy-voice")) / "faster-whisper-large-v3-turbo"

threads, ctype, wav = int(sys.argv[1]), sys.argv[2], sys.argv[3]
n = int(sys.argv[4]) if len(sys.argv) > 4 else 4
a, sr = sf.read(wav, dtype="float32")
# the first 3 s of speech (Silero VAD, as in bench.py). Until 20:05 on 4 Dec this was a[1 s:4 s], which for the clip
# used here is silence (speech starts at 4.2 s): the timings are unaffected, the labels of those runs are not speech.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench  # noqa: E402
segs = bench.SileroVAD(bench.MODELS / "silero-vad-v6.3" / "silero_vad.onnx").segments(a)
a = np.concatenate([a[s0:e0] for s0, e0 in segs])[: sr * 3]
t0 = time.perf_counter()
m = WhisperModel(str(MODEL), device="cpu", compute_type=ctype, cpu_threads=threads)
load = time.perf_counter() - t0
f = pad_or_trim(m.feature_extractor(a))
m.model.detect_language(m.encode(f))  # warm-up
enc, det, res = [], [], None
for _ in range(n):
    t1 = time.perf_counter()
    e = m.encode(f)
    t2 = time.perf_counter()
    res = m.model.detect_language(e)
    t3 = time.perf_counter()
    enc.append(t2 - t1)
    det.append(t3 - t2)
try:
    fs = m.feature_extractor(a)  # about 300 frames instead of 3000: not what Whisper was trained on
    t1 = time.perf_counter()
    r = m.model.detect_language(m.encode(fs))
    short = {"seconds": round(time.perf_counter() - t1, 3), "top": r[0][0][0], "p": round(r[0][0][1], 3)}
except Exception as ex:  # noqa: BLE001
    short = {"error": str(ex)[:160]}
full = res[0][0]  # label of the normal (padded to 30 s) pass, from the last timed run
print(json.dumps({
    "threads": threads, "compute_type": ctype,
    "env": {k: os.environ.get(k) for k in ("OMP_WAIT_POLICY", "CT2_USE_MKL", "CT2_FORCE_CPU_ISA")},
    "load_s": round(load, 2), "encoder_median_s": round(statistics.median(enc), 3),
    "encoder_all_s": [round(x, 2) for x in enc], "language_step_median_s": round(statistics.median(det), 3),
    "padded_30s_top": [full[0], round(full[1], 3)], "unpadded_short_features": short,
    "loadavg": Path("/proc/loadavg").read_text().split()[:3],
    "rss_mib": round(int(next(l for l in Path("/proc/self/status").read_text().splitlines()
                              if l.startswith("VmHWM")).split()[1]) / 1024),
}))
