# Night call: what was built (role "night call", night pass)

Written by the "night call" agent of the night pass, Sat 5 Dec 2026, started 00:49 (restart after the 00:04 crash).
Interface: docs/night/NIGHT-CALL.md (binding). This file says what exists, how it was tested and what is left.

Status: DONE at 01:07. Server side (from the earlier start, kept as it was, tests pass), staff page, banner fix,
end-to-end test. Nothing released, committed or pushed; no live model calls; port 8075 is free.

## What was there after the crash

An earlier start of this role (23:42 to 00:04) had written the server side and its tests. Checked at 00:49:

- src/hemy/nightcall.py (new): robot_view, staff_view, staff_list, act, released_by_sid, keys_released,
  report_with_count.
- src/hemy/store.py: table `calls` and call_insert, call_get, calls_for_night, call_poll, call_move (conditional
  state change in one statement).
- src/hemy/engine.py: settings night_call and night_call_wait_s, open_call, _write_key (one path for every key,
  by="staff" adds the night-manager line to the notice), "help" on every HUMAN result, handover_call text,
  POST /api/lostkey/handover opens a call.
- src/hemy/api.py: GET /api/lostkey/call/{id}, GET /api/staff/calls, POST /api/staff/call/{id}, all 404 with
  HEMY_NIGHT_CALL=off; health "night_call"; staff session view "released"; morning report input
  night_manager_keys (a number only); call ids masked in the access log.
- src/hemy/config.py: HEMY_NIGHT_CALL and HEMY_NIGHT_CALL_WAIT_S registered with register_setting (so
  /api/staff/settings and release.sh show them).
- src/hemy/i18n.py: "handover_call" in en, de, fr, it.
- src/hemy/events.py: staff-only event "call".
- src/tests/test_night_call.py: 19 tests, all passing at 00:49 (1.7 s).

The staff page and the banner (ops.js, ops.css, staff.js, desk.js) had not been started.

## The staff page and the banner (built 00:49 to 00:53)

What was wrong: nothing showed the night calls to staff; the bar "A guest is waiting at Hemy" (handoverBanner in
src/web/shared/ops.js) was position: fixed and covered the page header on /desk and /staff (regression finding 1 of
INPUTS.md section 2; reproduced in the 22:2x re-test's screenshots desk-1440x900-2 and staff-1440x900-1).

Changed:
- src/web/shared/ops.js: handoverBanner(apiFn, opts) is still the one element. It asks /api/health once (retries every
  5 s while the server does not answer; events that arrive before are kept). night_call false, or ?mock=1: this
  evening's bar, same texts and "On my way". night_call true: the state comes from GET /api/staff/calls, refreshed on
  the staff-only events `call` and `handover` and every 3 s; it redraws only when something visible changed (a
  redraw between pointer-down and click would lose the tap). /staff (opts.full): the panel "Night calls" with one card
  per open call: room, first name (or "not in house"), language, state chip (New, Someone is on it), the reason in
  words, time and age, tries tonight, number of questions, whether the guest is at Hemy now (or when he left), the
  trace by topic, a warning when a key was already issued for the room tonight (time, by Hemy or by the night
  manager, valid until), the buttons "I'm on it", "Release key until 07:00", "I'm coming", a line saying why the
  release button is off (nobody in house / guest not at Hemy), and the server's answer to the last tap. With a key
  already issued tonight the release button needs a second tap ("Release second key") and sends confirm: true; a
  409 key_exists arms it the same way. Below the cards: up to 4 decided or missed calls of the last 30 minutes in one
  line each. /desk: one line, the guest waiting longest, "I'm on it", "I'm coming", a link "Open on /staff"; no
  release button there.
- src/web/shared/ops.css: the bar is now the first element of <body> and in the page's flow (sticky at the top on
  /desk, scrolling with the page on /staff), so it pushes the header down instead of covering it; this fixes finding
  1 for both settings. Card styles; at 600 px and less the buttons stack full width. Chrome 106 safe: no nesting,
  no color-mix, no dvh; no animation added.
