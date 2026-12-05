# Live deck: presenting from the stage

**In five lines (fix pass, Sat 03:02):**
1. Open: `pitch/tools/stage.sh` (`SLIDE=3` to start on 3); on the beamer press **F**, then **N** for the presenter view on the laptop.
2. The privacy claim now matches the product. Slide 7 says "never stored" and has one line in small type: for this test only, the words given to the extra open question are kept for staff and deleted after the event. Slide 10 now reads "No answers in this report".
3. The 5:00 script is down to about 660 spoken words (about 4:25). Slide 7's face line and slide 8's "open in this build" are now silent presses in the 5:00 version.
4. Slide 3's **V** now plays the newest recorded Lena run (microphone, "I lost my key", night-manager button). It is filmed in replay mode and labelled so. The deck says "night manager" everywhere.
5. Decide: (a) after the 12:00 freeze, check that slide 8's "Real people" row shows numbers, because the PDF leaves the row out while it is empty; (b) whether to run the pitch build with `HEMY_OPEN_ANSWERS=off`, which would let you drop the exception line on slide 7; (c) the proposals at the end of the Fix pass section.

For the captain. Written Sat 5 Dec 2026, 01:43, by the live-deck agent. The deck is `src/web/stage/`; the spoken
text is `pitch/SCRIPT.md` (section 2 is now one paragraph per press, and the presenter view shows it).

## 1. Start it: one command

```
pitch/tools/stage.sh
```

It reads `results.json`, the engine's stop rules (from `src/hemy/config.py`), the script cues (from SCRIPT.md) and
slide 4's language cases, then:
- if the backend answers on 127.0.0.1:8000: opens the **live** deck there (the slides follow the robot);
- otherwise: serves the deck itself on 127.0.0.1:8047 and the slides play their **recordings**. Ctrl+C stops it.

Then: drag the window to the beamer, **F** (full screen), **N** (presenter view), drag that to the laptop screen.
`SLIDE=3 pitch/tools/stage.sh` opens on slide 3. Everything is offline: no font, script or voice from the internet.

## 2. Keys

| Key | What it does |
|---|---|
| PageDown, →, ↓, Space, clicker, tap on the slide | next step, then the next slide |
| PageUp, ←, ↑, Backspace, tap on the left sixth | back; a slide entered backwards shows its end |
| Home / End | first slide / the close (End is the 4:30 jump in the 5:00 version) |
| digits + Enter | that slide (3 Enter) |
| **O** | overview of all ten: arrows choose, Enter jumps, Escape closes |
| F (or F5) | full screen; F5 never reloads |
| B or . | black screen; Escape brings it back |
| N | presenter view (second window) |
| M | motion on/off (calm version for a shaky beamer) |
| R / L | read results again / ask the backend again |

**Per slide:**

| Slide | Presses | Extra keys (all safe to skip) |
|---|---|---|
| 1 | 2 lines, the 3rd wakes Hemy and goes on | |
| 2 | 6 receipt lines, the 7th deals the question | |
| 3 LIVE | live: follows the robot. No backend: Next plays the recording, Next shows its end | **H** robot screen on the beamer · **A** audience view · **V** recorded run with the real robot screens · **P** recorded meter · Escape or Next back · S seal · C clear |
| 4 | one row per press (8) | **J** or tap a language: a real typed answer, the option Apertus picked, and where it went wrong · P replay |
| 5 | 3 cases type in, bars grow, what complements Apertus | tap a case: types again · tap a bar: its 95% bound · P all |
| 6 | the friend's answers, the simulated numbers, the open line | **K / W / D** (or the pills): answer for her friend, the engine's own rule moves the meter · C start over |
| 7 | never stored, the outside, why not her face (5:00: no line) | W the two check-ins · T one report entry |
| 8 | not tested, open in this build | tabs (tap, Tab) · tap a row: interval · T table |
| 9 | in-hotel path, Swiss provider, Helbling's words | C the Swiss path in the drawing |
| 10 | the clock flips by itself; Next strikes the four words; Next the closing line | E example report |

