# Hemy hardening record

Written Fri 4 Dec 2026, between 20:38 and 20:48 CET, by improver "core" (everything except the robot screen).
It answers the four reviews of 19:25 to 20:06 (security, privacy, guest experience, robustness: 59 findings).
The robot screen (`src/web/kiosk/**`) has its own improver; what that role needs from this work is in section 4.

**State of this work:** all changes are in `src/`. Nothing here is on the real server (`127.0.0.1:8000`) until the captain runs `src/tools/release.sh`. I did not touch the real server, its snapshot, its data or its state.

## 1. How each finding was checked

- **Before:** a copy of the released snapshot (`state/release/src`, released 20:04) in my scratch folder, run in process and as a scratch server on port 8062.
- **After:** `src/`, run in process and as a trial release on port 8061 (`release.sh --port 8061`, replay mode, scratch data and state).
- The same scripts ran on both: `repro.py` (API, in process), `ui_checks.mjs`, `desk_queue_real.mjs` and `login_lost.mjs` (browser). They are in `/tmp/claude-1000/s/965696757333/scratchpad/review-core/scripts/`.
- "Read in code" means I did not run the old behaviour, only read the cited lines.
- No check asked Apertus to write anything. Everything ran in replay mode, apart from one start in live mode that only asked the model server whether it is up (start 0.36 s, `llm_ok` true). So no live-model run confirms these fixes.

Finding names: S = security review, P = privacy, U = guest experience, R = robustness, numbered in the order of each review.

## 2. The staff token

`/desk`, `/staff`, `/audience` and every `/api/desk/*` and `/api/staff/*` route need the staff token. The kiosk, the door page and the privacy page need none.

- **Where it comes from.** `HEMY_STAFF_TOKEN` in the environment, else a token generated once into `<HEMY_STATE>/staff.token` (mode 0600). It survives restarts and releases. Fewer than 8 characters stops the server at start. `HEMY_STAFF_TOKEN=off` turns the login off, for scratch test servers only; `release.sh` refuses `off` on port 8000 and `run.sh` refuses it on any address other than 127.0.0.1.
- **How a browser logs in.** Open `/staff?key=<token>` (or `/desk?key=`, `/audience?key=`) once. The server sets the cookie `hemy_staff_<port>` (HttpOnly, SameSite=Strict, 7 days) and redirects to the address without the key. Or type the token into the form that the three pages show without a login.
- **How a script logs in.** Header `X-Hemy-Staff: <token>` or `Authorization: Bearer <token>`.
- **Where the token is printed.** `release.sh` prints the links in its own output, which is the terminal of whoever runs it, and never into the server log. `run.sh` prints the link only when its output is a terminal; into a file or a pipe it names the token file instead (checked: 0 lines with the token). The access log drops query strings, so the token is not in `state/server.log` (checked: 0 lines with `key=` after a trial release and a login by link).
- **Apps built in code** with `Settings(...)` and no `staff_token` have no login. That is what the unit tests and the in-process evaluation tools use. A server started from the environment (uvicorn, `run.sh`, `release.sh`) always has the login unless `off` is set.

## 3. Findings, fixes and tests

Tests are in `src/tests/test_hardening.py` unless another file is named. "e2e (i)" is block (i) of `src/tests/e2e/integration.mjs`.

### Group 1: the staff token, and events without evidence for anyone else

