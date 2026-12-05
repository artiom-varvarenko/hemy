#!/usr/bin/env bash
# The front-end e2e test (src/tests/e2e/voice_listen.mjs) against the REAL voice service (hemy.voice_app) with the
# fake Whisper engine: real HTTP, multipart parsing, Silero VAD, decision rule, /reply, /tts and /end, but no Whisper
# in RAM. Chromium's fake microphone plays FLEURS clips. The fake engine gives one fixed result per process, so the
# service is started once per case.
#
#   src/tools/voice/lab_e2e_real.sh                                # all cases, replies fall back (no Apertus call)
#   API_URL=http://127.0.0.1:8000 src/tools/voice/lab_e2e_real.sh de fr   # replies through the porter (2 Apertus calls)
#
# Env: PORT (default 8042; never 8000 or 8080), API_URL (default: a closed port, so /reply answers with the fixed
# fallback line), OUT (screenshots and logs, default $TMPDIR/hemy-voice-e2e). Piper is not started: /tts answers
# 503 tts_offline and the test checks that the answer stays on screen with its note.
set -u
HEMY="$(cd "$(dirname "$0")/../../.." && pwd)"
PORT="${PORT:-8042}"
OUT="${OUT:-${TMPDIR:-/tmp}/hemy-voice-e2e}"
mkdir -p "$OUT"
case "$PORT" in 8000|8080) echo "lab_e2e_real.sh: not on $PORT" >&2; exit 2 ;; esac
declare -A FAKE=(
  [de]='{"top":"de","p":0.97,"transcript":"Guten Abend, wann gibt es morgen Frühstück?"}'
  [fr]='{"top":"fr","p":0.96,"transcript":"Bonsoir, à quelle heure est le petit-déjeuner ?"}'
  [silence]='{"top":"en","p":0.9}'
  [hold]='{"top":"de","p":0.97,"transcript":"Guten Abend, wann gibt es morgen Frühstück?"}'
  [max]='{"top":"de","p":0.97,"transcript":"Guten Abend, wann gibt es morgen Frühstück?"}'
)
CASES=("$@"); [ ${#CASES[@]} -eq 0 ] && CASES=(de fr silence hold max)
fail=0
for c in "${CASES[@]}"; do
  [ -n "${FAKE[$c]:-}" ] || { echo "unknown case: $c" >&2; exit 2; }
  ( cd "$HEMY/src" && HEMY_VOICE_ENGINE=fake HEMY_VOICE_DEV=1 HEMY_VOICE_FAKE="${FAKE[$c]}" \
      HEMY_API_URL="${API_URL:-http://127.0.0.1:9}" HEMY_PIPER_URL=http://127.0.0.1:9 OMP_WAIT_POLICY=PASSIVE \
      exec ../.venv/bin/uvicorn hemy.voice_app:app --host 127.0.0.1 --port "$PORT" ) > "$OUT/service-$c.log" 2>&1 &
  pid=$!
  for _ in $(seq 1 60); do curl -s -o /dev/null -m 1 "http://127.0.0.1:$PORT/api/voice/health" && break; sleep 0.5; done
  ( cd "$HEMY" && CASES=$c BASE="http://127.0.0.1:$PORT/" OUT="$OUT" RESULTS="$OUT/e2e-$c.json" \
      timeout 200 node src/tests/e2e/voice_listen.mjs ) || fail=1
  kill "$pid" 2>/dev/null; wait "$pid" 2>/dev/null
done
exit $fail
