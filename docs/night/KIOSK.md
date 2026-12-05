# Kiosk: night fix pass (the robot screen)

Role: kiosk. Fri 4 Dec 2026; first test log 22:38, these notes finished 23:28 CET (times from `date` and file times). Nothing committed.

Files changed (all mine, all under `src/web/kiosk/`; `src/web/shared/tokens.css` is unchanged):

| File | Lines changed against the evening copy (`diff`, added plus removed) |
|---|---|
| `kiosk.js` | about 330 |
| `strings.js` | about 95 |
| `mock.js` | about 65 |
| `kiosk.css` | 34 (one block at the end) |
| `character-preview.html` | 5 |
| `test/e2e.mjs` | about 500 (sections 7 to 10 are new; every section can be skipped with `SKIP=`) |
| `test/shot.mjs` | 12 |

The evening copy, to compare against or to restore: `/tmp/claude-1000/s/965696757333/scratchpad/night/base-src/web/kiosk/`. Copying that folder back over `src/web/kiosk/` restores this evening's kiosk exactly.

Scratch servers, data, logs and screenshots: `/tmp/claude-1000/s/965696757333/scratchpad/night/kiosk/` (`start.sh`, `stop.sh`, `logs/`, `shots/`). Test servers ran on 8073 (the evening's Python, copied) and 8074 (first the evening copy of kiosk and Python for the "before" runs, then from 23:14 the main tree's Python with the new kiosk on fresh scratch data), all in replay mode, with scratch data and state and `HEMY_STAFF_TOKEN=off`. No live model calls were made.

## Settings

The kiosk has no settings of its own; it reads them from `GET /api/health`. A field that is missing means the default, so the kiosk works against tonight's server and against the server agents' new one.

| Field in /api/health | Server setting | Default (field missing) | The other value |
|---|---|---|---|
| `test_switches` | `HEMY_TEST_SWITCHES` (already in `config.py`) | switches on, as before | `false`: `?mock`, `?noidle`, `?idle`, `&screen` and `window.__hemy` are ignored. No health answer at boot (3 tries): switches off. |
| `night_call` | `HEMY_NIGHT_CALL` (NIGHT-CALL.md) | off: this evening's hand-over screen, with the K3 wording | `true` and a `help` field in the answer: the night-call screen (K4). |
| `kiosk_key_idle_s` | not there yet (request below) | 20 s on the check-in key screen, 30 s on the Ask screen opened from it | 60 or more: the evening's 60 s and 90 s. Any value 5 to 600 sets the key screen's time. |
| `kiosk_dk_hint` | not there yet (request below) | the "I don't know" line under every question | `false`: no line, as this evening. |
| `kiosk_close_cancels` | not there yet (request below) | a closed tab cancels its open lost-key session | `false`: no cancel on close, as this evening (the session then ends after 180 s, ABANDON_AFTER_S). |

The wait for the night manager comes from the server's answer (`wait_s`, `HEMY_NIGHT_CALL_WAIT_S`, default 60); the kiosk clamps it to 10 to 600 s.

Constants (not settings): the call screen asks every 2 s; 3 failed polls in a row give the fallback; while it waits, the screen does not go back to the start for wait_s + 30 s; after a change of state the guest has the whole idle time (60 s) to read it.

The wording (K3) and the character hooks (K5) are corrections, not alternatives, and have no switch. To undo them, copy the evening folder back (above).

## K1: the check-in id

**What was wrong.** After a check-in, the kiosk keeps the check-in id (`cid`) in `st.ci`. The id is the only proof the kiosk has that a room is the guest's own: `/api/assistant/ask` and `/api/assistant/request` send it as `cid` with `via: "checkin"`. In the evening copy:
- the key screen stayed for 60 s without a touch (it is not in `FLOW`), and the Ask screen opened from it ("Ask Hemy something") for 90 s;
- every question and every request from that Ask screen carried the id, however many there were;
- the id was wiped only by `goAttract()`.

So the next person at the kiosk, within a minute, could tap "Ask Hemy something" on the previous guest's key screen and send questions and requests (taxi, late check-out, wake-up call) with that guest's proof of room.

Reproduced against the evening kiosk (port 8074 serving the evening copy, evening Python): e2e section 7 (`logs/e2e-before-evening-kiosk.log`): the key screen was still there after 34 s and still held the id; `scripts/before.mjs`: three questions in a row from the key screen's Ask screen all carried the id (`via: checkin` three times).

