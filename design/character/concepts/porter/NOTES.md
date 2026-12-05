# Hemy the porter bot (character concept "porter")

Fri 4 Dec 2026, 17:36–18:03. One rigged SVG (`hemy.svg`, svg-rig format of docs/CONTRACT.md §11), a preview page, a drop-in `character.json`, and screenshots in `shots/`.

Run it:
```
python3 -m http.server 8012 --bind 127.0.0.1 --directory design/character/concepts/porter
http://127.0.0.1:8012/preview.html                         big instance, state buttons, eyes follow the pointer, grid per ground
http://127.0.0.1:8012/preview.html?view=sheet              every state side by side on the kiosk grounds (&set=neutral: white and near-black)
http://127.0.0.1:8012/preview.html?view=one&state=think&ground=red|nightred|day|night&size=900
node shot.mjs all                                          re-makes every screenshot (Playwright 1.65.1)
```

## Who Hemy is

Hemy is the hotel's night porter, and clearly a robot: a white porcelain head with a black glass screen for a face, a black porter's jacket with gold buttons and piping, white gloves, a bow tie, and a pillbox cap with a gold band, worn at a slight tilt. On the cap's top button is a small status light. It breathes when Hemy is idle, pulses while Hemy thinks or works, and glows slowly while Hemy sleeps, like a sleeping laptop. A tiny gold key on the cap is the only "text".

- **Personality:** calm, polite, a bit old-school. A porter who has seen every kind of late arrival and is never flustered. Warm (blush and smiling eyes) but never silly.
- **What a jury reads in 3 seconds:** "the hotel's robot bellhop". The cap and bow tie say hotel. The screen face says AI, which is the EU AI Act transparency point.
- **On the winning design:** design/DECISION.md (keycard) puts Hemy on Swiss red `#DA291C` by day and `#4A0F0C` at night. So the default palette is the same Swiss poster triad: red ground, white head, black uniform and screen, plus gold trim and one soft mint glow for the face. The kiosk's three variables (`--hemy-body`, `--hemy-ink`, `--hemy-accent`, DECISION §3.2) are read directly. By day the key card in Hemy's hand turns black, the same black as the kiosk's key card.

## How each state reads (see `shots/contact-sheet.png`, `state-*.png`, `frames-*.png`)

Loops (`hm-state-*`):
| State | Face | Body | Extra |
|---|---|---|---|
| idle | pill eyes with a catchlight, small smile | breathing bob, slight head sway, arms sway | irregular blinks (7.3 s cycle, one double blink), an occasional look left and right, status light breathing |
| sleep | closed arcs, a tiny "o" breathing | head drooped, cap pulled down, slow deep breath | three z's float up; the status light glows slowly |
| listen | eyes 6% bigger, brows up | head tilted, gloved hands folded in front (a porter at your service) | blinks |
| talk | mouth opens and closes in an uneven rhythm | open-palm gesture, head bobs | brows up |
| think | eyes up and aside, one brow raised, mouth a flat line pushed to the side | elbow out, glove under the chin | three thought dots pulse in turn; the status light pulses |
| work | focused flat-topped eyes looking down, brows level and low | both hands busy in front ("typing") | a light line sweeps down the screen (reading, looking up); status light 1.1 Hz |
| reassure | soft smiling eyes, gentle smile, blush | hand on the chest, head tilted, slower breath | slower blinks |
| sad | drooping eyes, inner brows up, small frown | head lowered and tilted, cap slumps, hands low | empathy only: "oh no, let's get you back in" |

One-shots (`hm-play-*`, also accepted as `hm-state-*`; durations in `character.json`):
| One-shot | What happens |
|---|---|
| wake (2300 ms) | eyes closed, arms stretch up, big yawn; eyes open; smile |
| greet (1900) | right glove waves twice beside the head, bright eyes, open smile, blush, a small bounce |
| goodbye (1900) | tips the cap (it lifts and tilts), waves with the other glove, smiling eyes, a small bow |
| nod (520) | the head dips once and the eyes squint. It is identical for every tap. |
| happy (1500) | smiling eyes, open smile, a hop; holds up the key card with two gold sparkles |
| celebrate (2000) | both arms up, two hops, the cap pops, eight shapes burst out from behind the head |
| point (1700) | right arm out to the viewer's right with a finger, eyes follow it, two small jabs |
| wink (950) | right eye closes in an arc, cap tilts, smile |
| surprised (1100) | eyes 20% bigger, brows jump, "o" mouth, the cap jumps off the head and lands, a jolt |
| confused (1700) | big head tilt, one brow up, wavy mouth, shrug, a "?" pops up and wobbles |

Overlays: `hm-speaking` swaps any mouth for the talking mouth, over any state. `hm-night` dims the white to warm off-white, lifts the black uniform to charcoal so it reads on a dark field, softens the glow and makes the effects light.

