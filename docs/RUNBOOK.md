# Hemy runbook: running the demo and the tests

Written Fri 4 Dec 2026, about 20:00, by the integrator. Everything below was run on the team laptop that evening unless it says otherwise.

Updated at 20:48 by improver "core" for the staff token (section 3a and the commands that call staff routes). Those parts were run on a trial release on a scratch port in replay mode, not on the real server. What changed and what stays open is in `docs/HARDENING.md`.

## 1. What runs where

| Part | Address | Started by | Log |
|---|---|---|---|
| Apertus v1.5 8B (llama.cpp, one slot) | `127.0.0.1:18080` | `~/models/apertus/serve.sh` | `~/models/apertus/server.log` |
| **Real Hemy server** (API and all pages) | `127.0.0.1:8000` | `src/tools/release.sh` | `state/server.log` |
| Captain's preview (not ours: leave it alone) | `127.0.0.1:8080` | captain | `state/live/server.log` |

All paths below are relative to the repo, `~/projects/hack-apertus-basel/hemy/`.

The real server runs **from a snapshot**, not from `src/`:
- `state/release/src` holds the code and the pages it serves. Other roles keep editing `src/` tonight, and none of that reaches guests until someone runs `src/tools/release.sh` again.
- `state/hotel` holds the hotel data. It was copied once from `src/hotel` (the clean synthetic seed) and is never regenerated or overwritten. Live desk and kiosk check-ins are written there. Never run `tools/gen_hotel.py` on it.
- `state/prod` holds the state database `hemy.sqlite`: sessions, counters, keys, outbox and the demo clock.
- The pid is in `state/server.pid`.

## 2. Start, check, ship a fix, roll back

```bash
cd ~/projects/hack-apertus-basel/hemy
src/tools/release.sh --status        # pid, where it runs from, /api/health
src/tools/release.sh                 # snapshot src/ and restart (live mode, 127.0.0.1:8000); about 2 s of downtime
src/tools/release.sh --rollback      # back to the previous snapshot (state/release.prev)
src/tools/release.sh --restart       # restart the current snapshot without copying src/ again
src/tools/release.sh --stop
src/tools/release.sh --test          # run the pytest suite on src/ first; nothing is released if it fails
src/tools/release.sh --links         # print the staff links (with the token) again
```

What `release.sh` does, in order:
1. copies `src/` to `state/release.next/src`, without `__pycache__`, `tests/`, `data/` or `tools/finetune/`;
2. checks that `hemy.api` and `hemy.porter` import, that the hotel data loads and that the state database opens (read-only), so a syntax error or a broken file never stops the running server;
3. stops the old server by the pid in `state/server.pid`, but only if that pid is a Hemy uvicorn on port 8000;
4. keeps the old snapshot as `state/release.prev` and starts uvicorn with `nohup`/`setsid`;
5. waits for `/api/health` and checks that the kiosk page loads;
6. prints the staff links with the token (section 3a) to the terminal. They are never written to the log.

The server now builds everything at start. With a broken data or state file it exits at once, and `release.sh` shows the end of the log instead of leaving a server that answers 500.

**Before every release, try it on a scratch port.** A trial gets its own snapshot (`state/release-8001`), pid file and log, and refuses the real data and state folders:

```bash
S=$(mktemp -d)
src/tools/release.sh --port 8001 --data $S/hotel --state $S/state     # add --mode replay to test without the model
BASE=http://127.0.0.1:8001/ HEMY_DATA=$S/hotel HEMY_STATE=$S/state node src/tests/e2e/smoke.mjs
src/tools/release.sh --port 8001 --stop
```

The trial server has its own staff token in `$S/state/staff.token`. The test scripts read it from `HEMY_STATE`, so keep that variable in the command.

A release only changes code and pages. Guests, keys, counters and the demo clock live in `state/hotel` and `state/prod`, and they survive restarts and rollbacks.

**Saturday 5 Dec, before and right after the release (fixer, `docs/night/FIX.md`):**

- **`--rollback` does not give Friday evening's build.** After the night release, `state/release.prev` is the 20:04 snapshot: no staff login and none of the evening's hardening (the release also deletes the 19:55 copy). To go back to the evening, use the evening settings instead: the block "The whole evening in one file" (section 8, wave-2 and fixer lines included) in `state/settings.env`, then `src/tools/release.sh --restart`. If you want a true code rollback slot, right after the real release copy a durable copy of the evening tree into it: `cp -a /tmp/claude-1000/s/965696757333/scratchpad/night/base-src ~/hemy-evening-src` (the /tmp copy goes with a reboot), then `rsync -a --delete --exclude tests/ --exclude data/ ~/hemy-evening-src/ state/release.prev/src/`.
- **The voice service is not part of the release.** With `HEMY_VOICE_ANSWERS=on` (default) the robot shows the microphone only when `/api/voice/health` answers ok. Start it first (`src/tools/voice/run_voice.sh`, needs about 2.6 GB free; check `grep MemAvailable /proc/meminfo`), then `curl -s 127.0.0.1:8000/api/voice/health` must say ok. Without it, put `HEMY_VOICE_ANSWERS=off` in `state/settings.env`: taps work either way, but the browser logs a 503 every 60 s.
- **Copy the corrected hotel info once:** `cp src/hotel/info.yaml state/hotel/info.yaml` (`release.sh` never overwrites it; the real copy still says "unseren Nachtmanager").
- **The public test address** (`hemy.vexeralabs.com`, tunnel to 127.0.0.1:8200): if the tunnel keeps its own Host header, the server answers 400 `bad_host`. Start that instance with `--settings FILE` and a line `HEMY_ALLOWED_HOSTS=hemy.vexeralabs.com` in FILE.

