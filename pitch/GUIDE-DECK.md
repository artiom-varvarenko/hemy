# The guided deck: Hemy walks you through it (one page for the captain)

A second deck beside the current one (`src/web/stage`, `pitch/LIVE-DECK.md`). Same slide engine, same keys, same
presenter view; on every slide Hemy himself (the real rig) talks in a speech bubble, points at what he explains,
thinks while a graph draws, celebrates at a key, reassures at the hand-over. Ten slides. The current deck is unchanged.

> **Before you go on stage (live demo through the guide)**
> 1. The lead releases the build with the `src/web/guide` folder, so that `/static/guide/` answers on the real server
>    (at 07:00 it answered 404 there; the preview on 8048 has no backend, so slide 3 can only play the recording).
> 2. In the presenting browser, open the staff link (`/staff?key=...`, from the lead) once. Without the staff login the
>    live meter on slide 3 does not move at all (the critic saw this on a trial server).
> 3. Open the guide on the real server, go to slide 3, press **D**: the pill must say **Live**. Escape returns to Hemy.
> 4. If the pill does not say Live: present the recording (Next plays it) and say "a recorded session".

**Addresses**
- On stage (present): `/static/guide/index.html`. Preview now: http://127.0.0.1:8048/static/guide/index.html
- Tour, for someone alone (Next/Back on screen, longer explanations, everything clickable): `/static/guide/index.html?tour=1`. Preview: http://127.0.0.1:8048/static/guide/index.html?tour=1
- Presenter view: N (or `?notes=1`). Calm version: M, or `?motion=0`.
- **5-minute path:** `/static/guide/index.html?short=1`. Next passes over 14 steps (marked `short: false` in the slides);
  everything else is the same. Use it at 17:30, and at 15:00 if the demo runs long.

**Keys** (as in the current deck): Next = PageDown, →, Space, clicker, tap · Back = PageUp, ← · Home/End · digits + Enter ·
O overview · B black · F full screen · N presenter view · M motion · R/L results/backend again.

| # | Slide | Next presses | Try it (all safe to skip) |
|---|---|---|---|
| 1 | 01:07, locked out, nobody at the desk | 4 | Hemy greets, points at Lena's card and empty hands, wakes up · tap the bell, the card, her things or the rule |
| 2 | Is this the guest of that room? What a hotel must not ask | 4 | tap any item: Hemy says why |
| 3 | What I can do, by night and by day; hand-over to the live demo | 5, then the demo | the 5th press opens the live demo view by itself: the current deck's slide 3, unchanged (its meter follows the robot; without the backend Next plays the recorded session; its keys H, A, V, P, S, C work as before). Next after the demo goes to slide 4; Escape back to Hemy; **D** opens it again. On Hemy's slide: tap a tile · **H** robot screen · **V** recorded run |
| 4 | One night, from "I lost my key" to a key or a person | 6 | tap a step: the real screen, who does it (code or Apertus), what it never sees |
| 5 | Apertus understands, code decides, a person says no | 5 | tap a part: what it sees and never sees · **E** (or the button) what leaves the hotel |
| 6 | The evidence meter, the engine's own rule | 4 | Lena, a stranger, her friend (tap) · **K W D** answer for anyone · **C** or the button: start over |
| 7 | Why questions about her stay: ID scan, face match, SMS/e-mail code, PIN, calling a person | 4 | tap a column, a row or a cell: Hemy explains, including what the others do better |
| 8 | Both errors, side by side, Friday evening's build beside this morning's; strangers who guess; **people who know something (the e-mail holder, the watcher): my weak point** | 5 | tap or hover a row: count, n, 95% interval, what it was measured on |
| 9 | What Apertus does well (typed answers, against no model), where it stops, and what stands beside it (objectives 2 and 3) | 5 | tap a limit or a row |
| 10 | 07:00. "I can say yes. Only a human can say no." What comes next | 4 | tap a line of the morning report |

Timing in the presenter view: 4:40 for the 5-minute version (20 s spare for the demo, as now), 7:00 for the long one.
Measured at 07:20: the full path has 56 bubble states and 590 bubble words; `?short=1` has 42 states and 450 words
(about 3:15 read aloud), plus the demo. Rehearse the short path once with the timer.
In the 5-minute version say only the bubble line of each press; the tour's longer text is for reading alone.

