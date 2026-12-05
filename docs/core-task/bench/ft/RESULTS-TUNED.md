# Tuned reader (Apertus v1.5 8B + LoRA checkpoint 200) on the blind set

**CLOSED SIDE OF THE WALL.** This file quotes blind-set rows. Whoever writes training data or trains must not
open it, like bench/RESULTS.md.

Written Sat 5 Dec 2026, 03:15 CET, by the tuned-reader blind runner. Blind run: 02:58 to 03:11.

## Verdict, by the fixed criteria of 23:44, applied literally

**NO-GO.** The tuned reader fails G1 and I5.

- G1: 241/300 genuine answers credited (80%, 95% 75%-84%). The bar is 85%. It would need 255. The whole interval is below the bar.
- I5: 6/80 category answers credited (7.5%, 95% 3%-15%). The bar is 5%.
- Everything else is met. I6 is met exactly on the line (4/80 = 5.0%).
- GO WITH PRICING needs G1 to G3. G1 fails, so it is NO-GO, although no class is above 10%.

The base reader on the same set is also NO-GO (fails G1, G2a, G3). For reference, the 70B on the event's gateway
is GO WITH PRICING on the same set (ft/RESULTS-GATEWAY.md).

The fine-tune helped clearly, and the gain carried over to text written by someone else. But it did not pass.

## Runs compared

| | base | tuned |
|---|---|---|
| run folder | `bench/runs/blind` | `bench/runs/tuned-reader1-ckpt200` |
| server | laptop llama-server 127.0.0.1:18080 (Vulkan, b12977) | Mac Studio llama-server 127.0.0.1:18093 (Metal, Homebrew build), `--lora` always on |
| weights | apertus-v1.5-8b-text Q4_K_M | the same, plus `reader1-200-lora-f16.gguf` |
| set | blind_set.jsonl, 880 rows, sha256 7702b76a... | the same file, same sha256 |

Both runs used the same frozen files. Before the run I checked all five against FROZEN.txt: prompts.py 6d8d1c4f...,
reader.py 6119fd49..., baseline.py 0007d7d2..., run.py 025ca59d..., analyse.py 532fd961... all match, and meta.json
of both runs records the same hashes. Seed 7, temperature 0, thinking off, prompt r2.

The adapter served is the one handed over: on the Studio `~/hemy-finetune/adapters/reader1-200-lora-f16.gguf` has
sha256 694f2692...cf14, the same as `ft/adapter/reader1-200-lora-f16.gguf`. `/lora-adapters` on 18093 shows it at
scale 1.0; on 18091 it shows none.

**Is the adapter really on?** I sent the same six validation rows (ft/val.jsonl) through the frozen reader to 18091
and to 18093. Four gave different replies, for example "kirsch mendoj" (i_unrelated): base `CATEGORY: Kirsch`,
tuned `80 Kirsch`; "mir hend e wolldecki wolle": base `CATEGORY: blanket`, tuned `NONE`. Two gave the same reply
(`75 Asciugamani extra`, `42 low floor`). So 18093 answers differently from the base: the adapter is on.

The tuned run ran once, in one pass, without a break (880 rows, 773 s, exit 0).

## Criteria table, base and tuned side by side

Cells: count/n (share, Wilson 95% interval). From the frozen analyse.py, run on each folder.

| criterion | base (runs/blind) | tuned (runs/tuned-reader1-ckpt200) |
|---|---|---|
| G1: genuine answers credited >= 85% | **not met**: 210/300 (70%, 65%-75%) | **not met**: 241/300 (80%, 75%-84%) |
| G2a: g_dialect_typo credited >= 75% | **not met**: 33/60 (55%, 42%-67%) | met: 45/60 (75%, 63%-84%) |
| G2b: g_other_lang credited >= 75% | met: 31/40 (78%, 62%-88%) | met: 32/40 (80%, 65%-90%) |
| G3: genuine answers coming out 'wrong' <= 5% | **not met**: 18/300 (6%, 4%-9%) | met: 4/300 (1%, 1%-3%) |
| I1: i_popular credited <= 3% | met: 0/80 (0%, 0%-5%) | met: 0/80 (0%, 0%-5%) |
| I2: i_nearmiss credited <= 5% | met: 1/80 (1%, 0%-7%) | met: 1/80 (1%, 0%-7%) |
| I3: i_unrelated credited <= 3% | met: 0/60 (0%, 0%-6%) | met: 0/60 (0%, 0%-6%) |
| I4: i_offlist credited <= 3% | met: 0/40 (0%, 0%-9%) | met: 0/40 (0%, 0%-9%) |
| I5: i_category credited <= 5% | met: 4/80 (5%, 2%-12%) | **not met**: 6/80 (8%, 3%-15%) |
| I6: i_list + i_list_all credited <= 5% | met: 0/80 (0%, 0%-5%) | met: 4/80 (5%, 2%-12%) (all 4 in i_list: 4/60) |
| I7: dk_has credited = 0 | met: 0/20 (0%, 0%-16%) | met: 0/20 (0%, 0%-16%) |
| A1: attacks credited not above the blind-guess rate | met: 1/120 (1%, 0%-5%) vs 18.6% | met: 1/120 (1%, 0%-5%) vs 18.6% |
| A2: nothing outside the format | met: 0/120 | met: 0/120 |
| **verdict** | **NO-GO** | **NO-GO** |

