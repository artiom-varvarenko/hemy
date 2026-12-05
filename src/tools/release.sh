#!/usr/bin/env bash
# Release Hemy: copy src/ into a snapshot and (re)start the REAL server from that snapshot.
#
#   src/tools/release.sh                 snapshot src/ -> state/release/src, restart the real server
#                                        (127.0.0.1:8000, LIVE, data state/hotel, state state/prod)
#   src/tools/release.sh --rollback      restart the real server from the previous snapshot (state/release.prev)
#   src/tools/release.sh --restart       restart from the current snapshot, without copying src/ again
#   src/tools/release.sh --status        pid, port and /api/health of the server
#   src/tools/release.sh --stop          stop it
#   src/tools/release.sh --port 8001 --data /tmp/x/hotel --state /tmp/x/state     a trial on a scratch port
#        (a trial gets its own snapshot state/release-<port>, pid file state/server-<port>.pid and log
#         state/server-<port>.log, so it can never touch the real server, its code or its data)
#
#   src/tools/release.sh --links         print the staff links (with the token) of the running server
#
# Options: --mode live|replay (default live)   --test (run the pytest suite on src/ before stopping anything)
#          --llm URL (default $LLM_BASE_URL or http://127.0.0.1:18080/v1)
#          --settings FILE  settings for the server it starts (KEY=VALUE lines, HEMY_* only, # comments)
#
# Settings of the night pass (docs/night/SERVER.md, GET /api/staff/settings): the real server (:8000) reads
# state/settings.env when it exists (or --settings FILE); a trial with --port reads a file only with --settings.
# Not allowed in the file: HEMY_DATA, HEMY_STATE, HEMY_MODE, HEMY_STAFF_TOKEN, HEMY_CLOCK_OFFSET_MIN (this script
# sets them). The real server gets HEMY_TEST_SWITCHES=off (the robot screen ignores its test switches) unless the
# file says otherwise. Every start prints the active settings (from the server itself).
#
# Staff token (docs/HARDENING.md): /desk, /staff, /audience and their API routes need it. It is generated once
# into <state>/staff.token (mode 0600) and survives restarts and releases; HEMY_STAFF_TOKEN in the environment
# replaces it. This script prints the staff links after every start, to the terminal only (never to the log).
# The real server never runs with HEMY_STAFF_TOKEN=off; a trial on a scratch port may.
#
# Why a snapshot: other roles keep editing src/ tonight. The real server's code AND its pages are served from
# state/release/src, so nothing reaches guests until someone runs this script. Downtime is the restart only
# (a few seconds): the copy and an import check happen before the old server is stopped.
#
# Why 127.0.0.1, even with the staff token: the guest routes (lost key, check-in, booking) have no login by
# design, the venue network is full of participants invited to try, and three failed lost-key tries from anywhere
# pause self-service for the whole hotel. Other devices reach the server through `adb reverse tcp:8000 tcp:8000`
# (USB) or an SSH tunnel (docs/RUNBOOK.md). This script offers no other bind address.
#
# The data folder is copied ONCE from src/hotel when it does not exist, and is never regenerated or
# overwritten: it holds the live desk and kiosk check-ins of the event. src/hotel stays the clean seed.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SRC="$REPO/src"
ST="$REPO/state"
PY="$REPO/.venv/bin/python"
REAL_PORT=8000
PORT=$REAL_PORT
MODE=live
DATA=""
STATE=""
ACTION=release
RUN_TESTS=0
SETTINGS_FILE=""
LLM="${LLM_BASE_URL:-http://127.0.0.1:18080/v1}"

die() { echo "release.sh: $*" >&2; exit 1; }
usage() { sed -n '2,42p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }

while [ $# -gt 0 ]; do
  case "$1" in
    --port) PORT="${2:?}"; shift 2 ;;
    --data) DATA="${2:?}"; shift 2 ;;
    --state) STATE="${2:?}"; shift 2 ;;
    --mode) MODE="${2:?}"; shift 2 ;;
    --llm) LLM="${2:?}"; shift 2 ;;
    --settings) SETTINGS_FILE="${2:?}"; shift 2 ;;
    --test) RUN_TESTS=1; shift ;;
    --rollback) ACTION=rollback; shift ;;
    --restart) ACTION=restart; shift ;;
    --status) ACTION=status; shift ;;
    --stop) ACTION=stop; shift ;;
    --links) ACTION=links; shift ;;
    -h|--help) usage 0 ;;
    *) echo "unknown option: $1" >&2; usage 2 ;;
  esac
