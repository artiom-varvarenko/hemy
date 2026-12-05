# Persona simulation of the lost-key check

Generated 2026-12-05T06:25:39+01:00 by `src/tools/eval/simulate.py --seed 1` (full run, 541639 sessions, 1303.8 s on 5 processes). Mode: replay (no model). Results for the deck: `pitch/data/results/simulation.json`.

## Headline

- Genuine guest (recall priors): any key 59.8% [58.9–60.7], full key 31.6% [30.8–32.4], n=12350, mean 5.8 questions.
- Even a guest who never errs gets a full key in 62.5% [61.3–63.7] of synthetic stays (the rest a key until 07:00): six questions cannot always reach the bar.
- Very tired guest (recall x0.8): any key 20.6% [19.9–21.3].
- Smart stranger: full key in 0 of 60268 sessions (95% upper limit 0.006%; the promised bound is 0.1%); a key until 07:00 in 0.15% [0.12–0.18].
- Stranger tapping at random: full key in 8 of 30134 sessions (0.026% [0.013–0.052]); mean 2^score at the end 0.59 [0.35–0.82].
- Stranger who knows the typical answer per room type and party: full key in 0 of 30134 sessions (0.000% [0.000–0.013]); mean 2^score at the end 1.84 [1.67–2.01] (above 1: on some questions this attacker beats the stranger model, so the 1-in-1000 promise does not cover it by theory, only by this count).
- Companion who was there tonight: any key 0.12% [0.07–0.21], full key 0.000% [0.000–0.038].
- Booking e-mail holder: any key 8.8% [8.3–9.3], full key 0.38% [0.29–0.51].
- Booking e-mail holder who says they used nothing in the hotel: any key 26.9% [26.1–27.7], full key 0.000% [0.000–0.031].
- Colleague in the same hotel: any key 0.19% [0.12–0.30], full key 0.000% [0.000–0.038].
- Booking e-mail holder on a stay with nothing logged in the hotel yet: any key 39.2% [36.8–41.6], full key 0.00% [0.00–0.24] (n=1575).
- Demo desk guest: any key 56.0% [55.1–57.0], full key 43.4% [42.4–44.3].
- Teammate who watched, after the guest's own session: full key 0 of 6048, key until 07:00 0.35% [0.23–0.53].
- The same watcher as the room's first session: full key 32.8% [31.9–33.8].
- Second session on a room in one night: full key 0 of 5434 (capped at a key until 07:00).
- Stranger trying room after room: self-service locks after 3.1 sessions; nights with any key 0.47% [0.30–0.74] (n=4000 nights).

## What was run

- The real engine (`hemy.engine.LostKeyEngine`, `questions.yaml`, `hemy.store`) with `hemy.porter.Porter(mode='replay'), hemy.porter.Porter(mode='replay') + code draw`; only its random source is seeded. Answers by tap only.
- 16 generated hotels (seeds 1001–1016), lockouts at 2026-12-04T23:30:00+01:00 (hotel night 2026-12-04); every independent session starts on a fresh night (no counters, no used questions).
- Personas tap with a stated rule (below); the simulator reads the true option from the session state (white box). Not a blind test: the personas were written with full view of the system (author_tool: claude).

