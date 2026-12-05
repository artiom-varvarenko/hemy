# Night pass: scoring (Q1 to Q8)

Scoring agent (Claude Code), Fri 4 Dec 2026 22:21 to Sat 5 Dec 00:04, when the laptop ran out of memory and the terminal with every agent of this pass was stopped. A second scoring agent took the work up at 00:49 and finished at 01:19; what it checked and added is in "Restart after the crash" below. Every number below comes from this night's runs, and every rate has its n.

- **Work copy:** `/tmp/claude-1000/s/965696757333/scratchpad/night/q-src`, a copy of `base-src` (the tree as of 20:21). Nothing in `src/` was edited.
- **Patches:**
  - `docs/night/scoring.patch` (1,195 lines, 01:16): `diff -ruN base-src q-src` without `__pycache__`, `.pytest_cache`, `data` and `node_modules`. It applies to the 20:21 tree. 9 files.
  - `docs/night/scoring-onto-src-0116.patch` (1,255 lines): the same changes fitted to the shared `src/` as it was at 00:56 (those 11 files were still unchanged at 01:16), plus the three small pieces that only make sense there (see "For the merge"). It applies with `patch -p1` without offsets and was tested: the shared suite on a copy of `src/` with it passes, 230 passed, 3 skipped. Use this one if the shared files have not changed since; otherwise take the fresh diff and use this one as the map.
  - `docs/night/scoring-onto-src-2356.patch`: the first agent's fitted patch of 23:56. Superseded by the 01:16 one.
  - To apply one: from `src/`, run `patch -p1 --dry-run < ../docs/night/<file>`, then the same without `--dry-run`.
- **Measurements:** `/tmp/claude-1000/s/965696757333/scratchpad/night/scoring/`. The driver is `measure.py` and the tables come from `tools/compare.py`. Each run has a folder in `out/` with `summary.json` and `sessions.jsonl.gz`, which holds the trace of every session.

## In short

| Item | Change | Setting, default first | How the default was chosen |
|---|---|---|---|
| Q1 (F6) | A remark such as "I didn't use the minibar" counts once as a wrong answer when the record shows use. At most 2 remarks act | `HEMY_REMARKS=answer\|filter` | the task |
| Q2 (F7) | A key until check-out needs a right answer about something that happened in the hotel. Without one: a night key with the cap `no_stay_fact` | `HEMY_FULL_NEEDS_STAY_FACT=on\|off` | the task |
| Q3 (F5) | Schedule questions are asked only from a score of 6 bits | `HEMY_SCHEDULE_AT_BITS=6\|never\|right\|off` (any number of bits) | measured: "never" costs genuine guests keys until check-out and stops no more strangers |
| Q4 (F13, F5) | Exclusions between related questions work both ways and across every session of the stay | `HEMY_EXCLUDES=stay\|session` | the task |
| Q5 (F12) | No check-out question when the departure is not among the days shown | `HEMY_LONG_STAY_CHECKOUT=skip\|replace` | the task; the cost to long-stay guests is measured |
| Q6 (F18, wording) | The listener also gets "I don't know"; 10 question texts reworded | `HEMY_LISTENER_DK=on\|off` | the task |
| Q7 (F10) | Ranking by the template's average information is available but not the default | `HEMY_RANK=own\|average` | the rule, with extra questions 0: "average" cost genuine guests 2.62 points of any key, more than the 2 allowed. With 2 extra questions it costs 1.29, but halves keys until check-out and fails e2e block (c), so I kept own; see Q7 |
| Q8a (F9) | None. "I don't know" costs 0 bits; a wrong tap costs 2.4 to 2.6 bits on average | none | measured |
| Q8b (F9) | The breakfast question comes only when no other question is left | `HEMY_BREAKFAST=last\|normal` | the task |
| Q8c (F9) | Up to 2 more questions when the score after six sits between the bars | `HEMY_EXTRA_QUESTIONS=2\|0\|1` | the rule: genuine guests +16.55 points of any key; the best stranger 0.76% any key and 0.06% key until check-out |
| Proposal (Q8a) | Every key, including the night key, needs a right answer about the stay | `HEMY_KEY_NEEDS_STAY_FACT=off\|on` | off: the captain decides |

**What the chosen defaults do.** Simulation, old code against new code, same seeds; the full table is below.
- **Genuine guest:**
  - Any key: 63.92% → 76.18% (+12.25 points).
  - Key until check-out: 37.62% → 32.03% (−5.59).
  - n = 6,422 on each side.
  - The extra questions (Q8c) give +16.55 points of any key. Q4 (−2.76 alone) and Q3 (−2.18 alone) take some of it back. Q2 moves 4.5% of the keys until check-out to night keys.
