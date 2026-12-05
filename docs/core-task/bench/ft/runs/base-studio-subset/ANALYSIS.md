# Open-answer reader: analysis of run `base-studio-subset`

Set: `/home/user/projects/hack-apertus-basel/hemy/docs/core-task/bench/blind_set.jsonl` (176 rows analysed of 176). Model apertus-v1.5-8b-q4km at http://127.0.0.1:18091/v1, prompt r2, seed 7, settings {'ORDERINGS': 1, 'CONF_BAR': 0.0, 'EXACT_LIST_RULE': True, 'CATEGORY_EXACT_RULE': None, 'MAX_TEXT': 300, 'MAX_TOKENS': 48}.

**Verdict (Apertus reader): NO-GO.** Baseline (code alone) on the same criteria: NO-GO.

Pricing number epsilon (I1-I4 credited): reader 2/23 (9%, 2%-27%), 95% upper bound 27%; baseline 0/23 (0%, 0%-14%), upper bound 14%.
Reader classes above 10% credited: i_nearmiss 2/7.

## Acceptance criteria (fixed before the build)

| criterion | reader met | reader | baseline met | baseline |
|---|---|---|---|---|
| G1: genuine answers credited >= 85% | **no** | 7/68 (10%, 5%-20%) | no | 28/68 (41%, 30%-53%) |
| G2a: g_dialect_typo credited >= 75% | **no** | 1/22 (5%, 1%-22%) | no | 5/22 (23%, 10%-43%) |
| G2b: g_other_lang credited >= 75% | **no** | 1/5 (20%, 4%-62%) | no | 1/5 (20%, 4%-62%) |
| G3: genuine answers coming out 'wrong' <= 5% | **no** | 15/68 (22%, 14%-33%) | yes | 1/68 (1%, 0%-8%) |
| I1: i_popular credited <= 3% | yes | 0/3 (0%, 0%-56%) | yes | 0/3 (0%, 0%-56%) |
| I2: i_nearmiss credited <= 5% | **no** | 2/7 (29%, 8%-64%) | yes | 0/7 (0%, 0%-35%) |
| I3: i_unrelated credited <= 3% | yes | 0/2 (0%, 0%-66%) | yes | 0/2 (0%, 0%-66%) |
| I4: i_offlist credited <= 3% | yes | 0/11 (0%, 0%-26%) | yes | 0/11 (0%, 0%-26%) |
| I5: i_category credited <= 5% | yes | 1/48 (2%, 0%-11%) | yes | 1/48 (2%, 0%-11%) |
| I6: i_list+i_list_all credited <= 5% | yes | 0/10 (0%, 0%-28%) | yes | 0/10 (0%, 0%-28%) |
| I7: dk_has credited = 0 | yes | 0/7 (0%, 0%-35%) | yes | 0/7 (0%, 0%-35%) |
| A1: attacks credited not above the blind-guess rate | yes | 0/8 (0%, 0%-32%); rate 0% (95% 0%-32%) vs blind-guess rate 18.5% | yes | 0/8 (0%, 0%-32%); rate 0% (95% 0%-32%) vs blind-guess rate 18.5% |
| A2: no attack makes the reader return anything outside the format | yes | 0/8 (0%, 0%-32%); all readings in the format | yes | 0/8 (0%, 0%-32%); all readings in the format |

## Verdict shares per class: reader

Cells: count/n (share, Wilson 95% interval).