- src/web/desk/desk.css: while the bar is shown, body is a column and the console takes the rest of the window
  (it was 100vh, which would have pushed its bottom out of the window).
- src/web/staff/staff.js: handoverBanner(api, {full: true}); the stream also listens to `call` (and reloads the
  report after a release); the tries table shows "Night manager released a key until HH:MM" beside the HUMAN outcome.
- src/web/desk/desk.js: the stream also listens to `call`.

Screenshots (replay, trial server on 8075, fresh data), in /tmp/claude-1000/s/965696757333/scratchpad/night/nightcall/t1/shots/:
staff-call-390.png (phone, 390 x 844), staff-call-1440.png (desk laptop), desk-call-1440.png (the one-line bar on
/desk, the console below it), staff-call-390-released.png (after the release), kiosk-after-release.png. After the
first shots the panel's background was changed from the stop red to the ink colour, so that it does not run into
the red staff header; the second run's shots show that.

Test: src/tests/e2e/night_call.mjs (new), two browser contexts, replay:
  BASE=http://127.0.0.1:8075/ HEMY_DATA=$S/hotel HEMY_STATE=$S/state OUT=$S/shots node src/tests/e2e/night_call.mjs
The kiosk role's night-manager screen exists, so the kiosk itself polled the call (the script would poll the
route itself otherwise). First run 00:52: 16 passed, 0 failed: guest answers "I don't know" -> lk-human; the call
is listed; staff routes 401 without the token; the card at 390 px shows room, reason, "Guest is at Hemy now" and an
enabled release button, no sideways scrolling; at 1440 px the panel sits above the header; /desk has the one line
without a release button and the console is not covered; the release makes GET /api/lostkey/call/<id> answer
{"state":"key","key":{"room":"410","valid_until":"...T07:00:00+01:00"}}; the door mock opens; a second release from
the same call is 409 already_decided; the kiosk shows its key screen; the session's outcome stays HUMAN with
"released" {"by":"staff"}; no page errors.

What staff notice: on /staff a dark "Night calls" panel above the header while a call is open or was decided in the
last 30 minutes; on /desk a red one-line bar above the console. With HEMY_NIGHT_CALL=off: the bar of this evening,
but in the page's flow instead of over the header.

## Settings

| Setting | Default | Other value |
|---|---|---|
| HEMY_NIGHT_CALL | on | off: every answer as the tree the "server" agent left; the three new routes answer 404; no "help"; the banner on /desk and /staff behaves as this evening |
| HEMY_NIGHT_CALL_WAIT_S | 60 | 10 to 600 (clamped): the robot screen's wait before its fallback |

## Server side: what the earlier start built and what it guarantees (checked, not rewritten)

- Indistinguishable answers: every HUMAN result gets the same "help" {"call", "state": "calling", "wait_s"}
  whatever the reason (decision, unknown_room, second_key, room_limit, hotel_wait); the call opens inside _finish, so
  the engine's response-time padding covers it. test_robot_answers_are_the_same_whatever_the_reason builds all five
  cases and compares the answers field by field and by length (call id masked), and the first poll of each call.
- The released key: LostKeyEngine._write_key, the same function every key of Hemy goes through (key record, the
  reduced public key_issued, outbox entry with one more line "released by the night manager", breakfast flag), with
  config.limited_key_until (the rule of a LIMITED key, never past check-out), plus the audit line staff_release.
  Keys, outbox and flag rows carry "call:<id>", never a session id. Refused: without the staff token (401, every
  staff route), guest_left (last poll older than 10 s), no_stay (no in-house stay, or not the stay the call was
  opened for), already_decided (a second release: the state change is one conditional UPDATE, so two taps at the same
  moment release one key), key_exists without confirm: true. The session's outcome stays HUMAN; counters, tries and
  the hotel pause are not touched; the staff session view gets "released".
