# The public test instance (https://hemy.vexeralabs.com/try)

Sat 5 Dec 2026, 04:42 to about 05:20, the last step of the night pass ("public test instance"). Times are from
`date` on the laptop.

**Captain, in five lines:**
1. Teammates open **https://hemy.vexeralabs.com/try** on a phone or laptop: tasks, a guest card and a stranger card,
   a feedback box. "Open Hemy" opens the robot screen of a test copy of Hemy that runs on this laptop (port 8200).
2. It runs the final tree of the night pass in **live** mode (Apertus words the questions), with spoken answers, the
   open question in shadow mode, the staff login on, and the hotel clock set to Friday night (testers come in the
   morning; the lost-key flow is a night flow).
3. Checked from outside at 05:00-05:02: a card guest by taps got a key, a card guest who spoke every answer got a
   key, a stranger got the night manager, the open answers were stored with a verdict, a note reached the board.
4. Restart: `deploy/try-worker/tools/try_instance.sh restart`. Stop: `deploy/try-worker/tools/try_instance.sh stop`.
5. Open: on a phone held sideways the robot screen covers some keypad buttons (testers are told to hold it upright);
   the public instance shares the laptop's single Apertus slot with the robot at the desk (section 6).

## 1. What runs where

| Part | Where | Started by |
|---|---|---|
| Start page, cards, notes board | Cloudflare Worker `hemy-try` (`deploy/try-worker/src/worker.js`, not changed tonight); cards in Workers KV, key `cards` | the lead; cards by `make_cards.py` |
| Tunnel public address -> 127.0.0.1:8200 | user service `hemy-try-tunnel` (the lead's) | the lead |
| **Hemy, test copy** (API and all pages) | user service `hemy-try-app`: uvicorn on **127.0.0.1:8200**, live mode, Apertus at 127.0.0.1:18080 | `try_instance.sh` |
| Voice service of the test copy (Whisper on the CPU, no Piper) | user service `hemy-try-voice`: **127.0.0.1:8210**, about 1.7 GiB | `try_instance.sh` |
| Automatic "Fresh try" after every lost-key session | user service `hemy-try-fresh` (`fresh_try.py`) | `try_instance.sh` |

Files, all under `state/try/` (git-ignored):

| Path | What |
|---|---|
| `state/try/src` | the code and pages it serves: a copy of `src/` without `data/`, `tests/`, `tools/finetune/` and caches (copied 04:47:02, from the final tree of the fixer) |
| `state/try/src.prev` | the copy before (none yet on the first start; filled by every `restart`) |
| `state/try/hotel` | the hotel data, copied once from the seed `src/hotel` at the first start, never overwritten |
| `state/try/state` | `hemy.sqlite` (sessions, keys, clock), `open_answers.sqlite` (the shadow answers), `staff.token` (mode 600) |
| `state/try/settings.env` | the settings (copied from `deploy/try-worker/tools/try.settings.env` at the first start; edit here) |
| `state/try/server.log`, `voice.log`, `fresh.log` | logs (server.log mode 600: the access log can hold a staff link) |
| `state/try/cards.json` (+ `.coverage.json`) | the cards as published |
| `state/try/STAFF-LINKS.txt` | **the staff links with the token** (mode 600); the token is in no other file of this step |

The services are transient user units (`systemd-run --user ... -p Restart=always`, like the lead's); the user
manager has `Linger=yes`, so they survive the terminal and a logout. They do not come back after a reboot: run
`try_instance.sh start` then.

## 2. Commands (from `~/projects/hack-apertus-basel/hemy`)

```bash
deploy/try-worker/tools/try_instance.sh status          # the three services, /api/health, voice health, clock, public /try/health
deploy/try-worker/tools/try_instance.sh restart         # copy src/ again (old copy -> src.prev) and restart: how to ship a fix
deploy/try-worker/tools/try_instance.sh restart --keep  # restart without copying (after editing state/try/settings.env)
deploy/try-worker/tools/try_instance.sh rollback        # back to src.prev (a second rollback goes forward again)
deploy/try-worker/tools/try_instance.sh stop            # stop all three; the Worker then shows "Hemy is not reachable right now"
deploy/try-worker/tools/try_instance.sh start           # after a reboot or a stop (copies src/ again; `start --keep` does not)
deploy/try-worker/tools/try_instance.sh clean           # delete all sessions and open answers (token, code, hotel data stay) and start again
systemctl --user stop hemy-try-fresh                    # turn the automatic Fresh try off (section 3)
```

- Every start checks that the copy imports and loads the data before anything is stopped, refuses settings that
  the script sets itself, and starts the voice service only with at least 2600 MB available (without it the
  microphone does not appear; taps work).
- Every start sets the demo clock (section 3) and rewrites `STAFF-LINKS.txt`.
- Options by environment: `TRY_LLM=http://127.0.0.1:18091/v1` (Apertus on the Mac Studio instead of the laptop's
  slot), `TRY_CLOCK_OFFSET_MIN`, `TRY_VOICE_PORT`.

## 3. Settings

`state/try/settings.env` (only these lines; every other setting is the build's default, listed by
`/api/staff/settings`, checked at 04:48):

| Setting | Value | Why |
|---|---|---|
| `HEMY_HOTEL_LOCK` | `off` | RUNBOOK 8, test with people: testers fail on purpose; with `alert` their failures would pause self-service for everyone |
| `HEMY_EMPTY_WAIT_S` | `0` | RUNBOOK 8: starts without an answer must not make every start wait 10 s |
| `HEMY_NIGHT_CALL` | `off` | RUNBOOK 8: nobody plays the night manager for the public testers, so a hand-over shows the night number at once instead of waiting 60 s. Set `on` if somebody keeps this instance's `/staff` open |
| `HEMY_OPEN_ANSWERS` | `shadow` | the lead's decision C: one open question after the last scored answer, changes nothing |
| `HEMY_VOICE_ANSWERS` | `on` | the captain's ruling: answers by voice |
| `HEMY_TEST_SWITCHES` | `off` | testers are asked to play with the address: `?mock`, `?noidle` and friends do nothing |

Set by the script: `HEMY_MODE=live`, `HEMY_DATA=state/try/hotel`, `HEMY_STATE=state/try/state`,
`LLM_BASE_URL=http://127.0.0.1:18080/v1`, `LLM_NAME=apertus`, `HEMY_VOICE_URL=http://127.0.0.1:8210`. The staff
token is on (generated into `state/try/state/staff.token`). `HEMY_ALLOWED_HOSTS` stays empty: the Worker sends
Host `127.0.0.1:8200` and rewrites its own Origin, and a write through the public address was accepted (section 5).

Defaults kept on purpose, open decisions of the lead and the captain: `HEMY_EXTRA_QUESTIONS=2` (a stranger who taps
"I don't know" sees 8 questions), `HEMY_KEY_NEEDS_STAY_FACT=off` (the verifier recommends `on` at least for this
instance; the stranger cards give no e-mail address, so the e-mail-holder case cannot come up from the cards).
Either is one line in `state/try/settings.env` and `try_instance.sh restart --keep`.

**What I did for the daytime test (the flow is a night flow):** the demo clock is set to Friday night, as RUNBOOK
section 4 does for daytime demos ("For a daytime demo of the night ... set the clock to Friday night first"):
offset **-420 minutes** at every start, so 06:30 real = Fri 23:30 hotel time, 11:30 real = Sat 04:30. Until 14:00
real the robot screen is in its night look (lost key first), the hotel night is 4 Dec, the seed's guests are in
house, and keys last until check-out (11:00 Sat, hotel time) or 07:00. It is the persisted clock of the state db, so
`/staff` shows and can change it; a restart sets -420 again.

**Automatic "Fresh try"** (`fresh_try.py`, service `hemy-try-fresh`): the runbook's protocol for the test with
people says "after every attempt, tap Fresh try in the room's row on /staff". Testers draw their cards at random from
12 rooms, so without it the second tester on a room meets the second-key rule (`HEMY_SECOND_KEY=human`: night
manager), a capped second try and used-up questions. The helper does exactly what the button does
(`POST /api/staff/reset {"room", "templates": true, "key": true}`) for the room of every session that ends, and
waits while another session on that room is still open. Consequence: every attempt is a first try, also a
stranger's repeated attempts on one room (each is measured as a first try; the per-room limit of 2 tries a night is
not tested here). Seen working at 05:00-05:02 (`state/try/fresh.log`: rooms 404, 409, 105 reset after their sessions).

## 4. The cards

`deploy/try-worker/tools/make_cards.py` builds them from the instance's own data (`state/try/hotel`) with the
instance's own question code (`QuestionBank.applies` on every askable template, the call the engine makes; the
hotel clock with the same -420 offset):

