# Approval link: how to deliver it, what the law and the rules say, what Helbling asked for

Status: facts for the design of the approval step. Research from 21:08, written 21:19 to 21:22 CET on Fri 4 Dec 2026, by a Claude Code subagent (design job, no code touched).
Scope: the five questions of the job (delivery channels, what a Swiss hotel already holds, data protection, event rules and partner wishes, the prototype and the test with people), then what the report may and may not say.
Not legal advice. "Opened" means the page or file was read for this note on 4 Dec 2026. "Not verified" means exactly that.

## 0. Answer first

1. **Every channel that reaches the guest's own phone leaves the building.** An SMS goes through a mobile operator, even from a SIM card in the hotel. An e-mail goes through the guest's mail provider. Only the click on the link can stay inside, if the link points to a page on the hotel network. So the report cannot say "no data leaves the premises" while this step is on. It can say exactly what leaves: one short message with a random link, nothing else.
2. **The rule allows this if the core stays deployable without it.** The rule reads "deployable on-premise, air-gapped or in a sovereign Swiss cloud", and the report template asks which "of the three architectures" applies. One is enough. With the hotel's own mail server or its own SIM card the step is on-premise ("on the organisation's own infrastructure, under its own administration"). It is not air-gapped ("no external network connection at runtime"). In an air-gapped hotel the step is off and Hemy falls back to today's key until 07:00. That fallback is already in the proposal.
3. **No event rule forbids a message gateway.** Rule 3 bans "Closed models and proprietary AI APIs". An SMS or mail service is not an AI API. The Main Jury criterion "no dependency on foreign closed services" speaks against a foreign gateway such as Twilio. The step should run on open-source parts (a mail server, gammu-smsd with a modem), with a Swiss gateway as an option.
4. **Swiss law does not require a phone number or an e-mail at check-in.** The federal rule and the Basel list of reportable data contain neither. Hotels collect them anyway for bookings, online check-in and mobile keys. So the hotel must ask for the contact and say what it is for. The address on the booking can be a booking-platform alias or a booker's mailbox. It is not a safe target.
5. **Data protection allows the step if the guest is told and the message stays minimal.** The relevant parts of the Swiss Federal Act on Data Protection (FADP) are: the purpose must be one "that the data subject can recognise" (Art. 6(3)), information at collection (Art. 19), proportionality (Art. 6(2)) and security (Art. 8). The message should not name the guest, the room or anything about the stay. The Swiss unfair-competition rule on spam covers "Massenwerbung" (bulk advertising). In our reading, one security message about the guest's own key is not advertising. No court or authority source on this was found.
6. **Helbling's words cut both ways.** For the step: "If you say, oh, it's not so good, then we may limit the actions" (28:21), and a 15-minute key limits more than a key until 07:00. Against it: the phone is "just another representation of a key" (05:56) and can be forgotten (06:30), and data should ideally stay local (17:41). The step stays within these limits only if the phone never becomes needed to get in. It may only confirm or cut short a key that the stay questions already allowed.
7. **The prototype must simulate the phone.** The honest options are a phone simulator on the laptop, the presenter's own phone over USB, or a one-time pairing code at the desk. The report must say that no SMS or e-mail was sent and that no participant's number was collected.

## 1. Delivery from the hotel's own premises

### 1.1 The rule, quoted, and what "or" allows

- Rule 5, as copied literally from the organisers' Notion page into `NOTES.md` line 70: "5. Infrastructure: deployable on-premise, air-gapped or in a sovereign Swiss cloud." Line 72: "Submissions that do not meet rules 1, 3, 5 or 6 are not eligible for awards."
- The report template (`research/2026-12-04-challenge-texts/basel-helbling/technical_report.md`, opened) says: "State which of the three architectures your project is deployable in, and how it meets that constraint:
  - **a) On-premise** — on the organisation's own infrastructure, under its own administration.
  - **b) Air-gapped** — with no external network connection at runtime.
  - **c) Sovereign Swiss cloud** — on a cloud platform operated in Switzerland, under Swiss jurisdiction, with Swiss data residency.
  List any external dependencies, and separate build time from runtime."
- Reading: "or" means one of the three is enough, and the template asks the team to name which one. On-premise does not forbid an external network connection. Only air-gapped does. NIST's glossary defines an air gap as "An interface between two systems at which (a) they are not connected physically" and "(b) any logical connection is not automated" (CNSSI 4009-2022, https://csrc.nist.gov/glossary/term/air_gap, opened). An SMS or e-mail sent by the system is an automated connection to the outside. So the approval step can never be air-gapped.
- Consequence: claim "on-premise" for the whole system with the step on, and "air-gapped" only for the core with the step off. List the message channel as the one external runtime dependency. A Swiss SMS gateway could fit c), but only on the vendor's own statement (see 1.2.3).
- Helbling asks for more than rule 5. Its challenge text wants "Architecture and data flow showing that no data leaves the on-premises environment" (`challenge_description.md`, Expected Outputs, opened). Section 4 deals with this.

### 1.2 The options

Summary table (details and sources below):

| Option | Leaves the building? | Fits rule 5 as | Typical delivery | Fails at night / for roaming guests | Cost per message |
|---|---|---|---|---|---|
| A. Hotel's own mail server (SMTP) | Yes: to the guest's mail provider | a) on-premise | Seconds if accepted at once. A first message can be held 30 min or more by greylisting at the receiver (RFC 6647). Postfix retries after 300 s by default | Phone needs data or Wi-Fi to fetch mail. Spam filters. Link scanners | No extra cost (server exists) |
| A2. PMS guest messaging | Yes: through the PMS vendor if the PMS is a cloud product | a) only if the PMS runs on site; otherwise depends on the vendor (not verified) | Not verified | As A or B, by channel | Vendor-specific, not verified |
| B. Swiss SMS gateway (internet API) | Yes: to the gateway, then the operator | c) at best, on the vendor's own statement; a) for the hotel side | "within seconds" (vendor claim, eCall) | Phone off, dead or in flight mode. SMS arrives without data, but the link needs data or Wi-Fi. US numbers may not accept SMS from an international sender (1.2.3) | ASPSMS: 6 to 9 Rp. (Swisscom), 10.5 to 15.75 Rp. (Sunrise, Salt). Foreign: not listed |
| C. SMS box or 4G modem with a SIM card in the hotel | Yes: to the mobile operator only. No cloud service | a) on-premise | Not measured. Same operator path as a phone-to-phone SMS | As B. Modem must be 4G: 2G is off in Switzerland, 3G is being switched off | SIM plan (not verified) plus a one-off device |
| D. Page on the hotel Wi-Fi | The click stays inside. It is not a delivery channel: something must still bring the link to the phone | a), and the page can run air-gapped | Instant once the link is known | Phone must be on the hotel Wi-Fi. A guest on mobile data cannot reach a hotel-only page | None |
| E. Room phone or room TV (in-building) | No | a) and b) | Instant | Reaches the room, not the person: whoever is in the room answers | None (not researched) |

