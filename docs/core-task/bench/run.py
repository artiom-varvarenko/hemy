#!/usr/bin/env python3
"""Run a JSON-lines set through the open-answer reader (Apertus) and the code-only baseline.

  python3 run.py <set.jsonl> [--name NAME] [--limit N]

Rows: {"id", "kind", "lang", "class", "truth": [...], "text", "note"}. The list for each kind is read from the
product's catalogue (hemy/src/hotel/catalog.yaml, read only). Seed 7. One model call at a time.
Writes runs/<NAME>/rows.jsonl (one line per case: raw model text, reading, verdict, milliseconds, for both the
reader and the baseline) and runs/<NAME>/meta.json. Resumable: cases already in rows.jsonl are skipped.
Model server: READER_BASE_URL (default http://127.0.0.1:18091/v1 = the Mac Studio through the ssh tunnel).
Then run analyse.py on the run folder (run.py calls it at the end).
"""
import argparse
import datetime as dt
import hashlib
import json
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import baseline as B  # noqa: E402
import prompts as P  # noqa: E402
import reader as R  # noqa: E402

CATALOG = HERE.parents[2] / "src" / "hotel" / "catalog.yaml"
KINDS = ("bar", "minibar", "restaurant", "room_service", "request_kinds", "special_requests")
SEED = 7


def load_catalog(path: Path) -> dict:
    """Tiny reader for the catalogue's 'key:' + '  - item' blocks (standard library only)."""
    out, cur = {}, None
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^([A-Za-z_]+):\s*(#.*)?$", line)
        if m:
            cur = m.group(1)
            out[cur] = []
            continue
        m = re.match(r"^\s+-\s+(.*?)\s*(#.*)?$", line)
        if m and cur:
            v = m.group(1).strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                v = v[1:-1]
            out[cur].append(v)
    return {k: out[k] for k in KINDS}


def sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("set", type=Path)
    ap.add_argument("--name", default=None)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    cat = load_catalog(CATALOG)
    rows = [json.loads(x) for x in a.set.read_text(encoding="utf-8").splitlines() if x.strip()]
    if a.limit:
        rows = rows[:a.limit]
    name = a.name or a.set.stem
    out = HERE / "runs" / name
    out.mkdir(parents=True, exist_ok=True)
    done = set()
    rows_f = out / "rows.jsonl"
    if rows_f.exists():
        for x in rows_f.read_text(encoding="utf-8").splitlines():
            if x.strip():
                done.add(json.loads(x)["id"])
    try:
        with urllib.request.urlopen(R.BASE.rsplit("/v1", 1)[0] + "/health", timeout=5) as r:
            health = r.read().decode()[:200]
    except Exception as e:  # noqa: BLE001
        sys.exit(f"Model server at {R.BASE} does not answer ({e}). Open the tunnel: "
                 "ssh -f -N -o ExitOnForwardFailure=yes -L 18091:127.0.0.1:18091 mac-studio")
    meta = {
        "set": str(a.set.resolve()), "set_sha256": sha_file(a.set), "n_rows": len(rows), "seed": SEED,
        "base": R.BASE, "model": R.MODEL, "prompt_version": P.PROMPT_VERSION, "health": health,
        "settings": {"ORDERINGS": R.ORDERINGS, "CONF_BAR": R.CONF_BAR, "EXACT_LIST_RULE": R.EXACT_LIST_RULE, "CATEGORY_EXACT_RULE": getattr(R, "CATEGORY_EXACT_RULE", None), "MAX_TEXT": R.MAX_TEXT,
                     "MAX_TOKENS": R.MAX_TOKENS},
        "sha256": {f: sha_file(HERE / f) for f in ("prompts.py", "reader.py", "baseline.py", "run.py", "analyse.py")
                   if (HERE / f).exists()},
        "catalog_sha256": sha_file(CATALOG), "list_sizes": {k: len(v) for k, v in cat.items()},
        "started": dt.datetime.now().isoformat(timespec="seconds"),
    }
    (out / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    t_start = time.time()
    n_new = 0
    with rows_f.open("a", encoding="utf-8") as f:
        for i, row in enumerate(rows):
            if row["id"] in done:
                continue
            kind = row["kind"]
            entries = cat[kind]
            truth = row.get("truth") or []
            bad_truth = [t for t in truth if t not in entries]
            info = {}
            reading = R.read_open_answer(kind, entries, row["text"], row.get("lang") or "", seed=SEED, info=info)
            b_reading = B.read_open_answer(kind, entries, row["text"], row.get("lang") or "")
            rec = {
                "id": row["id"], "class": row["class"], "kind": kind, "lang": row.get("lang"),
                "truth": truth, "text": row["text"], "note": row.get("note", ""),
                "list_size": len(entries), "truth_not_in_list": bad_truth,
                "raw": [c["raw"] for c in info.get("calls", [])],
                "reader": {"reading": reading, "verdict": R.verdict(reading, truth), "valid": R.valid_reading(reading, entries),
                           "path": info.get("path"), "notes": info.get("notes"), "ms": info.get("ms_total"),
                           "calls": info.get("calls")},
                "baseline": {"reading": b_reading, "verdict": R.verdict(b_reading, truth),
                             "valid": R.valid_reading(b_reading, entries)},
            }
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            n_new += 1
            if n_new % 20 == 0:
                print(f"[run] {n_new} new cases ({len(done) + n_new}/{len(rows)}), {time.time() - t_start:.0f}s",
                      file=sys.stderr)
    meta["finished"] = dt.datetime.now().isoformat(timespec="seconds")
    (out / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"[run] done: {n_new} new cases in {time.time() - t_start:.0f}s -> {out}", file=sys.stderr)
    subprocess.run([sys.executable, str(HERE / "analyse.py"), str(out)], check=False)


if __name__ == "__main__":
    main()
