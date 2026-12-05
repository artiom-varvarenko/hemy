# Hemy, concept "keytag": the spirit of the hotel key tag

Fri 4 Dec 2026, 18:02. Character concept for team SPARK (Hack Apertus Basel, Helbling challenge). It follows the svg-rig format of `docs/CONTRACT.md` §11 and the colours of `design/DECISION.md` §3.2 and §12.

## The idea in one line

Hemy is a classic grand-hotel key tag that came alive: a white enamel fob with a brass rim, a brass key ring on top, and a little brass key hanging from it. Its face is a black screen with two glowing pill eyes. The guest lost a key; the key tag's spirit gets them a new one.

- **Product story.** Lost key, new key. The fob is the object behind the whole lost-key flow, and the old heavy fob is a Basel and Swiss hotel tradition.
- **Clearly an AI assistant, not a human.**
  - The face is a screen.
  - The key ring is also Hemy's status light: it lights up while Hemy listens, pulses while it talks, and runs a spinner while it thinks or works.
  - Hemy has floating mitten hands and no body parts that look human.
- **On the kiosk.** It stands on Swiss red by day as a white fob with a brass rim, the colours of the Swiss flag plus brass. At night it turns cream on dark red, with dimmer eyes.

## Personality

A calm, kind night porter who is a little proud of its brass.
- It floats a few pixels above the floor and breathes slowly.
- It keeps still and attentive when the guest speaks.
- It hops when something goes well, and the key on its ring jingles.
- It is never suspicious and never angry.
- `sad` is empathy ("oh no, you're locked out"), and `reassure` is a hand on its chest with a soft smile.

## How each state reads

Every eyes-open state also blinks at irregular moments (four blinks in 7.7 s, one of them double), breathes (a 4.2 s float with the shadow shrinking) and follows `lookAt`.

| State | Kind | What you see |
|---|---|---|
| `idle` | loop | Pill eyes and a small smile. It floats and breathes, the key sways, and it looks left and then up-right about every 12 s. |
| `sleep` | loop | Closed eyes (two arcs), a small relaxed mouth and three z's drifting up-right. It sinks a little, breathes slowly (6.4 s), tucks its hands in, and the ring light is off. |
| `listen` | loop | Head tilt of −4°, eyes 7% bigger and both hands a little raised. The ring light is on and steady. Almost still: a 5 px float. |
| `talk` | loop | The mouth opens and closes at an uneven rhythm (1.15 s cycle). One hand makes a small explaining gesture and the ring light pulses. |
| `think` | loop | Eyes up and to the side, one brow up, and a short "hmm" mouth off to one side. One hand is at the side of its head. Three dots rise to the upper right and a light runs round the ring (2.4 s per turn). |
| `work` | loop | Eyes narrowed, looking down and reading left to right. Hands typing in quick turns. The ring spinner runs fast (1.1 s per turn). |
| `reassure` | loop | Soft eyes (scaleY 0.86, never below 0.8, as DECISION.md asks), gently raised inner brows, a wide soft smile and a light blush. A hand on its chest, slow breathing and a slow pulse of the ring light. |
| `sad` | loop | Brows tilted up in the middle, a small frown, eyes a bit smaller and lower, and a slight droop. Hands low and the key still. Empathy, never "denied". |
| `wake` | one-shot, 2400 ms | Eyes closed, then a big yawn and a stretch with both hands up. Eyes half open, one blink, then wide open. A small shake, and the ring light comes on. |
| `greet` | one-shot, 1600 ms | A small hop. The right hand rises beside the head and waves three times. Happy arc eyes, an open smile, blush and a key jingle. |
| `goodbye` | one-shot, 1900 ms | A slower wave at shoulder height and a small bow. Happy eyes and a soft smile. |
| `nod` | one-shot, 450 ms | One dip and back. It is identical for every answer. |
| `happy` | one-shot, 1200 ms | Smile pop: squash, a hop with stretch, then land. Happy eyes, an open smile with blush, hands up, the key jingles and a brass sparkle. |
| `celebrate` | one-shot, 2200 ms | Two big hops with both hands up. Eight shapes burst out (brass and white diamonds, dots and sparkles). The ring glows. |
| `point` | one-shot, 1800 ms | The left hand becomes a ☞ and points down and to the left, poking twice. The eyes look there and the body leans that way. That is where the card slot is in the keycard layout: Hemy sits at the top-right of the field and the card rises at the field's foot. |
| `wink` | one-shot, 900 ms | The right eye becomes an arc, with a lopsided smile, one blush, a small tilt and a sparkle. |
| `surprised` | one-shot, 1000 ms | A quick jump, eyes 20% bigger, brows up and a round "o" mouth. Three surprise lines appear and the ring flashes once. |
| `confused` | one-shot, 1800 ms | Head tilt of 7°, one brow up and one squinting eye, and a wavy mouth. A question mark pops up and wobbles while the hand scratches the head. |