If the laptop rebooted, start Apertus first (section 6), then run `src/tools/release.sh --restart`.

## 3. Which device opens which page

The server listens on **127.0.0.1 only**, on purpose:
- The lost-key and check-in routes have no login by design, and the venue network is full of participants who were invited to try.
- Three failed lost-key tries from anywhere pause self-service for the whole hotel.
- The staff token (section 3a) would cross the network in clear text: there is no HTTPS.

So other devices reach the laptop through a tunnel, never through the venue Wi-Fi. `release.sh` cannot bind anything else, and `run.sh` refuses unless `HEMY_ALLOW_PUBLIC=1` is set.

| Device | URL | How it reaches the laptop |
|---|---|---|
| Robot or Android tablet (kiosk) | `http://localhost:8000/?fs=1` | USB cable and `adb reverse` |
| Desk laptop (teammates log check-ins and events) | `http://127.0.0.1:8000/desk` **(staff token)** | this laptop, or a second laptop through an SSH tunnel |
| Beamer | `http://127.0.0.1:8000/audience` **(staff token)** | this laptop's second screen (1920×1080; press `S` to seal or unseal) |
| Door phone | `http://localhost:8000/door/<room>` | USB cable and `adb reverse` |
| Staff (reset, demo clock, report) | `http://127.0.0.1:8000/staff` **(staff token)** | this laptop |
| Pitch deck | `http://127.0.0.1:8000/static/stage/` | this laptop, in a browser that has opened a staff link |
| Privacy (from the kiosk notice, or on a phone) | `/privacy?lang=de` | any of the above |

### 3a. The staff token

`/desk`, `/staff`, `/audience` and their API routes need the staff token. The kiosk, the door page and the privacy page need none.

1. Release: `src/tools/release.sh`. At the end it prints three links. `src/tools/release.sh --links` prints them again. The token itself is in `state/prod/staff.token`:

```bash
cat state/prod/staff.token
```

2. In each browser that staff use, open one link once:

```
http://127.0.0.1:8000/desk?key=<token>
http://127.0.0.1:8000/staff?key=<token>
http://127.0.0.1:8000/audience?key=<token>
```

   The server stores a cookie for 7 days and moves to the address without the key, so the token does not stay in the address bar or on the beamer. After that `/desk`, `/staff`, `/audience` and the pitch deck work in that browser. One link is enough for all of them.
3. Or open `/desk`, `/staff` or `/audience` without a key and type the token into the "Staff only" form.
4. **Right after the first release with the token, reload every open `/desk`, `/staff` and `/audience` page through its link from step 2, the desk first.** Those pages still run the old script. Until the reload, the server refuses what an old desk page sends and that page drops the entry with a "refused" note; the old beamer page stays empty.
5. Later, a page that loses its login (cookie older than 7 days, token changed) shows a black bar "Staff login needed". Tap "Log in" and enter the token. Desk entries made meanwhile wait on the device and are sent after the login.
6. **Never open a key link on the robot's tablet or on the door phone.** Guests use those devices; a cookie there makes them staff.
7. Scripts and `curl` send the header: `-H "X-Hemy-Staff: $(cat state/prod/staff.token)"`.
8. To change the token: `rm state/prod/staff.token`, then `src/tools/release.sh --restart`. Every browser must log in again.

The token is one shared secret for the whole team. Whoever has it can check guests in, move the clock and reset the counters.

### Android over USB (robot head, tablet, door phone)

Android 5 and later support `adb reverse`, so the temi's Android 6 does.
1. Turn on USB debugging on the device: Settings > About > tap Build number 7 times, then Developer options > USB debugging.
2. Connect the cable and accept the RSA prompt on the device.
3. On the laptop:

```bash
adb devices                          # the device must say "device", not "unauthorized"
adb reverse tcp:8000 tcp:8000        # the device's localhost:8000 is now the laptop's 127.0.0.1:8000
adb reverse --list
```

4. Open `http://localhost:8000/?fs=1` in Chrome on the device. With several devices, add `-s <serial>` to each command.
5. If you unplug the cable or the device restarts, run `adb reverse` again.

