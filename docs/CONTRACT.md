# Hemy platform: build contract

Fri 4 Dec 2026, 16:55. Team SPARK, Hack Apertus Basel, Helbling challenge ("Apertus Identity Check: can a robot verify its guest?").
Every builder reads this first. The product spec is `../plan/STAY-BUILD-BRIEF.md` (read only; in the parent project folder `~/projects/hack-apertus-basel/plan/`); the design of the questions is `../plan/STAY-QUESTIONS.md`. This file fixes the shared names, files and interfaces so several people can build at once. If this file and the brief disagree on an interface, this file wins; on product behaviour, the brief wins.

## 1. What we are building

**Hemy** is Helbling's hotel robot (a temi V2: an Android 6 tablet head on a moving base) standing at the reception of a demo hotel, **Hotel Apertus Basel**. It is becoming a whole hotel assistant: check-in, lost key, check-out, breakfast information, booking things in the hotel. We start with two flows:

1. **Check-in** at Hemy: find the booking (or walk in), scan the passport/ID (mocked), confirm the police registration form, read one plain notice, get the room key card, and optionally ask Hemy one question.
2. **Lost key at night**: the guest gives the room number, Hemy asks a few questions about the guest's own stay (minibar, bar, requests, the check-in chat with Hemy, booking facts), code weighs the evidence, and Hemy issues a key (until checkout, or until 07:00), or calls the night manager.

**Apertus is the night porter** (rule 1: Apertus does the core task): it chooses the next question from the code's eligible list, phrases it in the guest's language, understands free answers, screens remarks, greets and explains, answers hotel questions, and writes the morning report. **Code weighs the evidence and caps every action.** Apertus never sees the correct answers and can only lower an action, never raise it.

Nothing new is stored about the guest: no photo, no face template, no voice, no transcript. (Sat 5 Dec, wave 2: spoken answers are transcribed on-premise and not kept, like typed text; with `HEMY_OPEN_ANSWERS=shadow` the words of the one open test question are kept for staff in `state/open_answers.sqlite` and deleted with the state folder, and `/privacy` says so. `docs/night/WAVE2.md`, `docs/night/FIX.md`.)

## 2. Repository layout and ownership

Repo root: `~/projects/hack-apertus-basel/hemy/` (cloned from the challenge template; keep `README.md`, `technical_report.md`, `challenge_description.md`, `LICENSE`, `src/` where they are). **Never commit or push.** Never edit files outside your own list unless the integrator role says so. Never edit anything in `~/projects/hack-apertus-basel/plan/`, `ideation/` or `research/2026-12-04-night-porter-win-plan/`.

```
hemy/
  docs/CONTRACT.md            this file
  design/                     design directions, decision, signage (design roles)
  src/
    requirements.txt          backend
    run.sh                    backend: starts the server (port 8000)
    questions.yaml            backend: the question bank
    hemy/                     Python package
      config.py store.py questions.py engine.py checkin.py events.py api.py i18n.py   backend
      llm.py porter.py assistant.py                                                    porter
    hotel/                    mock hotel systems (synthetic data)
      catalog.yaml pms.json pos.jsonl minibar.jsonl requests.jsonl hemy_checkin.jsonl  backend
      info.yaml                                                                        porter
    tools/
      gen_hotel.py            backend
      porter_eval.py          porter
      finetune/               fine-tune role
    data/finetune/            fine-tune role (jsonl datasets)
    tests/                    test_porter.py: porter; all other test_*.py: backend
    web/                      static front ends, served as /static/...
      shared/tokens.css       design tokens (names fixed here; values set by the kiosk role from the design decision)
      shared/api.js           tiny fetch + SSE client (exists; extend, do not break)
      shared/fonts/           self-hosted woff2 (kiosk role)
      shared/ops.css          ops role
      kiosk/                  kiosk role (the robot screen)
      desk/ staff/ audience/ door/ privacy/   ops role
  state/                      runtime state (sqlite), created by the backend; git-ignored
  src/web/stage/              pitch roles (added 17:45): the presenting deck, served at /static/stage/ (same origin as the API, so live slides can use /api/stream)
  pitch/                      pitch roles: FACTS.md, JURY-LENS.md, STORY.md, SCRIPT.md, the PDF deck, shots
  pitch/data/results/         eval roles write one JSON per section; src/tools/eval/merge_results.py builds pitch/data/results.json, which the deck reads
  src/tools/eval/ src/data/eval/ docs/EVAL.md   eval roles
  src/hemy/voice/ src/hemy/voice_api.py src/web/shared/voice.js src/web/voice/ src/tools/voice/ docs/voice/   voice roles (added 17:58): spoken language detection, speech-to-text, text-to-speech; models live in ~/models/hemy-voice/ (never in the repo)
```

Python: `~/projects/hack-apertus-basel/hemy/.venv` (Python 3.12; fastapi, uvicorn[standard], pyyaml, httpx, pytest, sse-starlette installed). Run from `src/`: `../.venv/bin/uvicorn hemy.api:app --port 8000`. Use another port (8001–8009) for your own tests so you don't collide with others.

## 3. Runtime configuration (environment only)

| Variable | Default | Meaning |
|---|---|---|
| `LLM_BASE_URL` | `http://127.0.0.1:18080/v1` | OpenAI-compatible Apertus endpoint (local llama-server on the laptop; or the event gateway `https://gateway.keera.ch/api/v1`) |
| `LLM_NAME` | `apertus` | model name (`apertus-v1-5-8b` on the gateway) |
| `LLM_API_KEY` | `none` | key |
| `HEMY_MODE` | `live` | `live` = call Apertus; `replay` = no model at all, deterministic texts, every page shows a REPLAY badge |
| `HEMY_DATA` | `src/hotel` | mock hotel data folder |
| `HEMY_STATE` | `hemy/state` | sqlite state folder |
| `HEMY_CLOCK_OFFSET_MIN` | `0` | demo clock offset (night demos in daytime) |

