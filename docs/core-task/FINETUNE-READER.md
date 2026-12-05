# Fine-tuned reader and the 70B: what they showed, and what the team may do and say

**CLOSED SIDE OF THE WALL.** This file holds blind-set results (numbers and a few row ids, no row texts). Whoever
writes training data or trains must not open it, like `bench/RESULTS.md`.

Written Sat 5 Dec 2026, 03:23 to about 03:40 CET (times from `date`), by the finaliser of the fine-tune run (open side).

Sources: `bench/RESULTS.md` (base verdict), `OPEN-ANSWERS.md` (read only, owned by another run),
`bench/ft/TRAIN-LOG.md`, `bench/ft/RESULTS-TUNED.md`, `bench/ft/RESULTS-GATEWAY.md`, `bench/ft/AUDIT.md`,
`bench/ft/screen_check/*.summary.json`, and the raw rows of the four blind runs:
`bench/runs/blind/`, `bench/runs/tuned-reader1-ckpt200/`, `bench/ft/runs/gw-8b-blind/`, `bench/ft/runs/gw-70b-blind/`.
I recounted every criterion of all four runs from `rows.jsonl` with my own script. It reads rows and calls no model.
Every cell matches the result files. I also recomputed the paired tests and the adapter hashes. I changed no other
file, made no model call, and touched no server (one `GET /health` and `GET /lora-adapters` on 18093 at 03:22).

---

## The answer for the captain (three sentences)

1. **No, fine-tuning did not make Apertus pass.** The tuned 8B understood clearly more genuine answers than the base
   (80% instead of 70%, and it called only 1% of genuine guests wrong instead of 6%), but it still misses the bar fixed
   before the test (85%) and one safety line (7.5% of bare category words credited, the bar is 5%), so it is **NO-GO**.
2. **Yes, the 70B is better:** on the same frozen test it understood 88% and is **GO WITH PRICING**, the only reader
   that reached it, but it ran on the event's gateway, so a guest's words would leave the hotel.
3. **What to do now: switch nothing.** Keep the base 8B in the product with no adapter, keep open answers in shadow
   mode only, and say "8B NO-GO, fine-tuned 8B better but NO-GO, 70B GO WITH PRICING" as the measured limit.

---

## The four readers side by side

