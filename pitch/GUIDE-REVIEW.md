# Guided deck: review by a Helbling juror and a sceptical checker

Written by the "deck critic" agent, Sat 5 Dec 2026, 06:27 to 06:55. I edited nothing except this file.
Deck reviewed: `src/web/guide` as served by the preview on 8048 (data synced 06:25), plus a scratch copy with
the 06:28 merge (column C) and a trial server of my own on 8046 (replay mode, scratch data, now stopped).
Screenshots and logs: `/tmp/claude-1000/s/965696757333/scratchpad/morning/deck-critic/` (present/, back/, tour/,
phone/, misc/, pdf/).

## Verdict as a juror

This is the strongest thing team SPARK has shown me. Hemy really is the guide. He is on every slide and every step,
his face changes with the story (sad when Lena is locked out, thinking over the graphs, celebrating at a key, a wink
at the end), and every diagram I tapped answered me. The deck answers all three of our objectives and shows both
errors side by side with counts, n and intervals. It says where Apertus stops (14 of 38 attacks alone, 70% on free
answers) instead of hiding it. That is rare and it scores. Three things would cost points with me today. First, the
deck still shows column A, but your evaluation now names column C as the product. So the PDF disagrees with your own
EVAL.md. Second, the stranger graphs show only people who guess. Your own report calls the booking-e-mail holder the
design's weakest point (28% got a key, column C), and the deck never shows that number. Third, Apertus's strength
against a baseline is missing (140 of 164 typed answers read right, against 60 of 164 with exact matching and no
model). As it stands I would score it high on use of Apertus and on honesty, and a little lower on false positives,
because I would have to find the hard case myself.

## What I checked, and how

- **Present, 1920x1080**: 59 forward presses with a screenshot at each step, then all the way back (53 presses,
  every step came back in order). 0 console errors, 0 failed requests. The live demo view opens at the 5th press on
  slide 3. Without a backend, Next plays the recording. Next after the demo goes to slide 4.
- **Tour**: 1280x800 and 390x844 (upright phone), 57 steps each, 0 errors. Next/Back work on screen, and the voice
  note sits beside the Sound button. I transcribed two tour voice files (limits-1, limits-2) with the in-house
  speech model. They say exactly the text on screen.
- **Every click target** (slides 2 to 10, 122 targets): 121 made Hemy say something new. The one that did not:
  slide 6 "Start over" (silent reset). Slide 1 has no click target, though the builder says all 10 slides are
  interactive.
