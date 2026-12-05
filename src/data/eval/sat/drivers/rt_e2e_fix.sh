#!/usr/bin/env bash
# Live sections of docs/EVAL.md on the released tree, column C (HEMY_EXTRA_QUESTIONS=0 from LIVE-COUNT.md at 05:52,
# HEMY_KEY_NEEDS_STAY_FACT=off), settings read from $EV/live_env before each stage. Started 05:55 after live.sh.
# Model URL is read from $EV/llm_url before each stage (switch to the Mac Studio by writing that file).
set -u
SRC=/home/user/projects/hack-apertus-basel/hemy/src
PY=/home/user/projects/hack-apertus-basel/hemy/.venv/bin/python
EV=/tmp/claude-1000/s/965696757333/scratchpad/morning/eval
LOG=$EV/logs
TL=$SRC/data/eval/sat/live_timeline.jsonl
mkdir -p "$LOG" "$(dirname "$TL")"
[ -f "$EV/llm_url" ] || echo "http://127.0.0.1:18080/v1" > "$EV/llm_url"
cd "$SRC"
STAGES="${STAGES:-avc avccheck llsess rte2e rtlive rtreport rtcheck}"

stage() {  # name, command...
  local name=$1; shift
  # memory rule: under 4 GiB wait; after at least a minute of waiting a light stage (one tool process, at most one
  # test server, about 0.3 GB) starts if at least 3.5 GiB are available; the start is logged
  local waited=0 kb
  while :; do
    kb=$(awk '/MemAvailable/{print $2}' /proc/meminfo)
    [ "$kb" -ge 4194304 ] && break
    if [ "$waited" -ge 60 ] && [ "$kb" -ge 3145728 ]; then   # 3 GiB for a light stage (the guard acts at 1.5 GiB)
      echo "memory: $((kb / 1024)) MB available after ${waited} s of waiting; starting $name (light stage)" >> "$LOG/live-chain.log"; break
    fi
    sleep 30; waited=$((waited + 30))
  done
  # port 8096 is Jellyfin's (a user service); every server of this role runs on 8097, one at a time
  while ss -ltn | grep -q ':8097 '; do echo "port 8097 busy, waiting" >> "$LOG/live-chain.log"; sleep 30; done
  local url; url=$(cat "$EV/llm_url")
  local t0; t0=$(date -Iseconds)
  local senv=""; [ -f "$EV/live_env" ] && senv=$(grep -E '^HEMY_[A-Z_]+=[A-Za-z0-9]+$' "$EV/live_env" | tr '\n' ' ')
  echo "=== $name start $t0 llm $url settings [$senv]" | tee -a "$LOG/live-chain.log"
  env $senv LLM_BASE_URL="$url" LLM_NAME=apertus LLM_API_KEY=none "$@" > "$LOG/live-$name.log" 2>&1
  local rc=$?
  local t1; t1=$(date -Iseconds)
  echo "=== $name end $t1 rc=$rc" | tee -a "$LOG/live-chain.log"
  printf '{"stage": "%s", "started": "%s", "ended": "%s", "exit": %d, "llm_base_url": "%s", "settings": "%s", "command": "%s"}\n' \
    "$name" "$t0" "$t1" "$rc" "$url" "${senv:-build defaults}" "$*" >> "$TL"
}

W="$PY tools/eval/sat_run.py"
RUN_A=data/eval/language_latency/runs/20261205-053834-seed34
# After the recount (07:1x): the two end-to-end stages again with the staff login off (redteam.py now sets
# HEMY_STAFF_TOKEN=off on its trial and stops on a refused reset). Replay needs no model; live runs on the
# Mac Studio (18091) because teammates may use the laptop's slot from 07:00.
W="$PY tools/eval/sat_run.py"
R="redteam --set PORT=8097 --set MD=data/eval/redteam/redteam.md -- --seed 7 --n-random 400 --n-skip 150 --n-cross 150"
echo "http://127.0.0.1:18080/v1" > "$EV/llm_url"
stage redteam_e2e_replay_staffoff $W $R e2e --mode replay
echo "http://127.0.0.1:18091/v1" > "$EV/llm_url"
stage redteam_e2e_live_staffoff $W $R e2e --mode live
stage redteam_report_staffoff $W $R report
stage check_redteam_recompute $PY tools/eval/check_redteam.py --seed 8 recompute
stage check_redteam_leakscan $PY tools/eval/check_redteam.py --seed 8 leak-scan
stage check_redteam_derive $PY tools/eval/check_redteam.py --seed 8 derive
echo "=== rt e2e fix done $(date -Iseconds)" | tee -a "$LOG/live-chain.log"
