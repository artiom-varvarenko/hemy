# Voice: robustness, language fusion and screen design

Research note for role "robust" (workflow `hemy-voice-v1`). Hack Apertus Basel, team SPARK, Fri 4 Dec 2026, written 18:20–18:31 CET by Claude Code. Probe figures are a snapshot from 18:30.

**Scope.** This note covers four things:
- how Hemy picks the reply language reliably from one guest's speech, with dialects, short answers, lobby noise and an average microphone;
- how the signals are fused and when the language may change;
- what a WebView on the robot can do;
- what the screen shows.

The sibling notes cover models and licences in general (`docs/voice/research-models.md`), Swiss German data and evaluation (`docs/voice/research-swiss.md`) and text-to-speech. This note lists only what the decision rule and the screen need.

**Marks used in this note.**
- **[checked]**: I opened the source today. The exact location is in section 10.
- **[community]**: I opened the source today, but the figures are self-reported and not peer-reviewed.
- **[local]**: measured on this laptop today. It is preliminary.
- **[memory]**: from prior knowledge. I did not re-open it today.
- **[guess]**: a starting value that the dev set must calibrate.

---

## 0. The answer in ten points

1. **Decide the reply language, not the dialect.** There are five classes: Deutsch, English, Français, Italiano and *other*.
   - Swiss German, Austrian and Bavarian map to Deutsch, Swiss French to Français, and Ticino Italian to Italiano.
   - The dialect matters only for choosing the speech-to-text model and for an optional "Grüezi".
2. **All German replies use Swiss spelling** (ss, never ß), because the hotel is in Basel. A mix-up between Swiss German and Standard German then costs nothing, so dialect detection is a bonus and not a risk.
3. **Never trust one raw score.** Whisper's language probability is the main signal, but it is unreliable on short dialect audio. A teammate's probe that is still running gives these preliminary [local] figures (Whisper large-v3-turbo on 24 Swiss German clips from five cantons, ASGDTS, snapshot 18:30):
   - Whisper's top guess was German in **8 of 24 clips at 1 s**, 20 of 24 at 3 s and 23 of 24 on the full clip.
   - Most wrong guesses had low probability (0.23–0.54), but some were confident: Polish 0.93, Dutch 0.89 and English 0.80 at 1 s, and Dutch 0.94 at 1.5 s in an earlier run.
   - At 3 s and on full clips, every wrong guess had p < 0.5. Right guesses were often unsure too: p(de) went as low as 0.23 at 1 s and 0.52 on a full clip.
4. **Gate first, decide second.** No language decision is made in these cases:
   - less than 1 s of speech;
   - too much noise for the speech level;
   - text that looks like a Whisper hallucination;
   - turns that are only a room number, a name or "hello".
5. **Fuse calibrated signals.** Whisper's language ID is the main signal. The others are:
   - a second decode in the runner-up language, when the two are close;
   - text language ID as a consistency check;
   - Apertus as the judge, only when the signals disagree;
   - an explicit request ("English please"), which overrides everything.
   The weights and the temperature are fitted on a dev set. Raw probabilities are never multiplied, because the signals are correlated (section 2.8).
6. **The language is sticky.** A hidden-Markov filter allows a 5 % chance of a change per turn.
   - One turn switches only with overwhelming evidence (a likelihood ratio of about 700 or more).
   - Two turns in a row need about 27 each.
   - "English please" switches at once and locks the choice.
7. **When unsure, ask** with two big buttons labelled in their own languages. Never guess silently, and never change language in the middle of a reply.
8. **Speaker focus with one average microphone comes from the interaction, not from signal processing.**
   - Tap-to-talk, Silero VAD end-pointing, and a signal-to-noise gate with "please come a little closer".
   - Half-duplex: no listening while Hemy speaks. Turns are short.
   - No target-speaker extraction. It needs a voiceprint, which our privacy rule forbids.
9. **On the robot, a WebView opens the microphone only on https or http://localhost.**
   - `adb reverse` or a locally trusted certificate solves this.
   - Chrome 106 has every audio API we need.
10. **Prove it with numbers, each with a 95 % interval on a held-out set** (section 7):
    - accuracy by speech duration;
    - wrong-language-reply rate;
    - ask rate;
    - unwanted switches per session;
    - calibration error before and after;
    - latency.

---

## 1. What must hold

- **Helbling, workshop recording** (`recordings/2026-12-04-1034-...-20261204_3.md`) [checked] S1:
  - 25:01: "the microphone itself is not the best one";
  - 25:07: "you have a lot of people talking";
  - 25:11: "focus more on the one speaker";
  - 25:16: "these are the things that are not well done";
  - 25:44–25:52: extra microphones or "big ears" are possible, but "it all comes with trusts in the end" (an automatic transcript; probably "costs");
  - 41:17: "The voice should be something that represents the hotel".
- **Helbling's earlier Hemy challenge (START Hack 2025, a restaurant waiter)** listed "noisy environments, background voices" as not working. Its rubric gave 15 % to "isolate main voice" and asked for at most 0.5 s per sample on consumer hardware. The winner was praised for "noise-resilient voice interactions" and a "fully local" approach. Source: team research `research/2026-12-02-idea-scan/findings/ws06-helbling.md`, not re-opened today. Noise robustness is a known pain point for them.
- **Captain, 17:52:** detect the spoken language, dialects included, and reply in it automatically. The track partner called this hard to make reliable.
- **Rules** (NOTES.md "Rules"):
  - Apertus does the core task.
  - At runtime only open-weights supporting models are allowed (speech-to-text, TTS, language ID, embeddings).
  - Everything runs offline on the laptop. No cloud, and no browser `speechSynthesis`/`SpeechRecognition`.
  - Every model is listed with its version and role.
  - Licences: prefer MIT, Apache, BSD, CC-BY or CC0. Flag NC, GPL and SA.
- **Privacy:**
  - Audio stays in RAM and is never stored.
  - No speaker identification and no voiceprint.
  - Nothing is inferred except the language.
  - The booking's language is never used before the guest is verified.
  - NIST SP 800-63B-4: "Biometric comparison based on voice SHALL NOT be used". This is quoted in NOTES.md, where another session opened it today. I did not re-open it.

---

## 2. How spoken language ID fails: the evidence

### 2.1 Short utterances (1–3 s)

| Evidence | Numbers | Mark |
|---|---|---|
| VoxLingua107 paper, Table 3: ResNet x-vector, 107 languages, in-domain YouTube speech | Error **12.3–13.4 % below 5 s** vs **6.1–6.6 % at 5–20 s** | [checked] S3 |
| Same paper, Table 6: their ResNet34 trained on the YouTube data, tested on LRE07 telephone speech (14 languages), C_avg (×100) | **3 s: 9.39–10.58**; 10 s: 3.14–3.33; 30 s: 1.72–1.90 | [checked] S3 |
| Whisper paper, FLEURS language ID (full read sentences) | 64.5 % zero-shot over 102 languages; **80.3 %** on the 82 languages it has training data for. No breakdown by duration | [checked] S2 |
| AWS Transcribe streaming language ID | "requires a minimum of one second of speech" | [checked] S13 |
| Pairwise choice between two of 20 languages, FLEURS test | **77.2 % at 1 s, 92.1 % at 2 s**, 99.7 % on whole utterances. whisper-tiny's own guess: 89.2 % at 2 s | [community] S5 |
| whisper-base language ID restricted to 25 languages, 19 FLEURS languages | 94.6 % at 10 s, 99.9 % at 30 s | [community] S6 |
| Anuvani-LID (2026, Indian languages) | At 1 s the best model reaches 0.764 macro-F1 on FLEURS; two audio LLMs reach 0.52 and 0.14 | [checked] S7 |
| Teammate probe (still running; snapshot 18:30): Whisper large-v3-turbo int8 on CPU, 24 Swiss German ASGDTS clips (BE 4, ZH 4, VS 6, BL 6, GR 4), first N s of VAD speech | Top-1 = German in **8/24 at 1 s** (33 %, Wilson 95 % CI 18–53 %), **20/24 at 3 s** (83 %, 64–93 %), **23/24 on the full clip** (96 %, 80–99 %). Wrong at 1 s: en ×4, nl ×3, bg ×2, hu, fr, ko, pl, ja, sv, tr. Most had p 0.23–0.54, but **pl 0.93 (BL), nl 0.89 (GR) and en 0.80 (BL) at 1 s** were confident, as was **nl 0.94 at 1.5 s** (AG, earlier run). At 3 s: sl 0.49, nl 0.49, sv 0.47, no 0.34. Full: sv 0.47 (VS) | [local] S48 |

**Consequences for Hemy:**
- Below 1 s of speech: no language decision.
- 1–2 s: weak evidence. It can start a session only tentatively. One such turn never switches a session; it takes three in a row (section 4.5).
- From 2 s: normal evidence.
- The first question should invite a sentence ("How can I help you tonight?"), not a yes or no.

### 2.2 Close relatives and dialects

- **VoxLingua107: the most common errors are between close relatives** [checked] S3:
  - Urdu→Hindi, Spanish→Galician, Norwegian→Nynorsk, Dutch→Afrikaans, Estonian→Finnish;
  - also English→Welsh, which the authors attribute to bad Welsh data.