- **Overview (O), the N overlay, the presenter window (?notes=1, its Next drives the deck), M (toast "Reduced motion:
  on"), B, digits + Enter**: all work, no errors.
- **The data drives the numbers**: in a scratch copy I changed three values (genuine guests to a person 4,965 to
  1,234; Apertus alone 14 to 17 of 38; 8B blind 210 to 222 of 300). Slides 8 and 9 and Hemy's lines followed. With
  the 06:28 merge (column C), slides 6 and 8 switch by themselves to "column C, six questions at most".
- **With a backend** (my own trial on 8046, replay mode, scratch data): after the browser logged in as staff, the
  demo view followed a real session (meter, "Tonight: a key", key until 11:00), then a manager session ("Tonight: a
  human"). H showed the live kiosk. Escape and Next went to slide 4. **Without the staff login the meter does not
  move at all** (I checked that first).
- **The current deck**: `src/web/stage` is the same as `state/release/src/web/stage`, except `data/results.json`
  and a Friday `__pycache__` in `assets/open-close`. I walked it once on 8048: all 10 slides, 52 presses, 0 errors.
- **PDF** `src/web/guide/print/hemy-guided-deck.pdf` (06:26): 10 pages at 1440x810 pt, readable, no "pending",
  no desk row. **Its numbers are column A** (see C1).
- **Timing**: 53 presses in present mode. The bubble lines come to 544 words, the presenter's "say" lines to 774.

## Findings, most serious first

### Critical

**C1. The deck and the PDF show column A; the product column is now C.**
- Where: `src/web/guide/data/results.json` (synced 06:25, before the 06:28 merge) and the PDF of 06:26 (slides 6
  and 8).
- What: on 8048 and in the PDF, slide 8 says "genuine guests sent to a person: 2,959 of 12,350 = 24% this morning"
  and "best guesser 223 of 30,134 = 0.74%" (column A, "+2 questions if close"). EVAL.md (merged 06:28) says
  column C: 4,965 of 12,350 (40.2%) to a person, best guesser rank_learner 185 of 39,720 (0.47%). With C, Hemy's
  own line says "Worse [than Friday], and the intervals do not overlap. I say so." That sentence is honest and
  correct, and the captain must expect to say it. Slide 6 loses "2 more while between the bars" in C.
- Fix: `pitch/tools/guide_sync.sh`, then `python3 -I pitch/tools/guide_voice.py` (only numbers-1 and numbers-2 no
  longer match the voice), then `pitch/tools/guide_export_pdf.sh`. Repeat after the 12:00 count. Nothing in the
  slides needs to change; I checked column C in a scratch copy.

### High

**H1. Strangers who know something are missing from the numbers, and from the PDF entirely.**
- Where: slide 8 (strangers by strategy) and the PDF. Slide 6 shows the watcher only on stage, in small type at the
  very bottom edge, at the "her friend" step.
- What: slide 8 says "Six ways to guess: every one stays under the 1 in 100 bar". The six are all pure guessers. The
  holder of the booking e-mail who taps "I don't know" got a key in 3,463 of 12,350 (28.0%, column C). EVAL.md calls
  this "the design's weakest point", and its must-not list 5 forbids an "attackers did not get in" message without
  the e-mail holder. The watcher who went first got a key in 4,441 of 10,080 (44%, C; 61% in A). The PDF prints
  slide 6 in Lena's state, so neither number is anywhere in the PDF.
- Fix (smallest): on slide 8, add a third panel or two rows below the strategies, titled "Strangers who know
  something", with `simulation.metrics.personas.email_holder_dk.any_key` and `...demo_watcher.any_key`, using the
  same rateRows. Include them in print. Hemy's line: "Someone with her booking e-mail, or who watched her evening:
  that is my weak point. So every key sends 'Was this you?'."

**H2. The live demo through the guide fails unless two things happen first, and the captain's sheet names neither.**
- Where: `pitch/GUIDE-DECK.md`, `pitch/GUIDE-NOTES.md`.
- What: (a) `/static/guide/` is not on the real server (8000 answers 404). The lead must release it, or the captain
  presents from 8048, which has no backend, so only the recording plays. (b) The presenting browser must be logged
  in as staff (`/staff?key=...` once). Without that, the meter never moves (seen on my trial). The stage deck's
  slide 3 notes carry this pre-flight; the guide's sheet does not.
- Fix: add a "Before you go on stage" box to GUIDE-DECK.md: release with the guide folder, open the staff link once
  in the presenting browser, open slide 3, press D, check the pill says Live. The release itself is the lead's.

**H3. Apertus's strength is never shown against a baseline.**
- Where: slide 9 (all limits) and slide 5 (no numbers).
- What: the jury scores "how clearly its strengths *and* limitations are demonstrated". The deck has many limits and
  no measured strength. EVAL.md may-use 8 has it: typed answers in nine languages, Apertus with our rules 140 of
  164 (85.4%) against exact matching without a model 60 of 164 (36.6%). That is the one number showing that the
  model earns its place.
- Fix: on slide 9, add a first row pair to "Languages and voice" (or a fourth small graph): "Apertus reads her
  words: 140 of 164; without a model: 60 of 164". Keys:
  `language_latency.metrics.listener.overall.porter.accuracy` and `...overall.replay.accuracy`. Say "AI-written
  answers, not speech".

### Medium

**M1. Bubble lines on slide 8 say "this morning", not "in simulation".**
- Where: `08-numbers.js` T.genShort and T.strShort.
- What: these are the lines the captain reads aloud. EVAL.md's must-not list 2 forbids any simulated rate without
  "in simulation" and the column. Only the small source line says "Simulation".
- Fix: start both lines with "In simulation, column C:" (the column name from compare.metrics.headline_column).

**M2. Slide 9's first graph mixes two directions under one title.**
- Where: `09-limits.js` c1.
- What: the title is "Talked into a key? attack cases that got a key", but rows 3 and 4 are genuine guests who got
  a key (9 of 30 alone, 30 of 30 with code), where higher is better. A juror reads "30 of 30" as 30 attacks got in.
  Also, 30 of 30 is for our 30 written cases; in simulation only 60% of genuine guests get a key. A sceptic will ask
  why.
- Fix: subtitle "attacks that got a key (lower is better) · genuine guests who got one (higher is better)". In the
  tap text for gB, add "30 written cases, not the simulation".

**M3. "Voice, wrong: 0 of 127" reads as "voice answers never wrong".**
- Where: slide 9, third graph, and its bubble ("By voice, wrong when I decided: 0 of 127").
- What: it is the spoken *language* that Hemy picked wrong in 0 of 127 recorded clips. Spoken lost-key answers were
  not measured (must-not 9). The tour line also says "Every item was written by an AI, not spoken by guests". That
  is wrong for the voice rows: they are recorded human speech from public datasets.
- Fix: labels "Spoken language, picked wrong" and "Spoken language, asked". Bubble: "...picked the wrong spoken
  language in 0 of 127 recorded clips". Tour: "The typed items were written by an AI; the voice clips are recorded
  speech from public datasets, not guests."

**M4. The 70B "met it" without its caveats.**
- Where: slide 9, tour line limits-2 and the 70B row.
- What: "Only 70B, event gateway met it: 263 of 300 ... not in the hotel." Must-not 14 requires "with pricing,
  through the event's gateway, one run, the category class above its 5% bar". The last part (6 of 80 bare category
  words credited, 7.5%) is missing everywhere.
- Fix: append "with pricing, one run, and it still credited 6 of 80 bare category words, above its 5% bar"
  (key `core_task.metrics.apertus_70b...` for the 6 of 80). Also fix the grammar: "Only the 70B met it".

**M5. Slide 7 looks built to win.**
- Where: `07-why.js` row "Me", column "Nobody at the desk".
- What: we chose all six columns, so "Mine passes them all" invites the obvious objection. The "Me" cell says "yes:
  a person only for the hard cases". But in simulation 40% of genuine guests (column C) end with the night manager,
  and that is not "only the hard cases". The "What it does better" column is good and fair. Sources are named per
  slide but not per cell.
- Fix: change that cell to "partly: 4 in 10 genuine guests still reach a person, in simulation", read from the
  same key as slide 8. The line then becomes "Mine passes them all, with three partly", which is more believable.

**M6. In the tour at 1280x800, the long bubble covers the graph it explains.**
- Where: slides 8 and 9 (and 7, step 3), tour mode.
- What: the bubble box is sized for the full text before it types. On slide 9, step 2, it hides the title of "Free
  answers" and of "Languages and voice". On slide 8 it hides the strangers panel's header.
- Fix: in the tour, on slides 7 to 9, place the bubble under the headline on the left, or use the phone-style panel
  under the slide for any width below 1400 px.

**M7. The 5-minute version is tight.**
- What: 53 presses. Bubble lines only: 544 words, about 3:50 at the pace numbers allow, plus a live demo of about
  60 s, plus the hand-over: 4:50 to 5:10. The presenter's "say" lines (774 words) do not fit at all. Slide 3 is
  planned at 60 s for 5 capability steps plus the whole demo.
- Fix: a 5-minute path of about 35 presses. Skip slide 2 steps 1 and 2, slide 4 steps 1 to 3, slide 5 step 3,
  slide 7 steps 1 and 2, and slide 10 steps 1 and 2 (or skip slide 7 in the 5-minute version). Rehearse once with
  the timer.

### Low

- **L1.** Slide 10 (stage and PDF): the source line "(GDPR Art. 22 ..." is cut off under the white panel. Shorten
  it, or keep it inside the red panel.
- **L2.** PDF page 4: Hemy's bubble covers the end of "I never say no. Only a person can".
- **L3.** Slide 6: the 1 in 1,000 and 1 in 100 bar labels on the meter do not say "under our guessing model" on
  the slide itself (only in notes and the tour). EVAL.md must-not 1 says rank_learner beat that model in column C.
  Add "(our model)" to the two labels.
- **L4.** The presenter view reads "results.json generated 2026-12-04 21:28". That is the merge stamp of the 06:25
  sync, while the numbers are this morning's section files. After a re-sync it shows 06:28. Better: show
  guide_sync.at.
- **L5.** Two of the rig's one-shots are unused: `surprised` (slide 9: "talked into a key") and `confused` (slide 9:
  free answers). The captain asked for all the animations.
