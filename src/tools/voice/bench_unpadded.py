#!/usr/bin/env python3
"""Can the CPU skip the 30 s window? Language ID on unpadded short features vs the normal padded pass.

The Whisper encoder always processes a 30 s window (3,000 log-Mel frames), so its cost is the same for 1 s and for
25 s of speech; on this laptop's CPU that is 2-6 s per pass. CTranslate2 also accepts shorter features (for 2 s of
speech, about 200 frames), which makes the pass roughly ten times cheaper, but Whisper was trained on 30 s windows.
This script measures what that does to the language label: for every clip of the CPU sweep (bench_clips.jsonl, the
padded results) it cuts the same Silero VAD crops (1, 2, 3 s of speech) and runs the language step on the unpadded
features, timing each pass. Output: one JSON line per clip (--out-jsonl) and a summary printed as Markdown.

Run from hemy/ (python -I: the audio is downloaded data):
  OMP_WAIT_POLICY=PASSIVE .venv/bin/python -I src/tools/voice/bench_unpadded.py --threads 8
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--padded", default=str(bench.DATA / "bench_clips.jsonl"), help="CPU sweep records (padded)")
    ap.add_argument("--lengths", default="1,2,3")
    ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--out-jsonl", default=str(bench.DATA / "bench_unpadded_clips.jsonl"))
    a = ap.parse_args()
    import soundfile as sf
    from faster_whisper import WhisperModel

    padded = [json.loads(x) for x in Path(a.padded).read_text().splitlines() if x.strip()]
    man = {r["id"]: r for r in (json.loads(x) for x in (bench.DATA / "manifest.jsonl").read_text().splitlines() if x.strip())}
    vad = bench.SileroVAD(bench.MODELS / "silero-vad-v6.3" / "silero_vad.onnx")
    m = WhisperModel(str(bench.MODELS / "faster-whisper-large-v3-turbo"), device="cpu", compute_type="int8",
                     cpu_threads=a.threads, num_workers=1)
    m.model.detect_language(m.encode(m.feature_extractor(np.zeros(bench.SR, dtype=np.float32))))  # warm-up
    lengths = a.lengths.split(",")
    out = []
    t_start = time.perf_counter()
    for r in padded:
        audio, _ = sf.read(str(bench.DATA / man[r["id"]]["path"]), dtype="float32", always_2d=True)
        audio = audio.mean(axis=1)
        segs = vad.segments(audio)
        speech = np.concatenate([audio[s:e] for s, e in segs]) if segs else audio[:0]
        rec = {"id": r["id"], "set": r["set"], "lang": r["lang"], "lid": {}}
        for L in lengths:
            k = f"{L}|feature"
            n = int(float(L) * bench.SR)
            if k not in r["lid"] or len(speech) < n:
                continue
            feats = m.feature_extractor(speech[:n])  # no pad_or_trim: about 100 frames per second of speech
            t0 = time.perf_counter()
            probs = m.model.detect_language(m.encode(feats))[0]
            ms = (time.perf_counter() - t0) * 1000
            top, p = probs[0][0][2:-2], probs[0][1]
            rec["lid"][f"{L}|none"] = {"top": top, "p": round(p, 4), "ms": round(ms, 1), "frames": int(feats.shape[-1]),
                                       "padded_top": r["lid"][k]["top"], "padded_p": r["lid"][k]["p"]}
        out.append(rec)
    Path(a.out_jsonl).write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in out))
    print(f"{len(out)} clips in {time.perf_counter() - t_start:.0f} s, load {bench.loadavg()}\n")
    print("| speech | unpadded right | padded right (same crops) | same label | unpadded pass ms, median |")
    print("|---|---|---|---|---|")
    for L in lengths:
        cs = [(x["lang"], x["lid"][f"{L}|none"]) for x in out if f"{L}|none" in x["lid"]]
        if not cs:
            continue
        ok_u = sum(c["top"] == t for t, c in cs)
        ok_p = sum(c["padded_top"] == t for t, c in cs)
        same = sum(c["top"] == c["padded_top"] for _, c in cs)
        med = statistics.median(c["ms"] for _, c in cs)
        print(f"| {L} s | {bench.pct(ok_u, len(cs))} | {bench.pct(ok_p, len(cs))} | {bench.pct(same, len(cs))} | {med:.0f} |")
    wrong = Counter(f"{t}->{c['top']}" for x in out for k, c in x["lid"].items() for t in [x["lang"]] if c["top"] != t)
    print("\nunpadded wrong labels:", ", ".join(f"{k} x{v}" for k, v in wrong.most_common()))


if __name__ == "__main__":
    main()
