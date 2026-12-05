# W2 kiosk: notes (wave 2, the robot screen)

Role "w2 kiosk", Sat 5 Dec 2026, started 02:06 CET. Port 8087 (trial server, replay, scratch data under
/tmp/claude-1000/s/965696757333/scratchpad/night/w2kiosk/). Nothing committed.

Status: done 03:09. D, A, B, C and E (kiosk defects 1, 2, 6, 7) are built and tested; see "Not done" at the end.

The server routes were ready (W2-SERVER.md "ROUTES READY 02:12", W2-OPEN.md "ROUTES READY 02:14") before I needed
them, so everything below was also tested against the real routes on a trial server (8087) with the voice role's
mock service on 8088 (HEMY_VOICE_URL=http://127.0.0.1:8088) and Chromium's fake microphone; the in-page mock
(?mock=1) follows WAVE2.md too.

## D: the bigger key behind the character (done 02:08)

- What was wrong: the captain asked for a bigger key behind Hemy.
- Change: `src/web/shared/character/hemy.svg`, `<g class="hm-key">`: `scale(1.9)` became `scale(2.85)` (x1.5).
  The translate stays `translate(441 236)` (the bigger key stays inside the 1024 viewBox and behind the body; the
  face is not covered). The two invisible `hm-box` rects of the key (they fix the pivot of the sway with
  `transform-box: fill-box`) grew from 540 to 620 units around the same centre (441, 236): x 171 -> 131, y -34 -> -74,
  so that the longer blade does not move the pivot away from the bow. character.json holds no key numbers.
- Setting: none (WAVE2.md 1: undo is the pre-wave-2 copy, scale 1.9 and the 540 boxes).
- Measured (key's drawn box width / body width, home screen, mock): before 0.424 (1920x1200 day), 0.423 (night),
  0.424 / 0.426 (390x844); after 0.634, 0.636, 0.635, 0.637: x1.50.
- Pictures: shots/home-before-*.png and shots/home-after-*.png in the scratch folder, looked at. The key now reaches
  further down-left behind the body; the bow sits behind the body's top knob.
- What a guest notices: a clearly bigger brass key behind Hemy.

## A: spoken answers on the screen (done 02:27)

Files: `src/web/kiosk/kiosk.js` (new section "wave 2: speaking instead of tapping", plus hooks in show(), goAttract(),
dealQuestion(), pickOption(), openSheet(), lkNext(), the room, home and Ask screens, boot()), `strings.js` (the WAVE2.md
3.3 / 4.2 / 5.3 keys, verbatim, French with U+00A0), `kiosk.css` (one block at the end), `mock.js` (routes and a fake
voice object), `test/e2e.mjs` (sections 11 and 12).

- The microphone is shown only when /api/health says `voice_answers: true`, voice.js says `supported` (secure page
  with getUserMedia) and GET /api/voice/health answered ok (boot, then every 60 s). voice.js is used as it is
  (`createVoice`, `start/stop/cancel/end/health`), one object per lost-key visit (room, questions, open question) in
  the session language with ui_source "tap"; home and Ask get their own object (ui_source "tap" only when the guest
  tapped a language button). Leaving the lost-key screens or the visit ends the object (POST /api/voice/end).
- Question: round mic under the options with `answerSayHint`; tap = listen (level ring), tap again = stop; then
  `oneMoment`, options dimmed (still tappable), /spoken {qid, text}; `heard` opens the sheet "I understood: ..."
  with `heardHint`, "No, show the answers", "Say it again" (mic) and Yes with a 4 s bar (HEARD_CONFIRM_MS = 4000);
  Yes or 4 s calls pickOption(button, option_id): exactly the tap path and body {qid, option_id, response_ms}.
  heard null: the server's text under the question; taps_only: the mic goes for this question. `next` without
  heard: as /answer's next (afterAnswer). Errors: no_mic/insecure: never shown; permission_denied: `voiceDenied`,
  no mic until the visit ends; offline/busy/network: `voiceDown`, no mic for this question; too_long/bad_audio:
  an empty text. Any tap (option, Type my answer, night manager, another screen) cancels the recording and drops a
  pending /listen or /spoken reply and the 4 s timer (vx.seq).
- Room number: mic + `roomSayHint` under the keypad; transcript -> POST /api/lostkey/room-heard {text, lang};
  {room} -> sheet "Room 214: is that right?" (digits large, only here unmasked), Yes puts the digits into the dots
  and runs lkBegin (the only /api/lostkey/start), No empties; null or empty: `roomHeardNone`, the second time
  `roomTapsOnly` and no mic on this screen (the kiosk counts, reset per lost-key visit).
- Character: listen while recording, think while sending, talk (say 900) then listen for every line; never
  `confused` (no new use of it anywhere in the flow).
- Walk away: goAttract() -> vxForget(): cancel, end, counters, refused permission and hidden flags cleared; the
  transcript lived only in the turn's closure. Nothing is written to sessionStorage or localStorage.

Tests (e2e.mjs section 11 on the mock layer, section 12 on the real routes): see "Test runs" below.
What a guest notices: a black round microphone under the answers; they may say the answer, see "I understood:
...", and it is taken after 4 s unless they tap No. Taps work at every moment.

## B: "I lost my key" to Hemy (done 02:40)

- Home: a round microphone on the red field between Hemy and the language buttons, hint `homeMicHint`. The
  transcript goes to Ask Hemy as `st.ask.preset` (one code path with typing). If the voice service decides
  `switch`, the kiosk switches to `reply_lang` first. Empty transcript: nothing; errors: `voiceDown` (`voiceDenied`
  and no mic after a refusal).
- Ask Hemy: a microphone under the field (first built next to the field; moved under it at 02:56 because the old
  e2e selects `.input-row-wrap button`); the transcript goes into the field and is sent.
- Reply with `start === "lost_key"`: the answer is not shown; `startLostKey({fromAsk})`, the room screen says
  `lkFromAsk` (talk, then listen) instead of the sad face. Replies without `start`: as before. The decision is the
  server's (W2-SERVER.md); the kiosk grants nothing a tap on the tile does not.
- Tests: k-intent-typed, k-intent-spoken, k-intent-negative (mock); section 12 typed "I lost my key", spoken "Ich
  habe meinen Schlüssel verloren" on home (real voice.js, real server, the server's word list in replay), "I found
  a key in the lobby" stays on Ask.

## C: the open question in shadow mode (done 02:40)

- Only when health says `open_answers: "shadow"`. lkNext(x) with `x.done` now goes through `lkFinish(x)`: the
  result is held in memory, the session is marked done (nothing cancelled later), POST /open {}; `open: null` or
  any error -> showResult at once; else the screen `lk-open`: the question text, `openNote`, the microphone first
  (transcript into the field, editable), the field (`openPh`, maxlength 300), Send, Skip. 30 s (wait_s) without
  send: send if the field holds text, else skip (a running recording is cancelled); the first mic tap or keystroke
  restarts the 30 s once. via: "voice" if the field holds the unedited transcript, "typed" otherwise, "skip". The
  reply's thanks text shows for 1200 ms, then showResult(result) unchanged (the same for every verdict).
  Local results (night-manager button, errors, resume after reload) do not ask the open question.
- Tests: k-open-typed, k-open-spoken, k-open-skip, k-open-timeout, k-open-off (mock); section 12 with OPEN=1 on a
  trial server with HEMY_OPEN_ANSWERS=shadow: spoken, typed and skipped; the staff route stored
  ["voice","ein Glas Rotwein","not_read"], ["typed","a beer","not_read"], ["skip","","skipped"] (replay: not read).

## E: French and Italian, kiosk defects of FR-IT.md (done 02:52)

- Defect 1 (kiosk.js attract): `shownLang` follows the rolling greeting; a tap on the screen starts in the language
  on screen. The language buttons work as before. Consequence for scripts: a tap on the attract screen after 3.2 s
  may now start in German, French or Italian (my e2e section 11 taps the English button instead).
- Defect 2 (goAttract): `st.lang = START_LANG` (the ?lang of the address, else English) for every next guest.
- Defect 6: `youAsked` carries its colon (fr "Votre question :"), kiosk.js adds only a space. Optional part
  done too: 23 French strings got U+00A0 before ? ! : ; » and after «, by a script that changed only the French
  literal and checked that nothing but those spaces changed (`needRoom` and `bookRoomH` were skipped: their
  French text occurs twice in the file).
- Defect 7: Italian `keyH` "{first}, Le diamo il benvenuto.\nLa Sua camera è pronta."
- No setting (WAVE2.md 1: undo is the pre-wave-2 copy).

## Settings read or added

None added. Read from /api/health: `voice_answers` (HEMY_VOICE_ANSWERS, w2 server), `open_answers`
(HEMY_OPEN_ANSWERS, w2 open). Absent field = the old kiosk (no microphone, no open question). GET /api/voice/health
decides whether the microphone shows. Test switches of the mock (only with ?mock=1): &novoice=1, &open=1,
&openkind=, &openwait=S, &mockvoice=..., &mockvoicems=MS.

## Phones (390x844)

The kiosk is a 16:10 layout scaled down; on a phone it was cramped before wave 2 (tile details and the field's
buttons run over their boxes: seen in shots/home-before-390x844-*.png). For wave 2 I added one media block
(max-width 700px): the work column scrolls instead of letting rows overlap, the question options and the keypad
take their content height, the mic rows wrap. All new states pass the "nothing off the side" check (k-390 and
w2shot.mjs). A real phone layout was not built (not in this job's time).

## Test runs (trial server 8087, replay, fresh scratch data, HEMY_STAFF_TOKEN=off, HEMY_VOICE_URL to the voice role's mock on 8088)

| Run | Result |
|---|---|
| `src/web/kiosk/test/e2e.mjs`, all sections 1-12 (VOICE_MOCK=http://127.0.0.1:8088, FAKE_WAV=a 6.5 s speech clip of the voice role's evaluation set), voice on, open off, 02:56-03:06 | **100 passed, 0 failed**, no page errors |
| same, section 12 only with `OPEN=1` on a server with HEMY_OPEN_ANSWERS=shadow (02:30) | 7 passed, 0 failed |
| Section 11 (mock layer, WAVE2.md 9.3 names): k-key-size, k-voice-off, k-insecure, k-spoken-answer, k-spoken-yes, k-spoken-no, k-silence, k-spoken-twice-none, k-voice-offline, k-permission-denied, k-tap-wins (x2), k-room-spoken, k-room-twice-none, k-walk-away (x2), k-intent-typed/-spoken/-negative, k-open-typed/-spoken/-skip/-timeout/-off, k-390 | all pass |
| Section 12 (real routes, real voice.js, Chromium fake microphone): speech only (room 104: room number and 6 answers spoken, key), mix (105: 3 spoken, 3 tapped, key), taps only (101, key); every /answer body is {qid, option_id, response_ms}; trigger typed and spoken; "I found a key" negative | all pass |
| Screenshots: 18 new states x en, de, fr, it x 1920x1200 and 390x844 = 144 (`w2shot.mjs`, mock), layout check of the new elements | 0 problems after the fixes (the first pass showed the room keypad overlapped by the mic row when Hemy's line had 2 lines, and overlaps on the phone: fixed by letting Hemy's line replace the lead paragraph on the room screen, and the phone media block). Contact sheets looked at: `shots/sheets/` |
| Whole offline suite (`cd src && ../.venv/bin/python -m pytest tests -q -p no:cacheprovider`), 03:07-03:08 | first run all green (exit 0, 7 skipped); second run `1 failed, 614 passed, 7 skipped`: `tests/test_w2_voice_answers.py::test_spoken_reply_shape_right_wrong` (w2 server's test, it passed a minute earlier: the w2 server builder is still editing; not mine) |

Scripts and pictures: /tmp/claude-1000/s/965696757333/scratchpad/night/w2kiosk/ (`start.sh`, `stop.sh`,
`homeshot.mjs`, `probe-real.mjs`, `w2shot.mjs`, `shots/`, `logs/e2e-full.log`). Ports 8087 and 8088 are free again.
No live model calls were made.

## Requests

- w2 server / lead: none blocking. The kiosk relies on /spoken returning `heard` as `null` (not absent) for the
  failure cases, as WAVE2.md 3.1 says; a reply without the `heard` key is treated as an ended session (`next`).
- Integrator (tests/e2e): a tap on the attract screen now starts in the language of the greeting on screen at that
  moment (FR-IT defect 1). A script that taps after 3.2 s may land in German, French or Italian; tap the
  "English" language button instead (my section 11 does).
- Lead, privacy page: as WAVE2.md 13 says, privacy.js promises "no transcription"; the kiosk now offers speech by
  default (HEMY_VOICE_ANSWERS=on).

## For the lead

- To switch the screen side off without code: HEMY_VOICE_ANSWERS=off (no `voice_answers` in health: no microphone
  anywhere, voice.js is not even loaded) and HEMY_OPEN_ANSWERS=off (no open question). D and E have no setting:
  the undo is the pre-wave-2 copy of src/web/kiosk and src/web/shared/character/hemy.svg (pre-merge or merge copy).
- The microphone appears only when /api/voice/health answers ok, so the real server needs the voice service on
  8010 (or HEMY_VOICE_URL); phones need https for the microphone (the public test address is https).
- Nothing was seen on the temi itself (Chrome 106): the new code uses no excluded feature (no :has, nesting,
  color-mix, oklch, dvh, view transitions, popover, text-wrap; `inset` was avoided; animations are transform and
  opacity only, the 4 s bar is a scaleX animation).

## Not done

- The phone layout as a whole: the kiosk is still the scaled 16:10 layout on a phone (cramped, pre-existing). New
  states do not run off the side and the work column scrolls; a proper phone layout was not built.
- During the 4 s ring the options are under the "I understood" sheet (as the existing "Did you mean" sheet); a
  guest changes the answer by "No, show the answers" and a tap (tested), not by tapping an option through the sheet.
- No check on the temi, no real Whisper (the voice mock gave the transcripts; voice.js and the real routes did run).
- FR-IT optional no-break spaces: `needRoom` and `bookRoomH` (French text occurs twice in strings.js) were left.