#### 1.2.1 A. The hotel's own mail server

- What it needs: a mail server the hotel runs (or already has), a sending domain with SPF or DKIM, valid forward and reverse DNS, and TLS. Since 1 Feb 2024 Google requires this for all senders to Gmail: "Set up SPF or DKIM email authentication for your sending domains", "Ensure that sending domains or IPs have valid forward and reverse DNS records, also referred to as PTR records", "Use a TLS connection for transmitting email" (https://support.google.com/a/answer/81126, opened). Without it the message may land in spam or be refused.
- Software: open source exists (for example Postfix). The app only needs to speak SMTP to it.
- Delivery time:
  - The receiving server may greylist a first message from an unknown sender. RFC 6647 describes a "required minimum age (such as 30 minutes since the initial connection attempt)" and warns: "Some popular MTAs do not retry failed delivery attempts for an hour or more, which can cause expensive delays when delivery of mail is time critical" (https://www.rfc-editor.org/rfc/rfc6647.txt, opened).
  - RFC 5321 section 4.5.4.1: "In general, the retry interval SHOULD be at least 30 minutes" (https://www.rfc-editor.org/rfc/rfc5321.txt, opened).
  - Postfix defaults: `minimal_backoff_time (default: 300s)`, `queue_run_delay (default: 300s)`, `maximal_backoff_time (default: 4000s)` (https://www.postfix.org/postconf.5.html, opened). A hotel can set shorter values on its own server, but it cannot control the greylisting on the receiving side.
  - Consequence: an e-mail cannot be trusted to arrive inside a 15-minute window. Use it as a second channel next to SMS, or let the time window start only after delivery is confirmed. That choice belongs to the architect.
- Link scanners: company mail filters open links before the person does. Descope: scanners such as Outlook's Safe Links "may click links to check for malicious content, potentially invalidating the one-time authentication" (https://docs.descope.com/flows/use-cases/email-scanner, opened). This supports the rule in the proposal: a plain page load changes nothing, and only the button press does. HTTP itself says so. RFC 9110 section 9.2.1: GET is "safe", meaning "the client does not request, and does not expect, any state change", and the distinction exists "to allow automated retrieval processes (spiders) and cache performance optimization (pre-fetching) to work without fear of causing harm" (https://www.rfc-editor.org/rfc/rfc9110.txt, opened). So the button sends a POST.
- Roaming: the phone needs data or Wi-Fi to fetch mail. A guest in the hotel is usually on the hotel Wi-Fi (not verified as a rate).
- Cost: no cost per message beyond the server.

#### 1.2.2 A2. The property-management system's own guest messaging

- Hotels already send pre-arrival links this way. Canary: "Guests will receive a check-in link via email or text before they arrive at your hotel" (https://eu.canarytechnologies.com/post/hotel-mobile-check-in, opened). Mews: when a guest checks in digitally, "the hotel sends a notification to your smartphone", and "Mews identifies the guest via the online check-in and automatically shares the key access token" (https://www.mews.com/en/products/digital-key, opened).
- Where these services run, and whether a third party could call them for a security message: not verified. If the PMS is a cloud product, the message goes through the vendor's service, and the hosting place depends on the vendor.
- Use for the report: proof that hotels already send links to guests' phones. It does not show that this path is on-premise.

#### 1.2.3 B. An SMS gateway with an internet API

Providers that state a Swiss base (each statement is the vendor's own):

- **ASPSMS** (VADIAN.NET AG). "ASPSMS is a product of VADIAN.NET AG (founded in 1995)". The system moved on "Saturday, November 26, 2022" to the "Rechenzentrum Ostschweiz" (https://aspsms.com/en/News/Tier+IV+standard+ISO+IEC+27001+2013+-+The+new+home+of+the+ASPSMS+system+is+now+the+Rechenzentrum+Ostschweiz/701359/detail.htm, opened).
  - Prices (https://www.aspsms.com/en/prices/, opened 4 Dec 2026, no date on the list): credits cost 9 Rp. (packages of 500 to 5,000), 8 Rp. (10,000 to 25,000), 7 Rp. (50,000 to 75,000) and 6 Rp. (100,000). Swisscom: "(1 Credit) | 6 Rp./SMS". Sunrise and Salt: "(1.75 Credits) | 10.5 Rp./SMS". "No Setup fee, no monthly fees, no hidden costs."
  - So a small hotel buying 500 credits pays about 9 Rp. per SMS to a Swisscom number and about 15.75 Rp. to Sunrise or Salt. Foreign numbers: listed as destinations, price not shown on the page.
- **eCall** (F24 Schweiz AG). "eCall Business Messaging is the Swiss SMS gateway provided by F24 Schweiz AG". "Security – Data remains in Switzerland at all times." "The systems are operated in Switzerland." "Send messages with a direct connection to the networks of Switzerland's top providers." SMS "are delivered in Switzerland and globally within seconds" (https://ecall-messaging.com/en/sms-gateway/, opened). No price on the page.
- **FireStorm ISP GmbH**. Swisscom numbers (079) cost 1 credit, Sunrise (076) and Salt (078) 1.75 credits. Credits cost 9 Rp. in small packages and 6 Rp. in the largest. "You do not pay a minimum monthly turnover." One-off setup fee 40 CHF. Two-way receiving costs 19.90 CHF a month (https://www.firestorm.ch/en/sms-gateway/, opened). Where the servers are: not stated, not verified.
- **For comparison, a foreign provider:** Twilio (US) charges $0.0769 per segment to a Swiss mobile number (https://www.twilio.com/en-us/sms/pricing/ch, opened). This is exactly the kind of "dependency on foreign closed services" the Main Jury criterion names. Do not use it.

What fits rule 5: the gateway is an outside service. If its own statement holds (eCall: "Data remains in Switzerland at all times"), it can count as a Swiss service. Whether it meets the template's "under Swiss jurisdiction, with Swiss data residency" has not been verified independently.

What fails:
- Phone off, battery dead, flight mode, no signal in the room: the SMS waits in the network, and the key window runs out. Common knowledge, not measured.
- The SMS arrives without mobile data, but opening the link needs data or Wi-Fi. Common knowledge.
- **Foreign numbers, United States:** Twilio's US country guide lists alphanumeric sender IDs as "Not Supported" by the operator network, and international long codes as "Not Supported" too (https://www.twilio.com/en-us/guidelines/us/sms, opened). An SMS to a US mobile from a Swiss sender may therefore not arrive. Whether this also holds for the Swiss gateways' routes: not verified.
- Switzerland itself: alphanumeric sender IDs need no pre-registration ("Not Required") and are supported (https://www.twilio.com/en-us/guidelines/ch/sms, opened).
- Cost to the guest of receiving an SMS while roaming: not verified.
- Guests are told not to click links in SMS. The Swiss federal cyber office (BACS/NCSC) on smishing: "Do not click on any links in the message", "Be wary of unsolicited text messages", and senders are easy to fake (https://www.bacs.admin.ch/en/phishing-en, opened). Consequence: the guest must be told at check-in that this message can come and what it looks like. The message must arrive only right after the guest asked for a key, and the page must never ask for any data, only for a press.

#### 1.2.4 C. An SMS box or modem with a SIM card in the hotel (no cloud service)

- Open-source software: gammu-smsd "is a program that periodically scans GSM modem for received messages, stores them in defined storage" and "also sends messages enqueued in this storage" (https://manpages.debian.org/testing/gammu-smsd/gammu-smsd.1.en.html, opened). Licence of Gammu: GPL-2.0 (GitHub API for gammu/gammu, read 4 Dec 2026). Run it as a separate process: the Hemy code is Apache-2.0 and must not include GPL code.
- Commercial appliance: SMSEagle describes a hardware SMS gateway as "a physical device that enables sending and receiving SMS messages directly through mobile networks", working "without using cloud services or an Internet connection". It also says the device exchanges messages "with the operator's SMSC" (https://www.smseagle.eu/what-is-a-hardware-sms-gateway/, opened). Its claim that "no data leaves the organization" is wrong in the strict sense: the operator carries the SMS. Device price from the vendor: not verified (third-party listings in search results range from about USD 989 to USD 2,696, not opened).
- Swiss networks: the federal office BAKOM says 2G networks in Switzerland "have already been deactivated", and Swisscom and Sunrise decommission 3G "by the end of 2025". Salt has not announced a date (https://www.bakom.admin.ch/en/3g-and-2g-shutdown, opened). So the modem must be 4G. Old "GSM modems" will not work.
- Cost: a SIM plan plus the device. Swiss plan prices, and whether a consumer SIM contract allows machine-sent SMS: not verified.
- Fit: on-premise. No third-party cloud, only the operator. Recurring cost: the SIM plan. Helbling's words on extra devices apply (section 4.3).

#### 1.2.5 D. A page on the hotel Wi-Fi that the phone opens without internet

- This is a place for the link to point to, not a way to deliver it. Without an app, nothing can wake the guest's phone except SMS, e-mail or a call. The link still has to arrive by A, B or C.
- What it gives: the click, the page and the button press never leave the building, so that part works air-gapped.
- What it needs: the phone must be on the hotel Wi-Fi when the guest presses. A guest on mobile data cannot reach a hotel-only address. If the link should work from both, the page must also be reachable from the internet (a published address), and then it is no longer inside only.
- Guest Wi-Fi usually isolates clients. Meraki: "Wireless Client Isolation is a security feature that prevents wireless clients from communicating with one another". Isolated clients "will only be able to communicate with the default gateway" and "will not be able to communicate with any other devices on the same VLAN (or broadcast domain)". "Traffic to other VLANs is still routed through the upstream gateway" (https://documentation.meraki.com/MR/Firewall_and_Traffic_Shaping/Wireless_Client_Isolation, opened). So the approval page must sit behind the gateway on its own network segment, not as another Wi-Fi client.
- HTTPS on a hotel-internal name (certificate, split DNS) and how phones treat a Wi-Fi without internet: not verified.

#### 1.2.6 E. Room phone or room TV

- Fully inside the building and possible air-gapped. But it reaches the room, not the person: whoever is in the room answers. It cannot tell the guest from an impostor who already has the short key.
- It does help in one case the architect must handle (CONTRACT.md section 12, update 21:12). The real guest is asleep in the room while someone else asks for a key. A call to the room before the key is issued would wake the guest. Room-phone systems (PBX) and their interfaces: not researched.

### 1.3 Facts for the design that come out of section 1

- **Which address.** The OTA case. Booking.com "only transfers a non-personalized email address for each guest", generated by Booking.com (hospitalitynet.org, 11 Sep 2015, https://www.hospitalitynet.org/opinion/4072000.html, opened). The same article tells hotels: "Encourage your Front Desk staff to use the daily arrival report to ask the guests for a valid email address." Whether today's aliases still forward to the booker: not verified (Booking.com's partner help page timed out). Either way, the address on the booking belongs to whoever booked: a platform alias, a company, an agent or a partner. This is the e-mail holder who gets any key in 7.6% of sessions (`docs/EVAL.md`; F6, F7, F14 in `docs/eval/FINDINGS.md`).
- **Online check-in does not fix this.** The online check-in link is sent "via email or text before they arrive" (Canary, above), usually to the booking contact. A number entered there is controlled by whoever holds the booking e-mail. NIST SP 800-63B-4 (a US standard, used here only as security context): "Setting or changing the pre-registered telephone number is considered to be the binding of a new authenticator" (https://pages.nist.gov/800-63-4/sp800-63b/authenticators/, section 3.1.3.3, opened). So the number should be taken or confirmed by a person at the desk at check-in, at the same moment the registration form is filled in. That moment needs no step at the robot, and for foreign guests the ID is shown there by law (section 2).
- **SMS is a weak factor on its own.** NIST: "Use of the PSTN for out-of-band verification is restricted", and "Verifiers SHOULD consider risk indicators (e.g., device swap, SIM change, number porting, other abnormal behavior)" (same page, 3.1.3.3). Section 3.2.9 requires to "Offer subscribers at least one alternative authenticator that is not restricted" and to "Provide subscribers with meaningful notice regarding the restricted authenticator's security risks". In Hemy the SMS is not the only check: the stay questions come first, and the night manager is the alternative.
- **Lock screen.** iPhone users "can choose when to have notification previews from an app, or from all apps, appear on your Lock Screen" (Always, When Unlocked, Never) (https://support.apple.com/guide/iphone/change-notification-settings-iph7c3d96bab/ios, opened). An SMS text can therefore be read on a locked phone left in the room. This is one more reason why the message must not carry a room number or a name.
- **The phone in the room.** If the guest's phone is in the room and has no screen lock, whoever opens the room with the short key can press "It's me". The step proves that someone with access to the guest's phone agreed. It does not prove who stood at the robot. This follows from the setup and was not tested.

## 2. What a Swiss hotel already holds

### 2.1 What the law makes the hotel record

- **Federal, foreign guests.** Art. 18(1) of the federal ordinance VZAE (SR 142.201): "Wer eine Ausländerin oder einen Ausländer gegen Entgelt beherbergt, ist verpflichtet, einen Meldeschein gemäss den Angaben im Ausweispapier auszufüllen und diesen von der beherbergten Person unterschreiben zu lassen. Die beherbergte Person muss ihre Ausweispapiere zu diesem Zweck vorlegen. Der Meldeschein ist der zuständigen kantonalen Behörde zu übermitteln." (Opened by earlier team research today, `research/2026-12-04-win-plan/findings/privacy-law.md` and `research/2026-12-04-night-porter-win-plan/findings/ws05-privacy-legal.md`; not reopened for this note.) The article lists no fields.
- **Basel-Stadt, all guests.** Gastgewerbegesetz (SG 563.100) § 35(1): "Die Beherbergungsbetriebe sind verpflichtet, die Meldedaten ihrer Gäste vollständig und wahrheitsgetreu täglich im dafür vorgesehenen Meldesystem zu erfassen." (Same earlier research, opened today; not reopened.)
- **Basel-Stadt, the reportable fields** (Factsheet e-Logiernächtemanagement 2021, Finanzdepartement Basel-Stadt, https://www.basel.com/_Resources/Persistent/bd48d70d990676366194b2c5cdb59b1fe466512b/Factsheet_eLM_2021.pdf, opened): "Die Meldepflichtigen Daten sind: a. Name, b. Vorname, c. Anreise, d. Abreise, e. Kategorie, f. Herkunftsland, g. Staatsangehörigkeit, h. Geburtsdatum, i. Reisegrund". Guests must be in the system "bis um 06.00 Uhr des nächsten Morgens vom Anreisetag". **No phone number and no e-mail address.**
- **Typical form across cantons** (SECO basic study "Nationales, digitales Meldewesen für Beherbergungsbetriebe", Eraneos for SECO, last change 15 Nov 2024, https://www.newsd.admin.ch/newsd/message/attachments/91459.pdf, opened, section 3.2.2): "Je nach Kanton werden unterschiedliche Daten erhoben. Ein typischer Datenumfang ist:" name of the establishment, family and first name, date of birth, place of birth or place of origin, nationality, "Genaue Wohnadresse", companions, occupation, means of transport and vehicle number, arriving from, arrival date, departure date, destination, signature, type of ID, ID number. **No phone number and no e-mail address.**
- **Planned change.** The Federal Council opened a consultation on 26 Aug 2026. Hosts should be able to report electronically "ohne Unterschrift des Gastes übermitteln können", and must check the data against the ID shown. "Die Archivierung der papierbasierten Meldescheine wird ebenfalls wegfallen." The consultation ran "bis zum 27. November 2026" (https://www.sem.admin.ch/de/newnsb/STwblroLhJ4-, opened). Phone and e-mail are not mentioned. It is a proposal, not yet law.
- Conclusion: phone and e-mail are **not** part of the legal registration. They are commonly collected, for the booking and for service.

### 2.2 How hotels use phone and e-mail today

- Pre-arrival and online check-in: "Guests will receive a check-in link via email or text before they arrive at your hotel". The online form collects "Name, address and contact details for records and communications" and an ID photo (Canary, above).
- Mobile key: "the hotel sends a notification to your smartphone", and the key works "until you check out" (Mews, above).
- Swiss online registration form on the guest's phone before arrival: "den volldigitalen Prozess auf dem Smartphone des Gastes", "schon bequem vor der Anreise", "im Smartphone-Browser" (straiv, https://straiv.io/de/schweizer-meldeschein-hotel-self-check-in-digital-automatisieren, opened; how the link reaches the guest is not stated).
- OTA bookings: the hotel may receive only a platform alias. Front-desk staff are advised to ask for a real address at arrival (hospitalitynet, above).
- Consequence: asking for a mobile number at the desk is normal practice and adds no new kind of data. The new part is the **purpose**: a security message about the room key. The guest must be told about it (section 3).

## 3. Data protection (Swiss FADP, in force since 1 Sep 2023)

Source: FADP (SR 235.1), English translation, status 1 Sep 2023, https://www.fedlex.admin.ch/filestore/fedlex.data.admin.ch/eli/cc/2022/491/20230901/en/html/fedlex-data-admin-ch-eli-cc-2022-491-20230901-en-html.html (opened). The English text is not an official language version; the German, French and Italian texts are binding.

### 3.1 The articles that matter, quoted

- Art. 6(2): "The processing must be carried out in good faith and be proportionate."
- Art. 6(3): "Personal data may only be collected for a specific purpose that the data subject can recognise; personal data may only be further processed in a manner that is compatible with this purpose."
- Art. 6(4): "They shall be destroyed or anonymised as soon as they are no longer required for the purpose of processing."
- Art. 7(3): "The controller is obliged to ensure by means of suitable default settings that the processing of personal data is limited to the minimum required for the purpose intended".
- Art. 8(1): "The controller and the processor shall guarantee a level of data security appropriate to the risk by taking suitable technical and organisational measures."
- Art. 9(1): processing may be assigned to a processor if "the data is processed only in the manner in which the controller itself is permitted to do it". This covers an SMS gateway or a mail host. Art. 9(2): "The controller must satisfy itself in particular that the processor is able to guarantee data security."
- Art. 16(1): "Personal data may be disclosed abroad if the Federal Council has decided that the legislation of the State concerned or the international body guarantees an adequate level of protection." This matters if a gateway or a mail host sits abroad. The list is in Annex 1 of the Data Protection Ordinance (DSV Art. 8(1): "Die Staaten, Gebiete, spezifischen Sektoren in einem Staat und internationalen Organe mit einem angemessenen Datenschutz werden in Anhang 1 aufgeführt", fedlex, opened through a reader). Which countries are on the list was not verified here.
- Art. 19(1)-(2): "The controller shall inform the data subject in an appropriate manner when collecting personal data", at minimum "a. the controller's identity and contact details; b. the purpose of processing; c. if applicable, the recipients or the categories of recipients to which personal data is disclosed." Art. 19(4): if the data are "disclosed abroad", the controller also names "the State or the international body".
- Art. 21(1)-(2): a "decision that is based exclusively on automated processing and that has a legal consequence for or a considerable adverse effect" must be disclosed, and the person "may request that the automated individual decision be reviewed by a natural person". The step has the night manager in every adverse branch ("Not me", no press), so no decision there is purely automated. Keep it that way.
- Art. 31(1)-(2)(a): processing is justified by consent, an overriding interest or the law. An overriding interest exists in particular if the controller "processes personal data relating to a contracting party in direct connection with the conclusion or the performance of a contract."

### 3.2 Applied to the step (our reading, careful wording)

- **May the hotel use the number or address the guest gave for the stay?** In our reading, yes, if the purpose was made recognisable when the contact was collected (Art. 6(3), Art. 19). A key to the guest's own room is part of the accommodation contract (Art. 31(2)(a)). Security of that key is a purpose a guest can expect. It is safest not to rely on "compatible further use" and to name the purpose at check-in. Contacts given only for booking or marketing should not be reused without that notice. No authority source on this exact case was found.
- **Proportionality and minimisation** (Art. 6(2), 7(3)). Send the message only on a key event. Put in it the hotel's name, the time and a random one-time link, nothing more. Delete the contact with the stay data at check-out (Art. 6(4)).
- **Security** (Art. 8). Use a random link token that works once, expires, and changes state only on the button press (POST). Rate-limit the endpoint. Log a press or a lapse, never the phone number in clear text in the general log (our recommendation, not a quoted rule).
- **Processor** (Art. 9). If a gateway is used, the hotel needs a contract with it. If the gateway or mail host is abroad, Art. 16 and 19(4) apply. This is one more reason to prefer the hotel's own mail server or its own SIM.
- **GDPR.** The earlier team research found that it is not settled whether the GDPR reaches a Swiss hotel's on-site processing of EU guests (`ws05-privacy-legal.md`, section 3c, "likely outside GDPR" for the on-site check). Not re-checked today. Design to both: information at collection, minimisation and deletion are required by both.

### 3.3 What the guest must be told, and where

At collection, which means at check-in on the registration card or the desk screen, and in the hotel's privacy notice (Art. 19). Draft wording; the hotel adapts it:

English:
> Your mobile number (or e-mail address) is used for your stay and for one security check. If a new key for your room is requested at night at our reception robot, we send you a short message asking "Was this you?". The message names neither you nor your room. You can also block the key from it. We delete the number at check-out. Controller: [hotel name, address, contact]. [If a provider abroad is used: the country.]

German (Swiss spelling, ss):
> Ihre Mobilnummer (oder E-Mail-Adresse) verwenden wir für Ihren Aufenthalt und für eine Sicherheitsabfrage. Wird nachts an unserem Empfangsroboter ein neuer Schlüssel für Ihr Zimmer verlangt, senden wir Ihnen eine kurze Nachricht mit der Frage «Waren Sie das?». Die Nachricht nennt weder Ihren Namen noch Ihre Zimmernummer. Sie können den Schlüssel damit auch sperren. Wir löschen die Nummer bei der Abreise. Verantwortlich: [Hotel, Adresse, Kontakt]. [Falls ein Anbieter im Ausland beteiligt ist: das Land.]

This notice is also the answer to the smishing advice in 1.2.3: the guest knows in advance that this one message is real and what it looks like.

### 3.4 What the message itself must avoid

- No guest name, no room number, no dates of stay, no booking reference, nothing from the questions or answers. Reasons: previews can show on a locked screen (1.3); numbers get mistyped at the desk; a reused or ported number can belong to someone else (NIST risk indicators, 1.3); the message travels through outside parties (sections 0 and 1). This follows from Art. 6(2), 7(3) and 8; it is our reading, not a quoted rule.
- No request for data on the linked page (passwords, card, ID). The BACS advice tells people never to enter data on a site reached from an SMS link.
- No marketing in the same message (see 3.5).
- Example within 160 GSM-7 characters (draft):
  - Short key: `[Hotel]: A new key for your room was asked for at 23:41. Was this you? Answer within 15 min: https://[hotel-domain]/a/[random]`
  - After every key: `[Hotel]: A key for your room was issued at 23:41. Not you? Block it: https://[hotel-domain]/a/[random]`

### 3.5 Is a security message "advertising" under Swiss unfair-competition law?

- UWG (SR 241) Art. 3(1)(o), literal (fedlex, read through a reader service, opened): unfair is whoever "Massenwerbung ohne direkten Zusammenhang mit einem angeforderten Inhalt fernmeldetechnisch sendet oder solche Sendungen veranlasst und es dabei unterlässt, vorher die Einwilligung der Kunden einzuholen, den korrekten Absender anzugeben oder auf eine problemlose und kostenlose Ablehnungsmöglichkeit hinzuweisen; wer beim Verkauf von Waren, Werken oder Leistungen Kontaktinformationen von Kunden erhält und dabei auf die Ablehnungsmöglichkeit hinweist, handelt nicht unlauter, wenn er diesen Kunden ohne deren Einwilligung Massenwerbung für eigene ähnliche Waren, Werke oder Leistungen sendet". (Inserted with effect from 1 April 2007.)
- Reading: the rule is about "Massenwerbung", bulk advertising. A single message about the guest's own room key, sent because someone asked for that key, is neither bulk nor advertising, and it is directly linked to a service the guest uses. In our reading it falls outside lit. o. We found no court decision or authority guidance on transactional messages. Stay safely outside the rule anyway: no offers in the message, and the hotel's name as sender.

## 4. The event's rules and the partner's wishes

### 4.1 Event rules (literal, from `NOTES.md` lines 64 to 76, copied from the organisers' Notion page)

- Rule 3: "Final solution: at runtime only Apertus and, for supporting tasks, other open-weights models (embeddings, OCR, speech-to-text, reranking). "Closed models and proprietary AI APIs are not allowed at runtime.""
- Rule 5: "Infrastructure: deployable on-premise, air-gapped or in a sovereign Swiss cloud."
- Rule 6: "Disclosure: the technical report lists every model used, in development and at runtime, with version and role."
- "Submissions that do not meet rules 1, 3, 5 or 6 are not eligible for awards."
- T&C: "everything submitted is open source (Apache-2.0 code and weights, CC-BY-4.0 documents, CDLA-Permissive-2.0 datasets)" (NOTES summary of the T&C of 28 Aug 2026).
- Main Jury criterion "Sovereign deployability: "no dependency on foreign closed services"" (Notion "Main Jury & Awards", Basel, as quoted in `research/2026-12-04-win-plan/findings/rules.md` line 85; not reopened for this note).

Does a message channel at runtime break a rule?
- Rule 3: no. It names "Closed models and proprietary AI APIs". An SMS gateway or a mail server is not an AI model and not an AI API. The approval step uses no model at all. Code checks the token and the press.
- Rule 5: no, if the report claims "on-premise" with the step on and keeps the core deployable air-gapped with the step off (section 1.1).
- Rule 6: unaffected, since no model is added. List the channel under "external dependencies", as the template asks.
- Main Jury: a foreign closed gateway (for example Twilio, US) would count against "sovereign deployability". Own mail server and gammu-smsd are open source and run in the hotel. A Swiss gateway is closed but Swiss: name it as an option, not a dependency.
- T&C: if gammu-smsd is used, keep it as a separate GPL-2.0 program that the Apache-2.0 code talks to (for example through its database outbox). Do not copy its code in. The prototype needs neither (section 5).

### 4.2 Helbling's challenge text (`research/2026-12-04-challenge-texts/basel-helbling/challenge_description.md`, opened)

- Technical report: "Architecture and data flow showing that no data leaves the on-premises environment; the guardrail and context-restriction patterns used; a list of every model used (development and runtime) with version, role and a description of limitations."
- Success criterion: "Privacy-first design: The solution minimises the collection, storage and transmission of personal data and avoids unnecessary exposure of sensitive information."
- Platforms: "The final setup must comply with the challenge's data security, privacy and deployment requirements."
- Reading: the step adds one transmission of personal data (the contact and a link) outside the premises. Against "no data leaves the on-premises environment" this is a real conflict, and it must be shown, not hidden. The honest form: one arrow out in the data-flow figure, labelled "optional: one message to the guest's own phone or mailbox, carrying a random link; no name, room or stay data", plus the air-gapped variant without it. "Minimises ... transmission" is met if the message carries nothing but the link.

### 4.3 What Helbling said in the workshop (recording `recordings/2026-12-04-1034-...20261204_3.md`, automatic transcript, wording as transcribed)

For the step:
- Limit actions when unsure, 27:49 to 28:21: "Uh, I would say that's, that would be part of your risk management." ... "And say, okay, uh, we can grant access to room, we can, we can maybe, uh, do other things." "If you say, oh, it's not so good, then we may limit the actions." A 15-minute key, confirmed or cut by the guest, limits more than today's key until 07:00.
- The phone is less often forgotten than a card, 06:16 to 06:30: "But, obviously, yeah, the phone is already a little bit better than the keycard, because keycards are, like, forgotten all the time, right?" "The phone is a rare thing, but still, you may change your clothes, I don't know, and then you go get out and you still have forgotten it."
- Privacy and minimisation, 16:33 and 17:09: "Uh, it should be a privacy first thing." "So you try to minimize the data that is required." The message can carry only a link.
- Cost, 05:11 to 05:16 and 41:26 to 41:35: "whenever you add an additional device that increases the costs." "Uh, so that's one thing we want to avoid, right? We want to have a scalable solution." "the tolerance level is very small, it's like two or three euros per room." "So if it has 20 rooms, you cannot charge more than 200 euros per month." (The transcript's numbers do not add up: 20 × 3 is 60. Treat them as rough.) The own mail server adds nothing. An SMS costs a few Rappen (1.2.3). The guest's phone is not an extra device for the hotel.

Against the step, or limits on it:
- "Another representation of a key", 05:45 to 06:00: "could we use, instead of a key, could we use the phone, or could we use an RFID device or something like that?" "Um, yes, you could, but it's just another representation of a key." "It's not solving the problem, it's kind of just transferring the same problem to another device." And 06:37: "a solution that doesn't require extra things, like, like a key representation, you know?" The step stays clear of this only if the phone is never needed to get in. The stay questions decide; the phone only confirms or cuts short a key already given. If "no press" means "no key" for a guest whose phone is dead, the phone has become part of the key for that guest, and the night manager must catch that case.
- Local processing, 17:41 to 17:56: "And also keep it safe, uh, in the sense that ideally run locally." "Uh, if, if that's not the case, uh, you may also need to prove, um, how you make it, make it work, uh, regardless, like, the safety and security." The step needs exactly this proof: what leaves, through whom, and how it is protected.
- Data flow, 18:19 to 18:22: "Um, especially the data flow is important in that case, right?" "Well, what do we have stored or transmitted there?"
- Ease of use, 09:06 to 09:17: "it doesn't add additional costs, obviously, and should be human friendly." "if you need to explain this solution to someone 10 minutes and he can do things wrong, then obviously it's not a, uh, uh, a good solution." One message, one button, nothing to type.
- Locality and trust, 42:31: "If you say, okay, we use it locally, we have less cost of server infrastructure, and are increasing, you know, at least they trust it more."

Context, not a ruling:
- 24:42 to 24:50: Helbling's own robot "It's just running, uh, kind of like a web application that connects to a backend," "so we do most, most things not locally right now." "And it's also not the ideal situation, that we want to move more and more things locally."
- 40:01: "Yeah, it will be in a Swiss cloud." The transcript does not say who said this; it may have been a participant. Do not quote it as Helbling's.
- The summary at the top of the recording file (machine-written) lists "Limit what the concierge can do when verification is uncertain" and "Avoid replacing the key card with another object the guest can forget". These are summaries, not quotes. Use the minute quotes above.

## 5. The prototype and the test with people

Ground rules: no real phone number or e-mail of any participant is collected. The server binds to 127.0.0.1 and other devices reach it through USB (`adb reverse`) or SSH, never through the venue Wi-Fi (`docs/HARDENING.md`, "No HTTPS"; `docs/RUNBOOK.md` lines 68 to 118). The red team showed that whoever reaches staff routes can get a key (`CONTRACT.md` section 12). Venue Wi-Fi may isolate clients (Meraki definition, 1.2.5); whether this venue's Wi-Fi does is not verified.

### 5.1 Option A: a phone simulator on the presenter's screen

- What it is: a page on the laptop that draws a phone. It shows the message exactly as the server wrote it to the outbox, and behind it the approval page with the button. Optionally the server also sends a real e-mail to a local mail catcher on 127.0.0.1, for example Mailpit ("An email and SMTP testing tool with API for developers", MIT licence, GitHub API, read 4 Dec 2026). That shows real SMTP code with nothing leaving the laptop.
- What it proves: the server logic. That covers the token, the 15-minute expiry on the demo clock, that a page load changes nothing and only the press does, "Not me" blocking the key and alerting the night manager, the lapse after 15 minutes, and the "Not me" notice after every key. It also shows that the message text holds no name and no room.
- What it does not prove: delivery over a real network, delivery time, foreign numbers, spam filters, link scanners, and whether real guests trust and find the message.
- Wi-Fi: none needed. Safest for the final pitch.
- Report wording: "In the prototype the guest's phone is simulated on the laptop screen. No SMS or e-mail was sent: messages go to a local outbox [and a local test mail server]."

### 5.2 Option B: the presenter's own phone opens a page served by the laptop

- What it is: the presenter's Android phone, connected by USB with `adb reverse tcp:8000 tcp:8000`, as already used for the door phone (RUNBOOK lines 108 to 118). The link reaches it by a QR code on the simulator screen or typed by hand, not by SMS. No number is entered anywhere. For an iPhone (no adb), the alternatives are the laptop's own hotspot or an SSH tunnel; not verified with this setup.
- What it proves: the approval page works in a real mobile browser, touch and layout included. It also shows that opening the link (or letting a preview load it) changes nothing, and the press goes over a real hop to the server.
- What it does not prove: SMS or e-mail delivery, or a stranger's behaviour. The presenter is not a tired guest.
- Wi-Fi: USB avoids it. Do not open the server on the venue Wi-Fi: client isolation may block it, and if it does not, everyone on that network can reach the server.
- Report wording: "The presenter's phone, connected to the laptop by USB, stood in for the guest's phone. The link was shown as a QR code, not sent by SMS."

### 5.3 Option C: pairing a participant's phone at the desk by a one-time QR code

- What it is: at desk check-in a teammate shows a one-time QR code. The participant scans it, and their phone opens a page that stores only a random pairing token (no number, no name). This stands for "the hotel has your number". Later, when Hemy needs approval, that page shows the request (while it is open or reopened), and the participant presses. The QR code is at the desk, not at the robot, so it is in line with the ruling against a QR code at the robot.
- Variant C2, with no participant device: the desk hands the participant a team phone at check-in, and the phone is placed in their "room" (a marked table). This imitates "the phone is in the room" exactly and touches no participant device or data.
- What it proves: real people, under some pressure, have to go to the "room", find the phone and press. It measures time to confirm, the share confirmed within 15 minutes, and wrong presses ("Not me" by mistake). These numbers are what the 15-minute choice needs.
- What it does not prove: SMS or e-mail delivery. Without an app there is no push to a browser page that is closed; whether a background tab keeps receiving events was not verified. It also does not show whether people trust an unexpected SMS (BACS advises not to click such links), or how they handle a lock screen on their own phone (C2 has none).
- Wi-Fi: participants' phones on the venue Wi-Fi probably cannot reach a laptop server bound to 127.0.0.1, and must not reach it otherwise. Ways out:
  - the laptop's own hotspot: participants join a second Wi-Fi, which adds friction, and their phone may lose internet while joined;
  - a public tunnel: this exposes the server, so only the approval route may be open, and the data then leaves the laptop, which must be said;
  - C2 with the team phone on USB: no network problem at all. Recommended.
- Consent and data: participants agree to the test. Only a random token is stored, deleted after the test. No number, no name.
- Report wording: "Instead of a phone number, the desk paired [the participant's phone / a team phone placed in the participant's 'room'] with a one-time code. This stands for the contact a hotel would hold. Delivery by SMS or e-mail was not tested."

## 6. What we can truthfully say in the report, and what we must not say

Can say (each only if built that way; put the check next to it):
- "The identity check runs on the hotel's own hardware and can run air-gapped. The approval link is an optional step. Without a channel, Hemy falls back to a key until 07:00."
- "With the step on, one short message leaves the building, to the phone number or e-mail address the guest gave at check-in. It carries the hotel's name, the time and a random one-time link. No name, no room number, no stay fact." (Check: the outbox entries.)
- "The hotel sends it through its own mail server or its own SIM card. No cloud service is required. A Swiss SMS gateway is an option (vendors state Swiss operation; we did not verify it)."
- "Opening the link changes nothing. Only the button press does, so link scanners and previews cannot confirm a key." (Check: a test with a GET.)
- "The link never goes to the booking address, because that address belongs to whoever booked."
- "The guest is told at check-in what the contact is used for (FADP Art. 19)."
- "Every adverse outcome (Not me, no answer) goes to the night manager, so no adverse decision is purely automated (cf. FADP Art. 21)."
- "An SMS through a Swiss gateway costs about 6 to 16 Rappen (ASPSMS price list, 4 Dec 2026); an e-mail from the hotel's own server costs nothing extra."
- "In the prototype the phone is simulated. No SMS or e-mail was sent, and no participant's number or address was collected."

Must not say:
- "No data leaves the premises" or "air-gapped" with the step on.
- "Swiss-hosted" or "sovereign" for any provider beyond its own statement, nor for Twilio-like foreign services.
- "SMS proves identity", "the phone confirms it is the guest" or "secure second factor". NIST classes the phone network as "restricted". The press shows that someone with the guest's phone agreed, and it says nothing about who stood at the robot.
- "Delivered within seconds" as a measured fact. It is a vendor claim, and e-mail can be delayed 30 minutes or more.
- "Works for every guest". Foreign numbers (US), dead phones, no data, no contact on file and air-gapped hotels all fall back.
- "Hotels must record a phone number or e-mail". They do not by law.
- "FADP / GDPR compliant" or "approved". Say "designed along FADP Art. 6, 8 and 19".
- "Not advertising, so no consent needed" as a legal fact. Say "in our reading, a single security message is not bulk advertising under UWG Art. 3(1)(o)".
- "Tested with real SMS" or "tested with participants' phones" if only options A to C were used.

## 7. Not verified

- Booking.com's current alias rules (partner help page timed out). Whether aliases forward to the booker today.
- Prices of SMS to foreign numbers from Swiss gateways. FireStorm's hosting location. Independent proof of eCall's "Data remains in Switzerland".
- Whether Swiss gateways reach US numbers. The Twilio US guide is about Twilio's routes.
- Swiss SIM plan prices for a modem, and whether consumer SIM contracts allow machine-sent SMS. The SMSEagle price from the vendor.
- Cost to a roaming guest of receiving an SMS in Switzerland.
- Which countries are on the FADP adequacy list (DSV Annex 1).
- GDPR reach for a Swiss hotel's on-site processing of EU guests (not re-checked today).
- Any court decision or FDPIC guidance on transactional or security SMS and UWG Art. 3(1)(o).
- Whether the PMS cloud messaging of Mews or others could be used for this, and where it runs.
- How phones treat a hotel Wi-Fi without internet. HTTPS for hotel-internal names.
- Whether a browser tab keeps receiving events in the background (option C).
- Whether the venue Wi-Fi isolates clients.
- Room-phone (PBX) interfaces for a call to the room before a key.
- Delivery times of SMS in practice. None was measured; "within seconds" is a vendor claim.

## 8. Sources opened for this note (4 Dec 2026)

- FADP (SR 235.1), English, status 1 Sep 2023: https://www.fedlex.admin.ch/filestore/fedlex.data.admin.ch/eli/cc/2022/491/20230901/en/html/fedlex-data-admin-ch-eli-cc-2022-491-20230901-en-html.html
- UWG (SR 241), German, via reader: https://www.fedlex.admin.ch/eli/cc/1988/223_223_223/de
- DSV (SR 235.11), German, via reader: https://www.fedlex.admin.ch/eli/cc/2022/568/de
- Basel-Stadt eLM factsheet 2021: https://www.basel.com/_Resources/Persistent/bd48d70d990676366194b2c5cdb59b1fe466512b/Factsheet_eLM_2021.pdf
- SECO basic study on digital guest registration (2024): https://www.newsd.admin.ch/newsd/message/attachments/91459.pdf
- SEM consultation of 26 Aug 2026: https://www.sem.admin.ch/de/newnsb/STwblroLhJ4-
- ASPSMS prices: https://www.aspsms.com/en/prices/ ; ASPSMS data centre: https://aspsms.com/en/News/Tier+IV+standard+ISO+IEC+27001+2013+-+The+new+home+of+the+ASPSMS+system+is+now+the+Rechenzentrum+Ostschweiz/701359/detail.htm
- eCall: https://ecall-messaging.com/en/sms-gateway/
- FireStorm: https://www.firestorm.ch/en/sms-gateway/
- Twilio CH prices: https://www.twilio.com/en-us/sms/pricing/ch ; Twilio US guide: https://www.twilio.com/en-us/guidelines/us/sms ; Twilio CH guide: https://www.twilio.com/en-us/guidelines/ch/sms
- BAKOM 2G/3G: https://www.bakom.admin.ch/en/3g-and-2g-shutdown
- gammu-smsd man page: https://manpages.debian.org/testing/gammu-smsd/gammu-smsd.1.en.html ; Gammu licence: GitHub API, repos/gammu/gammu (GPL-2.0)
- SMSEagle: https://www.smseagle.eu/what-is-a-hardware-sms-gateway/
- RFC 5321: https://www.rfc-editor.org/rfc/rfc5321.txt ; RFC 6647: https://www.rfc-editor.org/rfc/rfc6647.txt ; RFC 9110: https://www.rfc-editor.org/rfc/rfc9110.txt
- Postfix parameters: https://www.postfix.org/postconf.5.html
- Google sender guidelines: https://support.google.com/a/answer/81126
- Descope on mail scanners: https://docs.descope.com/flows/use-cases/email-scanner
- NIST SP 800-63B-4 authenticators: https://pages.nist.gov/800-63-4/sp800-63b/authenticators/ ; NIST glossary "air gap": https://csrc.nist.gov/glossary/term/air_gap
- BACS on phishing and smishing: https://www.bacs.admin.ch/en/phishing-en
- Apple notification previews: https://support.apple.com/guide/iphone/change-notification-settings-iph7c3d96bab/ios
- Meraki client isolation: https://documentation.meraki.com/MR/Firewall_and_Traffic_Shaping/Wireless_Client_Isolation
- Mews digital key: https://www.mews.com/en/products/digital-key ; Canary mobile check-in: https://eu.canarytechnologies.com/post/hotel-mobile-check-in ; straiv: https://straiv.io/de/schweizer-meldeschein-hotel-self-check-in-digital-automatisieren ; hospitalitynet (2015): https://www.hospitalitynet.org/opinion/4072000.html
- Mailpit licence: GitHub API, repos/axllent/mailpit (MIT)
- Local files: `NOTES.md` lines 64 to 76; `research/2026-12-04-challenge-texts/basel-helbling/challenge_description.md` and `technical_report.md`; the workshop recording (minutes as quoted); `research/2026-12-04-win-plan/findings/rules.md`, `privacy-law.md`; `research/2026-12-04-night-porter-win-plan/findings/ws05-privacy-legal.md`; `hemy/docs/EVAL.md`, `eval/FINDINGS.md`, `HARDENING.md`, `RUNBOOK.md`, `CONTRACT.md`.
