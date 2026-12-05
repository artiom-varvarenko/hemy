#!/usr/bin/env bash
# Put the evaluation's results where the guided deck (src/web/guide) reads them. Values are never edited here.
#   src/web/guide/data/results.json      this morning's numbers: pitch/data/results.json (the evaluation's merge), with
#                                        every section file in pitch/data/results/ that is newer than the merge laid over
#                                        it, keyed by its "section" name (so a section re-measured after the last merge
#                                        shows at once; after the evaluation's final merge nothing is laid over)
#   src/web/guide/data/results-fri.json  Friday evening's merge (pitch/data/results-fri-evening/results.json.merged),
#                                        for the graphs that put Friday's build beside this morning's
#   src/web/guide/data/sync.json         when and from what
# Run it again whenever the evaluation writes new results; R in the deck reads them again. After the 12:00 freeze:
#   pitch/tools/guide_sync.sh && pitch/tools/guide_export_pdf.sh
set -euo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
HEMY=$(cd "$HERE/../.." && pwd)
python3 -I - "$HEMY" <<'PY'
import datetime, glob, json, os, sys
hemy = sys.argv[1]
merged = os.path.join(hemy, "pitch/data/results.json")
secdir = os.path.join(hemy, "pitch/data/results")
fri = os.path.join(hemy, "pitch/data/results-fri-evening/results.json.merged")
out_dir = os.path.join(hemy, "src/web/guide/data")
os.makedirs(out_dir, exist_ok=True)

def load(p):
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)

def write(p, obj):
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False)
    os.replace(tmp, p)

base, base_t = {}, 0.0
if os.path.exists(merged):
    base = load(merged)
    base_t = os.path.getmtime(merged)
laid = []
for f in sorted(glob.glob(os.path.join(secdir, "*.json"))):
    if os.path.getmtime(f) <= base_t:
        continue
    try:
        d = load(f)
    except Exception as e:  # a file being written right now: keep the merge's copy
        print("guide_sync: skipped", os.path.basename(f), "-", e, file=sys.stderr)
        continue
    name = d.get("section") if isinstance(d, dict) and isinstance(d.get("section"), str) else os.path.splitext(os.path.basename(f))[0]
    base[name] = d
    laid.append(name)
now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
base.setdefault("generated_at", now)
base["guide_sync"] = {"at": now, "merge": "pitch/data/results.json" if base_t else None,
                      "merge_generated_at": base.get("generated_at"), "laid_over_from_section_files": laid}
write(os.path.join(out_dir, "results.json"), base)
info = {"at": now, "laid_over": laid, "friday": None}
if os.path.exists(fri):
    f = load(fri)
    write(os.path.join(out_dir, "results-fri.json"), f)
    info["friday"] = f.get("generated_at")
write(os.path.join(out_dir, "sync.json"), info)
print("guide_sync: results.json (merge of %s%s), results-fri.json (%s)" % (
    base.get("generated_at"), "; newer section files: " + ", ".join(laid) if laid else "", info["friday"]))
PY