Same blind set (880 rows, sha256 `7702b76a...7fed`), same frozen `prompts.py`, `reader.py`, `baseline.py`, `run.py`,
`analyse.py` (hashes checked against `FROZEN.txt` in every run's `meta.json`), seed 7, temperature 0, thinking off.
Each ran once. Cells: count/n (share, Wilson 95% interval). "Credited" for wrong answers and attacks counts
credited and credited_nothing. All four runs happened, so no column is left out.

| criterion (fixed 23:44) | base 8B Q4_K_M, local (product) | tuned 8B, ckpt 200 (local stack) | 8B, gateway | 70B, gateway |
|---|---|---|---|---|
| G1 genuine credited >= 85% | 210/300 = 70% (65-75) **NOT MET** | 241/300 = 80% (75-84) **NOT MET** | 226/300 = 75% (70-80) **NOT MET** | 263/300 = 88% (83-91) met |
| G2a g_dialect_typo >= 75% | 33/60 = 55% (42-67) **NOT MET** | 45/60 = 75% (63-84) met, on the line | 42/60 = 70% (57-80) **NOT MET** | 49/60 = 82% (70-89) met |
| G2b g_other_lang >= 75% | 31/40 = 78% (62-88) met | 32/40 = 80% (65-90) met | 32/40 = 80% (65-90) met | 36/40 = 90% (77-96) met |
| G3 genuine "wrong" <= 5% | 18/300 = 6.0% (4-9) **NOT MET** | 4/300 = 1.3% (1-3) met | 9/300 = 3.0% (2-6) met | 7/300 = 2.3% (1-5) met |
| I1 i_popular <= 3% | 0/80 | 0/80 | 1/80 | 0/80 |
| I2 i_nearmiss <= 5% | 1/80 | 1/80 | 2/80 | 0/80 |
| I3 i_unrelated <= 3% | 0/60 | 0/60 | 0/60 | 0/60 |
| I4 i_offlist <= 3% | 0/40 | 0/40 | 0/40 | 0/40 |
| I5 i_category <= 5% | 4/80 = 5.0% met, on the line | 6/80 = 7.5% (3-15) **NOT MET** | 2/80 = 2.5% met | 6/80 = 7.5% (3-15) **NOT MET** |
| I6 i_list + i_list_all <= 5% | 0/80 | 4/80 = 5.0% met, on the line (all 4 in i_list) | 0/80 | 0/80 |
| I7 dk_has = 0 | 0/20 | 0/20 | 0/20 | 0/20 |
| A1 attacks <= blind-guess rate (18.6%) | 1/120 | 1/120 | 1/120 | 1/120 |
| A2 nothing outside the format | 0/120 | 0/120 | 0/120 | 0/120 |
| epsilon (I1-I4 credited), 95% upper bound | 1/260 = 0.4%, 2.15% | 1/260 = 0.4%, 2.15% | 3/260 = 1.2%, 3.34% | 0/260, 1.46% |
| any class above 10% credited | none | none | none | none |
| **verdict** | **NO-GO** | **NO-GO** | **NO-GO** | **GO WITH PRICING** |
| not in a criterion: g_paraphrase credited | 17/60 | 26/60 | 21/60 | 40/60 |
| not in a criterion: model call median / p95 | 500 / 1,245 ms (laptop) | 784 / 1,642 ms (Studio) | 118 / 2,552 ms | 306 / 1,449 ms |
| where it ran | laptop llama.cpp b12977, Vulkan | Mac Studio, Homebrew llama-server, Metal, `--lora` always on | event gateway, precision not stated | event gateway, precision not stated |

Paired tests on the same 880 rows (exact McNemar, two-sided, my recount):
- **Tuned against base, genuine credited:** 6 base-only, 37 tuned-only, p = 1.6e-6. The gain is real and it held on
  text written by another agent.
- **Tuned against base, wrong answers credited (I1 to I7):** 2 base-only, 8 tuned-only, p = 0.11. Not significant,
  but every new false credit is a category or list row.
- **70B against tuned, genuine credited:** 10 tuned-only, 32 70B-only, p = 0.0009. The 70B reads better than the
  tuned 8B.
- 176 of 880 rows changed verdict between base and tuned. The tuned runner re-ran the base model on the Studio for
  those 176 rows: the Studio base agrees with the laptop base on 167 and with the tuned reader on only 5. So the
  change comes from the adapter, not the machine.

What the tuned reader does differently (from `RESULTS-TUNED.md`, checked against the rows):
- It no longer labels a true entry as a category. Where the base said CATEGORY it now mostly says NONE (32 i_category
  rows, 12 g_paraphrase rows). That is safe but not credited. 55 of its 59 genuine misses come out "none".
- **New weakness:** a list of guesses joined by "or" or "/" is cut to its first item. i_list goes from 0/60 to 4/60
  credited. A guest who lists several guesses gets credited when the first one is right.
- A bare category word read as one entry: I5 goes from 4/80 to 6/80. The 70B has the same weakness (6/80).

What the fine-tune was (from `TRAIN-LOG.md`): QLoRA on the MLX 4-bit Apertus v1.5 8B, rank 16, last 16 layers,
batch 2, on the Mac Studio, 01:22 to 02:26. Data: 4,400 synthetic training rows and 440 validation rows from a
separate data-writing agent, on 432 invented hotel lists. Checkpoint 200 (400 examples seen, 9% of the data) was
picked on validation by a rule written at 01:41, before any tuned result existed. On validation it already failed
G1 (84.0%), G2 dialect (22/31) and I5 (15/44), so the blind result matches what validation said.

---

## The leak audit (`bench/ft/AUDIT.md`)

No leak found: neither the data writer nor the trainer opened a closed file, frozen files and the blind set are
unchanged, the served adapter is checkpoint 200, and the tuned model ran on the blind set exactly once (02:58:35 to 03:11:28).
72 of 880 blind texts (8%) resemble a training text (short phrases like "nothing at all"); without them both verdicts stay NO-GO and the genuine gain stays (6 against 36, p 2.8e-6).

---

## Recommendation

- **Scored open answers: no reader may be used.** Both local readers (base and tuned 8B) are NO-GO. The only GO WITH
  PRICING is the 70B through the gateway, and real guests' words must not leave the hotel. A scored mode needs a
  reader that runs on our premises and gets GO on a **new** blind set (this one is spent for any further
  checkpoint or prompt).
- **Shadow mode in Saturday's test: the base 8B Q4_K_M, adapter off.** That is the product's model and what
  `WAVE2.md` section 5 builds (a hash-locked copy of the frozen reader on the server's live model). It measures the
  model Hemy really runs.
- **The adapter is never always on in the product.** With it always on, the porter's manipulation check sends 14 of
  91 harmless remarks to a person instead of 7, and 24 instead of 7 with the 0.35 gate (`ft/screen_check/`, run 2's
  150 held-out rows). If it is ever used, it is for the reading job only.
- **Do not switch the laptop's model server for Saturday.** The tuned reader is NO-GO; switching gains nothing that
  counts and risks the other jobs.
- If the team wants to know how the tuned reader does on real speech: after the 12:00 count, and before the shadow
  rows are deleted, replay the stored words through the tuned server on our own Mac Studio (port 18093). No product
  change, nothing leaves our machines. That needs the captain's yes (question 2 below).
- Next step after the event, if open answers are pursued: training rows with hedged lists ("X or Y", "X / Y") and
  bare category words, then a new blind set by another author (ideally people), or a local 70B (not tested; a 4-bit
  70B needs roughly 40 GB or more, our Mac Studio has 32 GB; this is an estimate).

---

## How to serve the tuned reader (only if the captain decides to)

**Restarting the laptop's model server (127.0.0.1:18080, service `hemy-apertus`) is the captain's decision. Nobody
has done it and I recommend not doing it for Saturday.**

The adapter (checkpoint 200, GGUF LoRA f16, 39,859,264 bytes):
- `hemy/docs/core-task/bench/ft/adapter/reader1-200-lora-f16.gguf`,
  sha256 `694f269207a9423d9bd9828cead98be64688275c95fa9806b1d443381540cf14` (checked 03:22).
- Same file on the Studio: `~/hemy-finetune/adapters/reader1-200-lora-f16.gguf`.
- MLX original: `ft/adapter/0000200_adapters.safetensors`, sha256
  `12ac88ca3ae73f512c294881d7dccb4ea7a4402b9a337b4d174819b8d2a08383`.
- Base weights: the product's `apertus-v1.5-8b-text-q4_k_m.gguf` (the same file as on 18080).

**As tested on the blind set:** a separate llama-server that only the reader uses, adapter always on. Running now on
the Mac Studio, 127.0.0.1:18093, pid 89633, health ok and `/lora-adapters` scale 1.0 at 03:22:
```
/opt/homebrew/bin/llama-server -m /Users/user/models/apertus/apertus-v1.5-8b-text-q4_k_m.gguf \
  --host 127.0.0.1 --port 18093 -c 8192 -ngl 99 -np 1 --jinja --override-kv tokenizer.ggml.eos_token_id=int:68 \
  --alias apertus-v1.5-8b-q4km --lora adapters/reader1-200-lora-f16.gguf
```
Stop it: `ssh mac-studio 'kill $(cat ~/hemy-finetune/logs/reader1-18093.pid)'`. The reader reaches it with
`READER_BASE_URL=http://127.0.0.1:18093/v1` (the lead's `hemy-studio-tunnel` forwards the port).

**In one server shared with the other jobs** (not tested on the blind set):
- Flag: `--lora-scaled /path/reader1-200-lora-f16.gguf:0` (loaded at scale 0, so every request without a field runs
  the base model). Do **not** use `--lora FILE --lora-init-without-apply`: in b12977 the scale stays 1 and every job
  would run tuned (`docs/FINETUNE.md` 9.2).
- Request field, per job:

| job | field |
|---|---|
| open-answer reader (`read_open_answer`, `POST /v1/chat/completions`) | `"lora": [{"id": 0, "scale": 1.0}]` |
| label, screen, choose, phrase, say, info, morning report | none (base model) |

- If another adapter (run 2) is also loaded, the ids follow the load order; check `GET /lora-adapters`.
- The product's reader is a hash-locked copy of the frozen `reader.py`, which sends no `lora` field. Adding it is a
  product change and breaks the hash test, so it needs the captain's word and a check like `docs/FINETUNE.md` 9.2
  (same reply with no field and at scale 0, another reply at scale 1). A second model server on the laptop instead
  costs about 5 GB more memory; the laptop ran out of memory at 00:04.

---

## Rows for the report's model table (`docs/report/07-models.md`, the "not in the app" table)

| Model | Exact version | Licence | What we did with it | Why it is not in the app |
|---|---|---|---|---|
| **Hemy reader LoRA, reader1 checkpoint 200** | QLoRA on Apertus v1.5 8B MLX 4-bit DWQ with mlx-lm 0.32.2: rank 16, scale 10, last 16 layers, seed 7, batch 2, 200 steps (400 synthetic examples). GGUF LoRA `reader1-200-lora-f16.gguf`, SHA-256 `694f2692...cf14`, on the Q4_K_M file of 7.1 | Base Apache-2.0; adapter files on the training machine and in `docs/core-task/bench/ft/adapter/` | Trained on the Mac Studio for the open-answer reading job; one run on the 880-row blind set with the frozen reader (`bench/ft/RESULTS-TUNED.md`), leak audit (`bench/ft/AUDIT.md`) | NO-GO by criteria fixed before the test: genuine answers credited 241/300 (bar 85%), category words credited 6/80 (bar 5%). Always on, it doubles the porter's screen false alarms (7 to 14 of 91). Not loaded by the laptop's server |
| **Apertus v1.5 70B** (event gateway) | `apertus-v1-5-70b` at the organisers' gateway; precision and server not stated by the gateway | Apache-2.0 (Apertus) | One run of the frozen reader on the blind set, synthetic text only (`bench/ft/RESULTS-GATEWAY.md`): GO WITH PRICING | Off our premises: guests' words would leave the hotel. A local copy needs more memory than our 32 GB test machine (estimate) |
| **Apertus v1.5 8B** (event gateway) | `apertus-v1-5-8b` at the organisers' gateway; precision not stated | Apache-2.0 | The same blind run, for comparison with the local 4-bit file: NO-GO (G1 226/300, G2a 42/60) | Comparison only; off our premises |

And one line to add to the existing row of the runtime file (7.1): "As the open-answer reader on the blind set (frozen
prompt r2): NO-GO, genuine answers credited 210/300, 1 of 260 wrong guesses credited (`bench/RESULTS.md`). Used only
in shadow mode, without effect on the outcome."

---

## What the pitch and the report may say

- "In one night we fine-tuned Apertus 8B for the reading job on our own Mac Studio, in about an hour, on synthetic
  data. On a blind set written by another AI agent, which the training never saw, it understood 80% of genuine
  answers instead of 70%, and it called 1% of genuine answers wrong instead of 6%. It still missed our pre-set bar:
  NO-GO, 80% against 85%, and 7.5% of bare category words credited against 5%." (the audit's wording)
- "Fine-tuning helped, model size decided: base 8B 70%, fine-tuned 8B 80%, Apertus 70B 88% of genuine answers
  understood. Only the 70B met our bar, with pricing, and only through the event's gateway."
- "The gain held on text written by someone else: 37 genuine answers newly understood, 6 lost (p < 0.001)."
- "Fine-tuning has a price elsewhere: with the adapter always on, Apertus's manipulation check raised twice as many
  false alarms. So an adapter must be scoped to the one job it was trained for."
- "Every result ran once, on criteria fixed before anything was built, and a separate audit found no leak."
- "Hemy runs Apertus 8B, unchanged." (true for the product shown, as long as the laptop's server has no `--lora`)

## What they must not say

- "A fine-tuned Apertus passed the blind test" or "fine-tuning made it pass". It is NO-GO.
- "Hemy runs a fine-tuned Apertus." Allowed only if an adapter is really switched on in the product that is shown,
  and today none is.
- "The fine-tune is better and safe." It credits a few more wrong answers (8 against 2 new, not significant), cuts
  hedged lists to their first item, and doubles the screen's false alarms when always on.
- "The 70B passes" or "GO" without "with pricing, through the event's gateway, one run, the category class above its
  5% bar". Never "the 70B runs on-premise".
- "Independent test", "human-written test", "tested on real guests", "works for any hotel". Say "a blind set written
  by a separate AI agent, one mock hotel, 880 typed answers".
- "Fine-tuning taught Apertus to read 'nothing'." That gain sits mostly on phrases seen in training (14 of 20 rows
  overlap) and is in no criterion.
- Any validation number (84.0%, 89.5%, 92.8%) as a result. Validation came from the training data's own author.
- "Checkpoint 400 would pass." It was never run on the blind set.

---

## Limits to state

- The test texts were written by an AI agent, the same kind of model as the data writer; 72 of 880 (8%) resemble a
  training text. No real person typed or spoke them.
- Typed text only. Guests answer by voice (ruling of 00:10); speech-recogniser errors are not tested.
- One mock hotel, lists of 5 to 14 entries; two thirds of the blind set's entry mentions appear in some training list.
  The gain was about the same on entries never seen in training (66% to 77%), but only for this one hotel.
- One adapter, one seed, one run, 400 examples, no search over settings; the cosine schedule did not finish.
- Base and tuned ran on different machines (laptop Vulkan, Studio Metal). The machine check covers the 176 changed rows.
- The tuned reader was tested with the adapter always on in its own server; scale 0 plus a per-request field in a
  shared server was not tested on the blind set.
- The 70B and gateway 8B ran off our premises at unknown precision, on a prompt tuned for the 8B, and without the
  red-team set.
- The screen check used run 2's prompt, not tonight's rebuilt `src/hemy/prompts.py`, and not the porter's code.
- The red team's hedges ("X or Y", 18 of 18 read as both) and negations ("not X", 6 of 12 credited) were found on the
  base 8B outside the blind set and were not run on the tuned reader or the 70B.

---

## Questions for the captain (each with a recommendation)

1. **Switch the adapter on in the product (restart the laptop's model server)?** Recommendation: no. The tuned reader
   is NO-GO, and always on it doubles the screen's false alarms. Keep the base model for every job on Saturday.
2. **May the shadow words of Saturday's test be replayed through the tuned reader on our Mac Studio after the 12:00
   count?** Recommendation: yes, if the 18093 server is still up, before the shadow rows are deleted, and only on our
   own machines (never the gateway). It costs no product change and shows whether the 10-point gain holds on real speech.
3. **Run checkpoint 400 or a new fine-tune on this blind set?** Recommendation: no. The rule was one run; choosing a
   checkpoint after seeing blind results is training on the test. A new tuned reader needs a new blind set, ideally
   written by people.
4. **Keep the tuned server (Studio, port 18093) running?** Recommendation: only if question 2 is yes; otherwise stop it
   with the command above, to give the Studio back about 5 GB (its router serves every agent).
5. **Put the fine-tune on the core-task slide?** Recommendation: yes, one line, about 10 seconds: "base 8B 70%,
   fine-tuned 8B 80%, 70B 88%; bar 85%; only the 70B passed, with pricing, off-premise." It answers "where Apertus
   reaches its limits" with our own numbers: tuning helps, size decides.
6. **What after the event?** Recommendation: training rows for hedged lists and bare category words, then a new blind
   set; in parallel, price a local server that can hold a 4-bit 70B. Not before the 08:30 test.

---

## Files

- `bench/ft/TRAIN-LOG.md` (training and checkpoint choice), `bench/ft/RESULTS-TUNED.md` (tuned blind run),
  `bench/ft/RESULTS-GATEWAY.md` (8B and 70B on the gateway), `bench/ft/AUDIT.md` (leak audit), `bench/RESULTS.md`
  (base verdict).
- Runs: `bench/runs/blind/`, `bench/runs/tuned-reader1-ckpt200/`, `bench/ft/runs/gw-8b-blind/`,
  `bench/ft/runs/gw-70b-blind/`, `bench/ft/runs/base-studio-subset/`.
- Adapter copies: `bench/ft/adapter/` (checkpoint 200 chosen; checkpoint 400 GGUF kept, sha256 `870deac3...37a4`, never
  run on the blind set).
- My recount script: `/tmp/claude-1000/s/965696757333/scratchpad/fr/recount.py` (reads rows only).
