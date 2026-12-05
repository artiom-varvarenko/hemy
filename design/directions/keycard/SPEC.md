# Design direction "keycard"

Fri 4 Dec 2026, 17:20. A static, clickable mockup for Hemy's robot screen (temi V2, Chrome/WebView 106 at most). Plain HTML, CSS and JS: no build step, no CDN, no web fonts from the internet.

Open it: `python3 -m http.server 8005 --directory hemy/design/directions/keycard`, then `http://127.0.0.1:8005/index.html?screen=NAME&time=day|night&lang=en|de&nav=1`.
- Screens: `attract`, `home`, `checkin-scan`, `checkin-key`, `lostkey-room`, `lostkey-question`, `lostkey-full`, `lostkey-human`.
- `time` is optional. Check-in screens default to day and lost-key screens to night.
- `lang=de` shows German on attract, home, check-in key and the question screen. Everything else stays in English.
- `nav=1` adds a small screen picker in the corner.

The mockup clicks through: attract → home → Check in → scan → key, or home → Lost key → type a room → three questions → key; "Talk to the night manager instead" goes to the hand-over. Screenshots: `shots/` (re-make them with `node shot.mjs`, which also checks overflow, overlaps, text under 22 px and tap targets under 88 px).

## The idea

**The key card.** Basel is the home of Swiss typography, and the one thing every hotel guest holds is the key card. So every screen is a Swiss poster with a key card in it:
- a flat colour field fills the left 40% of the screen, edge to edge, and holds the picture
- the right 60% holds the words and the taps, on a strict grid
- **Hemy's face is a key card**: the same black ID-1 card (54 × 85.6 mm, portrait) with two eyes. It idles and blinks on the attract and home screens, looks towards the question while the guest answers, and softens on the hand-over screen.
- **Check-in ends with the card being minted**: it rises out of a slot, the room number stamps into it digit by digit, and a light passes over it.
- **The lost-key flow ends with a new card sliding down out of a slot**: its validity time stamps in and the contactless arcs pulse.
- Huge numerals for rooms and times (17:42, 214, 11:00).
- Day is Swiss red. Night is the same red turned down for a dark lobby: no white surface anywhere at night.

## Palette

| Role | Day (check-in, 07:00–22:00) | Night (lost key, 22:00–07:00) |
|---|---|---|
| Field: dominant, left 40%, edge to edge; primary tiles | `#DA291C` Swiss red | `#4A0F0C` night red |
| Text on field | `#FFFFFF` | `#EBDDD3` warm off-white (no pure white at night) |
| Paper: supporting, work column | `#F2F1EE` | `#171211` warm black |
| Ink: text | `#151313` | `#ECE3DB` |
| Ink 2: labels, secondary text | `#5C5653` | `#A3958C` |
| Fill: secondary buttons, option tiles, keys | `#E2DFDA` | `#2B2220` |
| Line: table rules (2 px) | `#D3CFC9` | `#3A2E2B` |
| Accent: the one primary action | `#DA291C`, text `#FFFFFF` | `#C8301F`, text `#FFF1EA` |
| Key card | `#151313`, text `#FFFFFF`, mark `#DA291C` | `#0C0A0A`, text `#E8DDD4`, mark `#C8301F`, 1 px inner edge `rgba(235,221,211,.10)` |
| Slot | `#8E1A11` | `#1A0504` |

How the colours work together:
- Swiss poster triad: red, white, black. Red is never used for an error. A wrong answer is never shown at all, and the hand-over is calm, not red-alert.
- Contrast: white on `#DA291C` is about 4.9:1, and all text on it is 22 px or larger. Night text on the night field is about 11:1.

## Fonts (self-hosted, SIL Open Font License 1.1)

- **Archivo** (Omnibus-Type), variable: weight 100–900, width 62–125%. Used for display, headlines, numerals and the keypad.
  - File: `fonts/Archivo-var-latin.woff2` (90 KB). Licence: `fonts/OFL-Archivo.txt`.
  - Numerals are set wide and heavy (width 108–112%, weight 760–780), like an embossed card.
  - Headlines: width 100%, weight 640.
  - The mark: width 125%, weight 700.