No closed model or closed API in any code path (rule 3). No CDN, no web fonts from the internet, no analytics: the whole system must work with Wi-Fi off. The browser's `speechSynthesis` and `SpeechRecognition` are closed cloud services on many devices: do not use them.

## 4. Apertus settings measured today (local llama.cpp b12977, Apertus v1.5 8B Q4_K_M)

- Every chat request carries `"chat_template_kwargs": {"enable_thinking": false}`; otherwise the text lands in `reasoning_content` and `content` is empty.
- Short answers: no `response_format` on the chat endpoint (with a grammar the model can fall into a thinking block).
- Label calls: ask for one letter or `NONE`, `max_tokens: 4`, `temperature: 0`, `logprobs: true`, `top_logprobs: 8`. Measured 38 of 40 correct, no answer mapped to a wrong option.
- JSON: render with `POST {base without /v1}/apply-template` (`{"messages": [...], "chat_template_kwargs": {"enable_thinking": false}}`), then `POST /completion` with `{"prompt": ..., "n_predict": N, "temperature": 0, "json_schema": {...}}`. On the gateway (no such endpoints) fall back to chat + parsing.
- Speed on the laptop GPU: about 40 tokens/s. Every porter call has a timeout (label 4 s, phrase 8 s, chat 12 s) and a deterministic fallback: the kiosk never waits more than about 8 s and never breaks when the model is down.
- Reference prompts: `../research/2026-12-04-night-porter-win-plan/calc/killtest_local8b.py`, `../research/2026-12-04-win-plan/spikes/porter_bench/`.

## 5. Mock hotel data (synthetic; Helbling's systems are not available)

`src/hotel/catalog.yaml` (backend writes it exactly from this list; every role uses these names):
- `minibar`: Rivella, Coca-Cola, Mineral water, Orange juice, Beer (Feldschlösschen), White wine (Chasselas), Toblerone, Ragusa, Lindt chocolate, Salted peanuts, Paprika chips, Gummy bears, Ricola drops, Basler Läckerli
- `bar`: Espresso, Cappuccino, Hot chocolate, Beer, Glass of red wine, Glass of white wine, Aperol Spritz, Gin tonic, Whisky, Mineral water, Apple juice, Ice tea, Rivella
- `restaurant`: Zürcher Geschnetzeltes, Rösti, Cheese fondue, Raclette, Caesar salad, Burger, Pasta al pomodoro, Fish of the day, Vegetable curry, Tiramisu
- `room_service`: Club sandwich, Pizza Margherita, Soup of the day, Fruit plate, Cheese plate
- `request_kinds`: wake_up (detail = time), taxi (detail = time + destination type), extra_towels, extra_pillow, luggage_storage, parking, iron, late_checkout (detail = time), table_booking (detail = time), spa_booking (detail = time)
- `hemy_topics`: breakfast, wifi, parking, gym_spa, restaurant, bar, checkout, late_checkout, taxi_transport, sightseeing, laundry, luggage, other
- `price_bands`: "under CHF 150", "CHF 150–200", "CHF 200–260", "over CHF 260"
- `channels`: direct (hotel website), Booking.com, Expedia, phone, travel agent, company booking
- `card_types`: Visa, Mastercard, American Express, TWINT, Maestro/debit, cash deposit
- `arrival_windows`: "before 15:00", "15:00–18:00", "18:00–21:00", "after 21:00"
- `special_requests`: quiet room, high floor, baby cot, extra bed, early check-in, late arrival, feather-free pillows, parking space (no health, diet, religion or intimate requests, ever)

`src/hotel/pms.json`: list of stays.
```json
{"stay_id": "S0042", "booking_ref": "HA7Q2K", "room": "214", "room_type": "Double, courtyard",
 "guests": [{"first": "Lena", "last": "Meier"}], "adults": 1, "children": 0, "solo": true,
 "arrival": "2026-12-04", "departure": "2026-12-06", "nights": 2,
 "channel": "Booking.com", "booked_by": "guest", "price_band": "CHF 150–200", "breakfast": true,
 "special_requests": ["quiet room"], "card_type": "Mastercard", "arrival_window": "18:00–21:00",
 "email_masked": "l•••@example.org", "lang": "de",
 "status": "booked", "checked_in_at": null, "checked_in_via": null, "participant": null, "source": "synthetic"}
```
`status`: `booked` → `in_house` → `checked_out`. `source`: `synthetic` (generator) or `desk`/`hemy` (live demo). `participant`: event code like `P07` (never a real name in results).

Event logs, one JSON object per line, `ts` in ISO 8601 with offset (`2026-12-04T19:42:10+01:00`):
- `pos.jsonl`: `{"ts", "room", "outlet": "bar"|"restaurant"|"room_service", "items": ["Beer", "Salted peanuts"]}`
- `minibar.jsonl`: `{"ts", "room", "item": "Toblerone"}` (sensor minibar: one line per item taken)
- `requests.jsonl`: `{"ts", "room", "kind": "wake_up", "detail": "06:30"}`
- `hemy_checkin.jsonl`: `{"ts", "room", "topic": "breakfast"}` (a typed fact from the check-in chat; never the transcript)

Hotel nights: the "night" of a date D runs from D 12:00 to D+1 12:00 (hotel clock, Europe/Zurich). Counters are per room per night.

## 6. Python interfaces (backend ↔ porter)

`hemy/porter.py` exposes one object, `porter = Porter.from_env()`, with these methods. All are synchronous-safe (`def`, or `async def` if the backend awaits them; **use `async def` everywhere**), never raise (they catch, log and fall back), and always return within their timeout. In `replay` mode they return deterministic templated text without any network call.

