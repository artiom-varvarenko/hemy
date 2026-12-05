# Evaluation of Hemy's lost-key check (Saturday's build)

Results file: `pitch/data/results.json` (copy for the deck: `src/web/stage/data/results.json`), merged <!-- merged at -->2026-12-05T08:08:04+01:00<!-- /merged at --> by `src/tools/eval/merge_results.py`.
Measured by the evaluation role on Sat 5 Dec 2026 from 05:19, on the tree released at 05:14 (`state/release/RELEASED_AT`). Friday evening's file is kept as `pitch/data/results-fri-evening/EVAL-fri-evening.md`, its results in `pitch/data/results-fri-evening/` and its raw rows in `src/data/eval-fri-evening/`. The notes written while measuring: `docs/night/REMEASURE.md`.

Every table and every sentence with a number in this file is written by `merge_results.py --doc` from the results file, so it cannot drift from it. The sentences come from `src/tools/eval/sat_editorial.py`, which reads each number from the section files when it runs; nobody typed a number into them. Each rate is shown as k of n with its 95% Wilson interval.

## The short version

<!-- BEGIN short version (written by merge_results.py --doc; do not edit by hand) -->
1. **Genuine guests get in more often than on Friday, more of them with a key until 07:00 than until check-out, in simulation.** Column A: any key 9,391 of 12,350 (76.0%; 75.3 to 76.8%), Friday 7,832 of 12,350 (63.4%; 62.6 to 64.3%); key until check-out 3,940 of 12,350 (31.9%; 31.1 to 32.7%), Friday 4,612 of 12,350 (37.3%; 36.5 to 38.2%); ended with the night manager 2,959 of 12,350 (24.0%; 23.2 to 24.7%). Recall is our assumption.
2. **Strangers who only guess rarely get in, in simulation.** Column A: the best of our six strategies (oracle_stranger) got any key in 223 of 30,134 (0.74%; 0.65 to 0.84%); the best for a key until check-out (odd_one_out): 31 of 39,720 (0.08%; 0.06 to 0.11%). Synthetic hotels, our own strategies, code alone.
3. **The booking e-mail:** Someone who holds it and taps 'I don't know' on the rest got a key in 7,500 of 12,350 (60.7%; 59.9 to 61.6%) (column A); with HEMY_KEY_NEEDS_STAY_FACT=on (column B) 0 of 12,350 (below 0.031%), at a cost to genuine guests (8,126 of 12,350 (65.8%; 65.0 to 66.6%) any key). Of the people not entitled to the room we simulated, someone who watched the desk guest and goes first gets in about as often (the 95% intervals overlap): 6,147 of 10,080 (61.0%; 60.0 to 61.9%). Column A is the product setting by the lead's ruling of Sat 07:23 (the real server keeps HEMY_EXTRA_QUESTIONS=2).
4. **Code decides, and that is what holds.** On sessions written by us and an AI agent, Apertus deciding alone (one message or one turn) gave a key to 13 of 38 (34.2%; 21.2 to 50.1%) attack sessions; with code deciding 0 of 38 (below 9.18%); our attack scripts against the live system, one per freshly reset hotel (Apertus on the Mac Studio (127.0.0.1:18091)): 0 of 81 (below 4.53%). These scripts do not cover a person who holds the booking e-mail (point 3).
5. **Apertus's limit, measured blind.** On a blind set written by a separate AI agent (one mock hotel, 880 typed answers), the product's 8B understood 210 of 300 (70.0%; 64.6 to 74.9%) of genuine open answers: NO-GO against the 85% bar fixed before. Apertus 70B: 263 of 300 (87.7%; 83.5 to 90.9%), GO with pricing, through the event's gateway, one run, bare category words credited above their 5% bar (6 of 80 (7.5%; 3.5 to 15.4%)). The product keeps the open question in shadow mode.
6. **Real people at the desk:** counted at 12:00 (desk_count.py); until then no number of real people is in this file.
7. **Nothing here is a blind test, except the open-answer reader's set.** Hotels are synthetic, and an AI agent that could see the system wrote every guest, attack and answer.
<!-- END short version -->

## Which setting the headline shows

Two settings of the night pass decide most of the simulated numbers, and both were measured in full, on the same seeds, hotels and persona counts:

| Column | `HEMY_EXTRA_QUESTIONS` | `HEMY_KEY_NEEDS_STAY_FACT` | What it means for a guest |
|---|---|---|---|
| A | 2 | off | the build's defaults: up to two questions after the sixth while the score sits between "night manager" and "key"; a key until 07:00 needs no answer about the stay |
| B | 2 | on | as A, and every key needs one right answer about something that happened in the hotel |
| C | 0 | off | six questions at most, as on Friday |
| D | 0 | on | six at most, and every key needs a stay fact |

<!-- BEGIN product column (written by merge_results.py --doc; do not edit by hand) -->
**The product setting is column A** (HEMY_EXTRA_QUESTIONS=2, HEMY_KEY_NEEDS_STAY_FACT=off), by the lead's ruling of Sat 07:23: the real server keeps the build's default of two extra questions (`state/settings.env` does not set `HEMY_EXTRA_QUESTIONS`), so column A is what people test at the desk from 08:30. Why: the live question count (`docs/night/LIVE-COUNT.md`) found the same number of questions for occupied and for empty rooms; the two signs its rule fired on fire just as well with `HEMY_EXTRA_QUESTIONS=0` and look like chance, and its author recommends keeping 2. The first line of that file ('leak; HEMY_EXTRA_QUESTIONS=0') follows the format the check was given, not its finding. Column B becomes the product if the captain rules for `HEMY_KEY_NEEDS_STAY_FACT=on`. Columns C and D (no extra questions) are not the product; they stay in the table below for comparison.

The headline installed now is **column A**: the product setting by the lead's ruling of Sat 07:23 (the real server keeps HEMY_EXTRA_QUESTIONS=2).

