# Research "swiss": Swiss German, dialects and evaluation data

Fri 4 Dec 2026, 18:38 CET (clock checked), research role "swiss" of the voice workflow. Nothing here is committed.
Scope: how well open speech models handle Swiss German and its neighbours, what the language detector says for them,
which evaluation audio we may use tonight (licences, how to get a small sample without registration), what Swiss
guests expect in writing, and Basel specifics. Every number has a source; anything I could not check at the source is
marked **unverified**. Section 8 lists the commands that reproduce the measurements.

## 0. Answers on one screen

1. **Whisper does not transcribe Swiss German, it translates it into Standard German.** Zero-shot Whisper large-v3:
   WER 23.0 % on STT4SG-350, 23.0 % on SwissDial, 29.5 % on the Swiss Parliaments Corpus, 37.2 % on spontaneous
   clinical interviews [S1]. On the FHNW All Swiss German Dialects Test Set (ASGDTS): large-v3 24.0 / 26.3 %, turbo
   26.5 / 28.5 % (dev / held-out halves) [S3]. Valais is the hardest dialect for zero-shot Whisper in both
   per-dialect studies (29.3 % on STT4SG-350 for large-v2 [S25], 29.7 % on SwissDial [S1]) and stays about 30–35 %
   after the MIT fine-tune [S3]; only FHNW's in-domain fine-tune brings it level with Basel (12.72 %) [S25]. Basel sits in the
   harder half on STT4SG-350 (25.0 %, against 17.6 % for central Switzerland and 18.3 % for Zurich) [S25] but in the
   easier half on SwissDial (20.9 %) [S1]. Numbers, times and place names are the weak spot ("viertel nach sechs" came out as
   "4.15 Uhr") [S1]. Apertus' own audio input scored 88.8 % WER against 30.9 % for Whisper turbo on Zurich German [S8].
2. **Whisper has no token for Swiss German, Alsatian, Bavarian or Romansh** (its 100 codes include `de`, `lb`, `nl`,
   `af`, `yi`; checked in the installed faster-whisper) [S17]. Measured tonight on 24 ASGDTS clips from 20 speakers
   (section 2.3): Whisper's top label was `de` for 8/24 on the first 1 s of speech, 20/24 on the first 3 s and 23/24
   on the whole clip (median 5.9 s); wrong answers at 1 s include `en`, `nl` and `pl`, some with p ≥ 0.89. Choosing
   only among DE/FR/IT/EN and acting only when the renormalised probability was ≥ 0.8 acted on 18 of the 24 clips at
   3 s and was right every time. So: **never switch the reply language on about a second of speech; from 3 s switch
   only to an offered language with p ≥ 0.8; otherwise keep the current language.** Luxembourgish (6 FLEURS clips)
   came out as `de` in every window from 3 s on; Whisper never said `lb`.
3. **Text language ID on the transcript cannot see Swiss German**, because the transcript is already Standard German.
   GlotLID (Apache-2.0) knows `gsw`, `roh`, `ltz` [S20], but only helps for typed text, not for Whisper output.
4. **Reply rule for German: always written Standard German with Swiss spelling, for every German speaker.** The hotel
   is in Basel; Swiss writing has used "ss" instead of "ß" since the 1970s [S21]; times are written "14.30 Uhr",
   amounts "Fr. 23.50" / "CHF 23.50", "Fr. 20.–" [S22]. No need to tell a Zurich guest from a Munich guest, and no
   dialect text (Swiss German has no written standard; writing is Standard German) [S1]. "Grüezi" as the greeting
   for all German speakers is the one Swiss word that fits everyone.
5. **Clean evaluation audio tonight, no registration:** ASGDTS (MIT, 5,750 clips, 17 cantons, Basel included),
   FLEURS (CC-BY-4.0, includes Luxembourgish), SPC_R (CC-BY-4.0, Bern parliament) and the CSS challenge clips
   (Apache-2.0, Basel/Bern/Valais/central). Everything else Swiss German is research-only, non-commercial or behind
   a form (section 3). Plus consented recordings from 3–6 people in the building, 15 prompts each (protocol in
   section 7).
6. **Basel's guests** (Basel-Stadt hotels, 2025, 1.69 M nights): Switzerland 37.2 %, Germany 13.3 %, USA 9.3 %,
   UK 6.0 %, France 3.5 %, Italy 3.1 %, Spain 2.7 %, Netherlands 2.6 %, Türkiye 1.5 %, India 1.2 %, Poland 1.1 %,
   Austria 1.1 %, Belgium 1.1 % [S30]. After DE/EN/FR/IT the next languages by nights are Spanish, Dutch, Turkish,
   Polish, Portuguese and Chinese.

## 1. Swiss German speech-to-text: published numbers

### 1.1 Zero-shot Whisper and reference systems

| Test set (what it is) | System | WER | BLEU | Source |
|---|---|---|---|---|
| STT4SG-350 test (34 h, 7 dialect regions, read) | Whisper large-v3 zero-shot | 23.0 % | 63.1 | [S1] Table 2 |
| STT4SG-350 test | Wav2Vec2 XLS-R fine-tuned on STT4SG-350 | 14.0 % | 74.7 | [S1] Table 2, [S2] |
| SwissDial (8 dialects, 500 best-matching prompts each) | Whisper large-v3 zero-shot | 23.0 % | 61.0 | [S1] Table 2 |
| SPC test (6 h, Bern parliament) | Whisper large-v3 zero-shot | 29.5 % | 57.0 | [S1] Table 2 |
| SPC test | Wav2Vec2 fine-tuned | 23.7 % | 60.7 | [S1] Table 2 |
| Mock clinical interviews (30 min, spontaneous) | Whisper large-v3, segmented clips | 37.2 % | 44.3 | [S1] Tables 1–2 |
| STT4SG-350 / SDS-200 / SPC, language tag DE | Whisper large-v2 vs large-v3 zero-shot | 22.41 vs 22.01 / 27.69 vs 27.88 / 28.21 vs 28.94 % | 64.15 vs 64.13 / 57.35 vs 57.00 / 58.08 vs 57.90 | [S25] Table 4: "no indication of a noticeable improvement on Swiss German audio when using Whisper Large-v3" |
| SRG TV subtitles, long-form | Whisper large-v2 vs large-v3 | 28.42 vs 38.69 % | 63.61 vs 56.31 | [S25] (v3 worse on long-form) |
| ASGDTS (5,750 clips, 17 dialects; dev / final half) | Whisper large-v3 | 24.0 / 26.3 % | – | [S3] (self-reported) |
| ASGDTS | Whisper large-v3-turbo | 26.5 / 28.5 % | – | [S3] (self-reported) |
| ASGDTS (all 5,750, other normalisation) | Whisper large-v3 | 28.56 % | – | [S5] (self-reported) |
| SwissDial Zurich, 100 clips | Whisper large-v3-turbo | 30.9 % | – | [S8] (earlier Hack Apertus team) |
| SwissDial Zurich, 100 clips | Apertus 1.5 8B audio input | 88.8 % | – | [S8]; 10 of 100 clips not attempted |

