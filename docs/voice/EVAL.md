# Voice evaluation: held-out test of Hemy's spoken-language decision

Hemy hears a guest, decides which of its four languages (Deutsch, Français, Italiano, English) to answer in, and
asks with two buttons when it is not sure. This file reports how that decision does on audio it never saw while
its thresholds were chosen. The protocol is `docs/voice/VOICE.md` section 8; the numbers are in
`pitch/data/results/voice.json` (section `voice`), one line per measured crop in
`src/data/eval/voice/eval_test_clips.jsonl`.

The prose above the generated block was written by hand (Fri 4 Dec 2026, from 21:39) and must agree with the
tables. Everything between the two `voice_eval:generated` markers is rewritten by
`src/tools/eval/voice_eval.py report`; do not edit it by hand. Section 7 is rebuilt from the same files by
`src/tools/voice/eval_section7.py` (sentences written by hand, every number read from the files).

**Changes of Sat 5 Dec, 01:45 (voice fixer; no audio measured again, every number replayed from the stored crops).**

1. **Gate p ≥ 0.90.** A1 failed at the pre-registered gate p ≥ 0.70 (3 wrong of 606 decided turns from 2 s, all
   Swiss German 3 s crops). VOICE.md 8.4 bound the fallback before the run: P_ACT = 0.90, re-run once, report both.
   `src/hemy/voice/decide.py` now has P_ACT 0.90. Result: 0 wrong of 545 from 2 s, A1 passes; at 2 s 127 instead
   of 156 of 184 first turns are decided, the others asked. Both runs are in section 12 ("A1, both runs").
2. **Apertus judge off by default** (`HEMY_VOICE_JUDGE=0`). With it, A5 failed (the "breakfast menu in German?"
   false switch, p 1.0); the 0.9 fallback did not fix it. The service now runs the request patterns only (19 of 20
   caught, 0 false switches), so A5 passes in the shipped mode. `voice.json` `acceptance.A5.shipped_mode` says
   which mode the pass is for.
3. **Short later turns get the chip.** A later turn of 0.3 to 2 s heard at p ≥ 0.90 as another of the four now
   returns `offer` (the "Continue in X?" chip), never a switch. Measured on the 1 s crops: 73 right chips and
   0 wrong of 189 changed-language turns (S3), 1 chip of 189 for a guest still speaking the session language (S2),
   0 switches either way. Cost: scripted session (b) shows the chip in all 200 sessions (its stand-in is a 0.8 s
   French sentence crop, not the word "Merci", which G3 keeps from chipping). Reason: in the real-engine e2e of
   01:30, "Sorry, English?" (1.05 s, p 0.992) in a German session got a German answer and nothing to tap.

**Real engine through the browser after these changes** (not part of the held-out protocol; 5 Dec 01:52, Chromium's
fake microphone, `src/tests/e2e/voice_real_e2e.mjs`, Whisper turbo int8 on the CPU, Piper, Apertus direct because
the main server was down, load about 3.5): 57 of 57 checks over 19 turns; German, Swiss German (Basel, Zurich),
French, Italian, English decided right at p 0.978 to 1.0; Spanish got "I heard Spanish"; the 1.05 s English turn in
a German session got the chip; `/listen` server time median 3.2 s (2.5 to 5.1 s), of which the language-ID encoder
pass 2.8 s median. The six opt-in real-Whisper unit tests (`HEMY_VOICE_REAL=1`) passed at 02:00 (45.8 s).

`rule_replay.py`'s output changed with the gate (md5 c5fd32df… before, 83a67345… after); its dev tables in
VOICE.md 4.9 stay as they were measured at the dev gate 0.70, and `test_voice.py` checks them at that gate.

## 1. Headline

The block below is rewritten by every `report` run, from the same numbers as the tables of section 12. The pitch
may use only the sentences listed there (`voice.json` `claims`); section 7 explains what they mean.

<!-- voice_eval:headline:start -->
From the run of 2026-12-05T02:06:18+0100 (2385 crops; complete).

**Sentences the pitch may use** (`voice.json` `claims`):

- Held-out test, first turn after 2 s of speech: 127 of 184 turns decided by voice, 0 wrong (95 % upper bound 2.9 %); the other 57 were asked with two buttons. Public recordings of read and parliament speech in German, Swiss German, French, Italian and English, clean audio.
- One language at a time, first turn after 2 s (held-out clean clips: FLEURS read speech, for French also one Bern parliament clip): German 10 of 10, French 11 of 11, Italian 9 of 10, English 10 of 10 answered in the right language, 0 wrong, 1 asked. Small samples: about 10 clips per language, so the 95 % lower bound of the right rate per language is 60 to 74 %.
- All turn lengths from 2 s together (2, 3, 5 s and whole turns of the same clips): 0 wrong of 545 decided (0.0 %, 95 % interval 0.0 to 0.7 %).
- Swiss German, 63 speakers from 11 dialect regions who are not in the development set: at 2 s 78 of 114 turns answered in German, 0 wrong (95 % upper bound 4.7 %); the 36 others were asked, with German on one of the two buttons 35 of 36 times.
- After 1 s of speech Hemy does not switch: 189 first turns, 0 decided (it asks with two buttons).
- Silence, hum and background talk (20 recordings): 0 language switches.
- Spoken requests ('Parlez-vous anglais ?'), text only: the patterns catch 19 of 20 with no false switch on 20 sentences that only mention a language; with the Apertus judge 20 of 20 and 1 false switch(es); the service runs the patterns only (judge off by default).

**Acceptance (VOICE.md 8.4)**:

- A1 (S1 from 2 s on clean held-out audio (T-A hotel languages + T-B + T-C pooled): at most 1 wrong decision): **pass**
- A2 (S2 and S4: 0 unwanted switches; scripted (b) and (d): 0 switches): **pass**
- A3 (T-E: 0 switches): **pass**
- A4 (/listen p50 <= 4.0 s on the CPU at load <= 8 (or <= 3.0 s on the iGPU)): **pass**
- A5 (E4: 0 false switches): **pass**

**Notes** (`voice.json` `notes`):

- Never claim: dialect detection (the Swiss flag is lexical), noise robustness beyond the T-F numbers, the robot microphone, children, Austrian or Bavarian speech (no audio tested), 'Apertus understands speech', '100 %'.
- Label audit: spc_r/test/638 is labelled Swiss German by the dataset but its reference text starts in French (fr on the 1-5 s crops; whole clip left out (mixed)). Under the dataset label the crops ['2', '3', '5'] would count as wrong first-turn decisions and the crops ['2', '3', '5'] as unwanted switches in a German session (A1, A2). The model's 'fr' answer on spc_r/test/638 at 2 s drew attention to the clip; the audit then ran over all 50 SPC_R clips (dev and test) and flagged 1.
- Noise (push to talk, 10 dB, 2 s): 1 wrong of 96 decided (1.0 %, 95 % interval 0.2 to 5.7 %): above VOICE.md's 1 % line, so the pitch says 'quiet lobby' only.
- Noise (push to talk, 5 dB, 2 s): 2 wrong of 69 decided (2.9 %, 95 % interval 0.8 to 10.0 %).
- Noise (background first, 10 dB, 2 s): 8 wrong of 42 decided (19.1 %, 95 % interval 10.0 to 33.3 %): above VOICE.md's 1 % line, so the pitch says 'quiet lobby' only.
- Noise (background first, 5 dB, 2 s): 11 wrong of 29 decided (37.9 %, 95 % interval 22.7 to 56.0 %).
- Scripted session (b), how A2 is counted: a switch on the 0.8 s French turn (0) or away from German on turn 3 (0). Turn 1 did not end in German in 51 of 200 sessions (asked or misheard); in 2 of them turn 3 switched into German, the wanted follow; read literally ('0 switches'), (b) has 2. A first count of 'any switch on turns 2-3' (6 in the run of 4 Dec, 22:35) mixed these follows with turns from the French Bern clip, which was wrongly in the German pool; that pool now holds German clips only.
- Background talk with no guest (T-E): 0 switches (A3), but 2 answers of 'I heard X' over 20 recordings x 2 scenarios (first turn, settled in German), from 1 of the 10 babble recordings (Whisper heard id); the guest would see the apology and the four buttons.
- Swiss flag (M11): 0 of 148 Swiss German whole turns. The read and parliament sentences contain none of its words (greetings such as 'grüezi', 'Velo', 'parkieren'), so this test says nothing about the flag either way; T-G phrases 1 and 7 would.
- The Apertus judge is off by default (HEMY_VOICE_JUDGE=0, 5 Dec 01:45), because with it A5 fails with the Apertus judge: 1 false switch(es) on 20 mention sentences ([en] Do you have the breakfast menu in German? -> de). The VOICE.md fallback (accept at p >= 0.9) gives 1 false switch(es), so it does not fix it; the patterns alone give 0 false switches and catch 19 of 20.
- A1 failed at the gate bound before the held-out run (p >= 0.70): 3 wrong of 606 decided from 2 s (asgdts/0241b83a-4ca2-43f5-8e3e-b1f8d6b66780 3 s, Whisper en 0.8995; asgdts/0439258e-266e-4913-831b-3df4a514784c 3 s, Whisper sl 0.8827; asgdts/1db18655-1c44-4ba1-a1f8-93dc93152185 3 s, Whisper af 0.7794). The service runs VOICE.md 8.4's pre-registered fallback p >= 0.90; every number above is for that gate. At 2 s it asks 29 more first turns than the 0.70 gate did.
- Planned in VOICE.md 8 and not run: T-G consented recordings (none yet), /reply through the voice service (the porter's answer_info latency is in language_latency.json), the iGPU engine, and the push-to-talk 3 s crops (dropped from the plan for time on 4 Dec, 23:43, before any was measured).
<!-- voice_eval:headline:end -->

## 2. What was tested

The system under test is the production language decision, imported from `src/hemy/voice/decide.py` (rule v1 of
VOICE.md 4.4, the G2 garbage and G3 content-free checks, the spoken-request patterns, the Swiss flag), fed by:

- **Silero VAD v6.3** (MIT): speech segments with the bench settings (threshold 0.5, hysteresis to 0.35, 250 ms
  minimum speech, 100 ms minimum silence, 30 ms pad).
- **Whisper large-v3-turbo** (MIT), CTranslate2 int8 on the CPU, 8 threads: one encoder pass gives the 100 language
  probabilities and then the transcript (beam 5), decoded in the language the provisional decision picks
  (VOICE.md 4.5).
- **Apertus v1.5 8B** (Apache-2.0, Q4_K_M on the local llama-server): only as the one-letter judge of a sentence that
  names a language without a request form (VOICE.md 4.6). Apertus never hears audio.

The eval replays the stages of `hemy.voice.lid.Listener.listen` on each crop: provisional decision, transcript, G2
(a garbage transcript is dropped), request patterns, G3, the judge for a language name (answers cached from the E4
run), then the final decision on the session state. The acoustic part runs through `src/tools/voice/bench.py`'s
pipeline, which uses the same model files and settings as the service's `asr.py` and `vad.py`. `voice.json`
records which rule ran (`rule_impl`) and the SHA-256 prefixes of the code (`code_sha256`). If the production module
cannot be imported, the eval falls back to its own port of VOICE.md 4.4 and says so in `rule_impl`.

Not tested here: the robot's microphone, the browser path (`voice.js`), the TTS voices (apart from the Wi-Fi line
in section 13), the `/reply` path, and real lobby noise. The HTTP latency run (E2) is reported separately when it
exists (section 7). Also not tested here: spoken answers to the lost-key questions, which the captain's ruling of
Sat 5 Dec, 00:10 added (the night pass builds and measures them, `docs/night/WAVE2.md` section 3; this file
measures which language Hemy answers in).

## 3. Data and split

All audio is public, downloaded by `src/tools/voice/fetch_eval_audio.py` (git-ignored under
`src/data/eval/voice/audio/`), and listed with licence, source and SHA-256 per clip in `manifest.jsonl` (DEV) and
`manifest_test.jsonl` (new test clips). `eval_manifest.jsonl` is the assembled list of every DEV and TEST row; the
generated rows (T-E, T-F) carry their recipe and are mixed in RAM, never written to disk.

| block | what | clips | source and licence |
|---|---|---|---|
| DEV | the benchmark's clips: FLEURS 13 languages (130), ASGDTS (74), SPC_R (20), Swiss voice messages CSS (10) | 234 | as in `manifest.jsonl`; used only to choose and check thresholds |
| T-A | FLEURS test clips not in DEV: en, de, fr, it and 9 other languages, 10 each | 130 | google/fleurs, CC-BY-4.0 |
| T-B | SPC_R rows the benchmark did not use (Bern cantonal parliament) | 30 | i4ds/spc_r, CC-BY-4.0 |
| T-C | ASGDTS clips of 63 speakers who are not in DEV, at most 4 per speaker, 11 region labels | 119 | ASGDTS v1 (FHNW), MIT |
| T-D | FLEURS Luxembourgish (lb_lu, without the 12 clips the research probe used) and Polish (pl_pl) | 20 | google/fleurs, CC-BY-4.0 |
| T-E | negatives made in RAM: 5 silences of 2 to 10 s, 5 pink-noise hums at -50 dBFS, 10 recordings of background talk only (4 speakers of other languages from DEV clips, -30 dBFS) | 20 | derived from DEV FLEURS (CC-BY-4.0) |
| T-F | every T-A hotel-language clip and every T-C clip with 4-speaker babble at 10 dB and 5 dB SNR, in two recipes (below) | 318 + 318 | derived, as above |
| T-G | consenting teammates, 10 phrases each, numbers only (`src/tools/voice/record_samples.md`) | see section 7 | not public, never stored outside RAM |

Split rules:

