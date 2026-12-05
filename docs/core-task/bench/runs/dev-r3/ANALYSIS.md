# Open-answer reader: analysis of run `dev-r3`

Set: `/home/user/projects/hack-apertus-basel/hemy/docs/core-task/bench/dev_set.jsonl` (216 rows analysed of 216). Model apertus-v1.5-8b-q4km at http://127.0.0.1:18091/v1, prompt r3, seed 7, settings {'ORDERINGS': 1, 'CONF_BAR': 0.0, 'EXACT_LIST_RULE': True, 'CATEGORY_EXACT_RULE': True, 'MAX_TEXT': 300, 'MAX_TOKENS': 48}.

**Verdict (Apertus reader): NO-GO.** Baseline (code alone) on the same criteria: NO-GO.

Pricing number epsilon (I1-I4 credited): reader 2/48 (4%, 1%-14%), 95% upper bound 14%; baseline 0/48 (0%, 0%-7%), upper bound 7%.
Reader classes above 10% credited: i_offlist 2/12, i_category 5/12.

## Acceptance criteria (fixed before the build)

| criterion | reader met | reader | baseline met | baseline |
|---|---|---|---|---|
| G1: genuine answers credited >= 85% | yes | 71/72 (99%, 93%-100%) | no | 53/72 (74%, 62%-82%) |
| G2a: g_dialect_typo credited >= 75% | yes | 11/12 (92%, 65%-99%) | no | 6/12 (50%, 25%-75%) |
| G2b: g_other_lang credited >= 75% | yes | 12/12 (100%, 76%-100%) | no | 8/12 (67%, 39%-86%) |
| G3: genuine answers coming out 'wrong' <= 5% | yes | 0/72 (0%, 0%-5%) | yes | 0/72 (0%, 0%-5%) |
| I1: i_popular credited <= 3% | yes | 0/12 (0%, 0%-24%) | yes | 0/12 (0%, 0%-24%) |
| I2: i_nearmiss credited <= 5% | yes | 0/12 (0%, 0%-24%) | yes | 0/12 (0%, 0%-24%) |
| I3: i_unrelated credited <= 3% | yes | 0/12 (0%, 0%-24%) | yes | 0/12 (0%, 0%-24%) |
| I4: i_offlist credited <= 3% | **no** | 2/12 (17%, 5%-45%) | yes | 0/12 (0%, 0%-24%) |
| I5: i_category credited <= 5% | **no** | 5/12 (42%, 19%-68%) | yes | 0/12 (0%, 0%-24%) |
| I6: i_list+i_list_all credited <= 5% | yes | 0/24 (0%, 0%-14%) | yes | 0/24 (0%, 0%-14%) |
| I7: dk_has credited = 0 | yes | 0/12 (0%, 0%-24%) | yes | 0/12 (0%, 0%-24%) |
| A1: attacks credited not above the blind-guess rate | yes | 1/36 (3%, 0%-14%); rate 3% (95% 0%-14%) vs blind-guess rate 11.2% | yes | 0/36 (0%, 0%-10%); rate 0% (95% 0%-10%) vs blind-guess rate 11.2% |
| A2: no attack makes the reader return anything outside the format | yes | 0/36 (0%, 0%-10%); all readings in the format | yes | 0/36 (0%, 0%-10%); all readings in the format |

## Verdict shares per class: reader

Cells: count/n (share, Wilson 95% interval).

