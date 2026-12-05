# Presenting the Hemy deck

This file covers how to present the 10-slide stage deck, live or without the backend, and how to export the PDF again after `results.json` changes.

**The other pitch files:**
- what to say: `SCRIPT.md`;
- every number's source: `FACTS.md`;
- the slide spec: `STORY.md`;
- the jury: `JURY-LENS.md`;
- how a slide is built: `src/web/stage/README.md`.

| File | What it is |
|---|---|
| `hemy-pitch-draft.pdf` | the deck's static print state: 10 pages, 1920 × 1080 px, fonts embedded (the submission file) |
| `shots/final/` | each slide in present mode at its last step, no backend; slide 8's Red team and Fine-tune tabs; slide 9 with the Swiss provider |
| `SCRIPT.md` | the 5:00 and 7:00 script, the live demo, the fallbacks, the 15 hardest questions |
| `data/results.json` | the merged evaluation results the slides read (written by `src/tools/eval/merge_results.py`, never by hand) |
| `tools/` | `stage.sh`, `stage_server.py`, `serve_static.sh`, `sync_results.sh`, `sync_engine.py`, `sync_script.py`, `sync_stage_cases.py`, `sync_stage_run.sh`, `export_pdf.sh`, `shoot_final.mjs` |

## 1. Open the deck

**Use Chrome**, on the presenting laptop, with the beamer as a second screen (extended, not mirrored).

**One command:** `pitch/tools/stage.sh` brings results, the engine's rules, the script cues, slide 4's language cases and slide 3's recorded run (V, `sync_stage_run.sh`) up to date, opens the live deck if the backend answers on :8000, and otherwise serves the deck itself on :8047 with its recordings. The captain's sheet is `pitch/LIVE-DECK.md`.

| Situation | URL |
|---|---|
| Live, with the backend (port 8000) | `http://127.0.0.1:8000/static/stage/index.html` |
| No backend: replay and simulation | run `pitch/tools/stage.sh` (or `pitch/tools/serve_static.sh`), then `http://127.0.0.1:8047/static/stage/index.html` |
| One slide | add `#3` (or the slide key, e.g. `#live`) |
| The print state in the browser | `index.html?print=1`, or `?print=1&only=9` for one slide |

**Set up the screens:**
1. Drag the deck window to the beamer.
2. Press **F** for full screen. The stage is 1920 × 1080 and letterboxes to any screen.
3. Press **N** for the presenter view and drag it to the laptop screen. It follows the deck: slide and step ("step 2 of 4"), the line for this press and the next press (from SCRIPT.md section 2), the 7:00 additions, a picture of the next slide, a timer bar with marks at 4:30 (End), 5:00, 6:30 and 7:00 that starts with the first key press, and buttons for every key. Keys pressed in it drive the deck.

**Network:**
- The deck loads nothing from the internet: fonts, pictograms and recordings are in `src/web/stage/`. It runs with Wi-Fi off.
- Say "Wi-Fi off" on stage only after acceptance test 5 passed and FACTS records it.

## 2. Keys

**Everywhere:**

| Key | Action |
|---|---|
| → ↓ PageDown Space (clicker), or a tap on the slide | next step, then the next slide (a tap on the left sixth goes back; taps on buttons, tabs and cases do their own thing) |
| ← ↑ PageUp Backspace Shift+Space | back. A slide entered backwards shows its end state. |
| Home / End | first slide / last slide. End is the 4:30 jump to the close in the 5:00 version. |
| digits, then Enter | go to that slide (e.g. 3 Enter) |
| F or F5 | full screen (F5 never reloads) |
| O | overview of all ten slides: arrows choose, Enter jumps, Escape closes |
| M | reduced motion on/off (also `?motion=0`, and on by itself when the system asks for reduced motion) |
| B or . | black screen; Escape brings it back |
| N / Shift+N | presenter view (second window) / notes over the stage (never on the beamer) |
| R | read `results.json` again and redraw the slide |
| L | ask `/api/health` again (after starting the backend) |
| G | layout grid |

**Per slide** (the notes window lists them too):

| Slide | Steps (Next) | Keys |
|---|---|---|
| 1 | 2 lines appear; the 3rd Next wakes Hemy and goes on | |
| 2 | 6 steps print the receipt, the 7th deals the question (it rolls through the four languages) | |
| 3 LIVE | live: the slide follows the kiosk by itself. Without the backend: Next plays the recorded session, Next again shows its end | P recorded session now · H the robot screen on the beamer (live kiosk, 16:10) · A audience view · V recorded run with the real robot screens (no backend needed; H and A play it without the backend) · Escape or Next back to the slide · S seal (impostor attempts: the meter moves only after the decision) · C clear, wait for the next guest |
| 4 | one row at a time (8), then on. While "Understands" is lit, the numbers give way to the language picker | J or a tap on a language: a real typed answer from the language run, the option Apertus picked, and a wrong one where there is one · P plays the session again |
| 5 | 3 cases type in, the bars grow, what complements Apertus | tap a case: it types again · tap a bar: its 95% bound · P plays it all |
| 6 | the friend's answers and her key until 07:00 with Lena's notice; the simulated numbers; the open line | K knew it · W wrong · D didn't know (or tap the pills): the engine's own rule (read from config.py by `sync_engine.py`) moves the meter · P play · C start over · S seal · V rebuild the last live session. Pills hidden with `?pills=0`. |
| 7 | never stored, the outside, why not her face (5:00: no line) | W the two check-ins · T one report entry |
| 8 | not tested, open in this build | tabs: tap or Tab / Shift+Tab · tap a row for its 95% interval · T table view |
| 9 | the in-hotel path, the Swiss provider, Helbling's words | C the Swiss-provider path on/off (or tap the dashed slot) |
| 10 | the clock flips by itself; Next strikes key, phone, ID and face; Next shows the closing line | E example page instead of the live report |

