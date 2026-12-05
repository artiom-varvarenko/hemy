# What the technical report still shows as "pending", and how to fill it

Written Fri 4 Dec 2026, 21:42 CET, by the report fixer. For whoever builds the final PDF on Saturday (deadline 14:30).

The report (`technical_report.md`) takes every measured number from files, through placeholders. Fourteen placeholders have no value yet. They print as "pending" in amber. Sections 4 to 6 of this file list what else must be checked, because the code was still changing when the report was last built.

All commands run from the repository root (`hemy/`).

## 1. The desk test (seven placeholders, one command)

The numbers are counted from the server's own state database: the lost-key sessions and the labels that the desk gave them (genuine, stranger, watched, companion, told). Nobody types a number.

```bash
.venv/bin/python docs/report/fill_pending.py desk            # prints the counts, writes nothing
.venv/bin/python docs/report/fill_pending.py desk --write    # writes pitch/data/results/desk.json
```

| Placeholder | What it becomes |
|---|---|
| `desk.n` | labelled attempts that ended with a decision |
| `desk.metrics.participants` | different participant codes among them |
| `desk.metrics.genuine.any_key` | genuine attempts that got a key, as "k of n (r%, 95% CI lo–hi%)" |
| `desk.metrics.stranger.any_key` | the same for strangers |
| `desk.metrics.knowers.any_key` | the same for watched, companion and told together |
| `desk.metrics.genuine.recall` | right answers over questions asked, in genuine attempts |
| `desk.build` | which released snapshot served the attempts, read from `state/release` |

Check before you write:

- **State on 4 Dec at 21:38:** the database of the event's server (`state/prod/hemy.sqlite`) held no lost-key session, so there was nothing to count. With nothing to count, `--write` writes nothing and the report keeps "pending".
- **Label every attempt at the desk.** A session without a label is not counted. The command prints how many it left out.
- **A group with no attempt** prints as "no attempts".
- **If the desk test does not take place,** say so in the report: replace the sentence that starts "Recall cannot be simulated honestly" in section 4 and the last sentence of "Build measured" in section 6, and change "the only test with people is the desk test of section 4" in section 1.
- **The build.** If a new snapshot was released during the test, the text says how many attempts started before it. `--build "..."` replaces the text. Use it if the adapter or the voice service was on during the test.
- **The database** is opened read-only. `--db` names another one.
- **The deck.** The file also offers `desk.metrics.kinds.<kind>.{any_key,full,limited,human}`, the paths that slide 8 reads.

The numbers will be small. The report gives the interval with every count. Do not turn them into a sentence such as "works for real guests".

## 2. Facts that exist only at submission time (seven placeholders, one command)

```bash
.venv/bin/python docs/report/fill_pending.py submission --show     # what is set, what is missing
.venv/bin/python docs/report/fill_pending.py submission --write \
    --team "First Last, First Last, First Last" \
    --video "https://..." \
    --wifi-off "done on 5 Dec at HH:MM: N lost-key sessions with the network off, every screen loaded" \
    --organisers "accepted | not accepted | no answer by HH:MM (asked in writing on 5 Dec at HH:MM)" \
    --other-ai "none | <tool, version, what for>" \
    --tests auto \
    --commit auto
```

A value that was set stays until it is given again, so the command can be run once per fact.

| Placeholder | Where in the report | What to write |
|---|---|---|
| `submission.team_members` | title block | the names |
| `submission.demo_video_url` | title block | the address of the video |
| `submission.wifi_off_run` | section 2, (b) | what was run with Wi-Fi and cable off, when, and what happened. If it was not run, write "not run" |
| `submission.organisers_on_community_build` | section 3.4 | the organisers' answer on the community 4-bit build, with date and time. It decides whether rule 1 is met, so ask in writing |
| `submission.other_ai_tools` | section 3.4 | every AI tool of the other team members and behind the video, the deck and any narration voice, with version and role. Rule 6: a missing model makes the team ineligible |
| `submission.tests` | section 6 | `auto` runs the unit tests in `src/` without a model server (about half a minute) and stores the line they print, with the time. Run it on the code that is submitted. A failing test is stored as printed: fix it first |
| `submission.commit` | section 6 | `auto` takes `git rev-parse --short HEAD`. Commit the code first; the PDF is then committed one commit later |

Keep each value to one line of the PDF (about 120 characters).

## 3. Merge, rebuild and check

```bash
cd src && ../.venv/bin/python tools/eval/merge_results.py && cd ..          # if a section file is newer than the merged file
.venv/bin/python src/tools/report/bind_results.py --list | grep PENDING     # must print nothing
src/tools/report/build_pdf.sh --png /tmp/report-pages                       # fails above 6 pages
```

- The binder prints a warning when a section file that the report uses is newer than `pitch/data/results.json`. Run the merge then. The report reads the sections `simulation`, `redteam`, `alone_vs_code`, `language_latency`, `finetune`, `desk` and `submission`.
- On 4 Dec at 21:35 the voice role was still writing `pitch/data/results/voice.json` (a benchmark in progress). The report binds nothing from it.
- Then look at the six page images.

A trial with long made-up values in all fourteen places gave 6 pages with about five lines to spare (4 Dec, 21:43). If the real values push it to 7 pages, cut in this order. None of these cuts removes a number or a model:

1. Shorten the values of section 2 above.
2. In section 6, cut the bullet "Seeds" down to its first sentence. The rest is in `docs/report/06-reproducibility.md`.
3. In section 5, in the paragraph that starts "A bystander sees the taps", replace the quotation by "(raised by Helbling [T5])".

Do not cut rows from Table 3: rule 6 asks for every model in the report itself. The cells of Table 3 are worded so that no row is taller than it must be; one more wrapped line in a cell can cost three lines of the page.

