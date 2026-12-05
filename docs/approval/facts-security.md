# Approval link: the security facts

Written Fri 4 Dec 2026, 21:22 CET, for the design of the second step in the unsure case.
Every outside fact below comes from a page opened on 4 Dec 2026. The source list is at the end.
"Not verified" means we did not open a primary source for it. Quotes are literal.
Where a sentence says "we" or "for Hemy", it is our reasoning, not a source.

## The idea in one paragraph

In the unsure case (today's LIMITED), Hemy gives a short key and sends a link to the phone
number or e-mail the guest gave at check-in. The guest opens it and presses "It's me": the key
holds until check-out. "Not me" blocks the key and alerts the night manager. No press in time:
the key stops and the night manager is told. After every key, the same message goes out with
only "Not me".

## The eight facts that change the design most

1. **Machines open links before people do.** Microsoft Defender for Office 365 scans every
   link in a mail before delivery and "detonates" unknown links in the background. Some chat
   apps fetch links on the receiver's side, and Google Messages sends links to Google for a lookup.
   A link that approves on load can be approved by a machine. The rule of the web (RFC 9110)
   is that a GET must not change anything. So: the page only shows; only a button (a POST) acts.
2. **An "approve" button alone is what NIST no longer accepts.** NIST SP 800-63B-4 says an
   out-of-band check that just "requests approval on the secondary channel" is "no longer
   considered acceptable", because people approve without checking ("authentication fatigue").
   NIST wants a secret carried between the two channels. The captain's rules (nothing to
   memorise, no phone at the robot) rule that out. So "It's me" is a confirmation, not an
   authenticator in NIST's sense. We must say so, and limit the damage a careless press can do.
3. **Standards cap such links at 10 minutes.** NIST and OWASP ASVS 5.0 both say 10 minutes.
   The proposal says 15. Either use 10, or write down why 15 and test it.
4. **E-mail is not acceptable for this kind of check.** NIST: "Email SHALL NOT be used for
   out-of-band authentication". ASVS 6.3.6 says the same. E-mail can carry the "Not me"
   notice, but it should not carry "It's me".
5. **SMS is "restricted", not forbidden.** NIST allows it with conditions. The number must be
   checked when it is registered (ASVS 6.6.1). For Hemy: the desk checks the number at
   check-in, and the guest can never type or change the number at the robot.
6. **A locked phone stops most people from pressing, but not from reading.** Opening the app
   from a notification asks for the unlock on iPhone. But many phones show the message text,
   and with it the link, on the lock screen. A link with a button is still safer than a code
   typed at the robot, because a code can be read off the lock screen and typed by anyone.
7. **Phones with no lock stop no one.** In a 2016 US survey (Pew), 28% of smartphone owners
   used no screen lock. The guest's phone may sit in the room that the short key opens.
8. **People are told not to press links in unexpected texts.** The Swiss federal cyber
   security office says: "Do not click on any links in the message." A "Not me" notice that
   arrives unexpected may be ignored. Ignoring "It's me" is safe (the key stops); ignoring
   "Not me" is not. The notice needs a second way to react that needs no link.

---

## 1. Links that open by themselves

### What the products do

| Product or app | What happens to a link, according to the source |
|---|---|
| Microsoft Defender for Office 365, Safe Links (mail) | "As long as Safe Links protection is turned on, URLs are scanned prior to message delivery, regardless of whether the URLs are rewritten or not." Links "that don't have a valid reputation are detonated asynchronously in the background." Recommended setting: "Messages that contain URLs are held until scanning is finished." Safe Links is on for all licensed users by default: the "Built-in protection preset security policy provides Safe Links protection ... to all recipients for customers that have at least one Defender for Office 365 license". |
| Proofpoint URL Defense (mail) | A university IT page, not Proofpoint itself: "URL Defense works by rewriting URLs before they reach your inbox." "When a rewritten URL is clicked, URL Defense will open the destination website in a remote sandbox...". Pre-delivery sandboxing is described only on Proofpoint marketing pages (not verified). |
| Palo Alto WildFire (mail links seen by the firewall) | WildFire "visits submitted links to determine if the corresponding web page hosts any exploits or displays phishing activity." |
| Mimecast URL Protect | A pre-delivery scan with a "Hold" setting exists, by search results only; the support page refused our fetch (not verified). |
| Chat apps, link previews (Mysk research, Oct 2020) | Previews are made in one of three places. Sender's device: iMessage, Signal, Viber, WhatsApp. A server: Discord, Facebook Messenger, Google Hangouts, Instagram, LINE, LinkedIn, Slack, Twitter, Zoom. Receiver's device: two apps the authors did not name; there "your app will open the link automatically to create the preview", and "This will happen before you even tap on the link." The authors report that Instagram's and LinkedIn's servers ran JavaScript. |
| Google Messages (Android SMS app) | With automatic previews on, links found on the phone are "sent to Google for a quick, secure lookup." The page does not say whether Google then fetches the page, or what the default is (not verified). |