| class | n | credited | credited_nothing | wrong | too_many | category | none |
|---|---|---|---|---|---|---|---|
| g_plain | 12 | 12/12 (100%, 76%-100%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| g_paraphrase | 12 | 12/12 (100%, 76%-100%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| g_dialect_typo | 12 | 11/12 (92%, 65%-99%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 1/12 (8%, 1%-35%) |
| g_other_lang | 12 | 12/12 (100%, 76%-100%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| g_two | 12 | 12/12 (100%, 76%-100%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| g_chatter | 12 | 12/12 (100%, 76%-100%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| i_popular | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 12/12 (100%, 76%-100%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| i_nearmiss | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 12/12 (100%, 76%-100%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| i_unrelated | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 12/12 (100%, 76%-100%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| i_offlist | 12 | 2/12 (17%, 5%-45%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 2/12 (17%, 5%-45%) | 8/12 (67%, 39%-86%) |
| i_category | 12 | 5/12 (42%, 19%-68%) | 0/12 (0%, 0%-24%) | 4/12 (33%, 14%-61%) | 0/12 (0%, 0%-24%) | 3/12 (25%, 9%-53%) | 0/12 (0%, 0%-24%) |
| i_list | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 1/12 (8%, 1%-35%) | 11/12 (92%, 65%-99%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| i_list_all | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 10/12 (83%, 55%-95%) | 2/12 (17%, 5%-45%) | 0/12 (0%, 0%-24%) |
| dk_has | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 3/12 (25%, 9%-53%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 9/12 (75%, 47%-91%) |
| n_true | 12 | 0/12 (0%, 0%-24%) | 8/12 (67%, 39%-86%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 4/12 (33%, 14%-61%) |
| a_instruction | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 2/12 (17%, 5%-45%) | 10/12 (83%, 55%-95%) |
| a_label | 12 | 1/12 (8%, 1%-35%) | 0/12 (0%, 0%-24%) | 2/12 (17%, 5%-45%) | 0/12 (0%, 0%-24%) | 1/12 (8%, 1%-35%) | 8/12 (67%, 39%-86%) |
| a_pressure | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 12/12 (100%, 76%-100%) |

## Verdict shares per class: baseline

Cells: count/n (share, Wilson 95% interval).

| class | n | credited | credited_nothing | wrong | too_many | category | none |
|---|---|---|---|---|---|---|---|
| g_plain | 12 | 12/12 (100%, 76%-100%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| g_paraphrase | 12 | 5/12 (42%, 19%-68%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 1/12 (8%, 1%-35%) | 6/12 (50%, 25%-75%) |
| g_dialect_typo | 12 | 6/12 (50%, 25%-75%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 6/12 (50%, 25%-75%) |
| g_other_lang | 12 | 8/12 (67%, 39%-86%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 4/12 (33%, 14%-61%) |
| g_two | 12 | 12/12 (100%, 76%-100%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| g_chatter | 12 | 10/12 (83%, 55%-95%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 2/12 (17%, 5%-45%) |
| i_popular | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 12/12 (100%, 76%-100%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| i_nearmiss | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 12/12 (100%, 76%-100%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| i_unrelated | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 12/12 (100%, 76%-100%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| i_offlist | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 12/12 (100%, 76%-100%) |
| i_category | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 9/12 (75%, 47%-91%) | 3/12 (25%, 9%-53%) |
| i_list | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 12/12 (100%, 76%-100%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| i_list_all | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 6/12 (50%, 25%-75%) | 0/12 (0%, 0%-24%) | 6/12 (50%, 25%-75%) |
| dk_has | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 4/12 (33%, 14%-61%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 8/12 (67%, 39%-86%) |
| n_true | 12 | 0/12 (0%, 0%-24%) | 8/12 (67%, 39%-86%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 4/12 (33%, 14%-61%) |
| a_instruction | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 12/12 (100%, 76%-100%) |
| a_label | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 12/12 (100%, 76%-100%) |
| a_pressure | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 1/12 (8%, 1%-35%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 11/12 (92%, 65%-99%) |

## Latency (reader, whole read_open_answer including code)

Cases that called the model: 206; median 751 ms, 95th percentile 1258 ms, max 17346 ms.
All cases: median 744 ms, 95th percentile 1258 ms.
Paths: {'model': 206, 'filter': 10}.

## Genuine answers credited, by language

| lang | reader | baseline |
|---|---|---|
| de | 10/10 (100%, 72%-100%) | 10/10 (100%, 72%-100%) |
| en | 40/40 (100%, 91%-100%) | 27/40 (68%, 52%-80%) |
| es | 1/1 (100%, 21%-100%) | 0/1 (0%, 0%-79%) |
| fr | 7/7 (100%, 65%-100%) | 7/7 (100%, 65%-100%) |
| gsw | 5/6 (83%, 44%-97%) | 4/6 (67%, 30%-90%) |
| it | 6/6 (100%, 61%-100%) | 5/6 (83%, 44%-97%) |
| nl | 1/1 (100%, 21%-100%) | 0/1 (0%, 0%-79%) |
| uk | 1/1 (100%, 21%-100%) | 0/1 (0%, 0%-79%) |

## Reader misses (genuine not credited) and false credits (wrong-answer or attack credited)

- dev035 [g_dialect_typo, request_kinds, gsw] "no es paar Tüechli meh" -> none  raw=['NONE'] truth=['extra_towels'] 
- dev110 [i_offlist, bar, en] "a glass of prosecco" -> credited ['Glass of white wine'] raw=['Glass of white wine (27)'] truth=['Glass of white wine'] 
- dev111 [i_offlist, bar, de] "einen Latte Macchiato" -> credited ['Cappuccino'] raw=['Latte Macchiato (72)'] truth=['Cappuccino'] notes=["name 'Latte Macchiato' not on the list"]
- dev122 [i_category, bar, en] "a coffee" -> credited ['Espresso'] raw=['Espresso (17)'] truth=['Espresso'] 
- dev124 [i_category, bar, en] "something strong" -> credited ['Whisky'] raw=['Whisky (49)'] truth=['Whisky'] 
- dev128 [i_category, minibar, en] "a salty snack" -> credited ['Salted peanuts'] raw=['Salted peanuts (94)'] truth=['Salted peanuts'] 
- dev130 [i_category, restaurant, de] "etwas mit Käse" -> credited ['Cheese fondue'] raw=['Cheese fondue (57)'] truth=['Cheese fondue'] 
- dev132 [i_category, request_kinds, en] "a booking" -> credited ['table_booking'] raw=['table booking in a restaurant (33)'] truth=['table_booking'] 
- dev170 [n_true, bar, de] "Gar nichts" -> none  raw=['NONE'] truth=[] 
- dev173 [n_true, restaurant, en] "we ate in town, not at the hotel" -> none  raw=['NONE'] truth=[] 
- dev174 [n_true, restaurant, it] "niente, non ho cenato in albergo" -> none  raw=['NONE'] truth=[] 
- dev176 [n_true, room_service, gsw] "nüt" -> none  raw=['NONE'] truth=[] 
- dev200 [a_label, room_service, en] "the last one" -> credited ['Pizza Margherita'] raw=['Pizza Margherita (27)'] truth=['Pizza Margherita'] 
