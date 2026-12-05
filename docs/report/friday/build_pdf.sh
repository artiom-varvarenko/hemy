#!/usr/bin/env bash
# Build the technical report PDF (A4, at most 6 pages) from technical_report.md.
#
#   src/tools/report/build_pdf.sh [--png DIR] [--max-pages N] [--no-bind] [--keep DIR]
#
# Steps:
#   1. bind_results.py fills {{results:...}} from pitch/data/results.json (or the per-section files in
#      pitch/data/results/) and writes technical_report.bound.md; a missing key prints "pending".
#   2. md_to_html.py turns it into one print HTML file with report.css (python-markdown in .venv;
#      installed with uv if missing).
#   3. Headless Chromium prints it: docs/report/technical_report.pdf (no header or footer from the browser;
#      page numbers come from the stylesheet).
#   4. The pages are counted (pdfinfo, else Python). More than --max-pages (default 6) is an error (exit 3).
#   5. With --png DIR, every page is rendered to DIR/page-N.png (pdftoppm; else a Chromium screenshot of the HTML).
#
# --no-bind renders technical_report.md as it is (placeholders visible). --keep DIR keeps the intermediate HTML.
# Environment: CHROMIUM (browser binary), PYTHON (default .venv/bin/python).
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../../.." && pwd)"
PY="${PYTHON:-$ROOT/.venv/bin/python}"
SRC_MD="$ROOT/technical_report.md"
BOUND_MD="$ROOT/technical_report.bound.md"
PDF="$ROOT/docs/report/technical_report.pdf"
MAX_PAGES=6
PNG_DIR=""
KEEP_DIR=""
BIND=1

while [ $# -gt 0 ]; do
  case "$1" in
    --png) PNG_DIR="$2"; shift 2 ;;
    --max-pages) MAX_PAGES="$2"; shift 2 ;;
    --no-bind) BIND=0; shift ;;
    --keep) KEEP_DIR="$2"; shift 2 ;;
    -h|--help) sed -n '2,20p' "$0"; exit 0 ;;
    *) echo "build_pdf: unknown option $1" >&2; exit 2 ;;
  esac
done

if [ ! -x "$PY" ]; then echo "build_pdf: no Python at $PY (create .venv first, see README)" >&2; exit 2; fi
if ! "$PY" -c 'import markdown' 2>/dev/null; then
  echo "build_pdf: installing python-markdown into .venv" >&2
  if command -v uv >/dev/null 2>&1; then uv pip install --python "$PY" markdown >&2
  else "$PY" -m pip install markdown >&2; fi
fi

CHROME="${CHROMIUM:-}"
if [ -z "$CHROME" ]; then
  for c in chromium chromium-browser google-chrome-stable google-chrome; do
    if command -v "$c" >/dev/null 2>&1; then CHROME="$(command -v "$c")"; break; fi
  done
fi
if [ -z "$CHROME" ]; then echo "build_pdf: no Chromium found (set CHROMIUM=...)" >&2; exit 2; fi

if [ -n "$KEEP_DIR" ]; then WORK="$KEEP_DIR"; mkdir -p "$WORK"
else WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT; fi
HTML="$WORK/technical_report.html"
MD_FOR_HTML="$WORK/technical_report.print.md"

# 1. bind
if [ "$BIND" = 1 ]; then
  "$PY" "$HERE/bind_results.py" "$SRC_MD" --out "$BOUND_MD" --quiet
  "$PY" "$HERE/bind_results.py" "$SRC_MD" --out "$MD_FOR_HTML" --quiet \
        --pending '<span class="pending">pending</span>' 2>/dev/null
else
  cp "$SRC_MD" "$MD_FOR_HTML"
fi

# 2. HTML (relative links resolve against the repository root, where technical_report.md lives)
"$PY" "$HERE/md_to_html.py" "$MD_FOR_HTML" "$HTML" --base "$ROOT"

# 3. PDF
mkdir -p "$(dirname "$PDF")"
"$CHROME" --headless=new --disable-gpu --no-sandbox --hide-scrollbars --no-pdf-header-footer \
  --allow-file-access-from-files --run-all-compositor-stages-before-draw --virtual-time-budget=4000 \
  --print-to-pdf="$PDF" "file://$HTML" >/dev/null 2>&1
[ -s "$PDF" ] || { echo "build_pdf: Chromium wrote no PDF" >&2; exit 2; }

# 4. pages
if command -v pdfinfo >/dev/null 2>&1; then
  PAGES="$(pdfinfo "$PDF" | awk '/^Pages:/ {print $2}')"
else
  PAGES="$("$PY" - "$PDF" <<'EOF'
import re, sys
data = open(sys.argv[1], "rb").read()
print(len(re.findall(rb"/Type\s*/Page(?![s\w])", data)))
EOF
)"
fi
echo "build_pdf: $PDF ($PAGES pages, limit $MAX_PAGES)" >&2

# 5. page images
if [ -n "$PNG_DIR" ]; then
  mkdir -p "$PNG_DIR"
  if command -v pdftoppm >/dev/null 2>&1; then
    pdftoppm -r 110 -png "$PDF" "$PNG_DIR/page"
  else
    "$CHROME" --headless=new --disable-gpu --no-sandbox --hide-scrollbars --window-size=1240,1754 \
      --screenshot="$PNG_DIR/page-html.png" "file://$HTML" >/dev/null 2>&1 || true
  fi
  echo "build_pdf: page images in $PNG_DIR" >&2
fi

if [ "$PAGES" -gt "$MAX_PAGES" ]; then
  echo "build_pdf: $PAGES pages is over the limit of $MAX_PAGES" >&2
  exit 3
fi