The body font is Caladea. It is installed for one user of the build laptop only. On another machine the font, and with it the page count, can differ.

## 4. If what runs in the app changes

On 4 Dec at 21:42 the app ran one model, Apertus, with no adapter (`curl -s 127.0.0.1:18080/lora-adapters` returned `[]`) and no voice. Table 3 and `docs/report/07-models.md` say so. Both can change before submission.

**The tuned adapter.** The fine-tune role advises against it (`docs/FINETUNE.md`, 9.6). If it is switched on for any job:

- Table 3 and `07-models.md`: move the adapter's row to "Runtime" and name the jobs that use it.
- Section 3.3: change "is not deployed" and the last sentence ("no session of the whole system has used the adapter").
- Section 6, "Build measured": say that the evaluation of 3.2 and section 5 was run without the adapter.
- `fill_pending.py desk --build "..."`: say which attempts ran with it.

**The voice service** (`src/hemy/voice/`, `docs/voice/VOICE.md`). On 4 Dec at 21:42 it was being built: only a test page (`src/web/voice/`) loaded the microphone module, `src/hemy/api.py` did not include the voice routes, and no voice process ran. If it is part of the submitted app, these places in the report are no longer true and must be rewritten with the voice role:

- Section 1: "answered by a tap or typed text".
- Section 2, "What stays where": add what the voice part gets and keeps. VOICE.md says the audio stays in memory and is dropped after the turn, and that no transcript is stored or logged. Figure 1 shows no microphone and no voice process.
- Section 2, (b) and "Dependencies": the weights on the box are then more than the 5.06 GB of Apertus, and more packages are needed. Piper's engine is GPL-3.0-or-later and runs as its own process.
- Section 3, "Core AI task": "Apertus v1.5 8B is the only model in the running system".
- Table 3 and `07-models.md`: move to "Runtime" what the service loads (Whisper large-v3-turbo, Silero VAD, the Piper voices, GlotLID if it is used), each with its role, and leave under "Built or benchmarked" what was only benchmarked. All of them have open weights, as rule 3 asks.
- Section 3.2 or a new paragraph: the voice results, with n, from the merged `voice` section. Its own notes list what must not be claimed (dialect detection, the robot's microphone, noise beyond the tested cases, "Apertus understands speech").
- Section 4: the test audio (FLEURS, ASGDTS v1, SPC_R, the event's CSS clips) with licences, and the credits that CC BY asks for (the SIWIS database and Hi-Fi TTS for the voices). "All data in the repository is synthetic" stays true only if the audio stays out of the repository.
- Section 4, "Privacy by design": a voice is personal data. Say that no voiceprint is computed and nothing is compared between speakers.
- Section 5, "Not tested or not built": "speech (answers were typed or tapped)".
- The page limit: this needs about ten lines. Cut list above, then the two worked examples in section 4.

## 5. If the evaluation is run again on the hardened code

Every number of sections 3.2, 4 and 5 was measured before the hardening pass of 4 Dec (`docs/HARDENING.md`). The report says so in section 1 and in "Build measured" (section 6). After a new run of the evaluation and of `src/tools/eval/merge_results.py`, most numbers follow by themselves. These do not, because they are typed in with their source file named:

- the bootstrap ranges in section 5 (33.4% to 50.0%, 35.8%, 61.2% to 65.5%): `src/data/eval/check-simulation/check-summary.json`;
- 2 of 22 emergencies missed: `docs/eval/redteam.md` (20 of 22 handed over); 91 and 89 repeated screen calls: `pitch/data/results/redteam.json`, key `checked.verified`;
- 4 and 1 of 12 reworded messages, and Fisher p = 0.08 for Swiss German (20 of 28 against 97 of 112 for the four other main languages; recomputed on 4 Dec: 0.083): `docs/eval/language_latency.md`;
- 2.20 bits as the largest weight of a right answer, the two worked examples in section 4, and 176 of 494 stays in section 5: `docs/report/worked_weights.py` prints them (commands in `docs/report/06-reproducibility.md`, B.8);
- the kill-test and earlier-bench counts in 3.2, and the upper limit of 24% for 0 of 12: `docs/report/sources/`;
- in 3.3, the training facts (5,336 rows, rank 16, 760 batches of 2, 28% of an epoch) and the p-values (0.04, below 0.001, 0.002, 1.0): `pitch/data/results/finetune.json`, keys `training`, `metrics.paired` and `out_of_distribution.kept.paired_after_gate`. The counts next to them are bound;
- the speed (41.6 tokens/s, 857 calls): `docs/report/sources/server_log_speed.txt`.

Then also change the sentences that describe the measured build: the second paragraph of section 1, the note "(questions about the guest's schedule now come only after a right answer)" in 3.2, "Three were fixed after the measurement ... and not attacked again" in section 5, and "Build measured" in section 6.

## 6. One sentence the evaluation editor has not seen

The editor's list of claims that must not appear (`src/data/eval/editor/editorial.json`, last changed 20:41) says: no number for the fine-tuned model from the evaluation's test sets, because the fine-tuning data overlaps with them and all runs used the base model.

After that, the fine-tune role ran the tuned model on the 164 typed answers of the language evaluation and removed the 40 that overlap (`docs/FINETUNE.md`, 8.3). Section 3.3 quotes the result on the 124 that remain: right for 103, then 102; wrong proposals 7, then 1; self-corrections 19, then 13 of 20. It is a result against our own adapter, and the report fixer recounted it from the rows.

If the editor does not accept it, replace the sentence that starts "On 124 answers" by: "On answers that another agent wrote for the language evaluation, with the overlapping ones removed, the tuned listener was right no more often (`docs/FINETUNE.md`, 8.3)."