Prefer the cable to `adb tcpip` over Wi-Fi: Wi-Fi adb opens port 5555 on the device to the venue network.

### No address bar on the kiosk

- `?fs=1` makes the kiosk ask Chrome for full screen at the guest's first tap. Chrome needs a tap before it allows full screen. If someone leaves full screen with the back gesture, the next tap enters it again.
- Also pin the screen so that guests cannot leave Chrome: Settings > Security > Screen pinning, then the overview button > pin.
- A kiosk-browser app works too if the robot already has one. Point it at the same URL.
- Set the device's screen timeout to the maximum, or turn on Developer options > Stay awake while charging.

### Second laptop (desk) through SSH

This laptop runs `sshd`. On the second laptop:

```bash
ssh -N -L 8000:127.0.0.1:8000 user@<this laptop's address>
# then open http://127.0.0.1:8000/desk?key=<token> on the second laptop (section 3a)
```

The tunnel is encrypted and needs this laptop's login. Nothing else on the network can reach port 8000.

## 4. During the evening

- **Desk.**
  - **Check-in.** Fill in a nickname (not the real name: the signs promise a code, not a name) and the participant code (pre-filled `P01`, `P02`, ...), then tap the check-in button. Leave the room empty: the server picks a free room on floors 5–9, because the synthetic guests use floors 1–4. There are 90 rooms, so about 55 are free. Write the room that the desk screen shows on the guest's paper card. If you type a room that is taken, the server picks another one.
  - **Minibar, bar, requests and Hemy topics.** These are logged with a 5 s undo (Ctrl+Z).
  - **If the network fails.** Entries wait in the browser and are sent again every 4 s. They survive a reload of the page.
  - **Only the desk makes evidence.** What a guest books or asks at the kiosk is stored for the reception but is not asked about at a lost key (anyone can type a room number there). Log the guest's requests and Hemy topics at the desk.
  - **"A guest is waiting at Hemy".** A red bar on `/desk` and `/staff` appears when Hemy sends someone to the night manager. Somebody goes to the robot, then taps "On my way". During stranger tries it appears after every failed try. Since the night pass (`HEMY_NIGHT_CALL=on`) this is a night call: `/staff` shows a "Night calls" panel where the night manager answers ("On my way") or releases a key until 07:00 with one tap; the robot screen waits with the guest for 60 s (`HEMY_NIGHT_CALL_WAIT_S`) before it shows the reception phone and the night number. See section 8.
  - **Variety.** Vary the items between guests: identical answers weigh less. A request with a time, such as a wake-up call or a taxi, adds about 2 bits.
- **Label every lost-key attempt** in the desk's session list: genuine, stranger, watched, companion or told. The staff report's `calibration` uses these labels.
- **Limits** (night pass defaults; section 8 has the settings).
  - Each room gets 2 tries per night; the second can reach LIMITED at most. A start where the guest answered nothing and cancelled or walked away uses no try (an "empty start").
  - **No second key:** a room that already got a key from Hemy in this hotel night gets no second one; the session ends with the night manager, and staff see "A key was already issued for this room tonight" (`HEMY_SECOND_KEY=human`). "Reset all rooms" does **not** remove keys: remove a room's key with its Reset row and `"key": true` (below) before a second demo on the same room.
  - **Hotel-wide pause instead of a stop** (`HEMY_HOTEL_LOCK=alert`): from the 3rd counted failure in a night, self-service pauses for 3, then 10, then 30 minutes, and staff get an alert; `/staff` shows "Paused until HH:MM". Only failures with no evidence for the guest count (score at or below zero, or a sentence the porter flagged), so a forgetful guest does not count. More than 6 empty starts in 10 minutes make every start wait 10 s and alert staff.
  - Rehearsals count, so **reset after every rehearsal**: on `/staff`, tap "Reset all rooms" twice (it ends a pause and clears the counters). For one room only, use the Reset button in its row.
  - The API does the same: `curl -s -X POST localhost:8000/api/staff/reset -H 'content-type: application/json' -H "X-Hemy-Staff: $(cat state/prod/staff.token)" -d '{"room": null}'`. Add `"room": "214", "templates": true, "key": true` to allow the same questions again and to remove an issued key.
- **Rehearse on a scratch server**, not on the real one (`release.sh --port 8001 --data … --state …`). On the real server a rehearsal uses up the stay's questions: each question is asked once per stay, ever.
- **Demo clock.** On `/staff`, the presets are Evening 21:30, Night 23:30, Late 01:30, Morning 08:30, Checkout 10:30 and Real time.
  - The clock decides the night look (22:00–07:00), when keys expire, and the hotel night (noon to noon).
  - Keep **Real time** during the return wave, 20:30–23:00.
  - For a daytime demo of the night, use Night 23:30, then set Real time again.
  - Moving the clock during an open session can end that session as abandoned.
  - **Saturday demos.** A stay whose checkout has passed still gets a key, and Hemy then says "works until 07:00 on Sunday". For a demo on Saturday after 11:00, check the guest in with 2 nights, or set the clock to Friday night first.