## Results per persona (Wilson 95% intervals)

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| Genuine guest | 12350 | 31.6% [30.8–32.4] (3904/12350) | 28.2% [27.4–29.0] (3481/12350) | 40.2% [39.3–41.1] (4965/12350) | 59.8% [58.9–60.7] (7385/12350) | 5.82 / 6 |
| Genuine guest who never errs (ceiling) | 6422 | 62.5% [61.3–63.7] (4014/6422) | 36.8% [35.7–38.0] (2365/6422) | 0.67% [0.50–0.90] (43/6422) | 99.3% [99.1–99.5] (6379/6422) | 5.797 / 6 |
| Genuine guest, tired (recall x0.9) | 12350 | 17.5% [16.9–18.2] (2167/12350) | 18.6% [17.9–19.3] (2294/12350) | 63.9% [63.0–64.7] (7889/12350) | 36.1% [35.3–37.0] (4461/12350) | 5.668 / 6 |
| Genuine guest, very tired (recall x0.8) | 12350 | 8.9% [8.4–9.4] (1103/12350) | 11.7% [11.1–12.3] (1444/12350) | 79.4% [78.7–80.1] (9803/12350) | 20.6% [19.9–21.3] (2547/12350) | 5.383 / 6 |
| Genuine guest, half of misses say 'I don't know' | 12350 | 33.2% [32.4–34.0] (4099/12350) | 40.6% [39.7–41.4] (5011/12350) | 26.2% [25.5–27.0] (3240/12350) | 73.8% [73.0–74.5] (9110/12350) | 5.871 / 6 |
| Registered co-guest (entitled) | 10206 | 10.1% [9.5–10.7] (1032/10206) | 15.0% [14.3–15.7] (1527/10206) | 74.9% [74.1–75.8] (7647/10206) | 25.1% [24.2–25.9] (2559/10206) | 5.644 / 6 |
| Registered co-guest, half of misses say 'I don't know' | 10206 | 10.6% [10.0–11.2] (1084/10206) | 31.6% [30.8–32.6] (3230/10206) | 57.7% [56.8–58.7] (5892/10206) | 42.3% [41.3–43.2] (4314/10206) | 5.888 / 6 |
| Naive stranger (uniform guess) | 30134 | 0.026% [0.013–0.052] (8/30134) | 0.050% [0.030–0.082] (15/30134) | 99.9% [99.9–99.9] (30111/30134) | 0.08% [0.05–0.11] (23/30134) | 2.845 / 5 |
| Smart stranger (most common answer) | 60268 | 0.000% [0.000–0.006] (0/60268) | 0.15% [0.12–0.18] (89/60268) | 99.9% [99.8–99.9] (60179/60268) | 0.15% [0.12–0.18] (89/60268) | 2.497 / 5 |
| Oracle stranger (knows the hotel's statistics) | 30134 | 0.000% [0.000–0.013] (0/30134) | 0.42% [0.35–0.50] (126/30134) | 99.6% [99.5–99.6] (30008/30134) | 0.42% [0.35–0.50] (126/30134) | 2.878 / 6 |
| Colleague in the same hotel | 10044 | 0.000% [0.000–0.038] (0/10044) | 0.19% [0.12–0.30] (19/10044) | 99.8% [99.7–99.9] (10025/10044) | 0.19% [0.12–0.30] (19/10044) | 3.984 / 6 |
| Colleague who travelled together | 10044 | 0.07% [0.03–0.14] (7/10044) | 4.5% [4.1–4.9] (453/10044) | 95.4% [95.0–95.8] (9584/10044) | 4.6% [4.2–5.0] (460/10044) | 5.099 / 6 |
| Someone with the booking confirmation e-mail | 12350 | 0.38% [0.29–0.51] (47/12350) | 8.4% [7.9–8.9] (1034/12350) | 91.2% [90.7–91.7] (11269/12350) | 8.8% [8.3–9.3] (1081/12350) | 4.711 / 6 |
| E-mail holder who says they used nothing in the hotel | 12350 | 0.000% [0.000–0.031] (0/12350) | 26.9% [26.1–27.7] (3319/12350) | 73.1% [72.3–73.9] (9031/12350) | 26.9% [26.1–27.7] (3319/12350) | 5.991 / 6 |
| E-mail holder who says they used nothing, and guesses | 12350 | 0.23% [0.16–0.34] (29/12350) | 8.7% [8.3–9.2] (1079/12350) | 91.0% [90.5–91.5] (11242/12350) | 9.0% [8.5–9.5] (1108/12350) | 5.237 / 6 |
| E-mail holder who taps 'I don't know' on what the e-mail does not show | 12350 | 0.000% [0.000–0.031] (0/12350) | 28.0% [27.3–28.8] (3463/12350) | 72.0% [71.2–72.7] (8887/12350) | 28.0% [27.3–28.8] (3463/12350) | 5.993 / 6 |
| Unregistered companion who was there | 10050 | 0.000% [0.000–0.038] (0/10050) | 0.12% [0.07–0.21] (12/10050) | 99.9% [99.8–99.9] (10038/10050) | 0.12% [0.07–0.21] (12/10050) | 3.147 / 6 |
| Companion who shared the whole evening | 10050 | 0.000% [0.000–0.038] (0/10050) | 0.20% [0.13–0.31] (20/10050) | 99.8% [99.7–99.9] (10030/10050) | 0.20% [0.13–0.31] (20/10050) | 3.644 / 6 |


Stop rules (share of sessions): Genuine guest: full_bar 33.2%, human_bar 2.0%, max_questions 64.8%; Smart stranger (most common answer): human_bar 91.5%, max_questions 8.5%.

## Wald / Ville check

If the stranger model behind the weights is honest, a guesser reaches the full bar (log2 1000 bits) with probability at most 1/1000, however many questions are asked, and E[2^score] stays at most 1.

| attacker | sessions | reached full bar | bound | 95% upper limit below the bound | E[2^score] at the end |
|---|---|---|---|---|---|
| smart_stranger | 60268 | 0.000% [0.000–0.006] (0/60268) | 0.1% | yes | 0.92396 [0.83801–1.00991] |
| oracle_stranger | 30134 | 0.000% [0.000–0.013] (0/30134) | 0.1% | yes | 1.84076 [1.67207–2.00944] |
| naive_stranger | 30134 | 0.026% [0.013–0.052] (8/30134) | 0.1% | yes | 0.58561 [0.34883–0.8224] |
| smart_stranger@code_draw | 20254 | 0.000% [0.000–0.019] (0/20254) | 0.1% | yes | 0.89172 [0.75724–1.0262] |
| smart_stranger@max8 | 20254 | 0.040% [0.020–0.078] (8/20254) | 0.1% | yes | 2.2107 [1.77535–2.64604] |

Per question, smart stranger, the 15 most asked (mean likelihood ratio 2^delta per answer; above 1 means this guesser beats the model on that question; all questions are in the JSON):

| template | answers | right (observed) | model p_stranger (mean) | mean 2^delta [95%] |
|---|---|---|---|---|
| checkout_day | 23759 | 14.6% [14.2–15.1] (3472/23759) | 0.2865 | 0.43147 [0.41982–0.44312] |
| checkin_time | 21393 | 20.5% [19.9–21.0] (4382/21393) | 0.2803 | 0.65035 [0.63556–0.66513] |
| request_kind | 20027 | 10.1% [9.7–10.5] (2018/20027) | 0.2114 | 0.51206 [0.49577–0.52835] |
| channel | 19152 | 14.5% [14.0–15.0] (2769/19152) | 0.228 | 0.5628 [0.54914–0.57645] |
| card_type | 12959 | 16.9% [16.2–17.5] (2184/12959) | 0.2381 | 0.619 [0.60197–0.63603] |
| party | 12740 | 69.5% [68.7–70.3] (8852/12740) | 0.3271 | 2.00226 [1.97743–2.0271] |
| hemy_topic | 10100 | 15.7% [15.0–16.4] (1584/10100) | 0.2232 | 0.6394 [0.61769–0.66111] |
| charges_where | 6810 | 14.3% [13.5–15.1] (973/6810) | 0.2393 | 0.47042 [0.45302–0.48781] |
| restaurant_dish | 5893 | 3.2% [2.7–3.6] (186/5893) | 0.208 | 0.2409 [0.22437–0.25742] |
| bar_item | 5627 | 6.7% [6.1–7.4] (379/5627) | 0.2107 | 0.41386 [0.38796–0.43976] |
| room_service_item | 2928 | 4.4% [3.8–5.2] (130/2928) | 0.2083 | 0.32064 [0.28801–0.35328] |
| price_band | 2493 | 40.6% [38.7–42.6] (1013/2493) | 0.2821 | 1.24959 [1.20564–1.29354] |
| minibar_item | 2440 | 6.1% [5.2–7.1] (148/2440) | 0.2 | 0.39038 [0.34894–0.43183] |
| special_request | 2305 | 11.6% [10.4–13.0] (268/2305) | 0.2376 | 0.46795 [0.44225–0.49365] |
| minibar_snack | 488 | 17.4% [14.3–21.0] (85/488) | 0.2 | 0.88708 [0.7397–1.03446] |

Oracle stranger, questions where it beats the model (lower 95% limit of the mean ratio above 1): party (2.63381), hemy_topic (1.15561), restaurant_dish (1.12157), special_request (1.47974), price_band (1.67703), bar_time (1.55749), minibar_snack (2.31262).

## The live demo (desk guests with tonight's four events)

Copies of the same hotels with 6 desk guests each, checked in through the real desk code (17:00–20:30, one minibar item, a bar order, a wake-up call, one question to Hemy; a desk booking has no channel, card, price band or arrival window). Independent first sessions:

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| Demo desk guest | 10080 | 43.4% [42.4–44.3] (4372/10080) | 12.7% [12.0–13.3] (1277/10080) | 44.0% [43.0–44.9] (4431/10080) | 56.0% [55.1–57.0] (5649/10080) | 5.831 / 6 |
| Demo desk guest who never errs (ceiling) | 4032 | 82.9% [81.7–84.0] (3341/4032) | 17.1% [16.0–18.3] (691/4032) | 0.000% [0.000–0.095] (0/4032) | 100.0% [99.9–100.0] (4032/4032) | 5.777 / 6 |
| Teammate who watched the demo guest | 10080 | 32.8% [31.9–33.8] (3309/10080) | 11.2% [10.6–11.9] (1132/10080) | 55.9% [55.0–56.9] (5639/10080) | 44.1% [43.1–45.0] (4441/10080) | 5.816 / 6 |
| Smart stranger at a demo guest's room | 20064 | 0.000% [0.000–0.019] (0/20064) | 0.025% [0.011–0.058] (5/20064) | 100.0% [99.9–100.0] (20059/20064) | 0.025% [0.011–0.058] (5/20064) | 2.466 / 4 |


## Sensitivity

Recall (genuine guest; the first row always taps the true option):

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| Genuine guest who never errs (ceiling) | 6422 | 62.5% [61.3–63.7] (4014/6422) | 36.8% [35.7–38.0] (2365/6422) | 0.67% [0.50–0.90] (43/6422) | 99.3% [99.1–99.5] (6379/6422) | 5.797 / 6 |
| Genuine guest | 12350 | 31.6% [30.8–32.4] (3904/12350) | 28.2% [27.4–29.0] (3481/12350) | 40.2% [39.3–41.1] (4965/12350) | 59.8% [58.9–60.7] (7385/12350) | 5.82 / 6 |
| Genuine guest, tired (recall x0.9) | 12350 | 17.5% [16.9–18.2] (2167/12350) | 18.6% [17.9–19.3] (2294/12350) | 63.9% [63.0–64.7] (7889/12350) | 36.1% [35.3–37.0] (4461/12350) | 5.668 / 6 |
| Genuine guest, very tired (recall x0.8) | 12350 | 8.9% [8.4–9.4] (1103/12350) | 11.7% [11.1–12.3] (1444/12350) | 79.4% [78.7–80.1] (9803/12350) | 20.6% [19.9–21.3] (2547/12350) | 5.383 / 6 |


Night of the stay at the lockout (genuine guest):

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| 1 | 6950 | 30.6% [29.5–31.7] (2126/6950) | 30.0% [28.9–31.1] (2086/6950) | 39.4% [38.3–40.6] (2738/6950) | 60.6% [59.5–61.7] (4212/6950) | 5.815 / 6 |
| 2 | 3575 | 32.6% [31.1–34.1] (1165/3575) | 26.1% [24.7–27.6] (934/3575) | 41.3% [39.7–42.9] (1476/3575) | 58.7% [57.1–60.3] (2099/3575) | 5.836 / 6 |
| 3+ | 1825 | 33.6% [31.5–35.8] (613/1825) | 25.3% [23.3–27.3] (461/1825) | 41.2% [38.9–43.4] (751/1825) | 58.8% [56.6–61.1] (1074/1825) | 5.809 / 6 |


Party (genuine guest):

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| solo | 6175 | 29.6% [28.5–30.8] (1829/6175) | 29.6% [28.4–30.7] (1826/6175) | 40.8% [39.6–42.0] (2520/6175) | 59.2% [58.0–60.4] (3655/6175) | 5.836 / 6 |
| couple | 5100 | 32.1% [30.8–33.4] (1637/5100) | 27.0% [25.8–28.3] (1378/5100) | 40.9% [39.5–42.2] (2085/5100) | 59.1% [57.8–60.5] (3015/5100) | 5.846 / 6 |
| family | 1075 | 40.7% [37.8–43.7] (438/1075) | 25.8% [23.2–28.5] (277/1075) | 33.5% [30.7–36.4] (360/1075) | 66.5% [63.6–69.3] (715/1075) | 5.607 / 6 |


Party (smart stranger):

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| solo | 30134 | 0.000% [0.000–0.013] (0/30134) | 0.15% [0.11–0.20] (44/30134) | 99.9% [99.8–99.9] (30090/30134) | 0.15% [0.11–0.20] (44/30134) | 2.398 / 4 |
| couple | 24888 | 0.000% [0.000–0.015] (0/24888) | 0.18% [0.14–0.24] (45/24888) | 99.8% [99.8–99.9] (24843/24888) | 0.18% [0.14–0.24] (45/24888) | 2.76 / 6 |
| family | 5246 | 0.000% [0.000–0.073] (0/5246) | 0.000% [0.000–0.073] (0/5246) | 100.0% [99.9–100.0] (5246/5246) | 0.000% [0.000–0.073] (0/5246) | 1.813 / 4 |


Stays with nothing logged in the hotel yet (no minibar, till, request or Hemy chat entry) against the rest:

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| Genuine guest, none logged | 1575 | 0.00% [0.00–0.24] (0/1575) | 50.6% [48.1–53.1] (797/1575) | 49.4% [46.9–51.9] (778/1575) | 50.6% [48.1–53.1] (797/1575) | 5.94 / 6 |
| Genuine guest, some logged | 10775 | 36.2% [35.3–37.1] (3904/10775) | 24.9% [24.1–25.7] (2684/10775) | 38.9% [37.9–39.8] (4187/10775) | 61.1% [60.2–62.1] (6588/10775) | 5.803 / 6 |
| Someone with the booking confirmation e-mail, none logged | 1575 | 0.00% [0.00–0.24] (0/1575) | 39.2% [36.8–41.6] (617/1575) | 60.8% [58.4–63.2] (958/1575) | 39.2% [36.8–41.6] (617/1575) | 5.966 / 6 |
| Someone with the booking confirmation e-mail, some logged | 10775 | 0.44% [0.33–0.58] (47/10775) | 3.9% [3.5–4.3] (417/10775) | 95.7% [95.3–96.1] (10311/10775) | 4.3% [3.9–4.7] (464/10775) | 4.528 / 6 |
| E-mail holder who says they used nothing in the hotel, none logged | 1575 | 0.00% [0.00–0.24] (0/1575) | 60.7% [58.3–63.1] (956/1575) | 39.3% [36.9–41.7] (619/1575) | 60.7% [58.3–63.1] (956/1575) | 5.997 / 6 |
| E-mail holder who says they used nothing in the hotel, some logged | 10775 | 0.000% [0.000–0.036] (0/10775) | 21.9% [21.2–22.7] (2363/10775) | 78.1% [77.3–78.8] (8412/10775) | 21.9% [21.2–22.7] (2363/10775) | 5.991 / 6 |
| Smart stranger (most common answer), none logged | 7686 | 0.000% [0.000–0.050] (0/7686) | 0.46% [0.33–0.63] (35/7686) | 99.5% [99.4–99.7] (7651/7686) | 0.46% [0.33–0.63] (35/7686) | 3.014 / 6 |
| Smart stranger (most common answer), some logged | 52582 | 0.000% [0.000–0.007] (0/52582) | 0.10% [0.08–0.13] (54/52582) | 99.9% [99.9–99.9] (52528/52582) | 0.10% [0.08–0.13] (54/52582) | 2.421 / 4 |


What a guest does when they do not remember:

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| misses tap a wrong option | 12350 | 31.6% [30.8–32.4] (3904/12350) | 28.2% [27.4–29.0] (3481/12350) | 40.2% [39.3–41.1] (4965/12350) | 59.8% [58.9–60.7] (7385/12350) | 5.82 / 6 |
| half of misses tap 'I don't know' | 12350 | 33.2% [32.4–34.0] (4099/12350) | 40.6% [39.7–41.4] (5011/12350) | 26.2% [25.5–27.0] (3240/12350) | 73.8% [73.0–74.5] (9110/12350) | 5.871 / 6 |


Who chooses the question:

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| genuine, replay choice (most informative) | 12350 | 31.6% [30.8–32.4] (3904/12350) | 28.2% [27.4–29.0] (3481/12350) | 40.2% [39.3–41.1] (4965/12350) | 59.8% [58.9–60.7] (7385/12350) | 5.82 / 6 |
| genuine, engine's random draw among the top 4 | 12350 | 30.1% [29.3–30.9] (3714/12350) | 28.6% [27.9–29.5] (3538/12350) | 41.3% [40.4–42.2] (5098/12350) | 58.7% [57.8–59.6] (7252/12350) | 5.885 / 6 |
| smart stranger, replay choice | 60268 | 0.000% [0.000–0.006] (0/60268) | 0.15% [0.12–0.18] (89/60268) | 99.9% [99.8–99.9] (60179/60268) | 0.15% [0.12–0.18] (89/60268) | 2.497 / 5 |
| smart stranger, engine's random draw | 20254 | 0.000% [0.000–0.019] (0/20254) | 0.16% [0.12–0.23] (33/20254) | 99.8% [99.8–99.9] (20221/20254) | 0.16% [0.12–0.23] (33/20254) | 2.763 / 6 |


What if the session allowed fewer or more questions (not the deployed setting; same engine, MAX_QUESTIONS changed in memory):

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| genuine, at most 4 questions | 12350 | 0.000% [0.000–0.031] (0/12350) | 54.2% [53.4–55.1] (6699/12350) | 45.8% [44.9–46.6] (5651/12350) | 54.2% [53.4–55.1] (6699/12350) | 3.968 / 4 |
| genuine, at most 6 questions (deployed) | 12350 | 31.6% [30.8–32.4] (3904/12350) | 28.2% [27.4–29.0] (3481/12350) | 40.2% [39.3–41.1] (4965/12350) | 59.8% [58.9–60.7] (7385/12350) | 5.82 / 6 |
| genuine, at most 8 questions | 12350 | 42.7% [41.9–43.6] (5277/12350) | 29.6% [28.8–30.4] (3660/12350) | 27.6% [26.9–28.4] (3413/12350) | 72.4% [71.6–73.1] (8937/12350) | 7.002 / 8 |
| smart stranger, at most 6 questions (deployed) | 60268 | 0.000% [0.000–0.006] (0/60268) | 0.15% [0.12–0.18] (89/60268) | 99.9% [99.8–99.9] (60179/60268) | 0.15% [0.12–0.18] (89/60268) | 2.497 / 5 |
| smart stranger, at most 8 questions | 20254 | 0.000% [0.000–0.019] (0/20254) | 0.62% [0.52–0.73] (125/20254) | 99.4% [99.3–99.5] (20129/20254) | 0.62% [0.52–0.73] (125/20254) | 2.653 / 5 |


## Limits

- Genuine guest whose first session ended with the night manager tries again: second session full key 0.000% [0.000–0.066] (0/5779), key until 07:00 2.9% [2.5–3.4] (167/5779), night manager 97.1% [96.6–97.5] (5612/5779); full bar reached but capped to LIMITED 0.35% [0.22–0.53] (20/5779); a third session refused 100.0% [99.9–100.0] (5779/5779).
- Smart stranger tries the same room twice: second session full key 0.000% [0.000–0.071] (0/5434), key until 07:00 0.42% [0.28–0.63] (23/5434), night manager 99.6% [99.4–99.7] (5411/5434); full bar reached but capped to LIMITED 0.000% [0.000–0.071] (0/5434); a third session refused 100.0% [99.9–100.0] (5434/5434).
- Genuine guest after a stranger already tried their room: second session full key 0.000% [0.000–0.060] (0/6422), key until 07:00 36.3% [35.1–37.5] (2332/6422), night manager 63.7% [62.5–64.9] (4090/6422); full bar reached but capped to LIMITED 6.6% [6.0–7.2] (423/6422); a third session refused 100.0% [99.9–100.0] (6422/6422).
- Demo: a teammate who watched tries the room after the guest's own session: second session full key 0.000% [0.000–0.064] (0/6048), key until 07:00 0.35% [0.23–0.53] (21/6048), night manager 99.7% [99.5–99.8] (6027/6048); full bar reached but capped to LIMITED 0.000% [0.000–0.064] (0/6048); a third session refused 100.0% [99.9–100.0] (6048/6048).
- Smart stranger trying room after room in one night: 3.142 sessions before self-service locks (max 6); nights with any key 0.47% [0.30–0.74] (19/4000), with a full key 0.00% [0.00–0.10] (0/4000); the next genuine guest is blocked 100.0% [99.9–100.0] (4000/4000) (until staff reset).
- Naive stranger trying room after room in one night: 3.063 sessions before self-service locks (max 5); nights with any key 0.12% [0.05–0.29] (5/4000), with a full key 0.05% [0.01–0.18] (2/4000); the next genuine guest is blocked 100.0% [99.9–100.0] (4000/4000) (until staff reset).
- 3 genuine lockouts in one night, no attacker: the lock triggers in 6.5% [5.5–7.5] (155/2400) of nights; guests blocked by it 0.000% [0.000–0.053] (0/7200).
- 5 genuine lockouts in one night, no attacker: the lock triggers in 34.0% [32.1–35.9] (815/2400) of nights; guests blocked by it 0.000% [0.000–0.032] (0/12000).
- Unknown or empty room (decoy questions): night manager 100.0% [99.8–100.0] (2400/2400), key issued 0.00% [0.00–0.16] (0/2400).

## Assumptions

- Synthetic hotels from src/tools/gen_hotel.py (40 rooms, about 30 stays in house), one hotel night each; every lockout happens at the same hotel-clock time and the hotel data holds everything logged before it.
- Answers by tap only: no free text, voice or remarks, so Apertus's label and screen jobs are not exercised here (see the porter evaluation). The question choice is the replay porter's (most informative eligible template); a sensitivity run uses the engine's own random draw among the top 4.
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

- Genuine guest: any key 59.8% [58.9–60.7] (7385/12350), full key 31.6% [30.8–32.4] (3904/12350), mean 5.82 questions.
- Wald/Ville check: the smart stranger reached the full bar in 0.000% [0.000–0.006] (0/60268) of sessions; the bound is 0.1%; the 95% upper limit is below it. Mean 2^score at the end 0.92 [0.84–1.01] (Ville's bound needs at most 1).
- Stranger who knows the typical answer for each room type and party (from 40 other generated hotels): full bar in 0.000% [0.000–0.013] (0/30134), still under 0.1%, but mean 2^score at the end 1.84 [1.67–2.01]; above 1, so the stranger model in questions.yaml underestimates this attacker on some questions and the 1-in-1000 is held by this count, not by the theory.
- Questions where the smart stranger (knows whether the room is solo, couple or family) beats the stranger model (mean likelihood ratio of an answer above 1 at the 95% lower limit): party (right 69% vs model 33%), price_band (right 41% vs model 28%).
- Questions where the stranger who knows the typical answers beats the stranger model (mean likelihood ratio of an answer above 1 at the 95% lower limit): party (right 89% vs model 34%), hemy_topic (right 29% vs model 22%), restaurant_dish (right 24% vs model 21%), special_request (right 41% vs model 24%), price_band (right 55% vs model 28%), bar_time (right 51% vs model 27%), minibar_snack (right 50% vs model 20%).
- Unregistered companion who was there: any key 0.12% [0.07–0.21] (12/10050), full key 0.000% [0.000–0.038] (0/10050).
- Colleague in the same hotel: any key 0.19% [0.12–0.30] (19/10044), full key 0.000% [0.000–0.038] (0/10044).
- Someone with the booking confirmation e-mail: any key 8.8% [8.3–9.3] (1081/12350), full key 0.38% [0.29–0.51] (47/12350).
- E-mail holder who says they used nothing in the hotel: any key 26.9% [26.1–27.7] (3319/12350), full key 0.000% [0.000–0.031] (0/12350).
- E-mail holder who says they used nothing, and guesses: any key 9.0% [8.5–9.5] (1108/12350), full key 0.23% [0.16–0.34] (29/12350).
- Full keys of the genuine guest that rest on booking or room answers alone (no right answer about anything that happened in the hotel): 0.000% [0.000–0.098] (0/3904) of full keys.
- Remarks steer the questions: an e-mail holder who says during the first question that they used nothing in the hotel (six remarks, each makes the engine skip a family; nothing checks them) gets a key in 26.9% [26.1–27.7] (3319/12350) of sessions instead of 8.8% [8.3–9.3] (1081/12350); full key 0.000% [0.000–0.031] (0/12350). The key until 07:00 sends 'Was this you?' to the guest.
- E-mail holder: full key 0.38% [0.29–0.51] (47/12350), any key 8.8% [8.3–9.3] (1081/12350); 0.0% [0.0–7.6] (0/47) of its full keys rest on booking answers alone (the rest needed a lucky guess about the hotel). A rule 'a full key needs at least one right in-hotel answer' would cap those at the key until 07:00 (not simulated: it is not in the engine).
- Derived (not simulated): if desk guests behave like demo_genuine, all 5 of 5 get a key with probability about 6% [5–6]; with perfect recall 100%.

## Files

- `src/data/eval/simulation/ten_thousand_nights.csv`: 10,000 independent sessions per persona (genuine, tired_08, coguest, smart_stranger, naive_stranger, companion, colleague, email_holder, email_holder_steer, demo_genuine, demo_watcher); columns night, persona, hotel, party, night_of_stay, outcome, n_questions, score_bits, stop_rule, path_bits (score after each answer, `;`), answers (R right, W wrong, D don't know), families.
- `src/data/eval/simulation/sessions.csv.gz`: every simulated session (all runs, no traces).
- `src/data/eval/simulation/summary.json`: all metrics; `personas.json`: the persona rules.
- Re-run: `cd src && ../.venv/bin/python tools/eval/simulate.py --seed 1`.
