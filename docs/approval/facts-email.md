# Approval link by e-mail: the facts

Status: facts for the e-mail version of the approval step. Research from 23:24, written 23:36 to 23:40 CET on Fri 4 Dec 2026, by a Claude Code subagent. Documents only: no code, no server, no tunnel and no e-mail was touched or sent.

Why this file exists. At about 23:20 the captain ruled: "no, lets do an email. email we can do for free from my email. for phone we have to pay for sms". So the link goes by e-mail, really sent, through the captain's own mailbox over SMTP. This file gives the facts for that version. It does not argue for SMS. Where e-mail is weaker, it says so in plain words and says what the design does about it.

It does not repeat the two older fact files. `facts-security.md` already covers: link scanners in general (Safe Links, Proofpoint, the forum case), the POST-only rule (RFC 9110, ASVS 3.5.3), token rules, NIST and ASVS lifetimes, lock screens for SMS. `facts-channel-law.md` already covers: the hotel's own mail server (SPF or DKIM, reverse DNS, TLS), greylisting (RFC 6647) and Postfix retry times, FADP, UWG, the event rules and Helbling's words, all written for "phone number or e-mail".

How to read it. "Opened" means the page or file was read for this note on 4 Dec 2026. Quotes are literal. "Not verified" means exactly that. "Our reasoning" marks what no source says. Every e-mail address in this file is a placeholder (`guest@example.org`, `hotel@example.org`). No real address, name or password is written here.

---

## 0. Answer first

1. **Gmail still lets a personal account send over SMTP with an app password, free.** It needs 2-Step Verification on the account. Server `smtp.gmail.com`, port 465 (TLS from the start) or 587 (STARTTLS). Personal accounts may send to at most 500 recipients a day. Google itself says app passwords "aren't recommended". Python's standard library (`smtplib`, `ssl`, `email.message`) is enough. No new dependency.
2. **The demo mail will come from the captain's own address.** Gmail keeps the authenticated address in the From line unless another address is a verified alias (developer reports; Google does not say it in these words). The display name can say "Hotel Apertus Basel", but the address stays his. On screen and in the video his real address shows. Every sent mail, with its live link, also stays in his Sent folder (Google: "Sent messages are automatically copied to the Gmail/Sent folder if your email client uses SMTP").
3. **Delivery time is not under our control, and the phone may not even look.** Gmail to Gmail is usually fast, but no source gives a number. Greylisting at a receiving server can hold a first mail from 1 minute up to 30 minutes or more (RFC 6647). And on an iPhone, Apple's Mail app checks a Gmail account by "Fetch", not "Push" (Apple: "If Push isn't available as a setting, your account will default to Fetch"; that Gmail has no Push there is from user reports, not Apple). With the default setting it fetches in the background "only when your device is charging and connected to Wi-Fi". **So delivery can eat anything from a few seconds to the whole 15 minutes.** The design already fails closed: no press in time means the key stops and the night manager is alerted.
4. **Machines open e-mail links more than SMS links.** New beyond facts-security: Outlook.com rewrites links for Microsoft 365 Family and Personal subscribers too, on by default. Apple Mail Privacy Protection downloads "remote content" on arrival, "regardless of whether you engage with the email", but Apple's page names only remote content, not links. Gmail scans messages and images; Google Workspace can follow short links. **No vendor page we opened says that a scanner submits a form (POST) or presses a button. No page says it never does.** So the rule stays: opening changes nothing; only a button press acts. The 3-second form-time check, listed as "later" in the spec, matters more with e-mail.
5. **The standards treat e-mail exactly as the lead told the captain, but for an authenticator only.** NIST SP 800-63B-4: "Email SHALL NOT be used for out-of-band authentication". ASVS 5.0, 6.3.6: "Verify that email is not used as either a single-factor or multi-factor authentication mechanism" (this one is a Level 3 requirement, the highest level). **The same standards accept e-mail for notices.** NIST lists "Email address" as a notification address for account events. OWASP's model for a "report it" link is a "notification-only email message ... providing a link to report unexpected activity". NIST says confirmation codes sent to check an e-mail address "are not authentication processes". The spec already says "It's me" is not an authenticator but a confirmation by the guest. That stays true by e-mail. What gets weaker is who else can press it (section 8).
6. **For the demo, a phone reaches the laptop page in one of four ways.** A cloudflared quick tunnel: one command, no account, a new random `trycloudflare.com` name at every start, "for testing and development", and that domain is known to be abused by attackers. Tailscale Funnel: already allowed on this laptop's node (checked 23:2x, ports 443, 8443, 10000), a stable `*.ts.net` name, but the name is public in certificate logs. Tailscale Serve (tailnet only) or `adb reverse` over USB: no public address at all, so no scanner can reach the link. Same Wi-Fi: means binding the server to the venue network, against the project's hardening rules. **None of the public options publishes only one path by itself.** A 26-line Python filter in front does it (tested on scratch ports, section 5.5).
7. **Gmail is a foreign closed service.** The Main Jury criterion is "no dependency on foreign closed services". So the pitch must say: the demo sends through a personal Gmail account only because it costs nothing tonight; a hotel sends through its own mail server.

---

## 1. Sending through a personal mailbox over SMTP

### 1.1 Gmail, personal account, as of December 2026

