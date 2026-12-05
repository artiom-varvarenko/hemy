#!/usr/bin/env bash
# CPU encoder micro-benchmark (docs/voice/bench.md, section 3.5): one Whisper large-v3-turbo encoder pass on the CPU,
# 8 threads, int8, under three settings, started one after another so they see similar load:
#   default (OpenMP threads spin while waiting) and OMP_WAIT_POLICY=PASSIVE, twice each, interleaved;
#   then CT2_USE_MKL=1 (Intel MKL instead of oneDNN on this AMD CPU) once.
# One JSON line per run goes to $HEMY_ENCODER_OUT (default src/data/eval/voice/bench_encoder.jsonl; overwritten).
# Run it when nothing else of ours is using the CPU; the load average is stored with every line. About 3 minutes on
# a quiet laptop; HEMY_SKIP_MKL=1 leaves out the slow MKL run.
#   [HEMY_ENCODER_OUT=...] [HEMY_SKIP_MKL=1] src/tools/voice/bench_encoder_runs.sh [repeats]
set -u
cd "$(dirname "$0")/../../.."   # hemy/
OUT=${HEMY_ENCODER_OUT:-src/data/eval/voice/bench_encoder.jsonl}
WAV=src/data/eval/voice/audio/fleurs/de_de/10004059102127011984.wav   # FLEURS de_de test clip; its first 3 s of speech
REPEATS=${1:-4}
: > "$OUT"
run() {  # label, repeats, env assignments...
  local label=$1 reps=$2; shift 2
  local t0 line
  t0=$(date +%T)
  line=$(env "$@" .venv/bin/python -I src/tools/voice/bench_encoder.py 8 int8 "$WAV" "$reps" 2>/dev/null | tail -1)
  printf '{"label": "%s", "started": "%s", "result": %s}\n' "$label" "$t0" "${line:-null}" >> "$OUT"
  echo "$label: $line"
}
for i in 1 2; do
  run "default (OpenMP spin), 8 threads, run $i" "$REPEATS" HEMY_X=1
  run "OMP_WAIT_POLICY=PASSIVE, 8 threads, run $i" "$REPEATS" OMP_WAIT_POLICY=PASSIVE
done
[[ ${HEMY_SKIP_MKL:-0} == 1 ]] || run "CT2_USE_MKL=1 (Intel MKL on this AMD CPU), 8 threads" 1 CT2_USE_MKL=1
