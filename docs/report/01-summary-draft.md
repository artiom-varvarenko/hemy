<!-- Draft for technical_report.md, section 1 (Summary), about 120 words. Writer: data-method (hemy-report-v1), Fri 4 Dec 2026, written about 18:20 CET.
     src/tools/report/bind_results.py fills the placeholders from pitch/data/results.json. Print "rate" values as percentages.
     If the desk results never arrive, drop the last sentence (the one starting "At the live desk") rather than printing "pending". -->


> **Superseded working draft (Fri 4 Dec 2026, about 18:20 CET).** `technical_report.md` was assembled from this file and then rewritten. This draft is older than the evaluation results, the checkers' recounts and the evening's hardening pass, and it is kept only as a record of the work. Where the two differ, `technical_report.md` is right. Placeholders of the form `{{results:…}}` in this file are not filled. Known differences: the prototype ran in a laptop browser, not on the robot; the results in the report are given with their limits (section 1 there).

## 1. Summary

Hemy is a lost-key check built for a hotel robot (the prototype ran in a laptop browser, not on the robot). It lets a guest locked out at night back in without a key, phone or photo. It asks up to six questions about the guest's own stay (minibar, bar, requests, booking), answered by tapping.

Apertus v1.5 8B chooses and phrases each question, maps typed answers to an option without being told which one is true, and screens remarks. It never decides. A remark that it reads as "this does not apply to me" makes code skip that kind of question, which can steer the questions (report, section 5).

Code weighs each answer by its rarity among the hotel's current stays. A sequential test ends in a key until check-out, a key until 07:00, or a hand-over to the night manager.

Genuine guests got a key in {{results:simulation.metrics.personas.genuine.any_key.rate}} of simulated sessions, and strangers tapping the most common answers in {{results:simulation.metrics.personas.smart_stranger.any_key.rate}}. At the live desk, {{results:desk.metrics.genuine.any_key.rate}} of genuine and {{results:desk.metrics.stranger.any_key.rate}} of stranger attempts got a key.
