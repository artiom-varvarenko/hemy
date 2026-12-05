#!/usr/bin/env bash
# Put the eval results where the stage deck can read them. The backend serves only src/web/ (as /static/), so the deck
# reads its own copy: src/web/stage/data/results.json.
#   - pitch/data/results.json exists (src/tools/eval/merge_results.py): it is copied as it is.
#   - otherwise the section files pitch/data/results/*.json are merged as they are, keyed by their "section" name
#     ({"<section>": <file>, ...}), so ctx.get('alone_vs_code.metrics...') works now and after the real merge.
# Values are never edited here. Run it again whenever the eval roles write new results (R in the deck re-reads the copy).
set -euo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
HEMY=$(cd "$HERE/../.." && pwd)
SRC="$HEMY/pitch/data/results.json"
DIR="$HEMY/pitch/data/results"
DST="$HEMY/src/web/stage/data/results.json"
mkdir -p "$(dirname "$DST")"
if [ -f "$SRC" ]; then
  cp "$SRC" "$DST.tmp" && mv "$DST.tmp" "$DST"
  echo "results: copied pitch/data/results.json -> src/web/stage/data/results.json"
else
  python3 -I - "$DIR" "$DST" <<'PY'
import datetime, glob, json, os, sys
src, dst = sys.argv[1], sys.argv[2]
out = {
    "generated_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
    "merged_by": "pitch/tools/sync_results.sh: pitch/data/results.json not found, so the section files are merged as they are",
    "sections": [],
}
for f in sorted(glob.glob(os.path.join(src, "*.json"))):
    try:
        with open(f, encoding="utf-8") as fh:
            d = json.load(fh)
    except Exception as e:  # a file being written right now: keep the others
        print("results: skipped", os.path.basename(f), "-", e, file=sys.stderr)
        continue
    name = d.get("section") if isinstance(d, dict) and isinstance(d.get("section"), str) else os.path.splitext(os.path.basename(f))[0]
    out[name] = d
    out["sections"].append(name)
tmp = dst + ".tmp"
with open(tmp, "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False)
os.replace(tmp, dst)
print("results: merged", ", ".join(out["sections"]) or "nothing", "-> src/web/stage/data/results.json")
PY
fi