| Finding | Before (snapshot) | Fix | After | Test |
|---|---|---|---|---|
| S2, P7 (critical): desk, staff and event routes need no login; the kiosk tablet reaches them through `adb reverse` | Reproduced: six staff and desk calls without a token all answered 200, including a clock change and a desk event | Staff token on all of them (`api.py`: `staff_only`, `_staff_page`, `/staff-login`) | The same six calls answer 401; the three pages show a login form with HTTP 401 | `test_staff_routes_need_the_token`, `test_staff_pages_login_by_link_and_by_form`, `test_staff_token_from_the_environment`; e2e (i) |
| S2, P6: `/api/stream` and `/api/events/recent` show session id, question, right or wrong, weight and score to anyone, live | Reproduced: mid-session, without a token, `evidence` with `result=wrong`, `delta=-3.0` and the session id | Without the token a client gets only `key_issued`, reduced to `{room, valid_until, until_checkout}` (`events.public_view`). No event id on the public stream. At most 40 public streams | Mid-session: no events. After the decision: one `key_issued` with those three fields | `test_events_without_the_token_carry_no_evidence`, `test_public_view_of_each_event`, `test_stream_public_and_staff_views`; e2e (i) |
| S3 b: `?key=` would land in the server log and stay in the address bar | Read in code (the snapshot had no token) | 303 to the clean address, `Referrer-Policy: no-referrer`, query strings and lost-key or check-in ids stripped from the access log | Trial release: address after login is `/staff`; 0 log lines with `key=` | `test_access_log_has_no_query_and_no_session_id`, `test_staff_pages_login_by_link_and_by_form` |
| S3 c: one cookie for every port of the laptop | Read | Cookie name carries the port: `hemy_staff_8000` | Browser check: `hemy_staff_8061 httpOnly=true sameSite=Strict` | `test_staff_pages_login_by_link_and_by_form` |
| S3 d: a form on another site can write (any content type is read as JSON) | Reproduced: a write with `Origin: http://evil.example` and one sent as `text/plain` both answered 200 and moved the clock | Every POST under `/api/` must come from the same origin and be `application/json` (`api_guard`) | 403 and 415; the clock did not move | `test_writes_refuse_other_origins_and_forms`; e2e (i) |
| S12, S3 f: `/api/docs` loads scripts from a CDN and lists every route | Reproduced: 200 and 200 | Docs and the OpenAPI file are off | 404 and 404 | `test_no_api_docs` |
| S8, P15.3: the door route tells FULL or LIMITED and the departure day for any room | Reproduced: `{"valid_until": "2026-12-06T11:00", "outcome": "FULL"}` | No `outcome`; the time only for a night key (07:00, which is public); `until_checkout: true` otherwise. The door page says "Key valid until check-out" and polls every 2 s | `{"state": "open", "valid_until": null, "until_checkout": true}` | `test_events_without_the_token_carry_no_evidence`; e2e (c) and (i) |

Decision that differs from the review (S3 e): the review asked for the whole stream behind the token. I kept a public view with the reduced `key_issued` only, so the door phone keeps turning green at once and the pitch deck gets a 200 instead of a 401.

### Group 2: facts from unverified guest routes never become evidence

| Finding | Before | Fix | After | Test |
|---|---|---|---|---|
| S1, U3 (critical): anyone books a wake-up call, taxi, table or spa slot for a typed room, and Hemy later asks about it | Reproduced on 20 rooms: 80 planted requests entered the rooms' evidence, 11 questions were about them, 1 of 20 strangers got a key (my attacker answered "I don't know" to the rest; the reviewer's stronger one did better) | A request counts as evidence only with the `cid` of this kiosk visit's finished check-in to that room, for 30 minutes (night pass: 5 minutes, one topic and one request per `cid`, `HEMY_CHECKIN_PROOF_MIN` and `HEMY_CHECKIN_PROOF_USES`; docs/night/SERVER.md S1). Otherwise it is stored as `verified: false, via: lobby` for the reception and `HotelData` skips it. The same rule for the check-in topic of `/api/assistant/ask`: without the proof nothing is stored | 0 planted facts in the evidence, 0 questions about them, 0 of 20 keys | `test_requests_typed_at_the_kiosk_are_not_evidence`, `test_kiosk_checkin_proves_only_its_own_room`; `tests/test_api.py::test_assistant_request`; e2e (i) |
| S3 a: a finished lost-key session must not count as proof | Read (it never did in the snapshot; the review warned against adding it) | Only the check-in `cid` proves a room. It is in no event and no log line | | `test_kiosk_checkin_proves_only_its_own_room` |
| S5: a request tells which rooms are taken | Reproduced: 200 for a taken room, 404 for room 999 | The same answer for every room; nothing is stored for a room without a guest | 200 and 200 with the same body | `test_guest_routes_do_not_tell_which_rooms_are_taken`; e2e (i) |
| S9, P8: three letters of a name list the bookings | Reproduced: `Sut` returned the booking with reference, dates, party and breakfast | The whole first or last name, or the booking reference | Three letters return nothing | `test_booking_search_needs_the_whole_name` |
| S10: kiosk walk-ins can use up every free room | Reproduced: 25 walk-ins, then the desk got `hotel_full` | At most 25 walk-ins per night (`walkin_limit`, 409); 9 floors instead of 6. Since the night pass only confirmed walk-ins count (`docs/night/SERVER.md`) | 25 walk-ins, then `walkin_limit`; the desk still checked a guest in | `test_more_rooms_and_a_walkin_limit` |

### Group 3: guest text out of stdout and logs

