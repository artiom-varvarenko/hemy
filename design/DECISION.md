# Hemy robot screen: design decision

Fri 4 Dec 2026, 17:47. Written by the design judge for team SPARK.

This file is binding for the kiosk builder: `src/web/kiosk/`, the values in `src/web/shared/tokens.css`, `src/web/shared/fonts/` and the adapter `src/web/shared/character.js`.
- On interfaces, `docs/CONTRACT.md` wins.
- On look, screen words and motion, this file wins.

All three directions were judged from every screenshot (keycard 48, character 52, signage 50) and from each SPEC.md. Following CONTRACT §11, Hemy was treated as the replaceable character slot.

## 1. Decision

**Winner: keycard** (`design/directions/keycard/`). It gets grafts from **character** and **signage** (section 2).

**The idea.** Every screen is a Swiss poster with a key card in it.
- A flat red field on the left holds the one working thing: Hemy, the passport, the dots of the room number, or the card rising out of its slot.
- The right side holds a few words and the taps, on a strict grid.
- Check-in ends with the guest's card minted and the room number stamped into it.
- A lost key at night ends with a new card that shows `Room •••` and the time it works until, bigger than anything else on the screen.

**Why keycard won**
- Its working object is the subject itself. The key card is what the guest lost and what Hemy gives back, and Basel's Swiss poster typography frames it.
- It is the only direction with one dominant colour in one flat field. Its night version (dark red field, warm black, no white) stays calm in a dark lobby.
- It is the lightest on the temi: flat fields, a small DOM, transform and opacity only, no 3D and no clip-path.

**What it lacked, and is fixed in this file**
- Hemy was a plain black slab.
- The home tiles were empty boxes.
- These screens were missing: LIMITED, typing an answer, "Did you mean", waiting, find booking, and the REPLAY badge.
- The scan copy asked for a glass the temi does not have.
- Day and night followed the flow, not the clock.

