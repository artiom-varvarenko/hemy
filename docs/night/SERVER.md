# Night pass: server (S1 to S8)

Written by the "server" agent (Claude Code), Fri 4 Dec 2026, finished about 23:45. Tree: the main tree `src/`. Nothing was committed, released or pushed. The real server on :8000 and the preview on :8080 were not touched, and Apertus on :18080 was never restarted. The only live model calls were those of the exact suite command at the end: the three live tests of `test_porter.py` (porter role) reached Apertus, about 10 calls of the allowed ~150.

Every change that alters what a guest gets has a setting. Its other value gives the behaviour of the evening. The defaults are the lead's recommendations; the captain has not ruled on S2 and S3.

## Summary

| Item | Setting (default; old value) | Before | After |
|---|---|---|---|
| S1 tailgater plants with the guest's cid | `HEMY_CHECKIN_PROOF_MIN` (5; 30), `HEMY_CHECKIN_PROOF_USES` (1; 0 = no limit) | Tailgater at once: 24 of 192 keys; 2 requests and 4 topics per check-in become evidence; 6 min later: still 6 of 48 keys | At once: 18 of 192 keys (16 with S5's smaller check-in answer; all until 07:00); at most 1 request and 1 topic per check-in, the rest stored unverified; 6 min later: 0 of 48 keys, nothing verified |
| S2 second key in a night | `HEMY_SECOND_KEY` (human; limited) | Second try after a key: a key until 07:00 | No key, night manager; same screen byte for byte, same number of questions and timing; staff alert names the first key and its time |
| S3 limits that punish everyone | `HEMY_HOTEL_LOCK` (alert; stop), `HEMY_PAUSE_STEPS_MIN` (3,10,30), `HEMY_EMPTY_STARTS` (6/10), `HEMY_EMPTY_WAIT_S` (10; 0) | 3 failed tries stop self-service until the reset; forgetful guests count; 2 starts without an answer use up a room's tries; no alerts | Pause of 3, then 10, then 30 minutes; score above zero does not count; empty starts use no try; alerts for the pause, empty starts and a room's two tries |
| S4 notice for every key | `HEMY_FULL_KEY_NOTICE` (on; off) | A key until checkout: no mail, no event, no report line | Mail, staff event and report line for every key |
| S5 booking search | `HEMY_FIND_EVERY_S` (2; 0) | No limit; answer lists party and breakfast | One search per 2 s hotel-wide (6 at once: 3 answered at 0, 2 and 4 s, 3 refused); name, dates, nights, room type, reference only |
| S6 settings | `state/settings.env`, `HEMY_TEST_SWITCHES` (on; release.sh: off on :8000) | Settings only by hand in the environment | release.sh reads the file and prints the active settings; `/api/staff/settings` and a panel on /staff; health has `test_switches` |
| S7 low findings | `HEMY_ALLOWED_HOSTS` (empty; `*`) | 25 bare walk-ins close the kiosk; 120 of 120 streams accepted; departure day in public key events; any Host; NaN gives 500; deck folder 404 | Only confirmed walk-ins count; 40 of 120 streams; end time only when it is 07:00; foreign Host 400; NaN 400; deck folder 307 |
| S8 regression findings 2, 3, 5 | none | Two tests fail at random (room 210 forced: 2 of 2 fail); path guards bypassed by `./state/hotel` and others; desk rooms on floors 1-4 | Room 210 forced: 2 of 2 pass, 30 plain runs without a failure; all spellings refused; floors 5-9 first |

## S1. Planting after someone else's check-in

**What was wrong.** One check-in id (cid) proved its room for 30 minutes and for any number of topics and requests. Whoever stood at the screen after the guest had the same cid.

**Reproduced** with the re-tester's scenario (`/tmp/claude-1000/s/965696757333/scratchpad/night/server/repro.py`, item s1 and s1big). Every booked arrival checks in at the kiosk. The tailgater then asks four things and taps every offered action. Later he does the lost-key flow for that room, answering with what he planted and what the check-in screens showed.

**Changed.** `api.py`: new `_use_proof` (check and count in one step, no await in between). `_proved_room` reads the window from the settings; 0 minutes proves nothing. Topics and requests count separately and are stored in the check-in record (`proved_topic`, `proved_request`). `checkin.py`: comment only.

**Settings.**
- `HEMY_CHECKIN_PROOF_MIN`, default 5. 30 is the old value. 0 means a kiosk check-in proves nothing.
- `HEMY_CHECKIN_PROOF_USES`, default 1. 0 means no limit (the old behaviour).

**Tests.** In `tests/test_night_server.py`:
- `test_checkin_proves_one_topic_and_one_request`
- `test_checkin_proof_ends_after_five_minutes`
- `test_checkin_proof_old_setting`
- `test_checkin_proof_zero_minutes_proves_nothing`

The existing `test_kiosk_checkin_proves_only_its_own_room` still passes.

**Measured.** Replay on copies of the seed hotel. Each copy checks in its 8 booked arrivals at the kiosk; after each confirm the tailgater asks the four things above, taps every action offered, then runs the lost-key flow for that room and picks the options he planted or saw on the check-in screens. In the "S1 alone" runs he also knows the party size and breakfast, as the evening's check-in answer showed them (`S1_KNOW=record`); in the "S1 and S5" runs he knows only what the new answer shows.

| Tailgater acts at once, 192 sessions (24 copies) | Before | After, S1 alone | After, S1 and S5 |
|---|---|---|---|
| Keys | 24 (all until 07:00) | 18 (all until 07:00) | 16 (all until 07:00) |
| Median score | 4.75 bits | 4.22 bits | 2.63 bits |
| Requests stored verified / unverified | 384 / 0 | 192 / 192 | 192 / 192 |
| Topics stored | 768 | 192 | 192 |
| Lines the questions are built from, per stay (most) | 2 requests, 4 topics | 1 request, 1 topic | 1 request, 1 topic |