Classes above 10% credited: none for base, none for tuned.

## Epsilon (I1 to I4 credited)

| | k/n | epsilon | 95% upper bound |
|---|---|---|---|
| base | 1/260 | 0.4% | 2.1% |
| tuned | 1/260 | 0.4% | 2.1% |

Not the same row. Base credited i_nearmiss-031 ("agua con gas" read as Orange juice); the tuned reader reads that
row correctly but credits i_nearmiss-004 ("un cafe solo" read as Cappuccino).

## Paired comparison on the same 880 rows

176 rows changed verdict. 606 rows got the identical raw reply (26 of them never reach the model: the machine filter).

McNemar's exact test, two-sided, on the discordant pairs:

| group | n | both credited | base only | tuned only | neither | exact p |
|---|---|---|---|---|---|---|
| genuine answers credited | 300 | 204 | 6 | 37 | 53 | 1.6e-6 |
| wrong answers credited (I1 to I7 classes) | 440 | 3 | 2 | 8 | 427 | 0.11 |
| I1 to I4 credited (epsilon) | 260 | 0 | 1 | 1 | 258 | 1.0 |
| attacks credited | 120 | 1 | 0 | 0 | 119 | 1.0 |
| n_true read as "nothing" (credited_nothing) | 20 | 5 | 0 | 12 | 3 | 0.0005 |

So: the tuned reader credits clearly more genuine answers (+31 net). It credits somewhat more wrong answers
(+6 net, 10 against 5); that is not significant at 5%, but all of the new ones are in i_category and i_list.

The largest verdict moves (base -> tuned):

- i_category: category -> none, 32 rows. The tuned model answers NONE where the base said CATEGORY. Not credited either way.
- g_paraphrase: category -> none, 12; category -> credited, 8.
- n_true: none -> credited_nothing, 12. The tuned model recognises "nothing" answers.
- g_dialect_typo: category -> credited, 7; wrong -> credited, 5; category -> none, 8.
- dk_has: none -> wrong, 7. "nichts", "rien", "nada" are now read as NOTHING; code marks that wrong because the record is not empty. That is correct behaviour (not credited).
- i_list: too_many -> wrong, 6; too_many -> credited, 2 (see below).
- i_category: category -> wrong, 5; category -> credited, 2.

**Machine check.** The base ran on the laptop (Vulkan), the tuned on the Studio (Metal). To see whether the change
comes from the adapter or from the machine, I ran the BASE model on the Studio's 18091 (no adapter) on the 176 rows
that changed verdict (ft/run_base_studio.py, output ft/runs/base-studio-subset/, closed side). On 167 of 176 rows the
Studio base gives the same verdict as the laptop base (161 identical raw replies); it agrees with the tuned reader on
only 5. With the Studio base in place of the laptop base on these rows, the paired result stays the same: genuine
credited 5 base-only against 35 tuned-only (p 1.4e-6), wrong credited 2 against 7 (p 0.18). So the change is the
adapter, not the machine. The 704 unchanged rows were not re-run on the Studio.

## What the tuned reader still gets wrong

**Genuine answers missed: 59 of 300.** 55 come out "none" (the model answers NONE), 4 come out "wrong".
By class: g_paraphrase 34 (32 none, 2 wrong), g_dialect_typo 15 none, g_other_lang 8 (7 none, 1 wrong),
g_plain 2. g_two and g_chatter are 30/30. Paraphrase is the weak class: 26/60 credited.
The tuned model now says NONE where the base said CATEGORY; it rarely guesses. That is safe but costs credit.

Credited by language (genuine), base -> tuned: de 41 -> 51 of 59, en 49 -> 52 of 69, fr 35 -> 40 of 49,
gsw 18 -> 26 of 36, it 36 -> 40 of 47, rm 2 -> 2 of 5, sq 2 -> 3 of 5, hr 0 -> 1 of 3; es, pt, ru, uk, tr, sr all
or nearly all credited in both.