**Change** (`kiosk.js`):
- `forgetOnLeave(prev, next)`, called by `show()`: leaving the key screen or the Ask screen forgets the id. From the key screen to the Ask screen (check-in context) only `{cid, used: {}}` goes along.
- `proof(a, kind)`: the id goes with the first question (`ask`) and the first request (`request`) only, as the screen's own title says ("Ask me one thing."). After that, `cid: null, via: "lobby"`.
- `idleLimit()`: the key screen returns to the start after 20 s without a touch, the Ask screen in check-in context after 30 s (counted from Hemy's answer, not from the tap that asked).
- `goAttract()` also clears the night call (K4).

**Setting.** `kiosk_key_idle_s` in /api/health (not in the server yet, see Requests). Missing: 20 s and 30 s. 60 or more: 60 s and 90 s, the evening's behaviour. The single-use id and the forgetting on leave have no switch: they are what K1 asks for.

**Test.** `test/e2e.mjs` section 7 (real backend, two walk-in check-ins, the real idle limits, every request recorded) and section 8 (g) (the mock, for the request).

| Check | Before (evening kiosk) | After |
|---|---|---|
| Key screen untouched, back to the start | 60 s (still there at 34 s) | 20.9 to 21.5 s (four runs) |
| Ask screen (from the key screen) untouched | 90 s | 30.5 to 31.5 s (four runs) |
| Questions from the key screen's Ask | 3 of 3 carry the id | 1st carries it, 2nd: no id, `via: lobby` |
| Second request (mock) | carries the id | no id |
| Requests of the next person containing the previous id | possible within 60 s / 90 s | 0 of all requests after each wipe |

**What a guest notices.** The key screen goes back to the start after 20 s without a touch (any touch starts the 20 s again). A guest who reads the Wi-Fi password slowly without touching loses the screen sooner than before. The Ask screen after a check-in closes 30 s after Hemy's last answer. A second question there is answered like a lobby question. **The desk host** sees only the first question and the first request from a check-in marked "via checkin"; later ones arrive as lobby requests.

## K2: test switches

**What was wrong.** `?mock=1`, `?noidle=1`, `?idle=N`, `&screen=` and `window.__hemy` worked on the live page. Anyone who can change the address could switch the idle return off (INPUTS section 5).

**Change** (`kiosk.js`): `boot()` asks `/api/health` first (`firstHealth()`, 3 tries). `SWITCHES` is true when the answer has no `test_switches` field or says `true`; it is false when the field is `false` or when no answer came. `MOCK`, `IDLE_TEST`, `?noidle` (in `startIdle()`) and `window.__hemy` depend on it. The idle loop is now started in `boot()` (it was installed when the module loaded).

**Setting.** `test_switches` (server: `HEMY_TEST_SWITCHES`, already in `config.py`, default on). Field missing or true: as before.

**Test.** `test/e2e.mjs` section 9 rewrites the health answer in the browser: false (no mock badge, no jump, no `window.__hemy`, `?idle=3` ignored: home still there after 6 s), true (switches work), no answer at all (no switches, the start screen still comes). Also against the real main-tree server on 8074 with `HEMY_TEST_SWITCHES=off` (`scripts/k2real.mjs`, screenshot `shots/k2-real-switches-off.png`): PASS.

| | Before | After |
|---|---|---|
| `?mock=1&screen=…` with `test_switches: false` | mock badge, jump done, `window.__hemy` present (`scripts/before.mjs`) | ignored, the start screen |
| `?idle=3` with `test_switches: false` | home goes after 3 s | home stays (the real 60 s) |
| `window.__hemy` with `test_switches: false` | present | undefined |

**What a guest notices.** Nothing. **The desk host / integrator:** the release must keep `HEMY_TEST_SWITCHES` on for any server the Playwright checks run against, or they lose `window.__hemy`.

## K3: words

**What was wrong** (read in all four languages, `strings.js`):
- The hand-over screen said "Someone is on duty all night" (de "Die ganze Nacht ist jemand im Dienst"). Not true: the night manager is on call.
- The night-manager button said "Talk to the night manager" (de "Mit der Nachtleitung sprechen"): it suggests a voice link the robot does not have (NIGHT-CALL.md).
- German: "Sind das Sie?", "Tippen Sie die Nummer an Ihrer Tür.", "dann helfe ich." (no object), "an die E-Mail" (the address is meant), German quotes „…“ (Swiss use «…»), "Änderung?", "Später Check-out" (not German), "Zum Frühstück fragen", "Das ist Routine, wenn ich allein nicht sicher sein kann."
- French: "naissance le {date}", "C'est la routine quand je ne peux pas être sûr seul.", "Garder mes bagages", "Réserver une place" (a place for what; Swiss French says "place de parc").
- Italian: informal imperatives on buttons ("Chiedi", "Torna alle risposte", "Torna all'inizio", "No, mostra le risposte") among infinitives elsewhere; "nascita il {date}".
- No line on the question screen asked the guest to tap "I don't know" rather than guess.

The night manager is one name per language everywhere in the kiosk: night manager, Nachtleitung, responsable de nuit, responsabile notturno. The kiosk never names the assistant (Apertus is "the AI"); "die KI-Assistenz" and "Nachtmanager" are in other agents' files (Requests).

**Change** (`strings.js`): the corrections above; new `dkHint` (four languages); the hand-over row "Please call: The night manager is on call. Please use the phone at the reception." replaces "Meanwhile: … on duty all night"; `talkManager` is "Alert the night manager" / "Nachtleitung benachrichtigen" / "Prévenir le responsable de nuit" / "Avvisare il responsabile notturno". `kiosk.js` puts `dkHint` under every question (the same line whatever was answered, so it tells nothing about an answer). `kiosk.css`: `.dk-hint`.

A check over all 247 entries: four non-empty languages each (the day and month tables apart), no ß, no "du/dein", no "tu/ton", no informal Italian imperative left, no "Nachtmanager", no "on duty".

**Setting.** `kiosk_dk_hint` (Requests): `false` hides the line. The word fixes have no switch.

**Test.** Section 3 (no "on duty all night" on the hand-over), section 8 (f) (no night call: "on call", the number, no "on duty all night"), 8 (h) (the hint line), 8 (c) (no "video", "sees you", "talk to", "speak with" on the call screen). Screenshots: `lk-q1`, `lk-retry`, `lk-human` in en/de (and fr/it for `lk-q1`, `lk-human`).

**What a guest notices.** One grey line under each question: "Not sure? Tap "I don't know" rather than guess." The hand-over screen no longer promises someone on duty. The button says "Alert the night manager".

## K4: the night-manager screen (NIGHT-CALL.md, "Robot screen")

**What was wrong.** A guest sent to the night manager was told to phone a number (their phone is usually in the room) and that someone was on duty all night.

**Change** (`kiosk.js`; `strings.js`; `kiosk.css`; `mock.js`):
- `toNightManager(res, why, sid)` replaces the direct `show('lk-human')`. When `health.night_call === true` and the result carries `help`, the call screen. When the guest tapped the button (`guest_asked`) or a call failed (`error`), the kiosk posts `/api/lostkey/handover` and shows the waiting screen at once; when the answer brings `help`, it polls that call; when it brings no `help` (the flood limit refused it) or fails, the fallback. Without `night_call`: this evening's screen with the K3 wording. The screen name stays `lk-human` (the integrator's tests use it).
- `callScreen()`: one calm screen. Title "The night manager will help you." Lead "Please stay here with me. This is routine when I can't be sure on my own." One status line with a beacon (a dot and a ring that grows and fades: transform and opacity only; still under reduced motion): "I have alerted the night manager." → "The night manager has your request." Only the status line changes at "seen".
- `pollCall()` asks `GET /api/lostkey/call/<id>` every 2 s while the screen is shown. `key` → the key screen (`lk-key` with `released: true`): "The night manager has released your key. It works until 07:00." with the night key's rows (key until 07:00, the "Was this you?" message, ID at the desk in the morning). `coming` → "The night manager is on the way. Please take a seat in the lobby." No decision after `wait_s`, or 3 failed polls in a row → the fallback: "Please call the night manager from the phone at the reception.", "Your request stays open.", and the night number. The poll goes on in the fallback and after "coming" (a late decision still reaches the guest, and the staff page sees the guest present); leaving the screen stops it and forgets the call id.
- What the screen shows and when depends only on the night manager's action: the same screen for every reason, no reason in any text.
- No idle return while it waits (wait_s + 30 s); after "coming", the key or the fallback the normal idle return applies, counted from the change. "Back to start" is always there.
- Hemy: attentive (`listen`) while waiting, a nod at "seen", glad (`happy`, then `point` at the card) for the key, `happy` then `reassure` for "coming", `reassure` in the fallback. Never sad.
- `deskHelp()` at night goes the same way (it sent the guest to the night manager before too).
- `mock.js`: health has `night_call: true` (`&nocall=1`: false), every HUMAN result and every hand-over carries `help`, `GET /api/lostkey/call/<id>` plays the night manager (`&call=key|coming|seen|none|fail`, `&callat=MS`, `&wait=S`); jumps `lk-call`, `lk-call-seen`, `lk-call-coming`, `lk-call-fallback`, `lk-call-key`; `window.__hemyMock` (calls, request log).