| Question | What the source says | Source |
|---|---|---|
| Is an app password still offered? | Yes. "An app password is a 16-digit passcode that gives a less secure app or device permission to access your Google Account." Created at `https://myaccount.google.com/apppasswords`. | Google Account Help 185833 (opened) |
| What does it need? | "To create an app password, you need 2-Step Verification on your Google Account." "App passwords can only be used with accounts that have 2-Step Verification turned on." | same |
| When is the option missing? | "Your Google Account has 2-Step Verification set up only for security keys." "You're logged into a work, school, or another organization account." "Your Google Account has Advanced Protection." | same |
| Does Google recommend it? | No. "App passwords aren't recommended and are unnecessary in most cases." The page does not say they are being removed. | same; Gmail Help 7126229 says the same |
| When does it stop working? | "To help protect your account, we revoke your app passwords when you change your Google Account password." It can be removed at any time on the same page ("Remove"). | Google Account Help 185833 |
| What does it give access to? | "App passwords are a way to let the blocked app or device access your Google Account." The page does not limit it to sending. Our reading: whoever holds it can at least send and read mail as the captain (SMTP and IMAP). Treat it like the account password. | same |
| Host, ports, TLS | Google's Workspace page: "The fully qualified domain name of the SMTP service is smtp.gmail.com." Ports "25, 465, or 587"; port 465 for SSL, port 587 for TLS (STARTTLS). "This option requires you to authenticate with your Gmail or Google Workspace account and password". | Google Workspace knowledge page "Send email from a printer, scanner, or app" (opened; the old `support.google.com/a/answer/176600` redirects there). Written for Workspace; we found no separate page for personal accounts. |
| What the server offers (checked by us) | At 23:33 a TLS connection to `smtp.gmail.com` on 465 and on 587 (STARTTLS) answered within 0.11 to 0.32 s, TLS 1.3, AUTH `LOGIN PLAIN XOAUTH2 PLAIN-CLIENTTOKEN OAUTHBEARER XOAUTH`, `LIMITS MAILMAX=1000 RCPTMAX=100`, SMTPUTF8. No login, nothing sent (`EHLO` then `QUIT`). Script: `/tmp/claude-1000/s/965696757333/scratchpad/email-facts/smtp_probe.py`. | our measurement |
| Daily limit, personal account | The sending-limit error comes if you "send an email to a total of more than 500 recipients in a single email", or send more than 500 e-mails in a day. After it, "you should be able to send emails again within 1 to 24 hours." | Gmail Help 22839 (opened) |
| Daily limit through the SMTP server | "The sending limit is 2,000 messages per day." This sentence is on the Workspace page; whether it also applies to a personal account is not stated (not verified). Plan with 500. | Workspace page above |
| Per-minute limit | Not documented on any page we opened (not verified). | |
| Automated sending from a personal box | No Google page we opened says what happens when a personal account suddenly sends automated mail. The Gmail Program Policies forbid spam and "unsolicited commercial email", and say Google may disable accounts that break them (search-result text of the policy page; not opened in full). A few dozen one-line security mails to team addresses is far from bulk. Risk we cannot rule out: a "verify it's you" check or a temporary block on the first night (not verified). | Gmail Program Policies (via search results) |
| Can the From name be set? | The display name is free text in the From header. Google's alias page: "Enter your name and the address you want to send from." For an address other than the account's own, the address must be confirmed first. That Gmail's SMTP server replaces an unconfirmed From address with the account's own address is said by developer and vendor pages (Atlassian knowledge base, 4D tech tip), not by Google in these words (not verified at Google). Whether Gmail keeps a display name such as "Hotel Apertus Basel" unchanged: not verified; test it in the rehearsal. | Gmail Help 22370 (opened); search results |
| A coming change | Google's alias page: from January 2027, Gmail "will no longer support the "Send as" feature for third-party addresses such as @yahoo.com or @outlook.com". Not relevant if the captain sends from his Gmail address itself. | Gmail Help 22370 |
| Copies of sent mail | "Sent messages are automatically copied to the Gmail/Sent folder if your email client uses SMTP." So every link Hemy sends stays readable in the captain's Sent folder. | Gmail Help 78892 (opened) |
| Authentication of the mail | gmail.com publishes `v=spf1 redirect=_spf.google.com` and `v=DMARC1; p=none; sp=quarantine; ...` (looked up at 23:31 over DNS-over-HTTPS). Mail sent through Google's own servers should pass SPF and DKIM for gmail.com; check it in the rehearsal with Gmail's "Show original". `p=none` means gmail.com asks receivers to take no action on mail that fails, so a forger can put a gmail.com address in From and some receivers will still deliver it. | our lookup |

If the captain's mailbox is not Gmail. Outlook.com (Microsoft personal accounts): "Basic Authentication no longer available to access any Outlook account" since 16 Sep 2024 (Microsoft support, "Modern Authentication Methods now needed...", opened). User reports say that this includes app passwords for SMTP (not verified at Microsoft). So an Outlook.com box would need OAuth2, which the standard library does not do by itself. Other providers: not researched.

What this means for the demo (our reasoning):
- **Make or use a separate free Gmail account for the demo** if the captain does not want his own address on screen, in the video, in his Sent folder, and tied to an app password on a laptop at a hackathon. It costs nothing. It needs 2-Step Verification. Account creation may ask for a phone number (not verified).
- The app password goes only into `state/settings.env`. `state/` is ignored by git (checked at 23:3x: `.gitignore` line 30, `state/`, matches `state/settings.env`). Never on a command line (shell history, process list), never in a log, never in a test.
- Remove the app password on Google's page after the event. Delete the demo's sent mails from the Sent folder after the pitch, since each carries a link (for "Not me" a link stays live until check-out in the design).
- Keep the per-room and per-night limits of the spec. With 500 a day, a whole hotel night stays far below the cap, but a loop bug could hit it in minutes. A hard cap in code (for example 50 mails per hotel night) is our suggestion; a refused send must count as a failed send (spec 11.1), never as silent success.

### 1.2 A hotel's own mail server (in general terms)

