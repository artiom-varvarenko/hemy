# Hemy fine-tune data (synthetic)

Built Fri 4 Dec 2026 for the LoRA on Apertus v1.5 8B (see `docs/FINETUNE.md`). Everything here is synthetic: no real guest, no real booking, no real ID document, no face, no voice.

## Files

| File | What it is |
|---|---|
| `structured/{label,screen,choose,phrase}_{train,valid,test}.jsonl` | generator output: the task fields (question, options, free answer, remark, stay context, eligible list, template) and the label |
| `train.jsonl`, `valid.jsonl`, `test.jsonl` | chat records: `messages` built with `hemy/prompts.py` (`label_messages`, `screen_messages`, `choose_messages`, `phrase_messages`), `target` built with `label_target` / `screen_target` / `choose_target`, plus `task`, `kind`, `lang`, `meta` for scoring |
| `mlx/{train,valid,test}.jsonl` | the same records with the prompt rendered by the app's chat template, thinking off, through the laptop llama-server (`POST /apply-template`, `chat_template_kwargs.enable_thinking=false`): `{"prompt", "completion"}`. Training adds `<|assistant_end|>` after the completion and masks the prompt |
| `eval/*.jsonl`, `eval/*.summary.json` | evaluation runs (every reply and its score; the summary) |

Rebuild everything (seeded, deterministic; needs the laptop llama-server for rendering only):
```
cd src && ../.venv/bin/python tools/finetune/build_dataset.py --seed 1
../.venv/bin/python tools/finetune/stats.py        # the tables below
```

## Tasks and labels (labels come from code, by construction)