| Tailgater acts 6 minutes after the confirm, 48 sessions | Before | After, S1 alone | After, S1 and S5 |
|---|---|---|---|
| Keys | 6 | 0 | 0 |
| Requests stored verified / unverified | 96 / 0 | 0 / 96 | 0 / 96 |
| Topics stored | 192 | 0 | 0 |

Smaller runs at once (48 sessions) gave 6 keys before and 6, 6 and 3 keys after: the drop in keys at once is small and noisy. What changes for sure is the number of planted lines that count, and that nothing counts after 5 minutes.

The extra lines are stored with `"verified": false`. `HotelData._index` skips those lines, so they never reach `logs_for(stay)`, the only source of the lost-key questions. That is what "lines the questions are built from" counts: at most the first request and the first topic. So the tailgater's extra lines are never asked about. Logs: `/tmp/claude-1000/s/965696757333/scratchpad/night/server/s1fair.out` (S1 alone), `s1.out`, `s1big.out`, `before.out` and `after.out`.

**What remains:** a tailgater who acts within 5 minutes, before the guest used the proof, still plants one request and one topic: 18 of 192 sessions gave a key until 07:00 (24 before; 16 with S5). `HEMY_CHECKIN_PROOF_MIN=0` closes this completely, at the price that a genuine guest's request typed at the kiosk is never evidence (lead's choice).

**What people notice.**
- A guest who books two things at the kiosk right after check-in: the second confirmation says "The reception will confirm it with you." So does every request after 5 minutes.
- The desk host sees these requests in the reception lists as before.

## S2. No second key for a room that got one tonight

**What was wrong.** After a key for a room, a second lost-key session for the same room in the same hotel night could still give a key until 07:00. The jury story: a second key for Lena's room at 01:40 while she sleeps.

**Reproduced:** first try FULL, second try with true answers LIMITED, key replaced (repro.py s2, base copy).

**Changed.** In `engine.py`, new `key_tonight(room, night)`, which reads the keys table: a key whose `issued_at` falls in the session's hotel night. In `_finish`, after the existing caps: if the outcome would be FULL or LIMITED and a key exists tonight, the outcome becomes HUMAN.
- The staff cap is `second_key`, and the beamer never shows it.
- The session runs exactly like any other: same questions, and it stops at the same score.
- It ends in the existing HUMAN branch: the fixed text and no porter call. The result is byte for byte the one an unknown room gets.
- The staff event `handover` gets `why: "second_key"` and `key_tonight: {outcome, issued_at, valid_until}`. The banner on /desk and /staff (`ops.js`) adds "a key was already issued for this room at HH:MM".
- The first key stays in the keys table. A first session that issued no key leaves the second try as before (at most LIMITED).
- The staff reset of a room with `"key": true` clears the key, so a new key is possible again.

**Setting.** `HEMY_SECOND_KEY`: `human` (default) or `limited` (the old behaviour).

**Tests.**
- `test_second_key_goes_to_a_person`: same result body as an unknown room, no key text phrased, first key unchanged, staff event fields, cap hidden from the beamer.
- `test_second_key_old_setting_gives_a_night_key`
- `test_second_try_after_no_key_is_unchanged`
- `test_key_from_an_earlier_night_does_not_count`
- `tests/e2e/integration.mjs` step (d).

**Measured.**
- In process (repro.py s2): the second try gives HUMAN after 5 questions, and its result equals the unknown room's result.
- Trial server on :8071 with the real response pads (`timing.py`), duration of the last answer call:

| Ending | n | Median | Range |
|---|---|---|---|
| HUMAN, second key | 8 | 982 ms | 906 to 1020 |
| HUMAN, stranger at an unknown room | 8 | 993 ms | 934 to 1021 |
| First key until checkout | 4 | 969 ms | 918 to 1007 |

The HUMAN result bodies were identical (1 distinct body).

**What remains.** Somebody who knows that all his answers were right (he planted them, or he is the guest) and still gets the night manager learns that something stopped the key: a second key, or a sentence the porter flagged. He does not learn which, and a stranger who is unsure of his answers learns nothing, because the screen, the text and the timing are those of any other HUMAN ending. Running every second-key session to 6 questions would hide even this, but it would differ from a key session that stops early; the task asked for the same number of questions.

A second-key session counts as a failed try of the room (`counters.failed`). It counts toward the hotel's three failed tries only with `HEMY_HOTEL_LOCK=stop`, because its score is above zero.

**What people notice.**
- The guest: the night-manager screen after the usual questions.
- The desk host: the banner says when the first key was issued, and the session row on /staff says "A key was already issued for this room tonight".
- Demos: repeating the lost-key flow on the same room in one hotel night now ends with the night manager, **even after "Reset all rooms"**: neither that button nor a room's Reset button on /staff removes the key. Only the API does, with `"key": true`. The pitch script already does it before each pitch (pitch/SCRIPT.md, "Before each pitch", step 4): `{"room": "<room A>", "templates": true, "key": true}`. Alternatively, set `HEMY_SECOND_KEY=limited`.

## S3. Limits that punish everyone (F8)

**What was wrong**, each reproduced on the base copy (repro.py s3):
- Three failed sessions stopped self-service for the whole night. 35 minutes later a genuine guest still got HUMAN after 0 questions.
- Three forgetful guests (one right answer, then "I don't know"; scores 2.07, 2.17, 2.17 bits) locked the hotel.
- Two starts cancelled without an answer used up both tries of a room. The genuine guest then got HUMAN with `room_session_limit`, with no failure counted and no alert.
- No staff alert when a room used both tries, or for 8 empty starts.

**Changed in `engine.py`.**
- New `hotel_state`. `_count_failure` replaces the two lines in `_finish`, `cancel` and `_sweep_abandoned`.
- `_close_open` and `_after_close` handle cancel and abandon; `alert` sends staff alerts.
- Parking: `_park`, `_parked` and `_owner`, with a one-line hook in `_next`.
- `_donor`, `_empty_start_wait` and `_after_empty`.
- `start` blocks during a pause exactly as the stop did: cap `global_lock`, no try used, HUMAN at the first question fetch.