**Setting.** `night_call` (server `HEMY_NIGHT_CALL`, default on per NIGHT-CALL.md; missing in tonight's server, so this evening's screen). `wait_s` from the server.

**Test.** Section 8 (a) to (f) on the mock: button → calling → seen → key released (the key screen, 07:00, the morning note; the poll stops); "coming" (Hemy reassures); nobody answers (wait 10 s: no idle return at `?idle=3` while waiting, the fallback at about 10 s, then the idle return; Hemy never sad); 3 failed polls → fallback; "Back to start" stops the poll; no night call → the evening screen. Section 3 accepts either screen against the real server. Not tested against the real night-call routes: the server agents had not added them by 23:26 (see "Not done").

| | Before | After (mock) |
|---|---|---|
| The guest is told | "please call +41…", "on duty all night" | "I have alerted the night manager", stay here |
| Key released by the night manager | not possible | key screen within 2 s of the release |
| Nobody answers | (no waiting) | fallback 9.8 to 10.0 s after the screen came, with wait_s = 10 |
| Leaving | | poll stops at once (polls unchanged over 4.5 s) |

Screenshots: every state (`lk-call`, `lk-call-seen`, `lk-call-coming`, `lk-call-fallback`, `lk-call-key`) by day and at night, en and de, 1920x1200 and 1280x800; fr and it at night. The night shots are calm: dark ground, one cream dot, no red on the right half.