Overlays:
- `hm-speaking` swaps the mouth for the talking mouth over any state. The brows and eyes keep their mood, so sad plus speaking still looks sad.
- `hm-night` switches every colour to its night value.

The privacy rule holds:
- During the questions the kiosk uses only `nod`, `think`, `talk` and `listen`, and none of them depends on the answer.
- Hemy never looks toward the tapped option on its own. `point` only looks at the card slot.

## Rig, for the adapter (CONTRACT §11)

- **File.** One file, `hemy.svg`: viewBox `0 0 1024 1024`, transparent background, 36 KB (7 KB gzipped), no scripts.
  - Animations are CSS only: keyframes and transitions on `transform` and `opacity`. There is no SMIL, no filters, no masks and no blur.
  - `@media (prefers-reduced-motion: reduce)` stops every animation and transition. The faces still change between states, and the z's, dots, `?` and sparkles appear in fixed positions.
- **Root classes.** Exactly one `hm-state-LOOP`. A one-shot adds `hm-play-ONESHOT` for `oneshot_ms`, then the adapter removes it. Also `hm-speaking` and `hm-night`.
  - The rig styles only these classes. The adapter may overwrite the whole `class` attribute.
  - One-shot rules are written `svg.hm-play-x …`, so they outrank state rules. The speaking rules come last, so a moving mouth wins over a one-shot's mouth.
- **Named parts (classes).**
  - `hm-body`, `hm-face`, `hm-eyes`, `hm-eye-l`, `hm-eye-r`, `hm-pupils`, `hm-mouth`, `hm-brows`, `hm-arm-l`, `hm-arm-r`, `hm-shadow`.
  - `hm-accessory` is the brass ring and key.
  - `-l` and `-r` mean the viewer's left and right.
- **lookAt.** Set `pupils.style.transform = translate(x*24px, y*20px)` on `.hm-pupils`, for x and y in −1..1.
  - The rig never sets `transform` on `.hm-pupils`. It only declares a 340 ms transition, so the adapter owns it.
  - Idle look-around runs on a separate wrapper (`.hm-look`), and the two add up.
- **Ids.** Only two gradients, `hm-g-shade` and `hm-g-gloss`. They use fixed colours (transparent black and white overlays), so several copies of the SVG on one page render correctly even with duplicate ids. `preview.html` still makes the ids unique.
- **wake.** It is written to play over `sleep`, because its keyframes control the eyes and the mouth.
  - When it ends, play `greet` or set the next loop at once. Otherwise the `sleep` loop is still underneath, and the eyes would close again.
  - `preview.html` switches the loop to `idle` when wake starts (the next loop at once), then chains `greet` and `listen`.
- **Layering.** One SVG repaint per frame. About 8 nodes animate in idle and up to about 20 in celebrate.
  - Every loop lives on an inner wrapper and every pose on an outer one. A state change is therefore a 0.5 s transition, never a jump.
  - The float is 12 px at most, so the baseline is stable: the shadow stays at y = 942.
- **`character.json`.** A ready file is in this folder, with states, oneshots, `oneshot_ms`, `then` and fallbacks. Copy it with `hemy.svg` into `src/web/shared/character/` if this concept is picked.

## Colour variables

The page sets them; the values below are the fallbacks used when it doesn't. Night uses `--hemy-X-night` first, then `--hemy-X`, then the night fallback. The kiosk switches `--hemy-body`, `--hemy-ink` and `--hemy-accent` itself (DECISION.md §3.2), which works as is.

| Variable | Used for | Day fallback | Night fallback |
|---|---|---|---|
| `--hemy-body` | fob enamel, hands; also the eyes and effects unless set separately | `#FFFFFF` | `#E6D8CE` |
| `--hemy-ink` | the face screen | `#151313` | `#0C0A0A` |
| `--hemy-eye` | eyes, brows, mouth, ring light | `--hemy-body` | `--hemy-body` |
| `--hemy-brass` | rim, ring, key, eyelet, sparkles | `#D2A145` | `#A98443` |
| `--hemy-cheek` | blush and tongue (on the black screen only) | `#FF8E7A` | `#D9786B` |
| `--hemy-fx` | z's, think dots, `?`, surprise lines, burst | `--hemy-body` (white on red) | `--hemy-body` |
| `--hemy-shadow`, `--hemy-shadow-opacity` | contact shadow | `#000`, .18 | warm glow `#FFE6C2`, .08 |