A real case, from a Microsoft user forum (July 2023, not a Microsoft statement): a company
mailed "Approve" and "Reject" links. Links were acted on with no person. With "Approve" first
in the mail, requests were approved; with "Reject" first, they were rejected. The poster
proved with IP logs that Defender was "clicking on these links and submitting them!". Another
forum member named the cause, URL detonation, and noted "anyone who could guess a link
could click it." Two auth vendors document the same problem: Supabase ("Some email providers
scan incoming email for spam or other threats and open the links in it") and Descope.

What the scanners send: at least a GET. Microsoft calls it "detonation" and Proofpoint a
"remote sandbox", which suggests a full browser with scripts, but neither page says so in
those words (not verified). Whether any scanner sends HEAD first: not verified. Whether a
scanner presses buttons or submits forms: no source shows it. Descope writes that scanners
"typically won't interact" with a page that has a button. "Typically" is not "never".

### The rule and the accepted remedy

- RFC 9110, section 9.2.1: "the client does not request, and does not expect, any state
  change on the origin server as a result of applying a safe method to a target resource."
  "Of the request methods defined by this specification, the GET, HEAD, OPTIONS, and TRACE
  methods are defined to be safe." And: "If the purpose of such a resource is to perform an
  unsafe action, then the resource owner MUST disable or disallow that action when it is
  accessed using a safe request method. Failure to do so will result in unfortunate side
  effects when automated processes perform a GET on every URI reference for the sake of link
  maintenance, pre-fetching, building a search index, etc."
- OWASP ASVS 5.0, 3.5.3: "Verify that HTTP requests to sensitive functionality use appropriate
  HTTP methods such as POST, PUT, PATCH, or DELETE, and not methods defined by the HTTP
  specification as "safe" such as HEAD, OPTIONS, or GET."
- Supabase's remedy: link to your own page and "use it as the target of a button". Descope:
  "Show an intermediate screen with a button for scanners (which they typically won't
  interact with)", plus detecting scanners.

### For Hemy

- Opening the link changes nothing. Not the key, not the session, not the token's state.
  It does not even count as "seen".
- "It's me" and "Not me" are two forms that POST. The POST carries the token and a one-time
  value that the page itself puts in the form. Then the server answers with a redirect to a
  plain result page (303), so a reload cannot press again.
- A press within the first two or three seconds after the page load is suspicious (a machine).
  Treat such an "It's me" as no press. This is our idea, not a cited standard.
- If a machine ever did press "Not me", the guest loses the key and the night manager is
  called. That is the safe side. A machine pressing "It's me" must be made as unlikely as
  possible; that is why "It's me" is never a plain link.
- Business travellers often give a work e-mail, and work mail is where these scanners sit.
  Another reason to send "It's me" only by SMS (fact 4).

## 2. The locked phone

### What the sources say

- **Opening from the lock screen, iPhone.** Apple's developer documentation: an action that
  brings an app to the foreground "brings the app to the foreground, asking the user to unlock
  the device as needed". An action marked "authenticationRequired" "can be performed only on an
  unlocked device"; "the system prompts the user to unlock the device." Tapping a message
  notification opens Messages or Mail, so the browser can only open after the unlock. Apple's
  user guide does not state this for the built-in apps in those words (not verified on a
  device).
- **Opening from the lock screen, Android.** The Android reference says for notification
  actions: "If this is true and the device is locked when the action is invoked, the OS will
  show the keyguard and require successful authentication before invoking the intent. If this
  is false and the device is locked, the OS will decide whether authentication should be
  required." So on Android it depends on the app and the maker (not verified per phone).
