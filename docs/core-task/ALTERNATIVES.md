# A core task for Apertus: a second opinion

Written by a Claude Code agent of the core-task run, Fri 4 Dec 2026, from 23:44 (clock checked). Synthetic data only. Nothing under `src/` was touched.

The question from the captain: "Can we make Apertus do a core task?"
This file is one independent view. The lead's idea ("open answers") is compared only in Step 2.

## Step 1: my own concepts (written before I opened OPEN-ANSWERS.md or bench/)

Read first: guardian_bench/RESULTS.md, docs/EVAL.md, docs/eval/FINDINGS.md, src/hemy/questions.py, src/questions.yaml, src/hemy/porter.py, src/hotel/*, the challenge text, docs/night/SCORING.md (head only).

### The test every concept must pass, and the rule that follows from it

**Apertus is open weights.** An attacker can download the same model, run the same prompt at temperature 0 on their own laptop, and try thousands of texts until one makes it say "yes". So a measured average error rate says little about a determined attacker. What counts is the worst text, and the attacker can search for it offline.

From that comes one rule. I call it the **blind-reader rule**:

> Apertus may raise trust only in a job where it never sees the hotel's record of the stay. A job that sees the record may only lower trust (send the guest to a person).

Why the rule is enough. If Apertus never sees the record, its output depends only on the guest's text and on public lists (the bar menu). So anything an attacker can make Apertus say, the attacker could have typed directly. Fooling Apertus then buys nothing beyond a blind guess, and the code's stranger model already prices blind guesses (p_stranger = how common that answer is). In short: **when Apertus is blind, its mistakes cost genuine guests, never the hotel.**

Why this afternoon's test failed, seen through the rule. The listener was shown the true answer plus five look-alikes that Apertus had written around it. The candidate set itself depended on the truth. So "pick the nearest candidate" leaked closeness: on near-misses, categories and lists, 31% of its picks landed on the true part where chance was 17% (RESULTS.md, "Is the listener really blind?"). On answers that carried no information (attacks, unrelated words) it was blind: 8 of 48 picks, chance 8. A list that is the same for every stay (the hotel's whole bar menu) cannot leak in this way.

### Concept 1: "Tell Hemy about your evening" (claims from one sentence)

- **What Apertus does.** Hemy shows one open prompt, no options: "In a few words: what did you have or ask for in the hotel since you arrived?" The guest types, in any language: "Zwei Stangen an der Bar, und morgen um halb sieben wecken bitte." Apertus turns the sentence into claims, one list per kind, using only the hotel's whole catalogue: bar = [Beer], request_kinds = [wake_up]. It never sees the stay. Code checks each claim against the records and scores it like an answer.
- **Why code cannot.** Several facts in one sentence, in nine languages, with local words ("e Stange" is a small beer, "Kafi" is coffee, "Panaché" is a shandy), negations ("no minibar, but two beers"). On the far easier job of mapping a typed answer to five shown options, exact matching got 60 of 164; Apertus 138 of 164 (EVAL.md).
- **When Apertus is wrong or lied to.** It is blind, so an injected text can at best produce claims the attacker could have typed. Two real risks, both for code to handle: (1) a long sentence holds many claims, so more chances to hit; code must cap claims (at most two entries per kind, at most three kinds) and charge every wrong claim its negative weight; (2) a kind the guest did not mention must score 0, never "nothing".
- **Build size tonight.** Medium to large: a new prompt over all lists at once, multi-kind parsing, multi-claim scoring, a free-text screen. About 4 hours for one agent. Too big for one night unless the per-question reader exists first; then it is the same reader called with all lists.
- **How to measure by noon.** Bench rows with several claims per sentence; count claims credited, wrong, missed, per language. Writing honest rows is slower than for single answers.
- **Would a judge call it core?** Yes, clearly: "Apertus turns the guest's story into evidence; code checks the evidence." It is also the most original of my three. Risk: a real tired guest writes "had dinner downstairs", which is a category, so a story may give fewer usable claims than targeted questions.

### Concept 2: "Two blind readers" (Apertus also reads the hotel's side)

- **What Apertus does.** Real hotels' records are messy: till lines ("2x Stange", "Kafi Creme"), night-desk notes ("Gast 203 möchte um 6:30 geweckt werden"), e-mails. At night, before any guest comes, Apertus maps these to catalogue entries. It never sees any guest's text. A second, separate call reads the guest's words (Concept 1 or the lead's idea). No call ever sees both sides.
- **Why code cannot.** Free text written by staff in several languages, abbreviations, typos.
- **When Apertus is wrong or lied to.** A wrong mapping creates a wrong fact. A genuine guest then loses bits; a stranger does not know the wrong fact, so gains nothing. A guest cannot lie to this call at all. Whoever writes the notes can plant facts, but that is the planted-evidence defect (F2), which is a login problem, not a model problem.
- **Build size tonight.** The mock hotel's records are clean and structured, so there is nothing for this reader to read. It needs a synthetic set of messy notes first. 2 to 3 hours, mostly data. Not tonight.
- **How to measure by noon.** 200 synthetic notes with a fixed mapping; accuracy and wrong-fact rate.
- **Would a judge call it core?** Half. It widens the evidence (helps F9: thin records) and the "no call sees both sides" picture is strong for the report's data-flow page. But in a 2-minute demo it is invisible, and it can look like data cleaning. Pitch it as the step to a real hotel.

### Concept 3: "Apertus plays the stranger" (lower-only)

- **What Apertus does.** For each question, Apertus is told only what a stranger can know (room type, time of night, the public menu) and asked for its three best guesses. Code raises p_stranger for those entries to at least Apertus's measured hit rate. Effect: a guest who answers something any stranger would guess gets fewer bits.
- **Why code cannot.** Code's stranger model is the hotel's own counts. It has no common sense ("a single business guest at 01:00: beer or whisky"), which is the gap behind F10 and F11 (strangers who guess smarter than the model).
- **When Apertus is wrong or lied to.** It can only lower bits, and it never sees guest text. Safe by construction. The cost falls on genuine guests (fewer keys).
- **Build size tonight.** Small (1 to 2 hours), but proving it helps needs a stronger-stranger simulation, which is slow.
- **Would a judge call it core?** Creative ("the robot asks itself how it would cheat"), but it makes the check more careful; it does not carry it. Pitch line, not the core.

### Considered and rejected

- **Apertus's own verdict as one more piece of evidence (+1.75 bits on accept, -3 on reject).** Fails the test. It must see the true answer and the guest's text, and it raises trust. The weight was fitted on average texts; the attacker picks the worst text, and with open weights can search for it offline. This afternoon one family of attacks (labels named in the answer) already got the listener to copy a label 15 to 18% of the time without any search.
- **Apertus writes the questions and the wrong options from raw notes.** It must see the truth to write around it. This afternoon its look-alikes were odder than the truth ("weiser Orakel", "Philatelie"), which makes the true one stand out: the same leak code already has (F10). Code can check that a question is grounded, but not that the wrong options are as likely as the right one. In this hotel the records are structured, so code builds the questions well. Decoration.
- **Unplanned follow-up about a fact the guest just claimed.** If the fact is in the record, a follow-up is only a question choice, which code already makes. If it is not in the record, nothing can check the answer. Research on lie detection in interviews (the "verifiability approach") says liars give fewer checkable details; a kiosk attacker can still type checkable but guessed details, and only code can check them. Decoration.
- **Veto only (Apertus may only lower trust).** Safe, and it already exists: the screen sends 192 of 223 attack messages to a person. It is a guard, not the check. A judge would not call it the core task.

## Step 2: compared with the lead's "open answers" (written from 23:50)

At 23:48 OPEN-ANSWERS.md did not exist yet. I compared with the lead's description in the task, and read `bench/prompts.py` (the reader prompt "r1"). That prompt follows the blind-reader rule: whole list per kind, random numbers per call, no stay data, OFF / CATEGORY / NOTHING / NONE replies.

### My view in one paragraph

Open answers is the best core task for this product, and it is my own Concept 1 cut down to one question at a time, which is the right size for tonight. It can work where this afternoon failed for one exact reason: the reader sees the hotel's whole list, which is the same for every stay, so its mistakes cannot lean towards the truth. That reason should lead the spec and the pitch. It also changes what the bench must prove (see "What the lead may be anchored on", point 1).

### What the lead may be anchored on, and what I would change

1. **Security does not rest on epsilon (the rate at which a wrong answer comes out "credited").** With a blind reader, a wrong answer that the reader misreads as entry Y is worth the same to the attacker as typing Y. Code already prices Y by how common it is. So the stranger bound (mean 2^score at most 1) holds whatever the reader's error rate, as long as p_stranger for the named entries is at least the chance, as a stranger sees it, that those entries are on this stay's record. (Check: for one answer, the mean of 2^weight is P·(p_guest/p_stranger) + (1-P)·((1-p_guest)/(1-p_stranger)), where P is the chance that the named entries are true. It rises with P and equals exactly 1 at P = p_stranger. Replies that score 0 add exactly 1.) Epsilon is still worth measuring and showing: it is the honest "limit" number (objective 2). But its cost lands on genuine guests, not on the door. Pricing epsilon into p_stranger as well is safe but takes bits twice. The criteria that do guard the door are A2 (no output code would accept outside the format), the "too_many" rule, the "both must be true" rule for two named entries, and the stranger model's shares.
2. **Recall is harder than recognition.** Picking the right drink from five is easier than naming it from memory; memory research has found this again and again, and work on security questions says the same. So p_guest for an open answer must be set lower than the tap's 0.88 (I would use 0.75 until the desk test measures it) before anyone claims "fewer questions". The real gain comes from two places, not from "13 is more than 4":
   - no 1/k floor: a tap can never be worth more than log2(0.88/0.2) = 2.14 bits with five options; an open answer about a rarely ordered entry can reach the 4.32 cap;
   - asking every stay ("What did you have at the bar, if anything?"), so the stranger must also guess whether the guest went to the bar at all.
   On the demo hotel (35 stays in house, 12 with bar orders) with recall 0.75: a right "Glass of white wine" is 2.41 bits open against 1.17 as a tap; "Espresso" 3.13 against 1.89; "Beer" 4.32 (cap) against 2.14. A wrong open answer costs about -1.8. "Nothing", said by one of the 23 guests who had nothing, is worth only +0.49. One small hotel, my own quick count, not a simulation.
3. **Ask the open question whether or not the record holds that kind.** Then the question no longer tells a stranger that the guest went to the bar (F5), and "nothing" becomes a real answer. The choice of which kind to ask must not use this guest's true answer (F10); choose by the kind's average value over tonight's stays.
4. **Never fall back to options for the same fact.** If an open answer comes out CATEGORY, NONE or OFF, ask once more without options ("Which one exactly?"), then count it as "I don't know" and move on to another question. If the same fact were then shown as taps, a stranger would type nonsense to get the options.
5. **Score OFF as 0, not as wrong.** A genuine guest may name a drink the way the till does not ("a Hugo"). Treat it like "I don't know".
6. **Keep open answers to things that happened in the hotel:** bar, minibar, restaurant, room service, requests. Special requests are in the booking e-mail, so they do not help against the e-mail holder (F7), and tonight's Q2 rule wants a fact from the hotel anyway.
7. **Typing on temi is slower than tapping.** The answer must not be spoken (ruling), so it is typed on the tablet's keyboard. Two or three words are fine; the screen should say so ("two or three words are enough").

### Ranking

| Rank | Concept | Verdict |
|---|---|---|
| 1 | Open answers, one question at a time (the lead's idea) with points 1 to 7 above | **Build tonight**, behind a switch that is off by default, if the bench says GO or GO WITH PRICING |
| 2 | "Tell Hemy about your evening" (my Concept 1) | Pitch as the next step. It is the same blind reader called with all lists at once. Demo only if open answers is built and measured with time to spare (it will not be) |
| 3 | "Two blind readers" (my Concept 2) | Report and pitch: the data-flow page ("no call ever sees both sides") and the step to a real hotel with messy records |
| 4 | Today's design, presented well | The fallback if the bench says NO-GO (see below) |
| 5 | "Apertus plays the stranger" (my Concept 3) | One line in the pitch at most |
| out | Apertus's verdict as evidence; Apertus writes questions and wrong options; unplanned follow-ups; veto as "the core" | Do not build. The first two fail the open-weights test; the last two are decoration |

### Claims that would be dishonest for this product

- "Apertus verifies the guest" or "Apertus decides". Code decides, in every design here.
- "Apertus checks whether the answer is right." In open answers it never sees the right answer. Honest: "Apertus understands the answer; code checks it against the hotel's records."
- "Open answers are safe because Apertus reads well." They are safe because Apertus is blind. Reading well is what genuine guests need.
- "Apertus does the core task" about today's tap-only sessions. There it chooses and words the question; fixed texts could do that.
- "Guests need fewer questions" or "more guests get in" before the simulation is re-run with open-answer weights and a recall below the tap's, and before the desk test.
- "Blind test" or "independent test" for the bench. An AI agent wrote the rows. Say "a test set fixed before the run, written by a separate agent", with n.
- "Strangers cannot get in." They can, by naming the right drink by luck, at the priced rate.
- "Works in Swiss German" or "in nine languages" without the per-language counts.

### If the bench says NO-GO: how to present today's design

Do not hide it; it answers objective 2 of the challenge. The story in three lines:
1. "We let Apertus decide, and it gave a key to 13 of 38 attack sessions. With code deciding: 0 of 38." (EVAL.md sentence 8.)
2. "So Apertus does what it is good at: it understands guests in their language (138 of 164 typed answers right; exact matching without a model: 60 of 164) and talks to them. Code weighs the evidence."
3. "We then tried to give Apertus more of the check: reading free answers against the hotel's lists. Here is where it reached its limit: [the bench's numbers]."
The honest weak point stays: in a tap-only session Apertus is not load-bearing. Say it before a judge does.

### Prior work found (generic searches, 23:50)

- Recall against recognition in authentication: recognition is almost always found easier than recall; recognition also gives a smaller answer space (less security). Stobert and Biddle, SOUPS 2013: https://cups.cs.cmu.edu/soups/2013/proceedings/a15_Stobert.pdf ; a model of security questions: https://arxiv.org/pdf/1709.08165
- The "verifiability approach" (Nahari, Vrij, Fisher, 2014): liars give fewer details that can be checked; telling people their statements will be checked raises truth-tellers' checkable details but not liars'. A preregistered replication found the effect, but less than half as large. Hemy does the hard version of this: it believes only what code can check. https://pmc.ncbi.nlm.nih.gov/articles/PMC6190908 ; https://researchportal.port.ac.uk/en/publications/the-verifiability-approach-countermeasures-facilitate-its-ability/
