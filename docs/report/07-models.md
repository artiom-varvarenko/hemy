<!-- Detail behind Table 3 of technical_report.md (section 3.4, rule 6: every model used in development and at runtime,
     with version, role and limits). The table in the report is the short form; this file adds revisions, checksums,
     licences and where each fact can be checked. Rewritten by the report fixer on Fri 4 Dec 2026, 20:55 CET; adapter rows updated at 21:31. -->

## Models used (rule 6): the detail behind Table 3

Status: Friday 4 December 2026, 21:42 CET, **updated Saturday 5 December 2026, 08:53** for the night build: spoken answers are now in the app, so Whisper (CTranslate2) and Silero VAD moved from 7.2 to 7.1, with Piper as the app's own voice (switched off on the event's servers); the open-answer reader's fine-tune, the event gateway's models and the film's voices were added. Where a sentence below describes Friday evening, it says so. The list has three groups, as in the report:

1. **Runtime:** what the submitted app runs: Apertus v1.5 8B; for spoken answers Whisper large-v3-turbo with Silero VAD; Piper as the voice output, switched off on the event's servers.
2. **Built or benchmarked, not in the app:** models we ran for Hemy that no page or route of the app calls.
3. **Development:** models that wrote code, data, tests or texts, or helped with research. None of them is called by the app.

At runtime only open weights run. No code path calls a closed model or an outside API (`src/hemy/llm.py` talks to one OpenAI-compatible address, by default `http://127.0.0.1:18080/v1`; a search of `src/hemy` and `src/web` on 4 Dec at 21:42 found only addresses on 127.0.0.1 and localhost, besides the XML namespace `www.w3.org` in the drawings: the model server on port 18080, the backend itself, and ports 8010 and 8012 of the voice service, which on that evening was still being built and has been part of the app since the night build, 7.1).

Four points are still open. They are listed in 7.6 and appear in the report as "pending".

### 7.1 Runtime (in the submitted app)

| Model | Exact version | Licence | Role | Evidence |
|---|---|---|---|---|
| **Apertus v1.5 8B**, text only, 4-bit | Base `swiss-ai/Apertus-v1.5-8B` [2]; converted to text only as `andreasmartin/apertus-v1.5-8b-text` [4]; quantised to Q4_K_M GGUF as `Colby/apertus-v1.5-8b-text-Q4_K_M-GGUF`, revision `248ec68a63e219e3f061e4c946fc8a20d63b9975` [5]. File `apertus-v1.5-8b-text-q4_k_m.gguf`, 5.06 GB, SHA-256 `a037df8d…f299` (full value in 06-reproducibility.md). Served by llama.cpp b12977 (Vulkan) [7] | Apache-2.0 (all three repositories) | The night porter: six language jobs (report, Table 1) | The running server's command line on 4 Dec at 20:53: `llama-server -m …/apertus-v1.5-8b-text-q4_k_m.gguf --host 127.0.0.1 --port 18080 -c 8192 -ngl 99 -np 1 --device Vulkan1 --alias apertus`, with no `--lora`; at 21:42 the server's `GET /lora-adapters` returned an empty list. The four evaluation sections name this model (`pitch/data/results.json`, `provenance.models`); the fifth, `finetune`, names the same file on a test server on the Mac (7.2) |
| **Whisper large-v3-turbo**, CTranslate2 | `dropbox-dash/faster-whisper-large-v3-turbo`, revision `0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf` (`model.bin` SHA-256 `e76620f8…18da`); the name `mobiuslabsgmbh/faster-whisper-large-v3-turbo`, used in the first probe, now redirects to it. From `openai/whisper-large-v3-turbo` [9]. Run by faster-whisper 1.2.1, int8 on the CPU | MIT | Since the night build of 5 Dec (`HEMY_VOICE_ANSWERS=on`): speech to text and the spoken language for spoken answers, the room number and "I lost my key". The text goes down the same path as a typed answer, the guest confirms by tap, and neither sound nor text is kept | The event server's voice service on 5 Dec at 08:13: `GET /api/voice/health` answered `"engine":"cpu","loaded":true`, `"whisper":"large-v3-turbo@0a363e91"`, `"vad":"silero-v6.3"`; the backend's health showed `voice_answers: true`. Measurements: `docs/voice/EVAL.md` |
| **Silero VAD v6.3** | `snakers4/silero-vad`, tag v6.3, commit `63d4a2a7bfce8cd9bb39ed8fa0afcb5236d73e01`, ONNX | MIT | Finds the speech in the microphone signal before Whisper | As above |
| **Piper voices** (speech output) | `rhasspy/piper-voices`, revision `0e65c26a78e9a841beb05f417d0240aca74d38cb`: `de_DE-kerstin-medium`, `fr_FR-siwis-medium`, `it_IT-paola-medium`, `en_GB-cori-medium`, each an ONNX file of 63,221,984 bytes (SHA-256 values in `src/tools/voice/fetch_models.sh`), all fine-tuned from Piper's `hifi_tts_92` base. Engine: piper-tts 1.9.0 with espeak-ng, as a separate process | Voices: CC0 (kerstin, paola) and CC BY 4.0 (siwis, cori); the base's data, Hi-Fi TTS, is CC BY 4.0. Engine: GPL-3.0-or-later | The app's own spoken voice (the voice service's speech output). Switched off on the event's servers: both voice services run with `--no-piper`, and the robot screen shows Hemy's replies as text | The services' start command (`src/tools/voice/run_voice.sh --no-piper`); the health reply still lists the four voices as configured. Not measured for quality |

