#!/usr/bin/env bash
# check_simulation.py recompute on one column's own files (no model, about 6 s); writes check-simulation-<S>/check-simulation/recompute.json
S=$1
cd /home/user/projects/hack-apertus-basel/hemy/src || exit 1
../.venv/bin/python tools/eval/sat_run.py check_simulation --set ORIG_JSON=data/eval/sat/simulation-$S/simulation.json \
  --set ORIG_DATA=data/eval/sat/simulation-$S/simulation -- --seed 1 recompute --out data/eval/sat/check-simulation-$S \
  > /tmp/claude-1000/s/965696757333/scratchpad/morning/eval/logs/recompute-$S.log 2>&1
echo "recompute $S rc=$? $(date -Iseconds)"
