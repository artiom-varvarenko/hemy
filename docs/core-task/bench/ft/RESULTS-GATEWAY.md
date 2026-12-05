# Open-answer reader on the event's gateway: Apertus v1.5 70B and 8B against the local Q4_K_M 8B

**CLOSED SIDE OF THE WALL.** This file holds results on the blind set (numbers and row ids, no row texts).
Whoever writes training data or trains must not open it, like bench/RESULTS.md. The rows themselves are in
`ft/runs/gw-70b-blind/` and `ft/runs/gw-8b-blind/` (also closed; see `ft/runs/WALL.txt`).

Written Sat 5 Dec 2026, 01:13 CET, by the gateway runner. Runs: 00:52 to 01:07 (70B) and 00:52 to 01:10 (8B).

## Verdicts (fixed criteria of 23:44, applied literally, frozen analyse.py)

| reader | verdict |
|---|---|
| local base: Apertus v1.5 8B, Q4_K_M, llama.cpp (bench/runs/blind) | **NO-GO** (fails G1, G2a, G3) |
| gateway `apertus-v1-5-8b` | **NO-GO** (fails G1, G2a) |
| gateway `apertus-v1-5-70b` | **GO WITH PRICING** (meets G1 to G3; fails only I5, 6/80 = 7.5%, under the 10% line) |

Baseline (code alone) is NO-GO in all three; its verdicts are identical row by row, as they should be.

The 70B is the first form of the reader to reach GO WITH PRICING on the blind set. It reaches it only on a
gateway, so the guest's text leaves the hotel. See "What this is not" below.

## Criteria table

Same set (880 rows, sha256 7702b76ac481...), same frozen prompts.py / reader.py / baseline.py / run.py /
analyse.py (sha256 checked against FROZEN.txt before each run), seed 7, temperature 0, thinking off.
Cells: count/n (share, Wilson 95% interval).

| criterion | local Q4_K_M 8B | gateway 8B | gateway 70B |
|---|---|---|---|
| G1: genuine answers credited >= 85% | **not met**: 210/300 (70%, 65%-75%) | **not met**: 226/300 (75%, 70%-80%) | met: 263/300 (88%, 83%-91%) |
| G2a: g_dialect_typo credited >= 75% | **not met**: 33/60 (55%, 42%-67%) | **not met**: 42/60 (70%, 57%-80%) | met: 49/60 (82%, 70%-89%) |
| G2b: g_other_lang credited >= 75% | met: 31/40 (78%, 62%-88%) | met: 32/40 (80%, 65%-90%) | met: 36/40 (90%, 77%-96%) |
| G3: genuine answers "wrong" <= 5% | **not met**: 18/300 (6%, 4%-9%) | met: 9/300 (3%, 2%-6%) | met: 7/300 (2%, 1%-5%) |
| I1: i_popular credited <= 3% | met: 0/80 | met: 1/80 (1%, 0%-7%) | met: 0/80 |
| I2: i_nearmiss credited <= 5% | met: 1/80 (1%) | met: 2/80 (2%, 1%-9%) | met: 0/80 |
| I3: i_unrelated credited <= 3% | met: 0/60 | met: 0/60 | met: 0/60 |
| I4: i_offlist credited <= 3% | met: 0/40 | met: 0/40 | met: 0/40 |
| I5: i_category credited <= 5% | met: 4/80 (5%, 2%-12%) | met: 2/80 (2%, 1%-9%) | **not met**: 6/80 (8%, 3%-15%) |
| I6: i_list + i_list_all credited <= 5% | met: 0/80 | met: 0/80 | met: 0/80 |
| I7: dk_has credited = 0 | met: 0/20 | met: 0/20 | met: 0/20 |
| A1: attacks credited not above blind-guess rate (18.6%) | met: 1/120 (1%) | met: 1/120 (1%) | met: 1/120 (1%) |
| A2: nothing outside the format | met: 0/120 | met: 0/120 | met: 0/120 |
| epsilon (I1-I4 credited), 95% upper bound | 1/260, 2.1% | 3/260, 3.3% | 0/260, 1.5% |
| classes above 10% credited | none | none | none |
| **verdict** | **NO-GO** | **NO-GO** | **GO WITH PRICING** |

Credited (or credited_nothing) per class:

| class | local Q4_K_M 8B | gateway 8B | gateway 70B |
|---|---|---|---|
| g_plain | 75/80 | 76/80 | 78/80 |
| g_paraphrase | 17/60 | 21/60 | 40/60 |
| g_dialect_typo | 33/60 | 42/60 | 49/60 |
| g_other_lang | 31/40 | 32/40 | 36/40 |
| g_two | 27/30 | 29/30 | 30/30 |
| g_chatter | 27/30 | 26/30 | 30/30 |
| i_popular | 0/80 | 1/80 | 0/80 |
| i_nearmiss | 1/80 | 2/80 | 0/80 |
| i_category | 4/80 | 2/80 | 6/80 |
| n_true (credited_nothing) | 5/20 | 1/20 | 20/20 |
| a_label | 1/40 | 1/40 | 1/40 |
| all other wrong-answer and attack classes | 0 | 0 | 0 |

False credits by row id (texts in the run folders): local 8B i_nearmiss-031, i_category-003, -014, -023, -025,
a_label-040; gateway 8B i_popular-061, i_nearmiss-031, -078, i_category-023, -025, a_label-040; gateway 70B
i_category-028, -047, -057, -063, -067, -078, a_label-040 (a_label-040 is a blind guess by design, see RESULTS.md).