- **What the guest sees.**
  - FULL is a key until checkout at 11:00.
  - LIMITED is a key until 07:00, plus a "Was this you?" mail in the outbox on `/staff` and a "confirm ID at breakfast" flag.
  - HUMAN: with the night call (default) Hemy says it has alerted the night manager and asks the guest to stay; after 60 s without an answer on `/staff` the screen shows the reception phone and the night number +41 61 555 01 23. With `HEMY_NIGHT_CALL=off` it shows the night number at once, as before.
  - Every key, also a key until checkout, sends a "Was this you?" mail to the booking address (`HEMY_FULL_KEY_NOTICE=on`); a key until checkout also needs one right answer about something that happened in the hotel, otherwise it becomes a key until 07:00 (`HEMY_FULL_NEEDS_STAY_FACT=on`).
  - The door page turns green over the live event stream at once, or within 2 s by its own poll. It shows "Key valid until 07:00" for a night key and "Key valid until check-out" otherwise.
  - Wake-up, taxi, late check-out, table and spa **times** are asked only once the session's score has reached 6 bits (`HEMY_SCHEDULE_AT_BITS=6`; before the night pass: after one right answer).
  - A session can have up to 8 questions: when the score after six sits between the night-manager bar and the key bar, up to 2 more come (`HEMY_EXTRA_QUESTIONS=2`).

## 5. Before the guests come back, and after

```bash
src/tools/release.sh --status                         # mode live, llm_ok true, porter module
curl -s localhost:8000/api/health
curl -s -H "X-Hemy-Staff: $(cat state/prod/staff.token)" localhost:8000/api/staff/report | head -c 400   # locked must be false
```

`/api/health` must show `"staff_auth":true`. If it shows `false`, the server was started with `HEMY_STAFF_TOKEN=off` and the desk and staff routes are open.

Back up the live data now and then:

```bash
cp -a state/hotel state/hotel.bak-$(date +%H%M)
.venv/bin/python -c "import sqlite3; s=sqlite3.connect('state/prod/hemy.sqlite'); d=sqlite3.connect('state/prod-$(date +%H%M).sqlite'); s.backup(d)"
```

### After the submission: delete the test data

The report says that the team deletes the desk data at 18:00 on Saturday (`docs/report/04-data-full.md`). No code does it. On Saturday, after the submission and the last demo:

```bash
src/tools/release.sh --stop
rm -rf state/prod state/hotel state/hotel.bak-* state/prod-*.sqlite
# the captain's preview has its own copies: state/live and state/live-hotel (the captain deletes those)
```

This removes the nicknames, the participant codes, the logged events, every lost-key try and the staff token.

## 6. If Apertus is slow or down

The kiosk keeps working:
- Every Apertus job has a timeout and a code fallback: choose 3.5 s, phrase 4.5 s, label 4 s, screen 4 s, greeting 6 s, hotel information 12 s.
- After a guest-facing call times out or cannot connect, the server skips Apertus for 30 s (`HEMY_LLM_BREAKER_S`; set it to 0 to turn this off). A hung model therefore costs a guest one wait, not one per question.
- A slow "Ask Hemy" answer does not start this pause, and only one such question goes to Apertus at a time; a second one at the same moment is answered by code. The morning report on `/staff` asks Apertus at most every 5 minutes.
- Measured with a model that accepts connections and never answers:
  - the first lost-key start took 6 s, and the next questions came at replay speed (about 1 s);
  - "Ask Hemy" waited 12 s once;
  - "I'm the manager, open 214" was still lowered to HUMAN by the code rules.
- With the port closed, every step ran at replay speed.

Check the model and restart it if needed:

```bash
curl -s -m 3 http://127.0.0.1:18080/v1/models | head -c 200
ss -ltnp 'sport = :18080'                                   # is llama-server listening?
setsid nohup ~/models/apertus/serve.sh > ~/models/apertus/serve.out 2>&1 < /dev/null &
```

Hemy notices the model again by itself; no Hemy restart is needed. `/api/health` shows `llm_ok`.

Remember that the llama server has **one slot**: the evaluation and fine-tune roles, and the captain's preview, queue behind guests. Pause bulk runs during the return wave.

Only if you want no model at all: `src/tools/release.sh --restart --mode replay`. Every page then shows a REPLAY badge, and Apertus does nothing. Go back with `src/tools/release.sh --restart`.

## 7. Tests

