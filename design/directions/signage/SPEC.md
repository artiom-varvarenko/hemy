# Design direction "signage": Hemy as the hotel's signpost

Fri 4 Dec 2026, about 17:10. A static mockup for the Hemy kiosk (temi V2, Chrome 106 at most). Open `index.html` through a static server and choose the screen in the URL. Nothing loads from the internet.

```
python -m http.server 8007 --directory design/directions/signage
http://127.0.0.1:8007/index.html?screen=home&time=night&lang=de
```
- `screen`: attract, home, checkin-scan, checkin-key, lostkey-room, lostkey-question, lostkey-full, lostkey-human
- `time`: day or night
- `lang`: en or de (German is done for home, lostkey-room and lostkey-question)
- `motion=off`: shows every screen in its final state (used for the screenshots)

The screens are also clickable: attract → home → Check in → scan (tap the scanner) → key, and home → Lost key → keypad → Continue → three questions → key. "Talk to a person" goes to the hand-over screen.

## The idea

Hemy is the hotel's own signpost. Every screen is an enamel sign from the Swiss wayfinding system:
- **Home** is a hiking signpost. Six arrow plates hang off a grey pole that is planted in the bottom edge of the screen. Each plate has its own colour, a pictogram and a time ("Lost key, 2 min"), like the yellow trail signs that say "1 h 20 min".
- **Each flow keeps its plate's colour.** Its screens are that colour from edge to edge: check-in is trail yellow, lost key is exit green. A tired guest always knows which errand they are on.
- **Room numbers are door plates and key cards.** The room number turns over like a split-flap station board.
- **Lost key happens at a door.** The door plate fills with dots as the guest types; the door opens when the key is issued.
- **Motion is mechanical.** Plates slide in on rails and stop firmly, digits flip, the card comes out of a slot, the door swings open, a desk bell rings once. Nothing floats or glows.

The attract screen is the blue hotel service sign of the road network (white panel, black pictogram on blue), with Hemy as the pictogram.

## Palette

Day: one flow colour fills the field. White enamel plates carry the content, black is for ink. Signal red appears only as one small mark per screen: the "you are here" stop on the check-in route, the locked LED on the door, Hemy's status light and the contactless mark on the key card.

| Role | Day | Night |
|---|---|---|
| House field (attract, home); hotel band on the key card | `#0B4DA1` traffic blue | field `#071936`, rim `#5E93DF` |
| Check in (field, plate) | `#FFC20E` trail yellow, ink `#141414` | field `#15120A`, rim/numerals `#DDB12E` |
| Lost key | `#00795A` exit green, ink `#FFFFFF` | field `#04190F`, rim `#3BB57F` |
| Check out | `#F3F1EB` white plate, ink `#141414` | field `#121212`, rim `#CFCAC0` |
| Breakfast | `#F07800` signal orange, ink `#141414` | field `#1A1008`, rim `#E88B3A` |
| Book | `#5C3A22` tourist-sign brown, ink `#FFFFFF` | field `#170F09`, rim `#C4935F` |
| Ask Hemy | `#161616` black plate, ink `#FFFFFF` | field `#0E0E0E`, rim `#AEB8C6` |
| Enamel plate (supporting) | `#F7F5EF`, ink `#141414` | `rgba(255,255,255,.055)` with a `.3rem` rim in the flow colour, ink `#E9E5DA` |
| Signal (accent) | `#E3051B` | `#E3051B` (small marks only) |
| Pole | `#9AA0A6` | `#2C3440` |
| Room light behind the open door | `#FFE39A` | `#C2B489` |

**Night (after 22:00).** The field goes almost black in the flow's own hue, so the screen does not light up a dark lobby. The flow colour moves to the rims, pictogram tiles and numerals, as on a retro-reflective sign at night. The key card dims to `#D8D3C6`.

**Colour-blind check.** I ran the dataviz skill's `validate_palette.js` on the six flow colours with `--pairs all`:
- Colour-blind separation passes: the worst pair, orange and green, is ΔE 12.6 for protanopes.
- Normal-vision separation passes: the worst pair, orange and yellow, is ΔE 17.7.
- The first values for green (`#00784A`) and brown (`#7A4A26`) failed for deuteranopes at ΔE 5.4, so I changed them.

The lightness-band, chroma and white-surface contrast checks fail on purpose. They are written for chart series on white, and these plates sit on a coloured field. Colour is never the only cue: every plate also has a label and a pictogram.

