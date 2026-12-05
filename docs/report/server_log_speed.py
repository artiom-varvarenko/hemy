#!/usr/bin/env python3
"""Token speeds from a llama-server log (report section 2, "Hardware and speed").

    python3 docs/report/server_log_speed.py ~/models/apertus/server.log

Reads every `print_timing` pair that llama-server writes per request and prints the median generation speed
(calls with at least 20 output tokens) and the median prompt speed (calls with at least 50 new prompt tokens).
Reads the log only; calls no model.
"""
import re
import statistics
import sys

RX = re.compile(r"(prompt eval|eval) time\s*=\s*([\d.]+) ms /\s*(\d+) tokens.*?([\d.]+) tokens per second")


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))]


def main(path):
    gen, prompt = [], []
    with open(path, errors="replace") as f:
        for line in f:
            m = RX.search(line)
            if m:
                n, tps = int(m.group(3)), float(m.group(4))
                (prompt if m.group(1) == "prompt eval" else gen).append((n, tps))
    g = [t for n, t in gen if n >= 20]
    p = [t for n, t in prompt if n >= 50]
    print(f"timed calls: {len(gen)}")
    if g:
        print(f"generation, calls with >= 20 output tokens: n={len(g)} median={statistics.median(g):.1f} tok/s "
              f"p10={pct(g, 0.1):.1f} p90={pct(g, 0.9):.1f}")
    if p:
        print(f"prompt, calls with >= 50 new prompt tokens: n={len(p)} median={statistics.median(p):.0f} tok/s "
              f"min={min(p):.0f} max={max(p):.0f}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "server.log")
