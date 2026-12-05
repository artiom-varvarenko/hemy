# What the night pass changed (for the captain)

Sat 5 Dec 2026, about 02:05, by the merge; compared with Friday evening's build. **Updated about 04:30 by the fixer** for the tree as it is now: wave 2 (what you dictated at 00:10) and the fixes after four verifiers (`FIX.md`). Every change a guest can notice has a setting whose other value gives the evening back (all of them, and the whole evening in one file: `docs/RUNBOOK.md`, section 8). Nothing is released yet: that is the lead's step.

## For a guest at Hemy

- **Up to 8 questions instead of 6**, but only when the answers after six sit between "send to the night manager" and "give a key" (`HEMY_EXTRA_QUESTIONS=2`; `0` = evening).
- **A key until checkout needs one right answer about the stay** (bar, minibar, restaurant, charges, requests); with booking facts alone the guest gets a key until 07:00 (`HEMY_FULL_NEEDS_STAY_FACT=on`).
- **Wake-up, taxi, table, spa and late check-out times** are asked only once the answers are already good (6 bits), so they no longer show a stranger the guest's plans (`HEMY_SCHEDULE_AT_BITS=6`; `right` = evening).
- **"I didn't use the minibar"** typed to Hemy now counts as an answer, once (`HEMY_REMARKS=answer`). The question screen says that "I don't know" is fine (`HEMY_KIOSK_DK_HINT=on`).
- **No second key in one night**: if the room already got a key from Hemy tonight, the session ends with the night manager (`HEMY_SECOND_KEY=human`).
- **When Hemy cannot give a key**, it now says it has alerted the night manager and asks the guest to stay; after 60 s without an answer the screen shows the reception phone and the number (`HEMY_NIGHT_CALL=on`, `HEMY_NIGHT_CALL_WAIT_S=60`).
- **Every key**, also a key until checkout, sends "Was this you?" to the booking e-mail (`HEMY_FULL_KEY_NOTICE=on`).
- **Walking away without answering uses no try.** After failed tries self-service pauses for 3, 10, then 30 minutes instead of stopping until staff reset it, and only tries with no evidence for the guest count (`HEMY_HOTEL_LOCK=alert`; `stop` = evening).
- **Texts**: German "der KI-Assistent", «Ich weiss es nicht», "Unsere Nachtleitung ist auf Abruf erreichbar"; no "right away" in any language (`HEMY_SAY=night`). A typed answer that Apertus finds odd goes to a person only if a second reading agrees (`HEMY_ANSWER_SCREEN=sure`).
- **Check-in on the robot**: the key screen closes after 20 s without a touch (`HEMY_KIOSK_KEY_IDLE_S=20`), a closed tab cancels its session (`HEMY_KIOSK_CLOSE_CANCELS=on`), a privacy notice is on the kiosk, and the test switches are off on the real server.

- **Wave 2: answers by voice.** On every lost-key question and for the room number the guest may speak instead of tapping; Hemy shows what it understood ("I understood ..."), the guest says or taps yes or no, and the tap is scored exactly as before. The speech is turned into text in the hotel and not kept; Hemy never says an option aloud (`HEMY_VOICE_ANSWERS=on`; needs the voice service, RUNBOOK section 2; `off` = taps only). Since the fixer an answer that is exactly an option's name, "I don't know" or a position ("the last one", "il secondo") is that option without Apertus, so French "Ragusa" no longer sends a genuine guest to the night manager (`HEMY_ANSWER_EXACT=on`).
- **Wave 2: "I lost my key"** said or typed to Hemy (home screen or Ask Hemy, en/de/fr/it, Swiss German as the speech model writes it) starts the lost-key flow at the room number; "I found a key", check-out questions and a key for someone else do not (`HEMY_LOSTKEY_INTENT=on`).
- **Wave 2: the key behind Hemy** on the robot screen is 1.5 times larger (no setting).
- **Wave 2: French and Italian** fixed as `FR-IT.md` lists (the language on screen when the guest taps, Italian courtesy forms, French spacing, texts; no setting).
- **Wave 2: one open question for the test** (`HEMY_OPEN_ANSWERS=shadow`, default `off`): after the last scored answer Hemy asks one question without options; Apertus's reading is stored for staff and changes nothing the guest gets. With it on, `/privacy` says that the words of that one answer are kept (fixer).
- **Unknown rooms** borrow their decoy questions from a stay on the same floor, so the number of questions no longer tells a stranger that a room is empty (`HEMY_DECOY_DONOR=floor`).

## For the night manager

