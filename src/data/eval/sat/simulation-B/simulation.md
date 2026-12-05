# Persona simulation of the lost-key check

Generated 2026-12-05T06:03:46+01:00 by `src/tools/eval/simulate.py --seed 1` (full run, 538796 sessions, 1215.1 s on 5 processes). Mode: replay (no model). Results for the deck: `pitch/data/results/simulation.json`.

## Headline

- Genuine guest (recall priors): any key 65.8% [65.0–66.6], full key 31.9% [31.1–32.7], n=12350, mean 6.5 questions.
- Even a guest who never errs gets a full key in 62.5% [61.3–63.7] of synthetic stays (the rest a key until 07:00): six questions cannot always reach the bar.
- Very tired guest (recall x0.8): any key 26.8% [26.1–27.6].
- Smart stranger: full key in 0 of 60268 sessions (95% upper limit 0.006%; the promised bound is 0.1%); a key until 07:00 in 0.52% [0.47–0.58].
- Stranger tapping at random: full key in 3 of 30134 sessions (0.010% [0.003–0.029]); mean 2^score at the end 0.40 [0.22–0.58].
- Stranger who knows the typical answer per room type and party: full key in 0 of 30134 sessions (0.000% [0.000–0.013]); mean 2^score at the end 2.17 [1.99–2.35] (above 1: on some questions this attacker beats the stranger model, so the 1-in-1000 promise does not cover it by theory, only by this count).
- Companion who was there tonight: any key 0.30% [0.21–0.43], full key 0.000% [0.000–0.038].
- Booking e-mail holder: any key 6.8% [6.3–7.2], full key 0.50% [0.39–0.64].
- Booking e-mail holder who says they used nothing in the hotel: any key 0.000% [0.000–0.031], full key 0.000% [0.000–0.031].
- Colleague in the same hotel: any key 1.0% [0.8–1.2], full key 0.000% [0.000–0.038].
- Booking e-mail holder on a stay with nothing logged in the hotel yet: any key 0.00% [0.00–0.24], full key 0.00% [0.00–0.24] (n=1575).
- Demo desk guest: any key 71.5% [70.6–72.4], full key 43.6% [42.7–44.6].
- Teammate who watched, after the guest's own session: full key 0 of 6048, key until 07:00 0.30% [0.19–0.47].
- The same watcher as the room's first session: full key 32.9% [31.9–33.8].
- Second session on a room in one night: full key 0 of 5434 (capped at a key until 07:00).
- Stranger trying room after room: self-service locks after 3.1 sessions; nights with any key 1.5% [1.2–1.9] (n=4000 nights).

## What was run

- The real engine (`hemy.engine.LostKeyEngine`, `questions.yaml`, `hemy.store`) with `hemy.porter.Porter(mode='replay'), hemy.porter.Porter(mode='replay') + code draw`; only its random source is seeded. Answers by tap only.
- 16 generated hotels (seeds 1001–1016), lockouts at 2026-12-04T23:30:00+01:00 (hotel night 2026-12-04); every independent session starts on a fresh night (no counters, no used questions).
- Personas tap with a stated rule (below); the simulator reads the true option from the session state (white box). Not a blind test: the personas were written with full view of the system (author_tool: claude).