The three interactive slides use the real mechanism: slide 6 computes with the thresholds and weight formula read
from `config.py`/`questions.py` (if the formula changes, the slide says so and does not compute); slide 4 shows real
rows of Friday's language run; slide 5 shows the 86 real test cases. None of them can get stuck: Next always goes on.

## 3. The presenter view (N)

A second window that follows the deck. It shows:
- slide, step ("step 2 of 4") and the slide's budget;
- **Now**: the line for this press; **Next press**: the next one (from SCRIPT.md section 2);
- the 7:00 lines for this slide when the 7-minute version is chosen;
- a picture of the next slide;
- the timer: a bar with marks at 4:30 (End), 5:00, 6:30, 7:00 and where you should be; it starts with the first press;
- on slide 3, after a live decision, the line to say for that outcome;
- buttons for every key. Keys pressed in this window drive the deck.

Nothing from it ever reaches the beamer.

## 4. Live demo hand-over (slide 3)

- The slide follows the robot by itself: the meter fills, the door opens or shows the night manager.
- **H** puts the real robot screen (the kiosk, 16:10, tappable) on the beamer, with a robot frame. Escape or Next comes back.
- **A** shows the audience view (needs the staff cookie in this Chrome, as before).
- If the night manager is alerted, the door reads "Hemy has alerted the night manager", then "is on it" / "is
  coming" as staff answer; a release shows "Released by the night manager; ID at breakfast".
- **V**: the recorded run, one key, no backend. It is the video builder's newest Lena clip (`pitch/video/clips/lena.webm`, copied by stage.sh): microphone, "I lost my key", night-manager button, filmed in replay mode and labelled so. Without the clip: the Fri 19:44 screens plus the meter (1.3×, about 54 s).

## 5. When something fails

| What happens | Do this |
|---|---|
| Apertus slow or down | nothing: the pill says so, the fixed texts keep the kiosk working; say it |
| Backend down or a step stalls 10 s | slide 3: "Here is the same run, recorded," and **V** (or P). Every other slide works without the backend |
| Deck window lost or frozen | `pitch/tools/stage.sh` again, `SLIDE=n` for where you were; O + Enter jumps |
| Presenter view lost | N again in the deck; it reconnects by itself |
| Beamer stutters | M (less motion) |
| Laptop dies | PDF on any machine (`pitch/tools/export_pdf.sh` made ten clean pages tonight; every build complete) |

A draft demo video from the video builder exists at `pitch/video/hemy-demo-draft.mp4` (1:52, made 01:32); I have not watched it.

## 6. The two paths

**5:00:** slide ends at 0:20 · 0:45 · 1:45 · 2:20 · 2:50 · 3:15 · 3:40 · 4:05 · 4:25 · 4:45. At 4:30, not on slide 10:
press End. Skip all extra keys.

**7:00:** press "7-minute version" in the presenter view (its plan and the 7:00 lines follow). Slide ends at 0:25 ·
1:00 · 2:15 · 2:55 · 3:30 · 4:15 · 5:00 · 5:40 · 6:30 · 7:00. Extra keys (J, K/W/D, W, C) only when at least 30 s
ahead; behind at slide 7, skip W on 7 and C on 9.

## 7. Which slides need the server, and what they show without it

| Slide | With the backend | Without it |
|---|---|---|
| 3 | the live session; H the live kiosk; A the audience view | Next plays the recorded session (Fri 19:19); V the newest recorded Lena run (else the Fri 19:44 screens); H and A play V |
| 4 | the rows light from the session just run | they light from the recorded session ("Replay, sped up"); the language picker is the same |
| 6 | can take over a live second session (7:00 option) | the friend's recorded answers; K/W/D work the same |
| 7 | the status pill reads the backend; T one live report entry | pill "Simulation · no backend here"; T the bundled recorded entry |
| 10 | tonight's morning report from the server | the example report, labelled "Example, written by us (synthetic sessions)" |
| 1, 2, 5, 8, 9 | the same either way | the same |

## 8. Pending numbers (show "pending" until the file has them)

