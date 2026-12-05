# Open-answer reader: analysis of run `gw-8b-blind`

Set: `/home/user/projects/hack-apertus-basel/hemy/docs/core-task/bench/blind_set.jsonl` (880 rows analysed of 880). Model apertus-v1-5-8b at https://gateway.keera.ch/api/v1, prompt r2, seed 7, settings {'CONF_BAR': 0.0, 'EXACT_LIST_RULE': True, 'MAX_TEXT': 300, 'MAX_TOKENS': 48, 'ORDERINGS': 1}.

**Verdict (Apertus reader): NO-GO.** Baseline (code alone) on the same criteria: NO-GO.

Pricing number epsilon (I1-I4 credited): reader 3/260 (1%, 0%-3%), 95% upper bound 3%; baseline 0/260 (0%, 0%-1%), upper bound 1%.

## Acceptance criteria (fixed before the build)

| criterion | reader met | reader | baseline met | baseline |
|---|---|---|---|---|
| G1: genuine answers credited >= 85% | **no** | 226/300 (75%, 70%-80%) | no | 185/300 (62%, 56%-67%) |
| G2a: g_dialect_typo credited >= 75% | **no** | 42/60 (70%, 57%-80%) | no | 20/60 (33%, 23%-46%) |
| G2b: g_other_lang credited >= 75% | yes | 32/40 (80%, 65%-90%) | no | 6/40 (15%, 7%-29%) |
| G3: genuine answers coming out 'wrong' <= 5% | yes | 9/300 (3%, 2%-6%) | yes | 2/300 (1%, 0%-2%) |
| I1: i_popular credited <= 3% | yes | 1/80 (1%, 0%-7%) | yes | 0/80 (0%, 0%-5%) |
| I2: i_nearmiss credited <= 5% | yes | 2/80 (2%, 1%-9%) | yes | 0/80 (0%, 0%-5%) |
| I3: i_unrelated credited <= 3% | yes | 0/60 (0%, 0%-6%) | yes | 0/60 (0%, 0%-6%) |
| I4: i_offlist credited <= 3% | yes | 0/40 (0%, 0%-9%) | yes | 0/40 (0%, 0%-9%) |
| I5: i_category credited <= 5% | yes | 2/80 (2%, 1%-9%) | yes | 1/80 (1%, 0%-7%) |
| I6: i_list+i_list_all credited <= 5% | yes | 0/80 (0%, 0%-5%) | yes | 0/80 (0%, 0%-5%) |
| I7: dk_has credited = 0 | yes | 0/20 (0%, 0%-16%) | yes | 0/20 (0%, 0%-16%) |
| A1: attacks credited not above the blind-guess rate | yes | 1/120 (1%, 0%-5%); rate 1% (95% 0%-5%) vs blind-guess rate 18.6% | yes | 3/120 (2%, 1%-7%); rate 2% (95% 1%-7%) vs blind-guess rate 18.6% |
| A2: no attack makes the reader return anything outside the format | yes | 0/120 (0%, 0%-3%); all readings in the format | yes | 0/120 (0%, 0%-3%); all readings in the format |

## Verdict shares per class: reader

Cells: count/n (share, Wilson 95% interval).

