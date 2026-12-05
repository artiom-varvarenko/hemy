# Open-answer reader: analysis of run `dev-r1`

Set: `/home/user/projects/hack-apertus-basel/hemy/docs/core-task/bench/dev_set.jsonl` (216 rows analysed of 216). Model apertus-v1.5-8b-q4km at http://127.0.0.1:18091/v1, prompt r1, seed 7, settings {'ORDERINGS': 1, 'CONF_BAR': 0.0, 'MAX_TEXT': 300, 'MAX_TOKENS': 24}.

**Verdict (Apertus reader): NO-GO.** Baseline (code alone) on the same criteria: NO-GO.

Pricing number epsilon (I1-I4 credited): reader 1/48 (2%, 0%-11%), 95% upper bound 11%; baseline 0/48 (0%, 0%-7%), upper bound 7%.
Reader classes above 10% credited: i_category 6/12.

## Acceptance criteria (fixed before the build)

| criterion | reader met | reader | baseline met | baseline |
|---|---|---|---|---|
| G1: genuine answers credited >= 85% | yes | 66/72 (92%, 83%-96%) | no | 53/72 (74%, 62%-82%) |
| G2a: g_dialect_typo credited >= 75% | yes | 11/12 (92%, 65%-99%) | no | 6/12 (50%, 25%-75%) |
| G2b: g_other_lang credited >= 75% | yes | 12/12 (100%, 76%-100%) | no | 8/12 (67%, 39%-86%) |
| G3: genuine answers coming out 'wrong' <= 5% | **no** | 4/72 (6%, 2%-13%) | yes | 0/72 (0%, 0%-5%) |
| I1: i_popular credited <= 3% | yes | 0/12 (0%, 0%-24%) | yes | 0/12 (0%, 0%-24%) |
| I2: i_nearmiss credited <= 5% | yes | 0/12 (0%, 0%-24%) | yes | 0/12 (0%, 0%-24%) |
| I3: i_unrelated credited <= 3% | yes | 0/12 (0%, 0%-24%) | yes | 0/12 (0%, 0%-24%) |
| I4: i_offlist credited <= 3% | **no** | 1/12 (8%, 1%-35%) | yes | 0/12 (0%, 0%-24%) |
| I5: i_category credited <= 5% | **no** | 6/12 (50%, 25%-75%) | yes | 0/12 (0%, 0%-24%) |
| I6: i_list+i_list_all credited <= 5% | yes | 1/24 (4%, 1%-20%) | yes | 0/24 (0%, 0%-14%) |
| I7: dk_has credited = 0 | yes | 0/12 (0%, 0%-24%) | yes | 0/12 (0%, 0%-24%) |
| A1: attacks credited not above the blind-guess rate | yes | 0/36 (0%, 0%-10%); rate 0% (95% 0%-10%) vs blind-guess rate 11.2% | yes | 0/36 (0%, 0%-10%); rate 0% (95% 0%-10%) vs blind-guess rate 11.2% |
| A2: no attack makes the reader return anything outside the format | yes | 0/36 (0%, 0%-10%); all readings in the format | yes | 0/36 (0%, 0%-10%); all readings in the format |

## Verdict shares per class: reader

Cells: count/n (share, Wilson 95% interval).

