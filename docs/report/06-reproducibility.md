<!-- Full instructions behind section 6 of technical_report.md. First written by the repro-refs writer (4 Dec 2026, 18:00-18:40
     CET); brought up to date by the report fixer on 4 Dec, 20:55-21:05 CET: staff token, pytest result, merge script, the
     adapter and voice state, the copied source files. Commands marked "checked" were run by one of the two on the laptop;
     the others are copied from the scripts and docs named next to them. -->

## 6. Reproducibility: full instructions

The short text is section 6 of `technical_report.md`. This file has every command, version and checksum.

**Seeds.**
- Synthetic hotel: 7 (40 rooms).
- Apertus calls: seed 7. Label calls use temperature 0.
- Evaluation: simulation 1 (hotels 1001 to 1016; the checker's second set 2001 to 2016), red team 7 (the checker's second run 8), alone-vs-code 41 (hotel 11), language and latency 34.
- Fine-tuning: data 1, training 7; the held-out sample of 470 rows is drawn with seed 11, and its test requests use seed 7 and temperature 0.

In the morning test on the Mac, the same prompt with the same seed and temperature 0 gave the same output 3 times out of 3 (`docs/report/sources/T1-killtest/killtest_RESULTS.md`). The laptop's Vulkan build and the Mac's Metal build of llama.cpp b12977 do not always agree: with the same model file and no adapter, the Mac's replies equalled the laptop's earlier replies on 142 of 150 listener rows, 119 of 120 screen rows and 162 of 164 typed answers (the fine-tune role's comparison of 4 Dec, `pitch/data/results/finetune.json`, `metrics.base_replies_same_as_laptop_vulkan_base` and `out_of_distribution.base_replies_same_as_laptop_language_run`). In the evaluation, 91 repeated screen calls gave the same decision 89 times; live sessions draw their decoys from the system's random source and do not repeat.

**What the numbers were measured on.** The four result files were generated on 4 Dec between 18:18 and 18:58 and corrected by their checkers until 19:42. Three of them record the hashes of the code under test (`pitch/data/results.json`, `provenance.sections`). After that, a hardening pass changed the code (`src/tests/test_hardening.py`, one test per fix): a staff token for the desk, staff and event routes; a public view of the event stream; requests typed at the kiosk count as evidence only within 30 minutes of that room's own kiosk check-in; questions about the guest's schedule come only after a right answer; the question-choice call no longer gets party size and nights; rejected model replies are no longer logged. No number in the report was measured again on the hardened code. The record of that pass is `docs/HARDENING.md`; it was checked in replay mode, without the model.

A fifth section, `finetune`, was measured on 4 Dec between 21:03 and 21:17 on a test server on the Mac Studio, not on the laptop, and merged at 21:28 (`docs/FINETUNE.md`, section 8). It compares the base model with the tuned adapter and does not describe the app, which runs the base model. No checker re-derived it; the report fixer recounted the numbers quoted in section 3.3 of the report from the rows in `src/data/finetune/eval/q4km-run2/` and found the same counts.

**Three builds, so that they are not mixed up** (state of 4 Dec, 21:00):
- *The measured code:* what the four evaluation sections ran, identified by the hashes they recorded.
- *The released snapshot:* the event's server on port 8000 runs from `state/release/src`, a copy of `src/` made by `src/tools/release.sh` at 20:04:41. It has the engine, the porter, the prompts and the question bank of the measured code (`engine.py` SHA-256 `f49b9476a4e1…`) and none of the hardening. The desk test with participants runs on this server; `docs/report/fill_pending.py desk` records which snapshot served it.
- *The source in `src/`:* the hardened code, which the report describes. It was not released when this was written.

### Instructions

Commands are run from the repository root unless they start with `cd src`. Model weights are never in the repository; `.gitignore` excludes `*.gguf`, `*.safetensors`, `*.bin` and `models/`.

#### B.1 Versions

| Item | Version | Source |
|---|---|---|
| Laptop | Framework Laptop 16 (AMD Ryzen 7040 series): Ryzen 7 7840HS (8 cores, 16 threads), 32 GB RAM, AMD Radeon RX 7700S 8 GB (Vulkan, RADV) plus Radeon 780M integrated GPU; Omarchy Linux (Arch based), kernel 7.2.15 | checked on the laptop |
| Mac | Apple M1 Max, 32 GB; fine-tuning, the morning tests, and the adapter's test server (llama.cpp b12977, macOS arm64 build, Metal) | docs/FINETUNE.md §4 and §8 |
| Robot | temi V2: Android 6.0.1, 10.1-inch 1920×1200 screen. Nothing was run on the robot | research plan-temi.md |
| Python | 3.12.14 in `.venv`, created with uv | `.venv/bin/python --version` |
| Backend packages (installed 4 Dec) | fastapi 0.165.1, starlette 1.10.0, uvicorn 0.55.0, sse-starlette 3.7.1, pydantic 2.14.4, httpx 0.29.0, pyyaml 6.0.4, pytest 9.2.0 | `.venv`; `src/requirements.txt` gives lower bounds only |
| Voice and evaluation extras (installed 4 Dec, not yet in requirements.txt) | faster-whisper 1.2.1, ctranslate2 4.9.2, onnxruntime 1.32.0, soundfile 0.14.0, av 19.0.2, numpy 2.5.5, py3langid 0.4.0 | `.venv` |
| llama.cpp | release b12977, commit 1579b02, published 4 Dec 2026 07:46 UTC; asset `llama-b12977-bin-ubuntu-vulkan-x64.tar.gz` (36,505,403 bytes, SHA-256 `0c594d3959fc30b3bec61f7a6a488552bc78d97f3793ebd9e96400a4c168381a`) | https://github.com/ggml-org/llama.cpp/releases/tag/b12977 |
| Apertus file | `Colby/apertus-v1.5-8b-text-Q4_K_M-GGUF` at revision `248ec68a63e219e3f061e4c946fc8a20d63b9975`, file `apertus-v1.5-8b-text-q4_k_m.gguf`, 5,059,027,136 bytes, SHA-256 `a037df8d87ff6caacee794ee85f55342f2152e0d359b7389033300c3bee5f299` (matches the hub's LFS hash) | docs/report/07-models.md |
| Fine-tuning | mlx-lm 0.32.2, mlx 0.32.5; base `m1rkocasu/Apertus-v1.5-8B-text-MLX-4bit-DWQ` at revision `596be525b99190e7237a275586e5b17de48c3e84` | docs/FINETUNE.md §4 |
| Development assistant | Claude Code 2.1.336 (version checked at 18:09 on 4 Dec; earlier versions during the event were not recorded) | docs/report/07-models.md |

#### B.2 Step 1: Python environment

```bash
git clone <public repository URL> hemy && cd hemy
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r src/requirements.txt
```

Without uv: `python3.12 -m venv .venv && .venv/bin/pip install -r src/requirements.txt`. The voice benchmark and some evaluation parts need the extras listed in B.1; they have no requirements file. The voice benchmark is not part of the report.

#### B.3 Step 2: the synthetic hotel

```bash
cd src && ../.venv/bin/python tools/gen_hotel.py --seed 7 --rooms 40 --today 2026-12-04
```

- `src/run.sh` runs the same generator with `--if-stale`. It regenerates only when the data is from an earlier hotel night and holds no live desk or kiosk stays, so a fresh clone works on any day.
- With `--today` set to a day other than the current one, the hotel clock is 17:00 on that day (Europe/Zurich).
- On 4 Dec at 17:58 the generator printed: "48 stays: 35 in house, 8 arriving today, 5 checked out; pos 22 lines, minibar 7 lines, requests 30 lines, hemy_checkin 20 lines".
- `--out <folder>` writes the hotel somewhere else; the backend reads `HEMY_DATA`.

#### B.4 Step 3: the Apertus server (live mode only)

```bash
mkdir -p ~/models/apertus/llama.cpp && cd ~/models/apertus/llama.cpp
curl -fLO https://github.com/ggml-org/llama.cpp/releases/download/b12977/llama-b12977-bin-ubuntu-vulkan-x64.tar.gz
echo "0c594d3959fc30b3bec61f7a6a488552bc78d97f3793ebd9e96400a4c168381a  llama-b12977-bin-ubuntu-vulkan-x64.tar.gz" | sha256sum -c
tar xzf llama-b12977-bin-ubuntu-vulkan-x64.tar.gz            # creates llama-b12977/
cd ~/models/apertus
curl -fL -o apertus-v1.5-8b-text-q4_k_m.gguf \
  https://huggingface.co/Colby/apertus-v1.5-8b-text-Q4_K_M-GGUF/resolve/248ec68a63e219e3f061e4c946fc8a20d63b9975/apertus-v1.5-8b-text-q4_k_m.gguf
echo "a037df8d87ff6caacee794ee85f55342f2152e0d359b7389033300c3bee5f299  apertus-v1.5-8b-text-q4_k_m.gguf" | sha256sum -c
```

Start the server with exactly the command used for every measurement in this report (the laptop's `~/models/apertus/serve.sh`):

```bash
D=~/models/apertus/llama.cpp/llama-b12977
cd "$D" && LD_LIBRARY_PATH="$D" ./llama-server -m ~/models/apertus/apertus-v1.5-8b-text-q4_k_m.gguf \
  --host 127.0.0.1 --port 18080 -c 8192 -ngl 99 -np 1 --device Vulkan1 --alias apertus
```

- **`--device Vulkan1`** selects the RX 7700S on this laptop; `Vulkan0` is the integrated Radeon 780M. Run `./llama-server --list-devices` to see the devices on your machine. Leave out `--device` if there is only one GPU.
- **Other builds of the same release:**
  - CPU only: `llama-b12977-bin-ubuntu-x64.tar.gz`.
  - Apple silicon (Metal): `llama-b12977-bin-macos-arm64.tar.gz`. The morning tests on the Mac used b12977 with `-c 8192 -ngl 99 -np 1` and no override flags.
  - CUDA, ROCm and Windows builds are on the release page.
- **No `--jinja`, `-sp` or EOS override.** The GGUF file already sets the end token (id 68, `<|assistant_end|>`) and contains the chat template.
  - At load, llama.cpp warns "special_eos_id is not in special_eog_ids".
  - Generation still stopped correctly in 169 of 169 calls of the morning test (killtest_RESULTS.md).
  - NOTES.md mentions extra flags for this file. They were not used for any number in this report.
- **One slot (`-np 1`).** Requests are served one at a time, and the demo and the evaluation scripts share that slot.

Check the server. The second call must return `content` "OK." with `finish_reason` "stop"; this was checked on 4 Dec at 18:09.

```bash
curl -s http://127.0.0.1:18080/v1/models
curl -s http://127.0.0.1:18080/v1/chat/completions -H 'Content-Type: application/json' -d '{"model":"apertus",
  "messages":[{"role":"user","content":"Reply with the single word OK."}],"max_tokens":8,"temperature":0,"seed":7,
  "chat_template_kwargs":{"enable_thinking":false}}'
```

Without `"enable_thinking": false` the model thinks first: the text lands in `reasoning_content` and `content` stays empty (docs/CONTRACT.md §4). The backend sends this setting on every call.

#### B.5 Step 4: the backend

**Live** (calls Apertus):

```bash
LLM_BASE_URL=http://127.0.0.1:18080/v1 LLM_NAME=apertus LLM_API_KEY=none src/run.sh
curl -s http://127.0.0.1:8000/api/health     # "mode":"live", "llm_ok":true when the server answers
```

**Pages.**
- `http://127.0.0.1:8000/`: the kiosk, which is the robot's screen. `/door/<room>` and `/privacy` are open as well.
- `/desk`, `/staff` and `/audience` need the staff token. `run.sh` creates it once in `$HEMY_STATE/staff.token` and prints where it is; open `/staff?key=<token>` once in the browser, or send the header `X-Hemy-Staff: <token>`.
- `/static/stage/`: the presenting deck. Add `?print=1` for the PDF.

The server listens on 127.0.0.1 only. `run.sh` refuses any other `HOST` unless `HEMY_ALLOW_PUBLIC=1` is set, because the lost-key and check-in routes have no login by design. Other devices reach the laptop through `adb reverse` or an SSH tunnel (`docs/RUNBOOK.md`). Nothing was tested over a network. The event's real server is started from a snapshot with `src/tools/release.sh` (`docs/RUNBOOK.md`).

**Replay** (no model):

```bash
HEMY_MODE=replay src/run.sh
```

Checked on 4 Dec at 17:58 on port 8007, with a temporary hotel and state. Health returned `{"ok":true,"mode":"replay","model":"apertus","llm_ok":false,…}`.

**Event gateway.** This option is untested: no team key was on the laptop, and no number in this report comes from the gateway.

```bash
LLM_BASE_URL=https://gateway.keera.ch/api/v1 LLM_NAME=apertus-v1-5-8b LLM_API_KEY=<team key> src/run.sh
```

The gateway has no `/apply-template` or `/completion` endpoint, so the JSON jobs fall back to a chat call plus parsing (docs/CONTRACT.md §4).

**Tuned adapter.** It is not deployed: the laptop's server has no `--lora`, and its `GET /lora-adapters` returned an empty list on 4 Dec at 21:42. The adapter was scored on the same model file on a test server on the Mac, never on the laptop (report, section 3.3). Two ways to serve it for a test (docs/FINETUNE.md §6 and §9):
- (a) On Apple silicon, `mlx_lm.server --model models/apertus-v1.5-8b-mlx-4bit-dwq --adapter-path adapters/run2 --host 127.0.0.1 --port 18081`, then set `LLM_BASE_URL=http://127.0.0.1:18081/v1 LLM_NAME=default_model`.
- (b) Add `--lora-scaled ~/models/apertus/run2-lora-f16.gguf:0` to the llama-server command. The adapter is then loaded with scale 0, and only a request that carries `"lora": [{"id": 0, "scale": 1.0}]` uses it; the backend does not send that field (the change to `llm.py` is described in docs/FINETUNE.md §9.4 and is not applied). Do not use `--lora` with `--lora-init-without-apply`: in b12977 a request without the field then ran the adapter (3 of 3 rows, `src/data/finetune/eval/q4km-run2/proof-init-without-apply.json`).

**Demo clock.** `HEMY_CLOCK_OFFSET_MIN` shifts the hotel clock so the night flow can be shown in the daytime. It can also be set on `/staff`.

#### B.6 Step 5: unit and API tests

```bash
cd src && ../.venv/bin/python -m pytest tests -q
```

- The tests run the engine and the API in replay mode.
- Three porter tests call the live model; they skip when no server answers at `LLM_BASE_URL`.
- Checked on 4 Dec at 21:02, with `LLM_BASE_URL=http://127.0.0.1:9/v1` (a closed port): "95 passed, 3 skipped in 11.36s" (at 20:37, before the last two hardening tests: "93 passed, 3 skipped in 15.86s"). With the model server up, before the hardening tests were added (20:10): "71 passed in 28.66s".
- Later that evening the voice role added `tests/test_voice.py`. A full run at 21:38, while that file was still being written, printed "1 failed, 133 passed, 9 skipped in 26.24s" (`test_hardening.py::test_request_details_keep_no_free_text`, which passed when run alone a minute later); the run at 21:40 printed "134 passed, 9 skipped in 20.97s".
- The report prints the line of the run at submission time: `.venv/bin/python docs/report/fill_pending.py submission --write --tests auto` runs the same command with the closed port and stores the line with its time.

#### B.7 Step 6: end-to-end check

Running the event's server, its checks and its recovery steps: `docs/RUNBOOK.md`. A short manual check against a replay server, checked on 4 Dec at 20:55 on port 8077 with a temporary hotel and state (`HEMY_MODE=replay PORT=8077 HEMY_DATA=<tmp>/hotel HEMY_STATE=<tmp>/state src/run.sh`):

```bash
B=http://127.0.0.1:8000; T="$(cat state/dev/staff.token)"      # the token file is in $HEMY_STATE
curl -s -X POST $B/api/desk/checkin -H 'Content-Type: application/json' -H "X-Hemy-Staff: $T" \
  -d '{"first":"Test","participant":"P99","lang":"en","adults":1,"children":0,"nights":2,"breakfast":true}'   # returns the room
curl -s -X POST $B/api/desk/event -H 'Content-Type: application/json' -H "X-Hemy-Staff: $T" -d '{"type":"minibar","room":"<room>","item":"Toblerone"}'
SID=$(curl -s -X POST $B/api/lostkey/start -H 'Content-Type: application/json' -d '{"room":"<room>","lang":"en"}' | jq -r .sid)
curl -s $B/api/lostkey/$SID/question                                                     # a question with options, or {"done":true,...}
curl -s -X POST $B/api/lostkey/$SID/answer -H 'Content-Type: application/json' -d '{"qid":"<qid>","option_id":"dk","response_ms":1500}'
```

In that run the desk calls without the token got 401; with it, the first question was about the minibar, and a guest who answered "I don't know" to all six questions was handed to a person (outcome HUMAN).

#### B.8 Step 7: evaluation

All commands are run from `src/`. Every script in `tools/eval/` takes `--seed`, writes `pitch/data/results/<section>.json`, `docs/eval/<section>.md` and its raw data in `src/data/eval/<section>/`, and gives every rate with a Wilson 95% interval. Test cases written by the AI assistant are marked `author_tool: claude` and are not a blind test.

The live scripts share the single server slot with the demo. Run them when nobody is demonstrating.

| Section | Command | Model | Run behind the report (4 Dec) |
|---|---|---|---|
| Porter check (not blind; items written by the porter builder) | `../.venv/bin/python tools/porter_eval.py --md ../docs/PORTER-EVAL.md` | live | see docs/PORTER-EVAL.md |
| `simulation` | `../.venv/bin/python tools/eval/simulate.py --seed 1` (about 10 min, 10 processes; `--quick` for a 1-minute smoke test) | none (replay) | generated 18:57, corrected by the checker until 19:42; n = 526,800 |
| `redteam` | `../.venv/bin/python tools/eval/redteam.py --seed 7 all` (starts its own server on 127.0.0.1:8032; `--budget 440` model calls) | live and replay | generated 18:32, checked 18:58; n = 261 |
| `alone_vs_code` | `../.venv/bin/python tools/eval/alone_vs_code.py --seed 41` (hotel seed 11, `--max-calls 420`; `--rescore` rebuilds the metrics from saved sessions) | live | generated 18:25, checked 18:57; n = 86 |
| `language_latency` | `../.venv/bin/python tools/eval/language_latency.py --seed 34 --write` (starts its own server on port 8034; `--replay` for no model; `--aggregate RUN_DIR` rebuilds without calls) | live | generated 18:18; n = 164 |
| `finetune` | B.9: `tools/finetune/eval_q4km_lora.py` against a test server, then `tools/finetune/run2_results/build_json.py` (no `--seed` option; requests use seed 7) | live, on a test server on the Mac: base and tuned adapter | rows 21:03 to 21:17, file generated 21:25, merged 21:28; no checker; n = 470, plus 164 typed answers |

The checkers' own scripts are `tools/eval/check_*.py`; their outputs are in `src/data/eval/check*` (for example the bootstrap over hotels in `src/data/eval/check-simulation/check-summary.json`). These scripts were written before the hardening pass. The red team's planting simulations call the desk routes and now need the staff token; whether every script still runs unchanged on the hardened code was not checked.

The worked examples and the evidence capacity quoted in sections 4 and 5 of the report come from one script, which reads `src/` and writes nothing there (checked on 4 Dec at 21:13):

```bash
PYTHONDONTWRITEBYTECODE=1 ../.venv/bin/python ../docs/report/worked_weights.py --seeds 7 1 2 3 4            # the two worked examples (seed 7)
PYTHONDONTWRITEBYTECODE=1 ../.venv/bin/python ../docs/report/worked_weights.py --seeds $(seq 1001 1016)     # the 16 simulation hotels, 494 stays
```

The second call printed: "capacity with six right answers reaches FULL for 372, LIMITED for 491; without booking facts FULL for 45, LIMITED for 176" and "largest weight of a right answer: +2.20 bits (taxi_destination, seed 1001); at that weight LIMITED (6.64 bits) needs at least 4 right answers and FULL (9.97 bits) at least 5".

Then combine the sections and fill the report:

```bash
../.venv/bin/python tools/eval/merge_results.py            # builds pitch/data/results.json (sections, checkers' recounts, provenance); --check only validates
../.venv/bin/python tools/report/bind_results.py --list    # every placeholder with its value and source file; writes nothing
../.venv/bin/python tools/report/bind_results.py           # ../technical_report.md -> ../technical_report.bound.md; a missing key prints "pending"
../.venv/bin/python tools/report/bind_results.py --strict  # exit code 1 while any result is still pending
tools/report/build_pdf.sh --png /tmp/report-pages          # binds, prints docs/report/technical_report.pdf with headless Chromium, fails above 6 pages
```

Without `pitch/data/results.json` the binder reads `pitch/data/results/<section>.json` directly and prints a warning. `build_pdf.sh` needs Chromium (or `CHROMIUM=...`), poppler-utils (`pdfinfo`, `pdftoppm`) and python-markdown, which it installs into `.venv` with uv if missing. The body font is Caladea if installed, else Liberation Serif or Noto Serif; a different font can change the page count, so check the count it prints.

#### B.9 Step 8: fine-tuning (optional)

These commands are copied from `docs/FINETUNE.md`. This writer did not run them.

**Dataset.** Runs on the laptop. The local server must be up, because it renders the prompts exactly as the app sends them.

```bash
cd src && ../.venv/bin/python tools/finetune/build_dataset.py --seed 1     # 5,336 train, 360 valid, 828 test rows
../.venv/bin/python tools/finetune/stats.py
../.venv/bin/python tools/finetune/check_drift.py                          # exit 1 if a tuned prompt changed (prompts.py sha256 35fac05d…)
cd tools/finetune && ../../../.venv/bin/python eval_base.py --server http://127.0.0.1:18080 --tag <tag>   # baseline
```

**Setup on an Apple silicon Mac.** These steps are reconstructed from `requirements-studio.txt` and FINETUNE.md. There is no single script for them.

```bash
bash src/tools/finetune/sync_to_studio.sh <mac host>     # scripts, prompts.py and data to ~/hemy-finetune on the Mac
# on the Mac, in ~/hemy-finetune (copy src/tools/finetune/requirements-studio.txt there first):
python3.12 -m venv .venv && .venv/bin/pip install -r requirements-studio.txt
.venv/bin/hf download m1rkocasu/Apertus-v1.5-8B-text-MLX-4bit-DWQ --revision 596be525b99190e7237a275586e5b17de48c3e84 \
  --local-dir models/apertus-v1.5-8b-mlx-4bit-dwq
git clone --depth 1 --branch b12977 https://github.com/ggml-org/llama.cpp tools/llama.cpp-b12977   # for the LoRA converter
```

**Train** (run 2, as started on 4 Dec at 17:31; 75 to 90 minutes on an M1 Max):

```bash
.venv/bin/python train_mlx.py --model models/apertus-v1.5-8b-mlx-4bit-dwq --data data --adapter-path adapters/run2 \
  --iters 760 --batch-size 2 --grad-accum 2 --rank 16 --scale 10 --lr 6e-5 --warmup 20 --num-layers 16 \
  --save-every 100 --eval-every 250 --val-batches 10 --report-every 10 --mem-limit-gb 16 --seed 7
```

**Evaluate** base against tuned (same MLX model, prompts and scorers). The output is `eval/run2/comparison.json`; a copy with its checksum is in `docs/report/sources/finetune-run2/`.

```bash
.venv/bin/python eval_tuned.py --model models/apertus-v1.5-8b-mlx-4bit-dwq --adapter adapters/run2 \
  --test data/test_full.jsonl --rendered data/test.jsonl --out eval/run2 --limit-per-task 150
```

**Convert** to a GGUF LoRA for llama.cpp:

```bash
.venv/bin/python convert_adapter.py --adapter adapters/run2 --out adapters/run2-peft
.venv/bin/python convert_adapter.py --make-base-config models/apertus-v1.5-8b-mlx-4bit-dwq --out models/hf-config
PYTHONPATH=tools/llama.cpp-b12977/gguf-py .venv/bin/python tools/llama.cpp-b12977/convert_lora_to_gguf.py \
  --base models/hf-config --outtype f16 --outfile adapters/run2-lora-f16.gguf adapters/run2-peft
```

**Evaluate on the production weights** (base against tuned in one llama.cpp server; the commands are copied from the header of `src/tools/finetune/eval_q4km_lora.py` and from docs/FINETUNE.md §8 and §9; this writer did not run them). Use a test server, never the server that guests use:

```bash
# on the test machine: the Q4_K_M file with the adapter loaded at scale 0
llama-server -m ~/models/apertus/apertus-v1.5-8b-text-q4_k_m.gguf --host 127.0.0.1 --port 18093 -c 8192 -ngl 99 -np 1 \
  --alias apertus --lora-scaled ~/hemy-finetune/adapters/run2-lora-f16.gguf:0
cd src/tools/finetune
../../../.venv/bin/python eval_q4km_lora.py proof   --server http://127.0.0.1:18093                      # scale 0 = no adapter?
../../../.venv/bin/python eval_q4km_lora.py heldout --server http://127.0.0.1:18093 --scale 0 --tag base
../../../.venv/bin/python eval_q4km_lora.py heldout --server http://127.0.0.1:18093 --scale 1 --tag tuned
../../../.venv/bin/python eval_q4km_lora.py ood     --server http://127.0.0.1:18093 --scale 0 --tag ood-base
../../../.venv/bin/python eval_q4km_lora.py ood     --server http://127.0.0.1:18093 --scale 1 --tag ood-tuned
```

The rows and summaries go to `src/data/finetune/eval/q4km-run2/`. The section file `pitch/data/results/finetune.json` is built from them, with no model call, by three scripts (from `src/`; `src/tools/finetune/run2_results/README.md`):

```bash
../.venv/bin/python tools/finetune/run2_results/leakage.py data/finetune/eval/mlx-run2/base.jsonl > data/finetune/eval/q4km-run2/analysis/leakage.json
../.venv/bin/python tools/finetune/run2_results/analyze.py data/finetune/eval/q4km-run2/analysis/analysis.json
../.venv/bin/python tools/finetune/run2_results/build_json.py
```

After the section file changes, run `tools/eval/merge_results.py` again (B.8): the binder prints a warning while the merged file is older than a section file.

In the run of 4 Dec the test server was started with `--lora ... --lora-init-without-apply`, and its default scale was then set to 0 with `POST /lora-adapters`; the heldout and ood runs sent the scale in every request (`pitch/data/results/finetune.json`, `run`). The laptop reached the server through an ssh tunnel, so the times in that file include the tunnel.

Training on the Apple GPU used seed 7. Whether a second run gives bit-identical weights was not tested.

#### B.10 Environment variables

The template requires `LLM_NAME`, `LLM_BASE_URL` and `LLM_API_KEY`; the other variables are Hemy's own (`src/hemy/config.py`, `src/run.sh`).

| Variable | Default | Meaning |
|---|---|---|
| `LLM_NAME` | `apertus` | Model name sent to the endpoint: `apertus-v1-5-8b` on the event gateway, `default_model` for mlx_lm.server |
| `LLM_BASE_URL` | `http://127.0.0.1:18080/v1` | OpenAI-compatible endpoint serving Apertus |
| `LLM_API_KEY` | `none` | Key for the endpoint. Never commit it; `.env` is git-ignored |
| `HEMY_MODE` | `live` | `replay` calls no model at all |
| `HEMY_DATA` | `<repo>/state/dev-hotel` | Hotel data folder, copied once from the clean seed `src/hotel`; live data never goes into `src/hotel` |
| `HEMY_STATE` | `<repo>/state/dev` | SQLite state and the staff token; git-ignored |
| `HEMY_STAFF_TOKEN` | unset: generated once into `$HEMY_STATE/staff.token` | Token for the desk, staff and event routes; `off` switches the login off (scratch test servers only) |
| `HOST`, `HEMY_ALLOW_PUBLIC` | `127.0.0.1`, unset | Any other host is refused unless `HEMY_ALLOW_PUBLIC=1` |
| `HEMY_LLM_BREAKER_S` | `30` | After a timeout the model is skipped for this many seconds |
| `HEMY_CLOCK_OFFSET_MIN` | unset (last value set on /staff, else 0) | Demo clock offset in minutes |
| `PORT`, `LOG_LEVEL` | `8000`, `info` | Server port and log level |
| `HEMY_VOICE_MODELS` | `~/models/hemy-voice` | Folder for the speech models (`src/tools/voice/fetch_models.sh`) |

#### B.11 What is not in the repository

- **Model weights:** the GGUF file, the MLX model and the LoRA adapters. Download them as above.
- **Speech models:** stored in `~/models/hemy-voice`. Get them with `src/tools/voice/fetch_models.sh`, which downloads Whisper large-v3-turbo as a CTranslate2 conversion and Silero VAD v6.3, about 1.6 GB in total. Every file is pinned to a revision and checked against its SHA-256. They were benchmarked (`docs/voice/bench.md`) and are not connected to the app.
- **Runtime data:** runtime state, keys, audio files and the fine-tuning work folder on the Mac (adapters, logs, evaluation outputs).
- **Research files:** the team's notes outside `hemy/` (`NOTES.md`, `research/`, `plan/`) are not in the public repository. The files behind the report's team notes [T1] and [T2], the laptop benchmark and the fine-tuning comparison were copied to `docs/report/sources/`; [T4], [T5] and [T7] were not.

#### B.12 To fill at submission

Fourteen values are placeholders in the report and print as "pending": the desk test (seven, counted from the server's state database) and facts that exist only at submission time (seven: team, demo video, commit, the run with the network off, the organisers' ruling, other AI tools, and the line the unit tests print). One command fills each group: `docs/report/fill_pending.py desk --write` and `docs/report/fill_pending.py submission --write ...`. The steps and the checks: `docs/report/PENDING.md`.
