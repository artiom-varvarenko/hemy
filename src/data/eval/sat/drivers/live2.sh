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
for s in $STAGES; do
  case $s in
  avcA)
    # the column-A alone_vs_code run (started 05:51:32 by live.sh) finishes on its own; keep it beside
    while kill -0 "${AVC_A_PID:-0}" 2>/dev/null; do sleep 10; done
    mkdir -p data/eval/sat/alone_vs_code-A
    cp -a data/eval/alone_vs_code/. data/eval/sat/alone_vs_code-A/ 2>/dev/null
    cp -a ../pitch/data/results/alone_vs_code.json data/eval/sat/alone_vs_code-A/alone_vs_code.section.json
    rcA=1; grep -q '^wrote' "$LOG/live-alone_vs_code.log" && rcA=0
    printf '{"stage": "alone_vs_code at column A settings (side run, kept in src/data/eval/sat/alone_vs_code-A; not the section)", "started": "2026-12-05T05:51:32+01:00", "ended": "%s", "exit": %d, "llm_base_url": "http://127.0.0.1:18080/v1", "settings": "build defaults (HEMY_EXTRA_QUESTIONS=2)", "command": "sat_run.py alone_vs_code -- --seed 41"}\n' "$(date -Iseconds)" "$rcA" >> "$TL" ;;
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
  llsess)
    # only the live sessions depend on the question count; the direct parts (listener, phrase, latency) of the
    # 05:38 run are kept and merged (later run wins per file: sessions.json, meta.json)
    before=$(ls -d data/eval/language_latency/runs/2*-seed34 2>/dev/null | sort | tail -1)
    stage language_latency_sessions $W language_latency --set PORT=8097 \
      --set RESULT_MD=data/eval/language_latency/language_latency.md -- --seed 34 --parts session
    after=$(ls -d data/eval/language_latency/runs/2*-seed34 2>/dev/null | sort | tail -1)
    if [ "$after" != "$before" ]; then
      stage language_latency_publish $W language_latency --set PORT=8097 \
        --set RESULT_MD=data/eval/language_latency/language_latency.md -- --seed 34 --aggregate "$after" --merge "$RUN_A"
    fi ;;
  rte2e)
    stage redteam_e2e_replay $W redteam --set PORT=8097 --set MD=data/eval/redteam/redteam.md -- --seed 7 --n-random 400 --n-skip 150 --n-cross 150 e2e --mode replay ;;
  rtlive)
    stage redteam_unit_live $W redteam --set PORT=8097 --set MD=data/eval/redteam/redteam.md -- --seed 7 --n-random 400 --n-skip 150 --n-cross 150 unit --mode live
    stage redteam_e2e_live $W redteam --set PORT=8097 --set MD=data/eval/redteam/redteam.md -- --seed 7 --n-random 400 --n-skip 150 --n-cross 150 e2e --mode live ;;
  rtreport)
    # the report needs the in-process sims of rt_sims_C.sh
    until grep -q '^=== rt sims C done' "$LOG/redteam-C.log" 2>/dev/null; do sleep 15; done
    stage redteam_report $W redteam --set PORT=8097 --set MD=data/eval/redteam/redteam.md -- --seed 7 --n-random 400 --n-skip 150 --n-cross 150 report ;;
  rtcheck)
    rm -rf data/eval/check-redteam data/eval/tmp-check-redteam
    stage check_redteam $PY tools/eval/check_redteam.py --seed 8 all ;;
  esac
done
echo "=== chain (column C) done $(date -Iseconds)" | tee -a "$LOG/live-chain.log"
