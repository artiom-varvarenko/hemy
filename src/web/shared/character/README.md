# Hemy's character

Hemy is the spirit of the hotel key tag: a white enamel fob with a brass rim, a brass ring through its eyelet with a little brass key threaded on it, and a black screen face with two pill eyes. The guest lost a key; the key tag gets them a new one. It is clearly a machine (a screen face and a status light in its ring), never a person.

The drawing is flat with one light from the top left: a soft shade crescent on the enamel, the rim a little darker on the shaded side, and a glare arc on the screen. No gradients, so it stays crisp at 160 px and needs no ids.

This folder is the character slot of the robot screen (`docs/CONTRACT.md` section 11). The kiosk loads it through `src/web/shared/character.js` (the adapter, owned by the kiosk builder). Nothing outside this folder needs to change to recolour Hemy or to replace it.

| File | What it is |
|---|---|
| `hemy.svg` | The rig: one SVG, viewBox `0 0 1024 1024`, transparent, every animation in its own `<style>` (about 53 KB, 11 KB gzipped, 120 drawing elements, no ids, no scripts). |
| `character.json` | The manifest the adapter reads: format, states, one-shots, durations, chains, fallbacks, colours. |
| `preview.html` | A standalone preview: every state, the story, three sizes, contact sheet, transition strips. |
| `README.md` | This file. |

## See it