- **12 guest cards** (rooms 102, 105, 107, 201, 205, 306, 308, 309, 404, 406, 408, 409; 3 per floor), chosen among the
  35 in-house stays with at least 8 askable questions, the ones with the most stay facts first. Each has `name`,
  `room`, `about` (who, arrived, leaving, "Tonight is Friday night") and 16 to 19 `facts` that cover every question
  the bank can ask that stay (15 to 20 templates per card), plus every record line of the four open-question kinds
  (bar, restaurant, minibar, requests), "nothing" included.
- Following `deploy/try-worker/CARDS-RULE.md` (and CONTRACT section 12, 01:23): items of the hotel's lists (minibar,
  bar, restaurant, room service, requests, Hemy topics, booking wishes) are described with an emoji and plain words,
  never by the list's name ("🍸 a long drink with tonic water and a slice of lime"). Times, counts, days, booking
  channel, price band, deposit, view and beds are in the words of the options.
- **12 stranger cards**, one per guest room: "You know only the number on the door: room N, floor F. You have never
  met the guest and know nothing about their stay." The Worker never deals a stranger card for the guest card's room.
- `note` (shown under the cards): all guests are invented; answer from the card in your own words or by tapping;
  "I don't know" for what is not on the card; Friday night; **hold a phone upright** (section 7, Found 1).
