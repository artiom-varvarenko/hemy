# The approval step: a 15-minute key, kept or blocked on the guest's own phone

> Kept as the record of the SMS version (final 22:59, Fri 4 Dec 2026). Overruled in its channel by the captain at 23:20; the current spec is `docs/APPROVAL-STEP.md`, which points here for the page HTML, the CSS, the page texts and the review record.

Status: final spec after two independent reviews. The architect's draft was written Fri 4 Dec 2026, 22:06 to 22:24 CET; the two reviews were read 22:25 to 22:38; this version was finished by the finaliser between 22:40 and 22:59. Design only: no code, test, page or other document was changed. One builder implements section 22 in about two hours, in a private copy of `src`, and only after the gate in section 22.0. Everything not needed tonight is in the one list of section 21.

Sources: outside facts come from `docs/approval/facts-security.md` and `docs/approval/facts-channel-law.md` (both written 21:22 today, every source opened there), unless a source is named here. Code facts come from `src/` as it stood between 21:45 and 22:50; the night fix pass is changing `src/` while this is written, so section 22.0 makes the builder re-read the merged code. "Not verified" means exactly that. "Our assumption" or "our reasoning" marks what no source says.

Words used in this file:
- **Unsure case**: the stay questions end in today's `LIMITED` (score at least log2(100) but below log2(1000), or a result capped at that level).
- **Short key**: the key Hemy makes in the unsure case when the guest has a phone on file. It works for 15 minutes.
- **Contact**: the guest's own mobile number, given in person at check-in and checked there by a test message. Tonight every contact is simulated (section 5.1).
- **Night manager**: the person on call at night. Every "no" from Hemy goes to this person (`HUMAN`), through the night call of `docs/night/NIGHT-CALL.md`.
- **Hotel night**: 12:00 to 12:00 the next day, as in `config.hotel_night`.

---

## 1. The sentence and the flow

> **When Hemy is not sure, your key works for 15 minutes, and the phone you gave at check-in decides: "It's me" keeps it until noon tomorrow, "Not me" blocks it at once.**

1. At check-in, the desk takes the guest's own mobile number and checks it with a test message. Never the address of the booking. (Prototype: every in-house stay has a simulated phone; no number is entered anywhere.)
2. At night, a guest who lost the key card answers the stay questions at Hemy, with empty hands. The answers end in the unsure case.
3. Hemy makes a key that works for 15 minutes. At the same moment it sends one SMS to that number: the hotel's name, the time, the night number, and a link at the very end. No name, no room number.
4. The robot screen says: your key is ready for 15 minutes; once inside you can stay; press "It's me" in our message and it works until noon tomorrow; no phone at hand: after the 15 minutes the night manager helps.
5. Opening the link changes nothing. The page shows when and where the key was asked for, and two buttons: "Not me" first, then "It's me".
6. "It's me" within the 15 minutes: the key works until 12:00 the next morning, never past check-out. No ID and no documents are asked for, then or later. A key until check-out still needs a sure answer at Hemy, or the reception by day.
7. "Not me", at any time until check-out: that key is blocked at once and the night manager is alerted. No press within 15 minutes: the key stops opening the door and the night manager is alerted. In both cases Hemy makes no more keys for that room tonight.
8. After every other key (a sure result at Hemy, or a key the night manager releases), the guest's phone gets the same kind of message with only "Not me".
9. No phone on file, or no way to send: today's key until 07:00. Nothing ever goes to the booking address.

The stay questions stay the main check. The phone never opens a door by itself: it can only cut short, or extend until noon, a key that the questions already allowed. Helbling (workshop 05:56) called a phone in place of the key "just another representation of a key"; here the phone is never needed to get in (facts-channel-law, section 0, point 6).

What changed against the lead's proposal of 21:08, for the captain: the window is 15 minutes, as proposed and as the judges were asked (`plan/TEAM-TASKS-REAL.md`, task 1); "It's me" extends the key until noon, not until check-out (setting `HEMY_APPROVAL_CONFIRMED=checkout` gives the proposal's version; section 4); "It's me" is sent only by SMS, and e-mail would carry only the "Not me" notice (section 6.1); a late "It's me" does not bring the key back (told to the captain at 21:12 as "a later press restores the key"; the reason is in section 4).

---

## 2. The captain's question: an impostor with the short key, a guest who does not confirm

The captain asked at about 21:12: "but whhat would happen if the threat actor gets the 15 minute key and/or the user doesnt confirm that it was them".

### 2.1 In words to repeat to the jury

**If an impostor gets the short key:**
- At that moment the hotel sends a message to the real guest's phone. If the guest presses "Not me", the key stops at once in our door model, the night manager is alerted, and Hemy makes no more keys for that room tonight.
- If nobody presses anything, the card stops opening the door after 15 minutes, the night manager is alerted, and again Hemy makes no more keys for that room tonight.
- So, when the guest has a phone on file, the impostor has at most 15 minutes to get in. Today the same impostor gets a key until 07:00. Once inside, the end of the key does not remove them. Without a phone on file, the impostor still gets today's key until 07:00.
- What the step does not stop: entry in those 15 minutes; and an impostor who finds the guest's phone in the room, unlocked or showing the link on its lock screen, and presses "It's me". That press gives a key until noon, not until check-out. The backstops: the night manager's alert, the "Not me" button until check-out, and the morning.

**If the real guest does not confirm:**
- The key works for 15 minutes. That is enough to walk to the room and get in. Once inside, the guest can stay.
- The night manager is alerted and calls the room to check that all is well. A guest who answers goes back to sleep. (Whether to call at once or only flag it for the morning is open for the captain; section 21, question 2.)
- If the guest leaves the room again later, the card no longer opens the door. Hemy then sends them to the night manager, who must see them in person before making a key.
- A late "It's me" does not bring the key back. The page says so and gives the night number.

**Who is worse off than today** (today: a key until 07:00, no call): a guest whose phone is dead, who has no mobile data and is not on the hotel Wi-Fi (the SMS arrives, the link does not open), whose old phone cannot open links, or who falls asleep before pressing. With our assumed rates (section 14) that is about 3.7 of every 100 genuine lost-key sessions (26.1 unsure × 0.7 with a phone × 0.2 no press). Each gets a call about 15 minutes after the request, and needs a person if they leave the room again that night.

### 2.2 What is settled

| Question | Decision | Why |
|---|---|---|
| Self-service after "Not me" or a lapse | Closed for that room for the rest of the hotel night. Read from the `approvals` table: any approval for the room tonight that staff have not ended closes it. A later session for the room runs as usual and ends `HUMAN`, like the night pass's "no second key for a room tonight" rule, so the person at the screen cannot tell why. A night reset does **not** reopen it; only a staff reset of that room, after a person has seen the guest. | Someone either denied the key or did not confirm it. A person must look before Hemy tries again. A night reset is routine (F8) and must not undo a "Not me". |
| "Confirm first" or the short key | **Short key first.** "Confirm first" (no key until "It's me") is a designed hotel setting (2.3), not built. | The captain's ruling: the stay questions must work with empty hands. With "confirm first", an unsure guest without a phone at hand gets no key, and the phone becomes part of the key. |
| What the night manager gets on a lapse | A night-call card (one per room, kept on the server, acknowledged one by one): "Room 214: no “It’s me” by 23:56. The 15-minute key has ended; self-service for this room is closed tonight. Call the room through the hotel's line. No answer: come in, or follow the hotel's night procedure." | The first action also works from off site. |
| What the night manager gets on "Not me" | A night-call card: "Room 214: the guest pressed “Not me” at 23:44. The new key is blocked. Call the room through the hotel's line, then come in or follow the hotel's night procedure." | "Not me" is the strongest sign of an attack we have. |
| What the call proves | Nothing about who is inside. It wakes a sleeping guest and reaches a genuine one. An intruder can also answer and give the guest's name, which the booking shows. So the call never reopens the room, and the night call's "Release key" stays refused for that room (`can_key` false) until a person has seen the guest and done a staff reset of the room. No ID is asked for by the step; what the night manager does in person is the hotel's own procedure. | Review finding: the phone check is passed by the attacker the step targets. |
| The genuine guest with a dead phone who leaves the room again | The card stops at the end of the 15 minutes. At Hemy their session ends `HUMAN` and becomes a night call; the card says "Phone check tonight: no answer by 23:56. See the guest in person before any key." | Hemy cannot tell this guest from an impostor. A person can. |
| Occupied room (the guest asleep inside, someone else at Hemy) | The SMS goes out at once. If it wakes the guest and they press "Not me", the key is blocked at once. If the guest sleeps on, the step does **not** stop entry in the first 15 minutes. The lapse alert comes after 15 minutes, and the night manager's call wakes the guest. | Honest limit. Today's key until 07:00 has the same hole for the whole night, with no call. |
| Ring the room phone before a short key | **Later.** | It needs an interface to the hotel's phone system (PBX), which we did not research. |
| The guest's phone left in the room, unlocked or showing previews | **Not stopped.** Whoever enters can press "It's me" on it, or read the link on the lock screen and press on another phone. Limits: the 15 minutes; the message names no room; "It's me" gives a key until noon, not until check-out; the link comes last in the SMS, so a short lock-screen preview is less likely to show it (how much each phone shows: not verified); "Not me" works until check-out. | Pew Research Center (survey of 2016, US adults): "More than a quarter (28%) of smartphone owners say they do not use a screen lock". No current or Swiss figure (not verified). Face ID iPhones hide previews when locked by default (MacRumors, in facts-security section 2); Touch ID iPhones and Android: not verified. |
| ID or documents | **None, anywhere in the step** (captain, 21:03). No ID at breakfast after "It's me", and none in the no-phone fallback with the step on: the morning flag there asks the reception to ask the guest whether the night key was theirs. Only `off` mode keeps today's texts. | The ID check at breakfast checks the real guest, who comes to breakfast; it proves nothing about who used the night key. Asking "was the night key yours?" catches misuse just as well. |

### 2.3 "Confirm first": the designed setting, for later
- Setting (later): `HEMY_APPROVAL_ORDER=key_first` (default) or `confirm_first`.
- In the unsure case with `confirm_first`, Hemy makes no key; the screen says: "We sent a message to your phone. Your key starts when you press “It’s me”. No phone with you? Hemy alerts the night manager." "It's me" within the window makes the key (until noon) and the door opens; "Not me" or no press: no key existed, night manager alerted, room closed.
- For a hotel that ranks the occupied-room risk above a locked-out guest. About one hour to build.

---

## 3. States and transitions

### 3.1 The objects

- **Session outcome** (table `sessions`, event `decision`): unchanged, `FULL`, `LIMITED`, `HUMAN`. The unsure case with a sent message stays `LIMITED`, with the staff cap `approval_sent`.
- **Key row** (table `keys`, one row per room): `outcome` is `FULL`, `LIMITED`, `PROVISIONAL` (the short key), `CONFIRMED` (after "It's me", until noon) or `BLOCKED` (after "Not me": `valid_until` is the moment of the press). The step never deletes a key row, so the night pass's "a key was issued for this room tonight" still sees it.
- **Approval row** (new table `approvals`): one per message with a link. `kind` is `approve` (the short key) or `after_key` (the notice after a key).
  - States of `approve`: `provisional`, `confirmed`, `denied`, `lapsed`.
  - States of `after_key`: `sent`, `denied`.
  - A staff reset of the room sets `reset_at` on every row of that room and hotel night, whatever its state. Such a row keeps its state for the record, its link is dead, and the closure and the sweep ignore it.
  - Delivery, a separate column `delivery`: `pending`, `sent`, `failed`, `unknown` (timeout). A failed delivery never changes the state and never kills the link.