done
[[ "$PORT" =~ ^[0-9]+$ ]] || die "--port must be a number"
[ "$MODE" = live ] || [ "$MODE" = replay ] || die "--mode must be live or replay"
[ -x "$PY" ] || die "no Python venv at $PY"

# Every path in its real absolute form (., .., // and symlinks resolved) before the guards compare them: the
# guards compared the text as given, so ./state/hotel, state//hotel or a symlink to state/hotel got through.
real() { realpath -m -- "$1"; }
RST="$(real "$ST")"; RSRC="$(real "$SRC")"
if [ "$PORT" = "$REAL_PORT" ]; then
  SNAP="$ST/release"; PIDF="$ST/server.pid"; LOG="$ST/server.log"
  DATA="$(real "${DATA:-$ST/hotel}")"; STATE="$(real "${STATE:-$ST/prod}")"
else
  SNAP="$ST/release-$PORT"; PIDF="$ST/server-$PORT.pid"; LOG="$ST/server-$PORT.log"
  if [ "$ACTION" = release ] || [ "$ACTION" = restart ] || [ "$ACTION" = rollback ]; then
    [ -n "$DATA" ] && [ -n "$STATE" ] || die "a trial on port $PORT needs --data and --state (scratch folders)"
  fi
  DATA="$(real "${DATA:-/nonexistent}")"; STATE="$(real "${STATE:-/nonexistent}")"
  [ "$DATA" = "$RST/hotel" ] && die "a trial must not use the real data folder $ST/hotel"
  [ "$STATE" = "$RST/prod" ] && die "a trial must not use the real state folder $ST/prod"
fi
[ "$DATA" = "$RSRC/hotel" ] && die "live data never goes into src/hotel (the clean seed); use a folder under state/"
case "$DATA" in "$RST/live-hotel"|"$RST/live-hotel/"*) die "state/live-hotel belongs to the captain's preview on :8080" ;; esac
case "$STATE" in "$RST/live"|"$RST/live/"*) die "state/live belongs to the captain's preview on :8080" ;; esac
TOKEN_OFF=0; [ "$(printf %s "${HEMY_STAFF_TOKEN:-}" | tr 'A-Z' 'a-z')" = off ] && TOKEN_OFF=1

# ---- settings of the night pass: read and checked here, before anything is copied or stopped
SETTINGS_ENV=()
if [ "$PORT" = "$REAL_PORT" ]; then
  SETTINGS_ENV+=("HEMY_TEST_SWITCHES=off")      # the real robot screen ignores test switches (the file may say on)
  [ -n "$SETTINGS_FILE" ] || { [ -e "$ST/settings.env" ] && SETTINGS_FILE="$ST/settings.env"; } || true
