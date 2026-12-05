# Hack Apertus Basel — Challenge Partner: Helbling

**Hemy** · team SPARK · challenge "Apertus Identity Check - Can a Robot Verify Its Guest?" (`challenge_description.md`)

Team: SPARK

Made from the event's template repository (`HackApertus/basel-helbling`). The AI tools we used are named under
"Models" below and in the report's Table 3.

## What Hemy is

Hemy is a hotel robot (a temi V2) at the reception. At night a locked-out guest gives the room number, and
Hemy asks a few questions built from the hotel's own records of that stay: the bar, the minibar, the
restaurant, requests, booking facts. Code scores the answers and decides: a key until check-out, a key
until 07:00, or the night manager. No face, no ID document, no code on a phone.

## Apertus: what it does, where it stops, what stands beside it

1. **What Apertus does.** Apertus v1.5 8B runs on the hotel's own machine. It chooses the next question
   from code's shortlist, words it in the guest's language, reads typed and spoken answers into one of the
   options shown, screens what the guest says for manipulation and emergencies, and writes greetings and
   hotel information. It is never told which option is right and never sees the score.
2. **Where it stops.** It does not decide. Given the record and asked to decide alone, it gave keys to
   attacks, and its decision moved with the prompt format. It was not good enough to read free answers
   without options (blind test: no-go). Written Swiss German is its weakest language for reading answers.
   Its screen missed an emergency written in Swiss German and one in Spanish. Details: report sections
   3.1 and 3.2, `docs/EVAL.md`.
3. **What stands beside it.** Code that decides with a sequential test on the hotel's records; exact
   matching before the model; a confirming tap (only taps are scored); limits on tries, one key per room
   per night and a hotel-wide pause; Whisper and Silero VAD for speech, on the same machine; and a person,
   the night manager, for everything code cannot settle.

## How one night runs

1. The guest says or taps "I lost my key" and gives the room number.
2. Code picks questions from that stay's records; Apertus words them. Each shows 2 to 5 options and
   "I don't know". The guest taps or says an answer; a spoken or typed answer is confirmed by a tap.
3. Each answer adds or removes evidence, weighted by how few of tonight's other guests could give it.
4. Code stops at a key until check-out, a key until 07:00, or a call to the night manager, who sees the
   session on `/staff`. Every key also sends a "Was this you?" notice to the booking address.
5. A room gets two tries a night and at most one key from Hemy; repeated failures pause self-service.

## What leaves the building at runtime

Nothing, in this prototype. The model, the speech models, the answers and the stay records stay on one
machine in the hotel. Two messages would leave in a real hotel, both through the hotel's own systems: the
"Was this you?" notice (in the prototype it goes to an outbox shown on `/staff`, not sent) and the alert
to the night manager's phone. Report section 5. Two exceptions at the event, outside the product as designed. The
public test copy for teammates (`deploy/try-worker/`) is reached through Cloudflare. And since Saturday noon the
live demo takes the same Apertus 8B from the event's gateway (CSCS / Keera) for speed, so what a guest types or
says goes there as text (`HEMY_LLM_PRIMARY=api`; left unset, the model on the hotel's own machine answers, as
measured on our laptop). With the stage voice switched on, the lines Hemy itself speaks go to a cloud voice; a
guest's words never do.

## The two errors the challenge scores

False keys (someone who is not the guest gets a key) and genuine guests who get no key (refused, or handed
to the night manager): each is given as k of n with a 95% interval in `docs/EVAL.md`, "The short version",
points 1 to 4, and in report section 4.

## Models

| Model | Source | Licence | In the product |
|---|---|---|---|
| Apertus v1.5 8B, text only, 4-bit Q4_K_M GGUF, served by llama.cpp | `swiss-ai/Apertus-v1.5-8B`, a community text-only 4-bit build: `Colby/apertus-v1.5-8b-text-Q4_K_M-GGUF` (rev. `248ec68`); full chain in `docs/report/07-models.md`, section 7.1 | Apache-2.0 | yes: all language jobs above |
| Whisper large-v3-turbo (CTranslate2, int8, CPU) | `dropbox-dash/faster-whisper-large-v3-turbo` (rev. `0a363e9`) | MIT | yes, for spoken answers (optional voice service) |
| Silero VAD v6.3 (ONNX) | `snakers4/silero-vad` | MIT | yes, with Whisper |
| Piper voices and piper-tts | `rhasspy/piper-voices`; piper-tts 1.9.0 in its own process | voices CC0 / CC BY 4.0; engine GPL-3.0 | yes, since Saturday noon: Hemy's own spoken voice (de, fr, it, en, ru, uk); not measured for quality |

Used for development and the pitch (the live demo included), not by the product as designed:
- LoRA fine-tunes of Apertus 8B (MLX): measured, not deployed; the adapters are not in this repository.
- Apertus 8B and 70B on the event's gateway (CSCS / Keera): a comparison and an answer battery on invented text,
  and the 8B behind Saturday's live demo (see "What leaves the building at runtime").
- ElevenLabs voices (cloud): the film, the guided deck's tour and, when switched on, the stage voice of the live
  demo. The deck says so on screen.
- AI coding assistants for code, tests, attack cases and drafts: Claude Opus 5.5 and Fable 5.2 (Anthropic) in
  Claude Code and Hermes Agent, with their helper models. Full list: report Table 3 (section 5).

## Run it

Run on Linux. Needs Python 3.12, and for live mode a llama.cpp `llama-server` build and the model file
(5.06 GB). The server binds 127.0.0.1 by default; `run.sh` refuses any other `HOST` unless
`HEMY_ALLOW_PUBLIC=1` is set, because the guest routes have no login.

