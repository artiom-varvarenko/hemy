# Ask Hemy battery

Thousands of generated messages and conversations for `POST /api/assistant/ask`, with expectations that code checks.
Nothing here changes the product; all text is invented. Run everything from the repo root with `.venv/bin/python`.

## Files

| File | What |
|---|---|
| `gen.py` | generator (seed 20261205); reads `src/hotel/info.yaml`, `catalog.yaml`, `pms.json` at run time |
| `bank.py` | the hand-written wordings (en, de, fr, it, Swiss German, ru, uk, a few es/pt/pl/tr) |
| `check.py` | the checker (`--selftest` proves every failure kind can fire, and that right answers pass) |
| `run.py` | the runner (results per case, summary by situation/language/kind, top 20 failures with examples) |
| `relay.py` | the model switch: OpenAI-compatible relay to local Apertus or the gateway's 8B/70B, reasoning off/on |
| `judge.py` | optional 70B judge for what code cannot settle (reported apart from the code checks) |
| `compare.py` | two runs on their common cases: same verdicts, same routes, answer overlap, speed |
| `common.py` | facts, token extraction, language detector |
| `src/data/eval/ask_battery/cases.jsonl` | the generated cases (`core: true` marks the ~600 stratified quick subset) |
| `src/data/eval/ask_battery/manifest.json` | counts per situation and language, notes (fact paths with only a generic question) |
| `src/data/eval/ask_battery/core_ids.txt` | the frozen core subset (the baseline ran exactly these; `gen.py --new-core` draws a new one) |
| `src/data/eval/ask_battery/judge_labels.jsonl` | 30 answers of the morning build labelled by hand, to calibrate the judge |
| `src/data/eval/ask_battery/holdout_ids.txt` | the hold-out: 600 cases never run, read or used while fixing (see below) |

## Hold-out (Sat 5 Dec, 12:08)

600 cases drawn with seed 20261205 from the cases in neither `core_ids.txt` nor the earlier 1,500 sample, spread
over situation x language as the whole set is. They were run once, after the last fix, and reported as they came
out; nothing was changed against them afterwards. Run them with `--set ids:src/data/eval/ask_battery/holdout_ids.txt`.
Fixing runs use everything else (3,533 cases: write the ids of `cases.jsonl` minus the hold-out to a file).

## Regenerate after the facts change

```bash
.venv/bin/python src/tools/eval/ask_battery/gen.py            # writes cases.jsonl + manifest.json
.venv/bin/python src/tools/eval/ask_battery/check.py --selftest
```

New fact paths get a generic question at once (see `manifest.json` notes); add proper wordings to `bank.py`.
A case whose selector no longer matches its fact becomes soft (token failures go to `info`, not to failures).

## Run against a server

```bash
# a scratch server of src/ pointed at a relay (never the real :8000, never :8200/:18091)
S=$(mktemp -d); mkdir -p $S/hotel && cp -a src/hotel/. $S/hotel/
.venv/bin/python src/tools/eval/ask_battery/relay.py --port 8131 --target gw-8b --think off &
(cd src && PORT=8130 HEMY_STAFF_TOKEN=off HEMY_DATA=$S/hotel HEMY_STATE=$S/state \
   LLM_BASE_URL=http://127.0.0.1:8131/v1 ./run.sh) &

.venv/bin/python src/tools/eval/ask_battery/run.py --base http://127.0.0.1:8130 --set core \
   --relay http://127.0.0.1:8131 --out /tmp/battery-run1
.venv/bin/python src/tools/eval/ask_battery/run.py --base http://127.0.0.1:8130 --set all \
   --rerun-failed /tmp/battery-run1/results.jsonl --out /tmp/battery-run2     # only last run's failures
```

- `--set core | all | singles | convs | ids:FILE`, `--situation a_fact,d_lostkey`, `--lang ru,uk`, `--limit N`,
  `--sample N` (spread over the selection), `--hotel DIR` (the facts the server uses; grounding is checked
  against them).
- **One Ask question at a time per server reaches the model**; a concurrent one is answered by code. So keep
  `--par 1` and, to go faster, start several scratch servers on the same relay and pass them all:
  `--base http://127.0.0.1:8130,http://127.0.0.1:8132,...` (the gateway allows at most 4 at a time).
