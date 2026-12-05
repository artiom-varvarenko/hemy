#!/usr/bin/env bash
# Make the Hemy film again, from the product as it is now. One command; about 6 minutes (a re-cut: about 2).
#
#   pitch/video/make.sh                          # the film: pitch/video/hemy-film.mp4 (Hemy hosts, ElevenLabs voices,
#                                                #   robot screen in live mode with Apertus on the Mac Studio, 18091)
#   pitch/video/make.sh --recut                  # after the 12:00 freeze: numbers and the lines that speak them again,
#                                                #   the cards shot again (no server); the robot-screen clips are reused
#   pitch/video/make.sh --host narrator          # the narrator film: the same pictures, third-person lines (George)
#                                                #   (with --recut: only the cards are shot again)
#   pitch/video/make.sh --hemy-voice river       # another voice for Hemy (a name of voices/CHOSEN.json or a voice id);
#                                                #   likewise --lena-voice, --narrator-voice, --manager-voice
#   pitch/video/make.sh --piper                  # no ElevenLabs: every voice made on this laptop with Piper
#   pitch/video/make.sh --voice take.wav         # the captain's own take replaces the host lines
#   pitch/video/make.sh --mode replay            # the trial server calls no model (code words the questions)
#   pitch/video/make.sh --llm http://127.0.0.1:18080/v1   # Apertus on the laptop instead (only when it is free!)
#   pitch/video/make.sh --out FILE               # another output file
#   pitch/video/make.sh --only lena,stranger     # shoot only these clips; the others reuse their last good clip
#   pitch/video/make.sh --tap-only               # no spoken answers (default: Lena speaks to the real microphone path)
#   pitch/video/make.sh --src state/release/src  # shoot another source tree if src/ is broken
#   pitch/video/make.sh --text-only              # only re-read the numbers and rewrite NARRATION.md
#
# Steps: numbers (pitch/data/results) -> voices (tools/narrate.py --plan: every line rendered once, cached in
# voices/cache) -> own voice service (8093) and trial server (8092) -> clips (Playwright) -> voices placed on the cut
# -> the host beside the robot screen (Hemy talking with its own lines, web/host.html) -> captions from the spoken
# words -> ffmpeg (room tone under the voices) -> checks (length, clips, the 19 animations, captions against a
# transcript of the sound, numbers, the voice notes; frames in pitch/video/check/). Notes: pitch/video/README.md.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
HEMY="$(cd "$HERE/../.." && pwd)"
BASE=""; VOICE=""; OUT="$HERE/hemy-film.mp4"; MODE=live; SRC="$HEMY/src"; STATE=""; ONLY=""; TEXT_ONLY=0; VOICE_SCENES=1
HOST=hemy; ENGINE=""; RECUT=0; LLM="http://127.0.0.1:18091/v1"; VOICES="{}"
setv() { VOICES="$(python3 -c 'import json,sys; d=json.loads(sys.argv[1]); d[sys.argv[2]]=sys.argv[3]; print(json.dumps(d))' "$VOICES" "$1" "$2")"; }
while [ $# -gt 0 ]; do
  case "$1" in
    --base) BASE="$2"; shift 2 ;;
    --voice) VOICE="$(realpath "$2")"; shift 2 ;;
    --out) OUT="$(realpath -m "$2")"; shift 2 ;;
    --mode) MODE="$2"; shift 2 ;;
    --llm) LLM="$2"; shift 2 ;;
    --src) SRC="$(realpath "$2")"; shift 2 ;;
    --state) STATE="$(realpath "$2")"; shift 2 ;;
    --only) ONLY="$2"; shift 2 ;;
    --text-only) TEXT_ONLY=1; shift ;;
    --voice-scenes) VOICE_SCENES=1; shift ;;
    --tap-only) VOICE_SCENES=0; shift ;;
    --host) HOST="$2"; shift 2 ;;
    --narrator) HOST=narrator; shift ;;
    --piper) ENGINE=piper; shift ;;
    --recut) RECUT=1; shift ;;
    --hemy-voice) setv hemy "$2"; shift 2 ;;
    --lena-voice) setv lena "$2"; shift 2 ;;
    --narrator-voice) setv narrator "$2"; shift 2 ;;
    --manager-voice) setv manager "$2"; shift 2 ;;
    -h|--help) sed -n 2,26p "$0"; exit 0 ;;
    *) echo "make.sh: unknown argument $1" >&2; exit 2 ;;
  esac
