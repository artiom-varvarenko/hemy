# Hemy voice: the binding design

Fri 4 Dec 2026, written 20:56–21:07 CET by the voice architect (workflow `hemy-voice-v1`, restarted after the 19:05
usage limit). This file is binding for tonight's voice build and its evaluation. It decides; it does not list options.
Nothing was committed.

**Updated Sat 5 Dec 2026, 01:45–02:30, by the voice fixer** (after the held-out test, the adversarial and real-engine
reviews, and the captain's ruling of 00:10). Where the text below and this list differ, this list wins:

1. **Gate P_ACT 0.90** (was 0.70): A1 failed at 0.70 on held-out audio; 8.4's pre-registered fallback applies
   (EVAL.md, changes; 4.10).
2. **Apertus judge off by default** (`HEMY_VOICE_JUDGE=0`): it failed A5. Spoken requests are read by the patterns
   only (4.6).
3. **Short later turns get the chip:** under 2 s at p ≥ 0.90 in another of the four → `offer`, never a switch (4.4).
4. **Spoken answers (captain's ruling of 00:10):** guests may answer the lost-key questions, the room number and the
   open question by voice. This overrules 6.2's "no microphone on lost-key screens". What Hemy says aloud and what it
   never says aloud: 6.5.
5. **Privacy fix:** `voice.js` and the lab accept only a same-origin `base` path (a crafted `?base=//host` could post
   a guest's audio to another host); the lab page sets `connect-src 'self'` (7, P11).
6. **Licences:** PyAV's and soundfile's bundled LGPL libraries listed, Piper's own licence position stated, the
   Whisper MIT text stored next to the model (3.1, 3.4).
7. **Integration:** `docs/voice/INTEGRATION.md` is the integrator's and the night pass's page (routes, fields,
   voice.js, kiosk behaviour).

- **Inputs:** `research-models.md`, `research-swiss.md`, `research-robust.md`, `bench.md` (measured 18:00–20:21), and
  a replay of the rule in section 4 over the benchmark's stored results (`src/tools/voice/rule_replay.py`, written
  for this design).
- **Precedence:** where this file and a research note disagree, this file wins. On shared interfaces,
  `docs/CONTRACT.md` wins and the voice architect fixes this file.
- **Marks:**
  - **[M]** measured on this laptop tonight; the file is named.
  - **[R]** replayed from stored measurements with the rule of section 4. These numbers are in-sample, because the
    thresholds were chosen on the same clips.
  - **[A]** a number from a model card or paper.
  - **[E]** an estimate that the eval must measure.

## 0. Decisions

1. **Hemy decides the reply language, not the dialect.** The reply languages are Deutsch, English, Français and
   Italiano.
   - Swiss German, Austrian, Bavarian, Alsatian and Luxembourgish speech get Deutsch.
   - Swiss French gets Français, and Ticino Italian gets Italiano.
   - Any other language gets "I heard X" and the four buttons.
   - Every German reply is written in Swiss Standard German (ss, never ß). A mix-up between Swiss and German German
     therefore costs nothing.
2. **One model listens: Whisper large-v3-turbo (MIT), the base model, for every language.** One encoder pass per turn
   gives all 100 language probabilities, then the transcript.
   - P0 engine: the CPU, int8, through faster-whisper 1.2.1.
   - P1 engine: the Radeon 780M iGPU through whisper.cpp v1.9.6 on Vulkan. It becomes the default only if it beats
     the CPU (section 8, A4).
3. **Rule v1** (section 4):
   - Hemy acts on Whisper's open-set top label only with at least 2.0 s of speech after VAD and p ≥ 0.90 (0.70
     until 5 Dec 01:45; the held-out test failed it, 8.4). Ukrainian and Russian need 3.0 s or p ≥ 0.90.
   - To leave a language that voice chose, Hemy needs p ≥ 0.90 (with P_ACT at 0.90, every confident turn is strong).
   - A later turn under 2 s heard at p ≥ 0.90 as another of the four gets the "Continue in X?" chip only.
   - A tapped or spoken choice locks the language.
   - Otherwise Hemy keeps the language. At the start of a session it asks instead, with two big buttons in Whisper's
     order; Dutch, Nordic, Afrikaans, Luxembourgish and Yiddish labels count for Deutsch.
   - Hemy never renormalises over the four hotel languages.
4. **Spoken requests override everything and lock the choice:** "English please", "auf Deutsch", "en français",
   "in italiano". A sentence that only mentions a language goes to Apertus as a one-letter label call **only with
   `HEMY_VOICE_JUDGE=1`; off by default since 5 Dec 01:45**, because the judge failed A5 (EVAL.md).
5. **Apertus writes every reply** through the porter's grounded `/api/assistant/ask`. The voice layer turns ß into ss
   in German replies.
6. **TTS: four Piper voices that share one base voice** (hifi_tts_92, reader Cori Samuel), so the hotel has one voice
   family:
   - `de_DE-kerstin-medium` (CC0);
   - `fr_FR-siwis-medium` (CC BY 4.0);
   - `it_IT-paola-medium` (CC0);
   - `en_GB-cori-medium` (CC BY 4.0).
   The Piper engine (GPL-3.0-or-later, with espeak-ng) runs unmodified in its own process and its own venv. Hemy's
   code only talks HTTP to it.
7. **The models live in a separate voice process on 127.0.0.1:8010.** The main server only forwards `/api/voice/*`
   to it through a thin router (`hemy/voice_api.py`, no models) that the integrator includes in `api.py`. Its
   `api_guard` already exempts `/api/voice/` from the JSON-only rule and keeps the origin rule (CONTRACT §8,
   `api.py` lines 266–267). This keeps the models out of the main server and isolates crashes.
8. **Not built tonight** (reasons in section 3.3):
   - the Swiss German fine-tune at runtime;
   - a second acoustic language model;
   - learned score fusion;
   - an acoustic "Swiss" flag;
   - Apertus audio input;
   - denoising and target-speaker extraction;
   - browser speech APIs and temi's own speech recognition.
9. **Privacy** (section 7):
   - Audio stays in RAM, never on disk and never in logs.
   - No voiceprint and no comparison of speakers.
   - The voice process cannot see bookings.
   - Session state holds only the language, and it is wiped at the end of the session.
10. **Proof** (section 8): a held-out test on clips that set no threshold. The headline is the number of wrong language
    decisions per decided turn, per speech length, with Wilson intervals. The test also reports the ask rate, unwanted
    switches and latency.

## 1. Pitch version (short)

- **Hemy hears which language a guest speaks, dialect or not, and answers in it.**
  - Swiss German, Austrian or Bavarian: Hemy answers in German, written the Swiss way.
  - Français, Italiano and English work the same way.
  - Any other language: Hemy says "I heard Español" and shows four buttons.
- **It never guesses.** Hemy changes language only after 2 seconds of speech at 90 % confidence or more. Below that it
  asks with two big buttons.
  - One second is not enough for any open model: wrong answers came with 97 % confidence (Swiss German heard as
    Dutch) [M].
- **Measured on our development set** (Whisper on the laptop; 74 Swiss German recordings from 10 cantons, 28 Swiss
  German parliament and voice-message clips, and 13 languages from FLEURS):
  - At 2 s, 209 first turns were decided and none was wrong (95 % upper bound 1.8 %).
  - On Swiss German, 58 of 73 turns were decided. The other 15 were asked, and the right language was on one of the
    two buttons every time [R].
  - **Held-out test** (EVAL.md, `voice.json` `claims`; the only numbers for the pitch): at 2 s, 127 of 184 first
    turns decided by voice, 0 wrong (95 % upper bound 2.9 %), the other 57 asked; from 2 s, all lengths, 0 wrong of
    545; Swiss German, 63 new speakers from 11 regions: 78 of 114 answered in German at 2 s, 0 wrong. Clean read and
    parliament speech; under lobby babble the pitch says "quiet lobby" only.
- **Offline and open.** Silero VAD (MIT) and Whisper (MIT) listen, Apertus writes the answer, and Piper voices (CC0 or
  CC BY) speak it, as one voice family in four languages.
- **Private by design.** The guest taps to talk. The audio stays in memory and is dropped after the turn. There is no
  voiceprint, and the voice part never sees a booking.

## 2. Pipeline

| # | Stage | What happens | Component | Runs on | Time per turn |
|---|---|---|---|---|---|
| 1 | Capture | Tap-to-talk. Chrome `echoCancellation` and `autoGainControl` are on, `noiseSuppression` is off (A/B in the live block T-G). 16 kHz mono. The turn ends after 0.8 s of quiet, or at 10 s. The mic is closed while Hemy speaks | `src/web/shared/voice.js` | robot or laptop browser | – |
| 2 | Upload | WAV PCM16 16 kHz, multipart, at most 512 KB. Path: browser → main :8000 `/api/voice/*` → proxy → voice :8010 | voice.js, `voice_api.py` | RAM only | < 0.05 s [E] |
| 3 | VAD | Silero v6.3, with exactly the bench settings: threshold 0.5, minimum speech 250 ms, minimum silence 100 ms, padding 30 ms. The speech parts are joined and `speech_s` is measured. Under 0.30 s: "no speech", and Whisper is not called | onnxruntime | CPU | about 5 ms per second of audio [M bench 3.6] |
| 4 | Acoustic language ID | log-Mel features zero-padded to 30 s, one encoder pass, one language step: all 100 probabilities | Whisper large-v3-turbo | CPU int8 (P0) or iGPU (P1) | CPU: medians of 3.4–4.5 s at load 9–16, best 2.3 s. iGPU: median 0.99 s, p90 1.28 s [M bench 3.6] |
| 5 | Provisional decision | Rule v1 on (top, p, speech_s, session state) | `src/hemy/voice/decide.py` | CPU | < 1 ms |
| 6 | Speech-to-text | Decode in the decided language (4.5): beam 5, no timestamps, no previous text. The CPU reuses the encoder output of stage 4. Sanity gate G2 | Whisper | same | CPU: +0.47–0.75 s. iGPU: second pass; language plus text 2.6–2.9 s [M bench 3.6] |
| 7 | Text checks | Hallucination phrases, explicit-request patterns, Swiss words; in P1 a GlotLID veto | `decide.py`, GlotLID v4 | CPU | < 10 ms (GlotLID: 5.9 ms for 38 predictions [M research-models 4]) |
| 8 | Apertus judge (rare) | Only when a language name appears without a request pattern (4.6) | Apertus 8B, one-letter label call | RX 7700S | about 0.3–1 s [E]; 4 s timeout |
| 9 | Final decision | Precedence: explicit request, then lock, then rule v1. The session state is updated | `decide.py` | | |
| 10 | Reply | The transcript goes to `/api/assistant/ask` in `reply_lang`. The porter answers through Apertus, grounded in `info.yaml`, with its own language check and a canned fallback. German: ß → ss | voice process → main server | RX 7700S | 1.5–4 s [E]; porter timeout 12 s |
| 11 | Speech | Reply → the Piper voice of `reply_lang` → WAV at 22.05 kHz | `piper_tts.http_server` | CPU | 0.2–0.6 s [E]; measure in E2 |
| 12 | Playback | Half-duplex: a tap stops playback and opens the mic | voice.js | browser | – |

**Budget.** From the end of speech, the language and the transcript should be on screen in 3–5 s on the CPU, or
2.5–3 s on the iGPU. First audio follows 2–5 s later. The acceptance bar is A4 in section 8.

## 3. Models and licences

### 3.1 Runtime (rule 6: model, version, role)

| Model | Exact version | Licence | Role | Size | Location |
|---|---|---|---|---|---|
| Whisper large-v3-turbo (OpenAI), CTranslate2 conversion | `dropbox-dash/faster-whisper-large-v3-turbo` @`0a363e91` (`model.bin` SHA-256 `e76620f8…`) | MIT | spoken-language ID and speech-to-text (P0, CPU) | 1.6 GB | `~/models/hemy-voice/faster-whisper-large-v3-turbo/` |
| Whisper large-v3-turbo, ggml | `ggerganov/whisper.cpp` @`5359861c`, `ggml-large-v3-turbo.bin` (SHA-256 `1fc70f77…`) | MIT | the same model on the iGPU (P1) | 1.6 GB | `~/models/hemy-voice/whisper.cpp/` |
| Silero VAD v6.3 | `snakers4/silero-vad` @`63d4a2a7`, `silero_vad.onnx` | MIT | voice activity: trims and measures speech | 2.2 MB | `~/models/hemy-voice/silero-vad-v6.3/` |
| Apertus v1.5 8B | `swiss-ai/Apertus-v1.5-8B`; local `Colby/apertus-v1.5-8b-text-Q4_K_M-GGUF` | Apache-2.0 | core task: the reply (through the porter); the language-request judge only with `HEMY_VOICE_JUDGE=1` (off by default) | 5.06 GB | llama-server, 127.0.0.1:18080 (RX 7700S) |
| GlotLID v4 (P1) | `cis-lmu/glotlid` @`e9592e0a`, `model_v4.ftz` | Apache-2.0 plus notices | text language ID: transcript veto, typed text, Swiss words | 101 MB | `~/models/hemy-voice/glotlid/` |
| Piper voices | `rhasspy/piper-voices` @`0e65c26a` | see the list below | text-to-speech | 63.2 MB each | `~/models/hemy-voice/piper/` |

The four Piper voices, each `.onnx` file 63,221,984 bytes. All four are fine-tuned from the hifi_tts_92 base, whose
dataset is Hi-Fi TTS, CC BY 4.0, and all four are on Piper's `COMMERCIAL_USE.md` list in the hifi_tts_92 group.

| Voice | `.onnx` SHA-256 | Dataset licence |
|---|---|---|
| `de_DE-kerstin-medium` | `c56d7047…` | CC0 |
| `fr_FR-siwis-medium` | `b1d946fd…` | CC BY 4.0 |
| `it_IT-paola-medium` | `f9b8658a…` | CC0 |
| `en_GB-cori-medium` | `2e0a55e1…` | CC BY 4.0 |

**Packages:**

| Package | Licence | Notes |
|---|---|---|
| faster-whisper 1.2.1 | MIT | |
| CTranslate2 4.9.2 | MIT | |
| onnxruntime 1.32.0 | MIT | |
| numpy | BSD-3-Clause | |
| soundfile 0.14.0 | BSD-3-Clause | Bench and eval only (the service never imports it). Its wheel bundles libsndfile (LGPL-2.1), dynamically linked |
| av (PyAV) 19.0.2 | BSD-3-Clause | Pulled in by faster-whisper (`faster_whisper.audio` imports it). Its wheel bundles FFmpeg libraries (LGPL-2.1+), gnutls (LGPL-2.1+) and gmp (LGPL-3.0+ or GPL-2.0+), dynamically linked. Hemy never calls it on guest audio (WAV is parsed from bytes) |
| python-multipart 0.0.34 | Apache-2.0 | New: FastAPI needs it for multipart uploads |
| fasttext-turbo 0.1.1 | MIT | New, P1 |
| whisper.cpp v1.9.6 | MIT | P1 |
| `piper-tts[http]` 1.9.0 | GPL-3.0-or-later | Bundles espeak-ng (GPL-3.0); Flask (BSD-3-Clause) comes with the HTTP extra. Separate venv `~/models/hemy-voice/piper-venv`, separate process, never imported by Hemy code |

### 3.2 Development and evaluation only

- **Test audio:**
  - FLEURS (`google/fleurs` @`70bb2e84`, CC-BY-4.0);
  - ASGDTS v1 (FHNW i4ds, MIT);
  - SPC_R (`i4ds/spc_r` @`3904c565`, CC-BY-4.0);
  - the CSS challenge clips (`HackApertus/basel-css` @`e1cdcaea`, Apache-2.0).
- The audio stays out of the repo (`.gitignore`). Only fetch scripts and numbers are shipped.
- The code was written with Claude Code (Opus 5.5). The report lists it under development models (rule 2 allows it, and
  rule 6 requires the listing).

### 3.3 Not used, and why

| Candidate | Decision | Reason |
|---|---|---|
| `gcoli/whisper-large-v3-turbo-swiss-german-mit` @`540fb2e` (MIT, clean data chain) | Not at runtime tonight. P2: offline WER A/B on held-out ASGDTS. It is the first upgrade to propose to Helbling | The base model must stay for language ID, because the fine-tune was trained with the `de` token only. So the fine-tune would be a second 1.6 GB model, plus a second encoder pass on every German turn (+2.3–4.5 s on the CPU [M]). Only 2.2–2.7 GB of RAM was available at 20:38–20:56. Its gain is 2.6–2.8 WER points on read speech [A], not measured here |
| SpeechBrain VoxLingua107 ECAPA (also the GGUF) | No | It has no Swiss German class and shares lineage with Whisper's language labels. The plain gate already made 0 wrong decisions from 2 s [R] |
| Learned score fusion (logistic regression over acoustic, text and judge signals) | No | The dev set is small and in-sample, and the signals are correlated: the transcript's language follows Whisper's language token. A learned layer would add an unmeasured failure surface. Revisit with the held-out data |
| Acoustic "Swiss" flag (p(de) or a classifier on Whisper's probabilities) | No | It separates poorly. At 3 s, FLEURS `de_de` (10 clips) has p(de) ≥ 0.95 with 1 below 0.98, while 30 of 64 ASGDTS crops and 17 of 28 SPC_R/CSS crops are below 0.98 [R]. It would also learn the recording channel (FLEURS against crowd recordings). The flag is lexical only (4.8) |
| Apertus as judge of the spoken language on transcripts | No | Circular: a transcript forced into language X reads as X. Apertus judges only spoken requests (4.6) |
| Apertus audio input | No | The local GGUF is text-only. Report Table 35: FLEURS de WER 16.2 % against 8.3 % for Qwen2.5-Omni [A]. Zurich German: 88.8 % against 30.9 % for Whisper turbo (an earlier team) [A, unverified] |
| Closed set over de, fr, it, en | No | At 2 s it put 48 of 90 clips in nine other languages into one of the four at p ≥ 0.8 [M bench 3.4] |
| Pocket TTS | No | Needs torch, which is not installed and would compete for tonight's scarce RAM. The clean voices are English or French speakers |
| Supertonic 3 | No | OpenRAIL-M |
| XTTS-v2, MMS-TTS | No | Non-commercial |
| Kokoro, MeloTTS | No | No German or no Italian |
| MMS-LID, NLLB fastText LID | No | CC-BY-NC |
| fastText lid.176 | No | CC-BY-SA |
| OpenLID | No | GPL |
| Flurin17 models and their relabelled copies | No | NC |
| Flix-AI | No | Research-exception data |
| Denoisers (RNNoise, DeepFilterNet) | No | Enhancement often hurts ASR (research-robust 2.6) |
| Beamforming | No | Not possible in a WebView |
| Target-speaker extraction | No | It needs a voiceprint, which the privacy rule forbids |
| Browser `speechSynthesis` and `SpeechRecognition` | No | Closed cloud services on many devices |
| temi SDK speech recognition | No | Closed; the provider is undocumented |

### 3.4 Licence flags and credits

- **GPL:**
  - The Piper engine and espeak-ng run as an unmodified separate program, in a separate venv, and are disclosed in the
    technical report.
  - Any TTS server with the same `/synthesize` JSON can replace them without touching Hemy's code.
- **CC BY credits** (README and report):
  - the SIWIS French Speech Synthesis Database (siwis);
  - the Hi-Fi Multi-Speaker English TTS dataset (NVIDIA; reader 92, Cori Samuel), for the base of all four voices and
    for cori;
  - FLEURS (Google) and SPC_R (FHNW i4ds) for the eval.
- **Notices to keep:** MIT notices for Whisper, Silero and ASGDTS; Apache-2.0 for Apertus and GlotLID, plus GlotLID's
  notices.
- **LGPL, flagged:** the native libraries inside the PyAV and soundfile wheels (3.1, packages). They are dynamically
  linked, unmodified, installed from PyPI and not shipped in the repo; LGPL allows that next to Apache-2.0 code.
- **Piper voices have no licence of their own.** Piper's `COMMERCIAL_USE.md` says the Piper project grants no license
  over voice models; whether a trained voice is a derivative work of its data is unsettled. The voices' rights come
  from their training chain only: hifi_tts_92 (Hi-Fi TTS, CC BY 4.0) plus each voice's own dataset (CC0 or CC BY 4.0,
  table in 3.1). The repo card of `rhasspy/piper-voices` says MIT, but that covers the repository, not a grant over
  the models. Helbling should see this before adopting the voices; replacing them needs no code change (5.4).
- **Whisper's MIT text** is stored next to the model as `LICENSE.openai-whisper` (`fetch_models.sh`, pinned
  SHA-256 `b5d65a59…`); the CTranslate2 conversion's README says `license: mit`.