**Scores** (1 to 5; the reason for each score is in the judge's report)

| Criterion | Keycard | Character | Signage |
|---|---|---|---|
| 1. Would a jury remember it | 4 | 4 | 5 |
| 2. The idea comes from the subject | 5 | 4 | 4 |
| 3. Calm and legible at 1 a.m., 1 to 1.5 m away | 4 | 4 | 3 |
| 4. The lost-key flow shows no sign of right or wrong | 5 | 5 | 5 |
| 5. Does not look machine-made | 4 | 3 | 4 |
| 6. Runs on Android 6 WebView | 5 | 4 | 3 |
| 7. Same idea across day, night and every screen | 4 | 4 | 3 |
| 8. Extends to the whole hotel assistant | 4 | 4 | 5 |
| **Total** | **35** | **32** | **32** |

## 2. What to take from where

**Base: the keycard mockup.** Copy from `design/directions/keycard/`:
- `style.css`: grid, field, mark, card, slot, keypad, facts, options, ticks
- the SVGs in `index.html`: card, contactless arcs, passport drawing
- the WAAPI code for mint and stamp in `app.js`

**Grafts from character** (`design/directions/character/`; `character.js` has the timer and FLIP code):
1. One Hemy for the whole session, flying between placements. It is driven only through the shared adapter: `setPlacement`, `setState`, `lookAt`.
2. The same reaction to every answer: `think`, then `talk`, then `listen`. Hemy never looks toward the option that was tapped.
3. Home at night: "Lost key" comes first and is the only lit tile. "Check in" drops to a plain tile.
4. Day and night come from `/api/clock` and switch only on attract and home. A `?time=day|night` URL parameter overrides this for demos.
5. The REPLAY badge.
6. The greeting on attract rolls through four languages.
7. Hemy's moods at the key moments:
   - it looks down at the document while "reading" it
   - `happy` when the last digit lands
   - `reassure` on LIMITED and HUMAN

**Grafts from signage** (`design/directions/signage/index.html`, the `<symbol id="p-...">` sprite):
8. Pictograms on a 48-unit grid with square caps, drawn in `currentColor`.
   - Use them on the home tiles, in the facts rows, and next to "Question n" when the question topic is known.
   - Copy only the symbols you use: `p-suitcase`, `p-key`, `p-out`, `p-cup`, `p-calendar`, `p-ask`, `p-passport`, `p-lift`, `p-wifi`, `p-minibar`, `p-bell`, `p-phone`.
9. The check-in route line in the field foot: four stops with short words and one "you are here" marker.
10. A time hint on each home tile, in Archivo numerals, never monospace. The signage mock's "06:30–10:30" came out with slashed zeros.

**Not taken**
- From signage: the signpost home, one colour per flow, the navy night, the split-flap and the door (3D rotations).
- From character: the tram green and persimmon palette, and the pill buttons.
- From keycard: red primary buttons by day. The day accent is now black (section 3).

## 3. Colour

The colours work like a Swiss poster triad:
- **Dominant:** red, in one flat field from edge to edge.
- **Supporting:** paper and white.
- **Sharp accent:** black, the colour of the key card and of the one button you press.

Night is the same idea for a dark lobby. The field turns deep red, the paper turns warm black, nothing is white, and the one lit thing is the primary button.

### 3.1 `src/web/shared/tokens.css`: replace the values (the names stay)

```css
/* Hemy design tokens. NAMES ARE FIXED by docs/CONTRACT.md; values from design/DECISION.md (keycard).
   Chrome 106: hex and rgb only, no oklch(), no color-mix(). */
@font-face {
  font-family: "Archivo";
  src: url("/static/shared/fonts/Archivo-var-latin.woff2") format("woff2");
  font-weight: 100 900; font-stretch: 62% 125%; font-style: normal; font-display: block;
}
@font-face {
  font-family: "Instrument Sans";
  src: url("/static/shared/fonts/InstrumentSans-var-latin.woff2") format("woff2");
  font-weight: 400 700; font-stretch: 75% 100%; font-style: normal; font-display: block;
}
:root {
  /* colour: day (07:00-22:00): Swiss red field, warm paper, black */
  --c-ground: #F2F1EE;     /* paper: the work column */
  --c-ink: #151313;        /* text */
  --c-ink-soft: #5C5653;   /* secondary text: 6.4:1 on ground, 5.4:1 on surface */
  --c-line: #D3CFC9;       /* 2px table rules (kiosk input edges use --c-ink-soft) */
  --c-surface: #E2DFDA;    /* options, keys, secondary buttons, tiles */
  --c-field: #DA291C;      /* Swiss red, the dominant field */
  --c-field-ink: #FFFFFF;  /* text on the field and on the accent: 4.9:1 on red */
  --c-support: #FFFFFF;    /* light counter-colour on the field: selected language, outlines */
  --c-accent: #151313;     /* the one primary action: the black of the key card */
  --c-ok: #1E7144;         /* ops and door pages only, never on the kiosk */
  --c-warn: #8A5300;       /* ops and door pages only */
  --c-stop: #A3190F;       /* ops and door pages only */
  --c-focus: #151313;
  /* type */
  --f-display: "Archivo", "Helvetica Neue", Arial, sans-serif;
  --f-text: "Instrument Sans", "Helvetica Neue", Arial, sans-serif;
  --f-mono: ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace;  /* staff/audience only, never the kiosk */
  --fs-1: 16px;   /* small print, ops pages only */
  --fs-2: 22px;   /* S on other pages; the kiosk scales it (section 5) */
  --fs-3: 30px;   /* M */
  --fs-4: 44px;   /* ops only */
  --fs-5: 64px;   /* L */
  --fs-6: 120px;  /* XL numerals */
  /* space, shape */
  --s-1: 4px; --s-2: 8px; --s-3: 12px; --s-4: 16px; --s-5: 24px; --s-6: 32px; --s-7: 48px; --s-8: 72px;
  --r-1: 6px; --r-2: 10px; --r-3: 22px;
  --tap: 88px;
  /* motion */
  --e-out: cubic-bezier(.16, 1, .3, 1);
  --e-in-out: cubic-bezier(.65, 0, .35, 1);
  --e-spring: cubic-bezier(.3, 1.5, .5, 1);
  --d-fast: 180ms; --d-mid: 320ms; --d-slow: 640ms;
}
/* night (22:00-07:00, from /api/clock): the same idea in a dark lobby; no white surface anywhere */
:root[data-time="night"] {
  --c-ground: #171211;     /* warm black */
  --c-ink: #ECE3DB;
  --c-ink-soft: #A3958C;   /* 6.4:1 on ground */
  --c-line: #3A2E2B;
  --c-surface: #2B2220;
  --c-field: #4A0F0C;      /* night red */
  --c-field-ink: #F3E7DE;  /* 12.7:1 on the field, 4.7:1 on the accent */
  --c-support: #F3E7DE;
  --c-accent: #C02E1E;     /* the one lit button */
  --c-ok: #5FBF86;         /* night ok/warn/stop: text only (light text on them fails) */
  --c-warn: #E0A64A;
  --c-stop: #F08A7E;
  --c-focus: #ECE3DB;
}
@media (prefers-reduced-motion: reduce) {
  :root { --d-fast: 0ms; --d-mid: 0ms; --d-slow: 0ms; }
}
```

### 3.2 Kiosk-only colours (in `kiosk.css`, not in tokens)

```css
body.kiosk {
  --k-card: #151313; --k-card-ink: #FFFFFF; --k-card-mark: #DA291C; --k-card-edge: rgba(255,255,255,0);
  --k-slot: #8E1A11; --k-doc: rgba(255,255,255,.34); --k-sheen: rgba(255,255,255,.16);
  --hemy-body: #FFFFFF; --hemy-ink: #151313; --hemy-accent: #151313;   /* tint for the character, if its SVG reads them */
}
:root[data-time="night"] body.kiosk {
  --k-card: #0C0A0A; --k-card-ink: #E8DDD4; --k-card-mark: #C02E1E; --k-card-edge: rgba(243,231,222,.14);
  --k-slot: #1A0504; --k-doc: rgba(243,231,222,.30); --k-sheen: rgba(243,231,222,.10);
  --hemy-body: #E6D8CE; --hemy-ink: #0C0A0A; --hemy-accent: #C02E1E;
}
```

### 3.3 Contrast (WCAG ratio, computed)

| Pair | Day | Night |
|---|---|---|
| ink on ground | 16.4 | 14.7 |
| ink-soft on ground / on surface | 6.4 / 5.4 | 6.4 / 5.4 |
| field-ink on field | 4.9 (kiosk text on red is always ≥ 22 px) | 12.7 |
| field-ink on accent | 18.5 | 4.7 |
| field on support (selected language) | 4.9 | 12.7 |
| accent against ground (button edge) | 16.4 | 3.2 |
| accent against field (black button on red) | 3.8 | 2.7, so never put the accent on the night field |
| ok / warn / stop on ground | 5.3 / 5.6 / 6.9 | 8.2 / 8.6 / 7.6 |

### 3.4 Rules
- At most one accent button per screen, always bottom-right.
- Red text on paper only at 24 px bold or larger (4.3:1).
- The kiosk never uses `--c-ok`, `--c-warn` or `--c-stop`. LIMITED is not "warn" and HUMAN is not "stop".
- Never animate a colour. Day and night switch instantly, and only on attract or home (section 10).

## 4. Fonts

Copy these files from `design/directions/keycard/fonts/` into `src/web/shared/fonts/`:
- `Archivo-var-latin.woff2` (90 KB): weight 100–900, width 62–125%. It is identical to `signage/fonts/archivo-latin.woff2` (checked with `cmp`).
- `InstrumentSans-var-latin.woff2` (57 KB): weight 400–700, width 75–100%.
- `OFL-Archivo.txt` and `OFL-InstrumentSans.txt`.

The `@font-face` rules are at the top of the tokens block above, so every page gets the same faces. In `kiosk/index.html`, preload both files with `<link rel="preload" as="font" type="font/woff2" crossorigin>`.

**Glyph coverage** (checked with `fc-query`)
- Covered: every en/de/fr/it letter, « », – —, ‘ ’ “ ” „, •, …, €, ↑ and ↓.
- Not covered: → ← ⌫. Draw arrows in SVG, and write "Delete" as a word.
- No-break space U+00A0 is present.

| Use | Face | Width | Weight | Leading | Tracking |
|---|---|---|---|---|---|
| XL numerals: clock, room, validity, night number | Archivo, `tabular-nums` | 108–110% | 760–780 | 0.82 in the card, 0.9 elsewhere | −0.04em in the card, −0.02em elsewhere |
| L: headlines, tile titles, "Room", "Question 2" | Archivo | 100% | 640 | 1.05 | −0.02em |
| L: keypad digits | Archivo | 110% | 700 | 1 | 0 |
| M: body, facts values, options, buttons | Instrument Sans | 100% | 450 (body), 600 (options, buttons) | 1.3 (1.15 in options) | 0 |
| S: labels, notes, language names, badge | Instrument Sans | 100% | 450 | 1.3 | 0 |
| The mark "■ Hotel **Apertus** Basel" | Instrument Sans; "Apertus" in Archivo | 125% for "Apertus" | 700 for "Apertus" | 1 | −0.01em |

## 5. Type scale and the unit

**One unit, frozen.** The unit `u` is 1/100 of the 16:10 canvas. JavaScript sets it in px and freezes it while a text field has focus, so the Android keyboard (which shrinks the height) never rescales the page:

```js
function setUnit() {
  const a = document.activeElement;
  if (a && (a.tagName === 'INPUT' || a.tagName === 'TEXTAREA')) return;  // keyboard open: keep the old unit
  const r = document.documentElement.style;
  r.setProperty('--u', (Math.min(innerWidth / 100, innerHeight * 1.6 / 100)).toFixed(2) + 'px');
  r.setProperty('--h', innerHeight + 'px');  // screens use height: var(--h), never 100vh
}
setUnit(); addEventListener('resize', setUnit);
```

**Four sizes** (the kiosk scales the shared names; other pages keep the px values):

```css
:root { --u: min(1vw, 1.6vh); --h: 100vh; }   /* fallback until JS runs */
body.kiosk {
  --fs-2: max(22px, calc(1.45 * var(--u)));   /* S */
  --fs-3: max(24px, calc(1.9 * var(--u)));    /* M */
  --fs-5: calc(4 * var(--u));                 /* L */
  --fs-6: calc(15 * var(--u));                /* XL; attract clock 17u; numerals in the card scale with the card */
  --tap: max(88px, calc(6.9 * var(--u)));
  --m: calc(4 * var(--u)); --g: var(--u); --r: calc(.7 * var(--u)); --split: 40vw;
}
```

| CSS viewport | u | XL 15u (clock 17u) | L 4u | M | S | tap |
|---|---|---|---|---|---|---|
| 1920×1200 | 19.2 | 288 (326) | 77 | 36 | 28 | 132 |
| 1920×1080 | 17.3 | 259 (294) | 69 | 33 | 25 | 119 |
| 1280×800 | 12.8 | 192 (218) | 51 | 24 | 22 | 88 |
| 1280×720 | 11.5 | 173 (196) | 46 | 24 | 22 | 88 |

`--fs-1` and `--fs-4` are never used on the kiosk.

**Rules**
- Sentence case everywhere.
- Break headlines by hand. In fixed strings, use `<br>` or a no-break space before the last word. In API text, join the last two words with U+00A0 before setting `textContent`. (Chrome 106 has no `text-wrap: balance`.)
- Numerals are always Archivo.
- No kiosk text below 22 px.

## 6. Grid, space, shape

**Columns**
- Every screen except attract has two columns: the field (`40vw`) and the work column (`1fr`).
- Attract is all field.

**Spacing and shapes**
- Margin `--m` 4u. Gutter `--g` 1u. Radius `--r` 0.7u, which echoes the card corner. Tap height `--tap`.
- No shadows. The one exception is the night card's 1 px inner edge (`--k-card-edge`).

**The field**
- The mark sits top-left at 4u/4u.
- Field content starts at 8u.
- Foot items end 4u above the bottom.
- Hemy's corner slot is flush right at 4u and top at 4u.

**The work column**
- Headline top at 4u. Everything is flush left.
- The button row sits at the bottom (`margin-top: auto`): secondary buttons at the left, the primary at the right end.
- Headlines are at most 52u wide and body text at most 56u.
- Option grids, keypad, tiles and facts tables use the full width.

**16:9**
- `u` is limited by the height, so every vertical position in `u` is the same as at 16:10.
- The field becomes 44.4u wide and the work column 66.7u. The extra width goes to the grids, never to empty margins.

**The tightest case is 1280×720**
- S and M sit at their px floors and taps at 88 px.
- Check every screen there: the question headline gets at most 3 lines, facts tables at most 5 rows, option rows at least 88 px.

## 7. Motion

Animate only `transform` and `opacity`.
- Never animate colour, size, `top`/`left`, `clip-path`, `filter` or `box-shadow`, and use no 3D.
- Every animation ends at the element's CSS state, so with motion off each screen is complete at rest. WAAPI uses `fill: 'backwards'` or `'none'`.
- Under `prefers-reduced-motion`:
  - the duration tokens become 0
  - JavaScript checks `matchMedia('(prefers-reduced-motion: reduce)')` and skips every WAAPI call and loop
  - cards appear in their final position, and the greeting stops in the chosen language

| Name | Trigger | Duration, delay | Easing | Properties |
|---|---|---|---|---|
| rise-in | each `[data-in]` element when a screen shows | 520 ms, delay 120 + 70 ms × index (at most 6 steps) | `--e-out` | translateY 2u→0, opacity 0→1 |
| screen-out | leaving a screen | 160 ms | ease-in | opacity 1→0 |
| press | any button, option, key or tile | 90 ms | ease-out | `:active` scale 0.97 (keys 0.96) |
| pick | an answer option is tapped | instant class swap, held 180 ms | none | the option turns ink with ground text; all input is locked |
| away | after pick | 220 ms | cubic-bezier(.4, 0, 1, 1) | question block translateX 0→−4u, opacity 1→0 |
| think | between an answer and the next screen | at least 700 ms, the same for every answer, "I don't know" included | none | Hemy `think`; "One moment." rises in after 1500 ms |
| deal | the next question | 460 ms; options stagger 40 ms | `--e-out` | translateX 6u→0, opacity 0→1 |
| tick-fill | question n is dealt (never on an answer) | 320 ms | `--e-out` | the n-th tick fill, scaleX 0→1 |
| route-step | a check-in step is done | 480 ms | `--e-in-out` | the "you are here" marker translateX to the next stop |
| pop | a digit is typed | 220 ms | `--e-spring` | the dot, scale 0→1 |
| caret | keypad waiting | 1100 ms loop, `steps(1)` | none | opacity |
| sweep | mock document read | 1600 ms, alternating; at least one pass (1200 ms) | ease-in-out | scan bar translateY |
| mint-up | key screens: check-in key, FULL, LIMITED | 1000 ms, delay 250 ms (lost key: 1100 ms, delay 300 ms) | `--e-out` | card translateY 108%→8% inside the slot clip |
| stamp | numerals after mint-up | 320 ms each; from 1100 ms with 120 ms stagger (check-in), or from 1300 ms with 80 ms stagger (lost key) | `--e-spring` | scale 1.5→1, opacity 0→1 |
| sheen | after the stamp | 900 ms, delay 1500 ms | ease-in-out | a solid `--k-sheen` band, translateX −190%→280% (no gradient) |
| arcs | FULL and LIMITED, after the stamp | 1500 ms × 3, 150 ms stagger | ease-in-out | contactless arcs, opacity 1→0.2→1 |
| hemy-flight | Hemy changes placement | 600 ms | `--e-in-out` | FLIP: `#hemy` translate + scale |
| sheet-in | "Type my answer" opens | 320 ms | `--e-out` | translateY 3u→0, opacity 0→1 |
| greet-roll | attract, every 3200 ms | 320 ms | `--e-out` | old line: opacity →0, translateY 0→−1u; new line: opacity 0→1, translateY 1u→0 |
| clock-tick | the minute changes on attract | 240 ms | `--e-out` | the changed digit, scale 1.12→1 |

### Hemy choreography (adapter calls)

| Moment | Placement and size | State | `lookAt` |
|---|---|---|---|
| Attract | `hero` 28u, centred in the right half; baseline on the language row | `idle` (`sleep` at night if the art has it) | none |
| First tap | flies to the home slot (600 ms) | `greet`, then `listen` | toward the tap point |
| Home | `hero` 28u in the field, under the mark | `listen` | toward a tapped tile for 340 ms, back after 1.2 s |
| Check-in screens, lost-key room | `companion` 14u, field top-right corner | `listen` | toward the work column (0.7, 0.1) |
| Waiting for the server or Apertus, over 300 ms | unchanged | `think` | none |
| Hemy's own text appears (greeting, question, answer) | unchanged | `talk` for 900 ms, then `listen` | none |
| Document read | corner | `think` | down at the document (−0.4, 0.8) |
| Check-in key | corner | `happy` when the last digit lands (about 1.7 s) | down at the card |
| Lost-key questions | `hero` 28u in the field (the porter asking) | `listen`; on a tap: `think` (at least 700 ms), `talk`, `listen`. Identical for every answer | fixed toward the question; never toward the tapped option |
| FULL | corner | `happy` when the time lands (about 1.9 s) | down at the card |
| LIMITED | corner | `reassure` | down at the card |
| HUMAN, unknown room, locked, night-manager button, any error | `outcome` 26u, centred in the field | `reassure` | none |
| Ask Hemy | `hero` 28u in the field | `listen`, `think`, `talk` | none |
| Done, idle timeout | back to the attract hero | `idle` | none |

Notes on placements:
- At 1280×800 the sizes are 358 px (hero), 179 px (companion) and 333 px (outcome), which match the ranges in CONTRACT §11.
- On the key screens the card is the outcome picture, so Hemy stays in the corner there. The `outcome` placement is for the hand-over.

## 8. Components

**Buttons**
- **Primary:** background `--c-accent`, text `--c-field-ink`.
- **Secondary:** background `--c-surface`, text `--c-ink`.
- **On the field:** 2 px outline in `--c-support`, text `--c-field-ink`. Selected: `--c-support` fill with `--c-field` text.
- All buttons: height `--tap`, padding 0 2.2u, radius `--r`, M weight 600, text left-aligned.
- A label may wrap to 2 lines at leading 1.1. Never clip or ellipsise it.
- Press: scale 0.97. Disabled: opacity 0.4. No hover states.

**Answer options**
- Look: `--c-surface` with ink M 600, padding 0 2.2u, radius `--r`, left-aligned and vertically centred.
- Layout: a grid of 2 columns with equal rows (`grid-auto-rows: 1fr`), each row at least `--tap`, gutter 1u.
- Order and content:
  - Use the API order. "I don't know" (`dk`) comes last and looks exactly like the others.
  - With an odd count, the last row has one cell on the left. Never stretch or restyle it.
- Not allowed: radio rings, ticks, colours or icons.
- Long labels wrap. Never truncate.

**Keypad**
- 3 × 4 keys: 1–9, then Delete (a word), 0, Continue (accent).
- Continue is disabled below 3 digits. At most 4 digits.
- Digits use Archivo L at width 110%, weight 700, on `--c-surface`. Every key is at least `--tap` high.
- The typed room appears only as dots in the field: 6u circles in `--c-field-ink`, followed by a 0.6u × 8u caret.

**Key card** (`.card`, ID-1 portrait)
- Shape: width w, height 1.585w, radius 0.058w, padding 0.075w. Colours from `--k-card` / `--k-card-ink`, plus the night edge.
- Top: the mark (square in `--k-card-mark` plus "Apertus") and the contactless arcs.
- Middle: the label in S at opacity 0.72, then the numerals at 0.44w for 3 digits or 0.30w for a time.
- Foot: S or M.
- Variants:
  - **blank** during check-in: no number; the name and dates appear at the form step
  - **room** at the check-in key: "214"
  - **time** for FULL ("11:00") and LIMITED ("07:00"), with the foot "Room •••": always three dots, whatever the number of digits
- Slot: the card sits in a `.mint` clip (`overflow: hidden`) above a `--k-slot` bar that is 2u high and 2u wider than the card.
- Sizes and positions (they leave at least 3u between Hemy's corner slot, which ends at 18u, and the card):
  - **Key screens** (check-in key, FULL, LIMITED): 24u wide, left at 4u. The slot top is 6u above the bottom edge, and the card rises out of it with 8% left inside.
  - **Check-in steps** (blank card, or the card with name and dates): 20.5u wide, standing from 20u, no slot. The route sits below it in the field foot.

**Hemy** (`#hemy`)
- One element in a fixed layer above the screens, with `pointer-events: none`.
- Each screen declares its slot with a body class: `hemy-hero-attract`, `hemy-hero-field`, `hemy-corner` or `hemy-outcome`. The kiosk measures the slot and FLIPs `#hemy` to it.
- Tint: the character sits on the red field, so set `--hemy-*` (section 3.2).
- Fallback plate: if the shared art does not read on `#DA291C` or `#4A0F0C`, set `data-plate="card"`. The art then sits on a `--k-card` rounded card.
- Built-in placeholder (in `character.js`, used when `character.json` is missing): keycard's face card, a black ID-1 card with two pill eyes in `--k-card-ink`.
  - Idle: blink every 5.2 s (scaleY 1→0.08→1, closed 3% of the cycle) and glance every 9 s (±6%).
  - `listen`: eyes translateX 9%.
  - `think`: eyes translateY −10%, slow blink every 6.5 s.
  - `happy`: eyes scaleY 0.45 and translateY −6%, plus one 300 ms hop of the card, −4%.
  - `reassure`: eyes scaleY 0.8 and translateY 4%, slow blink. Never squash the eyes below 0.8 here: it reads as sad.

**Progress**
- **Lost key:** `.ticks` in the field foot. Six pills, each 3.2u × 1.2u with a 2 px `--c-field-ink` outline. Filled count = n, the number of the question being shown. Nothing else ever moves them.
- **Check-in:** `.route` in the field foot. A 2 px line at 40% opacity with four stops: Booking, ID, Form, Key (Buchung, Ausweis, Formular, Schlüssel; Réservation, Pièce d'identité, Formulaire, Clé; Prenotazione, Documento, Modulo, Chiave). Done stops are filled; the current stop is a ring, and its word is weight 600. No numbers.

**Facts table** (`.facts`)
- Label: S in `--c-ink-soft`, in a 12u column (14u in German and French).
- Value: M; it may wrap to 2 lines. The key part (password, room) is weight 600.
- 2 px `--c-line` rules between rows and below the last row. Row padding 1.2u.
- An optional pictogram of 2.4u sits before the label.

**Home tiles**
- Title L at the top-left, detail S at the bottom-left, pictogram 4u at the bottom-right in `currentColor`.
- Colours:
  - Day: "Check in" and "Lost key" in `--c-field` with `--c-field-ink` text. The rest in `--c-surface`.
  - Night: "Lost key" in `--c-accent`. The rest in `--c-surface`.

**Language switch**
- Full names in their own language: English, Deutsch, Français, Italiano. Never flags.
- Attract: four on-field outline buttons in one row.
- Home: a 2×2 grid of on-field buttons in the field foot.
- Selected: support fill with field text.
- The language is chosen on attract or home only. Flows keep it.

**REPLAY badge**
- Shown when `/api/health` `mode` is `"replay"`. Text: "Replay mode", "Wiedergabemodus", "Mode rejeu", "Modalità replay".
- S in a pill:
  - on ground: 2 px `--c-ink` outline with ink text
  - on the attract field: `--c-support` fill with ink text
- Position: 1u from the top and 4u from the right, so it sits in the margin above the headline. `pointer-events: none`.

**Waiting line**
- "One moment." in S `--c-ink-soft`, under the question area. It rises in after 1.5 s of waiting.
- Identical for every answer.

**Type sheet**
- It covers the work column only, in the ground colour. The field stays.
- Top to bottom:
  - the question, M in `--c-ink-soft`
  - the input (height `--tap`, M, 2 px `--c-ink-soft` edge) with "Send" (accent) on the same row
  - "Back to the answers" (secondary)
- All of it sits in the top half of the screen, which stays visible when the keyboard opens.

**Confirm view**
- `confirm.text` from the API, in L.
- "No, show the answers" (secondary, left) and "Yes" (accent, right). "Yes" sends `confirm.option_id`.

## 9. Screens

In each screen below, **field** is the left 40vw and **work** is the right column. All sizes are in `u`. At 16:9 the vertical positions are the same and only the widths grow (section 6).

### Attract (all field)
- Field, left side, top to bottom:
  - the mark
  - the clock: XL 17u at top 9u, hotel time from `/api/clock` `now`
  - from 34u, the greeting in L, "Hello, I'm Hemy.", and under it, in M, "Tap anywhere to start."; both lines roll through the four languages
  - at the bottom-left, the four language buttons
- Night greetings: "Good evening", "Guten Abend", "Bonsoir", "Buonasera".
- Hemy: hero, in the right half.
- A tap on a language button opens home in that language. Any other tap opens home in the last-used language (English by default).
- At 16:9 the clock and Hemy simply move further apart.

### Home
- Field: mark; Hemy hero 28u from 8u; the 2×2 language grid in the foot.
- Work:
  - the headline "How can I help?"
  - six tiles in 2 columns × 3 rows, filling the rest
- Tile order:
  - Day: Check in, Lost key, Check out, Breakfast, Book, Ask Hemy.
  - Night: Lost key, Check in, Ask Hemy, Breakfast, Check out, Book.
- Tile details:
  - Check in: "Your key in about 2 minutes"
  - Lost key: "Back into your room, day or night"
  - Check out: "Any time until 11:00"
  - Breakfast: "06:30–10:30" plus the place
  - Book: "A table, the spa or a taxi"
  - Ask Hemy: "Wi-Fi, parking, the city"
- Tonight, "Check out", "Breakfast" and "Book" open the Ask screen preset to that topic.

### Check-in: find the booking
- Field:
  - the mark
  - Hemy in the corner
  - the blank card (20.5u, from 20u): mark, arcs, label "Your key", no number
  - the route, at "Booking", in the foot (54u to 58.5u)
- Work:
  - headline "Let's find your booking."
  - the input ("Surname or booking code") with "Search" (accent) on one row
  - up to 3 matches as option cards: "L. Meier", with "Fri 4 – Sun 6 Dec · 2 nights · Double, courtyard" below in S
  - if nothing is found: "I can't find that booking." in M; the input stays
  - bottom-left: "Back" and "I have no booking" (walk-in)
- Tapping a match continues.
- "Search" blurs the input, so the keyboard closes and the matches show. The input sits in the top half, which the keyboard never covers.

### Check-in: walk-in
- Work:
  - headline "Welcome. A few details first."
  - the first-name input
  - two rows of paired choices (label S, buttons M): Nights 1/2/3 with Adults 1/2, then Children 0/1/2 with Breakfast Yes/No
  - "Back" at the left and "Continue" (accent) at the right
- Send `participant: null`. The desk handles participant codes.

### Check-in: document (the mock scanner)
- Field:
  - the mark
  - Hemy in the corner
  - the passport drawing (23u × 32.5u, from 20u): 2 px field-ink outline, bars and machine-readable zone in `--k-doc`, no photo area; the scan bar sweeps during the read
  - the route, at "ID"
- Work:
  - headline "Which document do you have?"
  - two option cards: Passport and ID card, each with its pictogram
  - a note in S, `--c-ink-soft`: "In this demo I read a sample document. No camera is used and no picture is kept."
- After a tap: `think` and a sweep of at least 1.2 s. Then the headline becomes "Is this you?" and a facts table shows:
  - Surname, Given names, Nationality, Date of birth
  - Document: "••••• 4821, valid to 03/2031"
  - Buttons: "Back" and "That's me" (accent).
- Never open the camera and never ask for a real document.

### Check-in: registration and notice
- Field: the card (20.5u) now carries the name and dates; the route is at "Form".
- Work:
  - headline "Please check your registration."
  - a facts table with four rows, which fits 1280×720:
    - City and Country (inputs) come first, in the top half that the keyboard never covers
    - Purpose (Leisure | Business)
    - one read-only row, "From your document", for example "Lena Meier, Switzerland, born 12 March 1988"
  - the notice in S, at most 2 lines: "Swiss law asks hotels to register every guest. I pass this form to the hotel and keep no copy of your document."
  - "Back", and "Confirm and get my key" (accent). This button sends `notice_ack: true`.

### Check-in: key
- Field:
  - Hemy in the corner, looking down at the card
  - the card (24u) mints up from the slot: label "Room", "214" stamped in, foot "Valid until Sun 6 Dec, 11:00", then the sheen
  - no route on this screen: the card takes the whole height
- Work:
  - headline "Welcome, Lena.<br>Your room is ready."
  - a facts table:
    - Room: 214, the floor and the way to the lift
    - Wi-Fi: network and password
    - Breakfast
    - Check-out
    - Your key: "Hold it to the lock until the light turns green."
  - "Ask Hemy something" (secondary) and "Done" (accent)
- The room number shows here only because the guest alone uses the screen. A real card never carries it.

### Ask Hemy
- Field: Hemy hero.
- Work:
  - headline "What would you like to know?"
  - four suggestion buttons in 2×2: Breakfast, Wi-Fi, Taxi, Late check-out
  - the input with "Ask" (accent)
  - the answer in M (`textContent`, at most 6 lines)
  - buttons from `actions` (secondary), which call `/api/assistant/request` and show its `confirmation`
  - "Done" at the bottom-left
- Waiting can last up to 12 s. Past that, show the fixed line "I can't answer that right now. The night manager can help."

### Lost key: room
- Field:
  - the mark
  - Hemy in the corner, looking at the keypad
  - "Room" in L at 22u
  - the dots with the caret
  - "Shown as dots, so nobody behind you can read it." in S
  - the foot: "Back" and "Night manager" (on-field buttons)
- Work:
  - headline "Which room is yours?"
  - in M, `--c-ink-soft`: "Type the number on your door. Then I'll ask a few things about your stay."
  - the keypad, filling the rest

### Lost key: question
- Field:
  - the mark
  - Hemy hero 28u from 8u
  - "Question 2" in L at 39u
  - "About your stay, never about you." in S. For the first question only, show the start `greeting` here instead: S, at most 3 lines, falling back to the fixed line if it is longer than 140 characters.
  - the ticks in the foot
- If the payload carries `family` (section 12), show a 6u family pictogram before "Question 2". Only `minibar` exists today. Leave it out for any family without a pictogram.
- Work:
  - the question in L, at most 3 lines
  - the `hint` in M when `retry` is true
  - the options, filling the rest
  - bottom-left: "Type my answer" and "Talk to the night manager"
- This screen has no accent button: every option is an action.
- After a tap: pick, away, think, deal (section 7). The deal waits for both the reply and the 700 ms minimum. Double taps are ignored.

### Lost key: type sheet and confirm
- See section 8.
- A free answer may come back as one of four things:
  - `confirm`: show the confirm view
  - a question with `retry: true`: show the options again with the hint
  - the next question
  - a result (Apertus may lower the outcome to HUMAN)
- "No, show the answers" returns to the same question.

### Lost key: FULL
- Field:
  - Hemy in the corner
  - the night card (24u) mints up: label "New key, valid until", the time "11:00" stamped in, "Sunday 6 December", foot "Room •••"
  - then the arcs
- Work:
  - the API `title` in L and `message` in M (`--c-ink-soft`, at most 3 lines)
  - a facts table:
    - Your door: "Hold the card to the lock until the light turns green."
    - Your old card: "It no longer works."
    - Check-out: the date, by 11:00
  - "Good night" (at night) or "Done" (by day), as the accent

### Lost key: LIMITED
- The same layout as FULL.
- Card label "Tonight only, until", the time "07:00".
- Hemy shows `reassure`.
- Facts:
  - Your key: "Works until 07:00."
  - A message: "We sent "Was this you?" to the e-mail of the booking."
  - In the morning: "Please show your ID at the desk."
- No warning colour and no warning words.

### Lost key: HUMAN
This one screen covers a refusal, an unknown room, a locked room, the night-manager buttons and any error.
- Field: Hemy at `outcome` 26u, centred.
- Work, from fixed strings only (never the API `title`/`message`), so every cause gives the same bytes:
  - headline: "The night manager will help you."
  - in M, `--c-ink-soft`: "This is routine when I can't be sure on my own. Nothing is wrong."
  - a facts table:
    - Meanwhile: "Please take a seat in the lobby. Someone is on duty all night."
    - Night number: Archivo numerals (width 108%, weight 760) at L size, from `night_number` or the built-in constant `+41 61 555 01 23`
  - "Back to start" (secondary, bottom-right)
- Never show the typed room.

### 16:10 and 16:9, screen by screen

At 16:9, `u` is set by the height, so every vertical position above holds at both ratios. What changes is the width, and the px floors at 1280×720.

| Screen | 16:10 (1920×1200, 1280×800) | 16:9 (1920×1080, 1280×720) |
|---|---|---|
| Attract | Clock 17u at the left. Hemy 28u centred in the right half; its baseline is the language row's bottom (58.5u) | The same. The gap between the clock and Hemy grows by about 11u. Check that "23:59" and Hemy do not touch at 1280×720 |
| Home | Field: Hemy 28u (8u to 36u), language grid 2×2 (about 44u to 58.5u). Tiles about 25.5u wide | Tiles about 31u wide; tile details stay on one line. At 1280×720 the tiles are about 178 px high |
| Find booking, walk-in | Blank card 20.5u from 20u; route 54u to 58.5u. The work column holds the input row, at most 3 matches and the bottom row | The input row stops at 56u. The walk-in keeps its two paired choice rows. Both fit at 1280×720 (about 685 px used) |
| Document | Passport 23u × 32.5u from 20u | The field gains 4.4u to the right of the passport. Leave it as flat field |
| Registration | Four facts rows | The same. 1280×720 is the limit, so add no more rows |
| Check-in key | Card 24u in the slot. Five facts rows | At 1280×720, values may wrap to 2 lines and the facts still fit above the buttons |
| Room | Keypad rows about 120 px (1280×800) | Keypad rows about 112 px at 1280×720 |
| Question | 3-line question plus options; option rows at least 88 px | At 1280×720, a 3-line question with a hint still fits (about 712 px). If an Apertus question would need a fourth line in L, set that question in M at weight 600 instead. Never let it push the options |
| FULL, LIMITED | Card 24u; title, message and 3 facts rows | The same. The extra width goes to the facts values |
| HUMAN | Hemy 26u centred in the field | The same; Hemy stays centred in the wider field |

### Later screens (template, not built tonight)
- **Check out:** the card slides back into the slot (mint-up in reverse); the bill is a facts table; "Check out" is the accent.
- **Breakfast:** the field shows XL "06:30" above "10:30"; the facts are where, included or price, and until when.
- **Book:** an option grid (Table, Spa, Taxi, Wake-up call), then a 2×3 grid of times, then a confirmed booking card minted from the slot with its time in XL numerals. Every confirmed thing becomes a card.

## 10. Behaviour

- **Day and night**
  - Poll `/api/clock` every 60 s and set `data-time` on `<html>`.
  - Apply a change only when attract or home is showing, never mid-flow.
  - `?time=day|night` overrides the clock.
- **Language**
  - Send `lang` with every API call.
  - Fixed strings live in the kiosk's string table in en/de/fr/it, using the polite forms (Sie, vous, Lei).
  - API text goes into the page only through `textContent`.
- **Idle**
  - 90 s without a tap in a flow: call `/api/lostkey/{sid}/cancel` if a session is open, then go to attract.
  - 60 s on an outcome screen: go to attract.
- **Errors:** retry once after 1 s, then show the HUMAN screen. Never show a raw error.
- **The night-manager buttons:** call `/cancel`, then show the HUMAN screen.
- **Checks before handing over**
  - Playwright shots at 1280×800, 1920×1200, 1920×1080 and 1280×720, day and night, in en and de.
  - The overflow, text-size and tap-size checks from `keycard/shot.mjs`.
  - Reduced-motion shots.
  - The leak check: answer the same question once with a right option, once with a wrong one and once with "I don't know". The think frame and the next screen must be identical apart from the question text.

## 11. Do not

**Never leak the lost-key result**
- No room number and no guest name anywhere in the lost-key flow after the keypad.
- No sign of right or wrong: no colour, tick, sound, Hemy mood, glance, timing, wording or progress change that depends on the answer. "I don't know" looks like every other option.
- No message that the room is not known. Unknown rooms get the same flow and the same HUMAN screen.
- No score, bits or evidence on the kiosk.

**Never alarm the guest**
- No red-alert hand-over and no final "no". Every end offers the night manager.
- Never use the words wrong, failed, denied, rejected, verification or suspicious.

**No data about the guest**
- No camera, no photo, no face, no voice: no `getUserMedia`, `speechSynthesis` or `SpeechRecognition`.
- Never ask a real person for a real ID. The demo document is a sample, and the screen says so.
- Nothing to memorise, and no phone needed: the night number is a backup, not the route.

**No machine marks**
- No tracked-caps or monospace eyebrows.
- No lines above headlines.
- No 01/02/03 numbering.
- No accent bars on cards.
- No big soft shadows.
- No emoji.
- No layout where everything is centred.
- No coloured or italic words in headlines.
- No slogans, gradients, glow, blur or glass effects.
- No monospace anywhere on the kiosk.
- No flags.

**Platform limits**
- No hover-only states. No scrolling.
- No tap target under 88 px at 1280×800. No text under 22 px.
- No 3D transforms. No animated `clip-path`, colour, size or filter. No animated loops beyond those listed in section 7.
- None of these: CSS nesting, `:has()` for layout, `color-mix()`, `oklch()`, `dvh`, View Transitions, `@starting-style`, popover, `text-wrap: balance`, ES2023 methods.
- No `innerHTML` with API strings. No CDN or remote fonts.

**Colour**
- No `--c-ok`, `--c-warn` or `--c-stop` on the kiosk.
- No white surface at night.
- No second accent button on a screen.
- No accent button on the night field.

**Hemy**
- Hemy never covers text.
- The companion is never smaller than 14u.
- Hemy never looks toward the tapped option during the questions.

## 12. Notes for other roles

**Character workflow** (`src/web/shared/character/`)
- Hemy stands on Swiss red `#DA291C` by day and on `#4A0F0C` by night, not on white.
- Keep red and orange out of the art, or expose them as CSS variables. Please read `--hemy-body`, `--hemy-ink` and `--hemy-accent`; the kiosk sets them (section 3.2).
- States used: idle, greet, listen, think, talk, happy, reassure, sleep.
- Sizes at 1280×800: hero 358 px, companion 179 px, outcome 333 px.
- If the art cannot read on red, the kiosk falls back to the black card plate.

**Backend** (optional)
- Add `"family"` to the question payload: the same value the SSE `question` event already sends.
- It names the topic of the visible question, not its answer.
- Without it, the kiosk shows "Question n" with no pictogram.

**Ops pages**
- By day, `--c-accent` becomes black and `--c-support` white. The desk's Go button on the red panel becomes black, and its key card becomes white with red text.
- The fonts become Archivo and Instrument Sans.
- `--fs-*` stay in px.
- Night values matter only on the kiosk and `/privacy`, the only pages that set `data-time`.

## 13. Not settled here

- The temi's real CSS viewport and pixel ratio. 1280×800 is assumed; check it on the device.
- Whether the temi WebView resizes or pans for the keyboard. The frozen unit and the top-half rule cover both.