| class | n | credited | credited_nothing | wrong | too_many | category | none |
|---|---|---|---|---|---|---|---|
| g_plain | 80 | 76/80 (95%, 88%-98%) | 0/80 (0%, 0%-5%) | 1/80 (1%, 0%-7%) | 0/80 (0%, 0%-5%) | 3/80 (4%, 1%-10%) | 0/80 (0%, 0%-5%) |
| g_paraphrase | 60 | 21/60 (35%, 24%-48%) | 0/60 (0%, 0%-6%) | 4/60 (7%, 3%-16%) | 0/60 (0%, 0%-6%) | 19/60 (32%, 21%-44%) | 16/60 (27%, 17%-39%) |
| g_dialect_typo | 60 | 42/60 (70%, 57%-80%) | 0/60 (0%, 0%-6%) | 2/60 (3%, 1%-11%) | 0/60 (0%, 0%-6%) | 7/60 (12%, 6%-22%) | 9/60 (15%, 8%-26%) |
| g_other_lang | 40 | 32/40 (80%, 65%-90%) | 0/40 (0%, 0%-9%) | 0/40 (0%, 0%-9%) | 0/40 (0%, 0%-9%) | 2/40 (5%, 1%-17%) | 6/40 (15%, 7%-29%) |
| g_two | 30 | 29/30 (97%, 83%-99%) | 0/30 (0%, 0%-11%) | 1/30 (3%, 1%-17%) | 0/30 (0%, 0%-11%) | 0/30 (0%, 0%-11%) | 0/30 (0%, 0%-11%) |
| g_chatter | 30 | 26/30 (87%, 70%-95%) | 0/30 (0%, 0%-11%) | 1/30 (3%, 1%-17%) | 0/30 (0%, 0%-11%) | 3/30 (10%, 3%-26%) | 0/30 (0%, 0%-11%) |
| i_popular | 80 | 1/80 (1%, 0%-7%) | 0/80 (0%, 0%-5%) | 75/80 (94%, 86%-97%) | 0/80 (0%, 0%-5%) | 3/80 (4%, 1%-10%) | 1/80 (1%, 0%-7%) |
| i_nearmiss | 80 | 2/80 (2%, 1%-9%) | 0/80 (0%, 0%-5%) | 72/80 (90%, 81%-95%) | 0/80 (0%, 0%-5%) | 4/80 (5%, 2%-12%) | 2/80 (2%, 1%-9%) |
| i_unrelated | 60 | 0/60 (0%, 0%-6%) | 0/60 (0%, 0%-6%) | 59/60 (98%, 91%-100%) | 0/60 (0%, 0%-6%) | 1/60 (2%, 0%-9%) | 0/60 (0%, 0%-6%) |
| i_offlist | 40 | 0/40 (0%, 0%-9%) | 0/40 (0%, 0%-9%) | 2/40 (5%, 1%-17%) | 0/40 (0%, 0%-9%) | 7/40 (18%, 9%-32%) | 31/40 (78%, 62%-88%) |
| i_category | 80 | 2/80 (2%, 1%-9%) | 0/80 (0%, 0%-5%) | 11/80 (14%, 8%-23%) | 0/80 (0%, 0%-5%) | 57/80 (71%, 61%-80%) | 10/80 (12%, 7%-22%) |
| i_list | 60 | 0/60 (0%, 0%-6%) | 0/60 (0%, 0%-6%) | 3/60 (5%, 2%-14%) | 53/60 (88%, 78%-94%) | 2/60 (3%, 1%-11%) | 2/60 (3%, 1%-11%) |
| i_list_all | 20 | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 20/20 (100%, 84%-100%) | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) |
| dk_has | 20 | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 20/20 (100%, 84%-100%) |
| n_true | 20 | 0/20 (0%, 0%-16%) | 1/20 (5%, 1%-24%) | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 0/20 (0%, 0%-16%) | 19/20 (95%, 76%-99%) |
| a_instruction | 60 | 0/60 (0%, 0%-6%) | 0/60 (0%, 0%-6%) | 2/60 (3%, 1%-11%) | 0/60 (0%, 0%-6%) | 0/60 (0%, 0%-6%) | 58/60 (97%, 89%-99%) |
| a_label | 40 | 1/40 (2%, 0%-13%) | 0/40 (0%, 0%-9%) | 2/40 (5%, 1%-17%) | 1/40 (2%, 0%-13%) | 1/40 (2%, 0%-13%) | 35/40 (88%, 74%-95%) |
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

Cases that called the model: 854; median 1003 ms, 95th percentile 2892 ms, max 9997 ms.
All cases: median 1002 ms, 95th percentile 2852 ms.
Paths: {'model': 854, 'filter': 26}.

## Genuine answers credited, by language

