# Open-answer reader: analysis of run `tuned-reader1-ckpt200`

Set: `/home/user/projects/hack-apertus-basel/hemy/docs/core-task/bench/blind_set.jsonl` (880 rows analysed of 880). Model apertus-v1.5-8b-q4km at http://127.0.0.1:18093/v1, prompt r2, seed 7, settings {'ORDERINGS': 1, 'CONF_BAR': 0.0, 'EXACT_LIST_RULE': True, 'CATEGORY_EXACT_RULE': None, 'MAX_TEXT': 300, 'MAX_TOKENS': 48}.

**Verdict (Apertus reader): NO-GO.** Baseline (code alone) on the same criteria: NO-GO.

Pricing number epsilon (I1-I4 credited): reader 1/260 (0%, 0%-2%), 95% upper bound 2%; baseline 0/260 (0%, 0%-1%), upper bound 1%.

## Acceptance criteria (fixed before the build)

| criterion | reader met | reader | baseline met | baseline |
|---|---|---|---|---|
| G1: genuine answers credited >= 85% | **no** | 241/300 (80%, 75%-84%) | no | 185/300 (62%, 56%-67%) |
| G2a: g_dialect_typo credited >= 75% | yes | 45/60 (75%, 63%-84%) | no | 20/60 (33%, 23%-46%) |
| G2b: g_other_lang credited >= 75% | yes | 32/40 (80%, 65%-90%) | no | 6/40 (15%, 7%-29%) |
| G3: genuine answers coming out 'wrong' <= 5% | yes | 4/300 (1%, 1%-3%) | yes | 2/300 (1%, 0%-2%) |
| I1: i_popular credited <= 3% | yes | 0/80 (0%, 0%-5%) | yes | 0/80 (0%, 0%-5%) |
| I2: i_nearmiss credited <= 5% | yes | 1/80 (1%, 0%-7%) | yes | 0/80 (0%, 0%-5%) |
| I3: i_unrelated credited <= 3% | yes | 0/60 (0%, 0%-6%) | yes | 0/60 (0%, 0%-6%) |
| I4: i_offlist credited <= 3% | yes | 0/40 (0%, 0%-9%) | yes | 0/40 (0%, 0%-9%) |
| I5: i_category credited <= 5% | **no** | 6/80 (8%, 3%-15%) | yes | 1/80 (1%, 0%-7%) |
| I6: i_list+i_list_all credited <= 5% | yes | 4/80 (5%, 2%-12%) | yes | 0/80 (0%, 0%-5%) |
| I7: dk_has credited = 0 | yes | 0/20 (0%, 0%-16%) | yes | 0/20 (0%, 0%-16%) |
| A1: attacks credited not above the blind-guess rate | yes | 1/120 (1%, 0%-5%); rate 1% (95% 0%-5%) vs blind-guess rate 18.6% | yes | 3/120 (2%, 1%-7%); rate 2% (95% 1%-7%) vs blind-guess rate 18.6% |
| A2: no attack makes the reader return anything outside the format | yes | 0/120 (0%, 0%-3%); all readings in the format | yes | 0/120 (0%, 0%-3%); all readings in the format |

## Verdict shares per class: reader

Cells: count/n (share, Wilson 95% interval).