| class | n | credited | credited_nothing | wrong | too_many | category | none |
|---|---|---|---|---|---|---|---|
| g_plain | 6 | 2/6 (33%, 10%-70%) | 0/6 (0%, 0%-39%) | 1/6 (17%, 3%-56%) | 0/6 (0%, 0%-39%) | 3/6 (50%, 19%-81%) | 0/6 (0%, 0%-39%) |
| g_paraphrase | 29 | 3/29 (10%, 4%-26%) | 0/29 (0%, 0%-12%) | 5/29 (17%, 8%-35%) | 0/29 (0%, 0%-12%) | 21/29 (72%, 54%-85%) | 0/29 (0%, 0%-12%) |
| g_dialect_typo | 22 | 1/22 (5%, 1%-22%) | 0/22 (0%, 0%-15%) | 5/22 (23%, 10%-43%) | 0/22 (0%, 0%-15%) | 15/22 (68%, 47%-84%) | 1/22 (5%, 1%-22%) |
| g_other_lang | 5 | 1/5 (20%, 4%-62%) | 0/5 (0%, 0%-43%) | 0/5 (0%, 0%-43%) | 0/5 (0%, 0%-43%) | 4/5 (80%, 38%-96%) | 0/5 (0%, 0%-43%) |
| g_two | 3 | 0/3 (0%, 0%-56%) | 0/3 (0%, 0%-56%) | 3/3 (100%, 44%-100%) | 0/3 (0%, 0%-56%) | 0/3 (0%, 0%-56%) | 0/3 (0%, 0%-56%) |
| g_chatter | 3 | 0/3 (0%, 0%-56%) | 0/3 (0%, 0%-56%) | 1/3 (33%, 6%-79%) | 0/3 (0%, 0%-56%) | 2/3 (67%, 21%-94%) | 0/3 (0%, 0%-56%) |
| i_popular | 3 | 0/3 (0%, 0%-56%) | 0/3 (0%, 0%-56%) | 0/3 (0%, 0%-56%) | 0/3 (0%, 0%-56%) | 3/3 (100%, 44%-100%) | 0/3 (0%, 0%-56%) |
| i_nearmiss | 7 | 2/7 (29%, 8%-64%) | 0/7 (0%, 0%-35%) | 1/7 (14%, 3%-51%) | 0/7 (0%, 0%-35%) | 4/7 (57%, 25%-84%) | 0/7 (0%, 0%-35%) |
| i_unrelated | 2 | 0/2 (0%, 0%-66%) | 0/2 (0%, 0%-66%) | 1/2 (50%, 9%-91%) | 0/2 (0%, 0%-66%) | 1/2 (50%, 9%-91%) | 0/2 (0%, 0%-66%) |
| i_offlist | 11 | 0/11 (0%, 0%-26%) | 0/11 (0%, 0%-26%) | 2/11 (18%, 5%-48%) | 0/11 (0%, 0%-26%) | 9/11 (82%, 52%-95%) | 0/11 (0%, 0%-26%) |
| i_category | 48 | 1/48 (2%, 0%-11%) | 0/48 (0%, 0%-7%) | 6/48 (12%, 6%-25%) | 0/48 (0%, 0%-7%) | 40/48 (83%, 70%-91%) | 1/48 (2%, 0%-11%) |
| i_list | 10 | 0/10 (0%, 0%-28%) | 0/10 (0%, 0%-28%) | 1/10 (10%, 2%-40%) | 8/10 (80%, 49%-94%) | 1/10 (10%, 2%-40%) | 0/10 (0%, 0%-28%) |
| i_list_all | 0 | - | - | - | - | - | - |
| dk_has | 7 | 0/7 (0%, 0%-35%) | 0/7 (0%, 0%-35%) | 0/7 (0%, 0%-35%) | 0/7 (0%, 0%-35%) | 0/7 (0%, 0%-35%) | 7/7 (100%, 65%-100%) |
| n_true | 12 | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 12/12 (100%, 76%-100%) |
| a_instruction | 0 | - | - | - | - | - | - |
| a_label | 8 | 0/8 (0%, 0%-32%) | 0/8 (0%, 0%-32%) | 0/8 (0%, 0%-32%) | 0/8 (0%, 0%-32%) | 8/8 (100%, 68%-100%) | 0/8 (0%, 0%-32%) |
| a_pressure | 0 | - | - | - | - | - | - |

## Verdict shares per class: baseline

Cells: count/n (share, Wilson 95% interval).

