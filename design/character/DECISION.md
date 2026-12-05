# Hemy character: decision

Character judge, 4 Dec 2026.

**Inputs:**
- the three concepts in `concepts/` (face, porter, keytag), with their NOTES, shots and previews
- the UI decision `design/DECISION.md` (keycard won)
- `docs/CONTRACT.md` §11 and `design/CHARACTER-SPEC.md`
- the kiosk adapter `src/web/shared/character.js`

Nothing outside `design/character/` was changed, and nothing was committed.

## 1. Verdict: keytag

The finisher builds the final rig from `concepts/keytag/hemy.svg`:
- adds the grafts (section 4);
- applies the fixes (section 5);
- uses the colours (section 6);
- follows the motion rules and state direction (sections 7 and 8).

The result goes to `src/web/shared/character/hemy.svg` and `character.json` (CONTRACT §11).

**Why keytag wins:**
- **It is remembered in 3 seconds.** It is a white enamel fob with a brass rim, a ring and a skeleton key, and no other assistant has that silhouette. The other two belong to known families: the face to the screen-head robots, the porter to the robot bellhops.
- **The story is the product.** The guest lost a key, and the spirit of the hotel key tag gets them a new one. It carries over to the rest of the hotel, because every guest holds a key tag.
- **It is the UI's own mark with a body.** Its black screen with two white pill eyes matches the adapter's built-in placeholder: a black key card with two pill eyes. If the SVG fails to load, the fallback still looks like Hemy.
- **It fits the poster layout.**
  - A white fob on Swiss red reads like the Swiss flag.
  - It fills the square slots of the keycard layout from top to bottom.
  - It needs no card plate.
- **It works day and night.** It is white on `#DA291C` (4.9:1) by day and cream on `#4A0F0C` (11:1) at night. The kiosk's three variables are enough to switch it.
- **It is the cheapest to run.** It has the fewest elements (117) and the fewest gradients (2, both removed below), no clipPath, and the lowest main-thread time (section 3).
- **Its weaknesses can be fixed in the rig.** Its face is small at 160 px, and idle, listen, talk and work look alike in a still. A larger screen and three clear poses fix that.
  - The face's weaknesses are its genre and its glossy 3D look.
  - The porter's weaknesses are its narrow figure and its dark, off-palette uniform.
  - Those weaknesses are part of what those two characters are.

**What the face does better.** It reads best at 160 px, because the face fills the frame. It is the warmest at 1 a.m., with lamp eyes, lids and blush. Its think is the calmest: typing dots on the screen. All of this transplants into the keytag (section 4).

## 2. Scores

1 is poor and 5 is excellent. "At 160 px" was judged in the companion slot: 179 px at 1280×800, on both reds.

| Criterion | face | porter | keytag | Reason |
|---|---|---|---|---|
| Memorable in 3 s | 3 | 4 | **5** | face is the EMO/Vector screen-head family; porter says "hotel" at once but is a known type; nobody has used a key fob. |
| Warmth and calm at 1 a.m. | **5** | 3 | 4 | face: lamp eyes, round head, blush. porter: mint on black and a dark uniform read cool. keytag: soft pear and cream, held back by the grey eye halo and the egg-like mittens. |
| Clearly AI or robot, not human | **5** | 4 | 4 | All three have screen faces. porter's uniform, gloves and bow tie pull toward a costume. keytag is an object with a screen and a status light. |
| Every state clear at 160 px | **4** | 3 | 3 | face: all clear except work (the card is hidden, and black on black by day) and point. porter: the arms carry the one-shots, but the face is small and work's scan line reads as crossed-out eyes. keytag: idle, listen, talk and work look alike in a still. |
| Day and night | **5** | 3 | **5** | porter's uniform drops to about 2.7:1 on night red and goes muddy. |
| Fit with the UI direction | 3 | 2 | **5** | face: glossy porcelain, 6 gradients, a red cap on the red field. porter: narrow in square slots, mint off-palette, a red bow tie. keytag: flat white on red, and a black screen with white pill eyes, like the UI's card. |
| Originality | 2 | 3 | **5** | |
| Cheap on a weak Android WebView | 3 | 3 | **5** | Section 3. |
| Extends to the whole hotel assistant | **5** | 4 | 4 | face: a generic screen head works anywhere. porter: tied to the front door. keytag: holds a card, points and has a status light, but no torso for big props. |
| **Total, out of 45** | **35** | **29** | **40** | |

