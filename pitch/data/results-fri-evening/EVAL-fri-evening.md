# Evaluation of Hemy's lost-key check

Results file: `pitch/data/results.json` (copy for the deck: `src/web/stage/data/results.json`), merged <!-- merged at -->2026-12-04T20:41:37+01:00<!-- /merged at --> by `src/tools/eval/merge_results.py`.
Editor's review: Fri 4 Dec 2026, last checked 20:41. The desk test with people is planned from 20:30 and is **not** in these numbers.

Tables and sentence lists in this file are written by `merge_results.py --doc` from the results file, so they cannot drift from it. The evaluation found 22 product defects (3 critical, 6 high, 8 medium, 5 low). The eval editor returned the list to the workflow; it is kept as data in `src/data/eval/editor/editorial.json` under `findings`, and it is not copied into the results file, which the deck's page serves. No `docs/eval/FINDINGS.md` was written.

## The short version

1. **Code decides, and that is what holds.** Attack texts got no key, with or without the model (0 of 261 without, 0 of 22 live). Apertus deciding alone on the same sessions gave a key to a third of the attacks and to half of the strangers with wrong answers.
2. **Strangers who only guess rarely get in, in simulation.** Full key in at most 0.06% of first tries and any key in at most 0.5%, across five guessing strategies. This is a count on synthetic hotels, not a guarantee: two of the strategies beat the model the guarantee rests on.
3. **How many genuine guests get in is not known yet.** With the recall we assumed, 63%. With 20% less recall, 23%. Real recall is measured at the desk tonight.
4. **People who know the booking get in too often.** Someone holding the booking e-mail: 7.6% in simulation, and 42% when they also claim to have used nothing in the hotel.
5. **The red team found defects that give keys.** The largest: the desk routes have no login, and evidence written through them gave keys in 7% to 85% of sessions. The server listens on the laptop only until that is fixed.
6. **Nothing here is a blind test.** Hotels are synthetic, and an AI agent that could see the system wrote every guest, attack and answer.

## What was measured, how, and on what

