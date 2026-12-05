# Report rewrite notes (role "report writer", Sat 5 Dec 2026)

Started 07:29 (by `date`). Scratch: /tmp/claude-1000/s/965696757333/scratchpad/texts/report

## Done

- 07:29 Friday's source, bound file, PDF and the report tools copied to `docs/report/friday/` before any change.

## In progress

- 07:33 Read: report, tools, CHANGES, FIX, EVAL, REMEASURE, RECOUNT, LIVE-COUNT, FINETUNE-READER, TEMI-106 (head), voice EVAL (head), RUNBOOK 1-2 and 8 (settings), CONTRACT 1, challenge text (report must give: architecture and data flow showing no data leaves the premises; guardrails and context restriction; every model, development and runtime, with version, role, limits).
- Checked in the code / process list: the "Was this you?" notice is written to the `outbox` table (masked e-mail, room, time); nothing is mailed. The night-manager alert is a card on `/staff` (hotel network); nothing is sent by phone or SMS. Both voice services (8010 real, 8210 test copy) run `run_voice.sh --no-piper`: no Piper in the product at the desk. GlotLID is off by default in the voice service.
- Plan: bind_results.py gets a product-setting variable (`<!-- report-var P = A -->` at the top of the source; `--var P=B` overrides for a test build), `${P}` in placeholders, `{{if ...}}` blocks (variable tests, `bound`, key tests), formats (`|cell`, `|pct`, `|kn`, `|who`), percentages from k and n.
- 07:41 First complete build (setting A): 6 pages, every key bound except the desk test (12:00) and Friday's e-mail-holder-dk row (not run on Friday; the cell says "not run"). New tools: bind_results.py (variable, blocks, formats, percentages from k and n), build_pdf.sh (`--setting`, memory check, page count, pending list), fig_night.py -> fig-night.svg. Now: second pass (intervals on every rate, Table 2 cells, figure arrow, what got worse since Friday, legal basis).
- 07:50 Second pass: Table 2 cells on two lines (% then k/n and interval, `|cell2`), short strategy names under the best guesser (`|whoshort`); figure arrow moved clear of its text; summary no longer says "nothing leaves the hotel"; insider paragraph and "what got worse since Friday" added; legal basis (FADP Art. 31(2)(a), Art. 21; GDPR Art. 22; EDPB 11/2024) in section 5. Binder: format names may hold digits (a `|cell2` was printed raw before), any `{{...}}` the binder does not understand is now a warning, lists can be entered by text (`editor.live_parts.~red_team+end_to_end,_live.column`), conditions take `PATH~=TEXT`. The setting of each live part is now printed where it is not the product setting, read from `editor.live_parts` (merged results).
- 07:55 Third pass and both builds read page by page as a juror (A and B, 6 pages each). Red team at A (07:53) and alone vs code (07:44) are now in; compare.json 07:54. Added: the setting of every live part where it is not the product setting (from `editor.live_parts`), with a guard for a results file older than the run the editor lists; "none of this covers people who know the stay" in 4.2; the desk test's switches (hotel-wide pause off, open question in shadow mode); FIX.md items 2, 9, 11 in section 6; Table 1 "never sees: the right options" (EVAL's must-not 6); the fine-tune sentence no longer says "better" alone (must-not 13). Binder: a per-section file newer than results.json now counts (warning printed); conditions compare times (`PATH>=PATH2`, `PATH<PATH2`). Filled desk test checked with a synthetic desk.json in scratch (not in pitch/data): every desk sentence appears, impostor and knower sentences drop separately.

## How to build

    cd /home/user/projects/hack-apertus-basel/hemy && src/tools/report/build_pdf.sh

One command: binds `technical_report.md` into `technical_report.bound.md`, prints the product setting, every pending key and every warning, writes `docs/report/technical_report.pdf`, prints the page count (exit 3 above 6 pages). Before Chromium it waits for 4 GiB MemAvailable (up to 10 min, then needs 3.5 GiB). `--png DIR` writes page images. `--setting B` builds a test copy at B into `docs/report/setting-B/` without touching the source or the official PDF.

**A ruling for B:** change line 1 of `technical_report.md` to `<!-- report-var P = B -->` and run the command. Nothing else.

