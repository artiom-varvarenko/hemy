#!/usr/bin/env bash
# Keeps Hemy's two running servers on the code in src/. Written Sat 5 Dec 2026 for the captain's
# "i need so they both are always up to date so my teammates can test".
#
#   the real server  127.0.0.1:8000  code state/release/src  released by src/tools/release.sh
#   the test copy    127.0.0.1:8200  code state/try/src      released by deploy/try-worker/tools/try_instance.sh
#                    (the public address https://hemy.vexeralabs.com leads to the test copy, never to the real server)
#
#   deploy/keep_current.sh status   which of the two is behind src/, and whether the keeper runs
#   deploy/keep_current.sh once     one round now, without waiting for src/ to be quiet
#   deploy/keep_current.sh start    run the keeper as the user service hemy-keep-current (survives the terminal)
#   deploy/keep_current.sh stop     stop the keeper; both servers keep running as they are
#   deploy/keep_current.sh pause    the keeper stays but releases nothing (before a presentation: a release
#                                   takes the test copy away for a few seconds and its voice for about 20 s)
#   deploy/keep_current.sh resume
#
# One round:
#   1. A server is "behind" when rsync, with the file list of the two release tools, would change a file of its copy.
#   2. Nothing happens while src/ is being edited: no file may have changed for KEEP_QUIET_S seconds (default 90).
#   3. The whole test suite runs on src/ (about one minute). If it fails, nothing is released, a desktop note says
#      so, and that state of src/ is not tried again. If src/ changed during the tests, the round starts over later.
#   4. Whatever is behind is released with its own tool, each in its own systemd scope, so a release is never cut
#      off when the keeper stops (and never inherits the keeper's lock). The test copy is restarted the way it runs now: its model address, speech, the
#      cloud-voice key file and the hotel clock are read from the running services first (state/try/keep-current.env).
#      The real server's voice service (hemy-voice, it runs straight from src/) is restarted when its code is newer
#      than its start.
#   5. If a server does not answer after its release: when the tool stopped before the new copy was in place, the
#      copy that ran before is started again; when the new copy is in place and does not answer, the previous copy
#      is put back (the tools' own rollback).
#   Both tools delete the "previous" copy at every release, and release.sh does it after it has stopped the server.
#   A previous copy with write-protected folders cannot be deleted (5 Dec 13:18: the real server was down for a
#   moment and came back on Friday evening's copy). So before a release such a copy is moved aside, not deleted:
#   state/release.kept-<time> or state/try/src.kept-<time>.
# Settings are not touched: state/settings.env (real) and state/try/settings.env (test copy) stay as they are.
# The pitch deck at https://hemy.vexeralabs.com/deck is static files at Cloudflare and is NOT kept by this script
# (deploy/try-worker/tools/deck_site.sh and a wrangler deploy do that).
# Log: state/keep-current.log (mode 600; staff tokens are cut out of everything written there).
set -uo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SRC="$REPO/src"; ST="$REPO/state"; PY="$REPO/.venv/bin/python"
REAL="$ST/release/src"; TRY="$ST/try/src"
RELEASE="$SRC/tools/release.sh"; TRYTOOL="$REPO/deploy/try-worker/tools/try_instance.sh"
LOG="$ST/keep-current.log"; PAUSE="$ST/keep-current.paused"; BAD="$ST/keep-current.failed"
LOCK="$ST/keep-current.lock"; TESTLOG="$ST/keep-current.pytest.log"; TRYENV="$ST/try/keep-current.env"
UNIT=hemy-keep-current
QUIET_S="${KEEP_QUIET_S:-90}"; EVERY_S="${KEEP_EVERY_S:-20}"; MIN_MEM_MB="${KEEP_MIN_MEM_MB:-4000}"
# the file list of release.sh and try_instance.sh; COPIED_AT is the test copy's own stamp
EXC=(--exclude '__pycache__/' --exclude '.pytest_cache/' --exclude '*.pyc' --exclude '/tests/' --exclude '/data/'
     --exclude '/tools/finetune/' --exclude '/state/' --exclude '/COPIED_AT')
FORCE=0; LOWMEM_SAID=0

