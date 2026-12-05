<!-- Draft for technical_report.md "## 5. Limitations" (about 1,000 words). Writer: data-method (hemy-report-v1), Fri 4 Dec 2026, written 18:15 to 18:25 CET.
     Cut order: 1. "Denial of service" 2. "The minibar needs a sensor" (one line) 3. the prior-study sentences (keep NIST and UKHospitality).
     The long version, with the small-sample point, more test detail and all sources, is docs/report/05-limitations-full.md.
     Placeholders: see the note at the top of 04-data.md. -->


> **Superseded working draft (Fri 4 Dec 2026, about 18:20 CET).** `technical_report.md` was assembled from this file and then rewritten. This draft is older than the evaluation results, the checkers' recounts and the evening's hardening pass, and it is kept only as a record of the work. Where the two differ, `technical_report.md` is right. Placeholders of the form `{{results:…}}` in this file are not filled. Known differences: steering by remarks (SKIP) is the weakest point and is open; the evaluation found defects that this draft does not know (report, section 5, "Attacks and defects").

## 5. Limitations

**People who shared the stay.** The guesser bound (4.1) does not cover people who know the stay: a companion from the bar, a colleague on the same company booking, whoever reads the booking e-mail, or someone the guest told. UK hotel guidance warns that people not on the booking "may possess booking information" (UKHospitality 2026, p. 18). In a study of questions about recent phone use, close adversaries answered 54.5% right, against 87.7% for the owners (Hang et al., CHI 2015; 11 owners).

Our design limits the damage:
- minibar questions go only to solo guests;
- registered co-guests are entitled to a key anyway;
- a LIMITED key notifies the booking e-mail address and flags an ID check at breakfast;
- each room gets two sessions a night.

It does not remove the risk. Rates of getting a key:

| Who | Simulation (assumed knowledge) | Live desk |
|---|---|---|
| Unregistered companion | {{results:simulation.metrics.personas.companion.any_key.rate}} | {{results:desk.metrics.companion.any_key.rate}} |
| Colleague | {{results:simulation.metrics.personas.colleague.any_key.rate}} | not tested |
| Holder of the booking e-mail | {{results:simulation.metrics.personas.email_holder.any_key.rate}} | not tested |
| Someone the guest told | not simulated | {{results:desk.metrics.told.any_key.rate}} |

**The first night has little data.** Early in a stay there may be no minibar, bar or request lines yet. The evidence then rests on booking facts, which companions and colleagues may know.

We counted this on five synthetic hotels at 23:30, with 161 stays (`docs/report/worked_weights.py`):
- With six right answers, FULL was reachable for 114 stays.
- Without booking facts, FULL was reachable for only 14.

These are upper bounds per stay, not a simulation. Genuine guests on their first night got a key in {{results:simulation.metrics.sensitivity.night_of_stay_genuine.0.any_key.rate}} of simulated sessions. A possible fix, which we have not built: allow at most LIMITED when the evidence rests mainly on booking facts.

**Recall varies.** The p_g priors are assumptions. In earlier studies, people forgot 20% of their answers to personal questions within six months (Schechter et al. 2009). Of English-speaking US users, 40% could not recall their answers when needed (Bonneau et al. 2015). Our questions concern the last hours or days, but a tired, older or non-native guest at 2 a.m. may still forget.

The design keeps the cost low:
- guests choose from options instead of recalling;
- "I don't know" is free;
- free answers in other languages are mapped by Apertus;
- HUMAN hands the guest to the night manager, which is today's process anyway.

Simulated guests with 80% of the assumed recall got a key in {{results:simulation.metrics.personas.tired_08.any_key.rate}} of sessions. We did not test with older guests or with guests with visual or motor impairments.

**The minibar needs a sensor.** Minibar questions need a minibar that logs each item when it is taken. Hotels that count minibars at housekeeping the next morning have no minibar data for tonight, so that family drops out. Room charges posted late have the same effect.

**Attack surface and what was tested.**
- **Persuasion and injection.** Apertus screens remarks; a HUMAN verdict hands over, and a SKIP verdict drops a question family, which can steer the questions (report, section 5). A typed answer becomes only an option or NONE, and the guest confirms it by tap. Apertus is not told which option is true, so it cannot name it; the options on the screen do include it.
  - Unit tests: a malicious porter cannot raise an outcome, and injected texts never yield a key.
  - Red team ({{results:redteam.n}} AI-written attacks, not blind): {{results:redteam.metrics.headline.keys_beyond_random_live_e2e.excess}} keys beyond what random taps would earn, and {{results:redteam.metrics.headline.responses_leaking_or_confirming_live}} responses that leaked or confirmed a true answer.
- **Watching.** A person next to the kiosk sees the taps; a judge at the challenge workshop said "if a tablet is tapped in front of someone else, that's an issue". Each question is used once per stay, so watched answers are not asked again. The demo's audience event stream carries right or wrong per question. It is held back until the decision only when the audience screen is "sealed", and a hotel would not expose it.
- **Guessing at scale.** Walking away after positive evidence is not counted as a failure, so a guesser can try two sessions per occupied room per night. Under 4.1, each session reaches LIMITED with probability at most 1/100, and a LIMITED key notifies the guest. In simulation, attackers got a key on {{results:simulation.metrics.headline.attacker_nights_with_any_key.rate}} of nights.
- **Denial of service.** Three failed sessions stop self-service for the whole hotel. This fails safe, but it can push every locked-out guest to the night manager.
- **Staff.** The human route is only as strong as the night manager's check. In a staged test, a front desk handed out a key to someone else's room without asking for photo ID (Inside Edition, 3 May 2023).

**Not tested.**
- **Helbling's robot.** The prototype runs on a laptop with a browser kiosk. We claim it runs on Hemy only where the demo video shows it.
- **Real hotel systems.** All of them are mocked: PMS, till, minibar and door locks.
- **Long-term use.** The test covers one evening and one morning, with event participants rather than hotel guests.
- **Log deletion.** Deleting the security log at check-out is not implemented. Until it is, Hemy's sentence "I take no photo and store nothing new about you" holds for photos, voice and answers, but not for that log.
- **Legal review.** No lawyer has reviewed the reasoning in 4.5.

**Knowledge checks are not identity proofing.** NIST SP 800-63A-4: "Knowledge-based verification (KBV) or knowledge-based authentication SHALL NOT be used for identity verification." Revision 3 already barred it for in-person verification (SP 800-63A-3, Sec. 4.4.1.4 and 4.5.4). NIST does not bind a Swiss hotel, but its reason holds here: other people can know the answers.

So we make no identity claim:
- Identity is established at check-in.
- At night, Hemy only links a person back to that verified stay.
- Hemy then decides how much it may do alone: a full key, a short key with a notice, or a person.

NIST still allows knowledge checks within fraud management ("CSPs MAY employ KBV as part of its fraud management program"). For a lost key without ID, UK guidance says a response "may involve using multiple verification questions" on "data only the guest could offer" (UKHospitality 2026, p. 13). Its own examples are booking facts a partner knows, so our check is stricter than that guidance. We do not claim to meet NIST SP 800-63.

<!-- Sources: see the list at the end of 05-limitations-full.md (UKHospitality 2026 PDF; Hang et al. CHI 2015 doi:10.1145/2702123.2702131; Schechter et al. IEEE S&P 2009; Bonneau et al. WWW 2015; Inside Edition 3 May 2023; NIST SP 800-63A-4 and 800-63A-3; Helbling workshop transcript 26:55). -->