- **"Night calls" on `/staff`** (and a one-line bar on `/desk`): each hand-over appears there. "On my way", or "Release key until 07:00" with one tap (a second tap when the room already has a key tonight). Without an answer within 10 minutes the call shows as missed.
- **Alerts** on `/staff`: the hotel-wide pause ("Paused until HH:MM"), many starts without an answer, a room's last try. "Reset all rooms" ends a pause.
- **No key from a card whose session answered nothing** (fixer): if the guest asked for a person before answering Hemy's questions, or Hemy stopped at the first screen (a pause, a room's limit), the card shows "answered: 0" and no key button: go to the guest (`HEMY_HANDOVER_KEY=answered`; `any` = before). The card now says "answered: N" instead of "N questions".
- **Wave 2**: `GET /api/staff/open-answers` lists the open answers when shadow is on (no staff page shows them yet).
- **Morning report**: Apertus's report is now one checked line per session with no advice, plus the keys the night manager released. While Apertus writes it, or when it fails, the code's interim report still has the old advice lines (open, PORTER.md R2).

## For the desk host

- **"Reset all rooms" no longer removes keys.** Before a second demo on the same room, reset that room with "key" (as `pitch/SCRIPT.md` step 4 does), or it ends with the night manager.
- **For the test with people** put `HEMY_HOTEL_LOCK=off` and `HEMY_EMPTY_WAIT_S=0` into `state/settings.env` (invited impostors fail on purpose; people who walk away should not slow the next one). Keep `/staff` open if the night call stays on.
- The staff trace shows a typed remark as "(said not used)", the new limit as "No right answer about the stay", and the audience chart handles 7 and 8 questions.

- **"Fresh try"** next to "Reset" in each room's row on `/staff` (fixer): resets the room's tries, its asked questions and tonight's key, so the next tester starts a true first try. Use it after **every** attempt in the test with people; the protocol is in RUNBOOK section 8, "Recommended for Saturday's test with people" (vary the stay items, log 3 to 4 events per participant, count a key until 07:00 as a key).
- **Before the release** (RUNBOOK section 2): start the voice service or set `HEMY_VOICE_ANSWERS=off`; `--rollback` does not give Friday evening (use the evening settings block); copy `src/hotel/info.yaml` to `state/hotel/info.yaml`.

## What was measured

Simulation (replay, no model, same seeds and hotels on both sides), Friday evening's code against the build as it will be released, all defaults; n = sessions per side:

| Who | any key, evening | any key, now | key until checkout, evening | now |
|---|---:|---:|---:|---:|
| Genuine guest (n = 6,422) | 63.9% | 76.2% | 37.6% | 32.0% |
| Demo desk guest (n = 3,072) | 60.6% | 71.9% | 45.1% | 44.0% |
| Holds the booking e-mail, taps "I don't know" on the rest (n = 6,422) | 23.4% | **60.6%** | 0.2% | 0.0% |
| Best stranger strategy (hotel statistics, n = 4,446) | 0.31% | 0.76% | 0.04% | 0.00% |
| Watcher who tries after the demo guest (n = 3,072) | 18.4% | 0.3% | 0% | 0% |
| Red team: second session that taps what the first implied (n = 2,400) | 0.50% | 0.04% | 0% | 0% |

- Genuine guests get more keys, mostly keys until 07:00; strangers stay under 1% for any key. **The price is the e-mail holder** (row 3). One line, `HEMY_KEY_NEEDS_STAY_FACT=on`, takes those night keys to 0% and costs the simulated desk guests nothing, but sends guests with nothing on record to the night manager (genuine guests overall 65.7% any key). This is your decision; `docs/RUNBOOK.md` section 8.
- With the evening's server rules, the merged code reproduces the scoring agent's 144,128 simulated sessions (`MERGE.md` section 4). The server rules change none of these rates; their effects are measured in `SERVER.md`.
- Tests on the merged tree: Python suite 283 passed, 0 failed (6 voice tests skipped); whole-system browser test 60 of 60; robot screen's own test 59 of 59 (its night-manager screen now against the real server); night-call test 16 of 16; live with Apertus: key until checkout after 5 questions, "I'm the manager" sent to a person, a typed answer read right.
- Not measured: real people, the temi itself, German/French/Italian texts by a native speaker, and the deck's numbers (they still describe the evening's build).

- **Since the merge (wave 2 and fixer):** the tables above are unchanged by the fixer (it changed no scoring; the decoy donor only changes which questions an unknown room is asked, and unknown rooms always end with the night manager). Wave 2's measurements: `W2-SERVER.md`, `W2-OPEN.md`, `W2-KIOSK.md`; the verifiers' and the fixer's: `FIX.md`. Tests after the fixer: Python suite 621 passed, 10 skipped, three runs in a row; whole-system browser test 60 of 60; robot screen's own test 100 of 100 (and 7 of 7 with the open question); night-call test 16 of 16; live with Apertus: a French guest answered every question by voice ("Ragusa" included) and got a key until check-out, "I lost my key" in fr/it/de started the flow.
