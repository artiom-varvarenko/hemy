# Hemy, concept "face"

Fri 4 Dec 2026, about 18:05. Character concept for the `svg-rig` slot (CONTRACT section 11). Everything is in this folder; nothing outside it was touched.

**Fits DECISION.md (keycard won, written 17:47).**
- Hemy will sit on the flat Swiss-red field (`#DA291C`, night `#4A0F0C`), and the kiosk sets `--hemy-body`, `--hemy-ink` and `--hemy-accent` (DECISION 3.2). The rig reads exactly those.
- By day the cap turns black with a brass band and key: doorman livery. The work card turns into the keycard direction's black key card. The z's and "?" turn white on the field.
- At night the cap is the night red. It reads on both reds without the `data-plate="card"` fallback (`shots/sheet-red-*.png`, `sheet-rednight-*.png`, `state-*-red*.png`).
- On plain white and black, the rig's own defaults show: warm porcelain, a coral cap.

## The idea

**The screen is Hemy's face.** Hemy is a small porcelain screen-head that floats above its own shadow. It has:
- a dark glass visor with two lamp-warm eyes, eyelids and a small mouth;
- two floating mitts, for waving, pointing and a hand on the chest;
- a tiny coral pillbox cap with a brass key on its band.

The bellhop's cap is the one detail that says "hotel" in three seconds. The rest says "friendly machine": a screen for a face, no nose and no skin.

- **Personality.** A calm night porter: attentive, discreet, never stern, a little playful (a wink, a cap that slips when he dozes off).
- **Warm eyes.** The eyes are warm cream fading to amber, like the desk lamp at reception, instead of the cold blue LEDs of film robots. That is kinder to a tired guest at 1 a.m., and it is the colour people will remember.
- **Same art at every size.** At 520 px and above, the glass reflection, shell highlight, brass key and blush show. At 160 px it still reads as a round-cornered head, a coral cap, two eyes, a mouth and two hands.
- **What I reused from the earlier face** (`directions/character`):
  - the calm, the idea that the eyes carry most of the expression, the gaze that moves across the face, and one identical nod for every answer.
- **What I changed:**
  - Real eyelids replace the squashed "calm" eyes that looked like marshmallows. Lids are visor-coloured shapes that slide over the eye, so every change is one continuous movement, not a cross-fade.
  - There is now a head, hands and a mouth, so wave, point, hand on chest, yawn and talk are possible.

## Files

| File | What it is |
|---|---|
| `hemy.svg` | The rig: one file, 32 KB, viewBox 0 0 1024 1024, transparent, all CSS in its own `<style>`. It also works opened on its own (`shots/standalone-file.png`). |
| `character.json` | Drop-in manifest for the adapter: `states`, `oneshots`, `oneshot_ms`, `then`, `fallbacks`. |
| `preview.html` | Loader and preview. One big instance with state buttons, `hm-speaking` and `hm-lite` toggles, a ground switch (white, black with `hm-night`, red field, red field at night) and pointer-following lookAt. Below it, every state at 160, 320 and 520 px on all four grounds. |
| `shot.mjs` | Makes every screenshot in `shots/` (`node shot.mjs [sheet states grid seq]`). |

Run it: `python3 -m http.server 8011 --bind 127.0.0.1 --directory <this folder>`, then open `http://127.0.0.1:8011/preview.html`.
- `?view=sheet&ground=night`: contact sheet of every state.
- `?view=one&state=greet&t=600`: one state, frozen at a given ms.
- `?view=seq&from=idle&to=sad&t=300`: a frame 300 ms after a state change.
- `?view=grid&ground=day&freeze=1`: the grid only, frozen.

## How each state reads

Loops (`hm-state-NAME`):