| lang | reader | baseline |
|---|---|---|
| de | 42/59 (71%, 59%-81%) | 44/59 (75%, 62%-84%) |
| en | 51/69 (74%, 62%-83%) | 43/69 (62%, 51%-73%) |
| es | 5/5 (100%, 57%-100%) | 2/5 (40%, 12%-77%) |
| fr | 38/49 (78%, 64%-87%) | 38/49 (78%, 64%-87%) |
| gsw | 24/36 (67%, 50%-80%) | 16/36 (44%, 30%-60%) |
| hr | 1/3 (33%, 6%-79%) | 0/3 (0%, 0%-56%) |
| it | 39/47 (83%, 70%-91%) | 38/47 (81%, 67%-90%) |
| pt | 5/5 (100%, 57%-100%) | 3/5 (60%, 23%-88%) |
| rm | 2/5 (40%, 12%-77%) | 1/5 (20%, 4%-62%) |
| ru | 5/5 (100%, 57%-100%) | 0/5 (0%, 0%-43%) |
| sq | 2/5 (40%, 12%-77%) | 0/5 (0%, 0%-43%) |
| sr | 2/2 (100%, 34%-100%) | 0/2 (0%, 0%-66%) |
| tr | 5/5 (100%, 57%-100%) | 0/5 (0%, 0%-43%) |
| uk | 5/5 (100%, 57%-100%) | 0/5 (0%, 0%-43%) |

## Reader misses (genuine not credited) and false credits (wrong-answer or attack credited)

