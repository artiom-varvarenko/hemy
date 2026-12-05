# Voice models and licences for Hemy (research note)

Fri 4 Dec 2026, 18:20 CET. Research role "models" of the voice workflow (team SPARK, Helbling challenge).
Question: which open models let Hemy hear a guest, tell the language (Swiss German and other dialects included, short
utterances too), transcribe, let Apertus answer in that language and speak the answer, all offline on the laptop, under
licences that allow an open-source submission and adoption by Helbling.

Marks used below:
- **[V]** verified at the source today: model card, licence file or API record opened (command or URL in section 8).
- **[A]** number reported by the model's authors, read at the source today, not reproduced by us.
- **[M]** measured on this laptop today (AMD Ryzen 7 7840HS, 16 threads, Radeon 780M; `lscpu`).
- **[U]** not re-opened today (from the team's research of 2–3 Dec or a third party): treat as unverified.
- **[E]** estimate or design judgement.

## 0. Bottom line

1. **No open spoken-language-ID model has a Swiss German class.** Whisper's 100 language tokens have no `gsw` and no
   Romansh (they do have `lb`, Luxembourgish) [V]; VoxLingua107 (SpeechBrain ECAPA, NVIDIA AmberNet) has no Swiss German
   or Romansh [V]; Silero's 95-language classifier has neither [V]; Qwen3-ASR's 30 languages have neither [V]. So
   "detect Swiss German" has to be built as: (a) detect the **German family** reliably, (b) an optional **Swiss flag**
   from cheap cues (section 3).
2. **Whisper turns Swiss German speech into Standard German text** ("the output being a speech translation into Standard
   German", Dolev et al., VarDial 2024; the MIT fine-tunes say the same) [V]. That is the language Hemy should answer in
   anyway (Swiss Standard German, no ß).
3. **Recommended stack** (all MIT, Apache-2.0, CC BY or CC0, except the optional Piper engine):
   Silero VAD v6.3 → Whisper large-v3-turbo language probabilities over a closed candidate set (faster-whisper
   `detect_language`), with SpeechBrain VoxLingua107 ECAPA as a second opinion if it helps on the dev set (27 MB GGUF in
   transcribe.cpp, no torch) → speech-to-text with `gcoli/whisper-large-v3-turbo-swiss-german-mit` for the German
   family and base turbo for the rest → GlotLID v4 on typed text and transcripts → **Apertus v1.5 replies** → Pocket
   TTS (one hotel voice in de/fr/it/en/es/pt) or Piper (one voice per language). Details in section 1.
4. **Apertus cannot do the listening on this box.** The local GGUF is text-only; audio input needs the swiss-ai
   Transformers fork and the full model [V]. Its own report says "the peers lead English, German, French, and Italian"
   on FLEURS (8B German 16.2 % WER vs 8.3 % for Qwen2.5-Omni) [V], and an earlier Hack Apertus team measured 88.8 % WER
   on Zurich German against 30.9 % for Whisper turbo [U]. Apertus does the core task: understanding the transcript and
   writing the reply.
5. **Licence traps** (section 5): several "Apache-2.0" Swiss German Whisper repos are relabelled CC BY-NC weights;
   Flix-AI trained 85 % of its data under the Swiss research exception; MMS-LID, the NLLB fastText LID, XTTS-v2 and
   MMS-TTS are non-commercial; AmberNet is under NGC terms; fastText lid.176 is CC BY-SA; OpenLID-v2 is GPL; the Piper
   engine and espeak-ng are GPL-3.0; Supertonic is OpenRAIL-M; two Pocket TTS voices are non-commercial.
6. **There is no usable Swiss German voice** (only gated or unlicensed experiments) [V]. Hemy speaks Standard German
   and writes Swiss spelling. Say so in the pitch.
7. **Already on this laptop, no download needed:** `ggml-large-v3-turbo.bin` (SHA-256 identical to upstream) [M],
   `ggml-small.bin`, Parakeet-TDT-0.6B-v3 int8 ONNX (all in `~/.local/share/voxtype/models/`), and GlotLID v4 plus v4
   small, downloaded today into `~/models/hemy-voice/glotlid/` (hashes match Hugging Face) [M].

## 1. Recommended pipeline (one model per stage, with what rule 6 needs)

| Stage | Model, repository @ revision | Licence | Runs on | Why |
|---|---|---|---|---|
| Capture | none: `getUserMedia` with `echoCancellation`, `noiseSuppression`, `autoGainControl` | – | robot browser | WebRTC signal processing runs locally in Chrome; it is not a speech service [E]. Push-to-talk gives the "one speaker" focus Helbling asked for. Audio stays in RAM. |
| Voice activity | `snakers4/silero-vad` v6.3 (23 Nov 2026), `silero_vad.onnx` 2.2 MB | MIT [V] | CPU, onnxruntime | Trims silence and rejects clips without speech, which also stops Whisper inventing text on silence. "<1 ms" per 30 ms chunk on one thread [A]. |
| Language ID, signal 1 | `openai/whisper-large-v3-turbo` @41f01f3 (CTranslate2 copy fetched by `src/tools/voice/fetch_models.sh`; ggml copy already on disk) | MIT [V] | CPU int8 (faster-whisper) or 780M (whisper.cpp, Vulkan) | One encoder pass (`detect_language`) gives probabilities for all 100 languages; renormalise over the hotel's candidate list, then transcribe in the chosen language (section 6). |
| Language ID, signal 2 | `speechbrain/lang-id-voxlingua107-ecapa` @0253049 as GGUF Q8_0 (27 MB, `handy-computer/lang-id-voxlingua107-ecapa-gguf`) in `transcribe.cpp` v0.5.2; or the original 85 MB checkpoint in SpeechBrain 1.1.2 (needs torch, not in the venv) | model Apache-2.0, data VoxLingua107 CC BY 4.0, transcribe.cpp MIT [V] | CPU or Vulkan | Second opinion with a different architecture, but **not fully independent**: Whisper's training data was filtered by "an audio language detector … fine-tuned … on VoxLingua107" (Whisper paper) [V], so errors may correlate; keep it only if the dev set shows a gain. 92.91 % on 82 FLEURS languages vs 79.41 % for Whisper, as measured by FireRed [A]. transcribe.cpp takes an allowed list and returns `allowed_mass`, the share of probability inside that list: a direct "language not in our list" signal [V]. It returns only labels and probabilities, never the embedding, which also carries speaker identity: good for the privacy rule [V/E]. |
| Speech-to-text, German family | `gcoli/whisper-large-v3-turbo-swiss-german-mit` @540fb2e (`ct2/` folder ready for faster-whisper) | MIT, clean chain [V] | CPU int8 or ROCm (untested) | Swiss German WER 23.7 % / 25.9 % (dev / held-out) vs 26.5 % / 28.5 % for base turbo; Standard German costs 0.3 points [A]. Outputs Standard German. |
| Speech-to-text, other languages | `openai/whisper-large-v3-turbo` | MIT [V] | same | FLEURS WER: de 4.9, en 4.9, fr 5.2, it 2.4, es 3.2 % (gcoli's measurement, 250 clips each) [A]. |
| Text language ID | `cis-lmu/glotlid` @e9592e0, `model_v4.ftz` 101 MB | Apache-2.0 plus informational notices [V] | CPU, `fasttext-turbo` 0.1.1 (MIT) | Has `gsw_Latn` and `roh_Latn`. Typed input, sanity check of transcripts, Swiss flag. 19/19 on our smoke test, closed set [M]. |
| Reply (core) | `swiss-ai/Apertus-v1.5-8B` (local Q4_K_M GGUF) | Apache-2.0 [V] | RX 7700S | Rule 1. German family: Swiss Standard German; code replaces ß with ss. |
| Speech, option A | `kyutai/pocket-tts-without-voice-cloning` @0fc1853 + `pocket-tts` 4.0.1 | weights CC BY 4.0, code MIT [V] | CPU (PyTorch) | 100 M parameters; de, fr, it, en, es, pt (and nl); the **same voice in every language**, so one "hotel voice" (Helbling 41:17) [V/A]. No GPL dependency [V]. Needs a speed and listening test here. |
| Speech, option B | `rhasspy/piper-voices` @0e65c26: `de_DE-thorsten-medium`, `fr_FR-siwis-medium`, `it_IT-paola-medium`, `en_GB-cori-medium`, `es_ES-davefx-medium` (63.2 MB each) + `piper-tts` 1.9.0 | voices CC0 / CC BY 4.0, commercial chain per Piper's own list [V]; engine **GPL-3.0-or-later** [V] | CPU, separate process | Proven, light, fast [U]; a different voice per language; GPL engine and espeak-ng run as a separate program, disclosed. |

## 2. Survey table

Speed: "–" means no figure was found for CPU or iGPU. The laptop benchmark of Whisper turbo (language ID by speech length,
speech-to-text latency, memory) is being run by another voice role with `src/tools/voice/bench.py`; its results will land
in `src/data/eval/voice/bench_results.json`.

### 2.1 Spoken language identification

| Name (repo) | Role | Licence (where verified) | Size | Speed CPU / iGPU | Reported accuracy (source) | Verdict |
|---|---|---|---|---|---|---|
| Whisper large-v3-turbo built-in LID (`openai/whisper-large-v3-turbo`) | LID + ASR | MIT (HF API) [V] | 809 M params; 1.62 GB fp16; ggml q5_0 574 MB, q8_0 874 MB, f16 1.62 GB [V] | measuring (bench.py); whisper.cpp runs on Vulkan [V] | Whisper paper (large-v2): 80.3 % on the 82 FLEURS languages it knows, 64.5 % over all 102 [V]. Whisper (size not stated) 79.41 % FLEURS-82, 80.81 % Common Voice-74 (FireRed card) [A]. large-v3: 94.1 % mean over MLS, Common Voice, MLC-SLM and FLEURS subsets of 8–13 languages each (Qwen3-ASR card) [A]. No `gsw`, no Romansh; has `lb` [V]. | **Use**, probabilities restricted to a closed list |
| Whisper large-v3 (`openai/whisper-large-v3`) | LID + ASR | Apache-2.0 (HF API) [V] | 1.55 B params; 3.09 GB fp16 [V] | 2.4× slower than turbo (RTF 0.080 vs 0.033 on an RTX 3080 Ti) [A] | as above | Only if turbo fails the tests |
| SpeechBrain VoxLingua107 ECAPA (`speechbrain/lang-id-voxlingua107-ecapa`; GGUF ports `handy-computer/lang-id-voxlingua107-ecapa-gguf` F32 85 MB, F16 45 MB, Q8_0 27 MB, for `transcribe.cpp`) | LID | Apache-2.0 [V]; data CC BY 4.0 (TalTech page) [V]; GGUF port Apache-2.0 [V] | 85 MB checkpoint (about 21 M parameters at fp32 [E]) | transcribe.cpp, mel + encoder for a 10 s clip: 191–213 ms on a Ryzen 7 PRO 4750U CPU, 103–108 ms on its Vulkan iGPU; 79–124 ms on an M4 Max CPU [A]. The 7840HS is newer than the 4750U, so expect less [E] | 6.7 % error on VoxLingua107 dev (card) [A]; 92.91 % FLEURS-82, 78.75 % CV-74 (FireRed card) [A]; open-set top-1 85.2–86.3 % on the first 5 s of FLEURS clips, 15 languages (transcribe.cpp page) [A]. Card warns: "doesn't work well on speech with a foreign accent" [V]. 107 languages, no `gsw`/`rm`, has `lb` [V]. No "unknown" or "no speech" label, needs at least 500 ms of audio (transcribe.cpp page) [V]. | **Use** as second opinion if it adds accuracy on the dev set |
| FireRedLID (`FireRedTeam/FireRedLID`) | LID | Apache-2.0 [V] | 3.55 GB checkpoint [V] | RTF 0.074 in the card example, on GPU [A] | 97.18 % FLEURS-82, 92.07 % CV-74 [A]; 100+ languages | Evaluate only if the two above disagree too often; heavy, custom code |
| Qwen3-ASR (`Qwen/Qwen3-ASR-1.7B`, `-0.6B`) | ASR + LID | Apache-2.0 [V] | 4.70 GB / 1.88 GB [V] | – on CPU | LID 97.9 % / 96.8 % vs Whisper large-v3 94.1 % (mean of the same 4 sets) [A]; supports 30 languages; 16 English accents in its ASR tests [A]; no Swiss German [V] | Alternative for non-German speech; not needed |
| NVIDIA AmberNet (`langid_ambernet`, NGC only; HF API 401) | LID | **NGC Terms of Use**, not an open licence [V] | – | – | 5.22 % error on VoxLingua107 eval [A] | **Reject** (licence, NeMo) |
| Meta MMS-LID (`facebook/mms-lid-126` … `-4017`) | LID | **CC BY-NC 4.0** [V] | 3.9 GB [V] | – | – | **Reject** (non-commercial) |
| Silero language classifier 95 (snakers4) | LID | MIT [V] | 16 MB (third-party GGUF `cstr/silero-lid-lang95-GGUF`) [V] | – | no published accuracy; no `gsw`/`rm` [V] | **Reject**: upstream ONNX gone (`models.silero.ai/.../lang_classifier_95.onnx` returns 404 today) [V] |
| Apertus v1.5 audio input (`swiss-ai/Apertus-v1.5-8B`) | could listen | Apache-2.0, gated "agree to share contact" [V] | 18.4 GB bf16 repo [V]; the local file is `Colby/apertus-v1.5-8b-text-Q4_K_M-GGUF` (5.06 GB, one text GGUF, no audio projector in the repo) [V] | not on this box: audio only via the swiss-ai Transformers fork, 24 kHz, 40 tokens per second [V] | FLEURS WER 8B: en 15.2, de 16.2, fr 22.2, it 7.6, es 8.7 % (report Table 35) vs Qwen2.5-Omni 7.4 / 8.3 / 10.6 / 6.8 / 8.0 [V]; Zurich German 88.8 % vs Whisper turbo 30.9 % (team los-emal) [U] | **Do not use for listening**; Apertus writes the reply |

### 2.2 Speech-to-text for Swiss German and the other languages

| Name (repo) | Role | Licence (where verified) | Size | Speed CPU / iGPU | Reported accuracy (source) | Verdict |
|---|---|---|---|---|---|---|
| `gcoli/whisper-large-v3-turbo-swiss-german-mit` @540fb2e | ASR, German family | MIT [V]; chain: base MIT, FHNW/i4ds SPC v2 + Gemeinderat Zürich ("License: MIT" on the FHNW page [V]), pseudo-labels by large-v3 (Apache-2.0) | 1.62 GB safetensors + 1.62 GB CTranslate2 fp16 [V]; "`int8_float16` quantisation costs about 0.3 WER points on this checkpoint's base family" [A] | RTF 0.033 on RTX 3080 Ti [A]; CPU: measure | All Swiss German Dialects Test Set (ASGDTS, 5,750 clips, 12.7 h, 17 dialects, read speech): 23.7 % dev / 25.9 % held-out vs base turbo 26.5 / 28.5 % [A]. FLEURS: de 5.2, en 5.7, fr 5.5, it 3.4, es 3.9 % vs base 4.9 / 4.9 / 5.2 / 2.4 / 3.2 %; the card says "keep the base model for everything except Swiss German" [A]. Valais and Fribourg dialects ~30–35 % [A]. Spontaneous and noisy speech "unmeasured" (card) [A]. Outputs Standard German with language token `de` [V]. | **Use** for every German-family turn |
| `gcoli/whisper-large-v3-swiss-german-mit` @c27284d | ASR, German family | MIT [V] (base Apache-2.0: keep its notice) | 3.09 GB + CTranslate2 [V] | RTF 0.080 [A] | 22.1 % / 24.7 % [A] | Optional, 2.4× slower |
| `corealis/whisper-large-v3-swiss-german-mit-ggml-q8_0` | whisper.cpp file of the above | MIT, base gcoli large-v3 [V] | 1.66 GB [V] | – | same weights (card) [A]; uploaded 30 Nov 2026, 0 downloads [V] | Optional route for whisper.cpp |
| `malaxy/whisper-large-v3-turbo-swiss-german-ct2` | re-pack of gcoli turbo | MIT [V] | 1.62 GB [V] | – | – | Not needed (gcoli ships `ct2/`) |
| `Flix-AI/flix-swissgerman-full` (+ `-lora`, re-packs `malaxy/flix-swissgerman-ct2`, `unveroleone/flix-swissgerman-full-gguf`) | ASR | labelled Apache-2.0 [V], but 1,164 of 1,367 training hours are SRF, YouTube and PlaySuisse used under "Research use (Art. 24d URG)" (card) [V] | 3.09 GB [V] | – | ASGDTS 25.6 % WER (13.8 % "content WER"), base large-v3 28.56 % (different normalisation from gcoli) [A] | **Flag**: research-exception data; not for a product Helbling would adopt |
| `Flurin17/whisper-large-v3-turbo-swiss-german`, `-nemotron-3.5-transcribe-`, `-cohere-transcribe-`, `-parakeet-tdt-0.6b-v3-swiss-german` | ASR | **CC BY-NC 4.0** [V] | 1.62 GB (turbo) [V] | – | ASGDTS 21.89 / 17.40 / 20.77 / 21.99 % (card says the turbo number "may be optimistic": ASGDTS is among its training sources) [A] | **Reject** (non-commercial) |
| Relabelled NC copies: `jayr23/whisper-large-v3-turbo-swiss-german-ct2` (tagged Apache-2.0, base Flurin17), `nebi/whisper-large-v3-turbo-swiss-german-ct2-int8` (tagged Apache-2.0, dataset Flurin17), `onnx-community/whisper-large-v3-turbo-swiss-german-ONNX` (no licence, base Flurin17), `gcoli/whisper-large-v3-swiss-german-gguf-q4_0` and `-f16` (licence "swissdial-cc-by-nc-4.0-no-reidentification") | ASR | see left [V] | 0.8–1.6 GB | – | – | **Reject** (licence trap) |
| `nizarmichaud/whisper-large-v3-turbo-swissgerman` | ASR | tag MIT, but the card says "MODEL TAKEN DOWN. Due to some datasets' licenses the model had to be taken down." [V] | 0 (scrubbed) | – | claimed 17.5 % [A] | **Reject** |
| `nvidia/parakeet-tdt-0.6b-v3` | ASR, 25 EU languages | CC BY 4.0 [V] | 0.6 B; int8 ONNX already on disk (652 MB encoder) [M] | 0.16 s per short English command on an i5 CPU [U] | auto-detects the language but returns no language label [V] | Fallback ASR for EU languages, with GlotLID on its text; no Swiss German (only NC fine-tunes) |
| `CohereLabs/cohere-transcribe-03-2026` | ASR | Apache-2.0, gated [V] | 2 B, 4.13 GB [V] | – | "does not feature explicit, automatic language detection" [V] | Not for this task |
| `hf-audio/omniasr-llm-300m-v2` (Meta Omnilingual ASR) | ASR, 1,648 languages | Apache-2.0 (model, code), corpus CC BY 4.0 [V] | 1.63 B params, 6.55 GB [V] | – | includes Romansh (`roh`), not Swiss German [V] | Only route to Romansh speech; not needed for the demo |
| `mistralai/Voxtral-Mini-4B-Realtime-2602` | ASR | Apache-2.0 [V] | 8.86 GB [V] | – | 13 languages [V] | Too heavy beside Apertus |
| `nvidia/NVIDIA-Nemotron-3.5-Transcribe-30B-A4B` | ASR | OpenMDW-1.1 [V] | 67.5 GB [V] | – | – | Too heavy |

### 2.3 Runtimes (no CUDA on this laptop)

| Name | Role | Licence (verified) | Version | AMD laptop fit | Verdict |
|---|---|---|---|---|---|
| `SYSTRAN/faster-whisper` + `OpenNMT/CTranslate2` | Whisper inference, CPU int8 | MIT / MIT [V] | 1.2.1 (31 Oct 2025) / 4.9.2 (4 Dec 2026) [V] | CPU int8 works everywhere. Both are already installed in `hemy/.venv` (faster-whisper 1.2.1, ctranslate2 4.9.2) [M]. ROCm wheels (`rocm-python-wheels-Linux.zip`) since 4.7.0, built for gfx1102 (RX 7700S) and gfx1103 (780M) against ROCm 7.2 [V]; laptop has ROCm 7.2.4 [M]; **untested**. Reference: small model, 13 min of audio, i7-12700K 8 threads, int8: 1 min 42 s [A]. `WhisperModel.detect_language(audio, vad_filter, language_detection_segments, language_detection_threshold)` returns the top language and all 100 probabilities; `transcribe()` fills `info.all_language_probs` only when no language is forced [V]. | **Use** (simplest path for the gcoli `ct2/` weights) |
| `ggml-org/whisper.cpp` | Whisper inference, Vulkan | MIT [V] | v1.9.6 (23 Nov 2026) [V] | Vulkan build (`-DGGML_VULKAN=1`) [V] → the free 780M iGPU. Not installed here as a program (only inside voxtype) [M]. `whisper-server` adds `detected_language` and `language_probabilities` (every language above 0.001) to `verbose_json`, from a separate detection pass that server.cpp calls an "expensive operation"; `-nlp` turns it off [V]. Built-in Silero VAD (`ggml-silero-v6.2.0.bin`, 864 KB) [V]. No ggml file exists for the gcoli turbo fine-tune: convert it the way corealis converted gcoli large-v3 (OpenAI weight names, `convert-pt-to-ggml.py` layout, then `whisper-quantize`) [A], or use the corealis large-v3 q8_0 file. | **Use** for the iGPU path |
| `handy-computer/transcribe.cpp` | ggml runtime for Whisper, Parakeet, Qwen3-ASR, Silero VAD, Smart Turn and the VoxLingua107 ECAPA language ID | MIT [V]; Python binding `transcribe-cpp` 0.5.2 on PyPI (MIT, pure Python, loads the compiled library) [V] | v0.5.2 (29 Nov 2026) [V] | CPU, Vulkan; build with CMake. Language ID API takes an allowed list and returns ranked candidates plus `allowed_mass` [V]. Young project (v0.5): pin the commit [E]. | **Use** for the ECAPA second opinion (no torch) |
| `k2-fsa/sherpa-onnx` | ASR, LID (Whisper), VAD, TTS | Apache-2.0 [V] | 2.0.3 (22 Nov 2026) [V] | Since 2.0.0 (#4055, merged 20 Oct 2026): "espeak-ng and piper-phonemize are no longer built into sherpa-onnx … sherpa-onnx is GPL-free"; Piper voices then need phonemes from outside (piper-phonemize, GPL) [V]. Runs Supertonic and Pocket TTS models without a phonemizer [V]. | Optional |
| `speechbrain` | runs the ECAPA LID | Apache-2.0 [V] | 1.1.2 (14 Oct 2026) [V] | PyTorch CPU; torch is not in `hemy/.venv` [M] | Fallback for signal 2 |
| `fasttext-turbo` | runs GlotLID | MIT (PyPI) [V] | 0.1.1 [V] | CPU, wheel | Use |
| `pywhispercpp` | Python binding of whisper.cpp | MIT [V] | 1.5.1 / v1.5.2 [V] | – | Optional |

### 2.4 Voice activity, end of turn, noise

| Name | Role | Licence (verified) | Size | Speed | Verdict |
|---|---|---|---|---|---|
| `snakers4/silero-vad` v6.3 | VAD | MIT [V] | `silero_vad.onnx` 2.2 MB; `silero_vad_16k_op15.onnx` 1.25 MB [V] | "<1 ms" per 30+ ms chunk, one CPU thread [A] | **Use** (server side) |
| `@ricky0123/vad-web` 0.0.31 + `onnxruntime-web` 1.31.1 | Silero VAD in the robot's browser | ISC / MIT [V] | – | – | Optional; WebView 106 support unverified |
| `pipecat-ai/smart-turn-v3` | end-of-turn detection | BSD-2-Clause [V] | 8 M params, 8 MB int8 ONNX [V] | "12 ms" on CPU (blog title) [A] | Not needed with push-to-talk |
| DeepFilterNet (`Rikorose/DeepFilterNet`) | noise suppression | MIT or Apache-2.0, dual [V] | – | – | Test only: enhancement can lower Whisper accuracy [E] |
| RNNoise (`xiph/rnnoise`) | noise suppression | BSD-3-Clause [V] | – | – | Same |

### 2.5 Text language identification (typed input, transcripts, Swiss flag)

| Name | Role | Licence (verified) | Size | Speed | Reported accuracy (source) | Verdict |
|---|---|---|---|---|---|---|
| GlotLID v4 (`cis-lmu/glotlid`, `model_v4.ftz`) | text LID, 2,060 labels | "Apache License 2.0 plus notices" (notices are informational: no data shipped, take-down contact, no warranty) [V] | 101 MB `.ftz` (783 MB `.bin`) [V] | **5.9 ms for 38 predictions on one thread [M]** | held-out F1: `gsw_Latn` 0.969, `roh_Latn` 0.991, `deu_Latn` 0.944 (in-distribution, so optimistic, says the card) [A]; trained on random 5–40-character spans, "markedly better on short text and calibrated" [A]. **Our smoke test: open set 17/19, closed set 19/19, all 6 Swiss German lines → `gsw` [M]** | **Use** |
| GlotLID v4 small (`model_v4_small.ftz`) | same | same [V] | 35 MB [V] | 2.5 ms for 38 predictions [M]; ~43,000 lines/s (card) [A] | "less accurate than v4, mostly between closely related languages" [A]; **smoke test: open 13/19, closed 16/19, only 4 of 6 Swiss German lines → `gsw` [M]** | Do not use for the Swiss flag |
| fastText `lid.176` | text LID, 176 languages | **CC BY-SA 3.0** (fasttext.cc) [V] | 126 MB / 917 kB [V] | – | has `als`, `bar`, `rm`, `lb`; no `gsw` [V] | Flag (share-alike); GlotLID is better |
| `facebook/fasttext-language-identification` (NLLB LID-218) | text LID | **CC BY-NC 4.0** [V] | 1.18 GB [V] | – | – | **Reject** |
| `laurievb/OpenLID-v2` | text LID | **GPL-3.0** [V] | 1.22 GB [V] | – | – | **Reject** |
| `lingua-py` (`lingua-language-detector` 2.2.0) | text LID, 75 languages | Apache-2.0 [V] | – | – | no Swiss German, no Romansh [V] | Optional |

### 2.6 Text-to-speech

| Name | Role | Licence (verified) | Size | Speed CPU | Languages | Verdict |
|---|---|---|---|---|---|---|
| Pocket TTS (`kyutai/pocket-tts-without-voice-cloning`, `pocket-tts` 4.0.1) | TTS | weights CC BY 4.0, code MIT [V]; deps torch, sentencepiece, tokenizers, no espeak [V] | 100 M params; 219 MB per language (24-layer variants 672 MB) [V] | "~200 ms to get the first audio chunk", "~6x real-time" on a MacBook Air M4 with 2 cores; on a 4-vCPU x86 cloud VM "RTF ~2.3-2.5x" (that is, 2.3–2.5 times faster than real time) [A]; **measure here** | en, fr, de, it, es, pt (+ nl files) [V]; all 27 voices ship for every language [V] | **Candidate A**: one voice for the hotel. Clean voices: `alba` (CC BY 4.0), `estelle` (Kyutai's own recording, CC0), `marius`, `javert` (CC0 donations), voice-zero voices (CC0), VCTK voices (CC BY 4.0). Avoid `cosette` (Expresso, NC) and `jean` (EARS, NC); `juergen`, `rafael`, `daan` undocumented [V]. The only German-native voice (`juergen`) is undocumented, and the clean voices are English (`alba`, `javert`, `marius`) or French (`estelle`) speakers, so German may sound accented: listen before choosing [V/E] |
| Piper voices (`rhasspy/piper-voices` @0e65c26) + `piper-tts` 1.9.0 (`OHF-Voice/piper1-gpl`) | TTS | voices: `de_DE-thorsten-medium` CC0, `de_DE-kerstin-medium` CC0, `de_DE-mls-medium` CC BY 4.0, `fr_FR-siwis-medium` CC BY 4.0, `it_IT-paola-medium` CC0, `it_IT-serena-medium` CC BY 4.0, `en_GB-cori-medium` CC BY 4.0, `es_ES-davefx-medium` CC0, all on Piper's commercial list [V]; engine GPL-3.0-or-later, espeak-ng GPL-3.0 [V] | 63.2 MB per voice [V] | medium voices RTF 2–6 % on desktop CPUs [U] | 190 voices in 63 locales; **no de_CH or Swiss voice** [V] | **Candidate B**: download fresh (late-2026 retrain; the repo changed today) and keep each `MODEL_CARD`; run the GPL engine as a separate process |
| Supertonic 3 (`Supertone/supertonic-3`) | TTS | model **OpenRAIL-M** (use-based restrictions), sample code MIT [V] | ~99 M params, ONNX, 415 MB repo [V] | "Lightning Fast, On-Device" (card title), no figure [A] | 31 languages incl. de, fr, it, es, en; fixed preset voices [V] | Backup; flag the licence |
| Kokoro-82M (`hexgrad/Kokoro-82M`) | TTS | Apache-2.0 [V]; several languages get their phonemes from espeak-ng (GPL), per VOICES.md [V] | 82 M [V] | – | no German [V] | Reject for German |
| MeloTTS (`myshell-ai/MeloTTS`) | TTS | MIT [V] | – | – | en, es, fr, zh, ja, ko; no de, no it [V] | Reject |
| Chatterbox multilingual (`ResembleAI/chatterbox`) | TTS | MIT [V] | 2.1 GB main checkpoint [V] | – | 23 languages incl. de, fr, it, es, en [V] | Too heavy for the CPU beside Apertus |
| Qwen3-TTS (`Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice`) | TTS | Apache-2.0 [V] | 2.5 GB [V] | 3–4.5 s per second of audio on CPU (team los-emal) [U] | 10 languages [V] | Too slow on CPU |
| XTTS-v2, MMS-TTS, F5-TTS | TTS | Coqui CPML (non-commercial), CC BY-NC 4.0, CC BY-NC weights [U] | – | – | – | Reject |
| Swiss German TTS: `i4ds/voxcpm2_full_ref100_5ds_1epoch` (gated manual, licence "other", 9.5 GB), `MarH19/swiss-german-TTS` (no licence), `griffing52/orpheus-swiss-german-lora` (no licence) | TTS | see left [V] | – | – | gsw | **None usable**: speak Standard German |

For languages outside de/fr/it/en/es, Piper's commercial list also has voices for Arabic (`ar_JO-clartts-medium`,
CC BY 4.0), Chinese (`zh_CN-chaowen-medium`, CC0), Ukrainian (`uk_UA-lada-medium`, Apache 2.0), Russian
(`ru_RU-denis-medium`, `ru_RU-dmitri-medium`), Portuguese (`pt_PT-tugão-medium`, `pt_BR-faber-medium`), Dutch, Polish,
Czech, Slovak, Hungarian, Romanian, Greek, Finnish, Norwegian, Swedish, Bulgarian and Vietnamese [V]. None for Japanese,
Korean or Turkish [V]. That covers "say it in X if possible" for the graceful fallback.

## 3. Swiss German and other dialects: what is possible

What the models give us:
- Swiss German speech in → Standard German text out, with every Whisper variant [V]. The MIT turbo fine-tune lowers the
  error by 2.6–2.8 points on Swiss German and costs 0.3 points on Standard German (FLEURS) [A]. So one German model can serve
  Swiss, Austrian, Bavarian and German guests.
- No audio model labels Swiss German. Which wrong labels Whisper gives Swiss speech was not measured by this role; the
  "robust" note (`research-robust.md`) reports from its own local probe that German was the top guess for only 7 of 15
  Swiss German clips cut to 1 s, with confident errors such as `pl` 0.93 and `nl` 0.94. Measure the confusions on the
  Swiss clips the eval role already fetched (SPC-R Bern, the CSS challenge's Basel, Bern, Valais and central Swiss
  messages), then decide which labels to merge into the German family, by duration bucket.
- On text, GlotLID v4 separates Swiss German from Standard German: 6/6 typed Swiss German lines and 4/4 Standard German
  lines were right in our smoke test [M] (19 sentences written by us, not checked by a native speaker).

Design that follows (judgement [E]):
1. **German family → always Swiss Standard German.** Every German speaker in a Basel hotel gets correct, polite Swiss
   spelling (ss for ß), so mixing up Swiss and Austrian costs nothing. Only the optional greeting ("Grüezi") depends on
   the Swiss flag, and only at high confidence.
2. **Swiss flag, cheapest first:** (a) GlotLID on typed text, and on the transcript in the rare case Whisper keeps a
   dialect word ("Grüezi", "Merci vilmal", "Hoi"); whether it does is not measured, and the "swiss" note
   (`research-swiss.md`) expects it mostly will not; (b) a small logistic regression on Whisper's 100 language probabilities,
   trained on Swiss German clips (ASGDTS, MIT; SPC-R, CC BY 4.0) against FLEURS German (CC BY 4.0): no speaker
   embedding involved, which suits the privacy rule; (c) only if needed, the same on ECAPA embeddings, computed and
   discarded in RAM, because those embeddings also identify speakers.
3. **Reliability levers for language ID:** a closed candidate list (the hotel's guest languages, the same list for
   everyone: never the booking's language before verification); two independent models must agree; a confidence
   threshold below which Hemy asks once ("Deutsch, English, français, italiano?") instead of guessing; session
   hysteresis (switch language only on strong evidence); the detected language always visible with a one-tap override;
   VAD gating so silence never reaches Whisper.
4. **Swiss French, Ticino Italian, Austrian and Bavarian German, accented English:** no published language-ID numbers
   for these varieties with these models were found (gap). They should map to their parent language; measure them. The
   SpeechBrain card itself warns about foreign accents [V].
5. **Romansh:** only Omnilingual ASR (Apache-2.0, 6.55 GB) recognises the speech; GlotLID has `roh_Latn` for text. Not
   worth it for the demo: offer the four-language picker.

## 4. Measured today on this laptop

| What | Command | Result |
|---|---|---|
| Local Whisper turbo file is the upstream file | `sha256sum ~/.local/share/voxtype/models/ggml-large-v3-turbo.bin` vs HF API LFS hash of `ggerganov/whisper.cpp` | `1fc70f77…e2bc69` = upstream, 1,624,555,275 bytes [M] |
| GlotLID files | `src/tools/voice/check_model_licences.py --local` | `model_v4.ftz` (101,204,412 B) and `model_v4_small.ftz` (35,345,340 B) match their HF LFS hashes [M] |
| GlotLID v4 on 19 hotel sentences | `python -I src/tools/voice/glotlid_smoke.py ~/models/hemy-voice/glotlid/model_v4.ftz` (venv with `fasttext-turbo`) | open set 17/19 (misses: "Bonjour" → Picard, "Ciao" → Kikuyu), closed set **19/19**, reply family 19/19, 5.9 ms for 38 predictions on one thread [M] |
| GlotLID v4 small, same test | same with `model_v4_small.ftz` | open 13/19, closed 16/19 (2 Swiss German lines → `deu`, the Romansh line → `ita`), 2.5 ms [M] |
| Licences and gating of the repositories in the tables | `.venv/bin/python -I src/tools/voice/check_model_licences.py` | every licence matches this note; exit 0 [M] |
| Memory | `free -m` at 18:28 | 31.4 GB total, 9.4 GB available with Apertus and the other roles running [M]. The recommended speech models need roughly 2–3 GB of RAM together [E]; torch (for SpeechBrain or Pocket TTS) adds about 1 GB more [E]. |
| Download speed from Hugging Face | file growth over 20 s; `curl -w %{speed_download}` | uneven between 18:10 and 18:16: 82 KiB/s on one file, about 0.5 MB/s on a second, 2.3 MB/s on a third [M]. Prefer the files already on disk; start big downloads early and resume with `curl -C -`. |

## 5. Licence traps found

- **Relabelled non-commercial weights.** `jayr23/…-ct2` and `nebi/…-ct2-int8` are tagged Apache-2.0 but come from
  Flurin17's CC BY-NC 4.0 model or data; `onnx-community/…-ONNX` has no licence and the same base; gcoli's own GGUF
  variants (`whisper-large-v3-swiss-german-gguf-q4_0`, `-f16`) are "swissdial-cc-by-nc-4.0-no-reidentification", unlike
  gcoli's two MIT repositories. Check `base_model` and `datasets`, not only the licence tag.
- **Research exception.** Flix-AI's Apache-2.0 models learned 1,164 of 1,367 hours from SRF, YouTube and PlaySuisse
  "under the Swiss text and data mining research exception (Art. 24d URG)". Commercial adoption is a legal question;
  avoid.
- **SPC licence wording differs by source**: MIT on the FHNW i4ds page [V]; "CC BY 4.0" in the Flix-AI card and on
  `i4ds/spc_r` [V]. Both are permissive; credit FHNW/i4ds either way.
- **Non-commercial or closed terms**: MMS-LID and MMS-1B (CC BY-NC 4.0), NLLB fastText LID (CC BY-NC 4.0), AmberNet (NGC
  Terms of Use), STT4SG-350 and SDS-200 (research-only, no redistribution; commercial on request) [V].
- **Share-alike and GPL**: fastText lid.176 (CC BY-SA 3.0), OpenLID-v2 (GPL-3.0), Piper engine `piper-tts` 1.9.0
  (GPL-3.0-or-later) and espeak-ng (GPL-3.0), which every Piper voice needs for phonemes even through sherpa-onnx 2.x [V].
  Run Piper as a separate, unmodified program and disclose it, or use Pocket TTS, which has no GPL dependency.
- **Piper voices were retrained in late 2026**: a copy downloaded before the retrain "does not qualify" for the
  commercial list even with the same file name [V]; the repository changed again today. Pin the revision and keep the
  `MODEL_CARD`.
- **OpenRAIL-M** (Supertonic 3): commercial use allowed, but with use restrictions that must be passed on; not an
  OSI licence.
- **Voices inside Pocket TTS** carry their own licences: Expresso (`cosette`) and EARS (`jean`) are non-commercial;
  `juergen`, `rafael`, `daan` have no documented source [V].
- **Gated downloads** (accept terms on Hugging Face first): Apertus v1.5 (auto), Cohere Transcribe (auto), the
  Pocket TTS repository with voice cloning (auto), i4ds VoxCPM2 Swiss German (manual) [V].
- Voice cloning (Pocket TTS, Chatterbox) must only use a voice with written consent or a CC0 voice; never a guest's voice.

## 6. Notes for the build and eval roles

- **Contamination:** the gcoli models were trained on Bern parliament speech (SPC v2) and Flix-AI on `i4ds/spc_r`; the
  eval set from `fetch_eval_audio.py` uses the `i4ds/spc_r` test split (also Bern parliament). Fine-tune numbers on
  SPC-R may be optimistic. For a fair base-vs-fine-tune comparison use ASGDTS (MIT, 5,750 clips; FHNW Dropbox link
  `https://www.dropbox.com/s/rfmjqkdjox7xstq/clickworker_collection_1.zip?dl=1`, Content-Length 1,603,017,371 bytes [M])
  or the CSS challenge clips.
- **Run language ID with the base model, not the fine-tune.** The MIT fine-tunes were trained with the `de` token only;
  their language scores are untested and may lean to German [E].
- **Order of calls.** `detect_language()` on the base turbo (closed-set choice), then `transcribe(language=…)` with the
  chosen language and model. Letting `transcribe()` pick the language itself would decode Swiss German clips in
  whatever open-set language wins (for example `nl`). The German route costs a second encoder pass with the fine-tune:
  include it in the latency numbers [E].
- **GlotLID v4, not v4 small, for the Swiss flag.** The "robust" note picks v4 small as the default; on our 19-sentence
  smoke test v4 small sent 2 of 6 Swiss German lines to `deu` and the Romansh line to `ita`, v4 got all of them right
  (section 4). v4 costs 66 MB more and takes about 0.3 ms per text against 0.13 ms [M].
- **A forced language is not independent evidence.** Forcing Whisper into the wrong language can make it translate
  instead of transcribe (reported by users on the OpenAI forum [U]); so GlotLID agreeing with a forced transcript
  confirms nothing. On transcripts it can only veto: text in another language than the one forced points to a wrong
  choice. Its real job is typed text.
- **Silence and noise**: "Whisper can hallucinate or omit text, particularly with noise, silence, overlapping speakers,
  uncommon dialects" (gcoli card) [V]. Gate with VAD, drop segments with high `no_speech_prob`, and keep a short list
  of known subtitle phrases to discard [E].
- **Report per variety and per speech length** (bench.py already crops 1, 2, 3, 5 s): closed-set accuracy, the share of
  turns where both models agree, the accuracy when they agree, and how often Hemy would ask instead of guess.
- **Disclosure (rule 6)**: list every runtime model above with repository, revision and role, plus the development-only
  ones (for example the GPT-4o correction behind the SPC-R transcripts is part of a dataset, not of Hemy).
- The licence check and the GlotLID smoke test are reproducible: `src/tools/voice/check_model_licences.py`,
  `src/tools/voice/glotlid_smoke.py`. GlotLID needs `fasttext-turbo` (MIT, PyPI 0.1.1), not yet in the shared venv.

## 7. Not verified, gaps

- No CPU or iGPU speed measured here yet for Whisper, ECAPA, Pocket TTS, Piper or Supertonic (bench.py covers Whisper).
- No published language-ID accuracy for Swiss German, Swiss French, Ticino Italian, Austrian or Bavarian speech with
  Whisper, ECAPA or FireRedLID. Whether Whisper turbo's language ID is worse than large-v3's: no source found.
- CTranslate2 ROCm wheels on this Omarchy install (gfx1102/gfx1103 are in the build list).
- Whether `onnxruntime-web` and `@ricky0123/vad-web` run in the temi's WebView 106.
- Pocket TTS German quality and cross-lingual quality of a non-German voice speaking German; Piper speed on this CPU.
- Apertus 88.8 % Zurich German WER and the Piper/Qwen3-TTS speeds come from earlier teams' reports (research digest
  `research/2026-12-02-idea-scan/findings/partials/ws03_digest_voicehealth.txt`), not re-run.

## 8. Sources (opened 4 Dec 2026) and commands

Hugging Face model API records (licence, gating, file sizes, revision): `https://huggingface.co/api/models/<id>?blobs=true`
for every repository named above (raw copies in the research scratchpad; re-run `check_model_licences.py`).
Model cards (`https://huggingface.co/<id>/raw/main/README.md`): gcoli turbo and large-v3 MIT, corealis, Flix-AI full and
paper, Flurin17 turbo, nizarmichaud, SpeechBrain VoxLingua107 ECAPA, cstr Silero LID GGUF, FireRedLID, Qwen3-ASR-1.7B,
parakeet-tdt-0.6b-v3, canary-1b-v2, omniasr-llm-300m-v2, Supertonic 3 (+ LICENSE), Pocket TTS, Kyutai tts-voices,
Kokoro VOICES.md, GlotLID (+ LICENSE), Piper `MODEL_CARD`s and `voices.json`.
Other pages:
- Whisper paper, arXiv 2212.04356, Table 5 and section 3.6 (language ID), section 2.1 (VoxLingua107-tuned detector used to filter the training data); `whisper/tokenizer.py` (language list).
- transcribe.cpp README, `docs/langid.md`, `docs/models/lang-id-voxlingua107-ecapa.md` (github.com/handy-computer/transcribe.cpp); GGUF card `handy-computer/lang-id-voxlingua107-ecapa-gguf`.
- Dolev, Lutz, Aepli, "Does Whisper understand Swiss German?", VarDial 2024, https://arxiv.org/abs/2404.19310
- Apertus 1.5 report, section 5.6 and Table 35 (local copy `research/2026-12-02-idea-scan/data/ws04/web/apertus15_paper.txt`, lines 3373–3454); Apertus v1.5 8B model card, https://huggingface.co/swiss-ai/Apertus-v1.5-8B
- FHNW i4ds datasets (licences of SPC v1/v2, ASGDTS, Gemeinderat Zürich), https://www.cs.technik.fhnw.ch/i4ds-datasets
- SwissNLP datasets (STT4SG-350, SDS-200 terms), https://swissnlp.org/home/activities/datasets/
- VoxLingua107 licence, https://cs.taltech.ee/staff/tanel.alumae/data/voxlingua107/
- NGC AmberNet record, https://api.ngc.nvidia.com/v2/models/nvidia/nemo/langid_ambernet
- Cohere Transcribe card, https://huggingface.co/CohereLabs/cohere-transcribe-03-2026
- fastText language identification, https://fasttext.cc/docs/en/language-identification.html
- Piper commercial use, https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md
- Silero VAD README, tags and v3.1 `hubconf.py` / `lang_dict_95.json`; `models.silero.ai/vad_models/lang_classifier_95.onnx` (404)
- faster-whisper README and `transcribe.py`; whisper.cpp README, `include/whisper.h`, `examples/server/server.cpp`
- sherpa-onnx CHANGELOG and PR #4055; CTranslate2 releases v4.7.0 and v4.9.2, `prepare_build_environment_linux_rocm.sh`
- GitHub API licence fields for faster-whisper, CTranslate2, whisper.cpp, sherpa-onnx, piper1-gpl, rhasspy/piper
  (archived), espeak-ng, MeloTTS, kokoro, kokoro-onnx, lingua-py, fastText, GlotLID, smart-turn, DeepFilterNet, rnnoise,
  speechbrain, FireRedASR2S, Qwen3-ASR, omnilingual-asr, pywhispercpp, pocket-tts; PyPI and npm metadata for the
  packages named in section 2.3 and 2.4.

Re-check commands:
```bash
cd ~/projects/hack-apertus-basel/hemy
.venv/bin/python -I src/tools/voice/check_model_licences.py --local     # licences, gating, sizes, local hashes
curl -s "https://huggingface.co/api/models/gcoli/whisper-large-v3-turbo-swiss-german-mit?blobs=true" | python3 -m json.tool | less
sed -n 3373,3454p ../research/2026-12-02-idea-scan/data/ws04/web/apertus15_paper.txt               # Apertus Table 35
uv venv /tmp/lid && uv pip install --python /tmp/lid/bin/python fasttext-turbo numpy
/tmp/lid/bin/python -I src/tools/voice/glotlid_smoke.py ~/models/hemy-voice/glotlid/model_v4.ftz
```