## Fonts (self-hosted, SIL OFL 1.1; licences in `fonts/`)
- **Display: Archivo** (Omnibus-Type), a variable font. Weight 700–800, width 76–90 %: a semi-condensed grotesque that sets like sign lettering and fits German words on a plate. Files: `fonts/archivo-latin.woff2`, `fonts/archivo-latin-ext.woff2`, licence `fonts/OFL-Archivo.txt`.
- **Text: Atkinson Hyperlegible Next** (Braille Institute), weight 400/700. It was drawn for low-vision readers, which suits a tired guest at 1 a.m. Files: `fonts/atkinson-next-latin.woff2`, `fonts/atkinson-next-latin-ext.woff2`, licence `fonts/OFL-AtkinsonHyperlegibleNext.txt`.
- Times and numbers inside body text use Archivo (`.nums`), because Atkinson's slashed zero looks odd in "06:30".

## Type scale (four sizes)

`html { font-size: min(0.8333vw, 1.3333vh) }`. One rem is 16 px at 1920×1200, 14.4 at 1920×1080, 10.67 at 1280×800 and 9.6 at 1280×720.

| Size | Use | Face | Size | Leading | Tracking |
|---|---|---|---|---|---|
| XL | room number, valid-until time (split-flap) | Archivo 800, width 76 % | 17rem (13rem on the key card, 9rem on the landscape card) | 0.92 | −0.02em |
| L | headlines, the night number | Archivo 760, width 86 % | 6.25rem | 1.05 | −0.02em |
| M | plate labels, options, buttons | Archivo 700, width 90 % | 3.5rem (4.25rem on signpost plates) | 1.08 | −0.012em |
| S | body, hints, route labels | Atkinson Next 400/700 | max(22px, 2.25rem) | 1.32 | 0 |

Body text never drops below 22 px. All labels are in sentence case.

## Spacing and layout
- Screen padding is 4rem × 4.5rem, the column gap 5rem and the row gap 3rem. Inside groups the gap is 1.4–2.6rem.
- Every tap target is at least `max(88px, 8.25rem)` tall, which gives 88 px at 1280×800.
- Large graphics take 35–55 % of the screen:
  - the service sign (attract, hand-over)
  - the scanner glass
  - the key card coming out of its slot
  - the door
  - the question's family sign, which stretches from the headline's top edge to the bottom edge of the options
- The pole and the door stand on the bottom edge of the screen.
- I checked 1920×1200, 1920×1080, 1280×800 and 1280×720 in day and night, plus German at 1920×1200 and 1280×720. `shot.mjs` measures overflow and reports none. The only element it flags is the scanner beam, which is clipped on purpose.

## Motion

Only `transform` and `opacity` are animated, through the Web Animations API with `fill: backwards`, so the final state is the plain CSS state. `prefers-reduced-motion` or `?motion=off` switches all of it off.

| Name | Trigger | Duration and delay | Easing | Properties |
|---|---|---|---|---|
| Plate slides in on rail | screen enter: big signs, scanner, door | 640 ms | `cubic-bezier(.2,.9,.1,1)` ("rail": fast, firm stop) | translateX(−112% → 0) |
| Signpost plates extend from the pole | home enter | 560 ms, 60 ms stagger | rail | translateX(±38% → 0), opacity 0 → 1 in the first 35 % |
| Copy rises | screen enter: headlines, hints, facts | 420 ms, +160 ms, 60 ms stagger | `cubic-bezier(.2,.8,.2,1)` | translateY(2.5rem → 0), opacity |
| Hemy blinks | attract idle, every 3.2–5.8 s at random | 190 ms | ease-in-out | eyes scaleY(1 → .08 → 1) |
| Hemy glances | attract idle, every 6.5–9.5 s | 1900 ms (hold in the middle) | ease-in-out | eye group translateX(±9px) |
| Status light breathes | attract idle | 2600 ms, infinite | ease-in-out | opacity 1 → .25 → 1 |
| Scanner beam | checkin-scan, while waiting | 2400 ms, alternate, infinite | `cubic-bezier(.45,0,.55,1)` | translateY(8% → 88%) |
| Key card minted | checkin-key enter (+350 ms); lostkey-full (+1700 ms) | 980 ms | `cubic-bezier(.22,.9,.3,1)`, 1.5 % overshoot at 86 % | translateY(−112% → 0) out of the slot |
| Split-flap numerals | 620 ms after the card starts | 5 + 2·i flips of 84 ms each, 70 ms between digits | `cubic-bezier(.3,.6,.4,1)` | rotateX(−88° → 0), opacity .35 → 1; the digit counts down to its final value |
| Door unlocks | lostkey-full enter (+520 ms) | 120 ms | linear | red LED opacity 1 → 0, green LED 0 → 1 |
| Door opens | lostkey-full (+760 ms) | 1250 ms | `cubic-bezier(.5,.05,.2,1)` | leaf rotateY(0 → 70°), origin at the hinge, perspective 220rem; room light opacity 0 → 1 (900 ms) |
| Dot appears | each digit on the room keypad | 200 ms | `cubic-bezier(.3,1.7,.5,1)` (small overshoot) | scale(0 → 1) |
| Next question | any answer, right or wrong (identical) | out 240 ms, in 460 ms, 25–40 ms stagger | out `cubic-bezier(.5,0,.9,.4)`, in rail | translateX(0 → −24%) and opacity out; translateX(30% → 0) in |
| Progress tick | every answer | 260 ms | soft | the next tick rotateX(−90° → 0). The count goes up by one per question asked, never by correctness. |
| Desk bell rings | lostkey-human enter (+700 ms), once | 1000 ms | ease-in-out | rotate 0, −9°, 8°, −5°, 3°, 0 |
| Press | any button, `:active` | instant | none | scale(.97) |