| State | Face | Body and extras |
|---|---|---|
| idle | Round eyes, small smile, irregular blinks (3 per 7.7 s, one double) | Floats (4.8 s), hands bob a beat later, glances left and up-right every 12.6 s with a small head turn |
| sleep | Eyes become closed arcs, tiny "o" mouth, no blinks | Head droops and tilts, cap slips, slow deep breathing, three z's drift up |
| listen | Eyes 6 % bigger and wide open | Head tilt 5°, ear lights glow and pulse slowly ("I'm listening") |
| talk | The smile opens and closes in an irregular rhythm | Small head bobs; `hm-speaking` does the same mouth over any state |
| think | Eyes up and aside, lids half down, one brow raised; the mouth becomes three "typing" dots | Hand under the chin, ear lights alternate |
| work | Eyes down, reading in lines (left to right, next line), focused brows | Holds a coral key card in both hands, a light line scans it, ear lights blink fast |
| reassure | Soft smiling eyes, wider smile, faint blush | Hand on chest, slow sway |
| sad | Brows up in the middle, lids droop outwards, small frown, eyes down: "oh no" | Head lowers and tilts, hands come together, a slow sigh. It is empathy, never "denied" |

One-shots (`hm-play-NAME`, durations in `character.json`):

| One-shot | Reads as |
|---|---|
| wake | Eyes shut, big yawn, both hands stretch up, body stretches; eyes open when the class goes |
| greet | Right hand rises and waves three times, happy eyes (lower lids up), open smile, blush, little hop |
| goodbye | Left hand waves slowly, soft eyes, small bow at the end |
| nod | Head dips once and the eyes squint: "got it". Identical every time |
| happy | Smile pops open, happy eyes, blush, hop with squash and stretch, hands up |
| celebrate | Bigger double hop, both hands up and cheering, a burst of 7 diamonds and dots (coral, brass, mint) |
| point | Right hand points down and to the right (the card slot), eyes and head follow it, two taps |
| wink | Right eye closes as an arc, lopsided smile, one cheek blushes |
| surprised | Eyes jump to 116 %, brows shoot up, "o" mouth, body jolts, hands up |
| confused | Head tilt 9°, uneven brows, one eye narrows, flat crooked mouth, a "?" pops up, scratches its head |

Brows appear only where they carry meaning: think, work, sad, surprised and confused. Without brows, idle and listen stay warm and simple.

**Privacy rule.** The rig has no answer-dependent variants: `nod`, `think` and `listen` look the same every time. The kiosk must call the same sequence for right, wrong and "I don't know".

## Integration notes (for the adapter)

- **Root classes.** Exactly one `hm-state-NAME`. A one-shot adds `hm-play-NAME` for `oneshot_ms`, then removes it. Remove any other `hm-play-*` first. To replay the same one-shot, remove the class, force a style flush (`svg.getBoundingClientRect()`), then add it again. `hm-speaking` and `hm-night` are independent. `preview.html` has a 15-line reference loader (`setState`, `play`).
- **One-shot used as a state** (`wake` then `greet` then `listen`): set the final loop class first (`hm-state-listen`), then play `wake`, then `greet`. One-shots carry their own face, so the loop underneath blends in when each one ends. If the old loop (`sleep`) stays on during `wake`, the eyes close again when `wake` ends.
- **lookAt.** Set `pupils.style.transform = translate(${x*30}px, ${y*22}px)` on `.hm-pupils`. CSS px inside the SVG are user units. The SVG gives it a 350 ms transition, and nothing in the rig animates `.hm-pupils` or `.hm-eyes`, so the adapter's value never fights an animation. `.hm-pupils` holds the eyes, brows, cheeks and mouth, so the whole face turns toward the tap, like a face on a curved screen.
- **Colours.** Set `--hemy-*` on any ancestor; each falls back to the internal defaults. `hm-night` switches only the defaults, so the page's own `--hemy-*` still win.
- **More than one copy on a page.** Inline SVG ids are document-global. Rename `id="hm-` and `url(#hm-` per copy (preview.html does this). The `<style>` is global too: every selector is scoped under `.hemy`, and every keyframe is prefixed `hm-`. One copy of the style is enough.
- **Weak device.** Add `hm-lite` to drop the secondary loops (hand bob, head turn, ear pulses, shadow, sway). Breathing, blinks and every state pose stay.
- **Pointing left.** If the card slot is on the left, mirror the slot container (`transform: scaleX(-1)`). The face is symmetric; only the cap tilt flips.
- **Gotcha.** Never write a `<` inside the SVG's `<style>`, not even in a comment. The HTML parser reads it as a tag, cuts off the stylesheet and renders everything black. I hit this once.