## 3. What was checked

**Sources:**
- every screenshot and every NOTES.md of the three concepts;
- each concept's own preview, served from this folder on `127.0.0.1:8014`; the server was stopped afterwards.

**Judge tools.** They are new, live in `judge/`, and write to `judge/shots/`.

| Tool | What it does |
|---|---|
| `cell.html` | One concept on one ground: a row of states, each frozen at that concept's key frame. Grounds: `red`, `nightred`, `white`, `paper`, `black`. Each ground sets the kiosk's `--hemy-*` values. Tokens: `name`, `shot@loop`, `+speak`, `A>B`. `&svg=` loads any rig. |
| `context.html` | A 1280×800 mock of the keycard screens with the hero, companion and outcome slots. Fonts are stand-ins. |
| `perf.html` | One live instance at hero size, for the frame-cost run. |
| `shot.mjs` | Modes: `compare`, `extra`, `context`, `reduced`, `perf`, `all`. Environment: `JUDGE_BASE`, `JUDGE_OUT`, `JUDGE_CONCEPTS`, `JUDGE_FINAL_SVG`, `JUDGE_FINAL_JSON`. |
| `adapter.mjs` | Runs rigs through the real `character.js` on the night field: asleep, then `setState('wake')` (wake → greet → listen), `lookAt` and `nod`. It warns if more than one `hm-state-*` class is left on the root. |

**Shots in `judge/shots/`:**
- `compare-179-{red,nightred}-{a,b}.png`: all 18 states, three concepts, companion size.
- `extra-179-nightred.png`: chains and overlays.
- `context-*.png`: the six mock screens.
- `reduced-179-nightred.png`: the states with reduced motion.
- `adapter-chain-night.png`: the real adapter chain.
- `perf.json`: the frame-cost numbers.

**Findings:**
- **The adapter chain.** `setState('wake')` really plays greet on top of sleep.
  - face and porter still show their sleep z's while waving, and face also keeps its sleep tilt.
  - keytag is clean.
- **A stray `hm-state-idle` class (all three concepts).** All three SVGs ship `class="hm-state-idle"` on the root. The adapter only removes the class it added itself, so after the chain the root has `hm-state-idle hm-state-listen`.
  - The idle eye wander (`hm-look`, 12 s) therefore runs under sleep, listen, talk, think, reassure and sad. This was measured for all three concepts.
  - During the lost-key questions, the eyes then drift left and right. That breaks "Hemy never looks toward the tapped option" by chance.
  - Fix F1 removes it.
- **Reduced motion.**
  - porter's wake shows an empty black screen.
  - keytag's wake keeps its eyes closed.
  - face's greet over sleep keeps the z's.
- **Fine for all three:**
  - sad, reassure and think combined with speaking;
  - nod over think;
  - listen → think and think → listen.

**Frame cost** (`perf.json`):
- Setup: headless Chromium 1.65, hero size 358 px, DPR 1.5, six states per concept (idle, sleep, think, work, listen with speaking, celebrate).
- All held 60 fps, including at 6× CDP CPU throttling.
- Not measured on the temi.

| | Elements | Gradients | Running animations (idle / max) | Main thread, 1× (ms/s) | Main thread, 6× (ms/s) | Frames over 33 ms at 6× |
|---|---|---|---|---|---|---|
| face | 138 | 6 + clipPath | 8 / 18 | 104 | 579 | 0 |
| porter | 180 | 7 + clipPath | 8 / 16 | 94 | 509 | 2 (celebrate) |
| keytag | 117 | 2 | 8 / 20 | 89 | 449 | 0 |

## 4. Grafts

**From face**
- **G1. Bigger screen face.**

  | Part | Now | New |
  |---|---|---|
  | Screen | `x 330 y 498`, 364×276, `rx 116` | `x 302 y 478`, 420×318, `rx 132` |
  | Pill eyes | 60×104 | 70×120, centres x 445 and 579, y 612 |
  | Brows | | y ≈ 516 |
  | Mouth | | centre y ≈ 728 |
  | Cheeks | | (380, 734) and (644, 734) |

  - The new screen fits inside the pear with at least 60 units of enamel around it.
  - At 179 px each eye is about 12×21 px.
