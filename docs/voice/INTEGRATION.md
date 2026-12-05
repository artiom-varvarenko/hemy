# Voice: how to wire it in (integrator and night pass)

Sat 5 Dec 2026, 02:20, voice fixer. Binding design: `docs/voice/VOICE.md` (its top list of 5 Dec changes wins over
older text). Numbers: `docs/voice/EVAL.md`. Wave 2's own interface: `docs/night/WAVE2.md` section 2.

**Frozen from 02:30:** no route name, no request field and no response field of `/api/voice/*` changes. Only what
is inside may change (thresholds, texts, speed). The voice files belong to the voice role: `src/hemy/voice/**`,
`src/hemy/voice_api.py`, `src/hemy/voice_app.py`, `src/web/shared/voice.js`, `src/web/voice/**`,
`src/tools/voice/**`. Use them as they are; report problems instead of editing them.

## 1. Install and start (once per machine)

From `hemy/`:

```bash
uv pip install --python .venv/bin/python -r src/requirements-voice.txt   # faster-whisper, onnxruntime, ...
src/tools/voice/fetch_models.sh --with-piper     # ~/models/hemy-voice: Whisper, Silero, 4 Piper voices + Piper venv
grep MemAvailable /proc/meminfo                  # needs >= 2600 MB free (Whisper ~1.4-1.7 GiB RSS)
src/tools/voice/run_voice.sh                     # voice service 127.0.0.1:8010 + Piper 127.0.0.1:8012
src/tools/voice/run_voice.sh --no-piper          # voice only (/tts then answers 503 tts_offline)
VOICE_PORT=8090 PIPER_PORT=8091 src/tools/voice/run_voice.sh   # other ports for a trial
```

- `run_voice.sh` exports `HF_HUB_OFFLINE=1`, `ORT_DISABLE_TELEMETRY=1`, `OMP_WAIT_POLICY=PASSIVE`, preloads Whisper
  (about 11 s until `"loaded": true`), and refuses to start under `HEMY_VOICE_MIN_MEM_MB` (2600).
- No network at runtime: checked inside `unshare -rn` (adversarial review, 5 Dec 01:30).
- Settings that matter (all optional): `HEMY_API_URL` (main server for `/reply`, default `http://127.0.0.1:8000`),
  `LLM_BASE_URL` (Apertus, only for `HEMY_VOICE_REPLY=auto|apertus` and the judge), `HEMY_VOICE_JUDGE` (default 0,
  keep it off: A5), `HEMY_VOICE_DEV=1` (serves `src/web` at `/static` on the voice port, for the lab only).
- Every other variable: VOICE.md 5.8.

## 2. Mount it in the main server (two lines, `api.py`)

```python
from .voice_api import router as voice_router    # thin forwarder, no models, httpx only
app.include_router(voice_router)                 # in create_app(); wave 2: only when HEMY_VOICE_ANSWERS=on
```

- The router forwards to `HEMY_VOICE_URL` (default `http://127.0.0.1:8010`). When the service is down, every route
  answers 503 `{"error": "voice_offline"}`; the main server runs as before.
- `api_guard` already exempts `/api/voice/` from JSON-only and keeps the origin rule (a foreign `Origin` gets 403
  before the voice service sees the body). The router caps the body at 512 KB (413) before forwarding.
- Status at 02:20: `src/hemy/api.py` does not contain these lines yet (`grep -n voice_api src/hemy/api.py`: nothing).
  WAVE2.md says the w2 server builder adds them.

## 3. What the night pass may call

Only through `src/web/shared/voice.js` from the browser, or the routes below from server code and tests.