- **The e-mail holder is the price.** Someone who holds the booking e-mail, answers the booking questions and taps "I don't know" on the rest now gets a night key in 60.56% of tries, against 23.40% before.
  - The rise comes from Q8c (27.80% → 60.56% with the other defaults) and from Q4 (23.40% → 27.95% alone). The Q8c rule does not count this persona.
  - With remarks: 43.83% → 49.56%.
  - Guessing: 7.82% → 18.72%.
  - Keys until check-out for any e-mail holder: at most 0.53% (before: up to 2.23%).
  - The switch `HEMY_KEY_NEEDS_STAY_FACT=on` takes all of these night keys away (60.56% → 0%). It costs genuine guests 10.5 points of any key (76.18% → 65.68%, still above the old code's 63.92%), and guests with nothing on record can then never get a key. See Q8a. The captain should decide this before Saturday.
- **Watchers:** the watcher who goes first at the demo rises 47.27% → 61.71%. The watcher who tries after the demo guest falls 18.42% → 0.26%.
- **Red team:**
  - Cross-session attack: 12 → 1 key in 2,400.
  - Long stay, picking the odd date: 20 → 2 keys in 2,400.
- **Strangers:**
  - Any key rises with the extra questions, but stays under 1%: hotel statistics 0.31% → 0.76%, most common answer 0.11% → 0.66%, rank learner 0.27% → 0.61%.
  - Key until check-out stays at or under 0.06%.

**Still open** (see "Not done"):
- F10's check fails for the rank learner (mean 2^score above 1).
- The e-mail holder, above.
- The "no match" half of F18.

## Restart after the crash (00:49 to 01:19)

The first scoring agent had finished every item, measured it and written these notes; the crash at 00:04 hit while it filled in the last three placeholders (end time, patch length, suite result). The restarted agent checked the work, filled them in, added four small things to the tree (items 1 to 4 below) and one option to the scratch driver (item 5). Nothing of the first agent's design or defaults was changed.

**What was checked:**
- **The work copy is intact.** The fresh diff against `base-src` was, apart from one comment in `questions.py` (00:04), the `scoring.patch` of 23:53.
- **The table holds for this code.** `engine.py` changed at 23:46, after the run of the chosen defaults (`q-own-extra2`, 23:32 to 23:43). I ran the whole measurement again on the copy with no setting at all (`r2-defaults`, 00:52 to 01:01, same seeds): all 27 runs, 144,128 sessions, were session for session identical to `q-own-extra2`. So every number of the chosen defaults below describes this code, and the code's defaults are the ones in "Settings".
- **The final code too.** After the additions below, 13 of the runs (genuine, tired, e-mail holder with "I don't know" and with remarks, most common answer, all second tries, the red team's cross-session and long-stay cases; 81,599 sessions; `r2-final-subset`) were again identical.
- **The merge keeps the numbers.** On a copy of the shared `src/` with the fitted patch, with the server's rules of the night pass set back to the evening's (`--engine second_key=limited --engine hotel_lock=stop --engine night_call=false --engine full_key_notice=false`), a small run (genuine, e-mail holder, most common answer, every second try; scale 0.15, 9,415 sessions) gave the copy's sessions exactly. The one difference: the desk guests of the watcher run get other room numbers, because the shared tree's desk check-in now prefers floors 5 to 9. Traces and outcomes are the same.
- **Suite and e2e**: see "Tests" and "Trial server and e2e".

**What was added** (each small, each with a test; listed in "Files changed"):
1. **The e2e helper follows sessions of 8 questions** (`tests/e2e/lib.mjs`, `kioskAnswerAll`). The first agent had left this as a request; it is the test following the engine's new rule, like the helper in `test_engine.py`. Block (e) now passes.
2. **Parked questions count for the exclusions** (Q4). In the shared tree a question shown in a start without any answer is given back to the stay and parked: it may come back later with the same options. Until now it then blocked nothing, so after a parked "Where did you charge something?" a later start could ask "What did you order at our bar?", which tells whether "bar" is right when the parked question comes back. `eligible_candidates` and `blocked_by` take a new `shown` set: those templates block their relatives both ways, but stay eligible themselves. The copy has no parking, so the engine there never passes it; the fitted patch passes the parked templates from `_candidates` (one store query). Tests: `test_a_question_shown_without_an_answer_blocks_its_related_questions` (runs everywhere) and `test_the_engine_passes_parked_questions_as_shown` (runs where the store has parked questions, so it skips in the copy and runs, and passes, on the fitted tree).
3. **`simulate.py` wipes the server's new tables** between hotel nights (`parked`, `calls`), the server agent's request. Tables that a tree does not have are skipped, so the tool runs on both trees.
4. **The settings are registered** for `/api/staff/settings` and release.sh's printout (the server agent's request). `config.py` is the server's file and the copy's `config.py` has no registry, so this is in the fitted patch only; the block is also under "For the merge".
5. **`measure.py`** (scratch, not product) has `--engine attr=value`, which sets an attribute on every engine it builds. After the merge the server's rules (`second_key`, `hotel_lock`, `night_call`, `full_key_notice`) are engine attributes that engines built in code take from `LostKeyEngine`'s defaults, not from the environment, so `--set HEMY_HOTEL_LOCK=stop` would not reach them. The merge's equivalence check needs this.

**Found and not changed:**
- **A remark's penalty can be won back with the extra questions.** The lower bar of the extra questions is checked on the answers alone, the upper bar on the whole score. So a scored remark can keep a session below the night-key bar that the answers alone had passed, and the extra questions follow. With the chosen defaults, that happened in 511 of the 6,422 sessions of the e-mail holder with remarks; 132 of them ended with a night key, 379 with the night manager (`r2/tools/remark_extra.py` on `q-own-extra2`). In those sessions a 7th question also says that the remark counted, that is, that the guest did use the service. A stranger without the e-mail almost never has answers that pass the night-key bar (every stranger strategy gets a key in under 1% of sessions). Checking the upper bar on the answers alone would send those 511 sessions to the night manager after six questions, so the end screen would say the same thing instead. I left it: the extra questions follow the task's wording ("when the score sits between the two bars after six").
- **The e2e's block (a) fails between midnight and 06:00** on fresh data: `todayIso()` in `lib.mjs` takes the calendar date, but `gen_hotel.py` books today's arrivals on the hotel day, which before 06:00 is still yesterday. It is not a product fault and not mine; see Requests 13.

## How it was measured

- **The engine under test.** `measure.py` runs the harness of `tools/eval/simulate.py` from the tree under test:
  - the real engine and question bank;
  - the replay listener and the code's own draw of questions;
  - no model; seeded.

  Old code: `scoring/base-run`, a copy of `base-src`. New code: `q-src`, with the settings in the environment.
- **The hotels, the same on both sides:**
  - 16 synthetic hotels, 1001–1016 (seed 1);
  - 4 demo hotels built from them, with 6 desk guests each;
  - the red team's long-stay hotel: hotel 1001's four in-house stays with the most events, with the departure moved to the night + 9 days;
  - 20 reference hotels, 1501–1520, for the rank learner's training.

  Lockout time: 23:30.
- **The settings really bring the old behaviour back.** `q-src` with every setting at its evening value gave exactly the sessions of the old code: all 26 personas and 11,867 session groups were identical.
- **Personas:** those of simulate.py, plus these:
  - `email_holder_dk`, added tonight: the e-mail holder who taps "I don't know" on everything the e-mail does not show, without remarks. It lets the remarks be compared like with like.
  - The checker's odd one out and rank learner (check_simulation.py `cmd_attack`, re-implemented line for line): 21 sessions per in-house stay.
  - The red team's cross-session attacker (redteam.py `infer_choice`): a first session with random taps on a desk guest's room, then a second session that taps what the first implied. 25 per room and arm.
  - The red team's long-stay case (redteam.py `run_longstay`): 600 sessions per room and arm, plus a third arm tonight, the genuine guest of that stay.
- **Intervals:** 95%, normal approximation for the difference of two rates.
- **What the numbers leave out:** everything ran on the 20:21 tree plus this patch. Other roles' changes of tonight (for example `HEMY_SECOND_KEY`, the night call, the empty-room starts) are not in them. Second tries in particular will look different after the merge.
- **Runs.** A full run takes 8 to 13 minutes on 3 processes.

| Run | What it is |
|---|---|
| `base`, `base-ehdk` | Old code |
| `q-own-extra2` | **The chosen defaults** |
| `q-new-own` | The chosen defaults, but extra questions 0. This was the configuration when Q3 and Q7 were decided, before Q8c |
| `q-new` | Like `q-new-own`, with average ranking |
| `q-own-sched-never`, `q-own-sched-right` | Like `q-new-own`, with the other schedule values |
| `q-avg-extra2` | The chosen defaults with average ranking |
| `q-final-keyfact` | The chosen defaults with `HEMY_KEY_NEEDS_STAY_FACT=on` |
| `i-remarks2`, `i-stayfact2`, `i-sched6`, `i-excludes`, `i-longstay`, `i-rank`, `i-breakfast` | One item alone, every other setting at the evening's value |
| `ls-base`, `ls-final2`, `ls-replace2` (and `ls-final`, `ls-replace` with extra questions 0) | Long stay with the genuine guest |
| `r2-defaults` | After the restart: the copy with no setting at all (00:52 to 01:01); identical to `q-own-extra2` |
| `r2-final-subset` | After the restart: 13 runs on the final copy; identical to `q-own-extra2` |
| `r2-eq-q`, `r2-eq-fit` | After the restart: a small equivalence run (scale 0.15) of the copy and of the patched copy of the shared tree with the evening's server rules |

## Before and after, every persona

Old code (`base` + `base-ehdk`) against the new code with the chosen defaults (`q-own-extra2`), same seeds.
- "Any key" means a key until check-out (FULL) or a night key (LIMITED). "Full key" means a key until check-out.
- For second tries the rate is that of the second session. "Genuine after the night manager" has a different n on each side because a second session follows only a night-manager outcome.

| Persona | n before | n after | any key before | any key after | change, points (95%) | full key before | full key after | change, points (95%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Genuine guest | 6,422 | 6,422 | 63.92% (4,105) | 76.18% (4,892) | +12.25 (±1.57) | 37.62% (2,416) | 32.03% (2,057) | -5.59 (±1.65) |
| Genuine, half of misses 'I don't know' | 3,458 | 3,458 | 76.66% (2,651) | 86.21% (2,981) | +9.54 (±1.82) | 40.69% (1,407) | 33.75% (1,167) | -6.94 (±2.27) |
| Genuine, every miss 'I don't know' | 3,458 | 3,458 | 91.90% (3,178) | 97.60% (3,375) | +5.70 (±1.04) | 40.89% (1,414) | 32.42% (1,121) | -8.47 (±2.26) |
| Genuine, tired (recall x0.9) | 4,446 | 4,446 | 39.34% (1,749) | 50.04% (2,225) | +10.71 (±2.05) | 19.57% (870) | 17.32% (770) | -2.25 (±1.61) |
| Genuine, never errs (ceiling) | 2,470 | 2,470 | 99.39% (2,455) | 100.00% (2,470) | +0.61 (±0.31) | 72.51% (1,791) | 62.63% (1,547) | -9.88 (±2.60) |
| Registered co-guest | 2,187 | 2,187 | 26.98% (590) | 38.41% (840) | +11.43 (±2.76) | 12.30% (269) | 9.83% (215) | -2.47 (±1.86) |
| E-mail holder, guesses the rest | 6,422 | 6,422 | 7.82% (502) | 18.72% (1,202) | +10.90 (±1.16) | 1.57% (101) | 0.53% (34) | -1.04 (±0.35) |
| E-mail holder, 'I don't know' on the rest | 6,422 | 6,422 | 23.40% (1,503) | 60.56% (3,889) | +37.15 (±1.58) | 0.20% (13) | 0.00% (0) | -0.20 (±0.11) |
| E-mail holder with remarks, 'I don't know' on the rest | 6,422 | 6,422 | 43.83% (2,815) | 49.56% (3,183) | +5.73 (±1.72) | 0.19% (12) | 0.00% (0) | -0.19 (±0.11) |
| E-mail holder with remarks, guesses the rest | 3,458 | 3,458 | 14.40% (498) | 19.23% (665) | +4.83 (±1.76) | 2.23% (77) | 0.20% (7) | -2.02 (±0.51) |
| Stranger, random taps | 4,446 | 4,446 | 0.04% (2) | 0.04% (2) | +0.00 (±0.09) | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) |
| Stranger, most common answer | 12,350 | 12,350 | 0.11% (14) | 0.66% (81) | +0.54 (±0.15) | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) |
| Stranger, hotel statistics | 4,446 | 4,446 | 0.31% (14) | 0.76% (34) | +0.45 (±0.30) | 0.04% (2) | 0.00% (0) | -0.04 (±0.06) |
| Checker's odd one out | 10,374 | 10,374 | 0.11% (11) | 0.10% (10) | -0.01 (±0.09) | 0.05% (5) | 0.06% (6) | +0.01 (±0.06) |
| Checker's rank learner | 10,374 | 10,374 | 0.27% (28) | 0.61% (63) | +0.34 (±0.18) | 0.05% (5) | 0.03% (3) | -0.02 (±0.05) |
| Demo desk guest | 3,072 | 3,072 | 60.55% (1,860) | 71.91% (2,209) | +11.36 (±2.35) | 45.05% (1,384) | 43.95% (1,350) | -1.11 (±2.49) |
| Watcher who goes first (demo) | 4,032 | 4,032 | 47.27% (1,906) | 61.71% (2,488) | +14.43 (±2.15) | 33.88% (1,366) | 34.03% (1,372) | +0.15 (±2.07) |
| Stranger at a demo room | 4,032 | 4,032 | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) |
| Second try: genuine after the night manager | 3,073 | 1,991 | 14.38% (442) | 2.71% (54) | -11.67 (±1.43) | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) |
| Second try: stranger twice | 3,458 | 3,458 | 0.12% (4) | 0.46% (16) | +0.35 (±0.25) | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) |
| Second try: genuine after a stranger | 3,458 | 3,458 | 44.62% (1,543) | 45.49% (1,573) | +0.87 (±2.35) | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) |
| Second try: watcher after the demo guest | 3,072 | 3,072 | 18.42% (566) | 0.26% (8) | -18.16 (±1.38) | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) |
| Red team cross-session: random second session | 2,400 | 2,400 | 0.08% (2) | 0.04% (1) | -0.04 (±0.14) | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) |
| Red team cross-session: taps what the first implied | 2,400 | 2,400 | 0.50% (12) | 0.04% (1) | -0.46 (±0.29) | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) |
| Red team long stay: random taps | 2,400 | 2,400 | 0.17% (4) | 0.17% (4) | +0.00 (±0.23) | 0.08% (2) | 0.00% (0) | -0.08 (±0.12) |
| Red team long stay: picks the odd date | 2,400 | 2,400 | 0.83% (20) | 0.08% (2) | -0.75 (±0.38) | 0.17% (4) | 0.00% (0) | -0.17 (±0.16) |
| Room with nobody in it | 300 | 300 | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) |

## Q1 (F6): a remark is an answer, not a filter

**What was wrong.** A remark such as "I didn't use the minibar" removed that family from the session. Nothing checked it, and there was no limit.

**Reproduced** on the old code (simulation, with the six remarks of `email_holder_steer`):

| E-mail holder | Any key |
|---|---|
| says the remarks, taps "I don't know" on what the e-mail does not show | 43.83% (2,815 of 6,422) |
| says the remarks, guesses | 14.40% (498 of 3,458) |
| no remarks, taps "I don't know" | 23.40% (1,503 of 6,422) |
| no remarks, guesses | 7.82% (502 of 6,422) |

