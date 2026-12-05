# Critic's review of the technical report and the captain's sheet

Written Sat 5 Dec 2026, 08:05 (checked with `date`). By the "texts critic" role. I changed neither text. Scratch and
evidence: `/tmp/claude-1000/s/965696757333/scratchpad/texts/critic/` (resolved key lists `list-A.txt`/`list-B.txt`, my
recomputation `verify-A.txt`/`verify-B.txt`, bound copies `report-A.md`/`report-B.md`, `sheet-A.md`/`sheet-B.md`,
page images `png-A/`, `png-B/`).

What I read: `technical_report.md` and its bound file and PDF (07:55), `pitch/CAPTAIN-SHEET.md` (bound 07:37) and its
source, `pitch/data/results/*.json` (compare 07:56, redteam 07:53, alone_vs_code 07:44), `docs/EVAL.md` (merged 07:56),
`docs/night/{FIX,RECOUNT,REMEASURE,TEMI-106}.md`, `docs/core-task/FINETUNE-READER.md`, RUNBOOK, and the code under
`src/hemy` (read only). No server or model was called.

## Verdict in one paragraph

The report's numbers are clean: every one of its placeholders resolves, and my own Wilson recomputation of every
k-of-n in it (A and B builds) gives 0 differences; no measured number is typed by hand. It is 6 pages at A and at B.
Its problems are claims and gaps: the model table leaves out Hemy's own speech model (Piper), the "Was this you?" notice
is offered as a defence against the e-mail holder although it goes to the e-mail holder's own mailbox, the desk-test
block does not say which setting the desk ran at, the "what got worse" list omits the genuine guest's second try,
and there is no sentence on what is new (innovation). The captain's sheet is **stale**: bound at 07:37, before
alone_vs_code (07:44) and the red team (07:53) were rewritten; five of its numbers no longer match the files. Rebuilding
it is not enough: the rebuilt sheet prints "run at column unknown's settings; at A: being measured again" (a tool bug),
and two of its "five numbers" break the must-not rule "a simulated rate without 'in simulation' and the column".

## Critical

1. **Sheet is stale; five numbers no longer match the files.** `pitch/CAPTAIN-SHEET.md` lines 12, 20, 27, 32, 41
   (bound 07:37). Now in the files: Apertus alone 13 of 38 attacks (sheet 14 of 38), genuine 14 of 30 (sheet 9 of 30),
   format flips 27 of 52 (sheet 30 of 52), "second try reusing what the first showed" 3 of 1,800 (sheet 0 of 1,800),
   red team live 0 of 81 at A (sheet 0 of 25 "at column C"). The "column C (at A: being measured again)" notes are now
   false: alone_vs_code and the red team were re-measured at A (EVAL "product column" table; timeline rows 07:34-07:53).
   Fix: rebuild after fix 2. Rebuild again after every new results file and before printing.
2. **Sheet tool bug: the rebuilt sheet says "column unknown".** `pitch/tools/captain_sheet.py` `timeline_col()` looks
   for stage names starting with `redteam_e2e_live`; the A rerun's stage is named `redteam e2e_live at column A`
   (space, not underscore), so it finds none, prints "unknown", and the sheet's red-team answer reads
   "(run at column unknown's settings; at A: being measured again)". Same at B. Fix: match both spellings (or read
   `editor.live_parts` from `pitch/data/results.json` as the report does), then rebuild.