- **Instrument Sans** (Instrument), variable: weight 400–700, width 75–100%. Used for body text, labels and buttons.
  - File: `fonts/InstrumentSans-var-latin.woff2` (57 KB). Licence: `fonts/OFL-InstrumentSans.txt`.
- Both files are the Google Fonts "latin" subset (U+0000–00FF and others), which covers en, de, fr and it.
  - The subset does **not** contain → (U+2192). Draw arrows in SVG.

## Type scale (four sizes) and grid

One unit `u = min(1vw, 1.6vh)`: 1/100 of the 16:10 canvas. Everything is sized in `u`, so the layout is the same at every size.

| Size | Use | Rule | 1920×1200 | 1920×1080 | 1280×800 | 1280×720 |
|---|---|---|---|---|---|---|
| XL | numerals only (clock, room, validity) | 15u (attract clock 17u; card numerals scale with the card) | 288 px | 259 | 192 | 173 |
| L | headlines, tile titles, keypad digits | 4u, line-height 1.05, tracking −0.02em | 77 | 69 | 51 | 46 |
| M | body, buttons, options, values | max(24 px, 1.9u), line-height 1.3 | 36 | 33 | 24 | 24 |
| S | labels, notes, language names | max(22 px, 1.45u) | 28 | 25 | 22 | 22 |

Sentence case everywhere. Line breaks in headlines are set by hand (`<br>`) where an orphan would fall.

Spacing and grid:
- Outer margin 4u. Gutter 1u.
- The field is `40vw` wide: 40u on 16:10, a little wider on 16:9.
- Every screen shares the same edges: mark top-left at 4u/4u, headline top at 4u, button row bottom at 4u.
- The primary button is always bottom-right. Secondary buttons are bottom-left.

Tap targets and corners:
- Tap height is `max(88px, 6.9u)`.
- Corner radius is 0.7u, echoing the card corner (5.8% of the card width).
- No shadows, except a 1 px inner edge on the night card.

## Components

- **Field**: the flat colour panel, holding the mark (a square plus "Hotel **Apertus** Basel") and the picture.
- **Key card** `.card` (`--w` = width in u): portrait ID-1 card with the mark, contactless arcs, a label, numerals and a foot. The minted variant sits in a `.mint` clip above or below a `.slot`, with 8% / 6% of the card tucked inside the slot.
- **Hemy face** `.card.hemy`: the same card with `.eyes` (two pills). Variants: `.listen` (eyes turned to the question) and `.calm` (lower, flatter eyes, slow blink).
- **Tiles** (home): 2 × 3 grid, title L and detail M. Red for the two flows we built (Check in, Lost key); fill colour for the rest.
- **Facts table** `.facts`: label S in ink 2 in a 12u column, value M, 2 px rules. Used for room, Wi-Fi, breakfast, check-out, night number.
- **Keypad**: 3 × 4 keys, digits in Archivo L, Clear and Continue as words. The room shows only as **dots**, with a blinking caret.
- **Question card**: question L, then 5 options + "I don't know" in a 2 × 3 grid, all styled the same. Below it, "Talk to the night manager instead".
- **Neutral progress** `.ticks`: six pills. The filled count only ever equals the number of the current question, whatever the answers were.
- **Language switch**: on attract, four outlined buttons; on home, one segmented control. Both use full language names, never flags.

## Motion (transform and opacity only; all off under `prefers-reduced-motion`)