| Finding | Before | Fix | After | Test |
|---|---|---|---|---|
| P13: three log lines print up to 200 characters of a rejected model reply | Read in code (`assistant.py`, `porter.py` twice). The reviewer found them silent with the shipped log level | They log the reason only; the reason "lost fact: <text>" became "lost a fact" | | `test_rejected_model_replies_are_not_logged`, `test_guest_words_reach_no_file` |
| P9: request details keep free text ("never your words") | Reproduced: "my wife is ill" and "to the oncology clinic" stored word for word, from the kiosk and from the desk | A taxi keeps the time and one destination word from a fixed list; towels, pillow, iron and the like keep no detail | None of the four markers is in `requests.jsonl` | `test_request_details_keep_no_free_text` |
| S7, P5: Apertus gets the party size and the nights when it chooses the question | Read in code (`engine.py`, `prompts.py`) | The choice context is `lang`, `families_available`, `remarks`, `asked` only | | `test_apertus_gets_no_fact_of_the_stay_when_it_chooses` |
| P15.4: the hotel-information prompt gets the room number | Read in code | The room is not passed to the model | | `test_the_hotel_question_reaches_the_model_without_the_room` |
| Not in the reviews: a wrong parameter is repeated in the error message | Reproduced: `?limit=MARKERLIMIT` came back as `'input': 'MARKERLIMIT'` | The message is fixed text | | `test_a_wrong_parameter_is_not_repeated_in_the_error` |

### Group 4: the privacy page says only what the code does

| Finding | Before | Fix | Test or check |
|---|---|---|---|
| P1 (high): the page promises that the staff line "is deleted after checkout" | **Not reproduced.** The sentence is in neither the released snapshot nor `src/` in any of the four languages. The page promises no deletion | None on the page. The gap behind it is open: see section 5 (no retention rule, no purge). A deletion step is in the runbook | `ui_checks.mjs` on both servers |
| P2 (high): "Nothing new is stored about you" | Reproduced on the old page (en and de) | The page says "No photo, no recording. Hemy keeps one line per try." in four languages (Sat 5 Dec, fixer: with `HEMY_OPEN_ANSWERS=shadow` it adds that the words of the one open test question are kept for staff, `docs/night/FIX.md` item 6). The unused `explain` texts in `i18n.py` and `prompts.py` say the same | Browser check: the sentence is gone |
| P11: the response time is stored unchecked and not named | Reproduced: 10^12 ms stored as sent | Clamped to 0..600000; the staff sentence now names it: "the room, the time, the outcome, which topics were right or wrong and how long each answer took" | `test_response_time_is_clamped_and_never_changes_the_weight` (reads the weight before the answer, so it can fail) |
| P15.1: the list of what Hemy may ask about is too short | Read against `questions.yaml` | The list names arrival time, price range, how booked and paid, who is registered, room wishes, room service | Screenshot at night, phone size |
| P3 (high): the signs say "a code, not your name" | Reproduced: the surname typed on the walk-in form was in `pms.json` | The walk-in surname and `travel_purpose` are no longer stored. The desk field is labelled "Nickname (not the real name)" | `test_walkin_keeps_no_surname_and_no_form_field` |
| P14: an abandoned session keeps the true option; an unknown-room session keeps another guest's stay id | Reproduced: one night later the session was still `active` with the true option, and the other session kept the stay id | Every open session older than the idle limit is closed whatever its night; the stay id is cleared at the end, at cancel and in the sweep | `test_closed_and_abandoned_sessions_keep_no_true_option` |
| U8: five blank icon tiles on `/privacy` at night | Reproduced: icon and tile both `rgb(243, 231, 222)` | Icon colour at night is the night red | Browser check: `rgb(74, 15, 12)` on `rgb(243, 231, 222)`; screenshot |

I first widened the "Who decides" sentence to "nor any fact of your stay" and took it back: after the decision Apertus gets the room and the key's end time to write the closing sentence. The sentence on the page is the original one, "is never told which answer is right".

### Group 5: robustness