**Changed elsewhere.**
- `store.py`: the column `nights.pause_until` (migrated on start), the table `parked`, `counter_refund`, `unmark_used`, `sessions_empty_since` and `alerts_for_night`.
- `api.py`: the report counters get `lock_mode`, `paused_until` and `stopped`, plus `alerts`.
- `checkin.py`: the desk's lock flag follows the pause.
- `events.py`: new staff-only event `alert`.
- Pages: `/staff` (lock text "Paused until HH:MM", panel "Alerts tonight"), `/desk` (the pause banner says until when) and `ops.js` (cap texts).

**The rules** are in "For the evaluation tools" below. In short:
- The 3rd counted failure starts a 3-minute pause, the 4th 10 minutes, the 5th and later 30 minutes.
- A failure with a score above zero does not count.
- A start with no answer gives its try back, and its question keeps its options.
- More than 6 empty starts in 10 minutes raise an alert, and every start then waits 10 s.
- A room that used both tries raises an alert.

Why parking and a fixed decoy donor: with free empty starts, one person could restart a room many times. Fresh options for the same question each time would show the true option as the one that is always there. The template would also be used up, steering the guest's later questions. And the variety of first questions would show whether anybody lives in the room. So:
- The options of an unanswered question come back unchanged until the stay gets new facts.
- An unknown room borrows the same stay all night.
- An unknown room uses up its decoy questions like a stay does.

**Settings.**
- `HEMY_HOTEL_LOCK`: `alert` (default), `stop` (the old behaviour, all of it: empty starts use a try, every failure counts, no waits) or `off` (alerts only).
- `HEMY_PAUSE_STEPS_MIN`, default `3,10,30`.
- `HEMY_EMPTY_STARTS`, default `6/10`.
- `HEMY_EMPTY_WAIT_S`, default 10; 0 means alerts only.

**Tests**, all in `test_night_server.py`:
- `test_three_failed_sessions_pause_then_self_service_comes_back`
- `test_pauses_grow_and_the_staff_reset_ends_them`
- `test_failed_session_with_a_score_above_zero_does_not_count`
- `test_a_start_without_any_answer_uses_no_try`
- `test_repeated_empty_starts_show_the_same_options`: 12 restarts each on an occupied room and an empty one. The same options for the same question, at most 4 different first questions for both, and the guest still gets the key.
- `test_parked_options_are_dropped_when_new_facts_arrive`
- `test_empty_starts_for_the_whole_kiosk_alert_and_wait`
- `test_room_limit_alert`
- `test_hotel_lock_stop_is_the_old_behaviour`
- `test_hotel_lock_off_only_alerts`
- `test_pause_survives_a_restart`

The old tests run with the old rules through `old_rules()` in `test_engine.py`. Integration step (d) follows the server's settings.

**Measured** (repro.py s3, before and after):

| Case | Before | After |
|---|---|---|
| Genuine guest right after 3 failures | HUMAN, 0 questions | HUMAN, 0 questions (pause until +3 min, alert `hotel_pause`) |
| Genuine guest 35 min later | HUMAN, 0 questions | FULL after 5 questions |
| Three forgetful guests | failed_tonight 3, locked; next guest HUMAN, 0 questions | failed_tonight 0; next guest FULL |
| Two empty starts, then the guest | HUMAN with `room_session_limit` | FULL, no failure, no hand-over |
| A room used both tries | no alert | alert `room_limit` |
| 8 empty starts | no alert | alert `empty_starts` at 7 |

The integration test showed the same on the trial server.

**What people notice.**
- Guests: after three failed tries in the hotel, self-service pauses for minutes, not for the night.
- A guest who started and walked away keeps both tries.
- During a flood of empty starts, every start shows "One moment." for about 10 s.
- The desk host: "Alerts tonight" on /staff, "Paused until HH:MM" there and on /desk. "Reset all rooms" ends a pause.

## S4. A notice for every key (F14, first half)

**What was wrong.** Only a key until 07:00 wrote the "Was this you?" mail, the staff event and the report line. Reproduced: a FULL key gave an empty outbox and a report without a notice.

**Changed.**
- `engine.py` `_finish`: the outbox entry and the `notice` event for every key. The event now carries the outcome. The breakfast ID flag stays for a key until 07:00 only, and the address logic is unchanged.
- `ReplayPorter.morning_report`: a line per notice and a closing line.
- `api.py`: each summary item gets `notice: true` when its key sent a mail.
- `/staff`: the empty-outbox text follows the setting.

**Setting.** `HEMY_FULL_KEY_NOTICE`: `on` (default) or `off` (the old behaviour).

**Tests.** `test_full_key_sends_the_notice`, `test_full_key_notice_off_is_the_old_behaviour`.

**Measured.**
- Before: outbox `[]`, no notice event, report without a notice.
- After: outbox `[was_this_you, room]`, one `notice` event, and the report says "'Was this you?' notice sent to the booking address" plus "1 key(s) issued by Hemy tonight; each sent a 'Was this you?' notice ...".

**What people notice.** The desk host sees a mail in the mock outbox for every key, and the morning report lists them.

**Not done:** Apertus's own morning report (`porter.py` and `prompts.py`, not mine) gets the new `notice` field but its prompt does not mention it. See Requests.

## S5. Booking search

**What was wrong.** There was no limit: 10 searches took 0.01 s. The answer listed the party size and breakfast, which are lost-key answers the card never shows.

**Changed.**
- `api.py` `checkin_find`: one queue for the whole hotel, one search per `HEMY_FIND_EVERY_S` seconds. A search waits for its turn. A queue longer than 4 s is refused with 429 `busy`. The kiosk treats every answer below 500 as "no booking found" (kiosk.js line 710: only no answer or a 5xx sends the guest to the desk; checked), so nothing new reaches the guest's screen.
- `checkin.py` `match_item`: booking_ref, name, arrival, departure, nights and room_type only. The kiosk uses exactly these (checked in kiosk.js: the cards, `pickBooking`, `stepCard`, the key card).
- Walk-ins are no longer searchable; they start their check-in at once.
- The kiosk sends the same body as before.

