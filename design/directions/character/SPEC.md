# Design direction "character": Hemy is the face

Fri 4 Dec 2026, about 17:20. Static clickable mockup for the Hemy kiosk (temi V2, Chrome/WebView 106 at most). It is a design direction only: no backend calls; all copy is fixed mockup text.

## Run it

```
python3 -m http.server 8006 --bind 127.0.0.1 --directory ~/projects/hack-apertus-basel/hemy/design/directions/character
http://127.0.0.1:8006/index.html?screen=NAME&time=day|night&lang=en|de
```
- `NAME`: `attract`, `home`, `checkin-scan`, `checkin-key`, `lostkey-room`, `lostkey-question`, `lostkey-full`, `lostkey-human`.
- `&still=1` turns all motion off and shows end states (used for the screenshots). `&state=read` shows the scan after the document is read. `&replay=1` shows the REPLAY badge.
- Without `time`, it follows the clock (night = 22:00–07:00).
- Clickable from `attract`: tap → home → *Lost key* → keypad → Continue → 3 questions → key. *Check in* → scan (reads by itself after 4 s, or tap the document) → Continue → key. *Call the night manager* → hand-over. The hub tiles Check out, Breakfast, Book and Ask Hemy make Hemy answer in one line under the headline.
- Screenshots: `node shot.mjs` (39 PNGs in `shots/`, with an overflow check). Motion: `node motion.mjs` clicks through both flows with motion on, saves 12 frames and `shots/motion-contact-sheet.png`, and reports JS errors (none).

## The idea

The screen is Hemy's face. Hemy is a night porter with two eyes and nothing else, and every screen is Hemy speaking to you.
- When nobody is there, the face fills the screen and looks around.
- Once you tap, the face flies into the corner and becomes a small companion. It looks at what you tap, and nods at every answer, the same nod whatever you pick.
- It is happy when a key is issued and calm when it hands you over to a person.
- The working graphic of each screen is a physical thing from the hotel: the key card rising out of a slot, the passport, the keypad whose digits are dots (the same dots reappear on the lost-key card), and the night manager's number.

The colour comes from Basel: the field is the green of the city's trams, and the key card is a warm persimmon, the one object you take away.

Method borrowed from the canvas-design skill (named idea first, then refine what exists instead of adding): the movement is **"One face, one object"**. Hemy and a single object share each screen, nothing else competes, and every edge is shared.

## Palette

| Role | Day | Night | Use |
|---|---|---|---|
| Field (dominant) | `#0B6A4B` tram green | `#061A13` | full-bleed ground on every screen |
| Text on field | `#FFFFFF` | `#E3EEE8` | headlines, Hemy's lines |
| Dim text on field | `rgba(255,255,255,.8)` | `rgba(227,238,232,.62)` | leads, notes, labels |
| Tint (supporting) | `#17795A` | `#0F2D22` | secondary tiles, keys, secondary buttons, "I don't know" |
| Card | `#FAF9F4` | `#13372A` | answer cards, Lost key tile (day), document, call card |
| Text on card | `#0C1F17` / dim `#566860` | `#E8F1EC` / dim `#9FB5AA` | |
| Accent (sharp) | `#FF7A55` persimmon | `#E9775A` | key card, the one primary action, scan beam, read check. Never decoration |
| Text on accent | `#1B0F0A` | `#1B0F0A` | |
| Eyes | `#FFFFFF` | `#CBE6D8` | Hemy, keypad dots |
| Slot | `#06452F` | `#020B08` | key-card slot, keypad display, segmented control |

Contrast (WCAG, measured): day text on field 6.6:1, dim 4.9:1, text on tint 5.4:1, ink on card 16.3:1, dim on card 5.6:1, ink on accent 7.3:1. Night: text on field 15.2:1, dim 6.4:1, on card 11.3:1, dim on card 6.0:1, ink on accent 6.5:1.

At night the Lost key tile moves first and takes the accent. Night is the same green with the lights down: no white panels, and the eyes are dimmed mint.

## Type

- **Funnel Display** (display, 650–700) and **Funnel Sans** (text, 400–600): variable woff2, latin and latin-ext. They are self-hosted in `fonts/` and loaded by `fonts/fonts.css`.
- Licence: SIL OFL 1.1, Copyright 2024 The Funnel Project Authors; see `fonts/OFL-*.txt`. Downloaded from Google Fonts on 4 Dec 2026; no CDN at runtime.
- Four sizes, scaled by `u = min(100vw/1920, 100vh/1200)` with a pixel floor:

| Name | Size | At 1280×800 | Use |
|---|---|---|---|
| XL | `max(64px, 184u)` | 122.7 px | attract greeting, room number on the key card |
| L | `max(44px, 88u)` | 58.7 px | what Hemy says (headline, question), keypad digits, night number |
| M | `max(28px, 48u)` | 32 px | leads, tile titles, answer labels, primary button |
| S | `max(22px, 34u)` | 22.7 px | notes, labels, secondary buttons, fine print |

- Display leading is 1.05 (the attract greeting uses 1.3 so the rolling line never clips descenders). Tracking is -0.02em, -0.025em at XL and -0.03em for the card number. Text leading is 1.22–1.3. Labels are sentence case.
- German was checked on home, question, key and hand-over at 1920×1200 (`*-de.png`). The long words fit: "Schlüssel verloren", "Gesalzene Erdnüsse", "Ich weiss es nicht", "Meldeschein". The copy uses Swiss spelling (ss, no ß).

## Spacing and grid

- Outer margin 96u. Flow screens use two columns: 760u text column, 80u gutter, and the rest for the working object.
- Gaps: 24u between tiles and answers, 20u between keys.
- Tap targets are at least `max(88px, 132u)` tall. The language pills are 100u to look at, with a 132u hit area.
- Radii: 40u for tiles, cards and keys, 44u for the key card, and full pills for buttons.
- Face slots are 5:3: attract 860u, home 560u, results 400u, flows 220u. Each slot is pulled left by 18% of its width so the edge of the left eye sits exactly on the text edge.
- Checked for overflow and clipping at 1920×1200, 1920×1080, 1280×800 and 1280×720 (`shot.mjs` measures every element; it reports none).

## Motion (transform and opacity only; all off under `prefers-reduced-motion` and `?still=1`)

| Name | Trigger | Duration | Easing | Properties |
|---|---|---|---|---|
| Breathing | always | 4200 ms loop (hand-over: ×0.6 speed) | ease-in-out | `transform: scale(1→1.02→1)` on the face |
| Blink | random every 2.3–5.7 s (calm 4.2–7.6 s); 22% double | 230 ms (calm 460) | ease-in-out | `transform: scaleY(1→.08→1)` per eye |
| Look around | attract and home, every 1.3–3.6 s | 340 ms | cubic-bezier(.2,.8,.2,1) | `translate` of the eye pair (±7% x, ±9% y of the face) |
| Look at tap | any pointerdown | 340 ms, back after 1.2 s | same | `translate` toward the touch point |
| Held gaze | scan: up at the camera; hand-over: at the number | 340 ms | same | `translate` |
| Mood change | idle / attentive / happy / calm | 500 ms (crossfade 160 ms) | cubic-bezier(.2,.8,.2,1) | `scale` of the eyes (attentive 1.05×1.08 + `rotate -4deg`; calm 1×.7); `opacity` swap of pill eyes and the happy arcs |
| Hop | key issued, document read, attract tap | 560 ms | cubic-bezier(.34,1.56,.64,1) | `translateY(0→-10%→0)` |
| Nod | any answer, tile, Continue | 380 ms | cubic-bezier(.3,.7,.3,1) | `translateY(0→7%→0)`, identical for every answer |
| Face flight | every screen change | 700 ms | cubic-bezier(.65,0,.35,1) | FLIP: `translate` + uniform `scale` from the old slot to the new |
| Screen out | screen change | 200 ms | cubic-bezier(.4,0,1,1) | `opacity 1→0`, `translateY(0→-24u)` |
| Screen in | screen change | 520 ms, stagger 55 ms (delay 120) | cubic-bezier(.2,.8,.2,1) | `opacity 0→1`, `translateY(36u→0)` per element |
| Press | any button | 240 ms | cubic-bezier(.3,.7,.3,1) | `scale(1→.96→1)` |
| Key minted | key screens | card 1000 ms (delay 260) | cubic-bezier(.2,.8,.2,1) | `translateY(118%→-5%→0)` out of a clipped slot |
| Digits roll | key screens | 460 ms each, from 900 ms, +110 ms | cubic-bezier(.2,.9,.3,1.25) | `translateY(105%→0)`, `opacity` (digits, or the 3 dots on the lost-key card) |
| Shine | key screens | 1100 ms, delay 1150 | cubic-bezier(.45,0,.25,1) | gradient band `translateX(-120%→330%)`, `opacity 0→.9→0` |
| Happy at key | 1250 ms after mint | — | — | mood happy + hop |
| Scan beam | scan screen | 1500 ms alternate loop | cubic-bezier(.45,0,.55,1) | `translateY(0→document height)` |
| Read | auto 4.2 s or tap | check 480 ms; texts 480 ms, +70 ms | spring / out | `scale(.2→1)`, `opacity`; beam `opacity→0` |
| Keypad dot | each digit | 300 ms | cubic-bezier(.2,.8,.2,1) | `scale(0→1.2→1)` |
| Answer ring | tap an answer | 220 ms | cubic-bezier(.34,1.56,.64,1) | `transform: scale(0→1)` of the inner dot |
| Greeting roll | attract, every 2.9 s | out 280 ms, in 520 ms | in-ease / out-ease | `translateY(±55%)`, `opacity`; Hello → Grüezi → Bonjour → Buongiorno (night: Good evening → Guten Abend → Bonsoir → Buonasera) |
| Hemy answers | home tile tap | 360 ms | cubic-bezier(.2,.8,.2,1) | `opacity`, `translateY(16u→0)` |