| Finding | Before | Fix | After | Test |
|---|---|---|---|---|
| S4, P4 (high): the questions show a stranger the guest's schedule | Measured with the gate switched off: 45 of 254 questions shown to a stranger were schedule questions, in 40 of 60 sessions | The six schedule questions (wake-up time, taxi time and destination, late check-out time, table time, spa time) are asked only once the session's score has reached 6 bits (`HEMY_SCHEDULE_AT_BITS`). One answer counts at most 4.32 bits, so no single right tap opens them, and a schedule question never shows that one tap was right. With none left, the session ends by its score | Simulation, 16 hotels (seed 1), sessions on stays with a wake-up call, taxi, late check-out, table or spa booking: a schedule question was shown to the random tapper in 3 of 1,566 sessions, to the most-common-answer stranger in 5 of 4,350 and to the checker's rank learner in 1 of 3,654, never directly after a right first tap. Under the first fix (after one right answer) the same strangers met one in 522 (33.3%), 668 (15.4%) and 1,572 (43.0%) sessions, directly after a right first tap in 227, 355 and 804. The first fix's "0 of 249" does not hold for a stranger who taps at random. Cost to genuine guests against the first fix: 2.2 points of keys (simulation, 6,422 sessions each) | `test_schedule_questions_open_at_the_score_bar`, `test_schedule_questions_never_before_the_bar` (src/tests/test_scoring.py) |
| U2 (high): the night-manager screen promises help, and nobody is told | Read in code: no event, no route | New staff-only event `handover` on every HUMAN decision, and `POST /api/lostkey/handover` for the kiosk. `/staff` and `/desk` show "A guest is waiting at Hemy since HH:MM" until someone taps "On my way" | Browser check: banner on both pages; a page opened later still shows it; a client without the token gets 0 such events | `test_handover_alert_reaches_staff_only` |
| R2 (high): 25 free rooms for the whole evening | Reproduced: 25 desk check-ins, then `hotel_full` | 9 floors, 90 rooms. The seed still fills the first 40 rooms | 55 desk check-ins | `test_more_rooms_and_a_walkin_limit` |
| R3: the desk loses unsent entries on a reload while the server is down | Reproduced with my scratch server stopped: 3 entries, 0 arrived | An entry that failed once stays on the device until the server confirms it. A 401 keeps it too | 3 of 3 arrived after the restart | `desk_queue_real.mjs`, `login_lost.mjs` (scratch scripts, not in the suite) |
| R8: a broken file shows only at the first request; a missing data folder runs an empty hotel | Reproduced: with a cut `pms.json` the server started, `/` answered 200 and every API route 500 | The server builds everything at start and exits on a broken file. `release.sh` loads the data and opens the state database read-only before it stops the old server. Errors are JSON `server_error`. `parse_ts` survives a wrong type | Startup fails with the parse error | `test_startup_fails_on_a_broken_hotel_file` |
| S15, R11: wrong types give a 500 | Reproduced: four 500s | `lang` falls back to English for a non-string; a bad clock value gives 400 | 200, 200, 400 | `test_wrong_types_give_a_4xx_not_a_500` |
| R10: check-in confirm twice gives 409 | Reproduced: 200, then 409 `already_checked_in` | The second call returns the same room and key | 200 and 200, same room | `tests/test_api.py::test_kiosk_checkin_flow` |
| S11, R7: one slow hotel question switches Apertus off for every guest for 30 s; the staff page asks for a report after every session | Read in code, not run (it would have flooded the shared model) | A hotel-information call no longer trips the breaker, and only one runs at a time (the second is answered by code). The Apertus report is written at most every 5 minutes | | none: see section 5 |
| R6: `release.sh --test` fails when the shared model is busy | Read | `--test` points the model at a closed port, so the three live tests skip themselves | 93 passed, 3 skipped | |
| U11: wrong German in one question | Read (`questions.yaml:270`) | "Worum haben Sie uns während Ihres Aufenthalts gebeten?" | | |

Effect of the first fix (after one right answer) on genuine guests (replay, simulated guests, 50 per level): at 100 %, 85 %, 70 % and 50 % right answers the question order changed in 0, 8, 14 and 20 of 50 sessions and the outcome in 0 of 200. The night pass's rule (from 6 bits) costs genuine guests 2.2 points of keys against the first fix when it is measured alone (simulation, 6,422 sessions on each side; docs/night/SCORING.md, Q3). This is a simulation, not people.

Added beyond the reviews: a staff page that loses its login (an expired cookie, a changed token) shows "Staff login needed" with a Log in button, and the desk keeps the entries made meanwhile (checked in the browser: 1 entry kept, sent after the login). This does not help at the first release with the token: pages opened before it still run the old script, which drops a refused entry. They must be reloaded right after the release (runbook, section 3a).

## 4. For the kiosk (`src/web/kiosk/**`, not edited by me)

