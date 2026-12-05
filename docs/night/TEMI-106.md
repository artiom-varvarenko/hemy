# Robot screen on Chromium 106 (temi V2 check)

VERDICT (06:57): BROKEN ON CHROMIUM 106.0.5249.30: after quick taps, the next lost-key question can stay invisible (empty right column; only "Type my answer" and "Alert the night manager" left). One-hunk fix in docs/night/temi-106.patch (kiosk.js, `afterAnswer`), not applied; with it the kiosk e2e gives 100 of 100 on Chromium 106 and on the current Chromium, and the defect is gone (with quick taps: 0 of 20 measured questions invisible with the fix, 10 of 21 without it). Everything else on the robot screen works on 106.

Job: does the robot screen (src/web/kiosk + src/web/shared) work in a Chrome 106 browser at 1920x1200 and 1280x800?
Scratch folder: /tmp/claude-1000/s/965696757333/scratchpad/morning/temi (below: `<scratch>`). Trial port 8095, voice mock 18095.
Nothing under src/ was edited. Nothing was committed.

## In short

- The old browser: playwright-core 1.26.1 and its Chromium, both only in `<scratch>`. It reports **Chromium 106.0.5249.30** (`chrome --version` and Playwright's `browser.version()` agree).
- The kiosk's own e2e on Chromium 106: **100 passed, 0 failed, no page errors**, plus **7 of 7** for the open question (OPEN=1). The current browser gave the same 100 at 04:35 (FIX.md).
- My own drive of every state the job names, on the real routes with the fake microphone: **16 of 16** checks passed for each of the 4 runs (Chromium 106 and current Chromium, at 1920x1200 and at 1280x800), with **0** page errors, console errors or warnings, failed requests or HTTP errors.
- Screenshots of 37 states per browser and size were compared side by side. Layout, colours, shadows, fonts, the character (face, key, sleep), the key card and the night-call screen look the same in both browsers. **One real defect, only on 106:** the invisible question (next section).
- Static scan: nothing newer than Chrome 106 in kiosk or shared. The robot screen's real floor is about Chrome 84-86 (details below).

## The defect: the next question can stay invisible on Chromium 106

What a guest sees: the left column says "Question 4" and the progress ticks move on, but the right column is empty: no question text, no options, no microphone. Only "Type my answer" and "Alert the night manager" are left under it. It stays like that (checked at +1.2 s, +4 s and +10 s). The options are still in the page (opacity 0), so a test robot can click them, which is why no e2e check failed. A guest cannot see them.

When: when the guest answers two questions in a row quickly, the third question is dealt invisible. Measured with `<scratch>/loop.mjs` (lost key by taps, true answers; the page itself records the block's computed opacity 1.2 s after each new question, without changing the driver's timing):

| Answer timing per question (ms after the question unlocks) | Chromium 106 | Current Chromium (159) |
|---|---|---|
| 1300, 0, 0, 1300, ... (two quick taps, then a pause) | question 4 invisible in **7 of 7** runs (4 + 3) | question 4 visible in 4 of 4 runs |
| 1300 for every question | 0 of 11 questions invisible (2 runs) | not run |
| 1300, 0, 1300, ... (one quick tap) | 0 of 9 questions invisible (2 runs) | not run |

"0 ms" means the tap lands the moment the question unlocks, about 0.5 s after it appears. A guest who knows the answers and taps fast can do that; most guests will take longer. I did not measure the threshold between 0 and 1300 ms. In the earlier drive runs it showed 3 times in 5 full sequences on 106 (it depends on timing), and never on the current browser (0 of 6).

The values when it happens: computed `opacity: 0` and `transform: translateX(-4u)` (-51.2 px at 1280x800), which is exactly the end frame of the "answer away" animation in `afterAnswer` (kiosk.js line 1514, `fill: 'forwards'`). Yet `block.getAnimations()` and `document.getAnimations()` list nothing on the block, and its inline style is empty. So Chromium 106 keeps the end frame of an animation that `dealQuestion` already cancelled (kiosk.js line 1435). It looks like an old Chromium style-cache bug. Tried in the stuck state and in a stand-alone page (`<scratch>/repro/`): the stand-alone page with the same animation sequence did not reproduce it (0 of 18), so it needs the real kiosk page; forcing a style flush after the cancel (`void block.offsetWidth`, fix F2) did **not** help (3 of 3 still invisible).

## The fix (docs/night/temi-106.patch, one hunk, src/web/kiosk/kiosk.js, `afterAnswer`)

```diff
-    try { await block.animate([...away...], { duration: 220, easing: 'cubic-bezier(.4,0,1,1)', fill: 'forwards' }).finished; } catch (e) { /* ignore */ }
+    const away = block.animate([...away...], { duration: 220, easing: 'cubic-bezier(.4,0,1,1)', fill: 'forwards' });
+    try { await away.finished; } catch (e) { /* ignore */ }
+    block.style.opacity = '0';
+    away.cancel();   // Chrome 106: a filled animation cancelled later at the next question can leave the block invisible
```

What the hunk does: the "answer away" animation is the same (same keyframes, timing and fill). Once it has finished, the inline `opacity: 0` is set (as before, one line later) and the animation is cancelled at once, in the same microtask, so no frame is painted between. From then on no filled animation sits on the hidden block, and `dealQuestion` has nothing left to cancel.

Why a guest in a current browser sees no change: before, the hidden block was held by the fill (opacity 0, shifted left) plus the inline opacity 0; now only by the inline opacity 0, with the shift reset. Both are invisible. The only place that shows the block again is `dealQuestion` (it clears the inline opacity and cancels animations, as before); I checked every `style.opacity` and `_parts.block` use in kiosk.js: openConfirm's "Yes" sets opacity 0 itself, "No" calls `dealQuestion`, lkError leaves the screen. Reduced motion is not touched (that branch never animates). The line `block.style.opacity = '0'` after the `if` stays for the reduced-motion path.

The same pattern ("forwards" fill, cancelled later, then a new animation) is in `swapIn` (night-call status changes, kiosk.js line 2190-2199), but there the cancel follows the finish directly, as in the fix; the night-call screens (calling, then the fallback with the reception phone) looked the same on 106 and the current browser in every run, so I left it alone.

The patch applies cleanly (`patch -p1 --dry-run` from the hemy folder on a copy of the released kiosk.js; the released tree's kiosk.js and src's are byte-equal, sha256 fa24dc2d7d2cac49...).

### Checks of the fix

- Chromium 106, the same loop with the patched kiosk.js served in place of the released one (route interception): question 4 **visible in 3 of 3** runs (control with the unpatched file through the same interception: invisible in 3 of 3).
- Results on a server running the patched copy (`<scratch>/src-fix`, run.sh on :8095, replay, voice mock, fresh data): see "Fix verification" below.

## Fix verification (server from the patched copy)

Server: `<scratch>/src-fix/run.sh` on :8095 (replay, HEMY_STAFF_TOKEN=off, HEMY_VOICE_URL=mock :18095, HEMY_TEST_SWITCHES=on, HEMY_HOTEL_LOCK=off, HEMY_EMPTY_WAIT_S=0, open question off, fresh data `<scratch>/run5`).

- Kiosk e2e, unchanged script from src/web/kiosk/test/e2e.mjs, **current Chromium**, all sections 1-12 with VOICE_MOCK and FAKE_WAV, 06:27-06:38: **100 passed, 0 failed, no page errors** (the same 100 as before the fix).
- Chromium 106, the loop, two quick taps then a pause (1300, 0, 0, 1300, ...): question 4 **visible in 4 of 4** runs.
- Chromium 106, other patterns, patched versus unpatched (the unpatched kiosk.js served to the page on the same server): patched 0 of 6 measured questions invisible; unpatched 3 of 7 invisible (1300,0,0,0,0,1300: question 6 invisible in 1 of 2 runs; 0,0,1300,0,0,1300: question 3 visible in 2 of 2, question 6 invisible in 2 of 2). So the trigger is quick taps, but not every pair of quick taps; the fix covered every case seen.
- Chromium 106, my whole drive at 1280x800 with the real night-call wait (60 s): **16 of 16**, 0 problems; question 4 visible in the taps, voice and "don't know" flows.
- Python tests that touch the kiosk files (tests/test_api.py, test_hardening.py, test_night_server.py, test_merge_night.py) run in the patched copy: **76 passed** (06:45). The full suite was not run on the copy (the patch changes one JS function, which no Python test executes).
- Kiosk e2e (my scratch copy for playwright-core 1.26, all sections 1-12, VOICE_MOCK and FAKE_WAV) on **Chromium 106** against the patched server, 06:42-06:56: **100 passed, 0 failed, no page errors**.

## For the lead

- Apply: `cd ~/projects/hack-apertus-basel/hemy && patch -p1 < docs/night/temi-106.patch`, then your usual trial and `src/tools/release.sh`. Only src/web/kiosk/kiosk.js changes (4 lines in `afterAnswer`). The robot must reload the page to get it (the kiosk is a static file).
- If you do not apply it: the defect needs quick taps, so most guests will not meet it, and "Type my answer" / "Alert the night manager" stay visible as a way out; but a guest who meets it sees an empty question. On the current Chromium (the laptops, the e2e) it never happens.
- My trial left its release snapshot and log under state/ (release.sh's own `--port 8095` folders); data and state of every run are under `<scratch>/run1` to `run5`. Ports 8095 and 18095 are free (checked 06:57).

## Step 5: /staff and /desk on Chromium 106 (lower priority)

On the patched scratch server (no staff token), Chromium 106 and current Chromium side by side (`<scratch>/shots/ops/pair-*.png`): /staff at 390x844 and 1280x800, /desk at 1280x800 and 390x844. 0 page errors, console errors or HTTP errors in either browser; the pages look the same in both. One thing that is the same in both browsers, so not a 106 problem: /staff at 390 px is 879 px wide (sideways scroll) and /desk at 390 px is 563 px wide. I did not look for which element is too wide (/desk is meant for a laptop; /staff on a phone may be worth a look by whoever owns it).

## The microphone on the robot

- The robot opens `http://localhost:8000/?fs=1` through `adb reverse`. `localhost` (and 127.0.0.1) counts as a secure context in Chrome, so `getUserMedia` is allowed over plain http there. voice.js checks `isSecureContext`; on any other http address the microphone button is simply never shown.
- The first tap on a microphone button asks for permission. voice.js never asks at page load, only inside the tap (voice.js line 467). What appears:
  1. If Chrome itself has no Android microphone permission yet: the Android system dialog "Allow Chrome to record audio?" (Android 6 asks at run time).
  2. Then Chrome's own prompt for the page: "localhost:8000 wants to use your microphone", Block / Allow.
  If the robot shows the kiosk in another app's WebView instead of Chrome, that app must grant the permission itself (a plain WebView refuses it); I could not check which browser the robot uses.
- How the desk host grants it once: before 08:30, on the robot, tap a microphone (for example on the home screen, or Lost key, then the microphone under the room keypad), allow the Android dialog, then "Allow" in Chrome's prompt. Chrome keeps the choice for `localhost:8000` (it survives reloads and restarts). Then tap "Back to start". Check: Chrome menu > Settings > Site settings > Microphone shows localhost:8000 as allowed. If the port or host changes (127.0.0.1 instead of localhost), it is a new site and asks again.
- If it is refused (Block, or the prompt dismissed): the tap gets "The microphone is off. Please tap your answer." (`voiceDenied`, in all four languages), the microphone disappears for the rest of that visit, and every tap answer keeps working. The next guest sees the microphone again; with a stored "Block" Chrome answers at once without a prompt, so each guest who tries gets the same "microphone is off" line. Chrome also blocks a site by itself after the prompt is dismissed several times. To undo: Site settings > Microphone > localhost:8000 > Allow.
- If the voice service is down: `/api/voice/health` fails and the microphone is not shown (taps only). Checked on the old browser only through the e2e's mock-layer sections, not by stopping a service.
- What I could test: with Chromium 106's fake microphone and the prompt auto-accepted, the room number by voice, spoken answers, the spoken open question and "I lost my key" said on the home screen all worked on the real routes. I did not test a real prompt or a real refusal on 106 (headless Chromium cannot show the prompt); the refusal path is covered by the e2e's mock layer (section 11), which passed on 106.

## What the desk host should check on the real robot before 08:30

1. `adb devices` says "device", then `adb reverse tcp:8000 tcp:8000`; open `http://localhost:8000/?fs=1` in the robot's browser. Write down its version (Chrome menu > Settings > About Chrome); if it is below 84, tell the lead (the screen needs about Chrome 84-86).
2. Tap a microphone once and allow both prompts (Android, then Chrome) as above; tap "Back to start".
3. Do one lost key by taps on a reset scratch room, tapping each answer quickly: every question must show its text and options. If one comes up empty, the patch is not live yet; tap "Type my answer" or "Alert the night manager" to get out.
4. Do one spoken answer: the "I understood" sheet must appear and "Yes" must move on.
5. Look at the key screen: the key card slides up, the room number and "valid until" are readable, the character is drawn with its key.
6. Reset that room on /staff (with its key) afterwards, so the morning test starts clean.

## Static scan of src/web/kiosk/** and src/web/shared/** (JS, CSS, the SVG's own CSS)

Files: kiosk/index.html, kiosk.css, kiosk.js, strings.js, sound.js, mock.js; shared/api.js, character.js, voice.js, ops.js, ops.css, tokens.css, character/hemy.svg. (character-preview.html and character/preview.html are design tools, not loaded by the robot; not counted.)

Newer than Chrome 106, CSS: none found. No nesting, color-mix(), oklch/oklab/lab/lch, relative colours, dvh/svh/lvh, text-wrap, @scope, @starting-style, popover, anchor positioning, scroll-driven animations, linear() easing, sin()/cos(), round()/mod()/rem(), animation-composition, style queries, subgrid, light-dark(), the lh unit, view transitions or transition-behavior. The only hits are comments that say these are avoided (kiosk.css line 2, ops.css line 3, tokens.css line 2, strings.js line 2).

Newer than Chrome 106, JS: none found. No toSorted/toReversed/toSpliced/with, Object.groupBy, Promise.withResolvers, Array.fromAsync, Set methods, isWellFormed, RegExp v flag, AbortSignal.any, URL.canParse, iterator helpers, import attributes, scrollend, setHTMLUnsafe/getHTML, setSinkId or startViewTransition.

Between Chrome 95 and 106 (matters only if the robot's browser is older than 106): none of :has(), container queries, AbortSignal.timeout, structuredClone, Array.prototype.at, findLast/findLastIndex, Object.hasOwn, Error cause, individual transform properties (translate:/scale:/rotate:), @layer, accent-color, inset, aspect-ratio, :is()/:where(), overflow: clip, crypto.randomUUID in the kiosk or shared files. (`pupils.style.translate` appears only in shared/character/preview.html, a design tool. Outside the robot: desk/desk.css line 49 and 64 use a container query and the `cqw` unit, Chrome 105.)

What the robot screen needs, with the Chrome version each first shipped in:
- ES modules and dynamic `import()` (kiosk.js loads mock.js and shared/voice.js with `import()`): Chrome 61/63.
- Web Animations `element.animate()` with the `.finished` promise and `getAnimations()` (kiosk.js, character.js): Chrome 84. Before 84 `.finished` is undefined: kiosk.js line 359 would resolve at once (no crash), but character.js line 318 calls `.finished.catch(...)` and would throw. So **Chrome 84 is the floor** of the robot screen.
- flex `gap` (kiosk.css, everywhere): Chrome 84. Below 84 the rows lose their spacing.
- `:focus-visible`: Chrome 86. Below 86 that one rule is dropped; only the focus ring changes.
- CSS `min()`/`max()` (kiosk.css `--u`, `--tap`, font sizes): Chrome 79.
- `overscroll-behavior`: Chrome 63. `Array.prototype.flat`: Chrome 69. `padStart`: Chrome 57. EventSource, FormData, Blob: older.
- Variable fonts with weight and stretch ranges in @font-face (tokens.css): Chrome 62.
- Microphone (shared/voice.js): `navigator.mediaDevices.getUserMedia` (Chrome 53, secure context), AudioContext, `AudioWorkletNode` (Chrome 66), with a ScriptProcessor fallback when AudioWorkletNode is missing (voice.js line 236); the worklet is loaded from a Blob URL (fine on 106, tested).
- Full screen: `Element.requestFullscreen({ navigationUI })`: Chrome 71.

## Progress log (times from `date`)

- 05:19 started; playwright-core 1.26.1 (npm, `<scratch>/pw106`) and its Chromium (`<scratch>/browsers/chromium-1024`) downloaded; that was the only outside request. Nothing installed globally, nothing added to the repository.
- 05:20 trial 1 on :8095: `HEMY_STAFF_TOKEN=off src/tools/release.sh --port 8095 --data <scratch>/run1/hotel --state <scratch>/run1/state --settings <scratch>/settings.env --mode replay`; settings file: HEMY_OPEN_ANSWERS=shadow, HEMY_VOICE_URL=http://127.0.0.1:18095, HEMY_TEST_SWITCHES=on, HEMY_HOTEL_LOCK=off, HEMY_EMPTY_WAIT_S=0. Voice mock: `.venv/bin/python -I src/tools/voice/mock_voice_service.py --port 18095`. Fake microphone file: a 6.5 s speech clip of the voice evaluation set (asgdts/000c8b7e...wav), copied to `<scratch>/speech.wav`.
- 05:21 kiosk e2e (a scratch copy of src/web/kiosk/test/e2e.mjs that loads playwright-core 1.26 and prints the browser version), section 12 with `OPEN=1` (spoken, typed and skipped open question on the real routes with voice.js and the fake microphone), Chromium 106: **7 passed, 0 failed, no page errors**.
- 05:22 trial 2 on :8095, fresh data, the same settings without HEMY_OPEN_ANSWERS (sections 1-12 expect it off).
- 05:34 sections 1-8 on Chromium 106: **49 passed, 0 failed** (check-in, lost key FULL/LIMITED/HUMAN, typed answer, leak check, booking, idle wipe, K1 check-in id, night call on the mock layer, K3, K5, K6 privacy notice in en/de/fr/it). Then the script stopped in section 9 with `route.fetch is not a function`: that is the test harness, not the page (`route.fetch()` exists only from Playwright 1.29). In my copy it became Node's `fetch` plus `route.fulfill({status, contentType, body})`, same effect.
- 05:40 sections 9-12 on Chromium 106 (SKIP=1..8): **51 passed, 0 failed, no page errors** (K2 test switches off, K6 closed tab, wave 2 on the mock layer: spoken answers, room by voice, "I lost my key", the open question, the bigger key, 390 px phones; section 12 on the real routes: speech only, mix, taps only, room by voice, "I lost my key" typed and said, "I found a key" not starting the flow).
- 05:41 trial 3 on :8095, fresh data, open question on and HEMY_NIGHT_CALL_WAIT_S=10 (the minimum, so the fallback comes within the run). `<scratch>/drive.mjs` walks: attract (night, day), the language buttons (en, de, fr, it, each checked by `<html lang>`), check-in of a booked guest (find, document, form, notice, key card), lost key by taps to a key (with the open question typed), lost key with the room number spoken ("I understood" sheet, Yes) and every answer spoken (heard sheet) and the open question spoken, "I lost my key" typed in Ask Hemy and said on the home screen, all "I don't know" to the night manager (night call, then the reception phone after the wait). Results: 16 of 16 on each of Chromium 106 at 1920x1200 and 1280x800 and current Chromium 159.0.8154.6 at both sizes; 0 page errors, console errors or warnings, failed requests, HTTP errors.
- 05:50 screenshots compared (ImageMagick, fuzz 6%; side-by-side pairs in `<scratch>/shots/pairs/`). The most different pair differs in 1.3% of its pixels; every pair with a difference was looked at. Differences are data (another booked guest per run, another draw of questions and option order, the clock), not layout, with one exception: lost key by taps, question 4, on 106 at both sizes, an empty right column.
- 05:52-06:05 probes: walking the same room with a pause before every answer showed question 4 normally (so it is timing); repeating the drive's exact sequence reproduced it 3 times, with the block at opacity 0 and no animation listed, still empty after 10 s; the current browser 0 of 2 in the same sequence.
- 05:52 the probe started with MemAvailable at 3.8 GiB, slightly under the 4 GiB rule; from then on I waited for more than 4 GiB before each browser (it went back to 8-14 GiB).
- 06:15-06:26 `<scratch>/loop.mjs` pinned the condition (table above) and tested two fixes by serving a patched kiosk.js to the page: F1 (cancel the away animation as soon as it ends) fixed it 3 of 3; F2 (flush style after the cancel in dealQuestion) did not (3 of 3 still invisible).
- 06:26 patched private copy `<scratch>/src-fix` (rsync of src without data/ and __pycache__, plus the patched kiosk.js); patch written to docs/night/temi-106.patch; the release trial on :8095 stopped and a run.sh server of the patched copy started on :8095 (replay, HEMY_STAFF_TOKEN=off, voice mock, fresh data `<scratch>/run5`).

## Not done, and why

- No real temi or Android device here, so no test of the real permission prompt, the real browser (Chrome or a WebView) or its exact version, touch input or the real screen's pixel density. Headless Chromium 106 on Linux with `--disable-gpu` is not Chrome 106 on Android: fonts, GPU compositing and touch differ.
- No Chrome older than 106 was tried (the job asked for 106 or the closest below; the static scan covers 84-106).
- Step 5 (/staff at 390 px and /desk on 106): see the section below if it was reached.
- Not touched: the real server, the public copy, their voice services, the model servers, src/, state/ (apart from my trial's own folders under `<scratch>`), NOTES.md.
