# Guided deck: working notes

**Watch it grow (preview, no backend, stays up):**
- Stage version (present): http://127.0.0.1:8048/static/guide/index.html
- Tour version (someone alone): http://127.0.0.1:8048/static/guide/index.html?tour=1

Preview service: `hemy-guide-preview` (user unit, `pitch/tools/stage_server.py 8048`, Restart=always). Stop it with
`systemctl --user stop hemy-guide-preview`.

Written by the "guided deck" agent, Sat 5 Dec 2026, from 05:43. The captain's one-page sheet: `pitch/GUIDE-DECK.md`.

## State

- 10 slides, all with Hemy and a bubble, in present and tour mode. No console errors at 1920x1080 (present), 1280x800 (tour) and 390x844 upright (tour).
- PDF: `pitch/tools/guide_export_pdf.sh [out.pdf]` (default `src/web/guide/print/hemy-guided-deck.pdf`), 10 pages, 1920x1080, Hemy and his bubble on every page, end state of every slide. About 3 s.
- Numbers: every value is read from `src/web/guide/data/results.json`, which `pitch/tools/guide_sync.sh` builds from the evaluation's merge plus the newer section files of this morning. Hemy's lines on slides 8 and 9 are built from the same values when the slide mounts; nothing is typed.
- Sound: done for the tour. `pitch/tools/guide_voice.py` rendered all tour lines (56 since 07:13) with the cloud voice service in the film's Hemy voice (CHOSEN.json role hemy: Alice, eleven_v4), 9,983 characters, files in `src/web/guide/assets/voice/` (12 MB). The tour shows the note that the voice is synthetic and made with the cloud voice service for this presentation, beside the Sound button. Present mode never plays sound.

## Log