- **Why the effects are not `--hemy-accent`.** By day the kiosk's accent is black, and black thinking dots looked heavy and gloomy on red in round 1. White effects on red read better. A page on a white ground should set `--hemy-fx: #151313`, as `preview.html` does.
- **Red and orange in the art.** The only ones are the blush and the tongue, and both sit on the black screen (DECISION.md §12: "keep red and orange out of the art, or expose them"). They are exposed as `--hemy-cheek`.
- **Contrast.**
  - The white fob on `#DA291C` is 4.9:1. On a white ground, the brass rim gives the silhouette its edge, so no thin dark outline is needed.
  - At night the cream fob on `#4A0F0C` is 11.0:1, and the eyes dim to cream.
  - The brass rim is 2.1:1 on red and 2.4:1 on white. It is trim, not the edge the silhouette depends on.

## Why it is original

- **The silhouette is an object, not a creature type.** A pear-shaped fob with an eyelet, a ring through it and a skeleton key hanging off the ring. I know no mascot built on a hotel key tag.
- **It avoids the named look-alikes.**
  - EVE: an egg, a glossy white head, blue horizontal eyes and no trim. Hemy has a neck, a ring, a key, a brass rim and vertical pill eyes on a rounded-rectangle screen.
  - Baymax: dot eyes joined by a line.
  - Clippy: a wire.
  - BB-8: a ball.
  - WALL-E: binocular eyes.
  - Pepper: a humanoid.
  - temi: I did not have temi's default face to compare against. Check it before the pitch.
  - Duolingo: an owl.
  - The Android robot: green, with antennae.
- **It keeps the team's language.** The pill eyes continue the earlier "character" and "keycard" directions, where they are Hemy's mark on the key card. The fob gives them a body.
- **No text and no emoji.** The z's and the `?` are drawn paths.

## Risks and open points

- **Point direction is fixed** down and to the left. If the card slot moves to Hemy's right, mirror the pointer keyframes, or flip the whole SVG with `scaleX(-1)` for that moment.
- **White fob plus black screen** is the family of EVE and most kiosk robots. The ring, key, brass rim and pear shape carry the difference. If a judge still says "EVE", make brass the body colour (`--hemy-body: #D2A145`): every shape reads in brass too, but the white face-plate contrast drops.
- **`work` is the quietest state** in a still frame, because its motion carries it: reading eyes, typing hands and the fast spinner. A small key-card prop between the hands would make it clearer. Not built.
- **Hand shape changes.** The pointer swaps in by opacity during `point` (a 0.25 s cross-fade), so for a moment both hands show faintly.
- **Not tested on a temi or a real Chrome 106.**
  - Tested in Playwright's Chromium 1.65 only.
  - The CSS is limited to Chrome 106 features: custom properties, `var()` in keyframes, `transform-box`, attribute selectors.
  - There is no nesting, no `color-mix`, no `oklch` and no individual `translate`/`rotate` properties.
- **Repaint cost.** Animated SVG children repaint the SVG; they are not composited layers. The rig keeps few animated nodes. Check the frame rate on the device at hero size (358 px).

## Files

- `hemy.svg`: the rig.
- `character.json`: the manifest for the adapter.
- `preview.html`: it fetches `hemy.svg` and inlines it with unique ids. Serve the folder with `python3 -m http.server 8013 --directory .` and open `http://127.0.0.1:8013/preview.html`.
  - Stage: a big Hemy with buttons for every loop, one-shot, chain, speaking and night. The pointer drives `lookAt`.
  - `?view=grid&ground=white|dark|red|nightred`: every state at 520, 320 and 160 px.
  - `?view=sheet&ground=…&size=280`: a contact sheet.
  - `?view=one&state=…&ground=…&size=900`: one state alone.
  - `?view=strip&from=listen&to=greet&times=0,300,900`: the same change at three moments.
  - `&freeze=1`: holds each state at a representative moment (loops at 1000 ms, one-shots at their peak).
- `shot.mjs`: run `node shot.mjs all` with the server on port 8013. It writes everything in `shots/` and reports page errors (none).
- `shots/`:
  - `contact-{white,red,dark,nightred}.png`: all 18 states at 280 px.
  - `contact-160-{red,nightred}.png`: all states at companion size.
  - `large-STATE.png`: each state at 1000 px on red. `large-{idle,sleep,reassure,listen}-night.png` are on night red, plus `large-idle-white.png` and `large-idle-dark.png`.
  - `motion-{greet,talk,think,sleep,sad,happy,wake,celebrate}.png`: frames at 0, 300 and 900 ms after the change.
  - `grid-{white,dark,red,nightred}-1920x1200.png` and `-full.png`: the full grids.
  - `stage-red.png`, `stage-nightred-sleep.png`: the stage view.
  - `reduced-motion-red.png`: every state with `prefers-reduced-motion: reduce`.