**Pages:** 6 at A and 6 at B (07:55); page 6 is about 40% empty, room for the desk test's five sentences.

## Pending, and which keys fill it

Filled by `src/tools/eval/desk_count.py` at 12:00 (it writes `pitch/data/results/desk.json` and `open_answers.json`; the binder reads those files directly, a merge is only needed for the deck). Rebuild with the same command; no edit.

- 4.3: `desk.n`, `desk.metrics.participants`, `desk.build`; `desk.metrics.genuine.any_key`, `.full`, `.recall`; `desk.metrics.impostors.any_key`; `desk.metrics.knowers.any_key`; `open_answers.metrics.credited`, `open_answers.metrics.impostors_credited`. Each sentence drops out until its keys exist; the bold line "Counted at 12:00 ... pending in this build" shows while `desk.n` is missing.
- Table 2, Friday column, "Holds the booking e-mail, I don't know on the rest": `compare.metrics.columns.friday.personas.email_holder_dk.any_key` does not exist (that persona was not run on Friday); the cell says "not run". It stays so.

## Sentences that depend on the setting (P)

1. Header "Build:" line (A: a key until 07:00 may rest on booking facts; B: every key needs one right answer about the stay).
2. Summary, second paragraph: "product setting P", genuine guests, best guesser, watcher from column P; the e-mail-holder sentence (A: key until 07:00 in X; B: 0 of n, because every key needs a right answer about the stay).
3. Section 2, Stopping: the stay-fact sentence (A / B text); rank learner's mean 2^S from column P.
4. Section 3, "Alone, or behind code": a remark on the setting of the sessions, printed only when the editor's alone-vs-code parts are not at P (now: "Apertus alone in one message read sessions from setting C", with "being measured again at A" at A only).
5. Section 3, "Languages and speed": "(setting X)" after the live sessions, only when they are not at P (at B: "(setting A)").
6. Table 2: caption "Product: setting P"; "(product)" after A or B in the header.
7. 4.1 Genuine guests: "setting P gives genuine guests more keys but fewer keys until check-out" and the numbers of column P.
8. 4.1 Strangers: "In setting P, a stranger trying room after room ...".
9. 4.1 People who know something: A branch (e-mail holder gets a key until 07:00 in X; B takes it to 0; the captain's ruling decides) or B branch (0 of n; setting A: X; cost to genuine guests); the watcher from column P.
10. 4.1 What got worse since Friday: "In setting P"; at A it adds the colleague and the e-mail holder who guesses; at B the genuine guest after a stranger's try.
11. 4.2: the end-to-end setting remark (only when not at P, or when redteam.json is older than the editor's latest run; "at A they are being measured again" at A only); the in-process sims' setting from the editor.
12. Section 6, Weak points: (1) "the watcher and the e-mail holder" at A, "the watcher" at B; (2) genuine guests with the night manager, column P, "in simulation (setting P)".

Direction words typed by hand, true on the 07:54 numbers at A and B, to read again if the numbers move: "more keys but fewer keys until check-out" (genuine against Friday), "rarely got in", the list "all got in more often" in "What got worse since Friday", "fewer keys for genuine guests than in setting A" (B), "a genuine guest after a stranger's try got fewer keys" (B), "only" (Apertus alone, genuine guests). Design constants in the text come from `config.py` and `questions.yaml`, not from results (9.97, -4.32, 6.64 bits; 0.70 to 0.97; 3/10/30 min; 300 characters; 0.80; 30 s; 32 templates).

## For the captain

- Author names: the Team line says "Team SPARK" as told; add names there if the submission wants them.
- The A/B ruling: one line (above).
- Demo video link and repository link: not in the PDF; add a line under the header if the form wants them there.
- AI tools for the film and the deck: Table 3 lists the cloud voice service only (film and the deck's tour, never in the product). Add any other tool used for them (image, video, music).
- Which PDF goes into the ZIP: `docs/report/technical_report.pdf` (the official build). `docs/report/setting-B/` is a test build.
- After 12:00: run the build command once desk_count.py has written its files; read page 4 and 6.
- The desk test's setting is not recorded in desk.json; the report does not name A or B for it. If the real server was switched to B before or during the test, say so and I add a sentence.
- Section 5 gives "our reading, not legal advice" on FADP / GDPR / EDPB; cut it if you prefer.

## For the lead

- The red team at A (redteam.json 07:53) counts 0 of 81 live and 0 of 261 without a model: the same figures as the invalid 06:10 run, now with the staff login off, 0 errors, 0 skipped (budget 3000). The report prints them under its guard (`e2e_replay.errors==0`, live `staff_auth==false`). If you do not accept this run, say so; the sentence then needs a stricter guard.
- Setting remarks read `editor.live_parts` by words in the part names (`~alone_vs_code+main_run`, `~alone_vs_code+one-message`, `~language+live_sessions`, `~red_team+end_to_end,_live`, `~red_team+end_to_end_without`, `~red_team+random_taps`, `~red_team+planted`). Renaming a part drops its remark silently.
- The binder now takes a per-section file when it is newer than results.json and warns; the deck shows the merged copy until merge_results.py runs, so report and deck can differ in between.
- At 07:40 the editor listed the red-team sims at A while redteam.json (07:28) still held the earlier run; the report's guard said so ("a run before the one at setting A"). Consistent since 07:53.
- Alone vs code, one-message format of Apertus alone: still column C in the editor; the report says so.

## After the critic (Sat 5 Dec 2026, 08:06 to 08:20, role "texts fix")

Every finding of `docs/report/REVIEW.md` was reproduced against the files before it was changed. Scratch:
`/tmp/claude-1000/s/965696757333/scratchpad/texts/fix` (notes, bound copies, page images, filled-desk trial with
made-up `desk.json` / `open_answers.json` in `fake/`; never placed in `pitch/data/results`).

### The two build commands (the lead runs them at about 12:05, after `desk_count.py`)

    cd /home/user/projects/hack-apertus-basel/hemy && src/tools/report/build_pdf.sh
    cd /home/user/projects/hack-apertus-basel/hemy && python3 pitch/tools/captain_sheet.py --pdf /tmp/captain-sheet.pdf

The first writes `technical_report.bound.md` and `docs/report/technical_report.pdf` (the PDF for the ZIP) and stops
with exit 3 above 6 pages. The second writes `pitch/CAPTAIN-SHEET.md` and a print PDF (2 pages). A ruling for B: line 1
of `technical_report.md` becomes `<!-- report-var P = B -->` and line 1 of `pitch/captain-sheet.src.md` becomes
`@PRODUCT = B`; then the same two commands. Test builds without editing: `build_pdf.sh --setting B`,
`captain_sheet.py --column B --out /tmp/x.md`.

### Pages

Report: 6 at A (`docs/report/technical_report.pdf`) and 6 at B (`docs/report/setting-B/`), checked page by page
(images in the scratch folder `png-A/`, `png-B/`). With made-up desk numbers filled in: 6 at A and at B (page 6 has
about a third free). To make room for the critic's additions the body went from 10.5 pt / 1.25 to 10.2 pt / 1.22
(`report.css`), the three agent-helper rows of Table 3 became one, the FIX list was cut to its four guest-relevant
items, and the weak points point to 4.1 and 3.2 instead of repeating them. Sheet: 2 pages at A and at B, also filled.

### Still pending, and its keys

- 4.3 and sheet item 5 / "Tested on real people?": `desk.n`, `desk.metrics.participants`, `desk.build`,
  `desk.metrics.genuine.{any_key,full,recall}`, `desk.metrics.kinds.genuine.{any_key,human,not_decided}`,
  `desk.metrics.impostors.{any_key,not_decided}`, `desk.metrics.knowers.any_key`,
  `desk.metrics.window.{labelled_outside_window,unlabelled_in_window}`, `open_answers.metrics.{credited,impostors_credited}`.
  Both texts print the desk numbers only when `desk.metrics.window.labelled_outside_window` is 0 (else the report says
  "being counted again" and the sheet leaves them out with a warning). The count must be run with
  `--since 2026-12-05T01:00:00+01:00 --until 2026-12-05T05:00:00+01:00` (hotel clock; `docs/EVAL.md`).
- Table 2, Friday, e-mail holder who taps "I don't know": not run on Friday; stays "not run".

### What changed, finding by finding (numbers as in REVIEW.md)

1, 2 (sheet stale; "column unknown"): fixed. `timeline_col()` reads stage names with spaces as underscores; the sheet
was rebound at 08:19 and every number matches the files (13 of 38, 14 of 30 and 28 of 30, 27 of 52, 3 of 1,800, 0 of 81
at A). 3 (Piper): runtime row in Table 3 ("switched off on the real server today"; checked: both voice services run
`--no-piper`), the cloud voice service row says the product's own voice is Piper; same in the sheet. 4: items 2 and 3 start with "In
simulation, column {{P}}". 5: sheet says "writes" / "would send"; "Does anything leave the hotel?" now matches the
report. 6: the notice is no longer offered against the e-mail holder (report 4.1, 6, Figure 1 kept; sheet item 3 and a
new question); "tap here to block it" is said to have no function behind it. 7: "The real server ran setting A during
the test" in both (at B: "not the product setting B"). 8: report 4.3 is gated on the window and prints the undecided
and unlabelled counts (`|sum` of `not_decided`). 9: genuine guest's second try added (report "What got worse", sheet's
"worse" headline); compare.json lacks it, so the binders read the column's own summary in the folder compare.json
names for that column (`simraw.<col>` in the report, `raw:` in the sheet), never the headline file; cause not checked,
and the text says so. 10: "What is new" paragraph with the prior art (dynamic knowledge-based questions). 11: "In
place / Still needed" in 3.2. 12: watcher "a desk guest with a thin record (four events) ... party and check-out day";
e-mail holder "worst case". 13: sheet at B says "ran at column A, whose only difference is the stay-fact rule at the
decision", no promise of a new run (same for the red team). 14: both prompt formats given. 15: the Mac Studio named for
the one-message format, "these flips mix format and machine". 16: header says what was measured when. 17: all 30
turns, median 3,910 ms, p90 4,634 ms (`voice.test.latency.http_E2`). 18: reader limits sentence with the gateway 8B.
19: `--since/--until` in section 7. 20: "most results files". 21: sheet answers shortened, "Details:" lines. 22: seven
questions added. 23: face-check wording. 24: stranger room to room in "What got worse". 25: first name on the call
card. 26: public test copy named. 28: both emergency misses named. 29: "typed answers". 30: LoRA row split (reader NO-GO,
porter run 2 not deployed). 31: one rate format in "Languages and speed". 32: "Both runs were at setting A" / "These
sessions ran at setting A". Also fixed, not in the review: Figure 1 said Apertus is "blind to the answer" (close to EVAL
must-not 7); it now says "never told the right one" (`fig_night.py`, SVG rebuilt).

Left, with the reason: 27 (`outbox.status` defaults to "sent") and 33 (`reader.py` default URL) are code under
`src/hemy`, not mine; for the lead. The sheet's stage checklist now says: if `/staff` shows a notice as "sent", say
"written, not sent". 28, second half (the Swiss German miss turned into a "did not use the minibar" remark): not
checked in the rows, so not written. Layout: Table 2 still breaks between pages 3 and 4 (header repeats; no cut cells).

### Binder changes (`src/tools/report/bind_results.py`)

Section `simraw` (above), format `|sum`, and `PATH==PATH2` in conditions. Sheet tool (`pitch/tools/captain_sheet.py`):
`raw:` references, `NOEXTRA` (the column with P's stay-fact rule and no extra questions), conditions `rt_other` /
`avc_other`, formats `|kn` and `|short`, `worse:2-4`, and the genuine second try in the before/after list.

### Choices left for the captain

- A or B (one line in each source, above).
- The "What is new" paragraph names banks' knowledge-based questions as prior art and says Hemy shares their weakness
  against insiders. Keep it; it answers the innovation criterion honestly.
- The public test copy (Cloudflare tunnel) is named in section 5; cut the sentence if no juror gets that link.
- The film's and the tour's the cloud voice service voice is not Hemy's voice; Hemy is silent on today's server (Piper off). Say so
  if asked.
- The red team's end-to-end figures at A (0 of 81 live, 0 of 261 without a model, `redteam.json` 07:53/08:06, staff
  login off, 0 errors, 0 skipped) coincide with the invalid 06:10 figures. Both texts print them only from the valid
  rerun (guards on `staff_auth` and errors). If the lead does not accept the run, both guards need tightening.
