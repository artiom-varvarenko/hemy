#!/usr/bin/env bash
# Red team, the in-process simulations, again at column C (HEMY_EXTRA_QUESTIONS=0, HEMY_KEY_NEEDS_STAY_FACT=off), with
# Friday's sizes (--n-random 400 --n-skip 150 --n-cross 150; plant 200, long stay 1000 are the defaults). No port.
# The column-A rows of 05:34-05:44 (defaults 250/100/100) are kept in src/data/eval/sat/redteam-A/.
set -u
SRC=/home/user/projects/hack-apertus-basel/hemy/src
PY=/home/user/projects/hack-apertus-basel/hemy/.venv/bin/python
LOG=/tmp/claude-1000/s/965696757333/scratchpad/morning/eval/logs
TL=$SRC/data/eval/sat/live_timeline.jsonl
cd "$SRC"
mkdir -p data/eval/sat/redteam-A
cp -a data/eval/redteam/. data/eval/sat/redteam-A/
for step in sim sim-longstay sim-plant; do
  t0=$(date -Iseconds)
  echo "=== rt $step (C) start $t0" >> "$LOG/redteam-C.log"
  env HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off $PY tools/eval/sat_run.py redteam --set PORT=8097 \
    --set MD=data/eval/redteam/redteam.md -- --seed 7 --n-random 400 --n-skip 150 --n-cross 150 $step >> "$LOG/redteam-C.log" 2>&1
  rc=$?
  t1=$(date -Iseconds)
  echo "=== rt $step (C) end $t1 rc=$rc" >> "$LOG/redteam-C.log"
  printf '{"stage": "redteam %s (no model, in-process)", "started": "%s", "ended": "%s", "exit": %d, "llm_base_url": "none", "settings": "HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off", "command": "sat_run.py redteam --seed 7 --n-random 400 --n-skip 150 --n-cross 150 %s"}\n' \
    "$step" "$t0" "$t1" "$rc" "$step" >> "$TL"
done
echo "=== rt sims C done $(date -Iseconds)" >> "$LOG/redteam-C.log"