## Colour variables

| Variable | Day | Night (`hm-night`) | Used for |
|---|---|---|---|
| `--hemy-body` / `--hemy-body-shade` | #F8F4EC / #DCD3C4 | #D8D1C4 / #B3A999 | shell and mitts (two-stop gradient, light from top left) |
| `--hemy-rim` | #BFB3A0 | #9A8F7F | shell thickness, ear pods, bezel |
| `--hemy-hi` | #FFFFFF | #ECE6DA | thin highlight on the shell's top-left edge |
| `--hemy-face`, else `--hemy-ink` | #0F1E1A | #0A1613 | visor and eyelids (must stay one flat colour; see Risks). The kiosk's `--hemy-ink` (#151313 / #0C0A0A) is used when `--hemy-face` is not set |
| `--hemy-eye` / `--hemy-eye-shade` | #FFF8EA / #FFDCA4 | #FFF1D8 / #F4CB8E | eyes, mouth, brows, ear lights, scan line |
| `--hemy-cap`, else `--hemy-accent` | #EE6440 | #D35E3C | the cap. It is one colour; its band, top and sheen are black and white overlays, so any accent works (the kiosk's black by day, night red #C02E1E) |
| `--hemy-card`, else `--hemy-accent` | #EE6440 | #D35E3C | the key card held in `work` |
| `--hemy-blush` | #FF8F73 | #E98168 | cheeks |
| `--hemy-brass` | #E9B44A | #CFA045 | key on the cap, card chip, sparks |
| `--hemy-mint` | #74D3AE | same | sparks |
| `--hemy-fx`, else `--hemy-body` | #88A39B | #7D978F | z's, "?", the light sparks. With no page colours it is a mid sage that shows on white and on black. On the kiosk field it falls back to `--hemy-body`, which is white on red |
| `--hemy-shadow` | #18261F at 16 % | same (invisible on black, as it should be) | contact shadow |

There are no dark outlines anywhere. On white, the shell separates by its shaded lower half, rim and shadow. On black, the light shell carries the silhouette. Night dims the shell by about 12 % so it does not glare in a dark lobby.

## Motion and performance

- Only `transform` and `opacity` animate. There are no filters, masks or blur. The one clip (the visor) is static. Nothing flashes: the fastest loop is the talking mouth (about 3 openings a second, a small shape). Ear lights pulse at 1.1 Hz at most.
- 136 elements. Concurrent CSS animations: idle 8, sleep 8, think 11, work 11.
- Note: SVG children are not compositor layers, so while anything moves Chrome repaints the SVG's area every frame. 60 fps on a laptop is not proof (contract). Test the hero size on the temi; if it stutters, use `hm-lite` or a smaller hero.
- Pivots:
  - Leaves (lids, mouth parts, brows) use `transform-box: fill-box`.
  - Groups that rotate or scale (head, eyes, hands, cap) use fixed pivots in user units (`transform-box: view-box`). A group's fill-box changes while its children move, which would make the pivot drift.
  - Elements with a static `transform` attribute keep SVG semantics (`.hemy [transform]{transform-box:view-box;transform-origin:0 0}`). Without this rule their rotations pivot in the wrong place.