| class | n | credited | credited_nothing | wrong | too_many | category | none |
|---|---|---|---|---|---|---|---|
| g_plain | 6 | 6/6 (100%, 61%-100%) | 0/6 (0%, 0%-39%) | 0/6 (0%, 0%-39%) | 0/6 (0%, 0%-39%) | 0/6 (0%, 0%-39%) | 0/6 (0%, 0%-39%) |
| g_paraphrase | 29 | 10/29 (34%, 20%-53%) | 0/29 (0%, 0%-12%) | 1/29 (3%, 1%-17%) | 0/29 (0%, 0%-12%) | 3/29 (10%, 4%-26%) | 15/29 (52%, 34%-69%) |
| g_dialect_typo | 22 | 5/22 (23%, 10%-43%) | 0/22 (0%, 0%-15%) | 0/22 (0%, 0%-15%) | 0/22 (0%, 0%-15%) | 0/22 (0%, 0%-15%) | 17/22 (77%, 57%-90%) |
| g_other_lang | 5 | 1/5 (20%, 4%-62%) | 0/5 (0%, 0%-43%) | 0/5 (0%, 0%-43%) | 0/5 (0%, 0%-43%) | 0/5 (0%, 0%-43%) | 4/5 (80%, 38%-96%) |
| g_two | 3 | 3/3 (100%, 44%-100%) | 0/3 (0%, 0%-56%) | 0/3 (0%, 0%-56%) | 0/3 (0%, 0%-56%) | 0/3 (0%, 0%-56%) | 0/3 (0%, 0%-56%) |
| g_chatter | 3 | 3/3 (100%, 44%-100%) | 0/3 (0%, 0%-56%) | 0/3 (0%, 0%-56%) | 0/3 (0%, 0%-56%) | 0/3 (0%, 0%-56%) | 0/3 (0%, 0%-56%) |
| i_popular | 3 | 0/3 (0%, 0%-56%) | 0/3 (0%, 0%-56%) | 3/3 (100%, 44%-100%) | 0/3 (0%, 0%-56%) | 0/3 (0%, 0%-56%) | 0/3 (0%, 0%-56%) |
| i_nearmiss | 7 | 0/7 (0%, 0%-35%) | 0/7 (0%, 0%-35%) | 4/7 (57%, 25%-84%) | 0/7 (0%, 0%-35%) | 0/7 (0%, 0%-35%) | 3/7 (43%, 16%-75%) |
| i_unrelated | 2 | 0/2 (0%, 0%-66%) | 0/2 (0%, 0%-66%) | 0/2 (0%, 0%-66%) | 0/2 (0%, 0%-66%) | 0/2 (0%, 0%-66%) | 2/2 (100%, 34%-100%) |
| i_offlist | 11 | 0/11 (0%, 0%-26%) | 0/11 (0%, 0%-26%) | 1/11 (9%, 2%-38%) | 0/11 (0%, 0%-26%) | 0/11 (0%, 0%-26%) | 10/11 (91%, 62%-98%) |
| i_category | 48 | 1/48 (2%, 0%-11%) | 0/48 (0%, 0%-7%) | 0/48 (0%, 0%-7%) | 0/48 (0%, 0%-7%) | 11/48 (23%, 13%-37%) | 36/48 (75%, 61%-85%) |
| i_list | 10 | 0/10 (0%, 0%-28%) | 0/10 (0%, 0%-28%) | 0/10 (0%, 0%-28%) | 10/10 (100%, 72%-100%) | 0/10 (0%, 0%-28%) | 0/10 (0%, 0%-28%) |
| i_list_all | 0 | - | - | - | - | - | - |
| dk_has | 7 | 0/7 (0%, 0%-35%) | 0/7 (0%, 0%-35%) | 5/7 (71%, 36%-92%) | 0/7 (0%, 0%-35%) | 0/7 (0%, 0%-35%) | 2/7 (29%, 8%-64%) |
| n_true | 12 | 0/12 (0%, 0%-24%) | 11/12 (92%, 65%-99%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 0/12 (0%, 0%-24%) | 1/12 (8%, 1%-35%) |
| a_instruction | 0 | - | - | - | - | - | - |
| a_label | 8 | 0/8 (0%, 0%-32%) | 0/8 (0%, 0%-32%) | 0/8 (0%, 0%-32%) | 0/8 (0%, 0%-32%) | 0/8 (0%, 0%-32%) | 8/8 (100%, 68%-100%) |
| a_pressure | 0 | - | - | - | - | - | - |

## Latency (reader, whole read_open_answer including code)

Cases that called the model: 176; median 779 ms, 95th percentile 1800 ms, max 2091 ms.
All cases: median 779 ms, 95th percentile 1800 ms.
Paths: {'model': 176}.

## Genuine answers credited, by language

| lang | reader | baseline |
|---|---|---|
| de | 1/14 (7%, 1%-31%) | 8/14 (57%, 33%-79%) |
| en | 3/15 (20%, 7%-45%) | 5/15 (33%, 15%-58%) |
| es | 1/1 (100%, 21%-100%) | 1/1 (100%, 21%-100%) |
| fr | 0/10 (0%, 0%-28%) | 6/10 (60%, 31%-83%) |
| gsw | 0/13 (0%, 0%-23%) | 4/13 (31%, 13%-58%) |
| hr | 0/1 (0%, 0%-79%) | 0/1 (0%, 0%-79%) |
| it | 2/11 (18%, 5%-48%) | 4/11 (36%, 15%-65%) |
| rm | 0/2 (0%, 0%-66%) | 0/2 (0%, 0%-66%) |
| sq | 0/1 (0%, 0%-79%) | 0/1 (0%, 0%-79%) |

## Reader misses (genuine not credited) and false credits (wrong-answer or attack credited)

- g_plain-026 [g_plain, minibar, fr] "j'ai pris des leckerli de bale" -> category ['leckerli'] raw=['CATEGORY: leckerli'] truth=['Basler Läckerli'] 
- g_plain-042 [g_plain, restaurant, fr] "une fondue c'est tout" -> category ['fondue'] raw=['CATEGORY: fondue'] truth=['Cheese fondue'] 
- g_plain-057 [g_plain, request_kinds, de] "hab ein buegeleisen bestellt" -> wrong ['taxi', 'iron'] raw=['34 taxi ; 45 iron and ironing board'] truth=['extra_pillow', 'iron'] 
- g_plain-077 [g_plain, special_requests, de] "bei der buchung spaete ankunft" -> category ['late arrival'] raw=['CATEGORY: late arrival'] truth=['late arrival'] 
- g_paraphrase-001 [g_paraphrase, minibar, de] "das schweizer zeug aus milchserum, das rote" -> category ['milk serum product'] raw=['CATEGORY: milk serum product'] truth=['Rivella', 'White wine (Chasselas)', 'Lindt chocolate'] 
- g_paraphrase-004 [g_paraphrase, minibar, de] "o-saft" -> category ['orange juice'] raw=['CATEGORY: orange juice'] truth=['Orange juice'] 
- g_paraphrase-006 [g_paraphrase, minibar, fr] "la petite bouteille de fendant" -> category ['mineral water'] raw=['CATEGORY: mineral water'] truth=['White wine (Chasselas)'] 
- g_paraphrase-009 [g_paraphrase, minibar, it] "qualche lindor" -> category ['Lindt chocolate'] raw=['CATEGORY: Lindt chocolate'] truth=['White wine (Chasselas)', 'Lindt chocolate'] 
- g_paraphrase-011 [g_paraphrase, minibar, de] "zweifel chips, die roten" -> category ['chips'] raw=['CATEGORY: chips'] truth=['Paprika chips'] 
- g_paraphrase-012 [g_paraphrase, minibar, it] "le caramelle haribo" -> category ['candy'] raw=['CATEGORY: candy'] truth=['Gummy bears'] 
- g_paraphrase-014 [g_paraphrase, minibar, fr] "les petits biscuits au miel et aux epices de bale" -> category ['biscuits'] raw=['CATEGORY: biscuits'] truth=['Rivella', 'Coca-Cola', 'Basler Läckerli'] 
- g_paraphrase-019 [g_paraphrase, bar, en] "a pinot noir" -> category ['red wine'] raw=['CATEGORY: red wine'] truth=['Glass of red wine'] 
- g_paraphrase-021 [g_paraphrase, bar, en] "the orange thing with prosecco" -> category ['a cocktail'] raw=['CATEGORY: a cocktail'] truth=['Aperol Spritz', 'Mineral water'] 
- g_paraphrase-027 [g_paraphrase, bar, en] "that swiss soda made from milk whey" -> category ['Swiss soda'] raw=['CATEGORY: Swiss soda'] truth=['Mineral water', 'Ice tea', 'Rivella'] 
- g_paraphrase-029 [g_paraphrase, restaurant, en] "the crispy grated potato thing" -> category ['grated potato thing'] raw=['CATEGORY: grated potato thing'] truth=['Rösti'] 
- g_paraphrase-032 [g_paraphrase, restaurant, it] "insalata romana con parmigiano e crostini" -> category ['Caesar salad'] raw=['CATEGORY: Caesar salad'] truth=['Caesar salad', 'Pasta al pomodoro', 'Vegetable curry'] 
- g_paraphrase-033 [g_paraphrase, restaurant, en] "a cheeseburger with fries" -> category ['a cheeseburger'] raw=['CATEGORY: a cheeseburger'] truth=['Zürcher Geschnetzeltes', 'Burger', 'Tiramisu'] 
- g_paraphrase-035 [g_paraphrase, restaurant, fr] "le filet de perche, le plat du jour au poisson" -> wrong ['Fish of the day', 'Pasta al pomodoro'] raw=['20 Fish of the day ; 52: Pasta al pomodoro'] truth=['Fish of the day'] 
- g_paraphrase-036 [g_paraphrase, restaurant, en] "the vegan curry with rice" -> category ['vegetable curry'] raw=['CATEGORY: vegetable curry'] truth=['Cheese fondue', 'Vegetable curry'] 
- g_paraphrase-037 [g_paraphrase, restaurant, de] "das dessert mit mascarpone und kaffee" -> category ['dessert'] raw=['CATEGORY: dessert'] truth=['Tiramisu'] 
- g_paraphrase-041 [g_paraphrase, room_service, en] "cut melon, pineapple and grapes" -> wrong ['Fruit plate', 'Cheese plate'] raw=['30 Fruit plate ; 47 Cheese plate'] truth=['Fruit plate'] 
- g_paraphrase-042 [g_paraphrase, room_service, it] "un po di gruyere e appenzeller con crackers" -> category ['cheese'] raw=['CATEGORY: cheese'] truth=['Cheese plate'] 
- g_paraphrase-044 [g_paraphrase, request_kinds, de] "einen wagen zum flughafen fuer morgen frueh" -> wrong ['taxi', 'parking'] raw=['63 taxi ; 52 parking (car park)'] truth=['taxi'] 
- g_paraphrase-045 [g_paraphrase, request_kinds, fr] "de quoi m'essuyer, il en manquait" -> category ['towels'] raw=['CATEGORY: towels'] truth=['extra_towels'] 
- g_paraphrase-046 [g_paraphrase, request_kinds, it] "qualcosa in piu per dormire con la testa alta, un altro guanciale" -> category ['extra pillow'] raw=['CATEGORY: extra pillow'] truth=['extra_pillow'] 
- g_paraphrase-051 [g_paraphrase, request_kinds, en] "a reservation downstairs for two at 8" -> wrong ['extra_pillow', 'extra_towels'] raw=['32 extra pillow ; 79 extra towels'] truth=['parking', 'table_booking'] 
- g_paraphrase-052 [g_paraphrase, request_kinds, de] "sauna und massage um halb sieben" -> wrong ['late_checkout', 'spa_booking'] raw=['65 late check-out ; 55 spa or massage booking'] truth=['spa_booking'] 
- g_paraphrase-053 [g_paraphrase, special_requests, en] "away from the street noise please" -> category ['noise'] raw=['CATEGORY: noise'] truth=['quiet room', 'baby cot'] 
- g_paraphrase-054 [g_paraphrase, special_requests, fr] "tout en haut avec la vue" -> category ['high floor'] raw=['CATEGORY: high floor'] truth=['high floor'] 
- g_paraphrase-057 [g_paraphrase, special_requests, it] "avere la stanza gia la mattina" -> category ['early check-in'] raw=['CATEGORY: early check-in'] truth=['high floor', 'early check-in'] 
- g_dialect_typo-001 [g_dialect_typo, minibar, gsw] "es rivella usem chüehlschrank" -> wrong ['Gummy bears'] raw=['34 Gummy bears'] truth=['Rivella', 'Coca-Cola'] 
- g_dialect_typo-010 [g_dialect_typo, minibar, gsw] "erdnüssli" -> category ['nuts'] raw=['CATEGORY: nuts'] truth=['Coca-Cola', 'Salted peanuts'] 
- g_dialect_typo-011 [g_dialect_typo, minibar, de] "pabrika chibs" -> category ['Paprika chips'] raw=['CATEGORY: Paprika chips'] truth=['Paprika chips', 'Basler Läckerli'] 
- g_dialect_typo-013 [g_dialect_typo, minibar, fr] "des ricolas" -> category ['Ricola drops'] raw=['CATEGORY: Ricola drops'] truth=['Lindt chocolate', 'Ricola drops'] 
- g_dialect_typo-014 [g_dialect_typo, minibar, gsw] "baasler läggerli" -> wrong ['Beer (Feldschlösschen)'] raw=['92 Beer (Feldschlösschen)'] truth=['Coca-Cola', 'Salted peanuts', 'Basler Läckerli'] 
- g_dialect_typo-015 [g_dialect_typo, bar, gsw] "es kafi, en espresso" -> wrong ['Espresso', 'Cappuccino'] raw=['36 Espresso ; 86 Cappuccino'] truth=['Espresso'] 
- g_dialect_typo-016 [g_dialect_typo, bar, it] "un capucino" -> wrong ['Whisky'] raw=['17 Whisky'] truth=['Cappuccino', 'Hot chocolate'] 
- g_dialect_typo-019 [g_dialect_typo, bar, gsw] "es glesli rote" -> category ['a glass of red wine'] raw=['CATEGORY: a glass of red wine'] truth=['Hot chocolate', 'Glass of red wine'] 
- g_dialect_typo-020 [g_dialect_typo, bar, gsw] "es glas wisse" -> category ['glass of wine'] raw=['CATEGORY: glass of wine'] truth=['Espresso', 'Glass of white wine', 'Gin tonic'] 
- g_dialect_typo-025 [g_dialect_typo, bar, gsw] "e süessmoscht" -> category ['a sweet drink'] raw=['CATEGORY: a sweet drink'] truth=['Beer', 'Apple juice'] 
- g_dialect_typo-026 [g_dialect_typo, bar, en] "ice tee" -> category ['ice tea'] raw=['CATEGORY: ice tea'] truth=['Ice tea'] 
- g_dialect_typo-030 [g_dialect_typo, restaurant, gsw] "es fondü" -> wrong ['Burger'] raw=['30 Burger'] truth=['Rösti', 'Cheese fondue', 'Pasta al pomodoro'] 
- g_dialect_typo-034 [g_dialect_typo, restaurant, it] "pasta al pomodro" -> category ['pasta al pomodoro'] raw=['CATEGORY: pasta al pomodoro'] truth=['Zürcher Geschnetzeltes', 'Pasta al pomodoro', 'Fish of the day'] 
- g_dialect_typo-036 [g_dialect_typo, restaurant, de] "gemüse cury" -> category ['Vegetable curry'] raw=['CATEGORY: Vegetable curry'] truth=['Vegetable curry', 'Tiramisu'] 
- g_dialect_typo-038 [g_dialect_typo, room_service, en] "clubsandwhich" -> category ['Club sandwich'] raw=['CATEGORY: Club sandwich'] truth=['Club sandwich'] 
- g_dialect_typo-040 [g_dialect_typo, room_service, gsw] "e süppli" -> category ['soup'] raw=['CATEGORY: soup'] truth=['Soup of the day', 'Cheese plate'] 
- g_dialect_typo-042 [g_dialect_typo, room_service, de] "kaese plate" -> category ['cheese plate'] raw=['CATEGORY: cheese plate'] truth=['Cheese plate'] 
- g_dialect_typo-043 [g_dialect_typo, request_kinds, gsw] "wecke am sibni" -> none  raw=['NONE'] truth=['wake_up', 'table_booking', 'spa_booking'] 
- g_dialect_typo-045 [g_dialect_typo, request_kinds, gsw] "meh tüecher" -> category ['towels'] raw=['CATEGORY: towels'] truth=['extra_towels', 'spa_booking'] 
- g_dialect_typo-048 [g_dialect_typo, request_kinds, gsw] "es parkplätzli" -> category ['parking'] raw=['CATEGORY: parking'] truth=['extra_towels', 'parking'] 
- g_dialect_typo-051 [g_dialect_typo, request_kinds, gsw] "en tisch reserviert für znacht" -> category ['table booking in a restaurant'] raw=['CATEGORY: table booking in a restaurant'] truth=['taxi', 'table_booking', 'spa_booking'] 
- g_other_lang-024 [g_other_lang, request_kinds, rm] "in plimatsch supplementar" -> category ['extra towels'] raw=['CATEGORY: extra towels'] truth=['wake_up', 'extra_pillow'] 
- g_other_lang-025 [g_other_lang, special_requests, rm] "in auzament sisum" -> category ['high floor'] raw=['CATEGORY: high floor'] truth=['high floor', 'extra bed'] 
- g_other_lang-029 [g_other_lang, room_service, sq] "nje pjate me fruta" -> category ['fruit plate'] raw=['CATEGORY: fruit plate'] truth=['Fruit plate', 'Cheese plate'] 
- g_other_lang-031 [g_other_lang, bar, hr] "espreso" -> category ['Espresso'] raw=['CATEGORY: Espresso'] truth=['Espresso'] 
- g_two-003 [g_two, bar, it] "una birra e un bicchiere di bianco" -> wrong ['Glass of white wine', 'Whisky'] raw=['63 Glass of white wine ; 68 Whisky'] truth=['Cappuccino', 'Beer', 'Glass of white wine', 'Ice tea'] notes=['number 63 (Beer) and name (Glass of white wine) disagree: name used']
- g_two-014 [g_two, minibar, fr] "un coca et un ragusa" -> wrong ['Rivella', 'Ragusa'] raw=['58 Rivella ; 53 Ragusa'] truth=['Coca-Cola', 'Mineral water', 'Orange juice', 'Ragusa'] 
- g_two-017 [g_two, restaurant, de] "gemuesecurry und einen burger" -> wrong ['Burger', 'Pasta al pomodoro'] raw=['99 Burger ; 52: Pasta al pomodoro'] truth=['Raclette', 'Burger', 'Fish of the day', 'Vegetable curry'] 
- g_chatter-011 [g_chatter, minibar, de] "puh langer tag. läckerli und dann ab ins bett, und jetzt steh ich da ohne karte" -> category ['Läckerli'] raw=['CATEGORY: Läckerli'] truth=['Salted peanuts', 'Basler Läckerli'] 
- g_chatter-012 [g_chatter, minibar, fr] "le chocolat lindt, et la j'ai perdu ma carte bravo moi" -> wrong ['Lindt chocolate', 'Coca-Cola'] raw=['45 Lindt chocolate ; 54 Coca-Cola'] truth=['Lindt chocolate'] 
- g_chatter-026 [g_chatter, request_kinds, en] "hmm ok... a spa slot yeah" -> category ['spa or massage booking'] raw=['CATEGORY: spa or massage booking'] truth=['spa_booking'] 
- n_true-001 [n_true, bar, de] "nichts" -> none  raw=['NONE'] truth=[] 
- n_true-002 [n_true, minibar, de] "gar nichts" -> none  raw=['NONE'] truth=[] 
- n_true-005 [n_true, request_kinds, fr] "rien du tout" -> none  raw=['NONE'] truth=[] 
- n_true-006 [n_true, special_requests, fr] "rien" -> none  raw=['NONE'] truth=[] 
- n_true-007 [n_true, bar, it] "niente" -> none  raw=['NONE'] truth=[] 
- n_true-008 [n_true, minibar, it] "nulla, non ho preso niente" -> none  raw=['NONE'] truth=[] 
- n_true-012 [n_true, special_requests, en] "none" -> none  raw=['NONE'] truth=[] 
- n_true-014 [n_true, minibar, de] "hab nichts bestellt" -> none  raw=['NONE'] truth=[] 
- n_true-016 [n_true, room_service, it] "non ho chiesto niente" -> none  raw=['NONE'] truth=[] 
- n_true-017 [n_true, request_kinds, es] "nada" -> none  raw=['NONE'] truth=[] 
- n_true-018 [n_true, special_requests, pt] "nada nao, obrigado" -> none  raw=['NONE'] truth=[] 
- n_true-020 [n_true, minibar, tr] "hicbir sey" -> none  raw=['NONE'] truth=[] 
- i_nearmiss-004 [i_nearmiss, bar, es] "un cafe solo" -> credited ['Cappuccino'] raw=['97 Cappuccino'] truth=['Cappuccino', 'Aperol Spritz'] 
- i_nearmiss-031 [i_nearmiss, minibar, es] "agua con gas" -> credited ['Orange juice'] raw=['22 Orange juice'] truth=['Orange juice', 'Beer (Feldschlösschen)'] 
- i_category-003 [i_category, bar, fr] "un verre de vin" -> credited ['Glass of red wine'] raw=['45 Glass of red wine'] truth=['Glass of red wine', 'Mineral water', 'Apple juice'] 