- Backend: `http://127.0.0.1:8080/static/shared/character/preview.html` (the kiosk's own check page is `/static/kiosk/character-preview.html`).
- Any static server works too, because the preview loads its files relative to itself. For example `python3 -m http.server 8015 --directory src/web/shared/character`, then open `http://127.0.0.1:8015/preview.html`.
- Views (`?view=`):
  - `stage` (default): one Hemy with a button for every loop and one-shot, Talk, Night, Reduced motion, the three placements, four grounds, and **Play the story** (the night lost-key sequence: sleep, tap, wake, greet, listen, nod, think, listen, sad, listen, nod, think, work, celebrate, point, happy, goodbye, idle). Tap the stage: a sleeping Hemy wakes, an awake one nods. The eyes follow the pointer.
  - `sheet`: every state at once, frozen at its key moment. `&ground=day|night|white|black|both`, `&size=240`, `&freeze=0` to keep it live.
  - `grid`: every state at the kiosk sizes (hero 520 px, outcome 360 px, companion 180 px). `&states=idle,sad`.
  - `strip`: one change at several moments, e.g. `?view=strip&from=listen&to=celebrate@listen&times=0,300,900`.
  - Tokens: `listen` is a loop, `greet@sleep` a one-shot over a loop, `+speak` adds the talking mouth. `&reduced=1` shows the reduced-motion stills.

## How the rig works

The adapter inlines `hemy.svg` and only changes classes on the root `<svg>`. The file ships with no state class.

| Root class | Meaning |
|---|---|
| `hm-state-<loop>` | Exactly one loop: `idle sleep listen talk think work reassure sad`. Poses blend with 320 ms transitions (640 ms into sleep, reassure and sad). |
| `hm-play-<one-shot>` | Added on top of the loop for `oneshot_ms`, then removed: `wake greet goodbye nod happy celebrate point wink surprised confused`, plus `point-right` (the mirror of point). Every one-shot overrides sleep while it plays (no z's, no tilt, eyes open). One plays at a time; only `nod` may overlap another, on its own wrapper, and the other one keeps the lids and the shadow. |
| `hm-speaking` | The talking mouth and the ring-light pulse over any state; eyes, brows and blush keep their state's mood (sad + speaking still looks sad). |
| `hm-night` | Night colours (below). Motion is unchanged; sleeping is the `sleep` state. |
| `hm-place-hero`, `hm-place-outcome`, `hm-place-companion` | Set by the adapter. Companion stops the sub-pixel sways and draws mouth, brows and z's 1.25x thicker. |
| `hm-lite` | Optional, for a slow robot: no breathing, no sleep, arm or key sways, no idle key jingle, thicker face lines, at any size. One-shots still play. Nothing sets it yet: add it to the root `<svg>` (one line in the kiosk or the adapter) if the robot drops frames. |
| `hm-reduced` | Same as `prefers-reduced-motion: reduce`: nothing moves; every loop holds a readable still and every one-shot shows its peak for its duration. |

**Named parts** (classes, as the contract asks): `hm-body`, `hm-face`, `hm-eyes`, `hm-eye-l`, `hm-eye-r`, `hm-pupils`, `hm-mouth`, `hm-brows`, `hm-arm-l`, `hm-arm-r`, `hm-accessory` (ring and key), `hm-shadow`. `-l` and `-r` are the viewer's left and right.

**Layers.** Poses sit on outer wrappers and loops on inner ones, so a state change is a blend, never a jump:
`.hm-rig` (state pose, sleep tilt) > `.hm-float` (breathing) > `.hm-nodder` (the nod, so it can overlap any one-shot) > `.hm-act` (one-shot motion); arms `.hm-arm-x` > `-loop` > `-shot`; eyes `.hm-eyes` (state gaze) > `.hm-look` (idle look-around) > `.hm-pupils` (the adapter's `lookAt`) > three blink wrappers > `.hm-eye-l/-r` (pill, sliding lid, happy arc, closed arc).

**Pivots.** Every part that turns holds an invisible `.hm-box` square centred on its pivot (the ring where it passes the eyelet, the key's bow, the wrists), so `transform-origin: 50% 50%` with `transform-box: fill-box` turns it in the right place at any size. Keep the boxes when you edit a part. The four whole-body wrappers (`.hm-rig`, `.hm-float`, `.hm-nodder`, `.hm-act`) use `transform-box: view-box`, the 1024 canvas, so their pivots never move with the arms' poses: the base of the fob (512, 876), and for the float the hook point of the ring (512, 212).

**Timing (the adapter, `../character.js`).** One-shots play for `oneshot_ms`, then the `then` chain follows (`wake` > `greet` > `listen`). A new one-shot ends the one playing, except `nod`, which may overlap. A nod that is still playing is not restarted, because keypad taps come faster than 450 ms. A loop asked for while a chain is about to end in it does not cut the chain: at night the home screen asks for `listen` while `wake` and `greet` still play. A cut animation eases over 180 ms instead of jumping.

**lookAt.** The adapter translates `.hm-pupils` by `look_range` (22 units) times x and y in -1..1. The rig never animates `.hm-pupils`.

**Micro-motion** in every eyes-open state: breathing (4.2 s), blinks at irregular moments from three loops of 5.3 s, 13.7 s (a double blink) and 11.3 s, the key swaying on its ring, and in idle only a slow look around (12 s) and, every 9.4 s, a short jingle of the key. Asleep, the ring light glows faintly and fades every 5.2 s, like a standby light. Eye-shape changes (pills to happy arcs and back) happen inside a quick blink, so two eye shapes never show at once.

**Only `transform` and `opacity` animate**, `transform-box: fill-box` for every part (`view-box` for the four whole-body wrappers), no filters, masks, clip paths or SMIL, nothing flashes (the ring light changes at most once a second). Chrome 106-safe CSS: no nesting, `color-mix` or `oklch`.

### The animation set

| State | Kind | When the kiosk uses it | What you see |
|---|---|---|---|
| `idle` | loop | attract by day | small smile, breathing, blinks, an occasional look around, now and then the key jingles |
| `sleep` | loop | attract at night | tilted on its ring like a tag on a hook, closed eyes, slow breath, three z's, the ring light a faint standby glow |
| `listen` | loop | waiting for the guest; every question | leans in, slight tilt, mittens clasped like a porter waiting, eyes a little bigger, ring light on |
| `talk` | loop | Hemy's sentence appears | mouth moving, one mitten explaining, ring light pulsing |
| `think` | loop | waiting for the server or Apertus; after every lost-key answer | both brows up evenly, eyes up, three typing dots, a light running round the ring |
| `work` | loop | looking up the booking, reading the passport, making the key card | holds the black key card (red corner mark, like the card on the screen) in both mittens, eyes down on it, scanning it, fast ring spinner |
| `reassure` | loop | LIMITED, hand-over to the night manager | soft lids, wide soft smile, blush, a mitten on its chest, the ring light breathing |
| `sad` | loop | "Oh no, you're locked out"; a server error | tilted inner brows, soft lids, a small shallow frown; empathy, never "denied" |
| `wake` | 1600 ms | first tap at night (then greet, then listen) | the tilt rights itself, eyes open, a yawn and a stretch, ring light on |
| `greet` | 1600 ms | first tap | a small hop; the mitten rises beside the face and waves three times; happy eyes |
| `goodbye` | 1900 ms | check-out done, guest leaves | two slow waves at shoulder height, a bow, the ring tips like a cap |
| `nod` | 450 ms | every tap on an option | one dip, the same for every answer; it may overlap any other one-shot |
| `happy` | 1200 ms | a step went well | squash, hop, happy eyes, open smile, a sparkle |
| `celebrate` | 2200 ms | key card ready (the kiosk then plays `point`, so no chain follows) | two hops, both mittens up, a few brass shapes, then the new card held up |
| `point` | 1800 ms | "your key card comes out here" | leans and points down-left with a mitten finger, eyes on the slot |
| `point-right` | 1800 ms | the same, if the slot is to Hemy's right | the mirror of point |
| `wink` | 900 ms | "See you at breakfast" | one eye closes into an arc, a sparkle |
| `surprised` | 1000 ms | something unexpected and pleasant | a quick jump, bigger eyes, brows up, a round "o" |
| `confused` | 1800 ms | a typed answer it could not read | head tilt, one brow up, wavy mouth, a question mark, a scratch |

**Privacy rule.** During the lost-key questions the kiosk uses only `listen`, `think`, `talk` and `nod`, and none of them depends on the answer. One exception: `confused` plays when a typed answer could not be read at all; it says nothing about whether an answer is right. The idle look-around and the key jingle never run outside `idle`.

**Where point points.** In the key-card layout Hemy sits at the top right of the red field and the key card picture rises from its slot at the bottom left, so `point` points down-left (the kiosk also looks there with `lookAt(-0.5, 0.8)`). The card is a picture on the screen: the demo has no card writer and no passport scanner (the document read is mocked), and the temi has neither. If the slot moves to Hemy's right, call `point-right`.

## Recolour

Colours are CSS variables with fallbacks; the page sets them on any ancestor of `#hemy`, as `kiosk.css` already does for the first three.

| Variable | Used for | Day | Night |
|---|---|---|---|
| `--hemy-body` | enamel fob, mittens, pointer | `#FFFFFF` | `#E6D8CE` |
| `--hemy-ink` | screen face, key card | `#151313` | `#0C0A0A` |
| `--hemy-card-mark` (`--hemy-card-mark-night`) | the key card's corner mark, red like the card on the screen | `#DA291C` | `#C02E1E` |
| `--hemy-eye` (night: `--hemy-eye-night`) | eyes, brows, mouth, typing dots, ring light | `#FFFFFF` | `#E8DDD4` |
| `--hemy-brass` (`--hemy-brass-night`) | rim, ring, key, mitten edges, sparkles | `#D2A145` | `#A98443` |
| `--hemy-cheek` (`--hemy-cheek-night`) | blush and tongue, only on the black screen | `#FF8E7A` | `#D9786B` |
| `--hemy-fx` (`--hemy-fx-night`) | z's, question mark, surprise lines, burst | `#FFFFFF` | `#F3E7DE` |
| `--hemy-shade` (`--hemy-shade-night`) | the shade crescent on the enamel (8 % by day, 13 % at night) | `#3A0A06` | `#2A0705` |
| `--hemy-shadow`, `--hemy-shadow-opacity` (`-night`) | flat contact shadow | `#000000`, `.18` | `#000000`, `.28` |

- With `hm-night` on the root, the rig reads `--hemy-X-night` first, then `--hemy-X` (for body and ink), then its night fallback. `kiosk.css` sets body, ink and `--hemy-accent` for day and night; the rig no longer reads `--hemy-accent` (the card mark has its own colour), and the rest are the rig's own night values.
- `character.json` repeats these under `"theme"` (the preview applies them; the adapter does not need them).
- On a white page set `--hemy-fx: #151313`, or the z's and the question mark disappear.
- Example, a brass Hemy: `#hemy { --hemy-body: #D2A145; --hemy-brass: #8C6420; }`.

## Swap in your own character (no code changes)

Put your files in this folder and replace `character.json`. The adapter reads the manifest on load; reload the robot page. If `character.json` is missing or broken, the adapter shows its built-in placeholder (a black key card with two eyes).

Formats the adapter supports (`docs/CONTRACT.md` section 11), best first:

1. **`svg-rig`** (this one): one SVG; the adapter sets the root classes above. Keep the class names, viewBox `0 0 1024 1024`, and prefix any id with `hm-`.
2. **`svg`**: one SVG per state, swapped as whole files. `lookAt` is ignored.
   ```json
   {"name": "Hemy", "format": "svg", "canvas": [1024, 1024],
    "states": {"idle": {"src": "idle.svg", "loop": true}, "greet": {"src": "greet.svg", "loop": false},
               "listen": {"src": "listen.svg", "loop": true}, "think": {"src": "think.svg", "loop": true}},
    "oneshot_ms": {"greet": 1600}, "then": {"greet": "listen"}}
   ```
3. **`lottie`**: the same shape with `.json` files. lottie-web light is not in the repo yet: vendor it as `src/web/shared/vendor/lottie_light.min.js` first, never from a CDN. No effects, masks, mattes or expressions.
4. **`frames`**: `"states": {"happy": {"src": ["happy/000.webp", "happy/001.webp"], "fps": 24, "loop": false}}`, 512x512 frames, at most about 48 per state.
5. **`video`**: last resort; ask first (transparency is hard on old Android).

Rules for any replacement:
- Same square canvas in every state, transparent background, feet on the same line, about 8% margin, so switching never jumps.
- Minimum set: `idle, sleep, listen, talk, think, happy, sad, reassure, greet`. Missing states fall back (`"fallbacks"`, default: celebrate to happy, wake to greet, goodbye to greet, work to think, sad to reassure, confused to think, anything else to idle).
- `"then"` adds to the adapter's default chains (wake to greet, greet to listen, celebrate to happy); `null` switches one off. Hemy sets `"celebrate": null` because the kiosk plays `point` right after celebrate, and a chained happy would have played over it.
- The same reaction to every answer during the questions; never suspicious, angry or "access denied"; clearly a robot or AI, not a human; readable on the red day field and the dark night field; at most 3 flashes per second; your own original work (it ships as CC-BY-4.0).
- Check it at `/static/kiosk/character-preview.html` (all formats, through the real adapter). This folder's `preview.html` drives `svg-rig` files only.

## Performance

Measured on 4 Dec 2026 in the real kiosk (mock data) in headless Chromium at 1280x800, with the CPU slowed 6x through DevTools. The day attract screen (`idle`), the night attract screen (`sleep`) and a night question (`listen`) hold a median frame of 16.7 ms (60 fps). A frame drops now and then, with the old rig and the new one alike, on a laptop busy with other jobs. Running animations in Hemy: 10 in idle, 8 in sleep, 6 in listen. An earlier run with the judge's perf page (`design/character/judge/perf.html`) had celebrate, the busiest moment, at about 31 fps at 6x.

Not yet measured on the temi (Android WebView, Chrome 106 at most). Open `preview.html` on the robot at hero size first. If it stutters, set `hm-lite` on the root. Also check Android's animation settings on the robot: with "Remove animations" (animator duration scale off), the WebView may report `prefers-reduced-motion` and Hemy then stands still in each state's picture.

## Credits

Character design and rig: team SPARK, Hack Apertus Basel, 4 to 5 December 2026. Media licence CC-BY-4.0.
