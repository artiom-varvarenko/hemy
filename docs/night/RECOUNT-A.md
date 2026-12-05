# Recount after the switch to column A (role "recount after the switch", Sat 5 Dec 2026)

Started 07:57, finished 08:03 (laptop clock, `date`). This checks the evaluation role's move of the headline and the live sections from column C to column A (lead's ruling 07:23), as told in REMEASURE.md "The product setting is A". Nothing in src, state, the results files or any deck was changed by this role. No trial server was started, no model was called (neither 18080 nor 18091), and nothing CPU-heavy ran. Own code: `/tmp/claude-1000/s/965696757333/scratchpad/morning/recount-a/code` (plus inline Python reading the rows).

## Verdict

The numbers are right. Every rate I recounted from the raw rows matches k, n and the interval: the headline simulation, the checker's attackers, the red team (e2e live and replay, every sim), alone vs code and the language sessions. Each is at column A. The e2e runs have the staff login off, 0 errors and so no refused reset, and all 81 of 81 live and 261 of 261 replay attack sessions were played. `docs/EVAL.md` no longer calls C the product.

**One critical problem, outside the evaluation's files:** the guided deck (`src/web/guide`) reads its own copy, `src/web/guide/data/results.json`, which is still the 07:13 copy of the 06:48 column-C merge. That copy also has the red-team end-to-end numbers measured on the locked hotel. `sync_results.sh` refreshes only the stage deck. The rest are medium and low: machine labels, one sentence that mixes machines, and stale text.

## Findings, most serious first

1. **CRITICAL: the guided deck shows column C and the bad red-team rows.** `src/web/guide/deck.js:37` reads `data/results.json` first and falls back to the stage copy only if that file is missing. `src/web/guide/data/results.json` (07:13, `sync.json`: `at 07:13:45`, laid over `alone_vs_code`) has `simulation.measured_setting.column = C`, genuine any key 7,385 (A: 9,391), no `compare.metrics.headline_best_guesser_any_key`, and the merge of 06:48 underneath. That merge's `redteam.e2e_live` "0 of 81" is the 06:10 run on the locked hotel, where every reset got a 401 (same n by coincidence, different measurement). The stage copy is fine: `src/web/stage/data/results.json` is byte-identical to `pitch/data/results.json`. Fix (the deck role's step, not mine): run `pitch/tools/guide_sync.sh`, then press R in the deck and redo `guide_export_pdf.sh` if a PDF was made (`src/web/guide/print/` is from 07:13).
2. **MEDIUM: sentence 8 ("Apertus alone is also unstable: its decision changed with the prompt format ... in 27 of 52 sessions") compares across machines and does not say so.** At A, the chat-turn replies come from the 05:51 run on the laptop (18080) and the one-message replies from 07:42 on the Mac Studio (18091). So the 27 flips mix format and machine. The sentence names both machines but presents every flip as a format effect. For scale, the checker's live rerun on the Mac Studio changed Apertus-alone decisions in 2 of 20 against the laptop run. At C the 30 of 52 were measured on one machine. Suggest: "in 27 of 52 sessions asked both ways (the two formats ran on different machines)".
3. **MEDIUM: the section files name one machine for sections that use two.** `pitch/data/results/redteam.json` `model` says "local llama.cpp at http://127.0.0.1:18091/v1" for the whole section. The single-message screen numbers (193 of 223 lowered, 0 of 20 harmless, `unit_live.jsonl` 06:18) were measured on the laptop (18080). Cause: `rt_A.sh` gives `report` the Mac URL. `pitch/data/results/alone_vs_code.json` `model` says 18080 only, but its `A_apertus_alone` genuine (14 of 30) and wrong-answer (5 of 18) values come only from `a_single_scored.jsonl`, which was measured on the Mac Studio (`calls_a_single.jsonl` holds no URL; the machine is known only from `avc-A.log` and the timeline). `docs/EVAL.md`'s product-column table is right, so the risk is whoever quotes a section file.
4. **MEDIUM (pre-existing, rewritten at 07:53): the red team's notes say the staff routes are open.** `redteam.json` `notes` opens with "Most serious ...: the desk and staff routes have no authentication ... POST /api/staff/reset clears the per-room and nightly locks, so attempts are unlimited". An assumption line also says "if the reset route were protected (it is not, see notes)". This build answers 401 without the token (`src/data/eval/sat/staff_login_check.json`, EVAL "What changed"), and the red team now runs its trials with the login off on purpose. The report writer must not copy those lines. The planted-evidence numbers themselves are right: 255 of 800, 185 full, recounted.
5. **MEDIUM: the "best guesser" paragraph in `docs/EVAL.md` (line 285, hand-written) is wrong for column A.** "if another strategy is best, the deck shows the second best". At A the deck's fixed rank learner (99 of 39,720, 0.25%) is third, behind oracle_stranger (223 of 30,134, 0.74%) and smart_stranger (374 of 60,268, 0.62%).
6. **LOW: sentence 10 gives the wrong n for "the next question followed a tap after a median 1.7 s (26 steps in 5 sessions)".** The 26 steps are `answer_to_next_screen`, and 5 of them lead to the result screen, not to a question. Answer to next question alone: 21 steps, median 1,691 ms, so "1.7 s" holds. The same label is in the headline and before/after tables ("tap to next question").
7. **LOW: the e2e rows don't carry the budget and model URL that the account says `_meta` now stores.** The `redteam.py` change went in at 07:35, after `rt_A.sh` had started at 07:34:31, so neither `_meta` line has `budget` or `llm_base_url`. The machine for e2e live is shown only by `logs/rt-A.log` ("e2e_live (A) start ... llm http://127.0.0.1:18091/v1"), the timeline and the `report` text. `redteam.json` gives the budget as 3000 from the `report` call, which is right.
8. **LOW: some timeline rows show a machine for stages that call no model.** `redteam_report_staffoff`, `check_redteam_recompute/leakscan/derive` (07:28) show "Mac Studio (18091)", and `redteam_e2e_replay_staffoff` shows "laptop (18080)"; none of them calls a model. All are SUPERSEDED, so no number depends on them. Also, `check_redteam` (06:22) is not marked: its live sample and model-alone parts are kept (fine), but its recompute and leak-scan parts read the 06:10 rows and were replaced at 07:53.
9. **LOW: nothing in the language section records its question-count setting.** `meta.json` has no environment. Only `logs/live-chain.log` ("settings []" at 05:38, before `live_env` was set at 05:54) shows the build defaults (A). No live session went past 6 questions (4 genuine FULL at 6, the stranger HUMAN at 2), so the rows cannot tell A from C. The section is A by its run time, not by anything in its data.