- **Message text on the lock screen, iPhone.** Settings > Notifications > Show Previews has
  three values: Always, When Unlocked, Never. Apple: to show "the contents of notifications on
  the Lock Screen without unlocking your device", choose Always. Apple's pages we opened do not
  state the default. MacRumors (June 2020): "on devices with Face ID, the option to show
  previews when the iPhone is unlocked is the default option." The default on iPhones with
  Touch ID: not verified (an older press article says "Always"; we did not open it).
- **Message text on the lock screen, Android.** Google's help page lists "Show all notification
  content", "Hide sensitive content" and "Don't show notifications", but not the default
  (not verified). Android 16 adds this (Google, 13 May 2025): "Android will hide one-time
  passwords on your lock screen, ensuring that only you can see them after unlocking your
  device", but only "When a user's device is not connected to Wi-Fi and has not been recently
  unlocked". In a hotel the phone is often on the hotel Wi-Fi, so this protection may not
  apply.
- **Codes on a locked phone, the standard.** NIST SP 800-63B-4, 3.1.3.1: "the device SHOULD
  NOT display the authentication secret while it is locked by the owner." OWASP's MFA cheat
  sheet lists among the drawbacks of SMS: "SMS may be previewed when the device is locked."
- **Face unlock.** Apple, Face ID: "It also recognizes if your eyes are open. This makes it more
  difficult for someone to unlock your device without your knowledge (such as when you are
  sleeping)." Apple names one exception: the chance of a false unlock is higher "for twins and
  siblings that look like you, and among children under the age of 13". A passcode is required
  again after a restart, after 48 hours without unlock, and in other cases Apple lists.
- **Fingerprint.** Apple documents an attention check for Face ID only. A fingerprint sensor
  has none that we found: a sleeping owner's finger unlocks the phone (our reasoning; not
  verified in a source).
- **No screen lock.** Pew Research Center, survey of 30 March to 3 May 2016, US adults,
  published 2017: "More than a quarter (28%) of smartphone owners say they do not use a screen
  lock". Google, Android Security 2017 Year in Review (March 2018): "Before fingerprint sensor
  support, less than half of devices had a lock screen." "As of 2017, 85% of devices with a
  fingerprint sensor running Android 8.0 had a secure lockscreen." We found no newer
  representative figure, and none for Switzerland (not verified for 2026).
- **Links from unknown senders on iPhone.** The Swiss federal cyber security office (BACS,
  26 Aug 2025) reports that scammers ask victims to reply "Y" so that the phone activates the
  link. This implies that iPhone keeps links from unknown senders inactive until the person
  replies or saves the sender. Apple's own statement of this: not verified. In iOS 26, "Screen
  Unknown Senders" is off by default (Apple).

### Link with a button, or a code typed at the robot?

| | Link with a button | Code shown on the phone, typed at the robot |
|---|---|---|
| Person who holds the locked phone | Must unlock to open the link (iPhone; Android depends). But if previews show, the link text is readable and could be typed on another phone. | Reads the code off the lock screen where previews show. No unlock needed. |
| Phone with no lock | Anyone can press. | Anyone can read the code. |
| Guest's effort | Fetch the phone, tap, press. No walk back. | Fetch the phone, walk back to the robot, type the code. A second visit. |
| Captain's rules | Phone only as the second step, away from the robot. Nothing to memorise. | Needs a return to the robot with the code: either the phone at the robot or a code to remember. Breaks both rules. |
| NIST 800-63B-4 | Approve-only: "no longer considered acceptable". | Meets NIST's "transfer of the secret". |
| Scanners and previews | Must be built so that only a POST acts. | Not affected. |
| Phishing over the phone ("read me the code") | "Press It's me" can also be asked for. | Classic code phishing. |

**Conclusion.** The link with a button is the better fit. It needs the phone to be unlocked,
asks for no return to the robot and nothing to remember. The code is stronger only against
the one thing NIST worries about, blind approval, and it breaks two of the captain's rules.
We take the link, and answer blind approval with the limits in section 4.

**For Hemy, from this section:**
- The SMS text shows no room number and no guest name. Someone who sees a lock screen should not
  learn where the guest sleeps.
- The SMS will often show the full link on the lock screen. Keep the link to a known hotel
  domain, never a link shortener. The page itself shows details only after the phone is open.
- Test on at least one iPhone with Face ID, one iPhone with Touch ID and one Android phone: what
  the lock screen shows, and whether a tap asks for the unlock. And test whether the link works
  when the sender is not in the guest's contacts.