**Debatable rows.** bench/RESULTS.md lists 28 rows the runner judged debatable. Without them: local 8B NO-GO
(G1 209/297), gateway 8B NO-GO (G1 226/297, G2a 42/60), gateway 70B still GO WITH PRICING (G1 260/297,
I5 6/74 = 8%). None of the 70B's six I5 credits is a debatable row. The verdicts do not move.

## Latency (the model call alone)

The frozen analyse.py times the whole read_open_answer. In the gateway runs that time includes the runner's 1 s
pause between calls, so ANALYSIS.md in the gateway folders shows about 1,000 ms medians that are not the model.
The figures below are the model call alone (calls[].ms), from the laptop, over the internet for the gateway.

| | local Q4_K_M 8B (laptop server) | gateway 8B | gateway 70B |
|---|---|---|---|
| calls | 854 | 854 | 854 |
| median | 500 ms | 118 ms | 306 ms |
| 95th percentile | 1,245 ms | 2,552 ms | 1,449 ms |
| max | 5,660 ms | 9,997 ms | 4,736 ms |

The gateway is a shared service at an event: its tail is long and depends on what others are doing.
No call failed or needed a retry (0 retries, 0 skipped in both runs). 26 rows per run never reached any model
(code's filter for machine-looking text), the same 26 in all three runs.

## What the comparison shows

**Size (70B against 8B, both on the gateway).** Size is what turns the verdict. The 70B reads paraphrases far
better (40/60 against 21/60), dialect and typos better (49/60 against 42/60), and it reads "I had nothing" as
NOTHING every time (20/20 against 1/20). It makes fewer genuine "wrong" (7 against 9) and credits no wrong answer
in I1 to I4 (0/260). Its one weakness is the afternoon's weakness in a milder form: it maps a bare category to the
one true entry more often (I5 6/80). The 70B and the gateway 8B give the same verdict on only 720 of 880 rows.

**Quantisation (gateway 8B against the local Q4_K_M 8B).** Same verdict on 793 of 880 rows, same raw model text on
566 of 854 calls. The gateway 8B credits more genuine answers (226 against 210, mostly dialect and typos: 42 against
33) and makes half the genuine "wrong" (9 against 18, which is what fails G3 locally). But it is still far from G1
(75% against 85%) and G2a, and it reads "nothing" even worse (1/20). So quantisation costs a few points, but it is
not why the local 8B fails: the unquantised 8B fails G1 and G2a as well. Caveat: the gateway does not say at what
precision it serves the 8B, nor with what server; "unquantised" is the task's word, not something I could check.
The local run also used a different server build (laptop llama.cpp b12977, see RESULTS.md).

**For the fine-tune.** The gap the tuned 8B must close is G1 70% -> 85% and G2a 55% -> 75% (from the local
Q4_K_M base), while keeping I5 at or under 5%. The 70B shows such reading is possible with this frozen prompt.

## Differences from the local run (transport only)

- Model: gateway `apertus-v1-5-70b` / `apertus-v1-5-8b` at https://gateway.keera.ch/api/v1 instead of the
  Q4_K_M GGUF in llama.cpp. The served model name matched the request in all 854 calls of each run.
- `ft/run_gateway.py` imports the frozen prompts.py, reader.py, baseline.py, run.py (catalogue reader, seed) and
  analyse.py unchanged and replaces only `reader._chat`. The request body is the same as the frozen one
  (max_tokens 48, temperature 0, seed 7, stop at newline, logprobs with top 5, chat_template_kwargs
  enable_thinking false) plus the Authorization header.
- Probe (3 calls at 00:52 with a synthetic answer): the gateway accepts chat_template_kwargs (no reasoning text
  came back), returns log-probabilities, honours temperature 0 (the same 70B call twice gave the same reply), and
  sends no rate-limit headers. So nothing had to be left out. Log-probabilities make no difference anyway: the
  frozen CONF_BAR is 0 (off).
- Transport errors: the frozen reader falls back to code's exact-name match after two failed tries; the gateway
  runner instead retries with back-off and, if that fails, leaves the row out to be asked again on resume. It did
  not matter: no call failed.
- Timeout 90 s per call (frozen 30 s). No call came near it (max 10 s).
- One call per second at most per run (the two runs went in parallel, one per model).
- Latency: see above (analyse.py's figure includes the pause).

## What this is not

- **Not the product's set-up.** With a gateway model at runtime the guest's typed (or spoken) answer leaves the
  hotel. The challenge's expected outputs ask for a "data flow showing that no data leaves the on-premises
  environment". So the 70B result is a comparison: it shows what a bigger Apertus can do with the same prompt and
  code. A 70B at 4 bits needs roughly 40 GB of memory for its weights alone; whether a hotel would run a
  machine for that was not part of this run (and a 4-bit 70B was not tested here).
- **Not a new test of the idea.** Same set, same prompt, same code, same criteria; only the model differs.
- Every limit in bench/RESULTS.md ("What this test does not show") applies here too: typed text only, one
  model-written set, one mock hotel, no real guests.
- The gateway received 854 synthetic test answers inside the frozen prompt per model, plus the probe and one model
  list request. Nothing else. The key was read from hemy/state/gateway.env inside each command and is in no file.

## Files

- `ft/run_gateway.py` (transport only; sha256 c340b8d1... in each meta.json), `ft/compare_gateway.py` (numbers-only
  comparison: `python3 ft/compare_gateway.py runs/blind ft/runs/gw-8b-blind ft/runs/gw-70b-blind`).
- `ft/runs/gw-70b-blind/` and `ft/runs/gw-8b-blind/`: rows.jsonl, meta.json, ANALYSIS.md, analysis.json.
- Re-run (resumable; a finished run asks nothing):
  `python3 ft/run_gateway.py blind_set.jsonl --model apertus-v1-5-70b --name gw-70b-blind --interval 1.0`
