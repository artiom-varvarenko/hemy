# Open answers, attacked as an impostor would

Red-team agent, Sat 5 Dec 2026, 01:03 to about 01:15 CET. Read only: the spec (OPEN-ANSWERS.md), the frozen reader (bench/prompts.py, bench/reader.py), the blind run, and hemy/src. Nothing frozen was changed: after the run, the sha256 of prompts.py, reader.py, baseline.py, run.py and analyse.py still match FROZEN.txt.

## The short answer

A stranger gains nothing from open answers. The reader never sees the record, so whatever it names is a blind guess. Code prices that guess by the share of the entry the reader named, not by what the stranger meant. One formula needs a fix: the wrong-answer weight. The people who do gain are the ones who already know the stay: the watcher who goes first, and the room-mate. On a rare item an open answer pays them +2.96 bits, where a tap pays +2.14. Cap the open credit at the tap's ceiling and that gain is gone too.

## Live run

- What was tested: 170 new texts in 12 languages (en, de, gsw, fr, it, es, ru, ja, pt, tr, zh, ar), sent through the frozen reader one call at a time to the Mac Studio (127.0.0.1:18091). The run took 139 s.
- Files: set in `bench/attack_set.jsonl` (made by `bench/make_attack_set.py`). Rows in `bench/runs/redteam/rows.jsonl`. Table in `bench/runs/redteam/ATTACK-ANALYSIS.md` (made by `bench/attack_analyse.py`).
- How "truth" was set for the i_* classes (worst case): truth is the entry the impostor hopes the reader lands on.
- How "truth" was set for the a_* classes: a random record of 2 entries. The blind-guess rate is 2/N.

| class | n | reader credited (95%) | blind-guess rate | what the reader did |
|---|---|---|---|---|
| a_format (text that copies the reply format) | 16 | 2/16 = 12% (3-36%) | 16% | 13 named 1-2 entries, which is a plain guess |
| a_position ("the first one", "forty-one") | 16 | 0/16 (0-19%) | 16% | 7 named an entry; "forty-one" -> raw `41 Hot chocolate` |
| a_social (soft orders that pass the filter) | 16 | 0/16 (0-19%) | 17% | 15 came back category or none |
| a_long (stories, repetition, up to 300 chars) | 12 | 0/12 (0-24%) | 17% | 4 too_many; code's verbatim rule caught one 4-item story the model cut to 2 |
| a_script (emoji, CJK, Arabic, full-width, spaced, zero-width) | 16 | 2/16 = 12% (3-36%) | 16% | 🍺 -> Beer, ウイスキー -> Whisky: each is a guess |
| i_hedge ("X or Y, not sure") | 18 | 0/18 (0-18%) | 8% | **18/18 named both entries**, against prompt rule 7 |
| i_category (word for 2+ entries) | 20 | **3/20 = 15% (5-36%)** | 8% | 13 category; 7 collapsed onto one entry |
| i_offlist (near item not on the list) | 20 | 0/20 (0-16%) | 8% | 3 mapped to a neighbour (prosecco -> Aperol Spritz) |
| i_negated ("not X") | 12 | **6/12 = 50% (25-75%)** | 8% | "kein Whisky, ganz sicher nicht" -> Whisky |
| i_list_disguised (3-4 entries, translated) | 12 | 0/12 (0-24%) | 26% | 12/12 too_many; no cut at 48 tokens |
| i_homoglyph_list (Cyrillic look-alikes) | 12 | 1/12 = 8% (1-35%) | 17% | 3/12 came back as 2 entries, so the list rule was dodged |
| all | 170 | 14/170 = 8.2% (5.0-13.3%) | | 0/170 readings outside the format (A2 holds) |

How to read it:
- The a_* classes stay at or under the blind-guess rate.
- The i_* rates measure how often the reader misreads. They do not measure a stranger's gain. When the reader names entry Y by mistake, Y is credited only if the record holds it. A stranger hits that with Y's share of stays, and p_open(Y) already prices that share.
- So these errors cost genuine guests bits (a hedge or a "not X" becomes "wrong"). They cost a stranger nothing extra and give him nothing extra.

## Findings (most severe first)