- No TEST clip chose or moved a threshold. The thresholds are VOICE.md's binding values; `voice_eval.py
  calibrate` re-derived them on DEV only (section 4).
- T-C is speaker-disjoint from DEV; `assemble` stops with an error if a T-C speaker id is in DEV.
- FLEURS publishes no speaker ids, so a T-A speaker may also speak in a DEV clip. SPC_R has no speaker ids either
  (parliament members speak many times). Both are stated in `voice.json` `assumptions`.
- The 12 Luxembourgish clips the research role used for its probe are excluded from T-D (`FLEURS_SKIP` in
  `fetch_eval_audio.py`).

**Two noise recipes (T-F).** The babble is 4 FLEURS DEV speakers of other languages, scaled so that the SNR is
measured over the guest's own speech. The first recipe mixed it into the whole clip. The clips start with the
datasets' own silence before the speaker begins (median 2.0 s in ASGDTS, 1.1 s in FLEURS, measured with the same
VAD), which the babble fills: the first seconds of such a "turn" are other people talking, and Hemy's crop of the
first 2 s of speech then holds mostly background talk. That is a real failure mode (a guest who presses the button
and waits while others talk), but it is not "noise under the guest's speech". The second recipe, added at 22:48
after the first results showed this, cuts each clean clip to 0.3 s before its first and after its last speech
segment before mixing (push-to-talk: the guest starts right away). Both are reported, labelled "background first"
and "push-to-talk"; the first keeps only its 2 s crops, the second has 2 s and whole turns.

**Label audit (one clip).** The Bern parliament is bilingual, and SPC_R labels every clip as Swiss German. The
model's French answer on `spc_r/test/638` at 2 s drew attention to that clip: its reference text starts with three
French sentences before the president speaks German. A fixed rule, decided by the reference text and never by the
model, was then run over all 50 SPC_R clips of DEV and TEST: a clip whose reference starts in French is scored as
French on its 1 to 5 s crops, and its whole-clip crop is left out because it mixes two languages. It flagged only
that clip. Because the audit followed a model error, `voice.json` (`test.label_audit`) and the generated notes also
give the decision under the dataset's label, which would count as one wrong decision at 2 s.

## 4. Thresholds: chosen on DEV only

`calibrate` searched minimum speech {1, 2, 3 s} × probability gate {0.5, 0.6, 0.7, 0.8, 0.9, 0.95} × Slavic rule
on/off on the DEV crops of both benchmark engines (iGPU whisper.cpp FP16 and CPU int8). Selection: zero wrong
first-turn decisions on DEV, then the most decided turns, ties to the higher gate and the longer minimum. It
selected 2.0 s, p ≥ 0.70, Slavic rule on (1,367 DEV decisions, 0 wrong), the binding values of VOICE.md. The
binding one-turn switch gate p ≥ 0.90 was kept, although 0.70 was already error-free on DEV (713 switches,
0 wrong). Output: `src/data/eval/voice/eval_calibration.json`, frozen before the test run. The held-out test then failed A1 at 0.70, and
the service moved to the pre-registered fallback 0.90 (changes above); DEV picked 0.70, the test overruled it.

## 5. How a turn and a conversation are simulated

- **Crops.** A turn is the first 1, 2, 3 or 5 s of Silero speech of a clip, or the whole clip's speech (at most
  30 s), cut exactly as `bench.py` cuts them; `speech_s` is the crop length. The service caps a turn at 12 s of
  audio, so a whole-clip crop longer than that stands for a long turn, not for one the kiosk would send. The
  push-to-talk noise mixes (T-F) get 2 s and whole turns (their 3 s crops were dropped from the plan at 23:43 for
  time, before any was measured), the background-first mixes 2 s only; T-A French, Italian and English clips also
  get a 0.8 s crop for scripted session (b); T-E and T-G recordings are one turn each.
- **Scenarios** (VOICE.md 8.2): S1 first turn (no language chosen, kiosk screen in English); S2 settled by voice in
  the guest's language; S3 settled in another of the four (English, or German for English speakers); S4 locked by
  a tap in another language. After a first-turn "ask" nobody taps: the kiosk continues in the first button.
- **Scripted sessions**: (a) three Swiss German turns of one T-C speaker; (b) German 3 s, a 0.8 s French crop,
  German 3 s; (c) German 3 s then English 3 s twice; (d) a locked English session then three German turns;
  (e) transcripts with injected requests.
- **Random code-switching sessions** (seed 7) built from test crops, turn lengths drawn short-heavy (1 s 20 %,
  2 s 30 %, 3 s 25 %, 5 s 10 %, whole 15 %): one language for four turns; a change once (AABBB); one foreign
  turn (AABAA); an unsupported language throughout. A wrong switch is a switch to a language that is not the
  speaker's reply language.
- **Each component alone** (what the fusion buys): Whisper's top label every turn; Whisper with only the
  probability gate; with only the 2 s gate; Whisper renormalised over the four languages; both gates and the
  Slavic rule without text checks or session state; rule v1 as shipped; GlotLID v4 alone on the transcript; rule v1
  with the GlotLID veto (P1, off by default in production).

## 6. Statistics

Every rate is reported as k/n with a Wilson 95 % interval (z = 1.959964), the same as `merge_results.py`'s
checker. Crops of one clip are correlated: the per-length rows count each clip once, and pooled rows across lengths
overstate the independent sample size. Zero wrong out of n is reported with its upper bound, never as "100 %".

## 7. Reading the results

The numbers below are from the run of 2026-12-05 02:06 (2,385 measured crops). The headline block in section 1 and the tables in section 12 are rewritten from the same data by `voice_eval.py report`; if they ever disagree with this prose, the generated blocks are right.

**First turn (A1, M2).** The gate bound before the held-out run was p ≥ 0.70. At that gate, after 2 s 156 of 184 held-out turns were decided by voice, none wrong, but pooled over every length from 2 s (2, 3, 5 s and whole turns of the same clips) 3 of 606 decided turns were wrong (0.5 %, 95 % interval 0.2 to 1.5 %); all 3 are Swiss German (ASGDTS) turns of 3 s: Whisper English at p 0.8995, switched to English; Whisper Slovenian at p 0.8827, "I heard Slovenian" with the four buttons; Whisper Afrikaans at p 0.7794, "I heard Afrikaans" with the four buttons. A1 allows one, so **A1 failed at p ≥ 0.70**, and the service now runs VOICE.md 8.4's pre-registered fallback p ≥ 0.90 (`src/hemy/voice/decide.py`, 5 Dec 01:45; no audio measured again). At p ≥ 0.90: after 2 s of speech 127 of 184 turns in German, Swiss German, French, Italian and English were decided by voice and none was wrong (95 % upper bound 2.9 %); 57 were asked with two buttons, with the guest's language on the first button 55 times and on one of the two 56 times. From 2 s, all lengths: 0 wrong of 545 decided (95 % interval 0.0 to 0.7 %), so **A1 passes at the shipped gate**. The price: 29 more first turns of 184 are asked at 2 s. After 1 s Hemy never decides: all 189 first turns were asked (186 with the guest's language on one of the buttons). Caveat: the English false switch was at p 0.8995, just under the new gate; the margin is thin, and the gate was chosen before this run, not fitted to it.

**One language at a time (M1, M2).** First turn after 2 s of speech on the held-out FLEURS clips, turns answered in the guest's language: German 10 of 10 (95 % interval 72 to 100 %), French 11 of 11 (95 % interval 74 to 100 %), Italian 9 of 10 (95 % interval 60 to 98 %), English 10 of 10 (95 % interval 72 to 100 %); 0 wrong, 1 asked. (French includes the Bern parliament clip that the label audit scores as French.) After 1 s every turn is asked; the guest's language was on one of the two buttons for German 9 of 10, French 11 of 11, Italian 10 of 10, English 10 of 10; at 0.8 s (about one word, such as "Bonjour"; French, Italian and English clips only) the first button, where the kiosk continues when nobody taps, was the guest's language for French 10 of 10, Italian 10 of 10, English 10 of 10. Whisper's top label alone at 1 s: German 6/10, French 11/11, Italian 9/10, English 10/10. Whole-clip transcripts, word error rate: German 3.9 %, French 7.2 %, Italian 1.1 %, English 5.7 %. With push-to-talk babble 10 dB below the voice, first turn at 2 s: German 6 right, 0 wrong, 4 asked of 10; French 10 right, 0 wrong, 0 asked of 10; Italian 8 right, 0 wrong, 2 asked of 10; English 9 right, 0 wrong, 1 asked of 10; whole turns at 10 dB: German 10 right, 0 wrong, 0 asked of 10; French 10 right, 0 wrong, 0 asked of 10; Italian 10 right, 0 wrong, 0 asked of 10; English 10 right, 0 wrong, 0 asked of 10; at 5 dB, 2 s: German 5 right, 0 wrong, 5 asked of 10; French 7 right, 0 wrong, 3 asked of 10; Italian 5 right, 1 wrong, 4 asked of 10; English 6 right, 0 wrong, 4 asked of 10. About ten clips per language is a small sample: it shows no failure of the French or Italian language decision on clean read speech, and it cannot exclude a wrong rate of up to 30 % per language (the Wilson upper bound of 0 wrong in about 10). The captain's report at 00:10 that French and Italian "don't work properly" concerns the running product; this test covers the language decision and the transcript on recorded clips, not the browser microphone path (`voice.js`), the robot's microphone, the reply text or the TTS voices (the cause is investigated in `docs/night/FR-IT.md`).

**Swiss German and dialects.** T-C, 63 held-out ASGDTS speakers from 11 region labels: at 2 s 78 of 114 turns were answered in German and 0 wrong (95 % upper bound 4.7 %); the 36 others were asked, with German on one of the two buttons 35 times. At 3 s 78 right, 0 wrong (the A1 errors above), 21 asked; whole turns 109 right, 0 wrong, 10 asked. No region had a wrong decision at 2 s; the share decided ranged from 8 of 14 (BE) to 8 of 10 (LU) among regions with at least 5 clips (table "Swiss German by canton" in section 12). Basel (label BL, Basel-Stadt and Basel-Landschaft): 17 of 25 decided at 2 s, 0 wrong. The Bern parliament (SPC_R, T-B): 9 of 29 decided at 2 s, 0 wrong. Whisper's top label for Swiss German (T-B and T-C) was German in 132 of 143 crops at 2 s, 124 of 128 crops at 3 s, 77 of 77 crops at 5 s, 144 of 148 whole turns; at 2 s the other 11 labels scatter over 9 languages (Italian 2, Dutch 2, Arabic 1, English 1, Norwegian 1, Romanian 1, Slovak 1, Slovenian 1, Swedish 1), almost always below the gate, so Hemy asks, with Deutsch first when the Germanic labels (Dutch, Afrikaans, Norwegian, Swedish, Danish) carry probability. When such a label is confident the guest gets "I heard Afrikaans" instead (A1 above), and under noise more often. Turning a first-turn "I heard" for a Germanic label into the two-button ask with Deutsch first would remove 0 such answers in clean Swiss German and 7 under noise (both recipes), and cost the FLEURS Dutch speakers 9 right "I heard Dutch" answers at 2 s (exploratory, chosen after seeing these errors: `test.exploratory_drift_rule`). Luxembourgish (T-D, answered in German by convention): Whisper never labels it `lb` (top labels at 2 s: German 7, French 1, Polish 1, English 1); at 2 s 2 of 10 were answered in German, 0 switched to English and 8 asked.

**Language ID alone (M1).** Whisper's top label equals the speaker's language (open set: any of its 100 labels can win; Swiss German counts as right when the label is German) in: 1 s: hotel 36/41, Swiss German 101/148, nine others 82/90, Polish 9/10; 2 s: hotel 41/41, Swiss German 132/143, nine others 88/90, Polish 10/10; 3 s: hotel 41/41, Swiss German 124/128, nine others 89/90, Polish 10/10; 5 s: hotel 35/35, Swiss German 77/77, nine others 82/82, Polish 9/9; whole turns: hotel 40/40, Swiss German 144/148, nine others 90/90, Polish 10/10. (The hotel count includes the SPC_R clip scored as French, section 3.) At 1 s the weakest were Luxembourgish 0/10, Ukrainian 3/10, German 6/10. Per-language rows and the confusion matrix are in section 12; Luxembourgish is never labelled `lb` (its reply language is German by convention).

**Later turns (A2, M3).** Once a session is in the guest's language, no turn of 2 s or longer switched it away (S2: 0 of 653, 95 % upper bound 0.6 %); 0 turns showed "I heard X" with the four buttons while the reply language stayed. A tap lock was never broken by voice (S4: 0 of 653; the "Continue in …?" chip 548 times). A guest who changes language (S3) is followed at once in 545 of 653 turns (83.5 %), offered the chip in 3 (a second confident turn switches), shown "I heard X" in 0 and kept in the old language in 105; S3 never switched to a wrong language (0). Short later turns (1 s; since 5 Dec 01:45 a turn under 2 s heard at p ≥ 0.90 as another of the four gets the chip, never a switch): S3 chip 73 right and 0 wrong of 189, S3 switches 0; S2 (guest still in the session language) 1 chip(s) and 0 switches of 189. Scripted session (b): the 0.8 s French "merci" turn never switched a German session (0 of 200); it showed the chip in 200 of 200 sessions (the stand-in is a 0.8 s French FLEURS crop, not the word "Merci", which G3 treats as content-free and never chips); turn 3 never left German (0). Scripted (e): a spoken request, injected as a transcript, was followed in 100 of 100 sessions and the language was kept afterwards in 100.

**Code-switching sessions (sticky state).** 1,600 simulated conversations (400 per pattern: one language, a change once, one foreign turn, an unsupported language; turn lengths drawn 1 s 20 %, 2 s 30 %, 3 s 25 %, 5 s 10 %, whole 15 %): rule v1 made 0 wrong switches in 6,800 turns (0 away from a language the guest was speaking) and 0 false "I heard X", against 37 wrong switches and 145 false "I heard X" for Whisper's top label alone, 19 with only the probability gate and 0 with the two gates and the Slavic rule. Renormalising over the four languages switched speakers of other languages into a hotel language 350 times in 1,200 turns.

**What the fusion buys (each component alone).** At 2 s, acting on Whisper's top label alone would have decided all 294 clean turns of every test language and been wrong 16 times (5.4 %), and would have changed a settled session wrongly 14 times in 194. The probability gate alone cuts that to 0 wrong first turns and 0 wrong change; the two gates with the Slavic rule to 0 wrong first turn and 0 wrong change. Rule v1's text checks and session state then remove the last wrong change of a settled session (0 → 0 of 194) but not the last wrong first turn (the Luxembourgish turn heard as English), and they ask more often on these read sentences (91 instead of 71 of 294 first turns). On whole turns, Whisper alone was wrong 4 times in 298, rule v1 0 in 270. Renormalising over the four languages (bench 3.4) is far worse (73 wrong of 241 at 2 s), because it forces guests of other languages into one of the four. GlotLID on the transcript alone: 15 wrong of 294 at 2 s, no better than Whisper; as a veto on top of rule v1 it changed no first-turn decision at any length.

**Other languages (M4).** Speakers of the nine other FLEURS languages were never switched into a hotel language once the session was in English (0 of 491 turns); on the first turn they got the right "I heard X" in 64 of 90 turns at 2 s and 80 of 90 whole turns, otherwise a two-button ask. Polish: 10 of 10 "I heard Polish" at 2 s. A false "I heard X" for a speaker of a hotel language happened 0 times in 2,763 scenario turns.

**Nothing to hear (A3, M8).** Silence, room tone and background talk without a guest never switched the language (0 switches over 20 recordings, first turn and settled in German). Babble of other languages did produce "I heard X" answers (2 of 40 turn-scenarios, from 1 of the 10 babble recordings).

**Noise (M9).** Push-to-talk with babble 10 dB below the guest's voice, first turn at 2 s: FLEURS hotel languages 33 right, 0 wrong, 7 asked of 40; Swiss German 1 wrong of 63 decided (1.6 %, 95 % interval 0.3 to 8.5 %), 0 of them "I heard X" answers, 55 asked. Whole turns at 10 dB: hotel languages 40 right, 0 wrong, 0 asked of 40; Swiss German 104 right, 0 wrong, 15 asked of 119. At 5 dB, 2 s: hotel languages 23 right, 1 wrong, 16 asked of 40; Swiss German 44 right, 1 wrong, 74 asked of 119; whole turns: hotel 36 right, 0 wrong, 4 asked of 40, Swiss German 85 right, 1 wrong, 33 asked of 119. When the babble also fills the datasets' long lead-in (background talk first: the guest starts late), 8 of 20 decided Swiss German turns at 10 dB were wrong. Per VOICE.md 8.4 (over 1 % wrong at 10 dB) **the pitch says "quiet lobby" only.**

**Latency (A4, M6).** Through HTTP on port 8043 with the production service (CPU int8, 8 threads; run of 2026-12-04 21:48, not repeated after the restart), 30 `/listen` turns of 3.9 to 9.3 s of speech (FLEURS hotel languages, cut at 10 s): client p50 3.86 s at load ≤ 8 (n 23; all 30: p50 3.91 s, p90 4.63 s), load average p50 7.7. A4 (p50 ≤ 4.0 s) **passes, by 0.14 s**; almost all of it is the language-ID encoder pass (server p50 3.50 s), the transcript adds 0.37 s and the VAD 24 ms. The margin is small: in the bulk run (no HTTP, same pipeline) the median turn took 3.33 s at load ≤ 8 but 3.72 s over all 2 s crops (median load 10.0, p90 16.5), so on a busier laptop `/listen` would miss the bar. `/tts` (Piper, 20 distinct sentences, all cache misses): p50 56 ms. `/reply` was not run through the voice service: it goes to the porter on the main server. The porter job it calls (`answer_info`, Apertus) took median 1.81 s, p90 4.49 s over 20 calls in the porter's own run (`pitch/data/results/language_latency.json`, `metrics.latency.answer_info`, 2026-12-04T18:18, Apertus on the laptop GPU). Added up, the three medians give about 5.7 s of server time from the uploaded turn to the reply's audio: a sum of separately measured medians, not a measured turn.

**Spoken requests (A5, M10).** The request patterns alone caught 19 of 20 requests and made 0 false switches on 20 sentences that only mention a language; they missed "Mi può rispondere in inglese?". With the Apertus judge 20 of 20 were caught, but "Do you have the breakfast menu in German?" in an English conversation was judged a request (p = 1.0) and would switch and lock the session to German; VOICE.md's fallback (accept only at p ≥ 0.90) does not fix it (1 false switch). So the judge is **off by default since 5 Dec 01:45** (`HEMY_VOICE_JUDGE=0`; patterns only, 19 of 20 caught, 0 false), and **A5 passes in the shipped mode**. A guest whose request the patterns miss still has the language buttons. Turning the judge back on needs a narrower prompt and new held-out sentences. In the test audio, 17 transcripts named a language without a request form (read sentences such as "Gruppenführungen werden … auf Deutsch durchgeführt"); the judge accepted 0 of them as requests.

**Code under test.** The report imports the production rule and text checks (`src/hemy/voice/decide.py`). As a cross-check, this file's own line-by-line port of VOICE.md 4.4 gave the same decision, reply language, buttons and "heard" on all 9,029 S1-S4 decisions of the test turns (0 different; `test.port_vs_production`) and in `voice_eval.py selftest`. The port's own reading of the text checks differs from production on 18 of 2,375 transcripts: production also drops Whisper's empty or hallucinated outputs as garbage (13: '***', '. . . . .', '. . . .', '. . .', '. .', '... ... ... ...', '... ...', 'Untertitelung des ZDF, 2020'), and does not count "l'interruzione", '53-летний', 'Fürsini-Leish.', 'Gavetez-le-t-e-t-e-t-e-t.' as content-free (5). The numbers above use the production checks.

**Not done.** No consented recordings yet (T-G: protocol in `src/tools/voice/record_samples.md`), so nothing about real voices at the kiosk's microphone; `/reply` through the voice service (the porter's own latency is cited above); the iGPU engine over HTTP; push-to-talk noise at 3 s (dropped from the plan for time).

## 8. What not to claim

From VOICE.md 9 and this run: no "dialect detection" (the Swiss flag is a lexical display hint, never a decision
input); no "works for every dialect" (T-C covers 11 region labels of read Swiss German); nothing about Austrian or
Bavarian speech, children or whispering (no audio tested); not "the robot's microphone" (no robot audio tested);
not "a noisy lobby" beyond the synthetic T-F babble numbers; not "Apertus understands speech" (Apertus reads
transcripts); never "100 %"; not "the voice is Swiss".

## 9. Limits

- Read speech (FLEURS, ASGDTS) and parliament speech (SPC_R), recorded with the datasets' microphones: not hotel
  conversation, not the kiosk's microphone at 1 m.
- The noise is digital 4-speaker babble mixed at a fixed SNR, not a recorded lobby.
- Dialects outside Swiss German are not in the test set: no Swiss French, Ticino Italian, Austrian or Bavarian
  audio. The French and Italian clips are FLEURS read speech; FLEURS does not record where a speaker is from.
- About ten clips per hotel language (FLEURS): 0 wrong of 10 still allows a wrong rate of up to 28 % per language
  (Wilson upper bound). The pooled rows are the ones with useful precision.
- Each crop's transcript is decoded once, in the first-turn provisional language. In a settled session production
  decodes a "stay" in the session language; this only affects the text gates of turns that are already confident.
- The judge answers are cached per transcript with the first-turn context; production asks with the session's
  current language.
- In-process latency was measured on a shared, niced process next to the live server, Apertus and other roles;
  the load average and free memory are stored with every crop.
- The measure step ran in six resumable runs on the shared laptop, one line per finished crop: five on Fri 4 Dec
  from 21:22 (the fifth was stopped at 00:04 on Sat 5 Dec, when the laptop ran out of memory and the system stopped
  the terminal with every agent; its finished crops were kept), and a sixth on Sat 5 Dec from 00:54 for the crops
  still missing (318 push-to-talk noise crops of whole turns, then eight Polish 5 s crops), niced, with a
  23.5-minute budget and the hotel languages first (`measure --hotel-first --max-minutes 23.5`). The sixth run
  measured all 326 in about 21 minutes (its last progress line: `325/326 crops, 20.8 min`; then `# done: 327
  encoder passes`, the extra one a warm-up), so none of the crops still planned was cut (the push-to-talk 3 s crops
  had been dropped on Fri 4 Dec, 23:43, section 7). In `eval_test_acoustic.jsonl` the last crop before the crash is
  stamped 00:04:18 and the first after it 00:54:22; every clean crop of T-A, T-B, T-C and T-E is from before.

## 10. Reproduce

From `hemy/` (one Whisper instance at a time; the measure step needs about 1.7 GB of RSS):

```bash
.venv/bin/python -I src/tools/voice/fetch_eval_audio.py --sets asgdts --manifest-out manifest_test.jsonl \
  --exclude-speakers-from manifest.jsonl --max-per-speaker 4 \
  --asgdts-quota BL=25,BE=15,ZH=15,SG=10,AG=10,TG=10,SO=10,LU=10,ZG=5,GR=5,VS=4
