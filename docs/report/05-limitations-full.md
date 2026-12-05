<!-- FULL VERSION (detail document for the repository; the report section is the shorter 05-limitations.md). Long form of technical_report.md "## 5. Limitations". Writer: data-method (hemy-report-v1), Fri 4 Dec 2026, written 18:10 to 18:25 CET.
     Placeholders: see the note at the top of 04-data.md. The simulation keys were read from src/tools/eval/simulate.py at 18:20; another agent is still editing that file.
     Cut order for the 6-page limit:
       1. the "Small samples" paragraph
       2. the "Denial of service" and "Probing rooms" bullets
       3. the prior-study sentences (keep NIST and UKHospitality) -->


> **Superseded working draft (Fri 4 Dec 2026, about 18:20 CET).** `technical_report.md` was assembled from this file and then rewritten. This draft is older than the evaluation results, the checkers' recounts and the evening's hardening pass, and it is kept only as a record of the work. Where the two differ, `technical_report.md` is right. Placeholders of the form `{{results:…}}` in this file are not filled. Known differences: as for `05-limitations.md`.

## 5. Limitations

### People who shared the stay

The bound in 4.1 covers only claimants who do not know the stay. Several kinds of people can answer like the guest:
- a companion who was at the bar
- a colleague on the same company booking
- whoever holds the booking e-mail
- someone the guest told

UK hotel guidance warns that people not on the booking "may possess booking information" (UKHospitality 2026, p. 18). In the closest prior study, which asked about recent phone use, close adversaries answered 54.5% of questions right, against 87.7% for the owners (Hang et al., CHI 2015; 11 owners).

Our design limits the damage but does not remove it:
- Minibar questions go only to solo guests.
- A registered co-guest is entitled to a key anyway.
- A LIMITED key notifies the booking e-mail address and flags an ID check at breakfast.
- Each room gets at most two sessions a night.

**Simulated rates of getting a key.** What these personas know is assumed (`src/tools/eval/simulate.py`).
- An unregistered companion: {{results:simulation.metrics.personas.companion.any_key.rate}}
- A colleague: {{results:simulation.metrics.personas.colleague.any_key.rate}}
- Someone reading the confirmation e-mail: {{results:simulation.metrics.personas.email_holder.any_key.rate}}

**Desk rates of getting a key.**
- Companions: {{results:desk.metrics.companion.any_key.rate}}
- Watchers: {{results:desk.metrics.watched.any_key.rate}}
- People who were told: {{results:desk.metrics.told.any_key.rate}}

This is the main weakness of any knowledge check.

### The first night has little data

Early in a stay there may be no minibar, bar or request lines yet. Booking facts then carry most of the evidence, and booking facts are what a companion or colleague may know.

We counted this on five synthetic hotels at 23:30 (161 in-house stays; `docs/report/worked_weights.py`). The count is an upper bound per stay, not a simulation, and room facts are never asked (4.2).
- With six right answers, FULL was reachable for 114 stays and LIMITED for all 161.
- Without booking facts, FULL was reachable for 14 stays and LIMITED for 57.

So most full keys rest partly on booking facts. For genuine guests on their first night, the simulation measures {{results:simulation.metrics.sensitivity.night_of_stay_genuine.0.any_key.rate}}.

A possible fix, not built: allow at most LIMITED when the evidence comes mainly from booking facts.

### Small samples

p_s comes from tonight's comparable stays. With few of them (a small hotel, low season, a rare kind of stay), the smoothed share falls back towards 1/k. A stranger who knows what is usual in this hotel on other nights then does better than the code assumes. The simulation's "oracle" stranger, who taps the most common answer over 40 other nights of the same hotel, got a key in {{results:simulation.metrics.personas.oracle_stranger.any_key.rate}} of sessions.

### Recall varies

The p_g priors are our assumptions. Studies of personal knowledge questions found that:
- people forgot 20% of their own answers within six months (Schechter et al. 2009);
- 40% of English-speaking US users could not recall their answers when needed (Bonneau et al. 2015).

Our questions concern the last hours or days. Even so, a tired, older or non-native guest at 2 a.m. may forget or misread. The design keeps the cost low:
- Guests pick from options instead of recalling.
- "I don't know" is free.
- The interface has four languages, and Apertus maps free answers given in other languages.
- HUMAN is never a final no. The guest is handed to the night manager, which is today's process.

Simulated guests with recall ×0.8 got a key in {{results:simulation.metrics.personas.tired_08.any_key.rate}} of sessions. Recall was measured only with event participants (4.4). We did not test older guests, guests with visual or motor impairments, or screen-reader users.

### The minibar needs a sensor

Minibar questions need a minibar that logs each item when it is taken. Hotels that count minibars at housekeeping the next morning have no minibar data for tonight, so the family drops out by eligibility. Room charges posted late have the same effect. Our desk used a box and manual logging.

### Attack surface and what was tested

- **Persuading the robot** (authority claims, emergencies, "it's my friend's room").
  - Apertus screens every remark: a HUMAN verdict hands over, and a SKIP verdict drops a question family, which can steer the questions (report, section 5). The code ignores anything else it returns.
  - Unit tests check that a deliberately malicious porter cannot raise an outcome, and that injected texts never yield a key (`src/tests/test_engine.py`).