The queue acts only when the response pads are on (every server). Apps built in code with `pad_ms={}` (tests, tools) never wait.

**Setting.** `HEMY_FIND_EVERY_S`, default 2. 0 means no limit (the old behaviour).

**Tests.**
- `test_booking_search_queue`: 6 at once give 3 answered and 3 refused.
- `test_api.py::test_kiosk_checkin_flow` and `test_walkin`: the field set.

**Measured.** In process, 10 searches in a row took 20.0 s, all answered (before: 0.01 s). On :8071, 6 searches at once were answered at 0, 2 and 4 s, and 3 were refused at once.

**What people notice.** A guest's search waits 2 s for each search ahead of it, at most 4 s. Beyond that the search is refused and the guest sees "No booking found" and can search again. A guest alone waits only when the previous search was less than 2 s ago.

## S6. Settings for the real server and the test switches

**Changed.**
- `config.py`: `PASS_SETTINGS`, a registry of the pass's settings (`register_setting(name, default, old, meaning, choices)`). `setting()` falls back to the default, with a warning in the log, for a value outside the choices (a typo never switches a guard off). The `Settings` dataclass gets fields, `from_env` and `pass_values()`.
- `api.py`: new staff-only `GET /api/staff/settings`. It returns `{settings: [{name, value, default, old, meaning, changed}], not_read: [...]}`. `not_read` lists the *names* of HEMY_* variables in the server's environment that no module of `src/hemy/` mentions (a typo), never their values.
- `/api/health` gets `test_switches`.
- `/staff` gets the panel "Settings of this server".
- `release.sh`:
  - `--settings FILE`. The real server (port 8000) reads `state/settings.env` when it exists; a trial with `--port` reads a file only with `--settings`.
  - The file holds `KEY=VALUE` lines, optional `export` and quotes, `#` comments. Only HEMY_* keys are allowed, with values from `[A-Za-z0-9_.,:/*@+ -]`, and nothing is evaluated by the shell.
  - The file must not set HEMY_DATA, HEMY_STATE, HEMY_MODE, HEMY_STAFF_TOKEN or HEMY_CLOCK_OFFSET_MIN.
  - The file is read and checked before anything is copied or stopped. The settings come after the inherited environment, so they win.
  - For :8000 the script sets `HEMY_TEST_SWITCHES=off` unless the file sets it.
  - Every start, and `--status`, prints the server's own view of the settings, also into the log. The token travels only in the environment of one Python call.

**Tests.**
- `test_settings_from_the_environment` (defaults, every value, a typo).
- `test_staff_settings_route_and_health` (401 without the token, `not_read`, `test_switches`).
- `release.sh` on :8071: refused a file with HEMY_STATE (line 2), one with `$(touch /tmp/pwned)` (no file was created) and one with PATH, each before doing anything. A good file with comments, `export` and quotes started the server and printed the 11 settings.

**What people notice.**
- The desk host sees the active settings on /staff, and a changed value is marked.
- On the real robot, the test switches are off after the next release. The kiosk role reads `health.test_switches` (kiosk.js line 1815).

## S7. The re-test's low findings

Each was reproduced on the base copy (repro.py s7, srvcheck.py) and re-measured after:

| Finding | Before | After | Change |
|---|---|---|---|
| Walk-in limit counted unconfirmed walk-ins | 25 bare walk-ins, then 409 for the night; still searchable | 26 bare walk-ins all accepted; at most 10 pending (a new one pushes out the oldest); older than 15 min dropped when the next walk-in starts, all dropped by "Reset all rooms"; not searchable | `checkin.py` `walkin`, `_expire_walkins`, `clear_unconfirmed_walkins`, `find`; `api.py` `staff_reset` |
| Cap on public event streams | 120 at once: 120 accepted | 120 at once: 40 accepted, 80 refused (429); after closing, 45 give 40 + 5 refused (the places come back) | `api.py` `stream`: the place is taken in the same step as the check; `_PublicStream` gives it back once, however the stream ends |
| Departure day in public key events and the door | Night key cut at 11:00 on the departure morning: `valid_until 2026-12-05T11:00` public | `valid_until: null, until_checkout: true`; only an end of 07:00 is public | `events.py` `night_key_end`, `public_view`; `api.py` `door`; `audience.js`: "Key until checkout" without the day |
| Any Host header | `rebind.example:8071`, `127.0.0.1:9999`, `evil`: 200, and same-origin writes passed | 400 `bad_host`; 127.0.0.1, localhost and [::1] with the server's port pass; more through `HEMY_ALLOWED_HOSTS` (`*` turns the check off) | `api.py` `_HostCheck` (ASGI, also covers the stream); on for servers started from the environment, off for apps built in code |
| NaN and Infinity in JSON | answer with Infinity: 500; walk-in with Infinity: 500; desk with NaN: 200; walk-in with 1e400: 500 | all 400 `invalid_json` | `api.py` `_body` (strict JSON), `math.isfinite`; `checkin.py` `_int` catches OverflowError |
| `/static/stage/` | 404 | 307 to `/static/stage/index.html`, then 200 | `api.py` route before the static mount |

**Tests.**
- `test_walkins_expire_and_never_block`
- `test_public_key_end_only_at_seven`
- `test_door_hides_a_night_key_cut_at_the_departure_morning`
- `test_host_header_is_checked`
- `test_nan_and_infinity_are_refused`
- `test_stage_folder_address`
- `test_hardening.py`: `test_wrong_types_give_a_4xx_not_a_500` (now expects `invalid_json` for 1e400, Infinity and NaN) and `test_more_rooms_and_a_walkin_limit` (30 bare walk-ins pass; 25 confirmed ones close the kiosk).

The stream cap was measured on :8071 only (srvcheck.py), not in a unit test.

**What people notice.**
- The door page and phones never show the departure day, and the beamer says "Key until checkout".
- A device that reaches the server under another name or port gets 400. See Risks.

