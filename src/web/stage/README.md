# Stage deck: how to build a slide

The presenting deck for the pitch: ten slides, one 1920 × 1080 canvas scaled to fit any screen.
- The story, headlines, pictures and print states are in `pitch/STORY.md`.
- Every number needs an entry in `pitch/FACTS.md` or a `results.json` key.
- Look and colours follow `design/DECISION.md` (keycard).

## Open it

| What | URL |
|---|---|
| With the backend (live) | `http://127.0.0.1:8000/static/stage/` |
| One command (syncs, picks live or no backend, opens Chrome) | `pitch/tools/stage.sh` (captain's sheet: `pitch/LIVE-DECK.md`) |
| Without the backend (replay and simulation) | `pitch/tools/stage_server.py [port]` (used by `stage.sh`; `/api/health` answers `ok: false`, so the console stays clean) or `pitch/tools/serve_static.sh` (`/api` answers 404) → `http://127.0.0.1:8047/static/stage/` |
| PDF (static print states, one slide per page) | `pitch/tools/export_pdf.sh [out.pdf] [stage-url]` → `index.html?print=1` |
| One slide's print state in the browser | `index.html?print=1&only=3` |
| Presenter view (second window, follows the deck) | press N, or `index.html?notes=1` (Shift+N: notes at the bottom of this window instead) |
| Component sheet | `index.html?sheet=1` (two pages: night, day) |

**URL flags:**
- `?sim=1` behaves as if there were no backend.
- `?auto=1` sets `ctx.auto`.
- `?numbers=1` shows slide numbers in the footer. STORY §3 says no slide numbers, so they are off by default.
- `?motion=0` turns motion off (M toggles it; the choice is kept for the tab; the system's reduced-motion setting turns it off too).
- `?pills=0` hides slide 6's answer pills.
- `#3` or `#live` opens a slide.

**Keys:**

| Key | Action |
|---|---|
| → ↓ PageDown Space, tap on the slide | next step, then next slide (a tap on the left sixth goes back) |
| ← ↑ PageUp Backspace Shift+Space | back |
| Home / End | first / last slide (End is the 4:30 jump to the close) |
| 3 Enter | slide 3 |
| F, F5 | full screen (F5 never reloads) |
| O | overview: arrows, Enter jumps, Escape closes |
| M | motion on/off |
| B or . | black screen |
| N / Shift+N | presenter view / notes overlay |
| R | read `results.json` again and re-mount the slide |
| L | ask `/api/health` again and re-mount the slide |
| G | grid overlay |
| Escape | leave the black screen or the overlay |

Any other key goes to the slide's `onKey`. A swipe changes slide on touch screens. Taps are ignored on buttons, links,
inputs, iframes, videos, `[role=button]`, `[role=tab]`, and on anything inside `[data-tap]` or `[data-noswipe]`: mark
interactive parts of a slide with one of these so a tap on them does not change the slide.

**Data the deck reads at load** (never typed by hand; each made by a script in `pitch/tools/`):
- `data/results.json`: `sync_results.sh` (read only here).
- `assets/engine-rules.json`: `sync_engine.py` reads the stop rules and the weight formula from `src/hemy/config.py` and `questions.py` with `ast` (nothing imported). Slide 6 computes with them; if the formula changed, the slide says so.
- `assets/script-cues.json`: `sync_script.py` copies SCRIPT.md section 2 (one cue per press), section 3 and the keys column for the presenter view. Run it after changing SCRIPT.md.
- `assets/demo-how/listener-cases.json`: `sync_stage_cases.py` picks real rows of the language run for slide 4's picker.
- `assets/demo-run/run.webm` and `run.json` (ignored by git): `pitch/tools/sync_stage_run.sh` (run by `stage.sh`) copies the video builder's newest Lena clip there; slide 3's V plays it full slide. Without it, V plays the Friday 19:44 screens of `assets/demo-how` with the meter.

## A slide module

`slides/NN-key.js`, listed in `slides/registry.js`. Each builder owns their own module and stylesheet. Named exports, or one default object, both work.

```js
export const key = 'live';                 // hash name
export const title = '…';                  // the headline from STORY.md (notes window, aria label)
export const corner = '01:08';             // hotel clock top-right; '' hides it
export const palette = 'night';            // 'night' (slides 1-9) or 'day' (slide 10)
export const seconds = [60, 75];           // budget in the 5- and 7-minute versions (notes window timer)
export const facts = ['H2', 'H7'];         // FACTS IDs on this slide (shown in the notes window)
export const css = true;                   // loads slides/NN-key.css; scope EVERY rule under [data-slide="NN-key"]
export const notes = `- "Spoken line." …`; // "- " bullets, two spaces per sub-level
// optional: mark ('Hemy · …' or false), source (footer line), split (field width, px), layout ('split' | 'full'),
//           keep (mount once and keep it, e.g. an iframe; then enter()/leave() are called)

export function mount(el, ctx) { … }       // build into el; may return a Promise
export function print(el, ctx) { … }       // the static PDF state; without it, mount() runs with ctx.mode === 'print'
export function unmount(el, ctx) { … }     // optional: timers, streams and animations made through ctx clean up by themselves
export function next(ctx) { return true; } // optional: consume a step (return true), or return false to go to the next slide
export function prev(ctx) { return true; }
export function onKey(e, ctx) { return true; } // optional: your keys, e.g. P on slide 7
```

**Rules for a module:**
- No side effects at module top level: the notes window imports the module too.
- Set API text with `textContent` only. Never put a room number or a guest's answer on the beamer.
- Every print state is complete: no hover, no half-played animation, and every build step shown.
- In print mode, open no connection that stays open (no stream, polling or live iframe). The export waits for the network to go quiet, and its timeout would cut it off.

## ctx

| Field | What it gives |
|---|---|
| `mode` | `'present'` or `'print'` |
| `live` | `/api/health` answered |
| `liveRun` | `live`, and the server is not in replay mode |
| `health` | the `/api/health` payload, or null |
| `motion` | false in print and under reduced motion |
| `direction` | 1 forward, −1 backward (show the end state), 0 jump |
| `auto` | the `?auto=1` flag |
| `results`, `resultsMeta` | merged `results.json` (`data/results.json`, from `pitch/tools/sync_results.sh`) and `{url, generated_at}` |
| `get('alone_vs_code.metrics.headline…')` | a value, or undefined when the key is missing. Never copy values by hand: the files change. |
| `reloadResults()` | read `results.json` again |
| `stream({ question(d){}, evidence(d){} }, { buffered: true })` | live SSE events. A no-op without a backend. `buffered` replays what happened earlier (`/api/events/recent`). Rooms arrive only as `room_masked`. |
| `events(name?)` | the buffered events |
| `replay(events, handlers, { speed, gap, delay })` | plays a recorded log `[{event, data, t \| ts}]` through the same handlers. Print mode delivers every event at once, so the final state shows. |
| `api(path, body?)` | same-origin fetch; rejects at once without a backend |
| `fetchJSON('data/x.json')` | bundled files in this folder |
| `url(rel)` | a URL in this folder |
| `hemy(host, { state: 'sleep' })` | mounts Hemy through `../shared/character.js` (the adapter's placeholder until the art lands); returns its API |
| `reveal(elements, { initial })` + `steps(ctl)` | one more element per step (an array item is a group that appears together). Print mode and backward entry show all. |
| `rules` | `assets/engine-rules.json` (the engine's thresholds and weight formula), or null |
| `presenter(text)` | a line shown only in the presenter view (never on the beamer), e.g. what to say for the outcome that just happened |
| `stepIndex` | the step the deck has counted on this slide (0 = entry) |
| `after(ms, fn)`, `every(ms, fn)`, `animate(el, frames, opts)`, `listen(target, type, fn)`, `onCleanup(fn)` | cleaned up on leave. Timers and animations do not run in print mode. |
| `setSource(items)`, `setCorner(text)`, `setMark(m)`, `setPalette('day')` | the shell's chrome. The palette switch is instant: never animate a colour. |
| `wait(promise)` | print waits for it |
| `nav.next()`, `nav.prev()`, `nav.go(i)` | move the deck |
| `ui` | the components below |

## Components (`ctx.ui`)

- **`headline({ text, sub })`**: the claim in Archivo L plus an optional subline in M. Break lines by hand with `\n`; the last two words are joined by a no-break space.
- **`bigNumber({ bind, format, label, status, size, pre, unit, accent })`**: an XL numeral (`size: 'l'` for L), its label in M and its status in S.
  - `bind` reads `results.json`. A missing key prints the dashed "measured tonight / pending".
  - Status words: `measured`, `not-blind`, `estimate`, `assumption`, `simulation`, `research`, `quote`, `illustrative`, `example`, or your own words.
  - `value` is for FACTS numbers only (an estimate, a quote).
- **`source(items, { label })`**: the source line in S. Items: `'text'` or `{ text, facts: ['A3'] }`. FACTS IDs go to the notes window, not onto the slide. The footer slot is `ctx.setSource(items)` or the `source` export.
- **`pending()`**: the dashed "measured tonight / pending" tag.
- **`badge('auto' | 'live' | 'replay' | 'simulation')`**: on every live element. `auto` reads Live only when `liveRun` is true; the PDF always reads Replay.
- **`keycard({ w, label, value, room, sub, foot, dots })`**: the black ID-1 key card, the recurring object.
- **`picto('p-key', 64)`**: pictograms from the signage sprite in `index.html`: p-key, p-minibar, p-cup, p-bell, p-phone, p-passport, p-idcard, p-calendar, p-ask, p-wifi, p-lift, p-out, p-taxi, p-suitcase, p-nfc.
- **`split(el, { split })`**: returns `{ field, work }`. Use `.field-pic` inside the field for the picture area under the mark.
- **`full(el)`**: one full-width area.
- **`h(tag, attrs, ...kids)`, `svg(...)`**: DOM helpers. `text` is set as text.

## The design system (`deck.css`)

- **Canvas:** 1920 × 1080, margin `--m` 72, gutter `--g` 24.
  - Field `--split` 864 (45%). The picture takes 35–55% of the slide.
  - The mark and the corner clock sit on the rail at y 56. The headline starts at y 168.
  - The footer band is the bottom 136 px: source line left, slide number right (off).
- **Four sizes:** S 26, M 36, L 72, XL 216 (Archivo numerals only). Nothing is smaller than S. Card numerals scale with the card.
  - Classes: `.t-s`, `.t-m`, `.t-l`, `.t-xl`; `.n` sets numerals in Archivo.
- **Colour:** the kiosk's tokens with the same names (`--c-ground`, `--c-ink`, `--c-ink-soft`, `--c-field`, `--c-field-ink`, `--c-accent`, `--k-card`, …), per slide via `data-palette`.
  - One accent per slide, for what matters.
  - Never put the accent on the night field (2.7:1).
  - No `--c-ok`/`--c-warn`/`--c-stop` on slides.
- **Charts:** load the `dataviz` skill first. Use true chart forms and direct labels; one series in the accent and the rest in ink-soft; honest axes; a source line.
- **Motion:** transform and opacity only, tied to the idea, complete at rest.
  - `[data-in]` elements rise in on entry (opt-in).
  - Reduced motion and print turn every animation off.
- **Chrome 106 rules (CONTRACT §10):** no nesting, `color-mix`, `oklch`, `dvh` or `text-wrap: balance`.
- **No machine marks:** no tracked-caps eyebrows, 01/02/03 numbering, accent bars, big soft shadows, gradients, glow, emoji, coloured words in headlines, or everything centred.