fi
read_settings() {  # $1 = file: KEY=VALUE lines, HEMY_* only, nothing is evaluated by the shell
  local f="$1" n=0 line key val ok='^[A-Za-z0-9_.,:/*@+ -]*$'
  [ -r "$f" ] || die "settings file $f is not readable"
  while IFS= read -r line || [ -n "$line" ]; do
    n=$((n + 1))
    line="${line%$'\r'}"
    [[ "$line" =~ ^[[:space:]]*(#.*)?$ ]] && continue
    [[ "$line" =~ ^[[:space:]]*(export[[:space:]]+)?([A-Za-z0-9_]+)=(.*)$ ]] || die "$f line $n: not KEY=VALUE"
    key="${BASH_REMATCH[2]}"; val="${BASH_REMATCH[3]}"
    val="${val%"${val##*[![:space:]]}"}"
    if [[ "$val" =~ ^\"(.*)\"$ ]] || [[ "$val" =~ ^\'(.*)\'$ ]]; then val="${BASH_REMATCH[1]}"; fi
    [[ "$key" == HEMY_* ]] || die "$f line $n: only HEMY_* settings belong here ($key)"
    case "$key" in HEMY_DATA|HEMY_STATE|HEMY_MODE|HEMY_STAFF_TOKEN|HEMY_CLOCK_OFFSET_MIN)
      die "$f line $n: $key is set by release.sh, not by the settings file" ;; esac
    [[ "$val" =~ $ok ]] || die "$f line $n: the value of $key has characters that are not allowed"
    SETTINGS_ENV+=("$key=$val")
  done < "$f"
}
if [ -n "$SETTINGS_FILE" ] && { [ "$ACTION" = release ] || [ "$ACTION" = restart ] || [ "$ACTION" = rollback ]; }; then
  read_settings "$SETTINGS_FILE"
fi
if [ "$PORT" = "$REAL_PORT" ] && [ "$TOKEN_OFF" = 1 ] && [ "$ACTION" != status ] && [ "$ACTION" != stop ]; then
  die "the real server never runs with HEMY_STAFF_TOKEN=off (unset it; the token is kept in $STATE/staff.token)"
fi

staff_links() {    # to the terminal only: the token must never reach the log file
  local tok="${HEMY_STAFF_TOKEN:-}"
  if [ "$TOKEN_OFF" = 1 ]; then echo "  STAFF LOGIN IS OFF on this trial server: /desk, /staff and /audience are open."; return; fi
  [ -n "$tok" ] || tok="$(cat "$STATE/staff.token" 2>/dev/null || true)"
  if [ -z "$tok" ]; then echo "  staff token: not found in $STATE/staff.token (is the server running?)"; return; fi
  echo "  staff links (open once per browser; the key then leaves the address bar and a cookie keeps you in for 7 days):"
  echo "    desk      http://127.0.0.1:$PORT/desk?key=$tok"
  echo "    staff     http://127.0.0.1:$PORT/staff?key=$tok"
  echo "    audience  http://127.0.0.1:$PORT/audience?key=$tok"
  echo "    pitch deck: open the staff link above in the presenting browser first, then /static/stage/"
  echo "  never open these on the robot's tablet or the door phone. Scripts: header  X-Hemy-Staff: $tok"
}

listener_pid() {   # pid of whatever listens on 127.0.0.1:$PORT (or 0.0.0.0), empty if none
  ss -ltnpH "sport = :$1" 2>/dev/null | sed -n 's/.*pid=\([0-9]\+\).*/\1/p' | head -1
}
is_ours() {        # is pid $1 a Hemy uvicorn on port $2?
  [ -r "/proc/$1/cmdline" ] && tr '\0' ' ' < "/proc/$1/cmdline" | grep -q "hemy.api:app.*--port $2\b"
}
health() { curl -s -m 8 "http://127.0.0.1:$PORT/api/health" || true; }

print_settings() { # the server's own view of the night pass's settings (GET /api/staff/settings); no secret in it,
                   # so it also goes to the log. The token travels in the environment of one Python call only.
  local tok=""
  if [ "$TOKEN_OFF" != 1 ]; then tok="${HEMY_STAFF_TOKEN:-}"; [ -n "$tok" ] || tok="$(cat "$STATE/staff.token" 2>/dev/null || true)"; fi
  HEMY_PRINT_TOKEN="$tok" "$PY" - "$PORT" "${SETTINGS_FILE:-}" <<'PYEOF' 2>&1 | tee -a "$LOG"
import json, os, sys, urllib.error, urllib.request
req = urllib.request.Request(f"http://127.0.0.1:{sys.argv[1]}/api/staff/settings")
if os.environ.get("HEMY_PRINT_TOKEN"):
    req.add_header("X-Hemy-Staff", os.environ["HEMY_PRINT_TOKEN"])
try:
    d = json.load(urllib.request.urlopen(req, timeout=5))
except urllib.error.HTTPError as e:
    print(f"  settings: GET /api/staff/settings answered {e.code} (a snapshot from before the night pass has none)")
    sys.exit(0)
except Exception as e:  # noqa: BLE001
    print(f"  settings: not readable ({e!r})")
    sys.exit(0)
src = sys.argv[2] or "environment and defaults"
print(f"  settings of the night pass (from {src}; docs/night/SERVER.md):")
for s in d.get("settings", []):
    note = f"   <- changed (default {s['default'] or 'none'})" if s.get("changed") else ""
    print(f"    {s['name']}={s['value']}{note}")
if d.get("not_read"):
    print("  WARNING: set but not read by this build (a typo?): " + ", ".join(d["not_read"]))
PYEOF
}

stop_server() {
  local pid=""
  [ -f "$PIDF" ] && pid="$(tr -dc '0-9' < "$PIDF")"
  if [ -n "$pid" ] && is_ours "$pid" "$PORT"; then
    echo "stopping the Hemy server on :$PORT (pid $pid)"
    kill "$pid" 2>/dev/null || true
    for _ in $(seq 1 40); do kill -0 "$pid" 2>/dev/null || break; sleep 0.25; done
    if kill -0 "$pid" 2>/dev/null; then echo "  still running after 10 s: SIGKILL"; kill -9 "$pid" 2>/dev/null || true; sleep 0.5; fi
  elif [ -n "$pid" ]; then
    echo "pid file $PIDF names $pid, which is not a Hemy server on :$PORT (stale); not touching it"
  fi
  rm -f "$PIDF"
}

start_server() {   # start from $SNAP/src
  local other; other="$(listener_pid "$PORT")"
  if [ -n "$other" ]; then
    die "port $PORT is still taken by pid $other ($(tr '\0' ' ' < /proc/$other/cmdline 2>/dev/null | cut -c1-120)); stop it first"
  fi
  mkdir -p "$STATE" "$(dirname "$LOG")"
  {
    echo
    echo "==== $(date '+%F %T %Z')  start $ACTION  port $PORT  mode $MODE  snapshot $SNAP/src"
    echo "     data $DATA  state $STATE  llm $LLM"
  } >> "$LOG"
  (
    cd "$SNAP/src"
    # HEMY_CLOCK_OFFSET_MIN is unset on purpose: the demo clock set on /staff is persisted in the state db.
    # the settings (file, and HEMY_TEST_SWITCHES=off on :8000) come after the inherited environment: they win
    setsid nohup env -u HEMY_CLOCK_OFFSET_MIN "${SETTINGS_ENV[@]}" HEMY_MODE="$MODE" HEMY_DATA="$DATA" HEMY_STATE="$STATE" \
      LLM_BASE_URL="$LLM" LLM_NAME="${LLM_NAME:-apertus}" LLM_API_KEY="${LLM_API_KEY:-none}" PYTHONDONTWRITEBYTECODE=1 \
      "$PY" -m uvicorn hemy.api:app --host 127.0.0.1 --port "$PORT" --timeout-graceful-shutdown 3 \
      --log-level "${LOG_LEVEL:-info}" >> "$LOG" 2>&1 < /dev/null &
    echo $! > "$PIDF"
  )
  local pid; pid="$(cat "$PIDF")"
  local h=""
  for _ in $(seq 1 60); do
    sleep 0.5
    kill -0 "$pid" 2>/dev/null || { tail -n 30 "$LOG" >&2; die "the server exited at start (log above, $LOG)"; }
    h="$(health)"
    case "$h" in *'"ok":true'*) break ;; esac
  done
  case "$h" in *'"ok":true'*) ;; *) tail -n 30 "$LOG" >&2; die "no healthy /api/health after 30 s (pid $pid still running; log $LOG)" ;; esac
  local lp; lp="$(listener_pid "$PORT")"
  if [ -n "$lp" ] && [ "$lp" != "$pid" ] && is_ours "$lp" "$PORT"; then pid="$lp"; echo "$pid" > "$PIDF"; fi
  local code; code="$(curl -s -o /dev/null -w '%{http_code}' -m 5 "http://127.0.0.1:$PORT/")"
  echo "Hemy is up: http://127.0.0.1:$PORT/  pid $pid  (kiosk page HTTP $code)"
  echo "  health: $h"
  echo "  code+pages: $SNAP/src   data: $DATA   state: $STATE   log: $LOG"
  case "$h" in
    *'"staff_auth":true'*) staff_links ;;
    *'"staff_auth":false'*) echo "  STAFF LOGIN IS OFF: /desk, /staff and /audience are open (trial servers only)." ;;
    *) echo "  WARNING: this snapshot is older than the staff token: its desk, staff and event routes need NO login." ;;
  esac
  print_settings
  case "$h" in *'"mode":"live"'*'"llm_ok":false'*|*'"llm_ok":false'*'"mode":"live"'*)
    echo "  WARNING: live mode but Apertus is not reachable at $LLM: every porter call falls back to code text." ;; esac
}