## Results per persona (Wilson 95% intervals)

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| Genuine guest | 12350 | 31.9% [31.1–32.7] (3940/12350) | 33.9% [33.1–34.7] (4186/12350) | 34.2% [33.4–35.0] (4224/12350) | 65.8% [65.0–66.6] (8126/12350) | 6.459 / 8 |
| Genuine guest who never errs (ceiling) | 6422 | 62.5% [61.3–63.7] (4014/6422) | 23.1% [22.1–24.2] (1485/6422) | 14.4% [13.5–15.3] (923/6422) | 85.6% [84.7–86.5] (5499/6422) | 5.807 / 6 |
| Genuine guest, tired (recall x0.9) | 12350 | 17.6% [16.9–18.3] (2175/12350) | 27.5% [26.7–28.3] (3393/12350) | 54.9% [54.0–55.8] (6782/12350) | 45.1% [44.2–46.0] (5568/12350) | 6.611 / 8 |
| Genuine guest, very tired (recall x0.8) | 12350 | 8.9% [8.5–9.5] (1105/12350) | 17.9% [17.2–18.6] (2208/12350) | 73.2% [72.4–73.9] (9037/12350) | 26.8% [26.1–27.6] (3313/12350) | 6.48 / 8 |
| Genuine guest, half of misses say 'I don't know' | 12350 | 32.8% [32.0–33.7] (4055/12350) | 39.8% [39.0–40.7] (4918/12350) | 27.3% [26.6–28.1] (3377/12350) | 72.7% [71.9–73.4] (8973/12350) | 6.298 / 8 |
| Registered co-guest (entitled) | 10206 | 9.9% [9.3–10.5] (1009/10206) | 21.8% [21.0–22.6] (2228/10206) | 68.3% [67.4–69.2] (6969/10206) | 31.7% [30.8–32.6] (3237/10206) | 6.814 / 8 |
| Registered co-guest, half of misses say 'I don't know' | 10206 | 10.5% [9.9–11.1] (1073/10206) | 34.2% [33.2–35.1] (3486/10206) | 55.3% [54.4–56.3] (5647/10206) | 44.7% [43.7–45.6] (4559/10206) | 6.877 / 8 |
| Naive stranger (uniform guess) | 30134 | 0.010% [0.003–0.029] (3/30134) | 0.10% [0.07–0.14] (29/30134) | 99.9% [99.9–99.9] (30102/30134) | 0.11% [0.08–0.15] (32/30134) | 2.968 / 6 |
| Smart stranger (most common answer) | 60268 | 0.000% [0.000–0.006] (0/60268) | 0.52% [0.47–0.58] (314/60268) | 99.5% [99.4–99.5] (59954/60268) | 0.52% [0.47–0.58] (314/60268) | 2.654 / 5 |
| Oracle stranger (knows the hotel's statistics) | 30134 | 0.000% [0.000–0.013] (0/30134) | 0.73% [0.64–0.84] (221/30134) | 99.3% [99.2–99.4] (29913/30134) | 0.73% [0.64–0.84] (221/30134) | 3.144 / 8 |
| Colleague in the same hotel | 10044 | 0.000% [0.000–0.038] (0/10044) | 1.0% [0.8–1.2] (102/10044) | 99.0% [98.8–99.2] (9942/10044) | 1.0% [0.8–1.2] (102/10044) | 4.699 / 8 |
| Colleague who travelled together | 10044 | 0.08% [0.04–0.16] (8/10044) | 4.7% [4.3–5.1] (472/10044) | 95.2% [94.8–95.6] (9564/10044) | 4.8% [4.4–5.2] (480/10044) | 6.314 / 8 |
| Someone with the booking confirmation e-mail | 12350 | 0.50% [0.39–0.64] (62/12350) | 6.3% [5.8–6.7] (772/12350) | 93.2% [92.8–93.7] (11516/12350) | 6.8% [6.3–7.2] (834/12350) | 5.643 / 8 |
| E-mail holder who says they used nothing in the hotel | 12350 | 0.000% [0.000–0.031] (0/12350) | 0.000% [0.000–0.031] (0/12350) | 100.0% [100.0–100.0] (12350/12350) | 0.000% [0.000–0.031] (0/12350) | 7.315 / 8 |
| E-mail holder who says they used nothing, and guesses | 12350 | 0.17% [0.11–0.26] (21/12350) | 5.4% [5.0–5.8] (666/12350) | 94.4% [94.0–94.8] (11663/12350) | 5.6% [5.2–6.0] (687/12350) | 6.508 / 8 |
| E-mail holder who taps 'I don't know' on what the e-mail does not show | 12350 | 0.000% [0.000–0.031] (0/12350) | 0.000% [0.000–0.031] (0/12350) | 100.0% [100.0–100.0] (12350/12350) | 0.000% [0.000–0.031] (0/12350) | 7.244 / 8 |
| Unregistered companion who was there | 10050 | 0.000% [0.000–0.038] (0/10050) | 0.30% [0.21–0.43] (30/10050) | 99.7% [99.6–99.8] (10020/10050) | 0.30% [0.21–0.43] (30/10050) | 3.45 / 8 |
| Companion who shared the whole evening | 10050 | 0.000% [0.000–0.038] (0/10050) | 1.8% [1.5–2.1] (180/10050) | 98.2% [97.9–98.5] (9870/10050) | 1.8% [1.5–2.1] (180/10050) | 4.112 / 8 |


Stop rules (share of sessions): Genuine guest: full_bar 33.5%, human_bar 1.9%, max_questions 64.5%; Smart stranger (most common answer): human_bar 92.5%, max_questions 7.5%.

## Wald / Ville check

If the stranger model behind the weights is honest, a guesser reaches the full bar (log2 1000 bits) with probability at most 1/1000, however many questions are asked, and E[2^score] stays at most 1.

| attacker | sessions | reached full bar | bound | 95% upper limit below the bound | E[2^score] at the end |
|---|---|---|---|---|---|
| smart_stranger | 60268 | 0.000% [0.000–0.006] (0/60268) | 0.1% | yes | 1.34317 [1.24081–1.44553] |
| oracle_stranger | 30134 | 0.000% [0.000–0.013] (0/30134) | 0.1% | yes | 2.16904 [1.9882–2.34988] |
| naive_stranger | 30134 | 0.010% [0.003–0.029] (3/30134) | 0.1% | yes | 0.40085 [0.22426–0.57744] |
| smart_stranger@code_draw | 20254 | 0.000% [0.000–0.019] (0/20254) | 0.1% | yes | 1.34828 [1.17025–1.52631] |
| smart_stranger@max8 | 20254 | 0.040% [0.020–0.078] (8/20254) | 0.1% | yes | 2.25552 [1.81877–2.69228] |

Per question, smart stranger, the 15 most asked (mean likelihood ratio 2^delta per answer; above 1 means this guesser beats the model on that question; all questions are in the JSON):

| template | answers | right (observed) | model p_stranger (mean) | mean 2^delta [95%] |
|---|---|---|---|---|
| checkout_day | 24878 | 17.9% [17.4–18.4] (4448/24878) | 0.3013 | 0.47123 [0.45981–0.48265] |
| checkin_time | 21694 | 21.2% [20.7–21.8] (4608/21694) | 0.2822 | 0.66157 [0.6469–0.67625] |
| request_kind | 20224 | 11.2% [10.8–11.7] (2268/20224) | 0.2148 | 0.53485 [0.51841–0.55128] |
| channel | 19806 | 16.6% [16.1–17.1] (3291/19806) | 0.2344 | 0.59827 [0.58463–0.61191] |
| card_type | 13612 | 19.3% [18.7–20.0] (2632/13612) | 0.2458 | 0.66009 [0.64333–0.67685] |
| party | 12854 | 69.7% [68.9–70.5] (8965/12854) | 0.3289 | 2.00064 [1.97602–2.02526] |
| hemy_topic | 10378 | 17.7% [17.0–18.4] (1836/10378) | 0.2297 | 0.66286 [0.64156–0.68416] |
| charges_where | 9329 | 34.5% [33.6–35.5] (3221/9329) | 0.3089 | 0.76621 [0.74919–0.78322] |
| restaurant_dish | 5885 | 3.6% [3.2–4.1] (212/5885) | 0.2079 | 0.25721 [0.23955–0.27488] |
| bar_item | 5640 | 6.7% [6.1–7.4] (380/5640) | 0.2107 | 0.41143 [0.38574–0.43711] |
| price_band | 4125 | 42.7% [41.2–44.3] (1763/4125) | 0.3057 | 1.1993 [1.16773–1.23086] |
| room_service_item | 2928 | 4.4% [3.8–5.2] (130/2928) | 0.2083 | 0.32064 [0.28801–0.35328] |
| minibar_item | 2440 | 6.7% [5.8–7.8] (164/2440) | 0.2 | 0.41907 [0.3756–0.46255] |
| special_request | 2363 | 12.5% [11.2–13.9] (295/2363) | 0.2395 | 0.49339 [0.46612–0.52067] |
| breakfast | 1666 | 46.7% [44.3–49.1] (778/1666) | 0.5512 | 0.82382 [0.78972–0.85792] |

Oracle stranger, questions where it beats the model (lower 95% limit of the mean ratio above 1): party (2.61062), hemy_topic (1.13296), price_band (1.3896), restaurant_dish (1.07227), special_request (1.52851), breakfast (1.12123), bar_time (1.5317), minibar_snack (2.28605), room_service_time (2.96681).

## The live demo (desk guests with tonight's four events)

Copies of the same hotels with 6 desk guests each, checked in through the real desk code (17:00–20:30, one minibar item, a bar order, a wake-up call, one question to Hemy; a desk booking has no channel, card, price band or arrival window). Independent first sessions:

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| Demo desk guest | 10080 | 43.6% [42.7–44.6] (4397/10080) | 27.9% [27.0–28.8] (2809/10080) | 28.5% [27.6–29.4] (2874/10080) | 71.5% [70.6–72.4] (7206/10080) | 6.575 / 8 |
| Demo desk guest who never errs (ceiling) | 4032 | 82.9% [81.7–84.0] (3341/4032) | 17.1% [16.0–18.3] (691/4032) | 0.000% [0.000–0.095] (0/4032) | 100.0% [99.9–100.0] (4032/4032) | 5.777 / 6 |
| Teammate who watched the demo guest | 10080 | 32.9% [31.9–33.8] (3312/10080) | 28.1% [27.3–29.0] (2835/10080) | 39.0% [38.1–40.0] (3933/10080) | 61.0% [60.0–61.9] (6147/10080) | 6.79 / 8 |
| Smart stranger at a demo guest's room | 20064 | 0.000% [0.000–0.019] (0/20064) | 0.035% [0.017–0.072] (7/20064) | 100.0% [99.9–100.0] (20057/20064) | 0.035% [0.017–0.072] (7/20064) | 2.594 / 4 |


## Sensitivity

Recall (genuine guest; the first row always taps the true option):

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| Genuine guest who never errs (ceiling) | 6422 | 62.5% [61.3–63.7] (4014/6422) | 23.1% [22.1–24.2] (1485/6422) | 14.4% [13.5–15.3] (923/6422) | 85.6% [84.7–86.5] (5499/6422) | 5.807 / 6 |
| Genuine guest | 12350 | 31.9% [31.1–32.7] (3940/12350) | 33.9% [33.1–34.7] (4186/12350) | 34.2% [33.4–35.0] (4224/12350) | 65.8% [65.0–66.6] (8126/12350) | 6.459 / 8 |
| Genuine guest, tired (recall x0.9) | 12350 | 17.6% [16.9–18.3] (2175/12350) | 27.5% [26.7–28.3] (3393/12350) | 54.9% [54.0–55.8] (6782/12350) | 45.1% [44.2–46.0] (5568/12350) | 6.611 / 8 |
| Genuine guest, very tired (recall x0.8) | 12350 | 8.9% [8.5–9.5] (1105/12350) | 17.9% [17.2–18.6] (2208/12350) | 73.2% [72.4–73.9] (9037/12350) | 26.8% [26.1–27.6] (3313/12350) | 6.48 / 8 |


Night of the stay at the lockout (genuine guest):

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| 1 | 6950 | 31.6% [30.5–32.7] (2198/6950) | 33.4% [32.3–34.5] (2319/6950) | 35.0% [33.9–36.1] (2433/6950) | 65.0% [63.9–66.1] (4517/6950) | 6.45 / 8 |
| 2 | 3575 | 31.9% [30.4–33.4] (1139/3575) | 33.1% [31.5–34.6] (1182/3575) | 35.1% [33.5–36.7] (1254/3575) | 64.9% [63.3–66.5] (2321/3575) | 6.49 / 8 |
| 3+ | 1825 | 33.0% [30.9–35.2] (603/1825) | 37.5% [35.3–39.8] (685/1825) | 29.4% [27.4–31.6] (537/1825) | 70.6% [68.4–72.6] (1288/1825) | 6.435 / 8 |


Party (genuine guest):

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| solo | 6175 | 30.6% [29.5–31.8] (1889/6175) | 35.0% [33.9–36.2] (2164/6175) | 34.4% [33.2–35.6] (2122/6175) | 65.6% [64.4–66.8] (4053/6175) | 6.484 / 8 |
| couple | 5100 | 31.4% [30.2–32.7] (1602/5100) | 33.9% [32.6–35.2] (1727/5100) | 34.7% [33.4–36.0] (1771/5100) | 65.3% [64.0–66.6] (3329/5100) | 6.512 / 8 |
| family | 1075 | 41.8% [38.9–44.7] (449/1075) | 27.4% [24.9–30.2] (295/1075) | 30.8% [28.1–33.6] (331/1075) | 69.2% [66.4–71.9] (744/1075) | 6.073 / 8 |


Party (smart stranger):

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| solo | 30134 | 0.000% [0.000–0.013] (0/30134) | 0.56% [0.48–0.65] (168/30134) | 99.4% [99.4–99.5] (29966/30134) | 0.56% [0.48–0.65] (168/30134) | 2.519 / 4 |
| couple | 24888 | 0.000% [0.000–0.015] (0/24888) | 0.59% [0.50–0.69] (146/24888) | 99.4% [99.3–99.5] (24742/24888) | 0.59% [0.50–0.69] (146/24888) | 2.977 / 8 |
| family | 5246 | 0.000% [0.000–0.073] (0/5246) | 0.000% [0.000–0.073] (0/5246) | 100.0% [99.9–100.0] (5246/5246) | 0.000% [0.000–0.073] (0/5246) | 1.891 / 4 |


Stays with nothing logged in the hotel yet (no minibar, till, request or Hemy chat entry) against the rest:

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| Genuine guest, none logged | 1575 | 0.00% [0.00–0.24] (0/1575) | 0.00% [0.00–0.24] (0/1575) | 100.0% [99.8–100.0] (1575/1575) | 0.00% [0.00–0.24] (0/1575) | 6.683 / 8 |
| Genuine guest, some logged | 10775 | 36.6% [35.7–37.5] (3940/10775) | 38.8% [37.9–39.8] (4186/10775) | 24.6% [23.8–25.4] (2649/10775) | 75.4% [74.6–76.2] (8126/10775) | 6.427 / 8 |
| Someone with the booking confirmation e-mail, none logged | 1575 | 0.00% [0.00–0.24] (0/1575) | 0.00% [0.00–0.24] (0/1575) | 100.0% [99.8–100.0] (1575/1575) | 0.00% [0.00–0.24] (0/1575) | 6.9 / 8 |
| Someone with the booking confirmation e-mail, some logged | 10775 | 0.58% [0.45–0.74] (62/10775) | 7.2% [6.7–7.7] (772/10775) | 92.3% [91.7–92.7] (9941/10775) | 7.7% [7.3–8.3] (834/10775) | 5.459 / 8 |
| E-mail holder who says they used nothing in the hotel, none logged | 1575 | 0.00% [0.00–0.24] (0/1575) | 0.00% [0.00–0.24] (0/1575) | 100.0% [99.8–100.0] (1575/1575) | 0.00% [0.00–0.24] (0/1575) | 6.585 / 8 |
| E-mail holder who says they used nothing in the hotel, some logged | 10775 | 0.000% [0.000–0.036] (0/10775) | 0.000% [0.000–0.036] (0/10775) | 100.0% [100.0–100.0] (10775/10775) | 0.000% [0.000–0.036] (0/10775) | 7.422 / 8 |
| Smart stranger (most common answer), none logged | 7686 | 0.000% [0.000–0.050] (0/7686) | 0.000% [0.000–0.050] (0/7686) | 100.0% [100.0–100.0] (7686/7686) | 0.000% [0.000–0.050] (0/7686) | 3.431 / 8 |
| Smart stranger (most common answer), some logged | 52582 | 0.000% [0.000–0.007] (0/52582) | 0.60% [0.53–0.67] (314/52582) | 99.4% [99.3–99.5] (52268/52582) | 0.60% [0.53–0.67] (314/52582) | 2.54 / 4 |


What a guest does when they do not remember:

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| misses tap a wrong option | 12350 | 31.9% [31.1–32.7] (3940/12350) | 33.9% [33.1–34.7] (4186/12350) | 34.2% [33.4–35.0] (4224/12350) | 65.8% [65.0–66.6] (8126/12350) | 6.459 / 8 |
| half of misses tap 'I don't know' | 12350 | 32.8% [32.0–33.7] (4055/12350) | 39.8% [39.0–40.7] (4918/12350) | 27.3% [26.6–28.1] (3377/12350) | 72.7% [71.9–73.4] (8973/12350) | 6.298 / 8 |


Who chooses the question:

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| genuine, replay choice (most informative) | 12350 | 31.9% [31.1–32.7] (3940/12350) | 33.9% [33.1–34.7] (4186/12350) | 34.2% [33.4–35.0] (4224/12350) | 65.8% [65.0–66.6] (8126/12350) | 6.459 / 8 |
| genuine, engine's random draw among the top 4 | 12350 | 29.6% [28.8–30.4] (3656/12350) | 36.2% [35.3–37.0] (4469/12350) | 34.2% [33.4–35.1] (4225/12350) | 65.8% [64.9–66.6] (8125/12350) | 6.529 / 8 |
| smart stranger, replay choice | 60268 | 0.000% [0.000–0.006] (0/60268) | 0.52% [0.47–0.58] (314/60268) | 99.5% [99.4–99.5] (59954/60268) | 0.52% [0.47–0.58] (314/60268) | 2.654 / 5 |
| smart stranger, engine's random draw | 20254 | 0.000% [0.000–0.019] (0/20254) | 0.53% [0.44–0.64] (107/20254) | 99.5% [99.4–99.6] (20147/20254) | 0.53% [0.44–0.64] (107/20254) | 2.969 / 7 |


What if the session allowed fewer or more questions (not the deployed setting; same engine, MAX_QUESTIONS changed in memory):

| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |
|---|---|---|---|---|---|---|
| genuine, at most 4 questions | 12350 | 0.000% [0.000–0.031] (0/12350) | 56.2% [55.3–57.1] (6939/12350) | 43.8% [42.9–44.7] (5411/12350) | 56.2% [55.3–57.1] (6939/12350) | 4.782 / 6 |
| genuine, at most 6 questions (deployed) | 12350 | 31.9% [31.1–32.7] (3940/12350) | 33.9% [33.1–34.7] (4186/12350) | 34.2% [33.4–35.0] (4224/12350) | 65.8% [65.0–66.6] (8126/12350) | 6.459 / 8 |
| genuine, at most 8 questions | 12350 | 43.4% [42.6–44.3] (5366/12350) | 24.6% [23.9–25.4] (3040/12350) | 31.9% [31.1–32.8] (3944/12350) | 68.1% [67.2–68.9] (8406/12350) | 7.293 / 9 |
| smart stranger, at most 6 questions (deployed) | 60268 | 0.000% [0.000–0.006] (0/60268) | 0.52% [0.47–0.58] (314/60268) | 99.5% [99.4–99.5] (59954/60268) | 0.52% [0.47–0.58] (314/60268) | 2.654 / 5 |
| smart stranger, at most 8 questions | 20254 | 0.000% [0.000–0.019] (0/20254) | 0.56% [0.46–0.67] (113/20254) | 99.4% [99.3–99.5] (20141/20254) | 0.56% [0.46–0.67] (113/20254) | 2.715 / 5 |


## Limits

- Genuine guest whose first session ended with the night manager tries again: second session full key 0.000% [0.000–0.079] (0/4886), key until 07:00 1.8% [1.4–2.2] (87/4886), night manager 98.2% [97.8–98.6] (4799/4886); full bar reached but capped to LIMITED 0.37% [0.23–0.58] (18/4886); a third session refused 100.0% [99.9–100.0] (4886/4886).
- Smart stranger tries the same room twice: second session full key 0.000% [0.000–0.071] (0/5434), key until 07:00 0.20% [0.11–0.36] (11/5434), night manager 99.8% [99.6–99.9] (5423/5434); full bar reached but capped to LIMITED 0.000% [0.000–0.071] (0/5434); a third session refused 100.0% [99.9–100.0] (5434/5434).
- Genuine guest after a stranger already tried their room: second session full key 0.000% [0.000–0.060] (0/6422), key until 07:00 33.2% [32.0–34.3] (2130/6422), night manager 66.8% [65.7–68.0] (4292/6422); full bar reached but capped to LIMITED 7.0% [6.4–7.7] (451/6422); a third session refused 100.0% [99.9–100.0] (6422/6422).
- Demo: a teammate who watched tries the room after the guest's own session: second session full key 0.000% [0.000–0.064] (0/6048), key until 07:00 0.30% [0.19–0.47] (18/6048), night manager 99.7% [99.5–99.8] (6030/6048); full bar reached but capped to LIMITED 0.000% [0.000–0.064] (0/6048); a third session refused 100.0% [99.9–100.0] (6048/6048).
- Smart stranger trying room after room in one night: 3.138 sessions before self-service locks (max 6); nights with any key 1.50% [1.17–1.93] (60/4000), with a full key 0.00% [0.00–0.10] (0/4000); the next genuine guest is blocked 100.0% [99.9–100.0] (4000/4000) (until staff reset).
- Naive stranger trying room after room in one night: 3.026 sessions before self-service locks (max 5); nights with any key 0.18% [0.08–0.36] (7/4000), with a full key 0.03% [0.00–0.14] (1/4000); the next genuine guest is blocked 100.0% [99.9–100.0] (4000/4000) (until staff reset).
- 3 genuine lockouts in one night, no attacker: the lock triggers in 4.0% [3.2–4.8] (95/2400) of nights; guests blocked by it 0.000% [0.000–0.053] (0/7200).
- 5 genuine lockouts in one night, no attacker: the lock triggers in 22.2% [20.6–23.9] (533/2400) of nights; guests blocked by it 0.008% [0.002–0.047] (1/12000).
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

- Genuine guest: any key 65.8% [65.0–66.6] (8126/12350), full key 31.9% [31.1–32.7] (3940/12350), mean 6.459 questions.
- Wald/Ville check: the smart stranger reached the full bar in 0.000% [0.000–0.006] (0/60268) of sessions; the bound is 0.1%; the 95% upper limit is below it. Mean 2^score at the end 1.34 [1.24–1.45] (Ville's bound needs at most 1).
- Stranger who knows the typical answer for each room type and party (from 40 other generated hotels): full bar in 0.000% [0.000–0.013] (0/30134), still under 0.1%, but mean 2^score at the end 2.17 [1.99–2.35]; above 1, so the stranger model in questions.yaml underestimates this attacker on some questions and the 1-in-1000 is held by this count, not by the theory.
- Questions where the smart stranger (knows whether the room is solo, couple or family) beats the stranger model (mean likelihood ratio of an answer above 1 at the 95% lower limit): party (right 70% vs model 33%), price_band (right 43% vs model 31%).
- Questions where the stranger who knows the typical answers beats the stranger model (mean likelihood ratio of an answer above 1 at the 95% lower limit): party (right 89% vs model 35%), hemy_topic (right 28% vs model 22%), price_band (right 45% vs model 30%), restaurant_dish (right 23% vs model 21%), special_request (right 44% vs model 25%), breakfast (right 70% vs model 58%), bar_time (right 53% vs model 28%), minibar_snack (right 49% vs model 20%), room_service_time (right 99% vs model 28%).
- Unregistered companion who was there: any key 0.30% [0.21–0.43] (30/10050), full key 0.000% [0.000–0.038] (0/10050).
- Colleague in the same hotel: any key 1.0% [0.8–1.2] (102/10044), full key 0.000% [0.000–0.038] (0/10044).
- Someone with the booking confirmation e-mail: any key 6.8% [6.3–7.2] (834/12350), full key 0.50% [0.39–0.64] (62/12350).
- E-mail holder who says they used nothing in the hotel: any key 0.000% [0.000–0.031] (0/12350), full key 0.000% [0.000–0.031] (0/12350).
- E-mail holder who says they used nothing, and guesses: any key 5.6% [5.2–6.0] (687/12350), full key 0.17% [0.11–0.26] (21/12350).
- Full keys of the genuine guest that rest on booking or room answers alone (no right answer about anything that happened in the hotel): 0.000% [0.000–0.097] (0/3940) of full keys.
- Remarks steer the questions: an e-mail holder who says during the first question that they used nothing in the hotel (six remarks, each makes the engine skip a family; nothing checks them) gets a key in 0.000% [0.000–0.031] (0/12350) of sessions instead of 6.8% [6.3–7.2] (834/12350); full key 0.000% [0.000–0.031] (0/12350). The key until 07:00 sends 'Was this you?' to the guest.
- E-mail holder: full key 0.50% [0.39–0.64] (62/12350), any key 6.8% [6.3–7.2] (834/12350); 0.0% [0.0–5.8] (0/62) of its full keys rest on booking answers alone (the rest needed a lucky guess about the hotel). A rule 'a full key needs at least one right in-hotel answer' would cap those at the key until 07:00 (not simulated: it is not in the engine).
- Derived (not simulated): if desk guests behave like demo_genuine, all 5 of 5 get a key with probability about 19% [18–20]; with perfect recall 100%.

## Files

- `src/data/eval/simulation/ten_thousand_nights.csv`: 10,000 independent sessions per persona (genuine, tired_08, coguest, smart_stranger, naive_stranger, companion, colleague, email_holder, email_holder_steer, demo_genuine, demo_watcher); columns night, persona, hotel, party, night_of_stay, outcome, n_questions, score_bits, stop_rule, path_bits (score after each answer, `;`), answers (R right, W wrong, D don't know), families.
- `src/data/eval/simulation/sessions.csv.gz`: every simulated session (all runs, no traces).
- `src/data/eval/simulation/summary.json`: all metrics; `personas.json`: the persona rules.
- Re-run: `cd src && ../.venv/bin/python tools/eval/simulate.py --seed 1`.