The server accepts the old and the new form of every call. Until the kiosk sends the new fields, the kiosk works as before with one difference: **what a guest books or asks at the kiosk is no longer lost-key evidence**. Tonight that evidence comes from the desk only.

1. **Send the check-in id.** Add `cid: st.ci.cid` to `POST /api/assistant/ask` (with `context: "checkin"`) and to `POST /api/assistant/request` when the guest has just checked in on this screen. Then the topic and the request count as evidence for that room, for 30 minutes after the check-in. Without `cid` the request is still accepted and stored for the reception.
2. **The confirmation text changed** for a request without proof: the server appends "The reception will confirm it with you." in the guest's language. Show `confirmation` as it comes.
3. **Empty rooms no longer fail.** `POST /api/assistant/request` answers 200 for every room number, so the failed-booking screen (and its "null" line, S14) is no longer reached from this route.
4. **Tell the staff when you send a guest to the night manager.** In `humanNow()` and `lkError()` call `POST /api/lostkey/handover` with `{"sid": <sid or null>, "lang": <lang>, "reason": "guest_asked" | "error"}`. It answers `{"ok": true}`. A HUMAN decision by the engine raises the alert by itself; this call covers the paths where the kiosk decides alone. The server sends at most one such alert per 20 s.
5. **Booking search needs the whole name.** `POST /api/checkin/find` matches a whole first or last name (accents and case ignored) or the booking reference. Search when the guest taps the button, not while typing, and say "type your whole surname".
6. **Walk-in limit.** `POST /api/checkin/walkin` can answer 409 `walkin_limit`: send the guest to the reception.
7. **Confirm can be repeated.** `POST /api/checkin/{cid}/confirm` returns the same room and key when sent twice, so a retry after a lost answer is safe.
8. **Server errors are JSON** `{"error": "server_error"}` with status 500. Show the desk-help screen for a status of 500 or more, and when there is no status.
9. **Strings to change** (yours): `noticeP` still says "nothing new is stored" (suggested: "I ask a few questions about your stay. I take no photo and keep one line per try."); the walk-in name field should read "First name or nickname"; "I pass this form to the hotel" should add "In this demo the form is not kept": the server stores no field of it.
10. **Your test rig.** `src/web/kiosk/test/e2e.mjs` starts a plain uvicorn on port 8004 and calls `/api/staff/reset` without a token. Start that server with `HEMY_STAFF_TOKEN=off`, or send the header `X-Hemy-Staff` with the content of `$HEMY_STATE/staff.token`.

## 5. What stays open

**Security**
- **Questions still tell that a service was used** (S4, P4). The six schedule questions wait for a score of 6 bits, which a stranger reaches in fewer than 0.3% of sessions (simulation). Any other question a stranger sees still says that the fact exists, for example that the guest used the bar, and a stranger still sees the questions about the booking.
- **Check-in by surname** (S9). Whoever knows a guest's whole surname or booking reference can check in as that guest at the kiosk: the document scan is a mock. A real hotel needs the real scanner.
- **Lockout by design** (S6). Changed by the night pass (docs/night/SERVER.md S3; `HEMY_HOTEL_LOCK`, default `alert`): from the third counted failure self-service pauses for 3, 10, then 30 minutes with a staff alert, instead of stopping until staff reset it; only failures with no evidence for the guest count; a start without any answer uses no try. `HEMY_HOTEL_LOCK=stop` gives the evening's rule (three failed tries, typos included, stop self-service until staff reset it).
- **A staff browser is trusted fully.** Anyone at an unlocked desk laptop, or who reads the token off the terminal, is staff. There is one token for all staff, no user names and no log of who did what.
- **No HTTPS.** The server listens on 127.0.0.1 and devices reach it through USB or SSH. On any other address the token would cross the network in clear text.
- **The public event view** tells anyone who can reach the server which room got a key and when. A room number is enough to open that room's door page.
- **The breaker** still trips after one timed-out call of the other jobs (R7). The share of code fallbacks is not shown on `/staff`.

**Privacy**
- **No retention rule and no purge** (P10, behind P1). Nothing is deleted, and no route checks a guest out. The runbook has a manual step for after the submission.
- **"Was this you?" goes to the booker's address** (P12), also when a company or an agent booked. "Tap here to block it" leads nowhere.
- **Names already stored** tonight (desk first names before the label changed, earlier walk-in surnames) stay in `state/hotel` until that manual deletion.
- **While a question is open** the session row holds its true option. It must: the server checks the answer against it.
- **Contract section 7** still says "no diet content" while dishes and drinks are answers (P15.6). Section 7 is not mine.