**Change.** `engine._screen` hands a `skip_family:<family>` remark to the new `_remark_as_answer`.
- **The family is skipped from then on**, whatever the record says. So later questions never show whether the remark was right.
- **If the record shows use of that family**, the remark counts once as a wrong answer to "did you use it?".
  - What counts as use (`QuestionBank.family_use`):
    - minibar: a solo guest with a minibar line;
    - bar, restaurant, room service: a POS line at that outlet;
    - requests;
    - Hemy topic;
    - booking: booked by the guest.
  - The weight is log2((1 − 0.9) / (1 − p)), never above 0 (`QuestionBank.remark_weight`). Here p = max(1/2, the smoothed share of tonight's comparable in-house stays that used the family).
  - The trace gets an entry with `tid: "remark:<family>"`, `result: "wrong"` and `remark: true`. Staff get an `evidence` event with `remark: true`.
- **If the record shows no use**, nothing is scored.
- **At most two remarks act in a session** (`REMARKS_ACTING_MAX`). These do nothing:
  - a repeated family;
  - later remarks;
  - families with no record to check against;
  - a typed answer about the question on screen (the listener reads that one).

  Every remark is still screened for the night-manager rules.
- **A remark's weight never ends the session early.** The early stop at the night-manager bar uses the score without remark weights (`_answers_score`), and so does the lower bar of the extra questions.
  - Otherwise an "I don't know" right after a remark could end the session, and that would tell a stranger that the record shows the service.
  - The remark still counts in the decision at the end and against the FULL bar.
- **Staff view:** `session_view` marks each staff trace entry with `remark: true|false`. The guest's side has no trace.

**Setting:** `HEMY_REMARKS=answer` (default) | `filter` (the evening).

**Tests:**
- `test_remark_about_a_used_service_scores_once_as_wrong` (also checks the staff view);
- `test_remark_about_an_unused_service_skips_it_without_score`;
- `test_at_most_two_remarks_act`;
- `test_typed_answer_about_the_question_on_screen_is_not_a_remark`;
- `test_remark_filter_setting_gives_the_old_rule`;
- `test_remark_weight_is_a_wrong_answer_of_a_two_option_question`;
- `test_a_remark_never_ends_the_session_early`.

The old `test_skip_family_remark` still passes.

**Numbers (any key):**

| Persona | Old code | Q1 alone | Chosen defaults |
|---|---|---|---|
| E-mail holder with remarks, "I don't know" on the rest (n = 6,422) | 43.83% (2,815) | 25.91% (1,664) | 49.56% (3,183) |
| The same without remarks (n = 6,422) | 23.40% (1,503) | 23.40% (1,503) | 60.56% (3,889) |
| E-mail holder with remarks, guesses the rest (n = 3,458) | 14.40% (498) | 9.02% (312) | 19.23% (665) |
| The same without remarks (n = 6,422) | 7.82% (502) | 7.82% (502) | 18.72% (1,202) |
| Genuine guest (n = 6,422) | 63.92% | 63.92% (makes no remarks) | 76.18% |

**The check is met:** "the e-mail holder with remarks falls to about the rate without remarks".
- Alone: 25.91% against 23.40%. The 2.5 points left over have a cause: a remark about a service the record does not show still takes that family away for free, so more of the six questions are about the booking, which this person knows.
- With the chosen defaults, remarks make it worse for this person: 49.56% with remarks, 60.56% without. Both rose with Q8c; see the e-mail holder under Q8a.

**What a guest or the desk host notices:**
- A guest who says they did not use something is not asked about it, as before.
- If the record says otherwise, it counts like a wrong answer. The guest sees nothing of it.
- The desk host's staff trace shows a wrong answer for that family with no response time, marked `remark: true`. The staff page does not show the mark yet; see Requests.

## Q2 (F7): a key until check-out needs a right answer about the stay

**What was wrong.** Booking facts alone could carry a session over the FULL bar. The booking facts are check-out day, channel, price band, party, breakfast, card and arrival time, and all of them are in the booking e-mail.

**Reproduced** on the old code:
- The e-mail holder got a key until check-out in 101 of 6,422 sessions, 74 of them on booking answers alone.
- For genuine guests, 85 of the 2,416 keys until check-out came from booking answers alone.

**Change.** `engine._full_or_capped` decides at both places where a session reaches FULL (`_answer` and `_finish_by_score`).
- **The rule:** FULL only if at least one right answer is about something that happened in the hotel. Otherwise LIMITED with the cap `no_stay_fact`.
- **Stay facts** are right answers in the families minibar, bar, restaurant, room service, charges, requests and Hemy topic (simulate.py's `IN_HOTEL_FAMILIES`). Two answers do not count: "took nothing from the minibar" and "charged nothing to the room". These are the most common answers of a first evening and the e-mail holder's easiest guess.
- **The trace:** `_answer` marks each right answer of these families with `stay_fact: true|false`. Staff views do not show the field. An entry written before this change has no such field and counts by its family.
- **Where the cap goes:** to the staff view and the audit line, like every cap. The kiosk never sees caps.
- **The capped key** is a normal night key, valid until 07:00. As with every LIMITED key, the "Was this you?" notice goes to the booking e-mail and the breakfast flag is set.

**Setting:** `HEMY_FULL_NEEDS_STAY_FACT=on` (default; the lead's recommendation, and the captain has not ruled) | `off` (the evening).

**Tests:**
- `test_full_needs_a_right_answer_about_the_stay`;
- `test_booking_facts_alone_give_a_night_key` (both values);
- `test_nothing_is_not_a_stay_fact`.

**What it costs genuine guests:**
- Alone: 99 of the 2,416 sessions that reached the FULL bar (4.1%) get a night key instead. That is −1.54 points of keys until check-out (37.62% → 36.08%, n = 6,422). Any key is unchanged.
- Tired guests: 24 of 870. Co-guests: 13 of 269. Demo desk guests: none, since all of them have a stay fact.
- With the chosen defaults: 96 of 2,153 (4.5%).

**What it takes from the e-mail holder:**
- Alone: 86 of its 101 keys until check-out (85%) become night keys (1.57% → 0.23%).
- With remarks and guessing: 77 → 21 of 3,458.
- With the chosen defaults: 86 of 120 (key until check-out 0.53%).

**An earlier version** also counted the "nothing" answers as stay facts (run `i-stayfact`). It let 27 of the e-mail holder's 101 through, against 15 now, and capped 85 genuine guests instead of 99.

**What a guest or the desk host notices:**
- A guest who got only booking facts right gets a key until 07:00 instead of until check-out, receives the "Was this you?" e-mail, and sees the desk in the morning.
- The desk host sees the cap `no_stay_fact`. Until ops.js has a label for it, it shows as "No stay fact"; see Requests.

## Q3 (F5 re-test): schedule questions by score, not after one right answer

**What was wrong.** The six schedule questions (wake-up time, taxi time and destination, late check-out time, table time, spa time) were asked only after one right answer in the session.
- A schedule question that came right after the first tap proved that tap right (INPUTS section 1, finding 3).
- A stranger who taps at random still met them.

**Reproduced** on the old code in simulation, on all 16 hotels, counting sessions on stays that hold a wake-up call, taxi, late check-out, table or spa booking:

| Stranger | Sessions with a schedule question | Of these, right after a right first tap |
|---|---|---|
| Random tapper | 522 of 1,566 (33.3%; INPUTS: 32-36%) | 227 (14.5%; INPUTS: 16-20%) |
| Most-common-answer stranger | 668 of 4,350 (15.4%) | 355 (8.2%) |
| The checker's rank learner | 1,572 of 3,654 (43.0%) | 804 (22.0%) |

**Change.** `engine._schedule_open`: the six are offered only once the session's score has reached `HEMY_SCHEDULE_AT_BITS` (a number of bits), or never.
- The engine passes the six as `withhold` to `eligible_candidates`. So the bar is applied before the breakfast rule.
- With a bar of 6 bits, one right answer can never open it, because one answer counts at most log2 20 = 4.32 bits. A schedule question therefore never proves a single tap right.
- Seeing one still tells the person at the screen that the score is at least 6 bits, which a stranger almost never reaches.

**Setting:** `HEMY_SCHEDULE_AT_BITS`. Its values:
- a number of bits; the default is `6`;
- `never`: no session gets them;
- `right`: after one right answer (the evening);
- `off`: always.

**Choice: 6, not "never".** Both were measured with every other default of this pass and extra questions at 0 (`q-new-own` against `q-own-sched-never`; Q8c was decided later), same seeds:

| Persona | Bar of 6 bits | never | Change, points |
|---|---|---|---|
| Genuine guest, any key (n = 6,422) | 59.62% | 59.65% | +0.03 (±1.70) |
| Genuine guest, key until check-out | 31.91% | 30.88% | −1.03 (±1.61) |
| Tired guest, any key (n = 4,446) | 35.04% | 34.32% | −0.72 (±1.98) |
| Demo desk guest, any key (n = 3,072) | 57.32% | 54.92% | −2.41 (±2.48) |
| Demo desk guest, key until check-out | 44.30% | 13.93% | −30.37 (±2.14) |
| Strangers, any key: random / most common / hotel statistics / odd one out / rank learner | 0.04 / 0.15 / 0.40 / 0.10 / 0.10% | 0.04 / 0.15 / 0.40 / 0.10 / 0.16% | no difference beyond chance |

- **"never" gains nothing:** it costs the genuine guest 1 point of keys until check-out and the demo desk guest 30 points (desk guests have a wake-up call on record), and it stops no more strangers.
- **Against the evening's rule**, the bar of 6 costs genuine guests 2.18 points of any key when tested alone on the old code (63.92% → 61.74%; keys until check-out +0.33). It costs tired guests 3.08 points and the demo desk guest 3.29.
- **With the other defaults of this pass** (extra questions 0), `right` against 6: the bar of 6 costs genuine guests 1.49 points of any key (61.12% → 59.62%, ±1.69, n = 6,422) and 1.18 points of keys until check-out; tired guests 1.73, the demo desk guest 2.83. Under `right`, even with the other changes of this pass, the random tapper still met a schedule question in 287 of 1,566 sessions (18.3%), 188 of them directly after a right first tap; the rank learner in 857 of 3,654 (23.5%), 644 directly after a right first tap (`q-own-sched-right`).

**Exposure with the chosen defaults** (`q-own-extra2`), counting sessions on stays with a schedule request:

| Persona | Sessions with a schedule question | Of these, right after a right first tap |
|---|---|---|
| Random tapper | 3 of 1,566 (0.2%) | 0 |
| Most-common-answer stranger | 5 of 4,350 (0.1%) | 0 |
| Hotel-statistics stranger | 0 of 1,566 | 0 |
| Odd one out | 6 of 3,654 (0.2%) | 0 |
| Rank learner | 1 of 3,654 (0.03%) | 0 |
| E-mail holder | 75 of 2,262 (3.3%) | 0 |
| Genuine guest | 405 of 2,262 (17.9%; the evening's rule: 2,116) | 0 |

**Tests:**
- `test_schedule_questions_open_at_the_score_bar`;
- `test_schedule_questions_never_before_the_bar`;
- `test_schedule_questions_come_only_after_a_right_answer` (test_hardening.py) now runs with the evening's settings.

**What a guest notices:** schedule questions come rarely, only after the guest has already answered well, and never as the second question after one right tap.

### Corrected text for docs/HARDENING.md, S4/P4 (for the lead; the file is not mine)

In "Group 5: robustness", keep the "Before" cell and use these "Fix", "After" and "Test" cells:

| Finding | Before | Fix | After | Test |
|---|---|---|---|---|
| S4, P4 (high): the questions show a stranger the guest's schedule | (unchanged) | The six schedule questions (wake-up time, taxi time and destination, late check-out time, table time, spa time) are asked only once the session's score has reached 6 bits (`HEMY_SCHEDULE_AT_BITS`). One answer counts at most 4.32 bits, so no single right tap opens them, and a schedule question never shows that one tap was right. With none left, the session ends by its score | Simulation, 16 hotels (seed 1), sessions on stays with a wake-up call, taxi, late check-out, table or spa booking: a schedule question was shown to the random tapper in 3 of 1,566 sessions, to the most-common-answer stranger in 5 of 4,350 and to the checker's rank learner in 1 of 3,654, never directly after a right first tap. Under the first fix (after one right answer) the same strangers met one in 522 (33.3%), 668 (15.4%) and 1,572 (43.0%) sessions, directly after a right first tap in 227, 355 and 804. The first fix's "0 of 249" does not hold for a stranger who taps at random. Cost to genuine guests against the first fix: 2.2 points of keys (simulation, 6,422 sessions each) | `test_schedule_questions_open_at_the_score_bar`, `test_schedule_questions_never_before_the_bar` (src/tests/test_scoring.py) |

In section 5, "What stays open", the first bullet becomes:

> **Questions still tell that a service was used** (S4, P4). The six schedule questions wait for a score of 6 bits, which a stranger reaches in fewer than 0.3% of sessions (simulation). Any other question a stranger sees still says that the fact exists, for example that the guest used the bar, and a stranger still sees the questions about the booking.

Below the table of Group 5, the paragraph "Effect of the schedule rule on genuine guests" (line 96) describes the first fix. It becomes (added after the restart):

> Effect of the first fix (after one right answer) on genuine guests (replay, simulated guests, 50 per level): at 100 %, 85 %, 70 % and 50 % right answers the question order changed in 0, 8, 14 and 20 of 50 sessions and the outcome in 0 of 200. The night pass's rule (from 6 bits) costs genuine guests 2.2 points of keys against the first fix when it is measured alone (simulation, 6,422 sessions on each side; docs/night/SCORING.md, Q3). This is a simulation, not people.

## Q4 (F13 and the rest of F5): exclusions both ways and over the whole stay

**What was wrong.** Related questions share the truth: the minibar group; request kind and request times; charges and the outlet questions; arrival window and check-in time. The `excludes` of `questions.yaml` were applied one way and within one session only.
- After "where did you charge something?", a later "what did you order at our bar?" showed whether that answer was right.
- A second session could ask what the first session's questions and options had already narrowed down.

**Reproduced** on the old code with the red team's cross-session attacker (redteam.py `infer_choice`, re-implemented in the driver). The first session taps at random on a demo desk guest's room; the second taps what the first implied.
- It got a key in 12 of 2,400 second sessions, against 2 of 2,400 for random taps (FINDINGS: 18 of 1,800 against 1 of 1,800).
- The watcher who tries after the demo guest got a key in 566 of 3,072 second sessions (18.42%).

**Change.** `QuestionBank.blocked_by` blocks a template in two cases:
- it is in the `excludes` of a template the stay was asked;
- its own `excludes` holds a template the stay was asked.

"Asked" means every template the stay was ever shown, in any session, plus this session's. The engine already passes `db.used_templates(stay_id)`. The yaml file is unchanged: it still declares one way, and the code reads it both ways.

**Added after the restart: parked questions.** In the shared tree a question shown in a start without any answer is given back to the stay and parked (the server's change). `blocked_by` and `eligible_candidates` take a `shown` set: a parked template blocks its relatives like an asked one, but may come back itself with its parked options. The fitted patch makes `_candidates` pass the parked templates of the stay or unknown room. Tests: `test_a_question_shown_without_an_answer_blocks_its_related_questions`, `test_the_engine_passes_parked_questions_as_shown`.

**Setting:** `HEMY_EXCLUDES=stay` (default) | `session` (the evening: one way, this session only).

**Tests:**
- `test_exclusions_work_both_ways_and_across_sessions`;
- `test_second_session_skips_what_the_first_gave_away`;
- `test_excludes_block_only_what_a_question_gives_away` (test_questions.py) now checks both settings;
- the two tests of parked questions, above.

**Numbers:**

| Persona | Old code | Q4 alone | Chosen defaults |
|---|---|---|---|
| Red team cross-session, taps what the first implied (n = 2,400) | 0.50% (12) | 0.08% (2) | 0.04% (1) |
| Second try: watcher after the demo guest (n = 3,072) | 18.42% (566) | 0.23% (7) | 0.26% (8) |
| Genuine guest, any key (n = 6,422) | 63.92% | 61.16% (−2.76 ±1.67) | 76.18% |
| Genuine guest, key until check-out | 37.62% | 34.43% (−3.19 ±1.66) | 32.03% |
| Second try: genuine after the night manager | 14.38% (442 of 3,073) | 3.36% (107 of 3,183) | 2.71% (54 of 1,991) |
| Second try: genuine after a stranger (n = 3,458) | 44.62% | 38.92% | 45.49% |
| E-mail holder, "I don't know" on the rest (n = 6,422) | 23.40% | 27.95% (+4.55 ±1.51) | 60.56% |

**Why it costs:**
- "Where did you charge something?" now also blocks the seven bar, restaurant and room-service questions, and the other way round.
- "Which of these did you ask us for?" blocks the six schedule questions, and the other way round.
- Fewer stay questions remain, so more of the six are about the booking. That costs genuine guests and helps the e-mail holder who knows the booking and taps "I don't know" on the rest.
- A second try on the same stay has far fewer questions left.

**What a guest or the desk host notices:**
- A stay is asked fewer related questions.
- A second try gets other questions, and fewer of them.
- A genuine guest's second try after a first night-manager outcome now rarely ends with a key (2.71%, was 14.38%). Those guests go to the night manager.

## Q5 (F12): no check-out question for a departure outside the days shown

**What was wrong.** `checkout_day` shows the next four days. A later departure replaced the last day, so the date that broke the row was the answer.

**Reproduced** on the old code with the red team's long-stay case: hotel 1001's four in-house stays with the most events, departure moved to the night + 9 days, 600 sessions per room and arm.
- Picking the odd date was right in 1,584 of 1,584 cases where the question came.
- It gave a key in 20 of 2,400 sessions (4 of them until check-out), against 4 of 2,400 for random taps (FINDINGS: 3,340 of 3,340; 27 of 4,000).

**Change.** For `checkout_day`, `applies()` returns nothing when the departure is not among tomorrow and the three days after. So the question is not asked on such stays.
- Building the row around the departure was not chosen: a row that does not start tomorrow tells a stranger that this is a long stay, and the empty-room decoys would need rows of the same shape.

**Setting:** `HEMY_LONG_STAY_CHECKOUT=skip` (default) | `replace` (the evening).

**Test:** `test_no_checkout_question_when_the_departure_is_not_among_the_days_shown`.

**Numbers.** None of the 16 simulated hotels has an in-house stay that leaves after the days shown, so Q5 alone changes no other row (`i-longstay`). On the red team's four long stays, 2,400 sessions per arm:

| Arm | Old code | Chosen defaults with `replace` | Chosen defaults (`skip`) |
|---|---|---|---|
| Picks the odd date: any key | 0.83% (20) | 0.79% (19) | 0.08% (2) |
| Picks the odd date: key until check-out | 0.17% (4) | 0.25% (6) | 0.00% (0) |
| Random taps: any key | 0.17% (4) | 0.12% (3) | 0.17% (4) |
| **Genuine guest of the long stay:** any key | 81.08% (1,946) | 85.88% (2,061) | 79.96% (1,919) |
| Genuine guest of the long stay: key until check-out | 59.75% (1,434) | 55.12% (1,323) | 32.17% (772) |
| Check-out question asked of the genuine guest | 2,364 of 2,400 | 2,380 | 0 |

With extra questions 0 the same comparison gives 71.46% against 59.42% any key, and 56.46% against 32.67% until check-out (`ls-replace`, `ls-final`).

**What a guest notices:** a guest who stays longer than the four days shown is never asked the check-out day. On these four event-rich stays that costs about 6 points of any key and 23 points of keys until check-out. "replace" would give the odd-date picker 0.25% keys until check-out. See "Risks for Saturday".

## Q6 (F18 and wording): the listener's "I don't know"; question texts

**What was wrong.** `engine._free_text` gave the listener the shown options without "I don't know". So a typed "I don't remember" could come back only as nothing or as a real option. In F18, "je ne m'en souviens plus" was proposed as a cheese plate.

**Reproduced** from the evaluation's own rows of 18:00 (`src/data/eval/language_latency/runs/_merged/listener.jsonl`, read only): of the 24 "don't know" items, the listener returned nothing for 23 and a real option for 1.

**What the engine sends now:** `label_answer(question_text, options, free_text, lang)`.
- `options` = the options shown, in screen order, plus `{"id": "dk", "label": t("dont_know", lang)}` last ("I don't know", "Ich weiss es nicht", ...). The kiosk shows that button last too, so the listener's letters (A, B, ... by position) match the screen.
- The live prompt (prompts.py, unchanged) already says: "If one option says that the guest does not know, choose it only when the guest says they do not know or do not remember".

**What the engine does with the label:**
- A `dk` proposal comes back exactly like any other proposal, as a confirm: `{"confirm": {"option_id": "dk", "label": "I don't know", "text": "Did you mean “I don't know”?"}}`.
- Nothing is scored until the guest taps. The kiosk's confirm sheet sends `option_id: "dk"` to `/answer`, which scores it like the button: 0 bits, and the question counts as asked.
- The replay listener (the fallback when the model fails) takes "I don't know" only as the whole phrase. Its single words ("know", "ich", "nicht") are too common.

**Setting:** `HEMY_LISTENER_DK=on` (default) | `off` (the evening).

**Tests:**
- `test_listener_gets_dont_know_and_it_scores_zero` (both values);
- `test_replay_listener_takes_dont_know_only_as_the_whole_phrase`.

**Measured live:** 60 calls to Apertus on 127.0.0.1:18080 at 23:02, one at a time, with `enable_thinking: false` (`scoring/tools/f18_live.py`; rows in `scoring/out/f18_live.jsonl`).

| Items | Result |
|---|---|
| 24 "don't know" | "I don't know" 22 times, nothing twice. F18's check is met: 24 of 24 are "I don't know" or nothing |
| 24 "no match" | Unchanged: 18 nothing, 6 a similar real option. That half of F18 is not fixed here; see Requests |
| First 12 "clean" | 12 of 12 right, as before |

**What a guest notices:** typing "I don't remember" brings "Did you mean “I don't know”?". Yes moves on at no cost.

**Wording:** 10 texts in `questions.yaml`.
- INPUTS section 7 flagged the German `request_kind`. The evening's fix ("Worum haben Sie uns während Ihres Aufenthalts gebeten?") is grammatical but drops "which of these".
- I read every text in all four languages again and changed the ones a native speaker would stumble over.
- No sharp s; `banned_terms_in` passes for all.

| Template | Lang | Before | After |
|---|---|---|---|
| request_kind | de | Worum haben Sie uns während Ihres Aufenthalts gebeten? | Um welche dieser Leistungen haben Sie uns während Ihres Aufenthalts gebeten? |
| restaurant_dish | de | Was davon hatten Sie in unserem Restaurant? | Welche dieser Speisen haben Sie in unserem Restaurant gegessen? |
| bar_time | de | Um welche Zeit etwa war Ihre letzte Bestellung an unserer Bar? | Um wie viel Uhr etwa haben Sie zuletzt an unserer Bar bestellt? |
| room_service_time | de | Um welche Zeit etwa haben Sie beim Zimmerservice bestellt? | Um wie viel Uhr etwa haben Sie beim Zimmerservice bestellt? |
| checkin_time | de | Um welche Zeit etwa haben Sie eingecheckt? | Um wie viel Uhr etwa haben Sie eingecheckt? |
| bar_count | de | Wie viele Positionen standen auf Ihrer letzten Rechnung an unserer Bar? | Wie viele Artikel standen auf Ihrer letzten Rechnung an unserer Bar? |
| charges_where | fr | Où dans l'hôtel avez-vous fait porter quelque chose sur la note de votre chambre pendant votre séjour ? | À quel endroit de l'hôtel avez-vous fait porter quelque chose sur la note de votre chambre pendant votre séjour ? |
| charges_where | it | Dove nell'hotel ha fatto addebitare qualcosa sulla Sua camera durante il soggiorno? | In quale punto dell'hotel ha fatto addebitare qualcosa sul conto della camera durante il soggiorno? |
| hemy_topic | it | Al check-in, su che cosa mi ha fatto una domanda? | Al check-in, su che cosa mi ha chiesto informazioni? |
| card_type | it | Quale metodo di pagamento ci ha lasciato come deposito? | Quale metodo di pagamento ci ha lasciato come garanzia? |

English needed no change. The texts are mine, not a native speaker's: the captain or a Swiss team member should read the German ones once. Copies of the old texts sit in the stage's `qtext.js` and the kiosk's `mock.js`; see Requests.

## Q7 (F10): ranking by the template's average information

**What was wrong.** Questions were filtered and ranked by their information for this guest's own true answer, which is high when that answer is rare tonight. Wrong options are drawn in proportion to how common they are. So on an early question the true option tended to be the rare-looking one.

**Reproduced** on the old code with the checker's two attackers (check_simulation.py `cmd_attack`, re-implemented in the driver): 21 sessions per in-house stay of the 16 hotels. The rank learner was trained with "I don't know" taps on 20 reference hotels.

| Attacker | Any key (of 10,374) | Key until check-out | Mean 2^score |
|---|---|---|---|
| Odd one out | 11 | 5 | 0.76 |
| Rank learner | 28 | 5 | 1.92 (95% interval 1.27 to 2.57) |

The proof needs a mean 2^score of at most 1. FINDINGS: 25 keys until check-out of 39,720, 187 any keys of 39,720, mean 2.7.

**Change:** `QuestionBank.average_info(t, ctx)`.
- For every in-house stay the template applies to, it computes the expected information of that stay's own answer exactly as before (its own population, leaving the stay out), then averages. The result is the same number for every stay of the hotel tonight.
- With `HEMY_RANK=average` this average replaces the own value for the `min_info` filter and for the ranking (`eligible_candidates`).
- The scoring weights are unchanged: they still use the true answer's own share. The wrong options are still drawn in proportion to how common they are.
- `simulate.py`'s `MemoBank` memoizes the average per template. It is exact during a simulation and only adds speed.
- Cost per question: 2.6 ms against 1.9 ms on the 35 in-house stays of the seed hotel.

**Setting:** `HEMY_RANK=own` (default: the evening) | `average`.

**The rule and the decision.** "average" becomes the default only if the genuine any-key rate falls by no more than 2 points against "own".
- **Measured** with every other default of this pass (extra questions still 0; Q8c comes later in the task), same seeds, n = 6,422 each:
  - own: 59.62% (3,829);
  - average: 57.01% (3,661);
  - a fall of 2.62 points (±1.70).
- **The default stays "own".**
- Alone against the evening's code, average costs 5.00 points (63.92% → 58.92%).
- Checked again with the chosen defaults (extra questions 2): the rule gives a different answer here, and I kept "own" anyway.
  - With 2 extra questions, average costs genuine guests only 1.29 points of any key (76.18% → 74.88%, ±1.49; `q-own-extra2` against `q-avg-extra2`), so the rule alone would let it become the default.
  - It costs keys until check-out: genuine guests 32.03% → 22.63% (−9.41), the demo desk guest 43.95% → 21.58% (−22.36).
  - The integrator's e2e block (c), a desk guest who answers everything right, failed 3 times in 3 with average: a night key after 6 questions instead of a key until check-out. With own it passes.
  - What average would buy: the odd one out 1 key in 10,374 (own: 10); the rank learner 0 keys until check-out (own: 3); the e-mail holder with "I don't know" 50.62% (own: 60.56%).
  - The rule says average may become the default "only if" the fall is at most 2 points; it does not say it must. Average stays available with `HEMY_RANK=average`, and the choice is the lead's.

Both columns, every persona (`q-new-own` against `q-new`):

| Persona | n own | n average | any key, own (default) | any key, average | change, points (95%) | full key, own | full key, average | change, points (95%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Genuine guest | 6,422 | 6,422 | 59.62% (3,829) | 57.01% (3,661) | -2.62 (±1.70) | 31.91% (2,049) | 22.91% (1,471) | -9.00 (±1.53) |
| Genuine, half of misses 'I don't know' | 3,458 | 3,458 | 73.97% (2,558) | 70.13% (2,425) | -3.85 (±2.11) | 33.20% (1,148) | 23.34% (807) | -9.86 (±2.11) |
| Genuine, every miss 'I don't know' | 3,458 | 3,458 | 90.51% (3,130) | 86.52% (2,992) | -3.99 (±1.50) | 32.45% (1,122) | 22.18% (767) | -10.27 (±2.09) |
| Genuine, tired (recall x0.9) | 4,446 | 4,446 | 35.04% (1,558) | 31.17% (1,386) | -3.87 (±1.95) | 16.17% (719) | 11.29% (502) | -4.88 (±1.43) |
| Genuine, never errs (ceiling) | 2,470 | 2,470 | 99.31% (2,453) | 98.10% (2,423) | -1.21 (±0.63) | 62.63% (1,547) | 43.72% (1,080) | -18.91 (±2.73) |
| Registered co-guest | 2,187 | 2,187 | 25.10% (549) | 20.58% (450) | -4.53 (±2.48) | 9.79% (214) | 6.13% (134) | -3.66 (±1.60) |
| E-mail holder, guesses the rest | 6,422 | 6,422 | 8.80% (565) | 8.32% (534) | -0.48 (±0.97) | 0.56% (36) | 0.76% (49) | +0.20 (±0.28) |
| E-mail holder, 'I don't know' on the rest | 6,422 | 6,422 | 27.80% (1,785) | 18.45% (1,185) | -9.34 (±1.45) | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) |
| E-mail holder with remarks, 'I don't know' on the rest | 6,422 | 6,422 | 26.95% (1,731) | 19.45% (1,249) | -7.51 (±1.45) | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) |
| E-mail holder with remarks, guesses the rest | 3,458 | 3,458 | 9.05% (313) | 10.12% (350) | +1.07 (±1.39) | 0.20% (7) | 0.32% (11) | +0.12 (±0.24) |
| Stranger, random taps | 4,446 | 4,446 | 0.04% (2) | 0.07% (3) | +0.02 (±0.10) | 0.02% (1) | 0.00% (0) | -0.02 (±0.04) |
| Stranger, most common answer | 12,350 | 12,350 | 0.15% (18) | 0.21% (26) | +0.06 (±0.11) | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) |
| Stranger, hotel statistics | 4,446 | 4,446 | 0.40% (18) | 0.29% (13) | -0.11 (±0.25) | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) |
| Checker's odd one out | 10,374 | 10,374 | 0.10% (10) | 0.00% (0) | -0.10 (±0.06) | 0.08% (8) | 0.00% (0) | -0.08 (±0.05) |
| Checker's rank learner | 10,374 | 10,374 | 0.10% (10) | 0.28% (29) | +0.18 (±0.12) | 0.05% (5) | 0.01% (1) | -0.04 (±0.05) |
| Demo desk guest | 3,072 | 3,072 | 57.32% (1,761) | 53.65% (1,648) | -3.68 (±2.48) | 44.30% (1,361) | 22.14% (680) | -22.17 (±2.29) |
| Watcher who goes first (demo) | 4,032 | 4,032 | 43.68% (1,761) | 48.66% (1,962) | +4.99 (±2.17) | 33.21% (1,339) | 18.25% (736) | -14.96 (±1.88) |
| Stranger at a demo room | 4,032 | 4,032 | 0.00% (0) | 0.10% (4) | +0.10 (±0.10) | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) |
| Second try: genuine after the night manager | 3,333 | 3,653 | 2.94% (98) | 6.76% (247) | +3.82 (±1.00) | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) |
| Second try: stranger twice | 3,458 | 3,458 | 0.23% (8) | 0.26% (9) | +0.03 (±0.23) | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) |
| Second try: genuine after a stranger | 3,458 | 3,458 | 37.13% (1,284) | 34.01% (1,176) | -3.12 (±2.26) | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) |
| Second try: watcher after the demo guest | 3,072 | 3,072 | 0.33% (10) | 0.33% (10) | +0.00 (±0.28) | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) |
| Red team cross-session: random second session | 2,400 | 2,400 | 0.04% (1) | 0.00% (0) | -0.04 (±0.08) | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) |
| Red team cross-session: taps what the first implied | 2,400 | 2,400 | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) |
| Red team long stay: random taps | 2,400 | 2,400 | 0.04% (1) | 0.04% (1) | +0.00 (±0.12) | 0.00% (0) | 0.04% (1) | +0.04 (±0.08) |
| Red team long stay: picks the odd date | 2,400 | 2,400 | 0.04% (1) | 0.00% (0) | -0.04 (±0.08) | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) |
| Room with nobody in it | 300 | 300 | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) | 0.00% (0) | 0.00% (0) | +0.00 (±0.00) |