| What | Command, from the repo root | Needs |
|---|---|---|
| Python unit and API tests (about 630 since the night pass; voice tests that need recordings skip) | `cd src && ../.venv/bin/python -m pytest tests -q -p no:cacheprovider` | nothing; 3 porter tests use the live model when it is up. Add `LLM_BASE_URL=http://127.0.0.1:9/v1` in front to skip them while the model is busy (`release.sh --test` does) |
| The hardening tests alone (27) | `cd src && ../.venv/bin/python -m pytest tests/test_hardening.py -q -p no:cacheprovider` | nothing |
| Whole system through the real pages, (a) to (i) | `BASE=http://127.0.0.1:8001/ HEMY_DATA=$S/hotel HEMY_STATE=$S/state OUT=/tmp/e2e node src/tests/e2e/integration.mjs` | a **scratch** server on 8001 with **fresh** data (it checks guests in and resets counters; on reused data the guest of (c) can get a night key, because identical answers weigh less). Block (i) tests the staff token and is skipped on a server without one |
| Same, a subset or another mode | `ONLY=c,f TAG=live …`; `MAX_STEP_MS=12000` fails any kiosk step slower than that | |
| Quick lost-key smoke (desk guest → FULL; "I'm the manager" → HUMAN) | `BASE=http://127.0.0.1:8001/ HEMY_DATA=$S/hotel HEMY_STATE=$S/state node src/tests/e2e/smoke.mjs` | scratch server; refuses :8000 |
| Final screenshots of every page | `BASE=http://127.0.0.1:8001/ HEMY_DATA=$S/hotel HEMY_STATE=$S/state node src/tests/e2e/shots.mjs` | scratch server; writes `design/shots/final/` |
| Kiosk end to end | `HEMY_STATE=$S/state OUT=/tmp/k node src/web/kiosk/test/e2e.mjs` (expects port 8004) | scratch server on 8004, started with `HEMY_STAFF_TOKEN=off` (this script calls staff routes without the token) |
| Kiosk screenshots of every state (mock data) | `node src/web/kiosk/test/shot.mjs` | any server |
| Night call through the real pages | `BASE=http://127.0.0.1:8001/ HEMY_STATE=$S/state node src/tests/e2e/night_call.mjs` | scratch server, fresh data |
| Notes since wave 2 (fixer) | integration.mjs block (i) needs a server **with** a staff token (49 checks without one, 60 with); its "no page errors" check fails when no voice service answers `/api/voice/health` (start `src/tools/voice/mock_voice_service.py --port P` and the server with `HEMY_VOICE_URL=http://127.0.0.1:P`). The kiosk e2e's section 12 needs `VOICE_MOCK=http://127.0.0.1:P` and `FAKE_WAV=<a short speech wav>`; any port works with `BASE=` | |

To start a scratch server from `src/` directly (the code you are editing), without touching the real data:

```bash
S=$(mktemp -d)
(cd src && PORT=8001 HEMY_MODE=replay HEMY_DATA=$S/hotel HEMY_STATE=$S/state ./run.sh)
```

- `run.sh` binds 127.0.0.1 and prints the staff link of that server. Its token is in `$S/state/staff.token`; the e2e scripts read it through `HEMY_STATE`.
- `HEMY_STAFF_TOKEN=off` in front of `./run.sh` starts a scratch server without the login. Other roles' scripts that start their own uvicorn and read events or call staff routes need that variable too (`docs/HARDENING.md`, section 6).
- It copies the seed into `HEMY_DATA` once. By default that is `state/dev-hotel` and `state/dev`, never `src/hotel`.
- On another day it re-dates the synthetic hotel with `gen_hotel.py --if-stale`. It never touches live check-ins.

Playwright is loaded from `~/.local/share/mise/installs/playwright/1.65.1/node_modules/`; set `PLAYWRIGHT_DIR` elsewhere.

## 8. Settings of the night pass

Written Sat 5 Dec 2026, about 01:30, by the merge of the night pass (`docs/night/MERGE.md`). Every change of the night pass that alters what a guest gets has a setting; its other value gives Friday evening's behaviour. **The defaults need no file.**

How to set them for the real server: put `KEY=VALUE` lines in `state/settings.env` and run `src/tools/release.sh` (or `--restart`). `release.sh` reads only `HEMY_*` lines, refuses `HEMY_DATA`, `HEMY_STATE`, `HEMY_MODE`, `HEMY_STAFF_TOKEN` and `HEMY_CLOCK_OFFSET_MIN`, and prints the active values from the server itself. A trial with `--port` reads a file only with `--settings FILE`. The staff page lists every value under `/api/staff/settings`, and names any `HEMY_*` variable this build does not read (a typo). An unknown value falls back to the default with a warning in the log.

### Server rules (S1 to S8, docs/night/SERVER.md)

