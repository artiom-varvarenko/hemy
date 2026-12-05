"""Read every number of the video from the results files, at shoot time. Never writes a value by hand.

    python3 -I pitch/video/tools/numbers.py OUT.json

Sources (read only): pitch/data/results.json (the merge, which also holds 'checks') and pitch/data/results/*.json
(section files). A section file whose generated_at is newer than the merge's copy of that section replaces it.
Output: {"read_at", "sources": {...}, "facts": {name: {"state": "ok"|"pending", "k", "n", "text", "words", "pct",
"label", "facts", "path"}}}
"""
from __future__ import annotations

import datetime
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VIDEO = os.path.dirname(HERE)
HEMY = os.path.dirname(os.path.dirname(VIDEO))
MERGED = os.path.join(HEMY, "pitch", "data", "results.json")
SECTIONS = os.path.join(HEMY, "pitch", "data", "results")


def load() -> tuple[dict, dict]:
    data: dict = {}
    src: dict = {}
    if os.path.exists(MERGED):
        try:
            with open(MERGED, encoding="utf-8") as fh:
                m = json.load(fh)
            for k, v in m.items():
                data[k] = v
                src[k] = "pitch/data/results.json"
        except Exception as e:  # noqa: BLE001  being written right now
            print(f"numbers: could not read the merge: {e}", file=sys.stderr)
    for f in sorted(glob.glob(os.path.join(SECTIONS, "*.json"))):
        try:
            with open(f, encoding="utf-8") as fh:
                d = json.load(fh)
        except Exception as e:  # noqa: BLE001
            print(f"numbers: skipped {os.path.basename(f)}: {e}", file=sys.stderr)
            continue
        if not isinstance(d, dict):
            continue
        name = d.get("section") if isinstance(d.get("section"), str) else os.path.splitext(os.path.basename(f))[0]
        old = data.get(name)
        if not isinstance(old, dict) or str(d.get("generated_at", "")) > str(old.get("generated_at", "")):
            data[name] = d
            src[name] = "pitch/data/results/" + os.path.basename(f)
    return data, src


def walk(data: dict, path: str):
    cur = data
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def fmt_int(x: int) -> str:
    return f"{x:,}"


def fmt_pct(k: int, n: int) -> str:
    r = 100.0 * k / n
    if r == 0:
        return "0%"
    if r < 1:
        return f"{r:.2f}%".replace("0.", "0.", 1)
    if r < 10:
        return f"{r:.1f}%"
    return f"{r:.0f}%"


def bar_pct(b) -> str:
    """A bar stored as ">= 0.85" (fixed before the test) -> "85%"; "" when there is none."""
    import re
    m = re.search(r"([0-9]*\.?[0-9]+)", str(b or ""))
    if not m:
        return ""
    x = float(m.group(1))
    x = x * 100 if x <= 1 else x
    return f"{x:.0f}%"


def setting_of(data: dict) -> dict:
    """The setting the simulated rates were measured in (the headline column sat_headline.py installed last), in
    plain words for the measured card: EVAL 'must not' 2 asks for the column next to every simulated rate."""
    col = walk(data, "compare.metrics.headline_column") or (walk(data, "simulation.measured_setting.column"))
    env = walk(data, f"compare.metrics.columns.{col}.settings") if col else None
    env = env or walk(data, "simulation.measured_setting.env") or {}
    if not col:
        return {"column": "", "words": ""}
    q = str(env.get("HEMY_EXTRA_QUESTIONS", ""))
    words = "six questions at most" if q == "0" else (f"up to {6 + int(q)} questions" if q.isdigit() else "")
    if str(env.get("HEMY_KEY_NEEDS_STAY_FACT", "")).lower() == "on":
        words += (", " if words else "") + "every key needs one right answer about the stay"
    return {"column": str(col), "words": words, "env": env}


def main(out: str) -> int:
    with open(os.path.join(VIDEO, "facts.json"), encoding="utf-8") as fh:
        spec = json.load(fh)["facts"]
    data, src = load()
    facts = {}
    for name, f in spec.items():
        row = {"state": "pending", "label": f.get("label", ""), "facts": f.get("facts", ""), "text": "pending",
               "words": "pending", "pct": "pending"}
        for p in f["paths"]:
            v = walk(data, p)
            if isinstance(v, dict) and isinstance(v.get("k"), int) and isinstance(v.get("n"), int) and v["n"] > 0:
                k, n = v["k"], v["n"]
                row.update(state="ok", k=k, n=n, path=p, source=src.get(p.split(".")[0], "?"),
                           text=f"{fmt_int(k)} of {fmt_int(n)}", words=("none" if k == 0 else f"{fmt_int(k)} of {fmt_int(n)}"),
                           pct=fmt_pct(k, n), miss=f"{fmt_int(n - k)} of {fmt_int(n)}",
                           bound=(f"below {100 * v['hi']:.1f}%" if k == 0 and isinstance(v.get("hi"), (int, float)) else ""),
                           nf=fmt_int(n), kf=fmt_int(k), bar=bar_pct(v.get("bar")),
                           hi=v.get("hi"), lo=v.get("lo"))
                break
        facts[name] = row
    res = {"read_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "sources": src, "facts": facts,
           "setting": setting_of(data)}
    tmp = out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, out)
    pend = [k for k, v in facts.items() if v["state"] != "ok"]
    print(f"numbers: {len(facts) - len(pend)} read, {len(pend)} pending ({', '.join(pend) or 'none'})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