**What a guest notices.** They stay at Hemy and watch one line change; then a key, or "on the way", or after a minute the phone at the reception and the number. **The desk host / night manager** gets the call on the staff page (core A's work); the robot asks every 2 s, which is how the staff page knows the guest is still there.

## K5: character hooks (INPUTS section 4)

| Hook | Change | Test |
|---|---|---|
| Talking mouth left on after a screen change | `show()` ends it: `setSpeaking(false)`, `talk` → `listen` | 8 (g): talking at the answer, not after "Back" |
| Awake when night falls on the attract screen | `applyTime()` sets `sleep`/`idle` on attract; `syncClock()` redraws attract when the time flips (night greeting) | 8: mock clock from 21:59:20, after the 60 s sync: `sleep`, night colours |
| Empathy face replaced at once (`deskHelp`) | by day `sad` for 1.6 s, then `reassure`; at night the night-manager screen (never sad) | 8 (k): `sad` in at least 8 of 30 samples 100 ms apart, then `reassure`; 8 (c) for the night |
| Preview lists | `happy` moved to the one-shots, `point-right` added (as in `character.json`) | `character-preview.html` read against `character.json` |
| `confused` after an unreadable typed answer | dropped: the same gesture for every typed answer | 8 (h): plays were `nod` only |
| Wink | the breakfast screen winks 0.9 s after it opens ("see you at breakfast"); never in the lost-key flow | 8 (i) |

**What a guest notices.** Hemy stops moving its mouth when the screen changes, sleeps at night on the start screen, winks on the breakfast screen.

## K6: a closed tab, and the privacy notice on the kiosk

**What was wrong.** (1) A closed tab left its lost-key session open until the server's 180 s abandon time. (2) The notice screen pointed to `/privacy` on another device, or (on a local address, as on the robot) to the reception.

**Change.**
- `kiosk.js`: on `pagehide` (not from the back-forward cache) an open lost-key session is cancelled with `navigator.sendBeacon` (`fetch` with `keepalive` as the fallback) and the saved session is dropped. A reload by keyboard (F5, Ctrl+R, Cmd+R) is excluded, so `resumeLostKey()` still works for it. `kiosk.css`: `overscroll-behavior: none` on html and body (no pull-to-refresh). The trade-off: any other reload (a browser's reload button) cannot be told apart from a close; it cancels too and the guest starts again. Nobody can tell the difference at `pagehide` (tested: `visibilityState` is "visible" in all three cases).
- `openPrivacy()`: a "Privacy notice" button on the notice screen opens the notice over the whole screen in the guest's language: what Hemy may ask about, who decides (fixed software decides, Apertus words the questions and reads typed answers, cannot issue a key), never kept, what staff see, a person instead (by day the reception, at night the night manager, on call, with the number). Fixed strings, a summary of `/privacy` that claims nothing the code does not do. Back closes it; Hemy steps aside while it is open. It fits without scrolling in four languages at both sizes.

**Setting.** `kiosk_close_cancels` (Requests): `false` gives the evening's behaviour. The privacy button has no switch (it only adds a way to read the notice).

**Test.** Section 10 (real backend): closing the tab → CANCELLED at once; F5 then reload → the same session resumes, not cancelled; a reload without a key → CANCELLED, the start screen. Section 8 (j): the notice in en/de/fr/it at 1280x800 and 1920x1200 (fits, 5 rows, the number, `lang` set, Hemy hidden then back). Section 1 checks the button on the real check-in.

| | Before (evening kiosk) | After |
|---|---|---|
| Tab closed during a lost-key session | still `active` 2.5 s after the close (`scripts/before.mjs`), ends at the 180 s abandon | `CANCELLED` within 1.5 s |
| Privacy notice on the robot | "at the reception" | readable on the kiosk, 4 languages |

**What a guest notices.** A "Privacy notice" button on the notice screen. **The desk host** sees an abandoned session as cancelled at once, not after 3 minutes.

## Also fixed

- `mock.js`: the "type my answer" and "tell Hemy something else" jumps waited 700 ms, but a new question is locked for 720 ms, so the sheet never opened and the sweep quietly shot the plain question (INPUTS section 2, finding 4). They wait 1000 ms now, and `shot.mjs` reports a shot whose sheet (or call state, privacy sheet) is missing. Before: `shots/before/lk-type-*` (the old kiosk) report "missing on this shot: .sheet"; after: no issue.
- `mock.js`: `&at=HH:MM:SS` gives a running clock (for the night-fall test); `&at=HH:MM` is unchanged.
- `test/e2e.mjs`, section 2 (room 104 with true answers) failed twice tonight: HUMAN with five right answers and a wrong `party`. Cause: the test clicked the option by `hasText`, which matches a part of the label, so "1 adult" also matched "1 adult, 1 child" when that came first. It clicks the exact label now (also in the leak check), and the true-answer lookup waits until the server's saved state holds the question on screen. A test fault, not a kiosk fault. Every section can be skipped with `SKIP=1,2,…`.
- `kiosk.js`: the night number in the privacy notice broke across two lines in French at 1920 ("…01 / 23"); its spaces are no-break spaces now.

## Test results

Run with `date` stamps in `logs/`. Commands (scratch server on 8073: evening Python, the kiosk from the main tree):

    BASE=http://127.0.0.1:8073/ HEMY_STATE=<scratch>/state1 HEMY_STAFF_TOKEN=off node src/web/kiosk/test/e2e.mjs
    BASE=http://127.0.0.1:8073/ VPS=1920x1200,1280x800 TIMES=day,night LANGS=en,de SCREENS=… node src/web/kiosk/test/shot.mjs <dir>

**`src/web/kiosk/test/e2e.mjs`, final run 23:21 to 23:26 on 8073: 59 passed, 0 failed** (`logs/e2e-full4.log`). Sections 1 to 6 are the evening's checks (check-in, lost key with true answers, "I don't know", hand-over, leak checks, book, breakfast, check-out, idle); 7 to 10 are new (K1 on the real backend, the mock checks for K1/K3/K4/K5/K6, K2, K6 on the real backend).

Earlier runs tonight, for the record:
- Baseline at the start (ended 22:38): 18 passed, 2 failed; both failures came from my `strings.js` being saved mid-run (`SyntaxError`), not from the evening kiosk (`logs/e2e-baseline.log`).
- Sections 1 and 7 against the evening kiosk on 8074 (`logs/e2e-before-evening-kiosk.log`): K1 fails (the key screen still there after 34 s, the id kept). This is the "before" of K1.
- `e2e-full1` (ended 23:13): 58 passed, 1 failed (room 104, the test's partial-label click, see "Also fixed"). `e2e-full2`: stopped by me mid-run to pick up the test fix; its two extra failures (Ask screen "0.5 s", "Target page closed") are from that stop (Playwright closes the browser on SIGTERM). `e2e-full3`: 58 passed, 1 failed (the privacy test looked for the number with plain spaces after I made them no-break; test adjusted). `e2e-full4`: 59 passed, 0 failed.

**The integrator's test** (`src/tests/e2e/integration.mjs`, not mine, run read-only) with `ONLY=a,b,e,f` against 8074 (the main tree's Python, the new kiosk, fresh scratch data, replay): 20 passed, 0 failed (`logs/integration-8074.log`): booked and walk-in check-in through the new notice screen, the HUMAN screen of an unknown room identical to a known room's (timings within 250/400 ms), the porter's "I'm the manager" case. Sections c, d, g, h, i were not run (they need fresh data per run or a server with a token; they do not touch what I changed beyond the screens above).

**pytest** (`src/tests`, no Python changed by me): 228 passed, 9 skipped (`logs/pytest1.log`).

**`test/shot.mjs`**: 112 shots (en, de) + 28 (fr, it) + 16 (privacy notice, four languages, after the no-break fix): "no automatic issues found" each time (overlap, overflow, cut text, missing sheet or call state).

Both scratch servers were stopped by PID at 23:27 (8073: 2001147, 8074: 2045965) and the ports confirmed free. The real server (8000), the captain's preview (8080) and the model server (18080) were not touched and are still listening.

## Screenshots

`/tmp/claude-1000/s/965696757333/scratchpad/night/kiosk/shots/`:
- `final/`: every changed screen (`lk-call`, `lk-call-seen`, `lk-call-coming`, `lk-call-fallback`, `lk-call-key`, `lk-human`, `desk-help`, `ci-notice`, `ci-privacy`, `lk-q1`, `lk-retry`, `lk-type`, `lk-say`, `breakfast`) at 1920x1200 and 1280x800, day and night, en and de; fr and it at night for the call states, the privacy notice, `lk-q1` and `lk-human`. The privacy notice also by day in fr and it, both sizes (144 files).
- `before/`: the evening kiosk (`lk-human`, `lk-q1`, `ci-notice`, `lk-type`) at 1280x800, night, en and de. Its `lk-type` shots show no sheet (finding 4).
- `k2-real-switches-off.png`: the real main-tree server with `HEMY_TEST_SWITCHES=off`, opened with `?mock=1&screen=lk-call`: the start screen, no mock badge.

Looked at by me (Read): the call states in en and de, day and night, both sizes; the privacy notice (en, de, 1280 and 1920); the question screen with the hint line (en, de, fr); the old hand-over screen with the new row; the released key; desk-help; the notice screen with its new button. Seen and fixed on the way: the German hint line broke before its last word ("raten."), now shorter; the first beacon was red at night (it read like a recording light), now the text colour; the privacy sheet left the screen under it visible to the layout check, now hidden.

## Not done, and why

- **The night call against the real server.** The server agents had not added `night_call`, the `help` field or `GET /api/lostkey/call/<id>` to the main tree by 23:26 (grep of `src/hemy/*.py`). The kiosk is tested on the mock layer, which follows NIGHT-CALL.md to the letter. `scripts/k4real.mjs` is ready: it walks a lost key to the hand-over, checks that the kiosk polls the real route, and drives "coming" and "key" through `POST /api/staff/call/<id>`. Run it on a scratch server with the new Python: `node scripts/k4real.mjs http://127.0.0.1:PORT/`.
- **`kiosk_key_idle_s`, `kiosk_dk_hint`, `kiosk_close_cancels`** are read by the kiosk but not sent by the server (Requests). Until then their defaults hold (the new behaviour); the evening behaviour is reachable only by copying the evening kiosk back.
- **A reload by the browser's own button** cannot be told from a closed tab, so it now cancels the guest's lost-key session (they start again). A reload by F5 or Ctrl+R keeps it. The robot has no address bar or reload button; pull-to-refresh is off.
- **K5 "sleep when night falls" by the real clock** is tested with the mock's running clock; the attract screen is redrawn at the next clock sync (every 60 s), so Hemy falls asleep up to a minute after 22:00.
- **Not measured on the temi itself** (Android WebView): the beacon animation and the privacy sheet were checked in headless Chromium only.
- **Italian and French** were checked by me as a careful reader, not by a native speaker.

## Requests

For other agents' files (not edited by me):

1. **Core A, `src/hemy/config.py` and `/api/health` in `src/hemy/api.py`**: add three optional fields, read by the kiosk (a missing field keeps tonight's new behaviour):
   - `"kiosk_key_idle_s": <int>` from `HEMY_KIOSK_KEY_IDLE_S`, default 20. 60 gives the evening's 60 s key screen and 90 s Ask screen.
   - `"kiosk_dk_hint": true|false` from `HEMY_KIOSK_DK_HINT=on|off`, default on.
   - `"kiosk_close_cancels": true|false` from `HEMY_KIOSK_CLOSE_CANCELS=on|off`, default on.
   And, as NIGHT-CALL.md says: `"night_call": true|false`. The kiosk shows the call screen only when it is `true` and the answer has `help`.
2. **Core A, `src/hemy/i18n.py` line 45** (`greet`, de): "ich bin Hemy, die KI-Assistenz des Hotels" → "ich bin Hemy, der KI-Assistent des Hotels" (one name for the assistant).
3. **Core A, `src/hemy/i18n.py` `handover`** (line 64 onwards): with the night call on, as NIGHT-CALL.md says, a text that Hemy has alerted the night manager and asks the guest to stay, without "please call". Suggested, matching the kiosk's screen: en "For your security I cannot issue a key on my own this time. I have alerted our night manager. Please stay here with me." de "Zu Ihrer Sicherheit kann ich diesmal nicht selbst einen Schlüssel ausgeben. Ich habe unsere Nachtleitung benachrichtigt. Bitte bleiben Sie hier bei mir." fr "Pour votre sécurité, je ne peux pas délivrer de clé moi-même cette fois. J’ai prévenu notre responsable de nuit. Restez ici avec moi, s’il vous plaît." it "Per la Sua sicurezza questa volta non posso rilasciare una chiave da solo. Ho avvisato il nostro responsabile notturno. Rimanga qui con me, per favore." (The kiosk's hand-over screen uses its own fixed strings and does not show this text; the voice and other pages may.)
4. **Porter, `src/hemy/prompts.py` line 600** (`handover`, de): "aber unser Nachtmanager hilft Ihnen sofort" → "aber unsere Nachtleitung hilft Ihnen sofort".
5. **Whoever owns `src/hotel/info.yaml` line 137** (de): "erreichen Sie unseren Nachtmanager unter" → "erreichen Sie unsere Nachtleitung unter".
6. **The lead, for the release**: start the real server with `HEMY_TEST_SWITCHES=off` (the kiosk then ignores `?mock`, `?noidle`, `?idle`, `&screen` and hides `window.__hemy`); keep it on for scratch servers the Playwright checks use (`tests/e2e/*.mjs` and `src/web/kiosk/test/*.mjs` need `window.__hemy`).
7. **The integrator, `tests/e2e/`**: the night-manager button now reads "Alert the night manager" (de "Nachtleitung benachrichtigen"); no test of yours clicks it by its old label (grep), but a new one should use the new label. With the night call on, the hand-over screen shows the night number only in the fallback (after wait_s): a check for the number on `lk-human` must wait for `.call .phone-num`, or accept the call screen (as `test/e2e.mjs` section 3 does).

## Risks for Saturday

- If the server's night call is not released with the kiosk, the guest sees the evening screen with the new wording (no waiting). If the server sends `night_call: true` but nobody watches the staff page, every hand-over waits wait_s (60 s) before the reception phone and the number appear; the captain decides whether the desk host plays the night manager (NIGHT-CALL.md).
- The key screen now goes after 20 s without a touch. A guest copying the Wi-Fi password slowly may lose it; any touch restarts the time. `kiosk_key_idle_s` (once the server sends it) can lengthen it.
- A browser reload (not F5) during a lost-key session cancels the session.
- If `/api/health` is unreachable when the kiosk page loads, the test switches are off for that page load (fail closed) and the start screen comes after up to about 15 s.