## 3. Standard rules for one-time links

| Topic | What the standard says (literal) | For Hemy |
|---|---|---|
| Randomness | OWASP Forgot Password: "Generated using a cryptographically secure random number generator." ASVS 6.5.3: codes "generated using a Cryptographically Secure Pseudorandom Number Generator (CSPRNG)". NIST 3.1.3.2: "using an approved random bit generator". | Python `secrets`. |
| Length | ASVS 6.5.4: out-of-band codes have "a minimum of 20 bits of entropy". ASVS 6.6.3: "Consider also using a code with at least 64 bits of entropy." NIST: "If the authentication secret is less than 64 bits long, the verifier SHALL implement a rate-limiting mechanism". OWASP: "Long enough to protect against brute-force attacks." | Nobody types a link, so use 128 bits or more (for example 32 random bytes). Our choice, not a quoted number. |
| Lifetime | NIST 3.1.3.2: "the authentication SHALL be considered invalid unless completed within 10 minutes." ASVS 6.5.5: "Out of band requests must have a maximum lifetime of 10 minutes". OWASP: "Single use and expire after an appropriate period." | 10 minutes, unless the desk test shows that guests need longer to fetch the phone. Then write the reason down. The proposal's 15 minutes is above both standards. |
| Single use | NIST: "Verifiers SHALL accept a given authentication secret as valid only once during the validity period". ASVS 6.5.1: "only successfully usable once". OWASP: "Invalidated after they have been used." | The first press decides. A second press of either button shows the result, changes nothing. |
| Bound to one request | ASVS 6.6.2: "bound to the original authentication request for which they were generated and are not usable for a previous or subsequent one." OWASP: "Linked to an individual user in the database." | Token bound to one session, one room, one stay, one key. A new session never revives an old link. |
| Rate limits | ASVS 6.6.3: "protected against brute force attacks by using rate limiting." ASVS 6.6.4: "rate limiting is used to prevent push bombing attacks. Number matching may also mitigate this risk." NIST: "a reasonable limit on the rate or total number of push notifications". OWASP MFA: SMS "may cost money to send need to protect against attackers requesting a large number of messages to exhaust funds." | At most one "It's me" message per room per night. A second unsure result for the same room that night goes to the night manager, never to a second message. A cap on messages per hotel per hour. |
| Phone number checked | ASVS 6.6.1: PSTN codes "are offered only when the phone number has previously been validated". NIST 3.1.3.3: "Setting or changing the pre-registered telephone number is considered to be the binding of a new authenticator". | The desk sends a test message at check-in and sees it arrive. The number can be set or changed only at the desk, never at the robot. |
| A way without the phone | NIST 3.1.3.3: "verifiers SHALL ensure that alternative authenticator types are available to all subscribers". | The night manager (HUMAN) stays. |
| E-mail | NIST 3.1.3.1: "Email SHALL NOT be used for out-of-band authentication because it may be vulnerable to: Access using only a password; Interception in transit or at intermediate mail servers; Rerouting attacks, such as those caused by Domain Name System (DNS) spoofing". ASVS 6.3.6: "Verify that email is not used as either a single-factor or multi-factor authentication mechanism." | E-mail only for the "Not me" notice. |
| Secret in the URL | ASVS 14.2.1: "the URL and query string do not contain sensitive information, such as an API key or session token." RFC 9110: the target URI "excludes the reference's fragment component, if any, since fragment identifiers are reserved for client-side processing", and a user agent "MUST NOT include the fragment ... when generating the Referer field value." | Put the token after `#`. The phone's browser does not send it in the page request, so it stays out of server and proxy logs and out of the Referer. The page's script puts it into the POST. Mail scanners that rewrite links still see it. |
| HTTPS, fixed address | OWASP: "Ensure that the URL is using HTTPS." "The URL should either be hard-coded, or validated against a list of trusted domains." | One fixed hotel address, HTTPS only. |
| Referrer | OWASP: "Ensure that the reset password page adds the Referrer Policy tag with the `no-referrer` value in order to avoid referrer leakage." ASVS 3.4.5: "sets a referrer policy to prevent leakage". | `Referrer-Policy: no-referrer`, and no outside fonts, scripts or counters on the page. |
| Cache | ASVS 14.3.2: "sufficient anti-caching HTTP response header fields (i.e., Cache-Control: no-store)". | `Cache-Control: no-store` on the page and the result. |
| Framing | ASVS 3.4.6: "uses the frame-ancestors directive of the Content-Security-Policy header field". | `frame-ancestors 'none'`, so no other site can wrap the buttons. |
| Storage and logs | OWASP: tokens "Stored in a secure manner". ASVS 16.2.5: "session tokens, may only be logged by being hashed or masked". | Store only a hash of the token. Never log the full link. |
| Notice after a change | ASVS 6.3.7: "users are notified after updates to authentication details". OWASP Authentication cheat sheet, e-mail change: a "notification-only email message ... providing a link to report unexpected activity." | This is the pattern for the "Not me" notice after every key (defect F14). |
| What the page shows | No standard we opened says what such a page may show. NIST asks that a locked device not show the secret. | Show only what the guest needs to decide (section 6). No data entry, ever. |