**Privacy rule:** during the lost-key questions use only `nod`, `think`, `listen` (and `talk` for Hemy's own line). None of them carries a mood. `sad` is only for "you're locked out" and errors, and is always empathy. `reassure` is the hand-over. There is no angry, suspicious or "denied" face anywhere in the file.

## Rig (for the adapter)

- Named parts, all classes: `hm-body`, `hm-face`, `hm-eyes`, `hm-eye-l`, `hm-eye-r`, `hm-pupils`, `hm-mouth`, `hm-brows`, `hm-arm-l`, `hm-arm-r`, `hm-accessory` (the cap and the key card), `hm-shadow`. Left and right are as the viewer sees them (`hm-arm-l` is on the left of the screen).
- **lookAt:** translate `.hm-pupils` by up to ±22 units in x and ±16 in y, for example `el.style.transform = 'translate(' + x*22 + 'px,' + y*16 + 'px)'`. The SVG has a 300 ms transition on it. The rig never sets a CSS transform on `.hm-pupils` itself, so the adapter's value always wins. The idle look-around runs on a wrapper (`.hm-gaze`) and adds to it.
- **Layers, so loops never fight:** pose groups change with a 500 ms transition, and loops and one-shots run on nested inner groups. There is a separate hop layer, so the robot and its wheel base jump together while the breath keeps going. Joints use px pivots (view-box). Small leaf parts use `transform-box: fill-box`.
- **Expression shapes:** the eye shapes (open, happy, closed, sad, focus, soft) and the mouth shapes (smile, soft, grin, open, frown, o, flat, wavy) are stacked and cross-faded on opacity (180 ms). Nothing morphs a path.
- **Only transform and opacity animate.** There are no filters, masks or blur. The one `clipPath` (the screen, for the work scan line) is static. `@media (prefers-reduced-motion: reduce)` stops every animation and transition: each state then shows its static pose and face (`shots/reduced-motion-sheet.png`).
- No flashing. The fastest repeating light is the work status light at 1.1 Hz, a soft fade.
- Ids: only gradients and one clip, all prefixed `hm-`. Two inlined copies in one page would share ids. That works while both copies are identical, but if the adapter ever mounts two at once, rewrite `id="hm-` and `url(#hm-` per copy, as `preview.html` does.
- The `<style>` of an inline SVG is global. Every selector and keyframe is prefixed `hm-`, so it cannot touch the page.
- Size: `hemy.svg` 39 KB (8 KB gzipped), about 130 elements. In idle about 8 small groups animate at once.

## Colour variables (all optional; fallbacks shown)

| Variable | Default | Used for |
|---|---|---|
| `--hemy-body` | `#FFFFFF` (night `#E6D8CE`) | head shell (kiosk sets it) |
| `--hemy-ink` | `#1A1717` | screen face; day effects (z's, thought dots, "?") (kiosk sets it) |
| `--hemy-accent` | `#DA291C` | bow tie, key card in hand (kiosk sets black by day, `#C02E1E` at night) |
| `--hemy-uniform`, `--hemy-uniform-shade` | `#3E3736`, `#121010` (night `#4C4443`, `#1C1717` via `--hemy-uniform-night`) | cap, jacket, sleeves |
| `--hemy-trim`, `--hemy-trim-shade` | `#F5CB6B`, `#C68F35` | cap band, buttons, piping, cuffs, sparkles |
| `--hemy-glow` | `#A4F2D3` (night `#93E8C7`) | eyes, mouth, brows, status light |
| `--hemy-cheek` | `#FF9E86` | blush (inside the screen, never on the field) |
| `--hemy-glove` | `#FFFFFF` | gloves and shirt front |
| `--hemy-base`, `--hemy-shadow`, `--hemy-fx` | `#4A4443`, `rgba(20,10,10,.2)`, ink | wheel base, contact shadow, effects |

Every day value has a `*-night` twin read under `hm-night`. Those twins fall back to the kiosk's own variables first.
- Red and orange appear only through variables (`--hemy-accent`, `--hemy-cheek`), as DECISION §12 asks. Nothing red touches the field unless the kiosk asks for it.
- An alternative tram-green look (green uniform, persimmon bow tie and card) is one variable set away: `--hemy-uniform:#178462; --hemy-uniform-shade:#0B4E3A; --hemy-accent:#FF8461; --hemy-screen:#1D362F`. It is good on white or near-black, but it clashes with the Swiss red field, so it is not the default.

## Why it is original

It is not WALL-E (no binocular eyes, no treads), not EVE (not a floating egg, no visor of blue lights), not Baymax or BB-8 (no white blob, no ball), not Pepper (no humanoid with a tablet on the chest), not the Android robot (no antennae, no green semicircle), not Clippy or the Duolingo owl. It is not temi's own face either: Hemy is a full figure with a uniform.

The combination is its own: a porcelain screen-head wearing a tilted pillbox cap with a status-light button and a gold key, a double-breasted porter's jacket with lapel piping, a bow tie, white gloves, and a wheel base. Generic robot screen-faces exist (EMO, Vector, LG's CLOi). Hemy's pill eyes with a catchlight, the blush and the porter costume set it apart. It was drawn from scratch here, and nothing was traced or copied.

## Risks and open points

- **The big black screen.** On red it reads as the black key card, which is the point. On a black page it would be a hole, so keep Hemy off pure black (the near-black preview ground shows it still works thanks to the white shell).
- **Night on `#4A0F0C`.** The charcoal uniform is about 2.7:1 against the field. The figure reads through the white shell, gloves and gold, but it is quieter than by day, which suits a dark lobby. Check on the real temi screen.
- **Short arms for the big head.** The wave and the arms-up stay beside the lower half of the head. That is fine for a mascot, but there is no hands-above-head pose.
- **Cross-fade flicker.** During the 180 ms cross-fades a light shape at low opacity briefly looks dull on the dark screen (most visible for the blush and the grin). It is not noticeable in motion, but visible in a mid-frame screenshot.
- **Tested in current headless Chromium only**, not on a temi or Chrome 106. The features stay within CONTRACT §10: no nesting, `color-mix` or `oklch`. Variables in `stop-color` work in Chrome 49+.
- **How the adapter plays one-shots.** If it sets `hm-state-greet` instead of adding `hm-play-greet`, the rig handles both. If it removes the class early, the pose returns smoothly through the 500 ms transition.
- **The key card's colour follows `--hemy-accent`.** If the kiosk ever sets the accent to the field red by day, the card would vanish on the field. Set `--hemy-accent` to black by day, as DECISION §3.2 already does.