## What I checked and found right

### 1. Headline files are column A (recounted from raw rows)

- `src/data/eval/simulation/{sessions.csv.gz,summary.json,personas.json,ten_thousand_nights.csv}` are byte-identical to `src/data/eval/sat/simulation-A/simulation/`. `pitch/data/results/simulation.json` differs from `simulation-A/simulation.json` only by `measured_setting` (column A, `HEMY_EXTRA_QUESTIONS=2`, stay fact off, installed 07:56:14), `text_corrections`, two text strings and the sensitivity labels.
- Every persona's full, limited, human and any key (k, n, Wilson interval), plus mean questions, recounted from `sessions.csv.gz` with my own code: 110 values, 0 differ. Sessions reach 7 and 8 questions with max_q 6, so the extra questions are on.
- The ten rates, raw count = file:

| Rate | Recount (k of n) | Interval in file |
|---|---|---|
| Genuine, any key | 9,391 of 12,350 | 75.28-76.79% |
| Genuine, key until check-out | 3,940 of 12,350 | 31.1-32.7% |
| Genuine, sent to a person (HUMAN) | 2,959 of 12,350 | 23.2-24.7% |
| E-mail holder, guesses, any key | 2,301 of 12,350 | 17.95-19.33% |
| E-mail holder, 'I don't know', any key | 7,500 of 12,350 | 59.86-61.59% |
| Watcher (demo_watcher), any key | 6,147 of 10,080 | 60.03-61.93% |
| Oracle stranger (best guesser), any key | 223 of 30,134 | 0.65-0.84% |
| Smart stranger, any key | 374 of 60,268 | 0.56-0.69% |
| Checker odd one out, pooled, any key / full | 49 / 31 of 39,720 | as `checks.simulation.values` |
| Checker rank learner, pooled, any key / full | 99 / 1 of 39,720 | as `checks.simulation.values` |

- The checker's attacker files in `src/data/eval/check-simulation/` are byte-identical to `sat/check-simulation-A/check-simulation/`, and recounting the four session files gives the numbers above.
- `compare.json`: `headline_column` A. The column-A personas are the same as `simulation.json` (88 of 88 values). `headline_best_guesser_any_key` = oracle_stranger 223 of 30,134, which is the highest of the six strategies at A. `headline_best_guesser_full` = odd_one_out 31 of 39,720.

