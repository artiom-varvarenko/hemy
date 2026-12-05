#!/usr/bin/env bash
# Hemy's public TEST instance (https://hemy.vexeralabs.com/try -> Cloudflare Worker -> tunnel hemy-try-tunnel ->
# 127.0.0.1:8200 on this laptop). Written Sat 5 Dec 2026 by the "public test instance" step of the night pass.
#
#   deploy/try-worker/tools/try_instance.sh start          copy src/ to state/try/src (previous copy -> src.prev),
#                                                          seed state/try/hotel on the first start, start the services
#   deploy/try-worker/tools/try_instance.sh restart        the same with a fresh copy of src/ (how to ship a fix)
#   deploy/try-worker/tools/try_instance.sh restart --keep restart without copying src/ again (after a settings change)
#   deploy/try-worker/tools/try_instance.sh rollback       swap state/try/src and src.prev, then restart --keep
#   deploy/try-worker/tools/try_instance.sh stop           stop all three services
#   deploy/try-worker/tools/try_instance.sh status         services, /api/health, voice health, clock
#   deploy/try-worker/tools/try_instance.sh clean          stop, delete the sessions (state db + open answers; the
#                                                          staff token stays), start again (keeps code and hotel data)
#
# Three user services (systemd-run --user, so they survive the terminal; Restart=always):
#   hemy-try-app    uvicorn hemy.api:app on 127.0.0.1:8200, LIVE mode (Apertus at 127.0.0.1:18080), code from
#                   state/try/src, data state/try/hotel, state state/try/state, settings state/try/settings.env
#   hemy-try-voice  the voice service (Whisper; with TRY_SPEAK=on also Piper on 8212) on 127.0.0.1:8210, from the
#                   same copy (src/tools/voice/run_voice.sh [--no-piper]); the app reaches it through HEMY_VOICE_URL
#   hemy-try-fresh  fresh_try.py: after every finished lost-key session it does the desk host's "Fresh try" for that
#                   room (RUNBOOK 8, protocol point 1), so every tester's attempt is a first try
#
# The demo clock: testers come in the morning, the lost-key flow is a night flow (RUNBOOK 4, "Demo clock" and
# "Saturday demos": set the clock to Friday night). Every start sets the clock offset to TRY_CLOCK_OFFSET_MIN
# (default -420: 06:30 real = Fri 23:30 hotel time, 11:30 real = 04:30; night look until 14:00 real).
# Staff links (with the token) go to state/try/STAFF-LINKS.txt (mode 600) only.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
TOOLS="$REPO/deploy/try-worker/tools"
T="$REPO/state/try"
PY="$REPO/.venv/bin/python"
PORT=8200
VPORT="${TRY_VOICE_PORT:-8210}"
LLM="${TRY_LLM:-http://127.0.0.1:18080/v1}"
CLOCK="${TRY_CLOCK_OFFSET_MIN:--420}"
PUBLIC="https://hemy.vexeralabs.com"
APP=hemy-try-app; VOICE=hemy-try-voice; FRESH=hemy-try-fresh

die() { echo "try_instance.sh: $*" >&2; exit 1; }
[ -x "$PY" ] || die "no Python venv at $PY"
mkdir -p "$T"

active() { systemctl --user is-active --quiet "$1.service"; }
mem_mb() { awk '/^MemAvailable:/ {print int($2/1024)}' /proc/meminfo; }
token() { cat "$T/state/staff.token" 2>/dev/null || true; }

