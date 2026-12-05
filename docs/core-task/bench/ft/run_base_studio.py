#!/usr/bin/env python3
"""Machine-parity check: the BASE reader (no adapter) on the Mac Studio's 18091 over the blind set.

  READER_BASE_URL=http://127.0.0.1:18091/v1 python3 run_base_studio.py

Same loop and record format as the frozen run.py (it imports run.py's own load_catalog and the frozen reader,
baseline and prompts modules, and changes none of them), but it writes into ft/runs/base-studio-blind/ (closed side, see ft/runs/WALL.txt)
instead of bench/runs/, so nothing outside ft/ is touched. Resumable. One call at a time, seed 7.
Why: the official base blind run (bench/runs/blind) ran on the laptop (Vulkan); the tuned run ran on the Studio
(Metal). This run puts base and tuned on the same machine and build, so the paired comparison is not confounded
by the machine.
"""
import datetime as dt
import json
import subprocess
import sys
import time
from pathlib import Path

FT = Path(__file__).resolve().parent
BENCH = FT.parent
sys.path.insert(0, str(BENCH))
import baseline as B  # noqa: E402
import prompts as P  # noqa: E402
import reader as R  # noqa: E402
import run as RUN  # noqa: E402

assert R.BASE.endswith(":18091/v1"), R.BASE
SET = BENCH / "blind_set.jsonl"
import os
ONLY = os.environ.get("ONLY_IDS")  # optional file with one id per line: run only those rows
out = FT / "runs" / ("base-studio-subset" if ONLY else "base-studio-blind")
out.mkdir(parents=True, exist_ok=True)
cat = RUN.load_catalog(RUN.CATALOG)
rows = [json.loads(x) for x in SET.read_text(encoding="utf-8").splitlines() if x.strip()]
if ONLY:
    keep = set(Path(ONLY).read_text().split())
    rows = [r for r in rows if r["id"] in keep]
rows_f = out / "rows.jsonl"
done = set()
if rows_f.exists():
    done = {json.loads(x)["id"] for x in rows_f.read_text(encoding="utf-8").splitlines() if x.strip()}
meta = {"set": str(SET), "set_sha256": RUN.sha_file(SET), "n_rows": len(rows), "seed": RUN.SEED, "base": R.BASE,
        "model": R.MODEL, "prompt_version": P.PROMPT_VERSION,
        "settings": {"ORDERINGS": R.ORDERINGS, "CONF_BAR": R.CONF_BAR, "EXACT_LIST_RULE": R.EXACT_LIST_RULE,
                     "CATEGORY_EXACT_RULE": getattr(R, "CATEGORY_EXACT_RULE", None), "MAX_TEXT": R.MAX_TEXT,
                     "MAX_TOKENS": R.MAX_TOKENS},
        "sha256": {f: RUN.sha_file(BENCH / f) for f in ("prompts.py", "reader.py", "baseline.py", "run.py", "analyse.py")},
        "catalog_sha256": RUN.sha_file(RUN.CATALOG), "started": dt.datetime.now().isoformat(timespec="seconds"),
        "note": "machine-parity check, base model without adapter on the Mac Studio"}
(out / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
t0, n_new = time.time(), 0
with rows_f.open("a", encoding="utf-8") as f:
    for row in rows:
        if row["id"] in done:
            continue
        kind = row["kind"]
        entries = cat[kind]
        truth = row.get("truth") or []
        info = {}
        reading = R.read_open_answer(kind, entries, row["text"], row.get("lang") or "", seed=RUN.SEED, info=info)
        b_reading = B.read_open_answer(kind, entries, row["text"], row.get("lang") or "")
        rec = {"id": row["id"], "class": row["class"], "kind": kind, "lang": row.get("lang"), "truth": truth,
               "text": row["text"], "note": row.get("note", ""), "list_size": len(entries),
               "truth_not_in_list": [t for t in truth if t not in entries],
               "raw": [c["raw"] for c in info.get("calls", [])],
               "reader": {"reading": reading, "verdict": R.verdict(reading, truth),
                          "valid": R.valid_reading(reading, entries), "path": info.get("path"),
                          "notes": info.get("notes"), "ms": info.get("ms_total"), "calls": info.get("calls")},
               "baseline": {"reading": b_reading, "verdict": R.verdict(b_reading, truth),
                            "valid": R.valid_reading(b_reading, entries)}}
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        f.flush()
        n_new += 1
        if n_new % 20 == 0:
            print(f"[base-studio] {n_new} new ({len(done) + n_new}/{len(rows)}), {time.time() - t0:.0f}s", file=sys.stderr)
meta["finished"] = dt.datetime.now().isoformat(timespec="seconds")
(out / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
print(f"[base-studio] done: {n_new} new in {time.time() - t0:.0f}s -> {out}", file=sys.stderr)
subprocess.run([sys.executable, str(BENCH / "analyse.py"), str(out)], check=False, stdout=subprocess.DEVNULL)
