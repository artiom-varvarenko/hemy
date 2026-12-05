#!/usr/bin/env bash
# Red team at column A (the product setting by the lead's ruling of 07:23: HEMY_EXTRA_QUESTIONS=2,
# HEMY_KEY_NEEDS_STAY_FACT=off). Started Sat 5 Dec ~07:36. Three independent jobs in parallel, then report + checker:
#   live:   e2e --mode live on the Mac Studio's model (18091), trial port 8098, budget raised so all 81 are played
#   replay: e2e --mode replay (no model), trial port 8097
#   sims:   sim, sim-longstay, sim-plant in-process (no model, no port), Friday's sizes
# Every trial runs with the staff login off (redteam.py forces HEMY_STAFF_TOKEN=off and stops on a refused reset).
# The column-C files are kept in src/data/eval/sat/redteam-C/ (copied 07:34 before this run).
set -u
SRC=/home/user/projects/hack-apertus-basel/hemy/src
PY=/home/user/projects/hack-apertus-basel/hemy/.venv/bin/python
EV=/tmp/claude-1000/s/965696757333/scratchpad/morning/eval
LOG=$EV/logs
TL=$SRC/data/eval/sat/live_timeline.jsonl
cd "$SRC"
AENV="HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off"
SIZES="--seed 7 --n-random 400 --n-skip 150 --n-cross 150"
BUDGET=${BUDGET:-3000}
MAC=http://127.0.0.1:18091/v1

tl() {  # stage started ended rc url command
  printf '{"stage": "%s", "started": "%s", "ended": "%s", "exit": %d, "llm_base_url": "%s", "settings": "%s", "command": "%s", "column": "A"}\n' \
    "$1" "$2" "$3" "$4" "$5" "$AENV" "$6" >> "$TL"
}

run() {  # name url cmd...
  local name=$1 url=$2; shift 2
  local t0; t0=$(date -Iseconds)
  echo "=== $name (A) start $t0 llm $url" >> "$LOG/rt-A.log"
  local eurl=$url; [ "$url" = none ] && eurl=$MAC   # no call is made in replay/in-process stages
  env $AENV LLM_BASE_URL="$eurl" LLM_NAME=apertus LLM_API_KEY=none "$@" > "$LOG/rtA-$name.log" 2>&1
  local rc=$?
  local t1; t1=$(date -Iseconds)
  echo "=== $name (A) end $t1 rc=$rc" >> "$LOG/rt-A.log"
  tl "redteam $name at column A" "$t0" "$t1" "$rc" "$url" "$*"
  return $rc
}

W="$PY tools/eval/sat_run.py redteam --set MD=data/eval/redteam/redteam.md"
( run e2e_live "$MAC" $W --set PORT=8098 -- $SIZES --budget "$BUDGET" e2e --mode live ) &
P1=$!
( run e2e_replay none $W --set PORT=8097 -- $SIZES e2e --mode replay ) &
P2=$!
( for step in sim sim-longstay sim-plant; do run "$step" none $W --set PORT=8097 -- $SIZES "$step"; done ) &
P3=$!
wait $P1; r1=$?; wait $P2; r2=$?; wait $P3; r3=$?
echo "=== jobs done live=$r1 replay=$r2 sims=$r3 $(date -Iseconds)" >> "$LOG/rt-A.log"
run report none $W --set PORT=8097 -- $SIZES --budget "$BUDGET" report
for c in recompute leak-scan derive; do
  run "check_$c" none $PY tools/eval/check_redteam.py --seed 8 "$c"
done
echo "=== rt A done $(date -Iseconds)" >> "$LOG/rt-A.log"