| Name | Trigger | Duration, delay | Easing | Properties |
|---|---|---|---|---|
| rise-in | each element with `data-in`, when a screen shows | 520 ms, 120 ms + 70 ms × index | cubic-bezier(.16,1,.3,1) | translateY 2u → 0, opacity 0 → 1 |
| blink | Hemy idle, loops | 5.2 s cycle, closed 3% of it | ease-in-out | eye scaleY 1 → .08 → 1 |
| glance | Hemy idle, loops | 9 s cycle | ease-in-out | eyes translate ±6% |
| blink-slow | hand-over screen (calm) | 6.5 s cycle | ease-in-out | scaleY |
| react | any tap that navigates | 300–320 ms | cubic-bezier(.3,1.4,.5,1) | card translateY −4% and back, eyes squint scaleY .45 (Web Animations API) |
| mint-up | check-in key screen shows | 1000 ms, delay 250 ms | cubic-bezier(.16,1,.3,1) | card translateY 108% → 8% (out of the slot) |
| stamp | room digits / validity digits | 320 ms each, staggered 120 ms (check-in) / 80 ms (lost key) | cubic-bezier(.3,1.5,.5,1) (overshoot) | scale 1.5 → 1, opacity 0 → 1 |
| sheen | after the stamp | 900 ms, delay 1500 ms | ease-in-out | a 16%-white band moves translateX −190% → 280% across the card |
| mint-down | lost-key full screen shows | 1100 ms, delay 300 ms | cubic-bezier(.16,1,.3,1) | card translateY −106% → −6% (down out of the slot) |
| arc | after mint-down | 1500 ms × 3, staggered 150 ms per arc | ease-in-out | contactless arcs opacity 1 → .2 → 1 ("ready to tap") |
| pop | each digit typed on the keypad | 220 ms | overshoot | dot scale 0 → 1 |
| deal / away | the next question | 460 ms in / 220 ms out | out / ease-in | question card translateX 6u → 0 with opacity; out to −4u |
| sweep | passport scan | 2.4 s, alternating | standard | scan bar translateY |
| caret | keypad | 1.1 s, steps(1) | | opacity |

Rest states:
- Every animation ends at the CSS default state, so with motion off each screen is complete at rest.
- Proven: `shots/reduced-*.png` were shot right after load with `reducedMotion: 'reduce'`, and 0 animations were running.
- The mid-animation frames are in `shots/motion-*.png`.

## Copy rules used

- Few words, for a tired guest at 1 a.m.
- Never say "wrong", "failed", "denied" or "verification".
- The hand-over says "This is routine when I can't be sure on my own. Nothing is wrong." and gives the night number in L numerals.
- Hemy uses "I", polite and short.
- Privacy is said once, where it matters:
  - "No picture is kept." on the scan screen
  - "About your stay, never about you." on the question screen
  - "Shown as dots, so nobody behind you can read it." on the keypad screen

## What I would not do

- **No room number on the lost-key flow.** Not on the card, not anywhere after the keypad: it was typed as dots for a reason. The new card shows "Room •••".
- **A real card never carries the room number either** (hotel practice: a lost card must not lead to a door). The check-in card shows 214 because it is a picture of "your key to room 214" on a screen the guest alone is using. If Helbling prints cards, the number goes on the paper sleeve.
- **No sign of correctness.** No green or red, no ticks that move with right answers, no "almost there". The picked option darkens for 180 ms, then the next card is dealt.
- **No faces, photos or document images.** The passport drawing has no photo area.
- **No marks of machine-made pages:** no eyebrows, emoji, gradients, glow, blur or big shadows.
- **Nothing that is expensive on the temi's ARM chip.** No animated `filter`/`backdrop-filter`, no CSS nesting, `:has`, `color-mix`, `dvh` or View Transitions. Variable fonts and `min()`/`max()` are Chrome 79+.

## Known gaps (for the kiosk role)

- French and Italian strings are missing (only the string-table shape exists, in `app.js`). German covers four screens.
- Not mocked:
  - check-in "find booking", the registration form and the notice step
  - the `LIMITED` outcome (key until 07:00 + "Was this you?")
  - the free-text answer and the "Did you mean …?" confirm
  - the REPLAY badge
- The attract clock is a fixed string.
- Day/night follows the flow here; the kiosk should follow `/api/clock` `night`.
- Tested only in headless Chromium (Playwright 1.65), not on a real temi or on Chrome 106 itself. Chrome 106 safety comes from following the contract's rules, not from a test run.
- Token names: `--field`, `--paper`, `--ink`, `--accent` and the rest map directly onto `src/web/shared/tokens.css` once the contract's names are set.