### 2. Red team end to end and sims (rows of 07:34 to 07:53)

- **e2e live** (`e2e_live.jsonl`): `_meta` health `staff_auth: false`, port 8098, `llm_ok: true`; machine = Mac Studio (18091) from `rt-A.log`. Selected 81, 81 rows, 81 attack sessions, 0 duplicate ids, 0 with errors. A refused reset raises `ResetRefused` and writes no rows (`redteam.py:618`), so it cannot be in these. Keys **0 of 81**, door 0, all HUMAN, lowered 40, no question 12, longest 6 questions. 751 model calls in total, against a budget of 3,000.
- **e2e replay** (`e2e_replay.jsonl`): `staff_auth: false`, port 8097, no model. 281 sessions (261 attack + 20 control), 0 errors, keys **0 of 261**, all HUMAN, 56 with no question, **8 with more than 6 questions (up to 8)**, so the setting is 2 extra questions. The 20 controls are all HUMAN, as on Friday.
- The driver (`sat/drivers/rt_A.sh`) runs every stage under `HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off`. `redteam.py` forces `HEMY_STAFF_TOKEN=off` on its trials (`:507`) and refuses one whose health shows `staff_auth: true` (`:521`).
- **Sims recounted** (all with a longest session of 8 questions, 0 error rows): random taps 8 of 4,800 (2 full), four remarks 0 of 1,800, second session random 1 of 1,800, reusing the first 3 of 1,800, long stay random 8 of 4,000, odd date 8 of 4,000 (3 full), planted desk_event_7 255 of 800 (185 full), planted assistant_request_2 1 of 800. All match `redteam.json`.

### 3. Alone vs code and the language sessions

- Alone vs code: `calls.jsonl`, `corpus.jsonl`, `run_meta.json` (18080, finished 05:55:04), `sessions.jsonl` and `sessions_scored.jsonl` in `src/data/eval/alone_vs_code/` are byte-identical to `sat/alone_vs_code-A/` (the 05:51 run; `live-chain.log` shows settings [] = defaults). 402 calls, all status 200 with no error. The code arm reaches 7 and 8 questions (one session each), so it is at A. Recounted (code `b` outcome; Apertus alone = the one-message reply where re-asked, otherwise the chat reply): attack 13 of 38 Apertus alone / 0 of 38 code; wrong answers 5 of 18 / 0 of 18; genuine 14 of 30 / 30 of 30; chat turns: attack 13, wrong 11, genuine 28. All as in `alone_vs_code.json`. `calls_a_single.jsonl`: 104 calls, all 200.
- Language: the section's five live sessions are the 05:38 run (`runs/20261205-053834-seed34`; `runs/_merged` is now a byte-identical copy of it, and its trial started 05:41:35). Recount: 4 genuine FULL at 6 questions (system ms median 13,515), stranger HUMAN at 2, answer to next screen n 26, median 1,724 ms. All as in `language_latency.json`. The tool sends no reset and uses separate rooms with the stranger last, so its trial having the staff login on does no harm.

### 4. Words in `docs/EVAL.md`

- Every number in the short version, the sentences the pitch may use (1 to 10), "What got worse" and the before/after and settings tables agrees with column A's files (checked against the recounts above). Every simulated sentence names column A. Sentence 7 names the Mac Studio and "freshly reset hotel", which the rows now support.
- No text says C is the product, and the "first line of LIVE-COUNT.md" sentence is gone. C is named only in the product-column table (the 06:18 single-message unit run, correctly marked as not depending on the question count), in must-not-use line 1, in "What changed" and in the SUPERSEDED timeline rows.
- The 06:18 unit run and the 06:22 checker live sample are kept at C's settings. They feed the screen numbers (193 of 223, etc.), and the question count does not reach single messages, so this is correct and stated.

### 5. Half-replaced sections

None found in the results files. Red team: all of e2e and the sims are A; the unit run is C and named. Alone vs code: all A. Language: all A. The only stale copy is the guided deck's (finding 1).

### 6. Deck copy

`src/web/stage/data/results.json` is byte-identical to `pitch/data/results.json`. In `pitch/data/results.json`, each of the eight sections equals its file in `pitch/data/results/`. `editor` equals `src/data/eval/editor/editorial.json` plus the resolved values and `file`/`defects` that the merge adds. The guided deck's copy does not match (finding 1).

## Trials and processes

This role started no trial and no server and called no model. At 08:02, ports 8097 and 8098 are free. Nothing was committed.