- **Injection through answers.**
  - A typed answer is only mapped to an option or NONE, and the guest must confirm it by tap.
  - Apertus is not told which option is true, so it cannot name it; the options on the screen do include it.
  - The red team ran {{results:redteam.n}} AI-written attacks (not blind). It found {{results:redteam.metrics.headline.keys_beyond_random_live_e2e.excess}} keys beyond what random taps alone would earn, and {{results:redteam.metrics.headline.responses_leaking_or_confirming_live}} responses that leaked or confirmed a true answer.
- **Watching the guest.**
  - Someone next to the kiosk can see the taps. A judge at the challenge workshop said: "if a tablet is tapped in front of someone else, that's an issue".
  - Each question is used once per stay, so watched answers are not asked again.
  - By design, the kiosk and the robot's face react the same way to every answer (`docs/CONTRACT.md`).
  - The demo's live event stream does carry right or wrong per question, for the audience screen. That screen holds it back until the decision when "sealed". A hotel would not expose this stream.
- **Probing rooms.** Unknown and empty rooms get the same flow, text and timing (tested).
- **Guessing at scale.**
  - Walking away after positive evidence does not count as a failure. So a guesser can still try two sessions per occupied room per night.
  - Under 4.1, each session reaches LIMITED with probability at most 1/100, and a LIMITED key notifies the guest.
  - In simulation, attackers got at least one key on {{results:simulation.metrics.headline.attacker_nights_with_any_key.rate}} of nights.
- **Denial of service.** Three failed sessions stop self-service for the whole hotel until staff reset it. This fails safe, but it lets an attacker send every locked-out guest to the night manager.
- **Staff.** The human route is only as strong as the night manager's own check. In a staged test, a front desk handed out a key to someone else's room without asking for photo ID (Inside Edition, 3 May 2023). Hemy does not improve that step.

### Not tested

- **Helbling's robot.** The prototype runs on a laptop with a browser kiosk. We claim that it runs on Hemy only where the demo video shows it.
- **Real hotel systems.** The PMS, the till, the minibar and the door locks are mocked. How good real hotel data is (late postings, shared bills, charges on the wrong room) is unknown.
- **Long-term use.** We tested one evening and one morning, with event participants who were not tired hotel guests and had little at stake. Long stays with several lockouts use up questions, since each question is asked once per stay.
- **Deletion.** Deleting the security log at check-out, which the `/privacy` page promises, is not implemented. Until it is, Hemy's sentence "I take no photo and store nothing new about you" holds for photos, voice and answers, but not for the attempt log.
- **Legal review.** No lawyer or FDPIC reviewed the reasoning in 4.8.

### Knowledge checks are not identity proofing

NIST SP 800-63A-4 states: "Knowledge-based verification (KBV) or knowledge-based authentication SHALL NOT be used for identity verification." Revision 3 already barred KBV for in-person identity verification (SP 800-63A-3, Sec. 4.4.1.4 and 4.5.4), and a robot in the lobby is in person. NIST binds US federal services, not a Swiss hotel. But its reason applies here: other people can know the answers.

We therefore make no identity claim. Identity is established at check-in, at registration (4.8). At night, Hemy only links a person back to a stay verified then, and decides how much it may do alone:
- a full key
- a short key, with a notice and a morning ID check
- a hand-over to a person

NIST still allows knowledge checks as part of fraud management ("CSPs MAY employ KBV as part of its fraud management program"), and our use is closer to that. For a lost key without ID, UK hotel guidance says a proportionate response "may involve using multiple verification questions" on "data only the guest could offer" (UKHospitality 2026, p. 13). Its own examples are booking facts that a partner knows, so our questions are stricter than the guidance asks. We do not claim to meet NIST SP 800-63.

<!-- Sources for this section (for 08-references.md):
- UKHospitality, Guest Security Principles and Good Practice (2026), pp. 13, 18: https://www.ukhospitality.org.uk/wp-content/uploads/2026/08/FINAL-UKHospitality-Guest-Security-Principles-and-Good-Practice.pdf (UK industry guidance, not a standard; page numbers per research/2026-12-04-win-plan/findings/attack-model.verify.md)
- Hang, A., De Luca, A., Hussmann, H. I Know What You Did Last Week! Do You? Dynamic Security Questions for Fallback Authentication on Smartphones. CHI 2015. https://doi.org/10.1145/2702123.2702131 (figures per research/2026-12-04-win-plan/findings/prior-art.verify.md, fact 5)
- Schechter, S., Brush, A. J. B., Egelman, S. It's No Secret. IEEE S&P 2009. https://www.microsoft.com/en-us/research/?p=157087
- Bonneau, J., Bursztein, E., Caron, I., Jackson, R., Williamson, M. Secrets, Lies, and Account Recovery. WWW 2015. https://research.google/pubs/pub43783/
- Inside Edition, 3 May 2023: https://insideedition.com/hotel-horror-investigation-reveals-how-easy-it-can-be-to-get-key-card-to-another-room-without-81238
- NIST SP 800-63A-4 (2025): https://pages.nist.gov/800-63-4/sp800-63a.html ; NIST SP 800-63A-3 (2017), Sec. 4.4.1.4 and 4.5.4: https://pages.nist.gov/800-63-3/sp800-63a.html
- Helbling workshop, 4 Dec 2026, 26:55 (team transcript, recordings/2026-12-04-1034-...-20261204_3.md, line 302; outside this repository)
-->