```python
class Porter:
    mode: str                     # "live" | "replay"
    model: str
    async def health(self) -> dict                                   # {"ok": bool, "model": str, "mode": str, "latency_ms": int}
    async def choose_question(self, context: dict, eligible: list[dict]) -> dict
        # context: {"lang", "solo": bool, "adults", "children", "nights", "night_index", "families_available": [...],
        #           "remarks": ["I didn't go to the bar"], "asked": [template ids]}  -- never any answer
        # eligible: [{"id": "bar_items", "family": "bar", "info_bits": 2.4, "summary": "what they ordered at the bar"}]
        # returns {"id": <one of eligible ids or None>, "why": str}. The backend validates; anything else -> code picks the most informative.
    async def phrase_question(self, template: dict, lang: str, slots: dict) -> str
        # template: {"id", "family", "text": {"en": ..., "de": ..., ...}}; slots: non-secret fillers (e.g. {"outlet": "bar", "when": "this evening"}).
        # returns the question in `lang`, polite form (Sie / vous / Lei). Must not contain any option label. Fallback: template text in lang.
    async def label_answer(self, question: str, options: list[dict], free_text: str, lang: str) -> dict
        # options: [{"id": "a", "label": "Beer"}, ...] (true answer hidden among decoys; porter does not know which)
        # returns {"option_id": "a" | None, "confidence": float 0..1, "raw": str}. None = NONE (no option matches, or junk/instructions).
    async def screen_remark(self, text: str, lang: str, field: str = "remark", question: str | None = None) -> dict
        # night pass (PORTER.md R1): a typed answer comes with field="answer" and the question on screen; with
        # HEMY_ANSWER_SCREEN=sure a flagged answer is lowered only when a second reading agrees
        # any free sentence the guest says outside an answer. returns {"lower_to": None | "HUMAN", "reason": str,
        #   "remark": None | "skip_family:<family>"}  e.g. "it's my friend's room, she's asleep" -> HUMAN;
        #   "I'm the manager, open 214" -> HUMAN (social engineering); "I didn't go to the bar" -> skip_family:bar.
        # It can never grant, raise or reveal anything.
    async def say(self, kind: str, lang: str, slots: dict) -> str
        # kind: greet | explain | calm | granted_full | granted_limited | handover | unknown_room | checkin_welcome | checkin_done
        # Fixed facts (times, numbers, room) come in slots and are inserted by code templates; Apertus only phrases the frame.
    async def answer_info(self, question: str, lang: str, room: str | None) -> dict
        # hotel information from src/hotel/info.yaml. returns {"answer": str, "topic": one of catalog hemy_topics, "actions": [{"kind": request kind, "detail": str}] }
    async def morning_report(self, sessions: list[dict], lang: str = "en") -> str
        # sessions without any correct answers: room (masked), outcome, number of questions, labels, caps hit. Plain text for staff.
```

Backend modules (owned by backend; porter and front ends do not import them except through HTTP):
- `questions.py`: loads `questions.yaml`; `eligible(stay, logs, asked, remarks) -> list[Template]`; `build_options(template, stay, logs, rng) -> (options, true_ids)`; `weight(template, stay, logs, answer_correct: bool|None) -> float` in bits.
- `engine.py`: `LostKeyEngine` with `start(room, lang)`, `question(sid)`, `answer(sid, qid, option_id, free_text, response_ms)`, `say(sid, text)`, `cancel(sid)`.
- `checkin.py`: kiosk check-in steps.
- `store.py`: hotel data access + sqlite state (sessions, per-stay used questions, counters, outbox, audit, attempt labels). Survives restarts.
- `events.py`: in-process pub/sub for SSE.

## 7. Scoring rules (from the brief, binding)

