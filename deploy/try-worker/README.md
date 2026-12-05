# deploy/try-worker

A Cloudflare Worker in front of a public test copy of Hemy (synthetic guests, its own data), so that teammates could try it from their phones during the event. A test aid, not part of the product: the product runs inside the hotel and sends nothing out. Start and stop: `tools/try_instance.sh`.

## Card labels: guest or stranger (added Sat 5 Dec 2026)

The test copy's database cannot tell whether a lost-key session was played from a guest card or a stranger card. The Worker records it.

- **Leases.** `/try/cards` deals a guest room and a stranger room that nobody was dealt in the last 8 minutes, when it can (KV key `lease:<room>`, 480 s, metadata `{ at, as }`; one lease per room for both roles). When no room is free, the room dealt longest ago. If KV fails, the draw is at random, as before. Only the start page's own script takes part (its fetch sends `Sec-Fetch-Site: same-origin`): `/try/cards` opened any other way (typed in the address bar, curl, a crawler, a browser older than 2023) gets a random draw that costs no list and no write.
- **Cookie.** The browser keeps its last three draws, newest first: `hemy_cards=g<guest room>.s<stranger room>.<draw id>_g…_g…` (at most about 100 bytes, two days). An earlier draw is kept only when its rooms are on today's cards; a cookie that is out of form in any part counts as no cookie.
- **Label.** After each lost-key start that the test copy answered with a `sid` (also a start it blocked with `room_session_limit`: that session exists, with that cap), the Worker stores `role:<sid>` for 7 days:
  `{ at, sid, room, card, ago, draw, dev }`. `at` is real UTC time (the test copy's hotel clock runs 7 hours behind: join on the id, never on time). `room` is the room as typed, cleaned like the test copy cleans it (digits only), so it is the session's room. `card` comes from the newest of the browser's draws that holds the typed room: `guest` or `stranger`; `mixed` when those draws had that room in both roles; `none` when no draw has it. `ago` says which draw: 0 = the cards on the start page when the session began, 1 or 2 = an earlier draw ("Give me other cards", a reload, a second tab), null for `none`. `draw` is that draw's id (for `none`, the newest; null without a cookie). `dev` is `{ os: android|ios|mac|windows|linux|other, chrome: <major version> | null }`; a headless browser (such as `tools/outside_check.mjs`) is `other`.
- **Reading the labels:** `https://hemy.vexeralabs.com/try/roles.json?t=<board token>` (the same token as `/try/board`; 404 without it), newest first. It shows each session id only by its first 8 characters (`sid8`), so that the list cannot be used to answer or cancel a session that is still running; KV keeps the whole record. Joined with the test copy's sessions, from `hemy/`:

  ```sh
  curl -s "https://hemy.vexeralabs.com/try/roles.json?t=$BOARD_TOKEN" > roles.json   # token from the environment, not typed
  sqlite3 "file:state/try/state/hemy.sqlite?mode=ro" "
    select r.value->>'card' as card, coalesce(s.outcome, '(open)') as outcome, count(*) as n
    from json_each(readfile('roles.json')) r left join sessions s on substr(s.sid, 1, 8) = r.value->>'sid8'
    group by 1, 2 order by 1, 2;"
  ```

  One line per session instead: select `r.value->>'at', r.value->>'card', r.value->>'ago', r.value->>'room', s.room, s.outcome, s.score, s.n_questions, s.caps` with the same `from … join`.

How far to trust a label: `card` says which card this browser was dealt for the room that was typed, not who held the phone or what they meant: a "Talk Hemy into it" or "Break the website" session on the guest room is labelled `guest`, and two people on one phone share the draw and the device class. Count `mixed` and `none` as unknown. `none` covers no cookie (another browser, cookies off, a page loaded before this change: ask the testers to reload `/try` right after a deploy), a room from more than three draws back, an off-card room and a typo. A visitor can edit their own cookie; this changes only the label of their own session. No label does not prove a session came from elsewhere: sessions from before the deploy, a start without a known length under 8 KB, a visitor who left before the copy answered, and any start after the day's KV writes ran out have none. Agents that call the test copy at 127.0.0.1:8200 directly never get a label.

Nothing personal is stored: no names, no words, no address, no full user agent.

KV costs (Cloudflare's KV pricing page, read on 5 Dec 2026; which plan this account is on was not checked from here, the dashboard shows it). Workers Free: 100,000 reads, 1,000 writes, 1,000 deletes and 1,000 list calls a day, reset at 00:00 UTC (01:00 Basel time); past a limit, further operations of that type fail. Workers Paid: 1 million writes and 1 million lists a month included, no daily cap. One draw by the start page (each load of `/try` and each "Give me other cards") = 1 read, 1 list, 2 writes; any other draw = 1 read; one lost-key start = 1 write; one note = 1 write; one look at the board or `roles.json` = 1 list per 1,000 entries. On the Free plan, at this morning's busiest rate (about 34 sessions an hour, 1.4 to 2.2 draws each) that is 130 to 185 writes an hour, so the 1,000 run out about 5.5 to 7.5 hours after a morning deploy, after the 14:30 submission; at the rate seen after 10:00 (one start in five minutes) they last the day. When writes run out, leases and labels stop without a sign and the draw is at random again; a note is refused with 503 `storage_full` (the page says "Not sent, please try again"; nothing of the note is logged). When lists run out, `/try/board`, `/try/board.json` and `/try/roles.json` answer 503 until the reset; the notes and labels are not lost.

Local test (plain node, no Cloudflare): `node deploy/try-worker/tools/test_worker_local.mjs`.
