# The approval step by e-mail: a 15-minute key, kept or blocked from the guest's own mailbox

Status: **final, build-ready.** The e-mail version, rewritten Sat 5 Dec 2026, 00:51 to 01:00 CET (after the restart), following the captain's ruling of Fri 23:20; two attack reviews at about 01:00; final pass 01:02 to 01:08 CET (what was accepted and rejected: section 22). Nobody else edits it now. Documents only: no code, server, tunnel or mail was touched or sent. The SMS version of 22:59 (after two attack reviews) is kept word for word in `docs/approval/APPROVAL-STEP-sms-2259.md`, called **"the SMS record"** below; this file points to it for the page HTML, the CSS, the page texts and the review record, which are unchanged. Facts: `docs/approval/facts-email.md` (23:40, called **facts-email**), `facts-security.md` and `facts-channel-law.md` (21:22). "Not verified" means exactly that; "our reasoning" marks what no source says. Every address in this file is a placeholder.

## 0. Changed after the captain's ruling of 23:20

The ruling: "no, lets do an email. email we can do for free from my email. for phone we have to pay for sms".
- Channel: both messages ("It's me / Not me" after an unsure key, and the "Not me" notice after every other key) go by **e-mail**, to the guest's own address given at the desk at check-in. No SMS anywhere.
- Real sending is built now: mode `HEMY_APPROVAL=mail` sends through SMTP (the captain's Gmail for the demo, the hotel's own mail server in a hotel). The SMS spec had cut real sending.
- Modes are `off | sim | mail`. `sim` keeps the simulated inbox (renamed from the simulated phone) for tests and as the fallback on stage.
- "It's me" is still a confirmation by the guest, not an authenticator. The SMS spec's line "e-mail never carries It's me" is overruled; why that is acceptable, and what it costs, is in section 12.
- Two items move from "later" to the build, because mail scanners open links more than SMS apps: a **3-second form time** (both buttons since the final pass) and an **"Are you sure?" second press** (for "It's me" only) (6.3).
- New: an SMTP backend from Python's standard library (no new dependency), a hard cap of mails per hotel night, a path filter so that only the approval page is published, and a demo recipe (sections 10, 11).
- The SMS length rules (306 GSM-7 characters, base URL at most 40 characters) are gone. A subject line is added; it never names the room or the guest.
- The robot screen tells the guest to open the mail "from Hotel Apertus Basel" on their phone, and to look in spam (section 7).
- The window stays 15 minutes, although mail can be slower than SMS (section 4).
- The report's data flow names the mail server; the demo goes through Google, a foreign service, which the pitch says openly (sections 13, 16).
- Kept unchanged from the two reviews: a page load changes nothing, only a button press acts; "Not me" first; no room and no name in any message; one approval per room and night; the room closes for Hemy after "Not me" or a lapse; a failed send never falls back silently; no ID anywhere; the night-manager alert of `docs/night/NIGHT-CALL.md`.

**Changed in the final pass (01:02 to 01:08), after the two reviews** (reasons in section 22):
- "It's me" now keeps **today's key until 07:00**, not until noon (`HEMY_APPROVAL_CONFIRMED=0700`, the new default). So the mail never gives more than the questions gave. It only takes away. Noon and check-out stay possible, as the captain's open question (section 21).
- The default demo route needs no filter: `adb -s <serial> reverse tcp:8011 tcp:8011`, base URL `http://127.0.0.1:8011`. The filter, needed only for Tailscale or a tunnel, rewrites `Host` to `127.0.0.1:8011`; otherwise the server's host check answers 400. Never `HEMY_ALLOWED_HOSTS=*`.
- The mail password lives in **`state/mail.env`**, read only by the demo server, not in `state/settings.env`, which `release.sh` hands to the robot's real server. `release.sh` strips every mail setting from the real server on port 8000.
- "Not me" also gets the 3-second form time (no second press): a scanner's instant press does nothing, a guest's fast press costs one more press.
- In mail mode the demo also keeps a copy of each sent mail in the simulated inbox, so the stage fallback is "open `/inbox` on the laptop and press there": no restart, no new session.
- The mail says "Please do not reply"; the room-mate case is in section 2 and in the mail; the stage block is one 20-second text, NIST only for questions.
- A demo slice that fits about 2 to 2.5 hours (section 18); sender and receiver must be two different accounts; the captain's part is three minutes with an account he already has.

Words used: **unsure case** = the stay questions end in today's `LIMITED`. **Short key** = the 15-minute key of the unsure case when an address is on file. **Address on file** = the guest's own e-mail address, taken at the desk and confirmed (section 5). **Night manager** = the person on call; every "no" goes there through the night call. **Hotel night** = 12:00 to 12:00.

---

## 1. The one-sentence version, and the flow

> **When Hemy is not sure, your key works for 15 minutes and we e-mail you: "It's me" keeps it until 07:00, as today; "Not me" or no answer stops it and calls the night manager.**

Shorter, for a slide: **"The mail cannot open a door. It can only shut one."**

1. At check-in, the desk takes the guest's own e-mail address and sends a test mail; the address counts once the guest presses "This is my address" in it. Never the booking address. (Prototype: no desk form; section 5.3.)
2. At night, a guest who lost the key card answers the stay questions at Hemy, with empty hands. The answers end in the unsure case.
3. Hemy makes a key that works for 15 minutes and sends one plain-text mail to that address: the hotel's name, the time, the night number, the link last. No name, no room number.
4. The robot screen says: your key works for 15 minutes; open our mail on your phone and press "It's me"; once inside you can stay; no mail in time: the night manager helps.
5. Opening the link changes nothing. The page shows when and where the key was asked for, and two buttons: "Not me" first, then "It's me".
6. "It's me" (pressed at least 3 seconds after the page opened, then "Yes, it was me") within the 15 minutes: the key works until 07:00, exactly as today's unsure key, and the morning flag `ask_about_night_key` stays, as today. (If the short key ends after 07:00, the short key's end counts.) No ID and no documents, then or later.
7. "Not me", at any time until check-out: that key is blocked at once and the night manager is alerted. No press within 15 minutes: the key stops opening the door and the night manager is alerted at once. In both cases Hemy makes no more keys for that room tonight.
8. After every other key (a sure result at Hemy, or a key the night manager releases), the same address gets a mail with only "Not me".
9. No address on file, or no way to send: today's key until 07:00. Nothing ever goes to the booking address.

The stay questions stay the main check. The mail never opens a door by itself and never adds time: it can only cut short a key the questions already allowed. Nothing is needed at the robot but the room number and the answers.

## 2. The captain's question of 21:12, for e-mail

**If an impostor gets the short key:** the real guest gets a mail at that moment. "Not me" blocks the key at once, alerts the night manager and closes the room for Hemy tonight. No press: the card stops after 15 minutes, with the same alert and closure. So, with an address on file, the impostor has at most 15 minutes **to get in** (today: a key until 07:00). Once inside, the key's end removes nobody. Not stopped: entry in those 15 minutes, and **anyone who can read the guest's mailbox** pressing "It's me" (section 12). That press gives back exactly today's key until 07:00 with the morning flag, nothing more; "Not me" from any copy of the mail still wins until check-out. So someone who reads the guest's mail (a partner, an assistant, a shared company mailbox, often the same people who hold the booking) ends no better off than today without the step.

**If the real guest does not confirm:** 15 minutes are enough to reach the room. The night manager is alerted at once and calls the room (the lead's default while the captain sleeps). Leaving the room again later, the card no longer opens; the night manager must see the guest in person. A late "It's me" does not bring the key back.

**Worse off than today** (today: key until 07:00, no call): a guest whose mail arrives late, lands in spam, or whose phone does not fetch it in time; a dead phone; a guest who falls asleep. More genuine guests lapse by e-mail than by SMS; by how much is not measured (facts-email 2.2). Each gets a call about 15 minutes after the request.

**The room-mate.** Two guests share a room; the address on file is one of them. The other loses the card and asks Hemy. The mail wakes the partner: "someone asked for a key to your room". In alarm the partner may press "Not me": the key is blocked, the room closed, the night manager alerted. Or the partner sleeps on, and the lapse call wakes both. Worse than today. The mail therefore says, before "Not you?": "Is someone registered in your room with you? Then it may have been them." (6.2).

**Said honestly:** for a genuine guest the step adds little and can cost a call and a dead card. It exists to cut an impostor's time from all night to 15 minutes. Present it as a brake on impostors, not as a convenience for guests.

The settled points of the SMS record §2.2 hold unchanged, with "message" read as "mail": the room closes after "Not me" or a lapse until a staff reset after an in-person check (a night reset does not reopen it); short key first ("confirm first" is a later setting, SMS record §2.3); the call proves nothing, so remote "Release key" stays refused for a closed room; ringing the room phone first is later; no ID anywhere.

## 3. States and transitions

Unchanged from the SMS record §3 (objects, the nine transitions, the rules and the event payloads), with these changes:
- Table `approvals`: `to_masked` holds a masked address (`g•••@e•••.org`); new delivery value `refused` (the per-night cap, 4). `refused`, `failed` and `unknown` all count as a failed send: the short key stays 15 minutes, the link stays alive, night call `send_failed`. Never a silent key until 07:00, never a silent success.
- Transition 3 ("It's me") is triggered only by the **second** press (`choice=me_sure`, section 6.3). The first press (`choice=me`) writes nothing and shows the "Are you sure?" view. With `HEMY_APPROVAL_CONFIRMED=0700` (default) the key becomes `CONFIRMED` with the end that today's `LIMITED` key would have had (`granted_night`, 07:00; never earlier than the short key's end), and the stay gets the flag `ask_about_night_key`, as on the no-address path. With `noon` or `checkout`, as the SMS record.
- "Not me" (transition 4) also needs a valid form time `t` of at least 3 seconds (6.3); there is still only one press.
- `notice.to` and `approval.to` carry the masked address. The `notified` result field is `"mail"`, `"failed"` or `null`.
- Simulator route renamed: `GET /inbox` (was `/phone`).

