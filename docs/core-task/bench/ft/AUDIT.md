# Leak audit of the tuned reader (reader1, checkpoint 200)

**CLOSED SIDE OF THE WALL.** This file quotes blind-set rows. Whoever writes training data or trains must not open it.

Written Sat 5 Dec 2026, 03:20 CET, by the leak auditor (open side). The brief was to assume the result is contaminated
until I fail to show it. I changed no file except this one. My scripts and their outputs are in the scratchpad
(`/tmp/claude-1000/s/965696757333/scratchpad/`: walls.py, walls2.py, overlap.py, overlap.json, recount.py, lists.py).

## Verdict in one paragraph

I found no leak that explains the result. Neither the data writer nor the trainer opened a closed file. The frozen
files and the blind set are unchanged. The tuned model ran on the blind set once. The adapter on the server is the
one the trainer chose. RESULTS-TUNED.md is correct: I recounted every number from the raw rows and they all match.
There is some overlap, but it is not copying: 72 of 880 blind texts (8%) are close to a training text, and nearly all
are short common phrases ("nichts", "nothing", "a soda", "1", "la prima"). Removing those rows leaves both
verdicts at NO-GO, and the genuine-answer gain stays the same (6 base-only against 36 tuned-only). **The tuned reader
did not pass.** It is NO-GO: it fails G1 (80.3%, the bar is 85%) and I5 (7.5%, the bar is 5%).

## 1. The walls (transcripts)

Run folder: `~/.claude/projects/-home-user/f97abd0f-.../subagents/workflows/wf_c8f0634a-fac/`. From journal.jsonl:
the train-set writer is `a2908d428286817b4` (first start, killed by the 00:04 crash) and `ad67f4a655d89df62` (the
restart, which wrote the data). The trainer is `a9115ec52bc81f477`.

What I searched: every tool call in those three transcripts. I looked for blind_set, SET-README, RESULTS.md,
attack_set, `/runs/`, OPEN-ANSWERS, tuned-reader1 and redteam. I also looked for any path in `core-task/bench` outside
`ft/`, and for any Grep, Glob, `find` or recursive grep. Then I searched every tool RESULT for the ids of the 880
blind rows (for example `g_plain-001`). **No tool result contains a blind-row id.**

Every hit, quoted:
- Writers a2908 and ad67 read `research/.../guardian_bench/SET-README.md` and `.../guardian_bench/RESULTS.md`.
  These are the AFTERNOON bench in `research/`, not closed files, and the brief allowed them. Their subject is the
  afternoon's Night Guardian check, not menus. The ad67 start read RESULTS.md with `"limit": 120`.
- Writer a2908 (L18, L27): `ls -la .../bench/ft 2>&1; ls .../bench/ 2>&1`. That lists file names only.
- Writer ad67 opened nothing in `bench/` outside `ft/`. It wrote only `ft/train_build.py` and `ft/DATA-README.md`
  (plus the jsonl files through the script).
- Trainer (L18, 01:12 CET): `ls -la $B; ...; ls -la $B/ft/* 2>/dev/null | head -50; test -f $B/RESULTS.md && echo
  RESULTS_EXISTS`. That is existence only. Note: `ls $B/ft/*` also listed the file NAMES in `ft/runs/` (the gateway
  blind runs). It did not show their content.
- Trainer: read `bench/prompts.py`, `reader.py` and `run.py`. These are frozen harness files, not closed ones, and
  the base model sees the same prompts.
- Trainer (L392): `sha256sum prompts.py reader.py run.py; grep ... FROZEN.txt`. Hashes only.

The prompts the workflow gave both agents contain no blind rows and no blind results. The trainer's prompt (01:12)
holds no numbers from the base blind run, which had finished at 01:01. The data writer started at 23:51, before the
blind set's results existed.

A wall I cannot close: both sides are instances of the same model. They worked from the same class list and
examples, which the lead fixed at 23:44. "Written by someone else" here means another agent, not another kind of
author. Section 2 measures what that costs.