Per dialect, two studies that disagree on Basel:

| Dialect region | STT4SG-350 test, Whisper large-v2 zero-shot (tag DE) [S25] Table 7 | same, FHNW fine-tune ("SOTA", trained on STT4SG-350 train) [S25] | SwissDial, Whisper large-v3 zero-shot [S1] Table 4 |
|---|---|---|---|
| Basel (BS) | 25.02 % | 12.72 % | 20.9 % |
| Bern (BE) | 25.92 % | 13.68 % | 21.0 % |
| Zurich (ZH) | 18.29 % | 11.03 % | 22.9 % |
| Central (IS; SwissDial: Lucerne) | 17.63 % | 10.73 % | 27.6 % |
| East (OS; SwissDial: St. Gallen) | 21.27 % | 12.45 % | 20.9 % |
| Grisons (GR) | 19.59 % | 11.45 % | 16.9 % |
| Valais (VS; SwissDial: Walser) | 29.31 % | 12.72 % | 29.7 % |
| Aargau (SwissDial only) | – | – | 27.2 % |

STT4SG-350 has many speakers per region; SwissDial has one speaker per dialect and was evaluated on the 500 prompts
per dialect closest to the Standard German source, a favourable subset. The fine-tune's numbers are same-distribution
(trained on STT4SG-350's own training split; Akeret calls this "same-convention training and evaluation" [S5]).
Human raters (n = 28) gave zero-shot Whisper's output 4.36/5 for meaning and 4.39/5 for fluency [S1].

WER overstates the damage: the reference is one possible Standard German translation. Akeret (2026, one-author
preprint) attributes about 11 of 25.6 WER points of a fine-tuned model to valid stylistic variants (content WER
13.8 %) [S5]. For Hemy the metric that matters is whether the meaning and the slots (room number, time, item) survive.

### 1.2 What the output looks like

- Standard German, not dialect spelling: "Whisper could recognize Swiss German quite well, with the output produced
  being Standard German" [S1]; the MIT fine-tune: "the model outputs Standard German, not dialect spelling" [S3].
- More concise than the speech: modal particles ("halt", "einfach") and "und"/"dann" are dropped; the Swiss German
  perfect becomes perfect or preterite inconsistently [S1].
- Errors cluster on named entities and numbers: "Forchbahn" → "Furchtbahn", "Stadelhofen" → "Stadelhof",
  "viertel nach sechs" → "4.15 Uhr" [S1] Table 5. In a hotel the room number, the wake-up time and the bar item are
  exactly these slots: read them back or show them as tappable choices.
- Hallucinations in long recordings: 4 of 16 whole conversations got an invented sentence, one ended with
  "Untertitel von …" [S1]. On 15-minute files `condition_on_previous_text` cost the MIT fine-tunes 2.5–11.7 WER
  points [S3]. Hemy's turns are short: decode each turn alone, VAD on, no carried-over context.
- Akeret (2026) reports "Standard German approximations, English interpolations, or hallucinated outputs" on
  dialect input [S5] (preprint, not reviewed).

### 1.3 Swiss German fine-tunes and their licences

| Model | Licence | Swiss German result | Cost elsewhere | Verdict |
|---|---|---|---|---|
| `gcoli/whisper-large-v3-turbo-swiss-german-mit` | MIT; trained on FHNW SPC v2 + Gemeinderat Zürich (both MIT), Zürich pseudo-labels from large-v3 (Apache-2.0) | ASGDTS 23.7 / 25.9 % vs 26.5 / 28.5 % base turbo; RTF 0.033 on an RTX 3080 Ti | FLEURS WER +0.3 to +1.0 pts (DE 5.2 vs 4.9, EN 5.7 vs 4.9, FR 5.5 vs 5.2, IT 3.4 vs 2.4) | best clean candidate for the German route; CT2 folder 1.62 GB [S3] |
| `gcoli/whisper-large-v3-swiss-german-mit` | MIT | ASGDTS 22.1 / 24.7 % | FLEURS DE 5.4 vs 4.3 | more accurate, 2.4x slower [S4] |
| `corealis/whisper-large-v3-swiss-german-mit-ggml-q8_0` | MIT (HF metadata) | whisper.cpp build of the above (card not read) | – | only if whisper.cpp is used |
| `Flix-AI/flix-swissgerman-full` | Apache-2.0, but trained on 848 h SRF + 165 h PlaySuisse + 151 h YouTube "under the Swiss text and data mining research exception (Art. 24d URG)" | ASGDTS 25.6 %, cWER 13.8 % | – | flag: weights Apache, training data research-exception only; risky for Helbling adoption [S5] |
| `Flurin17/whisper-large-v3-turbo-swiss-german` (+ Nemotron 17.40 %, Cohere 20.77 %, Parakeet 21.99 %) | CC-BY-NC-4.0 | ASGDTS 21.89 %; card itself warns ASGDTS is among its private training sources | – | avoid: non-commercial, and possibly contaminated [S6] |
| `nizarmichaud/whisper-large-v3-turbo-swissgerman` | MIT tag | claimed 17.5 % | – | taken down "due to some datasets' licenses"; ASGDTS listed among its training data [S7][S5] |

All model-card numbers are self-reported by the uploaders and use different normalisations (large-v3 on ASGDTS is
26.3 % in [S3] and 28.56 % in [S5]); compare only within one table. The gcoli cards advise: "If you need a multilingual
system, keep the base model for everything except Swiss German" and use language `de`, task `transcribe` [S3].

## 2. Language identification on Swiss German and its neighbours

### 2.1 What the open detectors can even say

| Detector | Licence | Swiss German | Luxembourgish | Bavarian | Romansh | Alsatian | Source |
|---|---|---|---|---|---|---|---|
| Whisper (100 codes) | MIT / Apache-2.0 | no (`de`) | `lb` | no | no | no | [S17] |
| MMS-LID-126 | CC-BY-NC-4.0 | no | `ltz` | no | no | no | [S18] |
| MMS-LID-256 | CC-BY-NC-4.0 | `gsw` | `ltz` | `bar` | no | (inside `gsw`) | [S18] |
| MMS-LID-4017 | CC-BY-NC-4.0 | `gsw` | `ltz` | `bar` | `roh` | (inside `gsw`) | [S18] |
| SpeechBrain VoxLingua107 ECAPA | Apache-2.0 | no | `lb` | no | no | no | [S19] |
| GlotLID v4 (text) | Apache-2.0 + notices | `gsw` | `ltz` | `bar` | `roh` | (inside `gsw`) | [S20] |

ISO 639-3 `gsw` is "Swiss German / Alemannic / Alsatian" in one code, which is why Common Voice's `gsw` locale holds
Alsatian (section 3). Do not confuse it with `als`, which in ISO 639-3 (and so in GlotLID) is Tosk Albanian, although
the Alemannic Wikipedia uses `als` as its subdomain.

Only the MMS-LID models can say "Swiss German" from audio, and they are non-commercial: not for the submission or
for Helbling. GlotLID can say it from text, but Whisper's text is Standard German (1.2). So "detecting the dialect"
from audio with clean licences is not available off the shelf tonight; detecting **the reply language** is, and that
is what the guest needs.

### 2.2 Published evidence on Whisper LID for dialects

- No paper found that reports Whisper's detected-language distribution for Swiss German, Luxembourgish or Alsatian
  (two web searches on 4 Dec around 18:05). Papers fix the language token instead. FHNW (Timmel et al. 2024): "we
  take advantage of its strong baseline performance for Swiss German by using the German language tag DE" [S25].
- Short utterances are a known weakness of LID in general (arXiv 2312.10964, **search snippet only**).
- A subtitle tool maps the `gsw` code to English when it is not mapped to German (Bazarr issue #2922, **snippet**):
  a reminder to map `gsw` → `de` explicitly in our own code where language codes come from outside.

### 2.3 Measured tonight: Whisper large-v3-turbo LID on Swiss German and Luxembourgish

Setup: `faster-whisper 1.2.1`, model `mobiuslabsgmbh/faster-whisper-large-v3-turbo` (CT2, int8, CPU, 6 threads), Silero
VAD to drop silence, then `detect_language` on the first 1 s, the first 3 s and all of the speech. Clips: ASGDTS
(read Common Voice sentences spoken in dialect), stratified by canton label; FLEURS `lb_lu` test clips. No Standard
German control ran in this probe (FLEURS `de_de` is in the bench role's set).
The laptop ran other benchmarks at the same time (load average 25–49), so the per-call times (median about 10 s) are
not latency numbers.

Sample: 24 of the 74 sampled ASGDTS clips, picked to spread speakers (one clip per speaker where the canton allowed
it; Valais has 6 clips from 2 speakers), in file-name order, not at random. Run in two parts between 18:13 and
18:30 (the first part was stopped under load and the remaining clips run again; only clips with all three windows
count).

| Set | n | first 1 s of speech | first 3 s | whole clip |
|---|---|---|---|---|
| Swiss German (ASGDTS) | 24 clips, 20 speakers | 8/24 (en×4, nl×3, bg×2, hu, fr, ko, pl, ja, sv, tr); median P(de) 0.14 | 20/24 (no, nl, sv, sl); median P(de) 0.97 | 23/24 (sv); median P(de) 0.99 |
| … BL (Basel) | 6 clips, 6 speakers | 3/6 (en×2, pl); median P(de) 0.14 | 5/6 (nl); median P(de) 0.97 | 6/6; median P(de) 0.99 |
| … BE (Bern) | 4 clips, 4 speakers | 2/4 (fr, ko); median P(de) 0.41 | 3/4 (no); median P(de) 0.84 | 4/4; median P(de) 0.99 |
| … ZH (Zurich) | 4 clips, 4 speakers | 2/4 (hu, nl); median P(de) 0.23 | 4/4; median P(de) 0.99 | 4/4; median P(de) 1.00 |
| … GR (Grisons) | 4 clips, 4 speakers | 1/4 (ja, nl, bg); median P(de) 0.15 | 4/4; median P(de) 0.98 | 4/4; median P(de) 0.99 |
| … VS (Valais) | 6 clips, 2 speakers | 0/6 (en×2, nl, sv, tr, bg); median P(de) 0.11 | 4/6 (sv, sl); median P(de) 0.38 | 5/6 (sv); median P(de) 0.96 |

Speech per clip after VAD: median 5.9 s, min 2.9 s, max 11.7 s. The one whole-clip miss is a Valais clip with only
2.85 s of speech (`sv` 0.47, `de` second at 0.15), so its "whole clip" is its first 3 s.

The same 24 clips under simple decision rules (computed from the stored probabilities, no extra model calls; 95 %
Wilson intervals in brackets):

| Rule | first 1 s | first 3 s | whole clip |
|---|---|---|---|
| Whisper's top label over its 100 languages (open set) | 8/24 [18–53 %] | 20/24 [64–93 %] | 23/24 [80–99 %] |
| Top label among DE/FR/IT/EN only (closed set) | 16/24 [47–82 %] | 23/24 [80–99 %]; the miss went to `it` | 24/24 [86–100 %] |
| Closed set of 7 (adds es, nl, pt) | 13/24 | 22/24 | 24/24 |
| Open set, act only if p ≥ 0.8 | acts on 5, 2 right (wrong: `pl` 0.93, `nl` 0.89, `en` 0.80) | acts on 17, all right | acts on 22, all right |
| Closed set of 4, act only if the renormalised p ≥ 0.8 | acts on 7, 5 right (wrong: `en` 0.94, `fr` 0.83) | acts on 18, all right | acts on 22, all right |

Two more observations:

- The bench role's smoke test on the CSS challenge voice messages (same turbo model, 8 threads, 18:08–18:19,
  `voicebench/smoke.json` in the shared scratchpad): 8 Swiss German clips (Basel, Bern, Valais, central, two each):
  first 1 s 7/8 (the second Basel message gave `nl` 0.84), first 3 s and whole clip 8/8; median P(de) 0.85, 0.995,
  0.997. The voice messages did better at 1 s than the read ASGDTS sentences (7/8 against 8/24); with 8 clips that
  may be chance or what is said in the first second.
- In a first partial run with a 1.5 s window, an Aargau clip gave `nl` 0.94 (`de` 0.03) at 1.5 s and `de` 0.94 at 3 s.

Luxembourgish (6 FLEURS `lb_lu` test clips; the FLEURS metadata has no speaker IDs): Whisper never said `lb`. First
1 s: `de` 4, `fr` 1, `ru` 1 (median P(de) 0.32); first 3 s and whole clip: `de` 6/6 (median P(de) 0.93 and 0.91).
P(lb) stayed below 0.0001 in every window. A one-call check (`lb_check.py`, 18:37) on the 3 s window of the first clip
returned all 100 labels, with `lb` at rank 82 and P(lb) = 2.7e-10, so the zero is real, not a missing key. Whisper
turbo hears Luxembourgish as German. For Hemy that means: answer in German and keep French one tap away;
Luxembourg is 0.3 % of Basel's nights (section 5).

What this shows:

- **One second of Swiss German is not enough, and a confidence threshold does not rescue it.** Whisper's top label
  was wrong for two clips in three, and some wrong answers were confident (`pl` 0.93, `nl` 0.89; `en` 0.94 after
  renormalising over DE/FR/IT/EN).
- **At 3 s, "closed set + renormalised p ≥ 0.8" acted on 18 of 24 clips and was right every time**; the other 6
  stay undecided and keep the current language. That is the rule proposed in 2.4. The open set without a threshold
  made 4 errors at 3 s, all into languages outside DE/FR/IT/EN (`no`, `nl`, `sv`, `sl`).
- **Valais is again the hardest** (3 s: 4/6, median P(de) 0.38; only 2 speakers, so an anecdote), as in the WER
  studies (1.1). Basel did no worse than Bern or Zurich here (1 s: 3/6, 3 s: 5/6), although the one CSS miss at 1 s
  was a Basel message.
- Limits: 24 read clips from 20 speakers, one model (turbo, int8, CPU), no 2 s window, no noise, no spontaneous
  speech; the intervals are wide. Section 6's set should replace these numbers before anyone quotes a rate.

### 2.4 What this means for the build (proposals for VOICE.md, to be tuned on section 6's set)

1. **Reply language, not dialect.** Map every German-family variety to the reply language `de`: Swiss German,
   Austrian, Bavarian, Alsatian, Liechtenstein, and Luxembourgish (Whisper says `de` for it anyway; map `lb` to `de`
   in case it ever appears). Write German replies in Swiss Standard German for everyone (section 4).
2. **Length and confidence gate.** Below 3 s of speech (after VAD) never switch the session language: at 1 s the
   top label was wrong for 16 of 24 Swiss German clips, some at p ≥ 0.89, and a threshold did not filter them out
   (2.3). From 3 s on, switch only when the best offered language has a renormalised probability ≥ 0.8 (tonight: 18
   of 24 Swiss German clips, all right; the other 6 stayed in the current language). 2 s was not measured; whether
   2 s plus agreement with the previous turn is safe must come from blocks B–D. The cost: a guest whose first words
   are a short "Hello" is not switched by voice; the language buttons on the screen cover that case, and block D
   measures how often it happens.
3. **Candidate set.** Renormalise Whisper's probabilities over the languages Hemy can answer in (DE, FR, IT, EN plus
   whatever Apertus handles well among es, nl, pt, tr, pl, zh) and treat everything else as "offer a choice". On
   Swiss German the closed set of four turned the 4 open-set errors at 3 s (`no`, `nl`, `sv`, `sl`) into 1 (`it`,
   below the 0.8 gate); adding es, nl and pt cost one more clip at 3 s (22/24 against 23/24).
4. **English, Dutch and the other Germanic look-alikes.** The commonest wrong labels for Swiss German were `en` (4 of
   24 at 1 s) and `nl` (3 of 24 at 1 s, 1 at 3 s), then `sv` and `no`. English is offered, so it needs the gate in
   item 2 like everything else. If Dutch is offered (2.6 % of Basel's nights), give it the same 3 s / 0.8 gate; do not
   map `nl` to `de` unconditionally.
5. **Sticky session with a visible override.** The language bar on the screen stays tappable; one "Merci" or "Okay"
   must never flip the language: Duden labels "merci" (= danke) "besonders schweizerisch" [S26], so a Swiss German
   speaker saying it is not switching to French.
6. **Never use the booking's `lang` as a prior before the guest is verified** (it would reveal who is in the room).
7. **Transcription route.** After the language decision, decode with the language token fixed (`de` for all
   German-family speech), task `transcribe`, `condition_on_previous_text=False`, VAD on. For `de`, the MIT Swiss
   German turbo fine-tune [S3] is the clean candidate if the bench shows it beats base turbo on blocks B and D
   without hurting Standard German; otherwise keep base turbo. Judge it on ASGDTS, the CSS clips and the consented
   recordings, not on SPC_R: it was trained on SPC v2 (Bern parliament) [S3], and SPC_R comes from the same parliament
   (overlap of the actual sessions not checked).
8. **Slots are confirmed, not trusted.** Room numbers, times and amounts heard in Swiss German go back to the guest
   as big tappable text ("Zimmer 214?") before any action; Apertus never fills a slot from a transcript alone.
9. **GlotLID only for typed text.** It cannot see Swiss German in Whisper output; it can greet a guest who types
   Romansh or Swiss German on the keyboard.

## 3. Evaluation data: what we may use tonight

| Set | What | Licence (checked at source) | Access | Tonight? |
|---|---|---|---|---|
| **ASGDTS**, FHNW i4ds "All Swiss German Dialects Test Set" v1 (2021) | 5,750 clips, 12.72 h, 178 speakers; read Common Voice German sentences spoken in dialect; Standard German reference; canton label per speaker (BS speakers are labelled BL). Clips per label: BE 1,350, ZH 960, SG 770, AG 720, BL 360 (13 speakers), LU 340, TG 330, SO 240, ZG 200, VS 110 (3 speakers), UR 100, GR 80, SZ 60, FR 50 (1 speaker), GL 40, SH 30, NW 10 | MIT (README inside the zip; i4ds page) | one 1.60 GB Dropbox zip, no registration; HTTP range requests work, so the metadata (1.1 MB) and a stratified sample (74 clips, 21 MB) took 19 s (section 8) | **yes, primary dialect set** [S9] |
| **FLEURS** (google/fleurs) | ~10 s read Wikipedia sentences, 102 languages incl. `lb_lu`, `de_de`, `fr_fr`, `it_it`, `en_us`, `nl_nl`, `af_za`; no Swiss, Austrian or Romansh labels | CC-BY-4.0 (HF metadata) | test `tar.gz` 0.16–0.57 GB each for `de_de`, `lb_lu`, `nl_nl`, `af_za`; streaming the first N clips downloads only a few MB (12 `lb_lu` clips: 7.9 MB) | **yes** (the bench role already has 13 languages × 20) [S15] |
| **SPC_R** (i4ds/spc_r) | Bern cantonal parliament, Swiss German speech, Standard German text; ≈555 h, test 679 rows (30 h, long segments) | CC-BY-4.0 (HF card; the card's "share-alike" wording contradicts CC BY) | HF datasets-server rows API, no account | **yes** (bench role has 50 rows) [S14] |
| **CSS challenge clips** (HackApertus/basel-css) | 10 voice messages: Basel ×2, Bern ×2, Valais ×2, central Swiss ×2, French ×2 | Apache-2.0 (GitHub API: public repo, licence Apache-2.0) | already in `src/data/eval/voice/` | **yes** |
| Swiss Parliaments Corpus v1/v2, Gemeinderat Zürich audio, GER-HSR-1K | parliament speech / unlabelled audio / human ratings of an STT system | MIT (i4ds page) | Dropbox links | optional [S9] |
| SDS-200 | 200 h, all dialects, crowdsourced | "META-SHARE ResearchUsageOnly NoRedistribution"; commercial on request | signed licence by e-mail; a free 20-utterance sample zip (licence of the sample not stated) | no (at most a private smoke test, never shipped) [S10] |
| STT4SG-350 | 343 h, 7 regions balanced, 316 speakers | same research-only licence | signed licence by e-mail | no [S10][S2] |
| SwissDial (ETH MTC) | ~3 h per dialect × 8 (AG, BE, BS, GR, LU, SG, VS, ZH), Swiss German + Standard German text | page: "freely available to the research community"; HF re-uploads are tagged CC-BY-NC-4.0 | JotForm (name, e-mail, organisation, use) | no [S11][S12] |
| ArchiMob (UZH) | spontaneous Swiss German oral-history interviews, release 2 with utterance alignment (size per a search snippet: ~70 h, 43 recordings) | "Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International License" | audio through SWISSUbase (samples doi:10.48656/kdap-cy77, full set doi:10.48656/brdm-ht43; access terms there not checked) | no (NC-SA) [S13] |
| Common Voice 27.0 (11 Sep 2026) | `de` 1,394.8 validated h; clip counts by self-reported accent: `germany` 630,585, `austria` 26,737, `switzerland` 18,419, `liechtenstein` 92, `luxembourg` 65 (Standard German read with that accent, not dialect); `fr` 1,108.3 h; `it` 363.9 h; `rm-sursilv` 7.9 h; `rm-vallader` 2.5 h; `gsw` 0.8 h, 46 speakers, which is **Alsatian** (variants `gsw-FR-nordalem`, `gsw-FR-sudnalem`, `gsw-FR-rhinfran`); no `lb` | CC0 | only through Mozilla Data Collective since Oct 2025, account + terms required | only if someone makes an account: the only open source of Swiss-accented Standard German, Austrian German, Romansh and Alsatian audio [S16] |
| Betthupferl (Interspeech 2025) | 4 h read Bavarian, Franconian, Alemannic (Germany) | not stated on the arXiv page | – | no (licence unknown) |

Gaps for tonight: no open Austrian/Bavarian dialect audio, no Romansh or Alsatian audio without a Mozilla account,
no spontaneous hotel-style Swiss German. The consented recordings (section 7) fill the last gap.

Submission rule (event T&C as quoted in NOTES.md): everything submitted becomes open source, and pre-existing material
may be included only if it is licensed compatibly. MIT, Apache-2.0, CC-BY-4.0 and CC0 sets are fine with attribution;
research-only and NC sets must not enter the repo at all. Safest: ship a fetch script and the result numbers, not
third-party audio.

## 4. What Swiss guests expect

- **Spoken dialect, written Standard German.** German-speaking Switzerland is a "medial diglossia: the spoken
  language is Swiss German …; the written language is a Swiss variety of Standard German"; written dialect appears
  in informal settings such as ads and chat messages [S1]. Speaking dialect to Hemy is normal; a hotel answering
  in written dialect would be unusual (inference from [S1]; the los-emal team: "Answering in Standard German is
  socially accepted" [S8]). The sibling note `research-models.md` found no usable open Swiss German voice, so the
  spoken reply is Standard German too.
- **Swiss spelling.** Federal Chancellery guide: "Dieser Buchstabe [ß] wurde in der Schweiz seit den 1950er-Jahren
  langsam verdrängt und wird seit den 1970er-Jahren nicht mehr geschrieben. Man schreibt stattdessen Doppel-s: ss."
  [S21]. Post-process every German reply: `ß` → `ss` (safe in Swiss usage, no exceptions needed).
- **Formats** (federal writing rules [S22]): time "7 Uhr", "14.30 Uhr" ("Zwischen den Stunden und den Minuten steht
  ein Punkt (kein Doppelpunkt)", §533); money "Fr. 15.40", "Fr. 20.–", decimal point between francs and rappen
  (§543, §514); dates day/month/year ("4. Dezember 2026"). ICU/CLDR (Node 22, ICU 78) formats `de-CH` as
  "CHF 1'250.50" and times as "14:30" [S23]; the federal rule is the point ("14.30 Uhr"). Pick one and keep it;
  fixed facts (times, prices, room numbers) come from code templates anyway (CONTRACT §6).
- **Greeting.** SRF's dialect atlas: "«Grüezi» im Zentrum und im Osten, «Grüessech» im Westen", and today people
  in central and north-western Switzerland also greet with "Grüezi", "besonders die jüngere Generation" [S29]; the
  Basel form is "griezi", "grüezi in other dialects, still more common" [S24]. Use "Grüezi" in the German UI for every German
  speaker. Untested risk: a German TTS voice may mispronounce "Grüezi"; listen before shipping it in audio.
- **Swiss French.** "Conformément à l'usage suisse romand … déjeuner pour le repas du matin, dîner pour celui de
  midi, et souper pour celui du soir" (Nissille, Glossaire des patois de la Suisse romande, CILPR 2013) [S31]. A guest asking "À quelle heure est le déjeuner ?" in the morning
  may mean breakfast: French replies should say "petit-déjeuner" with the hours, and the info answer should treat
  "déjeuner" as ambiguous. Number words septante/huitante/nonante are Swiss/Belgian (**unverified here**); write
  digits.
- **Swiss Italian (Ticino, south Grisons).** Standard Italian with Swiss administrative terms; nothing found tonight
  that changes the reply rules beyond CHF formats (`it-CH` "CHF 1250.50" in ICU [S23]).
- **Romansh.** 0.4 % name it as a main language (2024) [S27]; "Romansh speakers are unique in that they are all
  bilingual" (Swiss foreign ministry) [S28]. Whisper cannot recognise it (no token) and its behaviour on Romansh
  audio is untested; a Romansh speaker can be served in German (or Italian), since all of them speak a second national
  language [S28]. Greeting "Allegra" (title of
  [S28]) is an optional courtesy only if a guest types Romansh (GlotLID `roh`).
- **Language shares** (BFS, 2024, multiple answers allowed): German incl. Swiss German 61 %, French 23 %, Italian
  8 %, Romansh 0.4 %, non-national languages 24 % [S27]. 65 % of the population speak Swiss German at least weekly
  (BFS ESRK via horizont.net, **secondary**).

## 5. Basel specifics

- **Guests** (Statistisches Amt Basel-Stadt, open data 100107, CC BY 4.0, monthly HESTA-based figures, Basel-Stadt
  hotels) [S30]:

  | Origin (nights 2025) | Nights | Share | Reply language |
  |---|---|---|---|
  | Switzerland | 627,267 | 37.2 % | de (mostly; fr, it from Romandie/Ticino) |
  | Germany | 224,286 | 13.3 % | de |
  | USA | 157,617 | 9.3 % | en |
  | United Kingdom | 101,493 | 6.0 % | en |
  | France | 58,879 | 3.5 % | fr |
  | Italy | 51,864 | 3.1 % | it |
  | Spain | 45,631 | 2.7 % | es |
  | Netherlands | 43,391 | 2.6 % | nl (or en/de) |
  | Türkiye | 25,298 | 1.5 % | tr |
  | India | 20,206 | 1.2 % | en |
  | Poland | 19,196 | 1.1 % | pl |
  | Austria | 18,208 | 1.1 % | de |
  | Belgium | 18,003 | 1.1 % | fr/nl |
  | China (+ Taiwan, Hong Kong) | 18,868 | 1.1 % | zh |
  | Luxembourg | 5,141 | 0.3 % | de/fr (lb not needed as a reply language) |

  Total 1,686,289 nights in 2025 (1,553,925 in 2024, same ranking at the top). Countries whose main language is
  DE/EN/FR/IT account for 77.2 % of nights (my sum of CH, DE, US, UK, FR, IT, AT, AU, CA, IE, LU, LI, NZ/Oceania and
  half of BE); Spanish-speaking countries 3.2 %, Dutch (NL + half of BE) 3.1 %, Portuguese 1.3 %, Chinese 1.1 %,
  Arabic-speaking countries 0.8 %. Most of the rest can fall back to English. Country of residence is not language:
  these shares only rank the languages to test.
- **Neighbours.** Basel German is "a Low Alemannic linguistic exclave in the High Alemannic region" [S24]. Across the
  border, Alsace (Saint-Louis) and Baden (Lörrach, Weil am Rhein) also speak Alemannic dialects (that they are the
  closest relatives of Basel German is my reading, **not checked tonight**). In Alsace 43 % of adults called themselves
  dialect speakers in 2012 (OLCA/EDinstitut survey, **search snippet**); they live in France, so French is the safe
  second offer (**inference**). For Hemy an Alsatian or Markgräfler speaker is "German" to Whisper (no token) and is
  served in German or, by tapping, in French. Not measured tonight (no Alsatian audio without an account).

## 6. Recommended evaluation set for tonight (languages × varieties × clip lengths)

Clip lengths for every row: **1 s, 2 s, 3 s and full**, cut after VAD from the start of speech. Hotel utterances are
short ("Zimmer 214", "Ich ha mi Schlüssel verlore"), so 1–3 s is the realistic case, not the 10 s FLEURS sentence.

| Block | Language / variety | Source | Clips | Purpose |
|---|---|---|---|---|
| A | de, fr, it, en (the four UI languages) | FLEURS (bench role, 20 each) | 80 | baseline LID + WER |
| A | es, nl, tr, pl, pt, zh, ja, ar, ru, uk (next guest languages) | FLEURS (bench role has es, pt, nl, ru, uk, ar, zh, ja, tr; add `pl_pl`) | 20 each | do they get their language or a clean fallback |
| B | Swiss German, stratified by dialect | ASGDTS: BL (Basel) 20, BE 20, ZH 20, VS 15, SG 10, AG 10, LU 10, GR 10, FR 5 | 120 | LID per dialect and length; WER/slot accuracy of base turbo vs the MIT Swiss fine-tune |
| B | Swiss German, parliament long-form | SPC_R (bench role) | 50 | long-form behaviour, hallucination |
| B | Swiss German, real voice messages | CSS clips | 8 (+2 French) | closest to a guest's voice message |
| C | Neighbours that confuse | FLEURS `lb_lu` 20, `nl_nl` 20, `af_za` 10, `de_de` 20 | 70 | the de/lb/nl/af boundary |
| D | Live, consented (section 7) | 3–6 people × 15 prompts, at Hemy's mic or a laptop at 1 m, with lobby noise | 45–90 | the real case Helbling described |
| E | Noise | block B and D clips mixed with babble (other FLEURS speakers) at 10 dB and 5 dB SNR | 2× | "a lot of people talking" |
| F | Negatives | silence, coughs, background talk only | 20 | must produce no language switch and no transcript |

Report per block × length: top-1 LID accuracy with Wilson 95 % intervals; accuracy after mapping to the reply
language (Swiss German, Austrian, Bavarian, Alsatian → `de`); the confusion list; for the decision rule of 2.4
(offered languages only, renormalised p ≥ 0.8, at least 3 s) how often it acts, how often it is right when it acts,
and, on blocks A and D, how often a guest who really speaks FR, IT or EN stays in German; for B and D also WER (lower case,
punctuation off, ß → ss on both sides), meaning kept (a native speaker's yes/no on 30 clips), and slot accuracy for
numbers, times and items. Keep speakers apart when splitting tuning and test (ASGDTS VS has only 3 speakers, FR 1:
report those as anecdotes, not rates).

## 7. Protocol: recording consenting people tonight (never stored in the repo)

1. **Who:** teammates and volunteers in the building (FHNW campus, Helbling staff, other hackers), ideally Basel,
   Bern, Zurich, Valais speakers plus anyone speaking Swiss French, Ticino Italian, Austrian or Bavarian German,
   Alsatian, Romansh, Luxembourgish, Dutch. Participant code only (P01…), plus self-reported variety ("Basel",
   "Wallis"…). No name, no age, no other data.
2. **Consent, read aloud before recording:** "We record about 15 short sentences to test whether Hemy recognises your
   language. The audio stays on this laptop in a temporary folder, is used only tonight to compute accuracy figures,
   and is deleted by Saturday 14:00. Only the numbers are kept. No voiceprint, no speaker identification. You can
   stop at any time and we delete your clips." Record a yes. Tick the participant code in a paper or text list.
3. **Where the files go:** `/dev/shm/hemy-voice-consented/` (RAM, gone on reboot) or another folder outside
   `~/projects/hack-apertus-basel/`, because that project folder syncs to the Mac Studio every few minutes. Never under
   `src/data/`, never in git, never uploaded. Only the per-clip result lines (participant code, variety, prompt id,
   length, detected language, probabilities, WER) go into `pitch/data/results/voice.json`.
4. **How:** 16 kHz mono WAV; through the robot's microphone if it is reachable, otherwise a laptop mic at about 1 m;
   half the prompts in a quiet corner, half with people talking nearby; push-to-talk like a guest would use it.
5. **Prompts.** Give the speaker the Standard German (or French/Italian/English) sentence and ask them to say it the
   way they would naturally say it to a hotel receptionist, in their own dialect. Do not hand out dialect spellings.
   1. (1 word) "Grüezi" / "Bonjour" / "Hello"
   2. (1 word) "Ja." 3. "Merci." 4. "Nein, danke."
   5. "Ich habe meinen Zimmerschlüssel verloren."
   6. "Mein Zimmer ist die zweihundertvierzehn." (slot: 214)
   7. "Wann gibt es Frühstück?"
   8. "Können Sie mir für halb sieben ein Taxi bestellen?" (slot: 06:30)
   9. "Ich möchte einchecken, ich habe auf Meier reserviert."
   10. "Wo kann ich mein Auto parkieren?"
   11. "Ich hatte an der Bar zwei Bier und eine Portion Erdnüsse." (slots: items)
   12. "Gibt es heute Nacht noch ein freies Zimmer?"
   13. "Sprechen Sie Englisch?" (explicit language request)
   14. One free sentence of their choice, 5–10 s.
   15. Code-switch: "Kann ich mit TWINT zahlen, or only with card?"
6. **Reference text:** the Standard German sentence above (for the free sentence the speaker dictates a Standard
   German version). Slots are scored exactly.
7. **Deletion:** `rm -rf /dev/shm/hemy-voice-consented` after the numbers are written; note the time in NOTES.md.

## 8. Commands that reproduce the claims (run 4 Dec, 18:00–18:37)

Scripts are in this role's scratchpad (`/tmp/claude-1000/s/965696757333/scratchpad/scripts/`); the two short ones
that matter are copied in full below so they survive a reboot. Downloaded audio was kept in the scratchpad, never in
the repo.

```bash
# Whisper's language codes (S17): 100 codes, no gsw/rm/bar
hemy/.venv/bin/python -I -c "from faster_whisper.tokenizer import _LANGUAGE_CODES as L; print(len(L), 'gsw' in L, 'rm' in L, 'lb' in L)"
# -> 100 False False True

# ASGDTS: list the remote zip and fetch README + metadata through HTTP range requests (no registration)
python3 -I rangezip.py 'https://www.dropbox.com/s/rfmjqkdjox7xstq/clickworker_collection_1.zip?dl=1' list
# -> 10 members, archive 1,603,017,371 bytes, 1,347 bytes fetched for the listing
python3 -I rangezip.py '<same url>' get . Clickworker_Test_Set/README.txt Clickworker_Test_Set/all.tsv
# README: "License: MIT", "Number of utterances: 5750", "Hours of audio: 12.72", "BS speakers are labeled as BL"

# Stratified sample by canton (stops downloading when the quotas are met): 74 clips in 19 s
python3 -I asgdts_sample.py clips all.tsv BL=12,BE=10,ZH=10,VS=10,SG=6,AG=6,LU=6,GR=6,FR=4,UR=4

# Basel guest origins (S30)
curl -s 'https://data.bs.ch/api/explore/v2.1/catalog/datasets/100107/records?select=herkunftsland,sum(anzlogiernaechte)%20as%20n&where=jahr=2025&group_by=herkunftsland&order_by=n%20desc&limit=20'

# Swiss number formats in ICU (S23)
node -e 'console.log(new Intl.NumberFormat("de-CH",{style:"currency",currency:"CHF"}).format(1250.5))'   # CHF 1'250.50

# LID probe (2.3): Silero VAD, then detect_language on the first 1 s, the first 3 s and all of the speech
hemy/.venv/bin/python -I lid_probe.py results/lid_probe3.jsonl \
    gsw=dl_asgdts/sub_rest:dl_asgdts/sub_rest/sample.tsv lb_lu=dl_fleurs/sub_lb6
# Tables of 2.3 (per-dialect table, decision rules, Wilson intervals) from the stored probabilities
python3 -I lid_block.py results/lid_probe2_partial.jsonl results/lid_probe3.jsonl
# One call: is `lb` among the 100 returned labels? -> n_labels 100 | top de 0.9809 | 'lb' present: True | rank 82 | P(lb) = 2.72e-10
hemy/.venv/bin/python -I lb_check.py dl_fleurs/sub_lb6/10000913250618525216.wav
```

Core of `lid_probe.py` (faster-whisper 1.2.1, model `mobiuslabsgmbh/faster-whisper-large-v3-turbo` snapshot
`0a363e91…`, int8, CPU, 6 threads):

```python
m = WhisperModel(MODEL, device="cpu", compute_type="int8", cpu_threads=6)
for f in files:
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", f, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                         check=True, capture_output=True).stdout
    a = np.frombuffer(raw, dtype=np.float32).copy()
    ts = get_speech_timestamps(a, VadOptions())                      # faster_whisper.vad (Silero)
    sp = np.concatenate(collect_chunks(a, ts)[0]) if ts else a
    for D in (1.0, 3.0, None):                                       # first 1 s, first 3 s, all speech
        x = sp if D is None else sp[: int(D * 16000)]
        lang, p, allp = m.detect_language(audio=x)                   # top label, its p, all 100 (label, p)
        write_jsonl(clip=f, dur=D, top1=lang, p_top1=p, p=dict(allp))
```

`rangezip.py` (HTTP range reader for remote zips; Dropbox temporary links are resolved again on every request):

```python
import io, sys, os, zipfile, urllib.request
class HttpRangeFile(io.RawIOBase):
    def __init__(self, url):
        self.url = url
        req = urllib.request.Request(url, headers={"Range": "bytes=0-0", "User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req) as r:
            self.size = int(r.headers["Content-Range"].split("/")[1])
        self.pos = 0; self.fetched = 0
    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.pos
    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else self.pos + off if whence == 1 else self.size + off
        return self.pos
    def read(self, n=-1):
        if n is None or n < 0: n = self.size - self.pos
        if n == 0 or self.pos >= self.size: return b""
        end = min(self.size, self.pos + n) - 1
        req = urllib.request.Request(self.url, headers={"Range": f"bytes={self.pos}-{end}", "User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req) as r: data = r.read()
        self.pos += len(data); self.fetched += len(data); return data
    def readinto(self, b):
        d = self.read(len(b)); b[:len(d)] = d; return len(d)
if __name__ == "__main__":
    url, cmd = sys.argv[1], sys.argv[2]
    f = HttpRangeFile(url); z = zipfile.ZipFile(io.BufferedReader(f, buffer_size=1 << 16))
    if cmd == "list":
        for i in z.infolist(): print(i.file_size, i.filename)
    elif cmd == "get":
        for name in sys.argv[4:]:
            with z.open(name) as src, open(os.path.join(sys.argv[3], os.path.basename(name)), "wb") as dst:
                dst.write(src.read())
```

`asgdts_sample.py` (the clips sit in an uncompressed `clips.tar` inside the zip, so one range request streams the tar
from its start and stops when every canton quota is met):

```python
import sys, os, io, csv, struct, tarfile, zipfile, urllib.request, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rangezip import HttpRangeFile
URL = "https://www.dropbox.com/s/rfmjqkdjox7xstq/clickworker_collection_1.zip?dl=1"
out, meta, spec = sys.argv[1], sys.argv[2], sys.argv[3]
quota = {k: int(v) for k, v in (x.split("=") for x in spec.split(","))}
rows = {r["path"]: r for r in csv.DictReader(open(meta, encoding="utf-8"), delimiter="\t")}
f = HttpRangeFile(URL); z = zipfile.ZipFile(io.BufferedReader(f, buffer_size=1 << 16))
info = z.getinfo("Clickworker_Test_Set/clips.tar"); assert info.compress_type == zipfile.ZIP_STORED
f.seek(info.header_offset); hdr = f.read(30); n_name, n_extra = struct.unpack("<HH", hdr[26:30])
start = info.header_offset + 30 + n_name + n_extra
req = urllib.request.Request(URL, headers={"Range": f"bytes={start}-{start + info.file_size - 1}", "User-Agent": "Mozilla/5.0"})
got = collections.Counter(); kept = []
with urllib.request.urlopen(req) as resp:
    tf = tarfile.open(fileobj=resp, mode="r|")
    for m in tf:
        r = rows.get(os.path.basename(m.name)) if m.isfile() else None
        if r and got[r["accent"]] < quota.get(r["accent"], 0):
            open(os.path.join(out, os.path.basename(m.name)), "wb").write(tf.extractfile(m).read())
            got[r["accent"]] += 1; kept.append(r)
        if all(got[k] >= v for k, v in quota.items()): break
with open(os.path.join(out, "sample.tsv"), "w", encoding="utf-8", newline="") as fo:
    w = csv.writer(fo, delimiter="\t"); w.writerow(["path", "accent", "client_id", "sentence"])
    for r in kept: w.writerow([r["path"], r["accent"], r["client_id"], r["sentence"]])
```

Builder note found on the way: in `hemy/.venv`, `faster_whisper.decode_audio` (1.2.1) fails with PyAV 19.0.2
(`TypeError: open() got an unexpected keyword argument 'metadata_errors'`). Decode with ffmpeg or soundfile and pass a
16 kHz float32 numpy array instead.

## 9. Sources

- [S1] Dolev, Lutz, Aepli: "Does Whisper Understand Swiss German? An Automatic, Qualitative and Human Evaluation",
  VarDial 2024, pp. 28–40. https://aclanthology.org/2024.vardial-1.3.pdf (read in full via pdftotext)
- [S2] Plüss et al.: "STT4SG-350: A Speech Corpus for All Swiss German Dialect Regions", arXiv 2305.18855 (abstract)
- [S3] https://huggingface.co/gcoli/whisper-large-v3-turbo-swiss-german-mit (card, modified 2026-09-27; licence MIT)
- [S4] https://huggingface.co/gcoli/whisper-large-v3-swiss-german-mit (card, 2026-10-23; MIT)
- [S5] https://huggingface.co/Flix-AI/flix-swissgerman-full (card); Akeret, arXiv 2606.07608 (HTML read, first 100k chars)
- [S6] https://huggingface.co/Flurin17/whisper-large-v3-turbo-swiss-german (card; CC-BY-NC-4.0)
- [S7] https://huggingface.co/nizarmichaud/whisper-large-v3-turbo-swissgerman ("MODEL TAKEN DOWN")
- [S8] los-emal technical report (Hack Apertus online, track 2B), local copy
  `research/2026-12-02-idea-scan/data/ws01/reports_txt/los-emal.txt`; github.com/Alise441/los-emal
- [S9] https://www.cs.technik.fhnw.ch/i4ds-datasets (SPC, ASGDTS, Gemeinderat Zürich, GER-HSR-1K; all "License: MIT");
  ASGDTS README inside `clickworker_collection_1.zip`
- [S10] https://swissnlp.org/home/activities/datasets/ (STT4SG-350, SDS-200 licences and access)
- [S11] https://mtc.ethz.ch/publications/open-source/swiss-dial.html and its JotForm
- [S12] https://huggingface.co/datasets/buenavista62/swissdial_dataset_v1_1 (HF tag cc-by-nc-4.0; third-party upload)
- [S13] https://spur.uzh.ch/en/research/projects-all/lab-projects/ArchiMob0.html (licence and SWISSUbase links)
- [S14] https://huggingface.co/datasets/i4ds/spc_r; Timmel et al., arXiv 2506.07726
- [S15] https://huggingface.co/datasets/google/fleurs (HF API: licence cc-by-4.0, file sizes)
- [S16] Common Voice stats `datasets/scripted-speech/cv-corpus-27.0-2026-09-11.json` in github.com/common-voice/cv-dataset;
  MDC requirement: https://huggingface.co/spaces/mozilla-foundation/README
- [S17] faster-whisper 1.2.1 `faster_whisper.tokenizer._LANGUAGE_CODES` in `hemy/.venv`
- [S18] https://huggingface.co/facebook/mms-lid-256 (and -126, -4017): `config.json` labels, HF licence cc-by-nc-4.0
- [S19] https://huggingface.co/speechbrain/lang-id-voxlingua107-ecapa (Apache-2.0; `label_encoder.txt`)
- [S20] https://huggingface.co/cis-lmu/glotlid (Apache-2.0 plus notices; label list in README)
- [S21] Schweizerische Bundeskanzlei, "Leitfaden zur deutschen Rechtschreibung", 4th ed. 2017 (copy:
  https://kr-geschaefte.zug.ch/dokumente/11186/3468-2-17179_Beilage1-Leitfaden-Bund.pdf)
- [S22] Schweizerische Bundeskanzlei, "Schreibweisungen", 2nd ed. 2013, corrected 2015, §514, §533, §543 (copy:
  https://kr-geschaefte.zug.ch/dokumente/11187/3468-2-17179_Beilage2-Schreibweisungen-Bund.pdf)
- [S23] Node 22.23.3, ICU 78.3, CLDR 48 `Intl` output on this laptop
- [S24] https://en.wikipedia.org/wiki/Basel_German
- [S25] Timmel, Paonessa, Vogel, Perruchoud, Kakooee: "Fine-tuning Whisper on Low-Resource Languages for
  Real-World Applications", arXiv 2412.15726 (FHNW; read via pdftotext)
- [S26] https://www.duden.de/rechtschreibung/merci ("Gebrauch: besonders schweizerisch")
- [S27] https://statistik.admin.ch/de/redirect/bfs/de/home/statistiken/bevoelkerung/sprachen-religionen/sprachen.html (BFS, 2024)
- [S28] https://www.aboutswitzerland.eda.admin.ch/en/allegra-a-look-at-romansh-switzerlands-fourth-language
- [S29] https://www.srf.ch/radio-srf-1/mundart/dialektatlas-schweiz-gruessen-beim-wandern-siezen-im-buero-alt-und-jung-im-vergleich
- [S30] https://data.bs.ch/explore/dataset/100107/ (Statistisches Amt Basel-Stadt, "Monatliche Ankünfte und
  Logiernächte", CC BY 4.0, temporal coverage 2015-01 to 2026-10, modified 2026-11-12)
- [S31] Nissille: "« Goûter par cœur » : quand l'implicite s'invite dans un article du Glossaire des patois de la
  Suisse romande", CILPR 2013, https://web-data.atilf.fr/ressources/cilpr2013/actes/section-5/CILPR-2013-5-Nissille.pdf
- Helbling workshop: `recordings/2026-12-04-1034-helbling-hackathon-hotel-guest-verification-without-a-key-20261204_3.md`
  25:01–26:01 and 41:17 (quoted in NOTES.md)
