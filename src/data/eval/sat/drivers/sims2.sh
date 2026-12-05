#!/usr/bin/env bash
# Evaluation role, Sat 5 Dec 2026, 05:51: continuation of sims.sh for C and D (same commands) with the relaxed memory
# rule of live.sh: under 4 GiB wait; after at least a minute start if 3.5 GiB or more are available (logged).
# Simulation: simulate.py --seed 1 --jobs 5 (5 worker processes). Attackers: check_simulation.py attack, one process
# at a time (the 6th). Default server rules of the build (no --engine, no --evening-server).
set -u
SRC=/home/user/projects/hack-apertus-basel/hemy/src
PY=/home/user/projects/hack-apertus-basel/hemy/.venv/bin/python
OUT=$SRC/data/eval/sat
LOG=/tmp/claude-1000/s/965696757333/scratchpad/morning/eval/logs
mkdir -p "$OUT" "$LOG"
declare -A EXTRA=([A]=2 [B]=2 [C]=0 [D]=0)
declare -A FACT=([A]=off [B]=on [C]=off [D]=on)
ORDER="${ORDER:-C D}"

record() {  # $1 folder $2 setting $3 command $4 start $5 end $6 exit
  "$PY" - "$@" <<'PY'
import hashlib, json, sys, pathlib
folder, setting, cmd, t0, t1, rc = sys.argv[1:7]
src = pathlib.Path("/home/user/projects/hack-apertus-basel/hemy/src")
files = sorted([*src.glob("hemy/*.py"), src / "questions.yaml", src / "tools/gen_hotel.py",
                src / "tools/eval/simulate.py", src / "tools/eval/check_simulation.py"])
rel = pathlib.Path("/home/user/projects/hack-apertus-basel/hemy/state/release/src")
code = {}
for f in files:
    k = str(f.relative_to(src)); h = hashlib.sha256(f.read_bytes()).hexdigest()[:12]
    r = rel / k
    code[k] = {"sha256_12": h, "same_as_release_snapshot": r.exists() and hashlib.sha256(r.read_bytes()).hexdigest()[:12] == h}
EX = {"A": "2", "B": "2", "C": "0", "D": "0"}; FA = {"A": "off", "B": "on", "C": "off", "D": "on"}
p = pathlib.Path(folder); p.mkdir(parents=True, exist_ok=True)
runs = json.loads((p / "RUN.json").read_text()) if (p / "RUN.json").exists() else []
runs.append({"setting": setting, "env": {"HEMY_EXTRA_QUESTIONS": EX[setting], "HEMY_KEY_NEEDS_STAY_FACT": FA[setting]},
             "other_settings": "every other HEMY_* unset: the build's defaults; server rules: LostKeyEngine defaults (no --engine, no --evening-server)",
             "command": cmd, "started": t0, "ended": t1, "exit": int(rc), "code": code})
(p / "RUN.json").write_text(json.dumps(runs, indent=1) + "\n")
PY
}


memwait() {  # $1 what
  local waited=0 kb
  while :; do
    kb=$(awk '/MemAvailable/{print $2}' /proc/meminfo)
    [ "$kb" -ge 4194304 ] && return 0
    if [ "$waited" -ge 60 ] && [ "$kb" -ge 3670016 ]; then
      echo "memory: $((kb / 1024)) MB available after ${waited} s of waiting; starting $1" >> "$LOG/driver.log"; return 0
    fi
    sleep 30; waited=$((waited + 30))
  done
}

attack_queue() {
  for S in $ORDER; do
    for spec in "7 1000" "2 2000"; do
      set -- $spec; seed=$1; base=$2
      for kind in odd_one_out rank_learner; do
        memwait "attack $S seed $seed $kind"
        cmd="env HEMY_EXTRA_QUESTIONS=${EXTRA[$S]} HEMY_KEY_NEEDS_STAY_FACT=${FACT[$S]} $PY tools/eval/check_simulation.py attack --seed $seed --hotel-base $base --kinds $kind --out $OUT/check-simulation-$S"
        t0=$(date -Iseconds)
        (cd "$SRC" && env HEMY_EXTRA_QUESTIONS=${EXTRA[$S]} HEMY_KEY_NEEDS_STAY_FACT=${FACT[$S]} \
          "$PY" tools/eval/check_simulation.py attack --seed $seed --hotel-base $base --kinds $kind \
          --out "$OUT/check-simulation-$S") > "$LOG/attack-$S-seed$seed-$kind.log" 2>&1
        rc=$?
        record "$OUT/check-simulation-$S" "$S" "$cmd" "$t0" "$(date -Iseconds)" "$rc"
      done
    done
  done
  echo "attack queue (C, D) done $(date -Iseconds)" >> "$LOG/driver.log"
}

sim_queue() {
  # sims.sh's queues were stopped at 05:52 (their bash only; sim B's python kept running): wait for sim B here
  while kill -0 "$B_PID" 2>/dev/null; do sleep 10; done
  if grep -q '^done in' "$LOG/sim-B.log" && [ -f "$OUT/simulation-B/simulation.json" ]; then rc=0; else rc=1; fi
  record "$OUT/simulation-B" B "env HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=on $PY tools/eval/simulate.py --seed 1 --jobs 5 --out $OUT/simulation-B" "$B_T0" "$(date -Iseconds)" "$rc"
  echo "sim B end rc=$rc $(date -Iseconds) (recorded by sims2.sh; rc from the log's 'done in' line and simulation.json)" >> "$LOG/driver.log"
  prev=B
  for S in $ORDER; do
    memwait "sim $S"
    if [ -d "$OUT/simulation-$prev/tmp-simulate/hotels" ] && [ ! -d "$OUT/simulation-$S/tmp-simulate/hotels" ]; then
      mkdir -p "$OUT/simulation-$S/tmp-simulate" && cp -a "$OUT/simulation-$prev/tmp-simulate/hotels" "$OUT/simulation-$S/tmp-simulate/"
    fi
    cmd="env HEMY_EXTRA_QUESTIONS=${EXTRA[$S]} HEMY_KEY_NEEDS_STAY_FACT=${FACT[$S]} $PY tools/eval/simulate.py --seed 1 --jobs 5 --out $OUT/simulation-$S"
    echo "sim $S start $(date -Iseconds)" >> "$LOG/driver.log"
    t0=$(date -Iseconds)
    (cd "$SRC" && env HEMY_EXTRA_QUESTIONS=${EXTRA[$S]} HEMY_KEY_NEEDS_STAY_FACT=${FACT[$S]} \
      "$PY" tools/eval/simulate.py --seed 1 --jobs 5 --out "$OUT/simulation-$S") > "$LOG/sim-$S.log" 2>&1
    rc=$?
    record "$OUT/simulation-$S" "$S" "$cmd" "$t0" "$(date -Iseconds)" "$rc"
    echo "sim $S end rc=$rc $(date -Iseconds)" >> "$LOG/driver.log"
    prev=$S
  done
}

B_PID=${B_PID:?pid of sim B simulate.py}; B_T0=${B_T0:?start of sim B}
sim_queue &
attack_queue &
wait
echo "all done (sims2.sh) $(date -Iseconds)" >> "$LOG/driver.log"
