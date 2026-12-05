# Hemy voice: laptop benchmark (spoken-language ID, speed, memory)

Fri 4 Dec 2026, measured 18:00–20:21 on the hotel box (the team laptop) by the laptop-benchmark role of the
`hemy-voice-v1` workflow: first run 18:00–19:05, stopped by a usage limit, restarted 19:27 (CONTRACT.md section 12).
The restart kept the CPU sweep that was still running and added ASGDTS, the encoder runs, the resident `lid_probs`
runs on the iGPU and the unpadded test. Every number below comes from a result file in `src/data/eval/voice/` and
can be re-run with the commands in section 7. Nothing was committed.

## 1. Answer

**Whisper large-v3-turbo finds the reply language reliably once the guest has spoken 2 seconds and Hemy acts only on
a confident label (p ≥ 0.7): 0 wrong decisions among 58 answered Swiss German clips from 10 cantons, and one
Ukrainian clip heard as Russian among 129 answered FLEURS clips in 13 languages (iGPU; on the CPU the same clip among
119). On 1 second no threshold was safe: wrong labels came with p up to 0.97 (Swiss German heard as Dutch) and 0.998
(Ukrainian heard as Russian). So Hemy must never switch language on less than 2 s of speech.**

| speech after VAD | 13 FLEURS languages, CPU (119 clips) | same, iGPU (130 clips) | Swiss German parliament + voice messages, iGPU (28) | Swiss German, 10 cantons (ASGDTS), iGPU (74 clips, 45 speakers) | ASGDTS, act only if p ≥ 0.7: answered (wrong) |
|---|---|---|---|---|---|
| 1 s | 104/119 (87%) | 115/130 (88%) | 21/28 (75%) | 48/74 (65%) | 32/74 (6 wrong) |
| 2 s | 118/119 (99%) | 129/130 (99%) | 28/28 (100%) | 63/73 (86%) | 58/73 (0 wrong) |
| 3 s | 118/118 (100%) | 129/129 (100%) | 28/28 (100%) | 60/64 (94%) | 56/64 (0 wrong) |
| 5 s | 106/106 (100%) | 116/116 (100%) | 28/28 (100%) | 33/33 (100%) | 33/33 (0 wrong) |
| whole clip (≤ 30 s) | 119/119 (100%) | 129/130 (99%) | 28/28 (100%) | 72/74 (97%) | 72/74 (0 wrong) |

(Top-1 label over Whisper's 100 languages, Silero VAD first. The CPU (faster-whisper int8) and the iGPU (whisper.cpp
FP16) give the same label on 132 of 138 shared 1 s crops and on every shared crop of 2 s, 3 s and 5 s; section 3.1.
The CPU run reached 138 of its 160 clips before its 80-minute budget ran out on the busy laptop.)

- **Swiss German comes out as `de` when it is right** (Whisper has no Swiss German label), which is the reply
  language Hemy wants. When it is wrong on a short turn it drifts mostly to Dutch, then French, English, Norwegian and
  Danish (ASGDTS, 1 s and 2 s: nl ×9, fr ×5, en ×5, no ×4, da ×2, and 11 labels spread over 10 other languages).
  **Basel and Valais were the hardest:** Basel (12 clips, 6 speakers) was right on 6/12 at 1 s, 9/12 at 2 s and 8/11
  at 3 s, and at 1 s 5 of its 7 labels with p ≥ 0.7 were wrong; Valais (10 clips, but only 2 speakers) 6/10, 6/9
  and 8/8. From 2 s on, the gate below let none of their wrong labels through.
- **The gate "at least 2 s of speech and p ≥ 0.7" made no Swiss German error in any set** (ASGDTS 2 s: 58 of 73
  answered, 0 wrong; 3 s: 56/64, 0 wrong; parliament + voice messages from 2 s: 25/28 answered on the iGPU, 17/17 on the
  CPU, 0 wrong). The clips it leaves unanswered (15 of 73 ASGDTS clips at 2 s) keep the current language or get the
  language buttons. **The hotel's closed set** (renormalise over de, fr, it, en; act at p ≥ 0.8) answered a little more
  Swiss German (59/73 at 2 s, 35/74 even at 1 s, 0 wrong), but it cannot notice a guest who speaks another language:
  at 2 s it put 48 of 90 clips in nine other languages confidently into one of the four (section 3.4).
- **Ukrainian vs Russian is the one confusion that survives 2 s**: uk → ru at 2 s with p 0.71 (iGPU) / 0.84 (CPU), and a
  Russian whole clip heard as Ukrainian (p 0.54). Ask with both buttons instead of guessing.
- **The 30 s window cannot be skipped.** Feeding the encoder only the speech (no 30 s padding) makes the CPU pass about
  ten times cheaper (0.25–0.44 s), but Whisper then says English for almost everything: 10/138 right at 1 s and 2 s,
  31/137 at 3 s, against 120/138, 137/138 and 137/137 with the padding (section 3.6).
- **Speed per turn.** The encoder works on a 30 s window whatever the guest said, so it dominates. iGPU (Radeon 780M,
  whisper.cpp, Vulkan): language ID from a resident process took a median 0.99 s per turn (p90 1.28 s, 785 requests,
  load average 3–17) and 1.29 s while the load average was 28–37; language + transcript of a 3–5 s turn 2.6–2.9 s with
  stock whisper.cpp, which runs the encoder twice. CPU (int8, 8 threads): one encoder pass gives language and
  transcript; the pass took 3.4–4.5 s (medians) at load average 9–16 and 2.3 s at best, plus 0.47–0.75 s for the
  transcript, so about 4–5 s per turn on a moderately busy laptop; the sweep's median turn was 7–8 s at load about
  20, and single passes took up to 70 s while memory was short. The iGPU keeps the encoder off the CPU and leaves the
  RX 7700S (Apertus) alone.