- States blend:
  - Poses use transitions (lids 0.34 s, head and gaze 0.5 s, hands 0.62 s with a small overshoot).
  - Loops sit on separate nested layers (`hm-float`, `hm-sway`, `hm-look`, `hm-blink`, `hm-hand-loop`), and one-shot motion on `hm-rig`, `hm-head-act` and `hm-hand-act`. Motion layers start and end at rest, so nothing jumps when a class goes.
  - The one visible snap: when idle's look-around is stopped mid-glance, the eyes return to centre at once. This is hidden in practice because every exit from idle starts with a bigger motion (greet, nod).
- `prefers-reduced-motion: reduce`: no animations, and poses switch in 10 ms. Sleep still shows the closed eyes and one still z (`shots/reduced-motion-sleep.png`).

## Why it is original

- **The combination is new.** I know of no mascot that combines a squircle porcelain screen-head, warm lamp eyes with sliding lids, a mouth on the glass, floating mitts and a bellhop pillbox cap with a key.
- **The look-alikes it avoids:**
  - **EVE:** no white egg, no blue slanted LED eyes, and Hemy has a mouth.
  - **WALL-E:** no binocular eyes, no treads.
  - **Baymax:** no featureless white face with a line between dot eyes.
  - **BB-8:** no ball body.
  - **The Android robot:** no antennae, no green.
  - **Pepper:** no white humanoid with round black eyes.
  - **Clippy:** no googly eyes, not a paperclip.
  - **Duolingo:** not an owl.
  - **temi's own face:** not the blue face temi shows.
- **Built from scratch:** every shape was drawn as plain geometry in this session (squircles, ellipses, rects, a few curves). No reference image was traced.

## Risks and open points

1. **Generic screen-face robot.** The face-on-a-screen family is crowded (desk robots with rounded-square eyes). The cap, the mouth and the warm eyes are what set Hemy apart. If the cap is dropped, Hemy becomes much more generic.
2. **Fez reading.** A tilted red cylinder can read as a fez. It is short, flat-topped and has a band and a brass key, which reads as "bellhop" to me. In the kiosk it is black by day, which reads as a doorman's cap. At night it is red (the kiosk's night accent); check that with two people who have not seen it. If it reads as a fez, set `--hemy-cap` alone, for example black at night too.
3. **Eyelids must match the visor.** Eyelids are visor-coloured shapes, so the visor must stay one flat colour. Its depth comes from overlays on top (vignette, reflection). If someone gives the visor a gradient, the lids will show as patches.
4. **Waving hand placement.** At the 160 px companion size, the waving hand is right next to the cap. It reads, but if the companion slot crops tightly, keep 8 % margin; the rig already leaves it.
5. **Point direction.** `point` aims down and to the right. The kiosk decides where the card slot is; mirror the container if it is on the left.
6. **Not tested on hardware.** Tested in current headless Chromium only, not on a temi or a real Chrome 106. The features were kept to the contract's list (CSS variables, transforms, `transform-box`, `getAnimations` only in the preview).
7. **No sound.** There are no sounds, which fits the brief. A soft chime on `celebrate` would be a kiosk decision.

## Screenshots (`shots/`)

- `sheet-{day,night,red,rednight}-1920x1200.png`: every state side by side, at a key frame. `red` and `rednight` are the kiosk field with the DECISION 3.2 tint.
- `grid-{day,night,red,rednight}-1920x1200.png`: viewport shots; `grid-*-full.png`: all states at 160, 320 and 520 px.
- `state-NAME.png`: each state at 900 px on white. `state-{idle,sleep,sad,reassure,happy}-night.png`: on #0B0F0E. `state-{idle,greet,work}-red.png` and `state-{sleep,reassure}-rednight.png`: on the kiosk field.
- `seq-NAME-0000ms|0300ms|0900ms.png` and `motion-contact-sheet.png`: mid-animation frames after a state change (greet, talk, think, sleep, sad, happy).
- `standalone-file.png`: `hemy.svg` opened directly. `reduced-motion-sleep.png`: sleep with reduced motion.
