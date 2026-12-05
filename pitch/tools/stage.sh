#!/usr/bin/env bash
# One command to present: brings the deck's data up to date and opens it.
#   1. results.json (sync_results.sh), the engine's rules (sync_engine.py), the script cues (sync_script.py),
#      slide 4's language cases (sync_stage_cases.py), slide 3's recorded run for V (sync_stage_run.sh)
#   2. if the backend answers on 127.0.0.1:8000, the deck is opened there (live: the slides follow the robot);
#      otherwise a stage server without backend starts on PORT (default 8047) and the deck plays its recordings
#   3. Chrome/Chromium opens the deck in a new window (OPEN=0 to skip). Then: F for full screen, N for the presenter view.
# Usage: pitch/tools/stage.sh [port]        Env: BACKEND (default http://127.0.0.1:8000), OPEN=0, SLIDE=3
set -uo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
PORT=${1:-8047}
BACKEND=${BACKEND:-http://127.0.0.1:8000}
"$HERE/sync_results.sh" || echo "warning: results sync failed; the deck uses the copy it has" >&2
python3 -I "$HERE/sync_engine.py" || echo "warning: engine rules not read; slide 6 uses Friday's values" >&2
python3 -I "$HERE/sync_script.py" || echo "warning: script cues not made; the presenter view shows the slide notes only" >&2
python3 -I "$HERE/sync_stage_cases.py" || echo "warning: language cases not made; slide 4 uses the copy it has" >&2
"$HERE/sync_stage_run.sh" || echo "warning: recorded run not copied; slide 3's V plays the Friday screens" >&2
PID=""
if curl -fsS -m 2 "$BACKEND/api/health" 2>/dev/null | grep -q '"ok": *true'; then
  URL="$BACKEND/static/stage/index.html"
  echo "Backend answers: live deck at $URL"
else
  URL="http://127.0.0.1:$PORT/static/stage/index.html"
  python3 -I "$HERE/stage_server.py" "$PORT" &
  PID=$!
  trap 'kill $PID 2>/dev/null' EXIT INT TERM
  for _ in $(seq 1 50); do curl -fsS -o /dev/null "$URL" 2>/dev/null && break; sleep 0.1; done
  echo "No backend: deck with its recordings at $URL"
fi
[ -n "${SLIDE:-}" ] && URL="$URL#$SLIDE"
if [ "${OPEN:-1}" != "0" ]; then
  B=$(command -v chromium || command -v google-chrome-stable || command -v google-chrome || command -v chromium-browser || true)
  if [ -n "$B" ]; then "$B" --new-window "$URL" >/dev/null 2>&1 & else xdg-open "$URL" >/dev/null 2>&1 & fi
fi
echo "Keys: F full screen · N presenter view · O overview · M reduced motion · B black · End = jump to the close"
if [ -n "$PID" ]; then echo "Ctrl+C stops the stage server."; wait "$PID"; fi