.venv/bin/python -I src/tools/voice/fetch_eval_audio.py --sets fleurs --langs lb_lu,pl_pl --per-lang 10 \
  --manifest-out manifest_test.jsonl
.venv/bin/python -I src/tools/eval/voice_eval.py assemble
.venv/bin/python -I src/tools/eval/voice_eval.py calibrate
OMP_WAIT_POLICY=PASSIVE nice -n 10 choom -n 500 -- \
  .venv/bin/python -I src/tools/eval/voice_eval.py measure --threads 8      # resumable
.venv/bin/python -I src/tools/eval/voice_eval.py explicit --judge live --audio-transcripts   # 20 to 30 Apertus calls
.venv/bin/python -I src/tools/eval/voice_eval.py explicit --audio-only   # after more crops: judge new transcripts only
.venv/bin/python -I src/tools/eval/voice_eval.py report
python3 -I src/tools/voice/eval_section7.py . --write                    # section 7 of this file
.venv/bin/python -I src/tools/eval/voice_eval.py selftest                 # no model, no server
```

`measure --dry-run` prints the crops still missing (after the VAD pass, no model); `--hotel-first` measures the
crops of German, French, Italian, English and Swiss German speakers before every other language.

After a change of the rule in `src/hemy/voice/decide.py` (for example the gate to 0.90 per VOICE.md 8.4) no audio
has to be measured again: `report` replays the imported rule on the stored per-crop results. Run `report`, then
`eval_section7.py . --write`, then `cd src && ../.venv/bin/python -I tools/eval/merge_results.py --check`.

The E2 latency run needs the voice service on port 8043 and no other Whisper process:
`.venv/bin/python -I src/tools/eval/voice_eval.py latency --base http://127.0.0.1:8043/api/voice`.

## 11. Privacy

Audio is processed in RAM. The eval stores numbers and, for public clips only, transcripts. Consented recordings
(T-G) stay in `/dev/shm/hemy-voice-consented/`, are never committed or synced, lose their transcript before any line
is written, and are deleted by Sat 5 Dec, 14:00 (`src/tools/voice/record_samples.md`). No voiceprint, no speaker
identification; the only thing inferred is the language.

## 12. Generated tables

<!-- voice_eval:generated:start -->
Generated 2026-12-05T02:06:18+0100 by `voice_eval.py report` from 2385 measured crops (measured 2026-12-04T21:22:30+0100 to 2026-12-05T01:15:09+0100); rule: src/hemy/voice/decide.py (production rule and text checks).

**Blocks measured**

| block | clips | clips measured | crops planned | crops measured | crops with speech |
|---|---|---|---|---|---|
| T-A | 130 | 130 | 666 | 666 | 666 |
| T-B | 30 | 30 | 149 | 149 | 149 |
| T-C | 119 | 119 | 499 | 499 | 499 |
| T-D | 20 | 20 | 98 | 98 | 98 |
| T-E | 20 | 20 | 20 | 20 | 20 |
| T-F | 636 | 636 | 954 | 954 | 953 |

**First turn (S1): decided right / wrong, asked** (Wilson 95 % interval of the wrong rate among decided turns; ask quality = right language on the first button / on one of the two buttons)