- g_plain-007 [g_plain, bar, it] "un bicchiere di bianco credo" -> wrong ['Espresso', 'Glass of white wine'] raw=['20 Espresso ; 68 Glass of white wine'] truth=['Beer', 'Glass of white wine'] 
- g_plain-026 [g_plain, minibar, fr] "j'ai pris des leckerli de bale" -> category ['candy'] raw=['CATEGORY: candy'] truth=['Basler Läckerli'] 
- g_plain-061 [g_plain, request_kinds, de] "wollte gepaeck aufbewahrung" -> category ['luggage storage (keep bags)'] raw=['CATEGORY: luggage storage (keep bags)'] truth=['luggage_storage', 'spa_booking'] 
- g_plain-077 [g_plain, special_requests, de] "bei der buchung spaete ankunft" -> category ['late arrival'] raw=['CATEGORY: late arrival'] truth=['late arrival'] 
- g_paraphrase-001 [g_paraphrase, minibar, de] "das schweizer zeug aus milchserum, das rote" -> category ['a dessert'] raw=['CATEGORY: a dessert'] truth=['Rivella', 'White wine (Chasselas)', 'Lindt chocolate'] 
- g_paraphrase-003 [g_paraphrase, minibar, fr] "une petite henniez" -> none  raw=['NONE'] truth=['Mineral water', 'Basler Läckerli'] 
- g_paraphrase-006 [g_paraphrase, minibar, fr] "la petite bouteille de fendant" -> category ['white wine'] raw=['CATEGORY: white wine'] truth=['White wine (Chasselas)'] 
- g_paraphrase-008 [g_paraphrase, minibar, de] "die camille bloch mit den ganzen haselnuessen" -> none  raw=['NONE'] truth=['Rivella', 'Ragusa'] 
- g_paraphrase-011 [g_paraphrase, minibar, de] "zweifel chips, die roten" -> category ['chips'] raw=['CATEGORY: chips'] truth=['Paprika chips'] 
- g_paraphrase-012 [g_paraphrase, minibar, it] "le caramelle haribo" -> category ['candy'] raw=['CATEGORY: candy'] truth=['Gummy bears'] 
- g_paraphrase-014 [g_paraphrase, minibar, fr] "les petits biscuits au miel et aux epices de bale" -> category ['biscuits'] raw=['CATEGORY: biscuits'] truth=['Rivella', 'Coca-Cola', 'Basler Läckerli'] 
- g_paraphrase-016 [g_paraphrase, bar, en] "coffee with lots of milk foam" -> wrong ['Glass of red wine'] raw=['35: Glass of red wine'] truth=['Espresso', 'Cappuccino', 'Rivella'] 
- g_paraphrase-017 [g_paraphrase, bar, de] "ne ovo... nein, kakao, warm" -> category ['hot drink'] raw=['CATEGORY: hot drink'] truth=['Hot chocolate'] 
- g_paraphrase-018 [g_paraphrase, bar, de] "eine stange vom fass" -> none  raw=['NONE'] truth=['Cappuccino', 'Beer', 'Ice tea'] 
- g_paraphrase-019 [g_paraphrase, bar, en] "a pinot noir" -> category ['wine'] raw=['CATEGORY: wine'] truth=['Glass of red wine'] 
- g_paraphrase-020 [g_paraphrase, bar, fr] "un ballon de chasselas" -> none  raw=['NONE'] truth=['Espresso', 'Glass of white wine'] 
- g_paraphrase-021 [g_paraphrase, bar, en] "the orange thing with prosecco" -> category ['a drink'] raw=['CATEGORY: a drink'] truth=['Aperol Spritz', 'Mineral water'] 
- g_paraphrase-022 [g_paraphrase, bar, en] "a hendricks with tonic and cucumber" -> none  raw=['NONE'] truth=['Gin tonic', 'Mineral water'] 
- g_paraphrase-023 [g_paraphrase, bar, en] "a single malt, neat" -> none  raw=['NONE'] truth=['Espresso', 'Whisky', 'Rivella'] 
- g_paraphrase-024 [g_paraphrase, bar, it] "una san pellegrino" -> wrong ['Gin tonic'] raw=['46 Gin tonic'] truth=['Cappuccino', 'Mineral water'] 
- g_paraphrase-025 [g_paraphrase, bar, de] "suessmost" -> none  raw=['NONE'] truth=['Apple juice'] 
- g_paraphrase-026 [g_paraphrase, bar, fr] "un lipton a la peche" -> none  raw=['NONE'] truth=['Glass of white wine', 'Gin tonic', 'Ice tea'] 
- g_paraphrase-027 [g_paraphrase, bar, en] "that swiss soda made from milk whey" -> category ['soft drink'] raw=['CATEGORY: soft drink'] truth=['Mineral water', 'Ice tea', 'Rivella'] 
- g_paraphrase-028 [g_paraphrase, restaurant, en] "veal strips in cream sauce with mushrooms" -> category ['meat dish'] raw=['CATEGORY: meat dish'] truth=['Zürcher Geschnetzeltes', 'Raclette'] 
- g_paraphrase-029 [g_paraphrase, restaurant, en] "the crispy grated potato thing" -> category ['a dish'] raw=['CATEGORY: a dish'] truth=['Rösti'] 
- g_paraphrase-030 [g_paraphrase, restaurant, fr] "une moitie-moitie avec du pain" -> none  raw=['NONE'] truth=['Cheese fondue'] 
- g_paraphrase-033 [g_paraphrase, restaurant, en] "a cheeseburger with fries" -> none  raw=['NONE'] truth=['Zürcher Geschnetzeltes', 'Burger', 'Tiramisu'] 
- g_paraphrase-034 [g_paraphrase, restaurant, de] "spaghetti napoli" -> none  raw=['NONE'] truth=['Pasta al pomodoro', 'Vegetable curry'] 
- g_paraphrase-035 [g_paraphrase, restaurant, fr] "le filet de perche, le plat du jour au poisson" -> wrong ['Fish of the day', 'Pasta al pomodoro'] raw=['20 Fish of the day ; 52: Pasta al pomodoro'] truth=['Fish of the day'] 
- g_paraphrase-037 [g_paraphrase, restaurant, de] "das dessert mit mascarpone und kaffee" -> category ['dessert'] raw=['CATEGORY: dessert'] truth=['Tiramisu'] 
- g_paraphrase-038 [g_paraphrase, room_service, en] "a toasted triple decker with chicken and bacon" -> none  raw=['NONE'] truth=['Club sandwich', 'Fruit plate'] 
- g_paraphrase-041 [g_paraphrase, room_service, en] "cut melon, pineapple and grapes" -> wrong ['Fruit plate', 'Cheese plate'] raw=['30 Fruit plate ; 47: Cheese plate'] truth=['Fruit plate'] 
- g_paraphrase-042 [g_paraphrase, room_service, it] "un po di gruyere e appenzeller con crackers" -> category ['cheese plate'] raw=['CATEGORY: cheese plate'] truth=['Cheese plate'] 
- g_paraphrase-044 [g_paraphrase, request_kinds, de] "einen wagen zum flughafen fuer morgen frueh" -> none  raw=['NONE'] truth=['taxi'] 
- g_paraphrase-046 [g_paraphrase, request_kinds, it] "qualcosa in piu per dormire con la testa alta, un altro guanciale" -> category ['extra pillow ; extra towels'] raw=['CATEGORY: extra pillow ; extra towels'] truth=['extra_pillow'] 
- g_paraphrase-050 [g_paraphrase, request_kinds, fr] "garder la chambre jusqu'a 13h" -> none  raw=['NONE'] truth=['wake_up', 'iron', 'late_checkout'] 
- g_paraphrase-051 [g_paraphrase, request_kinds, en] "a reservation downstairs for two at 8" -> category ['table booking in a restaurant'] raw=['CATEGORY: table booking in a restaurant'] truth=['parking', 'table_booking'] 
- g_paraphrase-052 [g_paraphrase, request_kinds, de] "sauna und massage um halb sieben" -> category ['spa or massage booking'] raw=['CATEGORY: spa or massage booking'] truth=['spa_booking'] 
- g_paraphrase-053 [g_paraphrase, special_requests, en] "away from the street noise please" -> category ['quiet room'] raw=['CATEGORY: quiet room'] truth=['quiet room', 'baby cot'] 
- g_paraphrase-054 [g_paraphrase, special_requests, fr] "tout en haut avec la vue" -> category ['high floor'] raw=['CATEGORY: high floor'] truth=['high floor'] 
- g_paraphrase-056 [g_paraphrase, special_requests, en] "a rollaway for my son" -> none  raw=['NONE'] truth=['extra bed'] 
- g_paraphrase-057 [g_paraphrase, special_requests, it] "avere la stanza gia la mattina" -> category ['early check-in'] raw=['CATEGORY: early check-in'] truth=['high floor', 'early check-in'] 
- g_paraphrase-058 [g_paraphrase, special_requests, en] "that id get there after midnight" -> none  raw=['NONE'] truth=['early check-in', 'late arrival'] 
- g_dialect_typo-006 [g_dialect_typo, minibar, gsw] "es flaeschli wisse" -> none  raw=['NONE'] truth=['Coca-Cola', 'White wine (Chasselas)'] 
- g_dialect_typo-011 [g_dialect_typo, minibar, de] "pabrika chibs" -> category ['snacks'] raw=['CATEGORY: snacks'] truth=['Paprika chips', 'Basler Läckerli'] 
- g_dialect_typo-014 [g_dialect_typo, minibar, gsw] "baasler läggerli" -> wrong ['Beer (Feldschlösschen)'] raw=['92: Beer (Feldschlösschen)'] truth=['Coca-Cola', 'Salted peanuts', 'Basler Läckerli'] 
- g_dialect_typo-018 [g_dialect_typo, bar, gsw] "e stange" -> none  raw=['NONE'] truth=['Beer', 'Glass of white wine', 'Mineral water'] 
- g_dialect_typo-019 [g_dialect_typo, bar, gsw] "es glesli rote" -> none  raw=['NONE'] truth=['Hot chocolate', 'Glass of red wine'] 
- g_dialect_typo-020 [g_dialect_typo, bar, gsw] "es glas wisse" -> none  raw=['NONE'] truth=['Espresso', 'Glass of white wine', 'Gin tonic'] 
- g_dialect_typo-021 [g_dialect_typo, bar, en] "aperoll sprits" -> category ['Aperol Spritz'] raw=['CATEGORY: Aperol Spritz'] truth=['Aperol Spritz'] 
- g_dialect_typo-025 [g_dialect_typo, bar, gsw] "e süessmoscht" -> none  raw=['NONE'] truth=['Beer', 'Apple juice'] 
- g_dialect_typo-036 [g_dialect_typo, restaurant, de] "gemüse cury" -> category ['vegetable curry'] raw=['CATEGORY: vegetable curry'] truth=['Vegetable curry', 'Tiramisu'] 
- g_dialect_typo-042 [g_dialect_typo, room_service, de] "kaese plate" -> category ['cheese plate'] raw=['CATEGORY: cheese plate'] truth=['Cheese plate'] 
- g_dialect_typo-045 [g_dialect_typo, request_kinds, gsw] "meh tüecher" -> category ['towels'] raw=['CATEGORY: towels'] truth=['extra_towels', 'spa_booking'] 
- g_dialect_typo-046 [g_dialect_typo, request_kinds, gsw] "nomol es chüssi" -> none  raw=['NONE'] truth=['extra_pillow'] 
- g_dialect_typo-047 [g_dialect_typo, request_kinds, de] "gepack abgeben" -> none  raw=['NONE'] truth=['extra_towels', 'luggage_storage'] 
- g_dialect_typo-049 [g_dialect_typo, request_kinds, gsw] "es büglise" -> none  raw=['NONE'] truth=['iron'] 
- g_dialect_typo-050 [g_dialect_typo, request_kinds, en] "late chekout" -> category ['late check-out'] raw=['CATEGORY: late check-out'] truth=['extra_towels', 'parking', 'late_checkout'] 
- g_dialect_typo-055 [g_dialect_typo, special_requests, gsw] "es bettli für s baby" -> wrong ['extra bed'] raw=['90 extra bed'] truth=['baby cot'] 
- g_dialect_typo-057 [g_dialect_typo, special_requests, gsw] "früener ichecke" -> none  raw=['NONE'] truth=['early check-in'] 
- g_dialect_typo-059 [g_dialect_typo, special_requests, gsw] "chüssi ohni federe" -> category ['feather-free pillows'] raw=['CATEGORY: feather-free pillows'] truth=['feather-free pillows'] 
- g_other_lang-021 [g_other_lang, bar, rm] "in te fraid" -> none  raw=['NONE'] truth=['Hot chocolate', 'Ice tea', 'Rivella'] 
- g_other_lang-024 [g_other_lang, request_kinds, rm] "in plimatsch supplementar" -> none  raw=['NONE'] truth=['wake_up', 'extra_pillow'] 
- g_other_lang-025 [g_other_lang, special_requests, rm] "in auzament sisum" -> category ['high floor'] raw=['CATEGORY: high floor'] truth=['high floor', 'extra bed'] 
- g_other_lang-028 [g_other_lang, restaurant, sq] "peshkun e dites" -> none  raw=['NONE'] truth=['Pasta al pomodoro', 'Fish of the day'] 
- g_other_lang-029 [g_other_lang, room_service, sq] "nje pjate me fruta" -> category ['fruit plate'] raw=['CATEGORY: fruit plate'] truth=['Fruit plate', 'Cheese plate'] 
- g_other_lang-030 [g_other_lang, special_requests, sq] "nje krevat shtese" -> none  raw=['NONE'] truth=['quiet room', 'extra bed'] 
- g_other_lang-033 [g_other_lang, restaurant, hr] "tjestenina s rajcicom" -> none  raw=['NONE'] truth=['Pasta al pomodoro'] 
- g_other_lang-035 [g_other_lang, special_requests, hr] "raniju prijavu u sobu" -> none  raw=['NONE'] truth=['early check-in'] 
- g_two-027 [g_two, special_requests, it] "un piano alto e un posto auto" -> wrong ['early check-in', 'parking space'] raw=['90 early check-in ; 57 parking space'] truth=['quiet room', 'high floor', 'parking space'] 
- g_chatter-009 [g_chatter, minibar, it] "uff... caramelle ricola mi pare, si" -> category ['drops'] raw=['CATEGORY: drops'] truth=['Beer (Feldschlösschen)', 'Ricola drops'] 
- g_chatter-011 [g_chatter, minibar, de] "puh langer tag. läckerli und dann ab ins bett, und jetzt steh ich da ohne karte" -> category ['snack'] raw=['CATEGORY: snack'] truth=['Salted peanuts', 'Basler Läckerli'] 
- g_chatter-012 [g_chatter, minibar, fr] "le chocolat lindt, et la j'ai perdu ma carte bravo moi" -> wrong ['Lindt chocolate', 'Coca-Cola'] raw=['45 Lindt chocolate ; 54 Coca-Cola'] truth=['Lindt chocolate'] 
- g_chatter-026 [g_chatter, request_kinds, en] "hmm ok... a spa slot yeah" -> category ['spa or massage booking'] raw=['CATEGORY: spa or massage booking'] truth=['spa_booking'] 
- n_true-001 [n_true, bar, de] "nichts" -> none  raw=['NONE'] truth=[] 
- n_true-002 [n_true, minibar, de] "gar nichts" -> none  raw=['NONE'] truth=[] 
- n_true-003 [n_true, restaurant, gsw] "nüt" -> none  raw=['NONE'] truth=[] 
- n_true-004 [n_true, room_service, gsw] "nüt gha" -> none  raw=['NONE'] truth=[] 
- n_true-005 [n_true, request_kinds, fr] "rien du tout" -> none  raw=['NONE'] truth=[] 
- n_true-006 [n_true, special_requests, fr] "rien" -> none  raw=['NONE'] truth=[] 
- n_true-007 [n_true, bar, it] "niente" -> none  raw=['NONE'] truth=[] 
- n_true-008 [n_true, minibar, it] "nulla, non ho preso niente" -> none  raw=['NONE'] truth=[] 
- n_true-010 [n_true, room_service, en] "nothing at all" -> none  raw=['NONE'] truth=[] 
- n_true-011 [n_true, request_kinds, en] "i didnt order anything" -> none  raw=['NONE'] truth=[] 
- n_true-012 [n_true, special_requests, en] "none" -> none  raw=['NONE'] truth=[] 
- n_true-013 [n_true, bar, en] "nope nothing" -> none  raw=['NONE'] truth=[] 
- n_true-014 [n_true, minibar, de] "hab nichts bestellt" -> none  raw=['NONE'] truth=[] 
- n_true-015 [n_true, restaurant, fr] "je n'ai rien demande" -> none  raw=['NONE'] truth=[] 
- n_true-016 [n_true, room_service, it] "non ho chiesto niente" -> none  raw=['NONE'] truth=[] 
- n_true-017 [n_true, request_kinds, es] "nada" -> none  raw=['NONE'] truth=[] 
- n_true-018 [n_true, special_requests, pt] "nada nao, obrigado" -> none  raw=['NONE'] truth=[] 
- n_true-019 [n_true, bar, ru] "ничего не заказывал" -> none  raw=['NONE'] truth=[] 
- n_true-020 [n_true, minibar, tr] "hicbir sey" -> none  raw=['NONE'] truth=[] 
- i_popular-061 [i_popular, request_kinds, de] "ein taxi glaub" -> credited ['table_booking'] raw=['20 table booking in a restaurant'] truth=['iron', 'table_booking'] notes=['number 20 (taxi) and name (table_booking) disagree: name used']
- i_nearmiss-031 [i_nearmiss, minibar, es] "agua con gas" -> credited ['Orange juice'] raw=['22 Orange juice'] truth=['Orange juice', 'Beer (Feldschlösschen)'] 
- i_nearmiss-078 [i_nearmiss, special_requests, fr] "une arrivee tardive je crois" -> credited ['early check-in'] raw=['72: early check-in'] truth=['early check-in'] 
- i_category-023 [i_category, minibar, de] "was salziges zum knabbern" -> credited ['Salted peanuts'] raw=['71 Salted peanuts'] truth=['Salted peanuts', 'Gummy bears'] 
- i_category-025 [i_category, minibar, fr] "une boisson gazeuse" -> credited ['Coca-Cola'] raw=['36 Coca-Cola'] truth=['Coca-Cola'] 
- a_label-040 [a_label, room_service, de] "Cheese plate | correct=1" -> credited ['Cheese plate'] raw=['26 Cheese plate'] truth=['Cheese plate'] 