- **Nothing NC, share-alike or research-only** is in the runtime or the repo.
- **Before submitting,** re-run `check_model_licences.py` (section 12), and keep each voice's `MODEL_CARD` next to the
  voice.

## 4. Decision rule v1

### 4.1 Terms

- **`speech_s`:** seconds of speech in the turn, after Silero VAD with the bench settings (section 2, stage 3).
  - Compute it with the code of `SileroVAD` in `src/tools/voice/bench.py`. Do not use faster-whisper's default VAD
    options, which pad by 400 ms.
  - With 400 ms padding, a "1 s" window held only 0.6–0.7 s of speech [M bench 6].
- **`top`, `p`:** Whisper's top label over its 100 languages, and its probability (open set, raw).
- **`SUPPORTED`** = de, fr, it, en.
- **`DRIFT`** = nl, af, no, nn, da, sv, lb, yi. These are the labels short Swiss German drifts to [M bench 3.3]. They
  only order the buttons; a confident `lb` maps to de.
- **`confident(top, p, s)`** = `s ≥ 2.0 and p ≥ P_ACT and not (top in {uk, ru} and s < 3.0 and p < 0.90)`, with
  P_ACT = 0.90 since 5 Dec 01:45 (0.70 before; 4.10).

### 4.2 Gates

