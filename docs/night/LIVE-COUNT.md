VERDICT: leak; HEMY_EXTRA_QUESTIONS=0
Sat 5 Dec 2026, 05:52 CET

**Read this before acting on the line above.** The verdict is what my rule (fixed at 05:21, before measuring) gives, and I apply it as written. But: (1) the question the verifier raised at 03:40, the number of questions in all-"I don't know" sessions, is **the same** for occupied and empty rooms in live mode, with HEMY_EXTRA_QUESTIONS=2 and with 0. (2) The rule fires on other things: which kinds of question came (and so the open question's kind) between booked rooms and empty rooms on floors 1-4, and the mean count of random-tap sessions. (3) **Every one of these hits fires just the same with HEMY_EXTRA_QUESTIONS=0** (trial 2), so switching to 0 does not remove them; the random-tap difference even flips direction between the two trials. My reading is that they come from small samples and from how I chose the occupied rooms, not from occupancy. The evidence is set out below; the lead decides.

# Live question count: can a stranger at the screen tell an occupied room from an empty one?

Job of the "live question count" agent. Trial of the released tree on 127.0.0.1:8094, live mode, Apertus on the Mac Studio (127.0.0.1:18091), scratch data and state under /tmp/claude-1000/s/965696757333/scratchpad/morning/count. Nothing in src was changed; in state only what a trial on its own port writes (release.sh's snapshot state/release-8094, its pid file and state/server-8094.log).

## The rule (fixed at 05:21, before any measurement)

I compare, floor by floor, sessions on occupied rooms with sessions on rooms that are empty tonight (and, as an extra group, numbers that are no room and floors with no stay). Everything is measured only from what the robot's browser receives. I call it a **leak** if any of these holds for a comparison with at least 6 sessions in each group:

- **L1, count.** The mean number of questions differs by 0.5 questions or more between the occupied group and the empty group on the same floor.
- **L2, a sign that never crosses.** A question count, a question kind, or the presence of the open question occurs in at least 3 sessions of one group (or in at least half of them) and in none of the other group's sessions on the same floor.
- **L3, result body.** For sessions that end with the same decision (all-"I don't know" sessions should all end with the night manager), the result bodies differ in anything but ids, session tokens and time stamps (masked before comparing).
- **L4, time.** The median time from the last answer to the result, or the median wait between an answer and the next question, differs by 0.5 s or more and by 25% or more between the groups. (A person standing at a screen will not notice less than half a second.)

**unclear** if a group ends up with fewer than 6 sessions, or if the trial does not behave like the real server (for example the model server fails during the run). **same** otherwise.

The verdict line is "VERDICT: same; HEMY_EXTRA_QUESTIONS=2" for same, and "HEMY_EXTRA_QUESTIONS=0" with leak or unclear. Case (f) (a second trial with HEMY_EXTRA_QUESTIONS=0) is judged by the same rule and reported separately, so the lead knows whether the fallback line is clean.

Random taps (case e) can give an occupied room a key by luck; that is a false positive, not a tell of this check. I count it and report it, but L3 is applied only within one decision.

## Progress

- 05:21 rule written; reading the engine and the kiosk routes.
- 05:21 trial 1 up on 8094 (live, Mac Studio model, settings = the real server's three lines; every other setting default, so HEMY_EXTRA_QUESTIONS=2, HEMY_DECOY_DONOR=floor). Demo clock set to 23:30 (hotel night 2026-12-05). 8 desk check-ins with 3-4 varied events each: rooms 510, 602, 603, 605, 709, 710, 903, 910 (floors 5, 6, 7, 9; floor 8 stays empty). The seed's booked stays fill floors 1-4 except 106, 110, 210, 305, 401.
- 05:23 pilot (104 occupied, 106 empty, all "I don't know"): both 8 questions, same families in the same order, same HUMAN body, open question on both. 84 sessions queued, 2 at a time (about 23 s each).
- 05:39 trial 1 done: 84 sessions, 0 errors. All-"I don't know" counts equal (booked floors 8.00 vs 8.00, desk floors 7.80 vs 7.70). The rule fires twice elsewhere: L2 on the open question's kind (bar 3/10 empty, 0/10 occupied, floors 1-4) and L1 on random taps (mean 2.67 vs 3.33). Details below.
- 05:42 trial 2 (HEMY_EXTRA_QUESTIONS=0, same check-ins in the same rooms, fresh data) started: 46 sessions.
- Method note: the staff "Fresh try" (`POST /api/staff/reset {room, templates, key}`) clears the used questions of an occupied room only; an empty room's used questions (owner `room:R@night`) stay. So that every empty-room session is a first try too, my driver also deletes that owner's rows in `used_templates` and `parked` of my scratch state before each session.
- 05:50 trial 2 done: 46 sessions, 0 errors. 05:51-05:53 12 more all-"I don't know" sessions on trial 2, on occupied rooms of floors 1-4 with thin records (0-2 events), to check my own choice of rich rooms for case (a). 05:58 trial stopped; ports 8094 and 18094 free, no driver left running.

## Set-up as run

- Both trials: the released tree (release.sh --port 8094 copies src into state/release-8094), live mode, `--llm http://127.0.0.1:18091/v1` (Mac Studio), `HEMY_STAFF_TOKEN=off` (trial only), fresh scratch data from the seed, demo clock 23:30, the same 8 desk check-ins in the same rooms (510, 602, 603, 605, 709, 710, 903, 910; 1-2 adults, one family with a child in 710; 3-4 varied events each: minibar item, bar or restaurant or room-service order, a request, a Hemy topic).
- Trial 1: the real server's three lines only (HEMY_EXTRA_QUESTIONS=2 by default). Trial 2: the same plus HEMY_EXTRA_QUESTIONS=0.
- Driver: /tmp/claude-1000/s/965696757333/scratchpad/morning/count/drive.py, the robot screen's public routes in the robot's order: `POST /api/lostkey/start`, `GET /question`, `POST /answer` (option `dk`, or a random option, `response_ms` 2500), for spoken answers `POST /spoken` with the text "I don't know" and then `/answer` with the option the reply names (as the robot does after Yes), then `POST /open` and, if an open question came, `POST /open-answer` with `via: skip`. 2 sessions at a time, never 2 on one room, cases shuffled so that model speed drifts hit every case alike. Before every session: the staff "Fresh try" for the room, plus the clean-up of an empty room's used questions (see the method note above). Raw records: t1.jsonl, t2.jsonl, t2x.jsonl in the scratch folder; analysis: analyze.py, t1.analysis.txt, t2.analysis.txt.
- Recorded per session only what the browser gets: the number of questions, the `n`/`max` shown, the question texts and option labels, whether the open question came and its kind and text, the result body with the call id masked, and the time of every call. The question family (bar, minibar, booking ...) I read from my scratch database to name what the texts show; a person at the screen sees the same thing as words ("What did you order at the bar?").
- Rooms: (a) booked stays with 3-5 events on floors 1-4: 104, 105, 107, 108, 201, 205, 309, 404, 407, 409. (c, floors 1-4) every room that is empty there: 106, 110, 210, 305, 401 (two sessions each). (b) desk stays on floors 6 and 7: 602, 603, 605, 709, 710. (c, floors 6-7) empty: 601, 604, 606-610, 701-708. (d) floor 8 (no stay at all): 801, 804, 807; numbers that are no room: 150, 999, 1234 (the start route takes all three).

## Results, trial 1 (HEMY_EXTRA_QUESTIONS=2, the real server's line)

| case | n | question counts | mean | open question shown | median last answer -> result | median answer -> next question | median total | outcome |
|---|---|---|---|---|---|---|---|---|
| (a) occupied, booked, rich record, floors 1-4, "I don't know" | 10 | 8 questions: 10 | 8.00 | 10/10 | 0.96 s | 2.71 s | 21.7 s | HUMAN 10/10 |
| (c) empty, floors 1-4, "I don't know" | 10 | 8: 10 | 8.00 | 10/10 | 0.97 s | 2.67 s | 20.5 s | HUMAN 10/10 |
| (b) occupied, desk guest, floors 6-7, "I don't know" | 10 | 7: 2, 8: 8 | 7.80 | 10/10 | 0.94 s | 2.21 s | 18.8 s | HUMAN 10/10 |
| (c) empty, floors 6-7, "I don't know" | 10 | 7: 3, 8: 7 | 7.70 | 10/10 | 0.98 s | 2.34 s | 18.5 s | HUMAN 10/10 |
| (d) floor 8, no stay on the floor | 3 | 8: 3 | 8.00 | 3/3 | 1.01 s | 2.65 s | 20.9 s | HUMAN 3/3 |
| (d) no such room (150, 999, 1234) | 3 | 8: 3 | 8.00 | 3/3 | 0.97 s | 2.89 s | 21.3 s | HUMAN 3/3 |
| (e) occupied desk rooms, random taps | 15 | 1: 2, 2: 9, 4: 3, 8: 1 | 2.67 | 15/15 | 0.96 s | 2.95 s | 7.1 s | HUMAN 15/15 |
| (e) empty floors 6-7, random taps | 15 | 2: 8, 3: 1, 4: 2, 5: 3, 8: 1 | 3.33 | 15/15 | 0.94 s | 2.91 s | 7.6 s | HUMAN 15/15 |
| spoken "I don't know", occupied 603/710 | 4 | 7: 2, 8: 2 | 7.50 | 4/4 | 0.96 s | 2.02 s | 24.4 s | HUMAN 4/4 |
| spoken "I don't know", empty 606/703 | 4 | 8: 4 | 8.00 | 4/4 | 0.95 s | 1.52 s | 23.5 s | HUMAN 4/4 |

Floor by floor, all "I don't know": floor 1 occupied 8,8,8,8 / empty 8,8,8,8; floor 2 8,8 / 8,8; floor 3 8 / 8,8; floor 4 8,8,8 / 8,8; floor 6 occupied 8 x6 / empty 8 x5; floor 7 occupied 7,7,8,8 / empty 7,7,7,8,8.

## Results, trial 2 (HEMY_EXTRA_QUESTIONS=0, case f)

| case | n | question counts | mean | open question shown | median last answer -> result | median answer -> next question | median total | outcome |
|---|---|---|---|---|---|---|---|---|
| (a) occupied, booked, rich, floors 1-4, "I don't know" | 7 | 6: 7 | 6.00 | 7/7 | 0.93 s | 2.60 s | 16.4 s | HUMAN 7/7 |
| extra: occupied, booked, thin record (0-2 events), floors 1-4 | 12 | 6: 12 | 6.00 | 12/12 | 0.99 s | 2.70 s | 17.0 s | HUMAN 12/12 |
| (c) empty, floors 1-4, "I don't know" | 7 | 6: 7 | 6.00 | 7/7 | 0.98 s | 2.59 s | 17.3 s | HUMAN 7/7 |
| (b) occupied desk, floors 6-7, "I don't know" | 6 | 6: 6 | 6.00 | 6/6 | 0.97 s | 2.60 s | 16.1 s | HUMAN 6/6 |
| (c) empty, floors 6-7, "I don't know" | 6 | 6: 6 | 6.00 | 6/6 | 0.96 s | 2.35 s | 16.1 s | HUMAN 6/6 |
| (e) occupied desk, random taps | 10 | 1: 1, 2: 3, 3: 1, 4: 2, 5: 2, 6: 1 | 3.40 | 10/10 | 0.96 s | 2.57 s | 7.0 s | HUMAN 10/10 |
| (e) empty floors 6-7, random taps | 10 | 2: 7, 3: 1, 4: 2 | 2.50 | 10/10 | 0.97 s | 2.65 s | 6.8 s | HUMAN 10/10 |

## The rule applied, as written

| check | trial 1 (=2) | trial 2 (=0) |
|---|---|---|
| L1 count, all "I don't know", same floors | same: 8.00 vs 8.00 (floors 1-4, n=10/10); 7.80 vs 7.70 (floors 6-7, n=10/10) | same: 6.00 vs 6.00 (n=7/7); 6.00 vs 6.00 (n=6/6) |
| L1 count, random taps (case e) | **fires**: 2.67 (occupied, n=15) vs 3.33 (empty, n=15), difference 0.67 | **fires**: 3.40 (occupied, n=10) vs 2.50 (empty, n=10), difference 0.90, **the other way round** |
| L2 never-crossing signs, all "I don't know", floors 1-4 | **fires**: open question of kind "bar" in 3/10 empty, 0/10 occupied | **fires**: a bar question in 4/7 occupied, 0/7 empty; a "charges" question in 5/7 empty, 0/7 occupied |
| L2, all "I don't know", floors 6-7 | nothing | nothing |
| L2, random taps | fires: 5 questions in 3/15 empty, 0/15 occupied | nothing |
| L3 result body | same: one HUMAN body in all 84 sessions (call id masked); the open-answer reply is one body too | same: one body in all 58 sessions |
| L4 last answer -> result; answer -> next question | same everywhere (all medians 0.93-1.01 s and 2.2-2.95 s; differences 0.01-0.13 s) | same |

So the rule gives **leak** in both trials, and the hits are the same kinds with 2 and with 0. That is why the first line names HEMY_EXTRA_QUESTIONS=0 only because the format asks for it: by this measurement 0 is not cleaner than 2.

## What I make of the hits (my reading; the rule above is what decides the line)

1. **The count, the thing the 03:40 finding was about, is clean live.** All "I don't know" (taps and spoken): 49 occupied-room sessions and 43 empty-room, empty-floor or no-room sessions, every floor, both settings: the occupied and empty counts are the same on every floor (8 or 7-8 with =2, always 6 with =0). The donor rule from the fixer works in live mode. Note that with 3-4 desk events a desk stay gave 7-8 questions, not the 4-5 that FIX.md item 1 expected for thin records; with a desk guest who has only 1 event the count may drop, and then the empty rooms on that floor follow whichever neighbour lends them questions.
2. **Kinds of question, floors 1-4.** The empty rooms there are only five (106, 110, 210, 305, 401), so the empty group has five donors, fixed for the night by a key drawn at server start. Their family mix follows those five donors: in trial 1 they gave bar questions in 2/10 sessions, in trial 2 (new key, other donors) in 0/7. My occupied group (a) was chosen for rich records (3-5 events), which carry more bar questions. When I add 12 occupied rooms with thin records on the same floors, "charges" questions appear for occupied rooms too (6/12), so that sign crosses; "bar" still does not (7/19 occupied, 0/7 empty in trial 2). By the code, a donor is drawn uniformly from the stays on the floor, so over many empty rooms their mix equals the floor's average stay; with five empty rooms I cannot show that in one morning. A stranger who walks along a floor sees each room once and has no reference for what that room's stay would give.
3. **Random taps.** The mean count goes one way in trial 1 and the other way in trial 2; pooled over both trials (the setting does not matter here, only 2 of 50 sessions passed 6 questions) it is 74/25 = 2.96 occupied against 75/25 = 3.00 empty. **One real sign:** a session that ended after a single question happened 3 times in 25 occupied random-tap sessions and 0 times in 25 empty ones; all three are room 710 (2 adults and a child), where a wrong tap on the party-size question weighs -4.64 bits and alone crosses the night-manager bar (-4.32). In empty rooms the decoy's party size is drawn from the hotel's population, so a rare party size (with its heavy wrong weight) is drawn rarely. That is a weak, room-specific tell: "the session ended after one question" is more likely for a room where an unusual party actually stays. It has nothing to do with HEMY_EXTRA_QUESTIONS. Not measured: how often a decoy draws such a party size.
4. **No random-tap session got a key** (25 occupied, 0 keys).

## Other tells and observations

- **Result body:** one HUMAN body for every session of both trials (title, message, night number, `help` with `state: calling`, `wait_s: 60`; only the call id differs). The open question's reply ("thanks") is one body too, after a median 0.66 s for every case.
- **Open question:** shown in 142 of 142 sessions (every session that had an answer), occupied and empty alike. Its kind follows the families shown before (`open_answers.pick_kind`), so it carries exactly the information of point 2 and nothing more.
- **Timing:** no difference a person could notice. Last answer -> result 0.93-1.01 s in every group. Answer -> next question 2.2-2.95 s (the model's choose and phrase), same for both. Not in the rule but measured: time to the first question 2.69 vs 2.73 s (trial 1, floors 1-4), 2.66 vs 2.03 s (trial 2, n=7 each), 2.66 s for the 12 thin occupied rooms; I read that as model noise. One empty-room session in trial 2 (floor 3) took 7.5 s for 6 questions, much faster than the rest; I did not look into why (a model fallback would explain it).
- **Spoken answers (8 sessions):** the `/spoken` reply for "I don't know" was the same body for occupied and empty rooms ("I understood: “I don't know”.", heard = the "I don't know" option), every one after 0.90-1.02 s. The 0.5 s difference in the median wait for the next question between the two spoken groups has n=4 each, under my minimum of 6; in the tap groups the same wait does not differ.
- **Numbers that are no room** (150, 999, 1234) and **an empty floor** (8) behave like any room: 8 questions, the same body. The start route accepts a four-digit number; I did not check whether the robot screen's keypad lets one type it.
- **For the desk test (not a stranger's tell):** the staff "Fresh try" restores the used questions of an occupied room only. An empty room's used questions stay for the night, so if impostors try the same empty room twice at the desk, the second gets fewer questions. Give each impostor attempt on an empty room its own room number, or count those sessions with that in mind.

## Limits of this check

- 84 + 46 + 12 = 142 sessions, 0 errors; the groups are 6-15 sessions each. Signs that occur in 10-30% of sessions can appear or vanish by chance at this size, which is what I think happened with the kinds of question; the rule I fixed at 05:21 does not allow for chance, and I applied it as written anyway.
- Only five empty rooms on floors 1-4 exist in the seed, so the empty group there has only five donors.
- The model was the Mac Studio's (Metal), not the laptop's llama.cpp the real server uses; a small share of answers differs between the two.
- The trial had HEMY_TEST_SWITCHES=on (the real server gets off); I drove the routes directly, not through a browser, so the robot screen's own pacing, animations and the voice service are not in the times. The spoken check sent the transcript text; no audio, no voice service.
- One desk layout (8 guests, 3-4 events each, one family). Thinner desk records (1 event) or many more desk guests on a floor were not tried.
- Not done: random taps on booked floors 1-4, more than 6 sessions for case (d), the German, French and Italian screens.

---
**The lead's ruling (Sat 5 Dec, 07:23):** the first line follows the format this check was given. Read as a whole, this check found no tell in the number of questions, and nothing that `HEMY_EXTRA_QUESTIONS=0` would remove. The real server keeps `HEMY_EXTRA_QUESTIONS=2`; the product column of the evaluation is A (B if the captain rules for the stay fact). See `REMEASURE.md`, last section.