- **Whisper's own data** had English audio "mis-classified as Welsh by the language identification system" [checked] S2.
- **Swiss German is not one of Whisper's languages.** There is no `gsw` among the 100 language codes in faster-whisper 1.2.1 [checked] S49.
  - The output is "a speech translation into Standard German".
  - Zero-shot WER of large-v3: 29.5 % on SPC, 23.0 % on STT4SG-350 and 23.0 % on SwissDial [checked] S28.
  - Vanilla Whisper "frequently produces Standard German approximations, English interpolations, or hallucinated outputs" on dialect [checked] S29.
- **Rejecting a close relative is harder than rejecting an unrelated language.**
  - Rejection by maximum softmax probability: AUROC 0.89–0.91 for unrelated languages, but 0.84 for a close relative [checked] S7.
- **Text language ID on single words fails often.**
  - Lingua (75 languages), German: 74.2 % on single words, 93.9 % on word pairs, 99.7 % on sentences.
  - The errors go to Dutch, Danish and English [checked] S18.

**Consequences for Hemy:**
- Map dialects to reply languages.
- A short turn that lands on a dialect trap (nl, af, yi, no, nn, sv) never moves a session away from German without a second opinion (sections 4.1 and 4.3).
- Dutch stays "other": Dutch guests were 2.9 % of Basel hotel arrivals in 2025 (section 4.9).

### 2.3 Code-switching ("Merci, ich ha min Schlüssel verlore")

- **Swiss German speakers say "Merci".** Duden labels it "besonders schweizerisch" for "danke" [checked] S37. That sentence is German with a Swiss loanword, not French.
- **The tools decide per turn, not per word:**
  - Whisper predicts one language token per 30 s window [checked] S2.
  - Azure: continuous language ID "doesn't support changing languages within the same sentence" [checked] S11.
  - AWS single-language mode transcribes the non-dominant language incorrectly [checked] S13.
- **Prompting can help code-switched ASR.** Changing Whisper's special tokens improved three zero-shot tasks, code-switched ASR among them, by 10–45 % [checked] S36. Not needed here.

**Consequences for Hemy:**
- Decide once per turn and reply in the turn's main language.
- One foreign word never switches the language. Stickiness (section 4.5) absorbs it.

### 2.4 Names, numbers and greetings

- **These turns carry no language evidence.**
  - Room numbers come out as digits, and names are language-neutral.
  - "Hallo", "Hello", "Ciao", "Salü", "Merci", "OK" and "Sorry" are used across our four languages.
- **Whisper on Swiss German** rendered "viertel nach sechs" as "4.15 Uhr" and misheard "Forchbahn" as "Furchtbahn" [checked] S28.

**Consequences for Hemy:**
- These turns are flagged "no content" and cannot move the language (section 4.2).
- Numbers are always confirmed by a tap ("Zimmer 214 – stimmt das?").

### 2.5 Accents

- **The SpeechBrain VoxLingua107 ECAPA card warns about accents and children:**
  - "it doesn't work well on speech with a foreign accent" (subjective);
  - "Probably it doesn't work well on children's speech" [checked] S4.
- **ECAPA and NVIDIA AmberNet on meeting audio:**
  - Both scored 0.986 on FLEURS at 10 s.
  - On AMI meeting windows they scored about 0.86, taking accented English for Dutch or Danish [community] S6.
- **I found no published Whisper language-ID figure on accented speech.** This must be measured.
- **Accented English is a case where the reply language is the guest's choice.**
  - A German speaker who talks English wants English. The acoustic ID may still lean towards German.
  - The runner-up decode plus Apertus reading both versions resolves this (section 4.3).

### 2.6 Noise, lobby talk and distance

- **Whisper degrades as noise rises.**
  - The test added "pub noise" ("ambient noise and indistinct chatter typical in a crowded restaurant").
  - Below 10 dB SNR the 14 LibriSpeech-trained models compared do worse than Whisper, but Whisper also degrades [checked] S2.
  - This is English ASR word error on LibriSpeech. The paper gives no language-ID figure under noise.
- **Hallucinations:**
  - "roughly 1% of audio transcriptions contained entire hallucinated phrases or sentences". They occur more often with long non-vocal stretches [checked] S30.
  - Non-speech audio triggers "a set of hallucinations that appear frequently". A bag-of-hallucinations filter removes them [checked] S31.
  - Three of 20 decoder heads cause over 75 % of the hallucinations on UrbanSound [checked] S32.
- **Decoding safeguards from the Whisper paper** [checked] S2; faster-whisper 1.2.1 uses the same defaults [checked] S49:
  - Retry at a higher temperature when the average log-probability is below −1 or the gzip compression ratio is above 2.4.
  - Treat the window as silence when the no-speech probability is above 0.6 and the average log-probability is below −1.
- **Speech enhancement can hurt ASR.**
  - Enhancement artifacts are "the main cause of performance degradation" [checked] S33.
  - MetricGAN+ denoising made semantic WER worse in all 40 tested configurations, on four ASR systems including Whisper [checked] S34.

**Consequences for Hemy:**
- No denoiser in front of Whisper unless the benchmark shows a gain.
- Gate on SNR.
- Drop known hallucination phrases.

### 2.7 Children

- **Whisper large-v3 zero-shot WER on children's English:** 12.6 % on MyST test and 19.9 % on OGI test [checked] S35. I found no adult figure in the same paper.
- The ECAPA card also warns about children [checked] S4.
- Helbling says children use the robot (NOTES.md, workshop 09:32–11:00).

**Consequences for Hemy:** expect more "ask" screens for children. Every voice step has a tap alternative.

### 2.8 Failure modes of our own design

- **Self-hearing.** If the microphone is open while Hemy speaks German, language ID hears German and reinforces it. Hence half-duplex (section 5.1).
- **Correlated "independent" opinions.**
  - Whisper's training language targets were "sourced from" a detector fine-tuned on VoxLingua107 [checked] S2. Whisper and a VoxLingua107 ECAPA therefore share lineage.
  - The transcript's language follows the language token Whisper chose, so text language ID on that transcript largely repeats Whisper.
  - So the fusion learns its weights. Text language ID is mainly a consistency check: it catches "English interpolations" and nonsense in a forced language.
- **Session carry-over.** The next guest must not inherit the previous guest's language. That is a usability bug and a privacy leak (it shows the previous guest's language), so the state is reset at the end of every session.
- **Whispering at 1 a.m.** Guests may whisper so as not to wake others. I found no measurement of Whisper's language ID on whispered speech. This is a risk to test.

---

## 3. How products do it

