#!/usr/bin/env bash
# Build the one ZIP of the submission: the deck as PDF (at most 10 pages) and the technical report as
# PDF (at most 6 pages). Nothing else goes into the ZIP. It builds neither PDF: it packs the files that exist.
#
#   pitch/tools/make_submission_zip.sh [DECK.pdf] [REPORT.pdf]
#
# Defaults (paths from the repository root):
#   DECK    src/web/guide/print/hemy-guided-deck.pdf   (the guided deck's print; pitch/tools/guide_export_pdf.sh)
#   REPORT  docs/report/technical_report.pdf           (written by src/tools/report/build_pdf.sh)
# Output: submission/SPARK-hemy-submission.zip (the folder is in .gitignore), holding
#   SPARK-hemy-deck.pdf and SPARK-hemy-technical-report.pdf. Also copies the report to SPARK_Report.pdf in
#   the repository root, as the event's template asks (set NO_ROOT_COPY=1 to skip that).
# Exit codes: 0 done; 2 a file is missing or not a PDF, or a tool is missing; 3 a page limit is exceeded.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
DECK="${1:-$ROOT/src/web/guide/print/hemy-guided-deck.pdf}"
REPORT="${2:-$ROOT/docs/report/technical_report.pdf}"
OUT_DIR="$ROOT/submission"
ZIP="$OUT_DIR/SPARK-hemy-submission.zip"
DECK_MAX=10
REPORT_MAX=6

die() { echo "make_submission_zip: $2" >&2; exit "$1"; }

for tool in pdfinfo zip unzip; do
  command -v "$tool" >/dev/null 2>&1 || die 2 "needs $tool (poppler-utils, zip, unzip)"
done

pages() {   # pages FILE -> number of pages, or exit 2
  local f="$1" n
  [ -f "$f" ] || die 2 "no file: $f"
  n="$(pdfinfo "$f" 2>/dev/null | awk '/^Pages:/ {print $2}')" || true
  [ -n "$n" ] || die 2 "not a readable PDF: $f"
  echo "$n"
}

mtime() { date -r "$1" '+%a %d %b %Y %H:%M:%S %Z'; }

DECK_PAGES="$(pages "$DECK")"
REPORT_PAGES="$(pages "$REPORT")"

echo "deck    $DECK"
echo "        $DECK_PAGES pages (limit $DECK_MAX), written $(mtime "$DECK"), $(stat -c %s "$DECK") bytes"
echo "report  $REPORT"
echo "        $REPORT_PAGES pages (limit $REPORT_MAX), written $(mtime "$REPORT"), $(stat -c %s "$REPORT") bytes"

FAIL=0
if [ "$DECK_PAGES" -gt "$DECK_MAX" ]; then echo "make_submission_zip: REFUSED: the deck has $DECK_PAGES pages, more than $DECK_MAX" >&2; FAIL=1; fi
if [ "$REPORT_PAGES" -gt "$REPORT_MAX" ]; then echo "make_submission_zip: REFUSED: the report has $REPORT_PAGES pages, more than $REPORT_MAX" >&2; FAIL=1; fi
[ "$FAIL" = 0 ] || exit 3

mkdir -p "$OUT_DIR"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
cp -p "$DECK" "$STAGE/SPARK-hemy-deck.pdf"
cp -p "$REPORT" "$STAGE/SPARK-hemy-technical-report.pdf"
# -j: no folders, -X: no extra file attributes, -D: no directory entries. Written next to the target, then moved.
(cd "$STAGE" && zip -q -j -X -D "$STAGE/out.zip" SPARK-hemy-deck.pdf SPARK-hemy-technical-report.pdf)

# The ZIP must hold exactly these two files.
LISTED="$(unzip -Z1 "$STAGE/out.zip" | sort | tr '\n' ' ')"
[ "$LISTED" = "SPARK-hemy-deck.pdf SPARK-hemy-technical-report.pdf " ] || die 2 "unexpected ZIP content: $LISTED"
unzip -tq "$STAGE/out.zip" >/dev/null || die 2 "the ZIP does not test clean"

mv -f "$STAGE/out.zip" "$ZIP"
echo "zip     $ZIP"
echo "        $(stat -c %s "$ZIP") bytes ($(du -h "$ZIP" | cut -f1)), made $(mtime "$ZIP")"
unzip -l "$ZIP" | sed 's/^/        /'

# The event's template also wants the report PDF in the repository root, named TeamName_Report.pdf
# (template README, "Technical Report (pdf)"). This copy is committed; the ZIP is not.
# NO_ROOT_COPY=1 skips it (for trial runs with other files).
if [ "${NO_ROOT_COPY:-0}" != 1 ]; then
  cp -p "$REPORT" "$ROOT/SPARK_Report.pdf"
  cmp -s "$REPORT" "$ROOT/SPARK_Report.pdf" || die 2 "the copy to SPARK_Report.pdf differs from $REPORT"
  echo "root    $ROOT/SPARK_Report.pdf (the same bytes as the report; commit it)"
fi
