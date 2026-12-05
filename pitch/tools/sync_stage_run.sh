#!/usr/bin/env bash
# Copy the video builder's newest recorded run into the stage deck, for slide 3's V (the fallback when the live demo
# fails). Source: pitch/video/clips/lena.webm and lena.json (made by pitch/video/make.sh). Target:
# src/web/stage/assets/demo-run/run.webm and run.json (ignored by git; this script makes them again).
# Without the clip, slide 3's V plays the Friday 19:44 screens (assets/demo-how) as before.
# Usage: pitch/tools/sync_stage_run.sh [clip name, default lena]     (fix pass, Sat 5 Dec 2026)
set -euo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
HEMY=$(dirname "$(dirname "$HERE")")
CLIP=${1:-lena}
SRC="$HEMY/pitch/video/clips"
DST="$HEMY/src/web/stage/assets/demo-run"
if [ ! -s "$SRC/$CLIP.webm" ] || [ ! -s "$SRC/$CLIP.json" ]; then
  echo "no recorded run at $SRC/$CLIP.webm: slide 3's V plays the Friday screens" >&2
  rm -f "$DST/run.webm" "$DST/run.json"
  exit 0
fi
if ! python3 -I -c 'import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if d.get("ok") else 1)' "$SRC/$CLIP.json"; then
  echo "the recorded run $CLIP is not marked ok: slide 3's V plays the Friday screens" >&2
  rm -f "$DST/run.webm" "$DST/run.json"
  exit 0
fi
mkdir -p "$DST"
printf '*\n!.gitignore\n' > "$DST/.gitignore"
cp -f "$SRC/$CLIP.webm" "$DST/run.webm.tmp" && mv -f "$DST/run.webm.tmp" "$DST/run.webm"
cp -f "$SRC/$CLIP.json" "$DST/run.json"
python3 -I -c 'import json,sys; d=json.load(open(sys.argv[1])); print("V: recorded run", d.get("clip"), d.get("variant"), "shot", d.get("shot_at"), "outcome", d.get("outcome"))' "$DST/run.json"
