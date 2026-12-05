# Hemy's character: what the robot screen needs from you

For the teammates drawing Hemy's on-screen character. Team SPARK, Hack Apertus Basel, Fri 4 Dec 2026, 17:22.

The robot screen (a temi V2: 10.1-inch screen, 1920×1200, old Android 6 browser) shows Hemy's character while it helps a guest. Claude Code is also designing a character (the captain, 17:24: "you can design, and we will implement another one if the one you made is bad"). It lands in `hemy/src/web/shared/character/`, with a preview page. If yours is better, drop your files in the same folder: it replaces ours, with no code changes.

## 1. What to deliver

- **One file per state** (list below), all on the **same square canvas** (1024×1024 master), with a **transparent background**.
  - Keep the character in the same place and at the same size in every state, feet or bottom edge on the same line, so switching states never makes it jump.
  - Leave about 8% empty margin all round.
- **Formats, best first** (the robot's browser is old and its chip is weak):
  1. **SVG**, one per state. Name the layers (`eyes`, `mouth`, `body`, `arm-left`…) so we can animate them with light code (blinking, breathing, looking toward a tap). This is the lightest and sharpest.
  2. **Lottie JSON** (After Effects + Bodymovin, or LottieFiles). Keep shapes simple: no effects, masks, mattes or expressions.
  3. **WebP or PNG frames**, a folder per state, 512×512, 12–24 fps, at most about 48 frames per state.
  4. Video only as a last resort. If you go that way, ask first: transparency is hard on old Android.
- **Size budget:** under 2 MB for everything, ideally under 300 KB per state.

## 2. States and animations

Loops (repeat until the next state):

| State | When it shows | Feeling |
|---|---|---|
| `idle` | nobody at the robot by day | friendly: breathing, blinks, an occasional look around |
| `sleep` | nobody at the robot at night (22:00–07:00) | eyes closed, slow breathing, small z's |
| `listen` | waiting for the guest to tap | attentive, slight head tilt, blinks |
| `talk` | while Hemy's sentence appears | mouth moving |
| `think` | waiting for the AI or the server (0.5–5 s) | eyes up or aside, thinking dots |
| `work` | looking up the booking, reading the passport, making the key card | busy and focused |
| `reassure` | key only until 07:00; hand-over to the night manager | calm, soft smile, hand on chest |
| `sad` | "oh no, you're locked out"; a server error | empathy: tilted brows, small frown (never "denied") |

One-shots (play once, then back to the loop):

| State | When | Feeling |
|---|---|---|
| `wake` | first tap at night | yawn and stretch |
| `greet` | first tap | wave hello |
| `goodbye` | check-out done, or the guest walks away | wave goodbye |
| `nod` | every tap on a button or answer | "got it" |
| `happy` | something went well | smile |
| `celebrate` | key card issued, check-in done | bigger joy, a few simple shapes |
| `point` | the key card comes out | points to the card slot |
| `wink` | "See you at breakfast" | playful |
| `surprised` | woken suddenly | "oh!" |
| `confused` | Hemy didn't understand a typed answer | head tilt, small question mark |

Blinking, breathing and the eyes following the guest's taps run in every state where the eyes are open.

The minimum set is **idle, sleep, listen, talk, think, happy, sad, reassure and greet**. A missing state falls back to a near one: celebrate → happy, wake → greet, goodbye → greet, work → think, sad → reassure, confused → think, anything else → idle.

## 3. Rules (each one matters to the judges)

1. **Same reaction to every answer during the questions.** While Hemy asks the lost-key questions, the character only nods, thinks and listens, the same way for every answer. It must not smile at a right answer or look sad at a wrong one. That would tell an impostor which answers were right. Only the final result changes its mood.
2. **Never suspicious, angry or "access denied".** The guest is locked out at 1 a.m. and stressed. Even a hand-over to a human is kind (`reassure`).
3. **Clearly a robot or AI assistant, not a human.** Hemy introduces itself as the hotel's AI assistant (EU AI Act transparency).
4. **Readable on white (day) and on a very dark background (night).** Avoid thin dark outlines that vanish at night; check both.
5. **No flashing:** at most 3 flashes per second (accessibility), no strobing.
6. **Your own original work.** It ships open source with the submission (Apache-2.0 code, CC-BY-4.0 media). Don't copy or imitate an existing mascot or character.
7. Ask Helbling whether Hemy already has a face or brand we should match.

## 4. How to drop it in

Put the files in `hemy/src/web/shared/character/` and write `character.json` next to them, for example:

```json
{
  "name": "Hemy",
  "format": "svg",
  "canvas": [1024, 1024],
  "states": {
    "idle":     {"src": "idle.svg",     "loop": true},
    "greet":    {"src": "greet.svg",    "loop": false, "then": "listen"},
    "listen":   {"src": "listen.svg",   "loop": true},
    "think":    {"src": "think.svg",    "loop": true},
    "happy":    {"src": "happy.svg",    "loop": false, "then": "idle"},
    "reassure": {"src": "reassure.svg", "loop": true}
  }
}
```

For Lottie use `"format": "lottie"` and `.json` files. For frames use `"format": "frames"`, `"src": ["happy/000.webp", "happy/001.webp", …]` and `"fps": 24`.

To check it, open the preview page the kiosk builder adds at `/static/kiosk/character-preview.html` once the server runs. It shows every state at the three sizes, on day and night backgrounds.