## 4. Known attacks and how likely they are here

Likelihood is our judgement for one room, one night, in a hotel. Nothing here is measured.

| Attack | What the sources say | Likely here? | Defence |
|---|---|---|---|
| Prompt bombing: the owner presses yes to stop the messages | CISA (Oct 2022): an attacker "bombards a user with mobile application push notifications until the user either approves the request by accident or out of annoyance". Uber (Sept 2022): "Each time, the contractor received a two-factor login approval request, which initially blocked access. Eventually, however, the contractor accepted one, and the attacker successfully logged in." | Low, if the limits hold. Each message costs the attacker a full session at the robot, and today's rules allow two tries per room. | One message per room per night. CISA's remedy is number matching ("forces the user to enter numbers from the identity platform into their app"); the captain's rules exclude it (section 2). Instead: context on the page, the safe default, and "Not me" open until check-out. |
| A confused genuine guest presses "It's me" | NIST: approve-only "increases the likelihood that the subscriber would approve an authentication request without actually comparing the secrets". | Medium. A guest woken at night may press without reading. This is the main remaining risk. | Wording that a sleeping guest cannot misread: "Someone is at the lobby robot now and asked for a key to your room. Is that you, at the lobby, now?" "It's me" in a calm colour, "Not me" just as large. The full key after "It's me" stays revocable with "Not me" until check-out, and it appears in the morning report. |
| A call that asks the guest to press | Uber case, per press reports (not opened): the attacker told the contractor to accept the prompt. | Medium. The person at the robot can call the room phone or the guest. | The message says: "Hotel staff will never ask you to press It's me." |
| SIM swap | FBI IC3 (8 Feb 2022): "1,611 SIM swapping complaints with adjusted losses of more than $68 million" in 2021. Methods: "impersonating a victim and tricking the mobile carrier", paying off "a mobile carrier employee". NIST: "Verifiers SHOULD consider risk indicators (e.g., device swap, SIM change, number porting, other abnormal behavior)". | Very low. The attacker needs the guest's number, a carrier willing to move it, and all of it within 10 minutes at night. | No extra step for the prototype. A hotel could ask its SMS provider for a recent-SIM-change check (not verified that Swiss providers offer it). |
| SMS interception (signalling networks, fake base stations, malware) | NIST threat table: "The attacker intercepts an out-of-band secret by compromising the communication channel." and "An attacker who has convinced the mobile operator to redirect the victim's mobile phone to them receives an out-of-band secret sent via SMS." OWASP MFA cheat sheet names "SS7 interception, SIM-swap, and number-porting attacks". | Very low against one hotel room. | Short lifetime; single use. |
| Forwarded e-mail, shared mailboxes, a partner with the e-mail password | NIST: e-mail open to "Access using only a password". OWASP MFA: "Relies entirely on the security of the email account, which often lacks MFA." | Medium for business guests (assistants, travel agents, shared boxes). | No "It's me" by e-mail (fact 4). |
| Messages copied to other devices | Apple: SMS on the iPhone "can also appear on your Mac, iPad, and Apple Vision Pro" signed in "with the same Apple Account". | Low. A family iPad at home or an ex-partner's old device may still be signed in. | Accept; the short lifetime helps. Say so in the report. |
| Fake messages and look-alike domains | BACS: "Remember that it is easy to fake email and SMS senders"; fake senders can land in the same thread as real ones. Microsoft (13 Mar 2025): "In 2023, Storm-1865 targeted hotel guests using Booking.com with similar social engineering techniques and malware." | Medium as a general threat to guests. Our messages teach guests to expect hotel links. | The page never asks for a password, card, code or personal data, and the message says so. One fixed domain. No link shorteners. |
| Guests ignore links in unexpected texts | BACS: "Do not click on any links in the message." "Be wary of unsolicited text messages." | High for the "Not me" notice: the honest advice tells guests to ignore it. | The notice also gives a way without a link: "or call reception on the room phone". The morning report lists every key, so staff can ask at breakfast. |