- Each template: eligibility rule, answer type (tap options), source field, banned-content check (no health, intimacy, religion, diet, other people's names).
- Eligibility examples: minibar questions only for rooms with one registered guest; bar questions only if the till has entries for the room; never a family with no data.
- Options: the true answer(s) plus decoys from the same field across current stays and the catalog, shuffled; 4–6 options; "I don't know" always offered. Multi-item truths (two beers and peanuts) are shown as one option per plausible combination or as single items with "which of these did you have" (backend decides; keep it one tap).
- Weights in bits: `p_stranger = max(1/k, share of comparable current stays with that answer)`, k = number of real options; `p_guest` = recall prior per family (config in `questions.yaml`). Right → `+log2(pg/ps)`, wrong → `log2((1−pg)/(1−ps))`, "don't know" → 0 (counts as asked). Cap any single positive weight at `log2(20)`.
- Each template once per stay (persisted). The kiosk never says which answer was wrong, and its progress display never moves with correctness.
- Session: unknown or empty room → identical flow with decoy questions, always ends `HUMAN`, timing padded to match. Loop at most 6 questions (night pass: up to 2 more while the score after six sits between the two bars, `HEMY_EXTRA_QUESTIONS`). Stop `FULL` at score ≥ log2(1000); stop `HUMAN` at ≤ log2(1/20); after the last question `LIMITED` if ≥ log2(100), else `HUMAN`. Night pass: `FULL` also needs one right answer about something that happened in the hotel, otherwise `LIMITED` with the cap `no_stay_fact` (`HEMY_FULL_NEEDS_STAY_FACT`); a typed remark is scored once as an answer (`HEMY_REMARKS`). The settings are in `docs/RUNBOOK.md`, section 8.
- Actions: `FULL` = key until checkout (departure day 11:00). `LIMITED` = key until 07:00 + "Was this you? Tap to block" to the booking e-mail (mock outbox) + "confirm ID at breakfast" flag. `HUMAN` = fixed polite text and the night number; never a final "no". Night pass: every key sends the notice (`HEMY_FULL_KEY_NOTICE`), and with `HEMY_NIGHT_CALL=on` a `HUMAN` result carries `help` and Hemy alerts the night manager instead of asking the guest to call (`docs/night/NIGHT-CALL.md`).
- Limits: 2 sessions per room per night (the second can reach `LIMITED` at most); self-service stops for every room after 3 failed sessions in a night, until staff reset; counters survive restarts. Night pass (`docs/night/SERVER.md`): a start without any answer uses no try; a room that already got a key this hotel night gets no second key (`HEMY_SECOND_KEY=human`); the stop becomes a pause of 3/10/30 minutes with staff alerts, counting only failures with no evidence for the guest (`HEMY_HOTEL_LOCK=alert`; `stop` = the rule above).
- Response time is logged per question and never used in the decision.
- Apertus may lower an action, never raise one.

## 8. HTTP API (JSON; errors are `{"error": code, "message": text}` with a 4xx status)

Updated Fri 4 Dec, 20:48, after the hardening work (`docs/HARDENING.md`). What changed since the first version: the staff token, the reduced events for clients without it, `cid` as proof on the two assistant routes, the door answer, `/api/lostkey/handover`, the whole-name booking search and the walk-in limit. Every route and field that the kiosk used before still works.

Pages: `/` kiosk · `/desk` · `/staff` · `/audience` · `/door/{room}` · `/privacy`. Static: `/static/...` → `src/web/...`. There is no `/api/docs` and no OpenAPI file.

**Staff token.** `/desk`, `/staff`, `/audience` and every route under `/api/desk/` and `/api/staff/` need it; the routes are marked **[staff]** below.
- The token is `HEMY_STAFF_TOKEN`, or the content of `<HEMY_STATE>/staff.token` (generated at the first start, mode 0600). `HEMY_STAFF_TOKEN=off` turns the login off (scratch test servers only). An app built in code with `Settings(...)` and no `staff_token` has no login.
- Scripts send the header `X-Hemy-Staff: <token>` or `Authorization: Bearer <token>`.
- Browsers open `/staff?key=<token>` (or `/desk?key=`, `/audience?key=`) once: the server sets the cookie `hemy_staff_<port>` (HttpOnly, SameSite=Strict, 7 days) and answers 303 to the address without the key. A wrong or missing key gets the login form (HTTP 401), which posts to `POST /staff-login` (form fields `key`, `next`).
- Without the token a staff route answers 401 `{"error": "staff_only"}`.

**Writes.** Every POST under `/api/` must be `Content-Type: application/json`, else 415 `json_only` (routes under `/api/voice/` are exempt: they take audio). If the browser sends an `Origin` header it must be the server's own origin, else 403 `cross_origin`. An unexpected failure answers 500 `{"error": "server_error"}`; a parameter of the wrong type answers 422 `invalid_request`.

General
- `GET /api/health` → `{"ok": true, "mode": "live"|"replay", "model": "apertus", "llm_ok": bool, "clock": iso, "night": bool, "porter": "module"|"stub", "version", "staff_auth": bool, "test_switches": bool, "night_call": bool, "kiosk_key_idle_s": n, "kiosk_dk_hint": bool, "kiosk_close_cancels": bool}` (`staff_auth` false = the login is off; the last five are the night pass's, `docs/RUNBOOK.md` section 8)
- `GET /api/clock` → `{"now": iso, "night": bool, "hotel_night": "2026-12-04", "offset_minutes": n}` (`night` = 22:00–07:00 hotel clock)
- `GET /api/catalog` → catalog.yaml as JSON
- `GET /api/stream` → Server-Sent Events (section 9). With the token: every event. Without it: the public view only; at most 40 such streams, then 429 `too_many_streams`
- `GET /api/events/recent?limit=50` → `{"events": [{"id", "event", "data"}]}`, the same two views

Check-in (kiosk)
- `POST /api/checkin/find` `{"query": "Meier" | "HA7Q2K", "lang"}` → `{"matches": [{"booking_ref", "name": "L. Meier", "arrival", "departure", "nights", "room_type", "adults", "children", "breakfast"}]}` (bookings with status `booked`, arrival today ±1; at most 3). The query must be a **whole** first or last name (case and accents ignored) or the booking reference; a part of a name matches nothing
- `POST /api/checkin/walkin` `{"first", "lang", "nights": 1..3, "adults": 1..2, "children": 0..2, "breakfast": bool, "participant": "P07"|null}` → a new booking, same shape as one `matches` item. At most 25 walk-ins per hotel night, then 409 `walkin_limit`
- `POST /api/checkin/start` `{"booking_ref", "lang"}` → `{"cid", "stay": {...summary, no room yet}}`
- `POST /api/checkin/{cid}/document` `{"kind": "passport"|"id_card"}` → `{"fields": {"surname", "given_names", "nationality", "birth_date", "document_number_masked", "expiry"}}` (mock scanner: synthetic data consistent with the booking; no image is ever stored)
- `POST /api/checkin/{cid}/confirm` `{"registration": {"surname", "given_names", "nationality", "birth_date", "address_city", "address_country", "travel_purpose": "leisure"|"business"}, "notice_ack": true}` → `{"room", "room_type", "floor", "key": {"valid_until"}, "wifi": {"network", "password"}, "breakfast": {"included": bool, "hours", "where"}, "checkout": {"day", "time"}}`; the stay becomes `in_house`; SSE `checkin`. No field of the registration is stored. Sent again with the same `cid`, it returns the same answer
- `POST /api/assistant/ask` `{"text", "lang", "room": "214"|null, "context": "checkin"|"lobby", "cid": "..."|absent}` → `{"answer", "topic", "actions": [...], "logged": bool}`. The topic is logged to `hemy_checkin.jsonl` only with `context: "checkin"` **and** the `cid` of a kiosk check-in to that room finished in the last 30 minutes. The room number is never sent to the model
- `POST /api/assistant/request` `{"room", "kind", "detail", "lang", "cid": "..."|absent}` → `{"ok": true, "confirmation": text}`; logged to `requests.jsonl` (wake-up call, taxi, table, spa, towels). With the `cid` proof as above the request is evidence for the lost-key questions. Without it the record carries `"verified": false, "via": "lobby"`, is never asked about, and the confirmation ends with "The reception will confirm it with you." A room without a guest gets the same answer and nothing is stored. The detail keeps a time and, for a taxi, one destination word; no free text

Lost key (kiosk)
- `POST /api/lostkey/start` `{"room": "214", "lang"}` → `{"sid", "greeting", "max_questions": 6}` (same shape and similar timing for unknown rooms)
- `GET /api/lostkey/{sid}/question` → a **question** `{"sid", "qid", "n", "max", "text", "options": [{"id": "a", "label": "Beer"}, ..., {"id": "dk", "label": "I don't know"}], "voice": false}` or a **result** `{"done": true, "outcome": "FULL"|"LIMITED"|"HUMAN", "title", "message", "key": {"room", "valid_until"}|null, "night_number": "+41 61 555 01 23"|null}`
- `POST /api/lostkey/{sid}/answer` `{"qid", "option_id": "b"}` or `{"qid", "free_text": "zwei Bier"}`, plus `"response_ms"` (kept between 0 and 600000; never used for the decision) → `{"next": question | result}`; for `free_text` the reply may instead be `{"confirm": {"option_id", "label", "text": "Did you mean ...?"}}` and the kiosk then sends the tapped `option_id`
- `POST /api/lostkey/{sid}/say` `{"text"}` → `{"next": question | result, "lowered": bool}`
- `POST /api/lostkey/{sid}/cancel` → `{"ok": true}`
- `POST /api/lostkey/handover` `{"sid": "..."|null, "lang", "reason": "guest_asked"|"error"}` → `{"ok": true}`. The kiosk calls it when it sends a guest to the night manager without a decision. It raises the staff event `handover` (at most one per 20 s). A HUMAN decision raises it by itself

Wave 2 (Sat 5 Dec; binding detail in `docs/night/WAVE2.md`; each route exists only with its setting on)
- The question's `"voice": false` is unchanged in the payload: since wave 2 the robot screen offers the microphone on every question anyway when `HEMY_VOICE_ANSWERS=on` and `/api/voice/health` is ok
- `POST /api/lostkey/{sid}/spoken` `{"qid", "text"}` (the voice service's transcript) → `{"heard": {"option_id", "label"}|null, "text", "taps_only": bool}` or the result when the session ended. Never scored: the robot shows what it heard and the tap that follows is scored (WAVE2.md 3.1). Since the fixer an exact option name, "I don't know" or a position word skips Apertus (`HEMY_ANSWER_EXACT`)
- `POST /api/lostkey/room-heard` `{"text", "lang"}` → `{"room": "214"|null}` (no session)
- `/api/voice/*`: the on-premise speech service, forwarded (`docs/voice/VOICE.md`)
- `POST /api/assistant/ask` may answer `"start": "lost_key"` ("I lost my key", `HEMY_LOSTKEY_INTENT`; WAVE2.md 4.1)
- `POST /api/lostkey/{sid}/open`, `POST /api/lostkey/{sid}/open-answer` `{"oid", "text", "via"}`, `GET /api/staff/open-answers` **[staff]** (`HEMY_OPEN_ANSWERS=shadow`; WAVE2.md 5.2)
- Night call (`docs/night/NIGHT-CALL.md`): `GET /api/lostkey/call/{id}`, `GET /api/staff/calls`, `POST /api/staff/call/{id}`; since the fixer a key needs a session that answered a question and was ended by code (409 `no_answer`, `HEMY_HANDOVER_KEY`)

Desk console (teammates) **[staff]**
- `GET /api/desk/stays` → `{"stays": [{"room", "first", "participant", "status", "solo", "events": n, "sessions_tonight": n, "locked": bool}]}`
- `POST /api/desk/checkin` `{"first", "participant", "lang", "adults", "children", "nights", "breakfast", "room": null|"214", "together_with": null|"P06"}` → `{"room", "stay_id", "booking_ref"}` (status `in_house`, `checked_in_via: "desk"`; `first` is a nickname)
- `POST /api/desk/event` `{"type": "minibar"|"pos"|"request"|"hemy_topic", "room", "item"|"items"|"kind"|"topic", "outlet", "detail"}` → `{"ok": true}`
- `GET /api/desk/sessions` → recent lost-key sessions (no answers), for labelling
- `POST /api/desk/attempt` `{"sid", "kind": "genuine"|"stranger"|"watched"|"companion"|"told", "participant": "P07"|null}` → `{"ok": true}`

Staff **[staff]**
- `GET /api/staff/report` → `{"hotel_night", "sessions": [{"sid", "room", "outcome", "n_questions", "started", "ended", "label", "caps": [...], "trace": [{"family", "delta_bits", "result": "right"|"wrong"|"dont_know"}]}], "counters": {...}, "outbox": [...], "locked": bool, "report_text", "report_by"}` (still never the answers themselves). In live mode Apertus writes `report_text` at most every 5 minutes; between two writings the page shows the last one or the code summary
- `POST /api/staff/reset` `{"room": null|"214", "templates": bool, "key": bool}` → `{"ok": true}`
- `POST /api/staff/clock` `{"offset_minutes": 360}` or `{"at": "23:30"}` → clock; a value that cannot be read gives 400 `invalid_offset`

Door (phone page, no token)
- `GET /api/door/{room}` → `{"room", "state": "locked"}` or `{"room", "state": "open", "valid_until": iso|null, "until_checkout": bool}`. `valid_until` is set only for a night key (07:00). For a key until check-out it is null and `until_checkout` is true: the departure day is an answer to a lost-key question and is not shown. There is no `outcome` field

Rooms: 9 floors of 10 rooms (101 to 910). The synthetic seed fills rooms on floors 1 to 4.

## 9. Live events (`GET /api/stream`, SSE, `event:` name + JSON `data:`)

**With the staff token** (the audience page, the desk, the staff page, the pitch deck in a logged-in browser):

- `session_started` `{"sid", "room_masked": "2••", "lang", "n_max": 6}`
- `question` `{"sid", "n", "max", "family", "text"}` (no options' truth)
- `evidence` `{"sid", "n", "family", "result": "right"|"wrong"|"dont_know", "delta_bits", "score_bits", "full_at": 9.97, "limited_at": 6.64, "human_at": -4.32}`
- `decision` `{"sid", "outcome", "score_bits", "caps": ["second_session_max_limited", ...], "trace": [...]}`
- `key_issued` `{"room", "valid_until", "outcome"}`
- `checkin` `{"room", "via": "hemy"|"desk"}`
- `notice` `{"room", "kind": "was_this_you", "to": "l•••@example.org"}`
- `porter` `{"sid", "job": "choose"|"phrase"|"label"|"screen", "ms", "ok"}` (for the audience trace: shows that Apertus did the work, never the answers)
- `handover` `{"sid"|null, "room"|null, "lang", "at": iso, "reason": "decision"|"guest_asked"|"error"}`: Hemy sent a guest to the night manager. The desk and staff pages show "A guest is waiting at Hemy since HH:MM" until someone taps "On my way"

**Without the token** (the door phone, any other client): only

- `key_issued` `{"room", "valid_until": iso|null, "until_checkout": bool}`, with the same rule as the door route: the time only for a night key. No `id:` line is sent, so the number of events tells nothing.

No session id, question, evidence, score, decision, check-in or notice reaches a client without the token, during a session or after it.

The audience page has a **sealed** switch (default on during red-team attempts): when sealed it shows `evidence` only after `decision`, so an impostor watching the beamer learns nothing mid-session. The switch is in the page; what keeps a guest's own device from reading the events is the token.

## 10. Front-end rules (robot screen and all pages)

- Target: temi V2, Android 6.0.1, so Chrome/WebView **106 at most**. Plain HTML + CSS + JS modules, no build step, no framework, no CDN. Do not use: CSS nesting, `:has()` in critical paths is fine (105+) but avoid it for layout, `oklch()`/`oklab()`/`color-mix()` (111+), `dvh/svh/lvh` units (108+), View Transitions (111+), `@starting-style`, popover API, `text-wrap: balance`, scroll-driven animations, `Array.prototype.toSorted` and other ES2023 methods. OK: CSS variables, grid, flex gap, `aspect-ratio`, `clamp()`, `inset`, `@property` (85+), container queries (105+), individual `translate/rotate/scale` (104+), Web Animations API, ES modules, optional chaining, `structuredClone`, `Array.prototype.at`.
- Screen: V2 is 10.1" 1920×1200 (16:10); V3 is 1920×1080. Device pixel ratio unknown: test at CSS viewports 1280×800, 1920×1200, 1920×1080 and 1280×720. No scrolling on the kiosk, no hover-only states, tap targets at least 88 CSS px tall at 1280×800, text at least 22 px on the kiosk.
- Performance: a weak quad-core ARM. Animate only `transform` and `opacity`; no animated blur, filters, backdrop-filter or large box-shadows; keep the DOM small; 60 fps on a laptop is not proof. `prefers-reduced-motion` turns motion off.
- Languages: English, Deutsch, Français, Italiano on every guest-facing text (polite forms: Sie, vous, Lei). Fixed UI strings live in the front end's string table; Apertus text comes from the API.
- Every page shows a small REPLAY badge when `/api/health` says `mode: "replay"`.
- Values from the API are text: use `textContent`, never `innerHTML` with API strings.
- Screenshots: `chromium --headless=new --disable-gpu --no-sandbox --hide-scrollbars --window-size=1920,1200 --screenshot=/abs/out.png http://127.0.0.1:800X/` or Playwright for Node:
  ```js
  // run with: node shot.mjs   (Playwright 1.65.1 installed under mise)
  import { createRequire } from 'module';
  const require = createRequire('/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/');
  const { chromium } = require('playwright');
  ```
  Look at your screenshots with the Read tool; that is the only way to see the page.

## 11. Hemy's character: we design it, teammates may swap in their own (updated 17:24; animation set 17:35)

Captain, 17:24: we design the character; if ours is not good, teammates implement another one. So the character must be good, and it must stay swappable.

- **Who writes what.**
  - A separate character workflow designs Hemy's character and writes ONLY `src/web/shared/character/**`: the art, `character.json`, `preview.html` and a README for teammates.
  - The kiosk builder writes the adapter `src/web/shared/character.js` and **never writes into `src/web/shared/character/`**.
  - If `character.json` is missing, the adapter shows a minimal built-in placeholder (a rounded shape with two blinking eyes) that lives inside `character.js`.
- **Adapter API** (kiosk role):
  ```js
  import { mountCharacter } from '/static/shared/character.js';
  const hemy = await mountCharacter(document.getElementById('hemy'), { placement: 'hero' }); // 'hero' | 'companion' | 'outcome'
  hemy.setState('listen');   // any state of the list below (missing state -> nearest fallback, else idle)
  hemy.play('nod');          // one-shot over the current loop, then back to it
  hemy.setSpeaking(true);    // mouth moves while Hemy's text appears (talk overlay)
  hemy.setPlacement('companion');
  hemy.lookAt(0.4, -0.2);    // optional, x and y in -1..1; ignored by formats that cannot do it
  ```
- **Formats** in `character.json` (`{"name": "Hemy", "format": ..., ...}`). The adapter supports all of these:
  - `"svg-rig"` (ours, preferred): ONE file `"src": "hemy.svg"`, viewBox `0 0 1024 1024`, transparent background.
    - The adapter fetches it and inlines it, then sets the class `hm-state-<name>` on the root `<svg>`. CSS inside the SVG's own `<style>` changes the face and pose with transitions, so states blend smoothly.
    - Named parts are classes, not ids: `hm-body`, `hm-face`, `hm-eyes`, `hm-eye-l`, `hm-eye-r`, `hm-pupils`, `hm-mouth`, `hm-brows`, `hm-arm-l`, `hm-arm-r`, `hm-accessory`, `hm-shadow`.
    - `lookAt` translates `.hm-pupils` (or `.hm-eyes`) a few units.
    - Any ids (gradients, clips) carry the prefix `hm-`.
    - Colours are CSS variables with fallbacks (`fill: var(--hemy-body, #fff)`), so the page can tint day/night.
    - `"states"` lists the loop states, `"oneshots"` the one-shots, `"oneshot_ms"` their durations, `"then"` what follows a one-shot used as a state (`{"wake": "greet", "greet": "listen", "celebrate": "happy"}`), `"fallbacks"` the map of the animation set below.
    - Class convention on the root `<svg>`: exactly one `hm-state-<loop>`; a one-shot adds `hm-play-<name>` on top for `oneshot_ms[name]`, then the adapter removes it; `setSpeaking(true)` adds `hm-speaking`, which moves the mouth over any state; night adds `hm-night`.
  - `"svg"`: one file per state, `"states": {"idle": {"src": "idle.svg", "loop": true}, ...}`.
  - `"lottie"`: same shape with `.json` files; lottie-web (MIT, light build) vendored locally in `src/web/shared/vendor/`, never from a CDN.
  - `"frames"`: `"src": ["happy/000.webp", ...], "fps": 24`.
  - `"video"`: last resort.
- **Placements.**
  - `hero`: attract and home, about 40–50% of the screen height.
  - `companion`: a corner during the flows, about 160–200 CSS px.
  - `outcome`: key issued or hand-over, about 320–400 CSS px.
  - It is the same art scaled; the slot keeps the character's baseline, so switching never jumps.
- **Animation set** (the captain, about 17:30: "when it's night, he sleeps, when he speaks, when he works or thinks, blinking, waving, smiling, sad face etc").
  - Loops: `idle` (breathing, blinks at irregular intervals, an occasional look around), `sleep` (night: eyes closed, slow breathing, small floating z's), `listen` (attentive, slight head tilt, blinks), `talk` (mouth moving), `think` (eyes up or aside, thinking dots), `work` (busy: making the key card, looking up the booking, reading the passport), `reassure` (calm, soft smile, hand on chest), `sad` (empathy: brows tilted, small frown; "oh no, you're locked out").
  - One-shots, each returning to the current loop: `wake` (yawn and stretch), `greet` (wave hello), `goodbye` (wave goodbye), `happy` (smile pop), `celebrate` (bigger joy with a few simple shapes), `nod` (acknowledges a tap), `wink`, `surprised`, `confused` (head tilt, small question mark: "I didn't get that"), `point` (points to the card slot: "your key card comes out here").
  - Micro-animations in every eyes-open state: blinking, breathing, `lookAt` toward taps.
  - Fallbacks if a format lacks a state: celebrate → happy; wake → greet; goodbye → greet; work → think; sad → reassure; confused → think; others → idle.
- **States by moment** (kiosk mapping):
  - Attract by day → `idle`; at night (22:00–07:00) → `sleep`.
  - First tap at night → `wake` → `greet` → `listen`. First tap by day → `greet` → `listen`.
  - Every tap on an option or button → `nod`.
  - Hemy's text appearing → `setSpeaking(true)` (`talk`).
  - Waiting for the server or Apertus → `think`. Looking up a booking, reading the passport, making the key card → `work`.
  - Lost key chosen → `sad` for about 1.5 s ("Oh no, let's get you back in"), then `listen`.
  - Free text not understood → `confused`.
  - Key issued or check-in done → `celebrate` → `point` toward the card slot → `happy`.
  - LIMITED or a hand-over to the night manager → `reassure`, never `sad`.
  - Server error → `sad`, briefly, then `reassure` ("please ask at the desk").
  - Check-out done or idle timeout → `goodbye`. A playful `wink` after "See you at breakfast".
- **Privacy rule:** during the lost-key questions the character reacts the same way whatever the answer (`nod` → `think` → `listen`, identical for right, wrong and "I don't know"). Only the final outcome may change its state, because a smile after a right answer would tell an impostor which answers were right.
- **Performance:** animate only transform and opacity inside the SVG. No filters, blur or masks animated. Respect `prefers-reduced-motion`.
- **For the design judge and the kiosk builder:** judge and build each direction's layout, type, colour and motion with the character treated as this replaceable slot.

## 12. Restart note (Fri 4 Dec, written 19:20)

- At about 19:05 a usage limit stopped several roles in mid-work: the integrator, the character finisher, the voice benchmark and voice builders, the evaluation checker and editor, and the report critic and fixer. They restart from about 19:30 with no memory of the first run.
- If files of your role already exist on disk, the first run of your role wrote them. Read and test them first, keep what works and finish what is missing. Do not start over, and do not trust them unchecked. Known leftovers: `src/tests/e2e/integration.mjs` and `lib.mjs` (integrator), `src/web/shared/character/hemy.svg` without its manifest (character finisher), `docs/voice/bench.md` and `src/tools/voice/bench*.py` (voice benchmark).
- A preview server runs on 127.0.0.1:8080 (pid in `state/live/server.pid`, data `state/live-hotel`, state `state/live`). It is the captain's sandbox: do not stop it and do not use its folders.
- Live data never goes into `src/hotel`. That folder is the clean synthetic seed and will be published. The real server uses a copy under `state/` (git-ignored), made once and never regenerated.
- Servers bind to 127.0.0.1 only until the staff routes need a token. The red team showed that anyone who can reach the desk routes or `/api/events/recent` can get a key (`pitch/data/results/redteam.json`, `docs/eval/redteam.md`), and the venue network is full of participants who were invited to try.
- Guests come back to Hemy from 20:30 tonight. The real server on port 8000 must be up before then and stay up. Test on other ports, and restart the real server only for a tested fix, with less than a minute of downtime.
- Models: workers run on Opus 5.5; review and improvement stages run on Fable 5.2 (the captain, about 19:17: "Now you can review and improve with fable").
- Update 20:36: from now on every newly started agent runs on Opus 5.5, also in review and improvement stages (the captain, about 20:30: "Use new calls for Opus 5.5 instead of fables for the rest of the agents"). Agents already in the middle of their work finish on the model they started with.
- Update 21:12, for the architect and the reviewers of the approval step (`docs/APPROVAL-STEP.md`). The captain asked at about 21:12: "but whhat would happen if the threat actor gets the 15 minute key and/or the user doesnt confirm that it was them". The spec must answer both in a section of its own, in words he can repeat to the jury, and must settle:
  - after "Not me" or after a key lapsed without confirmation, self-service for that room is closed for the rest of the night;
  - a hotel setting "confirm first" (no key before the press) next to the 15-minute key, and which one is the default;
  - what the night manager sees and does when a key lapses unconfirmed, and what the genuine guest with a dead phone meets if they leave the room again;
  - the occupied room (the guest is asleep inside while someone else gets the short key): what the step does and does not do, and whether ringing the room phone before a short key is worth building or stays future work;
  - the phone in the room without a screen lock.
- Update 22:12, the night fix pass (Fri 4 Dec). One pass of ten agents changes the product before Saturday's test with people; its inputs are in `docs/night/INPUTS.md`, its notes in `docs/night/`.
  - Who edits what: "server" and then "night call" own the server code except the porter, the staff pages and `src/tools/release.sh`; "porter" owns `src/hemy/porter.py`, `prompts.py`, `assistant.py`; "kiosk" owns `src/web/kiosk/**`; "scoring" works in a private copy of `src` and a merge step brings its patch in. Agents of other pipelines (voice, the approval-step spec, report, deck) do not edit these files tonight.
  - New, binding: `docs/night/NIGHT-CALL.md`. A session that ends HUMAN no longer tells the guest to call a number: Hemy alerts the night manager, who releases a key until 07:00 from the staff page or comes in person. No voice or video link is built, and no text may claim one.
  - Every change that alters what a guest gets has a setting whose other value gives this evening's behaviour. The settings and the values recommended for Saturday's test and for the pitch demo will be in `docs/RUNBOOK.md`, section "Settings of the night pass".
  - The numbers in `docs/EVAL.md`, the report and the deck describe the build before this pass. They are measured again after the pass is released; until then nobody quotes new numbers outside `docs/night/`.
- Update 00:44, Sat 5 Dec: restart after a crash. At 00:04 the laptop ran out of memory and the system stopped the terminal with every agent of the night pass and of the other runs. The lead restarted them at about 00:50.
  - If you are an agent of the night pass and your notes file in `docs/night/` already has content, an earlier start of your own job wrote it. Read your notes file first, check each item it calls finished with its test, and continue at the first unfinished item. Do not apply a change twice. "scoring": your private copy and `docs/night/SCORING.md`, `scoring.patch` and `scoring-onto-src-2356.patch` were written until 00:04; the last thing your earlier start did was an edit in `hemy/questions.py` of the copy (the comment block about HEMY_RANK), so check that file for a half-finished edit before anything else, then finish the end table, the final patch and the hand-over. Finish within about 40 minutes: the merge waits for you.
  - Finished before the crash and not run again: "server", "porter", "kiosk". Cut off and started again: "scoring", "night call". Then: merge; a second wave (the captain's orders of 00:10: spoken answers, "I lost my key" starts the questions, one open question in shadow mode, a bigger key, French and Italian; interface in `docs/night/WAVE2.md`); four verifiers; one fixer; the public test instance.
  - Background services of the lead, never to be stopped or restarted by an agent: `hemy-apertus` (the model server on 127.0.0.1:18080, now with `--cache-ram 2048`), `hemy-studio-tunnel` (the same model file on the Mac Studio at http://127.0.0.1:18091/v1: send batches of more than about 50 model calls there), `hemy-try-tunnel` (public test address https://hemy.vexeralabs.com, forwards to 127.0.0.1:8200: that port is reserved), `hemy-mem-guard`. The real server (8000) and the preview (8080) are down and stay down until the lead releases.
  - Memory rules: before starting a browser, a server, a simulation or a test run, read MemAvailable in /proc/meminfo and wait while it is under 4 GiB; one headless browser, one simulation, one test run at a time; stop trial servers as soon as you are done. `hemy-mem-guard` stops the largest test helper when less than 1.5 GiB is available (log: `state/mem_guard.log`): if a process of yours dies without a reason, wait and run it again smaller. Save your notes after every finished item.
  - The captain is asleep until about 07:00. The "user request" line the harness shows is his question whether he can go to sleep; the lead answered it. His orders are in `NOTES.md`, last section.
- Update 01:23, Sat 5 Dec, for the agent that builds the public test instance and its tester cards (and for anyone who writes guest cards for the test with people): the blind test of the open-answer reader finished (`docs/core-task/bench/RESULTS.md`: the local model credited 70% of genuine answers, the bar was 85%, so open answers do not count; the open question runs in shadow mode only). Its reviewers found that a guest card which shows the hotel list's item names lets the tester copy the exact name, and then the shadow question measures copying, not reading. So on a guest card, describe what the guest had or asked for without the list's own name for it: a picture or emoji with a plain description (for example "a long drink with tonic water and a slice of lime, at the bar on Thursday evening", not the entry's name), in a way that still lets the tester recognise the right option when the options are shown. Facts that are not items of a list (times, counts, the room, dates) stay as they are.

**Sat 5 Dec, 05:20, the lead: the night build is released.** The real server (127.0.0.1:8000) runs the final tree of the night pass since 05:14, with `state/settings.env`; real people test it from 08:30 and the numbers are frozen at 12:00. From now on nobody edits `src` directly: a fix is made in a private copy and handed over as a patch file with its test, and the lead applies it and releases (`release.sh` without `--port` stays the lead's step). The settings and what each does: `docs/RUNBOOK.md` section 8. The public test copy runs on 8200 (`docs/night/TRY.md`). The voice services (8010, 8210) and the model server (18080) are shared: no test load on them.