- **Memory.** CPU process: 1.0 GiB resident after loading, 1.1 GiB after the first pass, 1.65 GiB peak. iGPU: 1.6 GB
  of weights plus 0.28 GB of buffers in shared system memory (the 780M's own carve-out is 512 MiB), and a 0.18 GiB
  process. Free memory on the laptop fell to 0.3 GB tonight with everything running: keep exactly one Whisper instance
  resident.

## 2. What was measured, on what

**Machine.** AMD Ryzen 7 7840HS (8 cores, 16 threads), 30 GB RAM, Radeon 780M iGPU (ggml Vulkan device 0, otherwise
idle), RX 7700S 8 GB (Vulkan device 1, running Apertus 8B in llama-server; not touched), Arch Linux, kernel 7.2.15.
**The laptop was shared all evening:** the evaluation simulations (`simulate.py`, `check_simulation.py`,
`redteam.py`), browser screenshot reviews and other roles ran at the same time. The load average stored with the CPU sweep's
clips was 8–49, and free memory dropped to 0.3 GB at one point. Accuracy does not depend on load; every CPU latency below
was measured on a busy machine, and the load average is stored with every clip.

**Software.** Python 3.12.14 (project venv), faster-whisper 1.2.1, CTranslate2 4.9.2 (on this AMD CPU it uses oneDNN
for the int8 and float GEMMs; see 3.6 for MKL), onnxruntime 1.32.0, numpy 2.5.5, soundfile 0.14.0. whisper.cpp v1.9.6
built here with `GGML_VULKAN=ON` (Vulkan headers 1.4.363, glslc from shaderc 2026.4; 7 minutes from download to
binary, so the 15-minute limit for trying it held), plus `lid_probs`, a 92-line program on the whisper.cpp API
(`src/tools/voice/lid_probs.cpp`) that keeps the model loaded and returns every language probability from one
encoder pass.

**Models (rule 6: name, version, role).** All offline in `~/models/hemy-voice/`, fetched by
`src/tools/voice/fetch_models.sh` with pinned revisions and SHA-256 checks. Licences re-checked on the Hugging Face
and GitHub APIs at 19:35.

| model | exact version | licence | role | size |
|---|---|---|---|---|
| Whisper large-v3-turbo (OpenAI), CTranslate2 conversion | `dropbox-dash/faster-whisper-large-v3-turbo` @ `0a363e91` (FP16 weights, loaded as int8; the same `model.bin`, SHA-256 `e76620f8…`, as `deepdml/faster-whisper-large-v3-turbo-ct2`; `mobiuslabsgmbh/…` now redirects to `dropbox-dash/…`) | MIT | spoken-language ID and speech-to-text on the CPU | 1.6 GB |
| Whisper large-v3-turbo, ggml conversion | `ggerganov/whisper.cpp` @ `5359861c`, `ggml-large-v3-turbo.bin` (FP16) | MIT | the same model on the iGPU | 1.6 GB |
| Silero VAD v6.3 | `snakers4/silero-vad` tag v6.3 (`63d4a2a7`), `silero_vad.onnx` | MIT | voice-activity detection: cuts the speech out of each clip | 2.2 MB |
| GlotLID v4 (optional, not benchmarked here) | `cis-lmu/glotlid` @ `e9592e0a` | Apache-2.0 plus notices | text language ID for typed input (research role) | 101 MB |

**Data (public; the audio stays out of the repo).** Fetched by `src/tools/voice/fetch_eval_audio.py`; one line per
clip with source, licence and SHA-256 in `src/data/eval/voice/manifest.jsonl`.

| set | licence | fetched / used | what it is |
|---|---|---|---|
| FLEURS test, `google/fleurs` @ `70bb2e84` | CC-BY-4.0 | 20 per language / first 10 per language | read Wikipedia sentences: en_us, de_de, fr_fr, it_it, es_419, pt_br, nl_nl, ru_ru, uk_ua, ar_eg, cmn_hans_cn, ja_jp, tr_tr (one recording per sentence) |
| SPC_R test, `i4ds/spc_r` @ `3904c565` (FHNW, Swiss Parliaments Corpus Re-Imagined) | CC-BY-4.0 | 50 rows spread evenly over the 679-row test split / first 20 | Swiss German speech in the Bern cantonal parliament (mostly Bernese German; the variety was not checked clip by clip) with Standard German text |
| CSS challenge voice messages, `HackApertus/basel-css` @ `e1cdcaea` | repository licence Apache-2.0 | 10 / 10 | a read-aloud script spoken in dialect: Basel ×2, Bern ×2, Valais ×2, central Swiss ×2, French ×2 |
| ASGDTS v1, All Swiss German Dialects Test Set (FHNW) | MIT (its README) | 74 / 74 | Common Voice sentences read aloud in dialect, labelled with the speaker's canton: Basel (BS and BL share one label) 12, Bern 10, Zurich 10, Valais 10, St. Gallen 6, Aargau 6, Lucerne 6, Grisons 6, Fribourg 4, Uri 4; 45 speakers. The same 74 clips as the research role's probe (byte-identical), now all of them and at 2 s and 5 s too |

Not used: `buenavista62/swissdial_dataset_v1_1` (CC-BY-NC, no audio files in the repo);
`i4ds/swiss-german-city-sentences_val` (no licence, one synthetic speaker); `yanickschraner/swiss_parliament_corpus`
(no licence stated).

**Method.**
- Silero VAD v6.3 (threshold 0.5, minimum speech 250 ms, minimum silence 100 ms, 30 ms padding) finds the speech in
  each clip; the speech parts are joined; the first 1, 2, 3 and 5 s of speech and the whole clip (Whisper sees at most
  30 s) are scored. A cell only counts clips that have that much speech, so n differs per column.
- The expected label is the reply language: `de` for every Swiss German clip.
- Open set = top-1 over Whisper's 100 languages. Closed set = probabilities renormalised over a candidate list: the
  13 test languages, or the hotel's four (de, fr, it, en).
- Gate = act on the label only if its probability is at least 0.5, 0.7, 0.8 or 0.9; otherwise Hemy would keep the
  current language or ask with buttons.
- CPU: faster-whisper int8 (CTranslate2), 8 threads, `OMP_WAIT_POLICY=PASSIVE`, log-Mel features zero-padded to 30 s
  (faster-whisper's default). The transcripts reuse the encoder output of the language step, so one encoder pass
  gives language and text. Clips run round-robin over the 16 groups, so a run that is stopped early stays balanced.
- iGPU: whisper.cpp FP16 on the Radeon 780M through Vulkan, the waveform padded with silence to 30 s (OpenAI's
  behaviour). `whisper-cli -dl` gives the top label and its probability; `lid_probs` gives the 30 most likely
  languages with their probabilities (needed for the closed sets), from the same model and padding.
- Error rate of whole clips (≤ 30 s): beam 5 in the detected language; lower case, punctuation removed, ß = ss.

## 3. Results

Every table in this section is printed by `src/tools/voice/bench_tables.py` from the per-clip result files.

### 3.1 Spoken-language ID by length of speech (FLEURS, SPC_R, CSS)

Right/n for the top-1 label. "Closed set" keeps only the 13 test languages and renormalises (CPU run). The iGPU run
covers all 160 clips; the CPU run stopped after 138 (clips run round-robin over the 16 groups, so the subset is
balanced: 9–10 per FLEURS language, 9 SPC_R, 8 Swiss German CSS, 2 French CSS).

| speech after VAD | FLEURS 13 languages, CPU open set | CPU closed set (13 candidates) | iGPU whisper.cpp | Swiss German, CPU open set | CPU closed set | iGPU whisper.cpp |
|---|---|---|---|---|---|---|
| 1 s | 104/119 (87%) | 104/119 (87%) | 115/130 (88%) | 14/17 (82%) | 14/17 (82%) | 21/28 (75%) |
| 2 s | 118/119 (99%) | 118/119 (99%) | 129/130 (99%) | 17/17 (100%) | 17/17 (100%) | 28/28 (100%) |
| 3 s | 118/118 (100%) | 118/118 (100%) | 129/129 (100%) | 17/17 (100%) | 17/17 (100%) | 28/28 (100%) |
| 5 s | 106/106 (100%) | 106/106 (100%) | 116/116 (100%) | 17/17 (100%) | 17/17 (100%) | 28/28 (100%) |
| whole clip | 119/119 (100%) | 119/119 (100%) | 129/130 (99%) | 17/17 (100%) | 17/17 (100%) | 28/28 (100%) |

Both runs use the same Whisper weights (CPU: int8 with the log-Mel features zero-padded; iGPU: FP16 with the waveform
padded with silence). On the clips both ran they agree on the label as follows:

| speech | same top-1 label, CPU int8 vs iGPU FP16 |
|---|---|
| 1 s | 132/138 (96%) |
| 2 s | 138/138 (100%) |
| 3 s | 137/137 (100%) |
| 5 s | 125/125 (100%) |
| whole clip | 137/138 (99%) |

The closed set of 13 changed the CPU label on 2 of 138 crops at 1 s, each time from one wrong language to another,
and on none from 2 s on.

### 3.2 Per language

iGPU, whisper.cpp Vulkan FP16, open set (right/n)

| language | 1 s | 2 s | 3 s | 5 s | whole clip |
|---|---|---|---|---|---|
| English (US) `en_us` | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 7/7 (100%) | 10/10 (100%) |
| German (Germany) `de_de` | 9/10 (90%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |
| French (France) `fr_fr` | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |
| Italian `it_it` | 9/10 (90%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |
| Spanish (Latin America) `es_419` | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 8/8 (100%) | 10/10 (100%) |
| Portuguese (Brazil) `pt_br` | 9/10 (90%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |
| Dutch `nl_nl` | 9/10 (90%) | 10/10 (100%) | 10/10 (100%) | 9/9 (100%) | 10/10 (100%) |
| Russian `ru_ru` | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 9/9 (100%) | 9/10 (90%) |
| Ukrainian `uk_ua` | 4/10 (40%) | 9/10 (90%) | 10/10 (100%) | 9/9 (100%) | 10/10 (100%) |
| Arabic (Egypt) `ar_eg` | 8/10 (80%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |
| Mandarin Chinese `cmn_hans_cn` | 9/10 (90%) | 10/10 (100%) | 10/10 (100%) | 8/8 (100%) | 10/10 (100%) |
| Japanese `ja_jp` | 9/10 (90%) | 10/10 (100%) | 10/10 (100%) | 8/8 (100%) | 10/10 (100%) |
| Turkish `tr_tr` | 9/10 (90%) | 10/10 (100%) | 9/9 (100%) | 8/8 (100%) | 10/10 (100%) |
| **all 13 FLEURS languages** | **115/130 (88%)** | **129/130 (99%)** | **129/129 (100%)** | **116/116 (100%)** | **129/130 (99%)** |
| Swiss German, Bern parliament (SPC_R) | 15/20 (75%) | 20/20 (100%) | 20/20 (100%) | 20/20 (100%) | 20/20 (100%) |
| Swiss German, CSS voice messages (Basel, Bern, Valais, central) | 6/8 (75%) | 8/8 (100%) | 8/8 (100%) | 8/8 (100%) | 8/8 (100%) |
| **Swiss German, all** | **21/28 (75%)** | **28/28 (100%)** | **28/28 (100%)** | **28/28 (100%)** | **28/28 (100%)** |
| French, CSS voice messages | 2/2 (100%) | 2/2 (100%) | 2/2 (100%) | 2/2 (100%) | 2/2 (100%) |

CPU, faster-whisper int8, open set (right/n)

| language | 1 s | 2 s | 3 s | 5 s | whole clip |
|---|---|---|---|---|---|
| English (US) `en_us` | 9/10 (90%) | 10/10 (100%) | 10/10 (100%) | 7/7 (100%) | 10/10 (100%) |
| German (Germany) `de_de` | 9/10 (90%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |
| French (France) `fr_fr` | 9/9 (100%) | 9/9 (100%) | 9/9 (100%) | 9/9 (100%) | 9/9 (100%) |
| Italian `it_it` | 8/9 (89%) | 9/9 (100%) | 9/9 (100%) | 9/9 (100%) | 9/9 (100%) |
| Spanish (Latin America) `es_419` | 9/9 (100%) | 9/9 (100%) | 9/9 (100%) | 7/7 (100%) | 9/9 (100%) |
| Portuguese (Brazil) `pt_br` | 8/9 (89%) | 9/9 (100%) | 9/9 (100%) | 9/9 (100%) | 9/9 (100%) |
| Dutch `nl_nl` | 7/9 (78%) | 9/9 (100%) | 9/9 (100%) | 8/8 (100%) | 9/9 (100%) |
| Russian `ru_ru` | 9/9 (100%) | 9/9 (100%) | 9/9 (100%) | 9/9 (100%) | 9/9 (100%) |
| Ukrainian `uk_ua` | 3/9 (33%) | 8/9 (89%) | 9/9 (100%) | 8/8 (100%) | 9/9 (100%) |
| Arabic (Egypt) `ar_eg` | 8/9 (89%) | 9/9 (100%) | 9/9 (100%) | 9/9 (100%) | 9/9 (100%) |
| Mandarin Chinese `cmn_hans_cn` | 8/9 (89%) | 9/9 (100%) | 9/9 (100%) | 7/7 (100%) | 9/9 (100%) |
| Japanese `ja_jp` | 9/9 (100%) | 9/9 (100%) | 9/9 (100%) | 7/7 (100%) | 9/9 (100%) |
| Turkish `tr_tr` | 8/9 (89%) | 9/9 (100%) | 8/8 (100%) | 7/7 (100%) | 9/9 (100%) |
| **all 13 FLEURS languages** | **104/119 (87%)** | **118/119 (99%)** | **118/118 (100%)** | **106/106 (100%)** | **119/119 (100%)** |
| Swiss German, Bern parliament (SPC_R) | 7/9 (78%) | 9/9 (100%) | 9/9 (100%) | 9/9 (100%) | 9/9 (100%) |
| Swiss German, CSS voice messages (Basel, Bern, Valais, central) | 7/8 (88%) | 8/8 (100%) | 8/8 (100%) | 8/8 (100%) | 8/8 (100%) |
| **Swiss German, all** | **14/17 (82%)** | **17/17 (100%)** | **17/17 (100%)** | **17/17 (100%)** | **17/17 (100%)** |
| French, CSS voice messages | 2/2 (100%) | 2/2 (100%) | 2/2 (100%) | 2/2 (100%) | 2/2 (100%) |

### 3.3 Swiss German from 10 cantons (ASGDTS, iGPU)

74 read sentences, 45 speakers. BL stands for Basel-Stadt and Basel-Landschaft together (the dataset does not separate
them). Valais (2 speakers), Fribourg (1) and Uri (1) are few speakers, so their rows are anecdotes.

iGPU, whisper.cpp FP16 (resident lid_probs), open set (right/n), 74 clips from 45 speakers

| canton | clips (speakers) | 1 s | 2 s | 3 s | 5 s | whole clip |
|---|---|---|---|---|---|---|
| BL | 12 (6) | 6/12 (50%) | 9/12 (75%) | 8/11 (73%) | 3/3 (100%) | 11/12 (92%) |
| BE | 10 (8) | 6/10 (60%) | 9/10 (90%) | 9/9 (100%) | 5/5 (100%) | 10/10 (100%) |
| VS | 10 (2) | 6/10 (60%) | 6/9 (67%) | 8/8 (100%) | 5/5 (100%) | 9/10 (90%) |
| ZH | 10 (8) | 9/10 (90%) | 10/10 (100%) | 7/7 (100%) | 3/3 (100%) | 10/10 (100%) |
| AG | 6 (6) | 4/6 (67%) | 6/6 (100%) | 6/6 (100%) | 4/4 (100%) | 6/6 (100%) |
| GR | 6 (5) | 4/6 (67%) | 5/6 (83%) | 5/5 (100%) | 3/3 (100%) | 6/6 (100%) |
| LU | 6 (3) | 2/6 (33%) | 5/6 (83%) | 4/4 (100%) | 2/2 (100%) | 6/6 (100%) |
| SG | 6 (6) | 4/6 (67%) | 5/6 (83%) | 5/6 (83%) | 4/4 (100%) | 6/6 (100%) |
| FR | 4 (1) | 3/4 (75%) | 4/4 (100%) | 4/4 (100%) | 3/3 (100%) | 4/4 (100%) |
| UR | 4 (1) | 4/4 (100%) | 4/4 (100%) | 4/4 (100%) | 1/1 (100%) | 4/4 (100%) |
| **all** | **74 (45)** | **48/74 (65%)** | **63/73 (86%)** | **60/64 (94%)** | **33/33 (100%)** | **72/74 (97%)** |

iGPU, whisper.cpp FP16 (resident lid_probs): answered/n (wrong among answered) per rule; the rest keep the current language or ask

| rule | 1 s | 2 s | 3 s | 5 s | whole clip |
|---|---|---|---|---|---|
| open set, no gate | 74/74 (26) | 73/73 (10) | 64/64 (4) | 33/33 (0) | 74/74 (2) |
| open set, p >= 0.7 | 32/74 (6) | 58/73 (0) | 56/64 (0) | 33/33 (0) | 72/74 (0) |
| open set, p >= 0.9 | 20/74 (2) | 43/73 (0) | 52/64 (0) | 27/33 (0) | 68/74 (0) |
| closed 13, no gate | 74/74 (22) | 73/73 (6) | 64/64 (4) | 33/33 (0) | 74/74 (1) |
| closed 13, p >= 0.8 | 30/74 (3) | 55/73 (0) | 54/64 (0) | 32/33 (0) | 71/74 (0) |
| closed 4 (de/fr/it/en), no gate | 74/74 (16) | 73/73 (5) | 64/64 (3) | 33/33 (0) | 74/74 (1) |
| closed 4, p >= 0.8 | 35/74 (0) | 59/73 (0) | 57/64 (0) | 33/33 (0) | 73/74 (0) |
| closed 4, p >= 0.9 | 24/74 (0) | 52/73 (0) | 54/64 (0) | 30/33 (0) | 70/74 (0) |
| open set p >= 0.7, else closed 4 p >= 0.8 | 40/74 (6) | 59/73 (0) | 57/64 (0) | 33/33 (0) | 73/74 (0) |

Wrong open-set labels, iGPU, whisper.cpp FP16 (resident lid_probs) (detected language and its p, highest first):

- 1 s: nl 0.97, pt 0.92, nl 0.89, nl 0.75, da 0.75, nl 0.72, en 0.64, fr 0.62, sk 0.57, nl 0.57, sl 0.54, fr 0.50, nl 0.49, cs 0.45, no 0.45, sv 0.41, fr 0.41, tr 0.35, no 0.33, en 0.29, nl 0.24, nl 0.23, fr 0.17, et 0.17, fr 0.17, ru 0.16
- 2 s: no 0.61, en 0.40, en 0.40, en 0.38, da 0.37, no 0.30, nl 0.28, sl 0.25, hu 0.25, ro 0.10
- 3 s: en 0.59, nl 0.49, nl 0.41, nl 0.29
- whole clip: sv 0.39, en 0.34

Same top-1 label in the whisper-cli run and the lid_probs run (same model and padding): 318/318 crops.

### 3.4 What the hotel's closed set costs (all languages, iGPU, `lid_probs`)

The closed set of four (renormalise over de, fr, it, en) helps Swiss German (3.3), but it hides every other language:
a Dutch or Spanish guest is pushed into one of the four instead of reaching the "detected X, offer the four" path.

lid_probs on the iGPU, 160 clips. "right" = the guest's language; for the other languages a label among the four is never right (Hemy would switch a Spanish guest to, say, Italian instead of saying it heard Spanish and offering the four).

| guests | speech | n | open set p >= 0.7: answered (wrong) | closed 4 p >= 0.8: answered (wrong) | open p >= 0.7, else closed 4 p >= 0.8: answered (wrong) | mass on the four: median (min, max) |
|---|---|---|---|---|---|---|
| hotel languages (FLEURS en, de, fr, it + Swiss German SPC_R/CSS + CSS French) | 1 s | 70 | 48 (1) | 53 (1) | 54 (2) | 0.978 (0.098, 1.000) |
| hotel languages (FLEURS en, de, fr, it + Swiss German SPC_R/CSS + CSS French) | 2 s | 70 | 66 (0) | 68 (0) | 68 (0) | 0.998 (0.477, 1.000) |
| hotel languages (FLEURS en, de, fr, it + Swiss German SPC_R/CSS + CSS French) | 3 s | 70 | 67 (0) | 67 (0) | 67 (0) | 0.999 (0.736, 1.000) |
| hotel languages (FLEURS en, de, fr, it + Swiss German SPC_R/CSS + CSS French) | 5 s | 67 | 67 (0) | 67 (0) | 67 (0) | 0.999 (0.899, 1.000) |
| hotel languages (FLEURS en, de, fr, it + Swiss German SPC_R/CSS + CSS French) | whole clip | 70 | 70 (0) | 70 (0) | 70 (0) | 1.000 (0.992, 1.000) |
| other languages (FLEURS es, pt, nl, ru, uk, ar, zh, ja, tr) | 1 s | 90 | 80 (5) | 43 (43) | 80 (5) | 0.006 (0.000, 0.754) |
| other languages (FLEURS es, pt, nl, ru, uk, ar, zh, ja, tr) | 2 s | 90 | 89 (1) | 48 (48) | 90 (2) | 0.002 (0.000, 0.237) |
| other languages (FLEURS es, pt, nl, ru, uk, ar, zh, ja, tr) | 3 s | 89 | 89 (0) | 47 (47) | 89 (0) | 0.001 (0.000, 0.018) |
| other languages (FLEURS es, pt, nl, ru, uk, ar, zh, ja, tr) | 5 s | 79 | 79 (0) | 39 (39) | 79 (0) | 0.001 (0.000, 0.008) |
| other languages (FLEURS es, pt, nl, ru, uk, ar, zh, ja, tr) | whole clip | 90 | 89 (0) | 36 (36) | 89 (0) | 0.001 (0.000, 0.017) |

For hotel-language guests the closed set answers a few more turns (2 s: 68 instead of 66 of 70, none wrong). For
everyone else it is a trap: at 2 s it put 48 of 90 clips in the nine other languages confidently (p ≥ 0.8 after
renormalising) into one of the four, and on whole clips still 36 of 90. Used only when the open set stays below its
gate (the "else" column), it gained two hotel-language answers at 2 s and one on ASGDTS (59 instead of 58 of 73,
3.3), and added one wrong decision for a guest in another language (2 s: 90 answered, 2 wrong, against 89 and 1).
The probability mass Whisper puts on the four separates the groups well from 3 s on (hotel languages at least 0.736,
the others at most 0.018) but not at 1–2 s, and not for Swiss German (ASGDTS at 2 s: as little as 0.04).

### 3.5 Confidence gate (FLEURS, SPC_R, CSS)

"answered" = the top label's probability reached the threshold; the rest would keep the current language or get the
language buttons. "wrong" counts wrong labels among the answered ones.

iGPU

| group | speech | wrong, no gate | p >= 0.5: answered / wrong | p >= 0.7: answered / wrong | p >= 0.9: answered / wrong |
|---|---|---|---|---|---|
| FLEURS 13 languages | 1 s | 15/130 | 119/130 answered, 7 wrong | 116/130 answered, 5 wrong | 98/130 answered, 2 wrong |
| FLEURS 13 languages | 2 s | 1/130 | 129/130 answered, 1 wrong | 129/130 answered, 1 wrong | 123/130 answered, 0 wrong |
| FLEURS 13 languages | 3 s | 0/129 | 129/129 answered, 0 wrong | 129/129 answered, 0 wrong | 128/129 answered, 0 wrong |
| FLEURS 13 languages | 5 s | 0/116 | 116/116 answered, 0 wrong | 116/116 answered, 0 wrong | 116/116 answered, 0 wrong |
| FLEURS 13 languages | whole clip | 1/130 | 130/130 answered, 1 wrong | 129/130 answered, 0 wrong | 129/130 answered, 0 wrong |
| Swiss German (SPC_R + CSS) | 1 s | 7/28 | 14/28 answered, 2 wrong | 10/28 answered, 1 wrong | 5/28 answered, 0 wrong |
| Swiss German (SPC_R + CSS) | 2 s | 0/28 | 27/28 answered, 0 wrong | 25/28 answered, 0 wrong | 14/28 answered, 0 wrong |
| Swiss German (SPC_R + CSS) | 3 s | 0/28 | 28/28 answered, 0 wrong | 25/28 answered, 0 wrong | 21/28 answered, 0 wrong |
| Swiss German (SPC_R + CSS) | 5 s | 0/28 | 28/28 answered, 0 wrong | 28/28 answered, 0 wrong | 22/28 answered, 0 wrong |
| Swiss German (SPC_R + CSS) | whole clip | 0/28 | 28/28 answered, 0 wrong | 28/28 answered, 0 wrong | 28/28 answered, 0 wrong |

CPU

| group | speech | wrong, no gate | p >= 0.5: answered / wrong | p >= 0.7: answered / wrong | p >= 0.9: answered / wrong |
|---|---|---|---|---|---|
| FLEURS 13 languages | 1 s | 15/119 | 109/119 answered, 8 wrong | 101/119 answered, 4 wrong | 92/119 answered, 1 wrong |
| FLEURS 13 languages | 2 s | 1/119 | 119/119 answered, 1 wrong | 119/119 answered, 1 wrong | 117/119 answered, 0 wrong |
| FLEURS 13 languages | 3 s | 0/118 | 118/118 answered, 0 wrong | 118/118 answered, 0 wrong | 118/118 answered, 0 wrong |
| FLEURS 13 languages | 5 s | 0/106 | 106/106 answered, 0 wrong | 106/106 answered, 0 wrong | 106/106 answered, 0 wrong |
| FLEURS 13 languages | whole clip | 0/119 | 119/119 answered, 0 wrong | 119/119 answered, 0 wrong | 118/119 answered, 0 wrong |
| Swiss German (SPC_R + CSS) | 1 s | 3/17 | 8/17 answered, 1 wrong | 7/17 answered, 0 wrong | 5/17 answered, 0 wrong |
| Swiss German (SPC_R + CSS) | 2 s | 0/17 | 17/17 answered, 0 wrong | 17/17 answered, 0 wrong | 10/17 answered, 0 wrong |
| Swiss German (SPC_R + CSS) | 3 s | 0/17 | 17/17 answered, 0 wrong | 17/17 answered, 0 wrong | 13/17 answered, 0 wrong |
| Swiss German (SPC_R + CSS) | 5 s | 0/17 | 17/17 answered, 0 wrong | 17/17 answered, 0 wrong | 16/17 answered, 0 wrong |
| Swiss German (SPC_R + CSS) | whole clip | 0/17 | 17/17 answered, 0 wrong | 17/17 answered, 0 wrong | 17/17 answered, 0 wrong |

Wrong labels (true -> detected), iGPU:

- 1 s: uk->ru x5, de->pt x3, de->fr x2, de->nl x2, it->pt x1, pt->ru x1, nl->de x1, uk->ro x1, ar->de x1, ar->uk x1, zh->en x1, ja->es x1, tr->en x1, de->es x1
- 2 s: uk->ru x1

CPU:

- 1 s: uk->ru x5, de->pt x2, nl->de x2, it->pl x1, de->nl x1, pt->ru x1, uk->ro x1, en->es x1, tr->en x1, de->fr x1, ar->de x1, zh->en x1
- 2 s: uk->ru x1

Wrong labels with p ≥ 0.7 at 1 s: iGPU uk→ru 0.99, 0.91, 0.79, 0.72, zh→en 0.75, de→nl 0.85 (a Basel voice message);
CPU uk→ru 0.998, 0.86, 0.85, zh→en 0.83. In these sets, from 2 s on, the only wrong labels were uk→ru (0.71 iGPU,
0.84 CPU, the same clip) and, on a whole clip, ru→uk 0.54 (iGPU).

Swiss German: every CSS voice message, plus every SPC_R clip that went wrong at 1 s (label and probability):

| clip | dialect | iGPU 1 s | iGPU 2 s | iGPU 3 s | CPU 1 s | CPU 2 s | CPU 3 s |
|---|---|---|---|---|---|---|---|
| test/27 | Bern parliament (SPC_R) | pt 0.30 | de 0.93 | de 0.93 | pt 0.25 | de 0.89 | de 0.87 |
| test/54 | Bern parliament (SPC_R) | pt 0.38 | de 0.89 | de 0.99 | pt 0.35 | de 0.88 | de 1.00 |
| test/149 | Bern parliament (SPC_R) | nl 0.26 | de 0.41 | de 0.55 | not run | not run | not run |
| test/177 | Bern parliament (SPC_R) | es 0.23 | de 0.97 | de 0.99 | not run | not run | not run |
| test/190 | Bern parliament (SPC_R) | pt 0.52 | de 0.85 | de 0.80 | not run | not run | not run |
| 01_basel_frage01 | Basel | fr 0.26 | de 0.96 | de 0.99 | de 0.26 | de 0.97 | de 0.99 |
| 02_basel_frage02 | Basel | nl 0.85 | de 0.98 | de 0.99 | nl 0.62 | de 0.97 | de 1.00 |
| 05_bern_frage05 | Bern | de 0.91 | de 1.00 | de 1.00 | de 0.93 | de 0.99 | de 1.00 |
| 06_bern_frage06 | Bern | de 0.33 | de 0.94 | de 1.00 | de 0.28 | de 0.96 | de 1.00 |
| 07_wallis_frage07 | Valais | de 0.67 | de 0.98 | de 0.99 | de 0.73 | de 0.94 | de 0.97 |
| 08_wallis_frage08 | Valais | de 0.99 | de 1.00 | de 1.00 | de 0.97 | de 1.00 | de 0.99 |
| 09_innerschweiz_frage09 | Central CH | de 0.96 | de 1.00 | de 1.00 | de 0.99 | de 1.00 | de 1.00 |
| 10_innerschweiz_frage10 | Central CH | de 0.98 | de 0.97 | de 0.98 | de 0.96 | de 0.95 | de 0.97 |

### 3.6 Speed

The Whisper encoder always processes a 30 s window, so its cost is the same for a 1 s "Grüezi" as for a 25 s
question, and it dominates. VAD (about 5 ms per second of audio), the log-Mel features (about 8 ms) and the language
step (about 50–80 ms) are small next to it; a transcript of a 3–5 s turn adds 0.47–0.75 s after the encoder on the CPU (medians).

**CPU, per step** (the sweep, while the team's simulations ran; the load average is stored per clip):

| step (CPU, int8, 8 threads) | n | median ms | p90 ms | min ms | max ms |
|---|---|---|---|---|---|
| VAD, whole clip (4–245 s of audio) | 138 | 55 | 149 | 14 | 886 |
| VAD per second of audio | 138 | 5 | 8 | 2 | 57 |
| log-Mel features of the crop | 676 | 8 | 52 | 0 | 572 |
| encoder pass (30 s window) | 676 | 5613 | 11946 | 2264 | 70053 |
| language step (one decoder step) | 676 | 82 | 174 | 29 | 5700 |
| transcript of the first 3 s of speech, greedy, after the encoder | 32 | 468 | 1068 | 136 | 1647 |
| one pass: features + encoder + language + transcript (3 s, greedy) | 32 | 7690 | 13479 | 2522 | 14110 |
| transcript of the first 3 s of speech, beam 5, after the encoder | 32 | 572 | 1430 | 166 | 1900 |
| one pass: features + encoder + language + transcript (3 s, beam 5) | 32 | 8061 | 15133 | 2795 | 15497 |
| transcript of the first 5 s of speech, greedy, after the encoder | 28 | 484 | 1160 | 182 | 2117 |
| one pass: features + encoder + language + transcript (5 s, greedy) | 28 | 7096 | 12637 | 2632 | 16201 |
| transcript of the first 5 s of speech, beam 5, after the encoder | 28 | 748 | 1877 | 246 | 2532 |
| one pass: features + encoder + language + transcript (5 s, beam 5) | 28 | 7704 | 14514 | 2999 | 17275 |
| transcript of the whole clip (≤ 30 s), beam 5, after the encoder | 52 | 1141 | 2857 | 233 | 5699 |

| load average (1 min) when the clip ran | clips | encoder median ms | min | max |
|---|---|---|---|---|
| 0–12 | 39 | 3626 | 2306 | 16572 |
| 12–20 | 32 | 4576 | 2264 | 22965 |
| 20–30 | 54 | 6247 | 2846 | 18884 |
| 30–max | 13 | 12744 | 4795 | 70053 |

CPU encoder ms: median 5613, min 2264, max 70053; language step median 82; features median 8; load average median 19.2

**CPU encoder micro-benchmark** (`bench_encoder_runs.sh`: the same 3 s crop, 8 threads, int8; default vs
`OMP_WAIT_POLICY=PASSIVE` interleaved, then `CT2_USE_MKL=1`). Run 3 paused our own iGPU job while it ran; the other
roles' jobs kept running in all three. Runs 1 and 2 timed a crop that turned out to be the silence before the speech
(the clip's speech starts at 4.2 s; fixed for run 3): the timings are valid because the encoder cost does not depend on
the content, but their labels are not speech, so the label columns were dropped here.

| file | setting (8 threads, int8) | started | encoder pass, median s | all timed passes s | language step s | unpadded 3 s features, one pass s | load average when it ended (1/5/15 min) | peak RSS MiB |
|---|---|---|---|---|---|---|---|---|
| bench_encoder_run1.jsonl | default (OpenMP spin), 8 threads, run 1 | 19:50:50 | 9.511 | 18.58, 11.59, 7.43, 5.07 | 0.151 | 0.357 | 31.66 / 32.93 / 30.67 | 1638 |
| bench_encoder_run1.jsonl | OMP_WAIT_POLICY=PASSIVE, 8 threads, run 1 | 19:52:14 | 4.785 | 5.02, 4.55, 4.29, 5.06 | 0.055 | 0.635 | 25.49 / 31.29 / 30.20 | 1650 |
| bench_encoder_run1.jsonl | default (OpenMP spin), 8 threads, run 2 | 19:52:42 | 5.378 | 5.3, 5.45, 5.0, 6.46 | 0.063 | 0.268 | 23.68 / 30.32 / 29.91 | 1650 |
| bench_encoder_run1.jsonl | OMP_WAIT_POLICY=PASSIVE, 8 threads, run 2 | 19:53:17 | 5.037 | 4.91, 4.46, 5.17, 5.22 | 0.065 | 0.598 | 21.27 / 29.07 / 29.51 | 1650 |
| bench_encoder_run1.jsonl | CT2_USE_MKL=1 (Intel MKL on this AMD CPU), 8 threads | 19:53:46 | 24.001 | 24.0 | 0.517 | 2.289 | 23.45 / 28.21 / 29.18 | 2654 |
| bench_encoder_run2.jsonl | default (OpenMP spin), 8 threads, run 1 | 19:56:48 | 3.905 | 5.14, 3.93, 3.88, 3.31 | 0.047 | 0.185 | 10.66 / 19.97 / 25.86 | 1649 |
| bench_encoder_run2.jsonl | OMP_WAIT_POLICY=PASSIVE, 8 threads, run 1 | 19:57:14 | 3.386 | 3.61, 3.36, 3.15, 3.41 | 0.041 | 0.214 | 9.44 / 19.07 / 25.44 | 1649 |
| bench_encoder_run2.jsonl | default (OpenMP spin), 8 threads, run 2 | 19:57:36 | 4.454 | 4.47, 4.83, 4.24, 4.44 | 0.048 | 0.212 | 11.65 / 18.63 / 25.09 | 1650 |
| bench_encoder_run2.jsonl | OMP_WAIT_POLICY=PASSIVE, 8 threads, run 2 | 19:58:03 | 4.136 | 5.24, 3.68, 3.44, 4.59 | 0.048 | 0.261 | 14.00 / 18.64 / 24.92 | 1650 |
| bench_encoder_run2.jsonl | CT2_USE_MKL=1 (Intel MKL on this AMD CPU), 8 threads | 19:58:31 | 20.712 | 20.71 | 0.526 | 2.87 | 16.59 / 18.64 / 24.59 | 2818 |
| bench_encoder_run3.jsonl | default (OpenMP spin), 8 threads, run 1 | 20:08:27 | 4.155 | 4.4, 4.0, 3.97, 4.32 | 0.054 | 0.265 | 16.11 / 13.18 / 17.91 | 1657 |
| bench_encoder_run3.jsonl | OMP_WAIT_POLICY=PASSIVE, 8 threads, run 1 | 20:08:53 | 3.961 | 3.82, 3.89, 4.03, 4.71 | 0.055 | 0.643 | 15.32 / 13.20 / 17.79 | 1675 |
| bench_encoder_run3.jsonl | default (OpenMP spin), 8 threads, run 2 | 20:09:21 | 3.985 | 4.4, 3.99, 3.88, 3.98 | 0.048 | 0.251 | 14.86 / 13.31 / 17.68 | 1675 |
| bench_encoder_run3.jsonl | OMP_WAIT_POLICY=PASSIVE, 8 threads, run 2 | 20:09:47 | 3.755 | 5.13, 3.6, 3.91, 3.57 | 0.049 | 0.254 | 15.60 / 13.67 / 17.68 | 1654 |

- `OMP_WAIT_POLICY=PASSIVE` was faster than the default in all six default/PASSIVE pairs. In the four pairs at load
  9–16 the medians were 3.39 vs 3.91 s, 4.14 vs 4.45 s, 3.96 vs 4.16 s and 3.76 vs 3.99 s, 5–13 % faster; PASSIVE
  always ran second, so part of that may be the load changing. The first pair of run 1 (4.8 vs 9.5 s) includes the
  default's slow first passes at load 32.
- `CT2_USE_MKL=1` (Intel MKL instead of oneDNN on this AMD CPU) took 24.0 and 20.7 s for its single pass, 4.5–5 times
  as long as the default and PASSIVE runs just before it, with a peak of 2,654 and 2,818 MiB instead of about 1,650.
  Never set it on this laptop.
- The unpadded pass (features of only the speech, no 30 s window) took 0.19–0.64 s, but see the next table: it gets
  the language wrong.

**Unpadded features** (`bench_unpadded.py`: the same VAD crops as the CPU sweep, 138 clips, language step on the
unpadded features; the padded labels are those of the sweep):

| speech | unpadded: right | padded, same crops: right | same label | unpadded pass ms: median (min, max) |
|---|---|---|---|---|
| 1 s | 10/138 (7%) | 120/138 (87%) | 11/138 (8%) | 247 (155, 590) |
| 2 s | 10/138 (7%) | 137/138 (99%) | 10/138 (7%) | 314 (231, 855) |
| 3 s | 31/137 (23%) | 137/137 (100%) | 31/137 (23%) | 441 (324, 1371) |

Wrong unpadded labels by detected language: en x361, ru x1

At 1 s and 2 s only the 10 English clips came out right: every other clip was labelled English. At 3 s, 21 more
were right. Whisper needs its 30 s window; the cheap pass is not an option.

**iGPU** (whisper.cpp v1.9.6, FP16, Vulkan on the Radeon 780M; whisper.cpp's own `whisper_print_timings`):

| run (iGPU, whisper.cpp FP16, Vulkan on the 780M) | crops | encoder runs | ms per encoder run | other per-run ms | ms per crop, model load excluded | load average |
|---|---|---|---|---|---|---|
| language ID sweep (`-dl`), 160 clips × up to 5 lengths | 785 | 785 | 984 | language step 8.5, log-Mel 17 | 1010 | see log |
| language + transcript of 3 s and 5 s crops, greedy | 31 | 62 | 1336 | decode 10.1 × 648 | 2942 | 14.49 |
| language + transcript of 3 s and 5 s crops, beam 5 | 31 | 62 | 1126 | batch decode 2.3 × 3111 | 2604 | 10.47 |

**iGPU, resident `lid_probs`** (model loaded once, one request per crop over a pipe; this is the per-turn language-ID
cost a service on the iGPU would see; the ASGDTS run had the busiest laptop of the evening):

| run (iGPU, model resident, one request per crop) | crops | language ID per crop: median / p90 / max ms | round trip incl. pipe: median / p90 / max ms | model load ms | load average start / end |
|---|---|---|---|---|---|
| ASGDTS 74 clips, 1 / 2 / 3 / 5 s and whole clip | 318 | 1289 / 1480 / 1845 | 1310 / 1492 / 1850 | 3361 | 36.94 / 33.45 |
| FLEURS + SPC_R + CSS, 160 clips, 1 / 2 / 3 / 5 s and whole clip | 785 | 993 / 1281 / 107812 | 1001 / 1295 / 107834 | 4997 | 3.8 / 4.91 |

The maximum of the FLEURS run (107.8 s) is the one request that was in flight when the run was paused for 106 s
(20:08:27–20:10:13) so that encoder run 3 had the CPU; the next slowest request took 1.58 s.

whisper-cli encodes every crop twice when it is asked to detect the language and transcribe (62 encoder runs for 31
crops): `whisper_full` with `language = auto` calls `whisper_lang_auto_detect`, which runs the encoder, and then
encodes again for the text. `whisper-server` (v1.9.6 source, `examples/server/server.cpp`) adds a third pass when
`verbose_json` asks for language probabilities, unless `no_language_probabilities` is set. On the CPU, faster-whisper
lets the transcript reuse the encoder output of the language step (bench.py does), so a turn costs one pass there.

### 3.7 Memory

| process | what | size |
|---|---|---|
| CPU, faster-whisper int8 + Silero VAD (bench.py) | resident after loading the model | 997.4 MiB |
| | resident after the warm-up pass | 1118.5 MiB |
| | peak resident (VmHWM) over the whole run | 1687.0 MiB |
| iGPU, whisper.cpp (whisper-cli log) | model weights in GPU memory (shared system RAM on the 780M) | 1623.92 MB |
| | KV caches + compute buffers | 283 MB |
| | whisper-cli process, peak resident, transcript run beam 1 | 179.8 MiB |
| | whisper-cli process, peak resident, transcript run beam 5 | 181.2 MiB |

Peak resident memory (VmHWM) of the CPU micro-benchmark processes: 1,638–1,675 MiB with the default backend, 2,654
and 2,818 MiB with MKL. `lid_probs` on the iGPU: 180 MiB peak (read from `/proc/<pid>/status` during the FLEURS run),
like `whisper-cli`.

### 3.8 Transcripts (whole clips up to 30 s, beam 5, in the detected language)

Word error rate against the dataset's text: lower case, punctuation and apostrophes removed, ß = ss, numbers not
normalised. A side result; the CPU run scored en, de, fr and it plus the Swiss German sets.

| clips | metric | error rate | clips | reference words |
|---|---|---|---|---|
| CSS French | WER | 11.5% | 2 | 104 |
| CSS Swiss German (4 dialects) | WER | 25.2% | 8 | 357 |
| FLEURS de_de | WER | 3.5% | 9 | 201 |
| FLEURS en_us | WER | 5.2% | 10 | 212 |
| FLEURS fr_fr | WER | 10.5% | 9 | 258 |
| FLEURS it_it | WER | 1.4% | 9 | 211 |
| SPC_R Swiss German (Bern parliament) | WER | 24.6% | 5 | 280 |

French is inflated by the scoring, not only by the model: the reference spells numbers out ("dix-sept", "cent pour
cent") where Whisper writes "17" and "100%", and names differ ("Giancarlo Fisichella" / "Jean-Carlo Ficciela",
"Mashhad" / "Machad").
Swiss German is scored against the Standard German text of the dataset, so its 25 % includes legitimate wording
differences of the speech-to-Standard-German translation.

## 4. What this means for the build

1. **Gate on speech length and confidence.** Never change the session language on less than 2 s of speech. From
   2 s on, change it when Whisper's top label over its 100 languages has p ≥ 0.7; otherwise keep the current
   language and show the language buttons. Measured: ASGDTS 58 of 73 answered at 2 s and 56 of 64 at 3 s, none
   wrong; FLEURS 129 of 130 answered at 2 s on the iGPU, one wrong (Ukrainian heard as Russian); Swiss German
   parliament and voice messages 25 of 28, none wrong. On 1 s even p ≥ 0.9 let wrong labels through in FLEURS and in
   ASGDTS (Swiss German heard as Dutch at 0.97 and as Portuguese at 0.92; Ukrainian heard as Russian at 0.998). 0
   wrong out of 58 is not 0 %: the one-sided 95 % upper bound is 5 %.
2. **Ukrainian and Russian: ask.** If the top label is `uk` or `ru`, change only from 3 s of speech or at p ≥ 0.9;
   otherwise show both buttons. At 2 s the one Ukrainian clip heard as Russian had p 0.71 (iGPU) and 0.84 (CPU), so the
   0.7 gate passes it; from 3 s on every Ukrainian and Russian crop was right in both runs, except one Russian whole
   clip heard as Ukrainian at p 0.54, which the gate stops.
3. **Below the gate, Germanic labels mean "probably Swiss German".** 16 of the 36 wrong ASGDTS labels at 1 s and
   2 s were Dutch, Norwegian, Danish or Swedish, and 5 were English. If no language has been chosen yet and the gate
   does not pass, start in German and show the buttons rather than guessing one of those.
4. **Decide with the open set; do not renormalise over the hotel's four languages.** The closed set of de, fr, it
   and en answers a few more hotel-language turns (2 s: 68 instead of 66 of 70; ASGDTS 59 instead of 58 of 73, none
   wrong), but it puts guests who speak another language confidently into one of the four: at 2 s 48 of 90 FLEURS
   clips in nine other languages, and still 36 of 90 whole clips. Even as a fallback below the open-set gate it added
   a wrong decision for such a guest (section 3.4). A guest whose language is not one of the four should get "I heard
   Spanish; I can speak German, French, Italian or English" and the buttons.
5. **One encoder pass per turn on the CPU.** Take the language and the transcript from the same encoder output: call
   faster-whisper's `encode()` once, then `model.detect_language()` and `model.generate()` on that output (bench.py
   does this; the transcript then adds 0.47–0.75 s). With stock whisper.cpp, `whisper_full` with
   `language = auto` encodes twice (62 encoder runs for 31 crops), and `whisper-server` adds a third pass for
   `verbose_json` unless `no_language_probabilities` is set. On the iGPU the two passes still cost less than one CPU
   pass (2.6–2.9 s for language and transcript); we did not try to reuse the encoder output inside whisper.cpp.
6. **Run Whisper on the 780M iGPU if whisper.cpp is part of the build; otherwise the CPU at int8.** iGPU: language
   ID from the resident `lid_probs` took a median 0.99 s per turn at load average 3–17 (1.29 s at 28–37), language
   and transcript 2.6–2.9 s with whisper-cli; the encoder no longer competes with the CPU jobs, and the RX 7700S
   stays with Apertus. CPU: one pass of 3.4–4.5 s (medians at load average 9–16) plus 0.47–0.75 s for the text,
   7–8 s per turn at load about 20, and a median pass of 12.7 s (up to 70 s) at load average above 30, when memory
   was short. Tonight's whisper.cpp build lives in a tmpfs scratch folder and is gone after a reboot: rebuild it with
   step 6 of section 7 (7 minutes) into a lasting folder before relying on it.
7. **CPU settings.** Set `OMP_WAIT_POLICY=PASSIVE` when the CPU is shared: it was faster in all six paired runs, by
   5–13 % at load 9–16 (small, and PASSIVE always ran second, so part of it may be the load changing). Never set
   `CT2_USE_MKL=1` on this AMD CPU: 20.7–24.0 s per pass, 4.5–5 times slower, about 1 GiB more memory. Keep the 30 s
   window: unpadded features are ten times cheaper but make Whisper answer English (section 3.6).
8. **Keep one resident model process** and load it at start-up (3.1–6.7 s on the CPU, 3.4–5.0 s for `lid_probs` on
   the iGPU). Memory: about 1.0–1.65 GiB resident on the CPU, or 1.9 GB of shared GPU memory plus a 0.18 GiB process
   on the iGPU. Never load a second Whisper copy: free memory fell to 0.3 GB tonight. `lid_probs` already has the
   shape the privacy rules ask for: audio comes in over a pipe, stays in RAM, and only the language probabilities go
   out.

## 5. Limits of these numbers

- **Read or prepared speech, close microphones.** FLEURS and ASGDTS are read sentences, SPC_R is parliament speech,
  CSS is a read-aloud script. The temi microphone, lobby noise and far-field speech were not part of this run; the
  earlier probe (`research/2026-12-04-win-plan/findings/speech-probe.md`) and `docs/voice/research-robust.md` cover
  noise.
- **The short crops are the starts of longer sentences.** Real short turns are often greetings ("Grüezi",
  "Bonjour"), which may be easier (very typical words) or harder (one word).
- **Small samples.** ASGDTS is 74 clips from 45 speakers; Valais has 2 speakers, Fribourg and Uri 1 each, so their
  rows are anecdotes. "0 wrong" on 58 answered clips has a one-sided 95 % upper bound of 5 %. Basel (BS and BL
  share one label in ASGDTS) is 12 clips from 6 speakers.
- **ASGDTS ran on the iGPU only.** The CPU int8 and iGPU FP16 runs agreed on 132 of 138 labels at 1 s and on every
  label from 2 s to 5 s on the other sets, so the CPU would very probably behave the same.
- **The CPU sweep covered 138 of its 160 clips** (its 80-minute limit ran out on the busy laptop); the subset is
  balanced (9–10 per language) and n is shown in every cell.
- **The laptop was shared.** Every latency was measured with other roles' jobs running (load average 3–49); the
  load is stored with every clip and run. The CPU encoder's median went from 3.6 s at load 0–12 to 12.7 s above 30
  (section 3.6), with single passes up to 70 s while memory was short.
- **The expected label for Swiss German is `de`.** This benchmark does not tell dialects apart and does not try to;
  Hemy only needs the reply language.

## 6. Earlier and related measurements

- **Mac Studio probe** (`research/2026-12-04-win-plan/findings/speech-probe.md`, whisper.cpp, the same 10 CSS clips):
  10 of 10 right on whole clips and on 3 s, 8 of 10 on 1.5 s, every wrong label at p ≤ 0.56; it proposed p ≥ 0.7 on
  at least 3 s. This run agrees on the clips (CSS Swiss German 8/8 from 2 s on) and supports 2 s instead of 3 s.
- **Research role, 24 ASGDTS clips** (`docs/voice/research-swiss.md` 2.3, faster-whisper int8 on the CPU): 8/24
  right at 1 s, 20/24 at 3 s, 23/24 on the whole clip. On the same 24 clips this run got 13/24, 19/20 (4 clips have
  less than 3 s of speech by bench.py's VAD) and 23/24. The
  1 s difference comes at least partly from the VAD: the probe used faster-whisper's VAD with its default options,
  which pad each speech chunk by 400 ms, so its first chunk starts 0.27–0.37 s (median 0.37 s) earlier than with
  bench.py's 30 ms padding, and its "first 1 s of speech" held only about 0.6–0.7 s of speech
  (`vad_pad_check.py`). The two runs agree on the conclusion: no decision on 1 s. The probe's 24 clips (one per
  speaker, 6 of them from Valais) are also harder than the full 74 (13/24 against 48/74 at 1 s here).
- **The bench role's first run** (18:08–18:19 smoke test on the CSS clips, quoted in research-swiss.md): 7/8 Swiss
  German at 1 s, the second Basel message heard as Dutch (p 0.84). This run: 7/8 on the CPU (that message `nl` 0.62)
  and 6/8 on the iGPU (`nl` 0.85, and the first Basel message `fr` 0.26).

## 7. Commands (run from `~/projects/hack-apertus-basel/hemy/`)

```bash
# 0. Python packages into the project venv (versions pinned in the file)
uv pip install --python .venv/bin/python -r src/requirements-voice.txt

# 1. Models into ~/models/hemy-voice (pinned revisions, SHA-256 checked; a second run only verifies).
#    An identical blob already in ~/.cache/huggingface (or HEMY_VOICE_SEED) is copied instead of downloaded.
src/tools/voice/fetch_models.sh
HEMY_VOICE_SEED=~/.local/share/voxtype/models/ggml-large-v3-turbo.bin src/tools/voice/fetch_models.sh --with-ggml
src/tools/voice/fetch_models.sh --with-glotlid          # optional: text language ID (research role)

# 2. Public test audio (git-ignored) and the manifest: FLEURS 13 x 20, SPC_R 50, CSS 10 (about 3 minutes), then
#    ASGDTS 74 (about 25 s: range requests on the 1.6 GB zip; the other manifest lines are kept)
.venv/bin/python -I src/tools/voice/fetch_eval_audio.py --sets fleurs,spc_r,css --per-lang 20 --spc-n 50 --workers 5
.venv/bin/python -I src/tools/voice/fetch_eval_audio.py --sets asgdts

# 3. CPU benchmark (faster-whisper int8, 8 threads) -> src/data/eval/voice/bench_clips.jsonl, bench_summary.json
OMP_WAIT_POLICY=PASSIVE .venv/bin/python -I src/tools/voice/bench.py --threads 8 --per-lang 10 --spc-n 20 \
    --lengths 1,2,3,5,full --pad-audio-lengths "" --stt-n 2 --wer-langs en,de,fr,it --max-minutes 80
#    (re-summarise without re-running: add --summarise-only; continue a stopped run: add --resume)

# 4. CPU encoder micro-benchmark (section 3.6). Runs 1 and 2 (19:50 and 19:56) went to the default output and were
#    renamed; they still cut 1-4 s of the clip, which is silence (the crop is now the first 3 s of speech). Run 3
#    (20:08) ran while our own iGPU job was paused (kill -STOP / kill -CONT on its two processes).
src/tools/voice/bench_encoder_runs.sh            # then: mv src/data/eval/voice/bench_encoder.jsonl .../bench_encoder_run1.jsonl
src/tools/voice/bench_encoder_runs.sh            # then: mv ... bench_encoder_run2.jsonl
HEMY_ENCODER_OUT=src/data/eval/voice/bench_encoder_run3.jsonl HEMY_SKIP_MKL=1 src/tools/voice/bench_encoder_runs.sh 4

# 5. The language step on unpadded features of the same crops as step 3 -> bench_unpadded_clips.jsonl (3 minutes)
OMP_WAIT_POLICY=PASSIVE .venv/bin/python -I src/tools/voice/bench_unpadded.py --threads 8

# 6. whisper.cpp with Vulkan, built in a scratch folder. The system has glslc (shaderc) and the Vulkan loader but no
#    vulkan-headers package, so the header-only Vulkan-Headers and SPIRV-Headers are downloaded next to it.
#    Tonight's build is in /tmp/claude-1000/s/965696757333/scratchpad/voicebench/wcpp (a tmpfs: gone after a reboot).
W=/tmp/wcpp && mkdir -p $W/vh $W/sh $W/src && cd $W
curl -sSLo vh.tgz https://codeload.github.com/KhronosGroup/Vulkan-Headers/tar.gz/refs/tags/v1.4.363
curl -sSLo sh.tgz https://codeload.github.com/KhronosGroup/SPIRV-Headers/tar.gz/refs/tags/vulkan-sdk-1.4.363.0
curl -sSLo wc.tgz https://codeload.github.com/ggml-org/whisper.cpp/tar.gz/refs/tags/v1.9.6
tar xzf vh.tgz -C vh --strip-components=1; tar xzf sh.tgz -C sh --strip-components=1; tar xzf wc.tgz -C src --strip-components=1
cmake -S sh -B sh/build -DCMAKE_INSTALL_PREFIX=$W/prefix -DSPIRV_HEADERS_ENABLE_TESTS=OFF && cmake --install sh/build
cmake -S src -B build -DCMAKE_BUILD_TYPE=Release -DGGML_VULKAN=ON -DGGML_NATIVE=ON -DWHISPER_SDL2=OFF \
    -DWHISPER_BUILD_TESTS=OFF -DWHISPER_BUILD_SERVER=OFF -DVulkan_INCLUDE_DIR=$W/vh/include \
    -DVulkan_LIBRARY=/usr/lib/libvulkan.so -DCMAKE_PREFIX_PATH=$W/prefix \
    -DCMAKE_CXX_FLAGS="-I$W/prefix/include" -DCMAKE_C_FLAGS="-I$W/prefix/include"
cmake --build build -j 6 --target whisper-cli
cd ~/projects/hack-apertus-basel/hemy
#    the resident language-ID program (2 s to compile)
g++ -O2 -std=c++17 -I$W/src/include -I$W/src/ggml/include src/tools/voice/lid_probs.cpp \
    -L$W/build/bin -lwhisper -lggml -lggml-base -Wl,-rpath,$W/build/bin -o $W/build/bin/lid_probs

# 7. iGPU runs on the 780M (ggml Vulkan device 0; the RX 7700S running Apertus is device 1 and stays untouched)
B=$W/build/bin
GGML_VK_VISIBLE_DEVICES=0 LD_LIBRARY_PATH=$B .venv/bin/python -I src/tools/voice/bench_whispercpp.py \
    --cli $B/whisper-cli --per-lang 10 --spc-n 20 --threads 4
for bs in 1 5; do
  GGML_VK_VISIBLE_DEVICES=0 LD_LIBRARY_PATH=$B .venv/bin/python -I src/tools/voice/bench_whispercpp.py \
      --cli $B/whisper-cli --mode stt --stt-n 1 --beam $bs --threads 4 --out-json src/data/eval/voice/bench_wcpp_stt_b$bs.json
done
GGML_VK_VISIBLE_DEVICES=0 LD_LIBRARY_PATH=$B .venv/bin/python -I src/tools/voice/bench_whispercpp.py \
    --cli $B/whisper-cli --sets asgdts --threads 4 --out-jsonl src/data/eval/voice/bench_wcpp_asgdts_clips.jsonl \
    --out-json src/data/eval/voice/bench_wcpp_asgdts_summary.json --log src/data/eval/voice/bench_wcpp_asgdts_whisper-cli.log
GGML_VK_VISIBLE_DEVICES=0 .venv/bin/python -I src/tools/voice/bench_whispercpp.py --mode pipe \
    --cli $B/lid_probs --sets asgdts --threads 4 --out-jsonl src/data/eval/voice/bench_lidpipe_asgdts_clips.jsonl \
    --out-json src/data/eval/voice/bench_lidpipe_asgdts_summary.json --log src/data/eval/voice/bench_lidpipe_asgdts.log
GGML_VK_VISIBLE_DEVICES=0 .venv/bin/python -I src/tools/voice/bench_whispercpp.py --mode pipe \
    --cli $B/lid_probs --per-lang 10 --spc-n 20 --threads 4 --out-jsonl src/data/eval/voice/bench_lidpipe_clips.jsonl \
    --out-json src/data/eval/voice/bench_lidpipe_summary.json --log src/data/eval/voice/bench_lidpipe.log
#    (--out-md FILE also writes the run's own Markdown summary; tonight it went to the scratch folder)

# 8. Section 6: the research role's 24-clip ASGDTS probe against this run, and the VAD padding behind the difference.
#    The probe's per-clip files are in the shared scratch folder (tmpfs): .../scratchpad/results/lid_probe{2,3}.jsonl
.venv/bin/python -I src/tools/voice/vad_pad_check.py /tmp/claude-1000/s/965696757333/scratchpad/results/lid_probe2.jsonl \
    /tmp/claude-1000/s/965696757333/scratchpad/results/lid_probe3.jsonl

# 9. Every table of section 3 (prints Markdown; nothing is re-run)
.venv/bin/python -I src/tools/voice/bench_tables.py
```

## 8. Files

| file | what |
|---|---|
| `src/tools/voice/fetch_models.sh` | model download with pinned revisions and SHA-256 checks (`--with-ggml`, `--with-glotlid`) |
| `src/tools/voice/fetch_eval_audio.py` | public test audio (FLEURS, SPC_R, CSS, ASGDTS) and `manifest.jsonl` |
| `src/tools/voice/bench.py` | CPU benchmark: VAD crops, language ID per length, one-pass transcripts, error rate, memory |
| `src/tools/voice/bench_encoder.py`, `bench_encoder_runs.sh` | CPU encoder micro-benchmark (OpenMP wait policy, MKL, one unpadded pass) |
| `src/tools/voice/bench_unpadded.py` | the language step on unpadded features of the CPU sweep's crops |
| `src/tools/voice/vad_pad_check.py` | section 6: the research probe against this run, and the VAD padding difference |
| `src/tools/voice/bench_whispercpp.py` | iGPU benchmark with whisper.cpp / Vulkan: `whisper-cli` language sweep, `--mode stt` transcripts, `--mode pipe` resident `lid_probs` |
| `src/tools/voice/lid_probs.cpp` | resident whisper.cpp language ID: audio in over a pipe, every language probability out, one encoder pass per request |
| `src/tools/voice/bench_tables.py` | all tables of section 3 from the result files |
| `src/requirements-voice.txt` | Python packages of the voice path |
| `src/data/eval/voice/manifest.jsonl` | one line per clip: set, path, expected language, reference text, canton (ASGDTS), licence, source, SHA-256 |
| `src/data/eval/voice/bench_clips.jsonl`, `bench_summary.json` | CPU run: per clip and summary |
| `src/data/eval/voice/bench_encoder_run1.jsonl`, `_run2.jsonl`, `_run3.jsonl` | CPU encoder micro-benchmark, one line per setting and run |
| `src/data/eval/voice/bench_unpadded_clips.jsonl` | unpadded language step per clip and length, with the padded label next to it |
| `src/data/eval/voice/bench_wcpp_clips.jsonl`, `bench_wcpp_summary.json`, `bench_wcpp_whisper-cli.log` | iGPU language sweep (FLEURS, SPC_R, CSS): per clip, summary, whisper.cpp timings |
| `src/data/eval/voice/bench_wcpp_stt_b1.json`, `bench_wcpp_stt_b5.json` | iGPU language + transcript of 3 s and 5 s crops, greedy and beam 5 |
| `src/data/eval/voice/bench_wcpp_asgdts_*`, `bench_lidpipe_asgdts_*` | ASGDTS on the iGPU: `whisper-cli` (top label) and `lid_probs` (all probabilities, per-request timing) |
| `src/data/eval/voice/bench_lidpipe_clips.jsonl`, `bench_lidpipe_summary.json`, `bench_lidpipe.log` | FLEURS, SPC_R and CSS through `lid_probs` on the iGPU (closed sets of section 3.4, per-request timing) |
| `src/data/eval/voice/audio/` | the test audio (git-ignored, about 470 MB) |
| `~/models/hemy-voice/` | the models (outside the repo; `MANIFEST.txt` lists source and revision) |
