# Night call: what happens when Hemy cannot decide

Written by the lead (Claude Code), Fri 4 Dec 2026, 22:04. This is the binding interface for the night fix pass: core A builds the server side and the staff page, the kiosk role builds the robot screen. Both follow this file to the letter. Where it is silent, choose the simplest thing and say so in your notes.

## Why

- Today a session that ends HUMAN tells the guest "please call +41 ... or use the phone next to the reception" and "Someone is on duty all night". The guest's phone is locked in the room, and our pitch says that nobody is at the desk at night. The simulation sends about one genuine guest in three to this screen. All three jury critics named it.
- New: Hemy alerts the night manager, who is on call and has a phone, and the guest waits at Hemy. The night manager sees the request on the staff page and decides there: release a key until 07:00, or come in person. If nobody reacts within the waiting time, the screen falls back to the reception phone and the night number.
- It needs nothing from the guest: no documents, no phone, nothing to remember. It needs no extra device on the robot.
- NOT built tonight, and not to be claimed in any text: a voice or video link between the night manager and the guest through the robot. (The temi's own video call needs temi's cloud service; a link over the hotel's own network is a later step.) Texts say that Hemy "has alerted" or "is alerting" the night manager; they do not say that Hemy "calls" by voice or that the manager "sees" the guest.

## Settings (environment, read in src/hemy/config.py)

- HEMY_NIGHT_CALL=on|off, default on. With off, every answer of the server is exactly as before this pass: the new routes answer 404 and no "help" field appears anywhere.
- HEMY_NIGHT_CALL_WAIT_S, default 60: how long the robot screen waits for the night manager before it shows the fallback.

## Server (core A)

### The call record

One record per hand-over, in the state database: id (random, at least 96 bits, URL-safe), sid (may be empty), room as typed (may be empty), stay_id (may be empty), lang, reason, created, hotel night, state, decided_at, last_poll, key_until.

- reason: decision (the session ended HUMAN by its score or by a block), second_key (a key was already issued for this room tonight), room_limit, hotel_wait, unknown_room, guest_asked, error. The reason is for staff only. No answer to the robot screen may contain it or depend on it.
- state: calling -> seen -> key | coming. A call nobody decided is shown to staff as "missed" once it is older than 10 minutes.

A call is created in two places:
1. By the engine when a lost-key session ends HUMAN, in the same step that publishes the staff event "handover" today.
2. By POST /api/lostkey/handover (the robot screen sends a guest to the night manager without a decision: the guest tapped the night-manager button, or a call failed). The flood limit of this route stays (one alert per 20 s). A request refused by the limit creates no call.

### What the robot screen gets (no staff token; the id is the secret)

- GET /api/health adds "night_call": true or false.
- The result of a session that ends HUMAN keeps every field it has today and adds
  "help": {"call": "<id>", "state": "calling", "wait_s": 60}
  The same for every session that ends HUMAN, whatever the reason (refusal, unknown room, second key, limits): same fields, same timing, same size class. The fixed text of the result ("handover" in i18n.py) changes, when night call is on, to a text that says Hemy has alerted the night manager and asks the guest to stay at Hemy; it no longer asks the guest to call a number. The night number stays in the field night_number for the fallback.
- POST /api/lostkey/handover answers {"ok": true, "help": {"call": "<id>", "state": "calling", "wait_s": 60}} when it created a call, and {"ok": true} when the flood limit refused it.
- GET /api/lostkey/call/<id> answers
  {"state": "calling" | "seen" | "key" | "coming", "key": null | {"room": "<room>", "valid_until": "<iso>"}, "wait_s": 60}
  An unknown id answers 404. Every request to this route stamps last_poll. The robot screen asks every 2 s while it shows the night-manager screen, and stops when it leaves that screen.

### What staff get (staff token)

- GET /api/staff/calls answers {"calls": [...]}: the calls of this hotel night, open ones first, newest first. Per call: id, created, age_s, state, reason, room, known (is there an in-house stay for this room), the guest's name as the desk page shows it, lang, sid, the session's outcome, score and trace as the staff view of a session has them, tries_tonight for the room, key_tonight (null, or outcome, time and valid_until of a key already issued for this room tonight), guest_present (last_poll within the last 10 s), can_key.
- POST /api/staff/call/<id> with {"action": "seen" | "key" | "coming", "confirm": true|false}:
  - seen: calling -> seen.
  - coming: calling or seen -> coming.
  - key: allowed only when the call has an in-house stay for its room tonight, the state is calling or seen, and guest_present is true. It issues a key until 07:00 exactly as a LIMITED decision does (same validity rule, key record, public key_issued event, "Was this you?" entry in the outbox with a line that the night manager released the key, flag confirm_id_at_breakfast) and writes an audit line staff_release. The state becomes key. When key_tonight is not null, the action needs "confirm": true; without it the answer is 409 with code key_exists. Other refusals: 409 with code guest_left, no_stay or already_decided.
  - The session's own outcome stays HUMAN (the evaluation counts what code decided). The staff view of the session gets "released": {"by": "staff", "at": "<iso>", "until": "<iso>"}.
- The staff-only event "handover" gets the fields call and reason. A new staff-only event "call" with id and state is published on every change. Clients without the staff token see neither (they keep seeing only the reduced key_issued).

### The staff page

- /staff shows a panel "Night calls" at the top: one card per open call with room, name, reason in words, the trace, tries tonight, a clear warning when a key was already issued for this room tonight, whether the guest is still at Hemy, and three buttons: "I'm on it" (seen), "Release key until 07:00" (key), "I'm coming" (coming). It refreshes from the staff event stream and, as a fallback, every 3 s.
- The card must be usable on a phone (390 px wide): in the pitch the presenter plays the night manager on a phone.
- Added 22:23. Already there since this evening: `handoverBanner` in `src/web/shared/ops.js`, a bar on /desk and /staff ("A guest is waiting at Hemy since ...", button "On my way") that is cleared only in the browser. Build the night calls on it, not beside it: one element. With night call on, its state comes from the server and "On my way" sends the action coming. The full card with the release button is on /staff only; on /desk the bar stays one line ("I'm on it", "I'm coming", and a link to /staff). The regression re-test found that the bar covers the page header on both pages (`docs/night/INPUTS.md` section 2, finding 1): fix that with it. With night call off the bar behaves as it does today.

### Tests

Unit and API tests for: the staff routes answer 401 without the token; an unknown call id answers 404; the robot screen's answers are identical for a refusal, an unknown room and a second-key case (fields and values apart from the id); key refused when the guest has left, when there is no stay, when already decided, and without confirm when a key exists; a released key opens the door mock until 07:00 and writes the outbox entry, the flag and the audit line; with HEMY_NIGHT_CALL=off the answers equal those of the snapshot.

## Robot screen (kiosk role)

Only when /api/health says night_call is true AND the result (or the handover answer) carries "help". Otherwise the screen behaves as today (with the corrected wording of K3).

- The night-manager screen says, in four languages: Hemy has alerted the night manager; please stay here; this is routine when Hemy cannot be sure on its own. A calm waiting indicator (transform and opacity only). One status line that follows the state:
  - calling: the night manager is being alerted;
  - seen: the night manager has your request;
  - key: go to the key screen with one line that the night manager released the key and that it works until 07:00 (use valid_until), plus the same breakfast note as a LIMITED key;
  - coming: the night manager is on the way; please take a seat in the lobby;
  - no decision after wait_s, or the poll fails three times in a row: the fallback, which shows the reception phone and the night number as today, without "on duty all night".
- The screen does not return to the start screen by itself while it waits (wait_s plus a margin). After coming, key or the fallback the normal idle return applies. A visible button lets the guest leave at any time. On leaving, the poll stops and the call id is forgotten (rule K1).
- What the screen shows and when must not depend on why the session ended. Only the night manager's action changes it.
- The mock layer (?mock=1) gets the new route so that the kiosk tests cover: key released, manager coming, nobody answers.

## For Saturday's test with people

Nobody has to answer the calls: after wait_s the screen shows the fallback and the participant leaves with the button at any time. The captain decides whether the desk host plays the night manager. Hemy's own outcome stays HUMAN in the data either way.