- All names are the mock hotel's invented ones (`source: synthetic` only).

**Check** (`deploy/try-worker/tools/check_cards.py`), 04:51-04:55, on a **replay clone** of the instance (the same
code copy and settings, a copy of `state/try/hotel`, a scratch state, port 8201, stopped afterwards), so that the
instance's own sessions stay clean; outcomes are decided by code alone, so replay and live give the same outcome
for taps. A tester who answers from the card (the true option for every question whose template the card covers,
read from the state db as `lib.mjs truth()` does):

| Who | Result |
|---|---|
| guest of each card, answers from the card | **12/12 a key**: 8 FULL (105, 201, 308, 309, 404, 406, 408, 409), 4 LIMITED (102, 107, 205, 306), after 5 or 6 questions; no question outside a card |
| stranger of each card, "I don't know" to everything | **0/12 a key**: HUMAN after 8 questions each |
| stranger, random taps, 3 per room | **0/36 a key**: HUMAN after 2 to 8 questions |

Published with `npx --yes wrangler@4.171.0 kv key put cards --path state/try/cards.json --namespace-id
c69f9d4cab164a4983cfd166d94573a6 --remote` at about 04:56, and again at 05:03 with the "hold a phone upright" note
(same rooms and facts). Nothing else in the Cloudflare account was touched; the Worker was not redeployed.