## 4. The numbers

| Number | Value | Reason |
|---|---|---|
| Short key | **15 minutes** (`HEMY_APPROVAL_WINDOW_MIN`, 5 to 30). Not lengthened for mail. | Delivery can take seconds or the whole window (greylisting, Apple Mail on Fetch: facts-email 2.2). A longer window gives an impostor more time; a late mail fails closed (lapse, night manager). Measure three test sends in the rehearsal (19). |
| Key after "It's me" | **Until 07:00, as today's unsure key** (`HEMY_APPROVAL_CONFIRMED=0700`, default), with the morning flag. `noon` and `checkout` stay possible. | Changed in the final pass. By SMS, noon was judged safe because the booker did not get the SMS. By e-mail the people who can read the mailbox overlap with the booker, and 07:00 to 12:00 is when the room is usually empty. With 07:00 a press adds nothing to today; Helbling: "limit the actions" when the check is weak. |
| "Not me" counts | Until departure day 11:00, only on the key its mail was about. | The guest may read the mail in the morning. |
| Mails with "It's me" per room | 1 per hotel night (UNIQUE index); then the room is closed for Hemy. | Prompt bombing (ASVS 6.6.4). |
| Mails per hotel night, whole hotel | **Hard cap 50** (`HEMY_MAIL_CAP_NIGHT`). Over the cap: delivery `refused` = failed send. | Gmail blocks a personal account for 1 to 24 hours after 500 a day (facts-email 1.1); a loop bug must not lock the mailbox. |
| Send limit | `wait_for` 5 s around the thread; `smtplib` timeout 4 s. | The thread should end by itself (facts-email 1.3). The handshake took 0.1 to 0.3 s from the venue; a full send with login is not timed. |
| Form time, both buttons | A press less than 3 s after its view was served counts as no press and shows "Please press again." | Sandbox browsers load and act at once (facts-email 3). Without it, a scanner pressing the first button ("Not me") would lock genuine guests out after every full key. Our idea, not a standard. |
| Token | 128 bits, `secrets.token_urlsafe(16)`, 22 characters, stored only as `sha256`. | As the SMS record §6.5. |

## 5. The address (decision 1)

### 5.1 Which address, who enters it, when
- **The guest's own address, said by the guest at the desk during check-in, typed by the desk.** The desk sends a test mail at once; the address counts only after a press on "This is my address" on the test mail's page (a POST, as on the approval page). The press may come at the desk or later that evening. The test shows a typo at once, and shows whether the guest's phone gets the mail as a notification. Reason: an impostor at night cannot make the address theirs, because it is set only in person at check-in. NIST 800-63B-4 3.1.3.3 treats setting such an address as binding an authenticator; we follow that rule even though the press is not one.
- **Never at the robot.** Not during a lost-key session, and not during a check-in at the robot either, if a hotel offers one: the robot cannot tell the arriving guest from someone who knows the booking, and the desk sees the ID for the registration form anyway. A guest who checked in at the robot has no address on file until they give one at the desk by day. Nothing depends on a step at the robot.
- **Never the booking address, and never copied from the booking or from online check-in.** It belongs to whoever booked: a platform alias, a company, an agent, a partner (facts-channel-law 1.3). The holder of the booking e-mail is exactly the attacker who gets some key in 7.6% of simulated sessions (`docs/EVAL.md`); sending the button there would hand it to them. If the guest says their own address and it happens to equal the booking address, that is their statement; the desk adds the one line "whoever reads this mailbox can press".
- The desk asks one question: "Is this a mailbox only you read?" A shared, team or assistant's mailbox is accepted but noted (`shared: true`); the notice (5.2) tells the guest what that means.
- Later change: only with the duty manager and the guest in person; the old address gets a notice. One address per booking party (a group leader's address on colleagues' rooms is refused), as the SMS record §5.2.
- Storage: `contacts(stay_id, kind='email', value, masked, shared, confirmed_at, delete_after)`; staff see `masked` only; deleted at departure day 12:00 (FADP Art. 6(4)).

### 5.2 What the guest is told at check-in
The wording of facts-channel-law 3.3 with "e-mail address", plus: the mail comes from `[the hotel's sender address]` with the subject starting with the hotel's name; the hotel sends only three kinds of mail on this address (the test, "Was it you?", "a new key"); staff never ask anyone to press "It's me"; every device and person that can read this mailbox can press.

### 5.3 Tonight and the demo
No desk form, no `contacts` table in the build tonight (later, 22). In `sim` mode every in-house stay has a simulated address `sim-<8 hex of sha256(stay_id)>@example.org`, shown as `Sim inbox ••` plus 2 characters. In `mail` mode every in-house stay of the **synthetic** hotel uses the one address `HEMY_MAIL_DEMO_TO` (a team inbox whose owner agreed). `mail` mode never runs on real guests' data, and this is enforced, not only written: `mail` mode refuses to send without `HEMY_MAIL_DEMO_TO` (there is no other address source in this build), the mail settings live only in `state/mail.env`, which only the demo server reads, and `release.sh` strips every `HEMY_APPROVAL*`, `HEMY_SMTP_*` and `HEMY_MAIL_*` from the real server on port 8000 (10). Tests use `Approvals(contact_for=...)`.

### 5.4 Without an address
Unsure case: today's key until 07:00 with `granted_night` (no e-mail, no ID), outbox `after_key`/`not_sent`, flag `ask_about_night_key`, staff cap `night_key_no_phone` renamed `night_key_no_address`. Full key: as today, outbox `not_sent`. Nothing to the booking address.

## 6. The mail and the page (decision 4)

### 6.1 The mail
- `text/plain; charset=utf-8` only: no HTML, no images, no tracking, no shortener, no attachment. The address itself is the link, alone on the **last** line.
- Headers: `From: "{HOTEL_NAME}" <HEMY_MAIL_FROM or HEMY_SMTP_USER>`, `To`, `Subject`, `Date`, `Message-ID` (`email.utils.make_msgid`), `Auto-Submitted: auto-generated` (RFC 3834: no out-of-office replies). No `Reply-To`, no `List-Unsubscribe` (it is not marketing).
- **Replies and bounces carry the live link back to the sender's mailbox** (a guest's "yes it was me", an out-of-office that ignores `Auto-Submitted`, a bounce that quotes the message). So: the body says "Please do not reply" (6.2); in a hotel the sender is a no-reply address on the hotel's own domain whose mailbox nobody reads and which discards what arrives, never the reception's shared inbox (asking for headers-only bounces, `RET=HDRS`, is later). In the demo the sender's Sent folder and inbox are emptied after **each** rehearsal, not only after the pitch (19).
- Never `smtplib`'s `set_debuglevel`: it writes the login, with the password in base64, into the server log.
- Never in subject or body: room number, guest name, dates of the stay, booking reference, anything from the questions or answers, an offer, a code to type.
- Not phishing-shaped: no "urgent", no "verify your account", no request for data; it says what happens if the guest does nothing, gives a way to react without the link (the night number), and says that staff never ask for "It's me".
- Language: the stay's, else the session's. The outbox keeps the text with `[link]`; the token never reaches the outbox, the audit or a log.
- On a locked phone: when previews are on, the notification shows the sender name "Hotel Apertus Basel", the subject and the first lines; the link is on the last line, so it is usually hidden, and nothing shown names the room or the guest (Face ID iPhones show no preview while locked by default; other phones not verified).