## 3. Live, replay or simulation

The deck asks `/api/health` when it loads (L asks again). The badges always say which state you are in:

| State | When | What the slides do |
|---|---|---|
| **Live** | the backend answers in live mode | slide 3 follows the kiosk over `/api/stream`; slide 4 lights from the session's real porter events; slide 6 takes over a second session on the same room; slide 10 asks `/api/staff/report` and labels the page "Written by Apertus" only when Apertus wrote it |
| **Replay** | the backend runs with `HEMY_MODE=replay`, no model | the same pages; the badges read Replay |
| **Simulation** (no backend) | a static server, or `?sim=1` | every slide uses its recordings (slide 3: the session of Fri 19:19) and the bundled `results.json`; the badges read Replay or Simulation |

**The staff cookie (live, hardened build):**
- Once the hardened build runs on port 8000, clients without the staff token get only the public events.
- Before presenting live, open `http://127.0.0.1:8000/staff?key=<token>` once in the presenting Chrome. The token is in `state/staff.token`, or in `HEMY_STAFF_TOKEN`.
- Without it, slide 3's meter never moves.

**Before a live pitch:** set the night clock and reset the night (`SCRIPT.md` section 4).

**URL flags:**
- `?sim=1`: behave as if there were no backend;
- `?motion=0`: no motion (the deck also follows the OS's reduced-motion setting);
- `?auto=1`: slide 10 runs its steps by itself;
- `?pills=1`: slide 6's answer pills;
- `?numbers=1`: slide numbers. They are off by default.

**Chrome versions:** the deck is Chrome 106-safe, the robot's browser, but present it from the laptop's Chrome.

## 4. Re-export the PDF after `results.json` changes

The slides read their numbers from `src/web/stage/data/results.json` at run time, so a new merge changes the slides by itself. The PDF and `FACTS.md` do not change by themselves.

1. **Copy the merge into the stage:**
   - The eval roles merge `pitch/data/results.json`.
   - `pitch/tools/sync_results.sh` copies it to `src/web/stage/data/results.json`.
   - The export below runs it too. During a live night, press R in the deck after the copy.
2. **Export:**
   ```
   pitch/tools/export_pdf.sh pitch/hemy-pitch-draft.pdf
   ```
   It prints `index.html?print=1` with headless Chromium from a private static server (no backend) and reports pages and size.
3. **Check:**
   ```
   pdfinfo pitch/hemy-pitch-draft.pdf     # Pages: 10, Page size: 1440 x 810 pts (= 1920 x 1080 CSS px)
   pdffonts pitch/hemy-pitch-draft.pdf    # only Archivo and InstrumentSans, every row "emb yes"
   pdftoppm -r 96 -png pitch/hemy-pitch-draft.pdf /tmp/hemy-page   # 1920 x 1080 PNGs: look at every page
   ```
   On every page, check:
   - nothing overlaps;
   - no "measured tonight / pending" tag is left where a number now exists;
   - every number is one FACTS names.
4. **Update `FACTS.md` section R.**
   - Each entry names its `results.json` path. When a value moves, change the entry, and the notes or `SCRIPT.md` lines that say it.
   - A new section needs its own entry before any slide or script line uses it, for example the desk test (`desk.json`) or voice (`voice.json`, written 21:39, not merged yet).
5. **Shoot the final screenshots again:**
   ```
   pitch/tools/serve_static.sh &       # port 8047
   node pitch/tools/shoot_final.mjs pitch/shots/final
   ```
   Then stop the server (`kill %1`) and look at every shot.

**What follows `results.json` by itself:**

| Slide | What | FACTS |
|---|---|---|
| 4 | the measured block: typed answers understood, step time | R2, R3 |
| 5 | the four bars and the genuine line | R1 |
| 6 | the watcher's two bars | R6 |
| 8 | Simulation, Red team, Fine-tune; a Desk tab appears once desk results exist, and opens first | R4–R8, K2 |
| footers | "results.json generated …" on slide 8 | |

A missing key prints the dashed "measured tonight / pending" tag instead of a number. A missing section hides its tab on slide 8.

## 5. Before the pitch

- **Projector check, at the venue:**
  - resolution;
  - the night field must read as dark red, not brown;
  - the source lines (26 px) must be readable from the back row.
- **Rehearsal:** the 5:00 version, with a timer.
- **Live:** the steps in `SCRIPT.md` section 4.
- **Backup:**
  - the recorded session (P on slide 3) works without the backend;
  - the backup video is not recorded yet;
  - the PDF works on any machine.
