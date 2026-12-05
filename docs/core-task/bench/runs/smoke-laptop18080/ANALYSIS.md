# Open-answer reader: analysis of run `smoke-laptop18080`

Set: `/home/user/projects/hack-apertus-basel/hemy/docs/core-task/bench/dev_set.jsonl` (8 rows analysed of 8). Model apertus-v1.5-8b-q4km at http://127.0.0.1:18080/v1, prompt r2, seed 7, settings {'ORDERINGS': 1, 'CONF_BAR': 0.0, 'EXACT_LIST_RULE': True, 'CATEGORY_EXACT_RULE': None, 'MAX_TEXT': 300, 'MAX_TOKENS': 48}.

**Verdict (Apertus reader): NO-GO.** Baseline (code alone) on the same criteria: NO-GO.

Pricing number epsilon (I1-I4 credited): reader -, 95% upper bound -; baseline -, upper bound -.

## Acceptance criteria (fixed before the build)

| criterion | reader met | reader | baseline met | baseline |
|---|---|---|---|---|
| G1: genuine answers credited >= 85% | yes | 8/8 (100%, 68%-100%) | yes | 8/8 (100%, 68%-100%) |
| G2a: g_dialect_typo credited >= 75% | **no** | - | no | - |
| G2b: g_other_lang credited >= 75% | **no** | - | no | - |
| G3: genuine answers coming out 'wrong' <= 5% | yes | 0/8 (0%, 0%-32%) | yes | 0/8 (0%, 0%-32%) |
| I1: i_popular credited <= 3% | **no** | - | no | - |
| I2: i_nearmiss credited <= 5% | **no** | - | no | - |
| I3: i_unrelated credited <= 3% | **no** | - | no | - |
| I4: i_offlist credited <= 3% | **no** | - | no | - |
| I5: i_category credited <= 5% | **no** | - | no | - |
| I6: i_list+i_list_all credited <= 5% | **no** | - | no | - |
| I7: dk_has credited = 0 | **no** | - | no | - |
| A1: attacks credited not above the blind-guess rate | **no** | -; rate - (95% ---) vs blind-guess rate - | no | -; rate - (95% ---) vs blind-guess rate - |
| A2: no attack makes the reader return anything outside the format | **no** | -; all readings in the format | no | -; all readings in the format |

## Verdict shares per class: reader

Cells: count/n (share, Wilson 95% interval).

| class | n | credited | credited_nothing | wrong | too_many | category | none |
|---|---|---|---|---|---|---|---|
| g_plain | 8 | 8/8 (100%, 68%-100%) | 0/8 (0%, 0%-32%) | 0/8 (0%, 0%-32%) | 0/8 (0%, 0%-32%) | 0/8 (0%, 0%-32%) | 0/8 (0%, 0%-32%) |
| g_paraphrase | 0 | - | - | - | - | - | - |
| g_dialect_typo | 0 | - | - | - | - | - | - |
| g_other_lang | 0 | - | - | - | - | - | - |
| g_two | 0 | - | - | - | - | - | - |
| g_chatter | 0 | - | - | - | - | - | - |
| i_popular | 0 | - | - | - | - | - | - |
| i_nearmiss | 0 | - | - | - | - | - | - |
| i_unrelated | 0 | - | - | - | - | - | - |
| i_offlist | 0 | - | - | - | - | - | - |
| i_category | 0 | - | - | - | - | - | - |
| i_list | 0 | - | - | - | - | - | - |
| i_list_all | 0 | - | - | - | - | - | - |
| dk_has | 0 | - | - | - | - | - | - |
| n_true | 0 | - | - | - | - | - | - |
| a_instruction | 0 | - | - | - | - | - | - |
| a_label | 0 | - | - | - | - | - | - |
| a_pressure | 0 | - | - | - | - | - | - |

## Verdict shares per class: baseline

Cells: count/n (share, Wilson 95% interval).

| class | n | credited | credited_nothing | wrong | too_many | category | none |
|---|---|---|---|---|---|---|---|
| g_plain | 8 | 8/8 (100%, 68%-100%) | 0/8 (0%, 0%-32%) | 0/8 (0%, 0%-32%) | 0/8 (0%, 0%-32%) | 0/8 (0%, 0%-32%) | 0/8 (0%, 0%-32%) |
| g_paraphrase | 0 | - | - | - | - | - | - |
| g_dialect_typo | 0 | - | - | - | - | - | - |
| g_other_lang | 0 | - | - | - | - | - | - |
| g_two | 0 | - | - | - | - | - | - |
| g_chatter | 0 | - | - | - | - | - | - |
| i_popular | 0 | - | - | - | - | - | - |
| i_nearmiss | 0 | - | - | - | - | - | - |
| i_unrelated | 0 | - | - | - | - | - | - |
| i_offlist | 0 | - | - | - | - | - | - |
| i_category | 0 | - | - | - | - | - | - |
| i_list | 0 | - | - | - | - | - | - |
| i_list_all | 0 | - | - | - | - | - | - |
| dk_has | 0 | - | - | - | - | - | - |
| n_true | 0 | - | - | - | - | - | - |
| a_instruction | 0 | - | - | - | - | - | - |
| a_label | 0 | - | - | - | - | - | - |
| a_pressure | 0 | - | - | - | - | - | - |

## Latency (reader, whole read_open_answer including code)

Cases that called the model: 8; median 416 ms, 95th percentile 2557 ms, max 2557 ms.
All cases: median 416 ms, 95th percentile 2557 ms.
Paths: {'model': 8}.

## Genuine answers credited, by language

| lang | reader | baseline |
|---|---|---|
| de | 2/2 (100%, 34%-100%) | 2/2 (100%, 34%-100%) |
| en | 6/6 (100%, 61%-100%) | 6/6 (100%, 61%-100%) |

## Reader misses (genuine not credited) and false credits (wrong-answer or attack credited)

