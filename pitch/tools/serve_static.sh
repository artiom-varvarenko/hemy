#!/usr/bin/env bash
# Serve the stage deck WITHOUT the backend, at the same URLs the backend uses:
#   http://127.0.0.1:PORT/static/stage/      (a scratch folder holds one symlink: static -> hemy/src/web)
# /api/* answers 404 here, so the deck runs in replay / simulation mode, and Hemy's art still loads from /static/shared/.
# Usage: pitch/tools/serve_static.sh [port]     default port 8047. Ctrl+C stops it and removes the scratch folder.
set -euo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
HEMY=$(cd "$HERE/../.." && pwd)
PORT=${1:-8047}
ROOT=$(mktemp -d "${TMPDIR:-/tmp}/hemy-stage.XXXXXX")
ln -s "$HEMY/src/web" "$ROOT/static"
trap 'rm -f "$ROOT/static"; rmdir "$ROOT" 2>/dev/null || true' EXIT
"$HERE/sync_results.sh" || echo "warning: results sync failed; the deck uses the copy it has" >&2
echo "Stage deck, no backend: http://127.0.0.1:$PORT/static/stage/   (print: ...?print=1, notes: N, sheet: ?sheet=1)"
python3 -m http.server "$PORT" --bind 127.0.0.1 --directory "$ROOT"