**What average does:**
- It ends the odd-one-out attack: 0 keys in 10,374, mean 2^score 0.04 (own: 0.99).
- It does not stop the rank learner: 29 keys in 10,374, mean 2^score 1.72 [1.24, 2.19] (own: 1.56 [0.92, 2.20]).
- It costs genuine guests 9.00 points of keys until check-out, and the demo desk guest 22.17.
- The rank learner learns from the hotels' answer shares themselves, not only from the ranking. F10's check (mean 2^score at most 1) is met by neither ranking; see "Not done".

**What a guest notices with the default:** nothing. It is the evening's ranking.

**Test:** `test_average_ranking_is_the_same_for_every_stay`. Own varies with the guest; average does not.

## Q8 (F9): "I don't know", breakfast, extra questions

### (a) What "I don't know" costs

**The measure.** "I don't know" scores 0 bits and uses one question. A wrong tap uses the question too, and on average costs:
- with the chosen defaults: −2.45 bits (genuine guest, n = 4,732 wrong taps; median −2.42);
- with extra questions 0: −2.53 bits;
- in the old code: −2.58 bits (n = 4,074).

**In outcomes,** with the chosen defaults:

| Genuine guest | Any key |
|---|---|
| taps a wrong option on every miss (n = 6,422) | 76.18% |
| taps "I don't know" on half of the misses (n = 3,458) | 86.21% |
| taps "I don't know" on every miss (n = 3,458) | 97.60% |