- 05:43 read the stage deck (deck.js, deck.css, README), LIVE-DECK.md, EVAL.md (Friday's), the character adapter and rig README.
- 05:50 copied the stage shell into `src/web/guide/deck.js` (changes marked "guide:"), wrote `guide.js` (Hemy and the bubble), `guide.css`, slide 1. Preview service started on 8048.
- 05:53 slides 2 to 4; checked in one headless browser. I started that browser with MemAvailable at 3.6 GiB, under the 4 GiB rule: my mistake. Since then I read MemAvailable before every browser and wait when it is under 4 GiB.
- 06:02 slides 5 (parts) and 6 (meter). Re-read docs/EVAL.md (rewritten 05:56): the product column may become C (no extra questions) after the live count's verdict; slide 6 now reads the extra questions from `simulation.measured_setting.env`, slide 8 reads the headline column from `compare.metrics.headline_column`.
- 06:07 slides 7 (comparison), 8 (graphs), 9 (limits), 10 (close). All ten checked in present mode.
- 06:10 `guide_export_pdf.sh`: 10 pages. Fixed overlaps on slides 6, 8 and 9.
- 06:12 tour checked at 1280x800 and on an upright phone.
- 06:15 `pitch/GUIDE-DECK.md` (the captain's sheet). Slide timings set to 4:40 (5-minute version, 20 s spare for the demo) and 7:00.
- 06:17 to 06:19 `guide_voice.py`: dry run, then all 54 lines rendered (one run, no error). Played in a headless browser: the mp3 loads after the first click, the bubble types in step with it, no console errors.
- 06:18 slide 3 now opens the live demo view at its last press: the current deck's slide 3 module, unchanged, mounted over the canvas (meter following the robot with the backend; the recorded session without). Checked: opens, Next plays the recording, then slide 4; Escape and D work; Hemy steps aside meanwhile.
- 06:20 tapped every interactive part in a headless browser (slides 2 to 10): Hemy answers each, no console errors. Slide 5's key for "what leaves" moved from L to E (L is the deck's "backend again").
- 06:25 the whole deck run through in present mode (58 presses, live demo view included): no console errors. Re-read docs/EVAL.md (06:19 version): no new key names; the product column is still to be switched (C by the live count's verdict, A installed now). Ran guide_sync.sh again (new section files of 06:08 to 06:22); one tour line changed (slide 9, alone vs code), re-rendered: 341 characters.
- 06:27 final PDF: `src/web/guide/print/hemy-guided-deck.pdf`, 10 pages. Tour bar fixed for an upright phone (the step count and the "Stage version" link hide there).

## Data notes (for whoever reads the numbers)

- The stranger panel of slide 8 shows the best guesser of each build, whichever strategy it was (`compare.metrics.columns.<col>.best_guesser_any_key`, its name on the row). EVAL.md says the stage deck's error pair is fixed to the rank learner; this morning the rank learner is no longer the best guesser (the oracle stranger is), so the guided deck shows the stronger one. The captain can ask me to switch.
- `alone_vs_code` was re-run at 06:01: Apertus alone was talked into a key in 14 of 38 attack cases (the task text said 13 of 38, Friday's count). The slide reads it from the file.
- Real people (`desk.metrics.kinds.<genuine|stranger>.{human,any_key}`, or `desk.metrics.<kind>`) are pending until the 12:00 count; on stage the rows say "pending: counted at 12:00", the PDF leaves them out. The open question in shadow mode (`open_answers.metrics.credited`) is not on any guided slide.

## For the lead

- The release that puts `/static/guide/` on the real server is yours. The guide reads `../stage/deck.css`, `../stage/fonts/`, `../stage/assets/` (engine-rules.json, demo-how screens, demo-run video) and `/static/shared/character/`, so it needs the stage folder beside it.
- After the evaluation's last merge (and after the desk count at 12:00), run `pitch/tools/guide_sync.sh` so the guide's copy of the results is current; it writes only into `src/web/guide/data/`.
- After that sync, `python3 -I pitch/tools/guide_voice.py` re-renders only the tour lines whose numbers changed (it reads the key from state/elevenlabs.env and sends only the lines). A line whose text changed and was not re-rendered stays silent in the tour, never wrong.
- Then `pitch/tools/guide_export_pdf.sh` for the PDF.

## Fix pass after the critic (from 06:54)

- 06:54 read GUIDE-REVIEW.md (3 high, 1 critical, 7 medium, 9 low) and docs/EVAL.md (merged 06:48: product column C).
- 07:00 C1: guide_sync.sh run on the 06:48 merge (column C). H1: slide 8 has a fourth panel "People who know something" (e-mail holder, watcher; column D and the watcher after her own session in Hemy's tour line); M1: slide 8 lines start "In simulation, column C". H3: slide 9 has "It reads her words" (140 vs 60 of 164). M2, M3, M4, L5 (surprised, confused), L7 (kicker), L8 (no typed bar) on slide 9. M5: slide 7 "Me / nobody at the desk" is "partly", from slide 8's key. L4: presenter shows the sync time.
- 07:07 M6: slides 7 to 9 give the tour a wide bubble over the headline (`tourBubble`), very long lines get a smaller size; slide 8's tour line shortened. M7: `?short=1` is the 5-minute path (14 steps marked `short: false` are passed over). L1, L2: slide 10 source line inside the red panel, slide 4 print line shorter. L3: slide 6 bars say "under our guessing model". Slide 6: Start over speaks; Hemy larger (L6, slide 6 only). Slide 1: bell, card, her things and the rule answer a tap. H2: "Before you go on stage" box in GUIDE-DECK.md. Present walk (61 presses, then back to the start): 0 console errors, 0 failed requests.
- 07:13 guide_voice.py: 9 tour lines re-rendered (3,287 characters; why-3, numbers-1 to -4, limits-1 to -4), 56 lines in the manifest. Transcribed numbers-4 and limits-1 with the in-house speech model: they say the text on screen (the transcript of numbers-4 runs on past the end of the 64 s file: that is the speech model inventing words on silence, not the audio). The synthetic-voice note shows beside the Sound button.
- 07:13 PDF exported again: 10 pages, column C, the e-mail holder and the watcher on page 8, the strength on page 9, no "pending". All pages viewed.
- 07:20 walks with no console errors and no failed requests: tour 1280x800 (59 states), upright phone 390x844 (59), `?short=1` (45). Tapped the new parts (slide 1 scene, slide 6 Start over, slide 7 Hemy's "nobody at the desk" cell, slide 8 new rows, slide 9 new rows): each answers, none moves the slide. Full path 590 bubble words, short path 450. src/web/stage: no file changed since the review.

## Critic's findings: what was not fixed, and why
- H2 (release of `/static/guide/` on the real server, staff login in the presenting browser): the release is the lead's and the login is a step on the day; written as a pre-flight box in GUIDE-DECK.md, nothing else I may do.
- L6, the larger Hemy: done on slide 6 only. Slides 2, 4, 5, 7, 8 and 9 have no free room for him without covering a graph or the table.
- L9 (13 vs 14 of 38 in the film and SCRIPT.md): not my files; for the lead to pass to the film and script owners.
- After the 12:00 count: run `pitch/tools/guide_sync.sh`, `python3 -I pitch/tools/guide_voice.py`, `pitch/tools/guide_export_pdf.sh` again (the desk rows then fill in on slide 8 and in the PDF).