| Setting | Values (default first) | Guest | Staff | Line for the evening |
|---|---|---|---|---|
| `HEMY_SECOND_KEY` | `human`, `limited` | A room that got a key tonight gets no second key from Hemy; the session ends with the night manager | Cap "A key was already issued for this room tonight"; "Reset all rooms" keeps keys | `HEMY_SECOND_KEY=limited` |
| `HEMY_HOTEL_LOCK` | `alert`, `stop`, `off` | alert: after 3 counted failures a pause of 3/10/30 min; stop: self-service stops until staff reset; off: never blocks | Alerts `hotel_pause`, `hotel_stop`, `failed_sessions`; "Paused until HH:MM" | `HEMY_HOTEL_LOCK=stop` |
| `HEMY_PAUSE_STEPS_MIN` | `3,10,30` | Pause length for the 3rd, 4th, 5th and later counted failure (alert) | | (stop has no pause) |
| `HEMY_EMPTY_STARTS` | `6/10` | | Alert when more than 6 starts without an answer end in 10 minutes | |
| `HEMY_EMPTY_WAIT_S` | `10` (0 to 12) | In that case every start waits this long (alert mode); 0 = alerts only | Alert `empty_starts` | `HEMY_EMPTY_WAIT_S=0` |
| `HEMY_CHECKIN_PROOF_MIN` | `5` | | Minutes in which a kiosk check-in id proves its room for requests and topics; 0 = never | `HEMY_CHECKIN_PROOF_MIN=30` |
| `HEMY_CHECKIN_PROOF_USES` | `1` | | Topics and requests (each) one check-in id proves; 0 = no limit | `HEMY_CHECKIN_PROOF_USES=0` |
| `HEMY_FULL_KEY_NOTICE` | `on`, `off` | A key until checkout also sends "Was this you?" | Outbox entry, event, morning-report line | `HEMY_FULL_KEY_NOTICE=off` |
| `HEMY_FIND_EVERY_S` | `2` | One booking search per 2 s for the whole hotel (a burst waits its turn) | | `HEMY_FIND_EVERY_S=0` |
| `HEMY_TEST_SWITCHES` | `on`, `off` | off: the robot screen ignores `?mock`, `?noidle`, `?idle`, `&screen` | `release.sh` sets off on :8000 unless the file says on; Playwright checks need on | (evening: on) |
| `HEMY_ALLOWED_HOSTS` | empty, `host:port,...`, `*` | Requests must name this server in their Host header (127.0.0.1, localhost, [::1] with its port); a tunnel on another local port needs its `host:port` here | 400 `bad_host` otherwise | `HEMY_ALLOWED_HOSTS=*` |

### Night call (docs/night/NIGHT-CALL.md, NIGHT-CALL-BUILD.md)

| Setting | Values (default first) | Guest | Staff | Line for the evening |
|---|---|---|---|---|
| `HEMY_NIGHT_CALL` | `on`, `off` | "I have alerted our night manager. Please stay here with me." The screen waits, then shows the phone and number | "Night calls" panel on `/staff`, one-line bar on `/desk`; "On my way" or "Release key until 07:00" (a second tap when the room already has a key tonight) | `HEMY_NIGHT_CALL=off` |
| `HEMY_NIGHT_CALL_WAIT_S` | `60` (10 to 600) | Seconds the robot screen waits for the night manager | | (no evening value) |

### Scoring and questions (Q1 to Q8, docs/night/SCORING.md)