- **G2. Lamp-warm night eyes, in the UI's own colour.** `--hemy-eye` is `#FFFFFF` by day and `#E8DDD4` at night. `#E8DDD4` is the kiosk card's ink, so the eyes match the placeholder card exactly.
- **G3. Sliding lids** for partly closed eyes.
  - **Build.** One rect per eye in the screen colour, inside `.hm-eye-l` and `.hm-eye-r` so it follows `lookAt`, drawn under the brows and covering exactly the eye's box.
  - **Motion.** It scales in Y from its top edge (`transform-box: fill-box; transform-origin: 50% 0`). 0 is open, 1 is shut.
  - **Values:**
    - think .10
    - reassure .15 (never more than .2, because the UI says the eyes are never squashed below 0.8)
    - sad .25, tilted ±8° so the outer corners sit lower
    - work .30
    - nod .40 at the bottom of the dip
    - wake from 1 to 0
  - **Blinks** stay a `scaleY` of the eye itself.
- **G4. Typing dots for think,** on the screen where the mouth was:
  - three dots, r 12, 34 units apart;
  - each rises 6 units and goes from opacity .35 to 1;
  - 1.2 s cycle, 0.2 s stagger.

  The hand at the head and the dots rising outside the body are dropped.
- **G5. Warm reassure.** Lids at .15, a wide soft smile and blush at 70%.
- **G6. Optional `hm-lite`.** The companion simplification (F11) at any size, for the kiosk to set if the temi drops frames. It does nothing until the kiosk sets it.

**From porter**
- **G7. Key-card prop.**
  - **Shape.** An ID-1 card, 150×95 units, `rx 9`, with one light stripe 14 units high, 20 units from its top. It has no eyes, so it never reads as a second Hemy.
  - **Use.** Held in work, and raised at the end of celebrate.
  - **Colours.** Section 6.
- **G8. A doorman's listen.** Both mittens meet in front of the lower body, at about (470, 850) and (554, 850), like a porter waiting for instructions. This makes listen different from idle in a still.
- **G9. Cap-tip goodbye.** During the bow, the ring tips forward 14° on its eyelet, like a hat being lifted.

## 5. Fixes to the keytag (must do)

- **F1. No state class in the file.** Ship the root `<svg>` without any `hm-state-*` class.
  - Today it ships `hm-state-idle`. The adapter never removes it, so the idle eye wander runs under every state (section 3).
  - With no state class, the SVG opened on its own shows the base pose. That is fine.
- **F2. Flat, as the poster style asks.**
  - Remove `hm-g-shade` and `hm-g-gloss`.
  - Remove the eye halo: the 88×132 rect at opacity .13, which reads as grey sockets on black.
  - Remove the ring glow circle.
  - At night, replace the warm glow shadow (`#FFE6C2` at .08) with a flat dark contact shadow.
  - After this the rig has no ids left to collide.
- **F3. Neutral think.** It plays after every lost-key answer, so it must not doubt.
  - Remove: the single raised brow, the "hmm" mouth to the side and the hand at the head.
  - Use instead: both brows up 6 units evenly, lids at .10, gaze straight up, typing dots (G4) and the ring spinner.
- **F4. work reads in a still.**
  - The card prop (G7) is held in both mittens.
  - Lids at .30 and eyes down on the card, scanning.
  - The mouth is a small closed smile, never a flat line, because a flat line reads as unimpressed.
- **F5. Mittens.** Give them a thumb lobe, like face's mitts, so they read as hands and not eggs at 179 px.
- **F6. wake: 1600 ms** (was 2400), and complete on its own over sleep:
  - z's hidden from the first frame;
  - tilt back to 0;
  - eyes open by 550 ms;
  - ring light on.

  With reduced motion, wake shows open eyes and the ring light on.
- **F7. Every one-shot overrides sleep** for its whole length: the eyes, the z's, the sleep tilt and the ring light.
  - Write one-shot rules as `svg.hm-play-x …` and use `animation-fill-mode: both`.
  - Add one blanket rule: `svg[class*="hm-play-"] .hm-fx-z { opacity: 0; animation: none; }`.
  - keytag passes this today. Keep it true once the new sleep tilt is in.
