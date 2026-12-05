# Captain's sheet: working notes (Sat 5 Dec 2026)

Notes of the "captain's sheet" role, written as the work goes. Files of this role:
`pitch/CAPTAIN-SHEET.md` (bound result), `pitch/captain-sheet.src.md` (source with placeholders),
`pitch/tools/captain_sheet.py` (binder), this file; scratch in
`/tmp/claude-1000/s/965696757333/scratchpad/texts/sheet`.

## Done

- 07:30 Started. Read REMEASURE.md, LIVE-COUNT.md (end), GUIDE-DECK.md, docs/EVAL.md, compare.json structure,
  bind_results.py, the guide slides' say lines (1-10; slides 8 and 9 build their lines from the results).
- 07:34 Read the values for A, B and Friday in compare.json (by column), the section files' shapes (Wilson objects come as
  {k,n,rate,lo,hi}, {k,n,rate,ci95} and {k,n,p,lo,hi}), the red team's rerun state (e2e live 0 of 25 at 07:28,
  replay 0 of 261 at 07:26, both at column C's settings, staff login off) and desk_count.py's keys.
  Facts that shape the sheet: in A the e-mail holder ("I don't know" on the rest) gets a key in 7,500 of 12,350 and the
  desk-guest watcher in 6,147 of 10,080 (3,312 until check-out); B stops the e-mail holder, not the watcher.
  (These are read here for planning only; the sheet binds them by key.)
- 07:38 Wrote `pitch/tools/captain_sheet.py` (own binder; the formatting copies `fmt_pct` from
  `src/tools/report/bind_results.py`, nothing imported from there) and `pitch/captain-sheet.src.md`.
  Bound `pitch/CAPTAIN-SHEET.md` at A: 57 keys bound, 0 unresolved; desk.json not there yet (section 3 item 5 and the
  "real people" answer say "pending: counted at 12:00").
- 07:38 Page count (headless Chromium, A4, 8.6 pt, MemAvailable 8.4 to 8.8 GB before each run): 2 pages at A and at B,
  and 2 pages with a synthetic desk fixture (scratch `fake-results/desk.json`, invented counts, layout only) at A and
  at B; page 2 holds 55 to 59 of about 65 lines, so 6 to 10 lines spare. PDFs and trial builds are in the scratch
  folder only.
- 07:38 Read both builds (A and B) end to end; fixed the sentences that read wrong at B (the e-mail holder's "never a
  key until check-out" next to 0 keys; the cost line now says "instead of"). C and D also bind with 0 unresolved.

## How it works

- One variable: line 1 of `pitch/captain-sheet.src.md`, `@PRODUCT = A`. For B change it to `@PRODUCT = B` and run
  `python3 pitch/tools/captain_sheet.py` (from `hemy/`). `--column B --out /tmp/x.md` tries a column without editing.
- Simulated numbers: `compare.metrics.columns.<P>.personas|limits|best_guesser_*` only; `simulation.json` is never read.
  "OTHER" is the column that differs from P only in `HEMY_KEY_NEEDS_STAY_FACT` (A<->B, C<->D).
- Desk numbers appear when `pitch/data/results/desk.json` exists and `metrics.window.labelled_outside_window` is 0;
  otherwise the sheet says "pending: counted at 12:00" (or the tool warns that the count must be redone). Same command
  before and after 12:00, no edit.
- Red team end to end: shown only from the rerun with the staff login off (`generated_at` >= 07:08 and
  `run.e2e_live_server.health.staff_auth` false). The 06:10 values cannot appear.
- Live sections' setting: the tool reads `src/data/eval/sat/live_timeline.jsonl` (read only) for the newest stage of
  the section that ended before the section file was written, and maps its settings to a column. If that is not P,
  the sheet adds "run at column X's settings (at P: being measured again)"; the note drops by itself once the file is
  rewritten at P.
- "Where is it worse than Friday": computed, not written: the rows of a fixed list (genuine guests first, then by size)
  whose 95% intervals do not overlap, Friday against P.
- Every run prints keys not resolved (printed as **pending** in the sheet), conditional keys not there yet, and warnings.

## For the lead

- At 07:38 the red team's end-to-end numbers (0 of 261 replay, 0 of 25 live) and alone vs code are column C's runs; the
  sheet marks them so. Re-run the tool after they are measured at A (or after any new result); nothing else to do.
- After 12:00: `desk_count.py`, then `python3 pitch/tools/captain_sheet.py`. Read the tool's output for warnings.
- A PDF for printing: `python3 pitch/tools/captain_sheet.py --pdf <path>` (checks MemAvailable >= 4 GiB first, one
  headless Chromium, closed when done). I did not write a PDF into `pitch/` (not in my list of files).
- Not on the sheet, on purpose: cost per room (FACTS I3/I4 are typed estimates, in no results file).

## After the critic (Sat 5 Dec 2026, 08:20, role "texts fix")

The sheet was stale (bound 07:37) and the tool printed "column unknown" for the red team; both fixed, rebound at
08:19, 2 pages at A and B (also with made-up desk numbers in scratch). What changed and why, finding by finding:
`docs/report/REWRITE-NOTES.md`, section "After the critic". In short: "In simulation, column P" on every simulated
number; nothing is "sent" (the notice is written; a hotel would send it); "Was this you?" is not a defence against the
e-mail holder; the desk line says the real server ran setting A; both prompt formats for Apertus alone; Piper is Hemy's
own voice (off today); seven new juror questions; "Details:" lines under long answers. Rebuild after every new result
and before printing: `python3 pitch/tools/captain_sheet.py --pdf /tmp/captain-sheet.pdf`.