Rebuild after a change of the data or the code: `.venv/bin/python deploy/try-worker/tools/make_cards.py`, check on a
replay clone (the command in `check_cards.py`'s docstring), publish with the command above.

## 5. Checked from outside (`deploy/try-worker/tools/outside_check.mjs`), 04:59-05:02

The laptop's own DNS knew the name by then (`MAP_IP` was not needed; DoH gave 104.21.86.175). Headless Chromium
through https://hemy.vexeralabs.com, live mode, real Whisper, real Apertus. **16 of 16 passed:**

- `/try` says "Test version is up" and deals a guest and a stranger card; "Open Hemy" sets the cookie and opens the
  robot screen at 390x844; it also loads at 1280x800, with the microphone on the home screen.
- **Guest by taps** (card 404, Simon García, 390x844): room by keypad, 6 questions tapped from the card, the open
  question ("What did you order at our bar?") answered by typing, then **FULL** ("Your key is ready ... until you
  check out"), 21 s in all.
- **Guest by voice** (card 409, Pascal Bianchi, 1280x800): the fake microphone (Piper speaks the words into a WebAudio
  stream that replaces getUserMedia) said "four zero nine": "Room 409: is that right?" -> Yes; then each of the 6
  answers spoken and heard right ("Whisky", "Table reservation", "After 22:00", "Before 15:00", "Breakfast", "Cash
  deposit"), each confirmed with Yes; the open question answered by voice ("Nothing."); **FULL**, 79 s.
- **Stranger** (room 105, "I don't know" to everything): 8 questions, the open question skipped, **HUMAN** ("The night
  manager will help you ... Please call ...").
- **Open answers stored** (`GET /api/staff/open-answers`): bar / typed / "nothing" -> `credited_nothing` (559 ms);
  restaurant / voice / "Nothing." -> `credited_nothing` (413 ms); minibar / skip -> `skipped`. The outcome of every
  session was the one without the open question (shadow).
- **Feedback**: a note from the box ("outside check ... (automatic test note, please ignore)", name "check (bot)")
  was accepted and is on the board. I left it there.
- No page error and no HTTP 5xx in any page.
- From outside, `/staff`, `/desk`, `/api/staff/settings`, `/api/desk/sessions` answer 401; a write with a foreign
  Origin answers 403 `cross_origin`; a write from the Worker's own page is accepted (`/api/lostkey/room-heard`: 200).

Screenshots of the run were in the scratchpad only. Rerun: `node deploy/try-worker/tools/outside_check.mjs` (it
starts sessions on rooms 404, 409 and 105; the Fresh-try helper resets them; run `try_instance.sh clean` afterwards
if those sessions should not count).

After the checks: see section 9 for the clean start.

## 6. Open, for the lead

1. **One Apertus slot for two audiences.** The instance uses 127.0.0.1:18080, as the task says, the same single slot
   as the real robot at the desk after the release. Each question costs about two Apertus calls; ten testers at once
   can make the robot's calls wait and fall back to code text. If that matters more than identical model behaviour,
   `TRY_LLM=http://127.0.0.1:18091/v1 deploy/try-worker/tools/try_instance.sh restart --keep` moves the instance to
   the Mac Studio (same model file; that server names the model `apertus-v1.5-8b-q4km`, llama.cpp ignores the name;
   not tried by me).
2. `HEMY_EXTRA_QUESTIONS` and `HEMY_KEY_NEEDS_STAY_FACT`: defaults kept (section 3).
3. Two voice services run when the real server gets its own (`run_voice.sh` on 8010): about 1.7 GiB each. Under
   memory pressure, `systemctl --user stop hemy-try-voice` (taps keep working on the public instance) or point the
   instance at the real one (`TRY_VOICE_PORT=8010 ... restart --keep`).
4. `/api/events/recent` and `/api/door/{room}` answer without a token from outside too (known from the fixer: rooms
   with a key tonight can be read). The automatic Fresh try removes a key soon after the session, which shortens it.
5. The test numbers of this instance: the staff report and `GET /api/staff/open-answers?night=2026-12-04` (the hotel
   night stays 4 Dec all morning), with the staff link from `STAFF-LINKS.txt`. Testers do not label their attempts;
   a guest card's session and a stranger card's session on the same room can be told apart only by the testers'
   notes (task and result fields on the board).

## 7. Found (product, not changed by me)

1. **Robot screen on a phone held sideways (844x390): keypad buttons are covered.** Steps: open
   https://hemy.vexeralabs.com/try on a phone in landscape, Open Hemy, tap the screen, Lost key. The room screen's
   "Or tap the microphone and say the number" hint and the microphone row lie over the keypad's middle row: Playwright
   could not tap "6" ("<p class="t-s soft vx-hint"> intercepts pointer events"); the left column's "Shown as dots..."
   text runs into the Back and Night manager buttons; the bottom keypad row is cut off. The kiosk is made for
   1920x1200 (and works at 1280x800 and at 390x844 portrait). Mitigation done in my files: the card note tells
   testers to hold a phone upright or use a laptop. Owner: kiosk (`src/web/kiosk/kiosk.css`), not for tonight.
2. **Result screen at 390x844 is cramped.** On the key screen the labels of the detail rows overlap their values
   ("Check out" over "Saturday 5 December"), and words break inside ("work s."). Readable, cosmetic. Owner: kiosk.

## 8. Settings and tools added by this step

- No product file was changed; no product setting was added. Tool options: `TRY_LLM`, `TRY_CLOCK_OFFSET_MIN`
  (default -420), `TRY_VOICE_PORT` (default 8210) in `try_instance.sh`.
- Tools in `deploy/try-worker/tools/`: `try_instance.sh`, `try.settings.env`, `fresh_try.py`, `make_cards.py`,
  `check_cards.py`, `outside_check.mjs`.

## 9. Video and the clean start

- **Video:** `pitch/video/make.sh` run once at 05:03-05:07 on the final tree, as its README says (replay mode, its own
  trial server on 8092 and voice service on 8093, both stopped by it). Exit 0, every clip `ok`, spoken variant for
  Lena (1 answer spoken), stranger by taps, length 118.0 s, synthetic sound; six "no motion" notes of 3.0-4.0 s
  (cards and held screens; the contact sheet shows no hang, no error page). Cut:
  `pitch/video/hemy-demo-draft.mp4`; frames `pitch/video/check/contact.jpg`. Nothing uploaded. Four numbers are
  still "pending" on its cards (the morning's results), as its README expects.
- **Clean start:** at 05:05 `try_instance.sh clean` deleted the three sessions and open answers of my outside check;
  the instance started again with an empty state db (same staff token, same code copy of 04:47:02, clock -420,
  Fri 22:05 hotel time, night look). Status at 05:05:31: all three services active, `llm_ok` true, voice loaded,
  public `/try/health` origin_up true, the robot page 200 through the public address. Server log: no error.
- The replay clone of the card check (port 8201) was stopped at 05:07; ports 8092, 8093 and 8201 are free.
- Left running on purpose: hemy-try-app (8200), hemy-try-voice (8210), hemy-try-fresh.