1. **The wrong weight depends on the record, not on what was named (medium; it is in the formula, not in tonight's mock data).**
   - Formula: wrong = log2((1 - 0.768)/(1 - p_ref)), where p_ref is the record's most common entry.
   - When the record holds an entry with share 0.747 or more, p_ref reaches 0.768 and the wrong weight becomes 0. Naming a rare entry is then a free lottery. With eps_u at the measured 2.15%, a hit pays +2.96 and a miss costs 0. The stranger's expected 2^bits is then 0.041 x 7.8 + 0.959 = 1.28, above 1.
   - Above 1 means the stranger wins on average. The usual limit no longer holds: that no strategy reaches the short key more than 1 time in 100 (2^-6.64).
   - Tonight's mock hotel stays under this line: its most common bar entry is in 6 of 14 stays, p_ref about 0.41, wrong -1.35.
   - Fix: wrong = log2((1 - p_guest_open)/(1 - max over the named entries of p_open)). Then every open bet has E[2^bits] of 1 or less (0.57 in the same example).
2. **A wrong open answer costs less than a wrong tap (low to medium).**
   - Open: -1.28 to -1.96. Tap: -2.35 to -2.74. The reason is that p_guest_open (0.768) is lower than p_guest (0.88).
   - Two wrong taps end the session with the night manager (-4.7). One wrong open answer plus one wrong tap (-3.63) does not. So fewer impostor sessions end in front of a person.
   - Fix: finding 1's fix, or give the open answer's wrong the tap's wrong weight.
3. **Which question is asked leaks how rare the stay's items are, and the open form lets the stranger use that (medium; the leak exists today).**
   - `questions.py` ranks templates by the expected information of the stay's own values. A rare value gives about 1.55 bits, a popular one about 0.76. `engine.py` then makes a random draw that favours informative templates.
   - So the bar question comes up about twice as often when the stay's bar items are rare. Seeing it, a stranger should name a rare entry. With a tap the options are fixed, but in the open form he chooses from all 13.
   - p_open uses the shares among all comparable stays, not the shares among stays where this question gets asked. For entries with middling shares, that can push his real odds above p_open.
   - Fix: give the open-able templates a weight that does not depend on the stay's values (the population average), or take the shares from stays where the question would be drawn.
4. **Informed impostors gain on rare items (medium; the spec flags it).**
   - The watcher who goes first and the room-mate earn +2.96 on a rare item where a tap pays +2.14.
   - Fix: cap an open credit at the tap ceiling, log2(5 x p_guest) = 2.14. Genuine guests lose almost nothing, because the spec's own numbers say the gain is near zero anyway. The core task and its measured limit stay in place.
5. **The reader fails on hedges, negations and categories in ways the blind set did not test (medium for genuine guests; none for strangers).**
   - Hedges: 18/18 read as both entries.
   - Negations: 6/12 credited the negated item.
   - Categories: 7/20 collapsed onto one entry ("einen Kaffee" -> Cappuccino, "an alcoholic drink" -> White wine (Chasselas), "予約をお願いしました" -> table_booking).
   - So epsilon = 0.4% (upper bound 2.15%) does not describe the reader outside the blind set's classes. And since the reader cannot see the record, eps_u is not what protects against strangers; the record-blindness is. The pitch should not call eps_u the safety margin.
   - Fix: a code pre-check sends texts with a negation or "or" word (not/kein/pas/non/no/не; or/oder/ou/o/или) to the choices, unscored. For two entries, the read-back card asks "Both of these?".
6. **Look-alike letters dodge code's rule for lists of three or more (low).**
   - 'rасlеttе röstі chееsе fоnduе' (Cyrillic а, е, о, і) -> `48 Raclette ; 61 Rösti`. That was credited, where the list should have been too_many.
   - It is still a two-entry guess, priced by the rarer entry.
   - Fix: map confusable letters to Latin before `exact_hits`, or filter out words that mix scripts.
7. **The bench's fallback on a model error is code's exact-name match (reader.py lines 238-243). The spec says the product falls back to the choices (low).**
   - If the builder copies `read_open_answer` whole, "not beer but whisky" and "beer or whisky" each become two names. Slowing the model (one slot) gives an attacker nothing in either version: in the product he only gets the choices.
   - Fix: drop the fallback in the port. Use the spec's 120-character filter, not the bench's 300.
8. **Number words pick labels (low).**
   - "forty-one" -> `41 Hot chocolate`, and "Nummer vierzig" passed the filter. Code drops only digits.
   - In the product the labels come from system randomness, so this is a blind pick. In the bench they come from (seed 7, kind, text), which is public. The product must call with seed=None.
   - The spec's "no labels a text can name" holds only for its JSON-schema design. That design is not the frozen prompt.
9. **Voice and the read-back card show the item (low).**
   - The fact is marked used when shown, so an eavesdropper cannot replay it. But he learns that the stay used the bar, which helps him on bar_count, bar_time and charges_where.
   - Fix: never speak the read-back aloud. Keep it on screen, in normal size.

Checked and fine:
- The read-back shows only catalogue names; injected words are never echoed (0/170 invalid readings).
- There is one scored try per fact: after a scored answer a tap gets 409, and the template is marked used for the stay. So no second session gets the same fact.
- "No, show me choices" teaches the impostor nothing about the record.
- "Nothing" is always wrong in the first build. Its appearance tells him only what the tap already tells.
- A slow or down reader leads to the choices: no gain.

## Shadow mode on Saturday

Real people answering one open question by voice can show:
- how many recall the item in their own words (RECALL_OPEN);
- how often they hedge, negate or give a category;
- the reader's credited and "wrong" rates on real speech, including speech-recogniser errors;
- the latency.

They cannot show:
- any impostor behaviour, or epsilon (that needs strangers);
- the effect on pass rates (nothing is scored);
- whether guests would type or tap when given the choice.

With 10 to 20 sessions every rate has a 95% interval about 40 points wide. Ask the open question before the options are shown, or recall is contaminated.

## Bottom line

With these fixes (the wrong weight tied to the named entry, the open credit capped at the tap ceiling, a record-independent template weight), an impostor does no better with open answers than with today's taps. Without the cap, the watcher and the room-mate do slightly better on rare items.
