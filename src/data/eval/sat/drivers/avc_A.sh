#!/usr/bin/env bash
# Alone vs code as the section at column A (HEMY_EXTRA_QUESTIONS=2, HEMY_KEY_NEEDS_STAY_FACT=off), Sat 5 Dec ~07:45.
# 1. the column-C section is kept in src/data/eval/sat/alone_vs_code-C/ (files, section json, checker folder)
# 2. the main run of the 05:51 side run at A (laptop 18080, 86 of 86 sessions, 402 calls all status 200, the same
#    corpus as C) is restored as the section's main run (no model call)
# 3. the replay arm at A (no model), the one-message format at A on the Mac Studio (18091; it feeds the code's own
#    A-setting session to Apertus, so it depends on the question count), rescore
# 4. the checker's stages at A: model-free ones and the model ones on 18091
set -u
SRC=/home/user/projects/hack-apertus-basel/hemy/src
PY=/home/user/projects/hack-apertus-basel/hemy/.venv/bin/python
EV=/tmp/claude-1000/s/965696757333/scratchpad/morning/eval
LOG=$EV/logs
TL=$SRC/data/eval/sat/live_timeline.jsonl
cd "$SRC"
AENV="HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off"
MAC=http://127.0.0.1:18091/v1

run() {  # name url(none = no model call) cmd...
  local name=$1 url=$2; shift 2
  local t0; t0=$(date -Iseconds)
  echo "=== $name (A) start $t0 llm $url" >> "$LOG/avc-A.log"
  env $AENV LLM_BASE_URL="$MAC" LLM_NAME=apertus LLM_API_KEY=none "$@" > "$LOG/avcA-$name.log" 2>&1
  local rc=$?
  local t1; t1=$(date -Iseconds)
  echo "=== $name (A) end $t1 rc=$rc" >> "$LOG/avc-A.log"
  printf '{"stage": "%s at column A", "started": "%s", "ended": "%s", "exit": %d, "llm_base_url": "%s", "settings": "%s", "command": "%s", "column": "A"}\n' \
    "$name" "$t0" "$t1" "$rc" "$url" "$AENV" "$*" >> "$TL"
  return $rc
}

K=data/eval/sat/alone_vs_code-C
if [ ! -e "$K" ]; then
  mkdir -p "$K"
  cp -a data/eval/alone_vs_code "$K/alone_vs_code"
  cp -a data/eval/check_alone_vs_code "$K/check_alone_vs_code"
  cp -a ../pitch/data/results/alone_vs_code.json "$K/alone_vs_code.section.json"
fi
rm -rf data/eval/alone_vs_code data/eval/check_alone_vs_code data/eval/tmp-check_alone_vs_code
mkdir -p data/eval/alone_vs_code
for f in corpus.jsonl sessions.jsonl calls.jsonl run_meta.json; do cp -a data/eval/sat/alone_vs_code-A/$f data/eval/alone_vs_code/; done
printf '{"stage": "alone_vs_code main run at column A restored from the 05:51 side run (laptop 18080) as the section", "started": "2026-12-05T05:51:32+01:00", "ended": "2026-12-05T05:55:04+01:00", "exit": 0, "llm_base_url": "http://127.0.0.1:18080/v1", "settings": "%s", "command": "sat_run.py alone_vs_code -- --seed 41 (restored %s)", "column": "A"}\n' "$AENV" "$(date -Iseconds)" >> "$TL"

W="$PY tools/eval/sat_run.py alone_vs_code --set MD_OUT=data/eval/alone_vs_code/alone_vs_code.md --"
run alone_vs_code_replay none $W --seed 41 --mode replay
# one model slot: wait until the red team's e2e live run (rt_A.sh) has ended, so that neither run's calls queue
# behind the other's (the e2e server runs production timeouts and a circuit breaker)
until grep -q '^=== e2e_live (A) end' "$LOG/rt-A.log" 2>/dev/null; do sleep 15; done
run alone_vs_code_one_message "$MAC" $W --seed 41 --a-single --base-url "$MAC"
C="$PY tools/eval/check_alone_vs_code.py"
run avc_verify none $C verify
run avc_giveaways none $C giveaways
run avc_rerun_replay none $C rerun --mode replay
run avc_rerun_live "$MAC" $C rerun --mode live --limit 20 --base-url "$MAC"
run avc_recall "$MAC" $C recall --seed 41 --reps 10 --base-url "$MAC"
run avc_match "$MAC" $C match --base-url "$MAC"
run avc_newseed "$MAC" $C newseed --seed 43 --hotel-seed 12 --base-url "$MAC"
echo "=== avc A done $(date -Iseconds)" >> "$LOG/avc-A.log"