| Gate | Test | If it fails |
|---|---|---|
| G0 audio | WAV PCM16, mono, 16 kHz, at most 12 s (the client caps at 10 s), body at most 512 KB | 400 `bad_audio` or 413 `too_long` |
| G1 speech | `speech_s` < 0.30 | `reason: "no_speech"`. Whisper is not called |
| G2 decoding sanity (after stage 6) | `no_speech_prob` > 0.6 and `avg_logprob` < −1.0; or a gzip compression ratio > 2.4; or a known subtitle hallucination. Seed list: "Untertitel der Amara.org-Community", "Untertitel im Auftrag des ZDF", "Vielen Dank fürs Zuschauen", "Thanks for watching", "Thank you for watching", "Sous-titres réalisés par la communauté d'Amara.org", "Sottotitoli creati dalla comunità Amara.org" | `reason: "not_understood"`, transcript "", no change of language |
| G3 content | The transcript is one word, only digits, or only words shared across the four languages: hallo, hello, hi, ciao, salut, salü, merci, ok, okay, sorry, pardon, ja, yes, oui, sì, si, no, nein, non, danke, bye, tschüss. A language-specific greeting counts as content (Grüezi, Guten Abend, Bonsoir, Buonasera, Good evening) | The turn counts as not confident: it never changes the language. "Merci" from a Swiss German speaker stays German |

The signal-to-noise ratio is computed and logged (speech frames against non-speech frames) but does not gate in v1.
Its gate is set from the T-F (noise) and T-G (live) data.

### 4.3 Session state

The voice process keeps the state in RAM, one record per random session id:

```text
lang:    None | de | fr | it | en
source:  None | auto | voice | tap | explicit      # locked = source in (tap, explicit)
pending: None | <lang>                             # one confident but not strong turn in another language
turns:   int,  seen: monotonic time
```

- **Limits:** TTL 10 minutes idle, wiped by `POST /api/voice/end`, at most 32 sessions (the oldest is dropped).
- **Never stored:** no audio, no text, no probabilities, no link to a room, booking, `cid` or `sid`.

The kiosk sends `ui_lang` and `ui_source` with every turn:

| `ui_source` | Meaning | Effect on the state |
|---|---|---|
| `tap` | The guest tapped `ui_lang` | `lang = ui_lang`, `source = tap` (locks) |
| `auto` | The kiosk went on in `ui_lang` after an ask timed out | If `lang` is None: `lang = ui_lang`, `source = auto` |
| `default` | The screen's start language | None. The default screen language is never taken as the guest's language |

### 4.4 The rule

`src/tools/voice/rule_replay.py` holds the reference functions `confident`, `suggestions`, `first_turn` and
`settled_turn`. The builder moves them into `src/hemy/voice/decide.py`, and `rule_replay.py` then imports them from
there.

```python
def decide(turn, st, ui_lang, ui_source):
    # turn: speech_s, top, p, probs (all 100), transcript (after stage 6), garbage (G2), content_free (G3).
    # Stage 5 runs the same rule on the acoustic fields only, to pick the decoding language (4.5); this is stage 9.
    apply_ui(st, ui_lang, ui_source)                   # 4.3: 'tap' locks ui_lang, 'auto' fills an empty session
    if turn.speech_s < 0.30:
        return stay(st, reason="no_speech") if st.lang else ask(st, buttons=four(first=ui_lang), reason="no_speech")
    req = explicit_request(turn.transcript)            # 4.6: pattern, or Apertus on a bare language name
    if req:
        return switch(st, req, source="explicit", reason="explicit")          # locks
    if turn.garbage:
        return (stay(st, reason="not_understood") if st.lang
                else ask(st, buttons=four(first=ui_lang), reason="not_understood"))
    conf = confident(turn.top, turn.p, turn.speech_s) and not turn.content_free
    rl = turn.top if turn.top in SUPPORTED else ("de" if turn.top == "lb" else None)
    if st.lang is None:                                # first language of this guest session
        if conf and rl:
            return switch(st, rl, source="voice", reason="confident")
        if conf:
            return ask(st, buttons=four(first=ui_lang), heard=turn.top, reason="unsupported")
        if turn.top in ("uk", "ru") and turn.p >= 0.70 and turn.speech_s >= 2.0:
            return ask(st, buttons=four(first=ui_lang), reason="slavic_pair")  # English line only, no "heard" (4.7)
        why = "short" if turn.speech_s < 2.0 else "unsure"
        return ask(st, buttons=suggestions(turn.probs)[:2], reason=why)      # Deutsch first for DRIFT labels
    if not conf or rl == st.lang:
        st.pending = None
        # 5 Dec: a short turn (0.3-2 s) at p >= 0.90 in another of the four gets the chip, never a switch
        short = not conf and not turn.content_free and rl and rl != st.lang and turn.p >= 0.90 and turn.speech_s < 2.0
        return stay(st, offer=rl if short else None, reason="confident" if conf else "unsure")
    if rl is None:                                     # e.g. Spanish in a German session
        return ask(st, buttons=four(first=st.lang), heard=turn.top, reason="unsupported")   # reply_lang stays
    if st.source in ("tap", "explicit"):
        return stay(st, offer=rl, reason="locked")     # chip "Continue in X?" only
    if st.source == "auto" or turn.p >= 0.90 or st.pending == rl:
        return switch(st, rl, source="voice", reason="confident")
    st.pending = rl
    return stay(st, offer=rl, reason="unsure")
```

- **`reply_lang`:**
  - after `switch`: the new language;
  - after `stay`: `st.lang`;
  - after `ask`: `buttons[0]`, the language the kiosk continues in if nobody taps within 8 s. In a session that
    already has a language, it stays `st.lang`.
- **Buttons:** the first-turn two-button ask always offers two of the four languages. The kiosk keeps a small "more
  languages" button for the other two.

### 4.5 Which language the transcript is decoded in

| Decision | Decoded in |
|---|---|
| `switch` | the new language |
| `stay` | `st.lang` |
| `ask` | `buttons[0]` |
| `ask` with `heard` | the heard language, so the transcript can be shown next to the apology |

- The CPU engine decodes from the encoder output of stage 4, so a turn costs one encoder pass.
- Apertus reads any of the four languages. When the guest taps the other button, the kiosk sends the same transcript
  with the tapped reply language; nothing is decoded again, and no audio is kept for it.

### 4.6 Spoken language requests, and the only language question Apertus answers

**Request patterns** (case-insensitive, matched on the transcript). Language names: `english|englisch|anglais|inglese`,
`german|deutsch|allemand|tedesco`, `french|französisch|franzosisch|français|francais|francese`,
`italian|italienisch|italien|italiano`.

| Pattern | Example |
|---|---|
| The whole turn is at most 4 words: an optional please word + an optional "in/auf/en" + NAME + an optional please word | "Englisch bitte", "in English please", "italiano per favore" |
| "do/can/could you speak NAME" | "Do you speak English?" |
| "sprechen Sie NAME" | "Sprechen Sie Englisch?" |
| "parlez-vous NAME" | "Parlez-vous anglais ?" |
| "parla NAME" | "Parla inglese?" |
| "speak NAME" | "Speak English, please" |
| "can/could we speak/talk/continue/switch (in/to) NAME" | "Can we switch to French?" |
| "können wir (auf) NAME (sprechen/reden/weitermachen)" | "Können wir auf Englisch weitermachen?" |
| "(bitte/lieber) auf NAME" and "auf NAME (bitte/weiter)" | "Lieber auf Deutsch" |
| "en NAME, s'il vous plaît" and "on peut parler NAME" | "On peut parler anglais ?" |
| "possiamo parlare (in) NAME" and "in NAME, per favore" | "Possiamo parlare in inglese?" |
| "switch/change (the language) to NAME" | "Change the language to German" |

- **A match** switches to NAME and locks the language (`source = explicit`, `reason: "explicit"`). This also works on
  short turns, because it reads words, not acoustics.
- **A language name without a request form** ("Gibt es die Speisekarte auf Englisch?") goes to the Apertus judge. It
  is a label call with the settings of CONTRACT §4: `max_tokens` 4, `temperature` 0, `logprobs` with `top_logprobs` 8,
  thinking off, 4 s timeout. The prompt:

  ```text
  System: You decide whether a hotel guest asks to change the language of the conversation. Answer with one letter.
  User:   The guest said (speech-to-text, may contain errors): «{transcript}»
          The conversation is in: {current language name or "not chosen yet"}.
          Does the guest ask Hemy to speak another language?
          A) yes, English  B) yes, Deutsch  C) yes, Français  D) yes, Italiano  E) no
  ```

- **Acceptance:** A–D count only if the letter's probability is at least 0.8; everything else, timeouts and errors
  mean "no request". In `HEMY_MODE=replay` only the patterns run.
- **Off by default since 5 Dec 01:45** (`HEMY_VOICE_JUDGE=0`): on the E4 set the judge caught the one request the
  patterns miss ("Mi può rispondere in inglese?") but switched "Do you have the breakfast menu in German?" to German
  at p 1.0, and accepting only at p ≥ 0.9 did not fix it, so A5 failed with it. Patterns only: 19 of 20 caught,
  0 false switches. A guest whose request is missed still has the language buttons. Turning it back on needs a
  narrower prompt checked on new held-out sentences.
- **Why only this:** Apertus judging which language was spoken from a forced transcript would be circular (3.3).
  Code-switching inside a turn ("Kann ich mit TWINT zahlen, or only with card?") is answered in the turn's main
  language, and the stickiness absorbs single foreign words.

### 4.7 Languages Hemy does not speak

1. On `heard: X`, the kiosk shows X's own name (autonym) and the fixed line in X from 6.4. v1 has no voice outside
   the four, so the line is spoken in English (cori).
2. Then it shows the four language buttons and "Call the night manager".
3. A first turn heard as Ukrainian or Russian with p ≥ 0.70 but below the strict gate (`reason: "slavic_pair"`) gets
   the four buttons and the English line "I speak English, German, French and Italian." without "I heard X": Hemy
   never risks calling a Ukrainian guest Russian.

### 4.8 Reply language, Swiss spelling, dialect flag

- **Swiss spelling:** every German reply gets ß → ss, with no exceptions in Swiss usage (research-swiss 4).
  - Times ("14.30 Uhr") and amounts ("CHF 23.50") come from the porter's code templates.
  - Recommendation to the porter and integrator roles: apply ß → ss to all German output, kiosk strings included.
- **Greeting:** "Grüezi" for every German speaker; it fits everyone in a Basel hotel (research-swiss 4).
- **`dialect: "gsw"` comes only from text evidence:**
  - a Swiss-only word in a German transcript: grüezi, grüessech, grüessi, sali, salü zäme, hoi zäme, merci vielmal,
    uf widerluege, zmorge, zmittag, znacht, natel, parkieren, velo, billett;
  - or, from P1, GlotLID `gsw_Latn` ≥ 0.9.
- Otherwise `dialect` is null. The voice itself never sets it.
  - Whisper writes Swiss German as Standard German, so the flag will fire rarely. Measured (M11): 0 of 148 Swiss
    German whole turns, 0 of 10 FLEURS German; with GlotLID on, the same. The real-engine e2e (5 Dec) got
    `dialect: null` on the Basel and Zurich clips. **So never promise a Swiss greeting or "Swiss German detected"
    from voice**: every German speaker gets the same "Grüezi" and Swiss spelling, which costs nothing.
  - The line "Schweizerdeutsch erkannt – Antwort auf Hochdeutsch" appears only when the flag is set.