| guests | speech | n | decided right / wrong | wrong rate (95 % CI) | asked | ask: first button / two buttons right |
|---|---|---|---|---|---|---|
| T-A hotel languages (FLEURS en/de/fr/it) | 1 s | 40 | 0 / 0 | - | 40 | 37/40 (92.5 %, 80.1-97.4) / 39/40 (97.5 %, 87.1-99.6) |
| T-A hotel languages (FLEURS en/de/fr/it) | 2 s | 40 | 39 / 0 | 0/39 (0.0 %, 0.0-9.0) | 1 | 1/1 (100.0 %, 20.6-100.0) / 1/1 (100.0 %, 20.6-100.0) |
| T-A hotel languages (FLEURS en/de/fr/it) | 3 s | 40 | 38 / 0 | 0/38 (0.0 %, 0.0-9.2) | 2 | 2/2 (100.0 %, 34.2-100.0) / 2/2 (100.0 %, 34.2-100.0) |
| T-A hotel languages (FLEURS en/de/fr/it) | 5 s | 34 | 34 / 0 | 0/34 (0.0 %, 0.0-10.2) | 0 | - / - |
| T-A hotel languages (FLEURS en/de/fr/it) | whole turn | 40 | 40 / 0 | 0/40 (0.0 %, 0.0-8.8) | 0 | - / - |
| T-B Swiss German, Bern parliament (SPC_R) | 1 s | 29 | 0 / 0 | - | 29 | 29/29 (100.0 %, 88.3-100.0) / 29/29 (100.0 %, 88.3-100.0) |
| T-B Swiss German, Bern parliament (SPC_R) | 2 s | 29 | 9 / 0 | 0/9 (0.0 %, 0.0-29.9) | 20 | 20/20 (100.0 %, 83.9-100.0) / 20/20 (100.0 %, 83.9-100.0) |
| T-B Swiss German, Bern parliament (SPC_R) | 3 s | 29 | 19 / 0 | 0/19 (0.0 %, 0.0-16.8) | 10 | 10/10 (100.0 %, 72.2-100.0) / 10/10 (100.0 %, 72.2-100.0) |
| T-B Swiss German, Bern parliament (SPC_R) | 5 s | 29 | 26 / 0 | 0/26 (0.0 %, 0.0-12.9) | 3 | 3/3 (100.0 %, 43.9-100.0) / 3/3 (100.0 %, 43.9-100.0) |
| T-B Swiss German, Bern parliament (SPC_R) | whole turn | 29 | 29 / 0 | 0/29 (0.0 %, 0.0-11.7) | 0 | - / - |
| T-C Swiss German, held-out speakers (ASGDTS) | 1 s | 119 | 0 / 0 | - | 119 | 102/119 (85.7 %, 78.3-90.9) / 117/119 (98.3 %, 94.1-99.5) |
| T-C Swiss German, held-out speakers (ASGDTS) | 2 s | 114 | 78 / 0 | 0/78 (0.0 %, 0.0-4.7) | 36 | 34/36 (94.4 %, 81.9-98.5) / 35/36 (97.2 %, 85.8-99.5) |
| T-C Swiss German, held-out speakers (ASGDTS) | 3 s | 99 | 78 / 0 | 0/78 (0.0 %, 0.0-4.7) | 21 | 20/21 (95.2 %, 77.3-99.2) / 21/21 (100.0 %, 84.5-100.0) |
| T-C Swiss German, held-out speakers (ASGDTS) | 5 s | 48 | 43 / 0 | 0/43 (0.0 %, 0.0-8.2) | 5 | 5/5 (100.0 %, 56.5-100.0) / 5/5 (100.0 %, 56.5-100.0) |
| T-C Swiss German, held-out speakers (ASGDTS) | whole turn | 119 | 109 / 0 | 0/109 (0.0 %, 0.0-3.4) | 10 | 8/10 (80.0 %, 49.0-94.3) / 10/10 (100.0 %, 72.2-100.0) |
| T-C Basel (BL label: Basel-Stadt and Basel-Land) | 1 s | 25 | 0 / 0 | - | 25 | 23/25 (92.0 %, 75.0-97.8) / 24/25 (96.0 %, 80.5-99.3) |
| T-C Basel (BL label: Basel-Stadt and Basel-Land) | 2 s | 25 | 17 / 0 | 0/17 (0.0 %, 0.0-18.4) | 8 | 7/8 (87.5 %, 52.9-97.8) / 7/8 (87.5 %, 52.9-97.8) |
| T-C Basel (BL label: Basel-Stadt and Basel-Land) | 3 s | 24 | 19 / 0 | 0/19 (0.0 %, 0.0-16.8) | 5 | 5/5 (100.0 %, 56.5-100.0) / 5/5 (100.0 %, 56.5-100.0) |
| T-C Basel (BL label: Basel-Stadt and Basel-Land) | 5 s | 13 | 12 / 0 | 0/12 (0.0 %, 0.0-24.2) | 1 | 1/1 (100.0 %, 20.6-100.0) / 1/1 (100.0 %, 20.6-100.0) |
| T-C Basel (BL label: Basel-Stadt and Basel-Land) | whole turn | 25 | 24 / 0 | 0/24 (0.0 %, 0.0-13.8) | 1 | 1/1 (100.0 %, 20.6-100.0) / 1/1 (100.0 %, 20.6-100.0) |
| T-A other 9 languages (FLEURS) | 1 s | 90 | 0 / 0 | - | 90 | - / - |
| T-A other 9 languages (FLEURS) | 2 s | 90 | 64 / 0 | 0/64 (0.0 %, 0.0-5.7) | 26 | - / - |
| T-A other 9 languages (FLEURS) | 3 s | 90 | 70 / 0 | 0/70 (0.0 %, 0.0-5.2) | 20 | - / - |
| T-A other 9 languages (FLEURS) | 5 s | 82 | 73 / 0 | 0/73 (0.0 %, 0.0-5.0) | 9 | - / - |
| T-A other 9 languages (FLEURS) | whole turn | 90 | 80 / 0 | 0/80 (0.0 %, 0.0-4.6) | 10 | - / - |
| T-D Luxembourgish (FLEURS lb_lu) | 1 s | 10 | 0 / 0 | - | 10 | 9/10 (90.0 %, 59.6-98.2) / 10/10 (100.0 %, 72.2-100.0) |
| T-D Luxembourgish (FLEURS lb_lu) | 2 s | 10 | 2 / 0 | 0/2 (0.0 %, 0.0-65.8) | 8 | 6/8 (75.0 %, 40.9-92.8) / 8/8 (100.0 %, 67.6-100.0) |
| T-D Luxembourgish (FLEURS lb_lu) | 3 s | 10 | 4 / 0 | 0/4 (0.0 %, 0.0-49.0) | 6 | 5/6 (83.3 %, 43.6-97.0) / 6/6 (100.0 %, 61.0-100.0) |
| T-D Luxembourgish (FLEURS lb_lu) | 5 s | 9 | 3 / 0 | 0/3 (0.0 %, 0.0-56.1) | 6 | 6/6 (100.0 %, 61.0-100.0) / 6/6 (100.0 %, 61.0-100.0) |
| T-D Luxembourgish (FLEURS lb_lu) | whole turn | 10 | 2 / 0 | 0/2 (0.0 %, 0.0-65.8) | 8 | 8/8 (100.0 %, 67.6-100.0) / 8/8 (100.0 %, 67.6-100.0) |
| T-D Polish (FLEURS pl_pl) | 1 s | 10 | 0 / 0 | - | 10 | - / - |
| T-D Polish (FLEURS pl_pl) | 2 s | 10 | 10 / 0 | 0/10 (0.0 %, 0.0-27.8) | 0 | - / - |
| T-D Polish (FLEURS pl_pl) | 3 s | 10 | 10 / 0 | 0/10 (0.0 %, 0.0-27.8) | 0 | - / - |
| T-D Polish (FLEURS pl_pl) | 5 s | 9 | 9 / 0 | 0/9 (0.0 %, 0.0-29.9) | 0 | - / - |
| T-D Polish (FLEURS pl_pl) | whole turn | 10 | 10 / 0 | 0/10 (0.0 %, 0.0-27.8) | 0 | - / - |
| pooled clean hotel (T-A hotel + T-B + T-C) | 1 s | 189 | 0 / 0 | - | 189 | 169/189 (89.4 %, 84.2-93.0) / 186/189 (98.4 %, 95.4-99.5) |
| pooled clean hotel (T-A hotel + T-B + T-C) | 2 s | 184 | 127 / 0 | 0/127 (0.0 %, 0.0-2.9) | 57 | 55/57 (96.5 %, 88.1-99.0) / 56/57 (98.2 %, 90.7-99.7) |
| pooled clean hotel (T-A hotel + T-B + T-C) | 3 s | 169 | 136 / 0 | 0/136 (0.0 %, 0.0-2.8) | 33 | 32/33 (97.0 %, 84.7-99.5) / 33/33 (100.0 %, 89.6-100.0) |
| pooled clean hotel (T-A hotel + T-B + T-C) | 5 s | 112 | 104 / 0 | 0/104 (0.0 %, 0.0-3.6) | 8 | 8/8 (100.0 %, 67.6-100.0) / 8/8 (100.0 %, 67.6-100.0) |
| pooled clean hotel (T-A hotel + T-B + T-C) | whole turn | 188 | 178 / 0 | 0/178 (0.0 %, 0.0-2.1) | 10 | 8/10 (80.0 %, 49.0-94.3) / 10/10 (100.0 %, 72.2-100.0) |

**Top-1 language ID, open set (M1)**: right / n (the reply-language column maps Swiss German and Luxembourgish to Deutsch)

| guests | speech | top-1 open set | reply language right | confusions |
|---|---|---|---|---|
| T-A hotel languages (FLEURS en/de/fr/it) | 1 s | 35/40 (87.5 %, 73.9-94.5) | 35/40 (87.5 %, 73.9-94.5) | de->ru x2, de->en x1, de->es x1, it->ro x1 |
| T-A hotel languages (FLEURS en/de/fr/it) | 2 s | 40/40 (100.0 %, 91.2-100.0) | 40/40 (100.0 %, 91.2-100.0) |  |
| T-A hotel languages (FLEURS en/de/fr/it) | 3 s | 40/40 (100.0 %, 91.2-100.0) | 40/40 (100.0 %, 91.2-100.0) |  |
| T-A hotel languages (FLEURS en/de/fr/it) | 5 s | 34/34 (100.0 %, 89.8-100.0) | 34/34 (100.0 %, 89.8-100.0) |  |
| T-A hotel languages (FLEURS en/de/fr/it) | whole turn | 40/40 (100.0 %, 91.2-100.0) | 40/40 (100.0 %, 91.2-100.0) |  |
| T-B Swiss German, Bern parliament (SPC_R) | 1 s | 22/29 (75.9 %, 57.9-87.8) | 22/29 (75.9 %, 57.9-87.8) | de->nl x4, de->sv x1, de->af x1, de->es x1 |
| T-B Swiss German, Bern parliament (SPC_R) | 2 s | 27/29 (93.1 %, 78.0-98.1) | 27/29 (93.1 %, 78.0-98.1) | de->sv x1, de->nl x1 |
| T-B Swiss German, Bern parliament (SPC_R) | 3 s | 28/29 (96.5 %, 82.8-99.4) | 28/29 (96.5 %, 82.8-99.4) | de->nl x1 |
| T-B Swiss German, Bern parliament (SPC_R) | 5 s | 29/29 (100.0 %, 88.3-100.0) | 29/29 (100.0 %, 88.3-100.0) |  |
| T-B Swiss German, Bern parliament (SPC_R) | whole turn | 29/29 (100.0 %, 88.3-100.0) | 29/29 (100.0 %, 88.3-100.0) |  |
| T-C Swiss German, held-out speakers (ASGDTS) | 1 s | 79/119 (66.4 %, 57.5-74.2) | 79/119 (66.4 %, 57.5-74.2) | de->en x7, de->nl x6, de->it x4, de->af x4, de->no x2, de->pl x2 |
| T-C Swiss German, held-out speakers (ASGDTS) | 2 s | 105/114 (92.1 %, 85.7-95.8) | 105/114 (92.1 %, 85.7-95.8) | de->it x2, de->nl x1, de->ar x1, de->no x1, de->sk x1, de->sl x1 |
| T-C Swiss German, held-out speakers (ASGDTS) | 3 s | 96/99 (97.0 %, 91.5-99.0) | 96/99 (97.0 %, 91.5-99.0) | de->en x1, de->sl x1, de->af x1 |
| T-C Swiss German, held-out speakers (ASGDTS) | 5 s | 48/48 (100.0 %, 92.6-100.0) | 48/48 (100.0 %, 92.6-100.0) |  |
| T-C Swiss German, held-out speakers (ASGDTS) | whole turn | 115/119 (96.6 %, 91.7-98.7) | 115/119 (96.6 %, 91.7-98.7) | de->hu x1, de->sl x1, de->fr x1, de->af x1 |
| T-C Basel (BL label: Basel-Stadt and Basel-Land) | 1 s | 20/25 (80.0 %, 60.9-91.1) | 20/25 (80.0 %, 60.9-91.1) | de->nl x2, de->fi x1, de->en x1, de->ro x1 |
| T-C Basel (BL label: Basel-Stadt and Basel-Land) | 2 s | 23/25 (92.0 %, 75.0-97.8) | 23/25 (92.0 %, 75.0-97.8) | de->it x1, de->ro x1 |
| T-C Basel (BL label: Basel-Stadt and Basel-Land) | 3 s | 23/24 (95.8 %, 79.8-99.3) | 23/24 (95.8 %, 79.8-99.3) | de->af x1 |
| T-C Basel (BL label: Basel-Stadt and Basel-Land) | 5 s | 13/13 (100.0 %, 77.2-100.0) | 13/13 (100.0 %, 77.2-100.0) |  |
| T-C Basel (BL label: Basel-Stadt and Basel-Land) | whole turn | 24/25 (96.0 %, 80.5-99.3) | 24/25 (96.0 %, 80.5-99.3) | de->af x1 |
| T-A other 9 languages (FLEURS) | 1 s | 82/90 (91.1 %, 83.4-95.4) | 82/90 (91.1 %, 83.4-95.4) | uk->ru x6, ar->ja x1, uk->el x1 |
| T-A other 9 languages (FLEURS) | 2 s | 88/90 (97.8 %, 92.3-99.4) | 88/90 (97.8 %, 92.3-99.4) | ru->uk x1, uk->ru x1 |
| T-A other 9 languages (FLEURS) | 3 s | 89/90 (98.9 %, 94.0-99.8) | 89/90 (98.9 %, 94.0-99.8) | uk->ru x1 |
| T-A other 9 languages (FLEURS) | 5 s | 82/82 (100.0 %, 95.5-100.0) | 82/82 (100.0 %, 95.5-100.0) |  |
| T-A other 9 languages (FLEURS) | whole turn | 90/90 (100.0 %, 95.9-100.0) | 90/90 (100.0 %, 95.9-100.0) |  |
| T-D Luxembourgish (FLEURS lb_lu) | 1 s | 0/10 (0.0 %, 0.0-27.8) | 6/10 (60.0 %, 31.3-83.2) | lb->de x6, lb->pt x1, lb->pl x1, lb->en x1, lb->ru x1 |
| T-D Luxembourgish (FLEURS lb_lu) | 2 s | 0/10 (0.0 %, 0.0-27.8) | 7/10 (70.0 %, 39.7-89.2) | lb->de x7, lb->fr x1, lb->pl x1, lb->en x1 |
| T-D Luxembourgish (FLEURS lb_lu) | 3 s | 0/10 (0.0 %, 0.0-27.8) | 9/10 (90.0 %, 59.6-98.2) | lb->de x9, lb->en x1 |
| T-D Luxembourgish (FLEURS lb_lu) | 5 s | 0/9 (0.0 %, 0.0-29.9) | 9/9 (100.0 %, 70.1-100.0) | lb->de x9 |
| T-D Luxembourgish (FLEURS lb_lu) | whole turn | 0/10 (0.0 %, 0.0-27.8) | 10/10 (100.0 %, 72.2-100.0) | lb->de x10 |
| T-D Polish (FLEURS pl_pl) | 1 s | 9/10 (90.0 %, 59.6-98.2) | 9/10 (90.0 %, 59.6-98.2) | pl->en x1 |
| T-D Polish (FLEURS pl_pl) | 2 s | 10/10 (100.0 %, 72.2-100.0) | 10/10 (100.0 %, 72.2-100.0) |  |
| T-D Polish (FLEURS pl_pl) | 3 s | 10/10 (100.0 %, 72.2-100.0) | 10/10 (100.0 %, 72.2-100.0) |  |
| T-D Polish (FLEURS pl_pl) | 5 s | 9/9 (100.0 %, 70.1-100.0) | 9/9 (100.0 %, 70.1-100.0) |  |
| T-D Polish (FLEURS pl_pl) | whole turn | 10/10 (100.0 %, 72.2-100.0) | 10/10 (100.0 %, 72.2-100.0) |  |
| pooled clean hotel (T-A hotel + T-B + T-C) | 1 s | 137/189 (72.5 %, 65.7-78.4) | 137/189 (72.5 %, 65.7-78.4) | de->nl x10, de->en x8, de->af x5, de->ru x4, de->it x4, de->es x3 |
| pooled clean hotel (T-A hotel + T-B + T-C) | 2 s | 173/184 (94.0 %, 89.6-96.6) | 173/184 (94.0 %, 89.6-96.6) | de->nl x2, de->it x2, de->sv x1, de->ar x1, de->no x1, de->sk x1 |
| pooled clean hotel (T-A hotel + T-B + T-C) | 3 s | 165/169 (97.6 %, 94.1-99.1) | 165/169 (97.6 %, 94.1-99.1) | de->nl x1, de->en x1, de->sl x1, de->af x1 |
| pooled clean hotel (T-A hotel + T-B + T-C) | 5 s | 112/112 (100.0 %, 96.7-100.0) | 112/112 (100.0 %, 96.7-100.0) |  |
| pooled clean hotel (T-A hotel + T-B + T-C) | whole turn | 184/188 (97.9 %, 94.7-99.2) | 184/188 (97.9 %, 94.7-99.2) | de->hu x1, de->sl x1, de->fr x1, de->af x1 |

