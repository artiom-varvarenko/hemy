# Recording consenting teammates for the voice test (block T-G)

A local test of Hemy's language detection with real voices: 10 short phrases per person, in their own language or
dialect, at the robot's microphone or a laptop at about 1 m. The recordings exist only in RAM on the hotel laptop,
are never committed, never synced and never uploaded, and are deleted by **Sat 5 Dec, 14:00**. Only numbers leave
the laptop. This is block T-G of `docs/voice/VOICE.md` 8.1; the numbers go into `pitch/data/results/voice.json`.

## 1. Who and what is kept

- **Who:** teammates and volunteers who say yes to the consent text below. Swiss German from any canton (Basel above
  all), Swiss French, Ticino Italian, Austrian or Bavarian German, accented English, and any other language
  (Spanish, Dutch, Polish …) are all welcome: "other language" speakers test the "I heard X" path.
- **French and Italian first (added Sat 5 Dec, 01:00).** At 00:10 the captain reported that French and Italian
  "don't work properly" in the running product. The public test clips decide French and Italian right (EVAL.md
  section 7, "One language at a time"), but they are read speech from the datasets' microphones. One French and one
  Italian speaker at the real microphone, phrases 1 to 10, is the test that can show what the clips cannot.
- **Kept per person:** a participant code (`P01`, `P02` …) and a self-reported variety in their own words
  ("Baseldytsch", "Wallis", "Swiss French", "Spanish"). No name, age, gender, e-mail, photo or anything else.
- **Kept per clip, as numbers only:** participant code, variety, phrase number, quiet or noisy, the language Whisper
  heard with its probabilities, Hemy's decision and the word error count. No transcript text and no audio leave
  `/dev/shm`.
- **Never:** no voiceprint, no speaker embedding, no comparison of voices, no inference about the person except the
  language they chose to speak.

## 2. Consent (read aloud before recording; record the yes on paper next to the code)

> "We record 10 short sentences to test whether Hemy recognises your language. The audio stays on this laptop in a
> temporary memory folder, is used only tonight to compute accuracy figures, and is deleted by Saturday 14:00. Only
> the numbers are kept, never your voice or your words. No voiceprint, no speaker identification. You can stop at any
> time, and then we delete your clips at once. Is that OK?"

Write `P0x – yes – <time>` on the paper list. Without a clear yes, do not record.

## 3. Where the files go (never in the project folder)

```bash
mkdir -p /dev/shm/hemy-voice-consented && chmod 700 /dev/shm/hemy-voice-consented
```

`/dev/shm` is RAM: nothing reaches the disk, and a reboot erases it. Never record into `~/projects/` (that folder
syncs to the Mac Studio every few minutes), never into `src/data/`, never into git, never into a chat or a cloud
drive. Do not copy the files anywhere.

## 4. How to record

- 16 kHz, mono, 16-bit WAV, one file per phrase: `P01_01.wav` … `P01_10.wav`.
- Push-to-talk like a guest: start, say the phrase once, stop. Do not trim; Hemy's VAD finds the speech.
- Microphone: the robot's microphone if the kiosk is reachable, otherwise the laptop's built-in microphone at about
  1 m, facing the speaker. Say which in the manifest (`"mic": "robot"` or `"laptop"`).
- Phrases 1–5 in a quiet corner, phrases 6–10 with people talking nearby (`"noise": "quiet"` / `"talk"`).

On the laptop (PipeWire), one phrase, stopped with Ctrl+C or after 8 s:

```bash
cd /dev/shm/hemy-voice-consented
timeout -s INT 8 pw-record --rate 16000 --channels 1 --format s16 P01_01.wav    # or: arecord -f S16_LE -r 16000 -c 1 -d 8 P01_01.wav
```

## 5. The 10 phrases

Show the speaker the sentence in the language they will speak (German, French, Italian or English below; for another
language they translate it themselves) and ask them to say it **the way they would naturally say it to a hotel
receptionist, in their own dialect**. Do not hand out dialect spellings. Never ask for a real name, room number,
booking reference or anything personal; phrase 10 must not contain any either.

These phrases test the language decision only. Spoken answers to the lost-key questions (the captain's ruling of
Sat 5 Dec, 00:10) are measured by the night pass's own tests (`docs/night/WAVE2.md`, section 3), not here: never
record an answer to a security question, a guest name or a booking detail under this protocol.