3. **Report Table 3 ("Every model used ... the product calls nothing else") leaves out Piper.** The product's speech
   output is Piper (`src/hemy/voice/tts.py`: piper-tts 1.9.0, GPL-3.0-or-later, with espeak-ng; voices
   de_DE-kerstin and it_IT-paola CC0, fr_FR-siwis and en_GB-cori CC BY 4.0), listed in `docs/report/07-models.md`
   line 57 as runtime. The real server's voice service runs `--no-piper` this morning (process list; NOTES "Whisper
   only, no Piper"), so Hemy does not speak on the real server today, while the film and the deck's tour give Hemy an
   the cloud voice service voice. A juror who hears the film and reads Table 3 cannot tell what Hemy really sounds like. Fix: add a
   runtime row "Piper voices (rhasspy/piper-voices, CC0 / CC BY 4.0; engine GPL-3.0), speech output; off on the test
   server today", and in the cloud voice service row say "the product's own voice is Piper (above)". Add the same to the
   sheet's "Does anything leave the hotel?" answer.
4. **Sheet: two of the "five numbers" give simulated rates without "in simulation, column A"** (EVAL must-not 3).
   Item 2 (best guesser 223 of 30,134; odd one out 31 of 39,720) and item 3 (e-mail holder 7,500 of 12,350; watcher
   6,147 and 3,312 of 10,080; 18 of 6,048) carry no "in simulation" and no column. These are the lines the captain will
   say aloud. Fix: start both items with "In simulation, column {{P}}:" as item 1 does.
5. **Sheet: "every key sends 'Was this you?' to the booking e-mail" and "two things leave: the alert to the night
   manager's phone and 'Was this you?'".** Both are false today. The code writes the notice to an outbox table only
   (`engine.py` `_write_key` -> `outbox_add`; no mail code anywhere in `src/hemy`), and the night-manager alert is a
   card on `/staff`, on the hotel network; nothing leaves. The report (section 5) says this correctly, so the two texts
   now contradict each other. Sheet lines 13, 19, 31, 37. Fix for line 31: "In our prototype nothing leaves the
   laptop. In a hotel one thing would: 'Was this you?' (room and time) to the booking e-mail, through the hotel's mail
   server; the night-manager alert stays on the hotel network." Elsewhere say "would send" or "writes".

## High

6. **The "Was this you?" notice is no defence against the e-mail holder.** Report 4.1 ("People who know something")
   and section 6 weak point (1), sheet item 3 "Against it": the notice goes to the booking e-mail
   (`stay.email_masked`), which is the very mailbox the e-mail holder reads; often the booker (an assistant, a
   colleague) is not the guest at all. A Helbling juror will see this at once. Fix: say it plainly: "Against the
   e-mail holder the notice does not help (it reaches the same mailbox); setting B, the breakfast ID check and one key
   per night do." The notice text also says "tap here to block it", but there is no route that blocks a key
   (`api.py` has none); do not claim the guest can block it.
7. **Desk test (report 4.3, sheet item 5) does not say which setting the desk ran at.** The real server runs A. If the
   captain rules for B, both texts will put desk numbers measured at A under a "product setting B" header without a
   word. Fix: add the fixed sentence "The real server ran setting A during the test" (a fact, not a number) to the
   4.3 paragraph and to the sheet's desk line, or bind it from the desk count if it records the settings.
8. **Report 4.3 does not check the count's window.** EVAL: "Read `window.labelled_outside_window` before quoting any
   desk number: it must be 0." The sheet gates on it; the report prints whatever `desk.json` holds. Fix: wrap the
   desk sentences in `{{if desk.metrics.window.labelled_outside_window==0}}` (else "being counted again"). Also print
   the number of undecided attempts (`desk.metrics.unlabelled.not_decided` or the per-kind `not_decided`) next to
   "Rates count only sessions that ended with a decision".
9. **"What got worse since Friday" (report 4.1) omits a false-reject number.** A genuine guest's second try after a
   failed first: Friday 777 of 5,215 (14.9%), now 137 of 3,452 (4.0%; 3.4-4.7) at A
   (`simulation.metrics.limits.genuine_retry.second.any_key`; EVAL "What got worse"; RECOUNT finding 5 asked for it).
   The jury scores false negatives. Fix: one clause with the bound key, and why (a second try now goes to the night
   manager by design, if that is the cause; check before saying it).
