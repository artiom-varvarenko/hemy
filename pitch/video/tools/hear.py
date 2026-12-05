"""What does a voice really say? Transcribe sound files with the hotel's own speech model (faster-whisper
large-v3-turbo, on this machine's CPU, from ~/models/hemy-voice). Used to check names ("Hemy", "Apertus") and to
compare the film's soundtrack with its captions.

    .venv/bin/python -I pitch/video/tools/hear.py FILE [FILE ...]          # one line per file
    .venv/bin/python -I pitch/video/tools/hear.py --json OUT.json FILE     # with word timings

Needs about 1.5 GiB; waits while less than 4 GiB are available.
"""
from __future__ import annotations

import json
import os
import sys
import time

MODEL = os.path.expanduser("~/models/hemy-voice/faster-whisper-large-v3-turbo")
_M = None


def mem_ok() -> None:
    for _ in range(5):
        kb = int(next(l for l in open("/proc/meminfo") if l.startswith("MemAvailable")).split()[1])
        if kb >= 4 * 1024 * 1024:
            return
        print(f"hear: only {kb // 1024} MiB available; waiting a minute", file=sys.stderr)
        time.sleep(60)


def model():
    global _M
    if _M is None:
        mem_ok()
        from faster_whisper import WhisperModel
        _M = WhisperModel(MODEL, device="cpu", compute_type="int8", cpu_threads=4, num_workers=1)
    return _M


def pcm16k(path: str):
    """ffmpeg -> float32 mono 16 kHz (faster-whisper's own decoder does not match the installed PyAV)."""
    import subprocess
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def hear(path: str, words: bool = False, prompt: str | None = None) -> dict:
    segs, _info = model().transcribe(pcm16k(path), language="en", beam_size=5, word_timestamps=words, vad_filter=False,
                                     initial_prompt=prompt, condition_on_previous_text=False)
    out = {"text": "", "segments": []}
    for s in segs:
        row = {"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()}
        if words and s.words:
            row["words"] = [{"w": w.word.strip(), "start": round(w.start, 2), "end": round(w.end, 2)} for w in s.words]
        out["segments"].append(row)
    out["text"] = " ".join(r["text"] for r in out["segments"]).strip()
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "--json":
        out, f = a[1], a[2]
        r = hear(f, words=True)
        json.dump(r, open(out, "w"), indent=1, ensure_ascii=False)
        print(r["text"])
    else:
        for f in a:
            print(f"{os.path.basename(f)}\t{hear(f)['text']}")