done
case "$HOST" in hemy|narrator) ;; *) echo "make.sh: --host is hemy or narrator" >&2; exit 2 ;; esac
case "$LLM" in *:18080/*) echo "make.sh: note: --llm on the laptop's Apertus (18080), which the real server and the robot share" >&2 ;; esac
ROOT="${VIDEO_WORK:-/tmp/hemy-video}"
WORK="$ROOT/work2"; TRIAL="$ROOT/trial"
mkdir -p "$WORK"
PY3="python3 -I"
log() { echo "[make $(date +%H:%M:%S)] $*"; }
mem_wait() {  # the laptop ran out of memory at 00:04: never start a browser, a server or ffmpeg under 4 GiB
  for i in $(seq 1 15); do
    kb=$(awk '/MemAvailable/ {print $2}' /proc/meminfo)
    [ "$kb" -ge 4194304 ] && return 0
    log "only $((kb/1024)) MiB available; waiting a minute before $1 ($i/15)"; sleep 60
  done
  log "memory stayed under 4 GiB; going on with $1 anyway"
}
[ -n "$VOICE" ] && [ ! -f "$VOICE" ] && { echo "make.sh: --voice file not found: $VOICE" >&2; exit 2; }
if [ -z "$ENGINE" ]; then
  if [ -s "$HEMY/state/elevenlabs.env" ]; then ENGINE=eleven; else ENGINE=piper; log "no ElevenLabs key file: every voice is made with Piper on this laptop"; fi
fi

log "numbers from pitch/data/results"
$PY3 "$HERE/tools/numbers.py" "$WORK/numbers.json" || exit 1
NOTE_ENGINE="$ENGINE"; [ -n "$VOICE" ] && NOTE_ENGINE=captain
python3 -c 'import json,sys; json.dump({"voice": sys.argv[1], "mode": sys.argv[2], "engine": sys.argv[3], "note_engine": sys.argv[4], "voices": json.loads(sys.argv[5])}, open(sys.argv[6], "w"))' \
  "$([ -n "$VOICE" ] && echo captain || echo synthetic)" "$HOST" "$ENGINE" "$NOTE_ENGINE" "$VOICES" "$WORK/run.json"
if [ "$TEXT_ONLY" = 1 ]; then $PY3 "$HERE/tools/narrate.py" "$WORK" --text-only; exit $?; fi
log "voices: every line ($ENGINE, $HOST film; rendered once, then from voices/cache)"
$PY3 "$HERE/tools/narrate.py" "$WORK" --plan || { log "the voices could not be made"; exit 6; }

STARTED=0; VOICE_PID=""
cleanup() {
  [ "$STARTED" = 1 ] && VIDEO_WORK="$TRIAL" "$HERE/tools/trial.sh" stop --port 8092 >/dev/null 2>&1
  if [ -n "$VOICE_PID" ]; then kill "$VOICE_PID" 2>/dev/null; wait "$VOICE_PID" 2>/dev/null; VOICE_PID=""; log "voice service on 8093 stopped"; fi
  STARTED=0
}
trap cleanup EXIT
if [ "$RECUT" = 1 ]; then
  mem_wait "the browser"
  log "re-cut: shooting only the cards again (from disk, no server, about 70 s); the robot-screen clips are the last good ones"
  node "$HERE/tools/shoot.mjs" --work "$WORK" --src "$SRC" --cards-only 1 ${ONLY:+--only "$ONLY"}
else
  if [ "$VOICE_SCENES" = 1 ] && [ -z "$BASE" ]; then
    # the spoken answers need a voice service: our own, real Whisper on the CPU, on 127.0.0.1:8093 (never 8010)
    if ss -ltn 'sport = :8093' | grep -q LISTEN; then log "port 8093 is taken: no voice service; the tap version will be shot"
    else
      mem_wait "the voice service (Whisper, about 1.7 GiB)"
      log "voice service: src/tools/voice/run_voice.sh --no-piper on 127.0.0.1:8093 (log $ROOT/voice.log)"
      VOICE_PORT=8093 nohup bash "$HEMY/src/tools/voice/run_voice.sh" --no-piper > "$ROOT/voice.log" 2>&1 < /dev/null &
      VOICE_PID=$!
      for i in $(seq 1 120); do
        curl -s -m 2 http://127.0.0.1:8093/api/voice/health 2>/dev/null | grep -q '"loaded": *true' && { log "voice service warm"; break; }
        kill -0 "$VOICE_PID" 2>/dev/null || { log "the voice service stopped (see $ROOT/voice.log); the tap version will be shot"; VOICE_PID=""; break; }
        sleep 1
      done
      export HEMY_VOICE_URL=http://127.0.0.1:8093 HEMY_VOICE_ANSWERS=on HEMY_LOSTKEY_INTENT=on
    fi
  fi
  if [ -z "$BASE" ]; then
    mem_wait "the trial server"
    log "trial server: $SRC on 127.0.0.1:8092 ($MODE mode$([ "$MODE" = live ] && echo ", Apertus at $LLM"), scratch data in $TRIAL)"
    if ! LLM_BASE_URL="$LLM" VIDEO_WORK="$TRIAL" "$HERE/tools/trial.sh" start --port 8092 --src "$SRC" --mode "$MODE"; then
      log "the trial server did not start from $SRC (the tree may be mid-edit). Wait 5 minutes and run again, or: --src $HEMY/state/release/src"
      exit 3
    fi
    STARTED=1
    BASE="http://127.0.0.1:8092/"; STATE="$TRIAL/state"
  fi
  [ -z "$STATE" ] && { echo "make.sh: with --base give --state (the server's scratch state folder): the recorder reads the true options there" >&2; exit 2; }
  mem_wait "the browser"
  log "shooting the clips (one headless Chromium, about 3 minutes)"
  EXTRA=(); [ -n "$ONLY" ] && EXTRA+=(--only "$ONLY"); [ "$VOICE_SCENES" = 1 ] && EXTRA+=(--voice-scenes 1)
  node "$HERE/tools/shoot.mjs" --base "$BASE" --work "$WORK" --state "$STATE" --src "$SRC" "${EXTRA[@]}"
  cleanup; STARTED=0
fi

log "voices placed on the cut"
$PY3 "$HERE/tools/narrate.py" "$WORK" || { log "narration failed"; exit 4; }
mem_wait "the host recording"
log "the host beside the robot screen (Hemy talks with its lines; one headless Chromium, about 70 s)"
rm -f "$WORK/clips/host.json" "$WORK/clips/host.webm"
node "$HERE/tools/shoot.mjs" --work "$WORK" --src "$SRC" --host 1 || log "the host recording failed: the film is cut without it (see assemble's HOST note)"
mem_wait "the caption renderer"
node "$HERE/tools/captions.mjs" --work "$WORK" --src "$SRC" || { log "captions failed"; exit 4; }
mem_wait "ffmpeg"
log "joining with ffmpeg (about 2 minutes)"
$PY3 "$HERE/tools/assemble.py" "$WORK" "$OUT" ${VOICE:+--voice "$VOICE"} || { log "assembly failed"; exit 5; }
"$HEMY/.venv/bin/python" -I "$HERE/tools/check.py" "$WORK" "$OUT"; RC=$?
log "done: $OUT"
echo
echo "== summary =="
$PY3 - "$WORK" <<'PY'
import json, sys, os, glob
w = sys.argv[1]
s = json.load(open(os.path.join(w, "shoot.json"))) if os.path.exists(os.path.join(w, "shoot.json")) else []
for c in s:
    print(("ok      " if c["ok"] else "FAILED  ") + c["clip"] + ("  " + "; ".join(c.get("notes") or []) if c["ok"] else "  " + c.get("error", "")))
for f in sorted(glob.glob(os.path.join(w, "clips", "*.json"))):
    m = json.load(open(f))
    if m.get("variant"):
        print(f"variant {m['clip']}: {m['variant']}" + (f" ({m.get('spoken')} answer spoken)" if m.get("spoken") else "") + (f"; Apertus marks: {len(m.get('apertus') or [])}" if m.get("apertus") is not None else ""))
a = json.load(open(os.path.join(w, "assemble.json")))
for r in a["report"]:
    print("note    " + r)
n = json.load(open(os.path.join(w, "narration.json")))
for p in n.get("problems", []):
    print("voice   " + p)
c = json.load(open(os.path.join(w, "check.json")))
print(f"length  {c['duration']} s; voices: {n.get('engine')} ({n.get('mode')} film)")
for h in c["hard"]: print("FAIL    " + h)
for x in c["soft"]: print("look    " + x)
for x in c.get("ok", []): print("ok      " + x)
print("frames  " + c["frames"] + "/contact.jpg")
PY
$PY3 "$HERE/tools/eleven.py" usage 2>/dev/null | sed 's/^/elevenlabs /' || true
exit $RC
