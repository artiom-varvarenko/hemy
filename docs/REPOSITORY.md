# Repository map

Hemy, team SPARK, Hack Apertus Basel (4 and 5 Dec 2026). What is where, what was left out of the
repository and the command that makes it again. The rules themselves, each with its reason, are in
`.gitignore`.

## Map

| Path | What it holds |
|---|---|
| `src/hemy/` | The backend (Python 3.12, FastAPI, SQLite): lost-key engine and scoring (`engine.py`, `questions.py`, `config.py`), the porter that calls Apertus (`porter.py`, `prompts.py`, `llm.py`), the API (`api.py`), the night call, check-in, the optional voice service (`voice/`, `voice_app.py`) |
| `src/questions.yaml` | The question bank: templates, families, recall priors |
| `src/hotel/` | The synthetic hotel the app starts from (invented guests, bookings, bar, minibar, requests). `run.sh` copies it; it is never written to |
| `src/web/` | The pages: `kiosk/` (robot screen), `door/`, `desk/`, `staff/`, `audience/`, `privacy/`, `voice/` (voice lab), `shared/` (tokens, fonts, Hemy's character), `stage/` (the live slide deck), `guide/` (the guided deck with its tour; `guide/print/` its PDF) |
| `src/tests/` | pytest unit and API tests; `e2e/` Playwright scripts that drive the real pages |
| `src/tools/` | `gen_hotel.py` (synthetic hotels from a seed), `release.sh` (the event's server), `eval/` (evaluation and its checks), `voice/` (voice models, benchmark), `finetune/` (LoRA trial), `report/` (builds the report PDF) |
| `src/data/` | Evaluation results and their raw rows (`eval/`: Saturday's build; `eval/sat/`: the four settings A to D; `eval-fri-evening/`: Friday evening's build, read by `sat_headline.py` and `sat_editorial.py` for the before/after); fine-tune data (`finetune/`) |
| `docs/` | `EVAL.md` (the evaluation, generated), `RUNBOOK.md` (how to run everything), `CONTRACT.md` (interfaces and settings), `report/` (the report's sources, figures and PDF), `eval/`, `voice/`, `core-task/` (open answers and the blind reader test), `night/` (notes of the night pass), `approval/`, `kiosk-polish/`, `review/` |
| `technical_report.md` | The report as text with the numbers filled in (generated); `technical_report.src.md` is its source with `{{results:...}}` keys; the PDF is `docs/report/technical_report.pdf`, copied to `SPARK_Report.pdf` in the root as the template asks (`pitch/tools/make_submission_zip.sh` makes the copy) |
| `pitch/` | `data/results/` and `data/results.json` (the result files the decks, the film and the report read), `video/` (the film `hemy-film.mp4` and the tools that make it), `tools/` (deck tools, `make_submission_zip.sh`), `shots/final/` (the slides as images), notes for the pitch |
| `design/` | Design decisions for the robot screen and the character, signage for the event table, final screenshots of every page (`shots/final/`) |
| `deploy/try-worker/` | A Cloudflare Worker in front of a public test copy for teammates. A test aid, not part of the product |
| `challenge_description.md` | The Helbling challenge text, from the event's template |

## Left out, and how to make it again

| Left out | Size | Who reads it | Made again by |
|---|---|---|---|
| `state/` (live hotel data, state database, staff tokens, server logs, release snapshots, keys in `*.env`) | | the running server only | `src/run.sh` and `src/tools/release.sh` create their own state folder; the event's own data is deleted after the event (`docs/RUNBOOK.md`, section 5) |
| `src/data/**/tmp-*/` (generated hotels, scratch sqlite state and server logs of each evaluation run) | 324 MB on disk | the evaluation tools while they run; `check_simulation.py`, `check_redteam.py`, `check_language_latency.py`, `check_alone_vs_code.py` read the working copy of the tool they check | each tool makes its own with `src/tools/gen_hotel.py` from its seed; run the main tool before its check |
| `ten_thousand_nights.csv` (8 copies: `src/data/eval/simulation/`, `src/data/eval/sat/simulation-{A,B,C,D}/simulation/`, the `rerun-seed1` checks, Friday's copy) | 112 MB | `check_simulation.py` (recompute) | `cd src && ../.venv/bin/python tools/eval/simulate.py --seed 1` (about 10 minutes); the exact command of each Saturday column, with its settings, is in `src/data/eval/sat/simulation-<X>/RUN.json`. The file is byte-identical on a re-run with the same seed (`check_simulation.py` tests this) |
| Voice evaluation audio (`src/data/eval/voice/audio/`, all `*.wav`, `*.flac`) | about 0.5 GB | `src/tools/voice/` benchmark and eval | `src/tools/voice/fetch_eval_audio.py` (public sets; `docs/voice/VOICE.md`, section 3) |
| Model weights (`*.gguf`, `*.safetensors`), including the LoRA adapters in `docs/core-task/bench/ft/adapter/` | GBs | the model servers | README, "Models"; the adapters were a development trial and are not shipped |
| The film's drafts and variants (`pitch/video/*.mp4` except `hemy-film.mp4`), frame checks (`check*/`), the voice cache and samples | 60 MB | nobody | `pitch/video/make.sh` (`pitch/video/README.md`) |
| Robot-screen screenshots of every state (`design/shots/kiosk/`) | 46 MB | nobody | `node src/web/kiosk/test/shot.mjs` |
| Character concept and judge renders (`design/character/concepts/*/shots/`, `design/character/judge/shots/`) | 60 MB | nobody | the `shot.mjs` in each folder |
| Review rounds of the first slide deck (`pitch/shots/{demo-how,evidence-results,open-close,privacy-cost}/`) | 40 MB | nobody | not needed; the final slides are in `pitch/shots/final/` |
| Fine-tune rows rendered through the chat template (`docs/core-task/bench/ft/rendered/*.jsonl`) | 16 MB | the training run on the Mac | `docs/core-task/bench/ft/render.py` (needs a llama-server with the model); hashes in `render_report.json` and `TRAIN-LOG.md` |
| The Worker's local cache (`deploy/try-worker/.wrangler/`) | | wrangler | `wrangler` makes it again |
| Seven pitch notes that name members of the jury (`pitch/JURY-LENS.md`, `pitch/story-*.md`, `docs/night/INPUTS.md`, and since the check of Sat 08:42 `pitch/FACTS.md` and `pitch/STORY.md`, the pitch's fact sheet and story, which only comments cite) | | nobody | not needed: the repository names no member of the jury |
| Draft PDFs a juror could take for the submission: `pitch/hemy-pitch-draft.pdf` (the first deck's print of Fri 21:44) and `pitch/shots/stage/placeholder-deck-print-check.pdf` | 1 MB | nobody | `pitch/tools/export_pdf.sh pitch/hemy-pitch-draft.pdf`; the submitted deck is `src/web/guide/print/hemy-guided-deck.pdf` |
| Audio files in general (`*.mp3`, `*.wav`, `*.webm`, ...) | | | exception: the guided deck's tour voice files in `src/web/guide/assets/voice/` are in (see below) |

### The guided deck's voice files

`src/web/guide/assets/voice/*.mp3` are in the repository, as an exception to `*.mp3`. They are synthetic
voices made with the cloud voice service (a cloud service) for the presentation only; the deck says so on screen
(`manifest.json`, "note"). Without them the tour runs silent. The product uses no cloud voice: the robot
screen does not speak, and the voice service's own speech output (Piper, local) was switched off at the event.
