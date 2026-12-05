#!/usr/bin/env bash
# Start Hemy's voice: the voice service (uvicorn hemy.voice_app, 127.0.0.1:${VOICE_PORT:-8010}) and Piper's HTTP
# server (127.0.0.1:${PIPER_PORT:-8012}). docs/voice/VOICE.md 5.1.
#
#   src/tools/voice/run_voice.sh               # both, in the foreground; Ctrl-C stops both
#   src/tools/voice/run_voice.sh --no-piper    # voice service only (/api/voice/tts then answers 503 tts_offline)
#   VOICE_PORT=8041 PIPER_PORT=8012 HEMY_VOICE_DEV=1 src/tools/voice/run_voice.sh   # test port; /static/voice/
#   Two voice services with speech on one machine need two Piper ports (PIPER_PORT), or the second Piper fails.
#
# What it does (VOICE.md 5.1):
#   1. refuses to start when MemAvailable is below HEMY_VOICE_MIN_MEM_MB (default 2600 MB), and says so;
#      with Piper it needs HEMY_PIPER_MIN_MEM_MB (default 1400 MB) more, else it starts without Piper and says so
#      (measured 5 Dec: Piper 150 MB at start, about 1.3 GB with all four voices loaded and warm; 12:28: 1.34 GB
#      with all six, ru and uk added);
#   2. OMP_WAIT_POLICY=PASSIVE, CT2_USE_MKL unset (MKL is 4.5-5x slower on this AMD CPU), 8 CTranslate2 threads;
#   3. both processes run under `choom -n 500`: under memory pressure the kernel kills voice before Apertus or the
#      main server;
#   4. Piper runs unmodified from its own venv (GPL-3.0-or-later; never imported by Hemy code), on 127.0.0.1 only,
#      with the six pinned voices on disk, so it never downloads anything. If Piper exits it is started again
#      after 5 s (at most 5 times); the voice service warms every voice once Piper answers.
#   5. HEMY_ELEVENLABS_ENV=<file with ELEVENLABS_API_KEY>, when set in the environment, makes the ElevenLabs engine
#      ready (the main server then chooses it per line with "engine"); unset, everything is spoken by Piper.
# Whisper is loaded in the background at start (HEMY_VOICE_PRELOAD=1); /api/voice/health says "loaded": true when
# it is warm, and "tts_ok"/"tts_langs" say which voices can speak. Models: src/tools/voice/fetch_models.sh [--with-piper].
set -euo pipefail
cd "$(dirname "$0")/../.."            # src/
MODELS="${HEMY_VOICE_MODELS:-$HOME/models/hemy-voice}"
VOICE_PORT="${VOICE_PORT:-8010}"
PIPER_PORT="${PIPER_PORT:-8012}"
MIN_MB="${HEMY_VOICE_MIN_MEM_MB:-2600}"
PIPER_MB="${HEMY_PIPER_MIN_MEM_MB:-1400}"
WITH_PIPER=1
for a in "$@"; do
  case "$a" in
    --no-piper) WITH_PIPER=0 ;;
    -h|--help) sed -n '2,24p' "$0"; exit 0 ;;
    *) echo "unknown option: $a" >&2; exit 2 ;;
  esac
done

avail=$(awk '/^MemAvailable:/ {print int($2/1024)}' /proc/meminfo)
if (( avail < MIN_MB )); then
  echo "run_voice.sh: only ${avail} MB of memory available; the voice service needs ${MIN_MB} MB" \
       "(Whisper alone peaks at about 1.65 GiB). Not starting. Free memory or set HEMY_VOICE_MIN_MEM_MB." >&2
  exit 3
fi

export OMP_WAIT_POLICY=PASSIVE
unset CT2_USE_MKL
export HEMY_VOICE_THREADS="${HEMY_VOICE_THREADS:-8}"
export HEMY_VOICE_MODELS="$MODELS"
export HEMY_PIPER_URL="http://127.0.0.1:${PIPER_PORT}"
export HEMY_VOICE_PRELOAD="${HEMY_VOICE_PRELOAD:-1}"
export HEMY_VOICE_MIN_MEM_MB="$MIN_MB"
export HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
# onnxruntime 1.32 (Silero VAD, and Piper's voices) has a telemetry client that writes TMPDIR/.ses and a queue under
# ~/.cache/Microsoft/DeveloperTools/.onnxruntime/ and can upload to Microsoft. Off for both processes.
export ORT_DISABLE_TELEMETRY=1
UVICORN=../.venv/bin/uvicorn; [ -x "$UVICORN" ] || UVICORN="python3 -m uvicorn"

PIPER_PID=""; VOICE_PID=""
cleanup() {
  trap - EXIT INT TERM
  if [ -n "$PIPER_PID" ]; then pkill -P "$PIPER_PID" 2>/dev/null || true; fi   # Piper itself, under its loop
  for p in $VOICE_PID $PIPER_PID; do kill "$p" 2>/dev/null || true; done
}
trap cleanup EXIT INT TERM

if [ "$WITH_PIPER" = 1 ] && (( avail < MIN_MB + PIPER_MB )); then
  echo "run_voice.sh: only ${avail} MB available; Piper needs ${PIPER_MB} MB on top of ${MIN_MB} MB." \
       "Starting without Piper (/api/voice/tts answers 503 tts_offline, health says tts_ok false)." >&2
  WITH_PIPER=0
fi
if [ "$WITH_PIPER" = 1 ]; then
  PIPER_PY="$MODELS/piper-venv/bin/python"
  if [ -x "$PIPER_PY" ] && [ -f "$MODELS/piper/de_DE-kerstin-medium.onnx" ]; then
    export HEMY_PIPER_DIR="$MODELS/piper"     # the voice service checks the four voices there (health)
    (
      trap 'kill $(jobs -p) 2>/dev/null; exit 0' TERM INT
      for try in 1 2 3 4 5 6; do
        choom -n 500 -- "$PIPER_PY" -m piper_tts.http_server --data-dir "$MODELS/piper" \
          --extra-models-dir "$MODELS/piper" -m de_DE-kerstin-medium --host 127.0.0.1 --port "$PIPER_PORT" &
        wait $! || true
        [ "$try" -lt 6 ] || break
        echo "run_voice.sh: Piper exited; starting it again in 5 s (${try}/5)" >&2
        sleep 5
      done
      echo "run_voice.sh: Piper keeps exiting; speech stays off" >&2
    ) &
    PIPER_PID=$!
    echo "run_voice.sh: Piper on http://127.0.0.1:${PIPER_PORT} (loop pid ${PIPER_PID})"
  else
    echo "run_voice.sh: Piper is not installed (src/tools/voice/fetch_models.sh --with-piper);" \
         "/api/voice/tts will answer 503 tts_offline." >&2
  fi
fi

echo "run_voice.sh: voice service on http://127.0.0.1:${VOICE_PORT} (MemAvailable ${avail} MB," \
     "engine ${HEMY_VOICE_ENGINE:-cpu}, threads ${HEMY_VOICE_THREADS})"
choom -n 500 -- $UVICORN hemy.voice_app:app --host 127.0.0.1 --port "$VOICE_PORT" --no-access-log &
VOICE_PID=$!
wait "$VOICE_PID"