**How Apertus is called.** Thinking is switched off on every call (`enable_thinking: false`); with it on, short answers come back empty (`docs/report/sources/T1-killtest/killtest_RESULTS.md`). Label calls use temperature 0, seed 7, at most 4 tokens and the top 8 log-probabilities. The question choice is JSON through `/apply-template` and `/completion` with a JSON schema whose `id` field is an enum of the eligible ids (`src/hemy/prompts.py`, `choose_schema`). Timeouts per job: choose 3.5 s, phrase 4.5 s, label 4 s, screen 4 s, greeting and explanation 6 s, hotel information 12 s, morning report 20 s (`src/hemy/porter.py`, `TIMEOUTS`).

**What Apertus is given** (state of the code on 4 Dec, 20:50; `src/tests/test_hardening.py` checks the question choice):

| Job | Input |
|---|---|
| Choose the next question | language, which families have data tonight, the guest's remarks, the questions already asked, and code's shortlist (id, family, information bits, a summary of the template). No party size, no nights, no answer |
| Phrase it | the template and the language |
| Blind listener | the question, the options with no mark on the true one, the typed answer |
| Remark screen | the typed text and the language |
| Greet, explain | the outcome and code's facts (after the decision: the room and how long the key is valid) |
| Hotel information | the guest's question and the hotel's fact sheet |
| Morning report | code's summary of the night |

Until the evening of 4 Dec the question choice was also given the party size and the number of nights. All measurements in the report were made in that state (report, section 6, "Build measured").

**Limits of Apertus in this role** (numbers and their sources are in the report, section 3.2):

- **The build.** A community 4-bit conversion, text only: the image and audio inputs of Apertus v1.5 are not in it [1, 4, 5]. Whether the organisers accept it is open (7.6).
- **It must not decide.** Holding the stay record and deciding alone, it gave keys to attackers and to strangers with wrong answers, and its decision changed with the prompt format (report, Table 2).
- **Listener.** It proposes a wrong option for some answers; the guest's confirming tap is the check. Swiss German had the lowest score of the five main languages. Romansh, Spanish, Russian and Ukrainian were tested with six answers each.
- **Screen.** It missed 2 of 22 emergency messages and handed over 2 of 60 ordinary answers.
- **Texts.** The check on greetings and explanations keeps facts, numbers, language and length; it does not check the meaning. Of 12 reworded messages, 4 read awkwardly and 1 changed the meaning (`docs/eval/language_latency.md`).
- **One slot.** The server answers one request at a time. Speed over the event day: `docs/report/sources/server_log_speed.txt`.

