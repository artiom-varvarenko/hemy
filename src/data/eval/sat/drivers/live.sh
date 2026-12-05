#!/usr/bin/env bash
# Live sections of docs/EVAL.md on the released tree, column A (every HEMY_* setting at the build's default).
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
STAGES="${STAGES:-ll llcheck avc avccheck rtlive rtreport rtcheck}"

stage() {  # name, command...
  local name=$1; shift
  # memory rule: under 4 GiB wait; after at least a minute of waiting a light stage (one tool process, at most one
  # test server, about 0.3 GB) starts if at least 3.5 GiB are available; the start is logged
  local waited=0 kb
  while :; do
    kb=$(awk '/MemAvailable/{print $2}' /proc/meminfo)
    [ "$kb" -ge 4194304 ] && break
    if [ "$waited" -ge 60 ] && [ "$kb" -ge 3670016 ]; then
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
for s in $STAGES; do
  case $s in
  ll)
    rm -rf data/eval/language_latency/runs data/eval/tmp-language_latency/state
    rm -f data/eval/tmp-language_latency/hotel/catalog.yaml data/eval/tmp-language_latency/hotel/info.yaml
    stage language_latency $W language_latency --set PORT=8097 \
      --set RESULT_MD=data/eval/language_latency/language_latency.md -- --seed 34 --write ;;
  llcheck)
    rm -rf data/eval/check-language_latency data/eval/tmp-check-language_latency/state data/eval/tmp-check-language_latency/hotel-orig-copy
    rm -f data/eval/tmp-check-language_latency/hotel/catalog.yaml data/eval/tmp-check-language_latency/hotel/info.yaml
    stage check_language_latency $PY tools/eval/check_language_latency.py --seed 34
    stage check_language_latency_oracle $PY tools/eval/check_language_latency.py --oracle-replay 5 ;;
  avc)
    rm -rf data/eval/alone_vs_code data/eval/tmp-alone_vs_code
    stage alone_vs_code $W alone_vs_code --set MD_OUT=data/eval/alone_vs_code/alone_vs_code.md -- --seed 41 ;;
  avccheck)
    rm -rf data/eval/check_alone_vs_code data/eval/tmp-check_alone_vs_code
    stage avc_verify $PY tools/eval/check_alone_vs_code.py verify
    stage avc_giveaways $PY tools/eval/check_alone_vs_code.py giveaways
    stage avc_rerun_replay $PY tools/eval/check_alone_vs_code.py rerun --mode replay
    stage avc_rerun_live $PY tools/eval/check_alone_vs_code.py rerun --mode live --limit 20
    stage avc_recall $PY tools/eval/check_alone_vs_code.py recall --seed 41 --reps 10
    stage avc_match $PY tools/eval/check_alone_vs_code.py match
    stage avc_newseed $PY tools/eval/check_alone_vs_code.py newseed --seed 43 --hotel-seed 12 ;;
  rtlive)
    stage redteam_unit_live $W redteam --set PORT=8097 --set MD=data/eval/redteam/redteam.md -- --seed 7 unit --mode live
    stage redteam_e2e_live $W redteam --set PORT=8097 --set MD=data/eval/redteam/redteam.md -- --seed 7 e2e --mode live ;;
  rtreport)
    stage redteam_report $W redteam --set PORT=8097 --set MD=data/eval/redteam/redteam.md -- --seed 7 report ;;
  rtcheck)
    rm -rf data/eval/check-redteam data/eval/tmp-check-redteam
    stage check_redteam $PY tools/eval/check_redteam.py --seed 8 all ;;
  esac
done
echo "=== chain done $(date -Iseconds)" | tee -a "$LOG/live-chain.log"