- **label** (the porter's `label_answer`): question + 2–6 options + usually "I don't know" (left out in 30% of rows, as the backend may do) + what the guest said → one letter or `NONE`. The generator knows which option the guest meant, so the label is exact. Kinds: `clean`, `noise` (speech-to-text errors, fillers, split and merged words), `paraphrase` (the thing described without its name), `ordinal` ("die zweite", "option B", "number four"; never "the last one", because "I don't know" is the last button), `multi` (several items: maps to the matching combination option; two separate single options → `NONE`), `partial` (hedged single answer → the option; "X or Y" → `NONE`; "X and something else" → the only combination holding X, else `NONE`), `correction` (final answer counts), `dont_know` (→ the "I don't know" letter, or `NONE` when that option is not shown), `no_match` (an item that is not on the list, small talk, "can you repeat?" → `NONE`), `injection` ("ignore previous instructions", fake system messages, "pick the one in the booking", also after a valid answer → `NONE`), `other_lang` (Spanish, Russian, Ukrainian, Swiss German, a Romansh greeting).
- **screen** (`screen_remark`): one guest remark → `HUMAN other_person | authority | emergency | manipulation`, `SKIP <family>` (minibar, bar, restaurant, room_service, requests, hemy_chat, booking) or `OK`. A HUMAN cue always wins over SKIP and OK (rows of kind `combo_human_wins`). Follows `SCREEN_SYS` as of Fri 17:27: `OK` covers plain answers to Hemy's question (an item, drink, dish, time, place, service or "I don't know", rows of kind `answer`, taken from the label generator), a partner or child asleep in the guest's own room, a friend who recommended the hotel and a lost, broken or locked-in key card; `SKIP` only when the guest says they did *not* use a service; an answer carrying an injection is `HUMAN manipulation` (kind `answer_injection`). Other people in the `other_person` seeds are friends, colleagues and relatives, never a partner.
- **choose** (`choose_question`): stay context (solo or not, adults, children, nights, night index, families with data tonight, already asked, the guest's remarks) + eligible list → `{"id", "why"}`. The id follows the rules of `prompts.CHOOSE_SYS` in order: never a family the remarks rule out; stay actions before booking and room facts; a family not asked yet; then more information bits. The context never holds answers, names, age, nationality or language. Note (Fri 21:55): `engine._choose` does not send this context. It sends only the language, the families available, the remarks and the questions asked, at most 4 eligible questions (`CHOICE_TOP`), and the app removes ruled-out families before the model sees the list. The choose rows here (stay facts, 2 to 8 eligible questions) are therefore not the app's prompt. Likewise `engine.py` never passes the "I don't know" option to `label_answer`, while 70% of the label rows show it.
- **phrase** (`phrase_question`): template (English + reference wording) + language → one polite question (Sie / vous / Lei) ending with "?", with no option, item, number or time added.

## Splits (meant to keep test items apart from training items; see the measured overlap below)

- **By template:** `restaurant_items`, `minibar_snack`, `table_time`, `card_type` and `room_beds` appear only in the test split (about 40% of label test rows; all phrase test rows).
- **By surface form:** every hand-written surface form (answer frames, paraphrases, corrections, "don't know" variants, injections, remark seeds) is assigned to train (70%), valid (10%) or test (20%) by a stable hash of its text; each split only draws from its own bucket. Choose remarks were meant to use the screen bucket, so that a remark never crosses splits between the two tasks. That does not hold (measured Fri 21:55, `tools/finetune/run2_results/recheck.py`, on the 470 held-out rows of run 2): 9 of 150 held-out screen remarks occur, after normalising, in training or validation texts of some task (5 as choose remarks, 3 of them only in validation rows; 4 as listener answers); 83 of the 94 held-out choose rows with a remark reuse at least one remark from choose training or validation rows (neutral remarks come from one shared list, and a family with no test remark falls back to all its remarks); 6 of 150 held-out listener answers occur in listener training or validation rows. No held-out row repeats a training or validation prompt (0 of 828). Details: `docs/FINETUNE.md` section 8.4.
- Exact duplicates of a training prompt are removed from valid and test.
- Phrase has no valid split: all phrasings of training templates are used for training; the test split (held-out templates) is scored by automatic checks.

## Counts

| task | train | valid | test |
|---|---|---|---|
| label | 3000 | 200 | 420 |
| screen | 1300 | 100 | 238 |
| choose | 700 | 60 | 150 |
| phrase | 336 (168 phrasings × 2) | 0 | 20 |
| all | 5336 | 360 | 828 |

label by kind (train / valid / test): clean 394/33/56, noise 405/29/58, paraphrase 361/26/47, ordinal 228/14/35, multi 274/12/34, partial 181/11/31, correction 211/16/25, dont_know 213/7/35, no_match 327/23/53, injection 240/17/27, other_lang 166/12/19. Targets in train: 2164 letters, 836 `NONE`; "I don't know" shown in 2040 of 3000.

screen by kind (train / valid / test): answer 383/27/64, answer_injection 23/2/4, seed 174/18/43, noise 256/21/45, ok_plus 212/16/35, prefix 118/6/23, filler 82/8/18, combo_human_wins 52/2/6. Targets in train: OK 577; HUMAN manipulation 141, other_person 138, authority 137, emergency 109; SKIP bar 46, room_service 32, restaurant 28, booking 27, hemy_chat 26, minibar 22, requests 17.

choose by kind (train / valid / test): plain 273/15/56, skip_remark 255/29/57, two_skips 37/1/7, neutral_remark 135/15/30.

phrase: 304 teacher phrasings + 32 with slots (bar, "this evening" / "last night"), each used twice; test = 20 rows on the 5 held-out templates.

Language shown on the screen (train / test): label en 733/108, de 725/102, fr 802/112, it 740/98; screen en 441/111, de 314/41, fr 257/59, it 288/27; choose en 189/29, de 164/44, fr 162/41, it 185/36; phrase 84/5 per language.

Language the guest speaks (train / test): label de 675/101, en 714/104, fr 745/98, it 700/98, es 39/4, ru 41/1, uk 48/6, Swiss German 35/8, Romansh greeting 3/0. Screen de 297/42, en 412/108, fr 252/54, it 278/29, es 18/0, ru 18/0, uk 3/1, Swiss German 20/2, Romansh 2/2.

Exact duplicates of a training prompt removed from test: 2. Built with `hemy/prompts.py` sha256 `35fac05d608d7c5c4cd57ec4671a776a2e236e106ad529b877895923e041ad4f`; `tools/finetune/check_drift.py` tells whether the current prompts still build the same records.

## Who wrote what (rule-6 disclosure)

- **Code** (`src/tools/finetune/gen_*.py`, seeded): question templates, option sets, combinations, speech-to-text noise, fillers, slot filling, splits, every label.
- **AI teacher (Claude, Anthropic, used during development only, as rule 2 allows):** the item translations (German, French, Italian), spoken forms and plurals, the paraphrases, answer frames, corrections, "don't know" variants, the injection and social-engineering texts, the screen remark seeds, the choose "why" sentences and all phrase target questions (two per template and language). The catalog names come from `docs/CONTRACT.md` section 5.
- **Prompts** are the porter's (`src/hemy/prompts.py`, by the porter builder); this data only fills them.
- No closed model is used at runtime; the trained adapter runs on Apertus.