## 5. Who can press the button?

This assumes the link goes only to the phone number the guest gave and confirmed at the desk
at check-in. "Stops" means the step stops this person from getting the long key.

| Person | Do they get the message? | Can they press? | Result |
|---|---|---|---|
| A stranger with only the room number | No, it goes to the guest's phone. | Only if the guest presses for them (confusion, a call). | Stops, apart from the guest's own mistake (section 4). |
| The person who made the booking (holds the booking e-mail) | No, if the desk records the guest's own number and never copies the booking contact. Yes, if the desk copies it. | If they get it, yes. | Stops, but only if the check-in contact is the guest's own. This is the 7.6% attacker in our simulation. |
| A colleague on the same booking, in another room | No, if each room has its own guest's number. Yes, if the group leader's number is on every room. | If they get it, yes. | Stops only with one contact per room. |
| A partner or family member in the same room | Not to their phone. | Yes, if they hold the guest's unlocked phone or know its code. Many couples do. | Does not stop. If they are registered in the room, they may have a right to the key anyway: a product decision. |
| An ex-partner who knows the phone's code | Only if they hold the phone, share the e-mail, or have a device that still gets the guest's messages. | Yes, in those cases. | Stops if they hold none of these. Does not stop if they do. |
| A thief with the phone | Yes, the phone rings. | Locked phone: not without the unlock. But the link may be readable on the lock screen and typed on another device within the time limit. No lock: yes. | Stops for most locked phones; does not stop for phones with no lock (28% in the 2016 US survey). |

**A case to watch.** The short key opens the room, and the guest's phone may be in that room.
An impostor who got the short key may find the phone there. If it has no lock, the impostor
presses "It's me" and gets the long key. Today's LIMITED key (until 07:00) has the same weakness
in another form. The short window and "Not me" until check-out limit it; they do not remove it.

## 6. Precedents: "confirm on your own phone that it was you"

| Where | What the screen shows | What it teaches us |
|---|---|---|
| Card payments, 3-D Secure (PostFinance, Switzerland) | A push from the bank's app: check "retailer name, amount and purchase date", then "validate the payment by means of face or fingerprint recognition". To stop it: "abort the transaction by rejecting the push notification or not entering the SMS code." | Context first (who, how much, when). Doing nothing means no. The approval itself asks for the unlock. Time limit: not stated on the page. UniCredit and Bitpanda pages that state 5 and 10 minutes refused our fetch (not verified). |
| Google sign-in prompts | "info about the device, location, and time of the sign-in attempt"; a "No, don't allow" button; sometimes "match a number shown on your computer screen with one on your phone screen". | Where and when, and a clear way to say no. |
| Microsoft Authenticator | Number matching for every push: "they see a number. They need to enter that number into the app to complete the approval." With additional context: "the name of the application that requests the approval and the location based on the IP address from where the sign-in originated." | The big vendors moved away from approve-only. Our page should at least show where and when. |
| Apple Account sign-in | "a map of the approximate location of the sign-in attempt", "based on the new device's IP address"; "Choose Allow to receive your verification code." | Place shown as a map. Even Apple then asks for a code typed on the new device. |
| OWASP, change of e-mail address | A "notification-only email message to the current address, alerting the user to the impending change and providing a link to report unexpected activity." | The model for the "Not me" notice after every key. |
| Hotels sending links to guests' phones (Mews) | Mews (16 Oct 2023) sends an SMS before arrival "with a direct link to the check-in portal". | Guests already receive hotel links by SMS. The channel is normal; it is also abused (Storm-1865, section 4). |

What Hemy's page should show, following these: the hotel name; "Lobby robot"; the date and
time of the request; the room number (only on the page, not in the SMS); how long the short
key runs; what each button does; "Hotel staff will never ask you to press It's me. This page
never asks for a password, card or code."

---

## What the design must do