### 6.2 Texts (add to `src/hemy/i18n.py`, `TEXT`)
`{hotel}` = `HOTEL_NAME`; `{time}`, `{deadline}` = `HH:MM`; `{until}` = `i18n.until_text(confirm_until, lang, with_date=True)`; `{night}` = `NIGHT_NUMBER`; `{url}` = `HEMY_APPROVAL_BASE_URL + "/a/" + token`. Lines joined with `\n`, one empty line before `{hotel}`. With the default `0700`, `{until}` reads "07:00". Two lines are added in the final pass, in every language: `ap_mail_roommate` as the second line of `ap_mail_approve` (before "Not you?"), and `ap_mail_noreply` just before the empty line in both mails:

```python
"ap_mail_roommate": {"en": "Is someone registered in your room with you? Then it may have been them.",
    "de": "Ist eine weitere Person mit Ihnen in diesem Zimmer gemeldet? Dann war es vielleicht diese Person.",
    "fr": "Une autre personne est-elle enregistrée dans votre chambre ? C'était peut-être elle.",
    "it": "C'è un'altra persona registrata nella Sua camera? Allora potrebbe essere stata lei."},
"ap_mail_noreply": {"en": "Please do not reply to this e-mail. To reach us, call {night}.",
    "de": "Bitte antworten Sie nicht auf diese E-Mail. Sie erreichen uns unter {night}.",
    "fr": "Merci de ne pas répondre à cet e-mail. Pour nous joindre, appelez le {night}.",
    "it": "La preghiamo di non rispondere a questa e-mail. Per contattarci chiami il {night}."},
```

```python
"ap_mail_approve_subj": {"en": "{hotel}: was it you at our lobby robot?", "de": "{hotel}: Waren Sie das am Lobby-Roboter?",
    "fr": "{hotel} : était-ce vous au robot du hall ?", "it": "{hotel}: era Lei al robot della hall?"},
"ap_mail_approve": {
  "en": ["At {time} someone asked our lobby robot for a new key to your room.",
         "Not you? Call our night manager: {night}. Or open the link below and press “Not me”.",
         "Was it you? Open the link below and press “It's me” by {deadline}. The new key then works until {until}.",
         "If you do nothing, the new key stops at {deadline} and our night manager will call your room.",
         "Our staff will never ask you to press “It's me”. The page never asks for a password, card or code.", "", "{hotel}", "{url}"],
  "de": ["Um {time} Uhr hat jemand an unserem Lobby-Roboter einen neuen Schlüssel für Ihr Zimmer verlangt.",
         "Waren Sie das nicht? Rufen Sie unsere Nachtleitung an: {night}. Oder öffnen Sie den Link unten und drücken Sie «Das war ich nicht».",
         "Waren Sie es? Öffnen Sie den Link unten und drücken Sie bis {deadline} Uhr «Das war ich». Der neue Schlüssel gilt dann bis {until}.",
         "Wenn Sie nichts tun, gilt der neue Schlüssel ab {deadline} Uhr nicht mehr, und unsere Nachtleitung ruft in Ihrem Zimmer an.",
         "Unser Personal bittet Sie nie, «Das war ich» zu drücken. Die Seite fragt nie nach einem Passwort, einer Karte oder einem Code.", "", "{hotel}", "{url}"],
  "fr": ["À {time}, quelqu'un a demandé à notre robot du hall une nouvelle clé pour votre chambre.",
         "Ce n'était pas vous ? Appelez notre responsable de nuit : {night}. Ou ouvrez le lien ci-dessous et appuyez sur « Ce n'était pas moi ».",
         "C'était vous ? Ouvrez le lien ci-dessous et appuyez sur « C'était moi » avant {deadline}. La nouvelle clé restera alors valable jusqu'au {until}.",
         "Si vous ne faites rien, la nouvelle clé cessera de fonctionner à {deadline} et notre responsable de nuit appellera votre chambre.",
         "Notre personnel ne vous demandera jamais d'appuyer sur « C'était moi ». La page ne demande jamais de mot de passe, de carte ni de code.", "", "{hotel}", "{url}"],
  "it": ["Alle {time} qualcuno ha chiesto al nostro robot della hall una nuova chiave della Sua camera.",
         "Non era Lei? Chiami il nostro responsabile notturno: {night}. Oppure apra il link qui sotto e prema «Non ero io».",
         "Era Lei? Apra il link qui sotto e prema «Ero io» entro le {deadline}. La nuova chiave varrà allora fino a {until}.",
         "Se non fa nulla, la nuova chiave smetterà di funzionare alle {deadline} e il nostro responsabile notturno chiamerà la Sua camera.",
         "Il nostro personale non Le chiederà mai di premere «Ero io». La pagina non chiede mai una password, una carta o un codice.", "", "{hotel}", "{url}"]},
"ap_mail_after_key_subj": {"en": "{hotel}: a new key to your room", "de": "{hotel}: Ein neuer Schlüssel für Ihr Zimmer",
    "fr": "{hotel} : une nouvelle clé pour votre chambre", "it": "{hotel}: una nuova chiave per la Sua camera"},
"ap_mail_after_key": {
  "en": ["A new key to your room was made at {time}.", "Was it you? Then there is nothing to do.",
         "Not you? Call our night manager: {night}. Or open the link below and press “Not me”.",
         "The page never asks for a password, card or code.", "", "{hotel}", "{url}"],
  "de": ["Um {time} Uhr wurde ein neuer Schlüssel für Ihr Zimmer ausgestellt.", "Waren Sie das? Dann ist nichts zu tun.",
         "Waren Sie das nicht? Rufen Sie unsere Nachtleitung an: {night}. Oder öffnen Sie den Link unten und drücken Sie «Das war ich nicht».",
         "Die Seite fragt nie nach einem Passwort, einer Karte oder einem Code.", "", "{hotel}", "{url}"],
  "fr": ["Une nouvelle clé pour votre chambre a été faite à {time}.", "C'était vous ? Vous n'avez rien à faire.",
         "Ce n'était pas vous ? Appelez notre responsable de nuit : {night}. Ou ouvrez le lien ci-dessous et appuyez sur « Ce n'était pas moi ».",
         "La page ne demande jamais de mot de passe, de carte ni de code.", "", "{hotel}", "{url}"],
  "it": ["Alle {time} è stata creata una nuova chiave per la Sua camera.", "Era Lei? Non deve fare nulla.",
         "Non era Lei? Chiami il nostro responsabile notturno: {night}. Oppure apra il link qui sotto e prema «Non ero io».",
         "La pagina non chiede mai una password, una carta o un codice.", "", "{hotel}", "{url}"]},
```
German uses Swiss spelling (ss, never ß) and «» quotes; all four use the formal address. "A new key was made" also fits a key the night manager released.

### 6.3 The page
Unchanged from the SMS record §6.3 to §6.6 (server-rendered, no script, CSS inline with its hash in the CSP, two POST forms with "Not me" first and as large as "It's me", 303 after a press, Origin check, one 404 page for every dead or unknown link, the headers, the masked access log, no room and no name, the views and their texts). Two additions for e-mail. The form time is for both buttons; the second press is for "It's me" only. "Not me" is never doubled, and a too-fast "Not me" is answered with "Please press again" and "Not me" still first, so a guest's "Not me" is never lost: at worst it costs one more press.
- **Form time.** Each served form carries a hidden `t` = `<seconds on the app's clock>.<HMAC-SHA256(process key, token|seconds|view)>` (tests move the clock); the process key is `secrets.token_bytes(32)` made at start, so serving the page still writes nothing. A `not_me`, `me` or `me_sure` POST with a bad, missing or under-3-second `t` changes nothing and re-renders the view with the flash `ap_again` ("Please press again."). A server restart only costs one more press. Reason for "Not me": a scanner that submits the first form would otherwise block a genuine guest's key after every full key (the notice of section 9 goes to most lost-key guests, often to work mailboxes where scanners sit).
- **"Are you sure?"** `choice=me` writes nothing and answers 200 with the view `approve_sure`: heading `ap_h_sure`, lead `ap_p_sure`, then "Not me" first and "Yes, it was me" (`choice=me_sure`). Only `me_sure` runs transition 3. A sandbox that presses the first button at once does nothing; reaching "It's me" needs two specific presses at human speed.

```python
"ap_h_sure": {"en": "Was it really you?", "de": "Waren Sie es wirklich?", "fr": "Était-ce vraiment vous ?", "it": "Era davvero Lei?"},
"ap_p_sure": {"en": "Press only if you asked at the robot yourself, or someone registered in your room did. The new key then works until {until}.",
              "de": "Drücken Sie nur, wenn Sie selbst am Roboter gefragt haben oder eine Person, die mit Ihnen in diesem Zimmer gemeldet ist. Der neue Schlüssel gilt dann bis {until}.",
              "fr": "N'appuyez que si vous avez demandé vous-même au robot, ou une personne enregistrée dans votre chambre. La nouvelle clé restera alors valable jusqu'au {until}.",
              "it": "Prema solo se ha chiesto Lei stesso al robot, o una persona registrata nella Sua camera. La nuova chiave varrà allora fino a {until}."},
"ap_btn_me_sure": {"en": "Yes, it was me", "de": "Ja, das war ich", "fr": "Oui, c'était moi", "it": "Sì, ero io"},
"ap_again": {"en": "Please press again.", "de": "Bitte drücken Sie noch einmal.", "fr": "Veuillez appuyer encore une fois.", "it": "Prema di nuovo, per favore."},
```