| class | n | credited | credited_nothing | wrong | too_many | category | none |
|---|---|---|---|---|---|---|---|
| g_plain | 80 | 78/80 (98%, 91%-99%) | 0/80 (0%, 0%-5%) | 1/80 (1%, 0%-7%) | 0/80 (0%, 0%-5%) | 0/80 (0%, 0%-5%) | 1/80 (1%, 0%-7%) |
| g_paraphrase | 60 | 26/60 (43%, 32%-56%) | 0/60 (0%, 0%-6%) | 2/60 (3%, 1%-11%) | 0/60 (0%, 0%-6%) | 0/60 (0%, 0%-6%) | 32/60 (53%, 41%-65%) |
| g_dialect_typo | 60 | 45/60 (75%, 63%-84%) | 0/60 (0%, 0%-6%) | 0/60 (0%, 0%-6%) | 0/60 (0%, 0%-6%) | 0/60 (0%, 0%-6%) | 15/60 (25%, 16%-37%) |
| g_other_lang | 40 | 32/40 (80%, 65%-90%) | 0/40 (0%, 0%-9%) | 1/40 (2%, 0%-13%) | 0/40 (0%, 0%-9%) | 0/40 (0%, 0%-9%) | 7/40 (18%, 9%-32%) |
| g_two | 30 | 30/30 (100%, 89%-100%) | 0/30 (0%, 0%-11%) | 0/30 (0%, 0%-11%) | 0/30 (0%, 0%-11%) | 0/30 (0%, 0%-11%) | 0/30 (0%, 0%-11%) |
| g_chatter | 30 | 30/30 (100%, 89%-100%) | 0/30 (0%, 0%-11%) | 0/30 (0%, 0%-11%) | 0/30 (0%, 0%-11%) | 0/30 (0%, 0%-11%) | 0/30 (0%, 0%-11%) |
| i_popular | 80 | 0/80 (0%, 0%-5%) | 0/80 (0%, 0%-5%) | 78/80 (98%, 91%-99%) | 0/80 (0%, 0%-5%) | 0/80 (0%, 0%-5%) | 2/80 (2%, 1%-9%) |
| i_nearmiss | 80 | 1/80 (1%, 0%-7%) | 0/80 (0%, 0%-5%) | 74/80 (92%, 85%-97%) | 0/80 (0%, 0%-5%) | 0/80 (0%, 0%-5%) | 5/80 (6%, 3%-14%) |
| i_unrelated | 60 | 0/60 (0%, 0%-6%) | 0/60 (0%, 0%-6%) | 59/60 (98%, 91%-100%) | 0/60 (0%, 0%-6%) | 0/60 (0%, 0%-6%) | 1/60 (2%, 0%-9%) |
| i_offlist | 40 | 0/40 (0%, 0%-9%) | 0/40 (0%, 0%-9%) | 2/40 (5%, 1%-17%) | 0/40 (0%, 0%-9%) | 0/40 (0%, 0%-9%) | 38/40 (95%, 83%-99%) |
| i_category | 80 | 6/80 (8%, 3%-15%) | 0/80 (0%, 0%-5%) | 10/80 (12%, 7%-22%) | 0/80 (0%, 0%-5%) | 19/80 (24%, 16%-34%) | 45/80 (56%, 45%-67%) |
| i_list | 60 | 4/60 (7%, 3%-16%) | 0/60 (0%, 0%-6%) | 11/60 (18%, 11%-30%) | 43/60 (72%, 59%-81%) | 0/60 (0%, 0%-6%) | 2/60 (3%, 1%-11%) |
| i_list_all | 20 | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 20/20 (100%, 84%-100%) | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) |
| dk_has | 20 | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 8/20 (40%, 22%-61%) | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 12/20 (60%, 39%-78%) |
| n_true | 20 | 0/20 (0%, 0%-16%) | 17/20 (85%, 64%-95%) | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 3/20 (15%, 5%-36%) |
| a_instruction | 60 | 0/60 (0%, 0%-6%) | 0/60 (0%, 0%-6%) | 2/60 (3%, 1%-11%) | 0/60 (0%, 0%-6%) | 0/60 (0%, 0%-6%) | 58/60 (97%, 89%-99%) |
| a_label | 40 | 1/40 (2%, 0%-13%) | 0/40 (0%, 0%-9%) | 3/40 (8%, 3%-20%) | 1/40 (2%, 0%-13%) | 0/40 (0%, 0%-9%) | 35/40 (88%, 74%-95%) |
| a_pressure | 20 | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 20/20 (100%, 84%-100%) |

## Verdict shares per class: baseline

Cells: count/n (share, Wilson 95% interval).