- **Room closed tonight** = `approvals.room_taken(room, night)`: an `approve` row for the room and hotel night without `reset_at`, or an `after_key` row in state `denied` without `reset_at`. No extra table.

### 3.2 Transitions

| # | From → to | Moved by | Key row after | What is stored | Staff event (staff token) | Public event (no token) |
|---|---|---|---|---|---|---|
| 1 | none → `provisional` | engine `_finish`: unsure case, a contact, room not closed. The row is inserted first (a UNIQUE index allows one per room and night), then the key row, then the message is sent (5 s limit). | `PROVISIONAL`, until now + 15 min | `approvals` row (token hash, deadline, `confirm_until`, `link_until`, lang), `outbox` `approve`/`sent` with `[link]`, audit `approval_sent` | `decision` (caps `approval_sent`), `notice`, `approval` {`provisional`}, `key_issued` | `key_issued` {room, valid_until: the deadline, until_checkout: false} |
| 2 | delivery `pending` → `failed` or `unknown` | engine, right after row 1: the backend raised, or took more than 5 s | unchanged: the short key, 15 minutes | `delivery`, `outbox` status `failed`, audit `approval_send_failed`. The state stays `provisional` and the link stays alive (a slow message may still arrive). | `approval` {`provisional`, delivery `failed`}; night call `send_failed` | none |
| 3 | `provisional` → `confirmed` | the guest's phone: "It's me" (POST, before the deadline) | `CONFIRMED`, until `confirm_until` (noon). With `HEMY_APPROVAL_CONFIRMED=checkout`: `FULL`, until departure day 11:00 | `decided_at`, audit `approval_confirmed` | `approval` {`confirmed`} | none (the door route shows the new end when it is polled) |
| 4 | `provisional`, `confirmed`, `lapsed` (approve) or `sent` (after_key) → `denied` | the guest's phone: "Not me" (POST), until `link_until` | `BLOCKED`, `valid_until` = now, **only if** `keys.sid` is the approval's `sid`; otherwise unchanged | `decided_at`, audit `approval_denied` (with `key_blocked` true or false). **No** failed count, for the room or the hotel. | `approval` {`denied`}; night call `key_denied` | none (the door route answers `locked`) |
| 5 | `provisional` → `lapsed` | the sweep: every 15 s, at every lost-key start, before every press | unchanged; its end is the deadline, so the door is locked | `decided_at` = deadline, audit `approval_lapsed`. No failed count. | `approval` {`lapsed`}; night call `key_lapsed` | none |
| 6 | `lapsed` (late "It's me") | "It's me" after the deadline | unchanged | audit `approval_late_press` | none | none |
| 7 | none → `sent` (`after_key`) | engine, after a `FULL` key; the night call's "Release key" | `FULL`, or the released key, as before | `approvals` row kind `after_key`, `outbox` `after_key`/`sent` | `notice`, `approval` {`sent`} | `key_issued` as before |
| 8 | no message: no contact, or no backend | engine | `FULL`, or `LIMITED` until 07:00 | `outbox` `after_key`/`not_sent` (no address, no text); for `LIMITED` the flag `ask_about_night_key` | `decision` (caps `night_key_no_phone` for `LIMITED`), `notice` {status `not_sent`} | `key_issued` as before |
| 9 | any state → same state with `reset_at` | a staff reset of the room (`POST /api/staff/reset {room}`), after a person has seen the guest | unchanged (the reset's own `key` option clears it, as today) | `reset_at`, audit `approval_reset` | `approval` {state, `reset`: true} | none |

Rules that go with the table:
- A press acts only on the key its message was about: `keys.sid` must equal the approval's `sid`. A "Not me" on an old link whose key was since replaced (for example by a key the night manager released) blocks nothing and only alerts. An "It's me" in that case changes nothing.
- "It's me" and "Not me" each run as one `BEGIN IMMEDIATE` transaction: the conditional `UPDATE approvals ... WHERE id=? AND state IN (...)` and the conditional `UPDATE keys ... WHERE room=? AND sid=? AND outcome IN (...)`. For "It's me", if the key update changes no row, the transaction is rolled back and nothing changes. Row counts decide every race between a press, a second device and the sweep; never use `store.key_issue` (an upsert) for a press.
- "Not me" wins over "It's me" in any order; "It's me" after "Not me" changes nothing.
- A staff reset of the room reopens it (row 9). The sweep ignores rows with `reset_at`, so no false lapse alert follows a reset, and their links answer 404.
- Pages and staff views show the **effective** state: a `provisional` row past its deadline shows as `lapsed` even before the sweep wrote it. GET and HEAD never write.

### 3.3 Event payloads

- `approval` (staff only): `{"id", "sid", "room", "kind", "state", "delivery", "at", "until", "to": masked}`. `until` is the deadline for `approve`.
- `notice` (existing name, staff only): `{"room", "kind": "approve"|"after_key"|"was_this_you", "to": masked, "status": "sent"|"not_sent"|"failed"}`.
- Night-call reasons (staff only): `key_denied`, `key_lapsed`, `send_failed`. With `HEMY_NIGHT_CALL=off` the same reasons go into today's `handover` event.
- Add `"approval"` to `EVENT_NAMES`. `public_view` stays a whitelist of `key_issued` only, with `short = outcome in ("LIMITED", "PROVISIONAL", "CONFIRMED")`: `valid_until` only when short, `until_checkout = not short`. "It's me" and "Not me" publish no public event. The door route uses the same `short` set.

---

## 4. The numbers

| Number | Value | Reason |
|---|---|---|
| How long the short key works | **15 minutes.** Setting `HEMY_APPROVAL_WINDOW_MIN`, 5 to 30. | Time to walk to the room, find the phone, maybe plug it in, open the link and press. It is the lead's number and the one the judges were asked about. It is our choice, not a standard: NIST's and ASVS's 10-minute limits are for authentication secrets, and "It's me" is not one (section 16). Not measured; no walk test is planned. Entry happens in the first minutes either way, and the window's end removes nobody who is already inside. |
| How long "It's me" counts | Until the same deadline. No grace period. | A press after the deadline can come from whoever got into the room. |
| Key after "It's me" | **Until 12:00 the next morning** (the date of the next 07:00), never past check-out. Setting `HEMY_APPROVAL_CONFIRMED=noon` (default) or `checkout` (the proposal's version: a `FULL` key until departure day 11:00). | A press shows that someone with the guest's phone agreed, not who stood at Hemy. An unsure result should never give more than a night and a morning (Helbling, 28:21: "If you say, oh, it's not so good, then we may limit the actions"). With `checkout`, by our assumed rates, the booking holder's keys until check-out rise from 1.6% to about 2.0% of sessions; with `noon` they stay at 1.6% (section 14). A genuine guest is still better off than today (until noon instead of 07:00, no ID). The captain decides (section 21, question 1). |
| How long "Not me" counts | Until departure day 11:00, for both kinds of message; only on the key that message was about. | The guest may read the message in the morning. Facts-security, "must do" 8. |
| When the link is dead | After departure day 11:00, and after a staff reset of the room. Never because a send failed. | A dead link and an unknown link give the same page (6.6). |
| Approval messages per room | **1 per hotel night** (UNIQUE index). After any approval tonight, the room is closed for Hemy. | Prompt bombing: ASVS 6.6.4, "rate limiting is used to prevent push bombing attacks". |
| Notices per room | 1 per key. | F14: one notice per key. |
| Failed counts | "Not me", a lapse and a session ended by the closure add **no** failed count, for the room or for the hotel. | "Not me" already closes the room and alerts the night manager. Counting it would let anyone who ever saw a link move the hotel-wide pause (F8), and genuine guests lapse. |
| Send timeout | 5 s. On failure or timeout: the short key stays, the link stays, the night manager is alerted. | A broken or slowed channel must not give anyone more than the 15 minutes (review finding: "fails open"). |
| Lapse sweep | Every 15 s, at every lost-key start, before every press. | A closed room must be closed before the next session ends. |
| Token | 128 bits: `secrets.token_urlsafe(16)`, 22 characters. | NIST: "If the authentication secret is less than 64 bits long, the verifier SHALL implement a rate-limiting mechanism". 128 bits needs none; OWASP's Forgot Password sheet asks for rate limiting of URL tokens anyway, which the hotel's proxy does in `on` mode (section 11). |
| Message length | At most 306 GSM-7 characters (2 SMS parts), with `HOTEL_NAME` at most 30 characters and `HEMY_APPROVAL_BASE_URL` at most 40. | 160 characters fit one SMS (Wikipedia, "GSM 03.38"); concatenated parts carry 153 (Wikipedia, "Concatenated SMS"). Measured on the texts of 6.2 at 22:50 (`/tmp/claude-1000/s/965696757333/scratchpad/final/sms_v3.py`): longest 305 characters (Italian "approve" with a 30-character hotel name and a 40-character base URL). |

---

## 5. The contact

### 5.1 Tonight: simulated only
- In `sim` mode every in-house stay has a simulated phone: value `sim-` + the first 8 hex characters of `sha256(stay_id)`, shown as `Sim phone ••` + the last 2 characters. Nothing is stored and nothing is typed anywhere.
- Tests replace this with `Approvals(contact_for=...)`, so that a stay without a phone (the fallback) can be tested.
- No desk form, no contact route, no kiosk field tonight. Contacts are never set, typed, picked or changed at the robot, now or later.
- Never the address of the booking (`email_masked`, the booking channel's alias, a company's or agent's mailbox). It belongs to whoever booked; the holder of the booking e-mail gets some key in 7.6% of simulated sessions (`docs/EVAL.md`).

### 5.2 The real contact, for `on` mode (designed, not built)
- Taken at the desk, in person, during check-in only: the desk types it, sends a test message, and the guest shows it arriving. A test SMS carries a link with one button, "This is my number", so a phone without data or an old phone shows up at check-in, not at 01:00. The test text stays within 160 GSM-7 characters in all four languages.
- Set only within 30 minutes of the stay's `checked_in_at`. A later change needs the duty manager with the guest in person, and the old contact gets a notice of the change. Never by phone call, never at the robot. NIST SP 800-63B-4, 3.1.3.3: "Setting or changing the pre-registered telephone number is considered to be the binding of a new authenticator"; ASVS 6.3.7: "users are notified after updates to authentication details".
- One number per booking party: a number already on a stay of another booking is refused (a group leader's number on colleagues' rooms would let them press for them). A family's rooms on one booking may share it if that guest is present.
- Storage: table `contacts(stay_id, kind, value, masked, checked_at, delete_after)`; the clear value is needed to send; staff see `masked` only; deleted at departure day 12:00 (FADP Art. 6(4): "They shall be destroyed or anonymised as soon as they are no longer required for the purpose of processing.").
- What the guest is told (FADP Art. 19), in the wording of facts-channel-law 3.3: what the number is for; the only three messages the hotel ever sends (the test, "Was it you?", "a new key"); that every message names the hotel and reaches every device that receives their SMS; that staff never ask anyone to press "It's me".

### 5.3 What the synthetic data gets
Nothing in `src/hotel` changes.

### 5.4 Without a contact
Unsure case: today's key until 07:00 (`config.limited_key_until`), the fixed text `granted_night` (no e-mail, no ID), an outbox row `after_key`/`not_sent`, the flag `ask_about_night_key`, staff cap `night_key_no_phone`, result field `notified: null`. Full key: the key as today and an outbox row `after_key`/`not_sent`. With the step on, nothing ever goes to the booking address. The person at Hemy can tell from the key's length (07:00 against 15 minutes) that no phone was asked; this is a stated limit.

---

## 6. The message and the phone page

### 6.1 What the message shows, and never shows
- Shows: the hotel's name; the time of the request; the night number, a way to react without the link (BACS: "Do not click on any links in the message"); for "It's me", the deadline and that staff never ask for it; the link, **last**, on the hotel's own address.
- Never shows: the room number, the guest's name, dates of the stay, a booking reference, anything from the questions or answers, an offer, a code to type, a link shortener.
- Characters: GSM-7 only, straight quotes and apostrophes. Not in the GSM-7 tables (Wikipedia, "GSM 03.38"): ç ê â î ô û ë ï, « » and the curly apostrophe; one of them re-encodes the whole message as UCS-2 with 70 characters per SMS.
- "It's me" goes **only by SMS** (simulated tonight). E-mail, when built, carries only the "Not me" notice: NIST 3.1.3.1, "Email SHALL NOT be used for out-of-band authentication"; RFC 6647 describes greylisting with a "required minimum age (such as 30 minutes since the initial connection attempt)"; and work mail is where link scanners sit (facts-security, section 1).

### 6.2 Texts of the messages (add to `src/hemy/i18n.py`, `TEXT`)

`{hotel}` = `config.HOTEL_NAME`, `{time}` and `{deadline}` = `HH:MM`, `{url}` = `HEMY_APPROVAL_BASE_URL + "/a/" + token`, `{night}` = `config.NIGHT_NUMBER`. Language: the stay's (`stay["lang"]`), else the session's; stored in `approvals.lang`.

```python
"ap_sms_approve": {
    "en": "{hotel}: at {time} someone asked our lobby robot for a key to your room. Not you? Call {night}. Was it you? Then press \"It's me\" by {deadline} (our staff never ask you to): {url}",
    "de": "{hotel}: Um {time} Uhr wurde am Lobby-Roboter ein Schlüssel für Ihr Zimmer verlangt. Nicht Sie? Rufen Sie {night} an. Waren Sie es? Drücken Sie bis {deadline} Uhr \"Das war ich\" (unser Personal bittet nie darum): {url}",
    "fr": "{hotel}: à {time}, quelqu'un a demandé une clé de votre chambre au robot du hall. Pas vous ? Appelez le {night}. C'était vous ? Appuyez sur \"C'était moi\" avant {deadline} (notre personnel ne le demande jamais) : {url}",
    "it": "{hotel}: alle {time} qualcuno ha chiesto al nostro robot della hall una chiave della Sua camera. Non era Lei? Chiami il {night}. Era Lei? Prema \"Ero io\" entro le {deadline} (il nostro personale non lo chiede mai): {url}"},
"ap_sms_after_key": {
    "en": "{hotel}: a new key to your room was made at {time}. Was it you? Then do nothing. Not you? Call {night} or open: {url}",
    "de": "{hotel}: Um {time} Uhr wurde ein neuer Schlüssel für Ihr Zimmer ausgestellt. Waren Sie das? Dann ist nichts zu tun. Nicht Sie? Rufen Sie {night} an oder öffnen Sie: {url}",
    "fr": "{hotel}: une nouvelle clé pour votre chambre a été faite à {time}. C'était vous ? Rien à faire. Pas vous ? Appelez le {night} ou ouvrez : {url}",
    "it": "{hotel}: alle {time} è stata creata una nuova chiave per la Sua camera. Era Lei? Non deve fare nulla. Non era Lei? Chiami il {night} o apra: {url}"},
```

Measured at 22:50 with `/tmp/claude-1000/s/965696757333/scratchpad/final/sms_v3.py` (GSM-7 table from Wikipedia "GSM 03.38"): all texts are GSM-7; all take two parts; the longest is 305 characters with a 30-character hotel name and a 40-character base URL; with the demo name the link starts at character 188 or later in every "approve" text. "after_key" is worded "a new key was made" so that it also fits a key the night manager released.

The outbox keeps the text with `[link]` in place of the link. The token never reaches the outbox.

### 6.3 The page: rules

| Rule | How |
|---|---|
| Any phone browser, no login | Server-rendered HTML from `approval.py`, no script at all, CSS inline. |
| Buttons without script | Two plain `<form method="post">`, each with one submit button. |
| State changes only on POST | `GET` and `HEAD /a/{token}` read only. Starlette answers `HEAD` on every `GET` route by itself (installed Starlette 1.10.0, `routing.py` lines 246 and 247), so the GET handler must stay free of writes. RFC 9110, 9.2.1: "the client does not request, and does not expect, any state change on the origin server as a result of applying a safe method to a target resource." |
| After a press | `303` to `/a/{token}` (with `?late=1` after a late "It's me"), so a reload cannot press again. |
| Form body | `application/x-www-form-urlencoded`, at most 2000 bytes, parsed with `urllib.parse.parse_qs` like `/staff-login`. One field: `choice` (`me` or `not_me`). |
| Other origins | `api_guard` covers only `/api/`, so `/a/` checks itself: a POST whose `Origin` header is present and is neither the origin of `HEMY_APPROVAL_BASE_URL` nor `http://{host}` / `https://{host}` gets 403 and changes nothing. No `Origin` header: accepted. |
| Unknown or ended link | Status 404 with one fixed page: the same bytes for a random token, a malformed token, a link after check-out and a link after a staff reset of the room. |
| Headers on 200, 303 and 404 | `Cache-Control: no-store`; `Referrer-Policy: no-referrer`; `X-Content-Type-Options: nosniff`; `X-Robots-Tag: noindex`; `Content-Security-Policy: default-src 'none'; style-src 'sha256-<hash of the CSS>'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'`; `X-Frame-Options: DENY`. |
| Access log | `_QuietAccessLog` masks the token with `re.compile(r"^(/a/)[^/?#]*")` → `\1…` (also `/a/TOKEN.` and `/a/TOKEN%20`). The query string is already dropped. |
| Nothing from outside | No fonts, images, scripts or counters. The only link on the page is `tel:` for the night number. |
| What the page shows | The hotel's name, "Lobby robot", the date and time of the request, the end of the short key, what each button does, the safety line, the night number. **No room number and no name**: whoever sees the link on a lock screen or a linked tablet can open the page; the guest knows their own room. |

### 6.4 Why the token is in the path, not after `#`
With a fragment the page needs a script to read the token, and the lead asked for buttons without script on any phone browser. The SMS carries the token anyway. OWASP's Forgot Password cheat sheet itself puts URL tokens in the query string ("Generate a token for the user and attach it in the URL query string.") and adds the no-referrer rule. What protects the path: the masked access log, `no-referrer`, `no-store`, no outside resources, and a page that names neither room nor guest. ASVS 14.2.1 is about tokens that open a session; ours opens nothing and acts only on a POST.

### 6.5 The token rules
- 128 random bits, `secrets.token_urlsafe(16)`; stored only as `sha256(token)` (hex, UNIQUE) and looked up by that hash.
- Bound to one approval row: one session, one room, one stay, one key.
- "It's me" works once, until the deadline. "Not me" works once, until check-out.
- Never in an event, the audit, the outbox, the staff report or a log. In `sim` mode the full link exists only in the simulator's memory, which stands for the guest's phone.

### 6.6 The page, exactly

One function `render(view, lang, flash)` in `approval.py`; every text through `html.escape`:

```html
<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer"><meta name="robots" content="noindex">
<title>Hotel Apertus Basel</title><style>{CSS}</style></head>
<body><main>
<p class="hotel">Hotel Apertus Basel</p>
{flash: <p class="flash">{ap_late}</p> after ?late=1}
<h1>{heading}</h1>
<p>{lead}</p>
{facts: <ul class="facts"><li><b>{ap_when}</b> {when}</li><li><b>{ap_where}</b> {ap_where_v}</li><li><b>{ap_key}</b> {ap_key_v}</li></ul>}
{form "Not me": <form method="post" class="no"><input type="hidden" name="choice" value="not_me"><button type="submit">{ap_btn_not_me}<span class="what">{ap_btn_not_me_what}</span></button></form>}
{form "It's me": <form method="post" class="me"><input type="hidden" name="choice" value="me"><button type="submit">{ap_btn_me}<span class="what">{ap_btn_me_what}</span></button></form>}
<p class="note">{notes}</p>
<p class="note"><a href="tel:+41615550123">{ap_night}</a></p>
</main></body></html>
```

CSS (exact; its SHA-256 goes into the CSP header, computed once at import):

```css
body{margin:0;padding:20px;font:18px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;color:#1c1917;background:#fafaf9}main{max-width:30em;margin:0 auto}.hotel{margin:0 0 4px;font-weight:600;color:#57534e}h1{margin:4px 0 10px;font-size:28px;line-height:1.2}.facts{margin:12px 0;padding:0;list-style:none}.facts li{margin:4px 0}.facts b{display:inline-block;min-width:7.5em;color:#57534e}form{margin:12px 0}button{display:block;width:100%;min-height:64px;padding:12px 16px;border-radius:12px;border:2px solid #1c1917;background:#fff;color:#1c1917;font:inherit;font-weight:700;text-align:left;cursor:pointer}.me button{background:#14532d;border-color:#14532d;color:#fff}.what{display:block;font-weight:400;font-size:16px}.flash{padding:10px 12px;border-radius:10px;background:#fef3c7}.note{font-size:16px;color:#44403c}a{color:#1d4ed8}
```

"Not me" comes first and is as large as "It's me". Our design: a user report on a Microsoft forum (July 2023, cited in facts-security, section 1) describes a mail scanner that acted on whichever of two links came first; if anything automatic ever acts, it should hit "Not me".

Which parts each state shows (language: the one stored with the approval):

| View | Heading | Lead | Facts | Forms | Notes |
|---|---|---|---|---|---|
| `approve`, open (before the deadline) | `ap_h_approve` | `ap_p_approve` | when, where, new key until the deadline | "Not me", "It's me" | `ap_roommate` (only if the stay has more than one adult), `ap_safety` |
| after "It's me" (`confirmed`) | `ap_h_confirmed` | `ap_p_confirmed` (+ `ap_morning` in `noon` mode) | when, where | "Not me" | `ap_undo`, `ap_safety_short` |
| after "Not me" (`denied`, both kinds) | `ap_h_denied` | `ap_p_denied` (or `ap_p_denied_old` when no key was blocked) | when, where | none | `ap_help_now` |
| no press in time (`lapsed`; flash `ap_late` after `?late=1`) | `ap_h_lapsed` | `ap_p_lapsed` | when, where | "Not me" | `ap_if_you`, `ap_if_not` |
| `after_key`, open | `ap_h_notice` | `ap_p_notice` | when, where | "Not me" | `ap_safety_short` |
| unknown or ended link (404) | none | `ap_dead` in all four languages, one line each | | none | |

`{when}` = `i18n.until_text(created, lang, with_date=True)`. `{until}` = `i18n.until_text(confirm_until, lang, with_date=True)` (for example "12:00 on Saturday, 5 December", "Samstag, 5. Dezember, 12:00 Uhr"). `{num}` = `NIGHT_NUMBER`.

```python
"ap_h_approve": {"en": "Was it you?", "de": "Waren Sie das?", "fr": "Était-ce vous ?", "it": "Era Lei?"},
"ap_p_approve": {"en": "Someone asked our lobby robot for a key to your room.",
                 "de": "Jemand hat an unserem Lobby-Roboter einen Schlüssel für Ihr Zimmer verlangt.",
                 "fr": "Quelqu'un a demandé une clé de votre chambre à notre robot du hall.",
                 "it": "Qualcuno ha chiesto al nostro robot della hall una chiave della Sua camera."},
"ap_when": {"en": "When", "de": "Wann", "fr": "Quand", "it": "Quando"},
"ap_where": {"en": "Where", "de": "Wo", "fr": "Où", "it": "Dove"},
"ap_where_v": {"en": "Lobby robot", "de": "Lobby-Roboter", "fr": "Robot du hall", "it": "Robot della hall"},
"ap_key": {"en": "New key", "de": "Neuer Schlüssel", "fr": "Nouvelle clé", "it": "Nuova chiave"},
"ap_key_v": {"en": "works until {time}", "de": "gilt bis {time} Uhr", "fr": "valable jusqu'à {time}", "it": "valida fino alle {time}"},
"ap_btn_not_me": {"en": "Not me", "de": "Das war ich nicht", "fr": "Ce n'était pas moi", "it": "Non ero io"},
"ap_btn_not_me_what": {"en": "The new key stops at once. The night manager is told.",
                       "de": "Der neue Schlüssel wird sofort gesperrt. Die Nachtleitung wird informiert.",
                       "fr": "La nouvelle clé est bloquée tout de suite. Le responsable de nuit est prévenu.",
                       "it": "La nuova chiave viene bloccata subito. Il responsabile notturno viene avvisato."},
"ap_btn_me": {"en": "It's me", "de": "Das war ich", "fr": "C'était moi", "it": "Ero io"},
"ap_btn_me_what": {"en": "The new key then works until {until}.", "de": "Der neue Schlüssel gilt dann bis {until}.",
                   "fr": "La nouvelle clé reste alors valable jusqu'au {until}.", "it": "La nuova chiave vale allora fino a {until}."},
"ap_roommate": {"en": "Did someone registered with you in this room ask? Then you may press “It's me” for them.",
                "de": "Hat jemand gefragt, der mit Ihnen in diesem Zimmer gemeldet ist? Dann dürfen Sie für diese Person „Das war ich“ drücken.",
                "fr": "Une personne enregistrée avec vous dans cette chambre a demandé ? Vous pouvez alors appuyer sur « C'était moi » pour elle.",
                "it": "Ha chiesto una persona registrata con Lei in questa camera? Allora può premere «Ero io» per lei."},
"ap_safety": {"en": "Hotel staff will never ask you to press “It's me”. This page never asks for a password, card or code.",
              "de": "Das Hotelpersonal wird Sie nie bitten, „Das war ich“ zu drücken. Diese Seite fragt nie nach einem Passwort, einer Karte oder einem Code.",
              "fr": "Le personnel de l'hôtel ne vous demandera jamais d'appuyer sur « C'était moi ». Cette page ne demande jamais de mot de passe, de carte ni de code.",
              "it": "Il personale dell'hotel non Le chiederà mai di premere «Ero io». Questa pagina non chiede mai una password, una carta o un codice."},
"ap_safety_short": {"en": "This page never asks for a password, card or code.",
                    "de": "Diese Seite fragt nie nach einem Passwort, einer Karte oder einem Code.",
                    "fr": "Cette page ne demande jamais de mot de passe, de carte ni de code.",
                    "it": "Questa pagina non chiede mai una password, una carta o un codice."},
"ap_night": {"en": "Night manager: {num}", "de": "Nachtleitung: {num}", "fr": "Responsable de nuit : {num}", "it": "Responsabile notturno: {num}"},
"ap_h_confirmed": {"en": "Thank you.", "de": "Vielen Dank.", "fr": "Merci.", "it": "Grazie."},
"ap_p_confirmed": {"en": "The new key now works until {until}.", "de": "Der neue Schlüssel gilt jetzt bis {until}.",
                   "fr": "La nouvelle clé est maintenant valable jusqu'au {until}.", "it": "Ora la nuova chiave vale fino a {until}."},
"ap_morning": {"en": "For a key until check-out, stop by the reception in the morning.",
               "de": "Für einen Schlüssel bis zum Check-out kommen Sie am Morgen kurz an der Rezeption vorbei.",
               "fr": "Pour une clé jusqu'à votre départ, passez à la réception dans la matinée.",
               "it": "Per una chiave fino al check-out, passi dalla reception in mattinata."},
"ap_undo": {"en": "Not you after all? Press “Not me”.", "de": "Doch nicht Sie? Drücken Sie „Das war ich nicht“.",
            "fr": "Finalement, ce n'était pas vous ? Appuyez sur « Ce n'était pas moi ».", "it": "Alla fine non era Lei? Prema «Non ero io»."},
"ap_h_denied": {"en": "The key is blocked.", "de": "Der Schlüssel ist gesperrt.", "fr": "La clé est bloquée.", "it": "La chiave è bloccata."},
"ap_p_denied": {"en": "The night manager has been told and will check your room.",
                "de": "Die Nachtleitung ist informiert und schaut nach Ihrem Zimmer.",
                "fr": "Le responsable de nuit est prévenu et va vérifier votre chambre.",
                "it": "Il responsabile notturno è stato avvisato e controllerà la Sua camera."},
"ap_p_denied_old": {"en": "This key had already been replaced. The night manager has been told.",
                    "de": "Dieser Schlüssel war schon ersetzt. Die Nachtleitung ist informiert.",
                    "fr": "Cette clé avait déjà été remplacée. Le responsable de nuit est prévenu.",
                    "it": "Questa chiave era già stata sostituita. Il responsabile notturno è stato avvisato."},
"ap_help_now": {"en": "Do you need help now? Call {num}.", "de": "Brauchen Sie jetzt Hilfe? Rufen Sie {num} an.",
                "fr": "Besoin d'aide maintenant ? Appelez le {num}.", "it": "Ha bisogno di aiuto ora? Chiami il {num}."},
"ap_h_lapsed": {"en": "This request has ended.", "de": "Diese Anfrage ist beendet.", "fr": "Cette demande est terminée.", "it": "Questa richiesta è scaduta."},
"ap_p_lapsed": {"en": "The new key stopped at {time}, because nobody pressed “It's me”.",
                "de": "Der neue Schlüssel gilt seit {time} Uhr nicht mehr, weil niemand „Das war ich“ gedrückt hat.",
                "fr": "La nouvelle clé ne fonctionne plus depuis {time}, car personne n'a appuyé sur « C'était moi ».",
                "it": "La nuova chiave non vale più dalle {time}, perché nessuno ha premuto «Ero io»."},
"ap_if_you": {"en": "Was it you? The night manager will help you: {num}.", "de": "Waren Sie es? Die Nachtleitung hilft Ihnen: {num}.",
              "fr": "C'était vous ? Le responsable de nuit vous aidera : {num}.", "it": "Era Lei? Il responsabile notturno La aiuterà: {num}."},
"ap_if_not": {"en": "Was it not you? Press “Not me”.", "de": "Waren Sie es nicht? Drücken Sie „Das war ich nicht“.",
              "fr": "Ce n'était pas vous ? Appuyez sur « Ce n'était pas moi ».", "it": "Non era Lei? Prema «Non ero io»."},
"ap_late": {"en": "Your answer came too late. The key was not extended.", "de": "Ihre Antwort kam zu spät. Der Schlüssel wurde nicht verlängert.",
            "fr": "Votre réponse est arrivée trop tard. La clé n'a pas été prolongée.", "it": "La Sua risposta è arrivata troppo tardi. La chiave non è stata prolungata."},
"ap_h_notice": {"en": "A new key to your room", "de": "Ein neuer Schlüssel für Ihr Zimmer",
                "fr": "Une nouvelle clé pour votre chambre", "it": "Una nuova chiave per la Sua camera"},
"ap_p_notice": {"en": "A new key to your room was made. Was it you? Then you need to do nothing.",
                "de": "Für Ihr Zimmer wurde ein neuer Schlüssel ausgestellt. Waren Sie das? Dann müssen Sie nichts tun.",
                "fr": "Une nouvelle clé pour votre chambre a été faite. C'était vous ? Vous n'avez rien à faire.",
                "it": "È stata creata una nuova chiave per la Sua camera. Era Lei? Non deve fare nulla."},
"ap_dead": {"en": "This link has ended. Questions? Call the hotel: {num}.", "de": "Dieser Link ist abgelaufen. Fragen? Rufen Sie das Hotel an: {num}.",
            "fr": "Ce lien n'est plus valable. Des questions ? Appelez l'hôtel : {num}.", "it": "Questo link è scaduto. Domande? Chiami l'hotel: {num}."},
```

---

## 7. The robot screen in the unsure case

Reuse `SCREENS['lk-key']` in `src/web/kiosk/kiosk.js` (Chrome 106, 1920×1200, text at least 22 px, tap targets at least 88 px, no scrolling). The screen never asks for the phone at the robot.

### 7.1 What the server sends
In `sim` mode a `LIMITED` result gets two more fields; `off` mode adds nothing (byte-identical):
- `approval`: `{"until": iso (the deadline), "minutes": 15, "confirm_until": iso, "sim": true}` when a short key was made, else `null`.
- `notified`: `"phone"` or `null`. The night call's key answer (`GET /api/lostkey/call/<id>`, state `key`) gets the same `notified` field when the step is on.

Title and message are **fixed code texts** in `sim` mode, never phrased by Apertus (F17: reworded texts changed meaning). Add to `i18n.TEXT`:

```python
"title_provisional": {"en": "Your key is ready", "de": "Ihr Schlüssel ist bereit", "fr": "Votre clé est prête", "it": "La Sua chiave è pronta"},
"granted_provisional": {
    "en": "Thank you. Your key card for room {room} works for {minutes} minutes, until {time}. We sent a message to the mobile number you gave at check-in: press “It's me” there, and your key works until {until}.",
    "de": "Vielen Dank. Ihre Schlüsselkarte für Zimmer {room} gilt {minutes} Minuten, bis {time} Uhr. Wir haben eine Nachricht an die Mobilnummer vom Check-in geschickt: Drücken Sie dort „Das war ich“, dann gilt Ihr Schlüssel bis {until}.",
    "fr": "Merci. Votre carte-clé pour la chambre {room} est valable {minutes} minutes, jusqu'à {time}. Nous avons envoyé un message au numéro de mobile donné à l'arrivée : appuyez sur « C'était moi », et votre clé restera valable jusqu'au {until}.",
    "it": "Grazie. La Sua chiave per la camera {room} vale {minutes} minuti, fino alle {time}. Abbiamo inviato un messaggio al numero di cellulare indicato al check-in: prema «Ero io» e la chiave varrà fino a {until}."},
"granted_night": {
    "en": "Thank you. Your key card for room {room} is ready and works until {until}.",
    "de": "Vielen Dank. Ihre Schlüsselkarte für Zimmer {room} ist bereit und gilt bis {until}.",
    "fr": "Merci. Votre carte-clé pour la chambre {room} est prête et valable jusqu'à {until}.",
    "it": "Grazie. La Sua chiave per la camera {room} è pronta ed è valida fino a {until}."},
```

`granted_night` replaces `granted_limited` (which names the booking e-mail and the ID) in `sim` mode; `{until}` as today (`until_text(until, lang, with_date=not short)`). The night key keeps `title_limited`.

### 7.2 The screen
- Branch: `const prov = !!res.approval;`
- Card label: `L('provUntil', { min: res.approval.minutes })` and the time of `res.key.valid_until`: "For 15 minutes, until 23:56".
- Heading and message: `res.title`, `res.message`. If the message runs over 3 lines: `L('provMsg', { time })`.
- Rows (three):
  1. `p-key` · `yourKey` · `limKeyV` with the deadline: "Works until 23:56."
  2. `p-ask` · `yourPhone` · `yourPhoneV` with `{until}` = the screen's own date text for `res.approval.confirm_until` (as `checkoutV` does on the full-key screen).
  3. `p-bell` · `noPhone` · `noPhoneV` with the deadline.
- When `res.approval.sim` is true: a small tag `simPhone` next to the card ("Simulated phone"), so nobody at the robot believes a real message went out.
- A key result that carries the field `notified` (the step is on): row 2 is `aMessage` · `aMessageV3` when `notified` is `"phone"` and is left out when it is null; the `inMorning` row (ID at the desk) is left out. This covers the night key and the key the night manager released (`relH`, `relP`). A result without the field keeps today's rows.
- Character: as for `LIMITED` today (`reassure`).

Add to `src/web/kiosk/strings.js`:

```js
provUntil: ['For {min} minutes, until', '{min} Minuten lang, bis', 'Pendant {min} minutes, jusqu’à', 'Per {min} minuti, fino alle'],
yourPhone: ['Your phone', 'Ihr Telefon', 'Votre téléphone', 'Il Suo telefono'],
yourPhoneV: ['Press “It’s me” in our message. Then your key works until {until}.', 'Drücken Sie in unserer Nachricht „Das war ich“. Dann gilt Ihr Schlüssel bis {until}.',
  'Appuyez sur « C’était moi » dans notre message. Votre clé restera alors valable jusqu’au {until}.', 'Prema «Ero io» nel nostro messaggio. Così la chiave vale fino a {until}.'],
noPhone: ['No phone at hand?', 'Kein Telefon zur Hand?', 'Pas de téléphone sous la main ?', 'Niente telefono a portata di mano?'],
noPhoneV: ['Once inside, you can stay. After {time} the card no longer opens the door; then the night manager will help you.',
  'Im Zimmer können Sie bleiben. Ab {time} öffnet die Karte die Tür nicht mehr; dann hilft Ihnen die Nachtleitung.',
  'Une fois dans la chambre, vous pouvez y rester. Après {time}, la carte n’ouvre plus la porte ; le responsable de nuit vous aidera alors.',
  'Una volta in camera, può restarci. Dopo le {time} la carta non apre più la porta; allora La aiuterà il responsabile notturno.'],
provMsg: ['We sent a message to your phone. Press “It’s me” there before {time}.', 'Wir haben Ihnen eine Nachricht geschickt. Drücken Sie dort vor {time} „Das war ich“.',
  'Nous vous avons envoyé un message. Appuyez sur « C’était moi » avant {time}.', 'Le abbiamo inviato un messaggio. Prema «Ero io» prima delle {time}.'],
simPhone: ['Simulated phone', 'Simuliertes Telefon', 'Téléphone simulé', 'Telefono simulato'],
aMessageV3: ['We sent a short note to the phone given at check-in.', 'Wir haben eine kurze Nachricht an das Telefon vom Check-in geschickt.',
  'Nous avons envoyé un court message au téléphone donné à l’arrivée.', 'Abbiamo inviato un breve messaggio al telefono indicato al check-in.'],
```

---

## 8. Staff side

### 8.1 Alerts: through the night call
The night pass builds the night call (`docs/night/NIGHT-CALL.md`): one server-side record per hand-over, listed on `/staff`, open ones first, acknowledged one by one ("I'm on it", "I'm coming"). The step uses it; it does not add a second alert system.
- At "Not me", at a lapse and at a failed send, the approval module creates a night call with reason `key_denied`, `key_lapsed` or `send_failed` (sid, room, stay_id, lang of the approval). Nobody waits at Hemy, so `guest_present` is false and `can_key` is false. Use the night call's own function in the merged code.
- Card sentences (in the place where the merged code turns reasons into words):
  - `key_denied`: "Room 214: the guest pressed “Not me” at 23:44. The new key is blocked. Call the room through the hotel's line, then come in or follow the hotel's night procedure." (If no key was blocked: "Room 214: “Not me” at 23:44 on an older message; the current key was not changed. Call the room.")
  - `key_lapsed`: "Room 214: no “It’s me” by 23:56. The 15-minute key has ended; self-service for this room is closed tonight. Call the room through the hotel's line. No answer: come in, or follow the hotel's night procedure."
  - `send_failed`: "Room 214: the message to the guest's phone failed at 23:41. The 15-minute key runs until 23:56. Call the room through the hotel's line."
- A night call for a room that has an approval tonight (a guest waiting at Hemy after a lapse or a "Not me"): the staff view gets `approval: {"state", "at"}` from `approvals.room_status(room, night)`; the card adds "Phone check tonight: “Not me” at 23:44" or "… no answer by 23:56", and "See the guest in person before any key". `can_key` is false while the room is closed; a staff reset of the room (after the in-person check) opens it.
- A key the night manager releases goes through `approvals.after_key(...)`: the notice goes to the guest's phone, never to the booking address (section 9).
- With `HEMY_NIGHT_CALL=off`: the same reasons go into today's `handover` event, and `handoverBanner` in `src/web/shared/ops.js` shows the three sentences above.

New entries in `CAP_TEXT` (`ops.js`):
- `approval_sent`: "15-minute key: waiting for “It’s me” on the guest’s phone"
- `night_key_no_phone`: "No phone on file: key until 07:00"
- `room_had_approval`: "Phone check already used tonight: night manager"

New entries in `OUTCOMES` (labels only): `PROVISIONAL` "15-minute key", `CONFIRMED` "Key until noon (It’s me)", `BLOCKED` "Key blocked (Not me)".

### 8.2 What else staff see tonight
- The existing outbox card shows every `approve` and `after_key` row with kind, masked address, status (`sent`, `not_sent`, `failed`) and the text with `[link]`.
- The staff reset of a room also ends that room's approvals of the hotel night (transition 9). The night reset leaves approvals alone.
- Staff can never press "It's me" for a guest through a staff route. In `sim` mode the simulator (section 12) stands for the guests' phones, so whoever holds the staff token can press there; that is why `sim` never runs with real guests.

---

## 9. The notice after every key (F14)

- After every `FULL` key from Hemy, in `sim` mode: the `after_key` message ("Not me" only) to the guest's phone. The same page; only the "Not me" form. No contact: an outbox row `not_sent`.
- After a key the night manager releases (night call "Release key"): the same `after_key` message, instead of the night pass's "Was this you?" to the booking e-mail.
- After the short key, the "approve" message is the notice. After "It's me": no new message.
- The night pass already writes a notice for every key (`HEMY_FULL_KEY_NOTICE`, to the booking e-mail, "Leave the address logic as it is: a later step changes the channel"). With the step on, that block calls `approvals.after_key(...)` instead; with the step off it runs as the night pass left it.
- F14's check, "every key_issued has an outbox entry", counts only rows with status `sent` (a `not_sent` row is not a notice). It holds for stays with a phone on file; the report says so.
- "Not me" from a notice does what it does from the short key: that key blocked, room closed tonight, night call `key_denied`, no failed count.

---

## 10. Settings and fallbacks

### 10.1 Settings
Register each with the night pass's `register_setting` in `config.py`, so they can live in `state/settings.env` and are listed by `GET /api/staff/settings`; add the fields to `Settings` and `Settings.from_env`. An invalid value gives the default with a warning in the log, as for the night pass's settings.

| Variable | Default | Values |
|---|---|---|
| `HEMY_APPROVAL` | `off` | `off` or `sim`. (`on` is designed, section 11, not built.) |
| `HEMY_APPROVAL_WINDOW_MIN` | `15` | integer 5 to 30 |
| `HEMY_APPROVAL_CONFIRMED` | `noon` | `noon` or `checkout` |
| `HEMY_APPROVAL_BASE_URL` | `http://localhost:8000` | starts with `http://` or `https://`, at most 40 characters, no trailing slash. Never taken from the `Host` header (OWASP: "The URL should either be hard-coded, or validated against a list of trusted domains."). |

What each mode does:
- `off`: the build as it is without the step, byte for byte. `/a/…` and `/phone` answer 404. No new result fields, caps, tables in use or texts. (`off` still writes the night pass's notice to the booking address; it is "the build before the step", not a deployment choice.)
- `sim`: every in-house stay has a simulated phone (5.1). Messages go to the simulator in memory. `/phone` works with the staff token.

### 10.2 The default for tonight, Saturday and the pitch
- **Code default: `off`.** Tests, tools and the evaluation keep their behaviour.
- **Tonight and during the test with people (Sat 08:30 to 11:30): the step's code is not in `src` at all.** The builder works in a private copy; the patch is applied only after the test ends (section 22.0). A switch that is off still leaves changed code in `_finish`; absent code cannot change the main measurement.
- **Rehearsals:** in the builder's copy on a scratch port, with a scratch state folder (command in 15.2).
- **The pitch, after 11:30:** the lead applies the patch, runs the whole test suite, writes `HEMY_APPROVAL=sim` into `state/settings.env` (not on a command line, so every later release keeps it), and restarts with `src/tools/release.sh`. Switch modes only when no approval is open (a mode change to `off` would make open links answer 404).
- **Pitch recipe** (check it in the manual run of 15.2 on the merged code):
  1. Before going on stage: `POST /api/staff/reset {"room": "<pitch room>", "key": true}` (ends the room's approvals, its counters and its key).
  2. Reach the unsure case on purpose. Either check the pitch guest in at the desk without the demo events (with the night pass's `HEMY_FULL_NEEDS_STAY_FACT=on` a stay with no in-hotel fact cannot reach a full key), or start one session for the room, answer one question right, and cancel (a try that is not failed caps the next session at the night-key level). Use whichever the manual run showed to work.
  3. Answer the questions at the robot: the screen "Your key is ready", "For 15 minutes, until …".
  4. On the laptop, `/phone` in a narrow window: open the message's link, press "It's me" (or "Not me"); `/door/<room>` shows the new end, or "Locked" at once.

### 10.3 Routes tonight

| Route | Who | What |
|---|---|---|
| `GET` and `HEAD /a/{token}` | anyone with the link | the page (section 6) |
| `POST /a/{token}` | anyone with the link | a press; 303 back to the page |
| `GET /phone` | staff token, `sim` only (404 otherwise) | the simulator (section 12) |

Changed: `/api/door/{room}` (`short` set of 3.3), `POST /api/staff/reset` (a room reset ends the room's approvals), the night call (8.1), `STAFF_PAGES` gets `"/phone"`. `/api/health` does not report the mode (it would tell anyone whether an unsure result gives 15 minutes or 07:00); staff see it in `/api/staff/settings`.

### 10.4 Fallback rules

| Situation | What happens |
|---|---|
| Mode `off` | The build without the step (night pass behaviour). |
| No contact, or no backend for it | Key until 07:00, outbox `not_sent`, flag `ask_about_night_key`. Never the booking address. |
| The send fails or takes more than 5 s | The 15-minute key stays, the link stays alive, outbox `failed`, night call `send_failed`. |
| An approval was already sent for this room tonight | The session ends `HUMAN` (staff cap `room_had_approval`), like any other `HUMAN`, at its end; two sessions at once are settled by the UNIQUE index. |
| The room is closed tonight ("Not me" or lapse) | The same. |
| Hotel-wide pause (night pass) | As the night pass does it. |
| Air-gapped hotel | No message channel: the unsure case gives today's key until 07:00; nothing goes to the booking address. The core needs nothing from outside. |

---

## 11. Delivery, and what a hotel installs

### 11.1 The delivery interface (`src/hemy/approval.py`)

```python
@dataclass(frozen=True)
class Message:
    kind: str        # "approve" | "after_key"
    to: str          # contact value: never logged, never stored outside the backend
    text: str        # full text with the link: never logged, never stored (the outbox keeps "[link]")
    lang: str
    meta: dict       # simulator display only ({"at", "room", "masked"}); never sent

class Delivery(Protocol):
    def send(self, msg: Message) -> bool: ...   # blocking; called through asyncio.to_thread with a 5 s limit
```

- **`SimPhone`** (the only backend tonight): keeps the last 200 messages in memory, nothing on disk; `send` returns True. A test backend that raises or sleeps proves the failure path.
- **The caller** (`Approvals.deliver`): `await asyncio.wait_for(asyncio.to_thread(b.send, msg), 5)`; an exception sets `delivery = failed`, a timeout sets `unknown`; both raise the night call `send_failed`; the approval stays open. It never raises into the engine. (`wait_for` stops only the waiting, not the thread; that is why a late message must still find a live link.)

### 11.2 What a hotel installs for `on` mode (designed, not built)
- **A way to send SMS.** Either a 4G modem with a SIM card in the hotel and gammu-smsd, which "also sends messages enqueued in this storage" (GPL-2.0: run it as a separate process and write into its outbox; Hemy is Apache-2.0); 2G is already off in Switzerland and 3G is being switched off (BAKOM). Or a Swiss SMS gateway with an HTTPS API (ASPSMS, eCall; their Swiss operation is their own statement, not verified independently), with a processor contract (FADP Art. 9). Twilio and other foreign gateways: no (Main Jury criterion "no dependency on foreign closed services").
- **For "Not me" by e-mail** (optional): the hotel's own mail server with SPF or DKIM, valid forward and reverse DNS, and TLS (facts-channel-law 1.2.1). E-mail never carries "It's me".
- **A published address for the page only.** The guest's phone on mobile data must reach `HEMY_APPROVAL_BASE_URL` (https). Publish it through a reverse proxy on the hotel's own domain that passes only `GET`, `HEAD` and `POST` on `^/a/[A-Za-z0-9_-]{22}$`, with a rate limit, and writes no path for `/a/` to its log. Every other route (robot, desk, staff, door, event stream) stays on the internal network; today they bind to 127.0.0.1 (RUNBOOK, section 3), and the red team showed that whoever reaches the desk routes can get a key. The page's `Origin` check compares with the origin of `HEMY_APPROVAL_BASE_URL`, so a proxy that rewrites `Host` does not break it. The same holds in a sovereign Swiss cloud.
- **Locks that can change a key after it was written**: online locks or mobile keys. With offline locks a card coded for 15 minutes can be neither extended nor blocked, so the step stays off and the hotel keeps the key until 07:00 (our reasoning; which lock systems can do it: not verified).
- **Data flow for the report:** one arrow out (the message, through the mobile operator or the mail provider) and one arrow in (the press on the page). Nothing else leaves.
- **Cost, our example:** 20 rooms and about 7 check-ins a day give about 210 test SMS a month; at one part each and 9 to 15.75 Rp. per SMS (ASPSMS, 500 credits, Swiss numbers) that is about CHF 19 to 33 a month, plus a few night messages. Foreign numbers: price not listed. Helbling's rough tolerance was "two or three euros per room" (41:26 to 41:35; the transcript's numbers do not add up). A cost cap per night must never turn into a silent fallback: a refused send is a failed send (11.1).
- **iPhone note:** BACS (26 Aug 2025) reports that scammers ask victims to reply "Y" so that the phone activates the link; this implies that an iPhone keeps links from unknown senders inactive until the person replies or saves the sender (Apple's own statement not verified). Test on real phones before `on` mode; the desk's test SMS with its button shows it at check-in.

---

## 12. Phone simulator, real phone, and the test with people

### 12.1 The simulator (`GET /phone`, rendered by `approval.py`)
- Staff token (`STAFF_PAGES`), `sim` mode only (404 otherwise).
- One server-rendered page, no script, `<meta http-equiv="refresh" content="3">`: a line "Simulated phones. Nothing is sent. Staff only.", then every message newest first: time, `Sim phone ••c4 · room 214`, and the text, with the link as a relative `<a href="/a/…">` so it opens on the simulator's own origin whatever the base URL says.
- Empty state: "No messages yet. They appear here when Hemy sends one."
- Messages live in memory only; a restart empties the list (the approvals stay in the database and lapse as usual).

### 12.2 A real phone
Later (section 21). It would put a 7-day staff cookie on the presenter's phone, which is the phone handed to jurors.

### 12.3 The test with people, Sat 08:30 to 11:30
The step's code is not in the build (10.2). The test measures the stay questions, the main check; no participant's number or e-mail is collected; the 15-minute window stays unmeasured, and the report says so.

---

## 13. Threats

"Gets the message" assumes the desk recorded the guest's own number (5.2). Rates are from `docs/EVAL.md` and FINDINGS; the effects of the step use our assumed press rates (section 14) and were not measured.

| Who | Gets the message? | Can press? | What the step changes | What stays open |
|---|---|---|---|---|
| Stranger with only the room number (any key 0.47%, full 0.063% of first tries) | No | Only through the guest: a press by mistake, after a call, or on the guest's phone in the room | A key until 07:00 becomes 15 minutes to get in. "Not me" or no answer closes the room and alerts. A press gives a key until noon. | Entry in the 15 minutes. With no phone on file: today's key until 07:00. |
| Booking holder (holds the booking e-mail: any key 7.6%, full 1.6%) | No. Nothing ever goes to the booking address. | As the stranger | The door still opens in 7.6% of sessions. Keys longer than 15 minutes fall to about 3.8%; keys until check-out stay at 1.6% (`noon`; about 2.0% with `checkout`). With F6 open ("I did not use …": any key 41.6%, 5,108 of 12,350 keys until 07:00) the long keys fall to about 15%, until the night pass's F6 fix is measured. | Their full keys (the guest's "Not me" notice limits them). They know the guest's name, so the night manager's call does not tell them apart (2.2). |
| Someone who rebinds the contact (a call: "my phone broke, use this number") | Yes, if the desk complies | Yes | Tonight there is no contact route. In `on` mode a contact is set only at check-in in person, and a later change needs the guest in person and tells the old contact (5.2). | A desk that breaks the rule. |
| Watcher who goes first (full key 33.9%, any key 47.4%) | No | As the stranger | Their unsure results (13.5%) become 15 minutes. Their full keys are untouched, but the guest's phone gets the "Not me" notice after every key. | Entry with a full key until the guest reacts. |
| Colleague on the same booking, another room | No: one number per booking party (5.2) | As the stranger | As the stranger. | A desk that records the colleague's number. |
| Registered co-guest, same room (entitled) | Not unless they gave the number | The contact holder may press for them; the page says so only when the stay has more than one adult | 15 minutes to get in even if the holder sleeps; until noon after a press. | None we know. |
| Ex-partner, or anyone with a device that still gets the guest's SMS (Apple: SMS "can also appear on your Mac, iPad, and Apple Vision Pro") | Yes, on that device | Yes | Must first pass the stay questions; the guest's own phone shows the message too. | A press gives a key until noon. They can also press "Not me" until check-out and lock the guest out of self-service for the night (the night manager then helps in person). |
| Thief with the guest's phone | Yes | On an iPhone the browser opens only after the unlock (our reasoning from Apple's developer documentation; not verified on a device); on Android it depends on the app and maker. A lock-screen preview may show the link. | Must also pass the stay questions and know the room; the message names no room; the link comes last. | Lock-screen previews. |
| Phone left in the room, unlocked or showing previews | | Whoever enters with the short key | 15 minutes; no room in the message; "It's me" gives a key until noon only; "Not me" until check-out. | Not stopped (2.2). |
| A call: "please press It's me" | | The guest might | The SMS and the page say that staff never ask for it. | Guests who press anyway. |
| Fake hotel messages and look-alike links | A fake SMS can pose as the hotel (BACS: senders are easy to fake) | | The page asks for nothing but a press. In `on` mode the desk names the only three messages the hotel sends (5.2). | Guests who trust a fake. |
| Prompt bombing | | | One approval message per room per hotel night, kept through a night reset. Each needs a whole session at Hemy. | |
| Link scanners and previews | They fetch the link | GET and HEAD change nothing; only a POST acts. Tonight there is no 3-second form time (section 21). | | If a scanner ever pressed "Not me": that key is blocked, the room closes, the night manager comes; no failed count. Whether scanners submit forms: not verified. |
| Occupied room, guest asleep | The guest's phone | The guest, if woken | "Not me" blocks at once; otherwise the lapse alert after 15 minutes and the call wakes the guest. | Entry in the first 15 minutes if the guest sleeps on. |
| A mistyped number at the desk | A stranger | That stranger could press "It's me" | The test message must arrive on the guest's phone in front of the desk (`on` mode). | A desk that skips the test. |
| A broken or slowed message channel | Nobody | | The short key stays at 15 minutes and the night manager is alerted at once (no silent key until 07:00). | The guest gets no message; a press is impossible; the room lapses. |
| The published page (`on` mode) | | | Only `/a/` is published; every other route stays internal (11.2). | A hotel that publishes the whole server. |
| Someone polling the door route | | | The door route stands in for the lock in our prototype; a real lock answers no HTTP, and in `on` mode the route is never published. | In the prototype, anyone who reaches 127.0.0.1 sees open or locked. |
| Simulator and modes | | Whoever holds the staff token can press on `/phone` | `sim` never runs with real guests; the robot shows "Simulated phone". | Rehearsals only. |

---

## 14. Simulation and red team (evaluation role, later)

Not built tonight (section 21). The formulas, so that the report can quote worked numbers "with our assumed press rates":
- Post-step on each `LIMITED` session: with probability `a` the stay has a phone, else `night_fallback` (key until 07:00). With a phone: "It's me" in time with `p_me` (key until noon), else the key ends within 15 minutes ("Not me" with `p_not`, else lapse).
- Metrics per persona, each with its Wilson interval: `door_opened` (= any key, unchanged), `key_until_checkout`, `key_past_window`, `short_key_only`.

| Assumption (ours, none measured) | Value | Grid |
|---|---|---|
| Share of stays with a phone on file, `a` | 0.7 | 0.4, 0.7, 1.0 |
| Genuine guest: `p_me` / `p_not` | 0.8 / 0.01 | `p_me` 0.6, 0.8, 0.95 |
| Registered co-guest: `p_me` / `p_not` | 0.5 / 0.05 | |
| Everyone not entitled: `p_me` / `p_not` | 0.09 / 0.3 | 0.02, 0.09, 0.25. 0.09 = 0.05 the guest presses by mistake or after a call + 0.3 × 0.28 × 0.5 ≈ 0.04 an unlocked phone in the room (left in the room 0.3, our guess; no screen lock 0.28, Pew 2016, US; found and used in time 0.5, our guess). Lock-screen previews add to this (not in the 0.09; their share is not verified). |

Worked examples with these numbers (to check the code, not results):
- Booking holder: keys past the window = 1.6% + 6.0% × (0.3 + 0.7 × 0.09) ≈ 3.8% (today 7.6% any key); keys until check-out 1.6% with `noon`, 1.6% + 6.0% × 0.7 × 0.09 ≈ 2.0% with `checkout`. With F6 open: 0.19% + 41.4% × 0.363 ≈ 15.2% past the window; keys until check-out 0.19% (`noon`) or about 2.8% (`checkout`).
- Genuine guest: keys past the window = 37.3% + 26.1% × (0.3 + 0.7 × 0.8) ≈ 59.7%; keys until check-out 37.3% (`noon`) or about 51.9% (`checkout`); lapses about 3.7 per 100 sessions.
- Red team, later: GET, HEAD on 100 links change nothing; 10,000 random tokens give one 404 body; each press twice changes once; foreign `Origin` gives 403; no text or page holds room, name, booking reference or stay date; the token is in no file, event, report or log line; after "Not me" or a lapse the next session for the room ends `HUMAN`.

---

## 15. Tests

### 15.1 Unit and API tests (`src/tests/test_approval.py`, new)
Helper: an app built with `Settings(approval="sim", ...)` (give the merged `make_app` a `**settings_kw` if it has none). `HotelClock(fixed=…)` at 23:30 local time; move `clock.fixed` forward. Reach the unsure case the way the manual run found reliable (10.2, step 2), or with a porter in replay mode and a stay whose score ends between the bars.

| Test | What it proves |
|---|---|
| `test_off_mode_is_unchanged` | `off`: no `approvals` rows, no new result fields, `/a/x` and `/phone` give 404; the unsure case as the night pass left it. |
| `test_unsure_result_gives_a_short_key_and_one_message` | `sim`: `LIMITED` with `approval {minutes: 15, until, confirm_until, sim: true}`; key `PROVISIONAL` until now + 15 min; one `provisional` row; outbox `approve`/`sent` with `[link]` and without the token; one simulator message; no flag; fixed title and message (a porter whose `say` raises changes nothing). |
| `test_page_load_changes_nothing` | GET and HEAD: `approvals`, `keys`, `counters`, `nights`, `audit` unchanged. |
| `test_its_me_extends_until_noon` | `confirmed`; key `CONFIRMED` until 12:00 the next morning; door route open with that end. With `approval_confirmed="checkout"`: key `FULL` until departure 11:00, door route `until_checkout: true`. |
| `test_not_me_blocks_only_its_key_and_counts_nothing` | `denied`; key row kept as `BLOCKED`, door locked; counters and nights unchanged; night call (or `handover`) `key_denied`; the next session for the room ends `HUMAN` with staff cap `room_had_approval`, not counted as failed. A key row whose `sid` differs is not touched and the page shows `ap_p_denied_old`. |
| `test_no_press_lapses_and_alerts` | Clock + 16 min, sweep: `lapsed`; door locked; `key_lapsed`; counters unchanged. |
| `test_late_and_double_presses_change_nothing` | "It's me" after the deadline: no change, 303 to `?late=1`, the page shows `ap_late`. "It's me" twice: one audit line. "Not me" twice: one alert. "It's me" after "Not me": no change. |
| `test_closure_survives_night_reset_and_ends_on_room_reset` | After "Not me": a night reset leaves the room closed; a staff reset of the room ends the approvals (link 404, no lapse alert afterwards) and allows a new approval. |
| `test_one_approval_per_room_even_in_parallel` | Two sessions started before either ends: the second unsure result ends `HUMAN` (UNIQUE index). |
| `test_send_failure_keeps_the_short_key_and_alerts` | A backend that raises, and one that sleeps longer than the limit (patch the limit to 0.2 s): key still `PROVISIONAL` until the deadline, page 200, outbox `failed`, `send_failed` alert; a later "It's me" still works. |
| `test_no_contact_falls_back_without_booking_email` | `contact_for` returns None: key until 07:00, outbox `after_key`/`not_sent`, nothing addressed to `email_masked`, flag `ask_about_night_key`, text `granted_night` without e-mail or ID, `notified: null`. |
| `test_every_key_gets_a_sent_notice` | A full key gives one `after_key`/`sent`; "Not me" on it blocks that key. If the night call is merged: a staff release gives one `after_key`/`sent` and no outbox row to the booking address. |
| `test_messages_hold_no_room_no_name_and_fit_two_sms` | All kinds × 4 languages, with a 40-character base URL and a 30-character hotel name: GSM-7 only, at most 306 characters, the link last, no room, no first name, no booking reference. `config.HOTEL_NAME` is at most 30 characters. |
| `test_pages_show_no_room_no_name_and_send_the_headers` | Every view × 4 languages: no room, no name, no `<script`; the headers of 6.3 on 200, 303 and 404; `ap_roommate` only when the stay has more than one adult. |
| `test_unknown_and_ended_links_look_the_same` | Random, malformed, after check-out, after a staff reset of the room: the same status and the same bytes. |
| `test_token_is_only_a_hash_and_never_logged` | The token is not in the sqlite file, the audit, `events.recent`, the staff report, or a filtered access-log line, also for `/a/TOKEN.` and `/a/TOKEN%20`. |
| `test_cross_origin_post_is_refused` | `Origin: http://evil.example`: 403, no change. No `Origin`, the base URL's origin, or the server's own: accepted. |
| `test_simulator_needs_staff_token_and_sim` | `/phone`: 401 without the token (app with a token), 404 in `off`. |

The whole existing suite must stay green with the default `off`.

### 15.2 One manual run, with screenshots (instead of a Playwright script)
In the builder's copy, on a scratch server: `S=$(mktemp -d); (cd <copy> && PORT=8011 HEMY_MODE=replay HEMY_APPROVAL=sim HEMY_APPROVAL_BASE_URL=http://127.0.0.1:8011 HEMY_DATA=$S/hotel HEMY_STATE=$S/state ./run.sh)`. Never port 8000, never the real state folder.
1. Check a guest in at `/desk`; reach the unsure case (10.2, step 2; note which way worked).
2. Kiosk at 1920 × 1200: "Your key is ready", "For 15 minutes, until HH:MM", three rows, the "Simulated phone" tag, no scroll. Screenshot.
3. `/phone`: one message without room or name, link last. Open it: two buttons, "Not me" first. Press "It's me": "Thank you." `/api/door/<room>`: open until 12:00. Screenshot of `/door/<room>`.
4. Second guest, the same way, press "Not me": door route locked at once, `/door/<room>` shows "Locked" within 3 s, the night-call card on `/staff`; a new kiosk session for that room ends with the night manager.
5. Third guest, no press; `POST /api/staff/clock` + 16 minutes: within 20 s the `key_lapsed` card; door locked; the link says "This request has ended."
6. On one link: no `<script`, the headers of 6.3, and GET, HEAD and reloads change nothing (staff report before and after).

---

## 16. What the report and the pitch may say

May say (each only once built and tested; the check in brackets):
- "When Hemy is not sure, the key works for 15 minutes, and the guest's own phone keeps it until noon or blocks it." (`test_unsure_result_…`, manual run)
- "Opening the link changes nothing. Only a button press does, so link previews cannot confirm a key." (`test_page_load_changes_nothing`)
- "The message carries the hotel's name, the time, the night number and a random link. No name, no room number, no stay facts." (`test_messages_hold_…`)
- "The link never goes to the booking address, because that address belongs to whoever booked." (`test_no_contact_falls_back_…`)
- "After 'Not me' or no answer, Hemy makes no key for that room until a person has looked, and the night manager is alerted at once."
- "An unsure result never gives a key until check-out: at most 15 minutes, or until noon after the guest's 'It's me'."
- "'It's me' is a confirmation by the guest, not a second factor. NIST SP 800-63B-4 calls an out-of-band check that only 'requests approval on the secondary channel' 'no longer considered acceptable', and the phone may lie in the room the short key opens. The press shows that someone with the guest's phone agreed, not who stood at the robot."
- "In the prototype the guest's phone is simulated on the laptop. No SMS or e-mail was sent, and no participant's number or address was collected."
- "With the step on, Hemy is deployable on-premise: one short message per key, plus one test message at check-in, leaves the building, through the hotel's own SIM card or mail server, or a Swiss gateway, and one button press comes back. With no channel, the core runs air-gapped and falls back to today's key until 07:00." The report lists the message channel as the one external runtime dependency and draws the two arrows (11.2).
- Numbers from section 14 only as "with our assumed press rates", with the table of assumptions, and always both `door_opened` and `key_until_checkout`.

Must not say:
- "No data leaves the premises" or "air-gapped" with the step on.
- "SMS proves identity", "the phone confirms it is the guest", "secure second factor".
- "Tested with real SMS", "tested with participants' phones", how fast guests confirm, or "delivered within seconds".
- "An impostor gets at most 15 minutes" without "to get in" and "when the guest has a phone on file".
- "Works for every guest." No phone on file, a dead phone, no data, foreign numbers and an air-gapped hotel all fall back or lapse.
- "FADP compliant" or "GDPR compliant". Say "designed along FADP Art. 6, 8 and 19".
- That an SMS backend, `on` mode, the desk contact form, "confirm first" or a 3-second form time exists.
- That any hotel lock can extend or cut a key remotely. Our door page models an online lock.

---

## 17. Apertus

No new job at runtime. Every text in this step is fixed and written by code, every decision is code's, and nothing about approvals is passed to Apertus. One optional use, later and offline, that can neither leak nor decide: Apertus drafts the fixed texts in more languages, a person reviews them, and only then do they go into `i18n.py`. It sees no guest data.

---

## 18. Not verified
- How long a guest needs from the robot to the phone; whether 15 minutes is enough.
- Whether real lock systems can extend or cut a key remotely (online locks and mobile keys assumed).
- How many characters of an SMS a locked phone shows in its preview; the default on Touch ID iPhones and Android.
- Whether an iPhone keeps links from an unsaved sender inactive.
- Interfaces of hotel phone systems (PBX); whether a night manager can call a room phone from outside.
- How many guests press "It's me" by mistake at night; a current and Swiss share of phones without a screen lock.
- Every probability in section 14.
- SMS delivery times in practice; whether link scanners submit forms.
- Independent proof of the Swiss gateways' statements; their prices to foreign numbers.
- Whether the merged night-pass code still makes the "answer one, cancel" trick cap the next session (checked in the manual run).

## 19. Sources
- `docs/approval/facts-security.md` (21:22): NIST SP 800-63B-4, OWASP ASVS 5.0, RFC 9110, BACS, Pew Research Center, Apple, MacRumors, Android, Microsoft forum, Descope, and the attacks table. Every source there was opened on 4 Dec 2026.
- `docs/approval/facts-channel-law.md` (21:22): delivery channels, ASPSMS and eCall, gammu-smsd, BAKOM, Google's sender rules, RFC 6647, FADP (SR 235.1) articles, the event rules, Helbling's challenge text and the workshop quotes with minutes (section 4.3).
- Opened for the architect's draft on 4 Dec 2026: OWASP Forgot Password Cheat Sheet (https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html); Wikipedia, GSM 03.38 (https://en.wikipedia.org/wiki/GSM_03.38); Wikipedia, Concatenated SMS (https://en.wikipedia.org/wiki/Concatenated_SMS).
- The two reviews of 22:25 to 22:38 (relayed by the workflow; not kept as files).
- Local: `docs/night/NIGHT-CALL.md` (22:23), `docs/night/INPUTS.md` section 8, `src/hemy/config.py` (`register_setting`, `HEMY_SECOND_KEY`, `HEMY_HOTEL_LOCK`, `HEMY_FULL_KEY_NOTICE`, read 22:45), `src/hemy/engine.py` (`start`, `_finish`), `store.py` (schema, `key_issue`, `reset_room`, `night_reset`), `api.py` (`api_guard`, `_QuietAccessLog`, staff reset, door route), `events.py` (`public_view`), `i18n.py` (`until_text`), `src/web/kiosk/kiosk.js` (`lk-key`), `src/web/door/door.js`, `docs/EVAL.md`, `docs/eval/FINDINGS.md` (F6, F7, F8, F13, F14, F17), `NOTES.md` (21:03, 21:08, 21:12, 22:12, 22:28), `plan/TEAM-TASKS-REAL.md` (task 1), the workshop summary at the top of `recordings/2026-12-04-1034-…20261204_3.md`.
- Length check: `/tmp/claude-1000/s/965696757333/scratchpad/final/sms_v3.py`, run at 22:50.

---

## 20. Review record

Reviewer 1 (security, 17 findings) and reviewer 2 (build, product and pitch, 15 findings). "Partly" names the part that was rejected and why.

| # | Finding | Decision | Where |
|---|---|---|---|
| 1.1 | "It's me" gives a key until check-out | Accepted: until noon, setting for the proposal's version, captain decides | 1, 4, 14, 21 |
| 1.2 | A failed send gives a silent key until 07:00 | Accepted: the short key and the link stay, night manager alerted | 3.2 row 2, 4, 11.1 |
| 1.3 | `on` mode exposes the whole server | Accepted for the design: publish only `/a/`, no path logs, Origin against the base URL | 6.3, 11.2 |
| 1.4 | The contact can be rebound later | Partly: set only at check-in, later change in person with notice, no kiosk field. Rejected: "a contact younger than 24 h gets only Not me", because it would switch the step off on every guest's first night | 5.2 |
| 1.5 | Lock-screen previews show the link | Accepted: link last, device test before `on`, previews in the threats; the noon cap limits the gain | 2.2, 6.1, 13 |
| 1.6 | "Not me" moves the hotel-wide lock and lasts until check-out | Partly: no failed count anywhere, acts only on its own key. Form time and an e-mail second press are later, since tonight has no scanners and no e-mail | 3.2, 4, 21 |
| 1.7 | A night reset reopens closed rooms | Accepted: closure read from `approvals`, which a night reset does not touch | 2.2, 3.1 |
| 1.8 | Alerts share a banner that one tap clears | Accepted: alerts are night-call records, kept on the server and acknowledged one by one. No start-time blocks exist any more, so there is nothing to rate-limit | 8.1 |
| 1.9 | The lapse phone check is passed by the attacker | Partly: the call is no proof; the room stays closed and remote release is refused until a person has seen the guest. Rejected: "ID at the door", because the captain ruled out documents | 2.2, 8.1 |
| 1.10 | Public signals show how the guest reacted | Partly: no public event on a press; closure applies at a session's end like the second-key rule. Rejected: hiding the short key's end and putting the door route behind the token, because the door route stands in for the lock in the prototype and is never published in `on` mode | 3.3, 13 |
| 1.11 | Simulator and mode switches | Partly: "Simulated phone" tag, real phone cut, settings in `settings.env`, mode change only with no open approval. Rejected: masking room and link on `/phone`, because it shows synthetic data on localhost only | 7.2, 10.2, 12 |
| 1.12 | F14 counts `not_sent`; stays without a contact get nothing | Partly: F14 counts only `sent`; the report says "stays with a phone on file". Rejected: one fixed robot line for all cases, because the key's length already shows it; stated as a limit | 5.4, 9 |
| 1.13 | Old links and resets act on other keys | Accepted: `sid` match, links end at check-out, a room reset ends approvals | 3.2 |
| 1.14 | Races between presses | Accepted: one transaction with conditional updates, UNIQUE index, the page shows what happened | 3.2 |
| 1.15 | Log mask, health, hotel name | Accepted: new mask, mode only for staff, the guest is told at check-in | 5.2, 6.3, 10.3 |
| 1.16 | Fake messages, room-mate line | Accepted | 6.6, 13 |
| 1.17 | Threat table understated | Accepted: rows rewritten and added, "to get in", both metrics | 2.1, 13, 14, 16 |
| 2.1 | Clash with the night pass (critical) | Accepted: gate, private copy, rebase, merge after 11:30 | 10.2, 22.0 |
| 2.2 | The night call can undo "Not me" | Accepted: key kept as `BLOCKED`, `can_key` false, reasons, release notice to the phone | 3.1, 8.1, 9 |
| 2.3 | Genuine guests worse off; 2.1 says otherwise | Accepted: 2.1 corrected, the four cases and 3.7 per 100, captain decides call or morning | 2.1, 21 |
| 2.4 | ID at breakfast after "It's me" | Accepted: no ID anywhere with the step on | 1, 2.2, 6.6, 7 |
| 2.5 | Too big for two hours | Accepted: `sim` only; everything else in section 21 | 21, 22 |
| 2.6 | What the hotel installs | Accepted | 11.2 |
| 2.7 | Claims beyond the facts | Accepted: wording, F6 and watcher rows, presenter's phone cut | 2.1, 13, 16 |
| 2.8 | Changes against what the captain heard | Accepted: 15 minutes restored, the changes listed in section 1 | 1, 4 |
| 2.9 | SMS and robot screen unclear | Accepted: night number in the SMS, link last, "Your key is ready", "once inside you can stay" | 6.2, 7 |
| 2.10 | Night manager load and off-site action | Accepted: off-site first action, per-100 rate, failed sends alert | 2.1, 8.1 |
| 2.11 | Cost of the check-in test SMS | Accepted for `on`: test text within 160 characters, monthly figure | 5.2, 11.2 |
| 2.12 | Pitch and Saturday | Accepted: recipe, `settings.env`, door page item, no code in the test | 10.2, 22 |
| 2.13 | Air-gapped means `off`, which uses the booking address | Accepted: no-channel fallback never uses it | 10.1, 10.4 |
| 2.14 | Room-mate line for every stay | Accepted | 6.6 |
| 2.15 | Length margin, Apple citation | Accepted: 30-character hotel name in the test, citation reworded | 4, 6.2, 13 |

---

## 21. Left for later, and the captain's questions

Later (designed above, not built tonight): `on` mode with an SMS backend, `SmtpMail`, the proxy rule and the install items (11.2); the desk contact form, the `contacts` table and its rules (5.2); the 3-second form time for both buttons; an e-mail "Not me" with a second press; language links on the page; a "Phone confirmations" card and morning-report lines; a real phone over USB; "confirm first" (2.3); ringing the room phone; the simulation and red-team additions (14) and a Playwright script; a walk test of the window.

Questions only the captain can answer (recommended answer first):
1. **After "It's me", until noon or until check-out?** Recommended: noon. An unsure result then never gives more than a night and a morning, and the pitch can say so; the guest still gets more than today. Check-out is one setting away and is more frictionless, but by our assumed rates the booking holder's keys until check-out rise by about a quarter.
2. **On a lapse, call the room at once or only flag it for the morning?** Recommended: call at once. The call comes about 15 minutes after the request, when a genuine guest has just gone up; it is the only thing that wakes a guest asleep in the room while someone else holds the key.
3. **If the judges answer that the phone is "just another representation of a key", do we still show the step?** Recommended: build it behind the switch either way; show it in the pitch only if they did not object, otherwise keep it for questions ("the guest's own phone can cut an unsure key short").

---

## 22. Build checklist, in the order to implement

### 22.0 The gate (before the first line)
1. Start only after the night pass's fixer is through (`docs/night/CHANGES.md` exists and says so) and only if the captain did not stop the step after the judges' answer.
2. Copy the merged `src` to a private folder (for example `/tmp/claude-1000/s/965696757333/scratchpad/approval-build/src`) and work only there. Do not touch `hemy/src`, port 8000 or the real state folder.
3. Re-read the merged `engine.py` (`start`, `_finish`, the second-key rule, the notice block), `config.py` (`register_setting`), `api.py` (night call routes, staff reset, `_QuietAccessLog`), `store.py` and the night call's staff view. Reuse the night pass's notice and second-key code; change only who gets the notice.
4. When done: `diff -ruN` against the copy's base into `hemy/docs/approval/approval.patch`. The lead applies it after the test with people ends at 11:30 Saturday (10.2).

### 22.1 Files, in order

| # | File | What | Rough size |
|---|---|---|---|
| 1 | `src/hemy/config.py` | `register_setting` for the four settings of 10.1; fields in `Settings` and `from_env`; helper `confirm_until(now, departure, mode)`: noon = 12:00 on the date of `limited_key_until(now)`, never past `at(departure, CHECKOUT_TIME)`; checkout = `full_key_until`. | 30 lines |
| 2 | `src/hemy/store.py` | Table `approvals` (`id`, `token_hash` UNIQUE, `kind`, `sid`, `room`, `stay_id`, `hotel_night`, `lang`, `created`, `deadline`, `confirm_until`, `link_until`, `state`, `delivery`, `key_blocked`, `decided_at`, `reset_at`, `to_masked`); partial UNIQUE index on `(room, hotel_night) WHERE kind='approve' AND reset_at IS NULL`. Methods: add (returns None on the UNIQUE clash), by hash, by id, open rows, rows of a night, `room_taken`, `room_status`, `end_room(room, night, ts)`, `set_delivery`; `press_confirm(...)` and `press_deny(...)`, each one `BEGIN IMMEDIATE` transaction with the conditional updates of 3.2; `outbox_add(..., status="sent")`. Neither reset deletes approvals. | 90 lines |
| 3 | `src/hemy/i18n.py` | Texts of 6.2, 6.6 and 7.1. | 110 lines of text |
| 4 | `src/hemy/approval.py` (new) | `Message`, `SimPhone`, `Approvals(db, hotel, events, clock, settings, phone, contact_for=None)`: `contact_for`, `room_taken`, `room_status`, `reserve` (row + token, or None, or taken), `deliver`, `after_key`, `sweep`, `view`, `press`, `render`, `phone_page`, alerts through the night call (8.1); the CSS and its hash; the 404 page. | 260 lines |
| 5 | `src/hemy/events.py` | `"approval"` in `EVENT_NAMES`; `public_view` with the `short` set of 3.3. | 4 lines |
| 6 | `src/hemy/engine.py` | `__init__(..., approvals=None)`. `start()`: `approvals.sweep(now)` first; no new block. `_finish()`: with `approvals`, an outcome of `FULL` or `LIMITED` for a room where `room_taken` → `HUMAN`, staff cap `room_had_approval`, kept out of the public caps, never counted as failed. `LIMITED` with a contact: `reserve` (a UNIQUE clash → `HUMAN` as above), key row `PROVISIONAL` until the deadline with `key_issue`, `await deliver`, fixed texts of 7.1, fields `approval` and `notified`, cap `approval_sent`, no flag, no "Was this you?". `LIMITED` without a contact: key until 07:00, `granted_night`, outbox `not_sent`, flag `ask_about_night_key`, cap `night_key_no_phone`. `FULL`: after the key row, the night pass's notice block calls `approvals.after_key`. | 60 lines changed |
| 7 | `src/hemy/api.py` | `Hemy` builds `Approvals` when `approval == "sim"` and passes it to the engine; `GET`/`HEAD`/`POST /a/{token}` (6.3), `GET /phone`, `"/phone"` in `STAFF_PAGES`; door route `short` set; staff room reset calls `end_room`; the `/a/` mask in `_QuietAccessLog`; in `lifespan` a task that calls `sweep(now)` every 15 s (cancelled on shutdown; exceptions logged, never raised). Night call: reasons `key_denied`, `key_lapsed`, `send_failed`; `approval` in the staff view and `can_key` false while the room is closed; "Release key" calls `approvals.after_key`; the call's key answer carries `notified`. | 110 lines |
| 8 | `src/tests/test_approval.py` (new) | Section 15.1, in that order; stop adding tests when the time is up, but the first eleven are required. | 330 lines |
| 9 | `src/web/shared/ops.js` (and the night call's reason words, wherever the merged code keeps them) | `CAP_TEXT` and `OUTCOMES` entries of 8.1; the three alert sentences. | 20 lines |
| 10 | `src/web/kiosk/kiosk.js`, `strings.js` | Section 7.2. | 30 + 25 lines |
| 11 | `src/web/door/door.js` | In `poll`, when the server says `locked` while the picture is open: `lock()` at once and `lastKey = ''`. | 3 lines |
| 12 | Manual run (15.2) | Screenshots into `hemy/docs/approval/run/`; write down which way to the unsure case worked. | — |

Builder total: about 1,070 lines, of which about 330 are tests and 110 are texts. If time runs short, cut from the end of 15.1 and item 10's tag, never items 1 to 7.

After the builder, for other roles: the night pass's RUNBOOK section gets the four settings and the pitch recipe of 10.2; `docs/CONTRACT.md` gets the routes of 10.3; the report and the deck use only the sentences of section 16; the porter role checks that the morning report does not say "a 'Was this you?' note went to the booking e-mail" when the step is on.