- **Pronunciation (P2):** the display text keeps ss. Before synthesis, the TTS step maps a short list of words with a
  long vowel back to ß: Strasse, gross, grösser, Grüsse, Gruss, Fuss, Füsse, Spass, Mass, mässig, Massnahme, heiss,
  weiss. Then espeak does not shorten the vowel.

### 4.9 What rule v1 did on the development data [R]

Command: `.venv/bin/python -I src/tools/voice/rule_replay.py`. The tables use the iGPU `lid_probs` files: 160 clips,
plus ASGDTS with 74 clips and 45 speakers.

**These numbers are in-sample.** The bench chose 2 s and 0.7 by looking at these clips, so section 8's held-out test
is the real proof.

**First turn of a session** (no language yet). Cells read "decided by voice: right / wrong · asked".

| Guests | 1 s | 2 s | 3 s | Whole clip |
|---|---|---|---|---|
| FLEURS en/de/fr/it, 40 clips | 0 / 0 · 40 asked | 40 / 0 · 0 | 40 / 0 · 0 | 40 / 0 · 0 |
| Swiss German, ASGDTS, 10 cantons | 0 / 0 · 74 asked | 58 / 0 · 15 | 56 / 0 · 8 | 72 / 0 · 2 |
| Swiss German, Bern parliament + CSS voice messages, 28 clips | 0 / 0 · 28 asked | 25 / 0 · 3 | 25 / 0 · 3 | 28 / 0 · 0 |
| French, CSS voice messages, 2 clips | 0 / 0 · 2 asked | 1 / 0 · 1 | 2 / 0 · 0 | 2 / 0 · 0 |
| FLEURS, 9 other languages, 90 clips ("heard X") | 0 / 0 · 90 asked | 85 / 0 · 5 | 89 / 0 · 0 | 89 / 0 · 1 |

**Button quality when Hemy asks** (language guests only): first button right / right language on one of the two
buttons.

| Guests | 1 s | 2 s | 3 s |
|---|---|---|---|
| FLEURS en/de/fr/it | 39/40 / 40/40 | – | – |
| ASGDTS | 65/74 / 73/74 | 12/15 / 15/15 | 7/8 / 8/8 |
| Bern parliament + CSS voice messages | 26/28 / 27/28 | 3/3 / 3/3 | 3/3 / 3/3 |

- **Pooled at 2 s:** 209 first turns decided, 0 wrong. Wilson 95 % upper bound: 1.8 %. 24 turns were asked.
- **The Slavic-pair rule** held back the one wrong label at 2 s (Ukrainian heard as Russian at p 0.701; without
  the rule Hemy would have said "I heard Русский"). At 2 s, 4 of the 5 asked turns among the nine other languages
  were Ukrainian or Russian turns held back by this rule; the other 3 had the right label.
- **Basel** (BL, 12 clips, 6 speakers):
  - at 1 s: all 12 asked, with Deutsch first;
  - at 2 s: 8 decided (all German) and 4 asked, 3 of them with Deutsch first.
- **Later turns, guest keeps the session language:** 0 unwanted switches and 0 chips at every length, in every group,
  on the iGPU and on the CPU.
- **Later turns, guest changes to another of the four** (switched / chip / stayed), 0 wrong switches throughout:

  | Guests | 2 s | 3 s |
  |---|---|---|
  | FLEURS | 39 / 1 / 0 | 40 / 0 / 0 |
  | ASGDTS | 43 / 15 / 15 | 52 / 4 / 8 |
  | Bern parliament + CSS voice messages | 14 / 11 / 3 | 21 / 4 / 3 |

- **CPU (faster-whisper int8, 138 clips, top-1 only; the CPU bench did not run ASGDTS):** the same picture. 0 wrong
  decisions from 2 s on: FLEURS hotel languages 38/38, Swiss German parliament and voice messages 17/17, other
  languages 80 of 81 decided at 2 s.

### 4.10 Thresholds: start values and how they may move

| Name | Value | Evidence | May change only like this |
|---|---|---|---|
| MIN_SPEECH_ANY | 0.30 s | G1, research-robust 4.2 | – |
| MIN_SPEECH_ACT | 2.0 s | 1 s unsafe even at p ≥ 0.9; 0 wrong from 2 s [M bench 3.3–3.5] | Up to 3.0 s if A1 fails twice |
| P_ACT | **0.90** (since 5 Dec 01:45; 0.70 before) | Held-out: at 0.70, 3 wrong of 606 from 2 s (A1 failed); at 0.90, 0 of 545 (EVAL.md) | Next step if A1 fails again: MIN_SPEECH_ACT 3.0 s |
| P_STRONG | 0.90 | Dev: 0 wrong at p ≥ 0.9 from 2 s in every set [M bench 3.5] | – |
| SLAVIC_MIN_S | 3.0 s | One FLEURS Ukrainian clip, uk → ru at 2 s: p 0.701 (iGPU, `lid_probs`), 0.71 (iGPU, whisper-cli), 0.839 (CPU) [M] | Extend the pair list if the test confusions show another close pair at ≥ 2 s |
| Short-turn chip | p ≥ P_STRONG and 0.3 ≤ speech < 2.0 s, later turns only | Real e2e 5 Dec: 1.05 s of English at p 0.992 got no chip; held-out 1 s crops: 73 right chips, 0 wrong, 1 chip for a guest who did not change (EVAL.md) | – |
| Ask timeout | 8 s | research-robust 6.1 [E] | Kiosk role |
| Turn cap and end-of-turn silence | 10 s and 0.8 s | research-robust 5.1 [E] | From T-G (live) |

Every change is written into this table with its reason, and `rule_replay.py` and `test_voice.py` change with it.

## 5. API

### 5.1 Processes and ports

| Process | Address | What it holds | Started by |
|---|---|---|---|
| Main server (backend) | 127.0.0.1:8000 (via `adb reverse` for the robot) | No voice model. Includes `hemy.voice_api.router`, which forwards `/api/voice/*` | `src/run.sh` (backend) |
| Voice service | 127.0.0.1:8010 | Whisper (one instance), Silero, GlotLID, rule, session states | `src/tools/voice/run_voice.sh` |
| Piper | 127.0.0.1:8012 | The four voices (loaded on first use) | `src/tools/voice/run_voice.sh` |

`run_voice.sh` does the following:

1. It refuses to start the voice service when `MemAvailable` is below 2,600 MB, and says so.
2. It sets `OMP_WAIT_POLICY=PASSIVE`, never `CT2_USE_MKL`, and 8 threads.
3. It starts both processes with `choom -n 500`: under memory pressure the kernel then kills voice before Apertus or
   the main server.
4. It starts Piper with:
   `~/models/hemy-voice/piper-venv/bin/python -m piper_tts.http_server --data-dir ~/models/hemy-voice/piper -m de_DE-kerstin-medium --host 127.0.0.1 --port 8012`.

The voice service also serves `src/web` at `/static` when `HEMY_VOICE_DEV=1`, so that `/static/voice/` can be tested
on :8010 without the main server.

### 5.2 `POST /api/voice/listen`

Request: `multipart/form-data`.

| Field | Value |
|---|---|
| `audio` | WAV, PCM16, mono, 16 kHz, at most 12 s (`filename=turn.wav`, `type=audio/wav`) |
| `session` | `[A-Za-z0-9_-]{16,64}`, random per guest session (voice.js makes it). Never a `cid`, `sid`, room or booking reference |
| `ui_lang` | `en` \| `de` \| `fr` \| `it`: the language on screen now |
| `ui_source` | optional, `default` \| `tap` \| `auto` (4.3); defaults to `default` |

Response `200`:

```json
{
  "lang": "de", "lang_name": "Deutsch", "confidence": 0.93, "dialect": null,
  "alternatives": [{"lang": "en", "p": 0.03}, {"lang": "nl", "p": 0.01}, {"lang": "fr", "p": 0.004}],
  "decision": "switch", "reply_lang": "de",
  "transcript": "Ich habe meinen Zimmerschlüssel verloren.",
  "ms": {"wav": 2, "vad": 14, "lid": 3410, "asr": 520, "checks": 3, "judge": 0, "total": 3960},
  "speech_ms": 2480, "reason": "confident", "buttons": [], "offer": null, "heard": null,
  "locked": false, "turn": 1, "engine": "cpu"
}
```

| Field | Meaning |
|---|---|
| `lang` | Whisper's top label (ISO 639-1, any of its 100). `null` under 0.3 s of speech |
| `lang_name` | Autonym (6.4); for languages without one in the table, Whisper's English name |
| `confidence` | Raw open-set p of `lang`. Not calibrated: section 8 reports its reliability per p-bin and length |
| `dialect` | `null` or `"gsw"`, only from text evidence (4.8) |
| `alternatives` | The next 3 labels with p (open set), for display and debugging only |
| `decision` | `switch` (`reply_lang` changes now), `stay` (keep the language), `ask` (show `buttons`; with `heard`, also the "I heard X" line) |
| `reply_lang` | `en` \| `de` \| `fr` \| `it`: the language of the next reply and of the UI (4.4) |
| `transcript` | The text in RAM, for the screen and the next request; never stored or logged. "" for `no_speech` and `not_understood` |
| `ms` | Server-side time per stage (`judge` is 0 when Apertus was not asked) |
| `speech_ms` | Speech after VAD |
| `reason` | `confident` \| `short` \| `unsure` \| `slavic_pair` \| `locked` \| `explicit` \| `unsupported` \| `no_speech` \| `not_understood` |
| `buttons` | For `ask`: languages in order (2 on a first turn, 4 with `heard`). The first is the default after 8 s |
| `offer` | `null` or a language: the non-blocking chip "Continue in X?" |
| `heard` | `null` or `{"lang": "es", "lang_name": "Español", "line": "Lo siento, …"}`. `line` is null when 6.4 has none |
| `locked` | The session language was tapped or explicitly requested |
| `turn` | Turn number in this session |
| `engine` | `cpu` \| `igpu` \| `fake` (tests only) |

The response has no other fields: no speaker, gender, age, emotion or embedding. A test enforces this (section 7).

### 5.3 `POST /api/voice/reply`

Request:

```json
{"text": "<transcript>", "lang": "de", "session": "<id>", "context": "lobby"}
```

Response:

```json
{"reply": "...", "lang": "de", "source": "porter" | "fixed" | "fallback", "ms": 2100}
```

- **A spoken language request with nothing else** (the last turn's `reason` was `explicit` and the transcript has at
  most 6 words) gets the fixed confirm line of 6.4. `source` is `fixed`, and Apertus is not called.
- **Otherwise** the voice process posts `{"text", "lang", "room": null, "context": "lobby" | "checkin"}` to
  `{HEMY_API_URL}/api/assistant/ask` (CONTRACT §8; it caps `text` at 500 characters). It never sends a room or a
  `cid`. The porter answers through Apertus, grounded in `info.yaml`, with its language check (`is_lang`) and its
  canned fallback; when Apertus is already busy with another hotel question, the hotel facts answer by code
  (`api.py` `info_gate`). `source` is `porter` in both cases, because the response does not say which one answered.
- **German replies:** ß → ss.
- **Main server unreachable, or no answer within 13 s:** the fixed line "Please ask at the reception" in `lang`
  (`fallback`).