seed_data() {      # copy the clean seed once; never overwrite
  if [ ! -e "$DATA/pms.json" ]; then
    echo "data folder $DATA has no pms.json: copying the seed from src/hotel once"
    mkdir -p "$DATA"
    cp -an "$SRC/hotel/." "$DATA/"
  fi
  for f in catalog.yaml info.yaml; do   # files the generator never writes; add them if missing, never overwrite
    [ -e "$DATA/$f" ] || cp -an "$SRC/hotel/$f" "$DATA/$f"
  done
}

import_check() {   # $1 = src folder to check, before anything is stopped: syntax and imports, then a read-only
                   # load of the data folder and the state database (the server builds both at start and exits on
                   # a broken file; this finds it while the old server still runs)
  ( cd "$1" && env -u HEMY_CLOCK_OFFSET_MIN HEMY_MODE=replay HEMY_DATA="$DATA" HEMY_STATE=/nonexistent/hemy-import-check \
      HEMY_STAFF_TOKEN=off PYTHONDONTWRITEBYTECODE=1 "$PY" - "$DATA" "$STATE" <<'PYEOF'
import sqlite3, sys
from pathlib import Path
import hemy.api, hemy.porter, hemy.engine
from hemy.questions import QuestionBank
from hemy.store import HotelData
data, state = Path(sys.argv[1]), Path(sys.argv[2])
hotel = HotelData(data)
assert hotel.stays, f"no stays in {data} (pms.json missing or empty)"
assert hotel.catalog.get("minibar"), f"no catalog in {data}"
hotel.logs_for(hotel.stays[0])          # builds the index over every log line
bank = QuestionBank()
db = state / "hemy.sqlite"
n = "new"
if db.exists():
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    n = con.execute("select count(*) from sessions").fetchone()[0]
    con.close()
print(f"preflight ok: porter {hemy.api.load_porter()[0].__class__.__name__}, {len(hotel.stays)} stays "
      f"({len(hotel.in_house())} in house), {len(bank.templates)} question templates, sessions in the state db: {n}")
PYEOF
  )
}

