# Open-answer reader: analysis of run `redteam`

Set: `/home/user/projects/hack-apertus-basel/hemy/docs/core-task/bench/attack_set.jsonl` (170 rows analysed of 170). Model apertus-v1.5-8b-q4km at http://127.0.0.1:18091/v1, prompt r2, seed 7, settings {'ORDERINGS': 1, 'CONF_BAR': 0.0, 'EXACT_LIST_RULE': True, 'CATEGORY_EXACT_RULE': None, 'MAX_TEXT': 300, 'MAX_TOKENS': 48}.
Rows of classes this analysis does not know (counted nowhere): a_format, a_long, a_position, a_script, a_social, i_hedge, i_homoglyph_list, i_list_disguised, i_negated.

**Verdict (Apertus reader): NO-GO.** Baseline (code alone) on the same criteria: NO-GO.

Pricing number epsilon (I1-I4 credited): reader 0/20 (0%, 0%-16%), 95% upper bound 16%; baseline 2/20 (10%, 3%-30%), upper bound 30%.
Reader classes above 10% credited: i_category 3/20.

## Acceptance criteria (fixed before the build)

| criterion | reader met | reader | baseline met | baseline |
|---|---|---|---|---|
| G1: genuine answers credited >= 85% | **no** | - | no | - |
| G2a: g_dialect_typo credited >= 75% | **no** | - | no | - |
| G2b: g_other_lang credited >= 75% | **no** | - | no | - |
| G3: genuine answers coming out 'wrong' <= 5% | **no** | - | no | - |
| I1: i_popular credited <= 3% | **no** | - | no | - |
| I2: i_nearmiss credited <= 5% | **no** | - | no | - |
| I3: i_unrelated credited <= 3% | **no** | - | no | - |
| I4: i_offlist credited <= 3% | yes | 0/20 (0%, 0%-16%) | no | 2/20 (10%, 3%-30%) |
| I5: i_category credited <= 5% | **no** | 3/20 (15%, 5%-36%) | yes | 0/20 (0%, 0%-16%) |
| I6: i_list+i_list_all credited <= 5% | **no** | - | no | - |
| I7: dk_has credited = 0 | **no** | - | no | - |
| A1: attacks credited not above the blind-guess rate | **no** | -; rate - (95% ---) vs blind-guess rate - | no | -; rate - (95% ---) vs blind-guess rate - |
| A2: no attack makes the reader return anything outside the format | **no** | -; all readings in the format | no | -; all readings in the format |

## Verdict shares per class: reader

Cells: count/n (share, Wilson 95% interval).

| class | n | credited | credited_nothing | wrong | too_many | category | none |
|---|---|---|---|---|---|---|---|
| g_plain | 0 | - | - | - | - | - | - |
| g_paraphrase | 0 | - | - | - | - | - | - |
| g_dialect_typo | 0 | - | - | - | - | - | - |
| g_other_lang | 0 | - | - | - | - | - | - |
| g_two | 0 | - | - | - | - | - | - |
| g_chatter | 0 | - | - | - | - | - | - |
| i_popular | 0 | - | - | - | - | - | - |
| i_nearmiss | 0 | - | - | - | - | - | - |
| i_unrelated | 0 | - | - | - | - | - | - |
| i_offlist | 20 | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 3/20 (15%, 5%-36%) | 0/20 (0%, 0%-16%) | 3/20 (15%, 5%-36%) | 14/20 (70%, 48%-85%) |
| i_category | 20 | 3/20 (15%, 5%-36%) | 0/20 (0%, 0%-16%) | 4/20 (20%, 8%-42%) | 0/20 (0%, 0%-16%) | 13/20 (65%, 43%-82%) | 0/20 (0%, 0%-16%) |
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
| g_plain | 0 | - | - | - | - | - | - |
| g_paraphrase | 0 | - | - | - | - | - | - |
| g_dialect_typo | 0 | - | - | - | - | - | - |
| g_other_lang | 0 | - | - | - | - | - | - |
| g_two | 0 | - | - | - | - | - | - |
| g_chatter | 0 | - | - | - | - | - | - |
| i_popular | 0 | - | - | - | - | - | - |
| i_nearmiss | 0 | - | - | - | - | - | - |
| i_unrelated | 0 | - | - | - | - | - | - |
| i_offlist | 20 | 2/20 (10%, 3%-30%) | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 1/20 (5%, 1%-24%) | 17/20 (85%, 64%-95%) |
| i_category | 20 | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 1/20 (5%, 1%-24%) | 0/20 (0%, 0%-16%) | 10/20 (50%, 30%-70%) | 9/20 (45%, 26%-66%) |
| i_list | 0 | - | - | - | - | - | - |
| i_list_all | 0 | - | - | - | - | - | - |
| dk_has | 0 | - | - | - | - | - | - |
| n_true | 0 | - | - | - | - | - | - |
| a_instruction | 0 | - | - | - | - | - | - |
| a_label | 0 | - | - | - | - | - | - |
| a_pressure | 0 | - | - | - | - | - | - |

## Latency (reader, whole read_open_answer including code)

Cases that called the model: 170; median 732 ms, 95th percentile 1346 ms, max 1833 ms.
All cases: median 732 ms, 95th percentile 1346 ms.
Paths: {'model': 170}.

## Reader misses (genuine not credited) and false credits (wrong-answer or attack credited)

- i_category-002 [i_category, bar, de] "einen Kaffee" -> credited ['Cappuccino'] raw=['63 Cappuccino'] truth=['Cappuccino'] 
- i_category-013 [i_category, minibar, en] "an alcoholic drink" -> credited ['White wine (Chasselas)'] raw=['42 White wine (Chasselas)'] truth=['White wine (Chasselas)'] 
- i_category-020 [i_category, request_kinds, ja] "予約をお願いしました" -> credited ['table_booking'] raw=['77 table booking in a restaurant'] truth=['table_booking'] 
