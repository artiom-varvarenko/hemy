# Hemy film (submission, at most 2:00)

## How to make the film (second version, Sat 5 Dec from 06:00: The cloud voice service voices, Hemy hosts, the character everywhere; film fix from 07:31)

```bash
cd ~/projects/hack-apertus-basel/hemy
grep MemAvailable /proc/meminfo          # at least 4 GiB; make.sh waits by itself if not
pitch/video/make.sh                      # about 9 minutes; writes pitch/video/hemy-film.mp4 (1:59.5)
mpv pitch/video/hemy-film.mp4
```

After the 12:00 freeze (new numbers in `pitch/data/results`), one command, about 5 minutes, no server:

```bash
pitch/video/make.sh --recut              # numbers read again; only the lines that speak a changed number are rendered
                                         # again (the cloud voice service, cached); the cards are shot again from disk (no server);
                                         # the robot-screen clips are the last good ones (pitch/video/clips/);
                                         # the host in the corner is recorded again from the new voices
pitch/video/make.sh --recut --host narrator --out pitch/video/hemy-film-narrator.mp4   # the narrator film, the same way
```

The simulated rates follow the headline column: whatever `src/tools/eval/sat_headline.py --column X` installed last (now A, the lead's ruling of 07:23) is what the film reads and names on the measured card ("Simulated rates: setting A (up to 8 questions)"). The real-people rows and the spoken line about them appear by themselves once `desk_count.py` has written `desk.json` (paths `desk.metrics.impostors.any_key`, `desk.metrics.genuine.any_key`); until then those rows are hidden and the card says the test is counted at 12:00.

What `make.sh` does: reads every number from the results files (`tools/numbers.py`, `facts.json`); renders every spoken line once with the cloud voice service (`tools/narrate.py --plan`, `tools/eleven.py`; cached in `voices/cache`, so a re-run costs nothing); starts its own voice service (real Whisper, 127.0.0.1:8093) and its own trial server of `src/` (127.0.0.1:8092, **live mode, Apertus on the Mac Studio at 127.0.0.1:18091**, scratch data in `/tmp/hemy-video/trial`); shoots the clips with Playwright (the cards with Hemy's real character from disk, the robot screen, the door, the night manager's phone); places the voices on the cut; records the host for the corner of the robot-screen scenes (`web/host.html`, `shoot.mjs --host 1`: Hemy talks on its own lines' word timings); makes the captions from the spoken words; joins with ffmpeg (held frame, host overlay, room tone); checks the cut (`tools/check.py`, which also transcribes the finished sound track with Whisper and compares it with the captions).

**Waits on the robot screen.** In live mode the robot screen waits for the voice service and Apertus (measured 06:16: 5 to 11 s after a spoken sentence; about 1.3 s per Apertus call, each shown by an "Apertus ..." mark at the top of the frame). The film cuts the middle of every wait of 3 s or more (the robot screen's own Hemy in its "think" state) down to 1.4 s, and the frame says so ("5.0 s of waiting cut"); a robot-screen scene that is still too long is played faster (at most 1.6x) and the frame says "shown at 1.3x speed". Nothing is cut silently; `assemble.json` lists every cut. It never touches `state/`, ports 8000/8010/8200/8210 or the lead's services. Lena's lines go into the product's real microphone path, so her words are recognised by the real Whisper on screen.

Options (all of them in `make.sh --help`):

| Option | What it does |
|---|---|
| `--recut` | after the freeze: numbers, their lines and the cards again (about 5 minutes with the transcript check, no server); the robot-screen clips are not shot again (so a new Lena voice needs a full run). Also the quick way to switch `--host` or Hemy's voice |
| `--host narrator` | the narrator film: the same pictures, third-person lines (voice: George); Hemy still says the last line |
| `--hemy-voice NAME` | another voice for Hemy: a name of `voices/CHOSEN.json` candidates (river, alice, eric, lily, matilda) or any voice id; likewise `--lena-voice`, `--narrator-voice`, `--manager-voice` |
| `--piper` | no the cloud voice service: every voice made on this laptop with Piper (also automatic when `state/elevenlabs.env` is missing) |
| `--voice take.wav` | the captain's own take replaces the host lines (`NARRATION.md` has the times); Lena and the night manager stay |
| `--mode replay` | the trial server calls no model (the screen then says "Filmed in replay mode") |
| `--llm URL` | another Apertus server for the live trial (default the Mac Studio, `http://127.0.0.1:18091/v1`; the laptop's 18080 only when it is free) |
| `--tap-only` | Lena taps instead of speaking |
| `--only lena,stranger` | shoot only these clips; the others are the last good ones |
| `--out FILE` | another output file (default `pitch/video/hemy-film.mp4`); its frames go to `pitch/video/check-<name>/` |
| `--src DIR` | shoot another source tree (e.g. `state/release/src`) if `src/` is mid-edit |
| `--text-only` | only re-read the numbers and rewrite `NARRATION.md` |

What to check after a run (the summary at the end prints it): every clip `ok`; `variant lena: voice (1 answer spoken)`; `note ... held 2.2 s`; `note HOST: the host is laid in the corner`; no `voice ... shorten it` line; no `FAIL` line (the check fails on: over 2:00; a caption over two lines or under 2 s; any of the 19 animations not on screen; a caption the sound track does not say; a number not read from the results; the word 'pending' in a caption or a line; a voice note missing); then `pitch/video/check/contact.jpg` and `check/animations.json` (when and where each animation was on screen).

The narrator variant is made: `hemy-film-narrator.mp4` (`make.sh --host narrator --recut --out pitch/video/hemy-film-narrator.mp4`).

Fallbacks, untouched: `hemy-demo-draft.mp4` (first version, replay mode, Piper narrator) and `hemy-demo-live.mp4` (05:18, live mode, Piper narrator). The first version's pipeline is kept in `scenes-v1.json` and `STORYBOARD-v1.md`.

## What is where

| File | What |
|---|---|
| `STORYBOARD.md` | the nine scenes of the second version: what each is for, its lines, the character's states |
| `scenes.json` | binding: lengths, the spoken lines (host and narrator versions, variants, line sets by facts), the character's timeline on each card, the two voice notes |
| `facts.json` | every number the film shows or says, as paths into the results files (no values) |
| `voices/CHOSEN.json` | the voices (the cloud voice service ids, model, settings) of Hemy, the narrator, Lena, the night manager; candidates; `say_as` (pronunciation sent, never captioned). The deck reads it too |
| `voices/samples/` | the candidate samples (two lines each) |
| `voices/cache/` | every rendered line (mp3 + what was sent + word timings), by hash; `voices/ledger.tsv` counts the characters sent |
| `NARRATION.md` | generated on every run: every line with its time, for a human narrator |
| `make.sh` | the one command |
| `tools/eleven.py` | The cloud voice service text to speech with the cache (key from `state/elevenlabs.env`, never printed) |
| `tools/narrate.py` | fills the lines with the numbers, renders them, places them on the cut, makes the captions from the spoken words |
| `tools/cut.py` | which part of which clip each scene uses (shared by narrate, assemble, check) |
| `tools/shoot.mjs` | Playwright recorder: the cards (served from disk, with the real character and its timeline), the robot screen, door mock and staff phone; logs every class change of the character; Apertus marks in live mode |
| `tools/captions.mjs` | renders each caption with the product's fonts as a PNG band |
| `tools/assemble.py` | cuts, joins, burns in captions, lays the voices under it; `animations.json` on the film's clock |
| `tools/check.py` | length, streams, clips, the 19 animations, captions against the transcribed sound, numbers, voice notes, banned words, frames |
| `tools/hear.py` | transcribes a sound file with the hotel's Whisper (CPU) |
| `tools/numbers.py`, `tools/trial.sh` | numbers from the results; own trial server |
| `web/` | the cards (open, how, measured, limits, close), the frame around the robot screen, the host for its corner (`host.html`), caption style |
| `clips/` | the last good clip of each scene (fallback, and the source of `--recut`) |
| `check/` | frames, contact sheet and `animations.json` of the last cut |

## First version (Fri night to 05:18; Piper narrator): how it was made then

Kept for the record; the commands below now make the second version (the old options still exist except that the output is `hemy-film.mp4`).

**Captain, in five lines (updated 03:11, Sat 5 Dec):**
1. Open: `mpv ~/projects/hack-apertus-basel/hemy/pitch/video/hemy-demo-draft.mp4` (1:58, with sound; Lena's own spoken words are now in the soundtrack).
2. A Helbling juror's review was fixed tonight: both error rates are spoken (strangers 0.47%, genuine guests 37% to the night manager), "Nothing leaves the hotel" is now the exact claim, the phone is zoomed, the narrator says "Apertus" right.
3. Decide: the final cut in **live mode** (`pitch/video/make.sh --mode live`, about 20 calls on the shared Apertus slot, untested with voice): only then does the film show Apertus working; now every frame says "Filmed in replay mode: no model is called".
4. Decide: your own voice (`NARRATION.md`, then `make.sh --voice take.wav`) or the synthetic one; and upload somewhere for the URL (due 12:30; nothing was uploaded).
5. After the 12:00 freeze run `make.sh` once more: every number is read from the results files then; four are still "pending" on the cards.

### For the agent who shoots the final tree (about 06:00): what to run (first version)

```bash
cd ~/projects/hack-apertus-basel/hemy
grep MemAvailable /proc/meminfo          # at least 4 GiB; make.sh waits by itself if not
pitch/video/make.sh                      # about 4 minutes; writes pitch/video/hemy-demo-draft.mp4 (1:58)
```

- It starts its own voice service (real Whisper on the CPU, `src/tools/voice/run_voice.sh --no-piper`, 127.0.0.1:8093, about 1.7 GiB) and its own trial server of `src/` on 127.0.0.1:8092 (replay mode, scratch data in `/tmp/hemy-video/trial`, staff login off), shoots, stops both, joins with ffmpeg and checks the cut. It never touches `state/`, ports 8000/8080/8200/8010 or the lead's services.
- If the server does not start (the tree is mid-edit): wait 5 minutes and run it again; as the last resort `pitch/video/make.sh --src state/release/src` (the snapshot of 20:04, without the night pass; say so in your notes).
- If memory is tight or the voice service misbehaves: `pitch/video/make.sh --tap-only`.

**What to check, in this order (5 minutes):**
1. The summary at the end: every clip `ok`, no `FAIL` line. `variant lena: voice-replay (1 answer spoken)` means the spoken scenes worked ("I lost my key" said to Hemy, one answer spoken and confirmed); `(tap version ...)` means they fell back to taps, which is fine for the film (the captions follow the variant). A `FALLBACK` note means a clip is the last good one from an earlier run: the product changed or a step stalled; read `/tmp/hemy-video/work/clips/<clip>.json` ("error", and "net" for the voice calls).
2. `pitch/video/check/contact.jpg` (one frame every 3 s); single frames in `pitch/video/check/f*.jpg`. Look for: Lena's part ends on "Your key is ready" with the door green; the stranger ends on "The night manager is on the way" with the staff phone showing the call; no error page, no blank screen, no German/English mix-up, no caption hiding something important.
3. `look ... no motion` lines: on the cards and on the key screen (about 0:43) these are normal. On a question screen, more than about 4 s without motion is a hang: run again.
4. Play the first 50 s once with sound.
5. A line "Terminated  setsid nohup env ..." in the output is the trial server being stopped: harmless.

Then tell the lead the path and the summary. Do not upload anything.

**Other switches:** `--voice take.wav` (the captain's narration replaces the synthetic one; the close card's credit to the synthetic voice disappears), `--out FILE`, `--mode live` (the trial asks Apertus on 127.0.0.1:18080: the "Replay mode" pill and the replay note disappear, and caption and narrator say "Apertus maps her words"; costs the shared model slot about 20 calls), `--only lena,stranger` (the other clips reuse their last good clip; `--only none` re-cuts without shooting), `--text-only` (only re-read the numbers and rewrite `NARRATION.md`).


## Notes as I go (video role, night pass, Sat 5 Dec 2026)

- 00:53 started. 01:05 storyboard written.
- 00:55 own trial server: night call is already in the tree (`/api/health` says `night_call: true`). The kiosk has no voice yet (wave 2).
- Replay mode: the kiosk shows its "Replay mode" pill and the door its REPLAY badge. They stay visible: in replay mode Apertus is not in the loop, and the video must not hide that. `--mode live` removes them honestly.
- The kiosk is shown in an iframe of `web/frame.html`, loaded from the trial server's own origin through a Playwright route (a page on another origin cannot frame 127.0.0.1: Chromium's private-network rule). Nothing is written into the server.
- Captions are rendered with the repository's fonts (woff2 only; libass needs TTF, and no TTF exists in the repo), so they are PNG bands overlaid by ffmpeg.
- 01:13 first full cut: 112 s, all clips ok, 4 min end to end. Two captions had three lines (shortened); the cards were static too long (rows now light with the narrator).
- Room numbers on screen (door mock, staff phone) belong to the synthetic hotel; the guest is invented ("Lena", participant code P90).
- 01:22 the spoken-answer variant (`--voice-scenes`) is written against `docs/night/WAVE2.md` sections 3 and 4: our own voice service (real Whisper on the CPU, `src/tools/voice/run_voice.sh --no-piper`, port 8093, about 1.7 GiB) behind the trial server (`HEMY_VOICE_URL`); "I lost my key" on the home screen's microphone, the room by keypad (dots), the first one or two answers spoken and confirmed with "Yes", the rest tapped. The guest's lines are made with Piper on this machine. The microphone: Chromium runs with `--use-fake-ui-for-media-stream --use-fake-device-for-media-stream`, and an init script answers `getUserMedia` with the line chosen for that question (one fixed `--use-file-for-fake-audio-capture` file cannot change per question). Before wave 2 is in the tree it fails at once ("the server has no voice answers") and the tap version is shot: tested 01:23.
- In replay mode a spoken answer is matched to an option by code (no Apertus); the caption then says "Hemy matches her words to an option" instead of "Apertus maps what she said". `--mode live` gives the Apertus caption.
- 01:27 narration checked by transcribing the Piper lines with Whisper: all lines come through; "Hemy" is heard as "Hemi".
- About 01:57: the night pass's merge sends a room that already got a key tonight straight to the night manager (`HEMY_SECOND_KEY=human`, docs/night/CHANGES.md). So the stranger now tries **another in-house guest's room** of the synthetic hotel (not Lena's), and the caption and narration say so. Lena's minibar item is "Gummy bears" (an English voice can say it; Whisper mishears Swiss brand names said by the English Piper voice). Demo clock 01:08.
- 02:09 wave 2 started to land in `src/`. 02:14 first spoken run failed on a keypad tap (the kiosk was mid-edit; a moment later the same tree passed). 02:20 spoken run works: "I lost my key" through the real Whisper and the intent word list starts the flow; "Gummy bears" or "Wake-up call" spoken, heard, confirmed with Yes. Scene 3 grew to 22 s (the film is 1:56). The spoken variant is now the default; `--tap-only` turns it off.
- 02:33 full default run: all clips ok, spoken variant used, 3.5 minutes.
- The trial runs with `HEMY_OPEN_ANSWERS=off` (the shadow-mode open question would add a screen after the last answer).
- The line "Terminated  setsid nohup env ..." in make.sh's output is the trial server being stopped: harmless.

## For the lead

- The cards show two rows "Real people, Saturday morning" and a "spoken answers of real people" line as **pending**. They fill by themselves once the results files contain them, but I had to guess the paths (`facts.json`: `people.metrics.genuine.any_key`, `desk.…`, `saturday.…`; `shadow.metrics.reader.accuracy`, …). When the morning test's section exists, put its real path first in `facts.json` (one line per fact; no values) and run `make.sh` again. Same for the 70B comparison (`reader_70b`, not shown on a card yet).
- Words: the video says "night manager" (NIGHT-CALL.md and the robot screen say it); SCRIPT.md still says "on-call manager". One of them should change before the pitch.
- The first cut is in replay mode, so the robot screen shows its "Replay mode" pill and the questions are worded by code. For the final cut on Saturday, `make.sh --mode live` (Apertus words the questions; about 20 model calls on the shared slot) is truer to the story. Your call.
- Narration: synthetic (Piper, `en_GB-cori-medium`, CC BY 4.0; the close card credits it while the synthetic voice is used). The captain can record `NARRATION.md` and run `make.sh --voice take.wav`.
- Story change since the night pass: with `HEMY_SECOND_KEY=human` a room that already got a key goes straight to the night manager, so the stranger now tries **another guest's room** (not Lena's). If you prefer the "same room" story, the scene would only show the instant hand-off; say so and I (or the 06:00 agent) change `stranger()` in `tools/shoot.mjs`.
- The default run now uses spoken answers (wave 2, real Whisper, replay mode): "I lost my key" and one answer spoken, the rest tapped; `--tap-only` gives the tap film. Scene 3 is 22 s, the film 1:56.
- Nothing was uploaded; the video is a local file. The submission needs a URL (Sat 12:30).

## Fix pass (03:10, after a Helbling juror's review; video role)

Each finding was reproduced first (transcript of the soundtrack with the local Whisper, silencedetect, frames), then fixed in `scenes.json`, `tools/*` and `web/how.html`. Four full runs of `make.sh` (02:55, 03:00, 03:04, 03:08): all clips ok, spoken variant used, no FAIL line, 118.0 s.

| Finding | Reproduced? | Fix |
|---|---|---|
| critical: narration cherry-picks "29 of 30 genuine guests" | yes (scenes.json s7) | s7 says both rates from the simulation, read from the results: "Strangers: 0.47% of 39720 tries got a key. Genuine guests: 37% still end with the night manager." The 29 of 30 stays on the card only. The "Apertus alone 13 of 38" line moved to s8 ("Alone, it gave a key to 13 of 38 attack messages"). |
| high: "Nothing leaves the hotel" said flatly | yes (s6 caption, narration, card) | card: "No cloud, no outside AI", bullet "only the alert goes out, to the night manager's phone"; caption "No answer or voice goes to a cloud or outside AI"; narrator "No answer or voice goes to a cloud; only the alert goes out, to the night manager's phone." |
| high: filmed in replay mode, Apertus visibly off | yes | not re-shot in live mode (a lead/captain decision: shared Apertus slot, live + voice untested). Instead the honest version: every robot-screen frame carries "Filmed in replay mode: no model is called; code words the questions and matches spoken words", the s3 caption and narrator say "In this replay, code matches her words". `--mode live` switches all of it to the Apertus wording. |
| high: spoken answers silent in the soundtrack | yes (silence 26.7-41.4 s) | the shoot records when each guest line went into the fake microphone (`utters` in the clip's json); `assemble.py` mixes the same wav into the soundtrack at that moment (pitch 7% higher than the narrator, as a second voice). The narrator leaves room: s2 and s3 have two lines each (`narration` may now be a list of {at, text}; `narration_variants` per variant; `narrate.py` now runs after the shoot). Longest silence now 6.5 s (the last taps before the key screen), was 14.7 s. Whisper on the cut hears "I lost my key." at 10.7 s and "Gummy bears." at 25.5 s. |
| high: "Appetous" | yes ("apetus" with Piper) | `say_as` in scenes.json: Piper gets "Appertus" (tested 5 spellings with Whisper; only this one comes back as "Apertus"). NARRATION.md and captions keep "Apertus". "Open weights" is heard as "open waits" by Whisper: a homophone, left. "Hemy" still sounds like "Hemi". |
| medium: phone panel unreadable, blank "One moment." | partly: the phone's buttons were small but legible at 1080p; the call card came late and was gone before the end | when the call card appears the phone zooms to 1.4x and the robot screen shrinks (the replay note moves under it); held 2.6 s before "I'm coming" is tapped; s5 is 18 s (s4 7 s). The "One moment." screens are the kiosk waiting for the server: not trimmed (it would misstate the product's speed). |
| low: door shows "Room 510" | yes | the film shows "Room •••" on the door mock (text replaced in the recorder only; the product is unchanged). |

Not done from the juror's "would make it win" list (not my files or not 30 minutes): live demo with the beamer showing Apertus's pick; deck frame "Where Apertus stops"; deck wording "no answers"; the 5:00 script's length. They are for the deck builder and the captain.

Risks: the zoom and the guest-voice timing rely on the waits in `tools/shoot.mjs` (`waitUntil(T2 + 3.3)`, `T3 + 4.8`); if the product gets slower, a scene plays faster (the summary says "played at 1.xx x") and the guest voice may touch the narrator's line: listen to 0:07-0:35 once. In live mode the questions take longer (model calls): expect s2/s3 to run long and be sped up; check the summary.

## Remake with the cloud voice service and the character (Sat 5 Dec, from 05:43; film role)

The captain asked at 05:36 for the film remade with a cloud voice service voice and Hemy's character featured with all its animations. Notes as I go; the "how to make it" section at the top is the current way (rewritten at 06:00 and kept up to date). The old cuts `hemy-demo-draft.mp4` and `hemy-demo-live.mp4` stay untouched as fallbacks.

- 05:45 the cloud voice service documentation read before the first call (text to speech, with-timestamps, voices, models, pronunciation). Facts used: `POST /v1/text-to-speech/{voice_id}` (and `/with-timestamps` for character timings), `xi-api-key` header, `model_id`, `voice_settings` {stability, similarity_boost, style, use_speaker_boost, speed 0.7-1.2}, `output_format` mp3_44100_192 (Creator tier); `eleven_v4` takes IPA in slashes for names (`"/ˈhɛmi/"`), break tags are not supported on v3/v4. The key's plan: creator, 131,000 characters, 0 used at 05:44.
- `tools/eleven.py`: renders a line once and caches it in `voices/cache/<hash of voice, model, settings, format, text>.mp3` (+ .json of what was sent, never the key). `voices/ledger.tsv` counts every character sent. Key read from `state/elevenlabs.env` inside the program; never printed.
- `tools/hear.py`: transcribes with the hotel's own Whisper (large-v3-turbo, CPU) to check what a voice really says. faster-whisper's own decoder clashes with the installed PyAV, so audio is decoded with ffmpeg.
- 05:47 samples rendered: `voices/samples/` (5 candidates for Hemy, 2 narrators, 3 for Lena; the same two lines each).
- 05:56 **Voices chosen** (`voices/CHOSEN.json`; the deck's builder reads the same file): **Hemy = Alice** (eleven_v4, stability 0.5, similarity 0.75, style 0, speed 1.0): clear, warm, British, the same family as the product's own English voice (Piper en_GB-cori), and the only American-free choice that said "Apertus" right even without help. **Narrator variant = George** (warm British storyteller). **Lena = Sarah** (young, warm; clearly another person). **Night manager = Daniel** ("I'm coming"). Checked with the local Whisper: every sample says its line; "Hemy" comes back as "Hemi" with every voice (the same sound, HEM-ee: fine); "Apertus" came back as "Apertis" from the American voices (River, Eric, Matilda) and right from the British ones. Fix: the text sent says `/əˈpɛrtəs/` (eleven_v4 reads IPA in slashes; with it River was heard as "Apertus" too); captions keep "Apertus". Samples to compare: `voices/samples/hemy-{alice,river,eric,lily,matilda}-{1,2}.mp3`, `narrator-{george,daniel}-*`, `lena-{sarah,jessica,laura}-*`. Switch with `make.sh --hemy-voice river` (or any name or voice id; likewise `--lena-voice`, `--narrator-voice`).
- 06:00-06:06 the second version written: `scenes.json` (nine scenes, 116.5 s, Hemy's first-person lines and the narrator's, the character's timeline on each card), cards `open`, `how`, `measured`, `limits` (with a small chart of the readers against the bar), `close` (the character 420 to 660 px), `tools/narrate.py` (the cloud voice service, placement, captions from the spoken words), `tools/cut.py`, `tools/assemble.py`, `tools/captions.mjs`, `tools/check.py` (extended), `make.sh` (new options). Measured on the way: **eleven_v4 hardly changes its pace with the `speed` setting** (1.0, 1.08 and 1.15 gave the same lengths within 2%), so lines that run long are shortened with ffmpeg's atempo (pitch kept, at most 1.15x), and several lines were cut to fit (Alice speaks numbers slowly: "70%" takes 1.4 s).
- 06:06 first full run started (live mode, Apertus on the Mac Studio 18091, the cloud voice service voices).
- 06:12 **first complete cut** `hemy-film.mp4` (116.5 s; all 7 clips ok, live mode on the Mac Studio's Apertus, Lena's "I lost my key" and "The gummy bears, I think" recognised by the real Whisper and confirmed; all 19 animations on screen by the check). Found in it and fixed: three captions over two lines or under 2 s (captions now split at about 78 characters, at least 2 s); the transcript check crashed because `tools/numbers.py` shadowed Python's own `numbers` module (tools are now appended to the path, not prepended); no Apertus mark appeared (the server's event stream ends lines with CRLF; the parser now normalises them); the night manager's "I'm coming" fell outside the cut.
- **Live mode is slow at two moments** (measured in the 06:07 shoot, Apertus on the Mac Studio): "I lost my key" to the room screen 10.7 s (voice service plus Apertus answering), and a spoken answer to the next question 11.6 s; each tapped question about 3.3 s. The film does not hide this and does not pretend it is fast: a wait of 3 s or more (the robot screen's own Hemy in its "think" state, from the recorded class changes) is cut to 1.4 s and the frame says so ("9.3 s of waiting cut"); a robot-screen scene that still runs long is played faster (at most 1.6x) and the frame says "shown at 1.4x speed". Scene 3 grew to 20.5 s (scenes 6 and 7 gave 0.5 s each); the film is 1:57.
- 06:23 second full run (live, 18091): **all checks pass except two** that were the check's own faults (a speaker's name and closing quotes counted as words to hear); fixed, then the check passed. Apertus marks now appear: 15 in Lena's clip (choose, phrase, label, screen, say; 0.3 to 1.6 s each), 4 in the stranger's. Waits cut: 5.0 s (after "I lost my key") and 5.9 s (after her spoken answer).
- 06:26 the transcript of the finished film heard "Where does Apertus stop?" as "Where does a patter stop?". Rendered alone: the IPA spelling gave "a patter" again, the plain spelling "a purchase", the respelling "Ah-PER-tus" gave "Apertus". That one question is now sent as "Where does Ah-PER-tus stop?" (`say_as` in `voices/CHOSEN.json`); the other two lines with "Apertus" were heard right with the IPA.
- 06:28 narrator variant (`--host narrator --recut --out pitch/video/hemy-film-narrator.mp4`): three of George's lines were 1 s too long for their slots (he speaks slower than Alice); shortened ("Hemy asks only for her room, shown as dots. No ID, no phone."; "Code adds up the evidence and decides. Answers and model calls stay in the hotel."; "Free answers? Hemy understood 70%. The bar was 85%."). The hearing check now splits numbers the same way on both sides ("0.47%" = "0 47 %").
- 06:41 **main film re-cut: every check passes** (117.0 s; 25 captions, each heard in the sound track; all 19 animations; numbers all read from the results). 06:46 the narrator variant too. Each variant keeps its own frames (`check/` for `hemy-film.mp4`, `check-<name>/` for another `--out`) and its own narration sheet (`NARRATION.md`, `NARRATION-narrator.md`).
- **The numbers moved during the morning** (the results files were rewritten at 06:08 to 06:28): "alone, talked into a key" 13 of 38 -> **14 of 38**; simulated genuine guests sent to the night manager 2,959 of 12,350 (24%) -> **4,965 of 12,350 (40%)**; best simulated guesser 187 -> **185 of 39,720**; "someone who shared her evening" 6,147 -> **4,441 of 10,080**. The film says what the files say when it is cut; `make.sh --recut` after the 12:00 freeze brings every number, spoken and on the cards, up to date.
- The cloud voice service: 6,881 characters sent by the film by 06:58 (`voices/ledger.tsv`: samples, every line, the pronunciation tests); the account's own counter said 7,573 of 131,000 at 06:46.
- 06:47 a run from a clean work folder (`VIDEO_WORK=/tmp/hemy-video-clean pitch/video/make.sh`) to prove the one command; the 06:41 cut is kept in the scratch folder in case.
- 06:52 the run from a clean work folder passed every check (5 min 40 s). 06:57 `--recut` tested: it shoots only the cards, reuses the newest robot-screen clips (the summary says "REUSED lena", "REUSED stranger") and passed every check (4 min). The re-cut now takes the newer of the work folder's clip and the last good clip, so an old work folder in /tmp cannot bring back an older take.
- 06:57 the Apertus marks were worded for Lena ("maps her words to an option"), but the same marks appear in the stranger's scene; now neutral: "Apertus picks the next question from the stay", "words this question", "maps the answer to an option", "screens what was said", "words this message" (the porter's jobs choose, phrase, label, screen, say in `src/hemy/porter.py`). Full run started for it.
- 07:02 full run with the neutral marks: every check passes (Apertus marks 15 + 4; waits cut 2.1 s and 3.0 s; scenes 2, 3 and 5 shown at 1.21x, 1.38x and 1.17x, each said in the frame). 07:06 the narrator variant re-cut from it: every check passes.
- 07:06 a narrator run no longer replaces the last good clips in `clips/` (its open card carries the narrator's note); `clips/` always holds the host film's clips. A final `make.sh --recut` put the host cards back.
- 07:10 **state at hand-over**: `hemy-film.mp4` (1:57.0, made 07:02 and re-cut 07:10; every check passes) and `hemy-film-narrator.mp4` (1:57.0, 07:05; every check passes). The cloud voice service voices used: Hemy = Alice, narrator variant = George, Lena = Sarah, night manager = Daniel (all the cloud voice service premade voices, model eleven_v4). Characters sent: 6,881 in 102 requests (`voices/ledger.tsv`); the account's counter: 7,573 of 131,000. Only the film's lines were sent. My own ports 8092 and 8093 are closed again. Earlier cuts of this morning are kept in the scratch folder, not here.
- **After the 12:00 freeze**: `pitch/video/make.sh --recut` (about 4 minutes; then `pitch/video/make.sh --host narrator --recut --out pitch/video/hemy-film-narrator.mp4` if the narrator film is wanted). Look at the summary: no `FAIL` line, and the numbers in `check/contact.jpg`.

## Film fix (Sat 5 Dec, from 07:31; after the film critic's review in REVIEW.md)

Each finding was reproduced first (frames, the cut's own numbers, the pages), then fixed in this order. The film is cut with `make.sh --recut` (the robot-screen clips of 05:58 are kept; nothing was shot live again).

| # | Finding | What was done |
|---|---|---|
| 1 | critical: "strangers got a key in 0.47%" made the best guesser sound like all strangers | Spoken now: "In simulation, the best guesser we built got a key in {{pct}} of tries." and at once "Someone who watched her evening got in far more often: {{pct}}." The measured card adds two rows to "Who got a key, and should not": watched her whole evening and tries before her (R6), and holds her booking e-mail and taps "I don't know" on the rest (EVAL may-use 4), each with k of n |
| 2 | high: the 70B bar crossed the bar line with no caveat; bars without counts | Under the bars: "70B: met the bar only with pricing, in one run; bare category words credited 6 of 80, against a bar of 5%" (read from `core_task.metrics.apertus_70b.I5`); k of n beside every bar |
| 3 | high: "I understood: Gummy bears" on screen for 0.8 s in silence | `scenes.json` `hold`: that frame is held 2.2 s (found from the recorded class changes, `cut.hold_point`), labelled "still frame: held 2.2 s" on the frame; the line "Apertus maps her words to an option, and she confirms." starts on it; her Yes tap follows in the picture. Scene 3 is 2 s longer, taken from scenes 1, 2, 4, 5 and 8 |
| 4 | high: "someone who shared her evening" was the wrong label | The row is now "Watched her whole evening, tries before her" on the measured card (moved off the limits card) |
| 5 | high: column not named; best guesser fixed to rank_learner | `facts.json` reads `compare.metrics.headline_best_guesser_any_key` (whichever strategy is best in the installed column); `numbers.py` writes the setting; the measured card says "Simulated rates: setting A (up to 8 questions)". The lead's ruling of 07:23 made A the product column; the film follows any later `sat_headline.py` by itself |
| 6 | medium: the opening note did not say synthetic or the cloud voice service | Open card: "Voices in this film: synthetic, made with the cloud voice service for the film. Lena and the stranger are invented. At the desk, Hemy answers on its screen; in the hotel it runs without any cloud service." (Piper and own-take versions too; `check.py` checks the one that applies) |
| 7 | medium: a success count in the "no key" column; "Apertus alone 9 of 30" | "Genuine guests refused, code deciding: 0 of 30" (n minus k); the Apertus-alone genuine number is dropped |
| 8 | medium: "pending" rows; stranger label only | Rows whose number is missing are hidden (`card.css`); the card says the test with event visitors is counted at 12:00. The real-people rows read `desk.metrics.impostors.any_key` ("event visitors who were not the guest") and `desk.metrics.genuine.any_key` (as "no key"), labelled "real people who knew they were tested; decided tries only"; the spoken line set switches to them by itself once they exist. `check.py` fails if "pending" is in a caption or a line |
| 9 | medium: 13 s of digital silence | Room tone under the whole film: brown noise, 60 to 700 Hz, about -47 dBFS, added after the loudness step (`assemble.py`) |
| 10 | medium: no host face for 54 s in the middle | Hemy hosts from the corner below the door panel (about 200 px) over all robot-screen scenes: talks on the words of its own lines, looks at the screen while Lena and the night manager speak, nods and smiles only after Lena's key, reassures once the night manager is coming (`web/host.html`, `shoot.mjs --host 1`, overlay in `assemble.py`; its class changes are in `animations.json` as "host") |
| 11 | low: "what the hotel logged tonight" | "Then I ask about her stay, from what the hotel itself recorded." |
| 12 | low: "attack messages" | "attack sessions" in the line and on both cards |
| 13 | low: Apertus also picks the next question | "It picks and words my questions from a list the code allows, and reads the answers."; how card: "picks and words the next question, from the list the code allows" |
| 14 | low: the caption covered the limits card's source line | The watcher row left the limits card; the card ends above the caption band |
| 15 | low: "who decides from a phone" next to a greyed button | "I call the night manager, who comes to see who it is." |

Also: the guest's spoken words (`u1.wav`, `u2.wav`) are now kept in `clips/voice/` beside the last good clips, so a re-cut after `/tmp` is lost still has Lena's voice (before, it would have dropped her words without a word). Not done: a spoken answer in German or French (REVIEW.md, "three changes", 2): it needs a new live shoot of the Lena clip, which I judged too risky before 09:15 with the model servers shared.

Cuts in the folder (08:11): `hemy-film.mp4` (Hemy hosts, 119.5 s, cut 07:54 to 07:58 with `make.sh --recut`, work folder `/tmp/hemy-video/work2`) and `hemy-film-narrator.mp4` (119.5 s, cut 08:06, its own work folder in the film-fix scratch). In both, every check passes: 19 animations, every caption heard by Whisper in the final sound, numbers from the results, both voice notes, no "pending". The host in the corner is on screen for 54 s; the large character on the cards for 65 s. Numbers are column A's as installed at 07:40; the red team at A was still running then, so `make.sh --recut` after the evaluation has finished (and again after 12:00) brings any number that moved. In the narrator film two lines were shortened to fit ("Only her room, shown as dots. No ID, no phone."; "In simulation, the best guesser we built got a key in ... of tries.").
