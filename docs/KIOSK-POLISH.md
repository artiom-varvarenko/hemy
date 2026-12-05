# Kiosk polish (review stage, Fri 4 Dec 2026)

Written by the kiosk improver. The changes below were published into `src/web/kiosk/` at 21:01. The real server on
port 8000 runs from its own snapshot (`state/release/src`), so it still shows the kiosk as it was at the last release.
The new kiosk reaches guests with the next release.

Changed files: `src/web/kiosk/kiosk.js`, `kiosk.css`, `strings.js`, `test/e2e.mjs`. `src/web/shared/tokens.css` is
unchanged. Nothing else was touched. Pictures are in `docs/kiosk-polish/`.

Each finding was checked on the untouched kiosk before it was changed. Rows 1 to 7 of the first table and the
fit findings were reproduced by driving the old files with Playwright; the rest were read in the code. All tests ran
on my own scratch servers with copies of `src/hotel` (never on port 8000 or 8080).

## 1. What changed

### 1.1 Critical and high findings (a slow or dead model, double taps, reload, back, what stays of a guest)

| # | Finding, as reproduced | Change |
|---|---|---|
| 1 | After Continue on the room keypad the screen did not change for about 2 s, then the whole screen faded and the question appeared. In live mode this dead time is 3 to 6 s. | The question screen opens at once with "One moment." where the question will stand, six empty ticks and Hemy thinking. The keypad locks on the tap. The greeting rises in when the server has started the session, then the first question is dealt. "Talk to the night manager" works the whole time. If it is tapped while the session is still starting, that session is cancelled. |
| 2 | After an answer the right side was empty for about 0.8 s. "One moment." only came after 1.5 s, so with a normal answer time it never showed. | "One moment." rises in as soon as the answer has left, in headline size at the headline's place. It looks the same for a right, a wrong and an "I don't know" answer (the leak check compares the frames). This departs from `design/DECISION.md` (1.5 s, small text under the question) on purpose: the empty screen read as a hang. |
| 3 | A tap while the next question was sliding in answered that question unread (two answers sent for two taps). | The answers stay locked until the question has landed (520 ms, 720 ms for the first one). Taps during the deal are ignored. A double tap on one answer sends one answer. |
| 4 | A reload in the middle of the questions went back to the start screen. The session stayed open on the server and the guest had to begin again with the room number. | The kiosk keeps the session id, the language and the question count in `sessionStorage` for at most 90 s. No room number and no answer is kept. After a reload the same question is back in the same language. The entry is removed on every exit: result, night manager, idle, Done. |
| 5 | The browser's Back left the kiosk page (it showed `about:blank`). | Back is trapped: the kiosk stays on its screen and in its session. |
| 6 | A server that was away for 2.5 s while the guest answered (a release restarts it in about 2 s) sent the guest to the night manager. The old code tried once more after 1 s and then gave up. | No connection: up to 8 more tries over about 12 s while "One moment." is shown. A timeout or a 5xx: one more try. A 4xx is final. Repeating an answer is safe, the server answers a repeated submit with its current state. After that the night-manager screen is drawn from fixed text and needs no server. |
| 7 | With the server down, the check-in search said "I can't find that booking." | A missing answer is not "no booking": the guest is sent to the reception by day and to the night manager at night. |
| 8 | The key sentence from the server named the room ("... for room 214"). The kiosk masked it to dots in the middle of the sentence. | The room phrase is taken out of the sentence in all four languages. Any room number left is masked. The room is never shown during lost key. |
| 9 | The night-manager screen promised a person, but nobody was told. | When the guest taps a night-manager button, or a call fails, the kiosk calls `POST /api/lostkey/handover`. The core improver built the route and the banner on `/staff` and `/desk`. When the server itself decides for the night manager, it tells the staff pages itself and the kiosk sends nothing. |
| 10 | A request typed at the kiosk could become evidence for the lost-key questions without a check-in. | The kiosk sends the check-in id of the visit (`cid`) and where the guest came from (`via`) with both assistant calls. The Book and Ask tiles send `cid: null`. The server only stores evidence with the `cid` of a finished check-in for that room (core's change). |
| 11 | The "booking done" screen could print the word "null". The time pad took a second tap while the booking was sent. | Fixed. The pad locks while the request runs. |
| 12 | A mock key screen (`?mock=1`) looked like a real one. | Mock screens carry a "Mock data" pill. |
| 13 | The notice screen showed a privacy address that does not work for a guest (`localhost:8000/privacy`). The form and the key screens did not say that this is a demo. | On a local address the notice says "The reception has the full privacy notice." A public address is still shown. The form says "This demo keeps neither the form nor your document." The key screens say "This is a demo: no real card comes out." The walk-in field asks for "First name or nickname". |
| 14 | After a reload the first screen was measured before the fonts were in. | Both font files are loaded before the first screen is drawn and fitted. |

### 1.2 Guest experience and motion

All motion animates transform and opacity only and is switched off by `prefers-reduced-motion`. Nothing newer than
Chrome 106 is used. There is no new loop.

- **The red field stays.** Before, every screen change faded the whole screen, so the red field flashed pink and the
  hotel mark, the route and the key card vanished and came back at every step. Now the field stays red. Only the parts
  that change fade (160 ms). The mark, the route and the step card stay in place through the check-in and the route
  dot moves to the next stop.
- **The paper column slides in.** From the all-red start screen the work column slides in from the right over the red
  field (520 ms) and slides out again on the way back (300 ms).
- **Key moment.** When the card has been minted, Hemy celebrates and then points at the card. For a night key Hemy
  stays calm and only points.
- **Press feedback.** Every tap target goes one step darker while pressed. At night the tap targets get a 1 px edge so
  they stand out from the dark ground. Keyboard focus has a visible ring.
- **Step card.** The key card on the left carries the guest's name from the document step on.
- **Greeting.** The greeting rises in under Hemy while Hemy speaks for a moment. "Question 1" appears with the first
  question.
- **Document step.** "Reading the sample document." replaces the note in place. Before, a new line pushed the Back
  button down.
- **Booking label.** The chosen service reads as one line, for example "Order a taxi · 06:15 · airport".

### 1.3 Text fit in German, French and Italian

- **Home tiles.** At 1280 x 800 the breakfast pictogram was pushed out of its tile and two-line titles touched their
  detail line. All six tiles now share one title size (the smallest that any tile needs), a title keeps at least one
  unit of air above its detail, and the breakfast detail may break after the hours. Two details are shorter:
  "Zurück ins Zimmer" and "Retour en chambre, jour et nuit".
- **Corner Hemy.** At 1280 px width the box of Hemy's corner slot reached into the hotel mark. It now moves toward the
  edge by the overlap.
- **Full columns.** A column that is too full gives up a little air (class `tight`) before its buttons leave their
  place. At 1280 x 800 and 1920 x 1200 only the French key screen uses it. At 1280 x 720 seven screens use it.
- **New texts** are one line in every language at every tested size.

## 2. Before and after

| What | Before | After |
|---|---|---|
| Continue on the keypad to the first question, night, 1280 x 800, one frame every 0.4 s | ![](kiosk-polish/01-continue-before.jpg) | ![](kiosk-polish/01-continue-after.jpg) |
| An answer to the next question, one frame every 0.3 s | ![](kiosk-polish/02-answer-before.jpg) | ![](kiosk-polish/02-answer-after.jpg) |
| A check-in step (booking to document), day, 1920 x 1200, one frame every 0.1 s | ![](kiosk-polish/03-checkin-step-before.jpg) | ![](kiosk-polish/03-checkin-step-after.jpg) |
| Home in German and French, 1280 x 800 | ![](kiosk-polish/04-home-de-fr-before.jpg) | ![](kiosk-polish/04-home-de-fr-after.jpg) |
| Check-in: form, notice, key | ![](kiosk-polish/05-checkin-screens-before.jpg) | ![](kiosk-polish/05-checkin-screens-after.jpg) |

Lost-key result, before (left) and after (right): the dots in the sentence are gone and the demo line is there.

![](kiosk-polish/06-lostkey-result-before-after.jpg)

After only:

- The key card being minted, then Hemy celebrating and pointing: ![](kiosk-polish/07-key-mint-after.jpg)
- Server down while answering, a model that does not answer, and the server staying down:
  ![](kiosk-polish/08-outage-after.jpg)
- Night at 1280 x 800: ![](kiosk-polish/09-night-after.jpg)
- 16:9 screens (1280 x 720): the Italian results list touched the buttons before:
  ![](kiosk-polish/10-tight-16x9.jpg)

## 3. Tests

| Test | Result |
|---|---|
| `src/web/kiosk/test/e2e.mjs` on the untouched kiosk (baseline) | 24 passed, 0 failed |
| `src/web/kiosk/test/e2e.mjs` on the published kiosk, with the server code of the repo as of 21:01 and the staff token on | 24 passed, 0 failed |
| `src/tests/e2e/smoke.mjs` (integrator) on the same server, fresh data | 5 passed, 0 failed |
| `src/tests/e2e/integration.mjs` (integrator, blocks a to i) on the same server, fresh data | 58 passed, 0 failed |
| Reload, Back, taps during the deal, double tap, night manager while loading, what is left after a visit (my script) | 15 passed, 0 failed |
| Server restart while answering, server down, dead model, model that hangs for 40 s (my script) | 15 passed, 0 failed |
| `src/web/kiosk/test/shot.mjs` on the published files: 434 screenshots with its automatic checks, at 1280 x 800, 1280 x 720, 1920 x 1080 and 1920 x 1200, day and night, four languages, and with reduced motion | no issues |
| Stricter fit probe (text under a button, buttons at the edge, texts overlapping, air above the button row): 31 screens x 4 languages x 4 sizes | 496 screens, 0 with issues |
| Lost key and check-in driven with reduced motion at 1920 x 1200 (my script) | 6 passed, 0 failed |
| The hand-over call end to end: the kiosk's night-manager button, the staff event, the banner on `/staff` | works; the event is not visible without the staff token |

Measured on a scratch server in replay mode: the first question is on the screen about 4.2 s after Continue (the
server pads its answers), and something moves on the screen within 0.4 s. With a dead model the first question came
after 3.7 s. With a model that hangs it came after 8.9 s, with "One moment." shown the whole time.

`test/e2e.mjs` now reads the staff token (`HEMY_STAFF_TOKEN` or `<HEMY_STATE>/staff.token`) for its reset calls, so it
runs against a server with the staff login on.

Not tested: the temi robot or any real Chrome 106. Everything ran in Playwright's Chromium on this laptop.

## 4. For core

The core improver has picked all of this up. It is kept here as the record of what the kiosk sends.

1. **Proof of check-in.** `POST /api/assistant/ask` and `POST /api/assistant/request` carry `cid` (the check-in id of
   the visit, or `null`) and `via` (`"checkin"` from the check-in key screen, `"lobby"` otherwise). Core uses `cid`.
2. **A guest is waiting for the night manager.** `POST /api/lostkey/handover` with
   `{"sid": "<sid>" | null, "lang": "de", "reason": "button" | "error"}`. The answer is ignored. No room is sent.
   It is sent when the guest taps a night-manager button, when a call has failed for good, and when a check-in fails at
   night. It is not sent when the server decided for the night manager.
3. **`family` in the question payload** (optional): the kiosk would show the minibar pictogram next to "Question n"
   when the payload carries `"family": "minibar"`. Not sent today; nothing breaks.
4. Seen while testing and fixed by core since: the night icon colour in `src/web/privacy/privacy.css` and the German
   wording in `src/questions.yaml`.

## 5. Not fixed

- **Test switches stay reachable.** `?mock=1`, `?noidle=1`, `?idle=N` and `window.__hemy` still work on the live page.
  The tests of two roles need them. Anyone who can change the address could switch the idle return off. The kiosk
  browser should pin the address.
- **A reload while the server is down** shows the browser's error page. The page is not cached for offline use.
- **A closed tab** does not cancel its lost-key session at once. The server's idle time does.
- **The key card is a picture.** The temi has no card slot, so the key screens now say that no real card comes out.
  The captain may want another sentence (`demoCard` in `strings.js`).
- **The question family pictogram** needs `family` from the server (see 4.3).

## 6. With two more hours

1. Run the kiosk on the temi itself (Chrome 106): frame rate of the paper slide and the card mint, the feel of the
   tap targets, the Android keyboard. Make a cheaper version of any motion that drops frames.
2. Show the privacy notice in a sheet on the kiosk, in four languages, instead of pointing to the reception.
3. Tell the guest when help is coming: when a staff member taps "On my way", the night-manager screen says so. This
   needs an event that the kiosk may read without the staff token.
4. Take the test switches out of the live page (a build flag or a server setting) and pin the kiosk browser.
5. Cache the page so that a reload with the server down still shows the night-manager screen.
6. Soft sounds for the card mint and for a taken answer (`sound.js` exists behind `?sound=1`), agreed with the voice
   role.
7. Cancel the session at once when the page is closed (`pagehide` with a beacon).