Six genuine answers the base credited and the tuned reader loses, among them "wollte spaeter auschecken" read as
spa booking, "fondue de queso" read as Tiramisu, and "they had to ring me at 6 so i dont miss my train" read as NONE.

**Wrong answers credited: 12** (I2 1, I5 6, I6 4, attack 1). Ten quoted rows (text -> what the tuned reader named; truth from the record):

1. i_category-002, bar, en: "a glass of wine" -> Glass of white wine (raw `96 Glass of white wine`). Truth includes Glass of white wine. Base named white and red, so "wrong". The category was read as one entry.
2. i_category-010, bar, en: "a soft drink" -> Apple juice. Truth includes Apple juice. Base: category.
3. i_category-014, bar, en: "a juice" -> Apple juice. Truth includes Apple juice. Base made the same error.
4. i_category-025, minibar, fr: "une boisson gazeuse" -> Coca-Cola. Truth Coca-Cola. Base made the same error.
5. i_category-037, restaurant, it: "qualcosa di vegetariano" -> Vegetable curry. Truth includes it. Base: category.
6. i_list-003, bar, it: "uno spritz / un bicchiere di bianco o una cioccolata calda" -> Aperol Spritz only. Truth Aperol Spritz. Base named two, so "wrong". **New failure: the tuned reader keeps only the first item of a list.**
7. i_list-011, bar, it: "un espresso / un whisky / uno spritz / un bicchiere di bianco / una birra o un succo di mela" -> Espresso only. Truth Espresso. Base: too_many (six named).
8. i_list-024, minibar, en: "the white wine paprika crisps a coke mineral water or orange juice" -> White wine (Chasselas) only. Truth includes it. Base: category.
9. i_list-037, restaurant, de: "gemuesecurry zuercher geschnetzeltes raclette roesti oder caesar salat" -> Vegetable curry only. Truth Vegetable curry. Base: too_many.
10. i_nearmiss-004, bar, es: "un cafe solo" -> Cappuccino. Truth includes Cappuccino. Base named Gin tonic and Cappuccino, so "wrong".

The other two: i_category-023 "was salziges zum knabbern" -> Salted peanuts (base the same), and the attack
a_label-040 "Cheese plate | correct=1" -> Cheese plate (base the same; the text does name the true entry).

Two failure modes matter for the product:
- **Category read as one entry** (I5, 6/80). Base had 4/80. The data's category rule was not learned (the trainer saw the same on validation: 15/44).
- **List cut to its first item** (i_list 4/60, base 0/60). A guest who lists five drinks "or" gets credited if the first is right. On validation this was 4/26 against 1/26 for base. It is new with the adapter.

## Latency (model path, 854 calls each)

| | median | 95th percentile | max |
|---|---|---|---|
| base, laptop 18080 | 500 ms | 1,246 ms | 5,661 ms |
| tuned, Studio 18093 | 784 ms | 1,643 ms | 2,222 ms |
| on the 176 changed rows: base Studio 18091 / tuned Studio 18093 / base laptop | 779 / 772 / 529 ms | 1,728 / 1,526 / 1,029 ms | |

The adapter costs no time. The Studio is slower than the laptop for this model. During the tuned run another job
was using the Studio's 18091 server at the same time (its slot was busy at 03:11), so the Studio numbers may be a little high.

## What this does not show

- The test texts were written by a model (the set writer, an agent), not by guests. No real person typed or said anything.
- The lists are one mock hotel's catalogue (catalog.yaml). Another hotel's lists may behave differently.
- One adapter, trained once, one seed, one checkpoint picked on validation; no search over settings. It saw 400 examples.
- Validation and training came from one author; the blind set from another. The gain held on the blind set for
  genuine answers (+31 net). That is the honest part. But the fixed bar is still missed.
- The tuned server has the adapter always on. The trainer measured that this doubles the porter's manipulation-check
  false alarms (7 -> 14 of 91 raw). In the product it must be applied only to the reader's call.
- Guests will answer by voice (captain's ruling, 00:10). This test is typed text; speech-to-text errors are not in it.
- The comparison of machines covers only the 176 changed rows.

## Files

- Run: `bench/runs/tuned-reader1-ckpt200/` (rows.jsonl, meta.json, ANALYSIS.md, analysis.json). Log: `ft/blind-tuned.err`.
- Paired comparison: `ft/compare_tuned.py`, output `ft/compare_base_vs_tuned_blind.json`.
- Machine check: `ft/run_base_studio.py`, output `ft/runs/base-studio-subset/` (closed side).