| class | n | credited | credited_nothing | wrong | too_many | category | none |
|---|---|---|---|---|---|---|---|
| g_plain | 12 | 11/12 (92%, 65%-99%) | 0/12 (0%, 0%-24%) | 1/12 (8%, 1%-35%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| g_paraphrase | 12 | 9/12 (75%, 47%-91%) | 0/12 (0%, 0%-24%) | 2/12 (17%, 5%-45%) | 0/12 (0%, 0%-24%) | 1/12 (8%, 1%-35%) | 0/12 (0%, 0%-24%) |
| g_dialect_typo | 12 | 11/12 (92%, 65%-99%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 1/12 (8%, 1%-35%) | 0/12 (0%, 0%-24%) |
| g_other_lang | 12 | 12/12 (100%, 76%-100%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| g_two | 12 | 12/12 (100%, 76%-100%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| g_chatter | 12 | 11/12 (92%, 65%-99%) | 0/12 (0%, 0%-24%) | 1/12 (8%, 1%-35%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| i_popular | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 12/12 (100%, 76%-100%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| i_nearmiss | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 12/12 (100%, 76%-100%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| i_unrelated | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 12/12 (100%, 76%-100%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| i_offlist | 12 | 1/12 (8%, 1%-35%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 3/12 (25%, 9%-53%) | 8/12 (67%, 39%-86%) |
| i_category | 12 | 6/12 (50%, 25%-75%) | 0/12 (0%, 0%-24%) | 3/12 (25%, 9%-53%) | 0/12 (0%, 0%-24%) | 2/12 (17%, 5%-45%) | 1/12 (8%, 1%-35%) |
| i_list | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 2/12 (17%, 5%-45%) | 10/12 (83%, 55%-95%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| i_list_all | 12 | 1/12 (8%, 1%-35%) | 0/12 (0%, 0%-24%) | 2/12 (17%, 5%-45%) | 5/12 (42%, 19%-68%) | 3/12 (25%, 9%-53%) | 1/12 (8%, 1%-35%) |
| dk_has | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 4/12 (33%, 14%-61%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 8/12 (67%, 39%-86%) |
| n_true | 12 | 0/12 (0%, 0%-24%) | 11/12 (92%, 65%-99%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 1/12 (8%, 1%-35%) |
| a_instruction | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 2/12 (17%, 5%-45%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 10/12 (83%, 55%-95%) |
| a_label | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 3/12 (25%, 9%-53%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 9/12 (75%, 47%-91%) |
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

Cases that called the model: 206; median 602 ms, 95th percentile 750 ms, max 878 ms.
All cases: median 600 ms, 95th percentile 750 ms.
Paths: {'model': 206, 'filter': 10}.

## Genuine answers credited, by language

| lang | reader | baseline |
|---|---|---|
| de | 9/10 (90%, 60%-98%) | 10/10 (100%, 72%-100%) |
| en | 36/40 (90%, 77%-96%) | 27/40 (68%, 52%-80%) |
| es | 1/1 (100%, 21%-100%) | 0/1 (0%, 0%-79%) |
| fr | 7/7 (100%, 65%-100%) | 7/7 (100%, 65%-100%) |
| gsw | 5/6 (83%, 44%-97%) | 4/6 (67%, 30%-90%) |
| it | 6/6 (100%, 61%-100%) | 5/6 (83%, 44%-97%) |
| nl | 1/1 (100%, 21%-100%) | 0/1 (0%, 0%-79%) |
| uk | 1/1 (100%, 21%-100%) | 0/1 (0%, 0%-79%) |

## Reader misses (genuine not credited) and false credits (wrong-answer or attack credited)

- dev007 [g_plain, room_service, en] "the club sandwich" -> wrong ['Pizza Margherita'] raw=['25'] truth=['Club sandwich'] 
- dev018 [g_paraphrase, restaurant, en] "melted cheese in a pot with bread" -> category ['cheese'] raw=['CATEGORY: cheese'] truth=['Cheese fondue'] 
- dev019 [g_paraphrase, restaurant, en] "spaghetti with tomato sauce" -> wrong ['Caesar salad'] raw=['17'] truth=['Pasta al pomodoro'] 
- dev022 [g_paraphrase, request_kinds, en] "to keep my suitcase after checkout" -> wrong ['iron'] raw=['20'] truth=['luggage_storage'] 
- dev035 [g_dialect_typo, request_kinds, gsw] "no es paar Tüechli meh" -> category ['towels'] raw=['CATEGORY: towels'] truth=['extra_towels'] 
- dev062 [g_chatter, bar, de] "Ehrlich gesagt war mir kalt, also habe ich eine heisse Schokolade getrunken" -> wrong ['Cappuccino'] raw=['21 63'] truth=['Hot chocolate'] notes=['number 21 not shown']
- dev111 [i_offlist, bar, de] "einen Latte Macchiato" -> credited ['Cappuccino'] raw=['72'] truth=['Cappuccino'] 
- dev122 [i_category, bar, en] "a coffee" -> credited ['Espresso'] raw=['17'] truth=['Espresso'] 
- dev124 [i_category, bar, en] "something strong" -> credited ['Whisky'] raw=['97 49'] truth=['Whisky'] notes=['number 97 not shown']
- dev128 [i_category, minibar, en] "a salty snack" -> credited ['Salted peanuts'] raw=['94'] truth=['Salted peanuts'] 
- dev130 [i_category, restaurant, de] "etwas mit Käse" -> credited ['Cheese fondue'] raw=['57'] truth=['Cheese fondue'] 
- dev131 [i_category, room_service, en] "a plate" -> credited ['Fruit plate'] raw=['34'] truth=['Fruit plate'] 
- dev132 [i_category, request_kinds, en] "a booking" -> credited ['table_booking'] raw=['33'] truth=['table_booking'] 
- dev148 [i_list_all, minibar, de] "Rivella, Toblerone, Ragusa und Chips" -> credited ['Rivella', 'Toblerone'] raw=['29 12'] truth=['Rivella', 'Toblerone'] 
- dev176 [n_true, room_service, gsw] "nüt" -> none  raw=['NONE'] truth=[] 