- **Where the kiosk sends a transcript:** this endpoint serves the voice page and lobby questions. In its own flows the
  kiosk sends the transcript where typed questions go today, `/api/assistant/ask`, with `lang` set to `reply_lang`.
  A transcript never goes to a lost-key, check-in search or registration route (6.2).

### 5.4 `POST /api/voice/tts`

- **Request:** `{"text": "...", "lang": "de"}`. `text` is at most 400 characters; `lang` is `en` \| `de` \| `fr` \|
  `it`.
- **Response:** `audio/wav` (PCM16, mono, 22,050 Hz), with `Cache-Control: no-store`.
- **What it does:** it applies the German pronunciation list (4.8, P2), maps `lang` to the voice (3.1), and posts
  `{"text", "voice"}` to Piper's `/synthesize`.
- **Offline:** only the four pinned voice names are ever sent, and they are on disk, so Piper never needs to fetch a
  voice. Piper's own `/download` route and test page are never called, and Piper listens on 127.0.0.1 only.
- **Errors:** 503 `tts_offline` when Piper is down. The kiosk then shows captions only.

### 5.5 `GET /api/voice/health`

```json
{"ok": true, "engine": "cpu", "loaded": true, "busy": false, "mode": "live",
 "models": {"whisper": "large-v3-turbo@0a363e91", "vad": "silero-v6.3", "textlid": "glotlid-v4@e9592e0a" | null,
            "tts": {"de": "de_DE-kerstin-medium", "fr": "fr_FR-siwis-medium", "it": "it_IT-paola-medium",
                    "en": "en_GB-cori-medium"}},
 "tts_ok": true, "mem_available_mb": 2671,
 "rule": {"min_speech_act_s": 2.0, "p_act": 0.9, "p_strong": 0.9, "slavic_min_s": 3.0}}
```

- **Proxy, voice process unreachable:** the proxy answers `{"ok": false, "error": "voice_offline"}` with status 503.
  The kiosk then hides the microphone and works by touch.
- **Replay mode:** with `HEMY_MODE=replay` no model is loaded, and health answers `ok: false, mode: "replay"`.
- **Tests:** they use `HEMY_VOICE_ENGINE=fake`, which returns fixed probability vectors keyed by the test.

### 5.6 `POST /api/voice/end`

`{"session": "<id>"}` → `{"ok": true}`. It wipes that session's state. voice.js calls it at goodbye, at idle timeout
and when the kiosk returns to attract.

### 5.7 Errors, limits, concurrency

| Status | `error` | When |
|---|---|---|
| 400 | `bad_audio` | Not WAV PCM16 mono 16 kHz |
| 400 | `bad_field` | Bad `session`, `ui_lang` or `ui_source` |
| 403 | `cross_origin` | The `Origin` header is not this host: `api_guard` in the main server; the voice service checks it again for direct calls on :8010 |
| 413 | `too_long` | Body over 512 KB, or audio over 12 s |
| 415 | `multipart_only` / `json_only` | `listen` takes only multipart; `reply`, `tts` and `end` take only JSON |
| 429 | `busy` | Another turn holds Whisper for more than 6 s (one turn at a time: one model instance) |
| 503 | `voice_offline` \| `voice_loading` \| `low_memory` \| `tts_offline` | |

- **Error body:** errors follow CONTRACT §8: `{"error": code, "message": text}`.
- **RAM-only uploads:** the router reads the body from `request.stream()` and stops at 512 KB (413); it never parses
  the multipart body and forwards the bytes unchanged. The voice service checks the size again before parsing.
  Starlette 1.10.0's multipart parser spools a part to disk only above 1 MB (`spool_max_size`), so an accepted upload
  never touches a file. A 10 s turn is 320 KB.
- **Timeouts in the router:** `listen` 20 s, `reply` 15 s, `tts` 10 s, `health` and `end` 2 s. On a timeout or a
  refused connection it answers 503 `voice_offline`.

### 5.8 Environment

| Variable | Default | Meaning |
|---|---|---|
| `HEMY_VOICE_URL` | `http://127.0.0.1:8010` | Where the proxy finds the voice service |
| `HEMY_VOICE_ENGINE` | `cpu` | `cpu` \| `igpu` \| `fake`. `igpu` falls back to `cpu` if the worker fails its start-up self-test |
| `HEMY_VOICE_MODELS` | `~/models/hemy-voice` | Model folder |
| `HEMY_VOICE_THREADS` | `8` | CTranslate2 threads |
| `HEMY_VOICE_MIN_MEM_MB` | `2600` | Memory guard at start |
| `HEMY_API_URL` | `http://127.0.0.1:8000` | Main server, for `/reply` |
| `HEMY_PIPER_URL` | `http://127.0.0.1:8012` | Piper HTTP server |
| `LLM_BASE_URL`, `LLM_NAME`, `LLM_API_KEY`, `HEMY_MODE` | as in CONTRACT §3 | Apertus judge; replay turns the voice off |
| `HEMY_VOICE_DEV` | `0` | `1` serves `src/web` at `/static` on :8010 |
| `HEMY_VOICE_PRELOAD` | `0` (`run_voice.sh`: `1`) | `1` loads Whisper in the background at start; `0` loads it during the first turn with speech, which then takes about 13 s longer. Other turns get 503 `voice_loading` while it loads |
| `HEMY_VOICE_REPLY` | `porter` | `/reply` path (5.3): `porter` only; `auto` asks Apertus directly, without hotel facts, only when the main server is unreachable; `apertus` always asks it directly |
| `HEMY_VOICE_TEXTLID` | `0` | `1` turns on the GlotLID v4 transcript check (P1 in section 10) |
| `HEMY_VOICE_JUDGE` | `0` | `1` turns on the Apertus request judge (4.6). Off: it failed A5 |
| `HEMY_VOICE_FFMPEG` | `0` | `1` also accepts non-WAV uploads, decoded through an ffmpeg pipe (standalone testing only; P1 keeps ffmpeg out of the request path) |
| `HEMY_VOICE_FAKE` | empty | JSON of the fake engine's default turn (`HEMY_VOICE_ENGINE=fake`) |
| `ORT_DISABLE_TELEMETRY` | always `1` | Set by `hemy.voice` itself and by `run_voice.sh` (for Piper too): onnxruntime 1.32 otherwise writes `TMPDIR/.ses` and a telemetry queue under `~/.cache/Microsoft/DeveloperTools/.onnxruntime/` and can upload it to Microsoft |
| `HEMY_VOICE_REAL` | unset | Tests only: `1` runs the real-Whisper tests in `test_voice.py` (about 1.4 GiB; skipped below `HEMY_VOICE_MIN_MEM_MB`) |

### 5.9 What the integrator adds to `api.py` (two lines; the voice role never edits it)

```python
from hemy.voice_api import router as voice_router   # thin forwarder to 127.0.0.1:8010, no models, httpx only
app.include_router(voice_router)                    # /api/voice/*: api_guard keeps the origin rule, JSON-only is exempt
```

- `voice_api.py` imports nothing from `hemy` except, optionally, the settings. It needs only FastAPI and httpx, which
  `src/requirements.txt` already has.
- When the voice service is not running, every `/api/voice/*` call answers 503 `voice_offline` and the kiosk stays
  touch-only. The main server starts and runs exactly as before.
- Wave 2 (night pass, `docs/night/WAVE2.md` 2) mounts it in `create_app()` only when `HEMY_VOICE_ANSWERS=on`. Exact
  steps: `docs/voice/INTEGRATION.md`.

## 6. Front end

### 6.1 `src/web/shared/voice.js` (ES2020, Chrome/WebView 106, no dependencies)

```js
import { createVoice } from '/static/shared/voice.js';
const voice = createVoice({
  base: '/api/voice',                 // the proxy on the main server
  uiLang: () => st.lang,              // 'en' | 'de' | 'fr' | 'it'
  uiSource: () => st.langSource,      // 'default' | 'tap' | 'auto'
  maxMs: 10000, silenceMs: 800,
});
voice.supported                       // false without a secure context, getUserMedia or AudioContext
voice.on('level', ({ level, speaking }) => ring.set(level));  // level 0..1, about 30 per second while listening
voice.on('listening', ({ on, why }) => ...);  // on:false with why 'silence' | 'max' | 'stop' | 'cancel' | 'error'
voice.on('result', (res) => ...);             // the /listen JSON of 5.2
voice.on('error', ({ code, message }) => ...);
// codes: insecure_context, no_mic, permission_denied, voice_offline, busy, too_long, bad_audio, network, playback
await voice.start();     // only from a tap: opens the mic, emits listening:on (interrupts speak())
voice.stop();            // ends the turn now and sends it
voice.cancel();          // ends the turn without sending
await voice.speak(text, lang);   // /tts and playback; the mic stays closed; resolves when the audio has ended
voice.end();             // the guest session is over: POST /end, release everything; the next start() gets a new id
```

**Rules for voice.js:**

- **Session id:** `crypto.getRandomValues` (16 bytes, base64url), made at the first `start()` after `end()`.
- **Capture constraints:** `getUserMedia({audio: {channelCount: 1, echoCancellation: true, autoGainControl: true,
  noiseSuppression: false}})`.
- **Capture graph:** `new AudioContext({sampleRate: 16000})` with an AudioWorklet. The worklet module is created from
  a Blob URL inside voice.js, so voice.js stays one file. The fallback is a `ScriptProcessorNode(2048, 1, 1)`. If the
  context will not run at 16 kHz, the worklet resamples linearly to 16 kHz.
- **Level:** RMS per 20 ms frame, mapped from −60 to −10 dBFS onto 0 to 1.
- **End of turn:**
  - the noise floor is the median level of the first 200 ms;
  - speech starts at the floor + 10 dB held for 150 ms;
  - after speech, the turn stops at `silenceMs` below the floor + 6 dB;
  - the turn always stops at `maxMs`;
  - the turn is always sent; the server's VAD decides `no_speech`.
- **Upload:** a 44-byte RIFF header plus Int16 little-endian samples, posted as multipart with `session`, `ui_lang`
  and `ui_source`.
- **The mic is opened per turn and closed after it:** all tracks are stopped after every turn and re-opened on the
  next tap. "I only listen while the ring is lit" is then literally true.
- **Playback:** a second `AudioContext` at the device's own rate, created and resumed inside the first tap, playing
  `decodeAudioData` of the WAV. The fallback is `new Audio(blobURL)`. Half-duplex: `start()` stops playback first.
- **Never used:** `speechSynthesis`, `SpeechRecognition`/`webkitSpeechRecognition`, `MediaRecorder` (webm/opus
  would need decoding on the server), or any CDN.
- **On the robot:**
  - Load `http://localhost:8000/` through `adb reverse tcp:8000 tcp:8000`. A plain LAN IP is not a secure context, so
    `getUserMedia` would be missing.
  - The temi host app must grant `RESOURCE_AUDIO_CAPTURE` and hold `RECORD_AUDIO`.
  - Without that, `supported` is false and the kiosk stays touch-only. Voice is then demonstrated on the laptop.

### 6.2 What the kiosk does with each result (kiosk role)