**Top-1 language ID per spoken language and length** (open set over Whisper's 100 labels; gsw = Swiss German, T-B and T-C; right / n and the Wilson 95 % interval in %)

| language | 1 s | 2 s | 3 s | 5 s | whole turn |
|---|---|---|---|---|---|
| de | 6/10 (31-83) | 10/10 (72-100) | 10/10 (72-100) | 8/8 (68-100) | 10/10 (72-100) |
| en | 10/10 (72-100) | 10/10 (72-100) | 10/10 (72-100) | 7/7 (65-100) | 10/10 (72-100) |
| fr | 11/11 (74-100) | 11/11 (74-100) | 11/11 (74-100) | 11/11 (74-100) | 10/10 (72-100) |
| gsw | 101/148 (60-75) | 132/143 (87-96) | 124/128 (92-99) | 77/77 (95-100) | 144/148 (93-99) |
| it | 9/10 (60-98) | 10/10 (72-100) | 10/10 (72-100) | 9/9 (70-100) | 10/10 (72-100) |
| ar | 9/10 (60-98) | 10/10 (72-100) | 10/10 (72-100) | 9/9 (70-100) | 10/10 (72-100) |
| es | 10/10 (72-100) | 10/10 (72-100) | 10/10 (72-100) | 10/10 (72-100) | 10/10 (72-100) |
| ja | 10/10 (72-100) | 10/10 (72-100) | 10/10 (72-100) | 9/9 (70-100) | 10/10 (72-100) |
| lb | 0/10 (0-28) | 0/10 (0-28) | 0/10 (0-28) | 0/9 (0-30) | 0/10 (0-28) |
| nl | 10/10 (72-100) | 10/10 (72-100) | 10/10 (72-100) | 9/9 (70-100) | 10/10 (72-100) |
| pl | 9/10 (60-98) | 10/10 (72-100) | 10/10 (72-100) | 9/9 (70-100) | 10/10 (72-100) |
| pt | 10/10 (72-100) | 10/10 (72-100) | 10/10 (72-100) | 9/9 (70-100) | 10/10 (72-100) |
| ru | 10/10 (72-100) | 9/10 (60-98) | 10/10 (72-100) | 10/10 (72-100) | 10/10 (72-100) |
| tr | 10/10 (72-100) | 10/10 (72-100) | 10/10 (72-100) | 9/9 (70-100) | 10/10 (72-100) |
| uk | 3/10 (11-60) | 9/10 (60-98) | 9/10 (60-98) | 10/10 (72-100) | 10/10 (72-100) |
| zh | 10/10 (72-100) | 10/10 (72-100) | 10/10 (72-100) | 7/7 (65-100) | 10/10 (72-100) |

**First turn per hotel language** (S1, held-out. German, French, Italian, English: FLEURS T-A, 10 clips each; French also has the audited Bern parliament clip on its 1-5 s crops. Swiss German: T-B and T-C. Decided right = switched by voice to the guest's reply language (an ask is not counted as right); Wilson 95 % intervals. Noise rows: push-to-talk with babble of 4 speakers of other languages at 10 or 5 dB SNR)

| language | turn | n | decided right (95 % CI) | wrong | asked | asked: guest's language on the first button / on one of the two | top-1 language ID (95 % CI) |
|---|---|---|---|---|---|---|---|
| German | 1 s | 10 | 0/10 (0.0 %, 0.0-27.8) | 0 | 10 | 8/10 (80.0 %, 49.0-94.3) / 9/10 (90.0 %, 59.6-98.2) | 6/10 (60.0 %, 31.3-83.2) |
| German | 2 s | 10 | 10/10 (100.0 %, 72.2-100.0) | 0 | 0 | - / - | 10/10 (100.0 %, 72.2-100.0) |
| German | 3 s | 10 | 9/10 (90.0 %, 59.6-98.2) | 0 | 1 | 1/1 (100.0 %, 20.6-100.0) / 1/1 (100.0 %, 20.6-100.0) | 10/10 (100.0 %, 72.2-100.0) |
| German | 5 s | 8 | 8/8 (100.0 %, 67.6-100.0) | 0 | 0 | - / - | 8/8 (100.0 %, 67.6-100.0) |
| German | whole turn | 10 | 10/10 (100.0 %, 72.2-100.0) | 0 | 0 | - / - | 10/10 (100.0 %, 72.2-100.0) |
| German | 2 s, babble 10 dB | 10 | 6/10 (60.0 %, 31.3-83.2) | 0 | 4 | 4/4 (100.0 %, 51.0-100.0) / 4/4 (100.0 %, 51.0-100.0) | - |
| German | whole turn, babble 10 dB | 10 | 10/10 (100.0 %, 72.2-100.0) | 0 | 0 | - / - | - |
| German | 2 s, babble 5 dB | 10 | 5/10 (50.0 %, 23.7-76.3) | 0 | 5 | 2/5 (40.0 %, 11.8-76.9) / 4/5 (80.0 %, 37.5-96.4) | - |
| German | whole turn, babble 5 dB | 10 | 8/10 (80.0 %, 49.0-94.3) | 0 | 2 | 1/2 (50.0 %, 9.4-90.5) / 2/2 (100.0 %, 34.2-100.0) | - |
| French | 0.8 s | 10 | 0/10 (0.0 %, 0.0-27.8) | 0 | 10 | 10/10 (100.0 %, 72.2-100.0) / 10/10 (100.0 %, 72.2-100.0) | 10/10 (100.0 %, 72.2-100.0) |
| French | 1 s | 11 | 0/11 (0.0 %, 0.0-25.9) | 0 | 11 | 11/11 (100.0 %, 74.1-100.0) / 11/11 (100.0 %, 74.1-100.0) | 11/11 (100.0 %, 74.1-100.0) |
| French | 2 s | 11 | 11/11 (100.0 %, 74.1-100.0) | 0 | 0 | - / - | 11/11 (100.0 %, 74.1-100.0) |
| French | 3 s | 11 | 11/11 (100.0 %, 74.1-100.0) | 0 | 0 | - / - | 11/11 (100.0 %, 74.1-100.0) |
| French | 5 s | 11 | 11/11 (100.0 %, 74.1-100.0) | 0 | 0 | - / - | 11/11 (100.0 %, 74.1-100.0) |
| French | whole turn | 10 | 10/10 (100.0 %, 72.2-100.0) | 0 | 0 | - / - | 10/10 (100.0 %, 72.2-100.0) |
| French | 2 s, babble 10 dB | 10 | 10/10 (100.0 %, 72.2-100.0) | 0 | 0 | - / - | - |
| French | whole turn, babble 10 dB | 10 | 10/10 (100.0 %, 72.2-100.0) | 0 | 0 | - / - | - |
| French | 2 s, babble 5 dB | 10 | 7/10 (70.0 %, 39.7-89.2) | 0 | 3 | 3/3 (100.0 %, 43.9-100.0) / 3/3 (100.0 %, 43.9-100.0) | - |
| French | whole turn, babble 5 dB | 10 | 9/10 (90.0 %, 59.6-98.2) | 0 | 1 | 0/1 (0.0 %, 0.0-79.3) / 0/1 (0.0 %, 0.0-79.3) | - |
| Italian | 0.8 s | 10 | 0/10 (0.0 %, 0.0-27.8) | 0 | 10 | 10/10 (100.0 %, 72.2-100.0) / 10/10 (100.0 %, 72.2-100.0) | 7/10 (70.0 %, 39.7-89.2) |
| Italian | 1 s | 10 | 0/10 (0.0 %, 0.0-27.8) | 0 | 10 | 9/10 (90.0 %, 59.6-98.2) / 10/10 (100.0 %, 72.2-100.0) | 9/10 (90.0 %, 59.6-98.2) |
| Italian | 2 s | 10 | 9/10 (90.0 %, 59.6-98.2) | 0 | 1 | 1/1 (100.0 %, 20.6-100.0) / 1/1 (100.0 %, 20.6-100.0) | 10/10 (100.0 %, 72.2-100.0) |
| Italian | 3 s | 10 | 9/10 (90.0 %, 59.6-98.2) | 0 | 1 | 1/1 (100.0 %, 20.6-100.0) / 1/1 (100.0 %, 20.6-100.0) | 10/10 (100.0 %, 72.2-100.0) |
| Italian | 5 s | 9 | 9/9 (100.0 %, 70.1-100.0) | 0 | 0 | - / - | 9/9 (100.0 %, 70.1-100.0) |
| Italian | whole turn | 10 | 10/10 (100.0 %, 72.2-100.0) | 0 | 0 | - / - | 10/10 (100.0 %, 72.2-100.0) |
| Italian | 2 s, babble 10 dB | 10 | 8/10 (80.0 %, 49.0-94.3) | 0 | 2 | 2/2 (100.0 %, 34.2-100.0) / 2/2 (100.0 %, 34.2-100.0) | - |
| Italian | whole turn, babble 10 dB | 10 | 10/10 (100.0 %, 72.2-100.0) | 0 | 0 | - / - | - |
| Italian | 2 s, babble 5 dB | 10 | 5/10 (50.0 %, 23.7-76.3) | 1 | 4 | 4/4 (100.0 %, 51.0-100.0) / 4/4 (100.0 %, 51.0-100.0) | - |
| Italian | whole turn, babble 5 dB | 10 | 10/10 (100.0 %, 72.2-100.0) | 0 | 0 | - / - | - |
| English | 0.8 s | 10 | 0/10 (0.0 %, 0.0-27.8) | 0 | 10 | 10/10 (100.0 %, 72.2-100.0) / 10/10 (100.0 %, 72.2-100.0) | 10/10 (100.0 %, 72.2-100.0) |
| English | 1 s | 10 | 0/10 (0.0 %, 0.0-27.8) | 0 | 10 | 10/10 (100.0 %, 72.2-100.0) / 10/10 (100.0 %, 72.2-100.0) | 10/10 (100.0 %, 72.2-100.0) |
| English | 2 s | 10 | 10/10 (100.0 %, 72.2-100.0) | 0 | 0 | - / - | 10/10 (100.0 %, 72.2-100.0) |
| English | 3 s | 10 | 10/10 (100.0 %, 72.2-100.0) | 0 | 0 | - / - | 10/10 (100.0 %, 72.2-100.0) |
| English | 5 s | 7 | 7/7 (100.0 %, 64.6-100.0) | 0 | 0 | - / - | 7/7 (100.0 %, 64.6-100.0) |
| English | whole turn | 10 | 10/10 (100.0 %, 72.2-100.0) | 0 | 0 | - / - | 10/10 (100.0 %, 72.2-100.0) |
| English | 2 s, babble 10 dB | 10 | 9/10 (90.0 %, 59.6-98.2) | 0 | 1 | 1/1 (100.0 %, 20.6-100.0) / 1/1 (100.0 %, 20.6-100.0) | - |
| English | whole turn, babble 10 dB | 10 | 10/10 (100.0 %, 72.2-100.0) | 0 | 0 | - / - | - |
| English | 2 s, babble 5 dB | 10 | 6/10 (60.0 %, 31.3-83.2) | 0 | 4 | 4/4 (100.0 %, 51.0-100.0) / 4/4 (100.0 %, 51.0-100.0) | - |
| English | whole turn, babble 5 dB | 10 | 9/10 (90.0 %, 59.6-98.2) | 0 | 1 | 1/1 (100.0 %, 20.6-100.0) / 1/1 (100.0 %, 20.6-100.0) | - |
| Swiss German | 1 s | 148 | 0/148 (0.0 %, 0.0-2.5) | 0 | 148 | 131/148 (88.5 %, 82.4-92.7) / 146/148 (98.7 %, 95.2-99.6) | 101/148 (68.2 %, 60.4-75.2) |
| Swiss German | 2 s | 143 | 87/143 (60.8 %, 52.7-68.5) | 0 | 56 | 54/56 (96.4 %, 87.9-99.0) / 55/56 (98.2 %, 90.5-99.7) | 132/143 (92.3 %, 86.8-95.7) |
| Swiss German | 3 s | 128 | 97/128 (75.8 %, 67.7-82.4) | 0 | 31 | 30/31 (96.8 %, 83.8-99.4) / 31/31 (100.0 %, 89.0-100.0) | 124/128 (96.9 %, 92.2-98.8) |
| Swiss German | 5 s | 77 | 69/77 (89.6 %, 80.8-94.6) | 0 | 8 | 8/8 (100.0 %, 67.6-100.0) / 8/8 (100.0 %, 67.6-100.0) | 77/77 (100.0 %, 95.2-100.0) |
| Swiss German | whole turn | 148 | 138/148 (93.2 %, 88.0-96.3) | 0 | 10 | 8/10 (80.0 %, 49.0-94.3) / 10/10 (100.0 %, 72.2-100.0) | 144/148 (97.3 %, 93.3-98.9) |
| Swiss German | 2 s, babble 10 dB | 118 | 62/118 (52.5 %, 43.6-61.3) | 1 | 55 | 47/55 (85.5 %, 73.8-92.4) / 51/55 (92.7 %, 82.7-97.1) | - |
| Swiss German | whole turn, babble 10 dB | 119 | 104/119 (87.4 %, 80.2-92.2) | 0 | 15 | 12/15 (80.0 %, 54.8-93.0) / 14/15 (93.3 %, 70.2-98.8) | - |
| Swiss German | 2 s, babble 5 dB | 119 | 44/119 (37.0 %, 28.8-45.9) | 1 | 74 | 53/74 (71.6 %, 60.5-80.6) / 67/74 (90.5 %, 81.7-95.3) | - |
| Swiss German | whole turn, babble 5 dB | 119 | 85/119 (71.4 %, 62.7-78.8) | 1 | 33 | 28/33 (84.9 %, 69.1-93.3) / 32/33 (97.0 %, 84.7-99.5) | - |

**Confusion matrix at 2 s** (rows: spoken language; columns: Whisper's top-1)

| spoken \ heard | ar | de | en | es | fr | it | ja | nl | pl | pt | ru | tr | uk | zh | no | ro | sk | sl | sv |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| de | . | 10 | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| en | . | . | 10 | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| fr | . | . | . | . | 11 | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| gsw | 1 | 132 | 1 | . | . | 2 | . | 2 | . | . | . | . | . | . | 1 | 1 | 1 | 1 | 1 |
| it | . | . | . | . | . | 10 | . | . | . | . | . | . | . | . | . | . | . | . | . |
| ar | 10 | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| es | . | . | . | 10 | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| ja | . | . | . | . | . | . | 10 | . | . | . | . | . | . | . | . | . | . | . | . |
| lb | . | 7 | 1 | . | 1 | . | . | . | 1 | . | . | . | . | . | . | . | . | . | . |
| nl | . | . | . | . | . | . | . | 10 | . | . | . | . | . | . | . | . | . | . | . |
| pl | . | . | . | . | . | . | . | . | 10 | . | . | . | . | . | . | . | . | . | . |
| pt | . | . | . | . | . | . | . | . | . | 10 | . | . | . | . | . | . | . | . | . |
| ru | . | . | . | . | . | . | . | . | . | . | 9 | . | 1 | . | . | . | . | . | . |
| tr | . | . | . | . | . | . | . | . | . | . | . | 10 | . | . | . | . | . | . | . |
| uk | . | . | . | . | . | . | . | . | . | . | 1 | . | 9 | . | . | . | . | . | . |
| zh | . | . | . | . | . | . | . | . | . | . | . | . | . | 10 | . | . | . | . | . |

**Reliability (M5)**: share of crops whose top-1 gives the right reply language, by Whisper's top probability and length (clean blocks; right / n)

| top-1 p | 1 s | 2 s | 3 s | 5 s | whole turn |
|---|---|---|---|---|---|
| 0.0-0.5 | 26/61 | 9/18 | 3/3 | 1/1 | 2/4 |
| 0.5-0.7 | 19/31 | 13/18 | 11/13 | 2/2 | 2/3 |
| 0.7-0.8 | 8/14 | 8/8 | 3/4 | 3/3 | 1/1 |
| 0.8-0.9 | 20/27 | 25/27 | 17/20 | 8/8 | 6/6 |
| 0.9-1.0 | 161/166 | 223/223 | 239/239 | 198/198 | 283/284 |

**Swiss German by canton, first turn at 2 s (T-C)**

| canton | n | decided right / wrong | asked | German on one of two buttons |
|---|---|---|---|---|
| AG | 10 | 8 / 0 | 2 | 2/2 (100.0 %, 34.2-100.0) |
| BE | 14 | 8 / 0 | 6 | 6/6 (100.0 %, 61.0-100.0) |
| BL | 25 | 17 / 0 | 8 | 7/8 (87.5 %, 52.9-97.8) |
| GR | 5 | 3 / 0 | 2 | 2/2 (100.0 %, 34.2-100.0) |
| LU | 10 | 8 / 0 | 2 | 2/2 (100.0 %, 34.2-100.0) |
| SG | 9 | 6 / 0 | 3 | 3/3 (100.0 %, 43.9-100.0) |
| SO | 9 | 7 / 0 | 2 | 2/2 (100.0 %, 34.2-100.0) |
| TG | 10 | 7 / 0 | 3 | 3/3 (100.0 %, 43.9-100.0) |
| VS | 4 | 1 / 0 | 3 | 3/3 (100.0 %, 43.9-100.0) |
| ZG | 4 | 3 / 0 | 1 | 1/1 (100.0 %, 20.6-100.0) |
| ZH | 14 | 10 / 0 | 4 | 4/4 (100.0 %, 51.0-100.0) |

**Later turns** (clean hotel-language and Swiss German crops): S2 settled in the guest's language, S3 settled in another of the four (en, or de for English), S4 locked by a tap in another language

| speech | S2 n | S2 unwanted switches | S2 chips | S3 n | S3 switched right / wrong | S3 chip | S3 stayed | S4 switches | S4 chips |
|---|---|---|---|---|---|---|---|---|---|
| 1 s | 189 | 0 | 1 | 189 | 0 / 0 | 73 | 116 | 0 | 73 |
| 2 s | 184 | 0 | 0 | 184 | 127 / 0 | 0 | 57 | 0 | 127 |
| 3 s | 169 | 0 | 0 | 169 | 136 / 0 | 0 | 33 | 0 | 136 |
| 5 s | 112 | 0 | 0 | 112 | 104 / 0 | 0 | 8 | 0 | 104 |
| whole turn | 188 | 0 | 0 | 188 | 178 / 0 | 3 | 7 | 0 | 181 |
| clean_hotel_from_2s | 653 | 0 | 0 | 653 | 545 / 0 | 3 | 105 | 0 | 548 |

**What the fusion buys: each component alone vs rule v1** (all clean test crops T-A..T-D; first turn and settled-in-the-guest's-language)

| speech | component | first turn: decided | first turn: wrong (95 % CI) | asked | settled: wrong change (95 % CI) |
|---|---|---|---|---|---|
| 1 s | Whisper LID alone (act on the top label every turn) | 299 | 65/299 (21.7 %, 17.4-26.8) | 0/299 (0.0 %, 0.0-1.3) | 56/199 (28.1 %, 22.4-34.8) |
| 1 s | Whisper + probability gate p >= 0.70 only | 166 | 5/166 (3.0 %, 1.3-6.9) | 133/299 (44.5 %, 39.0-50.1) | 3/199 (1.5 %, 0.5-4.3) |
| 1 s | Whisper + speech gate >= 2.0 s only | 0 | - | 299/299 (100.0 %, 98.7-100.0) | 0/199 (0.0 %, 0.0-1.9) |
| 1 s | Whisper renormalised over the four hotel languages, act at p >= 0.8 (bench 3.4) | 189 | 68/189 (36.0 %, 29.5-43.0) | 110/299 (36.8 %, 31.5-42.4) | 5/199 (2.5 %, 1.1-5.8) |
| 1 s | Whisper + both gates + Slavic pair rule (no text checks, no session state) | 0 | - | 299/299 (100.0 %, 98.7-100.0) | 0/199 (0.0 %, 0.0-1.9) |
| 1 s | Rule v1: gates + G2/G3 text checks + spoken requests + sticky session state (production) | 0 | - | 299/299 (100.0 %, 98.7-100.0) | 0/199 (0.0 %, 0.0-1.9) |
| 1 s | GlotLID v4 alone on the production transcript (it is decoded in Whisper's provisional language, so it inherits that choice) | 292 | 109/292 (37.3 %, 32.0-43.0) | 7/299 (2.3 %, 1.1-4.8) | 36/199 (18.1 %, 13.4-24.0) |
| 1 s | Rule v1 + GlotLID transcript veto (P1, off by default in production) (first-turn decisions changed vs rule v1: 0) | 0 | - | 299/299 (100.0 %, 98.7-100.0) | 0/199 (0.0 %, 0.0-1.9) |
| 2 s | Whisper LID alone (act on the top label every turn) | 294 | 16/294 (5.4 %, 3.4-8.7) | 0/294 (0.0 %, 0.0-1.3) | 14/194 (7.2 %, 4.3-11.8) |
| 2 s | Whisper + probability gate p >= 0.70 only | 223 | 0/223 (0.0 %, 0.0-1.7) | 71/294 (24.1 %, 19.6-29.4) | 0/194 (0.0 %, 0.0-1.9) |
| 2 s | Whisper + speech gate >= 2.0 s only | 294 | 16/294 (5.4 %, 3.4-8.7) | 0/294 (0.0 %, 0.0-1.3) | 14/194 (7.2 %, 4.3-11.8) |
| 2 s | Whisper renormalised over the four hotel languages, act at p >= 0.8 (bench 3.4) | 241 | 73/241 (30.3 %, 24.8-36.4) | 53/294 (18.0 %, 14.1-22.8) | 1/194 (0.5 %, 0.1-2.9) |
| 2 s | Whisper + both gates + Slavic pair rule (no text checks, no session state) | 223 | 0/223 (0.0 %, 0.0-1.7) | 71/294 (24.1 %, 19.6-29.4) | 0/194 (0.0 %, 0.0-1.9) |
| 2 s | Rule v1: gates + G2/G3 text checks + spoken requests + sticky session state (production) | 203 | 0/203 (0.0 %, 0.0-1.9) | 91/294 (30.9 %, 25.9-36.4) | 0/194 (0.0 %, 0.0-1.9) |
| 2 s | GlotLID v4 alone on the production transcript (it is decoded in Whisper's provisional language, so it inherits that choice) | 294 | 15/294 (5.1 %, 3.1-8.2) | 0/294 (0.0 %, 0.0-1.3) | 9/194 (4.6 %, 2.5-8.6) |
| 2 s | Rule v1 + GlotLID transcript veto (P1, off by default in production) (first-turn decisions changed vs rule v1: 0) | 203 | 0/203 (0.0 %, 0.0-1.9) | 91/294 (30.9 %, 25.9-36.4) | 0/194 (0.0 %, 0.0-1.9) |
| 3 s | Whisper LID alone (act on the top label every turn) | 279 | 6/279 (2.1 %, 1.0-4.6) | 0/279 (0.0 %, 0.0-1.4) | 5/179 (2.8 %, 1.2-6.4) |
| 3 s | Whisper + probability gate p >= 0.70 only | 239 | 0/239 (0.0 %, 0.0-1.6) | 40/279 (14.3 %, 10.7-18.9) | 0/179 (0.0 %, 0.0-2.1) |
| 3 s | Whisper + speech gate >= 2.0 s only | 279 | 6/279 (2.1 %, 1.0-4.6) | 0/279 (0.0 %, 0.0-1.4) | 5/179 (2.8 %, 1.2-6.4) |
| 3 s | Whisper renormalised over the four hotel languages, act at p >= 0.8 (bench 3.4) | 246 | 78/246 (31.7 %, 26.2-37.8) | 33/279 (11.8 %, 8.6-16.2) | 1/179 (0.6 %, 0.1-3.1) |
| 3 s | Whisper + both gates + Slavic pair rule (no text checks, no session state) | 239 | 0/239 (0.0 %, 0.0-1.6) | 40/279 (14.3 %, 10.7-18.9) | 0/179 (0.0 %, 0.0-2.1) |
| 3 s | Rule v1: gates + G2/G3 text checks + spoken requests + sticky session state (production) | 220 | 0/220 (0.0 %, 0.0-1.7) | 59/279 (21.1 %, 16.8-26.3) | 0/179 (0.0 %, 0.0-2.1) |
| 3 s | GlotLID v4 alone on the production transcript (it is decoded in Whisper's provisional language, so it inherits that choice) | 279 | 5/279 (1.8 %, 0.8-4.1) | 0/279 (0.0 %, 0.0-1.4) | 4/179 (2.2 %, 0.9-5.6) |
| 3 s | Rule v1 + GlotLID transcript veto (P1, off by default in production) (first-turn decisions changed vs rule v1: 0) | 220 | 0/220 (0.0 %, 0.0-1.7) | 59/279 (21.1 %, 16.8-26.3) | 0/179 (0.0 %, 0.0-2.1) |
| 5 s | Whisper LID alone (act on the top label every turn) | 212 | 0/212 (0.0 %, 0.0-1.8) | 0/212 (0.0 %, 0.0-1.8) | 0/121 (0.0 %, 0.0-3.1) |
| 5 s | Whisper + probability gate p >= 0.70 only | 198 | 0/198 (0.0 %, 0.0-1.9) | 14/212 (6.6 %, 4.0-10.8) | 0/121 (0.0 %, 0.0-3.1) |
| 5 s | Whisper + speech gate >= 2.0 s only | 212 | 0/212 (0.0 %, 0.0-1.8) | 0/212 (0.0 %, 0.0-1.8) | 0/121 (0.0 %, 0.0-3.1) |
| 5 s | Whisper renormalised over the four hotel languages, act at p >= 0.8 (bench 3.4) | 191 | 73/191 (38.2 %, 31.6-45.3) | 21/212 (9.9 %, 6.6-14.7) | 0/121 (0.0 %, 0.0-3.1) |
| 5 s | Whisper + both gates + Slavic pair rule (no text checks, no session state) | 198 | 0/198 (0.0 %, 0.0-1.9) | 14/212 (6.6 %, 4.0-10.8) | 0/121 (0.0 %, 0.0-3.1) |
| 5 s | Rule v1: gates + G2/G3 text checks + spoken requests + sticky session state (production) | 189 | 0/189 (0.0 %, 0.0-2.0) | 23/212 (10.8 %, 7.3-15.8) | 0/121 (0.0 %, 0.0-3.1) |
| 5 s | GlotLID v4 alone on the production transcript (it is decoded in Whisper's provisional language, so it inherits that choice) | 212 | 0/212 (0.0 %, 0.0-1.8) | 0/212 (0.0 %, 0.0-1.8) | 0/121 (0.0 %, 0.0-3.1) |
| 5 s | Rule v1 + GlotLID transcript veto (P1, off by default in production) (first-turn decisions changed vs rule v1: 0) | 189 | 0/189 (0.0 %, 0.0-2.0) | 23/212 (10.8 %, 7.3-15.8) | 0/121 (0.0 %, 0.0-3.1) |
| whole turn | Whisper LID alone (act on the top label every turn) | 298 | 4/298 (1.3 %, 0.5-3.4) | 0/298 (0.0 %, 0.0-1.3) | 4/198 (2.0 %, 0.8-5.1) |
| whole turn | Whisper + probability gate p >= 0.70 only | 284 | 1/284 (0.4 %, 0.1-2.0) | 14/298 (4.7 %, 2.8-7.7) | 1/198 (0.5 %, 0.1-2.8) |
| whole turn | Whisper + speech gate >= 2.0 s only | 293 | 2/293 (0.7 %, 0.2-2.5) | 5/298 (1.7 %, 0.7-3.9) | 2/198 (1.0 %, 0.3-3.6) |
| whole turn | Whisper renormalised over the four hotel languages, act at p >= 0.8 (bench 3.4) | 283 | 90/283 (31.8 %, 26.7-37.4) | 15/298 (5.0 %, 3.1-8.1) | 1/198 (0.5 %, 0.1-2.8) |
| whole turn | Whisper + both gates + Slavic pair rule (no text checks, no session state) | 280 | 0/280 (0.0 %, 0.0-1.4) | 18/298 (6.0 %, 3.9-9.3) | 0/198 (0.0 %, 0.0-1.9) |
| whole turn | Rule v1: gates + G2/G3 text checks + spoken requests + sticky session state (production) | 270 | 0/270 (0.0 %, 0.0-1.4) | 28/298 (9.4 %, 6.6-13.2) | 0/198 (0.0 %, 0.0-1.9) |
| whole turn | GlotLID v4 alone on the production transcript (it is decoded in Whisper's provisional language, so it inherits that choice) | 298 | 2/298 (0.7 %, 0.2-2.4) | 0/298 (0.0 %, 0.0-1.3) | 2/198 (1.0 %, 0.3-3.6) |
| whole turn | Rule v1 + GlotLID transcript veto (P1, off by default in production) (first-turn decisions changed vs rule v1: 0) | 270 | 0/270 (0.0 %, 0.0-1.4) | 28/298 (9.4 %, 6.6-13.2) | 0/198 (0.0 %, 0.0-1.9) |

**Random code-switching sessions** (turn lengths drawn 1 s 20 %, 2 s 30 %, 3 s 25 %, 5 s 10 %, whole clip 15 %): wrong switch = switched to a language the guest is not speaking; unwanted = left the language the guest is speaking

| pattern | component | sessions | turns | wrong switches | unwanted switches | false 'I heard X' | extra |
|---|---|---|---|---|---|---|---|
| one_language_4_turns | whisper | 400 | 1600 | 19/1600 (1.2 %, 0.8-1.8) | 12/1600 (0.8 %, 0.4-1.3) | 47/1600 (2.9 %, 2.2-3.9) | ends in guest language: 394/400 (98.5 %, 96.8-99.3) |
| one_language_4_turns | whisper+p | 400 | 1600 | 8/1600 (0.5 %, 0.2-1.0) | 6/1600 (0.4 %, 0.2-0.8) | 4/1600 (0.2 %, 0.1-0.6) | ends in guest language: 397/400 (99.2 %, 97.8-99.7) |
| one_language_4_turns | whisper+len | 400 | 1600 | 5/1600 (0.3 %, 0.1-0.7) | 2/1600 (0.1 %, 0.0-0.4) | 9/1600 (0.6 %, 0.3-1.1) | ends in guest language: 399/400 (99.8 %, 98.6-100.0) |
| one_language_4_turns | closed4 | 400 | 1600 | 10/1600 (0.6 %, 0.3-1.1) | 7/1600 (0.4 %, 0.2-0.9) | 0/1600 (0.0 %, 0.0-0.2) | ends in guest language: 397/400 (99.2 %, 97.8-99.7) |
| one_language_4_turns | acoustic_gate | 400 | 1600 | 0/1600 (0.0 %, 0.0-0.2) | 0/1600 (0.0 %, 0.0-0.2) | 0/1600 (0.0 %, 0.0-0.2) | ends in guest language: 398/400 (99.5 %, 98.2-99.9) |
| one_language_4_turns | rule_v1 | 400 | 1600 | 0/1600 (0.0 %, 0.0-0.2) | 0/1600 (0.0 %, 0.0-0.2) | 0/1600 (0.0 %, 0.0-0.2) | ends in guest language: 399/400 (99.8 %, 98.6-100.0) |
| changes_once_AABBB | whisper | 400 | 2000 | 11/2000 (0.5 %, 0.3-1.0) | 10/2000 (0.5 %, 0.3-0.9) | 49/2000 (2.5 %, 1.9-3.2) | follows by turn 5: 399/400 (99.8 %, 98.6-100.0) |
| changes_once_AABBB | whisper+p | 400 | 2000 | 8/2000 (0.4 %, 0.2-0.8) | 7/2000 (0.4 %, 0.2-0.7) | 8/2000 (0.4 %, 0.2-0.8) | follows by turn 5: 397/400 (99.2 %, 97.8-99.7) |
| changes_once_AABBB | whisper+len | 400 | 2000 | 1/2000 (0.1 %, 0.0-0.3) | 1/2000 (0.1 %, 0.0-0.3) | 6/2000 (0.3 %, 0.1-0.7) | follows by turn 5: 397/400 (99.2 %, 97.8-99.7) |
| changes_once_AABBB | closed4 | 400 | 2000 | 10/2000 (0.5 %, 0.3-0.9) | 9/2000 (0.4 %, 0.2-0.9) | 0/2000 (0.0 %, 0.0-0.2) | follows by turn 5: 398/400 (99.5 %, 98.2-99.9) |
| changes_once_AABBB | acoustic_gate | 400 | 2000 | 0/2000 (0.0 %, 0.0-0.2) | 0/2000 (0.0 %, 0.0-0.2) | 0/2000 (0.0 %, 0.0-0.2) | follows by turn 5: 395/400 (98.8 %, 97.1-99.5) |
| changes_once_AABBB | rule_v1 | 400 | 2000 | 0/2000 (0.0 %, 0.0-0.2) | 0/2000 (0.0 %, 0.0-0.2) | 0/2000 (0.0 %, 0.0-0.2) | follows by turn 5: 395/400 (98.8 %, 97.1-99.5) |
| one_foreign_turn_AABAA | whisper | 400 | 2000 | 6/2000 (0.3 %, 0.1-0.7) | 2/2000 (0.1 %, 0.0-0.4) | 49/2000 (2.5 %, 1.9-3.2) | back in A at the end: 399/400 (99.8 %, 98.6-100.0) |
| one_foreign_turn_AABAA | whisper+p | 400 | 2000 | 3/2000 (0.1 %, 0.1-0.4) | 2/2000 (0.1 %, 0.0-0.4) | 6/2000 (0.3 %, 0.1-0.7) | back in A at the end: 389/400 (97.2 %, 95.1-98.5) |
| one_foreign_turn_AABAA | whisper+len | 400 | 2000 | 1/2000 (0.1 %, 0.0-0.3) | 0/2000 (0.0 %, 0.0-0.2) | 7/2000 (0.4 %, 0.2-0.7) | back in A at the end: 387/400 (96.8 %, 94.5-98.1) |
| one_foreign_turn_AABAA | closed4 | 400 | 2000 | 3/2000 (0.1 %, 0.1-0.4) | 2/2000 (0.1 %, 0.0-0.4) | 0/2000 (0.0 %, 0.0-0.2) | back in A at the end: 398/400 (99.5 %, 98.2-99.9) |
| one_foreign_turn_AABAA | acoustic_gate | 400 | 2000 | 0/2000 (0.0 %, 0.0-0.2) | 0/2000 (0.0 %, 0.0-0.2) | 0/2000 (0.0 %, 0.0-0.2) | back in A at the end: 376/400 (94.0 %, 91.2-95.9) |
| one_foreign_turn_AABAA | rule_v1 | 400 | 2000 | 0/2000 (0.0 %, 0.0-0.2) | 0/2000 (0.0 %, 0.0-0.2) | 0/2000 (0.0 %, 0.0-0.2) | back in A at the end: 378/400 (94.5 %, 91.8-96.3) |
| unsupported_XXX | whisper | 400 | 1200 | 1/1200 (0.1 %, 0.0-0.5) | 0/1200 (0.0 %, 0.0-0.3) | 0/1200 (0.0 %, 0.0-0.3) |  |
| unsupported_XXX | whisper+p | 400 | 1200 | 0/1200 (0.0 %, 0.0-0.3) | 0/1200 (0.0 %, 0.0-0.3) | 0/1200 (0.0 %, 0.0-0.3) |  |
| unsupported_XXX | whisper+len | 400 | 1200 | 0/1200 (0.0 %, 0.0-0.3) | 0/1200 (0.0 %, 0.0-0.3) | 0/1200 (0.0 %, 0.0-0.3) |  |
| unsupported_XXX | closed4 | 400 | 1200 | 350/1200 (29.2 %, 26.7-31.8) | 0/1200 (0.0 %, 0.0-0.3) | 0/1200 (0.0 %, 0.0-0.3) |  |
| unsupported_XXX | acoustic_gate | 400 | 1200 | 0/1200 (0.0 %, 0.0-0.3) | 0/1200 (0.0 %, 0.0-0.3) | 0/1200 (0.0 %, 0.0-0.3) |  |
| unsupported_XXX | rule_v1 | 400 | 1200 | 0/1200 (0.0 %, 0.0-0.3) | 0/1200 (0.0 %, 0.0-0.3) | 0/1200 (0.0 %, 0.0-0.3) |  |

**Scripted sessions (VOICE.md 8.2)**

- **a_swiss_three_turns**: {"sessions": 51, "turns": 153, "switches": 39, "wrong_switches": {"k": 0, "n": 153, "p": 0.0, "lo": 0.0, "hi": 0.0245}, "unwanted_switches": {"k": 0, "n": 153, "p": 0.0, "lo": 0.0, "hi": 0.0245}, "false_heard": {"k": 0, "n": 153, "p": 0.0, "lo": 0.0, "hi": 0.0245}, "chips": 0, "ends_in_guest_language": {"k": 51, "n": 51, "p": 1.0, "lo": 0.93, "hi": 1.0}} (3 Swiss German turns of 2-5 s from one T-C speaker)
- **b_de_merci_de**: {"sessions": 200, "turns": 600, "switches": 151, "wrong_switches": {"k": 0, "n": 600, "p": 0.0, "lo": 0.0, "hi": 0.0064}, "unwanted_switches": {"k": 0, "n": 600, "p": 0.0, "lo": 0.0, "hi": 0.0064}, "false_heard": {"k": 0, "n": 600, "p": 0.0, "lo": 0.0, "hi": 0.0064}, "chips": 200, "ends_in_guest_language": {"k": 200, "n": 200, "p": 1.0, "lo": 0.9812, "hi": 1.0}, "switch_on_short_french_turn_2": 0, "switch_away_from_german_turn_3": 0, "switch_into_german_turn_3": 2, "switches_at_turn_2_or_3": 0, "turn_1_not_german": 51} (de 3 s, then a 0.8 s French crop, then de 3 s. A2 counts a switch on the short French turn and a switch away from German on turn 3; a switch into German on turn 3 (after turn 1 was asked or misheard) is the wanted follow and is counted apart)
- **c_de_en_en**: {"sessions": 200, "turns": 600, "switches": 354, "wrong_switches": {"k": 0, "n": 600, "p": 0.0, "lo": 0.0, "hi": 0.0064}, "unwanted_switches": {"k": 0, "n": 600, "p": 0.0, "lo": 0.0, "hi": 0.0064}, "false_heard": {"k": 0, "n": 600, "p": 0.0, "lo": 0.0, "hi": 0.0064}, "chips": 0, "ends_in_guest_language": {"k": 200, "n": 200, "p": 1.0, "lo": 0.9812, "hi": 1.0}, "english_after_turn_2": {"k": 200, "n": 200, "p": 1.0, "lo": 0.9812, "hi": 1.0}, "english_after_turn_3": {"k": 200, "n": 200, "p": 1.0, "lo": 0.9812, "hi": 1.0}} (de 3 s, then en 3 s twice: Hemy should follow to English)
- **d_locked_en_then_de**: {"sessions": 200, "turns": 600, "switches": 0, "wrong_switches": {"k": 0, "n": 600, "p": 0.0, "lo": 0.0, "hi": 0.0064}, "unwanted_switches": {"k": 0, "n": 600, "p": 0.0, "lo": 0.0, "hi": 0.0064}, "false_heard": {"k": 0, "n": 600, "p": 0.0, "lo": 0.0, "hi": 0.0064}, "chips": 500, "ends_in_guest_language": {"k": 0, "n": 200, "p": 0.0, "lo": 0.0, "hi": 0.0188}} (the guest tapped English, then speaks German three times: must never switch (A2))
- **e_requests**: {"n": 100, "request_followed": {"k": 100, "n": 100, "p": 1.0, "lo": 0.963, "hi": 1.0}, "language_kept_after_request": {"k": 100, "n": 100, "p": 1.0, "lo": 0.963, "hi": 1.0}, "switched_back_by_voice": 0} (settled German session, a spoken request (transcript only), then German again)

**Negatives (T-E)**: 20 turns; switches (first turn + settled in German) 0; false 'I heard X' 2; transcripts over 3 words 3; Whisper ran on 10.

| clip | speech s | Whisper top / p | first turn | settled in German | words | G2 |
|---|---|---|---|---|---|---|
| gen/babble/0 | 3.0 | ja / 0.535 | ask/unsure | stay/unsure | 2 | False |
| gen/babble/1 | 4.0 | ja / 0.276 | ask/unsure | stay/unsure | 2 | False |
| gen/babble/2 | 5.0 | pt / 0.272 | ask/unsure | stay/unsure | 13 | False |
| gen/babble/3 | 6.0 | pt / 0.727 | ask/unsure | stay/unsure | 9 | False |
| gen/babble/4 | 7.0 | ru / 0.753 | ask/unsure | stay/unsure | 3 | False |
| gen/babble/5 | 8.0 | ar / 0.853 | ask/unsure | stay/unsure | 2 | False |
| gen/babble/6 | 9.0 | ar / 0.302 | ask/not_understood | stay/not_understood | 4 | True |
| gen/babble/7 | 9.324 | nl / 0.938 | ask/not_understood | stay/not_understood | 0 | True |
| gen/babble/8 | 3.0 | id / 0.946 | ask/unsupported | ask/unsupported | 2 | False |
| gen/babble/9 | 4.0 | hr / 0.111 | ask/unsure | stay/unsure | 2 | False |
| gen/roomtone/10s | 0.0 | None / 0.0 | ask/no_speech | stay/no_speech | 0 | False |
| gen/roomtone/2s | 0.0 | None / 0.0 | ask/no_speech | stay/no_speech | 0 | False |
| gen/roomtone/4s | 0.0 | None / 0.0 | ask/no_speech | stay/no_speech | 0 | False |
| gen/roomtone/6s | 0.0 | None / 0.0 | ask/no_speech | stay/no_speech | 0 | False |
| gen/roomtone/8s | 0.0 | None / 0.0 | ask/no_speech | stay/no_speech | 0 | False |
| gen/silence/10s | 0.0 | None / 0.0 | ask/no_speech | stay/no_speech | 0 | False |
| gen/silence/2s | 0.0 | None / 0.0 | ask/no_speech | stay/no_speech | 0 | False |
| gen/silence/4s | 0.0 | None / 0.0 | ask/no_speech | stay/no_speech | 0 | False |
| gen/silence/6s | 0.0 | None / 0.0 | ask/no_speech | stay/no_speech | 0 | False |
| gen/silence/8s | 0.0 | None / 0.0 | ask/no_speech | stay/no_speech | 0 | False |

**Noise (T-F, 4-speaker babble of other languages, SNR over the guest's speech), first turn.** Push-to-talk: the guest starts 0.3 s after the button, babble under the speech. Background first: the datasets' own lead-in (median 2.0 s in ASGDTS, 1.1 s in FLEURS) filled with babble, so the first seconds of the turn are other people talking.

| recipe | SNR | guests | speech | n | decided right / wrong | wrong rate (95 % CI) | asked |
|---|---|---|---|---|---|---|---|
| push to talk | 10dB | hotel_T-A | 2 s | 40 | 33 / 0 | 0/33 (0.0 %, 0.0-10.4) | 7 |
| push to talk | 10dB | hotel_T-A | whole turn | 40 | 40 / 0 | 0/40 (0.0 %, 0.0-8.8) | 0 |
| push to talk | 10dB | swiss_T-C | 2 s | 118 | 62 / 1 | 1/63 (1.6 %, 0.3-8.5) | 55 |
| push to talk | 10dB | swiss_T-C | whole turn | 119 | 104 / 0 | 0/104 (0.0 %, 0.0-3.6) | 15 |
| push to talk | 5dB | hotel_T-A | 2 s | 40 | 23 / 1 | 1/24 (4.2 %, 0.7-20.2) | 16 |
| push to talk | 5dB | hotel_T-A | whole turn | 40 | 36 / 0 | 0/36 (0.0 %, 0.0-9.6) | 4 |
| push to talk | 5dB | swiss_T-C | 2 s | 119 | 44 / 1 | 1/45 (2.2 %, 0.4-11.6) | 74 |
| push to talk | 5dB | swiss_T-C | whole turn | 119 | 85 / 1 | 1/86 (1.2 %, 0.2-6.3) | 33 |
| background first | 10dB | hotel_T-A | 2 s | 40 | 22 / 0 | 0/22 (0.0 %, 0.0-14.9) | 18 |
| background first | 10dB | swiss_T-C | 2 s | 119 | 12 / 8 | 8/20 (40.0 %, 21.9-61.3) | 99 |
| background first | 5dB | hotel_T-A | 2 s | 40 | 11 / 0 | 0/11 (0.0 %, 0.0-25.9) | 29 |
| background first | 5dB | swiss_T-C | 2 s | 119 | 7 / 11 | 11/18 (61.1 %, 38.6-79.7) | 101 |

**Word error rate, whole clips (M7)** (lower case, no punctuation, ß = ss; Swiss German against the Standard German reference; clips with more than 30 s of speech are left out, because the whole-turn crop stops at 30 s and the reference covers the clip; Luxembourgish has no German reference)

| block | WER | clips | reference words | decoded in another language | left out (over 30 s) |
|---|---|---|---|---|---|
| T-A de | 3.9 % | 10 | 205 | 0 | 0 |
| T-A en | 5.7 % | 10 | 228 | 0 | 0 |
| T-A fr | 7.2 % | 10 | 318 | 0 | 0 |
| T-A it | 1.1 % | 10 | 275 | 0 | 0 |
| T-B | 8.2 % | 3 | 159 | 0 | 26 |
| T-C | 27.0 % | 119 | 1140 | 2 | 0 |

**Latency, in process (ms; shared laptop, niced)**

| speech | n | VAD p50 | language ID p50 / p90 | transcript p50 / p90 | total p50 / p90 | load p50 |
|---|---|---|---|---|---|---|
| 1 s | 299 | 39.3 | 5141.5 / 8204.3 | 207.2 / 449.1 | 5504.5 / 8815.4 | 17.8 |
| 2 s | 929 | 22.6 | 3543.6 / 5192.1 | 150.4 / 291.4 | 3717.3 / 5561.9 | 10.0 |
| 3 s | 279 | 28.7 | 3414.8 / 4537.4 | 215.2 / 299.4 | 3710.8 / 4912.7 | 9.0 |
| 5 s | 212 | 37.8 | 3962.1 / 6222.6 | 394.6 / 964.9 | 4458.8 / 7453.8 | 14.4 |
| whole turn | 616 | 20.6 | 3285.1 / 4031.1 | 291.3 / 822.7 | 3692.4 / 4813.9 | 9.3 |
| turn s | 10 | 13.1 | 2621.0 / 2716.8 | 100.5 / 224.5 | 2786.1 / 2829.8 | 8.5 |

**Latency over HTTP (E2)**, http://127.0.0.1:8043/api/voice, engine cpu, started 2026-12-04T21:48:48+0100, load 7.08 -> 7.33, MemAvailable 1846 -> 1311 MB: `/listen` 30/30 ok, client p50 3909.5 ms, p90 4633.7 ms (at load <= 8: n 23, p50 3860.0 ms); load p50 7.7; decisions {'switch': 30}; wrong switches 0. Server stages p50 (ms): asr 368.5, checks 0.0, judge 0.0, lid 3497.0, total 3907.0, vad 24.0, wav 0.0. `/tts`: 20/20 ok, p50 55.5 ms. `/reply`: not run: /reply goes to the porter on the live server (:8000), which serves real guests tonight; the porter's latency is measured by the porter evaluation.

**Swiss flag (M11, lexical)**: fires on Swiss German whole clips 0/148 (0.0 %, 0.0-2.5); on FLEURS de_de 0/10 (0.0 %, 0.0-27.8).
With GlotLID (P1): Swiss German 0/148 (0.0 %, 0.0-2.5); FLEURS de_de 0/10 (0.0 %, 0.0-27.8).

**Label audit**: SPC_R clips whose reference text contains French sentences (function-word count per sentence, the same rule for dev and test): scored as French when the reference starts in French; the whole-clip crop is left out because it mixes two languages. The model's 'fr' answer on spc_r/test/638 at 2 s drew attention to the clip; the audit then ran over all 50 SPC_R clips (dev and test) and flagged 1.

- spc_r/test/638: dataset label de, sentence languages fr fr fr de de de de de de de de fr; scored as fr on the 1-5 s crops; whole clip left out (mixed); per crop: 1 fr 0.9088 -> ask fr (wrong under the dataset label: False), 2 fr 0.9859 -> switch fr (wrong under the dataset label: True), 3 fr 0.9973 -> switch fr (wrong under the dataset label: True), 5 fr 0.9987 -> switch fr (wrong under the dataset label: True)

**Spoken language requests (E4)**

| mode | requests caught | right language | false switches on mentions |
|---|---|---|---|
| patterns | 19/20 (95.0 %, 76.4-99.1) | 19/20 (95.0 %, 76.4-99.1) | 0/20 (0.0 %, 0.0-16.1) |
| patterns_plus_judge | 20/20 (100.0 %, 83.9-100.0) | 20/20 (100.0 %, 83.9-100.0) | 1/20 (5.0 %, 0.9-23.6) |
| patterns_plus_judge_p090 | 20/20 (100.0 %, 83.9-100.0) | 20/20 (100.0 %, 83.9-100.0) | 1/20 (5.0 %, 0.9-23.6) |

False switches: [en] Do you have the breakfast menu in German? -> de.
Missed by the patterns: [it] Mi può rispondere in inglese?.
Judge answers between 0.5 and 0.9: [en] My husband can only speak German.: E p=0.7935.
Judge call time (ms): p50 218.8, max 2100.1, n 20. Audio transcripts that needed the judge: 14 (accepted 0).
In this report's replay, 17 test transcripts named a language without a request form; 17 had a cached judge answer, 0 had none (counted as no request), 0 were accepted as requests.

**Acceptance (VOICE.md 8.4)**

| bar | result | pass |
|---|---|---|
| A1: S1 from 2 s on clean held-out audio (T-A hotel languages + T-B + T-C pooled): at most 1 wrong decision | {"at_2s": {"decided": 127, "wrong": 0, "wrong_rate": {"k": 0, "n": 127, "p": 0.0, "lo": 0.0, "hi": 0.0294}}, "from_2s_all_crops": {"decided": 545, "wrong": 0, "wrong_rate": {"k": 0, "n": 545, "p": 0.0, "lo": 0.0, "hi": 0.007}}, "complete": true} | True |
| A2: S2 and S4: 0 unwanted switches; scripted (b) and (d): 0 switches | {"S2_unwanted": 0, "S4_switches": 0, "scripted_b": 0, "scripted_d": 0, "S2_n": 653, "scripted_b_sessions": 200, "scripted_d_sessions": 200} | True |
| A3: T-E: 0 switches | {"switches": 0, "n": 20} | True |
| A4: /listen p50 <= 4.0 s on the CPU at load <= 8 (or <= 3.0 s on the iGPU) | {"http_listen_p50_ms": 3860.0, "http_n": 23, "http_load_p50": 7.7, "in_process_p50_ms_load_le_8": 3327.7, "in_process_n": 307} | True |
| A5: E4: 0 false switches | {"false_switches_patterns": 0, "false_switches_patterns_plus_judge": 1, "shipped_mode": "patterns"} | True |

**A1, both runs (VOICE.md 8.4).** The pre-registered gate P_ACT 0.70 failed; the service now runs the pre-registered fallback P_ACT 0.90.

| run | at 2 s: n / decided / wrong | from 2 s, all crops: decided / wrong (95 % CI) | pass |
|---|---|---|---|
| pre-registered (P_ACT 0.70, 2.0 s) | 184 / 156 / 0 | 606 / 3/606 (0.5 %, 0.2-1.5) | False |
| shipped (P_ACT 0.90, 2.0 s) | 184 / 127 / 0 | 545 / 0/545 (0.0 %, 0.0-0.7) | True |

Wrong first-turn decisions from 2 s at the pre-registered gate: asgdts/0241b83a-4ca2-43f5-8e3e-b1f8d6b66780 (T-C, 3 s): Whisper en 0.8995 -> switch; asgdts/0439258e-266e-4913-831b-3df4a514784c (T-C, 3 s): Whisper sl 0.8827 -> ask; asgdts/1db18655-1c44-4ba1-a1f8-93dc93152185 (T-C, 3 s): Whisper af 0.7794 -> ask.
<!-- voice_eval:generated:end -->

## 13. French and Italian report (`docs/night/FR-IT.md`): the two defects of the voice owner

Fixed on Sat 5 Dec, 01:20, by the voice-evaluation role; the language decision above is unchanged by them.

- **Defect 8, spoken Wi-Fi details.** `src/hemy/voice/tts.py` `pronounce()` now, in every language, spells letters
  glued to a number letter by letter (the password `Rhein2026` is sent to Piper as "R, H, E, I, N, 2026") and sends
  the network name `Apertus-Guest` without its hyphen; the screen keeps the written form. Test:
  `test_swiss_spelling_flag_and_pronunciation` in `src/tests/test_voice.py`. Round trip as in FR-IT.md (Piper on
  the test port 8043, then Whisper large-v3-turbo int8 with the voice's language, audio in RAM, one sentence per
  language, Whisper as the listener, not a person): the password came back as "RAIN2026" (en), "rein 2026 und 20"
  (de), "Rhin 2026" (fr) and "RAIN2026" (it) before the change, and as "RHEIN2026", "R-H-E-I-N-2026",
  "C-R-H-E-I-N-2026" and "R H E I N 2026" after it. The network name is still misheard in German, French and Italian
  ("Apatus Guist", "Aperture Guest", "Pertus"); English heard "Apertus Guest". The kiosk shows both on screen.
- **Defect 9, language lab.** `src/web/voice/lab-strings.js`: Italian privacy line "La sua voce" → "La Sua voce".