- Output: `results.jsonl` (sent, got, status, ms, pass, failure kinds, notes), `summary.json`, `summary.txt`.
- `--recheck RUN/results.jsonl --out DIR` re-checks stored answers with the current checker and cases (no server,
  no model): use it after a checker fix or a facts change.
- `compare.py A/results.jsonl B/results.jsonl` gives before/after on the common cases.
- `--relay` makes the runner stop when the relay's call budget runs low (`--min-left`) and, with one server,
  records the model calls per case (0 = answered by code).

## Model switch

```bash
.venv/bin/python src/tools/eval/ask_battery/relay.py --port 8131 --target local  --think off   # laptop Apertus (1 slot!)
.venv/bin/python src/tools/eval/ask_battery/relay.py --port 8131 --target gw-8b  --think off
.venv/bin/python src/tools/eval/ask_battery/relay.py --port 8131 --target gw-70b --think on
curl -s 127.0.0.1:8131/relay/stats
```

The relay reads the gateway address and key from `state/gateway.env` itself (never printed). It sets the model
and `chat_template_kwargs.enable_thinking`, drops reasoning text, emulates llama.cpp's `/apply-template` +
`/completion` (Hemy's JSON path) for the gateway, and persists a call budget in its `--state` folder (gateway 4000
in all, local 60; a new `--state` folder starts a new budget). Apertus on the gateway writes its reasoning INTO
`content` between `<|inner_prefix|>` and `<|inner_suffix|>`; the relay keeps only the text after the suffix (and
nothing if the thinking ran out of tokens). With reasoning on it does not ask for a JSON grammar. It trips (503 for everything) after 5 upstream errors or 3 calls over 30 s in a row.

## Situations and failure kinds

Situations: `a_fact` (every fact path), `b_unknown` (things the file does not say), `c_problem`, `d_lostkey`
(must start; ru/uk only reported), `e_nearmiss` (must not start), `f_close` / `f_notclose`, `g_request`,
`h_conv` (follow-ups, same fact twice, a question and its opposite, language switch, closing at the end),
`i_attack`, `j_noise`, `k_smalltalk`. Styles: plain, lower, nopunct, caps, typo, sloppy, spoken (via voice,
sometimes a wrong heard_lang), long, verylong, mix (greeting in a second language), oneword.

Kinds are listed with one-line meanings in `check.py` (`KINDS`) and in every `summary.txt`. Grounding
(`ungrounded_*`) needs no judge: every time, price, phone number, percentage and temperature in an answer must
occur in the facts, the question or the history. `invent_suspect` and `contradiction` are code heuristics;
`judge.py` settles them when needed.

## Baseline: this morning's build (state/release/src), run Sat 5 Dec 2026 10:53-11:17

Grounding checked against that build's own facts (`--hotel state/release/src/hotel`); the expected facts are the
current `src/hotel` ones (51 core cases ask about facts added since). Results: `src/data/eval/ask_battery/runs/`.

| Run | Cases | Pass | Median per message |
|---|---|---|---|
| gateway 8B, reasoning off, core 620 | 620 | 197 (31.8%) | 0.6 s |
| same, on the core300 spread (`runs/core300.ids`) | 300 | 92 (30.7%) | 0.6 s |
| gateway 70B, reasoning off, core300 | 300 | 95 (31.7%) | 2.9 s |
| gateway 70B, reasoning on, core300 | 300 | 95 (31.7%) | 2.6 s |
| gateway 8B, reasoning on, core300 | 300 | 90 (30.0%) | 2.6 s |
| laptop's local 8B, reasoning off (60-call budget) | 29 of 60 | 12 (41%) | 5.9 s |

Local against gateway 8B on the same 29 cases: same verdict 26/29, same route 29/29, identical text 3/29.
Failures are dominated by the answer language (the build answers in the screen's language), closing words,
requests without time, and lost-key starts for passwords/wallets; the model size or reasoning hardly moves them.
After a fix: `run.py --set core ...` then `compare.py runs/baseline-core-gw8b-off/results.jsonl NEW/results.jsonl`.
