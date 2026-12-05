#!/usr/bin/env bash
# Start Hemy (API + pages) on 127.0.0.1:${PORT:-8000}, straight from this src/ folder. Run from anywhere: src/run.sh
# For the event's real server use src/tools/release.sh instead (it runs a snapshot, so later edits cannot reach
# guests; see docs/RUNBOOK.md).
#
# Environment (see docs/CONTRACT.md section 3):
#   LLM_BASE_URL  (default http://127.0.0.1:18080/v1, local llama-server with Apertus v1.5 8B)
#   LLM_NAME      (default apertus)          LLM_API_KEY (default none)
#   HEMY_MODE     (default live; replay = no model at all, pages show REPLAY)
#   HEMY_DATA     (default <repo>/state/dev-hotel, copied once from src/hotel; src/hotel stays the clean seed)
#   HEMY_STATE    (default <repo>/state/dev)
#   HEMY_CLOCK_OFFSET_MIN (default: unset = last value set on /staff, else 0)
#   HEMY_STAFF_TOKEN (default: unset = generated once into $HEMY_STATE/staff.token; "off" = no staff login, for
#                     scratch test servers only)
#   PORT (default 8000)   HOST (default 127.0.0.1; anything else needs HEMY_ALLOW_PUBLIC=1, see below)
#
# Staff pages: /desk, /staff and /audience need the staff token (the link is printed below; docs/HARDENING.md).
# Why still 127.0.0.1: the guest routes (lost key, check-in) have no login by design, and three failed lost-key
# tries from anywhere pause self-service for the whole hotel. Other devices reach the laptop through `adb reverse`
# or an SSH tunnel (docs/RUNBOOK.md).
set -euo pipefail
cd "$(dirname "$0")"
REPO="$(cd .. && pwd)"
export LLM_BASE_URL="${LLM_BASE_URL:-http://127.0.0.1:18080/v1}"
export LLM_NAME="${LLM_NAME:-apertus}"
export LLM_API_KEY="${LLM_API_KEY:-none}"
export HEMY_MODE="${HEMY_MODE:-live}"
export HEMY_DATA="${HEMY_DATA:-$REPO/state/dev-hotel}"
export HEMY_STATE="${HEMY_STATE:-$REPO/state/dev}"
PORT="${PORT:-8000}"
HOST="${HOST:-127.0.0.1}"
case "$HOST" in
  127.0.0.1|localhost|::1) ;;
  *) if [ "${HEMY_ALLOW_PUBLIC:-}" != 1 ]; then
       echo "run.sh: refusing HOST=$HOST: the lost-key and check-in routes have no login, so the whole network could use them (HEMY_ALLOW_PUBLIC=1 overrides)." >&2
       exit 2
     fi
     if [ "$(printf %s "${HEMY_STAFF_TOKEN:-}" | tr 'A-Z' 'a-z')" = off ]; then
       echo "run.sh: refusing HOST=$HOST with HEMY_STAFF_TOKEN=off: the desk and staff routes would be open to the network." >&2
       exit 2
     fi ;;
esac
case "$(cd "$(dirname "$HEMY_DATA")" 2>/dev/null && pwd)/$(basename "$HEMY_DATA")" in
  "$(pwd)/hotel") echo "run.sh: HEMY_DATA must not be src/hotel (the clean synthetic seed); live writes would land in it." >&2; exit 2 ;;
esac
if [ -x ../.venv/bin/uvicorn ]; then
  UVICORN=(../.venv/bin/uvicorn)
else
  UVICORN=(python3 -m uvicorn)
fi
PY=../.venv/bin/python; [ -x "$PY" ] || PY=python3
# The data folder is a copy of the seed, made once; later runs keep its live desk and kiosk check-ins.
if [ ! -e "$HEMY_DATA/pms.json" ]; then
  mkdir -p "$HEMY_DATA"
  cp -an hotel/. "$HEMY_DATA/"
fi
for f in catalog.yaml info.yaml; do [ -e "$HEMY_DATA/$f" ] || cp -an "hotel/$f" "$HEMY_DATA/$f"; done
# A fresh clone on another day: re-date the synthetic hotel (never touches live desk/kiosk data).
"$PY" tools/gen_hotel.py --seed 7 --rooms 40 --if-stale --out "$HEMY_DATA" || true
echo "Hemy on http://${HOST}:${PORT}  mode=${HEMY_MODE}  model=${LLM_NAME} @ ${LLM_BASE_URL}"
echo "     data ${HEMY_DATA}  state ${HEMY_STATE}"
# The staff token (generated here once if there is none). The link goes to this terminal only, never to a log file.
TOKEN="$("$PY" -c 'from hemy.config import Settings; print(Settings.from_env().staff_token or "")')"
if [ -n "$TOKEN" ] && [ -t 1 ]; then
  echo "     staff pages: http://${HOST}:${PORT}/staff?key=${TOKEN}   (also /desk?key=... and /audience?key=...)"
elif [ -n "$TOKEN" ]; then   # output goes to a file or a pipe: keep the token out of it
  echo "     staff pages need the token in ${HEMY_STATE}/staff.token: http://${HOST}:${PORT}/staff?key=<token>"
else
  echo "     STAFF LOGIN IS OFF (HEMY_STAFF_TOKEN=off): /desk, /staff and /audience are open. Scratch servers only."
fi
exec "${UVICORN[@]}" hemy.api:app --host "${HOST}" --port "${PORT}" --timeout-graceful-shutdown 3 --log-level "${LOG_LEVEL:-info}"
