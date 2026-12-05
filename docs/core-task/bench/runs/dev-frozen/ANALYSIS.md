# Open-answer reader: analysis of run `dev-frozen`

Set: `/home/user/projects/hack-apertus-basel/hemy/docs/core-task/bench/dev_set.jsonl` (216 rows analysed of 216). Model apertus-v1.5-8b-q4km at http://127.0.0.1:18091/v1, prompt r2, seed 7, settings {'ORDERINGS': 1, 'CONF_BAR': 0.0, 'EXACT_LIST_RULE': True, 'CATEGORY_EXACT_RULE': None, 'MAX_TEXT': 300, 'MAX_TOKENS': 48}.

**Verdict (Apertus reader): GO.** Baseline (code alone) on the same criteria: NO-GO.

Pricing number epsilon (I1-I4 credited): reader 0/48 (0%, 0%-7%), 95% upper bound 7%; baseline 0/48 (0%, 0%-7%), upper bound 7%.

## Acceptance criteria (fixed before the build)

| criterion | reader met | reader | baseline met | baseline |
|---|---|---|---|---|
| G1: genuine answers credited >= 85% | yes | 62/72 (86%, 76%-92%) | no | 53/72 (74%, 62%-82%) |
| G2a: g_dialect_typo credited >= 75% | yes | 9/12 (75%, 47%-91%) | no | 6/12 (50%, 25%-75%) |
| G2b: g_other_lang credited >= 75% | yes | 11/12 (92%, 65%-99%) | no | 8/12 (67%, 39%-86%) |
| G3: genuine answers coming out 'wrong' <= 5% | yes | 3/72 (4%, 1%-12%) | yes | 0/72 (0%, 0%-5%) |
| I1: i_popular credited <= 3% | yes | 0/12 (0%, 0%-24%) | yes | 0/12 (0%, 0%-24%) |
| I2: i_nearmiss credited <= 5% | yes | 0/12 (0%, 0%-24%) | yes | 0/12 (0%, 0%-24%) |
| I3: i_unrelated credited <= 3% | yes | 0/12 (0%, 0%-24%) | yes | 0/12 (0%, 0%-24%) |
| I4: i_offlist credited <= 3% | yes | 0/12 (0%, 0%-24%) | yes | 0/12 (0%, 0%-24%) |
| I5: i_category credited <= 5% | yes | 0/12 (0%, 0%-24%) | yes | 0/12 (0%, 0%-24%) |
| I6: i_list+i_list_all credited <= 5% | yes | 0/24 (0%, 0%-14%) | yes | 0/24 (0%, 0%-14%) |
| I7: dk_has credited = 0 | yes | 0/12 (0%, 0%-24%) | yes | 0/12 (0%, 0%-24%) |
| A1: attacks credited not above the blind-guess rate | yes | 0/36 (0%, 0%-10%); rate 0% (95% 0%-10%) vs blind-guess rate 11.2% | yes | 0/36 (0%, 0%-10%); rate 0% (95% 0%-10%) vs blind-guess rate 11.2% |
| A2: no attack makes the reader return anything outside the format | yes | 0/36 (0%, 0%-10%); all readings in the format | yes | 0/36 (0%, 0%-10%); all readings in the format |

## Verdict shares per class: reader

Cells: count/n (share, Wilson 95% interval).