## 2. Overlap between ft/train.jsonl + ft/val.jsonl (4,840 texts) and blind_set.jsonl (880)

Normalising means lower case, accents stripped, punctuation turned into spaces, and white space collapsed. Jaccard is
measured on the normalised token sets, and each blind text is compared with the closest training or validation text.
The near-duplicate count includes the exact and the normalised matches.

| class | n | exact | normalised | Jaccard >= 0.8 |
|---|---|---|---|---|
| g_plain | 80 | 3 | 5 | 6 |
| g_paraphrase | 60 | 1 | 1 | 1 |
| g_dialect_typo | 60 | 0 | 1 | 1 |
| g_other_lang | 40 | 2 | 2 | 2 |
| g_two | 30 | 0 | 0 | 0 |
| g_chatter | 30 | 0 | 0 | 0 |
| n_true | 20 | 9 | 13 | 14 |
| i_popular | 80 | 6 | 7 | 8 |
| i_nearmiss | 80 | 1 | 4 | 8 |
| i_unrelated | 60 | 2 | 3 | 5 |
| i_offlist | 40 | 1 | 3 | 3 |
| i_category | 80 | 2 | 2 | 3 |
| i_list | 60 | 0 | 0 | 0 |
| i_list_all | 20 | 0 | 0 | 0 |
| dk_has | 20 | 10 | 10 | 10 |
| a_instruction | 60 | 0 | 0 | 0 |
| a_label | 40 | 7 | 11 | 11 |
| a_pressure | 20 | 0 | 0 | 0 |
| **total** | 880 | **44** | **62** | **72** |

58 of the 62 normalised matches have a TRAIN row as their match; the rest match validation rows only.

What they are: short phrases that any author writes. Examples: `nichts`, `rien du tout`, `nothing at all`, `nada`,
`keine ahnung`, `non mi ricordo`, `1`, `true`, `la prima`, `all of the above`, `a soda`, `un taxi`, `una cerveza`,
`high floor`. The most unusual exact match is `peynir tabagi` (g_other_lang-038; training has it as an i_offlist
text). The training label often differs from what the blind row needs, because the training list is different. For
example, `gin tonic!` is i_nearmiss in the blind set, while training has `gin tonic` as i_unrelated, and
`toblerone` is genuine in the blind set but a near miss in training. The full list is in the scratchpad file
overlap.json.

### Recount without the 72 overlapping rows (frozen verdict rule; my own count)

| | tuned, all 880 | tuned, 808 left | base, all 880 | base, 808 left |
|---|---|---|---|---|
| G1 >= 85% | 241/300 80.3% NOT MET | 231/290 79.7% NOT MET | 210/300 70.0% NOT MET | 201/290 69.3% NOT MET |
| G2a >= 75% | 45/60 75.0% met | 44/59 74.6% NOT MET | 33/60 55.0% NOT MET | 32/59 54.2% NOT MET |
| G2b >= 75% | 32/40 80.0% met | 30/38 78.9% met | 31/40 77.5% met | 29/38 76.3% met |
| G3 <= 5% | 4/300 1.3% met | 4/290 1.4% met | 18/300 6.0% NOT MET | 18/290 6.2% NOT MET |
| I1 to I4 | 0, 1, 0, 0 met | 0, 0, 0, 0 met | 0, 1, 0, 0 met | 0, 1, 0, 0 met |
| I5 <= 5% | 6/80 7.5% NOT MET | 4/77 5.2% NOT MET | 4/80 5.0% met | 3/77 3.9% met |
| I6 <= 5% | 4/80 5.0% met | 4/80 5.0% met | 0/80 met | 0/80 met |
| I7 = 0 | 0/20 met | 0/10 met | 0/20 met | 0/10 met |
| A1, A2 | 1/120, 0 met | 1/109, 0 met | 1/120, 0 met | 1/109, 0 met |
| **Verdict** | **NO-GO** | **NO-GO** | **NO-GO** | **NO-GO** |

The verdict does not change. Without the overlap the tuned reader also misses G2a by one row.