Cost: about four small compositor layers animate at a time. There are no filters, shadows, blur or layout animation. The idle loops are two WAAPI animations and two timers.

## Components

- **Hemy (`#hemy`)**: one persistent element above the screens. It contains two pill eyes (`border-radius: 50%/30.93%`), an SVG pair of happy arcs, and three nested layers so the loops never fight: breath > hop/nod > gaze and tilt (`translate`, `rotate`) > eye scale (`scale` for mood, `transform` for blinks). Chrome 106 has no WAAPI `composite: add`, hence the nesting.
- **Face slot**: a 5:3 placeholder in each screen that says where Hemy goes.
- **Tile** (hub): title and sub at the top-left, glyph at the bottom-right, so titles share a baseline across a row.
  - Primary flows: Check in in the accent and Lost key on a card (swapped at night).
  - Secondary tiles use the tint.
  - The glyphs are hand-drawn: key card, door, exit, cup, reception bell, speech bubble.
- **Button**: primary uses the accent with M text; secondary uses the tint with S text. Pills, at least 132u tall.
- **Language pills**: the full language names, with the current one filled.
- **Steps** (check-in): Booking ✓, ID, Form, Key. They are words, not numbers.
- **Segmented control**: Passport / ID card.
- **Document mock**: abstract bars only; no face, no real document.
- **Key card**: 85.6:54, with the hotel name, Hemy's eyes as the mark, the room number (check-in) or three dots (lost key, so a bystander learns nothing), and the validity line.
- **Slot bar**: the card rises out of it.
- **Keypad**: 3×4 keys, with a dot display of 4 slots. Continue stays dim until 3 digits are typed.
- **Answer card**: an empty ring at the top-left that fills on tap, the label at the bottom-left, an optional detail line ("Feldschlösschen"), and "I don't know" on the tint.
- **Progress**: "Question 2" and six pips. They advance by count only and never change colour with correctness.
- **Call card**: a handset glyph, a label, the number in L, and a line on how to call.

## What I would not do

- No mouth, cheeks or eyebrows on Hemy, no cartoon bounce on text, no mascot poses. The eyes carry all the expression, which keeps it premium.
- No right or wrong feedback of any kind: no colour, sound, shake or pip change. The nod is the same for every answer.
- No room number on the lost-key result screen, and no guest name on any lost-key screen.
- No white panels at night, no accent used for decoration, no second accent colour, no gradients except the single shine band.
- No eyebrow labels, numbering, accent bars, big soft shadows, emoji icons or centred-everything layouts. The attract face is centred because a face is; the text under it is not.
- No `:has`, CSS nesting, `color-mix`/`oklch`, `dvh`, View Transitions, `text-wrap: balance` or `@starting-style`. Widows were fixed by rewriting the copy.
- No speech synthesis (it is a closed cloud service on many devices).

## Known gaps

- French and Italian strings are not written: the pills switch, but the text falls back to English. German is done.
- Tested in current headless Chromium, not on a temi or a real Chrome 106. The features were limited by hand to the contract's list.
- The calm face (eyes squashed to 70%) reads well in motion with the slow blink, but looks a bit like two marshmallows in a still. A gentler closed-eye shape would be the next try.
- Check out, Breakfast, Book and Ask Hemy are not flows yet; Hemy answers in one line.
- The card delivery ("take your card from…") is left open because temi has no dispenser. The kiosk role should decide this together with the door page.
- Hand-over copy says the night manager "can sort this out". Check this matches what staff will actually do at the event.