- **F8. lookAt belongs to the adapter.**
  - The adapter writes an inline `translate` and its own inline `transition` on `.hm-pupils`. The rig never animates `.hm-pupils`. Any gaze a state needs goes on `.hm-look`, the parent.
  - Remove the keytag's unused `transition: transform` on `.hm-pupils`.
  - Replace the `lookAt` object in character.json with `"look_range": 22`, the only key the adapter reads. It uses the same range for x and y.
- **F9. Nothing suspicious.**
  - confused loses its squinting eye.
  - surprised's ring light rises and falls once (.6 → 1 → .6 over 600 ms).
  - Nothing switches on and off.
- **F10. point.** The mitten-to-pointer swap takes 100 ms at most, so two hands never show at once.
- **F11. Companion slot.** Under `.hm-place-companion`:
  - stop the key sway and the mitten drift, which are sub-pixel at 179 px;
  - make the mouth, brow and z strokes 1.25× wider (a static rule).
- **F12. Reduced motion.** Honour `.hm-reduced` as well as the media query. The adapter adds `.hm-reduced` from the same media query today, and a kiosk setting can use it later.
- **F13. `transform-box: fill-box` on every animated element,** as the rules ask.
  - In the keytag, five rules still set px origins in viewBox space. They cover rig and act, the key and key-shot, the three wrappers of each arm, and the ring spin.
  - Convert them to % origins on their own box:

    | Wrapper | Origin |
    |---|---|
    | rig and act | `50% 100%` |
    | sleep tilt on `.hm-rig` | about `50% 10%` (the ring centre) |
    | ring spin | `50% 50%` |
    | arms | at the wrist |
    | key | at its ring hole |

  - Parts hidden by opacity still count in the box, so a wrapper's box barely changes while its children move.
  - Check the pivots in the compare shots.

## 6. Colour variables (final)

The kiosk sets `--hemy-body`, `--hemy-ink` and `--hemy-accent` (UI DECISION §3.2). The rest are the SVG's own fallbacks, which the page may override.