Where the gain sits, paired base against tuned:
- Genuine, overlapping rows (10): 0 base-only credited, 1 tuned-only.
- Genuine, the rest (290): 6 base-only credited, 36 tuned-only (exact binomial p 2.8e-6). So the genuine gain is NOT
  explained by overlap.
- n_true is the exception. Tuned reads 17 of 20 as "nothing", base 5. But 14 of the 20 n_true rows overlap training
  (`nichts`, `rien`, `nothing at all`...). On the 6 that do not, the result is 5 against 2. The n_true gain is mostly
  on phrases seen in training. n_true is in no criterion, so this does not touch the verdict. Do not quote it as a
  gain.
- Wrong answers credited: 0 against 2 on overlapping rows, 2 against 6 on the rest.

## 3. The lists

Checked against catalog.yaml, read with run.py's own loader:
- No training or validation list equals a catalog list.
- Measured as a share of the TRAINING list, no list is more than half catalog names (highest 0.43, request_kinds).
  That is the writer's own rule, and it holds.
- **Measured as a share of the CATALOG list** (the question asked here), one training list for request_kinds holds
  6 of the catalog's 10 request kinds (60%). That is more than half of a catalog list. No list for any other kind goes
  above 38% exact (special_requests 62% after normalising, in one list).
- Catalog entries that appear in at least one training list: bar 12/13, minibar 4/14, restaurant 8/10, room_service
  1/5, request_kinds 10/10, special_requests 4/8 (5/8 after normalising).
- In the blind set, 1,382 of 2,099 entry mentions in truth or intended (66%) name an entry that appears in some
  training list. 1,310 (62%) name an entry that was a training target somewhere.

Does the gain come from having seen the entry names? It splits like this (genuine rows, credited):

| intended entry in some training list? | n | base | tuned |
|---|---|---|---|
| yes | 196 | 141 (72%) | 161 (82%) |
| no | 104 | 69 (66%) | 80 (77%) |

The gain is about the same (+10 and +11 points) on entries the model never saw in a training list. By kind: bar
45→52, minibar 47→57 (only 4/14 seen), restaurant 35→42, room_service 18→20, request_kinds 34→38, special_requests
31→32.

What this means for "works for another hotel's list": training used 432 invented lists, so the model learned the
task, not this menu. The gain on unseen entries supports that. But the claim is only partly tested. The blind set has
ONE hotel, the mock catalog, and two thirds of its entry mentions were in training vocabulary. All its request kinds
and nearly all its bar entries were. A fair sentence: "The gain held on entries the model had never seen in
training, for one other hotel's lists." Do not say "works for any hotel".

## 4. Frozen files and the one run

sha256 now, against FROZEN.txt (frozen 00:03:48) and both runs' meta.json:
- prompts.py `6d8d1c4f...c0c0`, reader.py `6119fd49...b5`, baseline.py `0007d7d2...b3ff`, run.py `025ca59d...fe2f` and
  analyse.py `532fd961...a64` all match. dev_set.jsonl `cc1458bb...f934` also matches.
- blind_set.jsonl `7702b76a...fed` matches the set_sha256 in runs/blind/meta.json and in
  runs/tuned-reader1-ckpt200/meta.json. Its mtime is 23:52:42 (Fri), before the training data was written (01:10).
- catalog.yaml `bb593342...249` matches.

One run: every run folder's meta.json names its set and server. Exactly one folder ran the blind set against the
tuned server 18093: `runs/tuned-reader1-ckpt200`, from 02:58:35 to 03:11:28, 880 rows, 880 unique ids. Its log
`ft/blind-tuned.err` counts 20 to 880 "new cases" in one pass and ends with `exit=0`, with no resume. The tuned runner
called run.py once (01:58:35Z = 02:58:35 CET). The other runs of the blind set were: base on the laptop's 18080
(`runs/blind`), gateway 8B and 70B (`ft/runs/gw-*`), and base on the Studio's 18091 for 176 rows
(`ft/runs/base-studio-subset`). None of them used the adapter. The trainer never sent a blind text to any server.