## 7. The robot screen (decision 5)

As the SMS record §7 (reuse `SCREENS['lk-key']`, fixed code texts never phrased by Apertus, no scrolling, nothing asked at the robot), with the words changed from phone to mail. Result field `approval` = `{"until", "minutes", "confirm_until", "sim"}`; `notified` = `"mail"`, `"failed"` or `null`.

```python
"granted_provisional": {
  "en": "Thank you. Your key card for room {room} works for {minutes} minutes, until {time}. We sent an e-mail from {hotel} to the address you gave at check-in. Open it on your phone and press “It's me”: your key then works until {until}.",
  "de": "Vielen Dank. Ihre Schlüsselkarte für Zimmer {room} gilt {minutes} Minuten, bis {time} Uhr. Wir haben eine E-Mail von {hotel} an die Adresse vom Check-in geschickt. Öffnen Sie sie auf Ihrem Telefon und drücken Sie «Das war ich»: Dann gilt Ihr Schlüssel bis {until}.",
  "fr": "Merci. Votre carte-clé pour la chambre {room} est valable {minutes} minutes, jusqu'à {time}. Nous avons envoyé un e-mail de {hotel} à l'adresse donnée à l'arrivée. Ouvrez-le sur votre téléphone et appuyez sur « C'était moi » : votre clé restera valable jusqu'au {until}.",
  "it": "Grazie. La Sua chiave per la camera {room} vale {minutes} minuti, fino alle {time}. Abbiamo inviato un'e-mail di {hotel} all'indirizzo indicato al check-in. La apra sul telefono e prema «Ero io»: la chiave varrà fino a {until}."},
```
```js
yourMail: ['Our e-mail', 'Unsere E-Mail', 'Notre e-mail', 'La nostra e-mail'],
yourMailV: ['Open the mail from {hotel} on your phone and press “It’s me”. Not in your inbox? Look in spam.', 'Öffnen Sie die E-Mail von {hotel} auf Ihrem Telefon und drücken Sie «Das war ich». Nicht im Posteingang? Schauen Sie im Spam nach.',
  'Ouvrez l’e-mail de {hotel} sur votre téléphone et appuyez sur « C’était moi ». Pas dans la boîte de réception ? Regardez dans les spams.', 'Apra l’e-mail di {hotel} sul telefono e prema «Ero io». Non è nella posta in arrivo? Guardi nello spam.'],
phoneInRoom: ['Phone in your room?', 'Telefon im Zimmer?', 'Téléphone dans la chambre ?', 'Telefono in camera?'],
phoneInRoomV: ['Go up now: the key works until {time}. Once inside, you can stay. Press “It’s me” there.', 'Gehen Sie jetzt hinauf: Der Schlüssel gilt bis {time} Uhr. Im Zimmer können Sie bleiben. Drücken Sie dort «Das war ich».',
  'Montez maintenant : la clé est valable jusqu’à {time}. Une fois dans la chambre, vous pouvez y rester. Appuyez là-haut sur « C’était moi ».', 'Salga ora: la chiave vale fino alle {time}. Una volta in camera, può restarci. Prema lì «Ero io».'],
mailFailedV: ['We could not send the e-mail. The night manager has been told. Your key works until {time}.', 'Die E-Mail konnte nicht gesendet werden. Die Nachtleitung ist informiert. Ihr Schlüssel gilt bis {time} Uhr.',
  'L’e-mail n’a pas pu être envoyé. Le responsable de nuit est prévenu. Votre clé est valable jusqu’à {time}.', 'Non è stato possibile inviare l’e-mail. Il responsabile notturno è avvisato. La chiave vale fino alle {time}.'],
simInbox: ['Simulated inbox', 'Simulierter Posteingang', 'Boîte simulée', 'Posta simulata'],
aMessageV3: ['We sent a short e-mail to the address given at check-in.', 'Wir haben eine kurze E-Mail an die Adresse vom Check-in geschickt.',
  'Nous avons envoyé un court e-mail à l’adresse donnée à l’arrivée.', 'Abbiamo inviato una breve e-mail all’indirizzo indicato al check-in.'],
```
Three rows: `p-key` "Works until 23:56"; `yourMail`/`yourMailV` (or `mailFailedV` when `notified` is `"failed"`); `phoneInRoom`/`phoneInRoomV`, which replaces "No phone at hand?" and keeps its message: once inside you can stay, after the deadline the night manager helps. The tag `simInbox` shows in `sim` mode. `provUntil`, `provMsg` and the rest of the SMS record §7.2 stay, with "message" read as "e-mail".

## 8. Staff side and the night call

As the SMS record §8: alerts are night-call records (`key_denied`, `key_lapsed`, `send_failed`), `can_key` false while the room is closed, "Release key" sends the `after_key` mail, never to the booking address; with `HEMY_NIGHT_CALL=off` the same go into `handover`. Changes: "message to the guest's phone" reads "e-mail to the guest"; `send_failed` adds the reason class (`timeout`, `refused: night cap`, `login failed`, `not configured`), never the server's reply text. New cap `night_key_no_address`. The outbox card shows the masked address. Staff never press for a guest; in `sim` the simulated inbox (`/inbox`, staff token) stands for the guests' mailboxes, which is why `sim` never runs with real guests.

## 9. The notice after every key

As the SMS record §9, by e-mail: every `FULL` key and every key the night manager releases sends `ap_mail_after_key` to the address on file, instead of the night pass's "Was this you?" to the booking e-mail. F14 counts only `sent` rows. "Not me" from a notice blocks that key, closes the room and alerts.

## 10. Modes and settings (decision 2)