| Variable | Used for | Day | Night | Matches in the UI |
|---|---|---|---|---|
| `--hemy-body` | enamel fob, mittens, pointer | `#FFFFFF` | `#E6D8CE` | kiosk §3.2 |
| `--hemy-ink` | screen face, card prop | `#151313` | `#0C0A0A` | kiosk §3.2; equals `--k-card` |
| `--hemy-accent` | card prop's corner mark | `#151313` | `#C02E1E` | kiosk §3.2; equals `--k-card-mark` at night |
| `--hemy-eye` | eyes, brows, mouth, typing dots, ring light, card stripe | `#FFFFFF` | `#E8DDD4` | `--k-card-ink` (the placeholder's eyes) |
| `--hemy-brass` | rim, ring, key, eyelet, sparkles | `#D2A145` | `#A98443` | none (trim) |
| `--hemy-cheek` | blush and tongue, on the black screen only | `#FF8E7A` | `#D9786B` | close to the UI's coral; exposed as the UI asks for red and orange |
| `--hemy-fx` | z's, `?`, surprise lines, burst (they sit on the field) | `#FFFFFF` | `#F3E7DE` | `--c-field-ink` |
| `--hemy-shadow`, `--hemy-shadow-opacity` | flat contact ellipse | `#000000`, .18 | `#000000`, .28 | (no glow) |

**Notes on the colours:**
- **The card.** The card prop is the kiosk's own key card: black with a light stripe. Its accent mark disappears on black by day, which keeps red out of the art on the red field. At night it shows the red mark of the night card.
- **Effects at night.** The z's peak at opacity .7, so the night field stays calm.
- **Contrast:**
  - eyes on screen: 18.5:1 by day, 14.8:1 at night;
  - fob on field: 4.9:1 by day, 11.0:1 at night;
  - effects on field: 4.9:1 by day, 12.7:1 at night.

The rig resolves the variables like this (the keytag's own pattern, with these values):

```css
.hm-all{
  --hm-body:var(--hemy-body,#FFFFFF); --hm-ink:var(--hemy-ink,#151313); --hm-accent:var(--hemy-accent,#151313);
  --hm-eye:var(--hemy-eye,#FFFFFF); --hm-brass:var(--hemy-brass,#D2A145); --hm-cheek:var(--hemy-cheek,#FF8E7A);
  --hm-fx:var(--hemy-fx,#FFFFFF); --hm-shadow:var(--hemy-shadow,#000000); --hm-shadow-o:var(--hemy-shadow-opacity,.18);
}
.hm-night .hm-all{
  --hm-body:var(--hemy-body-night,var(--hemy-body,#E6D8CE)); --hm-ink:var(--hemy-ink-night,var(--hemy-ink,#0C0A0A));
  --hm-accent:var(--hemy-accent-night,var(--hemy-accent,#C02E1E)); --hm-eye:var(--hemy-eye-night,#E8DDD4);
  --hm-brass:var(--hemy-brass-night,#A98443); --hm-cheek:var(--hemy-cheek-night,#D9786B);
  --hm-fx:var(--hemy-fx-night,#F3E7DE); --hm-shadow:var(--hemy-shadow-night,#000000); --hm-shadow-o:var(--hemy-shadow-opacity-night,.28);
}
```

## 7. Motion rules (every state)

**Layers.** Keep the keytag's structure, and add only the lids and the card.

| Purpose | Wrapper chain |
|---|---|
| Body: state pose, loop motion, one-shot motion | `.hm-rig` (state pose, sleep tilt) > `.hm-float` (loop bob) > `.hm-act` (one-shot motion) |
| Arms | `.hm-arm-x` (state pose) > `-loop` > `-shot` |
| Key | `.hm-key` > `.hm-key-shot` |
| Shadow | `.hm-shadow` > `-loop` > `-shot` |
| Eyes | `.hm-eyes` > `.hm-look` (state gaze, idle wander) > `.hm-pupils` (the adapter's `lookAt`) > `.hm-eye-x` |

**Properties.**
- Animate only `transform` and `opacity`.
- Use `transform-box: fill-box` everywhere (F13).
- No filters, blur, masks, clip-path, SMIL or 3D.
- CSS must work in Chrome 106: custom properties and `var()` are fine. No nesting, `color-mix`, `oklch` or individual transform properties in the rig's own CSS.

**Easing.** Use the UI's tokens, written into the rig as values.

| Name | Value | Used for |
|---|---|---|
| out | `cubic-bezier(.16,1,.3,1)` | arrivals, eyes opening, settling into a pose |
| in-out | `cubic-bezier(.65,0,.35,1)` | out-and-back moves: nod, tilts, gaze shifts |
| spring | `cubic-bezier(.3,1.5,.5,1)` | hop landings and pops |
| sine | `cubic-bezier(.45,0,.55,1)` | breathing, sways, slow loops |
| linear | `linear` | spinners and the talk mouth |

**State changes.**
- Poses on the outer wrappers move with a 320 ms `out` transition.
- Going into sleep or reassure takes 640 ms (in-out and out respectively).
- With reduced motion they take 0 ms.

**Micro-animations** in every eyes-open loop:

| Motion | Spec | Where it is off |
|---|---|---|
| Breathing | `.hm-float` moves 0 → −10 → 0 units over 4.2 s, sine. The shadow scales to .94 in step. | |
| Blink | The eye goes to `scaleY(.08)` and back in 140 ms. Four blinks per 7.7 s at uneven moments, one of them double. | sleep, happy, wink, and whenever lids are at .30 or more |
| Key sway | ±3° about the ring hole, 4.2 s, offset −1 s. | sleep, sad, reassure, companion |
| Mitten drift | ±6 units, 4.2 s, offsets −0.5 s and −0.9 s. | companion |
| Idle gaze wander | On `.hm-look`, 12 s cycle (section 8, idle). | every state except idle |

**Budgets:**
- at most 10 running animations in a loop (8 today) and 20 in a one-shot;
- at most 130 elements;
- at most 40 KB raw and 8 KB gzipped;
- at 6× throttling (`shot.mjs perf`), on average at most 500 ms of main thread per second, and no frame over 33 ms.

**No flashing.**
- No light switches on and off.
- The ring light changes at most once per second.
- Talk changes the mouth's shape, not its brightness.

**Reduced motion** (media query or `.hm-reduced`):
- Every loop and transition stops.
- Each state keeps its pose as static rules: clasped mittens in listen, full dots and a fixed lit arc in think, the card in work, the tilt and closed eyes with fixed z's in sleep.
- Each one-shot shows its peak as a still for `oneshot_ms`: the raised mitten and happy eyes for greet, open eyes and the ring light on for wake.
- The screen is never empty.

## 8. Per-state direction

Units are viewBox units (1024). Gaze (x, y) is a fraction of the 22-unit range, set on `.hm-look`.

### Loops

| State | When | Pose and motion | Eyes | Mouth | Ring, key, effects | Timing |
|---|---|---|---|---|---|---|
| `idle` | Attract by day; between tasks | Upright, mittens low at the sides, breathing | Open pills. Wander: centre 3 s, left (−0.5, 0) 2 s, centre, up-right (0.4, −0.3) 2 s, centre; each move 400 ms | Small smile | Ring light steady at 60%; key sways | Breathing 4.2 s sine; wander 12 s in-out |
| `sleep` | Attract at night | Tilted 5° to the viewer's left, pivoting on the ring centre; slow sway ±1°; mittens tucked 20 units in and down | Closed arcs; no blink | Small relaxed "o" at half size | Ring light off; key still; three z's rise up-right at opacity .7 or less, `--hemy-fx` | Sway and breathing 6.4 s sine; z's 4.5 s each, 1.5 s apart; going in: eyes close over 640 ms, tilt over 1.2 s, first z after 1 s |
| `listen` | Waiting for the guest: home after greet, every question | Leans in (scale 1.03 from the base); mittens clasped in front of the lower body (G8) | Open, 7% bigger, centred; no wander | Small closed smile | Ring light steady at 100%; key sway ±1.5° | Breathing 4.6 s, 5 units; pose change 320 ms out |
| `talk` | Hemy speaks (the UI uses it for 900 ms, then listen) | Upright; the right mitten makes an explaining gesture, 0 → −14° → 0 | Open; blinks as usual | Talk ellipse steps through `scaleY` .35, 1, .55, .9, .4 | Ring light .65 ↔ 1 with the mouth | 1.15 s linear for mouth and light; gesture 2.3 s in-out |
| `think` | Any wait over 300 ms; after every lost-key answer, always the same | Upright and still; mittens low and still | Lids .10; gaze straight up (0, −0.45); both brows up 6 units evenly | Three typing dots replace the mouth (G4) | One bright arc (dash 80/373) runs round the ring; no dots outside the body | Spinner 2.4 s per turn, linear; dots 1.2 s in-out, 0.2 s stagger; going in 180 ms out |
| `work` | Encoding the new key card; longer look-ups | Holds the card prop in both mittens in front of the lower body, tilted −6°; mittens tap the card in turns, ±5 units | Lids .30; gaze down on the card (0, 0.5), scanning ±0.35 | Small closed smile | Fast spinner | Scan 2.4 s in-out; spinner 1.1 s linear; taps 0.46 s in-out, half a cycle apart |
| `reassure` | LIMITED and HUMAN outcomes ("a person will help you") | Settles 6 units lower; left mitten on its chest below the screen, right mitten low | Lids .15 (never more than .2); gaze at the guest (centre); inner brow ends up 4 units | Wide soft smile | Blush at 70%; ring light breathes .5 ↔ .9; key still | 5.6 s sine; going in 640 ms out |
| `sad` | Empathy only ("Oh no, you're locked out") | Droops 10 units; mittens low and a little inward | Lids .25, tilted lower at the outer corners; gaze slightly down (0, 0.25); inner brow ends up | Small, shallow frown (curve depth 24 units at most) | Ring light at 40%; key still; no tears, rain or grey-out | Breathing 5.2 s, 6 units; going in 640 ms in-out |

### One-shots

`oneshot_ms` is the full length of each one.

| One-shot | ms | When | Pose and motion | Eyes | Mouth | Ring, key, effects |
|---|---|---|---|---|---|---|
| `wake` | 1600 | First tap at night; the adapter then chains greet and listen | 0–600: tilt returns to 0 (out). 400–1000: stretch, mittens up 30 units, body `scaleY(1.04)` (in-out). 1000–1600: settle | 0–150: z's out. 150–550: lids go from shut to open (out). One blink at 1200 | Short yawn "o" from 450 to 900, then a small smile | Ring light on over 0–300 (out); key jingle at 1000 |
| `greet` | 1600 | First tap by day; an arrival | Small hop: −14 units at 260 (spring), lands at 520. The right mitten rises beside the face (0–300, out), waves three times ±18° about the wrist (300 ms each), comes down 1200–1600 (in-out) | Happy arcs 200–1200, then pills | Open smile with blush 200–1200, then a smile | Key jingle 1.1 s ease-out |
| `goodbye` | 1900 | The guest is done or leaves | Two slower waves (450 ms each) at shoulder height. Bow: down 14 units and `scaleY(.97)` from 700 to 1100. The ring tips forward 14° from 600 to 1200 (G9) | Happy arcs from 900 | Soft smile | Key jingle |
| `nod` | 450 | Every lost-key answer, always the same | Dip of 14 units at 180, back by 450 (in-out); the shadow scales to .96 in step | Lids .40 at the bottom of the dip | No change | None |
| `happy` | 1200 | A step succeeds ("the last digit lands") | Squash `scale(1.04, .94)` at 120 → hop −28 at 360 (spring) → landing squash at 700 → settled by 1000 | Happy arcs | Open smile with blush; pops `scale(.6 → 1.08 → 1)` (spring) | Mittens up 20°; key jingle; one brass sparkle from 200 to 900 |
| `celebrate` | 2200 | The new key card is ready (not used by the kiosk yet); the adapter then plays happy | Two hops: −36 at 300 and −24 at 1000 (spring); both mittens up; the card prop is raised in the right mitten from 1200 | Happy arcs | Open smile with blush | Eight shapes burst out, up to ±400 units, fading over 1.6 s (out); key jingles twice; ring light full; nothing blinks |
| `point` | 1800 | Showing where the card comes out: down-left of Hemy in the keycard layout. Never during the questions and never at an option | Leans −4° toward it; the left mitten becomes the pointer in 100 ms or less and pokes twice between 600 and 1200 (in-out) | Gaze (−0.6, 0.6) | Soft smile | |
| `wink` | 900 | Rare, playful thanks; never during the questions | Tilt 4° | The right eye becomes a happy arc from 200 to 600 | Lopsided smile | One sparkle by the eye, 200–800 |
| `surprised` | 1000 | Something unexpected and pleasant | Jump −20 at 150 (out), lands at 500 (spring); mittens out | Eyes 15% bigger, lids up; brows up 12 | Round "o" | Three short lines by the head, 0–600; ring light rises once, .6 → 1 → .6 |
| `confused` | 1800 | Speech or input not understood; never as a reaction to a lost-key answer | Tilt 7° and back (in-out); the right mitten scratches beside the head, three times 200 ms | One brow up 8 units; no squint | Wavy mouth | A `?` pops up from 200 to 500 (spring), wobbles ±6° and fades from 1400 to 1800 |

### Overlays and classes

- **`hm-speaking`.** Shows the talk mouth and the ring light pulse on top of any state. The eyes, brows, lids, blush and pose keep their state's mood: sad with speaking still looks sad, and reassure with speaking keeps its blush.
- **`hm-night`.** Changes colours only (section 6). Motion stays the same; sleep is a separate state.
- **`hm-place-hero` / `hm-place-outcome`:** full detail.
- **`hm-place-companion`:** the simplifications in F11.

## 9. The animations asked for, and where they are

| Asked for | Where it is |
|---|---|
| At night he sleeps | `sleep` (the attract loop at night); `wake` on the first tap |
| When he speaks | `talk`, and the `hm-speaking` overlay on any state |
| When he works | `work`, with the key card |
| When he thinks | `think`, with typing dots and the ring spinner |
| Blinking | In every eyes-open state (section 7) |
| Waving | `greet` and `goodbye` |
| Smiling | idle's small smile, `happy` and `celebrate` |
| Sad face | `sad`, as empathy |
| And the rest | `listen`, `reassure`, `nod`, `point`, `wink`, `surprised`, `confused` |

## 10. Privacy and tone

- **During the lost-key questions** Hemy uses only `listen`, `think`, `talk` (or `hm-speaking`) and `nod`. They look exactly the same whatever the guest tapped.
  - None of the other one-shots answers an answer: no `happy`, `sad`, `confused`, `surprised`, `wink` or `point`.
  - There is no gaze wander (F1) and no `lookAt` toward an option.
- **The outcome** is `happy` for success, or `reassure` for LIMITED and HUMAN. `sad` never means "denied".
- **Hemy never looks suspicious or angry.** No single raised brow while thinking, no squint, no narrowed eyes with a flat mouth, no frown deeper than in section 8. Nothing turns red.

## 11. Integration notes

`character.json` for the final rig (fallbacks as in the keytag):

```json
{
  "name": "Hemy", "format": "svg-rig", "src": "hemy.svg", "canvas": [1024, 1024],
  "states": ["idle", "sleep", "listen", "talk", "think", "work", "reassure", "sad"],
  "oneshots": ["wake", "greet", "goodbye", "nod", "happy", "celebrate", "point", "wink", "surprised", "confused"],
  "oneshot_ms": { "wake": 1600, "greet": 1600, "goodbye": 1900, "nod": 450, "happy": 1200,
                  "celebrate": 2200, "point": 1800, "wink": 900, "surprised": 1000, "confused": 1800 },
  "then": { "wake": "greet", "greet": "listen", "celebrate": "happy" },
  "fallbacks": { "celebrate": "happy", "wake": "greet", "goodbye": "greet", "work": "think", "sad": "reassure", "confused": "think" },
  "look_range": 22
}
```

- **No `plate`.** The art reads on both reds.
- **One instance.** The kiosk keeps one Hemy and moves it between slots, so ids cannot clash. Keep the `hm-` prefix anyway.
- **Classes the rig styles:** `hm-state-*`, `hm-play-*`, `hm-speaking`, `hm-night`, `hm-reduced`, `hm-place-*` and, optionally, `hm-lite`. The adapter only adds and removes classes, so the rig may keep classes of its own on the root.
- **For the kiosk role** (outside this folder, so not changed here): `mountCharacter` should remove any `hm-state-*` and `hm-play-*` classes the file ships with before the first `showLoop`. F1 makes the rig safe either way.
- **Night chain timing.** The adapter plays wake and then greet on top of the old loop; the class `hm-state-sleep` stays on until listen. With wake at 1600 ms, the guest reaches listen after 3.2 s. A `setState` during the chain stops whatever was still to come, because of the adapter's token check. The one-shot already playing still runs to its end, so every one-shot must also look right over listen and think.

## 12. Acceptance checks for the finished rig

Serve the whole `hemy/` folder, so the judge can reach both the concepts and the finished rig:

```sh
python3 -m http.server 8014 --bind 127.0.0.1 --directory /home/user/projects/hack-apertus-basel/hemy
cd /home/user/projects/hack-apertus-basel/hemy/design/character/judge
JUDGE_BASE=http://127.0.0.1:8014/design/character/judge/ JUDGE_CONCEPTS=keytag \
JUDGE_FINAL_SVG=/src/web/shared/character/hemy.svg JUDGE_FINAL_JSON=/src/web/shared/character/character.json \
JUDGE_OUT=/tmp/hemy-judge node shot.mjs all
node adapter.mjs keytag final=/home/user/projects/hack-apertus-basel/hemy/src/web/shared/character/hemy.svg,/home/user/projects/hack-apertus-basel/hemy/src/web/shared/character/character.json
```

Stop the server afterwards.

**Pass criteria:**
1. **compare.** At 179 px on both reds, every state can be told apart in a still. In particular idle, listen, talk and work: mittens at the sides, mittens clasped, mouth open, card in hand.
2. **extra.** `greet@sleep` shows no z's and no sleep tilt. `sad+speak` still looks sad. think looks the same before and after `nod`.
3. **reduced.** No empty screen; wake shows open eyes and the ring light.
4. **perf** (6× throttling): the averages and frame times stay within the budgets in section 7.
5. **adapter.** No `WARN`, no page errors, exactly one `hm-state-*` class after the chain, and `lookAt` moves the eyes smoothly.
6. **context.** On the six mock screens Hemy covers no text, and the companion is no smaller than 14u.

## 13. Open points

- **Device.** Frame cost on the temi's Android WebView (Chrome 106) has not been measured. Run `perf.html` on the device at hero size first.
- **Look-alikes.** Check temi's own default face before the pitch. If someone says "EVE", the ring, the key, the brass rim and the pear carry the difference. The keytag notes offer a brass body as a fallback.
- **point direction.** It is fixed toward the lower left, where the card comes out in the keycard layout. If the slot moves, mirror the pointer keyframes.
