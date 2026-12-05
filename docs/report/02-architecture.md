<!-- Draft for technical_report.md "## 2. Architecture". Writer: arch-apertus (hemy-report-v1), Fri 4 Dec 2026, 18:00-18:45 CET.
     Code facts read in src/ at about 18:05 (config.py, engine.py, porter.py, llm.py, prompts.py, store.py, api.py, run.sh); re-check if those files change.
     Results placeholders (double braces, "results:" prefix) are filled from pitch/data/results.json by src/tools/report/bind_results.py; a missing key stays visible as "pending".
     ASSEMBLER: at 18:05 src/web/kiosk/ was empty and voice existed only as a download script (src/tools/voice/fetch_models.sh); update 2.1 and Table 2 if that changed.
     Bare file names (fw16-8b-q4-vulkan.summary.json, killtest_RESULTS.md, temi.verify.md, STAY-QUESTIONS.md, stay-data-reality.md) are team notes outside this repository.
     If space is short, cut in this order: the last sentence of 2.4, the "Requests" row of Table 4, the Voice row of Table 2. -->


> **Superseded working draft (Fri 4 Dec 2026, about 18:20 CET).** `technical_report.md` was assembled from this file and then rewritten. This draft is older than the evaluation results, the checkers' recounts and the evening's hardening pass, and it is kept only as a record of the work. Where the two differ, `technical_report.md` is right. Placeholders of the form `{{results:…}}` in this file are not filled. Known differences: the launcher now listens on 127.0.0.1 only and the staff pages need a token; the prototype ran in a laptop browser, not on the robot; the speed figures here end at 18:06 (the report's cover the whole evening); the adapter is not deployed and voice is not connected.

## 2. Architecture

Hemy splits the night check three ways. The robot is only a screen. Code on a small server in the hotel, the *hotel box*, makes every decision. Apertus runs on the same box and does the language work, but never decides (section 3).

![Figure 1. Target architecture of Hemy](fig-architecture.svg)

*Figure 1. Target architecture. Everything inside the outer dashed line runs in the hotel. The red dashed path exists only in option (c). In the prototype the hotel systems are files (2.5).*

### 2.1 Components

*Table 1. Components and where they run.*

| Component | Runs on | Role |
|---|---|---|
| Kiosk page (`src/web/kiosk/`) | robot browser: temi V2, Android 6.0.1, Chrome/WebView ≤ 106 | shows the question, options and outcome; sends room number, taps and typed text. No model on the robot. |
| Backend (`src/hemy/`) | hotel box | FastAPI, Python 3.12: decision code (`engine.py`, `questions.py`, `config.py`), question bank, SQLite state (`store.py`) |
| Porter (`porter.py`, `prompts.py`, `llm.py`) | hotel box | builds every Apertus request, checks every reply, falls back to code's own text |
| Apertus v1.5 8B | hotel box GPU | llama.cpp `llama-server`, listening on 127.0.0.1 only (section 3) |
| Staff, door, desk, audience pages | hotel network | staff: one line per attempt, no answers; door: a mock lock; desk: the live test (4.4) |
| Hotel systems | hotel servers | read: stay record and logs; write: key, notice, staff flag (2.5) |

### 2.2 Data flow

1. **Room.** The guest enters a room number. An unknown room gets the same flow, with decoy questions and padded timing, and always ends with a hand-over. The kiosk thus does not reveal which rooms are occupied.
2. **Question.** Code reads the stay record and the logs up to the lockout. It lists tonight's eligible questions, each with its information in bits (4.1). Apertus picks one of the best four and phrases it in the guest's language. Code builds the options: the true value, decoys and "I don't know".
3. **Answer.** A tap is evidence. Typed text is first screened: a HUMAN verdict hands over, and a SKIP verdict drops a question family, which can steer the questions (report, section 5). The blind listener then maps it to an option or NONE, and the guest must confirm by tap. Only taps count.
4. **Decision.** A right answer adds at most 4.32 bits; a wrong one adds zero or less. Code stops with FULL at 9.97 bits (1,000 to 1 against a stranger, at the modelled odds) or with HUMAN at −4.32 bits. Otherwise it stops after six questions, where 6.64 bits give LIMITED.
5. **Outcome.** FULL: a key until checkout at 11:00. LIMITED: a key until 07:00, a "Was this you?" notice to the booking e-mail and a "confirm ID at breakfast" flag. HUMAN: fixed text with the night number. Limits (`config.py`): two sessions per room per night, the second reaching LIMITED at most; three failed sessions in the hotel stop self-service for the night.

**Boundaries.**
- The robot is never told which option is right (`engine.py`).
- Before the decision no Apertus call gets the stay record, the score or a marked option. The listener and the screen see the options, the true one among them, with no mark on it (3.4).
- On premises, one runtime message leaves the building: the "Was this you?" notice, carrying only the room and the time and sent by the hotel's mail server. The prototype only writes it to a mock outbox.

**Storage.** The box stores per-attempt evidence (family, right / wrong / "I don't know", weight, response time), counters, keys, notices and flags (`store.py`; 4.8). It stores no photo, voice, transcript or typed text. The model server logs timings only. One gap: the backend's console log prints rejected model replies, which may echo the guest's words.

### 2.3 Target architecture (mandatory)

Hemy is built for **(a) on-premise** and **(b) air-gapped** use. **(c) Swiss cloud** needs one setting, but it sends guest text off the premises.

**(a) On-premise.** The backend and the model server run on one box in the back office, under the hotel's administration. The robot and the staff pages reach the backend over the hotel network (`src/run.sh`, port 8000). Since the hardening pass the launcher listens on 127.0.0.1 unless an override is set, and the staff pages need a token; nothing was tested over a network. The model server listens only on the box itself. In the demo a laptop plays the box (2.4).

**(b) Air-gapped.** The same box with no uplink. Code, question bank, the 5.06 GB weights file and the fonts (`src/web/shared/fonts/`) are all on its disk. Pages use no CDN, web fonts, analytics or browser speech services (`docs/CONTRACT.md` §3, §10).
- A static check, `grep -rhoE "(https?|wss?)://[a-zA-Z0-9._:-]+" src` (18:04), finds no runtime address other than 127.0.0.1. The other hits are the SVG namespace, a start-up message, an attack string in the red-team corpus and the build-time voice download script.
- `HEMY_MODE=replay` runs the whole flow with no model, and every page shows a REPLAY badge.
- Without an uplink the "Was this you?" e-mail cannot be sent; the staff flag still works.
- Both flows with Wi-Fi off: not run when this draft was written (the report has the state at submission).

The robot is the exception: temi's firmware expects the internet for temi's own services (`temi.verify.md`). Hemy uses neither temi's cloud nor its speech, so the hotel's firewall can let the robot reach only the box. We have not tested this.

**(c) Swiss cloud.** The porter accepts any OpenAI-compatible endpoint (`LLM_BASE_URL`), for example the event's Apertus gateway (`gateway.keera.ch`, Swiss hosting according to its model list). Code, state and hotel data stay on the box. Model requests leave over TLS; they carry question texts, option labels (the true option among them, unmarked) and the guest's typed text. The gateway does not document log-probabilities, so the porter's 0.80 label gate and 0.35 hand-over gate would not apply (`porter.py`). This path is implemented but not measured.

*Table 2. External dependencies.*

| | Build time (internet, once) | Runtime |
|---|---|---|
| Model | Apertus v1.5 8B GGUF from Hugging Face | file on the box |
| Inference | llama.cpp b12977 from GitHub | `llama-server` on the box |
| App | PyPI: fastapi, uvicorn, sse-starlette, pyyaml, httpx (and pytest for the tests) | installed on the box |
| Fine-tuning (optional) | mlx-lm 0.32.2; MLX base weights; synthetic text written by an AI teacher (Claude, Anthropic) | none: the adapter is not deployed (report, 3.3) |
| Voice (optional) | Whisper large-v3-turbo and Silero VAD v6.3, pinned by SHA-256 (`src/tools/voice/fetch_models.sh`) | none: benchmarked (`docs/voice/bench.md`), not connected to the app |
| Hotel | – | PMS, tills, minibar, requests, keys, mail |

At runtime Hemy calls no temi cloud, no closed AI service and no CDN. Tap answers need no microphone and no model.

### 2.4 Hardware and measured speed

*Table 3. Apertus v1.5 8B Q4_K_M on llama.cpp b12977, 8,192-token context, one slot.*

| Box | Generation | Prompt | Source |
|---|---|---|---|
| Demo laptop: Framework Laptop 16, Radeon RX 7700S 8 GB, Vulkan | benchmark 42.4 tok/s; in use, median 46.4 tok/s (p10 33.7, p90 48.8; 281 calls) | benchmark 304 tok/s; in use, median 514 tok/s (584 calls) | `fw16-8b-q4-vulkan.summary.json`; `docs/report/server_log_speed.py` on the server log, 16:50–18:06 |
| Mac Studio, M1 Max 32 GB, Metal | median 38.7 tok/s (65 calls) | – | `killtest_RESULTS.md` |

The in-use figures include evaluation runs that shared the server. The weights (5.06 GB) and an 8k cache (about 1.0 GiB, estimated) fit an 8 GB GPU. We measured no CPU-only box. Through the API on the laptop, starting a session with a greeting took 2.7 s, the first question 1.5 s, and the "Did you mean …?" after a typed answer 1.0 s (`docs/PORTER-EVAL.md`).

### 2.5 Mock hotel systems and a real hotel

All hotel reads go through one class, `HotelData` (`src/hemy/store.py`). Keys, notices and flags go through the state store. These are the parts to rewrite for a real hotel. Helbling's prototype already offers booking, payment and key APIs (challenge workshop, 4 Dec).

*Table 4. Hotel systems: prototype (`src/hotel/`, synthetic, 4.3) and real hotel.*

| System | Prototype | Real hotel |
|---|---|---|
| PMS: stays, booking e-mail | `pms.json`, 48 stays | PMS API (Mews, Apaleo, OPERA) |
| Tills | `pos.jsonl` | only lines charged to the room reach the PMS |
| Minibar | `minibar.jsonl` | sensor events; a minibar counted the next morning gives nothing at night |
| Requests | `requests.jsonl` | PMS fields (e.g. wake-up calls) or a service tool |
| Keys | `keys` table; `/door/{room}` turns green | the lock vendor's encoder API |
| Mail, staff | `outbox` and `flags` tables, `/staff` page; nothing is sent | the hotel's mail server; night staff |

Sources: `docs/CONTRACT.md` §5; team notes `STAY-QUESTIONS.md` and `stay-data-reality.md`.