| # | What it tests | Deutsch | Français | Italiano | English |
|---|---|---|---|---|---|
| 1 | one-word greeting, under 2 s of speech: on a first turn Hemy asks with two buttons | Grüezi | Bonjour | Buongiorno | Hello |
| 2 | a word shared by the four languages (G3): it never changes the language | Merci. | Merci. | Ok. | Sorry. |
| 3 | lost key (the night case) | Ich habe meinen Zimmerschlüssel verloren. | J'ai perdu la clé de ma chambre. | Ho perso la chiave della camera. | I lost my room key. |
| 4 | breakfast | Wann gibt es Frühstück? | À quelle heure est le petit-déjeuner ? | A che ora è la colazione? | When is breakfast? |
| 5 | a time (slot) | Können Sie mir für halb sieben ein Taxi bestellen? | Pouvez-vous m'appeler un taxi pour six heures et demie ? | Può chiamarmi un taxi per le sei e mezza? | Could you call me a taxi for half past six? |
| 6 | check-in | Ich möchte einchecken, ich habe ein Zimmer reserviert. | Je voudrais faire le check-in, j'ai réservé une chambre. | Vorrei fare il check-in, ho prenotato una camera. | I'd like to check in, I booked a room. |
| 7 | Swiss word (parkieren) | Wo kann ich mein Auto parkieren? | Où est-ce que je peux garer ma voiture ? | Dove posso parcheggiare la macchina? | Where can I park my car? |
| 8 | availability | Gibt es heute Nacht noch ein freies Zimmer? | Avez-vous encore une chambre libre cette nuit ? | Avete ancora una camera libera stanotte? | Do you have a free room tonight? |
| 9 | spoken language request: switch and lock | Sprechen Sie Englisch? | Parlez-vous anglais ? | Parla inglese? | Do you speak German? |
| 10 | free sentence, 5–10 s, about the hotel or the city (nothing personal) | – | – | – | – |

## 6. The local manifest (also in `/dev/shm`)

One JSON line per clip in `/dev/shm/hemy-voice-consented/manifest.jsonl`. `lang` is the language the person spoke,
as a Whisper code: `de` for every German variety (Swiss German included), `fr`, `it`, `en`, or e.g. `es`, `nl`,
`pl`. `ref` is the sentence of section 5 in the column the person read (for phrase 10, the Standard German or
English version they dictate); it stays in `/dev/shm` and is only used for the word error count.

```json
{"file": "P01_03.wav", "participant": "P01", "variety": "Baseldytsch", "lang": "de", "prompt": 3, "noise": "quiet", "mic": "laptop", "ref": "Ich habe meinen Zimmerschlüssel verloren."}
```

## 7. Run the test (numbers only)

From `~/projects/hack-apertus-basel/hemy`, only when at least 4 GiB of memory is available (`grep MemAvailable
/proc/meminfo`; the rule since the laptop ran out of memory on Sat 5 Dec at 00:04) and no other Whisper process runs
(`pgrep -af 'voice_eval'`). The measure step loads its own Whisper (about 1.7 GB) next to the voice service's;
never stop the voice service for this, the kiosk uses it:

```bash
OMP_WAIT_POLICY=PASSIVE nice -n 10 choom -n 500 -- \
  .venv/bin/python -I src/tools/eval/voice_eval.py measure --live --blocks T-G --threads 8
.venv/bin/python -I src/tools/eval/voice_eval.py report
```

`measure --live` reads the WAV files from `/dev/shm`, runs Silero VAD and Whisper in RAM, computes the word error
count against `ref`, and writes one line per clip with numbers only (the transcript is dropped before the line is
written). `report` adds the T-G block to `voice.json`. Check before you share anything:

```bash
grep '"block": "T-G"' src/data/eval/voice/eval_test_acoustic.jsonl | grep -c '"text"'    # must print 0
```

## 8. Delete (by Sat 5 Dec, 14:00 at the latest)

```bash
rm -rf /dev/shm/hemy-voice-consented && date
```

Write the time of deletion into `NOTES.md` ("T-G audio deleted at HH:MM"). If a participant withdraws, delete their
clips at once (`rm /dev/shm/hemy-voice-consented/P0x_*.wav`), remove their lines from the manifest, and re-run
`report`; their numbers then leave `voice.json` too.

## 9. What the numbers may be used for

The T-G numbers are the only test of real voices at the real distance and of lobby talk. With a handful of people
they are anecdotes, not rates: report them as "n people, m phrases" with the Wilson interval, per variety only when
a variety has several speakers. They allow the sentence "tested with N team members' voices at the laptop/robot
microphone" — and nothing about children, whispering or dialects nobody recorded.