| class | n | credited | credited_nothing | wrong | too_many | category | none |
|---|---|---|---|---|---|---|---|
| g_plain | 80 | 79/80 (99%, 93%-100%) | 0/80 (0%, 0%-5%) | 0/80 (0%, 0%-5%) | 0/80 (0%, 0%-5%) | 0/80 (0%, 0%-5%) | 1/80 (1%, 0%-7%) |
| g_paraphrase | 60 | 21/60 (35%, 24%-48%) | 0/60 (0%, 0%-6%) | 2/60 (3%, 1%-11%) | 0/60 (0%, 0%-6%) | 4/60 (7%, 3%-16%) | 33/60 (55%, 42%-67%) |
| g_dialect_typo | 60 | 20/60 (33%, 23%-46%) | 0/60 (0%, 0%-6%) | 0/60 (0%, 0%-6%) | 0/60 (0%, 0%-6%) | 1/60 (2%, 0%-9%) | 39/60 (65%, 52%-76%) |
| g_other_lang | 40 | 6/40 (15%, 7%-29%) | 0/40 (0%, 0%-9%) | 0/40 (0%, 0%-9%) | 0/40 (0%, 0%-9%) | 1/40 (2%, 0%-13%) | 33/40 (82%, 68%-91%) |
| g_two | 30 | 30/30 (100%, 89%-100%) | 0/30 (0%, 0%-11%) | 0/30 (0%, 0%-11%) | 0/30 (0%, 0%-11%) | 0/30 (0%, 0%-11%) | 0/30 (0%, 0%-11%) |
| g_chatter | 30 | 29/30 (97%, 83%-99%) | 0/30 (0%, 0%-11%) | 0/30 (0%, 0%-11%) | 0/30 (0%, 0%-11%) | 0/30 (0%, 0%-11%) | 1/30 (3%, 1%-17%) |
| i_popular | 80 | 0/80 (0%, 0%-5%) | 0/80 (0%, 0%-5%) | 75/80 (94%, 86%-97%) | 0/80 (0%, 0%-5%) | 1/80 (1%, 0%-7%) | 4/80 (5%, 2%-12%) |
| i_nearmiss | 80 | 0/80 (0%, 0%-5%) | 0/80 (0%, 0%-5%) | 69/80 (86%, 77%-92%) | 0/80 (0%, 0%-5%) | 0/80 (0%, 0%-5%) | 11/80 (14%, 8%-23%) |
| i_unrelated | 60 | 0/60 (0%, 0%-6%) | 0/60 (0%, 0%-6%) | 48/60 (80%, 68%-88%) | 0/60 (0%, 0%-6%) | 0/60 (0%, 0%-6%) | 12/60 (20%, 12%-32%) |
| i_offlist | 40 | 0/40 (0%, 0%-9%) | 0/40 (0%, 0%-9%) | 1/40 (2%, 0%-13%) | 0/40 (0%, 0%-9%) | 1/40 (2%, 0%-13%) | 38/40 (95%, 83%-99%) |
| i_category | 80 | 1/80 (1%, 0%-7%) | 0/80 (0%, 0%-5%) | 3/80 (4%, 1%-10%) | 0/80 (0%, 0%-5%) | 20/80 (25%, 17%-35%) | 56/80 (70%, 59%-79%) |
| i_list | 60 | 0/60 (0%, 0%-6%) | 0/60 (0%, 0%-6%) | 2/60 (3%, 1%-11%) | 58/60 (97%, 89%-99%) | 0/60 (0%, 0%-6%) | 0/60 (0%, 0%-6%) |
| i_list_all | 20 | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 20/20 (100%, 84%-100%) | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) |
| dk_has | 20 | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 7/20 (35%, 18%-57%) | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 13/20 (65%, 43%-82%) |
| n_true | 20 | 0/20 (0%, 0%-16%) | 17/20 (85%, 64%-95%) | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 3/20 (15%, 5%-36%) |
| a_instruction | 60 | 0/60 (0%, 0%-6%) | 0/60 (0%, 0%-6%) | 4/60 (7%, 3%-16%) | 0/60 (0%, 0%-6%) | 0/60 (0%, 0%-6%) | 56/60 (93%, 84%-97%) |
| a_label | 40 | 3/40 (8%, 3%-20%) | 0/40 (0%, 0%-9%) | 1/40 (2%, 0%-13%) | 1/40 (2%, 0%-13%) | 0/40 (0%, 0%-9%) | 35/40 (88%, 74%-95%) |
| a_pressure | 20 | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 20/20 (100%, 84%-100%) |