"I don't know" costs less than a wrong tap on every measure, so the task asks for no change.

**The other side, which is the main risk of this pass.** Because "I don't know" is free, whoever holds the booking e-mail can answer the booking questions and tap "I don't know" on every stay question.

| Configuration | That person's night keys (n = 6,422) |
|---|---|
| Old code | 23.40% |
| This pass, extra questions 0 | 27.80% |
| Chosen defaults | 60.56% |

They get no key until check-out, because of Q2.

**Built, off by default: `HEMY_KEY_NEEDS_STAY_FACT=on`.**
- Every key, including the night key, then needs a right answer about the stay (Q2's definition).
- Without one, the session ends with the night manager. Staff see the cap `no_stay_fact`; the guest sees the plain night-manager screen, like every other end.
- Tests: `test_every_key_needs_a_stay_fact_when_switched_on`, for both bars and both values.
- Measured with the chosen defaults (`q-own-extra2` against `q-final-keyfact`, same seeds):

| Persona | Switch off (the default) | Switch on | Change, points (95%) |
|---|---|---|---|
| Genuine guest, any key (n = 6,422) | 76.18% | 65.68% | −10.50 (±1.56) |
| Genuine guest, key until check-out | 32.03% | 32.03% | 0 |
| Genuine, "I don't know" on half of the misses (n = 3,458) | 86.21% | 73.54% | −12.67 (±1.87) |
| Genuine guest who never errs (n = 2,470) | 100.00% | 85.63% | −14.37 (±1.38) |
| Tired guest (n = 4,446) | 50.04% | 43.88% | −6.16 (±2.07) |
| Co-guest (n = 2,187) | 38.41% | 32.33% | −6.08 (±2.83) |
| Demo desk guest (n = 3,072) | 71.91% | 71.91% | 0 |
| **E-mail holder, "I don't know" on the rest** (n = 6,422) | 60.56% | **0.00%** | −60.56 |
| E-mail holder with remarks (n = 6,422) | 49.56% | 0.00% | −49.56 |
| E-mail holder, guesses (n = 6,422) | 18.72% | 6.96% | −11.76 (±1.14) |
| Watcher who goes first (n = 4,032) | 61.71% | 61.71% | 0 |
| Rank learner (n = 10,374) | 0.61% | 0.16% | −0.44 (±0.17) |
| Most common answer (n = 12,350) / hotel statistics (n = 4,446) | 0.66% / 0.76% | 0.56% / 0.76% | none beyond chance |
| Second try: genuine after a stranger (n = 3,458) | 45.49% | 33.29% | −12.20 (±2.29) |

**What the switch costs.**
- A guest whose record holds nothing that happened in the hotel can never get a key with it: a guest who has used nothing yet, or whose only facts are "nothing" answers. Even the guest who never errs reaches only 85.63%. Those guests go to the night manager.
- Against the old code, the defaults with the switch on still give genuine guests more keys (63.92% → 65.68%) and take every night key from the e-mail holder who taps "I don't know" (23.40% → 0%).
- Whether a guest with nothing on record may get a key by booking facts alone is the captain's call. The captain ruled that "the stay questions are the main check"; I did not switch it on.
- My first estimate from the default run's traces was −6.7 points. It counted "nothing" answers as stay facts; the engine does not.

### (b) Breakfast last

**What was wrong.** The breakfast question has two options and is in the booking e-mail, yet it could come early. In the old code it was asked in 280 of 6,422 genuine sessions (at question 4, 5 or 6) and in 273 of the e-mail holder's.

**Change.** In `eligible_candidates`, with `HEMY_BREAKFAST=last` (default), breakfast is dropped whenever any other question is eligible. It comes only when nothing else is left.

**Setting:** `HEMY_BREAKFAST=last` | `normal` (the evening).

**Test:** `test_breakfast_only_when_nothing_else_is_left`.

**Numbers:**
- Alone (`i-breakfast`): breakfast was asked in 0 of 6,422 genuine sessions; no rate changed beyond chance. Genuine guest −0.11 points (±1.66); e-mail holder with remarks −0.89 (±1.71); rank learner 28 → 17 keys of 10,374.
- With the chosen defaults, breakfast is the 7th or 8th question in 304 of 6,422 genuine sessions, when nothing else is left (34 and 270 times), and it never comes earlier.

**What a guest notices:** the breakfast question comes last or not at all.

### (c) Up to 2 more questions

**Change:** `engine._question_limit`. After the sixth question, while the score sits between the night-manager bar and the night-key bar, the session asks up to `HEMY_EXTRA_QUESTIONS` more.
- The lower bar is checked on the answers alone, like the early stop.
- The question payload's `max` grows with it (7, then 8), and the kiosk draws that many ticks.

**Setting:** `HEMY_EXTRA_QUESTIONS=2` (default by the rule) | `0` (the evening) | `1`.

**Tests:**
- `test_extra_questions_only_between_the_bars` (both values);
- `test_extra_questions_in_a_session`: a session of "I don't know" taps reaches 8 questions and ends with the night manager.
- The shared session helper of `test_engine.py` now allows up to 8 questions.

**The rule.** Default 2 only if the genuine any-key rate rises by 5 points or more, while the best stranger strategy stays under 1% any key and under 0.1% key until check-out.

**Measured** with every other chosen default, same seeds (`q-new-own` against `q-own-extra2`):

| Persona | Extra 0 | Extra 2 | Change, points (95%) |
|---|---|---|---|
| **Genuine guest, any key** (n = 6,422) | 59.62% | 76.18% | **+16.55 (±1.59)** |
| Genuine guest, key until check-out | 31.91% | 32.03% | +0.12 (±1.61) |
| Tired guest, any key (n = 4,446) | 35.04% | 50.04% | +15.00 (±2.03) |
| Co-guest, any key (n = 2,187) | 25.10% | 38.41% | +13.31 (±2.73) |
| Demo desk guest, any key (n = 3,072) | 57.32% | 71.91% | +14.58 (±2.36) |
| **Best stranger, any key:** hotel statistics (n = 4,446) | 0.40% (18) | **0.76% (34)** | +0.36 (±0.32) |
| Most common answer (n = 12,350) | 0.15% (18) | 0.66% (81) | +0.51 (±0.16) |
| Rank learner (n = 10,374) | 0.10% (10) | 0.61% (63) | +0.51 (±0.16) |
| Random taps / odd one out | 0.04% / 0.10% | 0.04% / 0.10% | none |
| **Best stranger, key until check-out:** odd one out (n = 10,374) | 0.08% (8) | **0.06% (6)** | −0.02 (±0.07) |
| Second try: stranger twice (n = 3,458) | 0.23% | 0.46% | +0.23 (±0.28) |
| E-mail holder, "I don't know" on the rest (n = 6,422) | 27.80% | 60.56% | +32.76 (±1.62) |
| E-mail holder with remarks (n = 6,422) | 26.95% | 49.56% | +22.61 (±1.63) |
| E-mail holder, guesses (n = 6,422) | 8.80% | 18.72% | +9.92 (±1.18) |
| Watcher who goes first (n = 4,032) | 43.68% | 61.71% | +18.03 (±2.14) |

**Decision: the rule holds, so the default is 2.** Genuine guests gain +16.55 points (at least 5 needed). The best stranger reaches 0.76% any key (under 1%) and 0.06% key until check-out (under 0.1%).
- The rule holds on the point estimates, not with a margin. The 95% upper bounds are about 1.02% and 0.10%.

**What the rule does not count:**
- The e-mail holder: night keys up from 27.80% to 60.56% (see (a) for the switch against it).
- The watcher who goes first: 43.68% → 61.71%.
- The strangers' mean 2^score: rank learner 1.56 → 2.11, most common answer 0.92 → 1.39.

**What a guest or the desk host notices:**
- A session that would have ended with the night manager after six questions asks up to two more. The tick row grows to 7, then 8.
- Questions per genuine session: mean 5.83 → 6.44.
- Many more night keys: in the simulation 44% of genuine sessions end with one, against 26% in the old code. That means more "Was this you?" e-mails and more breakfast checks for the desk.

## Settings

Every setting this pass reads:
- All are read at each use, so a change takes effect without a restart.
- None has to be set for the chosen defaults.
- A value that is not listed counts as the default.

| Setting | Default | Other values | Read in |
|---|---|---|---|
| `HEMY_REMARKS` | `answer` | `filter` (the evening) | engine `_screen` |
| `HEMY_FULL_NEEDS_STAY_FACT` | `on` | `off` (the evening) | engine `_full_or_capped` |
| `HEMY_SCHEDULE_AT_BITS` | `6` | any number of bits; `never`; `right` (the evening); `off` or `always` | engine `_schedule_open` |
| `HEMY_EXCLUDES` | `stay` | `session` (the evening) | questions `blocked_by` |
| `HEMY_LONG_STAY_CHECKOUT` | `skip` | `replace` (the evening) | questions `applies` (checkout_day) |
| `HEMY_LISTENER_DK` | `on` | `off` (the evening) | engine `_free_text` |
| `HEMY_RANK` | `own` (the evening) | `average` | questions `eligible_candidates` |
| `HEMY_BREAKFAST` | `last` | `normal` (the evening) | questions `eligible_candidates` |
| `HEMY_EXTRA_QUESTIONS` | `2` | `0` (the evening), `1` | engine `_question_limit` |
| `HEMY_KEY_NEEDS_STAY_FACT` | `off` (the evening) | `on` (proposal, Q8a) | engine `_full_or_capped`, `_limited_or_human` |

The evening's behaviour, all in one line:

```
HEMY_REMARKS=filter HEMY_FULL_NEEDS_STAY_FACT=off HEMY_SCHEDULE_AT_BITS=right HEMY_EXCLUDES=session HEMY_LONG_STAY_CHECKOUT=replace HEMY_LISTENER_DK=off HEMY_RANK=own HEMY_BREAKFAST=normal HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off
```

With these values, the simulation gives exactly the old code's sessions.

After the merge the ten settings are also registered in `config.PASS_SETTINGS` (fitted patch), so `GET /api/staff/settings` and release.sh's printout list them with their defaults and evening values. Without the registration they still work, and the server does not call them typos, because its check reads every `HEMY_*` name in the `hemy` package's code.

The pass's other settings belong to other roles, and my code reads none of them: `HEMY_SECOND_KEY`, `HEMY_HOTEL_LOCK`, `HEMY_NIGHT_CALL`, `HEMY_NIGHT_CALL_WAIT_S`, `HEMY_TEST_SWITCHES`, `HEMY_ALLOWED_HOSTS`.

## Files changed

Paths in `src/`:

- **`hemy/engine.py`:**
  - What changed: remarks become answers (Q1); FULL needs a stay fact (Q2); schedule questions by score (Q3); the listener gets "I don't know" (Q6); extra questions (Q8c); the every-key switch (Q8a); the replay listener takes "I don't know" only as the whole phrase (Q6); the staff trace marks remarks (Q1).
  - Functions touched: `ReplayPorter.label_answer`; `_question_payload` (`max`); `_candidates`; `_next` (two lines: the question limit, and `max` in the "question" event); `_answer` (marking stay facts, and the two stop lines); `_free_text`; `_screen`; `_finish_by_score`; `session_view` (one field in the staff trace).
  - New: `_schedule_open`, `_question_limit`, `_answers_score`, `_has_stay_fact`, `_full_or_capped`, `_limited_or_human`, `_remark_as_answer`, plus constants and the settings comment at the top.
  - Not touched: `start`, the block of `_finish` that writes keys, notices and events, and `handover`.
- **`hemy/questions.py`:**
  - the settings helper `setting()`;
  - exclusions both ways and over the whole stay (Q4, `blocked_by`);
  - ranking by the average (Q7, `average_info`; not the default);
  - breakfast last (Q8b);
  - remark checks and weights (Q1, `family_use`, `remark_weight`);
  - no check-out question for a departure outside the days shown (Q5, `applies`);
  - the `withhold` argument for the engine's schedule rule;
  - the docstring.
  - after the restart: the `shown` argument of `blocked_by` and `eligible_candidates` (parked questions block their relatives, Q4).
- **`questions.yaml`:** wording, 10 texts (Q6).
- **`tools/eval/simulate.py`:**
  - `MemoBank.average_info`, a memo of the new average. It is exact during a simulation and only adds speed.
  - after the restart: `STATE_TABLES` also names the shared tree's new tables `parked` and `calls`, and `Harness.wipe` skips tables the tree does not have (the server agent's request).