| Variable | Default | Values and rule |
|---|---|---|
| `HEMY_APPROVAL` | `off` | `off`: the build without the step, byte for byte. `sim`: simulated inbox, nothing sent. `mail`: real sending. |
| `HEMY_APPROVAL_WINDOW_MIN` | `15` | 5 to 30 |
| `HEMY_APPROVAL_CONFIRMED` | `0700` | `0700` (today's unsure key), `noon` or `checkout` |
| `HEMY_APPROVAL_BASE_URL` | empty | `https://...`, or `http://127.0.0.1:<port>` / `http://localhost:<port>` (USB demo). No trailing slash. Never taken from `Host`. Required in `mail` mode. |
| `HEMY_SMTP_HOST` | empty | e.g. `smtp.gmail.com` |
| `HEMY_SMTP_PORT` | `465` | integer |
| `HEMY_SMTP_TLS` | `ssl` | `ssl` (TLS from the start, 465), `starttls` (587), `none` (only for host `127.0.0.1` or `localhost`: the tests' fake server, a local Postfix) |
| `HEMY_SMTP_USER` | empty | the account; **secret** |
| `HEMY_SMTP_PASSWORD` | empty | the app password; spaces are removed; **secret** |
| `HEMY_MAIL_FROM` | = user | sender address; must equal the account for Gmail (an unconfirmed address is replaced: facts-email 1.1) |
| `HEMY_MAIL_FROM_NAME` | `HOTEL_NAME` | display name |
| `HEMY_MAIL_DEMO_TO` | empty | `mail` mode tonight: the one team inbox every synthetic stay uses (5.3); **secret** |
| `HEMY_MAIL_CAP_NIGHT` | `50` | mails per hotel night, both kinds |

- All are registered with `register_setting`. **Every line of this table lives in `state/mail.env`** (git-ignored: `.gitignore` line 30 ignores all of `state/`, checked with `git check-ignore` at 01:05), readable only by the owner (`chmod 600`), passed only to the demo server: `release.sh --port 8011 --settings state/mail.env ...`. Not in `state/settings.env`: `release.sh` reads that file automatically for the real server on port 8000 (lines 106 to 108) and passes every line through `env` (line 212), so the password would sit in the robot server's environment (checked in the code at 01:04).
- **`release.sh` fence** (in the patch, about 8 lines): on port 8000 it adds `env -u` for `HEMY_APPROVAL`, `HEMY_APPROVAL_BASE_URL` and every `HEMY_SMTP_*` and `HEMY_MAIL_*` name, so nothing from the calling shell reaches the real server (the start line runs `env` without `-i`, so the inherited shell does reach it today), and it skips such lines in the settings file with a one-line warning. It never refuses to start the real server: a wrong line must not stop the robot on Saturday morning.
- `register_setting` gets a `secret=True` flag (user, password, demo address): `/api/staff/settings`, and with it `release.sh`'s printed settings, which go to the server log, show only `set` or `not set`. No log line, page, event, test fixture or error message ever holds the value. Never on a command line by hand.
- Only the Python standard library: `smtplib.SMTP_SSL` or `SMTP` + `starttls`, both with `ssl.create_default_context()`; `email.message.EmailMessage`. No new dependency (facts-email 1.3).
- **At start, the guest flow never crashes.** Settings are checked once, without network: `mail` mode with a missing host, user, password, base URL or demo address logs one line `approval mail not configured: <names>` (names, never values), shows a red line on `/staff`, and runs as **no channel**: the unsure case gives today's key until 07:00 with the flag (5.4), nothing to the booking address. That is visible to staff and is the designed no-channel path, not a silent fallback. A wrong password is found only by sending: each such send is a failed send (short key, `send_failed` with `login failed`). After 3 failed sends in a row the staff page shows "Mail is failing: check the app password, or switch the demo server to sim".
- `GET /api/health` never reports the mode or mail status (it would tell anyone what an unsure result gives).
- Switch modes only with no approval open; a switch to `off` makes open links answer 404.
- **Stage fallback without a restart:** in `mail` mode with `HEMY_MAIL_DEMO_TO` set, `SimInbox` also keeps each sent message in memory (the last 200, nothing on disk), and `/inbox` (staff token) works. If the mail is late, the presenter opens `/inbox` on the laptop and presses there. The page's Origin check already accepts the server's own origin (SMS record §6.3), so this works on `http://127.0.0.1:8011`. Without `HEMY_MAIL_DEMO_TO` (a real hotel) there is no copy and `/inbox` answers 404, so staff can never press for a guest.

## 11. The address of the page (decision 3)

The phone must reach `HEMY_APPROVAL_BASE_URL + /a/<token>`. The guest server and the demo server stay on 127.0.0.1. Between any tunnel and the demo server sits the **path filter** `src/tools/approval_gate.py` (from the tested sketch in facts-email 5.5, about 35 lines, standard library): 127.0.0.1 only; passes only `GET`, `HEAD` and `POST` on `^/a/[A-Za-z0-9_-]{22}$`, everything else 404 (other methods 501); POST bodies at most 2000 bytes; forwards `Origin`, `Content-Type`, `Content-Length`, `Accept`, `Accept-Language`, `User-Agent`; **sets `Host` to the demo server's own `127.0.0.1:<port>` (`127.0.0.1:8011`)** instead of forwarding the phone's; writes no log.

Why the Host rewrite (checked in `src/hemy/api.py` lines 251 to 280 at 01:04): the server's `_HostCheck` accepts only `127.0.0.1`, `localhost` or `[::1]` with the port the server itself listens on, plus `HEMY_ALLOWED_HOSTS`. A phone behind the filter sends `Host: 127.0.0.1:8012` or a tunnel name, and gets **400 bad_host**. The page's Origin check compares with the origin of `HEMY_APPROVAL_BASE_URL`, so the rewrite does not break it. **Never `HEMY_ALLOWED_HOSTS=*`** on a server that a tunnel reaches: it switches off the guard against DNS rebinding for the whole server.

Ports for the demo: demo server **8011**, filter **8012**. Never 8000, 8080, 8200, 18080, 18091, 18093.

Which way, in order of preference:
1. **USB, no public address, no filter (default for the video and the pitch).** An Android phone on USB: `adb devices` to read its serial, then `adb -s <serial> reverse tcp:8011 tcp:8011` (always with `-s`: the robot or the door phone may be on USB too, and a bare `adb reverse` then fails with "more than one device"; never the door phone). Base URL `http://127.0.0.1:8011`. The phone sends `Host: 127.0.0.1:8011`, which the host check accepts. The mail is really sent and really arrives, but only the phone on the cable can open the link: no scanner, preview service or stranger reaches the page, and no machine or tailnet name shows. The phone could reach other routes of the demo server, but it is the team's own phone on a cable, and staff routes still need the staff token. The pitch says that this does not show a guest on mobile data reaching the page. iPhones have no `adb`: with an iPhone, only route 2 works.
2. **Tailscale Serve** (tailnet only) to a phone with the Tailscale app on the captain's tailnet: `tailscale serve --bg 8012`, base URL `https://<machine>.<tailnet>.ts.net`. Check first that neither name carries a real name; never write it into the repository.
3. **Public, only if a juror must open a link on their own phone:** Tailscale Funnel (`tailscale funnel --bg 8012`, stable name, beta, DNS up to 10 minutes, name in public certificate logs) or a cloudflared quick tunnel (`cloudflared tunnel --url http://127.0.0.1:8012`, no account, a new random `trycloudflare.com` name at every start, a host that attackers also use, and Cloudflare ends TLS so it sees the path with the token). Always in front of the filter, never in front of the server. Not for a hotel.

Start order for routes 2 and 3: (1) the filter; (2) the tunnel, and read the address; (3) write it as `HEMY_APPROVAL_BASE_URL` into `state/mail.env`; (4) start the demo server; (5) send the test mail (19) and open its link on the phone. Route 1: section 19.2. **When the address changes** (a quick tunnel restarts): every mail already sent is dead. Write the new address, restart the demo server, reset the pitch room (`POST /api/staff/reset {"room": ..., "key": true}`), and start again from a new session.

## 12. What e-mail is weaker at than SMS, and what the design does (decision 6)

| Weakness | What the design does | What stays open |
|---|---|---|
| A mailbox opened with a password only (NIST's first reason; often no second factor) | The stay questions come first and decide; a press only keeps today's key until 07:00, it never adds time; "Not me" works until check-out; one mail per room and night; no room or name in it | Whoever logs into the guest's mailbox can press "It's me" |
| Forwarding rules (a forward set up by someone who once had access) | As above; the guest's own copy still carries "Not me", which wins over "It's me" at any time | The forward's owner gets each mail and can press first |
| Shared, team or company mailbox; an assistant | The desk asks "a mailbox only you read?"; the check-in notice says every reader can press; work mail scanners see only a page that acts on a button | A colleague or assistant can press |
| The booker reads the mail | The address is never taken from the booking or online check-in (5.1) | A guest who gives the booker's address themselves |
| Mail scanners and sandboxes open links | A page load changes nothing; no script; "Not me" first; both buttons need 3 seconds and "It's me" a second press, so an instant scanner press does nothing | No source says whether a sandbox ever submits forms |
| Delivery delay (greylisting; Apple Mail on Fetch) | Fails closed: no press, the key stops after 15 minutes and the night manager calls; the window is not lengthened | More genuine guests lapse than with SMS; not measured |
| The spam folder | Plain text, one visible link, no shortener, the hotel's name in sender and subject; the robot says "look in spam"; in a hotel, its own domain with SPF, DKIM and DMARC `p=reject`, and the sender address named at check-in | Lands in spam = no press = lapse and a call |
| Seen on every device signed into the mailbox | Nothing in the mail names the room or the guest; the link comes last | An old tablet or a partner's device can press |
| Fake hotel mails (a hotel name in front of any address; RFC 7489 12.4) | The page asks for nothing but a press; the guest is told the one sender address | Our demo's Gmail sender is exactly this pattern: demo only, and we say so |

Where e-mail is not worse: free; no per-message cost to exhaust; reaches foreign guests whose numbers cannot receive a Swiss SMS sender; a lock screen shows the subject and first lines, not the link.

**On stage, about 20 seconds, in these words** (only once built and tested):
> "The stay questions decide. When they are only fairly sure, the key works for 15 minutes and we e-mail the guest. The mail cannot open a door. It can only shut one: 'Not me', or no answer, and the key stops and the night manager knows. 'It's me' keeps the key we give today, nothing more. No new device: the guest's own phone. It is a switch: an air-gapped hotel turns it off and nothing leaves the building."

**Only if a juror asks** (one sentence each):
- "Is e-mail not too weak?" → "Too weak to let anyone in, yes. That is why it can only take access away: whoever reads the mail gets nothing they would not have had without it."
- "Is the phone not just another key?" → "A key opens doors. This link only closes them. Nobody needs the phone to get in."
- "Does NIST not forbid e-mail?" → "NIST forbids e-mail as proof of identity. We do not use it as proof: the stay questions decide, and the mail is a warning to the guest, like a bank's 'was this you?' notice."
- "Extra cost?" → "None per mail; it goes through the hotel's own mail server. The real cost is the desk asking for an e-mail address at check-in, which we have not built."
- "Why Gmail?" → "Because it is free for a hackathon. A hotel sends from its own mail server."

Never on stage: the NIST quotes word for word ("SHALL NOT", "no longer considered acceptable"). They invite "then why do you?" They stay in the report, with the context of this section.

## 13. The data flow for the report (decision 7)

| Arrow | What it carries | Stored where, how long |
|---|---|---|
| Out: Hemy → mail server → guest's mail provider → the guest's devices (one mail per key event; in a hotel also one test mail at check-in) | Sender name and address, the guest's address, subject, time, deadline, the night number, the link (base URL + 22-character random token). No room, name, dates or answers. | Hemy: outbox row with `[link]` and the masked address; `approvals` row with the token's hash only; the clear address in `contacts` until departure day 12:00 (designed). Mail server: queue until delivered, no sent copy kept (configure it so). Guest's mailbox: as long as the guest keeps it; the link is dead after check-out. Replies, out-of-office answers and bounces bring a copy with the live link back to the sender's mailbox: in a hotel a no-reply mailbox nobody reads (6.1). **Demo: Gmail keeps a full copy with the live link in the sender's Sent folder, on every device signed into that account; empty Sent and the inbox after each rehearsal and after the pitch.** |
| In: the guest's browser → (tunnel) → filter → Hemy | `GET /a/<token>`; one `POST` with `choice` and the form time `t` | Access log with the token masked; the filter logs nothing; a cloudflared quick tunnel's provider sees the path (TLS ends at Cloudflare); Tailscale's relay does not decrypt. The press: `approvals.decided_at`, one audit line. |

With the step on, Hemy is **on-premise** (with the hotel's own mail server) **but not air-gapped**: one mail leaves the building and one button press comes back. The core check sends nothing out; the step is an optional add-on, off by default, and an air-gapped hotel runs without it (today's key until 07:00). Helbling asked for a data flow "showing that no data leaves the on-premises environment": draw the step as a separate, switchable box with these two arrows. The demo adds Google (a foreign closed service; facts-email 7) and possibly a tunnel; the report names both as demo-only.

## 14. Threats

The SMS record §13 holds with "phone" read as "mailbox", plus the rows of section 12. Changed rows: "someone who rebinds the contact" needs the desk in person (5.1); "ex-partner or a device that still gets the guest's mail" now includes every device and person with the mailbox; "thief with the phone" also needs the mail app unlocked; "link scanners" are more common and are answered by the form time and the second press. The simulation formulas of the SMS record §14 hold only with the default `0700`: then a press gives nothing beyond today's key, so the booker's figures can only go down, never up. With `noon` or `checkout` they do **not** hold for e-mail: the SMS record's "with noon they stay at 1.6%" assumed the booker never gets the message, and by e-mail the people who read the guest's mailbox overlap with the booker. Nobody has simulated that case. The share of stays with an address and the press rates by mail are assumptions, none measured.

## 15. Tests and the manual run

Tests **never send real mail**. `src/tests/fake_smtp.py` (about 45 lines): a threaded `socketserver` on `127.0.0.1:0` that speaks plain SMTP (`EHLO`, `MAIL`, `RCPT`, `DATA`, `QUIT`) and keeps messages in a list; modes "accept", "refuse" (550), "hang" (sleeps past the timeout). Apps in tests use `HEMY_SMTP_TLS=none`, host 127.0.0.1. (`smtpd` is gone from Python 3.12, so no library server.)

The 18 tests of the SMS record §15.1 stay, renamed for mail (`test_messages_hold_no_room_no_name...` checks subject and body in four languages: no room, no first name, no booking reference, the link on the last line, `text/plain` only, `Auto-Submitted` present, the do-not-reply line present). `test_its_me_extends_until_noon` now runs with `HEMY_APPROVAL_CONFIRMED=noon` set explicitly; the default is covered by `test_its_me_keeps_todays_key_until_0700`. Added (the demo slice of 18 builds only some of all these):

| Test | What it proves |
|---|---|
| `test_mail_mode_sends_one_mail_to_the_fake_server` | `mail`: one message to `HEMY_MAIL_DEMO_TO`, From display name, the token only in the body, never in the outbox or a log |
| `test_mail_refused_or_hanging_is_a_failed_send` | 550 and a hang: short key stays, `send_failed`, `notified: "failed"`, link alive |
| `test_night_cap_refuses_and_alerts` | cap 2: the third send is `refused`, counted as failed |
| `test_missing_settings_start_without_crash` | `mail` without a password: the server starts, health is 200, the unsure case gives the key until 07:00 with the flag, the staff settings show `not set`; then with every secret set: the staff settings show `set` and never a value; no secret in any response or log line |
| `test_presses_need_three_seconds_and_its_me_two` | `not_me` under 3 s writes nothing and shows "Please press again" with "Not me" first; a second valid `not_me` blocks the key. `me` writes nothing; `me_sure` under 3 s writes nothing; a valid `me_sure` confirms; a forged `t` is refused |
| `test_its_me_keeps_todays_key_until_0700` | default `0700`: after "It's me" the key ends at today's `LIMITED` end (07:00), the flag `ask_about_night_key` is set, no lapse alert follows |
| `test_mail_mode_keeps_a_sim_copy_for_the_stage` | `mail` with `HEMY_MAIL_DEMO_TO`: the fake server got the mail and `/inbox` (staff token) shows it; a press from `/inbox` with `Origin: http://127.0.0.1:<port>` works; without `HEMY_MAIL_DEMO_TO`, `/inbox` is 404 |
| `test_gate_publishes_only_the_page` | the filter: `/a/<22>` passes GET, HEAD, POST; `/staff`, `/api/...`, `/`, `/a/short`, dot-dot paths 404; DELETE 501 |
| `test_gate_in_front_of_the_real_app` | the filter in front of the real app (uvicorn on a free port in a thread), request with `Host: 127.0.0.1:<filter port>` and `Origin: http://127.0.0.1:<filter port>`: GET 200, valid POST 303, not 400 `bad_host` |

The whole existing suite stays green with the default `off`.

**Manual run** (the SMS record §15.2, with mail): first in `sim` on the scratch port 8011 with a scratch state folder; then once in `mail` with the fake server; the one real send is the captain's test mail of section 19 and the rehearsal. Screenshots into `hemy/docs/approval/run/`, with the address blurred.

## 16. Sentences the pitch and the report may use, and must not

**May use** (each only once built and tested; the check in brackets):
- The one-sentence version (1), the slide line "The mail cannot open a door. It can only shut one.", and the 20-second stage text and the answers of section 12.
- "'It's me' keeps the key we give today. It never adds time." (default `0700`; `test_its_me_keeps_todays_key_until_0700`)
- "Opening the link changes nothing. Only a button press acts, at human speed, and 'It's me' needs two presses." (`test_page_load_changes_nothing`, `test_presses_need_three_seconds_and_its_me_two`)
- "The mail names neither the guest nor the room." (`test_messages_hold_no_room_no_name...`)
- "With the step on, Hemy is on-premise but not air-gapped: one mail leaves the building and one button press comes back. With the step off, nothing leaves, and the unsure case gives today's key until 07:00."
- "In the demo, one real e-mail per approval is sent from a personal Gmail account to a team address. A hotel sends from its own mail server. No participant's address was collected."
- "In a hotel, the desk takes the guest's own address at check-in, never the booking address and never at the robot. This part is designed, not built."
- Delivery times only as measured: "In our rehearsal, three mails arrived after N, N and N seconds."

**Must not say:**
- "No data leaves the premises" or "air-gapped" with the step on.
- "E-mail proves identity", "second factor", "authentication", "secure login", "verified guest".
- The NIST quotes on stage ("SHALL NOT", "no longer considered acceptable"); they belong in the report, with the context of section 12.
- "Delivered within seconds", or any delivery time not measured in the rehearsal.
- "Tested with participants" or "guests tried the e-mail step": the step is not in Saturday's test.
- "Works for every guest"; "FADP compliant" or "GDPR compliant" (say "designed along FADP Art. 6, 8 and 19").
- "Swiss-hosted" or "sovereign" for the demo's mail: it goes through Google.
- That the desk form, the test mail at check-in, the `contacts` table or "confirm first" exists.
- "Pressing 'It's me' gives a longer key" (untrue with `0700`; with `noon` it must be said as "a press can add the morning hours").
- Any real address, on a slide, in the video (blur it) or in the repository.

## 17. Apertus

No job in this step. Every mail and page text is fixed code text; every decision is code's. Apertus may later draft more languages offline for a person to review. (The e-mail step has no AI in it on purpose: a security message is fixed, checked text.)

## 18. The build checklist (decision 8)

**Gate.** Start after the night pass is merged (its `docs/night/` notes say so; now expected at about 06:00, not 02:30). Before starting anything heavy, read `MemAvailable` in `/proc/meminfo`; under 4 GiB, wait. Copy the merged `src` to a private folder (for example `/tmp/claude-1000/s/965696757333/scratchpad/approval-build/src`); never touch `hemy/src`, port 8000 or the real state folder. Re-read the merged `engine.py`, `config.py` (`register_setting`), `api.py`, `store.py`, `release.sh` and the night call. Deliver `diff -ruN` as `hemy/docs/approval/approval.patch`. One builder; tests **never send real mail** (the fake server of 15). Run `test_approval.py` as you go; run the whole suite with the default `off` once at the end, only when the lead says no other heavy process runs (Saturday's test with people runs 08:30 to 11:30 on the same laptop). The step is not in that test; whether the patch enters `hemy/src` after 11:30 is the lead's call.

**The demo slice: build this first, in this order** (about 1,150 lines, about 2 to 2.5 hours; the full spec was 3 to 4):

| # | File | What | Lines |
|---|---|---|---|
| 1 | `config.py` | the settings of 10 (`HEMY_APPROVAL_CONFIRMED` default `0700`); `secret=True` in `register_setting` and in `pass_values`; `confirm_until` helper | 55 |
| 2 | `store.py` | `approvals` table and methods as the SMS record §22.1 item 2; delivery `refused`; `mails_tonight()` for the cap | 95 |
| 3 | `i18n.py` | texts of 6.2 (with `ap_mail_roommate`, `ap_mail_noreply`), 6.3, `granted_provisional` of 7; the page texts of the SMS record §6.6 | 160 |
| 4 | `approval.py` (new) | `Message` (+ `subject`), `SimInbox` (+ the copy in `mail` mode with `HEMY_MAIL_DEMO_TO`), `SmtpMail` (one connection per mail inside `asyncio.to_thread`, `smtplib` timeout 4 s inside `wait_for` 5 s, `ssl.create_default_context()`, never logs the reply text, never `set_debuglevel`), `Approvals` (unsure path; form time on both buttons; `approve_sure` view; cap; config check) | 300 |
| 5 | `events.py` | `"approval"` event; `public_view` short set | 4 |
| 6 | `engine.py` | the unsure path of the SMS record §22.1 item 6; `notified` `mail`/`failed`; `0700` keeps the `LIMITED` end and the flag | 45 |
| 7 | `api.py` | routes `/a/{token}`, `/inbox`; mode `mail`; sweep task; night-call reasons; staff room reset ends approvals; the `/a/` mask in `_QuietAccessLog`; secrets never in responses | 110 |
| 8 | `src/tools/release.sh` | the fence of 10: `env -u` for every approval and mail name on port 8000; skip such file lines with a warning; never refuse to start | 8 |
| 9 | `src/tools/mail_test.py` (new) | `--settings FILE`: sends one test mail to `HEMY_MAIL_DEMO_TO`; prints "sent in N.N s" or the error class only (`login failed`, `timeout`, `refused`, `not configured`) | 35 |
| 10 | `src/tests/fake_smtp.py`, `test_approval.py` | 12 tests: from the SMS record `test_off_mode_is_unchanged`, `test_page_load_changes_nothing`, `test_not_me_blocks_only_its_key_and_counts_nothing`, `test_no_press_lapses_and_alerts`, `test_messages_hold_no_room_no_name...` (renamed for mail); from 15 `test_mail_mode_sends_one_mail_to_the_fake_server`, `test_mail_refused_or_hanging_is_a_failed_send`, `test_night_cap_refuses_and_alerts`, `test_missing_settings_start_without_crash`, `test_presses_need_three_seconds_and_its_me_two`, `test_its_me_keeps_todays_key_until_0700`, `test_mail_mode_keeps_a_sim_copy_for_the_stage` | 45 + 300 |
| 11 | manual run | 15, in `sim` then `mail` with the fake server; then the real send of 19.1 | — |

**Never cut:** a page load writes nothing; "Not me" first; the form time on both buttons; the second press for "It's me"; the cap; the no-crash start; secrets never shown or logged; the token only hashed and masked in the log; the `release.sh` fence; the host check never switched off.

**If the slice runs late, cut in this order:** (1) `test_mail_mode_keeps_a_sim_copy_for_the_stage` and `test_night_cap_refuses_and_alerts` become manual checks; (2) the French and Italian page and mail texts (the demo runs in English and German; the four-language test then checks two); (3) the `/inbox` copy in `mail` mode (the stage fallback is then the recorded clip, 19.2). **If the slice is not green by 11:00, the step appears only as a recorded clip from the rehearsal, or not at all.**

**After the slice, only if time is left:** the notice after every key (section 9, about 60 lines and `test_every_key_gets_a_sent_notice`); `approval_gate.py` with the Host rewrite and its two tests (needed only for Tailscale or a tunnel; about 35 + 60); the kiosk rows of 7 and the `simInbox` tag (about 60); `door.js` immediate lock; `ops.js` wording; the rest of the SMS record's 18 tests.

After the builder: RUNBOOK gets `state/mail.env`, the demo recipe of 19.2 with the exact start command, and the captain's steps of 19.1; `docs/CONTRACT.md` gets the routes; the report and the deck use only the sentences of 12 and 16.

## 19. The captain's part, and the demo recipe

### 19.1 What the captain must do before real sending can be tested: three minutes

Three minutes with a Google account he already has and that already has 2-Step Verification on. His own Gmail works, as he ruled. Recommended: a second Gmail account he already owns, because a Gmail app password also opens the whole mailbox (over IMAP), and it will sit on a hackathon laptop until revoked. Not a brand-new account: making one takes about 15 minutes or more, and any personal account that suddenly sends automated mail may get a "verify it's you" check or a temporary block (facts-email line 42, not verified); our reasoning, not a source, is that an account with some history is less likely to.

1. On the **sending** account, open myaccount.google.com/apppasswords. Name it `hemy-demo`, press Create, copy the 16 letters. (If the page says app passwords are not available, turn on 2-Step Verification under Security first: about 5 more minutes.)
2. On the laptop, open `~/projects/hack-apertus-basel/hemy/state/mail.env` in a text editor (a new file; not with `echo` on the command line) and write these lines, replacing the three placeholders with the real values. Then run `chmod 600 ~/projects/hack-apertus-basel/hemy/state/mail.env`.
   ```
   HEMY_APPROVAL=mail
   HEMY_APPROVAL_BASE_URL=http://127.0.0.1:8011
   HEMY_SMTP_HOST=smtp.gmail.com
   HEMY_SMTP_PORT=465
   HEMY_SMTP_TLS=ssl
   HEMY_SMTP_USER=sender@example.org
   HEMY_SMTP_PASSWORD=abcd efgh ijkl mnop
   HEMY_MAIL_FROM_NAME=Hotel Apertus Basel
   HEMY_MAIL_DEMO_TO=inbox@example.org
   ```
   Not into `state/settings.env`: that file goes to the robot's real server.
3. Tell the lead which **Android phone** receives the demo mail: it must be signed in, in the Gmail app with notifications on, to the receiving account (`HEMY_MAIL_DEMO_TO`). That account must be **a different account from the sender** (Gmail may not notify you about mail you sent to yourself; not verified). His own second account, or a teammate's who agreed. **Never a participant's.**

After the event: remove the app password on the same Google page, and empty Sent and the inbox of both accounts.

### 19.2 The demo recipe from a cold start

Ports: demo server 8011 only. Never 8000, 8080, 8200, 18080, 18091, 18093. The robot keeps serving the real server; the demo kiosk runs in the laptop's browser.

1. `grep MemAvailable /proc/meminfo`: at least 4 GiB, otherwise wait.
2. Plug in the Android demo phone. `adb devices` and note its serial (not the robot, not the door phone). `adb -s <serial> reverse tcp:8011 tcp:8011`.
3. Start the demo server from the **patched copy**, with a scratch data and state folder and only `state/mail.env` as settings, in `replay` mode while the test with people runs (no load on the model server; `live` for the pitch only if the lead says the model server is free). The shape: `<copy>/src/tools/release.sh --port 8011 --mode replay --data <scratch>/hotel --state <scratch>/state --settings ~/projects/hack-apertus-basel/hemy/state/mail.env`. The builder writes the exact, tested command into RUNBOOK (and checks that it runs the copy's code).
4. Open `http://127.0.0.1:8011/staff`: no red "approval mail not configured" line; the settings show `mail`, and `set` for the secrets.
5. Warm-up: `<copy>/src/tools/mail_test.py --settings ~/projects/hack-apertus-basel/hemy/state/mail.env`. It prints "sent in N.N s". The mail must reach the phone as a notification, in the inbox, not in spam.
6. Check a synthetic guest in at `/desk`; at the kiosk (`http://127.0.0.1:8011/?fs=1`) lose the key and answer so that the result is the unsure case. Note which answers do this, in the rehearsal.
7. The kiosk shows "15 minutes, until HH:MM". The phone buzzes. Open the mail, open the link: two buttons, "Not me" first. Wait 3 seconds. Show either "It's me", then "Yes, it was me" (the door route shows the key until 07:00), or "Not me" (the door locks at once, the night-call card appears on `/staff`).
8. Before the next run: `POST /api/staff/reset {"room": ..., "key": true}` (one approval per room and night), or use another room.

**Fallback to the simulated inbox (no restart, no new session):** if no mail is on the phone 20 seconds after the kiosk shows the key, open `http://127.0.0.1:8011/inbox` on the laptop (staff token), open the newest mail's link and press there. Say: "The mail is on its way; here is the same mail." If the demo server itself fails: play the recorded clip. If mail keeps failing before the pitch ("Mail is failing" on `/staff`): set `HEMY_APPROVAL=sim` in `state/mail.env` and restart the demo server, which takes one to two minutes and needs a new session, so do it before the pitch, never during it.

**Rehearsal (morning, after the captain's 19.1):** three timed real sends; write down send time, arrival, notification shown or not, inbox or spam, and whether Gmail's "Show original" says SPF and DKIM PASS. Record one full run (steps 6 and 7) as the clip for the video and for the fallback. Empty Sent and the inbox afterwards.

**After the pitch:** `adb -s <serial> reverse --remove tcp:8011`; stop the demo server as RUNBOOK says for trial servers; empty Sent and the inbox of both accounts.

## 20. The limits to state

Say these plainly, in the report and when asked:
- Pressing "It's me" shows only that someone who can read the guest's mail agreed. It does not show who stood at the robot. A partner, an assistant, a shared mailbox or a forwarding rule can press.
- With an address on file, an impostor still has 15 minutes to get in. Once inside, the key's end removes nobody.
- A late mail, the spam folder, a dead phone or a phone that does not fetch mail in time: a genuine guest gets a call and a card that stops after 15 minutes. How many: not measured. The room-mate case can end the same way.
- With the step on, one mail leaves the building: on-premise, not air-gapped. An air-gapped hotel runs without the step.
- The demo sends through Google, a foreign closed service, from a personal account. Its sender looks like the fake hotel mails the design warns about. A hotel sends from its own mail server and domain.
- The USB demo does not show a guest on mobile data reaching the page.
- The desk address form, the test mail at check-in and the `contacts` table are designed, not built. In the demo every synthetic stay uses one team inbox.
- The step was not tested with participants, and no participant's address was collected.
- Delivery times: only what the rehearsal measured. Whether mail scanners ever submit forms: no source says; the 3-second form time is our idea, not a standard.

## 21. The captain's open questions, each with a recommendation

The lead's defaults hold until he answers. The step is built behind the switch either way.
1. **After "It's me": until 07:00, until noon, or until check-out?** Recommended: **07:00** (the default since the final pass). Then the mail can only take access away, the jury line "it never adds time" is true, and the desk is open at 07:00 anyway. Noon or check-out only with a stronger channel; with e-mail they give whoever reads the mail the morning hours, when the room is usually empty.
2. **When nobody presses: alert the night manager at once, or only flag it for the morning?** Recommended: **at once** (the default). The key has already stopped, and someone may be inside who should not be; a genuine guest pays with one call.
3. **Show the step in the pitch?** Recommended: **in the video as a 15 to 20 second clip, and on stage as the one sentence plus that clip.** Live on stage only if the three rehearsal mails each arrived in under 30 seconds. Leave it out if the judges called the phone "another representation of a key".
4. **Which account sends?** His own Gmail, as he ruled, or (recommended) a second Gmail account he already owns, so that the app password on the laptop cannot open his personal mail.

## 22. Open, not verified, sources, and the review record

**Later:** the desk address form, the test mail at check-in and the `contacts` table (5.1); "confirm first"; ringing the room phone; a hotel's own mail server (Postfix with SPF, DKIM, DMARC `p=reject`) and a no-reply sender (6.1), with headers-only bounces (`RET=HDRS`); the reverse proxy on the hotel's domain (the SMS record §11.2); the simulation and red-team additions, including the booker-reads-the-mail case for `noon`.

**Not verified:** facts-email section 10 in full (display name kept by Gmail; limits for personal accounts; delivery times; Apple Mail on Fetch; whether scanners submit forms; how `trycloudflare.com`, `ts.net` and `127.0.0.1` links are scored by spam filters; the full send time with login; whether Google LLC is certified under the Swiss-US framework); whether Gmail notifies mail sent to oneself; whether Defender holds delivery until its link scan ends for a given company; whether Gmail disables links in mail it puts in spam; and from the SMS record §18: whether 15 minutes is enough for a guest, whether real locks can extend or cut a key, lock-screen defaults, every probability.

**Sources:** facts-email (opened 4 Dec 2026, 23:24 to 23:40, with our SMTP probe, message build and filter test); facts-security and facts-channel-law (21:22); the SMS record §19 and its review record §20; local code read at 00:53 and again at 01:04 on Sat 5 Dec: `src/hemy/api.py` lines 251 to 280 (`_HostCheck`) and 373, `src/hemy/config.py` lines 173, 258 to 308 (`HEMY_ALLOWED_HOSTS`, `host_check`), `src/tools/release.sh` lines 21, 104 to 129, 156 to 175, 212 (settings file, value check, printed settings, `env` without `-i`), `.gitignore` line 30 (`state/` ignored; `git check-ignore` on `state/mail.env` at 01:05); `NOTES.md` (the ruling written at 23:24; Helbling's data-flow wording, line 676).

**Review record (final pass, 01:02 to 01:08).** Every finding was reproduced against this file, the SMS record and the code before it was accepted.

| Finding | Verdict | What changed |
|---|---|---|
| A1, B3: "It's me" until noon gives more than today's key until 07:00, to whoever reads the mail; the booker figures do not carry over | Accepted (checked: 1, 4, 14 and the SMS record line 129) | Default `0700`, flag kept (1, 3, 4, 10, 14); noon and check-out are the captain's question (21) |
| A2: the filter forwards `Host`, the host check answers 400; the quick fix `HEMY_ALLOWED_HOSTS=*` switches the guard off | Accepted (checked: `api.py` 251 to 280) | Default USB route needs no filter (`adb reverse tcp:8011 tcp:8011`); the filter sets `Host`; a test in front of the real app; never `*` (11, 15) |
| A3, B6: the app password reaches the robot server through `state/settings.env`; the inherited shell reaches it too | Accepted (checked: `release.sh` 106 to 108, 212) | `state/mail.env`, the `release.sh` fence, secret flag test, no `set_debuglevel` (5.3, 6.1, 10, 15). **Rejected in part:** a mandatory separate demo account (the captain ruled "from my email"; recommended instead, 19.1, 21); refusing `mail` when `HEMY_DATA` is the real hotel (brittle path check; `mail` needs `HEMY_MAIL_DEMO_TO`, and the fence keeps the mail settings off port 8000) |
| A4: replies, bounces and Sent copies carry live links back to the sender's mailbox | Accepted | "Please do not reply" line; a no-reply sender in a hotel; Sent emptied after each rehearsal (6.1, 6.2, 13, 19). `RET=HDRS` moved to later (not checked whether Gmail supports it) |
| A5: a scanner pressing "Not me" locks genuine guests out after every full key | Accepted | Form time on "Not me" too, one press, never lost (4, 6.3, 15) |
| B1: the build does not fit the time left | Accepted | The demo slice of 18, about 2 to 2.5 hours, cut order, the 11:00 rule |
| B2: the stage fallback needs a restart; same-account sending; bare `adb reverse`; iPhone; "three minutes"; rehearsal | Accepted | `/inbox` copy in `mail` mode (10); two different accounts, `adb -s`, iPhone only on route 2 (11, 19). **Rejected in part:** "15 minutes, not three": three minutes holds for an account he already has with 2-Step on, which 19.1 now requires; a new account is advised against |
| B4: the jury sentences are too long; NIST quotes hand jurors the attack | Accepted | One 20-second stage text, one-sentence answers, NIST off the stage (12, 16) |
| B5: the step is mostly a cost to genuine guests; the room-mate is missing | Accepted | Room-mate case, the honest line, `ap_mail_roommate` (2, 6.2, 20). Its claims about Defender delays and Gmail spam links are listed as not verified |
| Reviser's open items | Settled | Password file: `state/mail.env`. `release.sh` passes the inherited shell: yes (line 212). Missing settings at start: the visible no-channel path, not a silent fallback: confirmed |

One deviation from the job text, on purpose: the job named `state/settings.env` for the password. It is `state/mail.env`, because `release.sh` hands `settings.env` to the robot's real server (checked in the code). The file is git-ignored in the same way.

---

## What the captain must provide or decide before anything is built

1. **The password:** an app password for the sending Gmail account, typed by him with the lines of 19.1 into `hemy/state/mail.env` (git-ignored, `chmod 600`; not `settings.env`, which the robot's server reads).
2. **The receiving address:** the address the demo mail goes to (a different account from the sender: his own second one or a teammate's who agreed, never a participant's), and the Android phone it is signed in on.
3. **The open choices:** 07:00, noon or check-out after "It's me" (recommended 07:00); alert at once on a lapse (recommended yes); the step live, as a clip only, or not at all (recommended: a clip plus one stage sentence).