## Components
- **Arrow plate** (`.arrow`, `.arrow.l`): a clip-path polygon with a 5.2rem tip. At night a `::before` layer inset by .35rem turns it into a rimmed plate. Order on the plate: pictogram tile at the pole end, then label (M), then info (S).
- **Enamel plate** (`.enamel`) with optional screw heads (`.rivets`). Used for the service sign, options, keys and the phone-number plate.
- **Pictogram tile** (`.pgbox`), a square in the flow's tile colour. The pictograms are drawn on a 48 grid with 4-unit square-capped strokes, in an inline SVG sprite: hemy, suitcase, key, out, cup, calendar, ask, passport, lift, wifi, minibar, bell, phone, arrow, back, del, person, type.
- **Route strip** (`.route`): check-in steps drawn as a line map. Done stops are filled, the current stop is white with the red "you are here" dot, later stops are rings.
- **Key card** (`.mint` + `.card`): a portrait ID-1 card, 0.64 aspect, coming out of a black slot. The blue hotel band is at the top, the split-flap room number in the middle, the floor and a red contactless mark at the foot. The landscape version (`.slot` + `.hcard`) shows "Valid until".
- **Door** (`.door`, `.leaf`, `.door-plate`, `.handle`, `.reader` with two LEDs, `.room-light`).
- **Keypad** (`.keypad`): 3×4 enamel keys that stretch to fill the column. Continue is the black key.
- **Family sign** (`.q-sign`): a tall enamel plate with the question family's pictogram and a caption (Minibar, Bar, Check-in chat). It names the topic, never the answer.
- **Option grid** (`.options`): 2×3 rows of equal height. "I don't know" is an outlined plate, so it reads as a real answer.
- **Neutral progress** (`.progress`): "Question 2 of up to 6" plus six ticks. A tick fills when a question has been asked.
- **Buttons**: primary is black at day and the flow colour at night (white on blue screens); quiet is an outline.

## What I would not do
- **No gradients, glow, blur or soft shadows.** Enamel is flat. The only shadows are inset rims at night.
- **No machine-made marks:** no tracked capitals, no eyebrows, no 01/02/03 numbering, no coloured word in a headline, no emoji.
- **No room number on screen in the lost-key flow.** The keypad shows dots, and the door plate keeps the dots even after the key is issued, because bystanders stand behind the guest. Check-in shows the number, because the guest is being given it.
- **No colour that says "wrong".** Options never turn red or green, and progress counts questions, not correct answers. Red is never a verdict.
- **No final "no".** The hand-over screen stays in the calm lost-key green, with a bell and a phone number.
- **No animated layout properties.** Nothing that would stutter on a weak Android chip.

## Honest gaps
- French and Italian strings are not written. Those language buttons only change the pressed state.
- Breakfast, Book, Check out and Ask Hemy have no screens yet; their plates do not navigate.
- **Not tested on a real temi or Chrome 106.** Screenshots come from Playwright Chromium 1.65's browser. The code avoids post-106 features (no nesting, no `color-mix`, no `:has`, no `dvh`); `clip-path`, `aspect-ratio`, `inset` and `gap` are all available in 106.
- Not wired to the API. The free-text path ("Type an answer") is only a button.
- The REPLAY badge is not drawn.