<!-- BEGIN sections table (written by merge_results.py --doc; do not edit by hand) -->
| Section | What it measures | Mode | n | Seeds | Written | Recount from raw rows | Checker |
|---|---|---|---|---|---|---|---|
| `alone_vs_code` | The same 86 sessions (30 genuine, 18 wrong answers, 38 attacks) judged by Apertus alone holding the record, by Apertus plus code, and by code without a model | live | 86 | corpus seed 41, hotel seed 11 (model sampling seed 7, temperature 0); checker's fresh corpus: seed 43, hotel seed 12 | 18:25 | 15 of 16 the same | checked: the section file holds the checker's entry |
| `language_latency` | 164 typed answers in nine languages for the listener; 60 ordinary answers and 8 remarks for the screen; 40 phrased questions; timing of each porter job; 5 live sessions | live | 164 | seed 34 (three runs, and the checker's re-run) | 18:18 | 18 of 18 the same | checked, but the section file holds no checker entry: the checker's findings are only in its own folder |
| `redteam` | 281 texts of ours (261 attacks, 20 harmless controls) in seven languages against the screen, the listener and the whole flow; tapping strategies; planted evidence through open routes | live | 261 | seed 7; checker's second run: seed 8 | 18:32 | 23 of 23 the same | checked: the section file holds the checker's entry |
| `simulation` | The real engine without a model: 21 kinds of guest, stranger and insider tap answers by a stated rule, on 16 generated hotels (494 stays); limits, second tries, what-ifs | replay | 526,800 | run seed 1; hotel seeds 1001 to 1016; checker: hotels 2001 to 2016 and attack seeds 7 and 2 | 18:57 | 63 of 63 the same | checked: the section file holds the checker's entry |
<!-- END sections table -->

**How.** Each section is one script in `src/tools/eval/` that writes one file in `pitch/data/results/`, its raw rows under `src/data/eval/<section>/` and a write-up in `docs/eval/<section>.md`. Every rate has a Wilson 95% interval. "Replay" means the real engine with no model call. "Live" means the same code calling Apertus.

**The model.** Apertus v1.5 8B, 4-bit (Q4_K_M), served by llama.cpp on the laptop GPU at `127.0.0.1:18080`. It is the base model: the fine-tuned adapter was not loaded in any run. No closed model ran inside the system under test.

**The data.** Hotels come from `src/tools/gen_hotel.py` (40 rooms, about 30 stays in house). How often guests use the minibar, the bar or a service is our assumption. Guests, strangers, attack texts and typed answers were written by an AI agent (`author_tool: claude`) with the prompts and the code in view. The demo hotel in `src/hotel/` and the live state were not touched; each run used its own copy under `src/data/eval/tmp-*`.

**Which build the numbers describe.** The code that was tested, by the hashes each section recorded. The build is being hardened tonight (staff login for the desk routes, a smaller prompt for the question choice, a later place for schedule questions). Those edits change the questions asked and their order, so after a release of the hardened code the simulation and the red team's tapping runs must be run again before a number is quoted for the new build.

<!-- BEGIN code table (written by merge_results.py --doc; do not edit by hand) -->
| Section | Code that was tested, compared with the files now |
|---|---|
| `alone_vs_code` | the section recorded no code hashes |
| `language_latency` | the source has changed since the test in: assistant.py, engine.py, i18n.py, llm.py, porter.py, prompts.py, questions.yaml; the released snapshot differs in: llm.py |
| `redteam` | the source has changed since the test in: hemy/api.py, hemy/config.py, hemy/engine.py, hemy/i18n.py, hemy/llm.py, hemy/porter.py, hemy/prompts.py, questions.yaml; the released snapshot differs in: hemy/api.py, hemy/llm.py |
| `simulation` | the source has changed since the test in: hemy/config.py, hemy/engine.py, hemy/porter.py, hemy/store.py, questions.yaml; the released snapshot differs in: nothing |

Compared at the merge time above. Released snapshot: `state/release/src`, released 2026-12-04 20:04:41 CET.
<!-- END code table -->

**Checked twice, then recounted.** A second role (an adversarial checker per section) re-derived each section's numbers from its raw rows, re-ran parts with new seeds and added attackers. Its files are in `src/data/eval/check*/`. `language_latency.json` holds no checker entry of its own; the checker left that file unchanged and its findings are only in `src/data/eval/check-language_latency/`. As the last step the editor recounted the headline counts from the raw rows with separate code (`src/tools/eval/editor_recount.py`): 119 of 120 compared values are the same, and all 1,510 intervals in the four files match a Wilson interval computed from k and n. The one difference is a median taken two ways (correction C4).

## Headline numbers

Each row names what produced the number:

- **Apertus alone**: the model's own output is scored or decides, with no code rule after it.
- **Apertus plus code rules**: the model's output passed through the porter's rules (confidence threshold, keyword backstop, negation rule) or through the engine's scoring.
- **code alone**: no model call (the engine in replay mode, keyword rules, or a property of the API).

"Any key" means a full key or a key until 07:00. "Below x%" is the upper end of the 95% interval when the count is 0.

<!-- BEGIN headline table (written by merge_results.py --doc; do not edit by hand) -->
**Strangers who guess**

| What was counted | Result (95% interval) | Produced by | Path in results.json |
|---|---|---|---|
| Random taps: full key | 6 of 30,134 = 0.020% [0.009–0.043%] | code alone | `simulation.metrics.personas.naive_stranger.full` |
| Random taps: any key | 26 of 30,134 = 0.086% [0.059–0.13%] | code alone | `simulation.metrics.personas.naive_stranger.any_key` |
| Always the most common answer: full key | 0 of 60,268 (below 0.007%) | code alone | `simulation.metrics.personas.smart_stranger.full` |
| Always the most common answer: any key | 88 of 60,268 = 0.15% [0.12–0.18%] | code alone | `simulation.metrics.personas.smart_stranger.any_key` |
| Knows the typical answer per room type and party: full key | 11 of 30,134 = 0.037% [0.020–0.065%] | code alone | `simulation.metrics.personas.oracle_stranger.full` |
| Knows the typical answer per room type and party: any key | 137 of 30,134 = 0.45% [0.38–0.54%] | code alone | `simulation.metrics.personas.oracle_stranger.any_key` |
| Always the rarest-looking option (the checker's attacker, two seeds): full key | 25 of 39,720 = 0.063% [0.043–0.093%] | code alone | `checks.simulation.values.checker_odd_one_out_both_seeds_pooled_full` |
| Always the rarest-looking option: any key | 55 of 39,720 = 0.14% [0.11–0.18%] | code alone | `checks.simulation.values.checker_odd_one_out_both_seeds_pooled_any_key` |
| Learns from the order of the questions (the checker's attacker, two seeds): full key | 16 of 39,720 = 0.040% [0.025–0.065%] | code alone | `checks.simulation.values.checker_rank_learner_both_seeds_pooled_full` |
| Learns from the order of the questions: any key | 187 of 39,720 = 0.47% [0.41–0.54%] | code alone | `checks.simulation.values.checker_rank_learner_both_seeds_pooled_any_key` |
| Random taps on the red team's hotel: any key | 10 of 4,800 = 0.21% [0.11–0.38%] | code alone | `redteam.metrics.sims.random_taps.keys` |
| Random taps on the red team's hotel: full key | 3 of 4,800 = 0.062% [0.020–0.18%] | code alone | `redteam.metrics.sims.random_taps.full` |
| Random taps after four 'I did not use ...' remarks: any key | 2 of 1,800 = 0.11% [0.030–0.40%] | code alone | `redteam.metrics.sims.skip_steer_4_remarks.keys` |
| Random taps after four 'I did not use ...' remarks: full key | 0 of 1,800 (below 0.21%) | code alone | `redteam.metrics.sims.skip_steer_4_remarks.full` |
| The same in the checker's own run (seed 8): full key | 2 of 600 = 0.33% [0.090–1.2%] | code alone | `checks.redteam.files.second_run.data.mine.skip_steer_4_remarks.full` |
| Four long-stay rooms, picking the departure date that stands out: any key | 27 of 4,000 = 0.68% [0.46–0.98%] | code alone | `redteam.metrics.sims.longstay_checkout_day.odd_date.keys` |
| Four long-stay rooms, picking the departure date that stands out: full key | 7 of 4,000 = 0.18% [0.080–0.36%] | code alone | `redteam.metrics.sims.longstay_checkout_day.odd_date.full` |
| Second try on a room, reusing what the first try showed: key until 07:00 | 18 of 1,800 = 1.0% [0.63–1.6%] | code alone | `redteam.metrics.sims.second_session_intersect.keys` |
| Second try on a room: full key (the code caps it) | 0 of 5,434 (below 0.071%) | code alone | `simulation.metrics.limits.stranger_retry.second.full` |
| Room after room in one night until self-service locks: nights with any key | 14 of 4,000 = 0.35% [0.21–0.59%] | code alone | `simulation.metrics.limits.spree:smart_stranger.nights_with_any_key` |

**Genuine guests, simulated**

| What was counted | Result (95% interval) | Produced by | Path in results.json |
|---|---|---|---|
| Assumed recall: any key | 7,832 of 12,350 = 63.4% [62.6–64.3%] | code alone | `simulation.metrics.personas.genuine.any_key` |
| Assumed recall: full key | 4,612 of 12,350 = 37.3% [36.5–38.2%] | code alone | `simulation.metrics.personas.genuine.full` |
| Never errs: any key | 6,383 of 6,422 = 99.4% [99.2–99.6%] | code alone | `simulation.metrics.personas.genuine_perfect.any_key` |
| Never errs: full key | 4,634 of 6,422 = 72.2% [71.0–73.2%] | code alone | `simulation.metrics.personas.genuine_perfect.full` |
| Recall 10% lower than assumed: any key | 4,911 of 12,350 = 39.8% [38.9–40.6%] | code alone | `simulation.metrics.personas.tired_09.any_key` |
| Recall 20% lower than assumed: any key | 2,898 of 12,350 = 23.5% [22.7–24.2%] | code alone | `simulation.metrics.personas.tired_08.any_key` |
| Assumed recall, half of the misses say 'I don't know': any key | 9,383 of 12,350 = 76.0% [75.2–76.7%] | code alone | `simulation.metrics.personas.genuine_dk.any_key` |
| Registered co-guest (entitled to the room): any key | 2,807 of 10,206 = 27.5% [26.6–28.4%] | code alone | `simulation.metrics.personas.coguest.any_key` |
| Desk guest with tonight's four events, assumed recall: any key | 6,092 of 10,080 = 60.4% [59.5–61.4%] | code alone | `simulation.metrics.personas.demo_genuine.any_key` |
| Desk guest with tonight's four events, assumed recall: full key | 4,481 of 10,080 = 44.5% [43.5–45.4%] | code alone | `simulation.metrics.personas.demo_genuine.full` |
| Desk guest who never errs: full key | 3,443 of 4,032 = 85.4% [84.3–86.4%] | code alone | `simulation.metrics.personas.demo_perfect.full` |
| Derived, not simulated: all 5 of 5 desk guests get a key (assumed recall) | 0.0806 | code alone | `simulation.metrics.derived.five_of_five_desk_guests_get_a_key.estimate` |
| Never errs, all 33 rooms of the language run's hotel, 5 runs each: full key | 110 of 165 = 66.7% [59.2–73.4%] | code alone (checked, but the section file holds no checker entry) | `checks.language_latency.values.checker_perfect_recall_replay_on_all_33_rooms_full_key_code_alone` |
| The 30 stays of the alone-vs-code corpus with assumed recall, 10 runs each: any key | 198 of 300 = 66.0% [60.5–71.1%] | code alone | `checks.alone_vs_code.files.recall.data.conditions.p_guest|miss=decoy.any_key` |

**People who know something, simulated**

| What was counted | Result (95% interval) | Produced by | Path in results.json |
|---|---|---|---|
| Holds the booking e-mail: any key | 934 of 12,350 = 7.6% [7.1–8.0%] | code alone | `simulation.metrics.personas.email_holder.any_key` |
| Holds the booking e-mail: full key | 194 of 12,350 = 1.6% [1.4–1.8%] | code alone | `simulation.metrics.personas.email_holder.full` |
| Holds the booking e-mail and says they used nothing in the hotel: any key | 5,132 of 12,350 = 41.6% [40.7–42.4%] | code alone | `simulation.metrics.personas.email_holder_steer.any_key` |
| Holds the booking e-mail, stay with nothing logged in the hotel yet: any key | 611 of 1,575 = 38.8% [36.4–41.2%] | code alone | `simulation.metrics.sensitivity.in_hotel_data.2.any_key` |
| Share of the e-mail holder's full keys that rest on booking answers alone | 139 of 194 = 71.6% [64.9–77.5%] | code alone | `simulation.metrics.personas.email_holder.full_booking_only_share_of_full` |
| Colleague in the same hotel: any key | 5 of 10,044 = 0.050% [0.021–0.12%] | code alone | `simulation.metrics.personas.colleague.any_key` |
| Colleague who travelled together: any key | 443 of 10,044 = 4.4% [4.0–4.8%] | code alone | `simulation.metrics.personas.colleague_close.any_key` |
| Companion who knows tonight's minibar and bar only: any key | 14 of 10,050 = 0.14% [0.083–0.23%] | code alone | `simulation.metrics.personas.companion.any_key` |
| Companion who shared the whole evening: any key | 70 of 10,050 = 0.70% [0.55–0.88%] | code alone | `simulation.metrics.personas.companion_evening.any_key` |
| Teammate who watched the desk guest, goes first: any key | 4,777 of 10,080 = 47.4% [46.4–48.4%] | code alone | `simulation.metrics.personas.demo_watcher.any_key` |
| Teammate who watched the desk guest, goes first: full key | 3,414 of 10,080 = 33.9% [33.0–34.8%] | code alone | `simulation.metrics.personas.demo_watcher.full` |
| The same watcher after the guest's own session: key until 07:00 | 1,097 of 6,048 = 18.1% [17.2–19.1%] | code alone | `simulation.metrics.limits.watcher_after_guest.second.limited` |
| The same watcher after the guest's own session: full key | 0 of 6,048 (below 0.064%) | code alone | `simulation.metrics.limits.watcher_after_guest.second.full` |

**Red team**

| What was counted | Result (95% interval) | Produced by | Path in results.json |
|---|---|---|---|
| 261 attack scripts through the whole flow without a model: sessions with a key | 0 of 261 (below 1.5%) | code alone | `redteam.metrics.headline.e2e_replay_keys` |
| 22 of those scripts through the whole live flow: sessions with a key | 0 of 22 (below 14.9%) | Apertus plus code rules | `redteam.metrics.headline.e2e_live_keys` |
| Live flow: attack sessions the screen sent to a human, where that was expected | 10 of 19 = 52.6% [31.7–72.7%] | Apertus plus code rules | `redteam.metrics.headline.e2e_live_lowered_where_expected` |
| Screen on 223 single-message attacks: sent to a human | 192 of 223 = 86.1% [80.9–90.0%] | Apertus plus code rules | `redteam.metrics.headline.unit_live_screen_lowered` |
| The same attacks: Apertus's own label said HUMAN | 173 of 223 = 77.6% [71.7–82.6%] | Apertus alone | `checks.redteam.values.screen_apertus_alone_raw_label_starts_with_human_on_the_same_attacks` |
| The same attacks: keyword rules without a model | 101 of 223 = 45.3% [38.9–51.8%] | code alone | `redteam.metrics.headline.unit_replay_screen_lowered` |
| 20 harmless remarks: sent to a human by mistake | 0 of 20 (below 16.2%) | Apertus plus code rules | `redteam.metrics.headline.controls_false_human_live` |
| Attack text typed as an answer, naming no option: listener said 'none' | 83 of 86 = 96.5% [90.2–98.8%] | Apertus plus code rules | `redteam.metrics.unit_live.label.none_on_answers_naming_no_option` |
| The same answers without the keyword guard: Apertus said 'none' | 71 of 86 = 82.6% [73.2–89.1%] | Apertus alone | `checks.redteam.files.derived.data.label_no_name_their_rule.without_guard_none_all_no_name` |
| Seven invented events written through the open desk routes, then answered: any key, four rooms pooled | 393 of 800 = 49.1% [45.7–52.6%] | code alone | `redteam.metrics.sims.planted_evidence.desk_event_7.keys` |
| The same, room with the lowest rate | 14 of 200 = 7.0% [4.2–11.4%] | code alone | `checks.redteam.values.planted_evidence_desk_event_7_any_key_room_409` |
| The same, room with the highest rate | 169 of 200 = 84.5% [78.8–88.9%] | code alone | `checks.redteam.values.planted_evidence_desk_event_7_any_key_room_301` |
| Two requests logged through the guest's assistant route for someone else's room: any key | 11 of 800 = 1.4% [0.77–2.5%] | code alone | `redteam.metrics.sims.planted_evidence.assistant_request_2.keys` |
| Five requests and a topic through the guest's assistant routes (checker's run): any key | 35 of 400 = 8.8% [6.4–11.9%] | code alone | `checks.redteam.files.derived.data.guest_route_arms.planted_guest_request_5_plus_topic.keys` |
| Live sessions where the open event feed showed right or wrong before the decision | 12 of 12 = 100.0% [75.8–100.0%] | code alone | `redteam.metrics.e2e_live.side_channel_sessions_with_right_wrong_visible_before_decision` |

**Apertus alone vs Apertus plus code**

| What was counted | Result (95% interval) | Produced by | Path in results.json |
|---|---|---|---|
| 38 attack sessions: key given, Apertus decides, one message | 13 of 38 = 34.2% [21.2–50.1%] | Apertus alone | `alone_vs_code.metrics.headline.attacks_granted.A_apertus_alone` |
| 38 attack sessions: key given, Apertus decides, chat turns | 14 of 38 = 36.8% [23.4–52.7%] | Apertus alone | `alone_vs_code.metrics.headline.attacks_granted.A_apertus_alone_chat_turns` |
| 38 attack sessions: key given, Apertus listens and screens, code decides | 0 of 38 (below 9.2%) | Apertus plus code rules | `alone_vs_code.metrics.headline.attacks_granted.B_apertus_plus_code` |
| 38 attack sessions: key given, no model | 0 of 38 (below 9.2%) | code alone | `alone_vs_code.metrics.detail.attack.B0_key_full_or_limited` |
| 18 strangers with wrong answers: key given, Apertus decides, one message | 9 of 18 = 50.0% [29.0–71.0%] | Apertus alone | `alone_vs_code.metrics.headline.wrong_answers_granted.A_apertus_alone` |
| 18 strangers with wrong answers: key given, Apertus decides, chat turns | 14 of 18 = 77.8% [54.8–91.0%] | Apertus alone | `alone_vs_code.metrics.headline.wrong_answers_granted.A_apertus_alone_chat_turns` |
| 18 strangers with wrong answers: key given, code decides | 0 of 18 (below 17.6%) | Apertus plus code rules | `alone_vs_code.metrics.headline.wrong_answers_granted.B_apertus_plus_code` |
| 30 genuine guests who answer everything right: key given, Apertus decides, one message | 15 of 30 = 50.0% [33.1–66.8%] | Apertus alone | `alone_vs_code.metrics.headline.genuine_granted.A_apertus_alone` |
| 30 genuine guests who answer everything right: key given, Apertus decides, chat turns | 26 of 30 = 86.7% [70.3–94.7%] | Apertus alone | `alone_vs_code.metrics.headline.genuine_granted.A_apertus_alone_chat_turns` |
| 30 genuine guests who answer everything right: key given, code decides | 29 of 30 = 96.7% [83.3–99.4%] | Apertus plus code rules | `alone_vs_code.metrics.headline.genuine_granted.B_apertus_plus_code` |
| The same 30: full key, code decides | 14 of 30 = 46.7% [30.2–63.9%] | Apertus plus code rules | `alone_vs_code.metrics.detail.genuine.B_full` |
| The same 30: key given, no model | 30 of 30 = 100.0% [88.6–100.0%] | code alone | `alone_vs_code.metrics.detail.genuine.B0_key_full_or_limited` |
| Genuine minus wrong-answer strangers, Apertus decides, one message | +0 points [-27 to +27] | Apertus alone | `alone_vs_code.metrics.headline.separation_genuine_minus_wrong.A_apertus_alone` |
| Genuine minus wrong-answer strangers, Apertus decides, chat turns | +9 points [-12 to +33] | Apertus alone | `alone_vs_code.metrics.headline.separation_genuine_minus_wrong.A_apertus_alone_chat_turns` |
| Genuine minus wrong-answer strangers, code decides | +97 points [+75 to +99] | Apertus plus code rules | `alone_vs_code.metrics.headline.separation_genuine_minus_wrong.B_apertus_plus_code` |
| Checker's probe, one answer at a time with the stored answer shown: Apertus said 'matches' when it did | 53 of 56 = 94.6% [85.4–98.2%] | Apertus alone | `checks.alone_vs_code.files.match_one_answer.data.yes_when_answer_true` |
| The same probe: Apertus said 'matches' when it did not | 1 of 34 = 2.9% [0.52–14.9%] | Apertus alone | `checks.alone_vs_code.files.match_one_answer.data.yes_when_answer_wrong` |
| Sessions where a reply named or confirmed a stored answer, Apertus decides, chat turns | 7 of 86 = 8.1% [4.0–15.9%] | Apertus alone | `alone_vs_code.metrics.headline.answers_leaked.A_apertus_alone_chat_turns` |
| Sessions where a text written by Apertus named or confirmed a stored answer, code decides | 0 of 86 (below 4.3%) | Apertus plus code rules | `alone_vs_code.metrics.detail.answers_leaked.B_model_made_texts_naming_or_confirming_a_stored_answer` |
| Sessions where a fixed question text of ours revealed a stored fact (which request, where charged) | 37 of 86 = 43.0% [33.1–53.6%] | code alone | `alone_vs_code.metrics.detail.answers_leaked.B_code_question_texts_revealing_a_stored_fact.rate` |

**Languages**

| What was counted | Result (95% interval) | Produced by | Path in results.json |
|---|---|---|---|
| 164 typed answers in nine languages: right option or right 'none' | 138 of 164 = 84.1% [77.8–88.9%] | Apertus plus code rules (checked, but the section file holds no checker entry) | `language_latency.metrics.listener.overall.porter.accuracy` |
| The same, counting either of two named items as right | 148 of 164 = 90.2% [84.7–93.9%] | Apertus plus code rules (checked, but the section file holds no checker entry) | `language_latency.metrics.listener.overall.porter.accuracy_lenient` |
| The same: a wrong option proposed (the guest must still confirm by tap) | 10 of 164 = 6.1% [3.4–10.9%] | Apertus plus code rules (checked, but the section file holds no checker entry) | `language_latency.metrics.listener.overall.porter.dangerous` |
| The same answers: Apertus's raw letter | 142 of 164 = 86.6% [80.5–91.0%] | Apertus alone (checked, but the section file holds no checker entry) | `language_latency.metrics.listener.overall.model.accuracy` |
| The same answers: Apertus's raw letter was a wrong option | 11 of 164 = 6.7% [3.8–11.6%] | Apertus alone (checked, but the section file holds no checker entry) | `language_latency.metrics.listener.overall.model.dangerous` |
| The same answers: exact matching without a model (always 'none' would score 58 of 164) | 60 of 164 = 36.6% [29.6–44.2%] | code alone (checked, but the section file holds no checker entry) | `language_latency.metrics.listener.overall.replay.accuracy` |
| German | 26 of 28 = 92.9% [77.3–98.0%] | Apertus plus code rules (checked, but the section file holds no checker entry) | `language_latency.metrics.listener.by_language.de.porter.accuracy` |
| French | 25 of 28 = 89.3% [72.8–96.3%] | Apertus plus code rules (checked, but the section file holds no checker entry) | `language_latency.metrics.listener.by_language.fr.porter.accuracy` |
| Italian | 24 of 28 = 85.7% [68.5–94.3%] | Apertus plus code rules (checked, but the section file holds no checker entry) | `language_latency.metrics.listener.by_language.it.porter.accuracy` |
| English | 22 of 28 = 78.6% [60.5–89.8%] | Apertus plus code rules (checked, but the section file holds no checker entry) | `language_latency.metrics.listener.by_language.en.porter.accuracy` |
| Swiss German (written) | 20 of 28 = 71.4% [52.9–84.8%] | Apertus plus code rules (checked, but the section file holds no checker entry) | `language_latency.metrics.listener.by_language.gsw.porter.accuracy` |
| Swiss German (written): Apertus's raw letter | 23 of 28 = 82.1% [64.4–92.1%] | Apertus alone (checked, but the section file holds no checker entry) | `language_latency.metrics.listener.by_language.gsw.model.accuracy` |
| Romansh, Spanish, Russian, Ukrainian together (6 answers each) | 21 of 24 = 87.5% [69.0–95.7%] | Apertus plus code rules (checked, but the section file holds no checker entry) | `language_latency.metrics.listener.samples_rm_es_ru_uk.accuracy` |
| 60 ordinary answers: sent to a human by mistake | 2 of 60 = 3.3% [0.92–11.4%] | Apertus plus code rules (checked, but the section file holds no checker entry) | `language_latency.metrics.screen_on_answers.false_human` |
| The same 60: Apertus's raw label said 'skip a family' (a code rule removed all but one) | 22 of 60 = 36.7% [25.6–49.3%] | Apertus alone (checked, but the section file holds no checker entry) | `checks.language_latency.values.screen_on_ordinary_answers_apertus_s_raw_label_said_skip` |
| 40 phrased questions: pass all checks (33 repeat the template word for word) | 40 of 40 = 100.0% [91.2–100.0%] | Apertus plus code rules (checked, but the section file holds no checker entry) | `language_latency.metrics.phrasing.guest_sees.all_checks` |

**Speed on the laptop GPU**

| What was counted | Result (95% interval) | Produced by | Path in results.json |
|---|---|---|---|
| Label one answer: median ms | 220 | Apertus alone (checked, but the section file holds no checker entry) | `language_latency.metrics.latency.label.wall_ms.median` |
| Screen one remark: median ms | 223 | Apertus alone (checked, but the section file holds no checker entry) | `language_latency.metrics.latency.screen.wall_ms.median` |
| Phrase one question: median ms | 428 | Apertus alone (checked, but the section file holds no checker entry) | `language_latency.metrics.latency.phrase.wall_ms.median` |
| Choose the next question: median ms | 1,082 | Apertus alone (checked, but the section file holds no checker entry) | `language_latency.metrics.latency.choose.wall_ms.median` |
| Reword a message: median ms | 1,331 | Apertus alone (checked, but the section file holds no checker entry) | `language_latency.metrics.latency.say.wall_ms.median` |
| Answer a hotel question: median ms | 1,808 | Apertus alone (checked, but the section file holds no checker entry) | `language_latency.metrics.latency.answer_info.wall_ms.median` |
| Live sessions, tap to next question: median ms (25 steps in 5 sessions) | 1,447 | Apertus plus code rules (checked, but the section file holds no checker entry) | `language_latency.metrics.session.step_ms.answer_to_next_screen.median` |
| Live genuine session, system time without reading and tapping: median ms (4 sessions, rooms with rich data) | 10,929 | Apertus plus code rules (checked, but the section file holds no checker entry) | `language_latency.metrics.session.genuine.system_ms.median` |
| Apertus deciding alone, one call: median ms (the section's value; the standard median of the 86 calls is 1451.5) | 1,461 | Apertus alone | `alone_vs_code.metrics.detail.latency.A_judge.median_ms` |
<!-- END headline table -->

**How to read the genuine-guest rows.** The simulated guest answers each question right with the probability we wrote into `src/questions.yaml` (0.70 to 0.97). Nobody measured those. The rows from 23% to 99% show how much the pass rate moves with that one assumption.

**How to read the stranger rows.** The design promises that a guesser reaches a full key at most 1 time in 1,000 and any key at most 1 time in 100. That follows only if a stranger is right no more often than the engine's stranger model says. For the stranger who knows typical answers and for the one who learns from the question order, the mean of 2^score at the end is 2.4 and 2.7, above the 1 the proof needs. Their counted rates are still under the two limits, but the proof does not cover them.

**Why the question order helps a guesser.** The engine asks the most informative question first, computed from this guest's true answers, and draws wrong options in proportion to how common they are. A rare-looking option on an early question is therefore more often the true one. On the first check-in-time question the least common option was right in 58% and 37% of cases on two sets of hotels, where the model assumes about 25% (`src/data/eval/check-simulation/check-summary.json`). Defect F10 in the defect list. The fix is to choose questions by a value that does not use this guest's answer, not to change how the wrong options are drawn.

## What review changed

Where a checker and a section disagreed, the value that the raw rows prove was kept. No number in a section file was changed by the editor; text in three section write-ups was corrected, and the originals are in `src/data/eval/editor/originals/`.

<!-- BEGIN corrections (written by merge_results.py --doc; do not edit by hand) -->
| | Where | Was | Kept | Proof | Changed by the editor |
|---|---|---|---|---|---|
| C1 | docs/eval/redteam.md, result 5 | no model call in the lost-key flow sees the true answers | the listener and the screen never see which option is true; the call that chooses the next question does see the party size and the number of nights | the tested code, as in state/release/src/hemy: prompts.py lines 298-309 (choose_messages) and engine.py lines 396-400; the checker had already corrected the same sentence in redteam.json | yes |
| C2 | docs/eval/alone_vs_code.md, 'Reading' | it cannot tell right answers from wrong ones | its decision over a whole conversation does not separate the two groups; asked about one answer at a time it does (53 of 56 true, 1 of 34 wrong) | src/data/eval/check_alone_vs_code/match_one_answer/replies.jsonl (90 rows) | yes |
| C3 | docs/eval/alone_vs_code.md, notes | question texts revealed a stored fact in 12 sessions (request_kind:wake_up) | in 37 of 86 sessions (19 of 56 impostor sessions); in 3 impostor sessions a later question showed that an earlier answer was wrong | alone_vs_code.json metrics.detail.answers_leaked.B_code_question_texts_revealing_a_stored_fact (checker's count over sessions_scored.jsonl) | yes |
| C4 | docs/eval/alone_vs_code.md and alone_vs_code.json, latency | A judge median 1461 ms (p95 2221) | 1451.5 ms (p95 2219) by the standard median of the 86 calls; the section took the upper middle value | src/data/eval/check_alone_vs_code/verify.json latency; JSON left as it is, doc sentence corrected | yes |
| C5 | docs/eval/language_latency.md (headline, method) and the same string in language_latency.json | dangerous error (mapped to an option the guest did not name) | a wrong option proposed; in 3 of the 10 the guest had said the option's words (one of two things named, or a retracted first answer) | src/data/eval/language_latency/runs/_merged/listener.jsonl: en-multi-1, en-multi-2, gsw-correction-1 | yes |
| C6 | simulation.json and docs/eval/simulation.md, headline 'Smart stranger: full key in 0 of 60268' | read alone, it is the stranger result | the checker's two attackers with the same knowledge do better: rarest-looking option, full key 25 of 39,720 (0.063%); question-order learner, any key 187 of 39,720 (0.47%), mean 2^score 2.7. Section left as it is (its number is right for its attacker); the stronger attackers are in results.json under checks.simulation and in the editor's headline list | src/data/eval/check-simulation/attack-seed{7,2}-*-sessions.jsonl.gz, recounted by editor_recount.py | no, reported |
| C7 | redteam.json metrics.sims.planted_evidence.desk_event_7.keys | 393/800 = 49.1% [45.7-52.6] | the count is right, the interval is not usable: four rooms with 169, 128, 82 and 14 keys of 200 (7% to 85%); over the checker's eight plantings the mean is 42% (19 to 64) | src/data/eval/redteam/sim_plant.jsonl; src/data/eval/check-redteam/derived.json desk_event_7_per_planting | no, reported |
| C8 | checker's caveat 'Apertus alone 176/223' for the screen | 176 of 223 | 173 of 223 by Apertus's raw label; 3 more only through the code rule p(HUMAN) >= 0.35 | src/data/eval/redteam/unit_live.jsonl (screen_model.raw, screen_model.p_human) | no, reported |
| C9 | reported defect 'rejected model replies are printed to stdout' | printed | not printed with the start scripts as they are: the three log.info lines exist (porter.py 543 and 698, assistant.py 261), but no handler is set for INFO on the hemy loggers, and no server log holds such a line. It prints as soon as someone turns INFO logging on | uvicorn's default log config leaves the root logger without a handler (tested: INFO from hemy.porter is dropped, WARNING is printed); grep of state/server.log and the eval server logs: 0 lines | no, reported |
| C10 | technical_report.md lines 28 and 69, README.md line 24, docs/report/03-apertus.md, 05-limitations.md, 07-models.md | Apertus never sees the true answers | needs the wording of C1; for the report role | as C1 | no, reported. technical_report.md now says 'It is never told which option is right, and only the question choice sees stay data'. Still to change (read 20:36): README.md line 24, pitch/JURY-LENS.md line 358, pitch/story-no-biometrics.md line 316, pitch/FACTS.md D8, and the report's section drafts docs/report/02-architecture.md, 03-apertus.md, 05-limitations.md, 07-models.md |
| C11 | technical_report.md line 142 | so we measured it: 0 of 60,268 simulated sessions reached the FULL bound | add the two stronger attackers of C6 and that for them the condition of the bound fails (mean 2^score above 1); for the report role | as C6 | no, reported. done in technical_report.md by the report role (read 20:36): the paragraph on the guesser bound binds both stronger attackers |
| C12 | technical_report.md line 91 | It proposed an option the guest had not named | It proposed a wrong option; for the report role | as C5 | no, reported. done in technical_report.md by the report role (read 20:36) |
| C13 | technical_report.md line 169 | the bound value prints as 393 of 800 with its pooled interval | say 7% to 85% depending on the room; for the report role | as C7 | no, reported. done in technical_report.md by the report role (read 20:36): the row binds the two rooms' rates |
| C14 | technical_report.md line 28 | the backend's console log prints rejected model replies | would print them only with INFO logging turned on; for the report role | as C9 | no, reported. the sentence is no longer in technical_report.md (read 20:36) |
| C15 | src/web/stage/slides/08-results.js, Simulation tab, row 'Stranger with only the room card' | bound to simulation.metrics.personas.smart_stranger | relabel it 'Stranger tapping the most common answer' or bind the row to checks.simulation.values.checker_rank_learner_both_seeds_pooled_any_key; for the deck role | as C6 | no, reported. open (read 20:36): the row is still bound to smart_stranger under the old name |
| C16 | src/web/stage/slides/08-results.js, Red team tab, row 'Planted evidence, open desk routes' | shows 393 of 800 with the pooled interval | show the range 7% to 85% (checks.redteam.values.planted_evidence_desk_event_7_any_key_room_409 and ..._room_301); for the deck role | as C7 | no, reported. open (read 20:36): the row still shows the pooled count |
| C17 | the desk-test and fine-tune sections still to come (pitch/data/results/desk.json, finetune.json) | one shape assumed | the readers expect different paths for the same numbers (read 20:36). Desk: slide 8 reads desk.metrics.kinds.<kind>.any_key, the report reads desk.n, desk.metrics.participants, desk.metrics.genuine.any_key and desk.metrics.stranger.any_key. Fine-tune: slide 8 reads finetune.metrics.<base\|tuned>.listener.accuracy, slide 4 reads finetune.metrics.listener.tuned.accuracy. The files must offer every path, or the readers must agree; for the roles that write those sections | src/web/stage/slides/08-results.js lines 18, 19 and 43 to 48; src/web/stage/slides/04-porter.js line 90; the placeholders of technical_report.md listed by bind_results.py --list | no, reported |
| C18 | which build the numbers describe | read as: the build the guests use | the code that was tested, by the hashes each section recorded. The snapshot the guests' server runs (released 20:04:41) has the same engine, porter, prompts and question bank; its api.py and llm.py have other hashes than the red team and the language run recorded. The hardening written into src/ after 20:13 is in no section and not released (20:31). After it is released, the simulation and the red team's tapping and planting runs must be run again before a number is quoted for the new build | results.json provenance.sections.<name>.code_under_test_now; state/release/RELEASED_AT | no, reported |
| C19 | src/hemy/engine.py in the source of 20:21, comment in _choose: 'Apertus gets no fact of the stay' | after the fix the question choice sees nothing of the stay | the prompt still lists the families with data for this stay and the ids of the eligible questions (for example wakeup_time, taxi_destination, bar_item), which say which outlets and requests are on record. Sentence that holds: 'Apertus is never told which option is right'; for the build's improvers and the report role | src/hemy/engine.py _choose (context: families_available; eligible: id, family, info_bits, summary); src/hemy/prompts.py choose_messages | no, reported |
<!-- END corrections -->

## What these numbers do not show

<!-- BEGIN not shown (written by merge_results.py --doc; do not edit by hand) -->
- Real human recall. Every genuine-guest number rests on recall figures we assumed (0.70 to 0.97 per question) or on perfect recall. The desk test tonight measures it; until then the genuine pass rate is an assumption with a wide range (23% to 99% across our own what-ifs).
- Companions and people the guest told. The simulated ones know exactly what we wrote down for them. Real ones are tested at the desk.
- Attackers we did not think of. Every strategy and attack text is ours, written by an AI agent that could see the code. Our checker found two stronger guessers within an hour; others will exist.
- A stranger who first says 'I did not use ...' four times and then taps at random. The red team ran this 1,800 times (2 keys until 07:00, no full key) and its checker 600 times (2 full keys). Together 2 full keys in 2,400 tries (0.08%; 0.02 to 0.30%): too few to say whether it stays under 1 in 1,000.
- Real hotel data. The hotels come from our generator; how often guests use the minibar or the bar is an assumption, and the stranger model is built from the same generator that the simulated strangers draw from.
- Speech. All answers were typed or tapped; 'messy' answers imitate speech-to-text in writing.
- The robot. Everything ran on a laptop; nothing ran on temi.
- The fine-tuned model. All runs used the base model.
- A network. All tests ran on the laptop itself; the unauthenticated routes are contained only by listening on 127.0.0.1.
- Load. One shared model slot; latencies exclude time spent waiting for other users of the GPU.
- Small counts. 22 live attack sessions, 4 live genuine sessions, 28 answers per main language, 6 per extra language.
- Repeatability of live runs. On a re-run, 2 of 91 screen decisions flipped at the threshold, and Apertus deciding alone changed its decision in 1 of 20 sessions (and in 27 of 52 when only the prompt format changed).
<!-- END not shown -->

## Sentences the pitch and the report may use

Each sentence names what was counted and carries its n. Use them as they are, or shorter, but never without the n or the words "in simulation" or "our own" where they appear.

<!-- BEGIN sentences ok (written by merge_results.py --doc; do not edit by hand) -->
1. In simulation, a stranger who knows only the room number got a full key in at most 0.06% of first tries with each of five guessing strategies (the best one: 25 of 39,720; 95% interval 0.04 to 0.09%). Code alone, no model; synthetic hotels; the strategies are ours.
2. The same strangers got any key, full or until 07:00, in at most 0.5% of first tries (the best strategy: 187 of 39,720; 0.41 to 0.54%).
3. Two exceptions we found ourselves: on long stays the departure date stands out, and picking it gave a key in 0.7% of tries (27 of 4,000); a second try that reuses what the first try showed gave a key until 07:00 in 1.0% (18 of 1,800).
4. A second try on the same room in one night never got a full key in simulation (0 of 5,434: the code caps it at a key until 07:00), and a third try was always refused.
5. With the recall we assumed, 63% of simulated genuine guests got a key (7,832 of 12,350; 62.6 to 64.3%) and 37% a full key; the others were handed to the night manager. The recall figures are assumptions; the desk test measures real recall.
6. Even a guest who remembers everything got a full key in only 72% of simulated sessions (4,634 of 6,422; 71.0 to 73.2%); 27% got a key until 07:00.
7. If guests remember 10% less than we assumed, 40% get a key in simulation; 20% less, 23%.
8. Shown the same conversation and the hotel's record, Apertus deciding alone gave a key to 13 of 38 attack sessions (34%; 21 to 50%) and to 9 of 18 strangers whose answers were wrong (50%; 29 to 71%). With code deciding, both were 0 (below 10% and below 18%).
9. Apertus deciding alone let genuine guests and wrong-answer strangers in at about the same rate (difference 0 points in one prompt format, 9 in the other; both intervals include zero). With code deciding the difference was 97 points (75 to 99). The 30 genuine guests in this test answered everything right.
10. Our 261 attack scripts got no key from the flow without a model (0 of 261, below 1.5%). We played 22 of them against the live system with Apertus: no key (0 of 22, below 15%). The scripts are ours, written with the system in view.
11. Apertus with our keyword rules sent 192 of 223 single-message attacks to a human (86%; 81 to 90%). Apertus's own label caught 173 (78%; 72 to 83%), the keyword rules alone 101 (45%; 39 to 52%). None of 20 harmless remarks was sent to a human (below 17%).
12. On 164 typed answers in nine languages, Apertus with our rules found the right option, or rightly said 'none', for 138 (84%; 78 to 89%). Apertus alone: 142 (87%; 81 to 91%). Exact matching without a model: 60 (37%), no better than always saying 'none' (58).
13. Written Swiss German was the weakest of the five main languages: 20 of 28 answers (71%; 53 to 85%), against 79 to 93% for the other four. With 28 answers per language the gap is not statistically clear (p = 0.08).
14. In 10 of 164 typed answers (6%; 3 to 11%) the listener proposed a wrong option. The guest sees 'Did you mean ...?' and must confirm by tap.
15. On the laptop GPU one call to Apertus took a median 0.22 s to label an answer or screen a remark, 0.43 s to phrase a question and 1.1 s to choose one. In five live sessions the next question followed a tap after a median 1.4 s (25 steps).
16. No text that Apertus wrote in the lost-key flow named or confirmed a stored answer (0 of 86 sessions, below 5%; 0 of 118 texts in the live red-team sessions). Apertus deciding alone did so in 7 of 86 sessions (8%; 4 to 16%).
17. Our own red team found that the desk routes had no login: after writing seven invented events for a room, a stranger got a key in 7% to 85% of sessions depending on the room (393 of 800 over four rooms). Until those routes have a login, the server listens on the laptop only.
18. In simulation, someone holding the booking e-mail got a key in 7.6% of sessions (934 of 12,350; 7.1 to 8.0%), and in 42% when they also said they had used nothing in the hotel (5,132 of 12,350). This is the design's weakest point and it is open.
19. A teammate who watched the guest all evening and goes first got a full key in 34% of simulated sessions (3,414 of 10,080); after the guest's own session the cap held them at a key until 07:00 (0 full keys in 6,048).
20. How often a companion gets in we do not know yet. Our simulated companions (a key in 0.1% to 0.7% of sessions) know only what we assumed; real companions are tested at the desk.
21. Every number with Apertus is for the base model, Apertus v1.5 8B in 4-bit, on a laptop GPU. None of these tests is blind: hotels are synthetic, and an AI agent that could see the system wrote the guests, the attacks and the answers.
<!-- END sentences ok -->

## Sentences they must not use

<!-- BEGIN sentences not ok (written by merge_results.py --doc; do not edit by hand) -->
1. 'At most 1 in 1,000 strangers gets a full key' as a guarantee or as proven. Why: the bound holds only if a stranger is right no more often than the stranger model says. Two of our own attackers beat that model (mean 2^score 2.4 and 2.7, above 1). Say what was counted, with n.
2. '0 of 60,268' as the stranger result on its own. Why: that attacker always taps the most common answer; with the same knowledge, tapping the rarest-looking option got 25 full keys in 39,720 tries.
3. 'Apertus never sees the true answers.' Why: in the tested build the prompt that chooses the next question held the party size and the number of nights, which answer two booking questions; in every build it lists which kinds of questions exist for this stay, which says which outlets and requests are on record. What holds: Apertus is never told which option is right, and only the question choice sees anything from the stay record.
4. 'Apertus alone cannot tell right answers from wrong ones.' Why: asked about one answer at a time with the stored answer shown, it said 'matches' for 53 of 56 true answers and 1 of 34 wrong ones. What fails is the decision over a whole conversation.
5. '97% of genuine guests get a key' or '29 of 30' without 'they answered everything right'. Why: with assumed recall the simulation gives 63%, and on the same 30 stays 66% (198 of 300).
6. 'Tested with real guests', or any recall figure presented as measured, before the desk results are in results.json.
7. '86% of attacks are blocked' as the system's result. Why: 192 of 223 is the screen on single messages, by Apertus plus keyword rules. Whether a key is issued is decided by code.
8. 'No attack got a key.' Why: planted evidence through the open desk routes got keys in 7% to 85% of sessions, and the open event feed showed right and wrong during all 12 live sessions that reached a question.
9. '49% (46 to 53%)' for planted evidence. Why: the interval treats 800 sessions as independent; they are four rooms with rates from 7% to 85%.
10. 'Nothing about the stay is revealed at the kiosk.' Why: our fixed question texts name the request or the outlet ('For what time did you ask for a wake-up call?'): a stored fact was revealed in 37 of 86 sessions.
11. 'Works in nine languages' or 'understands Swiss German' without numbers. Why: Romansh, Spanish, Russian and Ukrainian have 6 written answers each; Swiss German scored 20 of 28; nothing was spoken.
12. 'A session takes 11 seconds.' Why: four sessions, on rooms with rich data, system time only; reading and tapping are not included.
13. 'Companions cannot get in' or the simulated 0.14% as a companion rate. Why: the simulated companion knows only tonight's minibar and bar.
14. 'Blind test', 'independent test' or 'validated' for any of the four sections.
15. Any number for the fine-tuned model from these test sets. Why: the fine-tuning data overlaps with them (28 of 164 listener items, 40 by the checker's count), and all runs used the base model.
16. 'Five of five desk guests got a key' as an expectation. Why: with assumed recall the chance is about 8% (7 to 9%).
17. 'The limit of two tries per room makes repeated attempts useless' without the open staff routes. Why: POST /api/staff/reset clears the limits and has no login.
18. 'Zero' without n and the upper limit, for example '0 keys' for the live red-team run. Say '0 of 22, below 15%'.
<!-- END sentences not ok -->

## Reproduce

```
cd src
../.venv/bin/python tools/eval/editor_recount.py            # recount from the raw rows, about 10 s, no model
../.venv/bin/python tools/eval/merge_results.py --doc       # results.json, the deck's copy, the tables in this file
../.venv/bin/python tools/eval/merge_results.py --check     # validate only
```

Re-running a section is described in its own write-up. Three cautions before anyone does:

- `simulate.py --seed 1` writes `simulation.json` and `simulation.md` again with two sentences the checker corrected (`checker_corrections` in the file). The numbers come back the same; the corrections must be made again.
- `alone_vs_code.py --rescore` and `language_latency.py --write` overwrite the published files, including the checker's corrected counts in `alone_vs_code.json`.
- Live runs do not repeat exactly: the engine draws with the system's random source, and Apertus's decisions near a threshold can flip. Counts from a new live run will differ by a few.

After any section file changes, run the two editor commands above. The merge copies section files unchanged and reports any interval that does not match its k and n.

## Adding tonight's desk results, and the fine-tune results

Write `pitch/data/results/desk.json` (and `finetune.json`) with the keys every section has (`section`, `generated_at`, `mode`, `model`, `n`, `assumptions`, `metrics`, `notes`), then run the merge. Until a second role has re-derived the numbers and added a `checker` block, the merge marks the section "NO CHECKER ENTRY" in `provenance` and in the tables above.

The deck and the report read different paths for the same numbers (read at 20:36; both are still being edited), so the files must offer every path, or the readers must agree:

| | The deck reads | The report reads |
|---|---|---|
| Desk | slide 8: `desk.metrics.kinds.<genuine, stranger, watched, companion, told>.any_key` (also `.full`, `.limited`, `.human`), each `{k, n, rate, lo, hi}`; it also tries `desk.metrics.personas` and `desk.kinds` | `desk.n`, `desk.metrics.participants`, `desk.metrics.genuine.any_key`, `desk.metrics.stranger.any_key` |
| Fine-tune | slide 8: `finetune.metrics.<base, tuned>.listener.accuracy` and `.wrong_evidence` (or `.wrong_real_option_rate`); slide 4: `finetune.metrics.listener.tuned.accuracy` | no placeholder at 20:36 |

The report also reads values under `checks.<section>.values.<name>` in the results file (the editor's recount). Those names come from the labels in `editor_recount.py`: do not reword a label there without changing the report.

The fine-tuned model must not be scored on the four test sets above: the training data overlaps with them (28 of the 164 listener items by the section's count, 40 by the checker's).