## S8. Regression re-test (INPUTS.md section 2)

- **Finding 2, two tests that failed at random.**
  - Reproduced by forcing the desk to give room 210, which still holds a departed guest's request (pytest plugin `/tmp/claude-1000/s/965696757333/scratchpad/night/server/flaky/force210.py`). Base copy: 2 failed. Now: 2 passed. The two tests 30 times in a row without forcing: 0 failed runs.
  - Fix in `tests/test_hardening.py`: both tests count only the rows they wrote, after `n0 = len(...)`.
- **Finding 3, release.sh path guards.**
  - Every path is now compared in its real form (`realpath -m`: `.`, `..`, `//` and symlinks).
  - Checked with `--status`, which changes nothing. Refused: `./state/hotel`, `state//hotel`, `src/../state/hotel`, a symlink to state/hotel, `./state/prod`, `./src/hotel`, `./state/live`, `./state/live-hotel`. Scratch folders pass.
- **Finding 5, desk rooms on floors 1-4.**
  - `checkin.py` `assign_room` takes floors 5-9 first: the booked type on 5-9, then a room that fits the party on 5-9, then the same two on any floor, then any free room on 5-9, then any free room.
  - Test: `test_desk_and_walkin_rooms_on_floors_five_to_nine` (12 desk check-ins and a walk-in).
  - The integration run gave rooms 502 and 905. The runbook's sentence is true again.
- **Findings 1 and 4:** not mine. 1 goes to night call, 4 to the kiosk role, as the lead's note says.
- **Finding 6** (src/ kept changing during the re-test): a release step, not code. Right before the release, run `release.sh --test` and the end-to-end tests on the tree that is released.

## Settings of this pass

| Name | Default | Old value | Meaning |
|---|---|---|---|
| `HEMY_SECOND_KEY` | human | limited | A room that got a key this hotel night gets no second key from Hemy |
| `HEMY_HOTEL_LOCK` | alert | stop | After 3 counted failed sessions: pause (alert), stop until reset (stop), alerts only (off) |
| `HEMY_PAUSE_STEPS_MIN` | 3,10,30 | (stop) | Pause for the 3rd, 4th, 5th and later counted failure |
| `HEMY_EMPTY_STARTS` | 6/10 | (stop) | More than 6 empty starts in 10 minutes: staff alert, then the wait |
| `HEMY_EMPTY_WAIT_S` | 10 | 0 | The wait per start in that case (alert mode; 0 to 12 s) |
| `HEMY_CHECKIN_PROOF_MIN` | 5 | 30 | Minutes in which a kiosk check-in proves its room; 0 = never |
| `HEMY_CHECKIN_PROOF_USES` | 1 | 0 | Topics and requests (each) one check-in proves; 0 = no limit |
| `HEMY_FULL_KEY_NOTICE` | on | off | A key until checkout also sends "Was this you?" |
| `HEMY_FIND_EVERY_S` | 2 | 0 | One booking search per this many seconds, hotel-wide |
| `HEMY_TEST_SWITCHES` | on | on | Reported by /api/health; release.sh sets off on :8000 unless settings.env says on |
| `HEMY_ALLOWED_HOSTS` | (empty) | * | Extra Host values (host:port, comma-separated); `*` = no Host check |

To bring back the whole evening's behaviour, put this in `state/settings.env`:

```
HEMY_SECOND_KEY=limited
HEMY_HOTEL_LOCK=stop
HEMY_CHECKIN_PROOF_MIN=30
HEMY_CHECKIN_PROOF_USES=0
HEMY_FULL_KEY_NOTICE=off
HEMY_FIND_EVERY_S=0
HEMY_ALLOWED_HOSTS=*
```

The search fields (S5), the walk-in rules and the 07:00-only end time (S7), strict JSON, the stream cap and floors 5-9 have no setting: they change nothing a genuine guest gets.

## For the evaluation tools

These rules are exact as of this tree. Engines built in code (`LostKeyEngine(...)` in simulate.py, alone_vs_code.py and check_language_latency.py) and apps built with `create_app(Settings(...))` (redteam.py) get the **new defaults**, because they are the defaults of `LostKeyEngine` and `Settings`. For the evening's rules, call `engine.configure(Settings(second_key="limited", hotel_lock="stop", full_key_notice=False))`, or set the three attributes `second_key`, `hotel_lock` and `full_key_notice` on the engine. The waits (empty starts, booking search) never act with `pad_ms={}`.

1. **Hotel night:** D 12:00 to D+1 12:00 (unchanged).
2. **Tries:** 2 counted tries per typed room and hotel night (unchanged).
   - A start counts a try unless it is blocked. `seq` is the counted tries before it, plus 1.
   - `seq >= 2` caps FULL at LIMITED (cap `second_session_max_limited`, unchanged).
   - A third counted start is blocked (`room_session_limit`, HUMAN, 0 questions, unchanged).
3. **Empty start** (modes alert and off): a session closed by cancel, or by the sweep after 180 s idle, with an empty trace and not blocked.
   - Its caps are `["cancelled", "empty"]` or `["abandoned", "empty"]`. The room's counter goes back by 1, and it is not a failure.
   - Its shown question is parked: the template is given back to the stay, and its options, true ids, weights, k and p_stranger are stored under (owner, template). Owner is the stay_id, or `room:<typed room>@<hotel night>` for an unknown room.
   - The next time `_next` picks that template for that owner, the parked options are used instead of new ones, as long as the stay's event count is unchanged. Otherwise the parked entry is dropped and the options are built fresh.
   - In mode stop: as before (the try is used, nothing is parked).
4. **Unknown rooms** (alert and off):
   - The donor stay is the same for a typed room all night. It is picked by `sha256(key|room|night)` over the in-house stays sorted by stay_id. The key comes from `engine.rng` at first use: reproducible with a seeded rng, but it takes one draw from that rng.
   - The decoy templates a room was shown are marked used under its owner, so later sessions for that room in the night do not repeat them.
   - In stop: a random donor per session, as before.