**Replay mode, no model** (code words the questions and matches answers; every page shows REPLAY):

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r src/requirements.txt
HEMY_MODE=replay HEMY_VOICE_ANSWERS=off src/run.sh      # http://127.0.0.1:8000/
```

**Live, with Apertus:**

```bash
hf download Colby/apertus-v1.5-8b-text-Q4_K_M-GGUF apertus-v1.5-8b-text-q4_k_m.gguf \
  --revision 248ec68a63e219e3f061e4c946fc8a20d63b9975 --local-dir ~/models/apertus
llama-server -m ~/models/apertus/apertus-v1.5-8b-text-q4_k_m.gguf \
  --host 127.0.0.1 --port 18080 -c 8192 -ngl 99 -np 1 --alias apertus
HEMY_VOICE_ANSWERS=off src/run.sh                       # LLM_BASE_URL defaults to http://127.0.0.1:18080/v1
```

- `LLM_NAME`, `LLM_BASE_URL` and `LLM_API_KEY` point Hemy at another OpenAI-compatible server.
- `run.sh` copies the synthetic hotel from `src/hotel/` into `state/dev-hotel/` and keeps its state in
  `state/dev/`; both are ignored by git.
- It prints a staff link with a token: open it once for `/desk` (check guests in), `/staff` (night manager,
  demo clock, resets) and `/audience`. The robot screen is `/`, the door `/door/<room>`.
- Spoken answers: `pip install -r src/requirements-voice.txt`, `src/tools/voice/fetch_models.sh`, then
  `src/tools/voice/run_voice.sh`, and leave out `HEMY_VOICE_ANSWERS=off` (`docs/voice/INTEGRATION.md`).
- Everything else (robot over USB, settings, the event's server): `docs/RUNBOOK.md`.

The replay commands were run on a copy of this repository's files on Sat 5 Dec (with the event's Python
environment, so `pip install` was not repeated). The live commands are those of the event's model server;
the `hf download` line was not run in this form.

## Tests

```bash
cd src && LLM_BASE_URL=http://127.0.0.1:9/v1 ../.venv/bin/python -m pytest tests -q -p no:cacheprovider
```

The address with port 9 skips the three tests that would call a live model. On a copy of this
repository's files on Sat 5 Dec: all passed; skipped were those three, the voice tests that need the
evaluation audio or the Whisper model (`HEMY_VOICE_REAL=1`), and one live test. In an environment made
only from `src/requirements.txt`, all of `tests/test_voice.py` is skipped (it needs numpy, which comes
with `src/requirements-voice.txt`); nothing fails. End-to-end tests through the real pages (Playwright,
on a scratch server): `docs/RUNBOOK.md`, section 7.

The evaluation's checks run from the files in `src/data/` (`docs/EVAL.md` names them). One input is left
out for size: `check_simulation.py recompute` and `recheck` need `ten_thousand_nights.csv`, which
`tools/eval/simulate.py --seed 1` makes again (about 10 minutes; `docs/REPOSITORY.md`).

## Where things are

| What | Where |
|---|---|
| Technical report | `SPARK_Report.pdf` in the root (a copy of `docs/report/technical_report.pdf`). The same as text: `technical_report.md` (generated, numbers filled in). Its source is `technical_report.src.md`: `src/tools/report/build_pdf.sh` fills its `{{results:...}}` keys from `pitch/data/results.json` and `pitch/data/results/` |
| Deck | `src/web/guide/print/hemy-guided-deck.pdf`; live, with Hemy's tour: `/static/guide/index.html?tour=1` on a running server |
| Film (2 min) | `pitch/video/hemy-film.mp4` |
| Evaluation, all numbers | `docs/EVAL.md` (generated from `pitch/data/results/`) |
| Limits | report section 6; `docs/EVAL.md` |
| What was left out of the repository | `docs/REPOSITORY.md` |

## Limits, in short

- The rates come from simulation on synthetic hotels and guests that we wrote; guest recall is our
  assumption. Nothing is a blind test except the free-answer reader's set. A test with members of our own team
  on our public test page on Saturday morning is reported in report section 4.3: they read an invented guest's
  card; none of them were real hotel guests.
- People who know the stay (a companion, someone who watched the guest) are the weak point.
- Some genuine guests end with the night manager: a wait at night, not a refusal.
- The temi robot itself was not tested: the robot screen was checked in Chromium 106, the robot's browser
  generation, on a laptop. Speech was measured on recorded public clips, not on the robot's microphone.
- The model is a community 4-bit build of Apertus 8B.

## Repository map

```
src/hemy/          backend: engine and scoring, porter (Apertus calls), API, voice service
src/web/           robot screen (kiosk), door, desk, staff, audience, privacy; decks: stage/, guide/
src/hotel/         the synthetic hotel the app starts from
src/questions.yaml the question bank
src/tests/         pytest and Playwright tests
src/tools/         hotel generator, release, evaluation, voice, fine-tune, report build
src/data/          evaluation results and raw rows, fine-tune data
docs/              EVAL.md, RUNBOOK.md, CONTRACT.md, report/, notes of the build
pitch/             results files, film, deck tools; design/ signage and design decisions
deploy/try-worker/ public test copy's front door (a test aid, not the product)
```

Full map: `docs/REPOSITORY.md`.

## Licence

Apache-2.0 (`LICENSE`). Fonts in `src/web/shared/fonts/`: SIL Open Font License (files beside them).
Models keep their own licences (above). The hotel, its guests and its phone numbers are invented.