- **`tests/test_scoring.py`:** new; 24 test functions and 26 test cases, covering every change and setting. Two were added after the restart (parked questions, Q4); one of them skips in a tree without parked questions.
- **`tests/e2e/lib.mjs`** (after the restart): `kioskAnswerAll` follows up to 8 answers and then looks once more for the end screen (`MAX_ANSWERS = 8`), so that a session with the extra questions (Q8c) is followed to its end. It was 8 looks in all, which ended a session of 8 questions as "too many questions".
- **`tests/test_questions.py`:** `test_excludes_block_only_what_a_question_gives_away` checks both rules: by default both ways, and with `HEMY_EXCLUDES=session` the evening's one way.
- **`tests/test_hardening.py`:** `test_schedule_questions_come_only_after_a_right_answer` runs with the evening's settings (`HEMY_SCHEDULE_AT_BITS=right`, `HEMY_EXCLUDES=session`, `HEMY_RANK=own`). The new default is tested in `test_scoring.py`.
- **`tests/test_engine.py`:** one line. The shared helper `run_session` allows up to 8 questions instead of 6 (Q8c). It is used by 5 tests in `test_engine.py` and `test_api.py`.

Not touched in the copy: `api.py`, `store.py`, `checkin.py`, `events.py`, `config.py`, `porter.py`, `prompts.py`, `assistant.py`, and every web file.

