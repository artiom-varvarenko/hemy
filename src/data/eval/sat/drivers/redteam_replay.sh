#!/usr/bin/env bash
# Red team, the parts without a model (column A: every setting at the build's default). Port 8097.
set -u
SRC=/home/user/projects/hack-apertus-basel/hemy/src
PY=/home/user/projects/hack-apertus-basel/hemy/.venv/bin/python
LOG=/tmp/claude-1000/s/965696757333/scratchpad/morning/eval/logs
cd "$SRC"
rm -rf data/eval/redteam data/eval/tmp-redteam    # Friday's copies: data/eval-fri-evening/
W="$PY tools/eval/sat_run.py redteam --set PORT=8097 --set MD=data/eval/redteam/redteam.md --"
for step in "setup" "corpus" "unit --mode replay" "e2e --mode replay" "sim" "sim-longstay" "sim-plant"; do
  echo "=== $step $(date -Iseconds)"
  $W --seed 7 $step || echo "!!! $step exit $?"
done
echo "=== done $(date -Iseconds)"