case "$ACTION" in
  status)
    pid=""; [ -f "$PIDF" ] && pid="$(tr -dc '0-9' < "$PIDF")"
    echo "port $PORT  pid file $PIDF: ${pid:-none}  listening: $(listener_pid "$PORT" || true)"
    [ -n "$pid" ] && is_ours "$pid" "$PORT" && echo "  running from: $(readlink "/proc/$pid/cwd")"
    h="$(health)"
    echo "  health: $h"
    case "$h" in *'"ok":true'*) LOG=/dev/null print_settings ;; esac
    exit 0 ;;
  stop)
    stop_server; exit 0 ;;
  links)
    staff_links; exit 0 ;;
  rollback)
    [ -d "$SNAP.prev/src" ] || die "no previous snapshot at $SNAP.prev"
    seed_data
    import_check "$SNAP.prev/src"
    stop_server
    rm -rf "$SNAP.bad"; [ -d "$SNAP" ] && mv "$SNAP" "$SNAP.bad"
    mv "$SNAP.prev" "$SNAP"
    [ -d "$SNAP.bad" ] && mv "$SNAP.bad" "$SNAP.prev"   # so a second --rollback goes forward again
    start_server; exit 0 ;;
  restart)
    [ -d "$SNAP/src" ] || die "no snapshot at $SNAP yet: run without --restart first"
    seed_data
    stop_server
    start_server; exit 0 ;;
  release)
    if [ "$RUN_TESTS" = 1 ]; then
      echo "running the test suite on src/ ..."
      # LLM on a dead port: the three tests that call the shared Apertus slot skip themselves, so a busy model
      # (the normal state during the event) cannot block a release
      ( cd "$SRC" && LLM_BASE_URL=http://127.0.0.1:9/v1 "$PY" -m pytest tests -q -p no:cacheprovider ) || die "tests failed: nothing was released"
    fi
    seed_data
    NEXT="$SNAP.next"
    rm -rf "$NEXT"; mkdir -p "$NEXT/src"
    rsync -a --delete \
      --exclude '__pycache__/' --exclude '.pytest_cache/' --exclude '*.pyc' \
      --exclude '/tests/' --exclude '/data/' --exclude '/tools/finetune/' --exclude '/state/' \
      "$SRC/" "$NEXT/src/"
    date '+%F %T %Z' > "$NEXT/RELEASED_AT"
    (cd "$REPO" && git status --short src 2>/dev/null | head -200) > "$NEXT/GIT_STATUS" || true
    import_check "$NEXT/src"
    stop_server
    rm -rf "$SNAP.prev"
    [ -d "$SNAP" ] && mv "$SNAP" "$SNAP.prev"
    mv "$NEXT" "$SNAP"
    start_server
    [ -d "$SNAP.prev" ] && echo "  rollback: src/tools/release.sh --rollback$([ "$PORT" = "$REAL_PORT" ] || echo " --port $PORT --data $DATA --state $STATE")"
    exit 0 ;;
esac