- What a receiver checks is already in facts-channel-law 1.2.1: SPF or DKIM, valid forward and reverse DNS (PTR), TLS (Google's sender guidelines).
- Google's guidelines apply to every sender, not only bulk senders: "Starting in 2024, email senders must meet the requirements described here to send email to Gmail personal accounts." Spam rate: "below 0.3%"; recommended "below 0.10%". Content: "Web links in the message body should be visible and easy to understand." "Sender information should be clear and visible." "Don't impersonate other domains or senders without permission." (Google, Email sender guidelines 81126, opened.)
- Submission ports. RFC 8314: "clients and servers SHOULD implement both STARTTLS on port 587 and Implicit TLS on port 465", and "there is no significant difference between the security properties of STARTTLS on port 587 and Implicit TLS on port 465 if the implementations are correct and if both the client and the server are configured to require successful negotiation of TLS prior to Message Submission." Hemy talks to the hotel's server the same way it talks to Gmail: only host, port, user and password change.
- A hotel domain can publish DMARC with `p=reject`. Then receivers that apply DMARC refuse mail that pretends to come from that domain. This does **not** stop a fake sender that only borrows the hotel's **name**: RFC 7489, 12.4: "it is possible for the email address in that field to be an arbitrary address or domain name, while containing a well-known name (a person, brand, role, etc.) in the display name", and "display name attacks are out of scope for DMARC". This is exactly why a hotel name with a gmail.com address looks like phishing: it is the pattern RFC 7489 describes.
- A new, unknown server is the one most likely to be greylisted (RFC 6647 below). A hotel's server that sends a few mails a day builds little reputation (our reasoning; no source measures it).
- Do not keep sent copies of approval mails on the hotel's server (our reasoning: they carry live links). Postfix keeps none by default; a mail client or a PMS might.

### 1.3 Is Python's standard library enough?

Yes (Python docs, opened; checked on the project's Python 3.12.14 at 23:32).
- `smtplib.SMTP_SSL(host='', port=0, local_hostname=None, *, [timeout, ]context=None, source_address=None)` for port 465; `SMTP(...).starttls(*, context=None)` for 587. `ssl.create_default_context()` checks the certificate and the host name.
- Timeout: "The optional timeout parameter specifies a timeout in seconds for blocking operations like the connection attempt ... If the timeout expires, TimeoutError is raised." Set it below the spec's 5-second limit (for example 4 s), so the thread itself ends and does not linger after `asyncio.wait_for` gives up (the spec's 11.1 already notes that `wait_for` "stops only the waiting, not the thread").
- `send_message(msg)` takes an `email.message.EmailMessage` and fills sender and recipients from its headers.
- The docs say nothing about thread safety. Our rule: one new SMTP connection per message, opened and closed inside the thread; never share one `SMTP` object between threads.
- A test build of the message with umlauts and a dash in the display name and the subject gave correct encoded headers (`=?utf-8?...?=`) and a quoted-printable body (`/tmp/claude-1000/s/965696757333/scratchpad/email-facts/build_msg.py`; nothing sent). A long link line is split with a soft line break ("=" at the end); mail programs join it again when they show it.
- Useful header: `Auto-Submitted: auto-generated`. RFC 3834: "Automatic responses SHOULD NOT be issued in response to any message which contains an Auto-Submitted header field ... where that field has any value other than "no"". So a guest's out-of-office reply should not come back to the captain's box.
- So: no new package in `requirements.txt`. FastAPI and the rest stay as they are.

---

## 2. Will the mail arrive, and where?

### 2.1 What pushes a short mail with one link into spam or a warning

Gmail's own filter is not public. What we can cite:

| Signal | What the source says | For Hemy |
|---|---|---|
| Link visible and clear | Google: "Web links in the message body should be visible and easy to understand." "Don't use HTML and CSS to hide content in your messages." | Plain text. The address itself is the link. No "click here" text over another address. |
| HTML only, or HTML and text that differ | SpamAssassin (open-source filter, rules opened on GitHub): `MIME_HTML_ONLY` "Message only has text/html MIME parts"; `MPART_ALT_DIFF` "HTML and text parts are different" (score 2.246 in one of its four score sets). | Send `text/plain` only. One big HTML button is not needed: the button is on the page. |
| Link to a bare IP address | SpamAssassin: `NORMAL_HTTP_TO_IP` "URI host has a public dotted-decimal IPv4 address"; `NUMERIC_HTTP_ADDR` "Uses a numeric IP address in URL". Scores are small in the default sets. | Never a link like `http://10.175.10.x:8000/...`. It also looks like phishing to a person. |
| Link shorteners | SpamAssassin ships a list of 248 shortener domains (`25_url_shortener.cf`) and a rule for chained shorteners. Google's Workspace phishing setting "Identify links behind shortened URLs" exists to "Allow discovery of harmful links hidden behind shortened URLs". Google's App Engine bulk-mail page advises against shorteners (search result, not opened). | No shortener (already a rule in the spec, 6.1). |
| Reputation of the link's host | `trycloudflare.com`: Proofpoint (Aug 2024): "Each use of TryCloudflare Tunnels will generate a random subdomain on trycloudflare[.]com", and attackers like it because it allows "a one-time tunnel without creating an account". Cofense (25 Mar 2026): "the free TryCloudflare's quick tunnels have become a significant infection vector for malware campaigns"; such hosts "often slip past network defenses" because they are "seen as 'trusted'". Whether Gmail, Outlook or Defender mark `trycloudflare.com` links today: not verified. `ts.net`: no abuse report found; not verified either way. | A quick-tunnel link is the kind of link security teams are told to watch. For a demo it will probably arrive; a test send in the rehearsal is the only proof. For a hotel: its own domain. |
| Sender with a known brand name but a free-mail address | RFC 7489, 12.4 (above): the display-name attack. | Demo only. Say so. |
| Empty or near-empty mail | Gmail Help 1366858 lists "Messages content is empty" as a warning reason. | A short text with the hotel's name, the time and the night number, not only a link. |
| Spam reports | Google: frequent spam reports harm the sender (sender guidelines). | The guest is told at check-in that this one mail can come (facts-channel-law 3.3). |

### 2.2 How long until it is on the phone

Three delays add up. Only the first is the sender's.
1. **Sending.** Hemy to `smtp.gmail.com`: the handshake took 0.1 to 0.3 s from the venue (section 1.1). A full send with login: not measured.
2. **Between servers.** Gmail to Gmail stays inside Google. To another provider it goes over SMTP. No source we opened gives typical times between large providers (not verified; measure it). Greylisting is the known big delay. RFC 6647: a server can refuse a first attempt until it has "reached some required minimum age (such as 30 minutes since the initial connection attempt)"; the accepted retry range "SHOULD be from one minute to 24 hours"; "Some popular MTAs do not retry failed delivery attempts for an hour or more". The same RFC asks greylisting servers to let large providers through: "highly visible online entities such as email service providers that will be certain to retry; thus, those that are known SHOULD be allowed to bypass the filter." So mail **from Gmail** is the case most likely to be let through at once, and mail from a **new hotel server** the case most likely to wait (our reading of RFC 6647; nothing measured).
3. **The phone fetching it.** Apple, "If you can't receive email on your iPhone or iPad" (opened): "Fetch New Data settings are based on what's provided by your email service." "If Push isn't available as a setting, your account will default to Fetch." Since iOS 11 the default is Automatically, and then "Your device will fetch new data in the background only when your device is charging and connected to Wi-Fi." User reports (Apple community, 9to5Mac 2017; not Apple or Google) say that a Gmail account in Apple's Mail app has Fetch only, at best every 15 minutes; the Gmail app itself gets push. Android: not researched (not verified).

**What share of the 15 minutes this can eat:** from almost nothing (Gmail to a phone with the Gmail app, Wi-Fi on) to **all of it** (greylisting on the receiving side, or Apple Mail on Fetch while the phone is not charging). No number is measured. The design already fails closed on a late mail: the key stops after 15 minutes and the night manager is alerted, so a slow mail never gives an impostor more time. It does make the genuine guest's lapse (spec 2.1: about 3.7 per 100 sessions with SMS assumptions) more likely by e-mail, by an amount nobody has measured.

What helps (our reasoning):
- In the rehearsal: send three test mails from the demo account to the demo inbox on the demo phone and note sent time, arrival time (in "Show original") and notification time. Write the numbers down; quote nothing else.
- In a real hotel: the check-in test mail (spec 5.2, written for SMS) shows at the desk whether the guest's phone gets the mail **as a notification** within a minute, without the guest opening the app. If not, the desk knows the step will probably lapse for this guest. This adds no step at the robot.
- Do not raise the window to wait for delivery. A longer window gives an impostor more time (spec section 4).

---

## 3. What opens a link in an e-mail before a person does

Beyond facts-security section 1:

| Product | What the source says | Opened? |
|---|---|---|
| Microsoft Defender for Office 365 (work mail) | "As long as Safe Links protection is turned on, URLs are scanned prior to message delivery, regardless of whether the URLs are rewritten or not." "URLs that don't have a valid reputation are detonated asynchronously in the background." "Wait for URL scanning to complete before delivering the message ... Messages that contain URLs are held until scanning is finished. ... This value is the recommended value." The page (updated 29 Oct 2026) does not say whether detonation runs scripts or submits forms. | Microsoft Learn, opened |
| Outlook.com for Microsoft 365 Family or Personal subscribers | "Outlook.com checks whether the links are related to phishing scams or are likely to download viruses or malware". Links "might appear longer than usual, and include text such as "na01.safelinks.protection.outlook.com."" On by default; the subscriber can turn it off. "Third-party email accounts such as Gmail and Yahoo Mail are not covered by the advanced security features." When the checks run (on delivery or on click): not stated. | Microsoft support 882d2243, opened |
| Outlook.com, free accounts | "All Outlook.com users benefit from spam and malware filtering." Link rewriting is described only for subscribers. | same |
| Gmail, personal | "Gmail scans every message for suspicious content." "Google scans images for signs of suspicious content before you receive them." Whether Gmail fetches the pages behind links in a personal account: not stated (not verified). | Gmail Help 145919, opened |
| Gmail, Google Workspace (work mail) | Admin settings "Identify links behind shortened URLs" and "Scan linked images" ("Allow scanning of images referenced by links to find hidden malicious content"). Following a short link means fetching it (our reading). Defaults: not stated on the page. | Workspace knowledge page "Advanced phishing and malware protection", opened |
| Apple Mail, Mail Privacy Protection | "Protect Mail Activity downloads remote content in the background by default", "regardless of whether you engage with the email", through "two separate relays". The page names only "remote content" (images and the like), not links. Whether link targets are fetched: not stated (not verified). | Apple privacy page, opened |
| Mimecast (work mail) | An Auth0 community post (search result) says Mimecast "tests all the links in an email". Not opened; not verified. | |
| Magic-link vendors | Stytch: "Most security scanners will inspect and click on any links present in emails". It does not say whether they run scripts or submit forms. | Stytch docs, opened |

Does any of them submit a form (POST) or run the page's script? **No source we opened says so, and none says they never do.** Microsoft's "detonated" and Proofpoint's "remote sandbox" suggest a browser, perhaps with scripts. The only report of automatic "approvals" is the July 2023 forum case in facts-security, where the actions were plain **links**, not forms. Descope: scanners "typically won't interact" with a button.

What this means for a page that acts only on a button press (our reasoning):
- A plain GET (or HEAD, or a preview, or a sandbox load) changes nothing. This is already the spec (6.3, `test_page_load_changes_nothing`).
- Our page has no script at all (spec 6.3). A scanner that runs scripts finds nothing to run.
- A sandbox browser that clicked every button would hit "Not me" first, since it comes first (spec 6.6). That blocks the key and calls the night manager: the safe side.
- The `Origin` check (spec 6.3) does **not** stop a sandbox browser: it loads the page from our own address, so its POST carries our own origin.
- So with e-mail, two items from the spec's "later" list become worth building: the **3-second form time** (a press within 3 s of the page load counts as no press), and a **second "Are you sure?" step for "It's me" only** (two POSTs in a row). Neither needs the guest to type or remember anything.
- Work mailboxes are where the scanners are, and the guest may give a work address. The desk cannot tell. The page and the limits above are the answer, not a ban.

---

## 4. The locked phone and the mail notification

- iPhone. Apple, iPhone User Guide (opened): "Notification previews can include text from Messages, lines from Mail messages, and details about Calendar invitations." Settings > Notifications > Show Previews: "Always: Previews appear on the Lock Screen, even when iPhone is locked." "When Unlocked: Previews appear only after iPhone is unlocked." "Never: Previews never appear on the Lock Screen." The default: Face ID iPhones show previews only when unlocked (MacRumors 2020, in facts-security); Touch ID iPhones: not verified.
- What a mail notification shows when previews are on: the sender's display name, the subject and the first lines (Apple: "lines from Mail messages"; how many lines, not verified). Android: Google's help page lists the options ("Don't show notifications", "Show sensitive content", "Sensitive notifications") but no default and no list of what counts as sensitive (opened; not verified).
- Can the link be opened from the lock screen? Tapping a notification opens the Mail or Gmail app, which on iPhone asks for the unlock first (Apple developer docs, in facts-security; our reasoning for Mail, not verified on a device). Android: depends on the app and the maker (facts-security).
- Difference from SMS (our reasoning): in an SMS the whole text, link included, is the preview. In a mail the preview is the subject and the first lines. If the link is at the end after three or four short lines, a lock screen will usually not show it. That is better than SMS.
- Different and worse than SMS: a mailbox is open on many devices at once. The guest's laptop at home, an old tablet, a partner's iPad, a work PC, an assistant with access. Each shows the mail and can open the link.
- For Hemy (our reasoning): the subject names the hotel and the question, never the room or the name. Example: "Hotel Apertus Basel: was it you at our lobby robot?". The body puts the link last, after the time and the night number.

---

## 5. Making a page on the laptop reachable from a phone, for the demo

Starting point (lead's check at 23:22): the servers bind to 127.0.0.1 only; the laptop is on the venue Wi-Fi (10.175.10.0/24) and on the captain's Tailscale network; cloudflared is installed, ngrok and caddy are not. Checked by us at 23:2x: cloudflared 2026.9.3, no `~/.cloudflared` folder; Tailscale 1.104.2; this node already has the `funnel` capability for ports 443, 8443 and 10000, MagicDNS is on and one certificate domain exists; no serve or funnel configuration is active ("No serve config"). Nothing was started.

### 5.1 cloudflared quick tunnel

Cloudflare docs, "Quick Tunnels" (opened; page modified 3 Dec 2026):
- Command: `cloudflared tunnel --url http://localhost:8080` (or `cf tunnels quick-start http://localhost:8080`). Point it at the filter of 5.5, never at the Hemy server itself.
- Address: a "`trycloudflare.com` URL printed in the terminal". "The hostname changes each time you create a Quick Tunnel." The format and length of the name are not documented (not verified).
- "You do not need a Cloudflare account or domain."
- Limits: "Each Quick Tunnel supports up to 200 in-flight requests"; "Quick Tunnels do not support Server-Sent Events (SSE)"; "Quick Tunnels have no uptime guarantee."
- Use: "Quick Tunnels are for testing and development." For production, a regular (named) tunnel.
- Access option: `--allowed-mail` makes visitors enter an allowed address and a one-time PIN (cloudflared 2026.9.2 or later). Useless here: the guest would have to type a PIN.
- One path only? A quick tunnel takes no configuration: "Quick tunnels do not need a configuration file." Path rules (`ingress` with `path:` and a final `http_status:404`) exist only for named, locally managed tunnels, which need a Cloudflare account and a domain (Cloudflare docs, configuration file, opened). So: no, by itself it publishes everything behind the given port.
- Consequences (our reasoning): the base URL changes at every start, so `HEMY_APPROVAL_BASE_URL` must be set after the tunnel is up and before the first mail, and a restart of the tunnel kills every link already sent. The spec's 40-character limit for the base URL was for SMS length; with e-mail it can go, or the quick-tunnel address may not fit (length not verified). The link's host is the one attackers use (2.1).

### 5.2 Tailscale Funnel

Tailscale docs (opened; Funnel page "Last validated Jan 20, 2026"):
- Needs: "MagicDNS enabled for your tailnet", "HTTPS enabled and valid HTTPS certificates for your tailnet", "A funnel node attribute in your tailnet policy file". On this laptop all three seem present (checked above).
- Ports: "Funnel can only listen on ports `443`, `8443`, and `10000`."
- Address: "Funnel can only use DNS names in your tailnet's domain (`tailnet-name.ts.net`)", in the form `https://machine-name.tailnet-name.ts.net`. Stable across restarts (our reading: it is the machine's name).
- Command: `tailscale funnel [flags] <target>`, for example `tailscale funnel 3000`; `--bg` keeps it running; `tailscale funnel reset` clears it; adding `off` to the same command turns that one off.
- "Public DNS records can take up to 10 minutes to show up for your tailnet domain." Set it up well before the demo.
- "Funnel relay servers do not decrypt the traffic between public devices and your device." TLS ends on the laptop.
- "Tailscale Funnel is currently in beta." "Traffic sent over a Funnel is subject to non-configurable bandwidth limits."
- Privacy: enabling HTTPS means acknowledging "that your machine names and your tailnet DNS name will be published on a public ledger" (certificate transparency). The machine and tailnet names would also appear in every demo mail and on screen. Our advice: check that neither carries a real name; never write the address into the repository.
- One path only? `--set-path` "Appends the specified path to the base URL for accessing the underlying service". The docs give no example that publishes only a path, and do not say whether the prefix is stripped before the request reaches the target (not verified). Everything not mounted should answer 404 from Tailscale itself (our reading of the "mount point" wording; not verified). Safer: Funnel on the filter of 5.5, mounted at `/`.

### 5.3 Not public at all: Tailscale Serve, or USB

- `tailscale serve` shares "a local service securely within your Tailscale network". Only devices logged into the captain's tailnet can open it. If the demo phone has the Tailscale app on that tailnet, the link works on that phone and nowhere else (Tailscale docs, opened).
- `adb reverse tcp:PORT tcp:PORT` over USB (already used for the door phone, RUNBOOK): a link `http://127.0.0.1:PORT/a/...` in the mail opens on the USB-connected Android phone and reaches the laptop. On any other device it fails.
- What this buys (our reasoning): the mail is really sent and really arrives, but **no scanner, preview service or stranger can reach the page**, because the link points to a private address. It is the safest demo. It does not show that a guest on mobile data could reach the page; say so. A link to `127.0.0.1` or a private name may itself look odd to a spam filter (not verified; test).
- The spec cut "a real phone" because of a 7-day staff cookie for `/phone` (spec 12.2). The `/a/` page needs no staff token, so this objection does not apply to opening the link from a real phone (our reading of the spec).

### 5.4 Same Wi-Fi

- The server would have to listen on the laptop's venue address, not 127.0.0.1. Then everyone on the venue Wi-Fi can reach every route, staff routes included. The project's hardening notes forbid this (facts-channel-law 5).
- Client isolation, defined by Meraki (in facts-channel-law 1.2.5): it "prevents wireless clients from communicating with one another".
- Ten-second test, if ever needed (our method): on the laptop, `python3 -m http.server 8099 --bind <laptop-venue-ip> --directory "$(mktemp -d)"`; on the phone, on the same Wi-Fi, open `http://<laptop-venue-ip>:8099/`. A directory listing means no isolation; a timeout means isolation (or a firewall). Stop it at once. It exposes only an empty folder. Not run tonight.
- Even without isolation it is plain HTTP and only works inside the venue. Not recommended.

### 5.5 The smallest filter in front

None of the public options publishes only `/a/<token>` by itself. A filter of 26 lines of Python standard library (`http.server`, `http.client`, `re`) does it:
- listens on 127.0.0.1 only; the tunnel points at it;
- passes only `GET`, `HEAD` and `POST` on `^/a/[A-Za-z0-9_-]{22}$` to the Hemy demo server; every other path gets an empty 404; other methods get 501;
- reads at most 2000 bytes of a POST body (the spec's limit);
- passes only a few request headers (`Content-Type`, `Content-Length`, `Origin`, `User-Agent`, `Accept`, `Accept-Language`) and the `Host`, so the spec's `Origin` check still works;
- writes no access log (the token is in the path).

Tested at 23:35 on scratch ports 18931 and 18932 against a dummy server (never 8000, 8080 or 18080): `/a/<22 chars>` 200 for GET, HEAD and POST; `/a/short`, `/staff`, `/api/staff/report`, `/`, `/a/<token>/../../staff` and `/a/<token>%2F` 404; `DELETE` 501. A path with a leading `//` is folded to `/` by Python 3.12's `http.server` before the check. File: `/tmp/claude-1000/s/965696757333/scratchpad/email-facts/filter/path_filter.py` (a scratch sketch for the builder, not project code; it is not in `src`).

### 5.6 For a real hotel

The spec's 11.2 stays: the hotel's own domain behind its own reverse proxy, which passes only `GET`, `HEAD` and `POST` on `^/a/[A-Za-z0-9_-]{22}$`, with a rate limit and no path in its log. With e-mail, add a stable sender address on the hotel's own domain with SPF, DKIM and DMARC (1.2), and tell the guest at check-in which address the one mail comes from.

---

## 6. What the standards actually say about e-mail

### 6.1 NIST SP 800-63B-4 (opened: authenticators page and the single-page edition)

- 3.1.3.1: "Email SHALL NOT be used for out-of-band authentication because it may be vulnerable to: Access using only a password; Interception in transit or at intermediate mail servers; Rerouting attacks, such as those caused by Domain Name System (DNS) spoofing".
- Same section, the exception: "Confirmation codes that are sent to validate email addresses or are issued as recovery codes ... are not authentication processes and not affected by the above prohibition."
- The older reason, NIST FAQ B11 (opened): "NIST SP 800-63B does not allow the use of email as a channel for single or multi-factor authentication processes", because "methods that do not prove possession of a specific device, such as voice-over-IP (VOIP) or email, SHALL NOT be used for out-of-band authentication."
- E-mail is accepted for **notices**. 4.6, Account Notifications: some events "require the subscriber or someone designated by them to be independently notified". "Events that require notification SHALL cause a notification to be sent to the notification addresses". The listed types: "Postal address", "Email address", "Address (e.g., telephone number) to which a text message or voice message may be sent", "Reference to the subscriber in a push notification service". "CSPs SHALL support at least two notification addresses per subscriber account." Each notification must give clear instructions, with contact details, for someone who did not do it.
- E-mail is accepted for **recovery codes**, with a longer life than SMS: "Issued recovery codes SHALL be valid for at most: ... 10 minutes when sent via text message or voice; 24 hours when sent to an email address".
- The point on approve-only checks (in facts-security): an out-of-band check that just "requests approval on the secondary channel" is "no longer considered acceptable". That was already true for the SMS version.

### 6.2 OWASP ASVS 5.0 (V6, tag v5.0.0, opened)

- 6.3.6, **Level 3**: "Verify that email is not used as either a single-factor or multi-factor authentication mechanism."
- V6.6 intro: "Unsafe out-of-band authentication mechanisms such as e-mail and VOIP are not permitted. PSTN and SMS authentication are currently considered to be "restricted" authentication mechanisms by NIST".
- V6.3 intro: "at the time of release, NIST SP 800-63 considers email as not acceptable as an authentication mechanism" (pointing to the NIST FAQ above).
- 6.3.7, Level 3: "Verify that users are notified after updates to authentication details, such as credential resets or modification of the username or email address." (ASVS does not say by which channel.)
- ASVS has three levels. Level 3 is for the most sensitive applications; 6.3.6 does not apply at Levels 1 and 2 (our reading of the level column).

### 6.3 OWASP cheat sheets (opened)

- Multifactor Authentication cheat sheet, under "Something You Have": "Email verification requires that the user enters a code or clicks a link sent to their email address. There is some debate as to whether email constitutes a form of MFA, because if the user does not have MFA configured on their email account, it simply requires knowledge of the user's email password". Cons: "Relies entirely on the security of the email account, which often lacks MFA." "Email passwords are commonly the same as application passwords." "Provides no protection if the user's email is compromised first." "Email may be received by the same device the user is authenticating from." "Susceptible to phishing."
- Same sheet: "Notify the user through out-of-band channels (such as email or push notification) whenever an MFA factor is changed."
- Authentication cheat sheet, change of e-mail address: "A notification-only email message to the current address, alerting the user to the impending change and providing a link to report unexpected activity."
- Neither sheet uses the words "magic link".

### 6.4 What large providers do

- Google sends security alerts "by phone or email". On an unfamiliar sign-in, the alert offers "No, secure account" (Google Account Help 2590353, opened). That is a "Was it you? Not me" by e-mail.
- Microsoft Entra, "Email one-time passcode" for guest users: "they can request a temporary passcode, which is sent to their email address"; "One-time passcodes are valid for 30 minutes"; "User sessions expire after 24 hours". Microsoft calls it "a seamless fallback authentication method", used when nothing stronger is available, and it is on by default (Microsoft Learn, opened, updated 27 Mar 2026).
- "Magic link" is a vendor term (Stytch, Supabase, Descope pages). None of the standards above uses it.

### 6.5 What this means, in words for the jury

- "It's me" by e-mail is **not an authenticator**, in NIST's or ASVS's sense. It was not one by SMS either: NIST calls approve-only "no longer considered acceptable". The spec already says "It's me" is a confirmation by the guest. That sentence stays.
- The check that lets someone in is the **stay questions at the robot**. The mail can only **shorten** a key (no press, or "Not me") or **extend** an unsure key until noon. It never opens a door by itself.
- "Not me" and the notice after every key are **account notifications** in NIST's sense and the OWASP "report unexpected activity" pattern. For those, e-mail is a listed, accepted channel.
- The honest gap: e-mail does not prove that the guest's **own phone** pressed. Anyone who can read the mailbox can press. Section 8 lists who that is and what the design does.

---

## 7. Law and event rules: what changes with e-mail

Facts-channel-law was written for "phone number or e-mail"; its FADP and UWG parts hold as they are. New points:
- **Google is a foreign provider.** With the captain's Gmail, every approval mail passes through Google's servers. For a real hotel this is "disclosure abroad" in the sense of FADP Art. 16 and 19(4) (facts-channel-law 3.1). The Federal Council decided on 14 August 2024 that the Swiss-US Data Privacy Framework allows "personal data to be transferred from Switzerland to certified companies in the USA without any additional guarantees", in force 15 September 2024 (admin.ch media release, opened). Whether Google LLC is certified under the Swiss part: not verified. In the demo only team addresses are used, so no guest data goes anywhere.
- **Main Jury criterion** "no dependency on foreign closed services" (facts-channel-law 4.1): a hotel deployment must not depend on Gmail. The design's real channel is the hotel's own mail server (open-source software such as Postfix). The pitch says the demo uses a personal mailbox because it is free tonight.
- **Rule 5** (on-premise): unchanged. With its own mail server the hotel is on-premise; the mail still leaves the building to the guest's provider (facts-channel-law 0, point 1).
- **Public repository**: the mail password and any real address live only in `state/settings.env` (git-ignored, checked). The report and the deck show `hotel@example.org`-style placeholders, or a blurred address in the video.
- **Saturday's test with people** (08:30 to 11:30): unchanged. No participant's address is collected. Only team addresses receive mail, on the separate demo server.
- **UWG Art. 3(1)(o)** speaks of "Massenwerbung ... fernmeldetechnisch"; e-mail is covered the same way as SMS, and the reading in facts-channel-law 3.5 holds.

---

## 8. What e-mail is weaker at, and what the design does

In words the captain can say to a jury:

| Weakness of e-mail | In one sentence | What the design does | What stays open |
|---|---|---|---|
| Not tied to one phone | "Whoever can read the guest's mailbox can press, not only the guest's phone." (NIST: e-mail is open to "Access using only a password"; OWASP: the mailbox "often lacks MFA".) | The stay questions come first. "It's me" only extends an unsure key until noon, never to check-out. "Not me" works until check-out. One mail per room per night. | A partner, an assistant or an old tablet with the mailbox can press "It's me". |
| The address may belong to someone else | "A booking address can be a travel agent's, a company's or a platform alias." | The address is taken from the guest at the desk, with a test mail, never the booking address (spec 5.1, 5.2). | A desk that copies the booking address. |
| Slow or no delivery | "A mail can take seconds or half an hour, and an iPhone may only check every 15 minutes." | No press in time means the key stops after 15 minutes and the night manager is alerted. A late mail never gives anyone more time. | More genuine guests lapse than with SMS; not measured. |
| Spam folder | "It may land in spam." | Plain text, one visible link on the hotel's own domain, no shortener, no images, the hotel's name, a sender address the guest was told about. | The same as "no press": the key stops, the night manager calls. |
| Machines open links | "Mail filters open links before people do, especially in work mail." | Opening changes nothing; only a button press does; no script on the page; "Not me" first; a 3-second form time and an "Are you sure?" for "It's me" (to build). | No source tells whether a sandbox ever submits forms. |
| Seen on many devices | "The mail shows on every device signed into the mailbox." | No room number, no name, no stay facts in the mail; the link comes last. | A device that the guest no longer controls. |
| Fake hotel mails | "Anyone can put a hotel's name in front of any address." (RFC 7489, 12.4.) | The page asks for nothing but a press. The guest is told at check-in which address the one mail comes from. A hotel domain with DMARC `p=reject`. | A guest who trusts a fake. The demo's Gmail sender is exactly this pattern: demo only. |
| Foreign provider in the demo | "Tonight the mail goes through Google." | The hotel version uses its own mail server. | Must be said in the pitch. |

Where e-mail is **not** worse:
- Cost: free from the hotel's own server; no per-message price, so OWASP's "exhaust funds" attack on SMS is gone.
- Lock screen: the preview shows the subject and the first lines, not the whole text; with the link last it is usually hidden. SMS shows the whole text.
- Reach: e-mail works for foreign guests whose numbers cannot receive a Swiss SMS sender (facts-channel-law 1.2.3, the US case).
- Text: no 160-character limit and no GSM-7 character set; the mail can explain more, in the guest's language.

---

## 9. Consequences for APPROVAL-STEP.md (for the architect; this file changes nothing there)

1. Section 6.1's line "'It's me' goes only by SMS" is overruled by the captain. Replace it with: "It's me" goes by e-mail; it is a confirmation, not an authenticator; the reasons and limits of section 8 of this file.
2. Drop the SMS length rules (306 GSM-7 characters, base URL at most 40 characters) for e-mail. Keep: no room, no name, no stay facts, the link last, no shortener. Add a subject line without room or name.
3. A backend `SmtpMail` next to `SimPhone`: `smtplib` + `ssl` + `email.message`, one connection per message, SMTP timeout below the 5-second limit, `Auto-Submitted: auto-generated`, `text/plain` only. Settings in `state/settings.env` only. A per-night cap; a refused send is a failed send.
4. Build the 3-second form time and an "Are you sure?" step for "It's me". Both are in the spec's "later" list; e-mail makes them worth the time.
5. Rename "contact" and "Sim phone" texts to the guest's own e-mail address where the robot and the page talk about "the phone you gave at check-in". The robot never asks for the address (unchanged).
6. For the demo, prefer a link that no outsider can reach (Tailscale Serve to a phone on the tailnet, or `adb reverse` over USB). If a public link is wanted, Funnel or a quick tunnel only in front of the path filter, set up well before the pitch, and never with a real name in the host.
7. The report says: "In the demo, one real e-mail per approval is sent from a personal mailbox to team addresses; a hotel would send from its own mail server. No participant's address was collected." And never "delivered within seconds".

---

## 10. Not verified

- Whether Gmail keeps a custom display name unchanged when sending over SMTP, and that it rewrites an unconfirmed From address (only developer pages say so).
- Whether the 2,000-a-day SMTP limit applies to personal accounts; any per-minute limit; what Google does when a personal account suddenly sends automated mail.
- Whether creating a new Gmail account asks for a phone number.
- Typical delivery times between Gmail and other large providers; whether Gmail's outbound servers are allowlisted by greylisting receivers in practice.
- That a Gmail account in Apple's Mail app has Fetch only (user reports only); Android mail apps' delays.
- Whether Gmail (personal) or Outlook.com fetch link targets before delivery; whether any scanner runs scripts, submits forms or presses buttons; Mimecast and Proofpoint behaviour.
- How `trycloudflare.com` and `ts.net` links are scored by Gmail, Outlook and Defender today.
- The length and format of quick-tunnel names.
- Whether Tailscale's `--set-path` strips the prefix, and what unmounted paths answer.
- Whether the venue Wi-Fi isolates clients (not tested; the test of 5.4 was not run).
- How many lines of a mail a locked iPhone or Android phone shows; the Touch ID and Android defaults.
- Whether a mail link to `127.0.0.1` or a tailnet name is marked by spam filters.
- Whether Google LLC is certified under the Swiss-US Data Privacy Framework.
- The full send time with login from the venue (only the handshake was timed).

---

## 11. Sources (opened 4 Dec 2026 unless marked)

Google
- Sign in with app passwords: https://support.google.com/accounts/answer/185833?hl=en
- Send email from a printer, scanner, or app (Workspace): https://knowledge.workspace.google.com/admin/gmail/send-email-from-a-printer-scanner-or-app?hl=en
- Gmail sending limits: https://support.google.com/mail/answer/22839?hl=en
- Send emails from a different address or alias: https://support.google.com/mail/answer/22370?hl=en
- IMAP client settings (Sent copies): https://support.google.com/mail/answer/78892?hl=en
- Sign-in problems with mail apps (app passwords not recommended): https://support.google.com/mail/answer/7126229?hl=en
- Email sender guidelines: https://support.google.com/a/answer/81126?hl=en
- Spam warnings: https://support.google.com/mail/answer/1366858?hl=en
- Images in Gmail: https://support.google.com/mail/answer/145919?hl=en
- Advanced phishing and malware protection (Workspace): https://knowledge.workspace.google.com/admin/gmail/advanced/advanced-phishing-and-malware-protection?hl=en
- Respond to security alerts: https://support.google.com/accounts/answer/2590353?hl=en
- Gmail Program Policies: https://www.google.com/gmail/about/policy (search-result text only, not opened)

Microsoft
- Safe Links overview (updated 29 Oct 2026): https://learn.microsoft.com/en-us/defender-office-365/safe-links-about
- Advanced Outlook.com security for subscribers: https://support.microsoft.com/office/882d2243-eab9-4545-a58a-b36fee4a46e2
- Modern authentication needed for Outlook.com: https://support.microsoft.com/en-us/topic/c5d65390-9676-4763-b41f-d7986499a90d
- Email one-time passcode (Entra External ID): https://learn.microsoft.com/en-us/entra/external-id/one-time-passcode

Apple
- If you can't receive email on your iPhone or iPad (Fetch, Push): https://support.apple.com/en-us/102578
- Mail Privacy Protection & Privacy: https://www.apple.com/legal/privacy/data/en/mail-privacy-protection/
- iPhone User Guide, Lock Screen (previews): https://support.apple.com/guide/iphone/access-features-from-the-lock-screen-iphcd5c65ccf/ios
- Google Android help, lock screen notifications: https://support.google.com/android/answer/9079661?hl=en

Tunnels
- Cloudflare, Quick Tunnels (modified 3 Dec 2026): https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/do-more-with-tunnels/trycloudflare/
- Cloudflare, tunnel configuration file: https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/do-more-with-tunnels/local-management/configuration-file/
- Tailscale Funnel: https://tailscale.com/kb/1223/funnel ; CLI: https://tailscale.com/kb/1311/tailscale-funnel ; Serve: https://tailscale.com/kb/1242/tailscale-serve ; HTTPS certificates: https://tailscale.com/kb/1153/enabling-https
- Proofpoint, threat actor abuses Cloudflare tunnels (July/Aug 2024): https://www.proofpoint.com/us/blog/threat-insight/threat-actor-abuses-cloudflare-tunnels-deliver-rats
- Cofense, Cloudflare services abused (25 Mar 2026): https://cofense.com/blog/how-cloudflare-services-are-abused-for-credential-theft-and-malware-distribution

Standards and guidance
- NIST SP 800-63B-4, authenticators: https://pages.nist.gov/800-63-4/sp800-63b/authenticators/ ; single page: https://pages.nist.gov/800-63-4/sp800-63b.html ; NIST 800-63 FAQ: https://pages.nist.gov/800-63-FAQ/
- OWASP ASVS 5.0.0, V6: https://raw.githubusercontent.com/OWASP/ASVS/v5.0.0/5.0/en/0x15-V6-Authentication.md
- OWASP Multifactor Authentication cheat sheet: https://cheatsheetseries.owasp.org/cheatsheets/Multifactor_Authentication_Cheat_Sheet.html
- OWASP Authentication cheat sheet: https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html
- RFC 6647 (greylisting): https://www.rfc-editor.org/rfc/rfc6647.txt ; RFC 7489 (DMARC): https://www.rfc-editor.org/rfc/rfc7489.txt ; RFC 8314 (TLS for submission): https://www.rfc-editor.org/rfc/rfc8314.txt ; RFC 3834 (automatic responses): https://www.rfc-editor.org/rfc/rfc3834.txt
- Python `smtplib`: https://docs.python.org/3/library/smtplib.html
- SpamAssassin rules (trunk): https://github.com/apache/spamassassin/tree/trunk/rules (`20_uri_tests.cf`, `20_body_tests.cf`, `25_url_shortener.cf`, `50_scores.cf`)
- Stytch, protected email magic links: https://stytch.com/docs/b2b/guides/magic-links/protected-eml
- Swiss Federal Council, Swiss-US Data Privacy Framework, 14 Aug 2024: https://www.admin.ch/gov/en/start/documentation/media-releases.msg-id-102054.html

Our own checks (all at 23:2x to 23:35 CET, nothing sent, nothing opened to the outside)
- `smtp_probe.py`: TLS handshake and `EHLO` with `smtp.gmail.com`, ports 465 and 587, no login.
- `build_msg.py`: an e-mail built with the standard library, printed, not sent.
- `filter/path_filter.py` with `filter/upstream.py`: the path filter on scratch ports 18931 and 18932.
- DNS-over-HTTPS lookups of the TXT records of `gmail.com` and `_dmarc.gmail.com`.
- `cloudflared --version`, `tailscale version`, `tailscale funnel status`, `tailscale status --json` (capabilities only), `git check-ignore -v state/settings.env`.
- All scripts in `/tmp/claude-1000/s/965696757333/scratchpad/email-facts/`.