- HEMY_NIGHT_CALL=off: test_off_gives_the_evening and test_off_and_on_differ_only_by_the_call compare against the
  answers of the tree as the "server" agent left it (the three routes 404, no "help", the evening's text).
- Morning report: the input gets night_manager_keys, a number only; report_with_count adds the line when Apertus's
  text lacks it.
- Call ids are masked in the access log (test_access_log_hides_call_ids).

## Tests and measurements (01:00 to 01:07)

- tests/test_night_call.py: 19 passed (1.7 s).
- Whole offline suite, `cd src && ../.venv/bin/python -m pytest tests -q -p no:cacheprovider` at 00:59: 250 passed,
  6 skipped (voice tests that need HEMY_VOICE_REAL=1), 0 failed. No failure belongs to anyone.
- tests/e2e/night_call.mjs, replay, fresh data on 8075: night call on 16/16 (three runs); HEMY_NIGHT_CALL=off 6/6
  (routes 404, no "help", /desk shows the evening's bar with "On my way" above the console, the tap clears it).
- tests/e2e/integration.mjs, replay, fresh data: 60/60 with the defaults and 60/60 with HEMY_NIGHT_CALL=off, no page
  errors. BUT only after moving the seed's 8 booked arrivals from 2026-12-04 to 2026-12-05 in my scratch copy (see
  "For the lead"). On the unchanged seed after midnight: 53 passed, 1 failed, "(a) a booked arrival exists for
  today (none left)". The base tree fails the same check the same way (ONLY=a on base-src at 00:58), so it is the
  calendar date, not this pass.

## Requests

- Porter (porter.py, prompts.py; not my files): ReportInput carries night_manager_keys (a number). Apertus's own
  morning report could say it; until then nightcall.report_with_count appends the line in code.
- Merge agent: engine.py has night-call parts (settings night_call and night_call_wait_s, open_call, _write_key with
  by="staff", "help" and the handover_call text in _finish, the call in handover()). scoring.patch also changes
  engine.py: keep both; run tests/test_night_call.py and tests/e2e/night_call.mjs on the merged tree.

## For the lead

- RUNBOOK and the pitch: the night calls panel on /staff ("Release key until 07:00", "I'm on it", "I'm coming"), the
  one-line bar on /desk, and HEMY_NIGHT_CALL / HEMY_NIGHT_CALL_WAIT_S are not documented there (not my files).
- The seed's booked arrivals are all dated 2026-12-04 (src/hotel/pms.json). integration.mjs (a) looks for arrivals
  of today's calendar date, so it fails on any run after midnight, on every tree. For Saturday's test (5 Dec) check
  whether the kiosk's check-in of a booked guest still finds bookings (checkin.py takes arrivals in a window around
  today; I did not test the window) and re-date the seed if not. In a scratch copy, shifting arrival to 2026-12-05
  and departure by the same nights made the whole run pass.
- Release with the tree after the merge; then run tests/e2e/night_call.mjs once on a trial port of exactly that tree.

## What I did not do, and why

- No live-model measurement: replay only, as asked; the night call adds no model call.
- The card shows the first name of the stay's first guest (as the desk page does), no surname; the trace shows topic
  and right/wrong/don't know, never the answers (as the staff session view).
- A missed call (no decision after 10 minutes) leaves the /desk bar and becomes one line "missed: nobody answered"
  on /staff for 30 minutes; it is not re-opened. NIGHT-CALL.md does not say more.
- The note after a release ("Key released ... until 07:00") is shown only while the card is open; once the call is
  decided the card becomes the one-line entry "key released until 07:00" (seen in staff-call-390-released.png).
- No unit test of the page code (no JS unit test setup in this repo); it is covered by night_call.mjs in a browser.
- The audience page (beamer) is unchanged: it never sees calls (staff-only events).