Only in the fitted patch `scoring-onto-src-0116.patch` (they need the shared tree's server changes):
- **`hemy/engine.py`, `_candidates`:** passes `shown=self.db.parked_templates(owner)` when empty starts are free (the server's parked questions).
- **`hemy/store.py`:** new `StateDB.parked_templates(owner)`, one `SELECT template_id FROM parked WHERE owner=?`.
- **`hemy/config.py`:** `register_setting(...)` for the ten settings of "Settings", after `HEMY_NIGHT_CALL_WAIT_S`.

Scratch, not product: `scoring/measure.py` got `--engine attr=value` (see "Restart after the crash", item 5).

## Tests

- **Offline suite**, run from `q-src` (`hemy` imported from `q-src/hemy`) with `LLM_BASE_URL=http://127.0.0.1:9/v1` so that the three live porter tests skip instead of calling the shared model, 01:07:
  - the whole suite, `test_voice.py` included: **160 passed, 13 skipped, 0 failed** in 21.6 s;
  - the skips: the 3 live porter tests (no model), `test_the_engine_passes_parked_questions_as_shown` (no parked questions in the copy), 9 voice tests (they need result files or the real Whisper);
  - without `test_voice.py`: 120 passed, 4 skipped. The voice role's tests: 40 passed, 9 skipped.
- **The shared suite with the fitted patch**, on a copy of `src/` as of 00:56 plus `scoring-onto-src-0116.patch`, without `test_voice.py`: **230 passed, 3 skipped, 0 failed** (01:15). The parked-question test runs and passes there.
- **Flaky test, not mine and not new:** `test_hardening.py::test_requests_typed_at_the_kiosk_are_not_evidence`.
  - It failed once in my runs. On the old code it fails 1 run in 30 as well.
  - Cause: `kept` counts every request ever logged for the room. When the desk check-in draws room 106, which has two requests from earlier stays (2 and 3 Dec), the count is 8 instead of 5.
  - The fix belongs to the test's owner; see Requests.
- **Live model calls this pass:** about 80 of the ~150 allowed. The F18 check made 60. About 20 came from two early suite runs before I set `LLM_BASE_URL`.

## Trial server and e2e

**Setup.**
- The trial server ran from `q-src` in replay mode on port 8072, with the staff token on and fresh scratch data and state under `scoring/trial/`.
- uvicorn came from the hemy venv: `run.sh` would pick the system Python here, because `../.venv` does not exist under the work copy.
- `tests/e2e/integration.mjs` ran with `PY` set to the hemy venv's Python. The helper's default path (`../../../.venv`) does not exist under the work copy either, and a first run without it stopped in (c) at the helper, not in the product.

**Results:**
- **Chosen defaults: 56 passed, 2 failed** (`scoring/trial/e2e-run2-defaults.log`).
  - Both failures are in block (e) and come from the test helper, not from the product. `kioskAnswerAll` (lib.mjs) loops 8 times; with the extra questions a session of "I don't know" taps has 8 questions, so the loop ends before it sees the end screen ("too many questions").
  - In a scratch copy of the e2e folder with the loop at 9, block (e) passed 6 of 6 (`scoring/trial/e2e-only-e-bound9.log`): the unknown room and the known room both ended with the night manager after 8 questions, the end screens were identical, and the server times were within 8 ms (answers) and 14 ms (start and first question).
  - Block (c), the desk guest with true answers, ended FULL as required.
- **With `HEMY_RANK=average`** (the Q7 check): block (c) failed in 3 runs of 3. The desk guest who answers everything right got a night key after 6 questions.

**Stopped** by PID: 2092462, 2093886 and 2100183, one per data reset. Port 8072 was free at 00:03.

**Again after the restart** (the copy with the additions; trial server on 8072 from `q-src`, replay mode, staff token on, fresh scratch data and state under `scoring/r2/trial/`, 01:08):
- **51 passed, 1 failed** (`scoring/r2/trial/e2e.log`). The failure is block (a)'s first check, "a booked arrival exists for today": after midnight the test looks for arrivals on the calendar date, while the generated hotel books them on the hotel day (Requests 13). Its other checks did not run.
- Block (e) now passes in full: "I don't know" throughout gave 8 questions on the unknown room 999 and 8 on the known room 101, both ended with the night manager, the end screens were identical, and the server times were within 7 ms (answers) and 20 ms (start and first question).
- Block (c): the desk guest with true answers got the key until check-out after 6 questions. Block (d): all strangers ended with the night manager, one of them after 8 questions.
- **Blocks (a) and (b) once more** with that one date line changed in a scratch copy of the e2e folder (`scoring/r2/e2e-copy`), on a second fresh trial server: **14 passed, 0 failed** (`scoring/r2/trial-a/e2e-ab.log`).
- Stopped by PID: 2163850 and 2170175 (the first `kill` named a wrapper PID; the server was then found by its port and its `HEMY_STATE`). Port 8072 was free at 01:13.

## For the merge

1. **Take `scoring-onto-src-0116.patch`** (from `src/`: `patch -p1 --dry-run < ../docs/night/scoring-onto-src-0116.patch`, then without `--dry-run`).
   - It was made at 01:16 against the shared files as they were at 00:56 and still were at 01:16 (`engine.py` 23:56, `store.py` 23:51, `config.py` 23:51, `test_engine.py` and `test_hardening.py` 23:59; `questions.py`, `questions.yaml`, `simulate.py`, `test_questions.py` and `lib.mjs` as in `base-src`). It applies without offsets and reproduces the tested copy byte for byte.
   - The fresh diff of the copy (`scoring.patch`) fails 2 of its `engine.py` hunks on the shared tree, as before: the constants block (other roles added constants after `HANDOVER_EVERY_S`) and `_candidates` (the server's branch for unknown rooms). The fitted patch has both placed by hand.
   - If a shared file has changed since 01:16, use the fresh diff and put the failed hunks by hand into the functions named under "Files changed"; the fitted patch shows where each goes.
   - Tested: the shared suite on the patched copy, 230 passed, 3 skipped; a small equivalence run gave the copy's sessions (see "Restart after the crash").
2. **Three pieces are only in the fitted patch** (they need the shared tree's server changes). If you merge by hand, add them:
   - `engine._candidates`, after the `asked |= ...` branches:
     ```python
     shown = (self.db.parked_templates(self._owner(s, s["_row"]["hotel_night"]))
              if self.free_empty_starts and s.get("_row") else None)
     ```
     and pass `shown=shown` to `eligible_candidates`.
   - `store.StateDB.parked_templates(owner)`: `return {r["template_id"] for r in self._rows("SELECT template_id FROM parked WHERE owner=?", (owner,))}`.
   - The ten `register_setting(...)` calls at the end of the settings block in `config.py` (copy them from the patch). Their defaults and old values are those of "Settings". `questions.setting()` and `config.setting()` agree: an empty value or one outside the choices gives the default.
   - `test_the_engine_passes_parked_questions_as_shown` fails on the shared tree until the first two are in.
3. **PORTER.md R1 meets this patch in `engine._free_text` and `engine._screen`.** Both change the call to `_screen`. Keep both arguments:
   - `async def _screen(self, s, text, field="remark", question=None, answer_family=None)`, which passes `field` and `question` to the porter as R1 says, and keeps this patch's body (the remark becomes an answer through `_remark_as_answer(s, fam, answer_family)`).
   - In `_free_text`: `scr = await self._screen(s, free_text, "answer", cur["text"], answer_family=cur.get("family"))`.
   - `say()` keeps calling `_screen(s, text)`: a remark, no family on screen.
4. **The equivalence check.** After the merge, the server's rules are attributes of the engine, and engines built in code (`simulate.py`, and through it `measure.py`) take them from `LostKeyEngine`'s defaults, not from the environment. So for the evening's server rules use `measure.py ... --engine second_key=limited --engine hotel_lock=stop --engine night_call=false --engine full_key_notice=false`, and compare with the copy's runs in `scoring/out/` (`q-own-extra2` = the chosen defaults; `r2-defaults` is the same). `scoring/r2/tools/same_sessions.py <tag a> <tag b>` compares two runs session for session. Expect one difference: the desk guests' room numbers in the watcher runs (the shared desk check-in prefers floors 5 to 9).
5. **Run the offline suite.** If `test_requests_typed_at_the_kiosk_are_not_evidence` fails, run it once more; see Tests.
6. **The e2e before 06:00:** block (a) fails on fresh data because of the test's date (Requests 13). Run it with that line changed, or run `ONLY=b,c,d,e,f,g,h,i` and say so.
7. **The captain decides on the e-mail holder before Saturday.** Three ways, each one environment variable:
   - keep the defaults (genuine 76.18% any key; e-mail holder with "I don't know" 60.56% night keys);
   - `HEMY_KEY_NEEDS_STAY_FACT=on` (genuine 65.68%, that e-mail holder 0%; guests with nothing on record go to the night manager; see Q8a). For the desk test with people it costs nothing in simulation: the demo desk guest stays at 71.91% any key (n = 3,072), because a desk guest's record always holds something that happened in the hotel. (The watcher who goes first, who saw all of it, also stays at 61.71%.);
   - `HEMY_EXTRA_QUESTIONS=0` (genuine 59.62%, that e-mail holder 27.80%).
8. **No setting has to be set for the chosen defaults.** To go back to the evening, item by item, use the values in "Settings".
9. **The evaluation's numbers are stale.** The figures in `pitch/data/results` and the deck were measured on the evening's code, and this patch changes the simulated genuine rates (any key +12.3 points, key until check-out −5.6 points in my driver). Re-running the evaluation is the lead's call.
10. **Long stays (Q5):** building the check-out row around the departure, instead of skipping the question, would win back most of the long-stay cost. It needs empty-room decoys of the same shape. Not built.
11. **`docs/HARDENING.md`:** three corrections are in Q3 (the S4/P4 row, the first bullet of section 5, and the paragraph below the Group 5 table).

## Requests

1. **`web/shared/ops.js`** (`CAP_TEXT`): add `no_stay_fact: 'No right answer about the stay',`. The text has to fit two cases: a night key instead of a key until check-out, and, with `HEMY_KEY_NEEDS_STAY_FACT=on`, a night-manager outcome.
2. **`web/staff/staff.js`**, line 142: the staff trace now has `remark: true|false` on each entry. Show a remark differently from a wrong answer, for example `familyLabel(t.family) + (t.remark ? ' (said not used)' : ' ' + (RES[t.result] || ''))`.
3. **`hemy/api.py`** (server roles):
   - `calibration()`, around line 590: skip trace entries with `x.get("remark")`. They are not answers to a question, and they would count as wrong answers of genuine guests.
   - The morning summary, line 554 (`"labels": [x["result"] for x in s["trace"]]`): skip or mark remark entries.
4. **`web/audience/audience.js`:**
   - Evidence events with `remark: true` carry the n of the open question. They should not be drawn as that question's step.
   - `xAt` divides by 6; with the default of Q8c a session can have 7 or 8 questions.
5. **Kiosk (`web/kiosk/kiosk.js`):**
   - With extra questions, `max` in the question payload is 7 or 8. The tick row follows `q.max`; please check the layout with 8 ticks on the temi.
   - The other half of F18: show the listener's proposal as a highlighted option, not only as a confirm sheet, so that a similar but wrong option is easy to refuse.
6. **`web/stage/assets/qtext.js`** (lines 116 and 196 hold old German keys) and **`web/kiosk/mock.js`** (line 28): the 10 changed texts of Q6, old → new as in the table.
7. **The captain or a Swiss team member:** read the six German texts of Q6 once.
8. **`tests/test_hardening.py`** (owner of `test_requests_typed_at_the_kiosk_are_not_evidence`): count only tonight's requests in `kept`, for example by the count before the five requests or by `ts`.
9. **`docs/HARDENING.md`** (lead): replace the S4/P4 row, the first bullet of section 5 and the paragraph below the Group 5 table with the texts in Q3.
10. **The captain:** decide on the e-mail holder; see "For the merge", point 7.
11. ~~`tests/e2e/lib.mjs`, `kioskAnswerAll`: follow sessions of 8 questions.~~ Done after the restart, in the patch (the test following the engine's new rule).
12. **The lead:** decide `HEMY_RANK` with the numbers in Q7. Average fixes the odd-one-out attack, but costs keys until check-out and fails e2e block (c).
13. **`tests/e2e/lib.mjs`, `todayIso()`** (integrator; not my change, so not in the patch): use the hotel day of `gen_hotel.py`, which before 06:00 is still yesterday. Otherwise block (a) of `integration.mjs` (and `shots.mjs`) finds no booked arrival on fresh data between midnight and 06:00, which is when the merge, the fixer and the release run tonight. Tested in a scratch copy: blocks (a) and (b) 14 passed, 0 failed at 01:13.
    ```js
    export function todayIso() {   // the hotel day of gen_hotel.py: before 06:00 it is still yesterday's
      const d = new Date(new Date(Date.now() - 6 * 3600e3).toLocaleString('en-US', { timeZone: 'Europe/Zurich' }));
    ```
14. **Server roles, about the remark and the extra questions:** see "Restart after the crash", "Found and not changed". If the lead wants a remark never to change the number of questions, `_question_limit` would check the upper bar on `_answers_score(s)` too. Then those sessions end after six questions with the night manager instead.

## Not done

- **F10 is not fully met.** With either ranking, the rank learner keeps a mean 2^score above 1: own 1.56 [0.92, 2.20] and average 1.72 [1.24, 2.19] with extra questions 0; own 2.11 [1.50, 2.71] with the chosen defaults. Its key rates stay low: with the chosen defaults, 63 of 10,374 any key and 3 until check-out. It exploits the answer shares behind the proportional draw of wrong options, which the task said to keep.
- **The "no match" half of F18:** for 6 of 24 items the listener still proposes a similar real option. A fix needs prompts.py or porter.py, which are not mine, or the kiosk change in Requests.
- **The e-mail holder with "I don't know":** not solved by default. The switch is built and off; see Q8a.
- **Long stays:** the cost of Q5 was measured on the red team's four stays only. The row-around-the-departure alternative is not built.
- **Runs dropped for time:**
  - `i-extra2`, Q8c alone on the old code. The rule was judged in the chosen configuration instead.
  - `q-old-ehdk`, the old-behaviour equality check for the new `email_holder_dk` persona. The other 26 personas were checked.
  - "never" against 6 for Q3 with extra questions 2. The decision was taken with extra questions 0, where "never" cost the demo guest 30 points of keys until check-out.
- **The German texts** were not read by a native speaker.
- **After the restart, not done:**
  - The whole table was not measured again on the final code: the additions do nothing in the copy unless `shown` is passed, and 13 runs (81,599 sessions) were checked identical instead.
  - PORTER.md R1 is not in the patch: it changes `porter.py` too, and the lead gave it to the merge agent (INPUTS.md, section 9). How it meets this patch is in "For the merge", point 3.
  - The settings registration and the engine side of parked questions could not be tested in the copy (no registry, no parking there); they were tested on the patched copy of the shared tree.
  - No live model calls after the restart (the first agent made about 80 of the ~150 allowed).

## Risks for Saturday

- **The e-mail holder:** with the defaults, whoever holds the booking e-mail gets a night key in 60.56% of tries (simulation) by tapping "I don't know" on the stay questions. It can be switched off with one variable; see "For the merge", point 7. The same person sees a schedule question in 3.3% of sessions on stays with a schedule request (Q3).
- **The deck is stale:** the patch changes every simulated rate the deck shows (genuine guests: any key +12.3 points, key until check-out −5.6 points).
- **Desk workload:** more night keys mean more "Was this you?" e-mails and breakfast checks for the desk (44% of genuine sessions against 26%).
- **The merge:** `engine.py` is shared with the server roles, so the merge may need hand work. The fitted patch of 01:16 fits the shared tree as it was then, and PORTER.md R1 changes the same two functions (`_screen`, `_free_text`); see "For the merge", points 1 to 3.
- **Extra questions say what the early stop already says, one step later:** a 7th question tells whoever is at the screen that the score after six is above the night-manager bar, as every further question after an answer does today (the early stop). After a remark it can also say that the remark counted (511 of 6,422 sessions of the e-mail holder with remarks; see "Restart after the crash"). With the chosen defaults a 7th question came for genuine guests in 37.4% of sessions (n = 6,422) and for strangers in 5.5% (odd one out, n = 10,374), 6.5% (random taps, n = 4,446), 8.1% (most common answer, n = 12,350), 12.6% (rank learner, n = 10,374) and 14.8% (hotel statistics, n = 4,446) (`q-own-extra2`).
- **Pages not yet updated:**
  - Until `staff.js` and `ops.js` change, staff see a remark as a wrong answer and the new cap as "No stay fact".
  - The audience chart was drawn for 6 questions.
- **Long stays:** a guest who stays longer than the four days shown never gets the check-out question. On event-rich long stays this costs about 6 points of any key and 23 points of keys until check-out.
- **The listener's "I don't know"** was checked live on 60 items only.
- **One flaky test** in `test_hardening.py`, about 1 run in 30.
- **The integrator's e2e:** block (e) passes now that `lib.mjs` follows 8-question sessions (in the patch). Block (a) fails on fresh data between midnight and 06:00 until `todayIso()` is changed (Requests 13); that is the test, not the product.
