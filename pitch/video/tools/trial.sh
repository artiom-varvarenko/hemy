#!/usr/bin/env bash
# Own trial server for the demo video: a snapshot of src/ (or of another source folder) on scratch data and state,
# in replay mode by default, with the staff login off (scratch only, 127.0.0.1 only).
#
#   pitch/video/tools/trial.sh start [--port 8092] [--src DIR] [--mode replay|live] [--work DIR]
#   pitch/video/tools/trial.sh stop  [--work DIR]
#   pitch/video/tools/trial.sh status [--work DIR]
#
# Never touches state/ of the repository: the snapshot, the hotel data, the state db, the pid and the log all live
# under --work (default: $VIDEO_WORK or /tmp/hemy-video-trial). Never binds anything but 127.0.0.1.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"
PY="$REPO/.venv/bin/python"
CMD="${1:-status}"; shift || true
PORT=8092; SRC="$REPO/src"; MODE=replay; WORK="${VIDEO_WORK:-/tmp/hemy-video-trial}"
while [ $# -gt 0 ]; do
  case "$1" in
    --port) PORT="$2"; shift 2 ;;
    --src) SRC="$2"; shift 2 ;;
    --mode) MODE="$2"; shift 2 ;;
    --work) WORK="$2"; shift 2 ;;
    *) echo "trial.sh: unknown argument $1" >&2; exit 2 ;;
  esac
done
case "$PORT" in 8000|8080|8200) echo "trial.sh: port $PORT is reserved; use 8092" >&2; exit 2 ;; esac
PIDF="$WORK/server.pid"; LOG="$WORK/server.log"

mem_ok() {  # wait until at least 4 GiB are available (the laptop ran out of memory at 00:04)
  for i in $(seq 1 10); do
    local kb; kb=$(awk '/MemAvailable/ {print $2}' /proc/meminfo)
    [ "$kb" -ge 4194304 ] && return 0
    echo "trial.sh: only $((kb/1024)) MiB available; waiting a minute ($i/10)" >&2; sleep 60
  done
  echo "trial.sh: memory stayed under 4 GiB; starting anyway" >&2
}

port_pid() {  # the pid listening on our port, if it is a Hemy uvicorn on that port
  local pid; pid=$(ss -ltnpH "sport = :$PORT" 2>/dev/null | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2)
  [ -n "$pid" ] && tr '\0' ' ' < "/proc/$pid/cmdline" 2>/dev/null | grep -q "uvicorn hemy.api:app.*--port $PORT" && echo "$pid"
}
stop() {
  local pid; pid=$(port_pid || true)
  [ -z "$pid" ] && [ -f "$PIDF" ] && pid=$(cat "$PIDF")
  if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null && tr '\0' ' ' < "/proc/$pid/cmdline" | grep -q "uvicorn hemy.api:app.*--port $PORT"; then
    kill "$pid"; for i in $(seq 1 30); do kill -0 "$pid" 2>/dev/null || break; sleep 0.2; done
    echo "trial.sh: stopped pid $pid"
  fi
  rm -f "$PIDF"
}

case "$CMD" in
  stop) stop; exit 0 ;;
  status) if [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; then curl -s -m 3 "http://127.0.0.1:$PORT/api/health"; echo; else echo "not running"; fi; exit 0 ;;
  start) ;;
  *) echo "usage: trial.sh start|stop|status" >&2; exit 2 ;;
esac

stop
if ss -ltn "sport = :$PORT" | grep -q LISTEN; then echo "trial.sh: port $PORT is taken by another process" >&2; exit 3; fi
mem_ok
rm -rf "$WORK/src" "$WORK/hotel" "$WORK/state"; mkdir -p "$WORK/src" "$WORK/hotel" "$WORK/state"
rsync -a --exclude '__pycache__/' --exclude '.pytest_cache/' --exclude '*.pyc' \
  --exclude '/tests/' --exclude '/data/' --exclude '/tools/finetune/' --exclude '/state/' "$SRC/" "$WORK/src/"
cp -a "$SRC/hotel/." "$WORK/hotel/"
( cd "$WORK/src" && "$PY" tools/gen_hotel.py --seed 7 --rooms 40 --if-stale --out "$WORK/hotel" >/dev/null 2>&1 || true )
( cd "$WORK/src" && setsid nohup env -u HEMY_CLOCK_OFFSET_MIN HEMY_MODE="$MODE" HEMY_DATA="$WORK/hotel" HEMY_STATE="$WORK/state" \
    HEMY_STAFF_TOKEN=off LLM_BASE_URL="${LLM_BASE_URL:-http://127.0.0.1:18080/v1}" LLM_NAME=apertus LLM_API_KEY=none \
    HEMY_OPEN_ANSWERS="${HEMY_OPEN_ANSWERS:-off}" PYTHONDONTWRITEBYTECODE=1 \
    "$PY" -m uvicorn hemy.api:app --host 127.0.0.1 --port "$PORT" --timeout-graceful-shutdown 3 --log-level warning \
    > "$LOG" 2>&1 < /dev/null & echo $! > "$PIDF" )
for i in $(seq 1 90); do
  if curl -s -m 2 "http://127.0.0.1:$PORT/api/health" >/dev/null 2>&1; then
    P=$(port_pid || true); [ -n "$P" ] && echo "$P" > "$PIDF"
    echo "trial.sh: up on http://127.0.0.1:$PORT/ (pid $(cat "$PIDF"), mode $MODE, src $SRC, work $WORK)"; exit 0
  fi
  sleep 0.5
done
echo "trial.sh: the server did not come up; end of $LOG:" >&2; tail -20 "$LOG" >&2; exit 4
