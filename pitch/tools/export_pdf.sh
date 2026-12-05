#!/usr/bin/env bash
# Export the stage deck to PDF: every slide in its static print state, one 1920 x 1080 px page each (index.html?print=1).
# Usage: pitch/tools/export_pdf.sh [out.pdf] [stage-url]
#   out.pdf     default pitch/hemy-deck.pdf
#   stage-url   default: a plain static server started here for the export (no backend, the deck's replay/simulation
#               states). Give http://127.0.0.1:8000/static/stage/ to print from the running backend instead.
# Env: CHROME=/path/to/chromium, BUDGET_MS (virtual time the page gets before printing, default 20000).
set -euo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
PITCH=$(cd "$HERE/.." && pwd)
HEMY=$(cd "$PITCH/.." && pwd)
OUT=$(realpath -m "${1:-$PITCH/hemy-deck.pdf}")
URL=${2:-}
CHROME=${CHROME:-$(command -v chromium || command -v chromium-browser || command -v google-chrome-stable || command -v google-chrome || true)}
[ -n "$CHROME" ] || { echo "no chromium found (set CHROME=...)" >&2; exit 1; }
"$HERE/sync_results.sh" >/dev/null || echo "warning: results sync failed; the deck prints the copy it has" >&2
PID=""; ROOT=""
cleanup() {
  if [ -n "$PID" ]; then kill "$PID" 2>/dev/null || true; fi
  if [ -n "$ROOT" ]; then rm -f "$ROOT/static"; rmdir "$ROOT" 2>/dev/null || true; fi
}
trap cleanup EXIT
if [ -z "$URL" ]; then
  PORT=$(python3 -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1]); s.close()')
  ROOT=$(mktemp -d "${TMPDIR:-/tmp}/hemy-stage.XXXXXX")
  ln -s "$HEMY/src/web" "$ROOT/static"
  python3 -m http.server "$PORT" --bind 127.0.0.1 --directory "$ROOT" >/dev/null 2>&1 &
  PID=$!
  URL="http://127.0.0.1:$PORT/static/stage/"
  for _ in $(seq 1 60); do curl -fsS -o /dev/null "$URL" 2>/dev/null && break; sleep 0.1; done
fi
case "$URL" in *.html) PAGE="$URL" ;; *) PAGE="${URL%/}/index.html" ;; esac
mkdir -p "$(dirname "$OUT")"
rm -f "$OUT"
# virtual time stands still while a request is open, so a slide that keeps a connection open in print mode would hang
# the export: the timeout ends it (the print states must not stream, poll or embed live pages)
timeout "${TIMEOUT_S:-120}" "$CHROME" --headless=new --no-sandbox --disable-gpu --hide-scrollbars --no-pdf-header-footer \
  --run-all-compositor-stages-before-draw --virtual-time-budget="${BUDGET_MS:-20000}" \
  --print-to-pdf="$OUT" "$PAGE?print=1" >/dev/null 2>&1 || echo "warning: chromium ended with an error or the timeout" >&2
[ -s "$OUT" ] || { echo "export failed: no PDF at $OUT" >&2; exit 1; }
PAGES=$(pdfinfo "$OUT" 2>/dev/null | awk '/^Pages:/ {print $2}')
SIZE=$(pdfinfo "$OUT" 2>/dev/null | awk -F': *' '/^Page size:/ {print $2}')
echo "$OUT: ${PAGES:-?} pages, ${SIZE:-size unknown}"
if [ -n "${PAGES:-}" ] && [ "$PAGES" -gt 10 ]; then echo "warning: more than 10 pages (the submission allows 10)" >&2; fi