copy_src() {   # src/ -> state/try/src.next, import check, then rotate (src -> src.prev)
  local next="$T/src.next"
  rm -rf "$next"; mkdir -p "$next"
  rsync -a --delete --exclude '__pycache__/' --exclude '.pytest_cache/' --exclude '*.pyc' \
    --exclude '/tests/' --exclude '/data/' --exclude '/tools/finetune/' --exclude '/state/' \
    "$REPO/src/" "$next/"
  date '+%F %T %Z' > "$next/COPIED_AT"
  ( cd "$next" && env -u HEMY_CLOCK_OFFSET_MIN HEMY_MODE=replay HEMY_DATA="$T/hotel" \
      HEMY_STATE=/nonexistent/hemy-try-check HEMY_STAFF_TOKEN=off PYTHONDONTWRITEBYTECODE=1 "$PY" -c '
import hemy.api, hemy.porter, hemy.engine
from hemy.questions import QuestionBank
from hemy.store import HotelData
import os, pathlib
h = HotelData(pathlib.Path(os.environ["HEMY_DATA"]))
assert h.in_house(), "no stays in house"
print(f"import check ok: {len(h.in_house())} stays in house, {len(QuestionBank().templates)} question templates")' ) \
    || die "the copy in $next does not import or load: nothing was changed"
  rm -rf "$T/src.prev"
  [ -d "$T/src" ] && mv "$T/src" "$T/src.prev"
  mv "$next" "$T/src"
  echo "code copied: $T/src ($(cat "$T/src/COPIED_AT"))"
}

seed() {       # the data folder from the clean seed, on the first start only; never overwritten
  if [ ! -e "$T/hotel/pms.json" ]; then
    mkdir -p "$T/hotel"
    cp -a "$REPO/src/hotel/." "$T/hotel/"
    echo "data seeded once: $T/hotel (from src/hotel)"
  fi
  [ -e "$T/settings.env" ] || { cp "$TOOLS/try.settings.env" "$T/settings.env"; echo "settings: $T/settings.env (from tools)"; }
  ln -sfn "$REPO/.venv" "$T/.venv"     # run_voice.sh in the copy looks for ../.venv
  mkdir -p "$T/state"
}

check_settings() {   # HEMY_* lines only; the script's own variables are refused (systemd's EnvironmentFile wins)
  local n=0 line
  while IFS= read -r line || [ -n "$line" ]; do
    n=$((n + 1))
    [[ "$line" =~ ^[[:space:]]*(#.*)?$ ]] && continue
    [[ "$line" =~ ^(HEMY_[A-Z0-9_]+)=[A-Za-z0-9_.,:/*@+-]*$ ]] || die "$T/settings.env line $n: not a HEMY_*=value line"
    case "${BASH_REMATCH[1]}" in HEMY_DATA|HEMY_STATE|HEMY_MODE|HEMY_STAFF_TOKEN|HEMY_CLOCK_OFFSET_MIN|HEMY_VOICE_URL)
      die "$T/settings.env line $n: ${BASH_REMATCH[1]} is set by this script" ;; esac
  done < "$T/settings.env"
}

start_voice() {
  if active "$VOICE"; then echo "$VOICE already running"; return; fi
  local m; m="$(mem_mb)"
  if (( m < 2600 )); then
    echo "WARNING: only $m MB available; the voice service needs 2600 MB. Not started: no microphone on the robot" \
         "screen (taps work). Run '$0 start' again later." >&2
    return
  fi
  # TRY_SPEAK=on: Hemy also speaks (Piper, its own port so that it does not collide with the robot's Piper on 8012);
  # the app needs HEMY_SPEAK=on in state/try/settings.env as well. run_voice.sh starts without Piper when memory is short.
  local piper_args=(--no-piper) piper_env=()
  if [ "${TRY_SPEAK:-off}" = on ]; then piper_args=(); piper_env=(--setenv=PIPER_PORT="${TRY_PIPER_PORT:-8212}"); fi
  # TRY_VOICE_CLOUD_ENV=<key file>: the staff page's stage settings may then switch Hemy's own lines to the cloud
  # voice. Nothing is sent there until somebody chooses it on the staff page; while it is chosen, the lines Hemy
  # speaks (never a guest's words or the microphone) leave this machine.
  if [ -n "${TRY_VOICE_CLOUD_ENV:-}" ] && [ -r "${TRY_VOICE_CLOUD_ENV}" ]; then piper_env+=(--setenv=HEMY_ELEVENLABS_ENV="$TRY_VOICE_CLOUD_ENV"); fi
  systemd-run --user --quiet --unit="$VOICE" --collect -p Restart=always -p RestartSec=10 \
    -p Description="Hemy public test instance: voice service (127.0.0.1:$VPORT)" \
    -p WorkingDirectory="$T/src" -p StandardOutput=append:"$T/voice.log" -p StandardError=append:"$T/voice.log" \
    --setenv=VOICE_PORT="$VPORT" --setenv=HOME="$HOME" "${piper_env[@]}" \
    "$T/src/tools/voice/run_voice.sh" "${piper_args[@]}"
  echo "started $VOICE on 127.0.0.1:$VPORT (Whisper loads in about 11 s; speech: ${TRY_SPEAK:-off})"
}

start_app() {
  if active "$APP"; then echo "$APP already running"; return; fi
  if ss -ltnH "sport = :$PORT" | grep -q .; then die "port $PORT is taken by another process: $(ss -ltnpH "sport = :$PORT")"; fi
  check_settings
  : >> "$T/server.log"; chmod 600 "$T/server.log"
  echo "==== $(date '+%F %T %Z') start $APP (code $T/src, copied $(cat "$T/src/COPIED_AT" 2>/dev/null))" >> "$T/server.log"
  systemd-run --user --quiet --unit="$APP" --collect -p Restart=always -p RestartSec=5 \
    -p Description="Hemy public test instance (127.0.0.1:$PORT, live)" \
    -p WorkingDirectory="$T/src" -p EnvironmentFile="$T/settings.env" \
    -p StandardOutput=append:"$T/server.log" -p StandardError=append:"$T/server.log" \
    --setenv=HEMY_MODE=live --setenv=HEMY_DATA="$T/hotel" --setenv=HEMY_STATE="$T/state" \
    --setenv=LLM_BASE_URL="$LLM" --setenv=LLM_NAME=apertus --setenv=LLM_API_KEY=none \
    --setenv=HEMY_VOICE_URL="http://127.0.0.1:$VPORT" --setenv=PYTHONDONTWRITEBYTECODE=1 \
    "$PY" -m uvicorn hemy.api:app --host 127.0.0.1 --port "$PORT" --timeout-graceful-shutdown 3 --log-level info
  local h=""
  for _ in $(seq 1 60); do
    sleep 0.5
    h="$(curl -s -m 4 "http://127.0.0.1:$PORT/api/health" || true)"
    case "$h" in *'"ok":true'*) break ;; esac
  done
  case "$h" in *'"ok":true'*) ;; *) tail -n 30 "$T/server.log" >&2; die "no healthy /api/health after 30 s (log $T/server.log)" ;; esac
  echo "started $APP on 127.0.0.1:$PORT"
  set_clock
  links
}

set_clock() {
  local tok; tok="$(token)"
  [ -n "$tok" ] || die "no staff token in $T/state/staff.token"
  curl -s -m 5 -o /dev/null -w '' -X POST "http://127.0.0.1:$PORT/api/staff/clock" -H 'content-type: application/json' \
    -H "X-Hemy-Staff: $tok" -d "{\"offset_minutes\": $CLOCK}" || die "could not set the demo clock"
  echo "demo clock: offset $CLOCK min -> hotel time now $(curl -s -m 4 "http://127.0.0.1:$PORT/api/clock" | "$PY" -c 'import json,sys; d=json.load(sys.stdin); print(d.get("now"), "night" if d.get("night") else "day")')"
}

start_fresh() {
  if active "$FRESH"; then echo "$FRESH already running"; return; fi
  systemd-run --user --quiet --unit="$FRESH" --collect -p Restart=always -p RestartSec=10 \
    -p Description="Hemy public test instance: Fresh try after every lost-key session" \
    -p StandardOutput=append:"$T/fresh.log" -p StandardError=append:"$T/fresh.log" \
    "$PY" "$TOOLS/fresh_try.py" --base "http://127.0.0.1:$PORT" --token-file "$T/state/staff.token" --done "$T/fresh.done"
  echo "started $FRESH (log $T/fresh.log)"
}

links() {      # the token goes into this file only (mode 600), never to the terminal or a notes file
  local tok; tok="$(token)"
  umask 077
  cat > "$T/STAFF-LINKS.txt" <<EOF
Hemy public test instance: staff links (written $(date '+%F %T %Z')). Keep this file private.
Open one link once per browser; a cookie then keeps you in for 7 days.

Through the public address:
  desk      $PUBLIC/desk?key=$tok
  staff     $PUBLIC/staff?key=$tok
  audience  $PUBLIC/audience?key=$tok
  open answers (JSON)  $PUBLIC/api/staff/open-answers   (after opening a link above in the same browser)
On this laptop:
  staff     http://127.0.0.1:$PORT/staff?key=$tok
Scripts: header  X-Hemy-Staff: <the token in $T/state/staff.token>
Testers' notes board: BOARD_URL in $REPO/state/try.env
EOF
  chmod 600 "$T/STAFF-LINKS.txt"
  echo "staff links: $T/STAFF-LINKS.txt (mode 600)"
}

stop_all() {
  for u in "$FRESH" "$APP" "$VOICE"; do
    if active "$u"; then systemctl --user stop "$u.service" && echo "stopped $u"; fi
  done
}

status() {
  for u in "$APP" "$VOICE" "$FRESH"; do printf '%-15s %s\n' "$u" "$(systemctl --user is-active "$u.service" 2>/dev/null || true)"; done
  echo "code: $T/src (copied $(cat "$T/src/COPIED_AT" 2>/dev/null || echo '?'))   previous: $T/src.prev"
  echo "health: $(curl -s -m 5 "http://127.0.0.1:$PORT/api/health" || echo 'no answer')"
  echo "voice:  $(curl -s -m 5 "http://127.0.0.1:$PORT/api/voice/health" || echo 'no answer')"
  echo "clock:  $(curl -s -m 5 "http://127.0.0.1:$PORT/api/clock" || echo 'no answer')"
  echo "public: $(curl -s -m 8 "$PUBLIC/try/health" || echo 'no answer') (this laptop's DNS may not know the name yet)"
}

case "${1:-}" in
  start) seed; [ -d "$T/src" ] && [ "${2:-}" = --keep ] || copy_src; start_voice; start_app; start_fresh ;;
  restart)
    seed
    if [ "${2:-}" = --keep ]; then [ -d "$T/src" ] || die "no copy yet: run start"; else copy_src; fi
    stop_all; sleep 1; start_voice; start_app; start_fresh ;;
  rollback)
    [ -d "$T/src.prev" ] || die "no previous copy at $T/src.prev"
    stop_all; mv "$T/src" "$T/src.bad"; mv "$T/src.prev" "$T/src"; mv "$T/src.bad" "$T/src.prev"
    echo "code now: $T/src (copied $(cat "$T/src/COPIED_AT" 2>/dev/null)); a second rollback goes forward again"
    seed; start_voice; start_app; start_fresh ;;
  stop) stop_all ;;
  status) status ;;
  clean)
    stop_all
    rm -f "$T/state/hemy.sqlite" "$T/state/hemy.sqlite-wal" "$T/state/hemy.sqlite-shm" \
          "$T/state/open_answers.sqlite" "$T/state/open_answers.sqlite-wal" "$T/state/open_answers.sqlite-shm" "$T/fresh.done"
    echo "sessions deleted (staff token kept)"; seed; start_voice; start_app; start_fresh ;;
  links) links ;;
  *) sed -n '2,25p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 2 ;;
esac