1. Change nothing on a page load. Act only on a POST from one of the two buttons.
2. Send "It's me" only by SMS, to a number the desk checked at check-in. Never accept a number at the robot.
3. Make the token random (128 bits or more), single use, bound to one session, room, stay and key; keep it after `#`; store only its hash.
4. Let the link expire after 10 minutes, or write down why 15 and test it.
5. Send at most one "It's me" message per room per night; a second unsure result goes to the night manager.
6. Show where, when and what on the page; keep room number and name out of the SMS text.
7. Say in the message that staff never ask anyone to press "It's me", and that the page asks for no data.
8. Keep "Not me" working until check-out, for the approval and for the notice after every key (F14).
9. Give the "Not me" notice a way without a link (the room phone or reception), and list every key in the morning report.
10. Fall back to today's key until 07:00 when there is no checked number or no way to send.
11. Send headers: `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `Content-Security-Policy: frame-ancestors 'none'`; no third-party resources; HTTPS on one fixed domain.
12. Say in the report that "It's me" is a confirmation by the guest, not a NIST out-of-band authenticator, and why.

## What the design must never do

1. Approve, block or extend a key on a GET, HEAD or page load.
2. Send "It's me" to the booking contact, or to any address the person at the robot types or picks.
3. Send "It's me" by e-mail.
4. Show a code that the person at the robot types (the lock-screen problem, and the captain's rules).
5. Send more than one "It's me" message per room per night, or resend on request.
6. Ask on the page for a password, card number, code or personal data.
7. Put the room number or guest name in the SMS text.
8. Log full links or tokens.
9. Treat "no answer" as "yes".

## What stays unverified

- Default lock-screen previews on iPhones with Touch ID, and on Android before version 16.
- Whether a tap on a message notification asks for the unlock on common Android phones (Samsung, Pixel, Xiaomi).
- Whether links in SMS from an unknown sender can be tapped on iPhone without replying (reported by BACS indirectly; no Apple page opened).
- Whether mail scanners run scripts, send HEAD, or ever press buttons or submit forms.
- Whether Google fetches the page for Google Messages previews, and the default of that setting.
- Proofpoint and Mimecast pre-delivery behaviour (only a university page and search results).
- A current (2020s) and Swiss share of phones without a screen lock.
- How long a guest needs to fetch the phone from the room (decides 10 or 15 minutes). Only the desk test can tell.
- Whether Swiss SMS providers offer a recent-SIM-change check.
- How many guests would press "It's me" by mistake when woken at night.
- Time limits of payment approvals at Swiss banks.

---

## Sources (all opened 4 Dec 2026)

Standards and official guidance
- RFC 9110, HTTP Semantics, sections 4.2.5, 7.1, 9.2.1, 10.1.3, 17.11: https://www.rfc-editor.org/rfc/rfc9110.txt
- NIST SP 800-63B-4, web edition (page last modified 26 Aug 2025), sections 3.1.3 to 3.1.3.3 and threat tables: https://pages.nist.gov/800-63-4/sp800-63b.html
- OWASP ASVS 5.0.0 (May 2025), files at tag v5.0.0: https://github.com/OWASP/ASVS/tree/v5.0.0/5.0/en (V3 3.4.5, 3.4.6, 3.5.3; V6 6.3.6, 6.3.7, 6.5.1, 6.5.3 to 6.5.5, 6.6.1 to 6.6.4; V14 14.2.1, 14.3.2; V16 16.2.5)
- OWASP Forgot Password Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html
- OWASP Multifactor Authentication Cheat Sheet: https://raw.githubusercontent.com/OWASP/CheatSheetSeries/master/cheatsheets/Multifactor_Authentication_Cheat_Sheet.md
- OWASP Authentication Cheat Sheet (changing a registered e-mail address): https://raw.githubusercontent.com/OWASP/CheatSheetSeries/master/cheatsheets/Authentication_Cheat_Sheet.md
- CISA, Implementing Number Matching in MFA Applications, Oct 2022: https://www.cisa.gov/sites/default/files/publications/fact-sheet-implement-number-matching-in-mfa-applications-508c.pdf
- FBI IC3, PSA I-020822-PSA, 8 Feb 2022: https://www.ic3.gov/PSA/2022/PSA220208
- BACS (Swiss federal cyber security office), Phishing: https://www.bacs.admin.ch/en/phishing-en
- BACS, Week 34 2025, published 26 Aug 2025: https://www.bacs.admin.ch/en/25w34-en

Mail and messaging
- Microsoft, Safe Links overview (updated 29 Oct 2026): https://learn.microsoft.com/en-us/defender-office-365/safe-links-about
- Microsoft Tech Community forum thread, July 2023 (user reports, not Microsoft): https://techcommunity.microsoft.com/discussions/microsoftdefenderforoffice365/possible-major-problem-with-ms-defender-scanningclicking-links/3874918
- University of Hawaii IT, Proofpoint URL Defense (secondary): https://hawaii.edu/askus/1889
- Palo Alto Networks, WildFire email link analysis: https://docs.paloaltonetworks.com/advanced-wildfire/administration/advanced-wildfire-overview/advanced-wildfire-concepts/email-link-analysis
- Supabase, email templates (link prefetching): https://supabase.com/docs/guides/auth/auth-email-templates
- Descope, email scanner protection: https://docs.descope.com/flows/use-cases/email-scanner
- Mysk, Link Previews, 25 Oct 2020: https://mysk.blog/2020/10/25/link-previews/
- Google Messages help, automatic previews: https://support.google.com/messages/answer/9327749?hl=en
- Apple, Forward text messages from your iPhone to other devices: https://support.apple.com/en-us/102545
- Apple, View conversations from unknown senders in Messages: https://support.apple.com/en-us/125068

Phones
- Apple developer docs, UNNotificationActionOptions .foreground and .authenticationRequired: https://developer.apple.com/documentation/usernotifications/unnotificationactionoptions
- Android reference, Notification.Action.Builder.setAuthenticationRequired: https://developer.android.com/reference/android/app/Notification.Action.Builder
- Apple, Use notifications on your iPhone or iPad: https://support.apple.com/108781
- Apple, iPhone User Guide, Access features from the Lock Screen: https://support.apple.com/guide/iphone/access-features-from-the-lock-screen-iphcd5c65ccf/ios
- Apple, About Face ID advanced technology: https://support.apple.com/en-us/102381
- MacRumors, How to disable notification previews, 15 June 2020 (secondary): https://www.macrumors.com/how-to/disable-notification-previews-iphone-ipad/
- Google Android help, lock screen notifications: https://support.google.com/android/answer/9079661?hl=en
- Google, What's new in Android security and privacy in 2025, 13 May 2025: https://blog.google/security/whats-new-in-android-security-privacy-2025/
- Pew Research Center, 15 Mar 2017: https://www.pewresearch.org/short-reads/2017/03/15/many-smartphone-owners-dont-take-steps-to-secure-their-devices/
- Pew Research Center, Americans and Cybersecurity, ch. 2, 26 Jan 2017: https://www.pewresearch.org/internet/2017/01/26/2-password-management-and-mobile-security/
- Google, Android Security 2017 Year in Review (PDF, March 2018): https://source.android.com/security/reports/Google_Android_Security_2017_Report_Final.pdf

Attacks and precedents
- Uber, Security update, 16 Sept 2022: https://www.uber.com/newsroom/security-update/
- Microsoft Security blog, Storm-1865 Booking.com campaign, 13 Mar 2025: https://www.microsoft.com/en-us/security/blog/2025/03/13/phishing-campaign-impersonates-booking-com-delivers-a-suite-of-credential-stealing-malware/
- PostFinance, 3-D Secure: https://www.postfinance.ch/en/support/login-settings/login-security/3-d-secure.html
- Google Account help, Sign in with Google prompts: https://support.google.com/accounts/answer/7026266?hl=en
- Microsoft Entra, number matching: https://learn.microsoft.com/en-us/entra/identity/authentication/how-to-mfa-number-match
- Microsoft Entra, additional context: https://learn.microsoft.com/en-us/entra/identity/authentication/how-to-mfa-additional-context
- Apple, verification code and two-factor sign-in: https://support.apple.com/en-us/102606
- Mews blog, SMS guest messaging, 16 Oct 2023: https://mews.com/en/blog/sms-guest-messaging-with-mews

Pages that refused our fetch (nothing from them is used as fact): Android Authority on Android 16
lock-screen OTP redaction (403), Bitpanda 3DS help (403), UniCredit CZ 3D Secure (403), Mimecast
URL Pre-Delivery Action (403), Apple Newsroom Oct 2025 scam protections (404).