### 7.2 Built or benchmarked, not in the app

| Model | Exact version | Licence | What we did with it | Why it is not in the app |
|---|---|---|---|---|
| **Hemy LoRA adapter, run 2** | QLoRA on `m1rkocasu/Apertus-v1.5-8B-text-MLX-4bit-DWQ`, revision `596be525b99190e7237a275586e5b17de48c3e84` [6], with mlx-lm 0.32.2 [8]: rank 16, scale 10, last 16 of 32 layers, 19.9 M trainable parameters, seed 7, 760 batches of 2 on 5,336 synthetic rows. For llama.cpp it was converted to a GGUF LoRA (f16, 192 tensors): `run2-lora-f16.gguf`, SHA-256 `0a8ddcd30462df5f1e3ac20393296a55f4378596a974bae33b643fa1fa11782b`, made with `convert_adapter.py` and llama.cpp b12977's `convert_lora_to_gguf.py` | Base Apache-2.0. The adapter files are on the training machine and on the laptop, not in the repository | Trained on a Mac Studio. Compared with the base on the same 470 held-out rows, twice. (1) On the MLX stack it was trained on (`docs/report/sources/finetune-run2/`). (2) On 4 Dec, 21:03 to 21:17, on the production weights: the Q4_K_M file of 7.1 (same SHA-256) in a test llama-server b12977 on the Mac Studio (macOS arm64 build, Metal), with the adapter's scale set per request, 0 for the base and 1 for the tuned model. In the same run, the listener on the 164 typed answers of the language evaluation, of which the 124 that do not overlap the training answers are counted. Results: `pitch/data/results/finetune.json`; every request and reply: `src/data/finetune/eval/q4km-run2/`; write-up: `docs/FINETUNE.md`, section 8; the report quotes them in 3.3 | The laptop's server does not load it (7.1). After the porter's 0.35 gate the tuned screen sends 17 of 91 harmless remarks to the night manager, against 7 for the base; on the 124 outside answers the tuned listener is right no more often (102 against 103 after the 0.80 gate). It was never run on the laptop's GPU (Vulkan) or in a session of the whole system. The fine-tune role advises to keep the base model (`docs/FINETUNE.md`, 9.6); switching is the captain's decision |
| **Whisper large-v3-turbo**, ggml | `ggml-large-v3-turbo.bin` from `ggerganov/whisper.cpp`, revision `5359861c739e955e79d9a303bcbc70fb988958b1`; run by whisper.cpp on the laptop's integrated GPU | MIT | The same benchmark on the integrated GPU | As above |
| **GlotLID v4** and **v4 small** | `cis-lmu/glotlid`, revision `e9592e0a9bc3b6f2a946de94faaa188d1dd6f522` (`model_v4.ftz`, `model_v4_small.ftz`), run with fasttext-turbo | Apache-2.0 plus notices | Smoke test of text language detection on 19 sentences (`src/tools/voice/glotlid_smoke.py`) | Not connected |

**Added on Saturday 5 December** (details: `docs/core-task/FINETUNE-READER.md` and report 3.2): a second LoRA fine-tune of the same 8B for the open-answer reader (checkpoint 200, trained in one night on synthetic data on the Mac Studio), and Apertus v1.5 8B and 70B behind the event's model gateway, each run once on the reader's blind set with synthetic text only. Neither is loaded or called by the app: the fine-tuned reader stayed NO-GO, and the gateway's models do not run on our premises.