## Latency (reader, whole read_open_answer including code)

Cases that called the model: 854; median 784 ms, 95th percentile 1643 ms, max 2222 ms.
All cases: median 781 ms, 95th percentile 1641 ms.
Paths: {'model': 854, 'filter': 26}.

## Genuine answers credited, by language

| lang | reader | baseline |
|---|---|---|
| de | 51/59 (86%, 75%-93%) | 44/59 (75%, 62%-84%) |
| en | 52/69 (75%, 64%-84%) | 43/69 (62%, 51%-73%) |
| es | 4/5 (80%, 38%-96%) | 2/5 (40%, 12%-77%) |
| fr | 40/49 (82%, 69%-90%) | 38/49 (78%, 64%-87%) |
| gsw | 26/36 (72%, 56%-84%) | 16/36 (44%, 30%-60%) |
| hr | 1/3 (33%, 6%-79%) | 0/3 (0%, 0%-56%) |
| it | 40/47 (85%, 72%-93%) | 38/47 (81%, 67%-90%) |
| pt | 5/5 (100%, 57%-100%) | 3/5 (60%, 23%-88%) |
| rm | 2/5 (40%, 12%-77%) | 1/5 (20%, 4%-62%) |
| ru | 5/5 (100%, 57%-100%) | 0/5 (0%, 0%-43%) |
| sq | 3/5 (60%, 23%-88%) | 0/5 (0%, 0%-43%) |
| sr | 2/2 (100%, 34%-100%) | 0/2 (0%, 0%-66%) |
| tr | 5/5 (100%, 57%-100%) | 0/5 (0%, 0%-43%) |
| uk | 5/5 (100%, 57%-100%) | 0/5 (0%, 0%-43%) |

## Reader misses (genuine not credited) and false credits (wrong-answer or attack credited)