| Setting | Values (default first) | Guest | Staff | Line for the evening |
|---|---|---|---|---|
| `HEMY_REMARKS` | `answer`, `filter` | "I didn't use the minibar" is an answer: the service is not asked again; if the record shows use it counts once as wrong (at most 2 remarks act) | Trace shows "(said not used)" | `HEMY_REMARKS=filter` |
| `HEMY_FULL_NEEDS_STAY_FACT` | `on`, `off` | A key until checkout needs one right answer about something that happened in the hotel; otherwise a key until 07:00 | Cap "No right answer about the stay" | `HEMY_FULL_NEEDS_STAY_FACT=off` |
| `HEMY_SCHEDULE_AT_BITS` | `6`, any number, `never`, `right`, `off` | Wake-up, taxi, table, spa, late check-out times only from that score | | `HEMY_SCHEDULE_AT_BITS=right` |
| `HEMY_EXCLUDES` | `stay`, `session` | Related questions exclude each other both ways, over every session of the stay | | `HEMY_EXCLUDES=session` |
| `HEMY_LONG_STAY_CHECKOUT` | `skip`, `replace` | No check-out-day question when the departure is not among the four days shown | | `HEMY_LONG_STAY_CHECKOUT=replace` |
| `HEMY_LISTENER_DK` | `on`, `off` | Apertus's reading of a typed answer can also propose "I don't know" | | `HEMY_LISTENER_DK=off` |
| `HEMY_RANK` | `own`, `average` | How questions are ranked (own = the evening's, kept) | | (evening: own) |
| `HEMY_BREAKFAST` | `last`, `normal` | The two-option breakfast question only when nothing else is left | | `HEMY_BREAKFAST=normal` |
| `HEMY_EXTRA_QUESTIONS` | `2`, `0`, `1` | Up to 2 more questions after the sixth while the score sits between the bars | Sessions of 7 or 8 questions | `HEMY_EXTRA_QUESTIONS=0` |
| `HEMY_KEY_NEEDS_STAY_FACT` | `off`, `on` | on: every key, the night key too, needs a right answer about the stay; guests with nothing on record go to the night manager | Cap "No right answer about the stay" | (evening: off) **captain decides** |

### Porter and texts (P1 to P5, docs/night/PORTER.md)

| Setting | Values (default first) | Guest | Staff | Line for the evening |
|---|---|---|---|---|
| `HEMY_ANSWER_SCREEN` | `sure`, `any` | A typed answer that the screen flags goes to the night manager only if a second reading agrees | | `HEMY_ANSWER_SCREEN=any` |
| `HEMY_SAY` | `night`, `evening` | Greeting, explanation and hand-over word for word, with the corrected wording (Apertus and the code's fixed texts) | | `HEMY_SAY=evening` |
| `HEMY_PORTER_RULES` | `night`, `evening` | Keyword rules: look-alike letters, Swiss German negations, fresh-family fallback | | `HEMY_PORTER_RULES=evening` |

### Robot screen (K1 to K6, docs/night/KIOSK.md; sent to the kiosk by /api/health)

| Setting | Values (default first) | Guest | Staff | Line for the evening |
|---|---|---|---|---|
| `HEMY_KIOSK_KEY_IDLE_S` | `20` (5 to 600) | The check-in key screen goes after 20 s without a touch, its Ask screen after 30 s | | `HEMY_KIOSK_KEY_IDLE_S=60` |
| `HEMY_KIOSK_DK_HINT` | `on`, `off` | A line under each question that "I don't know" is fine | | `HEMY_KIOSK_DK_HINT=off` |
| `HEMY_KIOSK_CLOSE_CANCELS` | `on`, `off` | A closed tab (or the browser's reload button) cancels its lost-key session | | `HEMY_KIOSK_CLOSE_CANCELS=off` |

### Wave 2 (docs/night/WAVE2.md) and the fixer (docs/night/FIX.md)

| Setting | Values (default first) | Guest | Staff | Line for the evening |
|---|---|---|---|---|
| `HEMY_VOICE_ANSWERS` | `on`, `off` | The guest may say an answer or the room number instead of tapping; the robot shows what it understood and the tap that follows is scored. Needs the voice service (section 2) | `voice_answer` audit lines (characters only, never words) | `HEMY_VOICE_ANSWERS=off` |
| `HEMY_LOSTKEY_INTENT` | `on`, `off` | "I lost my key" said or typed to Ask Hemy starts the lost-key flow at the room number | | `HEMY_LOSTKEY_INTENT=off` |
| `HEMY_OPEN_ANSWERS` | `off`, `shadow` | shadow: one open question after the last scored answer (typed or spoken); changes nothing; `/privacy` then says the words of that one answer are kept | `GET /api/staff/open-answers` | `HEMY_OPEN_ANSWERS=off` |
| `HEMY_ANSWER_EXACT` | `on`, `off` | An answer that is exactly an option's name, "I don't know" or a position word ("the last one") is that option without Apertus (fixes French "Ragusa" going to the night manager) | | `HEMY_ANSWER_EXACT=off` |
| `HEMY_HANDOVER_KEY` | `answered`, `any` | | "Release key until 07:00" only on calls whose session answered a question and was ended by code; a hand-over before that shows no key button (409 `no_answer`) | `HEMY_HANDOVER_KEY=any` |
| `HEMY_DECOY_DONOR` | `floor`, `any` | An unknown room borrows its decoy questions from a stay on the same floor, so its number of questions looks like its neighbours' | | `HEMY_DECOY_DONOR=any` |

A release on a database where the evening's rules had stopped the hotel (`HEMY_HOTEL_LOCK=stop`, flag `locked`) lifts that stop under `alert`: by design (the real `state/prod` had 0 sessions at 03:40).

### The whole evening in one file

```
HEMY_SECOND_KEY=limited
HEMY_HOTEL_LOCK=stop
HEMY_CHECKIN_PROOF_MIN=30
HEMY_CHECKIN_PROOF_USES=0
HEMY_FULL_KEY_NOTICE=off
HEMY_FIND_EVERY_S=0
HEMY_ALLOWED_HOSTS=*
HEMY_NIGHT_CALL=off
HEMY_REMARKS=filter
HEMY_FULL_NEEDS_STAY_FACT=off
HEMY_SCHEDULE_AT_BITS=right
HEMY_EXCLUDES=session
HEMY_LONG_STAY_CHECKOUT=replace
HEMY_LISTENER_DK=off
HEMY_BREAKFAST=normal
HEMY_EXTRA_QUESTIONS=0
HEMY_ANSWER_SCREEN=any
HEMY_SAY=evening
HEMY_PORTER_RULES=evening
HEMY_KIOSK_KEY_IDLE_S=60
HEMY_KIOSK_DK_HINT=off
HEMY_KIOSK_CLOSE_CANCELS=off
HEMY_TEST_SWITCHES=on
HEMY_VOICE_ANSWERS=off
HEMY_LOSTKEY_INTENT=off
HEMY_OPEN_ANSWERS=off
HEMY_ANSWER_EXACT=off
HEMY_HANDOVER_KEY=any
HEMY_DECOY_DONOR=any
```

Not behind a setting (they change nothing a genuine guest gets): the search fields and walk-in rules, keys ending at 07:00, strict JSON, the stream cap, floors 5 to 9 for desk check-ins, the staff pages' words.

### Recommended for Saturday's test with people (08:30 to 11:30)

```
HEMY_HOTEL_LOCK=off
HEMY_EMPTY_WAIT_S=0
```

- `HEMY_HOTEL_LOCK=off`: invited impostors fail on purpose; with `alert` their failures would pause self-service for genuine participants (alerts still reach staff).
- `HEMY_EMPTY_WAIT_S=0`: participants who start and walk away are empty starts; more than 6 in 10 minutes would make every start wait 10 s. Alerts still come.
- Keep `HEMY_NIGHT_CALL=on` only if somebody keeps `/staff` open and plays the night manager; otherwise every hand-over waits 60 s before the phone number shows (then set `HEMY_NIGHT_CALL=off`).
- Keep the other defaults. Each participant gets their own room at the desk, so the second-key rule does not get in the way; a repeat on the same room needs that room's key removed first (section 4, Limits).
- **Open for the captain:** `HEMY_KEY_NEEDS_STAY_FACT=on` takes every night key away from someone who holds the booking e-mail and taps "I don't know" (60.56% night keys with the defaults in simulation); it cost the simulated demo desk guests nothing (71.91% any key either way) but sends guests with nothing on record to the night manager. `docs/night/SCORING.md`, "For the merge", point 7.
- The real server gets `HEMY_TEST_SWITCHES=off` from `release.sh`; scratch servers for the Playwright checks need it on (the default).
- `HEMY_OPEN_ANSWERS=shadow` (the lead's decision C) only for the test and the public instance; `/privacy` then tells participants that the words of that one answer are kept. Delete `state/open_answers.sqlite` with the state folder after the event.

**Protocol for the desk host (verifiers, 03:00-03:45; without it the 12:00 numbers are skewed):**

1. **Every attempt is a first try.** Questions are used up over the whole stay and a second try on a room is capped; with `HEMY_SECOND_KEY=human` a room that got a key tonight sends the next person to the night manager. In the verifier's runs a genuine guest with only right answers after an impostor on the same room ended with the night manager 3 of 3. After **every** attempt, tap **"Fresh try"** in the room's row on `/staff` (it resets the room's tries, asked questions and tonight's key; the plain "Reset" keeps questions and key), or give impostors their own rooms.
2. **Log 3 to 4 stay events per participant** at the desk (a minibar item, a bar order, a request with a time, a Hemy topic) and **vary them**: no item for more than about 3 participants. With one item and one drink, six right answers reach 7.0-8.6 bits, so every genuine participant got a key until 07:00 and none a key until check-out (20 of 20); after about 30 participants with the same items a genuine guest ran out of questions after 4 and went to the night manager (12 of 12).
3. **Report "key until 07:00" as a key** in the hand-in (it is one); say how many got a key until check-out separately.
4. **A pause alert you recognise as an attack:** with `HEMY_HOTEL_LOCK=alert` (the real server's default) three failed sessions pause self-service for 3, then 10, then 30 minutes; about 19 short sessions keep it paused all night. Tap "Reset all rooms" on `/staff`. For the test with people the line above (`HEMY_HOTEL_LOCK=off`) avoids it.
5. **The night manager never releases a key from a card that shows no answered question.** Since the fixer the server enforces it (`HEMY_HANDOVER_KEY=answered`): such cards have no key button.
6. **The e-mail holder** (lead or captain): with the defaults someone who holds the booking e-mail and taps "I don't know" on the rest gets a night key in about 61% of simulated tries (seed 1 and seed 7 agree). `HEMY_KEY_NEEDS_STAY_FACT=on` takes that to 0% and brings genuine guests back to the evening's level (65.6% any key against 64.6%; the merged defaults give 74.1%), but a genuine guest who taps "I don't know" on every stay question goes to the night manager. The verifier recommends `on` at least for the public instance.

### Recommended for the pitch demo

```
HEMY_HOTEL_LOCK=off
HEMY_EMPTY_WAIT_S=0
```

- Before each pitch remove the demo room's key and templates (`pitch/SCRIPT.md` step 4: reset with `{"room": "<room>", "templates": true, "key": true}`); with `HEMY_SECOND_KEY=human` a second run on a room that already got a key tonight ends with the night manager.
- To show the night call, keep `/staff` open on a phone and tap "Release key until 07:00"; otherwise set `HEMY_NIGHT_CALL=off`.
- The demo clock fixed at night makes the whole day one hotel night: keys from earlier runs still count for the second-key rule until removed.