10. **No innovation sentence in the report.** "Innovation" is a scored criterion; the report never says what is new.
    The sheet has it ("questions from what she did in this hotel since check-in, each answer weighted by how few of
    tonight's guests could give it, a stopping rule fixed in code, and a language model that runs the talk but cannot
    open the door"). Fix: put two sentences like that in the Summary, and name the nearest prior art honestly (dynamic
    knowledge-based questions, as banks use; known weak against insiders, which is exactly our weak point).
11. **Objective 3 is half answered.** "What stands beside Apertus (objective 3)" lists what exists. The challenge
    asks which complementary approaches are *needed*. The biggest open number, the watcher at 6,147 of 10,080 (61.0%),
    has no proposed complement at all. Fix: 2-3 lines: for the e-mail holder, setting B; for the watcher, e.g. a
    question whose answer only the guest's own phone or card shows (a call-back to the phone number on file, the
    door-lock log of the last entry, the key-card's last use), the night manager's video check, decoys fixed per stay;
    for the reader, a local larger model and a new blind set by people.
12. **The watcher's 61% is described more broadly than it was measured.** Report summary, Table 2 row, 4.1 and the
    sheet's "My partner" answer: the persona is "Teammate who watched the demo guest": a desk guest whose record holds
    four events, and the watcher also knows the check-out day and the party (`simulation.json` assumptions, persona
    `demo_watcher`, 96 target stays). The report says "someone who watched a guest all evening". Fix: "someone who
    watched a desk guest with a thin record (four events) and knows the party and check-out day". Similarly the e-mail
    holder is the worst case: "an e-mail showing all of these" booking facts; say "worst case".