| Route | Wave 2 uses it | Request | Response 200 |
|---|---|---|---|
| `POST /api/voice/listen` | yes | multipart: `audio` (WAV PCM16 mono 16 kHz, ≤ 12 s), `session` (`[A-Za-z0-9_-]{16,64}`), `ui_lang` (`en\|de\|fr\|it`), `ui_source` (`default\|tap\|auto`, optional) | exactly the 17 keys of VOICE.md 5.2: `lang`, `lang_name`, `confidence`, `dialect`, `alternatives`, `decision`, `reply_lang`, `transcript`, `ms`, `speech_ms`, `reason`, `buttons`, `offer`, `heard`, `locked`, `turn`, `engine` |
| `POST /api/voice/end` | yes | JSON `{"session": "<id>"}` | `{"ok": true}` (wipes that session's language state) |
| `GET /api/voice/health` | yes | – | `{"ok", "engine", "loaded", "busy", "mode", "models", "tts_ok", "mem_available_mb", "rule"}`; the router's 503 when down |
| `POST /api/voice/tts` | no (no spoken output in wave 2) | JSON `{"text" ≤ 400 chars, "lang"}` | `audio/wav` 22,050 Hz |
| `POST /api/voice/reply` | no | JSON `{"text", "lang", "session", "context": "lobby"\|"checkin"}` | `{"reply", "lang", "source", "ms"}` |

Errors (body `{"error", "message"}`): 400 `bad_audio`, `bad_field`; 403 `cross_origin`; 413 `too_long`; 415
`multipart_only`/`json_only`; 429 `busy` (one turn at a time; another turn held Whisper over 6 s); 503
`voice_offline`, `voice_loading`, `low_memory`, `tts_offline`.

Timing on the laptop CPU (real-engine e2e, 5 Dec 01:50, load about 3.5, 19 turns): `/listen` server time median
3.2 s (2.5 to 5.1 s), almost all of it the language-ID encoder pass; the browser adds the 0.8 s end-of-turn
silence. Plan for 3 to 5 s between the end of speech and the transcript, and show `think` at once.

## 4. voice.js in the kiosk

```js
import { createVoice } from '/static/shared/voice.js';
const voice = createVoice({ base: '/api/voice', uiLang: () => st.lang, uiSource: () => st.langSource });
if (!voice.supported) hideMic();                 // voice.reason: insecure_context | no_mic | no_audio
voice.on('listening', ({ on, why }) => ...);     // why: tap | hold | silence | stop | max | cancel
voice.on('level', ({ level }) => ring.set(level));
voice.on('result', (res) => ...);                // the /listen JSON
voice.on('error', ({ code }) => ...);            // permission_denied, voice_offline, busy, network, ...
micButton.onclick = () => voice.state === 'listening' ? voice.stop() : voice.start();   // start() only from a tap
// any option tapped meanwhile: voice.cancel(); visit over (goodbye, Back/Home, idle, attract): voice.end()
```

- `base` must be a same-origin path such as `/api/voice`. Anything else (`//host`, `http://…`) falls back to
  `/api/voice`, so audio can never go to another host (privacy fix of 5 Dec).
- The mic opens per turn and every track stops when the turn ends. A turn ends after 0.8 s of quiet, at 10 s, or on
  `stop()`. Push-to-talk: `voice.hold(true)` on press, `voice.stop()` on release.
- The page must be a secure context (https, or `http://localhost` through `adb reverse` on the temi); otherwise
  `supported` is false. Phones on the try instance need the https tunnel.
- Never use `speechSynthesis`, `SpeechRecognition` or `MediaRecorder` anywhere (rules; P8 test).

## 5. Where the microphone goes, and what the kiosk does with a result

| Screen | `uiLang` / `uiSource` | Follow the language? | Use the transcript |
|---|---|---|---|
| Home, Ask Hemy | kiosk language; `tap` if the guest chose it by a tap, else `default` | only on `decision === "switch"`: set the kiosk language to `reply_lang`; `stay` and `ask` keep it. Optional: an `offer` may show the "Continue in X?" chip (6.4 `offer` string); a tap on it is `ui_source=tap` | send it to `/api/assistant/ask` in the kiosk language after the switch |
| Lost-key questions, room number, open question | the session (or room screen) language, `ui_source=tap` (locks it) | never: ignore `decision`, `reply_lang`, `offer`, `heard` | `/api/lostkey/{sid}/spoken`, `/api/lostkey/room-heard`, the open field (WAVE2.md 3) |
| Booking search, booking reference, registration | – | no microphone | – |

- **Empty transcript** (`reason` `no_speech` or `not_understood`): nothing was understood; on lost-key screens it
  counts as a failure (WAVE2.md), on home and Ask nothing happens and the mic stays.
- **Short answers are fine on locked screens.** In a `tap`-locked session a turn under 2 s is decoded in the session
  language and returns its transcript; `reason: "short"` there says nothing about the words.
- **Never set `uiLang` from a booking or a room before the guest is verified**, and in the lost-key flow never from
  the booking at all (it would tell the lobby who is in the room). `uiLang` comes from the screen language or a tap.
- **Never speak aloud** (if spoken output comes later): names, room numbers, booking contents, lost-key questions or
  options, what was understood from a spoken answer, or the verification result (VOICE.md 6.5).

**Auto language switch rules (rule v1, VOICE.md 4.4), as the kiosk sees them:**

- First turn of a visit: `switch` only with ≥ 2.0 s of speech and Whisper's top label at p ≥ 0.90 (held-out: 0 wrong
  of 545 decided turns from 2 s). Shorter or less sure: `ask` with two buttons, the guest's language first in 55 of
  57 asks at 2 s; after 8 s without a tap, continue in `buttons[0]` and send it as `ui_source=auto`.
- Later turns: a confident turn (≥ 2 s, p ≥ 0.90) in another of the four switches; a shorter one at p ≥ 0.90 only
  offers the chip. A tapped or spoken choice ("English please") locks the language; voice then never moves it.
- A language Hemy does not speak: `ask` with `heard` and four buttons.

**What the character does** (design/DECISION.md, CONTRACT §11):

| Moment | Character |
|---|---|
| Mic tapped, recording (ring lit, level from the `level` event) | `listen` |
| Turn ended (`listening` on:false), waiting for `/listen` | `think` at once; "One moment." after 1500 ms |
| Transcript or answer shown | `talk` for 900 ms, then `listen` |
| Language switched by voice | `nod`, then as above |
| Lost-key screens | the same reaction for every answer (`think` ≥ 700 ms, `talk`, `listen`); never `nod` on a heard option, never `confused` |
| Error or mic denied | mic hidden; the character keeps its state |

## 6. Test without Whisper

```bash
.venv/bin/python -I src/tools/voice/mock_voice_service.py --port 8088 &   # same 17 keys and reasons, no model
#   scripted turns: POST /mock/script {"items": [{"transcript": "..."}]}
BASE=http://127.0.0.1:8088/ node src/tests/e2e/voice_listen.mjs          # the browser path, 61 checks
cd src && LLM_BASE_URL=http://127.0.0.1:9/v1 ../.venv/bin/python -m pytest tests/test_voice.py -q -p no:cacheprovider
```

With the real engine (needs MemAvailable ≥ 4 GiB, one Whisper at a time):
`VOICE_PORT=8044 PIPER_PORT=8045 HEMY_VOICE_DEV=1 HEMY_VOICE_REPLY=auto src/tools/voice/run_voice.sh`, then
`BASE=http://127.0.0.1:8044/ node src/tests/e2e/voice_real_e2e.mjs` (57 checks, 19 real turns, 5 Dec 01:50: all
passed).