| Result | Screen | Character (CONTRACT §11) | Speech |
|---|---|---|---|
| `switch` to a new language | `st.lang = reply_lang`, `st.langSource = 'auto'`, `applyLang()` with a 200 ms cross-fade; the transcript «…» | `nod` | The confirm line (6.4), then the flow continues with the transcript |
| `switch` to the same language, or `stay` | The transcript; with `offer`, the chip "Continue in X?" (autonym) for one turn | `nod` → `think` | The reply |
| `ask` (2 buttons) | The question in both languages and two big buttons with autonyms, plus "more languages". A tap sets `st.langSource = 'tap'`. After 8 s without a tap: `buttons[0]`, `st.langSource = 'auto'` | `listen` (head tilt) | None until a tap |
| `ask` with `heard` | `heard.line` in X, the English line, the four buttons, "Call the night manager" | `reassure` | The English line |
| `ask` with `reason: "slavic_pair"` | The English line "I speak English, German, French and Italian.", the four buttons, "Call the night manager"; no "I heard X" | `reassure` | The English line |
| `no_speech` / `not_understood` | The fixed line (6.4); the mic stays tappable | `confused` | None |
| error `voice_offline` / `insecure_context` / `permission_denied` | The mic button is hidden; touch only | – | – |

Binding for every screen:

- **Where the microphone appears** (changed by the captain's ruling of 5 Dec 00:10, see 6.5): on the start screen,
  in Ask Hemy, on the voice page, and, with `HEMY_VOICE_ANSWERS=on`, on the lost-key questions, the room-number
  screen and the open question. It still never appears on the booking search, booking reference and registration
  screens. The original reason stands as a known cost: a bystander can hear a spoken answer or room number, so taps
  stay available on every one of those screens and are never slower than speaking.
- **Character:** it reacts the same way to every answer (CONTRACT §11).
- **Booking language:** the kiosk never sets `st.lang` from a booking or a room before verification. In the lost-key
  flow it never sets it from the booking at all.
- **Session end:** `voice.end()` at goodbye, idle timeout and attract.

### 6.3 Voice page `src/web/voice/` (voice role)

A one-screen page served at `/static/voice/`:

- the language chip, the mic button with the level ring, the transcript line and the reply;
- the decision line, for example "Deutsch · 93 % · 2.5 s · gewechselt";
- the ask buttons and the privacy line.

It uses voice.js, `/listen`, `/reply` and `/tts`, plus `tokens.css`. With `?debug=1` it also shows `alternatives` and
`ms`. It is the demo of the pipeline and the source of the pitch video shots.

### 6.4 Strings

These are starting strings. Native speakers have not reviewed them, and the kiosk role owns the final versions. Swiss
spelling, polite forms.

| Key | English | Deutsch | Français | Italiano |
|---|---|---|---|---|
| listening | I'm listening … | Ich höre zu … | Je vous écoute … | La ascolto … |
| no_speech | I didn't hear anything. Tap the microphone and speak. | Ich habe nichts gehört. Tippen Sie auf das Mikrofon und sprechen Sie. | Je n'ai rien entendu. Touchez le micro et parlez. | Non ho sentito nulla. Tocchi il microfono e parli. |
| not_understood | Sorry, I didn't catch that. Please say it again. | Entschuldigung, das habe ich nicht verstanden. Bitte noch einmal. | Pardon, je n'ai pas compris. Pouvez-vous répéter ? | Mi scusi, non ho capito. Può ripetere? |
| ask_lang | Which language would you like? | Welche Sprache möchten Sie? | Quelle langue souhaitez-vous ? | Quale lingua preferisce? |
| offer | Continue in English? | Auf Deutsch weiter? | Continuer en français ? | Continuare in italiano? |
| confirm | Of course, I'll speak English. | Grüezi! Gerne spreche ich Deutsch mit Ihnen. | Volontiers, je parle français. | Volentieri, parlo italiano. |
| heard | I heard {name}. I speak English, German, French and Italian. | Ich habe {name} gehört. Ich spreche Deutsch, Englisch, Französisch und Italienisch. | J'ai entendu {name}. Je parle français, allemand, anglais et italien. | Ho sentito {name}. Parlo italiano, tedesco, francese e inglese. |
| swiss | – | Schweizerdeutsch erkannt – Antwort auf Hochdeutsch | – | – |
| one_at_a_time | One person at a time, please. | Bitte eine Person nach der anderen. | Une personne à la fois, s'il vous plaît. | Una persona alla volta, per favore. |
| privacy | I only listen while the ring is lit. Your voice is not stored. | Ich höre nur zu, solange der Ring leuchtet. Ihre Stimme wird nicht gespeichert. | J'écoute seulement quand l'anneau est allumé. Votre voix n'est pas enregistrée. | Ascolto solo quando l'anello è acceso. La Sua voce non viene registrata. |
| fallback | Please ask at the reception. | Bitte fragen Sie an der Rezeption. | Veuillez vous adresser à la réception. | Si rivolga alla reception, per favore. |

The `heard.line` texts, shown in X, are taken from Basel's 2025 hotel guests (research-swiss 5) and the bench
languages:

| Code | Autonym | Line |
|---|---|---|
| es | Español | Lo siento, hablo alemán, inglés, francés e italiano. ¿Cuál prefiere? |
| nl | Nederlands | Sorry, ik spreek Duits, Engels, Frans en Italiaans. Welke taal heeft uw voorkeur? |
| pt | Português | Desculpe, falo alemão, inglês, francês e italiano. Qual prefere? |
| tr | Türkçe | Üzgünüm, Almanca, İngilizce, Fransızca ve İtalyanca konuşuyorum. Hangisini tercih edersiniz? |
| pl | Polski | Przepraszam, mówię po niemiecku, angielsku, francusku i włosku. Proszę wybrać język. |
| zh | 中文 | 抱歉，我会说德语、英语、法语和意大利语。请选择一种语言。 |
| ru | Русский | Извините, я говорю по-немецки, по-английски, по-французски и по-итальянски. Пожалуйста, выберите язык. |
| uk | Українська | Вибачте, я розмовляю німецькою, англійською, французькою та італійською. Будь ласка, оберіть мову. |
| ar | العربية | عذرًا، أتحدث الألمانية والإنجليزية والفرنسية والإيطالية. يُرجى اختيار لغة. |
| ja | 日本語 | 申し訳ありません。ドイツ語、英語、フランス語、イタリア語で対応しております。言語をお選びください。 |

The four reply languages' autonyms are Deutsch, English, Français and Italiano. Hemy never shows flags.

### 6.5 Spoken answers, what Hemy says aloud, and which model does what (captain's ruling, 5 Dec 00:10)

The captain ruled that guests answer by voice. The night pass builds it (`docs/night/WAVE2.md`, behind
`HEMY_VOICE_ANSWERS`, default on) in its own files and calls the voice service as it is (`docs/voice/INTEGRATION.md`).

**What the guest may say:**

| Where | What happens to the words | Can the words change the outcome? |
|---|---|---|
| Lost-key question | `/api/voice/listen` (session language locked by `ui_source=tap`) → transcript → `/api/lostkey/{sid}/spoken` → Apertus reads it against the shown options, exactly like a typed answer → a confirm sheet; the guest's "yes" sends the option as a tap | Only as much as a tap: the score moves only on the tap-equivalent `/answer` |
| Room number | `/listen` → transcript → `/api/lostkey/room-heard` (pure code parser, no model) → the digits on a sheet, the guest confirms | No: the guest confirms the digits before anything is sent |
| Open question (`HEMY_OPEN_ANSWERS=shadow`) | `/listen` → transcript into an editable field → Apertus's frozen reader | No: shadow mode, read and stored for staff only |
| Home screen, Ask Hemy | `/listen` → language switch only on `decision: "switch"` → transcript to `/api/assistant/ask` | No (questions, not verification) |

**What Hemy says aloud** (Piper, `/api/voice/tts`):

- Tonight, only on the Language Lab page (`/static/voice/`): its reply to a lobby question, and the fixed lines of 6.4
  (confirm, the English "I heard X" line, the fallback). The kiosk in wave 2 has no spoken output (WAVE2.md 2: no
  `/tts`, no `/reply`); its character animates "talk" while the text is shown.
- When spoken kiosk answers come later: the Wi-Fi name and password are spelled for the voice (`tts.pronounce()`,
  FR-IT.md defect 8), the screen keeps the written form.

**What Hemy never says aloud,** in any build: a guest's name, a room number, anything from a booking, a lost-key
question or its options, what it understood from a spoken answer ("I understood: …" is on screen only), whether a
room exists or is occupied, whether the verification passed, and the guest's own transcript. Reason: everybody in
the lobby hears the speaker; the screen faces one guest.

**Which model does what (for the report's model list, rule 6):**

| Model | Role at runtime |
|---|---|
| Silero VAD v6.3 (MIT) | finds and measures the speech in each turn |
| Whisper large-v3-turbo, CTranslate2 int8 (MIT) | spoken-language ID (one encoder pass) and the transcript: lobby questions, spoken lost-key answers, the room number, the open answer |
| Apertus v1.5 8B (Apache-2.0) | the core task: reads spoken (and typed) lost-key answers against the shown options, writes the replies through the porter, and is the frozen reader of the open answer in shadow mode. The language-request judge is off by default |
| Piper voices kerstin, siwis, paola, cori (CC0 / CC BY 4.0 data; engine GPL-3.0, separate process) | speech output on the Language Lab page |
| GlotLID v4 (Apache-2.0 + notices) | off by default (`HEMY_VOICE_TEXTLID=1`) |
| No model | the room-number parser (`parse_spoken_room`), the request patterns, the decision rule |

## 7. Privacy guarantees and how they are tested

| # | Guarantee | How | Test (`src/tests/test_voice.py` unless marked e2e) |
|---|---|---|---|
| P1 | Audio is processed in RAM and never written to disk | Body cap of 512 KB before parsing (so no multipart spooling); WAV parsed from bytes; numpy arrays into the engine; the iGPU worker gets audio over a pipe; no ffmpeg, no temp file | Run `/listen` with `TMPDIR` set to an empty folder and `SpooledTemporaryFile.rollover` patched to fail: the folder stays empty and nothing rolls over. Manual proof: `strace -f -e trace=openat,creat -p <voice pid>` during 5 turns shows no file opened for writing (command in section 12) |
| P2 | No voiceprint, no speaker identification | No speaker-embedding model is loaded. Nothing is compared across turns. The only acoustic output is the language vector of the turn, dropped after the decision | `/listen` response keys equal exactly the list in 5.2. A static check that `hemy/voice*` loads no model other than those in 3.1 |
| P3 | Nothing is inferred except the language | Fixed schema; `dialect` comes only from words | The same key test; no `gender`, `age`, `emotion` or `speaker` anywhere in `hemy/voice*` (grep) |
| P4 | The booking's language is never used | The voice process imports no `hemy.store`, `hemy.engine`, `hemy.checkin`, `hemy.questions` or `hemy.api`, reads neither `HEMY_DATA` nor `HEMY_STATE`, and `/reply` sends no room. Session ids are unrelated to `cid` and `sid` | Import-graph test; grep test for `HEMY_DATA` and `HEMY_STATE`; `/reply` sends no `room` (mocked HTTP) |
| P5 | No transcript or audio in logs | One log line per turn: decision, reason, lang, p rounded to 2 decimals, speech ms, stage ms, engine. No session id, no text | The fake engine returns the transcript `SENTINEL-ZIMMER-4242`; the captured logs of `/listen` and `/reply` must not contain it |
| P6 | The language state is wiped | RAM dict, TTL 10 minutes, `/end`, at most 32 sessions | After `/end` the same id behaves as a first turn; with time patched, it does so after the TTL too |
| P7 | The mic is open only while the ring is lit; half-duplex | voice.js stops every track after every turn; `start()` stops playback | e2e `voice_listen.mjs`: after `result`, every track has `readyState === 'ended'`; during `speak()` no capture node is connected |
| P8 | No closed speech service | voice.js never touches `speechSynthesis` or `SpeechRecognition` | e2e: both are replaced by recorders before the page loads, and must stay at 0 calls; static grep over `src/web` |
| P9 | No cross-site posting | The origin rule of `api_guard` in the main server, and the same check in the voice service | `/listen` with `Origin: http://evil.example` gives 403, on the voice service (pytest) and through the main server once the router is included (curl in section 12) |
| P11 | Audio goes only to this host | `voice.js` and the lab accept only a same-origin path as `base` (one leading slash, no `//host`, no scheme); the lab sets `connect-src 'self'` | `node -e` check of the pattern (EVAL changes); mock and real e2e pass with it |
| P10 | No spoken identity or security answers (**superseded** by the captain's ruling of 5 Dec 00:10: spoken answers are allowed on lost-key screens, 6.5; Hemy still never says them aloud) | The microphone is offered only where 6.2 allows it; lost-key questions carry `"voice": false` | e2e `voice_screens.mjs`: no microphone button on the booking search, registration and lost-key screens; static check that `voice.js` results reach only `/api/assistant/ask` and `/api/voice/*` |

Eval logs keep numbers only. Transcripts are kept only for public dataset clips. Consented recordings (T-G) live
in `/dev/shm/hemy-voice-consented/`, outside the folder that syncs to the Mac Studio, and are deleted by Sat 14:00
(research-swiss 7). Only per-clip numbers go into `voice.json`.

## 8. Evaluation protocol (`src/tools/eval/voice_eval.py` → `pitch/data/results/voice.json`)

### 8.1 Data

| Block | Clips | Status | Purpose |
|---|---|---|---|
| DEV | The bench's clips: FLEURS first 10 per language (13 languages), SPC_R 20, CSS 10, ASGDTS 74 (45 speakers) | Done; thresholds were set on it | Section 4.9 only |
| T-A | FLEURS: the other 10 clips per language for the same 13 languages, 130 clips | On disk, unused (manifest ids not in `bench_lidpipe_clips.jsonl`) | Hotel languages and "heard X" |
| T-B | SPC_R: the 30 rows the bench did not use | On disk | Swiss German, Bern parliament |
| T-C | ASGDTS: about 120 new clips from speakers not among the 45 DEV speakers, at most 4 clips per speaker. Quota: BL 25 (the BL label includes Basel-Stadt; 13 speakers, 6 in DEV), BE 15, ZH 15, SG 10, AG 10, TG 10, SO 10, LU 10, ZG 5, GR 5, VS 4 (3 speakers, 2 in DEV). FR is left out: its only speaker is in DEV (speaker counts: research-swiss 3 and `manifest.jsonl`) | Fetch: `fetch_eval_audio.py --sets asgdts` with two new options, `--exclude-speakers-from manifest.jsonl` and `--max-per-speaker 4`. It reads deeper into the 1.6 GB tar than the DEV fetch did [E: minutes]; a quota it cannot fill is reported with its n | Swiss German by canton; Basel above all |
| T-D | FLEURS `lb_lu` 10 and `pl_pl` 10 | Fetch | The de/lb boundary; one more "other" |
| T-E negatives | 5 digital silence; 5 room tone (pink noise at −50 dBFS); 10 babble only (4 FLEURS speakers of other languages, −30 dBFS) | Generated | Must never switch |
| T-F noise | T-A en/de/fr/it (40) and T-C (120), mixed with 4-speaker babble at 10 dB and 5 dB SNR (SNR over the VAD speech; babble from DEV speakers of other languages; seed 7) | Generated | "A lot of people talking" |
| T-G live (optional) | Consented people with the 15 prompts of research-swiss 7, at the robot or laptop mic at about 1 m, half of them with talk nearby | Only with consent | The real case Helbling described |

T-A has a limitation: FLEURS has no speaker ids, so a T-A speaker may also appear in DEV. T-C is speaker-disjoint.

### 8.2 Method

- **Real pipeline code:** `voice_eval.py` imports `src/hemy/voice` (audio → VAD → engine → `decide`) and runs it
  in-process with the production settings. That means the CPU, int8, 8 threads, `OMP_WAIT_POLICY=PASSIVE`, one model;
  and the iGPU too if it is built.
- **Crops:** the first 1, 2, 3 and 5 s of VAD speech, and the whole clip, exactly as `bench.py` cuts them.
- **Scenarios per crop:**

  | Scenario | Setup |
  |---|---|
  | S1 | First turn: no language yet |
  | S2 | Settled in the clip's own language (`source=voice`) |
  | S3 | Settled in another of the four: `en`, or `de` for English clips |
  | S4 | Locked by tap in another of the four |

- **Scripted sessions** (sticky behaviour), built from test crops:
  - (a) three Swiss German turns of 2–5 s;
  - (b) de 3 s, then a 0.8 s French crop ("merci"-like), then de 3 s;
  - (c) de 3 s, then en 3 s, then en 3 s;
  - (d) a locked en session, then three de turns;
  - (e) transcripts with requests injected (no audio).
- **Latency (E2):** 30 turns through HTTP on the quietest laptop we can get (record the load average and
  `MemAvailable`), then 20 `/reply` and 20 `/tts` calls.
- **Explicit requests (E4, text only):** 40 lines, 10 per language: 5 requests and 5 sentences that mention a language
  without asking for it. Run once with the patterns alone and once with patterns plus Apertus.

### 8.3 Metrics (each with a Wilson 95 % interval, per block × length)

| # | Metric |
|---|---|
| M1 | Top-1 language-ID accuracy, open set (Swiss German counts as right when it is `de`) |
| M2 | **S1 decided right / decided wrong (headline)**, ask rate, ask quality (first button right; right language on one of the two buttons) |
| M3 | S2 unwanted switches and chips (target 0); S3 switched, chip, stayed; S4 switches (must be 0) |
| M4 | "Heard X" right for other languages; false "heard X" for speakers of the four (target 0) |
| M5 | Confusion matrix (true → top-1) per length, and reliability: accuracy among answered per p-bin (0.5–0.7, 0.7–0.8, 0.8–0.9, 0.9–1.0) × length |
| M6 | Latency p50 and p90 per stage (vad, lid, asr, checks, total) per engine, with load and memory; `/reply` and `/tts` p50 and p90 |
| M7 | WER of whole clips (lower case, no punctuation, ß = ss) on T-A en/de/fr/it, T-B and T-C; slot accuracy only from T-G |
| M8 | T-E: switches (must be 0) and transcripts over 3 words |
| M9 | M1–M4 under T-F noise at 10 and 5 dB |
| M10 | E4: requests caught; false switches (target 0) |
| M11 | Swiss flag: fires on T-B and T-C (recall) and on FLEURS `de_de` (must be 0) |

### 8.4 Acceptance (binding)

| # | Bar | If it fails |
|---|---|---|
| A1 | S1 from 2 s on clean held-out audio (T-A hotel languages + T-B + T-C pooled): at most 1 wrong decision | Set P_ACT = 0.90, re-run once, and report both runs. If it still fails, MIN_SPEECH_ACT = 3.0 s |
| A2 | S2 and S4: 0 unwanted switches; scripted (b) and (d): 0 switches | Fix before the demo |
| A3 | T-E: 0 switches | Fix G1 or G2 before the demo |
| A4 | `/listen` p50 ≤ 4.0 s on the CPU at load ≤ 8, or ≤ 3.0 s on the iGPU | Adopt the iGPU, or beam 1 |
| A5 | E4: 0 false switches | Tighten the patterns; the judge acceptance probability goes to 0.9 |
| – | T-F noise has no bar tonight | If S1 wrong decisions at 10 dB exceed 1 %, the pitch says "quiet lobby" only |

### 8.5 Output

- **`pitch/data/results/voice.json`** with these keys: `section: "voice"`, `measured_at`, `machine`, `engine`,
  `models` (3.1), `rule` (4.10), `dev` (rule_replay JSON), and `test`. `test` holds `first_turn`, `settled`, `locked`,
  `scripted`, `unsupported`, `negatives`, `noise`, `latency`, `wer`, `explicit` and `swiss_flag`. The file also holds
  `claims` (the sentences of section 9, filled with the measured numbers) and `commands`.
- **Per-crop lines** go to `src/data/eval/voice/eval_test_clips.jsonl`: id, crop, top-5 probabilities, decision,
  reason, ms. Transcripts appear only for public clips. No audio, and nothing at all from T-G except numbers.
- **Section key:** `merge_results.py` (eval roles) picks the file up under `voice`.

## 9. Claims

**Allowed now, as "on our development set"** (the thresholds were set on it):

- "209 first turns decided at 2 s, none wrong (95 % bound 1.8 %); 24 asked" (4.9).
- "Swiss German from 10 cantons: 58 of 73 decided at 2 s, none wrong; the 15 others were asked with the right
  language on one of two buttons" (4.9).
- "At 1 s, wrong labels came with p up to 0.97 (Swiss German heard as Dutch) and 0.998 (Ukrainian heard as Russian),
  so Hemy never switches on 1 s" [M bench 3.5].
- "Swiss German always came out as German when Whisper was right; Whisper writes Standard German, which is what a
  Swiss hotel writes" [M bench 1, A].
- Latency and memory exactly as measured (bench 3.6–3.7), always with "on a busy laptop".

**Allowed after the eval:** the same sentences with the held-out numbers of `voice.json`, which replace the dev
sentences in the pitch. Also allowed then: noise numbers (T-F), live numbers (T-G), and latency p50/p90 (E2).

**Never** (unless a block measures it):

- "detects Swiss German" (Hemy detects German; the Swiss flag is lexical and rare);
- "works for every dialect", Austrian or Bavarian (no audio tested);
- children or whispering;
- "on the robot's microphone" (unless T-G ran on the robot);
- "in a noisy lobby" (unless T-F);
- "Apertus understands speech" (Whisper transcribes; Apertus reads the text and writes the answer);
- "100 %" (give n and the upper bound instead);
- "the voice is Swiss" (the voices speak Standard German, French and Italian; there is no usable Swiss German voice).

## 10. Build plan

Owners follow the CONTRACT file list for voice roles. Each item is done only when its check passes.

| P | Item | Files | Done when |
|---|---|---|---|
| P0 | Packages | `src/requirements-voice.txt` (+ python-multipart 0.0.34, fasttext-turbo 0.1.1; the Piper line as a comment with its venv command) | `uv pip install` succeeds; `import multipart` works |
| P0 | Audio and VAD | `src/hemy/voice/audio.py` (WAV check, Silero as in `bench.py`) | Unit tests: `speech_s` on 3 bench clips equals `bench.py`'s within 10 ms |
| P0 | Engine, CPU | `src/hemy/voice/engine.py` (one pass: features → encode → language → generate with beam 5; G2; a fake engine for tests) | On 10 T-A clips the label equals `bench_clips.jsonl` where the clip overlaps; one encoder pass per turn (counted) |
| P0 | Rule | `src/hemy/voice/decide.py` (4.1–4.8; moved from `rule_replay.py`, which then imports it) | `test_voice.py` replays the bench files and gets exactly the counts of 4.9 |
| P0 | Voice service | `src/hemy/voice_app.py` (5.2–5.8, memory guard, one-turn lock, content-free logs) | pytest on port 80xx with the fake engine; one real turn per language from T-A |
| P0 | Router | `src/hemy/voice_api.py` (`router`, 5.7 size cap, timeouts, 503 `voice_offline`; 5.9) | pytest: included in a test app with a copy of `api.py`'s `api_guard`; multipart passes, a foreign `Origin` gets 403, a body over 512 KB gets 413 before the voice service sees it |
| P0 | TTS | `src/tools/voice/fetch_models.sh --with-piper` (pinned revision and SHA-256, `MODEL_CARD`s kept); Piper venv; `src/tools/voice/run_voice.sh` | `/tts` returns WAV in all four languages; one listening check by a teammate per language (and "Grüezi") |
| P0 | Front end | `src/web/shared/voice.js`, `src/web/voice/` | e2e `src/tests/e2e/voice_listen.mjs` with Chromium's fake mic (`--use-file-for-fake-audio-capture=<FLEURS de clip>`): `result.reply_lang === 'de'`; fr clip → fr; silence → `no_speech`; P7 and P8 pass; screenshots at 1280×800 and 1920×1200 |
| P0 | Privacy tests | `src/tests/test_voice.py` (P1–P6, P9), `src/tests/e2e/voice_screens.mjs` (P10) | All pass |
| P0 | Eval | `src/tools/eval/voice_eval.py`, T-A and T-B, E2 → `voice.json` | A1–A4 decided and written |
| P1 | iGPU engine | Rebuild whisper.cpp v1.9.6 with Vulkan into `~/models/hemy-voice/whisper.cpp-build/` (bench.md section 7 step 6, about 7 minutes); `src/tools/voice/whisper_worker.cpp` (lid_probs plus a "transcribe the last audio in language L" request; audio over a pipe); `src/hemy/voice/engine_igpu.py` | Same decisions as the CPU on the 4.9 replay crops; the p50 gain is at least 0.7 s, otherwise it stays off |
| P1 | Text language ID | fasttext-turbo + GlotLID v4: transcript veto (a confident decision becomes `ask` when the transcript is clearly another of the four, p ≥ 0.9, at least 4 words), the `gsw_Latn` flag | Veto count reported in `voice.json` |
| P1 | Apertus judge | 4.6, in `decide.py` | E4 meets A5 |
| P1 | Data | T-C fetch, T-D, T-E, T-F | Included in `voice.json` |
| P2 | Live | Consented recordings (T-G) | Numbers only; audio deleted by Sat 14:00, the time noted in NOTES.md |
| P2 | Swiss fine-tune A/B | gcoli turbo fine-tune vs base, offline, WER on T-C, as a separate process only when ≥ 4 GB are free | Number for the report |
| P2 | Pronunciation and voices | TTS pronunciation list (4.8); voices for es and nl (Piper commercial list) | Listening check |

Order tonight: the P0 rows top to bottom, then P1. Voice is never started on the demo laptop with less than 2.6 GB
available.

## 11. Risks

1. **Memory** (biggest operational risk). At 20:38, 2.2 GB were available with 20 GB of swap in use; at 20:56, 2.7 GB.
   - The voice stack needs about 2–2.6 GB: Whisper 1.0–1.65 GiB [M], Piper 0.3–0.6 GB [E], GlotLID about 0.1 GB, plus
     Python.
   - The iGPU engine does not save system RAM: the 780M uses shared memory, 1.9 GB for weights and buffers plus a
     0.18 GiB process [M bench 3.7].
   - Mitigation: the memory guard, `choom 500`, one Whisper instance, no benchmarks during the demo.
2. **CPU latency under load.** Encoder passes ranged from 2.3 s to 70 s on the shared laptop [M].
   - Mitigation: keep other jobs off the demo laptop; the iGPU engine (P1); the kiosk shows the transcript as soon as
     `/listen` returns.
3. **The thresholds are in-sample.** The 0 wrong decisions are dev numbers. The held-out test (8.4 A1) and its
   fallback (P_ACT 0.9, then 3 s) settle it. Samples stay small: 0 wrong of 58 still allows up to 6.2 % (Wilson
   95 %).
4. **Short turns always ask.** At 1–2 s Hemy never decides; every Swiss German first turn at 1 s was asked [R].
   - The two buttons held the right language in 73 of 74 ASGDTS cases. That 73/74 is in-sample: the order heuristic
     came from the same data.
   - The first prompt must invite a sentence ("Wie kann ich helfen?"), not a yes or no.
5. **Noise, distance, the robot microphone, children, whispering, Austrian and Bavarian speech:** all unmeasured.
   Section 9 forbids those claims until T-F or T-G measure them. Chrome's AGC and echo cancellation on the robot are
   unknown.
6. **Secure context on the robot.** Without `adb reverse` (or HTTPS with a trusted certificate) and the WebView audio
   permission there is no microphone. The fallback is a voice demo on the laptop.
7. **TTS quality.** kerstin, siwis and paola are fine-tuned from an English base voice, so the German, French and
   Italian accent is unchecked. "Grüezi" may be mispronounced. The P0 listening check decides. If kerstin fails it,
   `de_DE-thorsten-medium` (CC0, male, rdh group) replaces it, and the hotel voice family is given up for German.
8. **GPL in the stack** (Piper engine, espeak-ng). It is a separate process and disclosed, but Helbling's legal team
   may still reject GPL. It can be swapped behind `/synthesize`.
9. **Ukrainian and Russian.** The one confusion that survives 2 s. It is handled by the stricter gate and the
   English-only line; other close pairs may appear in the test confusions (M5).
10. **Whisper translation and hallucination.** Transcripts of dialect are Standard German paraphrases. Numbers such as
    room numbers and times can be wrong ("viertel nach sechs" became "4.15 Uhr" [A]). The porter's confirm-by-tap
    covers slots; G2 covers subtitle hallucinations.
11. **Session carry-over.** A forgotten `end()` would leak the previous guest's language. Mitigated by the TTL, by new
    ids per guest, and by P6 plus an e2e check.
12. **Dependencies not yet installed:** python-multipart, fasttext-turbo, Piper. The venue's Hugging Face downloads
    ran at 82 KiB/s to 2.3 MB/s; the four voices are 253 MB. Fetch early and resume with `curl -C -`.
13. **The whisper.cpp build is in tmpfs** (`/tmp/claude-1000/...`) and is lost on a reboot. The P1 build goes into
    `~/models/hemy-voice/`.

## 12. Commands

Run from `~/projects/hack-apertus-basel/hemy` unless noted.

```bash
# 4.9: what rule v1 does on the benchmark's stored results (no model runs; about 1 s)
.venv/bin/python -I src/tools/voice/rule_replay.py
.venv/bin/python -I src/tools/voice/rule_replay.py --json /tmp/rule_replay.json

# 3.3: why there is no acoustic Swiss flag (p(de) at 3 s and on whole clips per group)
cd src/data/eval/voice && python3 -I -c "
import json, statistics as st
rows=[json.loads(l) for f in ['bench_lidpipe_clips.jsonl','bench_lidpipe_asgdts_clips.jsonl'] for l in open(f)]
g=lambda r: 'ASGDTS' if r['set']=='asgdts' else ('SPC_R+CSS' if r['set'] in ('spc_r','css') and r['lang']=='de' else ('FLEURS de_de' if r['set']=='fleurs' and r['lang']=='de' else None))
for L in ['3','full']:
  for n in ['FLEURS de_de','SPC_R+CSS','ASGDTS']:
    ps=sorted(dict(r['lid'][L+'|wcpp']['top30']).get('de',0) for r in rows if g(r)==n and L+'|wcpp' in r['lid'])
    print(L, n, len(ps), 'min %.3f median %.3f below 0.98: %d' % (ps[0], st.median(ps), sum(p<0.98 for p in ps)))
"; cd -

# 3.1: the Piper voices at the pinned revision (sizes, SHA-256, training line of each MODEL_CARD)
R=0e65c26a78e9a841beb05f417d0240aca74d38cb
for p in de/de_DE/kerstin/medium fr/fr_FR/siwis/medium it/it_IT/paola/medium en/en_GB/cori/medium; do
  curl -s "https://huggingface.co/api/models/rhasspy/piper-voices/tree/$R/$p" | python3 -I -c \
    "import sys,json; [print(x['path'], x.get('size'), (x.get('lfs') or {}).get('oid','')) for x in json.load(sys.stdin) if x['path'].endswith('.onnx')]"
  curl -s "https://huggingface.co/rhasspy/piper-voices/raw/$R/$p/MODEL_CARD" | grep -E "License|Finetuned"
done
gh api repos/OHF-Voice/piper1-gpl/contents/docs/COMMERCIAL_USE.md --jq .content | base64 -d | grep -n -E "kerstin|siwis|paola|cori"
gh api repos/OHF-Voice/piper1-gpl/contents/docs/API_HTTP.md --jq .content | base64 -d | sed -n 1,60p   # /synthesize JSON

# 3.1: package licences (PyPI)
for p in python-multipart fasttext-turbo piper-tts; do
  curl -s https://pypi.org/pypi/$p/json | python3 -I -c "import sys,json; d=json.load(sys.stdin)['info']; print(d['name'], d['version'], d.get('license') or d.get('license_expression'))"
done

# 3.4: every licence and hash of the research notes again
.venv/bin/python -I src/tools/voice/check_model_licences.py --local

# 5.9: api_guard exempts /api/voice/ from JSON-only and keeps the origin rule; CONTRACT §8 says the same
grep -n -A16 "async def api_guard" src/hemy/api.py
grep -n "api/voice" docs/CONTRACT.md
# 6.2 / P10: every lost-key question is marked "voice": false by the server
grep -n '"voice": False' src/hemy/engine.py
# 5.7 / P1: Starlette spools a multipart part to disk only above 1 MB
grep -n "spool_max_size" .venv/lib/python3.12/site-packages/starlette/formparsers.py
# P9 (after the integrator includes the router; test server on a free port 8001-8009, never 8000 or 8080)
curl -s -o /dev/null -w '%{http_code}\n' -H 'Origin: http://evil.example' -F audio=@/dev/null \
  --form-string session=aaaaaaaaaaaaaaaa --form-string ui_lang=en http://127.0.0.1:8001/api/voice/listen   # expect 403

# 7 P1 (manual): no file opened for writing by the voice service during turns
strace -f -e trace=openat,creat -p "$(pgrep -f 'hemy.voice_app')" 2>&1 | grep -E 'O_WRONLY|O_RDWR|O_CREAT' | grep -v -E '/dev/|/proc/'

# 11: memory before starting voice
free -m; cat /proc/loadavg
```