- **L6.** Hemy is small on slides 2 and 4 to 9 (about 120 px high at 1920). The captain asked to feature him as much
  as possible. On slides 1 and 10 he is large and works well. Consider a larger Hemy on slide 6 (he "plays" the
  meter) and at the hand-over on slide 3.
- **L7.** Slide 9 says the challenge's objectives only in the notes. A small kicker, "Helbling objectives 2 and 3",
  would let a juror tick them off.
- **L8.** Slide 9: the bar falls back to a typed 0.85 when the file has no `bar`. That is harmless, but it is a
  typed number.
- **L9.** The task text (and possibly the film and SCRIPT.md) says 13 of 38 for Apertus alone. The file says 14 of
  38 since the 06:01 re-run. The deck reads it correctly. Tell the film and script owners.

## Objectives and criteria: where each is answered

| Item | Where in the guided deck | Visible? |
|---|---|---|
| Objective 1: how Apertus contributes | slides 4 and 5 (words questions, reads words, screens; never decides), slide 3 | yes |
| Objective 2: its limits | slide 9 (14 of 38 alone; 70% free answers; languages) | yes, add the caveats of M3 and M4 |
| Objective 3: complementary approaches | slide 9 cards (code, tap, person), slide 7 | yes, but not named as objective 3 (L7) |
| Innovation | slides 2 and 7 | yes |
| Use of Apertus: strengths and limits | slides 5 and 9 | limits yes, strengths missing (H3) |
| Low false positives and negatives | slide 8, both errors side by side, n and intervals | yes, but no e-mail holder or watcher (H1) |
| No data leaves the premises | slide 5, E: the alert and "Was this you?" leave; nothing else | yes, said exactly |