| Product | Design | Mark |
|---|---|---|
| Google Assistant, bilingual mode (Aug 2018) | The user picks 2 of 6 languages. LangID runs alongside **two monolingual recognisers in parallel**. A ranker weighs LangID probabilities, recogniser confidence and user preferences. Once confident, the system stops feeding the losing recogniser | [checked] S8 |
| Alexa multilingual mode (2019) | Pairs (en/es US, en/fr Canada, en/hi India). "Alexa will automatically understand the language from user-spoken utterances and respond in the same language" | [checked] S10 |
| Amazon research (Chandak et al. 2020) | Combining acoustic language ID with embeddings of the ASR hypotheses cut the error by **up to 50 % relative**. A streaming early decision came on average 1,500 ms in for more than half of the utterances | [checked] S9 |
| Azure Speech | **Up to 4 candidates** at the start or 10 continuous. It "returns one of the candidate languages provided even if those languages weren't in the audio". No switch within a sentence | [checked] S11 |
| Google Cloud Speech-to-Text | Up to 3 alternative languages. With fewer listed, "the higher the likelihood" of the right one | [checked] S12 |
| AWS Transcribe | At least 2 options and one dialect per language. At least 1 s of speech. A wrong candidate set gives a confident wrong transcript | [checked] S13 |
| temi SDK (the robot's own) | `setAsrLanguages`: "Max. 3 extra languages". From version 132 `onAsrResult` returns text and language. The ASR provider is not documented, so we treat it as closed and cloud-based, which rule 3 does not allow | [checked] S14 |

**The common pattern:**
- a **small candidate set**;
- **parallel recognisers or language ID combined with ASR confidence**;
- an early commit.

What they lack, and we add, is an explicit "other" class and the "ask with buttons" step.

---

## 4. Decision design

### 4.1 Classes and mapping

Whisper large-v3-turbo returns a probability for each of its languages. faster-whisper 1.2.1 has `detect_language(...) -> (lang, p, all_language_probs)` [checked] S49. Fold these into five classes:

| Class | Whisper labels folded in | Why |
|---|---|---|
| `de` | de, lb | Luxembourgish is a close relative, so Alemannic audio may land there [guess], and Luxembourgers read German. To verify on the dev set |
| `en` | en, cy | English→Welsh is a documented confusion (S2, S3) |
| `fr` | fr | |
| `it` | it | |
| `other` | everything else | Keep its top label (`other_top`) to show its name and the apology |

**Dialect traps:** `nl`, `af`, `yi`, `no`, `nn`, `sv` and, for accented English, `da`. All of them are Whisper language codes (Frisian and Romansh are not) [checked] S49. In the [local] probe, Swiss German landed on nl at 1–3 s, on no, sv or sl at 3 s, and on sv for one full Valais clip.
- They are *not* folded into `de` or `en`, because Dutch, Nordic and Afrikaans guests exist.
- When one of them is the top label on a turn under 3 s, the runner-up decode is mandatory (4.3).
- At 1 s the wrong labels in the probe were scattered (en, nl, bg, hu, fr, ko, pl, ja, sv, tr), so the duration cap (G4), not the trap list, carries the load there.
- The list is a [guess], to be confirmed from the dev-set confusion matrix.

### 4.2 Gates (before any decision)

| Gate | Test | Initial value | If it fails |
|---|---|---|---|
| G0 length | Cut the turn | 10 s maximum [guess] | Use the first 10 s |
| G1 speech present | Silero VAD speech total | ≥ 0.30 s [guess] | "I didn't hear anything" |
| G2 level | SNR = 90th percentile of the frame level in VAD-speech frames minus the 10th percentile of non-speech frames | Below 6 dB: no decision. 6–10 dB: weak [guess] | "Please come a little closer" |
| G3 decoding sanity | Compression ratio ≤ 2.4; not (no-speech > 0.6 and average log-probability < −1.0); no bag-of-hallucination phrase | Whisper defaults (S2, S49) | "Sorry, I didn't catch that" |
| G4 evidence cap by duration | VAD speech duration | < 1.0 s: cap 1 (no update). 1.0–2.0 s: cap 10. ≥ 2.0 s: cap 1000 [guess] | — |
| G5 content | At least 2 tokens that are not digits, a single name or a shared word (hallo, hello, hi, ciao, salut, salü, merci, ok, sorry, pardon, ja, yes, oui, sì, no, nein, non, bye, tschüss). A language-specific greeting (Grüezi, Guten Abend, Bonsoir, Buonasera, Good evening) counts as content | Cap 3 if it fails [guess] | — |

- **Hallucination phrases** to seed the bag [memory, to be extended from S31's list]: "Untertitel der Amara.org-Community", "Untertitel im Auftrag des ZDF", "Vielen Dank fürs Zuschauen", "Thanks for watching", "Sous-titres réalisés par la communauté d'Amara.org", "Sottotitoli creati dalla comunità Amara.org".
- **Noise floor.** Measure it from the first 150–250 ms after the tap and from pauses, never from audio before the tap. "Hemy only listens while the ring is lit" must stay literally true.

### 4.3 The signals

| ID | Signal | How | Cost | Role |
|---|---|---|---|---|
| A | Whisper language ID | `detect_language(audio, vad_filter=True)` on the trimmed speech, then folded into 5 classes (4.1) | One encoder pass; the transcription needs it anyway | Main signal |
| D | Runner-up decode | Only if the top two classes are within the margin m_D, or the top label is a dialect trap: transcribe in both languages. Feature Δ = difference of the average log-probability per token | One extra decode, only on close turns | The Google and Alexa "parallel recognisers" pattern (S8, S9) |
| T | Text language ID | GlotLID v4, label set restricted with CustomLID to {deu, gsw, eng, fra, ita, roh, ltz, nld, …}, run on each decode's text | Milliseconds | Consistency and veto: catches English interpolations and nonsense in the forced language. It cannot see Swiss German on Whisper output, because that text is already Standard German (research-swiss.md) |
| J | Apertus judge | One label call with both readings (prompt below). Only when the fused maximum is below θ_judge, or A and D disagree | ~0.3–1 s [guess], one shared slot | Semantics: which reading makes sense in a hotel |
| E | Explicit request | Regex over both readings ("auf Deutsch", "in English", "en français", "in italiano", "do you speak …", "sprechen Sie …", "parlez-vous …", "parla …", language names). Only on short turns or with please/question forms; J catches paraphrases | ~0 | Override, then lock |
| V | Swiss German head (optional) | Logistic regression on Whisper's language log-probability vector, or on the pooled encoder state. Trained on ASGDTS (MIT, S47) against FLEURS de (CC-BY-4.0, S46), with speaker-disjoint splits | ~0 | Variety label only (speech-to-text model, greeting). Never the canton |
| A2 | ECAPA VoxLingua107 (optional) | SpeechBrain `classify_batch` | Adds torch, 85 MB | A second acoustic opinion. Add it only if the dev set shows a gain, because it shares lineage with A (2.8) |

**Prompt for J** (label-call settings as in CONTRACT §4: `max_tokens 4`, `temperature 0`, `logprobs`, `top_logprobs 8`, thinking off, 4 s timeout, fallback = ask with buttons):

```text
System: You choose the language in which a hotel robot answers a guest. Answer with one letter only.
User:   Speech-to-text gave two readings of the same short recording (errors possible).
        Reading 1 (as <lang1>): «...»
        Reading 2 (as <lang2>): «...»
        The conversation so far was in: <current or "none">.
        In which language does the guest want the answer?
        A) English  B) Deutsch  C) Français  D) Italiano  E) another language  F) unclear
```

When the signals disagree, Apertus decides which reading makes sense. That keeps the language choice with Apertus (rule 1) in exactly the hard cases.

### 4.4 Calibration and fusion

For each class c:

```text
s_c = w_A · log p̃_A(c) + w_D · D_c + w_T · log p_T(c) + w_J · log p_J(c) + b_c
P(c | turn) = softmax_c(s_c)
```

- **p̃_A** is Whisper's folded probability after temperature scaling with temperature T_A. Temperature scaling is a one-parameter fit that "is surprisingly effective" (S16).
- **D_c** is +Δ/2 for the first decoded class, −Δ/2 for the second and 0 for the others.
- **Missing signals contribute 0.** Train with random dropout of D, T and J so that the weights stay valid when those signals are not computed.
- **Fitting.** w and b are fitted by multinomial logistic regression on the dev set. This is score fusion with logistic regression, the standard calibration in language recognition (Brümmer & van Leeuwen 2006, S17; bibliography only, not re-read).
- **Weights are learned because the signals are correlated** (2.8). A fixed product would count Whisper twice.
- **Calibration helps in practice:** one temperature lowered the expected calibration error of an LID model from 0.054 to 0.008 [checked] S7.
- **Starting values until the dev set exists** [guess]: T_A = 2, w_A = 1, w_D = 0.5, w_T = 0.3, w_J = 1, b = 0.

### 4.5 Sticky language: a forward filter

The conversation language is a hidden state over K = 5 classes. Between turns it changes with probability ε (spread evenly over the other classes). Each turn multiplies in the turn's likelihood. The likelihood ratio of a new class against the current one is clipped by the evidence cap from G4 and G5:

```text
prior_t(l) = Σ_k post_{t-1}(k) · (1-ε if k = l else ε/(K-1))
L_t(c)     = min(P(c|turn) / P(cur|turn), cap)   for c ≠ cur;   L_t(cur) = 1
post_t(l) ∝ prior_t(l) · L_t(l)
```

**Worked numbers** for a settled session with ε = 0.05 and K = 5. Computed with `sticky.py`, which is printed at the end of the appendix [checked].

| Evidence for the new language (likelihood ratio per turn) | P(new) after 1 turn | after 2 turns |
|---|---|---|
| 10 (the most a weak 1–2 s turn can give) | 0.112 | 0.572 |
| 11 (an accented turn: p_en 0.9 vs p_de 0.08) | 0.125 | — |
| 30 | 0.275 | 0.918 |
| 100 | 0.559 | 0.991 |
| 711 | 0.900 | 1.000 |

- **One turn needs LR ≥ 79 to reach 0.5 and ≥ 711 to reach 0.9.**
- **Two turns in a row need ≥ 26.9 each to reach 0.9.**
- **Weak 1–2 s turns (cap 10):** 0.112, then 0.572 (the offer chip appears), then 0.924 (switch) after three in a row.
- **Turns without content (cap 3):** 0.037, 0.128, 0.315, then 0.571 after four in a row. Four such turns reach only the offer chip.

So one "Merci", one accented sentence or one bystander remark never flips the language. Two clear sentences in the new language do.

### 4.6 The rule

```python
def decide(turn, st):                     # st: {lang, post[5], locked, tentative_turns, turns}
    if turn.speech_s < 0.30:            return ui("no_speech")                     # G1
    if turn.snr_db < SNR_MIN:           return ui("come_closer")                   # G2
    if turn.garbage:                    return ui("not_understood")                # G3
    req = explicit_request(turn)        # E (regex), confirmed by J only if ambiguous
    if req in SUPPORTED:                return set_lang(st, req, locked=True, confirm=True)
    if req == "other":                  return unsupported(st, turn.other_top)
    cap = 1 if turn.speech_s < 1.0 else (10 if turn.speech_s < 2.0 else 1000)    # G4
    if not turn.has_content:            cap = min(cap, 3)                          # G5
    P = fuse(turn)                      # A (+D, T when computed) -> calibrated 5-class posterior
    if needs_judge(P, turn):            P = fuse(turn, judge=apertus_label(turn))  # J, rare
    top, p = argmax(P)

    if st.lang is None:                                       # session start, flat prior
        if cap == 1:                    return ask4(st)       # < 1 s of speech: four buttons, Hemy silent
        if top == "other" and P["other"] >= TH_OTHER:          # apology in X only on >= 2 s of speech;
            return unsupported(st, turn.other_top) if cap == 1000 else ask4(st)  # 1 s of Swiss German came out pl 0.93
        if p >= TH_START:               # weak or content-free start ("Hallo?", 1.2 s) stays tentative:
            return set_lang(st, top, tentative=(cap < 1000))  #   st.post = P, EPS_TENT for 2 turns, chip highlighted
        if p >= TH_ASK:                 return ask2(st, top2(P))          # two big buttons
        return ask4(st)

    post = sticky_step(st.post, P, cap, eps=EPS_TENT if st.tentative_turns else EPS)
    new, q = best_other_than(post, st.lang)
    if st.locked:                       # explicit choice: never auto-switch, only offer
        return keep(st, offer=new if q >= TH_SWITCH else None)
    if q >= TH_SWITCH:
        if new == "other":              return unsupported(st, turn.other_top)
        return switch(st, new, confirm=True)                  # at the turn boundary, never mid-reply
    if q >= TH_OFFER:                   return keep(st, offer=new)        # non-blocking chip
    return keep(st)
```

**After every decision:**
- Apertus writes the reply in `st.lang`.
- The output guard checks it (4.10).
- TTS uses that language's voice for the whole reply.
- The language state lives only in the session and is wiped at goodbye or idle timeout.

### 4.7 Thresholds to calibrate

| Name | Meaning | Start [guess] | Calibrated so that (on the dev set) |
|---|---|---|---|
| TH_START | Accept the first language without asking | 0.85 | Wrong first language ≤ 1 % on turns ≥ 2 s |
| TH_ASK | Below this, four buttons instead of two | 0.55 | Four buttons appear on ≤ 5 % of turns ≥ 2 s |
| TH_OTHER | Go to the unsupported path (only on turns with ≥ 2 s of speech; shorter turns get the four buttons) | P(other) ≥ 0.60 and the top other label ≥ 0.50 | False "unsupported" for de/en/fr/it speakers ≤ 0.5 % |
| EPS | Switch probability per turn, settled session | 0.05 | 0 unwanted switches in the scripted code-switch dialogues |
| EPS_TENT | First two turns after a weak start | 0.30 | A wrong tentative start is corrected by the next full sentence |
| TH_SWITCH / TH_OFFER | Posterior needed to switch, or to show "Continue in X?" | 0.90 / 0.50 | — |
| Caps | Evidence cap by duration | 1 / 10 / 1000 | Accuracy-by-duration curve |
| m_D | Margin that triggers the runner-up decode | Top-2 gap < 0.5, or a dialect-trap top label on a turn < 3 s | Decode cost on ≤ 20 % of turns |
| θ_judge | Call Apertus when the fused maximum is below this | 0.85 | Judge on ≤ 15 % of turns |
| SNR_MIN / weak | Gate G2 | 6 / 10 dB | Measured with the robot or laptop mic at 0.5, 1 and 2 m |
| T_A | Whisper temperature | Fitted | ECE ≤ 0.03 after scaling |

**Selection.**
- Fit T and w first.
- Then grid-search the thresholds to minimise the ask rate, under the constraint that the wrong-language-reply rate stays ≤ 1 % on the dev set within each duration bucket.
- Report everything on a separate test set (section 7).
- If the robot's microphone differs from the dev audio, re-fit only T_A and the SNR gate on 30–50 recordings made with that microphone.

### 4.8 Swiss German and other varieties

| Spoken | Reply | Spelling | Extra |
|---|---|---|---|
| Swiss German (any canton) | `de` | Swiss (ss) | Speech-to-text: use the Swiss German model if the sibling benchmark shows it beats base Whisper on dialect without hurting Standard German. "Grüezi" or "Merci vielmal" only if V ≥ 0.9 (optional). Never name a canton |
| Standard German (DE, AT, CH) | `de` | Swiss (ss) | — |
| Austrian, Bavarian | `de` | Swiss (ss) | No regional greeting (a wrong guess sounds odd) |
| Swiss French | `fr` | — | — |
| Ticino Italian | `it` | — | — |
| Romansh | Not among Whisper's language codes [checked] S49 → four buttons | — | Romansh speakers also speak German |
| Luxembourgish | `de` (folded) | Swiss (ss) | To verify |

On screen, Swiss German shows as "Deutsch", with the small line "Schweizerdeutsch erkannt – Antwort auf Hochdeutsch" when V ≥ 0.9. That is honest and shows the dialect work during the demo.

### 4.9 Unsupported languages ("detected X → offer the four, said in X if possible")

- **Which languages to prepare.** Basel's own statistics give the list (dataset 100414, CC BY 4.0, 2025, all hotels, 907,235 arrivals) [checked] S38:
  - Switzerland 41.4 %, Germany 13.7 %, USA 8.1 %, UK 5.5 %, France 3.9 %, Italy 3.0 %, **Netherlands 2.9 %, Spain 2.6 %, Turkey 1.5 %**, Belgium 1.2 %, Austria 1.0 %, Poland 0.9 %, China 0.8 %, Portugal 0.8 %, Romania 0.7 %.
  - Country is not language, but this is the best open prior for which apology lines to prepare. It is aggregated, never per guest.
- **Prepare one line per language, at development time:** "Sorry, I speak English, German, French and Italian." Prepare it for nl, es, tr, pl, pt, zh, ro, da, sv, hu, ja, ko, ar, ru, uk, written in that language. Each line is checked by a native speaker where possible and stored as fixed strings (no runtime translation).
- **Show the language's own name** (autonym, e.g. "Nederlands", "Español", "Türkçe"), never a flag.
- **Speak the line in X** only if a licence-clean voice for X exists (sibling TTS note). Otherwise show it in X and speak it in English.
- **Then show the four big language buttons**, plus "Call the night manager".

### 4.10 Output-language guard (the reply must be in the decided language)

- Run GlotLID on Apertus's reply.
- If the top label is not `st.lang` with p ≥ 0.8 [guess], retry once with a firmer instruction. If it fails again, use the deterministic template in `st.lang`.
- This catches model drift: the right language detected, but the wrong language written.
- Fixed facts (times, room) are inserted by code, as CONTRACT §6 already requires.

### 4.11 Privacy inside the decision

- The voice module has **no access to the booking system**. The booking's `lang` is never a prior, before or after verification. The guest's speech and taps decide.
- **Audio, embeddings and encoder states** live in RAM for the turn and are then dropped. There are no temp files: send raw PCM, so no ffmpeg file round-trip is needed.
- **There is no cross-turn "same speaker" comparison.** That would be speaker verification.
- **Logs (eval mode only)** keep the turn number, speech ms, SNR, gate, the 5-class vector, the decision and latency. They never keep text or audio, and nothing links them to a room.
- **The language state is wiped** at every session end.

---

## 5. Speaker focus with one average microphone

### 5.1 What we can and cannot do

| Approach | Verdict |
|---|---|
| Tap-to-talk (also hold-to-talk on the same button), auto-stop on 800 ms silence [guess], 10 s cap | **Yes.** It removes everything said before and after the guest's turn. Alexa also uses an explicit Listening state with a start sound (S45) |
| Silero VAD v6.3 (MIT) on the server to trim and end-point. Defaults: threshold 0.5, end threshold 0.35, minimum speech 250 ms, minimum silence 100 ms, pad 30 ms (source code). Less than 1 ms per 30 ms chunk on one CPU thread | **Yes** [checked] S24 |
| SNR gate and "please come a little closer" | **Yes** (G2) |
| Half-duplex: microphone closed while Hemy speaks, plus 300 ms tail [guess]. A tap on the reply stops the TTS and opens the microphone (Alexa's push-to-talk barge-in, S45) | **Yes.** No self-hearing (2.8) |
| Short turns and one question at a time | **Yes** |
| Denoiser (RNNoise BSD-3, DeepFilterNet MIT/Apache-2.0) before Whisper | **Only if measured.** Enhancement often hurts modern ASR (S33, S34) |
| Chrome's built-in processing | `echoCancellation: true`. A/B test `noiseSuppression` (start off) and `autoGainControl` (start on). Read the real values with `track.getSettings()` on the robot |
| Target-speaker extraction / personal VAD | **No.** It needs an enrolment embedding of the guest's voice, which is a voiceprint |
| Beamforming or direction of arrival | Not in a WebView (it gets a mixed stream). temi reports a wake-word direction (0/90/180/270) only for its own wake word (S14). The developer page lists "8 directional microphones open for use" (S15, generation not named); how an app gets them is unverified |
| Two people in one turn | Cannot be separated without voiceprints. Mitigated by tap-to-talk, the 10 s cap and the prompt "One person at a time, please" when a turn has two strong languages |

### 5.2 WebView on Android 6 vs a native temi app

| Topic | WebView (Chrome ≤ 106) | Native temi app |
|---|---|---|
| Version | Chrome M106 was the last release for Android 6.0 (Chromium PSA, 13 Sep 2022) [checked] S39. The PSA names Chrome only; the WebView limit of 106 is from CONTRACT §10 | — |
| Opening the microphone | `getUserMedia` needs a **secure context** (Chrome 53+) [checked] S40. `http://localhost`, `127.0.0.0/8` and `https` count as secure [checked] S41. **`http://<laptop-ip>:8000` is not secure**, so the microphone API is missing there | `AudioRecord` |
| Making the robot's origin secure | (a) `adb reverse tcp:8000 tcp:8000`, then load `http://localhost:8000/` (the laptop's adb 1.0.41, android-tools 37.0.0, has `reverse` [checked]; device support from Android 5 [memory]). (b) HTTPS with a certificate the robot trusts | n/a |
| Permission | The host app must answer `onPermissionRequest` with `grant([RESOURCE_AUDIO_CAPTURE])` on the UI thread (API 21) [checked] S42, and hold RECORD_AUDIO, a runtime permission since Android 6 [memory]. Helbling's START Hack 2025 kit already included "a hosted web app with mic streaming" (ws06-helbling.md), so this likely exists on their side | RECORD_AUDIO |
| Capture | `AudioContext({sampleRate: 16000})` (74+), `AudioWorkletNode` (66+), constraint support `echoCancellation` (59+), `noiseSuppression` and `autoGainControl` (67+) [checked] S40. `MediaRecorder` (47+) records only `audio/webm;codecs=opus` on 106; the intent to ship MP4 recording dates from Feb 2024 [checked] S44 | `MediaRecorder.AudioSource.VOICE_RECOGNITION`. The Android 6.0 CDD 5.4.2 says noise reduction and AGC "MUST be disabled" and the response must be flat within ±3 dB from 100 to 4,000 Hz: the cleanest input for Whisper [checked] S43 |
| Audio unlock | `AudioContext.resume()` and TTS playback need a user gesture; the first tap gives it [memory] | — |
| temi's own speech recognition | Not used | Not allowed (provider undocumented, treat as closed) |
| Effort | Matches Helbling's architecture ("a web application that connects to a backend", 24:42) | A new Android build, more control |

**Recommended capture path** (kiosk role and voice builder):
- The page opens the microphone on the first tap with the constraints above, at 16 kHz mono.
- An AudioWorklet computes the 20 ms frame level for the ring and the live "come closer" hint, and sends Int16 PCM to the backend.
- Version 1: POST once at the end of the turn, as `audio/L16; rate=16000`.
- Version 2: WebSocket streaming, so the server can end-point and decide the language early.
- No ML runs in the browser: the robot's ARM CPU is weak (CONTRACT §10).

---

## 6. Screen design for a tired guest at 1 a.m.

### 6.1 States

| Moment | Screen | Character (CONTRACT §11) | Sound | Microphone |
|---|---|---|---|---|
| Attract, night | Dimmed. One line in four languages: "Tippen Sie mich an · Touchez-moi · Mi tocchi · Tap me" | `sleep` | None | Off |
| Woken | Greeting in four lines. Big microphone button (≥ 160 px) with "Speak in your language" in four lines. Below it, four language buttons (English · Deutsch · Français · Italiano), each ≥ 88 px tall | `wake`→`greet`→`listen` | None at night | Off |
| Listening | A ring around the microphone glows and scales with the live level (transform/opacity only). "Ich höre zu …" in the current language (all four if none yet). A thin 10 s progress arc | `listen` | A soft start tone, quieter at night (Alexa requires one with the Listening visual, S45) | **On only now** |
| Too quiet (live, > 1 s of weak SNR) | Hint "Bitte kommen Sie etwas näher" with a small pictogram (person, arrow towards the robot) | `listen` | None | On |
| End of speech | The ring freezes, then thinking dots appear | `think` | None | Off |
| Heard | Small line "«…»" with what Hemy understood (shows misunderstandings; not stored) | `think` | — | Off |
| Language unsure | Question in both candidate languages and **two big buttons** with autonyms ("Deutsch" · "Français"). Hemy stays silent. After 8 s without a tap, continue in the top language and keep the chip | `listen` (head tilt) | None | Off |
| Reply | Reply text as captions, always on. Language chip top right | `talk` + `setSpeaking` | TTS | Off (half-duplex) |
| Language switched | The chip and every fixed string cross-fade (opacity, 200 ms). The first sentence confirms: "Gerne, auf Deutsch." | `nod` | TTS in the new voice | Off |
| Unsupported | The line in X (autonym shown), then English, then the four buttons and "Call the night manager" | `reassure` | TTS in X if a voice exists, else English | Off |
| Nothing heard | "Ich habe nichts gehört. Tippen Sie auf das Mikrofon und sprechen Sie." | `confused` | None | Off |
| Session end | Everything reset; the language state is wiped | `goodbye` | — | Off |

### 6.2 Language chip and change

- **Top right.** It shows the current language's autonym in ≥ 22 px. Tapping it opens a sheet with four buttons ≥ 88 px: English · Deutsch · Français · Italiano.
- **Never flags.**
  - Switzerland alone has four national languages, and 41 % of Basel hotel arrivals are from Switzerland (S38).
  - Austria and Germany share German, and English is spoken by guests from everywhere.
  - A flag names a country, not a language.
- **A chosen language locks** (4.6). The chip shows a small lock dot.
- **"Continue in X?" offer.** It is a second, smaller chip next to the main one, labelled "English?" with [English] [Deutsch]. It never blocks the flow and disappears after the next turn.

### 6.3 Switching smoothly

- Decide the language before Apertus writes. One reply always has one language and one voice. A change takes effect at the next turn boundary.
- Keep all four TTS voices loaded at start, so a switch has no load delay.
- Swap the UI string table and the chip together, with a cross-fade. Hemy's first sentence after a switch confirms it.
- Voices should sound like the same person across languages (same gender, similar pitch and speed). Helbling: "The voice should be something that represents the hotel" (41:17). One multilingual voice is best; this is for the sibling TTS note.

### 6.4 Night specifics

- No sound in the attract state. The first sound only comes after the guest taps.
- TTS about 6 dB quieter from 22:00 to 07:00 [guess, set on the robot]. Captions are always shown.
- At most two choices at a time. Sentences of at most 15 words [guess]. "Call the night manager" is always visible.
- Generous timeouts. A tired guest is never rushed: the listening cap is 10 s and the ask screens wait.
- Numbers (room, times) are always confirmed with a tap.

### 6.5 Fixed strings (Swiss German spelling; polite forms)

| Key | English | Deutsch | Français | Italiano |
|---|---|---|---|---|
| listening | I'm listening … | Ich höre zu … | Je vous écoute … | La ascolto … |
| come_closer | Please come a little closer. | Bitte kommen Sie etwas näher. | Approchez-vous un peu, s'il vous plaît. | Si avvicini un po', per favore. |
| noisy | It's noisy here. Please speak close to the screen. | Es ist laut hier. Bitte sprechen Sie nahe am Bildschirm. | Il y a du bruit. Parlez près de l'écran, s'il vous plaît. | C'è rumore. Parli vicino allo schermo, per favore. |
| no_speech | I didn't hear anything. Tap the microphone and speak. | Ich habe nichts gehört. Tippen Sie auf das Mikrofon und sprechen Sie. | Je n'ai rien entendu. Touchez le micro et parlez. | Non ho sentito nulla. Tocchi il microfono e parli. |
| not_understood | Sorry, I didn't catch that. Please say it again. | Entschuldigung, das habe ich nicht verstanden. Bitte nochmals. | Pardon, je n'ai pas compris. Encore une fois, s'il vous plaît. | Mi scusi, non ho capito. Può ripetere, per favore? |
| ask_lang | Which language would you like? | Welche Sprache möchten Sie? | Quelle langue souhaitez-vous ? | Quale lingua preferisce? |
| offer | Continue in English? | Auf Deutsch weiter? | Continuer en français ? | Continuare in italiano? |
| confirm | Of course, I'll speak English. | Gerne, ich spreche Deutsch. | Volontiers, je parle français. | Volentieri, parlo italiano. |
| one_at_a_time | One person at a time, please. | Bitte eine Person nach der anderen. | Une personne à la fois, s'il vous plaît. | Una persona alla volta, per favore. |
| privacy | I only listen while the ring is lit. Your voice is not stored. | Ich höre nur zu, solange der Ring leuchtet. Ihre Stimme wird nicht gespeichert. | J'écoute seulement quand l'anneau est allumé. Votre voix n'est pas conservée. | Ascolto solo quando l'anello è acceso. La sua voce non viene conservata. |
| swiss | — | Schweizerdeutsch erkannt – Antwort auf Hochdeutsch | — | — |

These texts were written by me and have not been reviewed by native speakers. The kiosk string table owns the final versions.

---

## 7. Proof: what to measure (for `src/tools/eval/voice_eval.py` → `pitch/data/results/voice.json`)

**Data. Every licence allows publishing the test artefacts:**

| Set | Use | Licence |
|---|---|---|
| FLEURS dev and test (de, en, fr, it, plus nl, es, tr, pl, pt, zh, … for "other") | Main dev and test set | CC-BY-4.0 [checked] S46 |
| ASGDTS, Swiss German, 5,750 utterances, 12.72 h, canton labels | Swiss German. Speaker-disjoint split if V is trained on it | MIT [checked] S47 |
| Team recordings, with consent | Scripted dialogues (see below); the sheet allows publication | Own |
| Lobby noise | Babble made from 3–6 FLEURS speakers of other languages, mixed at 20/10/5/0 dB SNR (licence-clean). MUSAN as an alternative | FLEURS CC-BY-4.0; MUSAN CC BY 4.0 (11 GB) [checked] S46 |
| Distance | Room impulse responses simulated with pyroomacoustics (MIT) at 0.5, 1 and 2 m, plus 30 real clips played through a loudspeaker and recorded by the robot or laptop microphone | MIT [checked] |

**Crops.** Speech-only crops of 1, 1.5, 2, 3 and 5 s, and the full utterance.

**Scripted dialogues** (they test the sticky rule):
- "Merci, ich ha min Schlüssel verlore";
- "Zimmer 214";
- a name only;
- "Hallo?";
- a German guest who says "English please";
- an accented English guest;
- a bystander remark in another language;
- three turns of Swiss German.

**Metrics** (each with a Wilson 95 % interval, per language and per duration bucket):
1. Language-ID accuracy of A alone and of the fusion: raw and calibrated, 5-class.
2. **Wrong-language-reply rate:** the end-to-end share of turns answered in a language the guest did not use or choose. This is the headline.
3. Ask rate: two-button and four-button screens per session.
4. Unwanted switches per scripted session. The target is 0.
5. ECE and a reliability diagram before and after temperature scaling.
6. Unsupported detection: false "unsupported" for de/en/fr/it, and detection rate for nl/es/tr.
7. Latency on the laptop: from end of speech to the language decision and transcript, and to the first TTS audio (p50 and p90).
8. How often D and J were called.

**Proposed acceptance before the demo** [guess; the captain decides]:
- wrong-language-reply rate ≤ 2 % overall, and ≤ 1 % on turns ≥ 2 s;
- 0 unwanted switches in the scripted set;
- ask rate ≤ 15 % on first turns of 1–2 s, and ≤ 5 % on turns ≥ 3 s;
- language decision ≤ 1.0 s p50 after the end of speech.

**What we must not claim:**
- accuracy on children, whispering or the real robot microphone, unless measured;
- "works for every dialect" (ASGDTS covers Swiss cantons; Austrian and Bavarian are untested unless we record them).

---

## 8. Candidates (supporting models, libraries, data)

| Name | Role | Licence | Verdict | Size |
|---|---|---|---|---|
| Whisper large-v3-turbo (CT2, `dropbox-dash/faster-whisper-large-v3-turbo`) | Signal A + speech-to-text | MIT (sibling `fetch_models.sh`) | **Use**, calibrated; never raw on < 2 s | 1.62 GB `model.bin` [checked locally] |
| faster-whisper 1.2.1 on CTranslate2 4.9.2 | Runtime for Whisper (`detect_language`, decoding safeguards) | MIT / MIT [checked] | **Use** (already in `.venv`) | — |
| Silero VAD v6.3 | VAD, end-pointing, trim | MIT [checked] S24 | **Use** (server side) | 2.2 MB `silero_vad.onnx`; 1.25 MB 16 kHz-only variant [checked locally] |
| GlotLID v4 (`model_v4.ftz`, as picked in research-models.md) via fastText-turbo (MIT) | Signal T + output guard | Apache-2.0 plus notices (the notices only concern training data; no added restriction) [checked] S19 | **Use**, restricted label set (CustomLID) | 101 MB (.ftz), 783 MB (.bin) [checked] |
| GlotLID v4 small (`model_v4_small.ftz`) | Lighter text language ID | Same | Alternative if memory is tight; check de/nl confusions on transcripts first | 35 MB (.ftz), 131 MB (.bin) [checked] |
| Apertus v1.5 8B (local GGUF) | Judge J + reply in the decided language | Apache-2.0 (HF card) [checked] | **Use**, J only on uncertain turns | 5.06 GB (NOTES.md) |
| Apertus audio input | Acoustic language ID / speech-to-text | Apache-2.0 | **Not used**: the local GGUF is text-only. An earlier Hack Apertus team measured 88.8 % WER on spoken Zurich German vs 30.9 % for Whisper large-v3-turbo (NOTES.md, not re-checked) | — |
| SpeechBrain `lang-id-voxlingua107-ecapa` | Optional signal A2 | Apache-2.0 [checked] S4 | **Measure first**: correlated with Whisper; weak on accents and children per its card | 84.5 MB + torch [checked]; research-models.md lists a 27 MB GGUF port without torch |
| MaskLID | Word-level code-switch text language ID | MIT [checked] | Not needed for version 1 | — |
| Lingua-py | Text language ID (75 languages, no Swiss German) | Apache-2.0 [checked] S18 | Not needed | — |
| fastText `lid.176` | Text language ID | **CC-BY-SA-3.0** [checked] S20 | **Avoid** (share-alike) | 126 MB |
| OpenLID / OpenLID-v2 | Text language ID | **GPL-3.0** [checked] S21 | **Avoid** | 1.2 GB |
| `facebook/fasttext-language-identification` (NLLB) | Text language ID | **CC-BY-NC-4.0** [checked] S22 | **Avoid** | 1.18 GB |
| MMS-LID 126/256/4017 | Acoustic language ID | **CC-BY-NC-4.0** [checked] S23 | **Avoid** | 3.9 GB |
| NVIDIA AmberNet | Acoustic language ID | Not verifiable (HF page HTTP 401 today) | **Avoid** (unknown licence, NeMo dependency) | — |
| TEN VAD | VAD | **Apache-2.0 with non-compete conditions** [checked] S25 | **Avoid** | — |
| Smart Turn v3 | End-of-turn detection | BSD-2-Clause [checked] S26 | Optional later (tap-to-talk plus VAD suffices) | 8.7 MB ONNX [checked] |
| `@ricky0123/vad-web` | VAD in the browser | ISC (+ Silero MIT) [checked] S27 | Not on the robot (weak CPU, unmeasured) | — |
| py-webrtcvad | VAD fallback | MIT (+ WebRTC BSD) [checked] | Not needed | — |
| RNNoise / DeepFilterNet | Denoiser | BSD-3 / MIT or Apache-2.0 [checked] | **Only if measured** (S33, S34) | — |
| Chrome WebRTC audio processing | Echo cancellation (noise suppression and AGC to be A/B tested) | Browser built-in | **Use** echo cancellation | — |
| pyroomacoustics | Simulated distance (eval only) | MIT [checked] | Use in eval | — |
| FLEURS / MUSAN / ASGDTS / Basel 100414 | Eval data, babble, Swiss German, apology-language prior | CC-BY-4.0 / CC BY 4.0 / MIT / CC BY 4.0 [checked] | Use | — |

---

## 9. Risks and open points

1. **Raw Whisper confidence is unreliable on short dialect audio.** In the [local] probe, German was the top guess for Swiss German in only 8 of 24 clips at 1 s, with confident errors (pl 0.93, nl 0.89, en 0.80; nl 0.94 at 1.5 s). Mitigations: temperature scaling, duration caps, dialect traps that force the runner-up decode, and Apertus as judge. Residual risk: few calibration clips. Ship conservative thresholds (ask more) if the dev set is small.
2. **Dev audio ≠ the robot microphone.** Thresholds may not transfer. Re-fit T_A and the SNR gate on 30–50 robot recordings. If that is impossible, say in the report that thresholds were set on laptop audio.
3. **Correlated signals** (2.8). Weights are learned, and the gain of each extra signal is reported separately.
4. **CPU latency.** CTranslate2 runs on the CPU here; the GPU belongs to Apertus. The runner-up decode and the Apertus judge add time. Both run only on uncertain turns. Show "Einen Moment …" after 3 s.
5. **Secure context on the robot.** Without `adb reverse` or HTTPS, the microphone API is missing (5.2). Test it on the robot before the demo, or demo on the laptop.
6. **Hallucinations on noise** can invent German or English text. Covered by gates G1–G3 and the bag of phrases. Residual risk: Whisper paraphrases dialect ("English interpolations", S29). The T check and J reading both versions catch some of it.
7. **Wrong-language replies from Apertus.** Covered by the output guard (4.10).
8. **Children, whispering at night, Austrian and Bavarian dialects:** unmeasured. Claim nothing about them; the ask path is the safety net.
9. **Bystander in the same turn:** cannot be separated without a voiceprint (forbidden). Covered by tap-to-talk, the 10 s cap and "one at a time".
10. **Unsupported languages without a licence-clean voice:** text in X, voice in English.
11. **Session carry-over** (privacy and usability): wipe the state at goodbye or timeout, and test it in the e2e test.
12. **Open for the captain:**
    - tap-to-talk with auto-stop (recommended) or hold-to-talk as the default;
    - robot or laptop for the live demo (decides whether `adb reverse` or HTTPS is needed);
    - whether to add ECAPA (torch adds weight) if the gain is small;
    - whether to show the "Schweizerdeutsch erkannt" line;
    - which apology languages to prepare (Basel data suggests nl, es, tr, pl, pt, zh).

---

## 10. Sources (opened 4 Dec 2026 unless marked)

- **S1** Helbling workshop transcript, `~/projects/hack-apertus-basel/recordings/2026-12-04-1034-helbling-hackathon-hotel-guest-verification-without-a-key-20261204_3.md`. Lines 276–292 (25:01–26:01) and 614 (41:17).
- **S2** Radford et al., "Robust Speech Recognition via Large-Scale Weak Supervision", arXiv:2212.04356.
  - Table 5 and §3.6: 64.5 %; 80.3 % on 82 languages.
  - §2.x: language targets "sourced from the aforementioned VoxLingua107 model"; detector "fine-tuning a prototype model … on VoxLingua107".
  - §3.5: English mis-classified as Welsh.
  - §3.7, Fig. 5: pub noise.
  - §4.5: thresholds −1, 2.4, 0.6.
- **S3** Valk & Alumäe, "VoxLingua107: a Dataset for Spoken Language Recognition", SLT 2021, arXiv:2011.12998. Table 3 (0–5 s vs 5–20 s), Table 4 (most common errors), Table 6 (LRE07, 3/10/30 s).
- **S4** https://huggingface.co/speechbrain/lang-id-voxlingua107-ecapa: licence, 6.7 % dev error, limitations. Size from the HF API (`embedding_model.ckpt` 84.5 MB).
- **S5** https://github.com/TypeWhisper/typewhisper-mac/pull/1741: pairwise 1 s / 2 s / whole-utterance table [community].
- **S6** https://huggingface.co/beshkenadze/whisper-base-language-id-onnx: 10 s / 30 s table; ECAPA and AmberNet on AMI [community].
- **S7** Fernandes & Choudhary, "Anuvani-LID: Robust and Calibrated Spoken Language Identification for Indian Languages", arXiv:2610.20263 (Oct 2026).
- **S8** Schalkwyk & Lopez Moreno, "Teaching the Google Assistant to be Multilingual", Google AI Blog, 30 Aug 2018. https://research.google/blog/teaching-the-google-assistant-to-be-multilingual/
- **S9** Chandak et al., "Streaming Language Identification using Combination of Acoustic Representations and ASR Hypotheses", arXiv:2006.00703 (Amazon, 2020).
- **S10** Amazon developer blog, 25 Sep 2019: "Alexa Voice Service now supports US Spanish and Hindi as well as Multilingual Mode".
- **S11** Microsoft Learn, "Implement language identification" (updated 2026-11-30). https://learn.microsoft.com/azure/ai-services/speech-service/language-identification
- **S12** Google Cloud, "Multiple languages" (Speech-to-Text). https://docs.cloud.google.com/speech-to-text/docs/multiple-languages
- **S13** AWS Transcribe, "Language identification with streaming transcriptions". https://docs.aws.amazon.com/transcribe/latest/dg/lang-id-stream.html
- **S14** temi SDK wiki, "Speech". https://github.com/robotemi/sdk/wiki/Speech
- **S15** https://robotemi.com/developers: "4.1 Speaker system and 8 directional microphones open for use", "Android 6.0 based".
- **S16** Guo, Pleiss, Sun & Weinberger, "On Calibration of Modern Neural Networks", ICML 2017, arXiv:1706.04599.
- **S17** Brümmer & van Leeuwen, "On calibration of language recognition scores", Odyssey 2006, DOI 10.1109/ODYSSEY.2006.248106. Bibliography confirmed; text not read.
- **S18** Lingua-py README, German accuracy report. https://github.com/pemistahl/lingua-py
- **S19** GlotLID model card, LICENSE and languages-v4.md: https://huggingface.co/cis-lmu/glotlid, https://github.com/cisnlp/GlotLID/blob/main/languages-v4.md. The table there reports gsw_Latn F1 0.969 on a held-out split from the training sources; the card says such scores are higher than on independent benchmarks.
- **S20** fastText language identification, https://fasttext.cc/docs/en/language-identification.html: "Creative Commons Attribution-Share-Alike License 3.0".
- **S21** https://huggingface.co/laurievb/OpenLID (GPL-3.0); OpenLID-v2 (GPL-3.0, HF API).
- **S22** `facebook/fasttext-language-identification` (CC-BY-NC-4.0); **S23** `facebook/mms-lid-*` (CC-BY-NC-4.0). Both from the HF API.
- **S24** https://github.com/snakers4/silero-vad: README, plus `src/silero_vad/utils_vad.py` defaults.
- **S25** TEN VAD LICENSE: Apache-2.0 with additional conditions. Read via `gh api repos/TEN-framework/ten-vad/license`.
- **S26** `pipecat-ai/smart-turn-v3`: BSD-2-Clause (HF API).
- **S27** `ricky0123/vad` LICENSE (ISC).
- **S28** Dolev, Lutz & Aepli, "Does Whisper Understand Swiss German? An Automatic, Qualitative, and Human Evaluation", VarDial 2024, arXiv:2404.19310.
- **S29** Akeret, "Subtitle-Aligned Fine-Tuning of Whisper for Swiss German ASR …", arXiv:2606.07608 (May 2026).
- **S30** Koenecke et al., "Careless Whisper: Speech-to-Text Hallucination Harms", arXiv:2402.08021 (ACM FAccT 2024).
- **S31** Barański et al., "Investigation of Whisper ASR Hallucinations Induced by Non-Speech Audio", arXiv:2501.11378 (ICASSP 2025).
- **S32** Wang et al., "Calm-Whisper: Reduce Whisper Hallucination On Non-Speech By Calming Crazy Heads Down", arXiv:2505.12969 (Interspeech 2025).
- **S33** Iwamoto et al., "How Bad Are Artifacts?: Analyzing the Impact of Speech Enhancement Errors on ASR", arXiv:2201.06685 (Interspeech 2022).
- **S34** Chondhekar et al., "When De-noising Hurts: A Systematic Study of Speech Enhancement Effects on Modern Medical ASR Systems", arXiv:2512.17562 (Dec 2025).
- **S35** Fan, Balaji Shankar & Alwan, "Benchmarking Children's ASR with Supervised and Self-supervised Speech Foundation Models", arXiv:2406.10507 (Interspeech 2024), Table 2.
- **S36** Peng, Yan, Watanabe & Harwath, "Prompting the Hidden Talent of Web-Scale Speech Models for Zero-Shot Task Generalization", arXiv:2305.11095 (Interspeech 2023).
- **S37** Duden, "merci". https://www.duden.de/rechtschreibung/merci
- **S38** Statistisches Amt Basel-Stadt, dataset 100414 "Tägliche Ankünfte und Logiernächte nach Herkunftsland" (CC BY 4.0, modified 2026-11-12). Queried via the data.bs.ch API; the command is in the appendix.
- **S39** Chromium-dev PSA, 13 Sep 2022: "Chrome M106 is the last release that will support Android 6.0 Marshmallow." https://groups.google.com/a/chromium.org/g/chromium-dev/c/z_RvoPoIeoM
- **S40** MDN browser-compat-data (GitHub `mdn/browser-compat-data`, files `api/*.json`).
- **S41** MDN, "Secure contexts". https://developer.mozilla.org/en-US/docs/Web/Security/Secure_Contexts
- **S42** Android reference, `android.webkit.PermissionRequest`.
- **S43** Android 6.0 Compatibility Definition, §5.4.2. https://source.android.com/docs/compatibility/6.0/android-6.0-cdd
- **S44** Blink intent to ship "MP4 container support for MediaRecorder" (Feb 2024; Chrome 126 per third parties, not verified).
- **S45** Amazon, "Invoking Alexa" (Alexa Auto), with the attention states and the PTT/TTT table. https://developer.amazon.com/en-US/docs/alexa/alexa-auto/invoking-alexa.html
- **S46** FLEURS (`google/fleurs`, CC-BY-4.0, HF API); MUSAN (OpenSLR SLR17, CC BY 4.0).
- **S47** ASGDTS README (MIT), as downloaded by the Swiss German teammate into the shared scratchpad (`dl_asgdts/README.txt`).
- **S48** Teammate probe `/tmp/claude-1000/s/965696757333/scratchpad/scripts/lid_probe.py` (faster-whisper large-v3-turbo, int8, CPU; Silero VAD; first 1/1.5/3 s of speech or the full clip). Results are in `.../scratchpad/results/lid_probe{,2,3}.jsonl`. Snapshot at 18:30: 24 unique Swiss German clips (one clip appears in two runs and is counted once). Still running, so preliminary. The final numbers belong to the Swiss German research note and the benchmark.
- **S49** faster-whisper 1.2.1 source in `.venv`: `transcribe.py` (`detect_language`, defaults) and `tokenizer.py` (`_LANGUAGE_CODES`, 100 codes).

---

## Appendix: commands that re-check the claims

Run these from the repo root (`~/projects/hack-apertus-basel/hemy`). They write nothing into the repo. Temporary files go to a fresh `mktemp -d` folder.

```bash
T=$(mktemp -d)

# S2. Whisper paper: LID accuracy, VoxLingua107-derived labels, decoding thresholds, Welsh mislabel
curl -sL https://arxiv.org/pdf/2212.04356 | pdftotext -raw - - \
  | grep -n -E "80\.3% accuracy|Zero-shot Whisper 64\.5|aforementioned VoxLingua107|gzip compression rate higher than 2\.4|no-speech probability threshold of 0\.6|mis-classified as Welsh"

# S3. VoxLingua107 paper: error by duration (Table 3), confusions (Table 4), LRE07 3/10/30 s (Table 6)
curl -sL https://arxiv.org/pdf/2011.12998 | pdftotext -raw - - | grep -n -A3 -E "0\.\.5 sec|Most common errors|3 sec 10 sec 30 sec"

# S4, S19, S21-S23, S26, Apertus. Licences and big files on Hugging Face
for r in speechbrain/lang-id-voxlingua107-ecapa cis-lmu/glotlid laurievb/OpenLID-v2 facebook/fasttext-language-identification \
         facebook/mms-lid-126 pipecat-ai/smart-turn-v3 swiss-ai/Apertus-v1.5-8B google/fleurs; do
  kind=models; [ "$r" = google/fleurs ] && kind=datasets
  curl -s "https://huggingface.co/api/$kind/$r?blobs=true" | python3 -c "import sys,json;d=json.load(sys.stdin);print('$r',(d.get('cardData') or {}).get('license'),[(s['rfilename'],round(s['size']/1e6,1)) for s in d.get('siblings',[]) if (s.get('size') or 0)>1e7][:6])"
done
curl -s "https://huggingface.co/api/models/cis-lmu/glotlid?blobs=true" \
  | python3 -c "import sys,json;[print(s['rfilename'],round(s['size']/1e6,1),'MB') for s in json.load(sys.stdin)['siblings'] if 'v4' in s['rfilename']]"
curl -sL https://huggingface.co/cis-lmu/glotlid/raw/main/LICENSE | sed -n 1,40p        # "Apache License 2.0 plus notices"
curl -sL https://raw.githubusercontent.com/cisnlp/GlotLID/main/languages-v4.md | grep -E "\| (gsw|roh|deu|nld|ltz)_Latn"

# S20. fastText lid.176 licence
curl -sL https://fasttext.cc/docs/en/language-identification.html | grep -o -i "Creative Commons Attribution-Share-Alike License 3.0"

# S24-S27. GitHub licences, and the TEN VAD extra conditions
for r in SYSTRAN/faster-whisper OpenNMT/CTranslate2 snakers4/silero-vad TEN-framework/ten-vad ricky0123/vad Rikorose/DeepFilterNet xiph/rnnoise pemistahl/lingua-py cisnlp/MaskLID LCAV/pyroomacoustics speechbrain/speechbrain CommonGlot/fastText-turbo; do
  gh api "repos/$r" --jq '"\(.full_name) \(.license.spdx_id)"'; done
gh api repos/TEN-framework/ten-vad/license --jq .download_url | xargs curl -sL | sed -n 1,25p

# S24. Silero VAD defaults
curl -sL https://raw.githubusercontent.com/snakers4/silero-vad/master/src/silero_vad/utils_vad.py \
  | grep -n -E "threshold: float = |min_speech_duration_ms: int = |min_silence_duration_ms: int = |speech_pad_ms: int = |neg_threshold: float \(default"

# S49. faster-whisper API and defaults in our venv, and Whisper's language codes (no gsw, rm or fy)
F=$(.venv/bin/python -c "import faster_whisper.transcribe as t; print(t.__file__)")
grep -n -E "def detect_language|compression_ratio_threshold: Optional\[float\] = |log_prob_threshold: Optional\[float\] = |no_speech_threshold: Optional\[float\] = " "$F"
.venv/bin/python -I -c "from faster_whisper.tokenizer import _LANGUAGE_CODES as L; print(len(L), [c for c in ('gsw','rm','fy','lb','nn','yi','cy') if c in L])"

# S13. AWS: one second of speech, dominant language, preferred language for short clips
curl -sL -A "Mozilla/5.0" https://docs.aws.amazon.com/transcribe/latest/dg/lang-id-stream.html | sed 's/<[^>]*>/ /g' | tr -s '[:space:]' ' ' \
  | grep -o -E "requires a minimum of one second of speech|not the dominant language is transcribed incorrectly|helpful for short audio clips" | sort -u

# S40. Chrome versions of the audio APIs (MDN browser-compat-data)
for f in AudioWorklet AudioContext MediaDevices MediaStreamTrack MediaRecorder; do
  curl -sL -o "$T/$f.json" "https://raw.githubusercontent.com/mdn/browser-compat-data/main/api/$f.json"; done
python3 - "$T" <<'PY'
import json, sys
T = sys.argv[1]
def v(f, *k):
    n = json.load(open(f"{T}/{f}.json"))["api"]
    for x in k: n = n[x]
    s = n["__compat"]["support"]["chrome"]; s = s[0] if isinstance(s, list) else s
    print("/".join(k), "chrome", s["version_added"])
v("AudioWorklet", "AudioWorklet"); v("AudioContext", "AudioContext", "AudioContext", "options_sampleRate_parameter")
v("MediaDevices", "MediaDevices", "getUserMedia", "secure_context_required"); v("MediaRecorder", "MediaRecorder")
for c in ("echoCancellation", "noiseSuppression", "autoGainControl"):
    v("MediaStreamTrack", "MediaStreamTrack", "applyConstraints", c + "_constraint")
PY

# S38. Basel 2025 hotel arrivals by origin, all hotel categories ("Total")
curl -s -G "https://data.bs.ch/api/explore/v2.1/catalog/datasets/100414/records" \
  --data-urlencode "select=herkunftsland, sum(anzahl_ankunfte) as ank" \
  --data-urlencode "where=datum_jahr='2025' and hotelkategorie='Total'" \
  --data-urlencode "group_by=herkunftsland" --data-urlencode "order_by=ank desc" --data-urlencode "limit=20" \
  | python3 -c "import sys,json;r=json.load(sys.stdin)['results'];t=r[0]['ank'];[print(f\"{x['herkunftsland'][:30]:30s} {x['ank']:7d} {100*x['ank']/t:5.1f}%\") for x in r]"

# Section 4.5. Sticky-filter numbers: extract the script printed at the end of this note and run it
awk '/^`sticky.py`/{f=1} f&&/^```python/{g=1;next} g&&/^```$/{exit} g' docs/voice/research-robust.md > "$T/sticky.py"
python3 "$T/sticky.py"

# S48. Teammate's Swiss German LID probe: top-1 counts per crop length, one row per clip (preliminary)
cat /tmp/claude-1000/s/965696757333/scratchpad/results/lid_probe2.jsonl /tmp/claude-1000/s/965696757333/scratchpad/results/lid_probe3.jsonl \
  | python3 -c "
import sys, json, collections
seen = {}
for l in sys.stdin:
    r = json.loads(l); seen.setdefault((r['group'], r['clip'], str(r['dur'])), r['top1'])
c = collections.defaultdict(collections.Counter)
for (g, _, d), top in seen.items(): c[(g, d)][top] += 1
for k in sorted(c): print(k, sum(c[k].values()), dict(c[k]))"

# Section 5.2. adb on the laptop has 'reverse'
adb --help 2>&1 | grep -n "reverse"

rm -rf "$T"
```

`sticky.py` (the numbers in section 4.5):

```python
# Sticky-language forward filter (HMM) over K classes: worked examples for section 4.5.
K = 5            # de, en, fr, it, other
EPS = 0.05       # prior probability of a language change between two turns
def step(post, lik):
    prior = [sum(post[k] * ((1 - EPS) if k == l else EPS / (K - 1)) for k in range(K)) for l in range(K)]
    un = [prior[l] * lik[l] for l in range(K)]
    s = sum(un)
    return [u / s for u in un]
cur = [1.0, 0, 0, 0, 0]          # settled session in class 0; the candidate new language is class 1
def lik(lr):                      # likelihood ratio new:current; other classes at the current level
    return [1.0, lr, 1.0, 1.0, 1.0]
for theta in (0.5, 0.9):          # one-turn LR needed to reach posterior theta
    lo, hi = 1, 1e6
    for _ in range(200):
        mid = (lo * hi) ** 0.5
        (lo, hi) = (mid, hi) if step(cur, lik(mid))[1] < theta else (lo, mid)
    print(f"theta={theta}: one utterance needs LR >= {hi:.0f}")
for lr in (10, 30, 100, 198, 684, 1000):
    p1 = step(cur, lik(lr)); p2 = step(p1, lik(lr))
    print(f"LR={lr:5d}: after 1 turn P(new)={p1[1]:.3f}, after 2 turns P(new)={p2[1]:.3f}")
lo, hi = 1, 1e4                   # equal LR on two consecutive turns to reach 0.9
for _ in range(200):
    mid = (lo * hi) ** 0.5
    (lo, hi) = (mid, hi) if step(step(cur, lik(mid)), lik(mid))[1] < 0.9 else (lo, mid)
print(f"two consecutive turns need LR >= {hi:.1f} each to reach 0.9")
print("accented turn LR=0.9/0.08 ->", round(step(cur, lik(0.9/0.08))[1], 3))
for cap, name in ((10, "weak 1-2 s turn"), (3, "no-content turn")):
    p = cur
    for t in range(1, 5):
        p = step(p, lik(cap)); print(f"{name} (cap {cap}) x{t}: P(new)={p[1]:.3f}")
```
