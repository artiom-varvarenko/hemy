#!/usr/bin/env bash
# Export the guided deck (src/web/guide) to PDF: every slide in its end state, Hemy and his bubble visible, one
# 1920 x 1080 px page each (index.html?print=1). At most 10 pages. Numbers not measured yet are left out, never shown
# as "pending" (the slides drop those rows in print).
# Usage: pitch/tools/guide_export_pdf.sh [out.pdf] [guide-url]
#   out.pdf     default src/web/guide/print/hemy-guided-deck.pdf
#   guide-url   default: a plain static server started here on port 8049 (no backend). Give
#               http://127.0.0.1:8048/static/guide/ to print from the preview instead.
# Env: CHROME=/path/to/chromium, BUDGET_MS (virtual time before printing, default 25000), TIMEOUT_S (default 150),
#      NO_SYNC=1 to print the results copy the guide already has (else pitch/tools/guide_sync.sh runs first).
# Memory rule of the team: it waits while MemAvailable is under 4 GiB (up to 5 minutes), then prints anyway.
set -euo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
PITCH=$(cd "$HERE/.." && pwd)
HEMY=$(cd "$PITCH/.." && pwd)
OUT=$(realpath -m "${1:-$HEMY/src/web/guide/print/hemy-guided-deck.pdf}")
URL=${2:-}
CHROME=${CHROME:-$(command -v chromium || command -v chromium-browser || command -v google-chrome-stable || command -v google-chrome || true)}
[ -n "$CHROME" ] || { echo "no chromium found (set CHROME=...)" >&2; exit 1; }
if [ -z "${NO_SYNC:-}" ]; then
  "$HERE/guide_sync.sh" >/dev/null || echo "warning: guide_sync.sh failed; the deck prints the copy it has" >&2
fi
for _ in $(seq 1 30); do
  AVAIL=$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo)
  [ "${AVAIL:-0}" -ge 4194304 ] && break
  echo "MemAvailable $((AVAIL / 1024)) MiB, under 4 GiB: waiting 10 s" >&2
  sleep 10
done
PID=""; ROOT=""
cleanup() {
  if [ -n "$PID" ]; then kill "$PID" 2>/dev/null || true; fi
  if [ -n "$ROOT" ]; then rm -f "$ROOT/static"; rmdir "$ROOT" 2>/dev/null || true; fi
}
trap cleanup EXIT
if [ -z "$URL" ]; then
  PORT=8049
  if ! python3 -c 'import socket,sys; s=socket.socket(); s.bind(("127.0.0.1", 8049)); s.close()' 2>/dev/null; then
    PORT=$(python3 -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1]); s.close()')
  fi
  ROOT=$(mktemp -d "${TMPDIR:-/tmp}/hemy-guide.XXXXXX")
  ln -s "$HEMY/src/web" "$ROOT/static"
  python3 -m http.server "$PORT" --bind 127.0.0.1 --directory "$ROOT" >/dev/null 2>&1 &
  PID=$!
  URL="http://127.0.0.1:$PORT/static/guide/"
  for _ in $(seq 1 60); do curl -fsS -o /dev/null "$URL" 2>/dev/null && break; sleep 0.1; done
fi
case "$URL" in *.html) PAGE="$URL" ;; *) PAGE="${URL%/}/index.html" ;; esac
mkdir -p "$(dirname "$OUT")"
rm -f "$OUT"
timeout "${TIMEOUT_S:-150}" "$CHROME" --headless=new --no-sandbox --disable-gpu --hide-scrollbars --no-pdf-header-footer \
  --run-all-compositor-stages-before-draw --virtual-time-budget="${BUDGET_MS:-25000}" \
  --print-to-pdf="$OUT" "$PAGE?print=1" >/dev/null 2>&1 || echo "warning: chromium ended with an error or the timeout" >&2
[ -s "$OUT" ] || { echo "export failed: no PDF at $OUT" >&2; exit 1; }
PAGES=$(pdfinfo "$OUT" 2>/dev/null | awk '/^Pages:/ {print $2}')
SIZE=$(pdfinfo "$OUT" 2>/dev/null | awk -F': *' '/^Page size:/ {print $2}')
echo "$OUT: ${PAGES:-?} pages, ${SIZE:-size unknown}"
if [ -n "${PAGES:-}" ] && [ "$PAGES" -gt 10 ]; then echo "warning: more than 10 pages (the submission allows 10)" >&2; fi
