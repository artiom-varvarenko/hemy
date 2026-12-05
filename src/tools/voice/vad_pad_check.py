#!/usr/bin/env python3
"""Why the research role's ASGDTS probe and this benchmark disagree at 1 s (docs/voice/bench.md, section 6).

The research probe (docs/voice/research-swiss.md 2.3) cut "the first 1 s of speech" with faster-whisper's built-in VAD
at its default options, which pad every speech chunk by 400 ms; bench.py and bench_whispercpp.py pad by 30 ms. This
script (1) scores both runs on the clips they share, if the probe's per-clip files are given, and (2) measures how
much earlier the first speech chunk starts with the default options than with ours, i.e. how much of the probe's
1 s window was not speech. Only VAD runs here (a few seconds of CPU); no Whisper model is loaded.

Run from hemy/ (python -I: the audio is downloaded data):
  .venv/bin/python -I src/tools/voice/vad_pad_check.py [PROBE.jsonl ...]
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench  # noqa: E402


def main() -> None:
    from faster_whisper.vad import VadOptions, get_speech_timestamps

    man = {r["id"]: r for r in (json.loads(x) for x in (bench.DATA / "manifest.jsonl").read_text().splitlines() if x.strip())
           if r["set"] == "asgdts"}
    ours = {r["id"].split("/")[-1]: r for r in (json.loads(x) for x in
            (bench.DATA / "bench_lidpipe_asgdts_clips.jsonl").read_text().splitlines() if x.strip())}
    probe = {}
    for f in sys.argv[1:]:
        for r in (json.loads(x) for x in Path(f).read_text().splitlines() if x.strip()):
            if r.get("group") == "gsw":
                probe[(r["clip"].removesuffix(".flac"), str(r["dur"]))] = r
    clips = sorted({c for c, _ in probe if c in ours and all((c, d) in probe for d in ("1.0", "3.0", "full"))}) \
        if probe else sorted(ours)
    if probe:
        print(f"{len(clips)} clips in both runs (probe: faster-whisper int8 CPU; here: whisper.cpp FP16 iGPU, lid_probs)")
        for d, k in (("1.0", "1|wcpp"), ("3.0", "3|wcpp"), ("full", "full|wcpp")):
            o = [ours[c]["lid"].get(k) for c in clips]
            print(f"  {d:>4}: probe {sum(probe[(c, d)]['top1'] == 'de' for c in clips)}/{len(clips)} right, here "
                  f"{sum(x is not None and x['top'] == 'de' for x in o)}/{sum(x is not None for x in o)} right")
    vad = bench.SileroVAD(bench.MODELS / "silero-vad-v6.3" / "silero_vad.onnx")
    lead = []
    for c in clips:
        a, sr = sf.read(str(bench.DATA / man[ours[c]["id"]]["path"]), dtype="float32")
        fw, og = get_speech_timestamps(a, VadOptions()), vad.segments(a)
        if fw and og:
            lead.append((og[0][0] - fw[0]["start"]) / sr)
    print(f"faster-whisper default {VadOptions()}")
    print(f"first speech chunk starts earlier than with bench.py's VAD by: median {statistics.median(lead):.2f} s, "
          f"min {min(lead):.2f} s, max {max(lead):.2f} s ({len(lead)} clips)")


if __name__ == "__main__":
    main()