**Numbers.** None is typed. All are read from the results through `pitch/tools/guide_sync.sh` (evaluation merge plus
this morning's section files). Pending now: real people at the desk (slide 8) until the 12:00 count. On stage they
say "pending: counted at 12:00"; the PDF leaves them out. Run `pitch/tools/guide_sync.sh` after every new merge.

**PDF** (10 pages, end state of every slide, Hemy visible): `pitch/tools/guide_export_pdf.sh [out.pdf]`
(default `src/web/guide/print/hemy-guided-deck.pdf`).

**Sound (tour only).** All 56 tour lines are rendered in the film's Hemy voice (the cloud voice service, made for this
presentation). After the first click they play, Hemy's mouth follows the sound, and the bar says the voice is
synthetic; Sound turns it off. The stage version never plays sound. The product itself uses no cloud service.

**What you decide**
1. Which deck at 15:00 and at 17:30: this one or the current one. Which one goes into the PDF.
2. Content that differs from `pitch/SCRIPT.md`:
   - Hemy speaks in the first person; the presenter mostly reads his bubble.
   - The current deck's slide 9 (one box in the back office, the cost) is not in this deck. Slide 7 (the comparison with other ways) and slide 10's "what comes next" are new. "What comes next" uses the two questions for Helbling from the 7:00 version of slide 1.
   - Slide 8 shows the best guesser of each build, whichever strategy it was (in column C this is the rank learner on both evenings). Since 07:00 it reads column C, the product column of EVAL.md. **Genuine guests sent to a person are worse than on Friday, with intervals that do not overlap: Hemy says so ("Worse than Friday. I say so.").** Be ready for that question.
   - Slide 8 also shows the people who know something: someone with the booking e-mail and someone who watched her evening. Hemy calls them his weak point. His tour line names column D (a stay fact for every key) and what it costs genuine guests; which column is the product is your ruling.
   - Slide 9 starts with a strength (typed answers read right with Apertus, against exact matching with no model) before the limits. It reads alone-vs-code from the 06:01 re-run: Apertus alone was talked into a key in one more attack case than the script's Friday count. Read the slide, not the script.
   - Slide 7: "nobody at the desk" is now "partly" for Hemy too, because in simulation a share of genuine guests still ends with the night manager (the cell reads it from slide 8's key). Hemy says "three partly".
3. If the lead switches the product column again, run `pitch/tools/guide_sync.sh` after the switch; slides 6 to 8 follow by themselves.

**Layout check (run it after every change of numbers or slides, e.g. at 12:00).**
`node pitch/tools/guide_layout_check.mjs` opens the preview (8048) in a headless browser, walks every step of every
slide on stage, in the tour and in the print view, and measures what a person would see: a ring crossing or touching
another ring, text or a dot, or lying under the bubble or Hemy; a pointed-at part with no ring; Hemy looking away from
it; the bubble or Hemy over any text, number or mark; bubble text out of its bubble, a tail not pointing at Hemy;
text spilling out of its card, cut, closer than 4 px to the card's edge, overlapping other text, crossed by a drawn line
or hidden under something; text under 16 px (20 px: note); the step's own text dimmed; a word split across lines or one
word alone on a headline's or the bubble's last line; content off the canvas, over the 72 px margin or the source line;
misaligned rows and unequal gaps; a step that changes nothing, or looks different after Back then Next; the tour bar
over the slide; a print page with parts still hidden. It reads only the rendered page and changes nothing.
- Takes about 5 minutes. Faster: `--slides 3,7`, `--mode present` (or `tour`, `print`, `both`), `--no-backforward`.
  `--shots` keeps a PNG of every step, `--out DIR` says where (default `/tmp/guide-layout-check`). `--help` lists all
  checks and what it cannot see (text inside screenshots, glyph outlines, meaning).
- It prints one line per step with a count per kind, then every defect with its slide, step, text and canvas
  coordinates; `DIR/report.json` has the same. Exit code 0 = no defect, 1 = defects, 2 = the deck did not load.
  Notes (deliberate dimming, the tour bubble over a headline, boxes in the margin) never fail the run.
- Run it alone on the laptop: one browser, it waits if less than 3 GB of memory is free.
