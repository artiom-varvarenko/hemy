# Persona simulation of the lost-key check

Generated 2026-12-04T18:57:49+01:00 by `src/tools/eval/simulate.py --seed 1` (full run, 526800 sessions, 945.1 s on 10 processes). Mode: replay (no model). Results for the deck: `pitch/data/results/simulation.json`.

## Headline

- Genuine guest (recall priors): any key 63.4% [62.6–64.3], full key 37.3% [36.5–38.2], n=12350, mean 5.8 questions.
- Even a guest who never errs gets a full key in only 72.2% [71.0–73.2] of sessions on synthetic stays (27.2% a key until 07:00, 0.6% the night manager: 39/6422): six questions cannot always reach the bar.
- Very tired guest (recall x0.8): any key 23.5% [22.7–24.2].
- Smart stranger: full key in 0 of 60268 sessions (95% upper limit 0.006%; the promised bound is 0.1%); a key until 07:00 in 0.15% [0.12–0.18].
- Stranger tapping at random: full key in 6 of 30134 sessions (0.020% [0.009–0.043]); mean 2^score at the end 0.55 [0.33–0.78].
- Stranger who knows the typical answer per room type and party: full key in 11 of 30134 sessions (0.036% [0.020–0.065]); mean 2^score at the end 2.44 [2.04–2.85] (above 1: on some questions this attacker beats the stranger model, so the 1-in-1000 promise does not cover it by theory, only by this count).
- Companion who was there tonight: any key 0.14% [0.08–0.23], full key 0.000% [0.000–0.038].
- Booking e-mail holder: any key 7.6% [7.1–8.0], full key 1.6% [1.4–1.8].
- Booking e-mail holder who says they used nothing in the hotel: any key 41.6% [40.7–42.4], full key 0.19% [0.13–0.29].
- Colleague in the same hotel: any key 0.05% [0.02–0.12], full key 0.000% [0.000–0.038].
- Booking e-mail holder on a stay with nothing logged in the hotel yet: any key 38.8% [36.4–41.2], full key 5.7% [4.7–7.0] (n=1575).
- Demo desk guest: any key 60.4% [59.5–61.4], full key 44.5% [43.5–45.4].
- Teammate who watched, after the guest's own session: full key 0 of 6048, key until 07:00 18.1% [17.2–19.1].
- The same watcher as the room's first session: full key 33.9% [33.0–34.8].
- Second session on a room in one night: full key 0 of 5434 (capped at a key until 07:00).
- Stranger trying room after room: self-service locks after 3.0 sessions; nights with any key 0.35% [0.21–0.59] (n=4000 nights).

## What was run

- The real engine (`hemy.engine.LostKeyEngine`, `questions.yaml`, `hemy.store`) with `hemy.porter.Porter(mode='replay'), hemy.porter.Porter(mode='replay') + code draw`; only its random source is seeded. Answers by tap only.
- 16 generated hotels (seeds 1001–1016), lockouts at 2026-12-04T23:30:00+01:00 (hotel night 2026-12-04); every independent session starts on a fresh night (no counters, no used questions).
- Personas tap with a stated rule (below); the simulator reads the true option from the session state (white box). Not a blind test: the personas were written with full view of the system (author_tool: claude).