Honesty checks that passed: "Apertus is never told which option is right" (never "never sees the answers"); the
fine-tuned 8B is "not deployed"; the 70B is "off premises, ran once"; every rate has k of n; "not blind" is on the
graphs; the cloud voice service note is in the tour bar and the stage version plays no sound; real people are "pending" on
stage and absent from the PDF.

## The three changes that would most raise the score

1. **Re-sync to column C and rebuild the PDF and the two voice lines (C1).** This is three commands. Without it,
   the PDF contradicts EVAL.md and the film.
2. **Put the hard strangers on slide 8 and in the PDF (H1).** Add the e-mail holder (28%) and the watcher (44%),
   with Hemy saying "that is my weak point, so every key sends 'Was this you?'". A juror who finds them in EVAL.md
   on their own will trust the rest less. If we show them, it becomes a point for honesty.
3. **Show one strength of Apertus against a baseline (H3) and add the pre-flight for the live demo (H2).** The
   140 of 164 against 60 of 164 is the clearest evidence for "meaningful use of Apertus". The staff login and the
   release decide whether the live demo moves at all.

## Not done, and why

- I did not test the live path against the real server (8000) or the robot: not mine to touch. I tested it on my
  own replay-mode trial (8046) instead, with API sessions from `src/tests/e2e/smoke.mjs`, not with a tablet.
- I did not listen to the audio. I transcribed two of the 54 voice files and compared them with the text.
- I did not check engine-rules.json changes on slide 6 (I only changed results.json in the scratch copy).
- My pkill of the scratch static server also ended my own shell once (exit 144). Nothing else was affected. The
  port was free afterwards, and the trial was stopped with `release.sh --port 8046 --stop`.