5. **Second key** (`second_key=human`):
   - Applies when the outcome after the caps of rule 2 and `porter_lowered` would be FULL or LIMITED, the room is known, and the keys table holds a key for the room whose `issued_at` falls in the session's hotel night.
   - The outcome is then HUMAN with the staff cap `second_key`, and the session has asked its questions as usual. The first key stays in the table.
   - A staff reset of the room with `"key": true` removes the key. "Reset all rooms" does not.
   - The session counts as a failed try of the room. Toward the hotel count (rule 6) it counts only in stop, because its score is above zero.
6. **Failures.** A decision HUMAN that was not blocked counts a room failure (`counters.failed`) in every mode. A cancel or abandon with answers and score ≤ 0 also counts, as before. Toward the hotel count (`nights.failed`, the report's `failed_tonight`):
   - stop: every such failure.
   - alert and off: only those with score ≤ 0, or lowered by the porter.
7. **Hotel block.**
   - stop: at the 3rd hotel failure, `locked` until the staff reset (as before).
   - alert: at the k-th hotel failure, k ≥ 3, `pause_until = max(pause_until, now + steps[min(k-3, len(steps)-1)])` with steps 3, 10, 30 minutes.
   - While blocked (stop) or `now < pause_until` (alert), every start is blocked with the cap `global_lock` (the same cap as the stop): HUMAN at the first question fetch, 0 questions, no try used, no failure counted.
   - off: never blocks.
   - The staff reset without a room clears the failed count, the stop, the pause, the night's counters and the unconfirmed walk-ins.
   - With a fixed clock (simulate.py) a pause lasts until `wipe()`, like the stop did, but only failures with score ≤ 0 count.
   - In alert mode an old `locked=1` row is ignored.
8. **Empty-start rate** (whole kiosk; alert and off):
   - The count is the sessions with the cap `empty` that ended in the last 10 minutes. Above 6, one staff alert `empty_starts` per 10 minutes.
   - In alert mode with pads on, every start waits 10 s, in turn. A start that would wait more than 12.5 s gets 429 `busy`.
9. **Alerts** (staff-only event `alert`, audit kind `alert`, `report.alerts`):
   - `hotel_pause` {failed, minutes, until}
   - `hotel_stop` {failed}
   - `failed_sessions` {failed, until: null}
   - `empty_starts` {count, window_min, wait_s}
   - `room_limit` {room, tries, last_outcome}: when a counted, non-empty session with `seq >= 2` ends (in stop also an empty one).
10. **Notices:** every key writes a `was_this_you` outbox entry and a `notice` event {room, kind, to, outcome}. The `confirm_id_at_breakfast` flag is for LIMITED only.
11. **State tables:** a new table `parked` and a new column `nights.pause_until`. `simulate.py`'s `STATE_TABLES` does not wipe `parked` yet (see Requests); it matters only for runs that close sessions without an answer.
12. **Kiosk check-in proof:** 5 minutes, one topic and one request per cid. The search answers: booking_ref, name, arrival, departure, nights, room_type.

**What the simulation shows** (quick smoke run above, new tree against base tree, same seed; the full run is the evaluation role's):
- Unchanged: every headline rate for genuine guests (any key 656 of 988, full 396 of 988), the tired, co-guest and companion personas, and the strangers' keys.
- Watcher after the guest, second try: a key in 68 of 384 before, 26 of 384 after (17.7% to 6.8%, `headline.demo_watcher_after_guest_limited`). The 26 are second tries after a first session that issued no key (S2).
- Nights with 5 lockouts: genuine guests blocked by the hotel-wide stop 23 of 720 before, 0 after; guests with a key 449 to 461 of 720 (S3: the pause ends, a forgetful guest does not count).
- Stranger sprees: sessions before the block, smart strangers mean 3.01 to 3.14 (max 4 to 6), naive 3.00 to 3.08 (max 4 to 5), because a failed session with a score above zero no longer counts. Keys in those nights: 2 of 240 (smart, key until 07:00) in both; 1 of 240 (naive) in both, once a key until checkout before and a key until 07:00 after.
- **Warning:** `simulate.py --no-write` still writes `src/data/eval/simulation/` (summary.json, sessions.csv.gz, ten_thousand_nights.csv, personas.json): only the results JSON and the markdown are skipped. Run it in a copy of the tree, as I did (main tree's files unchanged, 18:56).

## For the night-call agent: what I touched

**engine.py**
- Module docstring. New import `hashlib`. New constants `EMPTY_QUEUE_MAX_S` and `PARK_KEYS`.
- `ReplayPorter.morning_report`: the notice lines.
- `LostKeyEngine.__init__`: the policy attributes `second_key`, `hotel_lock`, `pause_steps_min`, `empty_starts_max`, `empty_window_min`, `empty_wait_s`, `full_key_notice`, `_decoy_key`, `_empty_slot` and `_empty_alert_at`.
- New methods: `configure`, `free_empty_starts`, `hotel_state`, `key_tonight`, `alert`, `_count_failure`, `_owner`, `_fingerprint`, `_park`, `_parked`, `_donor`, `_empty_start_wait`, `_after_empty`, `_close_open` and `_after_close`.
- `start`: the wait, the block through `hotel_state`, and the donor through `_donor`.
- `_candidates`: one `elif` (decoy templates used per owner).
- `_next`: the build line takes `self._parked(...) or self.bank.build_options(...)`, plus one `elif` after `mark_used`.
- `_sweep_abandoned` and `cancel`: through `_close_open` and `_after_close`.
- `_finish`:
  - a second-key block after the `second_session_max_limited` cap;
  - `_count_failure` instead of the two counting lines;
  - `second_key` hidden from public caps;
  - the notice block for every key;
  - the `handover` event gets `why` (`decision`, `second_key`, `room_limit`, `hotel_wait` or `unknown_room`; these are NIGHT-CALL.md's reasons) and `key_tonight`;
  - the `room_limit` alert at the end.
- `handover()` is untouched.

**store.py**
- The `parked` table and the migration of `nights.pause_until`.
- New methods: `unmark_used`, `park_put`, `park_get`, `park_drop`, `park_clear` (`clear_used` now calls it), `counter_refund`, `night_pause`, `sessions_empty_since`, `alerts_for_night` and `HotelData.remove_stays`.
- Changed methods: `night()` also returns `pause_until`, and `night_reset` clears it.

**api.py**
- Imports `json`, `math` and `os`. `CHECKIN_PROOF_MIN` is removed; `FIND_QUEUE_MAX_S` is new.
- New helpers `_no_constant` and `_finite`, and the strict `_body`.
- `_proved_room` reads the settings; `_use_proof` is new.
- New classes `_HostCheck` (added as middleware in `create_app`) and `_PublicStream`, and the helper `_names_read_by_this_build`.
- `Hemy.__init__`: `engine.configure(settings)`, `ops.hotel_state` and `_find_next`.
- Routes:
  - the `stage_index` redirect;
  - `health` (`test_switches`);
  - `stream`;
  - `checkin_find`;
  - `assistant_ask` and `assistant_request` (`_use_proof`);
  - `lostkey_answer` (`isfinite`);
  - `staff_report` (counters `lock_mode`, `paused_until` and `stopped`; `alerts`; `notice` per summary item);
  - the new `staff_settings`;
  - `staff_reset` (walk-ins);
  - `door`.

**Also changed:** `config.py` (the registry and the Settings fields), `checkin.py`, `events.py` (`alert`, `night_key_end`), `ops.js`, `staff/index.html`, `staff.js`, `desk.js`, `audience.js`, `release.sh`.

**Hooks for night call**
- Create the call where `_finish` publishes `handover`. Its `why` is the call's reason.
- `engine.key_tonight(room, night)` gives the call view's `key_tonight`.
- A staff release must write the key with `db.key_issue`, so the second-key rule sees it.
- Register `HEMY_NIGHT_CALL` and `HEMY_NIGHT_CALL_WAIT_S` with `config.register_setting(...)`, so that `/api/staff/settings` and release.sh show them. Values not in `Settings` are read through `config.setting(name)`.
- When you rebuild the banner, keep the `key_tonight` and `why` texts I added to `handoverBanner`.
- The two new /staff panels sit in the right-hand column; the bar is all yours.

**Merge with scoring.patch** (checked against `docs/night/scoring.patch` as of 23:00):
- `_candidates`: their hunk replaces the `cands = ...` lines right after `asked |= self.db.used_templates(...)`. My `elif` (two lines) sits between those, so keep it above their `return self.bank.eligible_candidates(...)`.
- `_next`: their change of `"max"` in the `question` event has my `elif ... mark_used(...)` lines in its context. Keep both.
- No other overlap. They do not touch `start`, the key and notice block of `_finish`, or `handover`.

## Not done, and why

- The banner covering the page header (regression finding 1): night call's, as the lead's note says. I only added two texts to the banner.
- The kiosk screenshot sweep (regression finding 4): the kiosk role's.
- Apertus's morning report (`porter.py`, `prompts.py`) mentions no notice for a key until checkout: not my files. The code report does. See Requests.
- PORTER.md R1 to R3 are addressed to the owner of engine.py, api.py and i18n.py, but the lead's notes (INPUTS.md section 9, 23:01) give them to the merge agent and the fixer, so I left them. See the merge note for R2 under Requests.
- `docs/RUNBOOK.md` and `docs/HARDENING.md` are not updated (not my files): the pause, settings.env, the Host check and floors 5-9. See Requests.
- The tailgater still gets a key until 07:00 in about 9% of tries when acting within 5 minutes (18 of 192; 16 with S5). The spec asked for one topic and one request; `HEMY_CHECKIN_PROOF_MIN=0` would close it fully. Lead's choice.
- No measurement with the live model: replay only, as asked. Timing was measured with the real pads in replay.
- `run.sh` does not read `state/settings.env`; only release.sh does, as asked.
- The stream cap has no unit test, only the measurement on :8071 (an endless SSE stream does not fit the TestClient).

## Requests

- **Night call:** see "Hooks for night call" above.
- **Scoring:**
  - Add `"parked"` to `STATE_TABLES` in `tools/eval/simulate.py`.
  - Note that the engine's defaults changed (see "For the evaluation tools"; the unknown-room donor takes one draw from `eng.rng`).
  - Register your HEMY_* settings with `config.register_setting`, so `/api/staff/settings` lists them.
  - Merge notes are above.
- **Evaluation role:** `simulate.py --no-write` writes the raw rows in `src/data/eval/simulation/` anyway (see "For the evaluation tools"). Please make `--no-write` skip them, or say so in its help text. Measure again with the new defaults; the quick run's changes are listed above.
- **Porter, and the merge agent or fixer for PORTER.md R2:** each item of the morning-report summary now has `notice: true` when its key sent a "Was this you?" mail. Please let Apertus's report mention those, as the code report does ("notice sent to the booking address"). R2 replaces the body of `ReplayPorter.morning_report` with `Porter.code_report(summary)`: that drops my notice lines (S4) unless `Porter.code_report` writes them too. Keep a line per item with `notice` and the closing line, or the report loses S4's line.
- **Kiosk:**
  - `/api/lostkey/start` can now answer 429 `busy`, only when a flood of starts without any answer queues up (more than 12.5 s). `lkBegin` then shows the night-manager screen through `lkError`. Please check that this is the screen you want for it.
  - `/api/checkin/find` 429 is shown as "No booking found" (checked).
  - The search and start answers no longer carry adults, children or breakfast (checked that the kiosk does not use them).
- **Lead:**
  - Release this together with night call, after the merge.
  - Before the release, decide `state/settings.env`: nothing is needed for the defaults.
  - The real server's `state/prod` may hold a stop tonight (`locked=1`). In mode alert it is ignored after the release, and its failed count carries over (the next counted failure gives a 10-minute pause).
  - Update `docs/RUNBOOK.md`, "Limits" (lines 155 to 158 today):
    - "the second can reach LIMITED at most": still true, but a room that already got a key tonight gets the night manager instead (`HEMY_SECOND_KEY`);
    - "self-service pauses for the whole hotel": for 3, then 10, then 30 minutes, "Paused until HH:MM" on /staff and /desk; a failed try with a score above zero (the guest knew something) and a start with no answer at all do not count;
    - "reset after every rehearsal": "Reset all rooms" no longer allows a second key for a room that got one tonight; add `"key": true` for that room through the API (Risks, item 3).
  - Also in the RUNBOOK: `state/settings.env` (S6), `HEMY_ALLOWED_HOSTS` for a tunnel on another port (Risks, item 1), and the alerts on /staff.
  - Ask the captain about `HEMY_HOTEL_LOCK` and `HEMY_SECOND_KEY`.

## Tests and runs

- New: `src/tests/test_night_server.py`, 31 tests, all passing (3 runs in a row at the end: 31 passed each time, about 6 s each).
- Changed tests:
  - `test_engine.py`: the `old_rules()` helper, used by 3 tests that pin the evening's limits.
  - `test_api.py`: 2 tests, for the fields.
  - `test_hardening.py`: the flaky fix and two expectations.
  - `tests/e2e/integration.mjs`: step (d) reads `/api/staff/settings` and checks the rules of the active settings (new and old).
- **Whole suite, with exactly the task's command** (`cd src && ../.venv/bin/python -m pytest tests -q -p no:cacheprovider`, 23:40): **231 passed, 6 skipped, 0 failed** in 41 s. The 6 skipped are voice tests that need `HEMY_VOICE_REAL=1` (Whisper large-v3-turbo); `test_voice.py` (voice role) otherwise passes. No failure belongs to anybody. Offline, as `release.sh --test` runs it (`LLM_BASE_URL=http://127.0.0.1:9/v1`, 23:02): 228 passed, 9 skipped (the 3 live porter tests skip).
- **Integration**, `src/tests/e2e/integration.mjs` in replay, each on a fresh trial server started by `release.sh --port 8071 --mode replay` with fresh scratch data, after the last change of the test:
  - default settings (no settings file): **60 passed, 0 failed, no page errors**;
  - the evening's settings (`--settings` with the block of "Settings of this pass"): **58 passed, 0 failed, no page errors** (step (d) checks the old limits);
  - `HEMY_HOTEL_LOCK=off` only: **57 passed, 0 failed, no page errors** (alert instead of the pause).
  - An earlier run with a settings file (comments, `export`, quotes) also passed, 60 of 60.
- Server checks on :8071 (`srvcheck.py`): streams, Host, deck address, booking search burst.
- Screenshots of /staff with the new panels: `/tmp/claude-1000/s/965696757333/scratchpad/night/server/shots/staff-1440.png` and `staff-390.png`, no page errors on /staff and /desk.
- **Simulation smoke run** (`tools/eval/simulate.py --quick --no-write --jobs 4`, seed 1, about 6% of the sessions), on copies of the new tree and of the base tree in my scratch folder: both finish (exit 0, 162 s and 170 s, 36,961 and 36,911 sessions). What moved is listed under "For the evaluation tools".
- The trial servers (pids 2032484, 2064574, 2068668, 2072531) were stopped one after the other with `release.sh --port 8071 --stop`; at 23:40 nothing listens on 8071. The trials left `state/release-8071/`, `state/release-8071.prev/` and `state/server-8071.log`, the trials' own files.

## Risks for Saturday

1. **Host check.** A device or tunnel that reaches the server under another name, or on another local port, gets 400 `bad_host`. Example: `ssh -L 9000:127.0.0.1:8000`. `adb reverse tcp:8000 tcp:8000` and the runbook's tunnel on 8000 are fine. Otherwise add `HEMY_ALLOWED_HOSTS=localhost:9000` (for example) to `state/settings.env`.
2. **The user test.** Participants who start the lost-key flow and walk away without answering are empty starts. More than 6 in 10 minutes make every start wait 10 s, and staff get an alert. For the test, consider `HEMY_EMPTY_WAIT_S=0` (alerts only).
3. **Demos on one room.** A second lost-key run on a room that got a key in the same hotel night ends with the night manager, even after "Reset all rooms" (with the demo clock fixed at night, a whole day of demos is one hotel night). Before repeating a demo on the same room, remove its key through the API, as the pitch script's step 4 does: `{"room": "<room>", "templates": true, "key": true}`. Or set `HEMY_SECOND_KEY=limited` in `state/settings.env`. Guests checked in at the desk one by one get different rooms and are not affected.
4. **A stop on release.** A stop already set on the real server tonight is ignored after the release (mode alert), and its failed count carries over.
5. **Walk-ins.** A walk-in who needs more than 15 minutes from the walk-in step to the confirm loses the booking when another walk-in starts meanwhile, or when staff tap "Reset all rooms" (the only two moments that clear unconfirmed walk-ins). The kiosk then sends the guest to the desk (`deskHelp`, as for any failed confirm).
6. **The pause.** It still blocks genuine guests for 3 to 30 minutes after three failed tries. Staff see "Paused until HH:MM" and an alert, and "Reset all rooms" ends it.

## Scratch files

All in `/tmp/claude-1000/s/965696757333/scratchpad/night/server/`:
- `repro.py`: S1 to S7 in process, for any tree (`S1_KNOW=record` gives the tailgater the party size and breakfast from the stay record). Outputs `before.out`, `after.out`, `s1.out`, `s1big.out` and `s1fair.out`.
- `srvcheck.py`: against a running scratch server. Outputs `srv-before.out` and `srv-after.out`.
- `timing.py` and `timing.out`.
- `flaky/force210.py`.
- `shot_staff.mjs` and `shots/`.
- `trial/`, `trial2/`, `trial3/`, `trial4/`: the trials' data, state, settings files, `integration.out` and `e2e/`.
- `simcopy/`: the copies of the new and the base tree for the simulation smoke run, `new.out`, `base.out` and their `src/data/eval/simulation/summary.json`.