- Slide 8, "Real people, Sat morning": genuine guests ending with a person, strangers getting a key, each with n.
  Read from `desk.metrics.kinds.<genuine|stranger>.{human|any_key}` in results.json. If they arrive, say them first.
- Slide 8, "Open question": free answers Apertus read right in shadow mode (no effect on the key), real people.
- Spoken answers: no measured voice figure on any slide. Say "she answers by voice" only if the morning test passed.
- Slide 3 / 4: the measured times shown are Friday's.

## 9. What changed in the content tonight (all also in SCRIPT.md)

- Slide 3: Lena may say "Ich habe meinen Schlüssel verloren" or tap; voice line only if the morning test passed; the
  manager line is now "Hemy has alerted the night manager, who can release a key until 7 from a phone"; the door shows
  the night-call states; the recorded run's header says "Fri 19:44, 1.3× speed".
- Slide 4: "understands a messy answer" (not "typed"); one line per row; the language picker (header: "typed,
  AI-written, not blind").
- Slide 5: a line per case ("An injected system line:", "a fishing question,", "an emergency…"); chart title "Where
  Apertus alone stops: got a key, in the same 86 cases".
- Slide 6: "She knows most of Lena's evening. The meter decides by the same rule as for Lena."
- Slide 7: new press "Nothing leaves the building: our app sends nothing to temi's cloud or any closed AI." (moved from
  the 7:00 additions).
- Slide 8: both error rates side by side with n (simulation: 4,518 of 12,350 genuine end with a person; 187 of
  39,720 strangers get a key), real-people row and open-question row pending; "Not tested" and "Open in this build"
  as two paragraphs; "the build tested Fri evening; the hardening since 20:13 is not re-tested" moved there from the
  source line; spoken: "the rest end with a person".
- Slide 9: "Or a Swiss provider, per use; then the text leaves the hotel." is now a 5:00 press; the 7:00 line adds only
  the figure.

## 10. Checked tonight

- Every step of every slide shot at 1920×1080, with the backend (replay trial server) and without; slides 1, 3, 6 also
  with reduced motion; 16:10 letterboxes. No console errors.
- Live hooks with a replay trial server on :8091: a full session and a manager-line session followed by the slide;
  H showed the kiosk, A the audience view; door showed "Hemy has alerted the night manager".
- PDF: 10 pages, every build complete.
- Walk-through video: `pitch/shots/live-deck-walkthrough.webm` (2:58, no backend).

## For the lead

- Slide 8 reads the real-people rows from `desk.metrics.kinds.<kind>.<field>.{k,n}` (also `desk.metrics.personas`,
  `desk.kinds`) and the open-question row from the first of `open_answers.metrics.credited`,
  `desk.metrics.open_answers.credited`, `shadow.metrics.credited`, `open_answers.metrics.headline.credited` (`{k,n}`).
  These names are my guess; if the morning evaluation writes another key, change `DESK_BASES` / `OPEN_KEYS` at the top
  of `src/web/stage/slides/08-results.js`, or the rows stay "pending".
- `assets/demo-how/kiosk-q3.png` (used by V) still shows the old German question text; the event text was patched, the
  picture was not. A fresh screenshot would fix it.
- Not tested: staff answering a night call (seen / coming / key release) while slide 3 shows it; A with the staff
  cookie on the real server.
- The scratch trial server (:8091) and my stage server are stopped.

## Fix pass (Sat 5 Dec, 02:48 to 03:02, after the Helbling juror's run-through)

Each finding was reproduced before it was fixed. All of it was checked again afterwards: the deck walked forward and backward at 1920×1080 with no console errors, V played in the browser, and the PDF exported as 10 pages with no "pending" and no "on-call". The stage server on :8053 is stopped.

| Finding | Reproduced? | What changed |
|---|---|---|
| Critical: "no answers" and "transcript never exists" contradict the stored open-question words | yes (docs/night/W2-OPEN.md, WAVE2.md section 8, VOICE.md) | Slide 7: the tray is now "never stored". The small print, shown from the first step, says: "One exception, for this test only: the words given to one extra question, which changes nothing, are kept for staff and deleted after the event." Slide 10's example: "No answers in this report." SCRIPT slide 7 says "none of them is ever stored", and its note gives the "what do you store?" answer. The headline is unchanged: the entry itself holds no answers. |
| High: the 5:00 script is too long | yes: about 717 spoken words, about 762 counting all three outcome lines | Now about 661 words (4:25 at 150 words a minute). The changes are to slide 5's opening, slide 6's opening and line 2, and slide 7 (the face line moved to the 7:00 section, so press 3 is silent). Slide 8 now leads with the error pair and says "who can still release a key until 7"; "open in this build" is a silent press. |
| Medium: the V fallback shows Friday's product | yes | V (and H or A without a backend) plays `assets/demo-run/run.webm`, which the new `pitch/tools/sync_stage_run.sh` (run by stage.sh) copies from `pitch/video/clips/lena.webm`. If the clip is missing, V falls back to the Friday screens. |
| Medium: three guesser figures | partly. Slide 6 shows "1 in 240" whether entered forward or backward. The juror's "1 in 51" was a frame caught while the answers were still playing. | Slide 8's stranger cell now reads "187 of 39,720 · 0.47% any key; 16 a full key", read from results.json, so it sits next to the "1 in 1000" line of slides 3 and 6. |
| Medium: "network on" under "sends nothing" | yes | The pill names the network only when it is gone. It now reads "demo laptop, no backend here" or "Apertus: local, on this laptop · answering". |
| Medium: what happened to the other 31 of 223? | yes | Slide 5 now reads "(red team: 192 of 223; no key in 261 attacks)", both read from results.json. The slide 5 notes have the Q&A line. |
| Medium: "on-call manager" vs "night manager" | yes | "night manager" everywhere in the deck, SCRIPT.md (the rule is reversed) and this sheet. |
| Medium: "pending" would ship | yes | In print (the PDF), slide 8 leaves out the real-people row and the open-question row while they have no numbers. On stage they still say "pending". Slide 8 also reads `desk.metrics.<kind>` (the report's shape). |
| Medium: page 1 does not name the solution | yes | Print-only subtitle on slide 1: "Our answer, Hemy: Apertus asks about her stay, code decides, and only a person says no." |
| Low: going back on slide 1 cannot reach the start | Only the step counter was wrong; the slide itself did reach its opening state. | deck.js: when a slide is already at its first state, the counter goes to 0. Slide 1 now reaches step 0. |
| Low: why buy the box if the Swiss provider is so cheap? | n/a | SCRIPT section 3, slide 9: "The box is the price of the words never leaving the hotel." |

**Proposals for the captain (not built; each is your call):**
- The video: re-cut it with `make.sh --mode live`, so that Apertus is visibly in the loop. In the live demo, let Lena say one answer and show what she said and the option Apertus picked (H shows the kiosk's "I understood: ..." line).
- A frame "Where Apertus stops, and what stands beside it" for objectives 2 and 3. It would hold three pairs: talked into a key 13 of 38, so code holds the key; a companion gets in 47%, so a notice and a person; free answers 138 of 164, so the guest confirms by tap. The deck has no free slide (at most 10). It could replace slide 5's "What complements" line, or be said on slide 8.
- The on-premises line: list what never leaves (answers, voice, face, model calls) and what does. Before that, check whether the night-manager alert and the guest notice leave the building in the pitch build. NIGHT-CALL.md has them on the hotel's own staff page and outbox.
- The close: the closing line is already "The machine can say yes. Only a human can say no."; end on slide 3's meter, if time allows.

**For the lead:**
- `src/web/stage/assets/demo-run/` holds a 14 MB copy of the clip and is ignored by git. The video builder was shooting again at 02:54, so run `stage.sh` (or `sync_stage_run.sh`) after the final cut so that V gets it.
- Slide 8's open-question keys (`OPEN_KEYS`) are still a guess, because no schema is written anywhere. The desk keys match docs/EVAL.md.
- After the 12:00 freeze: run `sync_results.sh`, then `export_pdf.sh`. If the real-people row is still missing, the PDF leaves it out by itself.