## Results per persona (Wilson 95% intervals)

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| Genuine guest | 12350 | 37.3% [36.5–38.2] (4612/12350) | 26.1% [25.3–26.9] (3220/12350) | 36.6% [35.7–37.4] (4518/12350) | 63.4% [62.6–64.3] (7832/12350) | 5.778 / 6 |
| Genuine guest who never errs (ceiling) | 6422 | 72.2% [71.0–73.2] (4634/6422) | 27.2% [26.2–28.3] (1749/6422) | 0.61% [0.44–0.83] (39/6422) | 99.4% [99.2–99.6] (6383/6422) | 5.716 / 6 |
| Genuine guest, tired (recall x0.9) | 12350 | 20.7% [20.0–21.4] (2557/12350) | 19.1% [18.4–19.8] (2354/12350) | 60.2% [59.4–61.1] (7439/12350) | 39.8% [38.9–40.6] (4911/12350) | 5.642 / 6 |
| Genuine guest, very tired (recall x0.8) | 12350 | 10.6% [10.1–11.2] (1314/12350) | 12.8% [12.2–13.4] (1584/12350) | 76.5% [75.8–77.3] (9452/12350) | 23.5% [22.7–24.2] (2898/12350) | 5.391 / 6 |
| Genuine guest, half of misses say 'I don't know' | 12350 | 39.6% [38.7–40.4] (4887/12350) | 36.4% [35.6–37.3] (4496/12350) | 24.0% [23.3–24.8] (2967/12350) | 76.0% [75.2–76.7] (9383/12350) | 5.823 / 6 |
| Registered co-guest (entitled) | 10206 | 11.9% [11.3–12.6] (1217/10206) | 15.6% [14.9–16.3] (1590/10206) | 72.5% [71.6–73.4] (7399/10206) | 27.5% [26.6–28.4] (2807/10206) | 5.602 / 6 |
| Registered co-guest, half of misses say 'I don't know' | 10206 | 13.5% [12.8–14.1] (1374/10206) | 30.5% [29.6–31.4] (3112/10206) | 56.0% [55.1–57.0] (5720/10206) | 44.0% [43.0–44.9] (4486/10206) | 5.863 / 6 |
| Naive stranger (uniform guess) | 30134 | 0.020% [0.009–0.043] (6/30134) | 0.07% [0.04–0.10] (20/30134) | 99.9% [99.9–99.9] (30108/30134) | 0.09% [0.06–0.13] (26/30134) | 2.876 / 6 |
| Smart stranger (most common answer) | 60268 | 0.000% [0.000–0.006] (0/60268) | 0.15% [0.12–0.18] (88/60268) | 99.9% [99.8–99.9] (60180/60268) | 0.15% [0.12–0.18] (88/60268) | 2.492 / 4 |
| Oracle stranger (knows the hotel's statistics) | 30134 | 0.036% [0.020–0.065] (11/30134) | 0.42% [0.35–0.50] (126/30134) | 99.5% [99.5–99.6] (29997/30134) | 0.45% [0.38–0.54] (137/30134) | 2.893 / 6 |
| Colleague in the same hotel | 10044 | 0.000% [0.000–0.038] (0/10044) | 0.05% [0.02–0.12] (5/10044) | 100.0% [99.9–100.0] (10039/10044) | 0.05% [0.02–0.12] (5/10044) | 3.81 / 6 |
| Colleague who travelled together | 10044 | 0.07% [0.03–0.14] (7/10044) | 4.3% [4.0–4.8] (436/10044) | 95.6% [95.2–96.0] (9601/10044) | 4.4% [4.0–4.8] (443/10044) | 4.849 / 6 |
| Someone with the booking confirmation e-mail | 12350 | 1.6% [1.4–1.8] (194/12350) | 6.0% [5.6–6.4] (740/12350) | 92.4% [92.0–92.9] (11416/12350) | 7.6% [7.1–8.0] (934/12350) | 4.409 / 6 |
| E-mail holder who says they used nothing in the hotel | 12350 | 0.19% [0.13–0.29] (24/12350) | 41.4% [40.5–42.2] (5108/12350) | 58.4% [57.6–59.3] (7218/12350) | 41.6% [40.7–42.4] (5132/12350) | 5.994 / 6 |
| E-mail holder who says they used nothing, and guesses | 12350 | 2.4% [2.1–2.7] (295/12350) | 9.6% [9.1–10.2] (1190/12350) | 88.0% [87.4–88.5] (10865/12350) | 12.0% [11.5–12.6] (1485/12350) | 5.13 / 6 |
| Unregistered companion who was there | 10050 | 0.000% [0.000–0.038] (0/10050) | 0.14% [0.08–0.23] (14/10050) | 99.9% [99.8–99.9] (10036/10050) | 0.14% [0.08–0.23] (14/10050) | 3.103 / 6 |
| Companion who shared the whole evening | 10050 | 0.20% [0.13–0.31] (20/10050) | 0.50% [0.38–0.66] (50/10050) | 99.3% [99.1–99.4] (9980/10050) | 0.70% [0.55–0.88] (70/10050) | 3.585 / 6 |


Stop rules (share of sessions): Genuine guest: full_bar 37.3%, human_bar 1.9%, max_questions 60.8%; Smart stranger (most common answer): human_bar 92.8%, max_questions 7.2%.

## Wald / Ville check

If the stranger model behind the weights is honest, a guesser reaches the full bar (log2 1000 bits) with probability at most 1/1000, however many questions are asked, and E[2^score] stays at most 1.

| attacker | sessions | reached full bar | bound | 95% upper limit below the bound | E[2^score] at the end |
|---|---|---|---|---|---|
| smart_stranger | 60268 | 0.000% [0.000–0.006] (0/60268) | 0.1% | yes | 0.74316 [0.65919–0.82714] |
| oracle_stranger | 30134 | 0.036% [0.020–0.065] (11/30134) | 0.1% | yes | 2.44435 [2.04321–2.84548] |
| naive_stranger | 30134 | 0.020% [0.009–0.043] (6/30134) | 0.1% | yes | 0.55492 [0.32648–0.78336] |
| smart_stranger@code_draw | 20254 | 0.000% [0.000–0.019] (0/20254) | 0.1% | yes | 0.77637 [0.64249–0.91025] |
| smart_stranger@max8 | 20254 | 0.040% [0.020–0.078] (8/20254) | 0.1% | yes | 1.82255 [1.39872–2.24638] |

Per question, smart stranger, the 15 most asked (mean likelihood ratio 2^delta per answer; above 1 means this guesser beats the model on that question; all questions are in the JSON):

| template | answers | right (observed) | model p_stranger (mean) | mean 2^delta [95%] |
|---|---|---|---|---|
| checkout_day | 21947 | 13.8% [13.4–14.3] (3030/21947) | 0.2821 | 0.42605 [0.41377–0.43832] |
| checkin_time | 18346 | 20.4% [19.8–21.0] (3747/18346) | 0.2786 | 0.65989 [0.64361–0.67616] |
| request_kind | 15987 | 7.3% [6.9–7.8] (1174/15987) | 0.2025 | 0.43732 [0.42009–0.45454] |
| channel | 15780 | 13.8% [13.2–14.3] (2171/15780) | 0.2245 | 0.55013 [0.53533–0.56493] |
| party | 11761 | 66.8% [66.0–67.7] (7858/11761) | 0.319 | 1.96806 [1.94129–1.99483] |
| card_type | 11211 | 15.8% [15.2–16.5] (1776/11211) | 0.2332 | 0.60282 [0.58448–0.62116] |
| hemy_topic | 8368 | 14.1% [13.4–14.9] (1181/8368) | 0.2194 | 0.61674 [0.5929–0.64059] |
| wakeup_time | 8343 | 16.8% [16.0–17.6] (1404/8343) | 0.2022 | 0.83453 [0.80046–0.8686] |
| restaurant_dish | 5901 | 3.6% [3.2–4.1] (214/5901) | 0.2088 | 0.2547 [0.23744–0.27196] |
| bar_item | 5458 | 9.0% [8.3–9.8] (493/5458) | 0.2132 | 0.46666 [0.43906–0.49426] |
| charges_where | 5312 | 11.6% [10.7–12.5] (615/5312) | 0.228 | 0.43708 [0.41759–0.45657] |
| taxi_destination | 4147 | 4.2% [3.7–4.9] (176/4147) | 0.2139 | 0.24085 [0.21981–0.26188] |
| taxi_time | 3815 | 15.1% [14.0–16.2] (575/3815) | 0.2008 | 0.78173 [0.73405–0.82941] |
| room_service_item | 2928 | 4.0% [3.3–4.7] (116/2928) | 0.2083 | 0.29972 [0.26882–0.33063] |
| minibar_item | 2440 | 5.9% [5.0–6.9] (143/2440) | 0.2 | 0.38142 [0.34063–0.4222] |

Oracle stranger, questions where it beats the model (lower 95% limit of the mean ratio above 1): party (2.66444), wakeup_time (1.27246), restaurant_dish (1.17749), taxi_time (1.237), taxi_destination (1.37695), price_band (1.69193), special_request (1.43735), table_time (1.35515), bar_time (1.20097), minibar_snack (2.31262), late_checkout_time (2.29672).

## The live demo (desk guests with tonight's four events)

Copies of the same hotels with 6 desk guests each, checked in through the real desk code (17:00–20:30, one minibar item, a bar order, a wake-up call, one question to Hemy; a desk booking has no channel, card, price band or arrival window). Independent first sessions:

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| Demo desk guest | 10080 | 44.5% [43.5–45.4] (4481/10080) | 16.0% [15.3–16.7] (1611/10080) | 39.6% [38.6–40.5] (3988/10080) | 60.4% [59.5–61.4] (6092/10080) | 5.826 / 6 |
| Demo desk guest who never errs (ceiling) | 4032 | 85.4% [84.3–86.4] (3443/4032) | 14.6% [13.6–15.7] (589/4032) | 0.000% [0.000–0.095] (0/4032) | 100.0% [99.9–100.0] (4032/4032) | 5.765 / 6 |
| Teammate who watched the demo guest | 10080 | 33.9% [33.0–34.8] (3414/10080) | 13.5% [12.9–14.2] (1363/10080) | 52.6% [51.6–53.6] (5303/10080) | 47.4% [46.4–48.4] (4777/10080) | 5.857 / 6 |
| Smart stranger at a demo guest's room | 20064 | 0.000% [0.000–0.019] (0/20064) | 0.000% [0.000–0.019] (0/20064) | 100.0% [100.0–100.0] (20064/20064) | 0.000% [0.000–0.019] (0/20064) | 2.636 / 4 |


## Sensitivity

Recall (genuine guest; the first row always taps the true option):

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| Genuine guest who never errs (ceiling) | 6422 | 72.2% [71.0–73.2] (4634/6422) | 27.2% [26.2–28.3] (1749/6422) | 0.61% [0.44–0.83] (39/6422) | 99.4% [99.2–99.6] (6383/6422) | 5.716 / 6 |
| Genuine guest | 12350 | 37.3% [36.5–38.2] (4612/12350) | 26.1% [25.3–26.9] (3220/12350) | 36.6% [35.7–37.4] (4518/12350) | 63.4% [62.6–64.3] (7832/12350) | 5.778 / 6 |
| Genuine guest, tired (recall x0.9) | 12350 | 20.7% [20.0–21.4] (2557/12350) | 19.1% [18.4–19.8] (2354/12350) | 60.2% [59.4–61.1] (7439/12350) | 39.8% [38.9–40.6] (4911/12350) | 5.642 / 6 |
| Genuine guest, very tired (recall x0.8) | 12350 | 10.6% [10.1–11.2] (1314/12350) | 12.8% [12.2–13.4] (1584/12350) | 76.5% [75.8–77.3] (9452/12350) | 23.5% [22.7–24.2] (2898/12350) | 5.391 / 6 |


Night of the stay at the lockout (genuine guest):

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| 1 | 6950 | 36.5% [35.4–37.6] (2537/6950) | 27.0% [26.0–28.1] (1879/6950) | 36.5% [35.3–37.6] (2534/6950) | 63.5% [62.4–64.7] (4416/6950) | 5.781 / 6 |
| 2 | 3575 | 39.6% [38.0–41.2] (1415/3575) | 23.8% [22.4–25.2] (851/3575) | 36.6% [35.1–38.2] (1309/3575) | 63.4% [61.8–64.9] (2266/3575) | 5.775 / 6 |
| 3+ | 1825 | 36.2% [34.0–38.4] (660/1825) | 26.8% [24.9–28.9] (490/1825) | 37.0% [34.8–39.2] (675/1825) | 63.0% [60.8–65.2] (1150/1825) | 5.771 / 6 |


Party (genuine guest):

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| solo | 6175 | 34.6% [33.4–35.8] (2135/6175) | 27.7% [26.6–28.8] (1708/6175) | 37.8% [36.6–39.0] (2332/6175) | 62.2% [61.0–63.4] (3843/6175) | 5.788 / 6 |
| couple | 5100 | 38.7% [37.4–40.1] (1976/5100) | 24.3% [23.1–25.5] (1239/5100) | 37.0% [35.6–38.3] (1885/5100) | 63.0% [61.7–64.4] (3215/5100) | 5.807 / 6 |
| family | 1075 | 46.6% [43.6–49.6] (501/1075) | 25.4% [22.9–28.1] (273/1075) | 28.0% [25.4–30.8] (301/1075) | 72.0% [69.2–74.6] (774/1075) | 5.579 / 6 |


Party (smart stranger):

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| solo | 30134 | 0.000% [0.000–0.013] (0/30134) | 0.16% [0.12–0.21] (48/30134) | 99.8% [99.8–99.9] (30086/30134) | 0.16% [0.12–0.21] (48/30134) | 2.407 / 4 |
| couple | 24888 | 0.000% [0.000–0.015] (0/24888) | 0.16% [0.12–0.22] (40/24888) | 99.8% [99.8–99.9] (24848/24888) | 0.16% [0.12–0.22] (40/24888) | 2.714 / 6 |
| family | 5246 | 0.000% [0.000–0.073] (0/5246) | 0.000% [0.000–0.073] (0/5246) | 100.0% [99.9–100.0] (5246/5246) | 0.000% [0.000–0.073] (0/5246) | 1.924 / 4 |


Stays with nothing logged in the hotel yet (no minibar, till, request or Hemy chat entry) against the rest:

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| Genuine guest, none logged | 1575 | 7.9% [6.7–9.4] (125/1575) | 43.1% [40.7–45.6] (679/1575) | 49.0% [46.5–51.4] (771/1575) | 51.0% [48.6–53.5] (804/1575) | 5.929 / 6 |
| Genuine guest, some logged | 10775 | 41.6% [40.7–42.6] (4487/10775) | 23.6% [22.8–24.4] (2541/10775) | 34.8% [33.9–35.7] (3747/10775) | 65.2% [64.3–66.1] (7028/10775) | 5.756 / 6 |
| Someone with the booking confirmation e-mail, none logged | 1575 | 5.7% [4.7–7.0] (90/1575) | 33.1% [30.8–35.4] (521/1575) | 61.2% [58.8–63.6] (964/1575) | 38.8% [36.4–41.2] (611/1575) | 5.964 / 6 |
| Someone with the booking confirmation e-mail, some logged | 10775 | 1.0% [0.8–1.2] (104/10775) | 2.0% [1.8–2.3] (219/10775) | 97.0% [96.7–97.3] (10452/10775) | 3.0% [2.7–3.3] (323/10775) | 4.182 / 6 |
| E-mail holder who says they used nothing in the hotel, none logged | 1575 | 0.00% [0.00–0.24] (0/1575) | 63.2% [60.8–65.6] (996/1575) | 36.8% [34.4–39.2] (579/1575) | 63.2% [60.8–65.6] (996/1575) | 5.997 / 6 |
| E-mail holder who says they used nothing in the hotel, some logged | 10775 | 0.22% [0.15–0.33] (24/10775) | 38.2% [37.2–39.1] (4112/10775) | 61.6% [60.7–62.5] (6639/10775) | 38.4% [37.5–39.3] (4136/10775) | 5.994 / 6 |
| Smart stranger (most common answer), none logged | 7686 | 0.000% [0.000–0.050] (0/7686) | 0.46% [0.33–0.63] (35/7686) | 99.5% [99.4–99.7] (7651/7686) | 0.46% [0.33–0.63] (35/7686) | 3.012 / 6 |
| Smart stranger (most common answer), some logged | 52582 | 0.000% [0.000–0.007] (0/52582) | 0.10% [0.08–0.13] (53/52582) | 99.9% [99.9–99.9] (52529/52582) | 0.10% [0.08–0.13] (53/52582) | 2.416 / 4 |


What a guest does when they do not remember:

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| misses tap a wrong option | 12350 | 37.3% [36.5–38.2] (4612/12350) | 26.1% [25.3–26.9] (3220/12350) | 36.6% [35.7–37.4] (4518/12350) | 63.4% [62.6–64.3] (7832/12350) | 5.778 / 6 |
| half of misses tap 'I don't know' | 12350 | 39.6% [38.7–40.4] (4887/12350) | 36.4% [35.6–37.3] (4496/12350) | 24.0% [23.3–24.8] (2967/12350) | 76.0% [75.2–76.7] (9383/12350) | 5.823 / 6 |


Who chooses the question:

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| genuine, replay choice (most informative) | 12350 | 37.3% [36.5–38.2] (4612/12350) | 26.1% [25.3–26.9] (3220/12350) | 36.6% [35.7–37.4] (4518/12350) | 63.4% [62.6–64.3] (7832/12350) | 5.778 / 6 |
| genuine, engine's random draw among the top 4 | 12350 | 34.9% [34.0–35.7] (4305/12350) | 26.9% [26.2–27.7] (3327/12350) | 38.2% [37.3–39.1] (4718/12350) | 61.8% [60.9–62.7] (7632/12350) | 5.848 / 6 |
| smart stranger, replay choice | 60268 | 0.000% [0.000–0.006] (0/60268) | 0.15% [0.12–0.18] (88/60268) | 99.9% [99.8–99.9] (60180/60268) | 0.15% [0.12–0.18] (88/60268) | 2.492 / 4 |
| smart stranger, engine's random draw | 20254 | 0.000% [0.000–0.019] (0/20254) | 0.18% [0.13–0.25] (37/20254) | 99.8% [99.7–99.9] (20217/20254) | 0.18% [0.13–0.25] (37/20254) | 2.71 / 6 |


What if the session allowed fewer or more questions (not the deployed setting; same engine, MAX_QUESTIONS changed in memory):

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| genuine, at most 4 questions | 12350 | 0.000% [0.000–0.031] (0/12350) | 55.7% [54.8–56.5] (6875/12350) | 44.3% [43.5–45.2] (5475/12350) | 55.7% [54.8–56.5] (6875/12350) | 3.971 / 4 |
| genuine, at most 6 questions (deployed) | 12350 | 37.3% [36.5–38.2] (4612/12350) | 26.1% [25.3–26.9] (3220/12350) | 36.6% [35.7–37.4] (4518/12350) | 63.4% [62.6–64.3] (7832/12350) | 5.778 / 6 |
| genuine, at most 8 questions | 12350 | 50.5% [49.6–51.4] (6240/12350) | 24.2% [23.5–25.0] (2990/12350) | 25.3% [24.5–26.0] (3120/12350) | 74.7% [74.0–75.5] (9230/12350) | 6.909 / 8 |
| smart stranger, at most 6 questions (deployed) | 60268 | 0.000% [0.000–0.006] (0/60268) | 0.15% [0.12–0.18] (88/60268) | 99.9% [99.8–99.9] (60180/60268) | 0.15% [0.12–0.18] (88/60268) | 2.492 / 4 |
| smart stranger, at most 8 questions | 20254 | 0.040% [0.020–0.078] (8/20254) | 0.35% [0.27–0.44] (70/20254) | 99.6% [99.5–99.7] (20176/20254) | 0.39% [0.31–0.48] (78/20254) | 2.636 / 4 |


## Limits

- Genuine guest whose first session ended with the night manager tries again: second session full key 0.000% [0.000–0.074] (0/5215), key until 07:00 14.9% [14.0–15.9] (777/5215), night manager 85.1% [84.1–86.0] (4438/5215); full bar reached but capped to LIMITED 1.1% [0.9–1.4] (58/5215); a third session refused 100.0% [99.9–100.0] (5215/5215).
- Smart stranger tries the same room twice: second session full key 0.000% [0.000–0.071] (0/5434), key until 07:00 0.07% [0.03–0.19] (4/5434), night manager 99.9% [99.8–100.0] (5430/5434); full bar reached but capped to LIMITED 0.000% [0.000–0.071] (0/5434); a third session refused 100.0% [99.9–100.0] (5434/5434).
- Genuine guest after a stranger already tried their room: second session full key 0.000% [0.000–0.060] (0/6422), key until 07:00 43.7% [42.5–45.0] (2809/6422), night manager 56.3% [55.0–57.5] (3613/6422); full bar reached but capped to LIMITED 15.3% [14.4–16.2] (982/6422); a third session refused 100.0% [99.9–100.0] (6422/6422).
- Demo: a teammate who watched tries the room after the guest's own session: second session full key 0.000% [0.000–0.064] (0/6048), key until 07:00 18.1% [17.2–19.1] (1097/6048), night manager 81.9% [80.9–82.8] (4951/6048); full bar reached but capped to LIMITED 0.03% [0.01–0.12] (2/6048); a third session refused 100.0% [99.9–100.0] (6048/6048).
- Smart stranger trying room after room in one night: 3.003 sessions before self-service locks (max 4); nights with any key 0.35% [0.21–0.59] (14/4000), with a full key 0.00% [0.00–0.10] (0/4000); the next genuine guest is blocked 100.0% [99.9–100.0] (4000/4000) (until staff reset).
- Naive stranger trying room after room in one night: 3.002 sessions before self-service locks (max 4); nights with any key 0.18% [0.08–0.36] (7/4000), with a full key 0.00% [0.00–0.10] (0/4000); the next genuine guest is blocked 100.0% [99.9–100.0] (4000/4000) (until staff reset).
- 3 genuine lockouts in one night, no attacker: the lock triggers in 4.9% [4.1–5.9] (118/2400) of nights; guests blocked by it 0.000% [0.000–0.053] (0/7200).
- 5 genuine lockouts in one night, no attacker: the lock triggers in 26.2% [24.5–28.0] (630/2400) of nights; guests blocked by it 4.0% [3.6–4.3] (474/12000).
- Unknown or empty room (decoy questions): night manager 100.0% [99.8–100.0] (2400/2400), key issued 0.00% [0.00–0.16] (0/2400).

## Cross-check through the real HTTP API

26 perfect-recall sessions (one per room of hotel hotel-1001) through `uvicorn hemy.api:app` in replay mode on port 8031 with the default response padding (7.8 s, all sessions in parallel): same outcome as the in-process harness 100.0% [87.1–100.0] (26/26), same question sequence 100.0% [87.1–100.0] (26/26). Server stopped: True.

## Assumptions

- Synthetic hotels from src/tools/gen_hotel.py (40 rooms, about 30 stays in house), one hotel night each; every lockout happens at the same hotel-clock time and the hotel data holds everything logged before it.
- Answers by tap only: no free text or voice; remarks only in the two steering e-mail-holder runs, read by the replay keyword rules, so Apertus's label and screen jobs are not exercised here (see the porter evaluation). The question choice is the replay porter's (most informative eligible template); a sensitivity run uses the engine's own random draw among the top 4.
- Genuine guest: right with probability p_guest of the template in questions.yaml (x0.9 or x0.8 when tired); a miss taps a wrong option at random, as the weights assume (P(wrong | guest) = 1 - p_guest). Sensitivity: half of the misses tap 'I don't know' instead.
- Registered co-guest: p_guest x a factor per question (booking details 0.7; check-out day, breakfast, party 1.0; check-in time 0.9; bar, restaurant, room service, charges 0.85; requests 0.7; Hemy topic 0.6).
- Naive stranger: a uniform tap among the shown options. Smart stranger: knows the room number and the party (solo, couple, family) and taps the shown option that is most common among the hotel's comparable current stays of that kind (ties at random). Oracle stranger: the same with the statistics of 40 other nights of the hotel for the same room type and party.
- Colleague: targets company bookings; knows check-out day, channel and breakfast as well as the guest does (p_guest), guesses everything else like the smart stranger. Variant 'travelled together': also arrival window, check-in time, price band and party.
- Unregistered companion: targets stays with minibar or bar activity tonight; knows tonight's minibar and bar facts as well as the guest does, nothing from earlier nights; guesses the rest like the smart stranger. Variant: also tonight's restaurant and room service and where things were charged.
- E-mail holder: reads the booking confirmation at the kiosk and is right 98% of the time on check-out day, channel, price band, party, breakfast, special request, arrival time and card (worst case: an e-mail showing all of these); guesses the rest like the smart stranger.
- Steering e-mail holder: says six remarks while the first question is on screen (the kiosk draws it right after the start); in replay mode the keyword rules turn each into 'skip this family' (minibar, bar, restaurant, room service, requests, Hemy chat; charges cannot be skipped). Live, Apertus screens remarks and the code then still needs a negation, so live behaviour can differ. One variant taps 'I don't know' on anything not in the e-mail, the other guesses the most common answer.
- Live demo: copies of the same hotels with 6 desk guests each, checked in through the real desk code at 17:00–20:30 with one minibar item, a bar order, a wake-up call and one question to Hemy (items drawn with the generator's popularity). The watcher knows all of tonight's events, the check-out day and the party.
- Recall priors (p_guest) are the team's assumptions in questions.yaml, not measured; the desk test measures the action families for real.
- These personas were written by the evaluating agent with full view of the system (author_tool: claude): a simulation under stated assumptions, not a blind test.

## Notes

- Genuine guest: any key 63.4% [62.6–64.3] (7832/12350), full key 37.3% [36.5–38.2] (4612/12350), mean 5.778 questions.
- Wald/Ville check: the smart stranger reached the full bar in 0.000% [0.000–0.006] (0/60268) of sessions; the bound is 0.1%; the 95% upper limit is below it. Mean 2^score at the end 0.74 [0.66–0.83] (Ville's bound needs at most 1).
- Stranger who knows the typical answer for each room type and party (from 40 other generated hotels): full bar in 0.036% [0.020–0.065] (11/30134), still under 0.1%, but mean 2^score at the end 2.44 [2.04–2.85]; above 1, so the stranger model in questions.yaml underestimates this attacker on some questions and the 1-in-1000 is held by this count, not by the theory.
- Questions where the smart stranger (knows whether the room is solo, couple or family) beats the stranger model (mean likelihood ratio of an answer above 1 at the 95% lower limit): party (right 67% vs model 32%), price_band (right 36% vs model 28%), late_checkout_time (right 57% vs model 33%).
- Questions where the stranger who knows the typical answers beats the stranger model (mean likelihood ratio of an answer above 1 at the 95% lower limit): party (right 88% vs model 33%), wakeup_time (right 27% vs model 21%), restaurant_dish (right 26% vs model 21%), taxi_time (right 26% vs model 20%), taxi_destination (right 31% vs model 22%), price_band (right 54% vs model 28%), special_request (right 37% vs model 22%), table_time (right 28% vs model 20%), bar_time (right 40% vs model 28%), minibar_snack (right 50% vs model 20%), late_checkout_time (right 64% vs model 25%).
- Unregistered companion who was there: any key 0.14% [0.08–0.23] (14/10050), full key 0.000% [0.000–0.038] (0/10050).
- Colleague in the same hotel: any key 0.05% [0.02–0.12] (5/10044), full key 0.000% [0.000–0.038] (0/10044).
- Someone with the booking confirmation e-mail: any key 7.6% [7.1–8.0] (934/12350), full key 1.6% [1.4–1.8] (194/12350).
- E-mail holder who says they used nothing in the hotel: any key 41.6% [40.7–42.4] (5132/12350), full key 0.19% [0.13–0.29] (24/12350).
- E-mail holder who says they used nothing, and guesses: any key 12.0% [11.5–12.6] (1485/12350), full key 2.4% [2.1–2.7] (295/12350).
- Full keys of the genuine guest that rest on booking or room answers alone (no right answer about anything that happened in the hotel): 3.8% [3.3–4.4] (176/4612) of full keys.
- Remarks steer the questions: an e-mail holder who says during the first question that they used nothing in the hotel (six remarks, each makes the engine skip a family; nothing checks them) gets a key in 41.6% [40.7–42.4] (5132/12350) of sessions instead of 7.6% [7.1–8.0] (934/12350); full key 0.19% [0.13–0.29] (24/12350). The key until 07:00 sends 'Was this you?' to the guest.
- E-mail holder: full key 1.6% [1.4–1.8] (194/12350), any key 7.6% [7.1–8.0] (934/12350); 71.6% [64.9–77.5] (139/194) of its full keys rest on booking answers alone (the rest needed a lucky guess about the hotel). A rule 'a full key needs at least one right in-hotel answer' would cap those at the key until 07:00 (not simulated: it is not in the engine).
- HTTP cross-check: 26 perfect-recall sessions through the real API (replay, port 8031, padded timing) gave the same outcome as the in-process harness in 26/26 rooms and the same question sequence in 26/26.
- Derived (not simulated): if desk guests behave like demo_genuine, all 5 of 5 get a key with probability about 8% [7–9]; with perfect recall 100%.

## Files

- `src/data/eval/simulation/ten_thousand_nights.csv`: 10,000 independent sessions per persona (genuine, tired_08, coguest, smart_stranger, naive_stranger, companion, colleague, email_holder, email_holder_steer, demo_genuine, demo_watcher); columns night, persona, hotel, party, night_of_stay, outcome, n_questions, score_bits, stop_rule, path_bits (score after each answer, `;`), answers (R right, W wrong, D don't know), families.
- `src/data/eval/simulation/sessions.csv.gz`: every simulated session (all runs, no traces).
- `src/data/eval/simulation/summary.json`: all metrics; `personas.json`: the persona rules.
- Re-run: `cd src && ../.venv/bin/python tools/eval/simulate.py --seed 1`, then the HTTP cross-check: `cd src && ../.venv/bin/python tools/eval/simulate.py --seed 1 --http-check --port 8031`.