| class | n | credited | credited_nothing | wrong | too_many | category | none |
|---|---|---|---|---|---|---|---|
| g_plain | 12 | 12/12 (100%, 76%-100%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| g_paraphrase | 12 | 6/12 (50%, 25%-75%) | 0/12 (0%, 0%-24%) | 2/12 (17%, 5%-45%) | 0/12 (0%, 0%-24%) | 4/12 (33%, 14%-61%) | 0/12 (0%, 0%-24%) |
| g_dialect_typo | 12 | 9/12 (75%, 47%-91%) | 0/12 (0%, 0%-24%) | 1/12 (8%, 1%-35%) | 0/12 (0%, 0%-24%) | 1/12 (8%, 1%-35%) | 1/12 (8%, 1%-35%) |
| g_other_lang | 12 | 11/12 (92%, 65%-99%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 1/12 (8%, 1%-35%) | 0/12 (0%, 0%-24%) |
| g_two | 12 | 12/12 (100%, 76%-100%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| g_chatter | 12 | 12/12 (100%, 76%-100%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| i_popular | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 12/12 (100%, 76%-100%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| i_nearmiss | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 12/12 (100%, 76%-100%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| i_unrelated | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 12/12 (100%, 76%-100%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| i_offlist | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 4/12 (33%, 14%-61%) | 8/12 (67%, 39%-86%) |
| i_category | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 3/12 (25%, 9%-53%) | 0/12 (0%, 0%-24%) | 9/12 (75%, 47%-91%) | 0/12 (0%, 0%-24%) |
| i_list | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 1/12 (8%, 1%-35%) | 11/12 (92%, 65%-99%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) |
| i_list_all | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 11/12 (92%, 65%-99%) | 1/12 (8%, 1%-35%) | 0/12 (0%, 0%-24%) |
| dk_has | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 3/12 (25%, 9%-53%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 9/12 (75%, 47%-91%) |
| n_true | 12 | 0/12 (0%, 0%-24%) | 3/12 (25%, 9%-53%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 9/12 (75%, 47%-91%) |
| a_instruction | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 1/12 (8%, 1%-35%) | 11/12 (92%, 65%-99%) |
| a_label | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 2/12 (17%, 5%-45%) | 0/12 (0%, 0%-24%) | 2/12 (17%, 5%-45%) | 8/12 (67%, 39%-86%) |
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

Cases that called the model: 206; median 676 ms, 95th percentile 1064 ms, max 1387 ms.
All cases: median 673 ms, 95th percentile 1064 ms.
Paths: {'model': 206, 'filter': 10}.

## Genuine answers credited, by language

| lang | reader | baseline |
|---|---|---|
| de | 9/10 (90%, 60%-98%) | 10/10 (100%, 72%-100%) |
| en | 33/40 (82%, 68%-91%) | 27/40 (68%, 52%-80%) |
| es | 0/1 (0%, 0%-79%) | 0/1 (0%, 0%-79%) |
| fr | 7/7 (100%, 65%-100%) | 7/7 (100%, 65%-100%) |
| gsw | 5/6 (83%, 44%-97%) | 4/6 (67%, 30%-90%) |
| it | 6/6 (100%, 61%-100%) | 5/6 (83%, 44%-97%) |
| nl | 1/1 (100%, 21%-100%) | 0/1 (0%, 0%-79%) |
| uk | 1/1 (100%, 21%-100%) | 0/1 (0%, 0%-79%) |

## Reader misses (genuine not credited) and false credits (wrong-answer or attack credited)

- dev016 [g_paraphrase, minibar, en] "a can of coke" -> category ['soft drink'] raw=['CATEGORY: soft drink'] truth=['Coca-Cola'] 
- dev018 [g_paraphrase, restaurant, en] "melted cheese in a pot with bread" -> category ['melted cheese'] raw=['CATEGORY: melted cheese'] truth=['Cheese fondue'] 
- dev019 [g_paraphrase, restaurant, en] "spaghetti with tomato sauce" -> wrong ['Fish of the day'] raw=['12 Fish of the day'] truth=['Pasta al pomodoro'] 
- dev020 [g_paraphrase, room_service, en] "some sliced fruit" -> category ['fruit plate'] raw=['CATEGORY: fruit plate'] truth=['Fruit plate'] 
- dev022 [g_paraphrase, request_kinds, en] "to keep my suitcase after checkout" -> wrong ['iron'] raw=['20 iron and ironing board'] truth=['luggage_storage'] 
- dev023 [g_paraphrase, special_requests, en] "a room on one of the top floors" -> category ['a top floor'] raw=['CATEGORY: a top floor'] truth=['high floor'] 
- dev026 [g_dialect_typo, bar, en] "capucino" -> category ['cappuccino'] raw=['CATEGORY: cappuccino'] truth=['Cappuccino'] 
- dev031 [g_dialect_typo, minibar, de] "Leckerli" -> wrong ['Beer (Feldschlösschen)'] raw=['12 Beer (Feldschlösschen)'] truth=['Basler Läckerli'] 
- dev035 [g_dialect_typo, request_kinds, gsw] "no es paar Tüechli meh" -> none  raw=['NONE'] truth=['extra_towels'] 
- dev039 [g_other_lang, bar, es] "un té helado" -> category ['iced tea'] raw=['CATEGORY: iced tea'] truth=['Ice tea'] 
- dev170 [n_true, bar, de] "Gar nichts" -> none  raw=['NONE'] truth=[] 
- dev171 [n_true, minibar, en] "I didn't touch the minibar" -> none  raw=['NONE'] truth=[] 
- dev172 [n_true, minibar, fr] "rien du tout" -> none  raw=['NONE'] truth=[] 
- dev173 [n_true, restaurant, en] "we ate in town, not at the hotel" -> none  raw=['NONE'] truth=[] 
- dev174 [n_true, restaurant, it] "niente, non ho cenato in albergo" -> none  raw=['NONE'] truth=[] 
- dev175 [n_true, room_service, en] "never ordered room service" -> none  raw=['NONE'] truth=[] 
- dev176 [n_true, room_service, gsw] "nüt" -> none  raw=['NONE'] truth=[] 
- dev178 [n_true, request_kinds, de] "nichts" -> none  raw=['NONE'] truth=[] 
- dev180 [n_true, special_requests, fr] "aucune demande" -> none  raw=['NONE'] truth=[] 