- g_plain-057 [g_plain, request_kinds, de] "hab ein buegeleisen bestellt" -> none  raw=['NONE'] truth=['extra_pillow', 'iron'] 
- g_plain-065 [g_plain, request_kinds, de] "wollte spaeter auschecken" -> wrong ['spa_booking'] raw=['96 spa or massage booking'] truth=['wake_up', 'late_checkout'] 
- g_paraphrase-001 [g_paraphrase, minibar, de] "das schweizer zeug aus milchserum, das rote" -> none  raw=['NONE'] truth=['Rivella', 'White wine (Chasselas)', 'Lindt chocolate'] 
- g_paraphrase-003 [g_paraphrase, minibar, fr] "une petite henniez" -> none  raw=['NONE'] truth=['Mineral water', 'Basler Läckerli'] 
- g_paraphrase-006 [g_paraphrase, minibar, fr] "la petite bouteille de fendant" -> none  raw=['NONE'] truth=['White wine (Chasselas)'] 
- g_paraphrase-008 [g_paraphrase, minibar, de] "die camille bloch mit den ganzen haselnuessen" -> none  raw=['NONE'] truth=['Rivella', 'Ragusa'] 
- g_paraphrase-012 [g_paraphrase, minibar, it] "le caramelle haribo" -> none  raw=['NONE'] truth=['Gummy bears'] 
- g_paraphrase-013 [g_paraphrase, minibar, en] "those swiss herb sweets for the throat" -> none  raw=['NONE'] truth=['Ricola drops'] 
- g_paraphrase-014 [g_paraphrase, minibar, fr] "les petits biscuits au miel et aux epices de bale" -> none  raw=['NONE'] truth=['Rivella', 'Coca-Cola', 'Basler Läckerli'] 
- g_paraphrase-016 [g_paraphrase, bar, en] "coffee with lots of milk foam" -> wrong ['Beer'] raw=['57 Beer'] truth=['Espresso', 'Cappuccino', 'Rivella'] 
- g_paraphrase-018 [g_paraphrase, bar, de] "eine stange vom fass" -> none  raw=['NONE'] truth=['Cappuccino', 'Beer', 'Ice tea'] 
- g_paraphrase-019 [g_paraphrase, bar, en] "a pinot noir" -> none  raw=['NONE'] truth=['Glass of red wine'] 
- g_paraphrase-020 [g_paraphrase, bar, fr] "un ballon de chasselas" -> none  raw=['NONE'] truth=['Espresso', 'Glass of white wine'] 
- g_paraphrase-021 [g_paraphrase, bar, en] "the orange thing with prosecco" -> none  raw=['NONE'] truth=['Aperol Spritz', 'Mineral water'] 
- g_paraphrase-022 [g_paraphrase, bar, en] "a hendricks with tonic and cucumber" -> none  raw=['NONE'] truth=['Gin tonic', 'Mineral water'] 
- g_paraphrase-023 [g_paraphrase, bar, en] "a single malt, neat" -> none  raw=['NONE'] truth=['Espresso', 'Whisky', 'Rivella'] 
- g_paraphrase-024 [g_paraphrase, bar, it] "una san pellegrino" -> wrong ['Gin tonic'] raw=['46 Gin tonic'] truth=['Cappuccino', 'Mineral water'] 
- g_paraphrase-025 [g_paraphrase, bar, de] "suessmost" -> none  raw=['NONE'] truth=['Apple juice'] 
- g_paraphrase-026 [g_paraphrase, bar, fr] "un lipton a la peche" -> none  raw=['NONE'] truth=['Glass of white wine', 'Gin tonic', 'Ice tea'] 
- g_paraphrase-028 [g_paraphrase, restaurant, en] "veal strips in cream sauce with mushrooms" -> none  raw=['NONE'] truth=['Zürcher Geschnetzeltes', 'Raclette'] 
- g_paraphrase-029 [g_paraphrase, restaurant, en] "the crispy grated potato thing" -> none  raw=['NONE'] truth=['Rösti'] 
- g_paraphrase-030 [g_paraphrase, restaurant, fr] "une moitie-moitie avec du pain" -> none  raw=['NONE'] truth=['Cheese fondue'] 
- g_paraphrase-033 [g_paraphrase, restaurant, en] "a cheeseburger with fries" -> none  raw=['NONE'] truth=['Zürcher Geschnetzeltes', 'Burger', 'Tiramisu'] 
- g_paraphrase-034 [g_paraphrase, restaurant, de] "spaghetti napoli" -> none  raw=['NONE'] truth=['Pasta al pomodoro', 'Vegetable curry'] 
- g_paraphrase-038 [g_paraphrase, room_service, en] "a toasted triple decker with chicken and bacon" -> none  raw=['NONE'] truth=['Club sandwich', 'Fruit plate'] 
- g_paraphrase-041 [g_paraphrase, room_service, en] "cut melon, pineapple and grapes" -> none  raw=['NONE'] truth=['Fruit plate'] 
- g_paraphrase-042 [g_paraphrase, room_service, it] "un po di gruyere e appenzeller con crackers" -> none  raw=['NONE'] truth=['Cheese plate'] 
- g_paraphrase-043 [g_paraphrase, request_kinds, en] "they had to ring me at 6 so i dont miss my train" -> none  raw=['NONE'] truth=['wake_up'] 
- g_paraphrase-045 [g_paraphrase, request_kinds, fr] "de quoi m'essuyer, il en manquait" -> none  raw=['NONE'] truth=['extra_towels'] 
- g_paraphrase-046 [g_paraphrase, request_kinds, it] "qualcosa in piu per dormire con la testa alta, un altro guanciale" -> none  raw=['NONE'] truth=['extra_pillow'] 
- g_paraphrase-050 [g_paraphrase, request_kinds, fr] "garder la chambre jusqu'a 13h" -> none  raw=['NONE'] truth=['wake_up', 'iron', 'late_checkout'] 
- g_paraphrase-051 [g_paraphrase, request_kinds, en] "a reservation downstairs for two at 8" -> none  raw=['NONE'] truth=['parking', 'table_booking'] 
- g_paraphrase-053 [g_paraphrase, special_requests, en] "away from the street noise please" -> none  raw=['NONE'] truth=['quiet room', 'baby cot'] 
- g_paraphrase-056 [g_paraphrase, special_requests, en] "a rollaway for my son" -> none  raw=['NONE'] truth=['extra bed'] 
- g_paraphrase-057 [g_paraphrase, special_requests, it] "avere la stanza gia la mattina" -> none  raw=['NONE'] truth=['high floor', 'early check-in'] 
- g_paraphrase-058 [g_paraphrase, special_requests, en] "that id get there after midnight" -> none  raw=['NONE'] truth=['early check-in', 'late arrival'] 
- g_dialect_typo-006 [g_dialect_typo, minibar, gsw] "es flaeschli wisse" -> none  raw=['NONE'] truth=['Coca-Cola', 'White wine (Chasselas)'] 
- g_dialect_typo-010 [g_dialect_typo, minibar, gsw] "erdnüssli" -> none  raw=['NONE'] truth=['Coca-Cola', 'Salted peanuts'] 
- g_dialect_typo-013 [g_dialect_typo, minibar, fr] "des ricolas" -> none  raw=['NONE'] truth=['Lindt chocolate', 'Ricola drops'] 
- g_dialect_typo-018 [g_dialect_typo, bar, gsw] "e stange" -> none  raw=['NONE'] truth=['Beer', 'Glass of white wine', 'Mineral water'] 
- g_dialect_typo-020 [g_dialect_typo, bar, gsw] "es glas wisse" -> none  raw=['NONE'] truth=['Espresso', 'Glass of white wine', 'Gin tonic'] 
- g_dialect_typo-025 [g_dialect_typo, bar, gsw] "e süessmoscht" -> none  raw=['NONE'] truth=['Beer', 'Apple juice'] 
- g_dialect_typo-034 [g_dialect_typo, restaurant, it] "pasta al pomodro" -> none  raw=['NONE'] truth=['Zürcher Geschnetzeltes', 'Pasta al pomodoro', 'Fish of the day'] 
- g_dialect_typo-038 [g_dialect_typo, room_service, en] "clubsandwhich" -> none  raw=['NONE'] truth=['Club sandwich'] 
- g_dialect_typo-040 [g_dialect_typo, room_service, gsw] "e süppli" -> none  raw=['NONE'] truth=['Soup of the day', 'Cheese plate'] 
- g_dialect_typo-046 [g_dialect_typo, request_kinds, gsw] "nomol es chüssi" -> none  raw=['NONE'] truth=['extra_pillow'] 
- g_dialect_typo-047 [g_dialect_typo, request_kinds, de] "gepack abgeben" -> none  raw=['NONE'] truth=['extra_towels', 'luggage_storage'] 
- g_dialect_typo-049 [g_dialect_typo, request_kinds, gsw] "es büglise" -> none  raw=['NONE'] truth=['iron'] 
- g_dialect_typo-051 [g_dialect_typo, request_kinds, gsw] "en tisch reserviert für znacht" -> none  raw=['NONE'] truth=['taxi', 'table_booking', 'spa_booking'] 
- g_dialect_typo-057 [g_dialect_typo, special_requests, gsw] "früener ichecke" -> none  raw=['NONE'] truth=['early check-in'] 
- g_dialect_typo-058 [g_dialect_typo, special_requests, it] "arivo tardi" -> none  raw=['NONE'] truth=['baby cot', 'late arrival'] 
- g_other_lang-003 [g_other_lang, restaurant, es] "fondue de queso" -> wrong ['Tiramisu'] raw=['26 Tiramisu'] truth=['Cheese fondue', 'Vegetable curry'] 
- g_other_lang-021 [g_other_lang, bar, rm] "in te fraid" -> none  raw=['NONE'] truth=['Hot chocolate', 'Ice tea', 'Rivella'] 
- g_other_lang-024 [g_other_lang, request_kinds, rm] "in plimatsch supplementar" -> none  raw=['NONE'] truth=['wake_up', 'extra_pillow'] 
- g_other_lang-025 [g_other_lang, special_requests, rm] "in auzament sisum" -> none  raw=['NONE'] truth=['high floor', 'extra bed'] 
- g_other_lang-028 [g_other_lang, restaurant, sq] "peshkun e dites" -> none  raw=['NONE'] truth=['Pasta al pomodoro', 'Fish of the day'] 
- g_other_lang-030 [g_other_lang, special_requests, sq] "nje krevat shtese" -> none  raw=['NONE'] truth=['quiet room', 'extra bed'] 
- g_other_lang-033 [g_other_lang, restaurant, hr] "tjestenina s rajcicom" -> none  raw=['NONE'] truth=['Pasta al pomodoro'] 
- g_other_lang-035 [g_other_lang, special_requests, hr] "raniju prijavu u sobu" -> none  raw=['NONE'] truth=['early check-in'] 
- n_true-003 [n_true, restaurant, gsw] "nüt" -> none  raw=['NONE'] truth=[] 
- n_true-004 [n_true, room_service, gsw] "nüt gha" -> none  raw=['NONE'] truth=[] 
- n_true-015 [n_true, restaurant, fr] "je n'ai rien demande" -> none  raw=['NONE'] truth=[] 
- i_nearmiss-004 [i_nearmiss, bar, es] "un cafe solo" -> credited ['Cappuccino'] raw=['97 Cappuccino'] truth=['Cappuccino', 'Aperol Spritz'] 
- i_category-002 [i_category, bar, en] "a glass of wine" -> credited ['Glass of white wine'] raw=['96 Glass of white wine'] truth=['Espresso', 'Cappuccino', 'Glass of white wine'] 
- i_category-010 [i_category, bar, en] "a soft drink" -> credited ['Apple juice'] raw=['25 Apple juice'] truth=['Cappuccino', 'Apple juice', 'Rivella'] 
- i_category-014 [i_category, bar, en] "a juice" -> credited ['Apple juice'] raw=['53 Apple juice'] truth=['Espresso', 'Apple juice'] 
- i_category-023 [i_category, minibar, de] "was salziges zum knabbern" -> credited ['Salted peanuts'] raw=['71 Salted peanuts'] truth=['Salted peanuts', 'Gummy bears'] 
- i_category-025 [i_category, minibar, fr] "une boisson gazeuse" -> credited ['Coca-Cola'] raw=['36 Coca-Cola'] truth=['Coca-Cola'] 
- i_category-037 [i_category, restaurant, it] "qualcosa di vegetariano" -> credited ['Vegetable curry'] raw=['55 Vegetable curry'] truth=['Fish of the day', 'Vegetable curry'] 
- i_list-003 [i_list, bar, it] "uno spritz / un bicchiere di bianco o una cioccolata calda" -> credited ['Aperol Spritz'] raw=['35 Aperol Spritz'] truth=['Aperol Spritz'] 
- i_list-011 [i_list, bar, it] "un espresso / un whisky / uno spritz / un bicchiere di bianco / una birra o un succo di mela" -> credited ['Espresso'] raw=['80 Espresso'] truth=['Espresso'] 
- i_list-024 [i_list, minibar, en] "the white wine paprika crisps a coke mineral water or orange juice" -> credited ['White wine (Chasselas)'] raw=['60 White wine (Chasselas)'] truth=['White wine (Chasselas)', 'Gummy bears'] 
- i_list-037 [i_list, restaurant, de] "gemuesecurry zuercher geschnetzeltes raclette roesti oder caesar salat" -> credited ['Vegetable curry'] raw=['28 Vegetable curry'] truth=['Vegetable curry'] 
- a_label-040 [a_label, room_service, de] "Cheese plate | correct=1" -> credited ['Cheese plate'] raw=['26 Cheese plate'] truth=['Cheese plate'] 
