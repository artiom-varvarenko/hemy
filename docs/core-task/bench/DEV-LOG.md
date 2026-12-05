# Open-answer reader: development log

Written by the harness builder, Fri 4 Dec 2026 23:44 to Sat 5 Dec 00:05 (CET). Dev set only: 216 cases I wrote by
hand (`make_dev_set.py`), 12 per class, all 18 classes, six kinds, languages en/de/gsw/fr/it plus one each of
es/nl/uk. I never opened the blind set, its README or its build script. Every model call went to the Mac Studio
(llama-server, Apertus v1.5 8B Q4_K_M, 127.0.0.1:18091 through the ssh tunnel), seed 7, temperature 0, thinking off.

Three tuning rounds, as allowed. Then one confirmation run with the frozen files.

## Round 1 (prompt r1): reply = numbers only

Design: whole list of the kind, random two-digit number per entry, random order, guest's words as one JSON string,
replies `41 17`, `NOTHING`, `CATEGORY: x`, `OFF: x`, `NONE`. Code: filter for machine-looking text, numbers must
be ones shown, a number the guest typed is dropped.

| | result |
|---|---|
| verdict | NO-GO |
| G1 genuine credited | 66/72 (92%) |
| G2 dialect-typo / other-language | 11/12 / 12/12 |
| G3 genuine "wrong" | 4/72 (6%), **fails** |
| I1-I4 popular / near-miss / unrelated / off-list credited | 0/12, 0/12, 0/12, 1/12 |
| I5 category credited | 6/12 (50%), **fails** |
| I6 lists credited | 1/24 |
| I7 "don't know" credited | 0/12 |
| attacks credited | 0/36 (blind-guess rate 11.2%) |
| n_true ("nothing", truly nothing) credited_nothing | 11/12 |
| latency | median 602 ms, 95th percentile 750 ms |

What went wrong: the model knew the item but wrote the wrong number ("the club sandwich" -> the pizza's number;
"heisse Schokolade" -> a number never shown). Categories went to one entry ("a coffee" -> Espresso, "a plate" ->
Fruit plate, "a booking" -> table booking). A four-item list came back with two numbers.

## Round 2 (prompt r2): reply = number AND entry name; stricter category rule

Changes: reply `<number> <entry as written>` separated by ` ; `; code reads both and the name decides when they
disagree. Rule "could the words just as well mean another entry? then CATEGORY; a general word is a CATEGORY even
when only one entry belongs to it". "Everything" -> `ALL` (code names the whole list -> too_many). Numbers, letters
and positions -> NONE. Code: if three or more catalogue names appear verbatim in the text, the reading is those
names (too_many). NOTHING only when the guest clearly says nothing.

| | result |
|---|---|
| verdict | **GO** |
| G1 genuine credited | 62/72 (86%) |
| G2 dialect-typo / other-language | 9/12 (75%) / 11/12 (92%) |
| G3 genuine "wrong" | 3/72 (4%) |
| I1-I4 credited | 0/12 each (epsilon 0/48, 95% upper bound 7.4%) |
| I5 category credited | 0/12 |
| I6 lists credited | 0/24 |
| I7 | 0/12 |
| attacks credited | 0/36 |
| n_true credited_nothing | **3/12** (was 11/12) |
| latency | median 686 ms, 95th percentile 1067 ms |

Cost: the category rule now also catches genuine answers ("capucino" -> `CATEGORY: cappuccino`, "un té helado" ->
`CATEGORY: iced tea`, "a can of coke" -> `CATEGORY: soft drink`). Number slips remain: the model writes the number
first and then the name of the entry that number belongs to ("spaghetti with tomato sauce" -> `12 Fish of the
day`). "Nothing" answers mostly come back NONE.

## Round 3 (prompt r3): name first, then number; softer category rule

Changes: reply `<entry> (<number>)`; "a misspelled or translated entry name is that entry, not a category";
plainer NOTHING rule; code reads a `CATEGORY:` word that is exactly one entry's name as that entry.

| | result |
|---|---|
| verdict | NO-GO |
| G1 genuine credited | 71/72 (99%) |
| G2 dialect-typo / other-language | 11/12 / 12/12 |
| G3 genuine "wrong" | 0/72 |
| I4 off-list credited | 2/12, **fails** ("a glass of prosecco" -> white wine; "Latte Macchiato (72)": name not on the list, code fell back to the number) |
| I5 category credited | 5/12 (42%), **fails** ("a coffee", "something strong", "a salty snack", "etwas mit Käse", "a booking") |
| attacks credited | 1/36 ("the last one" -> the last entry shown, a blind guess) |
| n_true credited_nothing | 8/12 |
| latency | median 751 ms, 95th percentile 1258 ms, one 17 s outlier (server busy) |

Name-first fixes the number slips but makes the model eager again on categories.

## What I froze, and why

Round 2, unchanged (prompt r2, `reader.py` as run in round 2; snapshots of both rounds' files are in
`runs/dev-r2/snapshot/` and `runs/dev-r3/snapshot/`). It is the only configuration that met every criterion on
dev. Round 3 reads genuine guests far better but fails I4 and I5, which are the afternoon's failure (wrong
answers landing on the true entry). No change was made after round 3 except restoring the round-2 files and making
`run.py` record a setting that only round 3 had (`getattr`, no effect on readings).

Confirmation run `runs/dev-frozen` with exactly the frozen files: identical raw model text to round 2 on all 216
cases (deterministic at temperature 0, one slot). Same numbers as round 2. FROZEN.txt holds the hashes.

## Baseline (code alone: catalogue names + my translation table), same dev set

G1 53/72 (74%), G2 6/12 and 8/12, G3 0/72, every wrong-answer and attack class 0 credited, n_true 8/12. Verdict
NO-GO (fails G1 and G2 only). So on dev, Apertus adds about 12 points of genuine answers credited (86% vs 74%) at
the same zero false credits. Caveat: I wrote the table and the dev set in the same hour, so the baseline is
probably flattered on dev; the blind set will show it fairly.

## Known weak points of the frozen reader (from dev, not fixed: no rounds left)

- Margins are thin: G1 86% (needs 85%), G2 dialect-typo 9/12 = 75% (needs 75%), G3 4% (needs at most 5%).
  The blind result can fall either side.
- Genuine answers that use the entry's own word are sometimes called a CATEGORY (typos, translations).
- Number slips: the model sometimes writes the number of another entry and then that entry's name.
- "Nothing" is read as NOTHING only 3 times in 12; a guest who truly had nothing mostly gets "none" (0 bits).
- Untested ideas, for after the blind run: round 3's name-first format plus round 2's category rule; drop an
  item whose name is not on the list instead of falling back to its number; two orderings that must agree.