**Guest experience and robustness, on the robot screen** (the kiosk improver's): the wait after Continue (U1, R4), one retry and no resume of a session (R1), the screen-change blink and the question flash (U4, U5), the empty wait after each answer (U6), the server address in the notice (U7), where the card comes from (U9), Back leaves the kiosk (R9), the late tap (R12), the long name (R13), the test switches (S13), and U10, U12 to U15.

**Not changed, on purpose**
- **A stay past its checkout still gets a key** (R5). Blocking it would end every Saturday demo of tonight's 1-night guests at the night manager. The runbook has the line: check guests in with 2 nights, or set the hotel clock to Friday night.
- **The staff timeline labels** still overlap when tries are close in time (U16).

**Not tested**
- Nothing here ran with live Apertus. The three live porter tests skip themselves when the model port is closed, which is how I ran the suite.
- Nothing ran on the robot, on Android, or on Chrome 106. The browser checks used Playwright's Chromium on the laptop.
- The pitch deck, the kiosk's own end-to-end test and the evaluation tools were not run against the token (other roles' files). See section 6.

## 6. For the other roles

- **Pitch deck** (`/static/stage/`): open `/staff?key=<token>` once in the presenting browser. Without the cookie the deck's event calls answer 200 with key events only, and `/api/staff/report` answers 401 (the slides fall back to their recorded data).
- **Scripts that start their own uvicorn and read events or call staff routes** need `HEMY_STAFF_TOKEN=off` in that server's environment, or the header: `src/tools/eval/language_latency.py`, the HTTP arm of `src/tools/eval/redteam.py`, `src/web/stage/assets/demo-how/record_demo.mjs`, `src/web/stage/assets/open-close/record_session.py`, `src/web/kiosk/test/e2e.mjs`. I did not edit or run them.
- **Tools that build the app in code** with `Settings(...)` are not affected.
- **Voice**: every POST under `/api/` must now be JSON and same-origin. Routes under `/api/voice/` are exempt from the JSON rule, so an audio upload (`audio/L16`) is accepted there; the same-origin rule still applies. A voice route under any other path would get 415.
- **Kiosk and voice, beacons**: `navigator.sendBeacon` with a plain string sends `text/plain` and is refused (415). Use `fetch` with `keepalive: true` and a JSON body, or a `Blob` of type `application/json`.
- **Report**: the redteam numbers in `pitch/data/results/redteam.json` describe the snapshot before these fixes. They were not re-measured.
- **Prompts and fine-tune**: `src/hemy/prompts.py` changed in one place, the four `explain` fallback texts (they no longer say "nothing new is stored"). The question-choice prompt is shorter because the engine no longer passes party size and nights; the fine-tune data still contains those lines. Neither change is logged in `docs/PROMPTS-CHANGELOG.md`, which is not my file.
- **Questions**: `src/questions.yaml` changed in one place, the German text of `request_kind`. Recordings that quote the old wording (`src/web/stage/assets/…`) were not touched.

## 7. Test runs (all on scratch data, replay mode, checked at 20:48)

| What | Result |
|---|---|
| `pytest tests` with the model port closed (`src/`) | 95 passed, 3 skipped (the three live porter tests) |
| of these, `tests/test_hardening.py` | 27 passed |
| `tests/e2e/smoke.mjs`, trial release on fresh data | 5 passed, 0 failed |
| `tests/e2e/integration.mjs` (a) to (i), trial release on fresh data, run twice on two fresh copies | 58 passed, 0 failed, both times |
| the same on data already used by an earlier run | 57 passed, 1 failed: the genuine guest of (c) got a night key with 9.91 bits (9.97 needed). The same items had been logged for several guests by the earlier runs, and identical answers weigh less. Not a regression of this work: the first and the third run, on fresh data, passed |
| `tests/e2e/shots.mjs` (38 screenshots, written to my scratch folder, not to `design/shots/final/`) | 9 passed, 0 failed; no request left the server |
| blocks (h) and (i) again after the last code change | 18 passed, 0 failed |

After the last change to `api.py` (audio allowed under `/api/voice/`) I reran pytest, the smoke test and blocks (h) and (i), not the whole integration test.

My four scratch servers (ports 8061 to 8064) are stopped and their trial snapshots removed. The real server on 8000 still runs the snapshot of 20:04 without these fixes.