The technical report quotes two results of the voice models, both from `docs/voice/EVAL.md`: which language a guest speaks (recorded public clips) and Whisper's time per spoken turn. Their model list with checksums: `src/tools/voice/fetch_models.sh`; the voice role's own list, with the packages and the test audio (FLEURS, ASGDTS v1, SPC_R and the event's CSS clips, none of it in the repository): `docs/voice/VOICE.md`, section 3.

### 7.3 Development (never called by the app)

| Model | Version and access | What it did | Limits, and how we handled them | Evidence |
|---|---|---|---|---|
| **Claude Opus 5.5** (Anthropic, closed) | `claude-opus-5-5`, in Claude Code 2.1.336 on the laptop, and as the subagents of Hermes Agent | Most of the code (backend, pages, tools), research and fact checks, design files, drafts of this report. The fine-tuning "AI teacher": translations, paraphrases, injection texts, remark seeds, reasons for question choice, phrasing targets (`src/data/finetune/README.md`). The evaluation personas, attack texts and free answers | Its test cases are not blind: it could see the system (`author_tool: claude` in every result section). It can state things that are wrong: factual claims went through separate checks at the source | Model ids in the session logs of Claude Code and Hermes Agent (kept by the team, not in the repository) |
| **Claude Fable 5.2** (Anthropic, closed) | `claude-fable-5-2`, in Claude Code, and as the main model of Hermes Agent | Lead sessions: planning, starting the subagents, merging their results. The review and fix stages of the evening of 4 Dec, including the rewrite of the technical report | As above. Numbers and quotes in the report were checked again against the result files and the sources | As above |
| **Hermes Agent** (open-source agent, self-hosted) | Main model Claude Fable 5.2; subagents and the fallback Claude Opus 5.5. The other configured fallbacks (OpenAI GPT-6.2, Moonshot Kimi K3.1 Pro) answered no session of this project | The research streams and the plan files that the build started from | As for the two Claude models | Hermes Agent's session database (model per session) |
| **Tool helpers** | Claude Haiku 5.5 (`claude-haiku-5-5`): chat titles in Hermes Agent. Claude Sonnet 5.5 (`claude-sonnet-5-5`) with the local embedding model `BAAI/bge-small-en-v1.5` and the reranker `hindsight-ai/hs-rerank-1`: the agent's memory service (Hindsight 1.3.1). Claude Code's own small model, used inside its web-fetch tool and for checks of commands: Claude Code 2.1.336 does not show its identifier | Plumbing. None of them wrote text or code that is in the repository | Sources that the report cites were read at the source, not through the web-fetch summary | Hermes Agent's configuration and logs; Claude Code's documentation of its tools |
| **Whisper large-v3-turbo** with whisper.cpp, **Silero VAD v5.1.2** | `ggml-large-v3-turbo.bin`; `ggml-silero-v5.1.2.bin` (both MIT), on the Mac | Transcripts of two recordings of 4 Dec: the challenge pitches and the Helbling workshop. References such as [T5] point to these transcripts | Machine transcripts, not checked word by word. Quotes in the report were taken from the transcript text | The notes' front matter |
| **OpenAI GPT-6.2** (closed) | `gpt-6.2-astra-medium` | Summaries of the two recordings | Used for orientation only; no quote comes from a summary | The notes' front matter |
| **Dictation** on one laptop | Whisper large-v3-turbo (local), with an optional rewrite by Qwen 3.5 4B (`qwen3.5:4b`, local, through ollama) | Some prompts to the coding tools may have been spoken instead of typed | Whether and how often it was used during the event is not logged | The dictation tool's configuration |
| **Apertus v1.5 8B Q4_K_M** (the runtime file) | As in 7.1 | Morning kill tests; it rendered the training prompts and was the baseline for fine-tuning | As in 7.1 | `docs/report/sources/T1-killtest/`, `docs/FINETUNE.md` |
| **Research probes** | `speechbrain/spkrec-ecapa-voxceleb`, revision `0f99f2d0` (Apache-2.0), with Whisper large-v3-turbo (whisper.cpp, on the Mac) for the language of the same 10 clips; `intfloat/multilingual-e5-small`, revision `614241f6…` (MIT); `mlx-community/Qwen3.5-4B-4bit`, revision `0e7ffd5c…` (Apache-2.0) | Voice as identity, on 10 clips of five speakers: clean and long clips were separated, but 3 to 9 of 10 genuine clips were rejected when a short answer, noise and a weak microphone came together, so the idea was dropped. An embedding baseline in the earlier bench. An attacker in a porter benchmark | Not in the product | The research notes of 4 Dec (not in the repository; the earlier bench is in `docs/report/sources/T2-earlier-bench/`) |
| **py3langid 0.4.0** | BSD-3-Clause, a pretrained language identifier | An independent check of the language of phrased questions in `language_latency` | A language identifier, not a judge of quality | `src/tools/eval/` |
| **The cloud voice service text-to-speech** (closed, cloud) | Model `eleven_v4`, voices Alice, Sarah, Daniel and George, through the service's API on 5 Dec | The voices of the demo film and of the guided deck's tour | A cloud service, so it may not run in the product and does not: the app never calls it. It received only the lines to be spoken, no guest data and nothing a real person said. The film's opening and closing cards and the deck's tour say that the voices are synthetic | `pitch/video/voices/CHOSEN.json`, `pitch/video/voices/ledger.tsv`, `src/web/guide/assets/voice/manifest.json` |

No model scores the results: the scorers are code (`src/tools/eval/`, `src/tools/finetune/metrics.py`). The reading of 12 reworded messages in `language_latency` was done by the AI agent that ran the evaluation, not by a native speaker.

### 7.4 Considered, not used

- **Face models.** YuNet, SFace and InsightFace were never run: the face option was dropped (report, section 4, "Privacy by design").
- **The event gateway's Apertus models** (`apertus-v1-5-8b`, `apertus-v1-5-70b` and their thinking variants) [21]. No result in the report comes from the gateway. If the organisers require the gateway (7.6), the 164 listener items and the 223 screen items must be run again there.
- **ollama's "apertus".** It is Apertus v1.0, not v1.5.
- **Closed speech services:** temi's built-in speech, the browser's speech services and the cloud voice service. They are closed, so they may not run in the product. (the cloud voice service made the voices of the demo film and of the deck's tour, outside the product: 7.3.)
- **Chatterbox Multilingual** (Resemble AI, MIT) was to attack the voice probe with a cloned voice. Its weights never finished downloading, and it was not run.
- **Other speech models** named in `docs/voice/research-*.md` (Swiss German Whisper fine-tunes, MMS, VoxLingua107 ECAPA, Parakeet, Piper and others) were read about and their licences checked (`src/tools/voice/check_model_licences.py`); none was run.

### 7.5 Models and the evaluation

Apertus (the runtime file) is the system under test in every section. In `alone_vs_code` it is also the baseline that decides alone. The simulation runs the engine with no model (replay mode).

### 7.6 Open before submission

| Point | Where it shows in the report | Who can close it |
|---|---|---|
| **The organisers' ruling on the community 4-bit build.** The FAQ of the online edition says that community or quantised builds such as `Colby/apertus-v1.5-8b-text-Q4_K_M` are not accepted for its Tracks 1A and 1B; we found no such rule for Basel. The challenge text names the swiss-ai weights "accessed via the CSCS / Keera Gateway" | 3.4, `submission.organisers_on_community_build` | The captain: ask in writing and record the answer |
| **AI tools of other team members,** and the tools behind the video, the deck and any narration voice | 3.4, `submission.other_ai_tools` | Each team member |
| **Dictation:** whether prompts were spoken during the event | Table 3, "dictation not logged" | The laptop's owner |
| **What runs in the demo:** closed on 5 Dec: spoken answers are on (Whisper and Silero VAD moved to 7.1), Piper is off, no adapter is loaded | Table 3 | Closed |

How to fill the pending values: `docs/report/PENDING.md` (the two submission values above are set with `docs/report/fill_pending.py submission --organisers "..." --other-ai "..." --write`).