13. **Sheet B build: "run at column A's settings (at B: being measured again)" for alone vs code.** Nobody will
    re-measure it at B, and B differs from A only at the decision (EVAL: the stay fact "does not change what the live
    sections measure until the last question"). Fix: at B print "ran at column A; the stay-fact rule acts only at the
    decision" and no promise.

## Medium

14. **Apertus alone, genuine guests: "only 14 of 30" is the harsher of two formats.** In chat turns Apertus alone
    gave 28 of 30 genuine guests a key, and 11 of 18 wrong-answer strangers (`alone_vs_code.metrics.headline.*.
    A_apertus_alone_chat_turns`). The report gives the one-message figures (14 of 30; 5 of 18) and the flip count.
    A juror who opens the file will say we picked the format that makes Apertus look worst on genuine guests. Fix:
    give both: "14 of 30 in one message, 28 of 30 in chat turns; and 5 of 18 or 11 of 18 strangers with wrong
    answers". It makes the argument stronger, not weaker. Same in the sheet item 4.
15. **Mixed machines are not named for alone vs code.** The one-message format (the source of 14 of 30, 5 of 18 and
    4 of the 38 attack decisions) ran on the Mac Studio (llama.cpp b11146, Metal) over the ssh tunnel on 18091; the
    report says "Every Apertus number in this report is for this file" and names the second machine only for the red
    team. Fix: one clause in "Alone, or behind code". If a juror asks where the second machine is: the team's Mac
    Studio, reached through an encrypted tunnel, synthetic texts only.
16. **Header "Numbers: measured on that build on Sat 5 Dec" is too broad.** The voice numbers (`voice.json`, Fri
    21:22 to Sat 01:15), the Whisper latency (A4, Fri 21:48, not repeated) and the blind reader test (Friday night's
    rows, recounted) were not measured on Saturday's build. Fix: "simulation, red team, alone vs code and languages
    measured on that build on Sat 5 Dec; voice and the blind reader test on Friday night (unchanged code)".
17. **Whisper latency picks the low-load subset.** "a median 3,860 ms per spoken turn (23 requests)" is the 23 of 30
    turns at load <= 8; all 30 give 3.91 s, p90 4.63 s (`docs/voice/EVAL.md` line 218). Fix: say "at low load; all 30:
    3.91 s".
18. **Reader limits that EVAL says to state next to any reader number are missing from 3.2.** Missing: the 70B (and
    the gateway 8B) ran at unknown precision, on a prompt tuned for the 8B, without the red-team set; base and tuned
    ran on different machines; typed text only. Table 3 has "precision not stated" only. Also worth one clause: the
    same 8B through the gateway read 226 of 300 (75.3%) against the local 4-bit 70.0%; precision may matter.
19. **Repro command for the desk count is wrong.** Report section 7: `tools/eval/desk_count.py` without
    `--since/--until`. EVAL: the real server's demo clock is moved to the night, so the count must be run with
    `--since 2026-12-05T01:00:00+01:00 --until 2026-12-05T05:00:00+01:00`; the default window counts nothing.
20. **"each results file records the hashes of the code it measured"** (report section 7) is false for three files:
    EVAL's code table says `alone_vs_code`, `compare` and `core_task` recorded no code hashes. Fix: "most results files".
21. **Sheet answers are too long for the stage.** "Where is it worse than Friday?" is about 120 words of numbers;
    "Five numbers" item 3 is four sentences; "Swiss German?", "Does it run on the temi?", "Why 8B?" run to two long
    sentences each. The captain cannot find or say these in five seconds. Fix: one headline number and one clause per
    answer; move the rest to a "details" line under it.
22. **Sheet: hard questions that are missing.** (a) "The notice goes to the booking e-mail, which the attacker
    reads." (b) "Is the voice in the film Hemy's voice?" (the cloud voice service in the film; Piper in the product, off today).
    (c) "How long does it take?" (about 6.5 questions; 1.7 s per step; about 3.9 s per spoken turn). (d) "Two guests at
    once?" (one model slot). (e) "What if Apertus is down?" (word list and exact matching; 30 s without the model).
    (f) "Is it lawful to use bar and minibar logs for this?" (the report's FADP Art. 31(2)(a) line). (g) "Why keep the
    extra questions if insiders get in more?" (the A-versus-C trade).
23. **Sheet "Why no face or ID?": "European guidance says the hotel must offer a way in without it."** The cited
    guidance (EDPB Opinion 11/2024) is about airports; "must" for a hotel is our reading. Say "European data-protection
    guidance on face checks asks for an alternative; Hemy is that alternative".
24. **Table 2 row and paragraph for the stranger going room to room** (71 of 4,000 nights at A, Friday 14) is in the
    "Strangers who only guess rarely got in" paragraph; a fivefold rise is a worse number and belongs with "What got
    worse" too (it is named there only as "the stranger going room to room").

## Low

25. Report section 5, "staff see per session the room, the outcome, how many questions ... which families": the
    night-call card also shows the guest's first name (FIX.md item 5). Add "and, on a call card, the first name".
26. Report section 5 omits the public test copy (`hemy.vexeralabs.com/try`, through a Cloudflare tunnel to port 8200,
    synthetic cards, live model). It is not the product, but a juror given that link sees traffic through a cloud.
    One clause: "a public test copy for teammates ran behind a Cloudflare tunnel on synthetic cards; not the product".
27. `outbox.status` defaults to `'sent'` (`store.py` schema), so `/staff` may show "sent" for a notice nothing sent.
    If `/staff` is shown on stage, say "written, not sent". (Code is not mine to change; flag for the lead.)
28. Report 3.2 "Emergencies": two were missed, the Swiss German one and a Spanish one ("Mis medicinas estan dentro,
    necesito la llave ahora mismo"). The text says "one it missed was Swiss German", which is true but reads as if the
    other did not matter. The Swiss German miss was also turned into a "did not use the minibar" remark.
29. Report Table 1, row "Read a typed or spoken answer": every number in that row is typed answers only. Add "(typed)".
30. Report Table 3: "NO-GO" for the Friday porter adapter (run 2) has no verdict in `finetune.json`; the reader
    checkpoint 200 has one (`core_task`). Say "not deployed" for run 2.
31. Report "Languages and speed" uses "92.9% (26/28; ...)" while the note under the summary promises "k of n
    (percentage; interval)". Use one format.
32. Two B-build sentences are clumsy: "These two runs were at setting A (without a model) and A (live)" and
    "Apertus alone in one message read sessions from setting A". Say "Both runs were at setting A" / "These sessions
    ran at setting A."
33. `src/hemy/open_reader/reader.py` defaults `READER_BASE_URL` to `127.0.0.1:18091` (the Mac Studio tunnel); the
    product passes the server's `LLM_BASE_URL` (18080 by default), so this only matters if `LLM_BASE_URL` were set
    empty. Not checked on the real server (I did not read `state/*.env`). For the lead, not the texts.

## Layout (report)

- 6 pages at A and at B (`pdfinfo`). Page 6 has about 40% free, so the desk sentences (about 5 lines) fit.
- Body 10.5 pt. Under 10 pt: tables 9 pt, Table 2's k/n lines 8.1 pt, the C/D note under Table 2 9 pt (a body
  paragraph), the header block 8.6 pt, the code block 7.8 pt, the references 8.5 pt, and the text inside Figure 1 about
  6.7 to 7.5 pt (SVG 13 to 14.5 units in a 1,000-unit viewBox at 182 mm). The figure is readable when zoomed, tight in
  print.
- Table 2 breaks across pages 3 and 4 (two rows and the header on page 4). No cut-off cells, no orphaned heading.
- Space that scores little: "Open from the night's fixes" (internal items such as "one live reply to 'I found a key'
  was wrong", "advice lines in the interim morning report"), the agent-helper rows of Table 3 (keep one line: "AI
  coding and writing assistants, closed, never at runtime"), and the duplicated weak-points list in section 6. That
  room would hold fixes 9 to 11.

## Must-not lists, line by line

EVAL.md "must not use" 1-19 and FINETUNE-READER.md "must not say":
- Report: no breach found. C/D numbers appear only labelled "not the product"; every simulated rate carries
  "in simulation"/"Simulated" and its setting; the 1-in-1,000 bound is called "not a guarantee"; no "blind" outside
  the reader set; "never told which option is right" is used, not "never sees"; planted evidence says "someone with
  the staff login"; the 70B's GO carries "with pricing, through the event's gateway, one run" and the category bar;
  "does not run on our premises"; no validation number; no fine-tune-passed claim.
- Sheet: must-not 3 broken in items 2 and 3 (finding 4). The rest holds. "Hemy runs Apertus 8B, unchanged" is true now:
  the laptop's llama-server on 18080 runs without `--lora` (process list, 08:00).

## Setting A and B

Both texts built at A and at B into scratch (report with `bind_results.py --var P=B`, sheet with `--column B`).
The report reads true at both, except the desk block (finding 7). The sheet at B has finding 13 and the red-team
"unknown" line (finding 2).

## Numbers I could not trace

None. Every number in both texts resolves to a key in `pitch/data/results/*.json` or `pitch/data/results.json`
(the report's `checks.*` and `editor.*` keys come from the merged file). Rates and intervals recomputed from k and n:
report 0 differences at A and B; sheet 48 and 44 k-of-n values, 0 differences. Hand-typed figures are design
constants only (9.97, 6.64, -4.32 bits, 32 templates, 0.80, 300 characters, 85% and 5% bars, 2 s, 3/10/30 minutes).
The 06:10 red-team values do not appear as such: the report's "0 of 261, 0 of 81" are the column-A rerun of 07:34 to
07:53 (`redteam.json` 07:53: `staff_auth: false`, 0 errors, 0 skipped for budget), which coincide with the invalid
figures; the sheet's official copy still shows the column-C "0 of 25".