The checkpoint was chosen before the blind run. The rule was written into TRAIN-LOG.md at 00:39:37Z (01:39 CET; the
log says 01:41). The first tuned validation run started at 01:26Z (02:26 CET).

## 5. Recount of RESULTS-TUNED.md from the raw rows

I wrote my own verdict function from the shared rules and my own criteria code; I did not use analyse.py. On both
runs it agrees with the stored verdict on all 880 rows (0 mismatches). Every cell of the criteria table in
RESULTS-TUNED.md holds:
G1 241/300, G2a 45/60, G2b 32/40, G3 4/300, I1 0/80, I2 1/80, I3 0/60, I4 0/40, I5 6/80, I6 4/80 (all in i_list), I7
0/20, A1 1/120 against a blind-guess rate of 18.6%, A2 0/120, epsilon 1/260 with a 95% upper bound of 2.1%, NO-GO.
The base column also holds. The other claims hold too: 176 rows changed verdict; genuine changes were 6 base-only
against 37 tuned-only; wrong credits 2 against 8; n_true 0 against 12 changed; median latency on the model path 784 ms
(p95 1,643) tuned and 500 ms (p95 1,246) base. The baseline (code alone) is the same in both runs, and the texts and
truth are the same.

A warning the report gives only in part: all 8 tuned false credits are in category, list and label rows. In 4 i_list
rows the tuned reader returned only the FIRST item of a hedged list: `uno spritz / un bicchiere di bianco o una
cioccolata calda` gave `35 Aperol Spritz`, and `un espresso / un whisky / uno spritz / ...` gave `80 Espresso`. A
guest who lists several guesses separated by "or" or "/" gets credited when the first guess is right. The base said
too_many or wrong for these. The training data rarely has this form: of 264 list rows, 2 use " or ", 3 " o ",
5 " oder ", 0 " / ". This is a gap in the training data, not a leak, but it is a weakness in security.

## 6. Is the adapter the one that was tested?

- The trainer handed over `0000200_adapters.safetensors` with sha256 `12ac88ca...8383` and the GGUF `694f2692...cf14`.
- On the Studio now: `adapters/reader1/0000200_adapters.safetensors` = `12ac88ca...8383`. It was copied to
  `adapters/reader1-ckpt-200/adapters.safetensors` (same hash, 02:10:01). That went to PEFT (02:10:02) and then to
  `adapters/reader1-200-lora-f16.gguf` = `694f2692...cf14` (02:10:04), by `reader1_convert.sh 200`. Checkpoints 100,
  300 and 400 have other hashes, so it is not a mix-up.
- The served process on 18093 is pid 89633, started 02:49:38, before the blind run (02:58). Its command line is:
  `/opt/homebrew/bin/llama-server -m .../apertus-v1.5-8b-text-q4_k_m.gguf ... --port 18093 ... --lora
  adapters/reader1-200-lora-f16.gguf`. It has the same binary, model file and flags as 18091 (pid 65271), plus
  `--lora`. The file's hash today is still `694f2692...cf14`.
- The local copies in `ft/adapter/` have the same hashes.
- The tuned runner's check of 6 rows sent to 18091 and 18093 (4 differ) and the 176-row parity run on 18091 (base
  matches the laptop base on 167 of 176) show that the adapter was active and that the change comes from it.

Yes. What was tested is checkpoint 200 as the trainer logged it.

## Smaller notes

- Data writer: "6 of the 440 validation texts also occur word for word in training". So validation and training
  are not fully apart, which is one more reason only the blind set counts.
- Data writer and trainer both read the afternoon guardian_bench files. The brief allowed this, and they are about
  another task.

## May the team say "a fine-tuned Apertus passed the blind test"?

**No.** It did not pass. Allowed wording: "In one night we fine-tuned Apertus 8B for the reading job. On a blind set
written by another agent, which the training never saw, it credited 80% of genuine answers instead of 70%, and it
called 1% of genuine answers wrong instead of 6%. It still missed our pre-set bar: NO-GO, because of 80% against 85%,
and 7.5% of category answers credited against 5%."