die() { echo "keep_current.sh: $*" >&2; exit 1; }
hide() { sed -u -E 's/(key=|X-Hemy-Staff: )[A-Za-z0-9_.~-]+/\1<hidden>/g'; }
say() { echo "$(date '+%F %T') $*" | tee -a "$LOG"; }
note() { command -v notify-send >/dev/null 2>&1 && notify-send -a Hemy "$1" "${2:-}" 2>/dev/null || true; }
mem_mb() { awk '/^MemAvailable:/ {print int($2/1024)}' /proc/meminfo; }
ok() { case "$(curl -s -m 8 "http://127.0.0.1:$1/api/health" || true)" in *'"ok":true'*) return 0 ;; *) return 1 ;; esac; }

changes() {   # $1 = a released copy: the files rsync would change in it, one per line
  [ -d "$1" ] || { echo "(no copy at $1)"; return; }
  rsync -a --delete -n -i "${EXC[@]}" "$SRC/" "$1/" | grep -v '^\.' || true
}
behind() { changes "$1" | grep -c . || true; }

judged() {    # the files the tests judge: src/ without caches, generated data and the fine-tune tools
  ( cd "$SRC" && /usr/bin/find . \( -name __pycache__ -o -name .pytest_cache -o -path ./data -o -path ./tools/finetune \
      -o -path ./state \) -prune -o -type f -printf '%T@ %s %p\n' )
}
fingerprint() { judged | LC_ALL=C sort | sha256sum | cut -c1-16; }
newest() { judged | sort -n | tail -n 1 | cut -d. -f1; }          # epoch seconds of the last edit
quiet() { local n; n="$(newest)"; [ -n "$n" ] && (( $(date +%s) - n >= QUIET_S )); }
by_hand() { pgrep -f 'bash [^ ]*(tools/release|try_instance)\.sh' >/dev/null; }   # somebody is releasing right now

try_env() {   # how the running test copy was started; the lead passes these by hand at every release
  declare -A v=()
  local k val app voice off
  if [ -r "$TRYENV" ]; then while IFS='=' read -r k val; do [ -n "$k" ] && v[$k]="$val"; done < "$TRYENV"; fi
  if systemctl --user is-active --quiet hemy-try-app.service; then
    app="$(systemctl --user show hemy-try-app.service -p Environment --value)"
    val="$(grep -o 'LLM_BASE_URL=[^ ]*' <<<"$app" | cut -d= -f2-)"; [ -n "$val" ] && v[TRY_LLM]="$val"
    off="$(curl -s -m 5 http://127.0.0.1:8200/api/clock | sed -n 's/.*"offset_minutes":\(-\{0,1\}[0-9]\+\).*/\1/p')"
    [ -n "$off" ] && v[TRY_CLOCK_OFFSET_MIN]="$off"
  fi
  if systemctl --user is-active --quiet hemy-try-voice.service; then
    voice="$(systemctl --user show hemy-try-voice.service -p Environment --value)"
    val="$(grep -o 'PIPER_PORT=[^ ]*' <<<"$voice" | cut -d= -f2-)"
    if [ -n "$val" ]; then v[TRY_SPEAK]=on; v[TRY_PIPER_PORT]="$val"; else v[TRY_SPEAK]=off; unset 'v[TRY_PIPER_PORT]'; fi
    val="$(grep -o 'HEMY_ELEVENLABS_ENV=[^ ]*' <<<"$voice" | cut -d= -f2-)"
    if [ -n "$val" ]; then v[TRY_VOICE_CLOUD_ENV]="$val"; else unset 'v[TRY_VOICE_CLOUD_ENV]'; fi
  fi
  ( umask 077; for k in "${!v[@]}"; do echo "$k=${v[$k]}"; done | LC_ALL=C sort > "$TRYENV.new" ) && mv "$TRYENV.new" "$TRYENV"
  cat "$TRYENV"
}

voice_behind() {  # the real server's voice service (hemy-voice) runs straight from src/: it is behind when its
                  # code is newer than its start. Prints 1 or 0.
  systemctl --user is-active --quiet hemy-voice.service || { echo 0; return; }
  local since code
  since="$(date -d "$(systemctl --user show hemy-voice.service -p ActiveEnterTimestamp --value)" +%s 2>/dev/null)" || { echo 0; return; }
  code="$(/usr/bin/find "$SRC/hemy/voice" "$SRC/hemy/voice_app.py" "$SRC/tools/voice/run_voice.sh" -type f \
            -not -name '*.pyc' -printf '%T@\n' | sort -n | tail -n 1 | cut -d. -f1)"
  if [ -n "$since" ] && [ -n "$code" ] && (( code > since )); then echo 1; else echo 0; fi
}
voice_real() {
  say "restarting hemy-voice (the real server's voice service: its code is newer than its start; Whisper loads in about 11 s)"
  systemctl --user restart hemy-voice.service 9>&- || { say "WARNING: hemy-voice did not restart"; return 1; }
}

set_aside() {   # $1 = a "previous" copy the tool is about to delete: when it has write-protected folders, move it aside
  [ -d "$1" ] || return 0
  [ -n "$(/usr/bin/find "$1" -type d ! -perm -u+w -print -quit 2>/dev/null)" ] || return 0
  local to="${1%.prev}.kept-$(date +%m%d-%H%M%S)"
  mv "$1" "$to" && say "the previous copy $1 has write-protected folders: moved to $to, not deleted"
}

release_real() {
  say "releasing the real server (127.0.0.1:8000)"
  local stamp; stamp="$(cat "$ST/release/RELEASED_AT" 2>/dev/null)"
  set_aside "$ST/release.prev"
  systemd-run --user --scope --quiet "$RELEASE" 2>&1 9>&- | hide >> "$LOG"
  if ok 8000 && [ "$(behind "$REAL")" = 0 ]; then say "real server: current"; return 0; fi
  if ok 8000; then say "real server: NOT released (it still runs the copy from before; see the lines above)"
  elif [ "$(cat "$ST/release/RELEASED_AT" 2>/dev/null)" = "$stamp" ]; then
    say "real server: the tool stopped before the new copy was in place; starting the copy that ran before"
    systemd-run --user --scope --quiet "$RELEASE" --restart 2>&1 9>&- | hide >> "$LOG"
    ok 8000 && say "real server: runs the copy from before again" || say "real server: DOWN, start it by hand: src/tools/release.sh --restart"
  else
    say "real server: the new copy does not answer, putting the previous copy back"
    systemd-run --user --scope --quiet "$RELEASE" --rollback 2>&1 9>&- | hide >> "$LOG"
    ok 8000 && say "real server: runs the previous copy again" || say "real server: DOWN, start it by hand: src/tools/release.sh --restart"
  fi
  note "Hemy: the real server was not updated" "See $LOG"; return 1
}

release_try() {
  say "releasing the test copy (127.0.0.1:8200, https://hemy.vexeralabs.com)"
  local -a e=(); mapfile -t e < <(try_env)
  say "  started as: ${e[*]}"
  local stamp; stamp="$(cat "$TRY/COPIED_AT" 2>/dev/null)"
  set_aside "$ST/try/src.prev"
  systemd-run --user --scope --quiet env "${e[@]}" "$TRYTOOL" restart 2>&1 9>&- | hide >> "$LOG"
  if ok 8200 && [ "$(behind "$TRY")" = 0 ]; then say "test copy: current"; return 0; fi
  if ok 8200; then say "test copy: NOT released (it still runs the copy from before; see the lines above)"
  elif [ "$(cat "$TRY/COPIED_AT" 2>/dev/null)" = "$stamp" ]; then
    say "test copy: the tool stopped before the new copy was in place; starting the copy that ran before"
    systemd-run --user --scope --quiet env "${e[@]}" "$TRYTOOL" restart --keep 2>&1 9>&- | hide >> "$LOG"
    ok 8200 && say "test copy: runs the copy from before again" || say "test copy: DOWN, start it by hand: $TRYTOOL start --keep"
  else
    say "test copy: the new copy does not answer, putting the previous copy back"
    systemd-run --user --scope --quiet env "${e[@]}" "$TRYTOOL" rollback 2>&1 9>&- | hide >> "$LOG"
    ok 8200 && say "test copy: runs the previous copy again" || say "test copy: DOWN, start it by hand: $TRYTOOL start --keep"
  fi
  note "Hemy: the test copy was not updated" "See $LOG"; return 1
}

round() {
  [ -e "$PAUSE" ] && [ "$FORCE" = 0 ] && return 0
  local br bt bv fp m
  br="$(behind "$REAL")"; bt="$(behind "$TRY")"; bv="$(voice_behind)"
  [ "$br" = 0 ] && [ "$bt" = 0 ] && [ "$bv" = 0 ] && return 0
  [ "$FORCE" = 1 ] || quiet || return 0
  by_hand && return 0
  fp="$(fingerprint)"
  [ "$FORCE" = 0 ] && [ "$(cat "$BAD" 2>/dev/null)" = "$fp" ] && return 0
  m="$(mem_mb)"
  if (( m < MIN_MEM_MB )); then
    [ "$LOWMEM_SAID" = 1 ] || say "waiting: only $m MB of memory available, the tests are not started below $MIN_MEM_MB MB"
    LOWMEM_SAID=1; return 0
  fi
  LOWMEM_SAID=0
  say "src/ is ahead: real server $br file(s) behind, test copy $bt file(s) behind, real voice service $([ "$bv" = 0 ] && echo current || echo behind). Running the tests"
  if ! ( cd "$SRC" && LLM_BASE_URL=http://127.0.0.1:9/v1 "$PY" -m pytest tests -q -p no:cacheprovider ) > "$TESTLOG" 2>&1 9>&-; then
    echo "$fp" > "$BAD"
    say "NOT released: the tests fail on this state of src/ ($(tail -n 1 "$TESTLOG")). Details: $TESTLOG"
    note "Hemy: not released, the tests fail" "$(tail -n 1 "$TESTLOG")"
    return 1
  fi
  say "tests: $(tail -n 1 "$TESTLOG")"
  if [ "$(fingerprint)" != "$fp" ]; then say "src/ changed during the tests: next try when it is quiet again"; return 0; fi
  by_hand && { say "somebody is releasing by hand: next try later"; return 0; }
  rm -f "$BAD"
  local rc=0
  [ "$br" = 0 ] || release_real || rc=1
  [ "$bv" = 0 ] || voice_real || rc=1
  [ "$bt" = 0 ] || release_try || rc=1
  return $rc
}

status() {
  local n; n="$(newest)"
  echo "source      $SRC   last edit $(date -d "@$n" '+%H:%M:%S')"
  local name port copy stamp b
  for name in real test; do
    if [ "$name" = real ]; then port=8000; copy="$REAL"; stamp="$(cat "$ST/release/RELEASED_AT" 2>/dev/null)"
    else port=8200; copy="$TRY"; stamp="$(cat "$TRY/COPIED_AT" 2>/dev/null)"; fi
    b="$(behind "$copy")"
    printf '%-11s 127.0.0.1:%s   %s   released %s   %s\n' "$name" "$port" \
      "$([ "$b" = 0 ] && echo current || echo "$b file(s) BEHIND")" "${stamp:-?}" "$(ok "$port" && echo answers || echo 'NO ANSWER')"
    [ "$b" = 0 ] || changes "$copy" | head -n 8 | sed 's/^/              /'
  done
  echo "            the public address https://hemy.vexeralabs.com is the test copy"
  echo "real voice  hemy-voice $(systemctl --user is-active hemy-voice.service 2>/dev/null || true), $([ "$(voice_behind)" = 0 ] && echo current || echo 'code newer than its start: BEHIND')"
  printf 'keeper      %s%s\n' "$(systemctl --user is-active "$UNIT.service" 2>/dev/null || true)" \
    "$([ -e "$PAUSE" ] && echo ', PAUSED (deploy/keep_current.sh resume)')"
  [ -r "$LOG" ] && { echo "last lines of $LOG:"; tail -n 6 "$LOG" | sed 's/^/  /'; }
}

mkdir -p "$ST"; ( umask 077; : >> "$LOG" ); chmod 600 "$LOG"
[ -x "$PY" ] || die "no Python venv at $PY"
case "${1:-}" in
  status) status ;;
  once)
    exec 9>"$LOCK"; flock -n 9 || die "the keeper is in a round right now; look at: $0 status"
    FORCE=1; round; rc=$?; flock -u 9; status; exit $rc ;;
  loop)
    exec 9>"$LOCK"
    say "keeper started (looks every $EVERY_S s; releases after $QUIET_S s without an edit and a passing test suite)"
    while :; do
      if flock -n 9; then round; flock -u 9; fi
      sleep "$EVERY_S"
    done ;;
  start)
    systemctl --user is-active --quiet "$UNIT.service" && { echo "$UNIT already runs"; exit 0; }
    systemd-run --user --quiet --unit="$UNIT" --collect -p Restart=always -p RestartSec=20 \
      -p Description="Keeps Hemy's real server (8000) and test copy (8200) on the code in src/, tests first" \
      -p WorkingDirectory="$REPO" --setenv=HOME="$HOME" \
      --setenv=KEEP_QUIET_S="$QUIET_S" --setenv=KEEP_EVERY_S="$EVERY_S" --setenv=KEEP_MIN_MEM_MB="$MIN_MEM_MB" \
      "$REPO/deploy/keep_current.sh" loop || die "could not start $UNIT"
    echo "started $UNIT (log $LOG; stop: $0 stop)" ;;
  stop) systemctl --user stop "$UNIT.service" 2>/dev/null && echo "stopped $UNIT" || echo "$UNIT was not running" ;;
  pause) : > "$PAUSE"; say "paused: nothing is released until 'resume'" ;;
  resume) rm -f "$PAUSE"; say "resumed" ;;
  *) sed -n '2,15p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 2 ;;
esac