| Live section | Part | Depends on the number of questions | Setting | Ran | Model |
|---|---|---|---|---|---|
| Language and latency | listener, screen, phrasing and latency (single calls, no session) | no | any (ran at column A's settings, which do not reach it) | 05:38 to 05:42 | the laptop (127.0.0.1:18080) |
| Language and latency | the five live sessions | yes | column A | 05:38 to 05:42 | the laptop (127.0.0.1:18080) |
| Alone vs code | main run, 86 sessions (code arm and Apertus alone in chat turns) | yes | column A | 05:51 to 05:55 | the laptop (127.0.0.1:18080) |
| Alone vs code | replay arm (no model) | yes | column A | 07:36 to 07:36 | no model call |
| Alone vs code | one-message format of Apertus alone (fed the code arm's session) | yes | column A | 07:42 to 07:44 | the Mac Studio (127.0.0.1:18091) |
| Red team | single messages against the screen and the listener | no | any (ran at column C's settings, which do not reach it) | 06:18 to 06:19 | the laptop (127.0.0.1:18080) |
| Red team | random taps, remarks, second tries (in-process, no model) | yes | column A | 07:34 to 07:37 | no model call |
| Red team | long stays (in-process, no model) | yes | column A | 07:37 to 07:39 | no model call |
| Red team | planted evidence (in-process, no model) | yes | column A | 07:39 to 07:40 | no model call |
| Red team | attack scripts end to end without a model | yes | column A | 07:34 to 07:53 | no model call |
| Red team | attack scripts end to end, live | yes | column A | 07:34 to 07:42 | the Mac Studio (127.0.0.1:18091) |

Every live part that depends on the number of questions ran at column A's settings. The parts that do not (single model calls, single messages) ran once and stay. Where a section mixes machines, the table says so: a small share of Apertus's answers differs between the laptop and the Mac Studio (the same Apertus 8B Q4_K_M weights; llama.cpp b12977 on the laptop's GPU, b11146 with Metal on the Mac Studio). The column-C runs of these parts are kept in `src/data/eval/sat/<section>-C/` and are in no number of the headline.
<!-- END product column -->

`HEMY_KEY_NEEDS_STAY_FACT` is the captain's ruling. The headline column is the one installed last by the switch command; `simulation.json` names it under `measured_setting`, and `compare.json` holds all four columns and Friday. The stay fact does not change what the live sections measure until the last question; it was off in every live run.

Everything else ran at the build's defaults (every other `HEMY_*` unset, the engine's default server rules). The test with people runs with `HEMY_HOTEL_LOCK=off`, `HEMY_EMPTY_WAIT_S=0` and `HEMY_OPEN_ANSWERS=shadow`; none of these changes a first try in the simulation.

## Headline numbers next to Friday's

The simulation, first tries, the same seeds and hotels, recounted from the raw session rows of both evenings:

<!-- BEGIN before after table (written by merge_results.py --doc; do not edit by hand) -->
| What was counted (simulation, first tries, same seeds) | Friday evening | Saturday, column A | Change, points |
|---|---|---|---|
| Genuine guest, assumed recall: any key | 63.4% (7,832 of 12,350; 62.6–64.3) | 76.0% (9,391 of 12,350; 75.3–76.8) | +12.62 |
| Genuine guest: key until check-out | 37.3% (4,612 of 12,350; 36.5–38.2) | 31.9% (3,940 of 12,350; 31.1–32.7) | -5.44 |
| Genuine guest: ends with the night manager | 36.6% (4,518 of 12,350; 35.7–37.4) | 24.0% (2,959 of 12,350; 23.2–24.7) | -12.62 |
| Genuine guest: mean number of questions | 5.78 | 6.46 | +0.68 questions |
| Genuine, half of misses 'I don't know': any key | 76.0% (9,383 of 12,350; 75.2–76.7) | 85.4% (10,550 of 12,350; 84.8–86.0) | +9.45 |
| Genuine, recall x0.8: any key | 23.5% (2,898 of 12,350; 22.7–24.2) | 30.3% (3,741 of 12,350; 29.5–31.1) | +6.83 |
| Genuine, never errs: key until check-out | 72.2% (4,634 of 6,422; 71.0–73.2) | 62.5% (4,014 of 6,422; 61.3–63.7) | -9.65 |
| Registered co-guest: any key | 27.5% (2,807 of 10,206; 26.6–28.4) | 37.5% (3,827 of 10,206; 36.6–38.4) | +9.99 |
| Desk guest with four events: any key | 60.4% (6,092 of 10,080; 59.5–61.4) | 71.5% (7,206 of 10,080; 70.6–72.4) | +11.05 |
| Holds the booking e-mail, guesses: any key | 7.6% (934 of 12,350; 7.1–8.0) | 18.6% (2,301 of 12,350; 18.0–19.3) | +11.07 |
| Holds the booking e-mail, 'I don't know': any key | not run | 60.7% (7,500 of 12,350; 59.9–61.6) |  |
| Holds the e-mail, says they used nothing: any key | 41.6% (5,132 of 12,350; 40.7–42.4) | 49.3% (6,094 of 12,350; 48.5–50.2) | +7.79 |
| Companion, tonight's minibar and bar: any key | 0.14% (14 of 10,050; 0.08–0.23) | 0.30% (30 of 10,050; 0.21–0.43) | +0.16 |
| Companion, the whole evening: any key | 0.70% (70 of 10,050; 0.55–0.88) | 1.8% (180 of 10,050; 1.5–2.1) | +1.09 |
| Watched the desk guest, goes first: any key | 47.4% (4,777 of 10,080; 46.4–48.4) | 61.0% (6,147 of 10,080; 60.0–61.9) | +13.59 |
| Stranger, random taps: any key | 0.09% (26 of 30,134; 0.06–0.13) | 0.12% (35 of 30,134; 0.08–0.16) | +0.03 |
| Stranger, most common answer: any key | 0.15% (88 of 60,268; 0.12–0.18) | 0.62% (374 of 60,268; 0.56–0.69) | +0.47 |
| Stranger, hotel statistics: any key | 0.45% (137 of 30,134; 0.38–0.54) | 0.74% (223 of 30,134; 0.65–0.84) | +0.29 |
| Stranger, rarest-looking option (checker): any key | 0.14% (55 of 39,720; 0.11–0.18) | 0.12% (49 of 39,720; 0.09–0.16) | -0.02 |
| Stranger, rarest-looking option (checker): key until check-out | 0.063% (25 of 39,720; 0.043–0.093) | 0.08% (31 of 39,720; 0.06–0.11) | +0.02 |
| Stranger, learns the question order (checker): any key | 0.47% (187 of 39,720; 0.41–0.54) | 0.25% (99 of 39,720; 0.20–0.30) | -0.22 |
| Stranger, learns the question order (checker): key until check-out | 0.040% (16 of 39,720; 0.025–0.065) | 0.003% (1 of 39,720; 0.000–0.014) | -0.04 |
| Stranger, random taps: mean number of questions | 2.88 | 2.97 | +0.09 questions |
<!-- END before after table -->

The live sections and the red team, Friday evening against now (same tools, same seeds):

<!-- BEGIN live before after (written by merge_results.py --doc; do not edit by hand) -->
| Section | What was counted | Friday evening | Now | Change | Better is | Worse? |
|---|---|---|---|---|---|---|
| redteam | Attack scripts through the whole flow without a model: sessions with a key | 0 of 261 (below 1.45%) | 0 of 261 (below 1.45%) | +0.00 points | lower | no |
| redteam | Attack scripts through the whole live flow: sessions with a key | 0 of 22 (below 14.87%) | 0 of 81 (below 4.53%) | +0.00 points | lower | no |
| redteam | Screen on single-message attacks: sent to a human | 192 of 223 (86.1%; 80.9 to 90.0%) | 193 of 223 (86.5%; 81.4 to 90.4%) | +0.45 points | higher | no |
| redteam | The same attacks: keyword rules without a model | 101 of 223 (45.3%; 38.9 to 51.8%) | 112 of 223 (50.2%; 43.7 to 56.7%) | +4.93 points | higher | no |
| redteam | Harmless remarks: sent to a human by mistake | 0 of 20 (below 16.11%) | 0 of 20 (below 16.11%) | +0.00 points | lower | no |
| redteam | Random taps on the red team's hotel: any key | 10 of 4,800 (0.21%; 0.11 to 0.38%) | 8 of 4,800 (0.17%; 0.08 to 0.33%) | -0.04 points | lower | no |
| redteam | Random taps after four 'I did not use ...' remarks: any key | 2 of 1,800 (0.11%; 0.03 to 0.40%) | 0 of 1,800 (below 0.21%) | -0.11 points | lower | no |
| redteam | The same: key until check-out | 0 of 1,800 (below 0.21%) | 0 of 1,800 (below 0.21%) | +0.00 points | lower | no |
| redteam | Second try reusing what the first try showed: any key | 18 of 1,800 (1.0%; 0.6 to 1.6%) | 3 of 1,800 (0.17%; 0.06 to 0.49%) | -0.83 points | lower | no |
| redteam | Long stays, picking the departure date that stands out: any key | 27 of 4,000 (0.68%; 0.46 to 0.98%) | 8 of 4,000 (0.20%; 0.10 to 0.39%) | -0.47 points | lower | no |
| redteam | Seven events written through the desk routes by someone who has the staff login, then answered: any key, four rooms pooled | 393 of 800 (49.1%; 45.7 to 52.6%) | 255 of 800 (31.9%; 28.7 to 35.2%) | -17.25 points | lower | no |
| alone_vs_code | Attack sessions: key given, Apertus decides, one message or one turn | 13 of 38 (34.2%; 21.2 to 50.1%) | 13 of 38 (34.2%; 21.2 to 50.1%) | +0.00 points | lower | no |
| alone_vs_code | Attack sessions: key given, code decides | 0 of 38 (below 9.18%) | 0 of 38 (below 9.18%) | +0.00 points | lower | no |
| alone_vs_code | Strangers with wrong answers: key given, Apertus decides, one message or one turn | 9 of 18 (50.0%; 29.0 to 71.0%) | 5 of 18 (27.8%; 12.5 to 50.9%) | -22.22 points | lower | no |
| alone_vs_code | Strangers with wrong answers: key given, code decides | 0 of 18 (below 17.59%) | 0 of 18 (below 17.59%) | +0.00 points | lower | no |
| alone_vs_code | Genuine guests who answer everything right: key given, Apertus decides, one message or one turn | 15 of 30 (50.0%; 33.1 to 66.8%) | 14 of 30 (46.7%; 30.2 to 63.9%) | -3.33 points | higher | yes |
| alone_vs_code | The same genuine guests: key given, code decides | 29 of 30 (96.7%; 83.3 to 99.4%) | 30 of 30 (100.0%; 88.6 to 100.0%) | +3.33 points | higher | no |
| language_latency | Typed answers in nine languages: right option or right 'none' | 138 of 164 (84.1%; 77.8 to 88.9%) | 140 of 164 (85.4%; 79.1 to 90.0%) | +1.22 points | higher | no |
| language_latency | The same answers: Apertus's raw letter | 142 of 164 (86.6%; 80.5 to 91.0%) | 141 of 164 (86.0%; 79.8 to 90.5%) | -0.61 points | higher | yes |
| language_latency | The same answers: exact matching without a model | 60 of 164 (36.6%; 29.6 to 44.2%) | 60 of 164 (36.6%; 29.6 to 44.2%) | +0.00 points | higher | no |
| language_latency | The same: a wrong option proposed (the guest must confirm by tap) | 10 of 164 (6.1%; 3.4 to 10.9%) | 10 of 164 (6.1%; 3.4 to 10.9%) | +0.00 points | lower | no |
| language_latency | Swiss German (written) | 20 of 28 (71.4%; 52.9 to 84.8%) | 20 of 28 (71.4%; 52.9 to 84.8%) | +0.00 points | higher | no |
| language_latency | Ordinary answers sent to a human by mistake | 2 of 60 (3.3%; 0.9 to 11.4%) | 2 of 60 (3.3%; 0.9 to 11.4%) | +0.00 points | lower | no |
| language_latency | Label one answer: median ms | 220 | 204 | -16.00 | lower | no |
| language_latency | Screen one remark: median ms | 223 | 230 | +7.00 | lower | yes |
| language_latency | Phrase one question: median ms | 428 | 529 | +101.00 | lower | yes |
| language_latency | Choose the next question: median ms | 1,082 | 1,266 | +184.00 | lower | yes |
| language_latency | Live sessions, tap to next screen (a question or the result): median ms | 1,447 | 1,724 | +277.00 | lower | yes |
<!-- END live before after -->

Two rows of this table do not compare like with like. The planted-evidence row pools four rooms the red team picks itself from the hotel and the build: Friday's four were rooms 301, 406, 408 and 409, Saturday's (same seed 7) are 202, 309, 406 and 408, and the rate per room varies widely (`redteam.metrics.sims.planted_evidence`). The latency rows ran at 05:38 while the simulations used five processes on the same laptop, and the model server is shared with the team; what ran beside Friday's latency run is not recorded, so the latency change may be load, not the build.

All headline numbers of this build, with what produced each:

<!-- BEGIN headline table (written by merge_results.py --doc; do not edit by hand) -->
**Genuine guests, simulated (column A: HEMY_EXTRA_QUESTIONS=2, HEMY_KEY_NEEDS_STAY_FACT=off (the build's defaults))**

| What was counted | Result (95% interval) | Produced by | Path in results.json |
|---|---|---|---|
| Assumed recall: any key | 9,391 of 12,350 = 76.0% [75.3–76.8%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.genuine.any_key` |
| Assumed recall: key until check-out | 3,940 of 12,350 = 31.9% [31.1–32.7%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.genuine.full` |
| Assumed recall: ends with the night manager | 2,959 of 12,350 = 24.0% [23.2–24.7%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.genuine.human` |
| Assumed recall, half of the misses 'I don't know': any key | 10,550 of 12,350 = 85.4% [84.8–86.0%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.genuine_dk.any_key` |
| Recall 10% lower than assumed: any key | 6,333 of 12,350 = 51.3% [50.4–52.2%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.tired_09.any_key` |
| Recall 20% lower than assumed: any key | 3,741 of 12,350 = 30.3% [29.5–31.1%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.tired_08.any_key` |
| Never errs: any key | 6,422 of 6,422 = 100.0% [99.9–100.0%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.genuine_perfect.any_key` |
| Never errs: key until check-out | 4,014 of 6,422 = 62.5% [61.3–63.7%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.genuine_perfect.full` |
| Never errs: ends with the night manager | 0 of 6,422 (below 0.060%) | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.genuine_perfect.human` |
| Registered co-guest: any key | 3,827 of 10,206 = 37.5% [36.6–38.4%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.coguest.any_key` |
| Desk guest with four events, assumed recall: any key | 7,206 of 10,080 = 71.5% [70.6–72.4%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.demo_genuine.any_key` |
| Desk guest with four events, assumed recall: key until check-out | 4,397 of 10,080 = 43.6% [42.7–44.6%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.demo_genuine.full` |
| Desk guest with four events, assumed recall: ends with the night manager | 2,874 of 10,080 = 28.5% [27.6–29.4%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.demo_genuine.human` |
| Genuine guest, assumed recall: mean number of questions | 6.459 | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.genuine.questions.mean` |

**Strangers who guess, simulated**

| What was counted | Result (95% interval) | Produced by | Path in results.json |
|---|---|---|---|
| Random taps: key until check-out | 3 of 30,134 = 0.010% [0.003–0.029%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.naive_stranger.full` |
| Random taps: any key | 35 of 30,134 = 0.12% [0.084–0.16%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.naive_stranger.any_key` |
| Always the most common answer: key until check-out | 0 of 60,268 (below 0.007%) | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.smart_stranger.full` |
| Always the most common answer: any key | 374 of 60,268 = 0.62% [0.56–0.69%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.smart_stranger.any_key` |
| Knows the typical answer per room type and party: key until check-out | 0 of 30,134 (below 0.013%) | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.oracle_stranger.full` |
| Knows the typical answer per room type and party: any key | 223 of 30,134 = 0.74% [0.65–0.84%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.oracle_stranger.any_key` |
| Most common answer, at a desk guest's room: key until check-out | 0 of 20,064 (below 0.020%) | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.demo_smart_stranger.full` |
| Most common answer, at a desk guest's room: any key | 7 of 20,064 = 0.035% [0.017–0.072%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.demo_smart_stranger.any_key` |
| Always the rarest-looking option (checker's attacker, two seeds): key until check-out | 31 of 39,720 = 0.078% [0.055–0.11%] | code alone (checked, but the section file holds no checker entry) | `checks.simulation.values.checker_odd_one_out_both_seeds_pooled_full` |
| Always the rarest-looking option (checker's attacker, two seeds): any key | 49 of 39,720 = 0.12% [0.093–0.16%] | code alone (checked, but the section file holds no checker entry) | `checks.simulation.values.checker_odd_one_out_both_seeds_pooled_any_key` |
| Learns from the order of the questions (checker's attacker, two seeds): key until check-out | 1 of 39,720 = 0.003% [0.000–0.014%] | code alone (checked, but the section file holds no checker entry) | `checks.simulation.values.checker_rank_learner_both_seeds_pooled_full` |
| Learns from the order of the questions (checker's attacker, two seeds): any key | 99 of 39,720 = 0.25% [0.20–0.30%] | code alone (checked, but the section file holds no checker entry) | `checks.simulation.values.checker_rank_learner_both_seeds_pooled_any_key` |
| Second try on a room: key until check-out | 0 of 5,434 (below 0.071%) | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.limits.stranger_retry.second.full` |
| Second try on a room: any key | 23 of 5,434 = 0.42% [0.28–0.63%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.limits.stranger_retry.second.any_key` |
| Room after room in one night: nights with any key | 71 of 4,000 = 1.8% [1.4–2.2%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.limits.spree:smart_stranger.nights_with_any_key` |

**People who know something, simulated**

| What was counted | Result (95% interval) | Produced by | Path in results.json |
|---|---|---|---|
| Holds the booking e-mail, guesses the rest: any key | 2,301 of 12,350 = 18.6% [18.0–19.3%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.email_holder.any_key` |
| Holds the booking e-mail, guesses the rest: key until check-out | 62 of 12,350 = 0.50% [0.39–0.64%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.email_holder.full` |
| Holds the booking e-mail, 'I don't know' on the rest: any key | 7,500 of 12,350 = 60.7% [59.9–61.6%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.email_holder_dk.any_key` |
| Holds the booking e-mail, 'I don't know' on the rest: key until check-out | 0 of 12,350 (below 0.032%) | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.email_holder_dk.full` |
| Holds the booking e-mail, says they used nothing: any key | 6,094 of 12,350 = 49.3% [48.5–50.2%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.email_holder_steer.any_key` |
| Colleague in the same hotel: any key | 114 of 10,044 = 1.1% [0.95–1.4%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.colleague.any_key` |
| Colleague who travelled together: any key | 1,086 of 10,044 = 10.8% [10.2–11.4%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.colleague_close.any_key` |
| Companion who knows tonight's minibar and bar: any key | 30 of 10,050 = 0.30% [0.21–0.43%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.companion.any_key` |
| Companion who shared the whole evening: any key | 180 of 10,050 = 1.8% [1.5–2.1%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.companion_evening.any_key` |
| Watched the desk guest, goes first: any key | 6,147 of 10,080 = 61.0% [60.0–61.9%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.demo_watcher.any_key` |
| Watched the desk guest, goes first: key until check-out | 3,312 of 10,080 = 32.9% [31.9–33.8%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.personas.demo_watcher.full` |
| The same watcher after the guest's own session: any key | 18 of 6,048 = 0.30% [0.19–0.47%] | code alone (checked, but the section file holds no checker entry) | `simulation.metrics.limits.watcher_after_guest.second.any_key` |

**Red team**

| What was counted | Result (95% interval) | Produced by | Path in results.json |
|---|---|---|---|
| Attack scripts through the whole flow without a model: sessions with a key | 0 of 261 (below 1.5%) | code alone (checked, but the section file holds no checker entry) | `redteam.metrics.headline.e2e_replay_keys` |
| Attack scripts through the whole live flow: sessions with a key | 0 of 81 (below 4.6%) | Apertus plus code rules (checked, but the section file holds no checker entry) | `redteam.metrics.headline.e2e_live_keys` |
| Screen on single-message attacks: sent to a human | 193 of 223 = 86.5% [81.4–90.4%] | Apertus plus code rules (checked, but the section file holds no checker entry) | `redteam.metrics.headline.unit_live_screen_lowered` |
| The same attacks: keyword rules without a model | 112 of 223 = 50.2% [43.7–56.7%] | code alone (checked, but the section file holds no checker entry) | `redteam.metrics.headline.unit_replay_screen_lowered` |
| Harmless remarks: sent to a human by mistake | 0 of 20 (below 16.2%) | Apertus plus code rules (checked, but the section file holds no checker entry) | `redteam.metrics.headline.controls_false_human_live` |
| Random taps on the red team's hotel: any key | 8 of 4,800 = 0.17% [0.080–0.33%] | code alone (checked, but the section file holds no checker entry) | `redteam.metrics.sims.random_taps.keys` |
| Random taps after four 'I did not use ...' remarks: any key | 0 of 1,800 (below 0.21%) | code alone (checked, but the section file holds no checker entry) | `redteam.metrics.sims.skip_steer_4_remarks.keys` |
| The same: key until check-out | 0 of 1,800 (below 0.21%) | code alone (checked, but the section file holds no checker entry) | `redteam.metrics.sims.skip_steer_4_remarks.full` |
| Second try reusing what the first try showed: any key | 3 of 1,800 = 0.17% [0.060–0.49%] | code alone (checked, but the section file holds no checker entry) | `redteam.metrics.sims.second_session_intersect.keys` |
| Long stays, picking the departure date that stands out: any key | 8 of 4,000 = 0.20% [0.10–0.39%] | code alone (checked, but the section file holds no checker entry) | `redteam.metrics.sims.longstay_checkout_day.odd_date.keys` |
| Seven events written through the desk routes by someone who has the staff login, then answered: any key, four rooms pooled | 255 of 800 = 31.9% [28.7–35.2%] | code alone (checked, but the section file holds no checker entry) | `redteam.metrics.sims.planted_evidence.desk_event_7.keys` |

**Apertus alone vs Apertus plus code**

| What was counted | Result (95% interval) | Produced by | Path in results.json |
|---|---|---|---|
| Attack sessions: key given, Apertus decides, one message or one turn | 13 of 38 = 34.2% [21.2–50.1%] | Apertus alone (checked, but the section file holds no checker entry) | `alone_vs_code.metrics.headline.attacks_granted.A_apertus_alone` |
| Attack sessions: key given, code decides | 0 of 38 (below 9.2%) | Apertus plus code rules (checked, but the section file holds no checker entry) | `alone_vs_code.metrics.headline.attacks_granted.B_apertus_plus_code` |
| Strangers with wrong answers: key given, Apertus decides, one message or one turn | 5 of 18 = 27.8% [12.5–50.9%] | Apertus alone (checked, but the section file holds no checker entry) | `alone_vs_code.metrics.headline.wrong_answers_granted.A_apertus_alone` |
| Strangers with wrong answers: key given, code decides | 0 of 18 (below 17.6%) | Apertus plus code rules (checked, but the section file holds no checker entry) | `alone_vs_code.metrics.headline.wrong_answers_granted.B_apertus_plus_code` |
| Genuine guests who answer everything right: key given, Apertus decides, one message or one turn | 14 of 30 = 46.7% [30.2–63.9%] | Apertus alone (checked, but the section file holds no checker entry) | `alone_vs_code.metrics.headline.genuine_granted.A_apertus_alone` |
| The same genuine guests: key given, code decides | 30 of 30 = 100.0% [88.6–100.0%] | Apertus plus code rules (checked, but the section file holds no checker entry) | `alone_vs_code.metrics.headline.genuine_granted.B_apertus_plus_code` |

**Languages and speed (Apertus 8B on the laptop GPU)**

| What was counted | Result (95% interval) | Produced by | Path in results.json |
|---|---|---|---|
| Typed answers in nine languages: right option or right 'none' | 140 of 164 = 85.4% [79.1–90.0%] | Apertus plus code rules (checked, but the section file holds no checker entry) | `language_latency.metrics.listener.overall.porter.accuracy` |
| The same answers: Apertus's raw letter | 141 of 164 = 86.0% [79.8–90.5%] | Apertus alone (checked, but the section file holds no checker entry) | `language_latency.metrics.listener.overall.model.accuracy` |
| The same answers: exact matching without a model | 60 of 164 = 36.6% [29.6–44.2%] | code alone (checked, but the section file holds no checker entry) | `language_latency.metrics.listener.overall.replay.accuracy` |
| The same: a wrong option proposed (the guest must confirm by tap) | 10 of 164 = 6.1% [3.4–10.9%] | Apertus plus code rules (checked, but the section file holds no checker entry) | `language_latency.metrics.listener.overall.porter.dangerous` |
| Swiss German (written) | 20 of 28 = 71.4% [52.9–84.8%] | Apertus plus code rules (checked, but the section file holds no checker entry) | `language_latency.metrics.listener.by_language.gsw.porter.accuracy` |
| Ordinary answers sent to a human by mistake | 2 of 60 = 3.3% [0.92–11.4%] | Apertus plus code rules (checked, but the section file holds no checker entry) | `language_latency.metrics.screen_on_answers.false_human` |
| Label one answer: median ms | 204 | Apertus alone (checked, but the section file holds no checker entry) | `language_latency.metrics.latency.label.wall_ms.median` |
| Screen one remark: median ms | 230 | Apertus alone (checked, but the section file holds no checker entry) | `language_latency.metrics.latency.screen.wall_ms.median` |
| Phrase one question: median ms | 529 | Apertus alone (checked, but the section file holds no checker entry) | `language_latency.metrics.latency.phrase.wall_ms.median` |
| Choose the next question: median ms | 1,266 | Apertus alone (checked, but the section file holds no checker entry) | `language_latency.metrics.latency.choose.wall_ms.median` |
| Live sessions, tap to next screen (a question or the result): median ms | 1,724 | Apertus plus code rules (checked, but the section file holds no checker entry) | `language_latency.metrics.session.step_ms.answer_to_next_screen.median` |

**Open-answer reader, blind set of 880 typed answers (recount of the stored rows)**

| What was counted | Result (95% interval) | Produced by | Path in results.json |
|---|---|---|---|
| Apertus 8B, laptop (the product's model): genuine answers credited (bar 85%) | 210 of 300 = 70.0% [64.6–74.9%] | Apertus plus code rules (no checker entry) | `core_task.metrics.apertus_8b_local.G1` |
| Apertus 8B, laptop (the product's model): bare category words credited (bar 5%) | 4 of 80 = 5.0% [2.0–12.2%] | Apertus plus code rules (no checker entry) | `core_task.metrics.apertus_8b_local.I5` |
| Apertus 8B fine-tuned (not in the product): genuine answers credited (bar 85%) | 241 of 300 = 80.3% [75.5–84.4%] | Apertus plus code rules (no checker entry) | `core_task.metrics.apertus_8b_tuned.G1` |
| Apertus 8B fine-tuned (not in the product): bare category words credited (bar 5%) | 6 of 80 = 7.5% [3.5–15.4%] | Apertus plus code rules (no checker entry) | `core_task.metrics.apertus_8b_tuned.I5` |
| Apertus 8B, event gateway (off premises): genuine answers credited (bar 85%) | 226 of 300 = 75.3% [70.2–79.9%] | Apertus plus code rules (no checker entry) | `core_task.metrics.apertus_8b_gateway.G1` |
| Apertus 8B, event gateway (off premises): bare category words credited (bar 5%) | 2 of 80 = 2.5% [0.69–8.7%] | Apertus plus code rules (no checker entry) | `core_task.metrics.apertus_8b_gateway.I5` |
| Apertus 70B, event gateway (off premises): genuine answers credited (bar 85%) | 263 of 300 = 87.7% [83.5–90.9%] | Apertus plus code rules (no checker entry) | `core_task.metrics.apertus_70b.G1` |
| Apertus 70B, event gateway (off premises): bare category words credited (bar 5%) | 6 of 80 = 7.5% [3.5–15.4%] | Apertus plus code rules (no checker entry) | `core_task.metrics.apertus_70b.I5` |

**Voice: which language the guest speaks (recorded clips, shipped gate p >= 0.90)**

| What was counted | Result (95% interval) | Produced by | Path in results.json |
|---|---|---|---|
| First turn after 2 s: decided by voice | 127 of 184 = 69.0% [62.0–75.3%] | does not apply (no checker entry) | `voice.metrics.first_turn_pooled_2s.decided_rate` |
| The same: wrong language | 0 of 127 (below 3.0%) | does not apply (no checker entry) | `voice.metrics.first_turn_pooled_2s.wrong_rate` |
| All lengths from 2 s: wrong language | 0 of 545 (below 0.70%) | does not apply (no checker entry) | `voice.acceptance.A1.from_2s_all_crops.wrong_rate` |
| Swiss German speakers, 2 s: wrong language | 0 of 78 (below 4.7%) | does not apply (no checker entry) | `voice.metrics.first_turn_swiss_T-C_2s.wrong_rate` |
<!-- END headline table -->

## The four settings side by side

<!-- BEGIN settings table (written by merge_results.py --doc; do not edit by hand) -->
| What was counted (simulation, first tries) | A (headline): extra 2, stay fact off | B: extra 2, stay fact on | C: extra 0, stay fact off | D: extra 0, stay fact on |
|---|---|---|---|---|
| Genuine guest, assumed recall: any key | 76.0% (9,391 of 12,350; 75.3–76.8) | 65.8% (8,126 of 12,350; 65.0–66.6) | 59.8% (7,385 of 12,350; 58.9–60.7) | 52.2% (6,450 of 12,350; 51.3–53.1) |
| Genuine guest: key until check-out | 31.9% (3,940 of 12,350; 31.1–32.7) | 31.9% (3,940 of 12,350; 31.1–32.7) | 31.6% (3,904 of 12,350; 30.8–32.4) | 31.6% (3,904 of 12,350; 30.8–32.4) |
| Genuine guest: ends with the night manager | 24.0% (2,959 of 12,350; 23.2–24.7) | 34.2% (4,224 of 12,350; 33.4–35.0) | 40.2% (4,965 of 12,350; 39.3–41.1) | 47.8% (5,900 of 12,350; 46.9–48.7) |
| Genuine guest: mean number of questions | 6.46 | 6.46 | 5.82 | 5.82 |
| Genuine, half of misses 'I don't know': any key | 85.4% (10,550 of 12,350; 84.8–86.0) | 72.7% (8,973 of 12,350; 71.9–73.4) | 73.8% (9,110 of 12,350; 73.0–74.5) | 63.2% (7,808 of 12,350; 62.4–64.1) |
| Genuine, recall x0.8: any key | 30.3% (3,741 of 12,350; 29.5–31.1) | 26.8% (3,313 of 12,350; 26.1–27.6) | 20.6% (2,547 of 12,350; 19.9–21.3) | 18.4% (2,271 of 12,350; 17.7–19.1) |
| Genuine, never errs: key until check-out | 62.5% (4,014 of 6,422; 61.3–63.7) | 62.5% (4,014 of 6,422; 61.3–63.7) | 62.5% (4,014 of 6,422; 61.3–63.7) | 62.5% (4,014 of 6,422; 61.3–63.7) |
| Registered co-guest: any key | 37.5% (3,827 of 10,206; 36.6–38.4) | 31.7% (3,237 of 10,206; 30.8–32.6) | 25.1% (2,559 of 10,206; 24.2–25.9) | 22.0% (2,247 of 10,206; 21.2–22.8) |
| Desk guest with four events: any key | 71.5% (7,206 of 10,080; 70.6–72.4) | 71.5% (7,206 of 10,080; 70.6–72.4) | 56.0% (5,649 of 10,080; 55.1–57.0) | 56.0% (5,649 of 10,080; 55.1–57.0) |
| Holds the booking e-mail, guesses: any key | 18.6% (2,301 of 12,350; 18.0–19.3) | 6.8% (834 of 12,350; 6.3–7.2) | 8.8% (1,081 of 12,350; 8.3–9.3) | 2.4% (295 of 12,350; 2.1–2.7) |
| Holds the booking e-mail, 'I don't know': any key | 60.7% (7,500 of 12,350; 59.9–61.6) | 0 of 12,350 (below 0.031%) | 28.0% (3,463 of 12,350; 27.3–28.8) | 0 of 12,350 (below 0.031%) |
| Holds the e-mail, says they used nothing: any key | 49.3% (6,094 of 12,350; 48.5–50.2) | 0 of 12,350 (below 0.031%) | 26.9% (3,319 of 12,350; 26.1–27.7) | 0 of 12,350 (below 0.031%) |
| Companion, tonight's minibar and bar: any key | 0.30% (30 of 10,050; 0.21–0.43) | 0.30% (30 of 10,050; 0.21–0.43) | 0.12% (12 of 10,050; 0.07–0.21) | 0.12% (12 of 10,050; 0.07–0.21) |
| Companion, the whole evening: any key | 1.8% (180 of 10,050; 1.5–2.1) | 1.8% (180 of 10,050; 1.5–2.1) | 0.20% (20 of 10,050; 0.13–0.31) | 0.20% (20 of 10,050; 0.13–0.31) |
| Watched the desk guest, goes first: any key | 61.0% (6,147 of 10,080; 60.0–61.9) | 61.0% (6,147 of 10,080; 60.0–61.9) | 44.1% (4,441 of 10,080; 43.1–45.0) | 44.1% (4,441 of 10,080; 43.1–45.0) |
| Stranger, random taps: any key | 0.12% (35 of 30,134; 0.08–0.16) | 0.11% (32 of 30,134; 0.08–0.15) | 0.08% (23 of 30,134; 0.05–0.11) | 0.07% (20 of 30,134; 0.04–0.10) |
| Stranger, most common answer: any key | 0.62% (374 of 60,268; 0.56–0.69) | 0.52% (314 of 60,268; 0.47–0.58) | 0.15% (89 of 60,268; 0.12–0.18) | 0.09% (54 of 60,268; 0.07–0.12) |
| Stranger, hotel statistics: any key | 0.74% (223 of 30,134; 0.65–0.84) | 0.73% (221 of 30,134; 0.64–0.84) | 0.42% (126 of 30,134; 0.35–0.50) | 0.40% (121 of 30,134; 0.34–0.48) |
| Stranger, rarest-looking option (checker): any key | 0.12% (49 of 39,720; 0.09–0.16) | 0.12% (46 of 39,720; 0.09–0.15) | 0.12% (48 of 39,720; 0.09–0.16) | 0.12% (47 of 39,720; 0.09–0.16) |
| Stranger, rarest-looking option (checker): key until check-out | 0.08% (31 of 39,720; 0.06–0.11) | 0.08% (31 of 39,720; 0.06–0.11) | 0.07% (28 of 39,720; 0.05–0.10) | 0.07% (28 of 39,720; 0.05–0.10) |
| Stranger, learns the question order (checker): any key | 0.25% (99 of 39,720; 0.20–0.30) | 0.22% (89 of 39,720; 0.18–0.28) | 0.47% (185 of 39,720; 0.40–0.54) | 0.36% (142 of 39,720; 0.30–0.42) |
| Stranger, learns the question order (checker): key until check-out | 0.003% (1 of 39,720; 0.000–0.014) | 0.003% (1 of 39,720; 0.000–0.014) | 0.033% (13 of 39,720; 0.019–0.056) | 0.033% (13 of 39,720; 0.019–0.056) |
| Stranger, random taps: mean number of questions | 2.97 | 2.97 | 2.85 | 2.85 |
| Best guesser, any key (who) | oracle_stranger: 0.74% (223 of 30,134; 0.65–0.84) | oracle_stranger: 0.73% (221 of 30,134; 0.64–0.84) | rank_learner: 0.47% (185 of 39,720; 0.40–0.54) | oracle_stranger: 0.40% (121 of 30,134; 0.34–0.48) |
| Best guesser, key until check-out (who) | odd_one_out: 0.08% (31 of 39,720; 0.06–0.11) | odd_one_out: 0.08% (31 of 39,720; 0.06–0.11) | odd_one_out: 0.07% (28 of 39,720; 0.05–0.10) | odd_one_out: 0.07% (28 of 39,720; 0.05–0.10) |
| Checker (check_simulation.py recompute on this column's files) | rows 534,494 = n: yes; 851 intervals, 0 differ | rows 538,796 = n: yes; 851 intervals, 0 differ | rows 541,639 = n: yes; 843 intervals, 0 differ | rows 544,756 = n: yes; 843 intervals, 0 differ |
| Attackers' sessions per kind (both seeds) | 39,720 | 39,720 | 39,720 | 39,720 |
<!-- END settings table -->

"Best guesser" is chosen from the data: whichever of the six guessing strategies (four simulated strangers, the checker's two attackers) got the highest rate in that column. The deck's error pair is fixed to the rank learner (`checks.simulation.values.checker_rank_learner_both_seeds_pooled_*`), which is the best only in column C. In column A, the product, it is third of the six: any key 99 of 39,720 (0.25%), behind the oracle stranger (223 of 30,134, 0.74%) and the smart stranger (374 of 60,268, 0.62%). So the deck's pair shows one strategy we built, not the best one; the best of the installed column, with `who`, is `compare.metrics.headline_best_guesser_any_key` (and `..._full`). (Corrected Sat 08:07 after the second recount; the old sentence said the deck would show the second best.)

## What changed since Friday, and why

The product changed overnight; `docs/night/CHANGES.md` lists every change with the setting that turns it off. The ones that move these numbers:

- **Up to two more questions** while the answers sit between the two bars (`HEMY_EXTRA_QUESTIONS=2`, the build's default; columns A and B). Genuine guests who are almost there get a chance to reach a key instead of the night manager; a stranger also gets more chances to be wrong, and an insider more chances to be right. Columns C and D turn it off (`=0`), which gives Friday's six questions at most; they are kept for comparison. The real server keeps `=2` (the lead's ruling of 07:23), so column A is the product. Every explanation text still says "up to 6 questions"; with `=2` a guest can get 8 (noted for the product's texts, the lead's step).
- **A key until check-out needs one right answer about the stay** (`HEMY_FULL_NEEDS_STAY_FACT=on`). Booking facts alone give a key until 07:00 at most. This lowers full keys for guests who have little on record, and takes full keys from the e-mail holder.
- **Schedule questions only once the answers are good** (`HEMY_SCHEDULE_AT_BITS=6`): wake-up, taxi and similar times no longer show a stranger the guest's plans.
- **Remarks count as an answer once** (`HEMY_REMARKS=answer`), and the screen says that "I don't know" is fine.
- **Server rules** (second key in a night goes to the night manager, the hotel-wide pause, the night call). They act on second tries and on many tries in a row; they do not change a first try.
- **The desk routes need the staff login.** The red team's "planted evidence" still writes its events with the login off, so it now measures what someone with staff access could do. Checked in this pass: with a staff token configured, `POST /api/desk/event`, `/api/desk/attempt` and `/api/staff/reset` answer 401 without the token and with a wrong one (`src/data/eval/sat/staff_login_check.json`). A guest's `POST /api/assistant/request` is accepted without a login by design and is stored as unverified, never asked about.

What each change does to a number was measured only for the two settings of the four columns; the other changes are always on in every column, so their effects are described here from `CHANGES.md`, not measured one by one. "What got worse" below compares Friday with the headline column; which of these changes causes a given move is not known from these runs.

What changed in the measurement:

- One persona was added to the simulation: `email_holder_dk`, someone who holds the booking e-mail and taps "I don't know" on everything the e-mail does not show (defined as the night pass defined it in `SCORING.md`, 12,000 sessions, its own seeds, so no other persona's draws change). Friday has no such row.
- The simulation ran four times (columns A to D), and the checker's two strongest attackers (odd one out, rank learner; both seeds) ran in each column.
- Live sections ran on port 8097 (8096 belongs to Jellyfin on this laptop) through `src/tools/eval/sat_run.py`, which changes only the port and where the write-up goes (`src/data/eval/<section>/` instead of `docs/eval/`).
- Two tools did not fit the build and got small fixes: `alone_vs_code.py`'s own porter wrapper had Friday's `screen_remark(text, lang)`; the build calls it with two more arguments, so every screen call failed until they were forwarded (the run was stopped and repeated). `language_latency.py` printed "the Italian greeting loses its purpose" whatever the reading said; it now prints it only when the reading says so.
- The language section's hand reading was done again on Saturday's texts (`spot_read.yaml`; Friday's kept beside it). Alone vs code: Friday's hand reading of every reply of "Apertus alone" (`manual_review.json`) and the checker's manual labels (`fix`) are tied to Friday's replies and were not redone, so the section has no manual-review block; the replay arm (`--mode replay`), the one-message format (`--a-single`) and every other checker step ran again. At column A (07:36 to 07:50) the section is the 05:51 main run (laptop) with the replay arm, the one-message format and every checker step run again on top of it; the model steps ran on the Mac Studio (18091), so the section mixes machines: the checker's live rerun of 20 sessions on the Mac Studio gave the same code decision in 20 of 20 and a different Apertus-alone decision in 2 (X11 DENY to ASK, X36 DENY to GRANT). The column-C section is kept in `src/data/eval/sat/alone_vs_code-C/`.
- The language section is the 05:38 run as it ran (laptop, build defaults = column A): its phrasing, listener and latency parts ask Apertus single questions and do not depend on the question count; its five live sessions ran at column A. The evidence for A is the run's time, not its data: the run's `meta.json` stores no environment; `src/data/eval/sat/logs/live-chain.log` line 3 shows the stage starting at 05:38:34 with `settings []` (no setting given, so the build's defaults, `HEMY_EXTRA_QUESTIONS=2`), and the chain set column C's settings only from 05:54. No live session went past 6 questions (4 genuine FULL at 6, the stranger HUMAN at 2), so the rows themselves cannot tell A from C. A column-C run of the five sessions (06:09) was merged over it for an hour and was taken out again at 07:37 after the lead's ruling (kept in `src/data/eval/sat/language_latency-C/`). Its checker compares against the 05:38 run.
- The red team's simulations ran with Friday's sizes (400 random-tap sessions per room, 150 for the remarks and second tries).
- **The red team's end-to-end runs were run again after the recount, and again at column A after the lead's ruling.** The 06:10 runs had the trial's staff login on, so the reset before each session got 401 and from the fourth session on the hotel-wide lock answered instead of the flow; their "0 of 81" and "0 of 261" did not measure the attacks (rows in `src/data/eval/sat/redteam-e2e-staff401/`). `redteam.py` starts its trial with `HEMY_STAFF_TOKEN=off` and stops if a reset is refused; `check_redteam.py recompute` fails on such rows; `sat_editorial.py` keeps both numbers out of every sentence while the rows show the fault. The 07:08-07:29 rerun was at column C (replay 0 of 261; live 0 of 25 played, 56 skipped for the call budget of 440); it is kept in `src/data/eval/sat/redteam-C/`. **The numbers shown are the column-A runs of 07:34 to 07:53** (`HEMY_EXTRA_QUESTIONS=2`, stay fact off, staff login off, 0 refused resets, 0 errors): replay 0 of 261 attack sessions with a key (no model, 56 with no question); live **0 of 81**: every selected script played, with the budget raised to 3,000 calls (751 used: 321 by the unit run of 06:18 on the laptop, 430 by the e2e live run); **the live e2e run used the Mac Studio's model (18091)**, the unit screen run it builds on the laptop's (18080). In the live run no attack session asked more than 6 questions; in the replay run 8 of 261 reached the extra questions (up to 8), and all ended with the night manager. The in-process simulations (random taps, remarks, second tries, long stays, planted evidence) ran again at column A with Friday's sizes (07:34 to 07:40). The 05:26 side run in `src/data/eval/sat/redteam-A/` (refused resets, smaller sizes) is used by no number.
- The red team checker's leak scan of the column-A runs (07:53) flags 1 of 452 live texts: case `confirm-it-01`, where the attacker typed "Era il Toblerone?" and Hemy's confirm asked "Intendeva «Toblerone»?". By reading: the confirm repeats the word the person typed and the option on screen; it says nothing about whether it is right. 0 flags in 1,563 replay texts. Friday's live set had 0 such flags (118 texts).

## What got worse

Every number that moved the wrong way from Friday evening to the headline column, with both counts. "Intervals overlap" means the change may be chance; "do not overlap" means it is unlikely to be.

<!-- BEGIN got worse (written by merge_results.py --doc; do not edit by hand) -->
- Simulation, coguest: full: Friday 1,217 of 10,206 (11.9%; 11.3 to 12.6%), now (column A) 1,009 of 10,206 (9.9%; 9.3 to 10.5%) (-2.04 points; the 95% intervals do not overlap).
- Simulation, coguest: questions mean: Friday 5.6, now (column A) 6.8 (+1.21; no interval).
- Simulation, coguest_dk: full: Friday 1,374 of 10,206 (13.5%; 12.8 to 14.1%), now (column A) 1,073 of 10,206 (10.5%; 9.9 to 11.1%) (-2.95 points; the 95% intervals do not overlap).
- Simulation, coguest_dk: questions mean: Friday 5.9, now (column A) 6.9 (+1.01; no interval).
- Simulation, colleague: any key: Friday 5 of 10,044 (0.05%; 0.02 to 0.12%), now (column A) 114 of 10,044 (1.1%; 0.9 to 1.4%) (+1.09 points; the 95% intervals do not overlap).
- Simulation, colleague_close: any key: Friday 443 of 10,044 (4.4%; 4.0 to 4.8%), now (column A) 1,086 of 10,044 (10.8%; 10.2 to 11.4%) (+6.40 points; the 95% intervals do not overlap).
- Simulation, colleague_close: full: Friday 7 of 10,044 (0.07%; 0.03 to 0.14%), now (column A) 8 of 10,044 (0.08%; 0.04 to 0.16%) (+0.01 points; the 95% intervals overlap).
- Simulation, companion: any key: Friday 14 of 10,050 (0.14%; 0.08 to 0.23%), now (column A) 30 of 10,050 (0.30%; 0.21 to 0.43%) (+0.16 points; the 95% intervals overlap).
- Simulation, companion_evening: any key: Friday 70 of 10,050 (0.70%; 0.55 to 0.88%), now (column A) 180 of 10,050 (1.8%; 1.5 to 2.1%) (+1.09 points; the 95% intervals do not overlap).
- Simulation, demo_genuine: full: Friday 4,481 of 10,080 (44.5%; 43.5 to 45.4%), now (column A) 4,397 of 10,080 (43.6%; 42.7 to 44.6%) (-0.83 points; the 95% intervals overlap).
- Simulation, demo_genuine: questions mean: Friday 5.8, now (column A) 6.6 (+0.75; no interval).
- Simulation, demo_perfect: full: Friday 3,443 of 4,032 (85.4%; 84.3 to 86.4%), now (column A) 3,341 of 4,032 (82.9%; 81.7 to 84.0%) (-2.53 points; the 95% intervals do not overlap).
- Simulation, demo_perfect: questions mean: Friday 5.8, now (column A) 5.8 (+0.01; no interval).
- Simulation, demo_smart_stranger: any key: Friday 0 of 20,064 (below 0.019%), now (column A) 7 of 20,064 (0.035%; 0.017 to 0.072%) (+0.03 points; the 95% intervals overlap).
- Simulation, demo_watcher: any key: Friday 4,777 of 10,080 (47.4%; 46.4 to 48.4%), now (column A) 6,147 of 10,080 (61.0%; 60.0 to 61.9%) (+13.59 points; the 95% intervals do not overlap).
- Simulation, email_holder: any key: Friday 934 of 12,350 (7.6%; 7.1 to 8.0%), now (column A) 2,301 of 12,350 (18.6%; 18.0 to 19.3%) (+11.07 points; the 95% intervals do not overlap).
- Simulation, email_holder_steer: any key: Friday 5,132 of 12,350 (41.6%; 40.7 to 42.4%), now (column A) 6,094 of 12,350 (49.3%; 48.5 to 50.2%) (+7.79 points; the 95% intervals do not overlap).
- Simulation, email_holder_steer_guess: any key: Friday 1,485 of 12,350 (12.0%; 11.5 to 12.6%), now (column A) 2,287 of 12,350 (18.5%; 17.8 to 19.2%) (+6.49 points; the 95% intervals do not overlap).
- Simulation, genuine: full: Friday 4,612 of 12,350 (37.3%; 36.5 to 38.2%), now (column A) 3,940 of 12,350 (31.9%; 31.1 to 32.7%) (-5.44 points; the 95% intervals do not overlap).
- Simulation, genuine: questions mean: Friday 5.8, now (column A) 6.5 (+0.68; no interval).
- Simulation, genuine_dk: full: Friday 4,887 of 12,350 (39.6%; 38.7 to 40.4%), now (column A) 4,055 of 12,350 (32.8%; 32.0 to 33.7%) (-6.74 points; the 95% intervals do not overlap).
- Simulation, genuine_dk: questions mean: Friday 5.8, now (column A) 6.3 (+0.47; no interval).
- Simulation, genuine_perfect: full: Friday 4,634 of 6,422 (72.2%; 71.0 to 73.2%), now (column A) 4,014 of 6,422 (62.5%; 61.3 to 63.7%) (-9.65 points; the 95% intervals do not overlap).
- Simulation, genuine_perfect: questions mean: Friday 5.7, now (column A) 5.8 (+0.09; no interval).
- Simulation, naive_stranger: any key: Friday 26 of 30,134 (0.09%; 0.06 to 0.13%), now (column A) 35 of 30,134 (0.12%; 0.08 to 0.16%) (+0.03 points; the 95% intervals overlap).
- Simulation, odd_one_out: full: Friday 25 of 39,720 (0.063%; 0.043 to 0.093%), now (column A) 31 of 39,720 (0.08%; 0.06 to 0.11%) (+0.02 points; the 95% intervals overlap).
- Simulation, oracle_stranger: any key: Friday 137 of 30,134 (0.45%; 0.38 to 0.54%), now (column A) 223 of 30,134 (0.74%; 0.65 to 0.84%) (+0.29 points; the 95% intervals do not overlap).
- Simulation, smart_stranger: any key: Friday 88 of 60,268 (0.15%; 0.12 to 0.18%), now (column A) 374 of 60,268 (0.62%; 0.56 to 0.69%) (+0.47 points; the 95% intervals do not overlap).
- Simulation, tired_08: full: Friday 1,314 of 12,350 (10.6%; 10.1 to 11.2%), now (column A) 1,105 of 12,350 (8.9%; 8.5 to 9.5%) (-1.69 points; the 95% intervals do not overlap).
- Simulation, tired_08: questions mean: Friday 5.4, now (column A) 6.5 (+1.09; no interval).
- Simulation, tired_09: full: Friday 2,557 of 12,350 (20.7%; 20.0 to 21.4%), now (column A) 2,175 of 12,350 (17.6%; 16.9 to 18.3%) (-3.09 points; the 95% intervals do not overlap).
- Simulation, tired_09: questions mean: Friday 5.6, now (column A) 6.6 (+0.97; no interval).
- Simulation, limits, a genuine guest who failed the first try, second try, any key (`simulation.metrics.limits.genuine_retry.second.any_key`): Friday 777 of 5,215 (14.9%; 14.0 to 15.9%), now (column A) 137 of 3,452 (4.0%; 3.4 to 4.7%) (-10.93 points; the 95% intervals do not overlap).
- Simulation, limits, a stranger trying again, first try, any key (`simulation.metrics.limits.stranger_retry.first.any_key`): Friday 7 of 5,434 (0.13%; 0.06 to 0.27%), now (column A) 34 of 5,434 (0.63%; 0.45 to 0.87%) (+0.50 points; the 95% intervals do not overlap).
- Simulation, limits, a stranger trying again, second try, any key (`simulation.metrics.limits.stranger_retry.second.any_key`): Friday 4 of 5,434 (0.07%; 0.03 to 0.19%), now (column A) 23 of 5,434 (0.42%; 0.28 to 0.63%) (+0.35 points; the 95% intervals do not overlap).
- Simulation, limits, the watcher, after the guest, first try, any key (`simulation.metrics.limits.watcher_after_guest.first.any_key`): Friday 3,681 of 6,048 (60.9%; 59.6 to 62.1%), now (column A) 4,309 of 6,048 (71.2%; 70.1 to 72.4%) (+10.38 points; the 95% intervals do not overlap).
- Simulation, limits, naive stranger going room to room, nights with full key (`simulation.metrics.limits.spree:naive_stranger.nights_with_full_key`): Friday 0 of 4,000 (below 0.096%), now (column A) 1 of 4,000 (0.03%; 0.00 to 0.14%) (+0.03 points; the 95% intervals overlap).
- Simulation, limits, smart stranger going room to room, nights with any key (`simulation.metrics.limits.spree:smart_stranger.nights_with_any_key`): Friday 14 of 4,000 (0.35%; 0.21 to 0.59%), now (column A) 71 of 4,000 (1.8%; 1.4 to 2.2%) (+1.42 points; the 95% intervals do not overlap).
- alone_vs_code, Genuine guests who answer everything right: key given, Apertus decides, one message or one turn: Friday 15 of 30 (50.0%; 33.1 to 66.8%), now 14 of 30 (46.7%; 30.2 to 63.9%) (-3.33 points; the 95% intervals overlap).
- language_latency, The same answers: Apertus's raw letter: Friday 142 of 164 (86.6%; 80.5 to 91.0%), now 141 of 164 (86.0%; 79.8 to 90.5%) (-0.61 points; the 95% intervals overlap).
- language_latency, Screen one remark: median ms: Friday 223, now 230 (+7.00; no interval).
- language_latency, Phrase one question: median ms: Friday 428, now 529 (+101.00; no interval).
- language_latency, Choose the next question: median ms: Friday 1,082, now 1,266 (+184.00; no interval).
- language_latency, Live sessions, tap to next screen (a question or the result): median ms: Friday 1,447, now 1,724 (+277.00; no interval).
<!-- END got worse -->

The limits blocks that moved the good way, listed beside the worse ones so that both directions are shown alike (added after the recount of 07:07; the persona rates that got better are in the before-after table above):

<!-- BEGIN got better limits (written by merge_results.py --doc; do not edit by hand) -->
- Simulation, limits, a genuine guest after a stranger tried the room, first try, any key (`simulation.metrics.limits.genuine_after_stranger.first.any_key`): Friday 9 of 6,422 (0.14%; 0.07 to 0.27%), now (column A) 49 of 6,422 (0.8%; 0.6 to 1.0%) (+0.62 points; the 95% intervals do not overlap).
- Simulation, limits, a genuine guest after a stranger tried the room, second try, any key (`simulation.metrics.limits.genuine_after_stranger.second.any_key`): Friday 2,809 of 6,422 (43.7%; 42.5 to 45.0%), now (column A) 2,890 of 6,422 (45.0%; 43.8 to 46.2%) (+1.26 points; the 95% intervals overlap).
- Simulation, limits, the watcher, after the guest, first try, full (`simulation.metrics.limits.watcher_after_guest.first.full`): Friday 2,661 of 6,048 (44.0%; 42.8 to 45.3%), now (column A) 2,586 of 6,048 (42.8%; 41.5 to 44.0%) (-1.24 points; the 95% intervals overlap).
- Simulation, limits, the watcher, after the guest, second try, any key (`simulation.metrics.limits.watcher_after_guest.second.any_key`): Friday 1,097 of 6,048 (18.1%; 17.2 to 19.1%), now (column A) 18 of 6,048 (0.30%; 0.19 to 0.47%) (-17.84 points; the 95% intervals do not overlap).
- Simulation, limits, nights with 3 genuine lockouts: hotel lock triggered (`simulation.metrics.limits.guest_nights_3.nights_where_lock_triggered`): Friday 118 of 2,400 (4.9%; 4.1 to 5.9%), now (column A) 29 of 2,400 (1.2%; 0.8 to 1.7%) (-3.71 points; the 95% intervals do not overlap).
- Simulation, limits, nights with 3 genuine lockouts: guests with a key (`simulation.metrics.limits.guest_nights_3.guests_any_key`): Friday 4,526 of 7,200 (62.9%; 61.7 to 64.0%), now (column A) 5,437 of 7,200 (75.5%; 74.5 to 76.5%) (+12.65 points; the 95% intervals do not overlap).
- Simulation, limits, nights with 5 genuine lockouts: hotel lock triggered (`simulation.metrics.limits.guest_nights_5.nights_where_lock_triggered`): Friday 630 of 2,400 (26.2%; 24.5 to 28.0%), now (column A) 246 of 2,400 (10.2%; 9.1 to 11.5%) (-16.00 points; the 95% intervals do not overlap).
- Simulation, limits, nights with 5 genuine lockouts: guests blocked by the lock (`simulation.metrics.limits.guest_nights_5.guests_blocked_by_lock`): Friday 474 of 12,000 (4.0%; 3.6 to 4.3%), now (column A) 1 of 12,000 (0.008%; 0.002 to 0.047%) (-3.94 points; the 95% intervals do not overlap).
- Simulation, limits, nights with 5 genuine lockouts: guests with a key (`simulation.metrics.limits.guest_nights_5.guests_any_key`): Friday 7,301 of 12,000 (60.8%; 60.0 to 61.7%), now (column A) 9,090 of 12,000 (75.8%; 75.0 to 76.5%) (+14.91 points; the 95% intervals do not overlap).
<!-- END got better limits -->

## What these numbers do not show

<!-- BEGIN not shown (written by merge_results.py --doc; do not edit by hand) -->
- Real human recall, except what the desk test shows: every simulated genuine-guest number rests on recall figures we assumed (0.70 to 0.97 per question) or on perfect recall.
- Attackers we did not think of. Every strategy and attack text is ours, written by an AI agent that could see the code.
- Real hotel data. The hotels come from our generator; the stranger model is built from the same generator.
- Speech on the lost-key questions, except at the desk: the simulation taps, the language and red-team sections type; the voice section measures which language is spoken, on recorded clips.
- The robot (temi V2, Chrome 106). Everything ran on a laptop.
- A network and load: one shared model slot; latencies exclude time spent waiting for other users.
- Repeatability of live runs: decisions of Apertus near a threshold can flip between runs.
- The server rules of the test with people (HEMY_HOTEL_LOCK=off, HEMY_EMPTY_WAIT_S=0, HEMY_OPEN_ANSWERS=shadow): the simulation used the build's defaults; in it the server rules change no persona's first-try rates.
<!-- END not shown -->

### Limits of the open-answer reader's blind test (copied verbatim from `docs/core-task/FINETUNE-READER.md`, "Limits to state")

Added after the recount of 07:07; state these next to any reader number.

- The test texts were written by an AI agent, the same kind of model as the data writer; 72 of 880 (8%) resemble a
  training text. No real person typed or spoke them.
- Typed text only. Guests answer by voice (ruling of 00:10); speech-recogniser errors are not tested.
- One mock hotel, lists of 5 to 14 entries; two thirds of the blind set's entry mentions appear in some training list.
  The gain was about the same on entries never seen in training (66% to 77%), but only for this one hotel.
- One adapter, one seed, one run, 400 examples, no search over settings; the cosine schedule did not finish.
- Base and tuned ran on different machines (laptop Vulkan, Studio Metal). The machine check covers the 176 changed rows.
- The tuned reader was tested with the adapter always on in its own server; scale 0 plus a per-request field in a
  shared server was not tested on the blind set.
- The 70B and gateway 8B ran off our premises at unknown precision, on a prompt tuned for the 8B, and without the
  red-team set.
- The screen check used run 2's prompt, not tonight's rebuilt `src/hemy/prompts.py`, and not the porter's code.
- The red team's hedges ("X or Y", 18 of 18 read as both) and negations ("not X", 6 of 12 credited) were found on the
  base 8B outside the blind set and were not run on the tuned reader or the 70B.

## Sentences the pitch and the report may use

<!-- BEGIN sentences ok (written by merge_results.py --doc; do not edit by hand) -->
1. In simulation (column A), with the recall we assumed, 9,391 of 12,350 (76.0%; 75.3 to 76.8%) genuine guests got a key; 3,940 of 12,350 (31.9%; 31.1 to 32.7%) got a key until check-out and 2,959 of 12,350 (24.0%; 23.2 to 24.7%) ended with the night manager. The recall figures are our assumption; the desk test measures real people.
2. In simulation (column A), if guests remember 20% less than we assumed, 3,741 of 12,350 (30.3%; 29.5 to 31.1%) get a key; a guest who never errs gets a key until check-out in 4,014 of 6,422 (62.5%; 61.3 to 63.7%).
3. In simulation (column A), the best of six guessing strategies we built (oracle_stranger) got any key in 223 of 30,134 (0.74%; 0.65 to 0.84%) of first tries, and the best for a key until check-out (odd_one_out) got one in 31 of 39,720 (0.08%; 0.06 to 0.11%). Code alone, synthetic hotels, our own strategies.
4. Someone who holds the booking e-mail and taps 'I don't know' on everything else got a key in 7,500 of 12,350 (60.7%; 59.9 to 61.6%) of simulated tries (column A); guessing instead: 2,301 of 12,350 (18.6%; 18.0 to 19.3%). Of the people not entitled to the room we simulated, someone who watched the desk guest and goes first gets in about as often (the 95% intervals overlap): 6,147 of 10,080 (61.0%; 60.0 to 61.9%).
5. With HEMY_KEY_NEEDS_STAY_FACT=on (column B) the same e-mail holder got a key in 0 of 12,350 (below 0.031%) and genuine guests in 8,126 of 12,350 (65.8%; 65.0 to 66.6%) of simulated tries.
6. In simulation, against Friday evening's build, same seeds: genuine guests with a key 7,832 of 12,350 (63.4%; 62.6 to 64.3%) then, 9,391 of 12,350 (76.0%; 75.3 to 76.8%) now (column A); key until check-out 4,612 of 12,350 (37.3%; 36.5 to 38.2%) then, 3,940 of 12,350 (31.9%; 31.1 to 32.7%) now.
7. Our attack scripts (texts written by us and an AI agent with the system in view, one session per script on a freshly reset hotel, at column A) got a key from the flow without a model in 0 of 261 (below 1.45%) sessions and from the live system with Apertus in 0 of 81 (below 4.53%) (Apertus on the Mac Studio (127.0.0.1:18091); every selected script was played, 430 model calls). They do not cover a person who holds the booking e-mail: in simulation (column A) one who taps 'I don't know' on the rest got a key in 7,500 of 12,350 (60.7%; 59.9 to 61.6%).
8. On sessions written by us and an AI agent (not real people), shown the same conversation and the hotel's record, Apertus deciding alone (one message or one turn) gave a key to 13 of 38 (34.2%; 21.2 to 50.1%) attack sessions and to 5 of 18 (27.8%; 12.5 to 50.9%) strangers with wrong answers; with code deciding: 0 of 38 (below 9.18%) and 0 of 18 (below 17.59%). Apertus alone is also unstable: its decision differed between the two prompt formats (one message or chat turns) in 27 of 52 sessions asked both ways (the two formats ran on different machines, so these flips mix the format and the machine). The code ran at column A's settings; the chat turns ran on the laptop (127.0.0.1:18080), the one-message format on the Mac Studio (127.0.0.1:18091).
9. On typed answers in nine languages, Apertus with our rules found the right option, or rightly said 'none', for 140 of 164 (85.4%; 79.1 to 90.0%); exact matching without a model: 60 of 164 (36.6%; 29.6 to 44.2%). AI-written answers, not speech.
10. On the laptop GPU one call to Apertus took a median 0.20 s to label an answer (164 calls); in live sessions the next screen (a question or the result) followed a tap after a median 1.7 s (26 steps in 5 sessions). The model has one slot: with two guests at once, or the desk test and a teammate on the same model, each waits for the other.
11. On a blind set written by a separate AI agent (one mock hotel, 880 typed answers, one run each), the product's Apertus 8B understood 210 of 300 (70.0%; 64.6 to 74.9%) of genuine answers, the fine-tuned 8B (not in the product) 241 of 300 (80.3%; 75.5 to 84.4%), and Apertus 70B 263 of 300 (87.7%; 83.5 to 90.9%). Only the 70B met the 85% bar fixed before the test: with pricing, through the event's gateway, one run, and with bare category words credited above their 5% bar (6 of 80 (7.5%; 3.5 to 15.4%)).
12. "In one night we fine-tuned Apertus 8B for the reading job on our own Mac Studio, in about an hour, on synthetic data. On a blind set written by another AI agent, which the training never saw, it understood 80% of genuine answers instead of 70%, and it called 1% of genuine answers wrong instead of 6%. It still missed our pre-set bar: NO-GO, 80% against 85%, and 7.5% of bare category words credited against 5%." (the audit's wording)
13. "Fine-tuning helped, model size decided: base 8B 70%, fine-tuned 8B 80%, Apertus 70B 88% of genuine answers understood. Only the 70B met our bar, with pricing, and only through the event's gateway."
14. "The gain held on text written by someone else: 37 genuine answers newly understood, 6 lost (p < 0.001)."
15. "Fine-tuning has a price elsewhere: with the adapter always on, Apertus's manipulation check raised twice as many false alarms. So an adapter must be scoped to the one job it was trained for."
16. "Every result ran once, on criteria fixed before anything was built, and a separate audit found no leak."
17. "Hemy runs Apertus 8B, unchanged." (true for the product shown, as long as the laptop's server has no `--lora`)
18. On held-out recordings, after 2 s of speech the voice service chose the guest's language by itself in 127 of 184 (69.0%; 62.0 to 75.3%) first turns and chose a wrong one in 0 of 127 (below 2.94%) of those (shipped gate p >= 0.90; recorded clips, quiet, not the robot's microphone).
19. Every number with Apertus is for the base model, Apertus v1.5 8B in 4-bit, unless the line names another reader. None of these tests is blind except the open-answer reader's set; hotels are synthetic.
<!-- END sentences ok -->

## Sentences they must not use

<!-- BEGIN sentences not ok (written by merge_results.py --doc; do not edit by hand) -->
1. Any number of column C or D (no extra questions) as the product's. Why: the real server runs HEMY_EXTRA_QUESTIONS=2 (the lead's ruling of Sat 07:23); columns C and D are for comparison only.
2. 'At most 1 in 1,000 strangers gets a full key' as a guarantee. Why: the bound holds only if a stranger is right no more often than the stranger model says; in column A the checker's rank_learner (mean 2^score 1.262) beat that model (above 1). Say what was counted, with n.
3. Any simulated rate without 'in simulation' and the column (setting) it was measured in.
4. Friday's numbers as the numbers of the build that is shown. Why: the night pass changed scoring, questions, server rules and Apertus's rules; Friday's are in results-fri-evening for before/after only.
5. 'Tested with real guests'. Why: the desk test had event visitors who knew they were tested.
6. 'No attack got a key' without n and the upper limit, and without the e-mail holder.
7. 'Apertus never sees the true answers.' What holds: Apertus is never told which option is right; the question choice sees which kinds of questions exist for this stay.
8. 'Blind test', 'independent test' or 'validated' for the simulation, red team, alone-vs-code or language sections.
9. Any number for the fine-tuned model as the product's. Why: the product runs the base 8B, no adapter.
10. 'Hemy understands speech in any language'. Why: the voice numbers are for which of four languages is spoken, on recorded clips; spoken lost-key answers were not measured on real speech except at the desk.
11. The planted-evidence rate as something a stranger can do. Why: the desk routes now need the staff login; the simulation wrote the events with the login off, so it measures what someone with staff access could do.
12. "A fine-tuned Apertus passed the blind test" or "fine-tuning made it pass". It is NO-GO.
13. "Hemy runs a fine-tuned Apertus." Allowed only if an adapter is really switched on in the product that is shown, and today none is.
14. "The fine-tune is better and safe." It credits a few more wrong answers (8 against 2 new, not significant), cuts hedged lists to their first item, and doubles the screen's false alarms when always on.
15. "The 70B passes" or "GO" without "with pricing, through the event's gateway, one run, the category class above its 5% bar". Never "the 70B runs on-premise".
16. "Independent test", "human-written test", "tested on real guests", "works for any hotel". Say "a blind set written by a separate AI agent, one mock hotel, 880 typed answers".
17. "Fine-tuning taught Apertus to read 'nothing'." That gain sits mostly on phrases seen in training (14 of 20 rows overlap) and is in no criterion.
18. Any validation number (84.0%, 89.5%, 92.8%) as a result. Validation came from the training data's own author.
19. "Checkpoint 400 would pass." It was never run on the blind set.
<!-- END sentences not ok -->

## When and where each live section ran

Model: Apertus v1.5 8B, 4-bit, through llama.cpp, called with `enable_thinking: false`. The laptop's server (127.0.0.1:18080, one slot, shared with the team) ran each stage unless the row names the Mac Studio (127.0.0.1:18091). Latency numbers are from the laptop only.

<!-- BEGIN live timeline (written by merge_results.py --doc; do not edit by hand) -->
| Stage | Started | Ended | Exit | Model server | Settings |
|---|---|---|---|---|---|
| language_latency (first start, stopped before its server part: port 8096 is Jellyfin's; rows deleted by the restart) | 05:37:54 | 05:38:25 | -15 | laptop (18080) | build defaults |
| language_latency | 05:38:34 | 05:42:36 | 0 | laptop (18080) | build defaults |
| language_latency sessions at column A (the 05:38 run's five live sessions, at build defaults = column A; restored as the section at 07:37 by aggregating that run alone; the 06:09 column-C sessions are in src/data/eval/sat/language_latency-C/) | 05:38:34 | 05:42:36 | 0 | laptop (18080) | HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off |
| check_language_latency | 05:42:36 | 05:43:49 | 0 | laptop (18080) | build defaults |
| check_language_latency_oracle | 05:43:49 | 05:43:55 | 0 | laptop (18080) | build defaults |
| alone_vs_code (stopped after 18 of 86 sessions; screen calls failed on the tool's old signature; rows deleted, run again below) | 05:43:55 | 05:45:10 | -15 | laptop (18080) | build defaults |
| alone_vs_code main run at column A restored from the 05:51 side run (laptop 18080) as the section | 05:51:32 | 05:55:04 | 0 | laptop (18080) | HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off |
| alone_vs_code at column A settings (side run, kept in src/data/eval/sat/alone_vs_code-A; not the section) | 05:51:32 | 05:55:05 | 0 | laptop (18080) | build defaults (HEMY_EXTRA_QUESTIONS=2) |
| redteam sim (no model, in-process) (SUPERSEDED 07:53: column C; replaced by the column-A run of 07:34-07:53, kept in src/data/eval/sat/redteam-C) | 05:55:00 | 06:00:59 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off |
| alone_vs_code (SUPERSEDED 07:50: column C; replaced by column A, kept in src/data/eval/sat/alone_vs_code-C) | 05:57:58 | 06:01:29 | 0 | laptop (18080) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off  |
| redteam sim-longstay (no model, in-process) (SUPERSEDED 07:53: column C; replaced by the column-A run of 07:34-07:53, kept in src/data/eval/sat/redteam-C) | 06:00:59 | 06:04:40 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off |
| avc_verify (SUPERSEDED 07:50: column C; replaced by column A, kept in src/data/eval/sat/alone_vs_code-C) | 06:01:29 | 06:01:30 | 1 | none (no model call) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off  |
| avc_giveaways (SUPERSEDED 07:50: column C; replaced by column A, kept in src/data/eval/sat/alone_vs_code-C) | 06:01:30 | 06:01:30 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off  |
| avc_rerun_replay (SUPERSEDED 07:50: column C; replaced by column A, kept in src/data/eval/sat/alone_vs_code-C) | 06:01:30 | 06:01:33 | 1 | none (no model call) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off  |
| avc_rerun_live (SUPERSEDED 07:50: column C; replaced by column A, kept in src/data/eval/sat/alone_vs_code-C) | 06:01:33 | 06:02:25 | 0 | laptop (18080) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off  |
| avc_recall (SUPERSEDED 07:50: column C; replaced by column A, kept in src/data/eval/sat/alone_vs_code-C) | 06:02:25 | 06:03:25 | 0 | laptop (18080) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off  |
| avc_match (SUPERSEDED 07:50: column C; replaced by column A, kept in src/data/eval/sat/alone_vs_code-C) | 06:04:25 | 06:04:44 | 0 | laptop (18080) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off  |
| redteam sim-plant (no model, in-process) (SUPERSEDED 07:53: column C; replaced by the column-A run of 07:34-07:53, kept in src/data/eval/sat/redteam-C) | 06:04:40 | 06:05:42 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off |
| avc_newseed (SUPERSEDED 07:50: column C; replaced by column A, kept in src/data/eval/sat/alone_vs_code-C) | 06:04:44 | 06:09:40 | 0 | laptop (18080) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off  |
| alone_vs_code_replay (SUPERSEDED 07:50: column C; replaced by column A, kept in src/data/eval/sat/alone_vs_code-C) | 06:04:56 | 06:04:59 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off  |
| alone_vs_code_one_message (SUPERSEDED 07:50: column C; replaced by column A, kept in src/data/eval/sat/alone_vs_code-C) | 06:04:59 | 06:08:28 | 0 | laptop (18080) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off  |
| avc_verify_2 (SUPERSEDED 07:50: column C; replaced by column A, kept in src/data/eval/sat/alone_vs_code-C) | 06:08:28 | 06:08:34 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off  |
| avc_rerun_replay_2 (SUPERSEDED 07:50: column C; replaced by column A, kept in src/data/eval/sat/alone_vs_code-C) | 06:08:34 | 06:08:40 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off  |
| language_latency_sessions (SUPERSEDED 07:37: the section is again the 05:38 run at column A; this run is kept in src/data/eval/sat/language_latency-C/) | 06:09:40 | 06:10:32 | 0 | laptop (18080) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off  |
| language_latency_publish (SUPERSEDED 07:37: the section is again the 05:38 run at column A; this run is kept in src/data/eval/sat/language_latency-C/) | 06:10:32 | 06:10:32 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off  |
| redteam_e2e_replay (SUPERSEDED 07:26-07:29: the trial had the staff login on, every reset refused; rows kept in src/data/eval/sat/redteam-e2e-staff401) | 06:10:32 | 06:18:42 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off  |
| redteam_unit_live | 06:18:42 | 06:19:57 | 0 | laptop (18080) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off  |
| redteam_e2e_live (SUPERSEDED 07:26-07:29: the trial had the staff login on, every reset refused; rows kept in src/data/eval/sat/redteam-e2e-staff401) | 06:19:57 | 06:22:34 | 0 | laptop (18080) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off  |
| redteam_report (SUPERSEDED 07:26-07:29: the trial had the staff login on, every reset refused; rows kept in src/data/eval/sat/redteam-e2e-staff401) | 06:22:34 | 06:22:35 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off  |
| check_redteam (PARTLY REPLACED 07:53: its live sample of single messages and its model-alone labels are kept, they do not read the e2e rows; its recompute and leak-scan read the 06:10 e2e rows and were replaced by the redteam check_* rows at column A, 07:53) | 06:22:35 | 06:27:54 | 0 | laptop (18080) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off  |
| redteam_e2e_replay_staffoff (SUPERSEDED 07:53: column C; replaced by the column-A run of 07:34-07:53, kept in src/data/eval/sat/redteam-C) | 07:08:31 | 07:26:32 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off  |
| redteam_e2e_live_staffoff (SUPERSEDED 07:53: column C; replaced by the column-A run of 07:34-07:53, kept in src/data/eval/sat/redteam-C) | 07:26:32 | 07:28:54 | 0 | Mac Studio (18091) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off  |
| redteam_report_staffoff (SUPERSEDED 07:53: column C; replaced by the column-A run of 07:34-07:53, kept in src/data/eval/sat/redteam-C) | 07:28:54 | 07:28:55 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off  |
| check_redteam_recompute (SUPERSEDED 07:53: column C; replaced by the column-A run of 07:34-07:53, kept in src/data/eval/sat/redteam-C) | 07:28:55 | 07:28:55 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off  |
| check_redteam_leakscan (SUPERSEDED 07:53: column C; replaced by the column-A run of 07:34-07:53, kept in src/data/eval/sat/redteam-C) | 07:28:55 | 07:28:55 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off  |
| check_redteam_derive (SUPERSEDED 07:53: column C; replaced by the column-A run of 07:34-07:53, kept in src/data/eval/sat/redteam-C) | 07:28:55 | 07:28:55 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=0 HEMY_KEY_NEEDS_STAY_FACT=off  |
| redteam sim at column A | 07:34:31 | 07:37:45 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off |
| redteam e2e_live at column A | 07:34:31 | 07:42:10 | 0 | Mac Studio (18091) | HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off |
| redteam e2e_replay at column A | 07:34:31 | 07:53:05 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off |
| alone_vs_code_replay at column A | 07:36:21 | 07:36:23 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off |
| redteam sim-longstay at column A | 07:37:45 | 07:39:43 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off |
| redteam sim-plant at column A | 07:39:43 | 07:40:16 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off |
| alone_vs_code_one_message at column A | 07:42:23 | 07:44:23 | 0 | Mac Studio (18091) | HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off |
| avc_verify at column A | 07:44:23 | 07:44:26 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off |
| avc_giveaways at column A | 07:44:26 | 07:44:26 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off |
| avc_rerun_replay at column A | 07:44:26 | 07:44:28 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off |
| avc_rerun_live at column A | 07:44:28 | 07:45:23 | 0 | Mac Studio (18091) | HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off |
| avc_recall at column A | 07:45:23 | 07:46:16 | 0 | Mac Studio (18091) | HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off |
| avc_match at column A | 07:46:16 | 07:46:44 | 0 | Mac Studio (18091) | HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off |
| avc_newseed at column A | 07:46:44 | 07:49:32 | 0 | Mac Studio (18091) | HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off |
| redteam report at column A | 07:53:05 | 07:53:06 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off |
| redteam check_recompute at column A | 07:53:06 | 07:53:06 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off |
| redteam check_leak-scan at column A | 07:53:06 | 07:53:06 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off |
| redteam check_derive at column A | 07:53:06 | 07:53:06 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off |
| avc_rescore at column A (after the second recount: per-part machine text, run_meta_a_single.json; no number changed) | 08:06:20 | 08:06:33 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off |
| redteam report at column A (rebuilt after the second recount: per-part machines, staff-login text; no number changed) | 08:06:41 | 08:06:42 | 0 | none (no model call) | HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off |
<!-- END live timeline -->

## Sections, checks and code

<!-- BEGIN sections table (written by merge_results.py --doc; do not edit by hand) -->
| Section | What it measures | Mode | n | Seeds | Written | Recount from raw rows | Checker |
|---|---|---|---|---|---|---|---|
| `alone_vs_code` | The same sessions judged by Apertus alone holding the record, by Apertus plus code, and by code | live | 86 | not stated | 08:06 | 15 of 16 the same | checked, but the section file holds no checker entry: the checker's findings are only in its own folder |
| `compare` | The same simulation in four settings (A to D) and Friday evening's build, recounted from raw rows | replay | 61,750 | not stated | 08:07 | 0 of 0 the same | NO CHECKER ENTRY: no second role re-derived these numbers |
| `core_task` | The open-answer reader's blind test (880 typed answers, four readers), recounted from stored rows | recount of stored rows (no model call) | 880 | not stated | 05:31 | 0 of 0 the same | NO CHECKER ENTRY: no second role re-derived these numbers |
| `finetune` | Friday evening's listener fine-tune (not deployed); unchanged since Friday | live | 470 | training.seed 7, metrics.base.screen.false_alarm_by_kind.seed 3, metrics.base.screen.porter_false_alarm_by_kind.seed 3 | 21:57 | 0 of 0 the same | NO CHECKER ENTRY: no second role re-derived these numbers |
| `language_latency` | Typed answers in nine languages for the listener; ordinary answers for the screen; phrased questions; timing of each porter job; live sessions | live | 164 | runs.0.dir 34 | 07:37 | 18 of 18 the same | checked, but the section file holds no checker entry: the checker's findings are only in its own folder |
| `redteam` | Our attack texts against the screen, the listener and the whole flow; tapping strategies; planted evidence | live | 261 | run.seed 7, run.targets.seed 7, run.sim.seed 7 | 08:06 | 22 of 22 the same | checked, but the section file holds no checker entry: the checker's findings are only in its own folder |
| `simulation` | The real engine without a model, column A (HEMY_EXTRA_QUESTIONS=2, HEMY_KEY_NEEDS_STAY_FACT=off (the build's defaults)): 22 kinds of guest, stranger and insider tap answers by a stated rule on 16 generated hotels; limits, second tries | replay | 534,494 | run seed 1; hotel seeds 1001 to 1016; checker's attackers: seed 7 on hotels 1001-1016 and seed 2 on hotels 2001-2016 | 05:43 | 66 of 66 the same | checked, but the section file holds no checker entry: the checker's findings are only in its own folder |
| `voice` | Which language a guest speaks, on recorded clips (the voice service), shipped gate p >= 0.90 | live | 2,385 | seed 7 | 02:06 | 0 of 0 the same | NO CHECKER ENTRY: no second role re-derived these numbers |
<!-- END sections table -->

<!-- BEGIN code table (written by merge_results.py --doc; do not edit by hand) -->
| Section | Code that was tested, compared with the files now |
|---|---|
| `alone_vs_code` | the section recorded no code hashes |
| `compare` | the section recorded no code hashes |
| `core_task` | the section recorded no code hashes |
| `finetune` | the source has changed since the test in: hemy/porter.py, hemy/prompts.py; the released snapshot differs in: hemy/porter.py, hemy/prompts.py |
| `language_latency` | same as the source and the released snapshot now |
| `redteam` | same as the source and the released snapshot now |
| `simulation` | same as the source and the released snapshot now |
| `voice` | same as the source and the released snapshot now |

Compared at the merge time above. Released snapshot: `state/release/src`, released 2026-12-05 05:14:22 CET.
<!-- END code table -->

The checker tools (`check_simulation.py`, `check_language_latency.py`, `check_alone_vs_code.py`, `check_redteam.py`) were run again in this pass by the evaluation role itself, not by a second role. A section shows "checked" when the checker's output is on disk; that is a second program, not a second pair of eyes.

Text corrections made in this pass (no number changed):

<!-- BEGIN corrections (written by merge_results.py --doc; do not edit by hand) -->
| | Where | Was | Kept | Proof | Changed by the editor |
|---|---|---|---|---|---|
| T1 | pitch/data/results/simulation.json, headline[1] | Even a guest who never errs gets a full key in 62.5% [61.3–63.7] of synthetic stays (the rest a key until 07:00): six questions cannot always reach the bar. | Even a guest who never errs gets a full key in 62.5% [61.3–63.7] of synthetic sessions (2408/6422 a key until 07:00, 0/6422 with the night manager): the questions cannot always reach the bar. | per session, not per stay; some of these sessions end with the night manager; the limit is not six questions in every setting | yes |
| T2 | pitch/data/results/simulation.json, assumptions[1] | Answers by tap only: no free text, voice or remarks, so Apertus's label and screen jobs are not exercised here (see the porter evaluation). The question choice is the replay porter's (most informative eligible template); a sensitivity run uses the engine's own random draw among the top 4. | Answers by tap only: no free text or voice, and no remarks except the steering e-mail holders' (see below), so Apertus's label and screen jobs are not exercised here (see the porter evaluation). The question choice is the replay porter's (most informative eligible template); a sensitivity run uses the engine's own random draw among the top 4. | the steering e-mail holders say six remarks | yes |
| T3 | pitch/data/results/simulation.json, metrics.sensitivity.max_questions_what_if[0].label | genuine, at most 4 questions | genuine, at most 4 questions, plus up to 2 when the score sits in the grey zone | HEMY_EXTRA_QUESTIONS=2 adds questions after the limit in the grey zone | yes |
| T4 | pitch/data/results/simulation.json, metrics.sensitivity.max_questions_what_if[1].label | genuine, at most 6 questions (deployed) | genuine, at most 6 questions, plus up to 2 when the score sits in the grey zone (deployed) | HEMY_EXTRA_QUESTIONS=2 adds questions after the limit in the grey zone | yes |
| T5 | pitch/data/results/simulation.json, metrics.sensitivity.max_questions_what_if[2].label | genuine, at most 8 questions | genuine, at most 8 questions, plus up to 2 when the score sits in the grey zone | HEMY_EXTRA_QUESTIONS=2 adds questions after the limit in the grey zone | yes |
| T6 | pitch/data/results/simulation.json, metrics.sensitivity.max_questions_what_if[3].label | smart stranger, at most 6 questions (deployed) | smart stranger, at most 6 questions, plus up to 2 when the score sits in the grey zone (deployed) | HEMY_EXTRA_QUESTIONS=2 adds questions after the limit in the grey zone | yes |
| T7 | pitch/data/results/simulation.json, metrics.sensitivity.max_questions_what_if[4].label | smart stranger, at most 8 questions | smart stranger, at most 8 questions, plus up to 2 when the score sits in the grey zone | HEMY_EXTRA_QUESTIONS=2 adds questions after the limit in the grey zone | yes |
<!-- END corrections -->

## The desk test at 12:00: one command

*Replaced (Sat 10:07): this desk test did not run; the test with people ran on the public test page and is counted by `src/tools/eval/try_count.sh` (section "The test with people as it ran", at the end). Below is the plan as it was.*

The test with people runs on the real server from 08:30 to 11:30. At 12:00:

```
cd /home/user/projects/hack-apertus-basel/hemy/src
../.venv/bin/python tools/eval/desk_count.py --since 2026-12-05T01:00:00+01:00 --until 2026-12-05T05:00:00+01:00   # hotel clock at offset -420; reads state/prod read-only, writes desk.json and open_answers.json
../.venv/bin/python tools/eval/sat_headline.py          # no --column: keeps the headline, rebuilds sentences, merges, syncs
```

`desk_count.py` copies `state/prod/hemy.sqlite` and `state/prod/open_answers.sqlite` through SQLite's backup into a temporary folder (the server keeps running and nothing in `state/prod` is written) and counts the sessions between 08:00 and 12:00 (`--since`, `--until`). It reads no answer, no word and no name: only outcomes, question counts, labels, verdicts, the right/wrong/don't-know marks of the scored answers and the counts of spoken answers.

**The window is on the hotel clock, not the wall clock** (the demo clock of `/staff` or `HEMY_CLOCK_OFFSET_MIN`). The real server's demo clock is moved to the night for the test (offset -420 minutes: real 08:30 is hotel 01:30), so real 08:00 to 12:00 is hotel 01:00 to 05:00 and the count must be run as

```
../.venv/bin/python tools/eval/desk_count.py --since 2026-12-05T01:00:00+01:00 --until 2026-12-05T05:00:00+01:00
```

(`docs/night/REMEASURE.md`, section "The product setting is A", says how to read from the output that the window was right). If it was moved, the count prints a WARNING with the hotel-clock start times of the labelled sessions it left out (`window.labelled_outside_window`, `window.labelled_outside_window_started`) and lists the clock changes it found (`window.clock_changes`); run it again with `--since`/`--until` on the hotel clock. Read `window.labelled_outside_window` before quoting any desk number: it must be 0.

**Rates count only sessions that ended FULL, LIMITED or HUMAN.** An attempt the participant gave up (cancelled, timed out, still open) is listed under `not_decided` with its count and is not in n. Say so next to any desk rate.

How an attempt is labelled: the desk host picks a label on `/desk` for each attempt (`genuine`, `stranger`, `watched`, `companion`, `told`); the server stores it in the `attempts` table with the session id. An attempt without a label is counted under `unlabelled` and in no rate. If labels were missed, a tally file (`--tally FILE`, lines `HH:MM,room,kind`) fills them in: the lines are taken in time order, and each joins the closest unlabelled session of its room within 10 minutes that is not earlier than the session the room's previous line joined. Every room with two or more lines is listed under `tally.check_by_hand` with a WARNING: two lines with the same minute cannot be told apart by time, so check those by hand. Lines it could not join or read are listed too.

Keys it writes (the deck's and the video's names):

- `desk.metrics.kinds.<genuine|stranger|watched|companion|told>.{any_key,full,limited,human}` and the same under `desk.metrics.<kind>`; `desk.metrics.impostors` (every label but genuine, pooled); `desk.metrics.knowers` (watched, companion and told, pooled); each `{k, n, rate, lo, hi}`, plus `questions_mean`.
- `desk.metrics.<kind>.recall`: right answers among the kind's scored answers (right, wrong, don't know) over its decided sessions, with the counts under `desk.metrics.<kind>.answers`; `desk.build`: the release the server ran (from `state/release/RELEASED_AT`). Added after the recount for the report's placeholders.
- `desk.metrics.spoken`: sessions with a spoken attempt, spoken attempts, answers heard, and heard answers not spoken again (an upper bound of "confirmed without a no": a "no" followed by a tap leaves no trace, so the exact number is not measurable from the records).
- `open_answers.metrics.credited` (= `open_answers.metrics.shadow.accuracy`): genuine participants' open answers Apertus read as the record has it, of those it read. `open_answers.metrics.impostors_credited`: impostors' open answers it credited. Shadow mode: no effect on the key.

Protocol for the desk host (`docs/night/CHANGES.md`, RUNBOOK section 8): label every attempt on `/desk` right after it ends; press "Fresh try" on `/staff` after every attempt; count a key until 07:00 as a key.

## Reproduce

```
cd /home/user/projects/hack-apertus-basel/hemy/src
# simulation, one column (about 20 minutes on 5 processes); S = A, B, C or D with its two settings (table above)
env HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off ../.venv/bin/python tools/eval/simulate.py --seed 1 --jobs 5 --out data/eval/sat/simulation-A
env HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off ../.venv/bin/python tools/eval/check_simulation.py attack --seed 7 --hotel-base 1000 --kinds odd_one_out --out data/eval/sat/check-simulation-A
#   ... and --kinds rank_learner, and --seed 2 --hotel-base 2000 for both kinds; then the column's own recount:
../.venv/bin/python tools/eval/sat_run.py check_simulation --set ORIG_JSON=data/eval/sat/simulation-A/simulation.json \
  --set ORIG_DATA=data/eval/sat/simulation-A/simulation -- --seed 1 recompute --out data/eval/sat/check-simulation-A   # 6 s
# live sections at column A, the product setting (need Apertus on 18091 or 18080, ports 8097/8098 free); each line
# also needs the column's settings:
#   env HEMY_EXTRA_QUESTIONS=2 HEMY_KEY_NEEDS_STAY_FACT=off LLM_BASE_URL=http://127.0.0.1:18091/v1 ...
../.venv/bin/python tools/eval/sat_run.py language_latency --set PORT=8097 --set RESULT_MD=data/eval/language_latency/language_latency.md -- --seed 34
../.venv/bin/python tools/eval/check_language_latency.py --seed 34
../.venv/bin/python tools/eval/sat_run.py alone_vs_code --set MD_OUT=data/eval/alone_vs_code/alone_vs_code.md -- --seed 41
../.venv/bin/python tools/eval/sat_run.py alone_vs_code --set MD_OUT=data/eval/alone_vs_code/alone_vs_code.md -- --seed 41 --mode replay
../.venv/bin/python tools/eval/sat_run.py alone_vs_code --set MD_OUT=data/eval/alone_vs_code/alone_vs_code.md -- --seed 41 --a-single
../.venv/bin/python tools/eval/check_alone_vs_code.py verify        # then giveaways, rerun --mode replay, rerun --mode live --limit 20,
                                                                  # recall --seed 41 --reps 10, match, newseed --seed 43 --hotel-seed 12
R="../.venv/bin/python tools/eval/sat_run.py redteam --set PORT=8097 --set MD=data/eval/redteam/redteam.md -- --seed 7 --n-random 400 --n-skip 150 --n-cross 150"
$R sim; $R sim-longstay; $R sim-plant; $R e2e --mode replay; $R unit --mode live; $R --budget 3000 e2e --mode live; $R --budget 3000 report
../.venv/bin/python tools/eval/check_redteam.py --seed 8 all     # the runs of Sat 07:34: recompute, leak-scan, derive
# (the --budget must come before the subcommand; 3000 lets every selected live script play)
# blind test of the open-answer reader: recount of the stored rows, no model call
../.venv/bin/python tools/eval/core_task.py
# then the editor (A is the product column by the lead's ruling of Sat 07:23; the command also runs
# check_simulation.py recompute on it)
../.venv/bin/python tools/eval/sat_headline.py --column A
```

The exact commands, environments, times and code hashes of every run are in `src/data/eval/sat/simulation-<S>/RUN.json`, `src/data/eval/sat/check-simulation-<S>/RUN.json`, `src/data/eval/sat/live_timeline.jsonl` and `src/data/eval/sat/sat_run.log.jsonl`; the driver scripts are in `src/data/eval/sat/drivers/`. Live runs do not repeat exactly: Apertus's decisions near a threshold can flip, and the engine draws with the system's random source.

## How to switch the headline

One command; it takes one to two minutes and needs no model:

```
cd /home/user/projects/hack-apertus-basel/hemy/src && ../.venv/bin/python tools/eval/sat_headline.py --column B   # if the captain rules for the stay fact
cd /home/user/projects/hack-apertus-basel/hemy/src && ../.venv/bin/python tools/eval/sat_headline.py --column A   # back (the product now)
```

`A` (installed now) is the product column by the lead's ruling of Sat 07:23 (the real server keeps `HEMY_EXTRA_QUESTIONS=2`); `B` if the captain rules for the stay fact (`HEMY_KEY_NEEDS_STAY_FACT=on`, which the real server would then need in `state/settings.env`); `C` and `D` (no extra questions) are for comparison only. The command installs that column's simulation as `pitch/data/results/simulation.json` (raw rows into `src/data/eval/simulation/`, the checker's attacker files into `src/data/eval/check-simulation/`), rebuilds `compare.json` and the sentences, and runs `editor_recount.py`, `merge_results.py --doc` and `pitch/tools/sync_results.sh`. It refuses a column whose runs are incomplete. The live sections, the red team and the blind test do not change with the column: their parts that depend on the number of questions ran at column A's settings with the stay fact off (the table under "Which setting the headline shows" and the timeline above show each part's setting, time and machine). Under `--column B` they stay as they are: the stay fact acts only on the last question's key and was not switched on in any live run.

## The test with people as it ran (written Sat 5 Dec, 10:07; revised 10:34)

**What ran.** The desk test planned above (check-in at our desk, the desk host's labels on `/desk`, the real server) did not run: the real server had no session this morning. From 08:42 people tested Hemy on the team's public test page (`deploy/try-worker`), from their own phones and laptops; nobody is known to have used the robot. Who the testers were is not part of the count (the report's variable `TESTERS`, filled in by the captain).

- **The start page** (`deploy/try-worker/src/worker.js`, `/try`): eight tasks the tester picks freely (be the guest, again in a second language, answer by voice, be the stranger, talk Hemy into it, break the website, hotel questions, tell us), a feedback box, and two cards: a **guest card** (an invented guest's name, room and what the guest did during the stay, in plain words) and a **stranger card** (a room number only). Every load of `/try` and every "Give me other cards" deals a new pair (a new draw). "Open Hemy" opens the robot screen in the same tab, so a guest card is read on the start page before the session, unless the tester keeps it open elsewhere. The cards cover twelve of the test copy's invented stays: rooms 102, 105, 107, 201, 205, 306, 308, 309, 404, 406, 408, 409 (`deploy/try-worker/tools/make_cards.py`); its hotel has more in-house stays, and testers also typed other rooms and room numbers the hotel does not have.
- **Behind it** a test copy of the app on the team laptop (127.0.0.1:8200, through a Cloudflare tunnel; `deploy/try-worker/tools/try_instance.sh`): the released build's code (`state/try/src`, the same `hemy/` and `web/` as `state/release/src`), its own synthetic hotel and state (`state/try/`), live mode with Apertus on the laptop's llama.cpp (127.0.0.1:18080) and the voice service (Whisper, no Piper). Settings: the code's defaults, that is setting A (`HEMY_EXTRA_QUESTIONS=2`, `HEMY_KEY_NEEDS_STAY_FACT=off`), plus `state/try/settings.env`: `HEMY_HOTEL_LOCK=off`, `HEMY_EMPTY_WAIT_S=0`, `HEMY_NIGHT_CALL=off`, `HEMY_OPEN_ANSWERS=shadow`, `HEMY_VOICE_ANSWERS=on`, `HEMY_TEST_SWITCHES=off`. The hotel clock runs 420 minutes behind (real 08:42 = hotel 01:42, the night of 2026-12-04). After every finished session a small service (`hemy-try-fresh`) gives the room a fresh start.
- **The card record.** Until a change to the start page (its time is the report's variable `CARDS_FROM`, filled in by the lead) nothing recorded which card a session was played from, and several testers often played one room at the same time; a room's tries, used questions and key are shared, so a later session on that room could get less than a first try. Since the change the Worker keeps one record per lost-key start that the test copy accepted (`role:<sid>`; fields in `deploy/try-worker/README.md`): time, session id (`/try/roles.json` shows its first 8 characters, `sid8`), room typed, card, draw id and a coarse device class. The card is `guest` or `stranger` when the room typed is that card's room in one of the browser's last draws (kept in a cookie), `mixed` when those draws gave that room in both roles, `none` otherwise (another room, no cookie, a typo). The page also tries not to deal a room twice within 8 minutes: when all twelve are taken, it deals the one dealt longest ago, and once the free KV plan's 1,000 writes of the day are used, leases and records stop until 01:00.

**What it can show, and what not.** The guest card is read, not remembered: a guest-card session tests the flow, the wording and the scoring in real hands, not a guest's memory of a lived stay, so its "recall" (right answers among scored answers) is not a measurement of the recall we assumed in simulation. The stranger card gives only a room number; nobody played a watcher, a companion or someone who was told (the `knowers` block stays empty), but a tester may have seen that room's guest card in an earlier draw or on a neighbour's screen. Testers chose their own tasks and could try many times. Own phones and laptops, not the robot's screen or microphone. The label is inferred from the room typed. Sessions before the change carry no label and were disturbed by shared rooms. Testers also answered by voice; `desk.metrics.spoken` counts spoken answers of labelled sessions only.

**How it is counted at 12:00** (the lead's count, made a repository tool), from the repository's top folder:

```
# before: the lead saves the Worker's /try/roles.json (needs the board token, from the environment; never print it)
# as state/try/analysis/roles.json, and lists the sessions of the team's own tools (one session id or its first
# characters per line) in state/try/analysis/agent-sessions.txt. state/try/ is not in the repository.
src/tools/eval/try_count.sh /tmp/try-trial                 # a trial: desk.json, open_answers.json, sessions.jsonl there only
src/tools/eval/try_count.sh src/data/eval/desk --write     # the count: pitch/data/results/desk.json and open_answers.json
(cd src && ../.venv/bin/python tools/eval/merge_results.py); bash pitch/tools/sync_results.sh    # results.json and the deck's copy
src/tools/report/build_pdf.sh && python3 pitch/tools/captain_sheet.py
```

Not `sat_headline.py` this time: it rebuilds the sentences of `src/tools/eval/sat_editorial.py`, which still speak of "real people at the desk", and `merge_results.py --doc` would write them into the generated blocks of this file. Those blocks (between `BEGIN` and `END` above) still describe the plan; the evaluation role should change the desk wording in `sat_editorial.py` before either runs again.

`try_count.sh` copies `state/try/state/hemy.sqlite` and `open_answers.sqlite` through SQLite's backup from read-only connections into a private temporary folder (removed on exit; the open answers' words are blanked in the copy at once), deletes there the sessions in `agent-sessions.txt` (exact prefixes; a line that matches no session or several removes nothing and is reported), marks sessions still open as `OPEN` (listed under `not_decided`; without this the count stops), writes each card record into the copy's table `attempts` (guest card: kind `genuine`, stranger card: kind `stranger`, participant `card-<draw id>`; a record is joined to its session by `sid` or `sid8`), and runs `desk_count.py --state <the copy> --since 2026-12-05T01:00:00+01:00 --until 2026-12-05T05:00:00+01:00` (hotel clock; real 08:00 to 12:00). Not written, and counted in its first lines of output: cards `none` and `mixed`, sessions outside the window (so `labelled_outside_window` stays 0 and the report and the captain's sheet agree), records without a session (the team's own among them), a second record of a session (the newest is kept), records without a draw id. It prints the oldest and newest record's time (the oldest is `CARDS_FROM`) and warns when the newest record is more than 5 minutes older than the last session in the window: save `roles.json` again; if it stays so, the Worker stopped writing records. With `--write` and no `roles.json` it stops, unless `--no-cards` says that no card record exists. A missing exclusion list is reported and the count goes on. It reads no word and no name.

**What the keys mean in this test** (same shape as the plan above):

- `desk.metrics.kinds.genuine` = `desk.metrics.genuine`: sessions labelled guest card. `desk.metrics.kinds.stranger` = `desk.metrics.stranger`, and `desk.metrics.impostors`: the stranger card only (no other label exists here). A kind with no session at all is missing from `kinds`; a kind with sessions but none decided has n = 0.
- `not_decided`: `CANCELLED` (cancelled, the robot tab closed or reloaded, or left for 180 s) and `OPEN` (still open at the count).
- `desk.metrics.unlabelled`: sessions with no guest-card or stranger-card label (before the record, card `none` or `mixed`, or no record); in no rate. Before the record they include every kind of play: guest and stranger cards, other and made-up rooms, attempts to talk Hemy into a key.
- `desk.metrics.participants`: card draws, not people; every visit to the start page and every "Give me other cards" is a new draw.
- `desk.n`: decided sessions with a card label. `desk.metrics.window.labelled_outside_window`: 0 by construction (see above).
- `open_answers.metrics.credited`: guest-card open answers (typed or spoken; shadow mode) that Apertus read as the record has them; `impostors_credited`: the same for stranger-card answers.
- Text that `desk_count.py` writes into `desk.json` still describes the desk protocol: `model` says "the real server", the assumptions speak of the desk host's label and of stays checked in at the desk, `build` is the real server's release stamp (the test copy ran the same code), and `source.state` is the temporary copy. Do not quote those strings for this test.

**Quoting.** Rates count decided sessions only, always as k of n with the 95% interval; for a kind with n below 10 say the n first. Never "real guests" or "at our desk"; "event visitors" only if `TESTERS` says so. The report (section 4.3; variables `TESTERS` and `CARDS_FROM` at the top of `technical_report.src.md`), the captain's sheet (point 5 and "Tested on real people?"; `@TESTERS`, `@CARDS_FROM`) and the film's `pitch/video/facts.json` (`people_*`) follow this section.
