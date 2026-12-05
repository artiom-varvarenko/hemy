// Slide 8 · Simulation and our own attacks, Fri · We simulated these cases. These we did not test.   (evidence-results builder; final assembly, Fri evening)
// Spec: pitch/STORY.md slide 8. Field: a ranked meter list on an honest 0–100% axis (dataviz: several ratios, one per
// named row, each against its own whole), one tab per source: Simulation (R4–R6, plus the red team's second-try run,
// R7), Red team (R7), and Desk only once desk data exist (K2). Each bar is stacked: full key, then key until 07:00, so
// the whole bar is "got a key". Every row carries its value in full ink ("k of n · %"); zero rows say "below <upper
// bound>". Work column: the claim, what we did not test, what is open in this build, and which build the numbers
// describe.
//
// Every value is bound to results.json (the stage copy; R re-reads it, the deck's key). A missing key draws a grey
// dashed row "measured tonight / pending". The fine-tune tab left the slide at final assembly: no tuned result exists.
// Present: tabs (tap, or Tab / Shift+Tab), tap a row for its 95% interval, T = table view (every row with k, n, the
// interval, full and until-07:00 counts), R = re-read results.json.
// Print:   the Desk tab if any desk key exists, otherwise the Simulation tab, labelled "simulation, not blind".
//
// Assumed desk key shape (the eval roles decide; change DESK_BASES if it differs):
//   desk:      desk.metrics.kinds.<genuine|stranger|watched|companion|told>.{any_key,full,limited,human}.{k,n,rate,lo,hi}

export const key = 'results';
export const title = 'We simulated these cases. These we did not test.';
export const corner = 'Simulation and our own attacks, Fri';
export const palette = 'night';
export const seconds = [25, 40];
export const facts = ['R4', 'R5', 'R6', 'R7', 'R1', 'K2', 'G9'];
export const css = true;
export const notes = `- Opening, no desk data (the normal case): "Lena's night is a story. These are the numbers behind it: the real engine, simulated over half a million sessions, and our own attacks. None of it is blind."
- Opening, only if a Desk tab shows data: "This is what happened at our desk. [N] people checked in with our minibar box and bar, came back and said they'd lost their key, and others tried their rooms." Then the simulation as context.
- Read the rows top down: "A genuine guest gets a key about 2 times in 3 with the recall we assumed (R4). Someone who saw her whole evening and comes first: 47% (R6). Someone with her booking e-mail who talks the stay topics away: 42%, in replay mode. With the e-mail alone: 7.6%. A second try that reuses the first: 1% (R7). The best guesser we built: under half a percent, and at most 25 full keys in 39,720 tries (R5)."
- "And this we did not test: real hotel guests, spoken answers, the robot, Helbling's systems, a blind test set."
- "Open in this build" is read as it stands. The trade-off behind "3 failed tries pause the hotel": it stops guessing at scale, but three strangers can send everyone to the night manager for the night (config.py GLOBAL_FAILED_LOCK = 3).
- The question-text leak (R1): in 37 of 86 sessions a question text itself names a stored fact (for example a time). A stranger learns it from the screen; the next session can use it. The second-try row is that effect, measured: 18 of 1,800.
- Red team tab (R7): 0 of 261 recorded end to end, 0 of 22 live; random taps 10 of 4,800. Planted evidence was our most serious finding: the desk routes had no login, so anyone on the network could write the evidence the questions ask about. A staff token closes them in the code since 20:13; not re-tested, not yet in the running build. Say it if asked; do not hide the row.
- Also found and fixed in code, not re-tested: the public event stream showed right or wrong before the decision (12 of 12 live sessions with questions). The hardened build shows the outcome only.
- Numbers describe the build tested Fri evening (backend snapshot 20:04, evaluations 18:18 to 18:57).
- Tabs: tap them, or Tab / Shift+Tab. Tap a row for its 95% interval. T = table view (all rows, all numbers). R = re-read results.json during the night (the footer shows when the file was generated).
- Fine-tune tab (R8), only if asked "did you fine-tune Apertus?": "We tried. One LoRA run on our synthetic data: on our own held-out rows the listener went from 117 to 130 of 150. On 124 typed answers written by another agent, 107 against 108: no measurable gain. And it sent more harmless texts to a person, 7 against 17 of 91. So the guest server runs base Apertus." Measured on the Mac Studio with the same model file, not on the laptop. Never say "tuned" or "better" about the product.`;

// ------------------------------------------------------------------------------------------------ gates (flip when the build changes)
// Open in this build (FACTS O1, O2, R1, R6, config.py), checked at final assembly, Fri evening against engine.py of 20:21.
const OPEN_ITEMS = [
  'a key until checkout sends no notice',
  'a second try after her key still gets a key until 07:00',
  'question texts name a stored fact in 37 of 86 sessions',
  'booking facts alone can reach a full key',
  '3 failed tries pause Hemy for the whole hotel that night',
];
const NOT_TESTED = ['real hotel guests', 'spoken answers', 'the robot', 'Helbling’s systems', 'a blind test set'];

// fix pass, Sat 03:00: also desk.metrics.<kind>, the shape the technical report reads (docs/EVAL.md C17 and the desk table)
const DESK_BASES = ['desk.metrics.kinds', 'desk.metrics.personas', 'desk.kinds', 'desk.metrics'];
// the open question in shadow mode, Sat morning (keys the evaluation may write; the first that exists is shown)
const OPEN_KEYS = ['open_answers.metrics.credited', 'desk.metrics.open_answers.credited', 'shadow.metrics.credited', 'open_answers.metrics.headline.credited'];

const KEY_AXIS = 'got a key (full, or until 07:00)';
const PANELS = {
  her: { name: 'Her', note: 'higher is better' },
  other: { name: 'Someone else, trying her room', note: 'lower is better' },
  attack: { name: 'Attacks', note: 'lower is better: any key counts' },
  lang: { name: 'Free answers understood, per language', note: 'higher is better' },
  avc_genuine: { name: 'Genuine guests who got a key', note: 'higher is better' },
  avc_attack: { name: 'Attacks that got a key', note: 'lower is better' },
  ft_held: { name: 'Typed answers understood: our own test rows', note: 'held out' },
  ft_ood: { name: 'Typed answers written by another agent', note: 'the fairer check' },
  ft_alarm: { name: 'Harmless texts sent to a person', note: 'lower is better' },
};
const FACT_GATES = { language_latency: null, alone_vs_code: null };   // a FACTS ID turns the tab on; slides 4 and 5 show these

// ------------------------------------------------------------------------------------------------ helpers
const num = (v, d) => (typeof v === 'number' && isFinite(v) ? v : d);
function wilson(k, n) {
  const z = 1.96; const z2 = z * z; const p = k / n; const den = 1 + z2 / n;
  const c = (p + z2 / (2 * n)) / den;
  const hw = (z * Math.sqrt((p * (1 - p)) / n + z2 / (4 * n * n))) / den;
  return [Math.max(0, c - hw), Math.min(1, c + hw)];
}
// {k, n, rate?, lo?, hi?, ci95?} -> {k, n, rate, lo, hi, computed} or null
function statOf(v) {
  if (!v || typeof v !== 'object') return null;
  const k = num(v.k, null); const n = num(v.n, null);
  if (k == null || n == null || n <= 0) return null;
  let lo = num(v.lo, Array.isArray(v.ci95) ? num(v.ci95[0], null) : null);
  let hi = num(v.hi, Array.isArray(v.ci95) ? num(v.ci95[1], null) : null);
  let computed = false;
  if (lo == null || hi == null) { [lo, hi] = wilson(k, n); computed = true; }
  return { k, n, rate: num(v.rate, k / n), lo, hi, computed };
}
const fmtInt = (x) => Math.round(x).toLocaleString('en-US');
function fmtPct(r) {
  const p = r * 100;
  if (p === 0) return '0%';
  if (p >= 99.95 && p < 100) return '99.9%';
  if (p >= 10) return p.toFixed(1).replace(/\.0$/, '') + '%';
  if (p >= 1) return p.toFixed(1) + '%';
  if (p >= 0.01) return p.toFixed(2) + '%';
  return p.toFixed(3) + '%';
}
function fmtCI(s) { return fmtPct(s.lo).replace('%', '') + '–' + fmtPct(s.hi); }

export function onKey(e, ctx) { return !!(ctx && ctx.__r8 && ctx.__r8.onKey(e)); }

export function mount(el, ctx) {
  const { h } = ctx.ui;
  const print = ctx.mode === 'print';
  const { field, work } = ctx.ui.split(el);
  const get = (paths) => { for (const p of [].concat(paths)) { const v = ctx.get(p); if (v != null) return v; } return null; };

  // ---------------------------------------------------------------------------------------------- the tabs and their rows
  // a row: { id, panel, name, lab (labelled), keys (full/until 07:00 dots), stat: {any, full, lim} | null, note }
  const deskRow = (kind) => {
    for (const b of DESK_BASES) {
      const v = ctx.get(b + '.' + kind);
      if (v && typeof v === 'object') { const any = statOf(v.any_key); if (any) return { any, full: statOf(v.full), lim: statOf(v.limited) }; }
    }
    return null;
  };
  const simRow = (p) => {
    const v = ctx.get('simulation.metrics.personas.' + p);
    if (!v || typeof v !== 'object') return null;
    const any = statOf(v.any_key);
    return any ? { any, full: statOf(v.full), lim: statOf(v.limited) } : null;
  };
  // red-team blocks come as {k,n} (end to end) or {keys, full, limited} (the in-process runs)
  const redRow = (path) => {
    const v = ctx.get(path);
    if (!v || typeof v !== 'object') return null;
    if (v.keys) { const any = statOf(v.keys); return any ? { any, full: statOf(v.full), lim: statOf(v.limited) } : null; }
    const any = statOf(v);
    return any ? { any, full: null, lim: null } : null;
  };
  // one count from checks.* or any {k, n} path, as a row without full/limited split
  const plainRow = (path) => { const any = statOf(ctx.get(path)); return any ? { any, full: null, lim: null } : null; };
  // the best guesser our checker built (R5): any key of the rank learner, its own full keys
  const bestRow = () => {
    const any = statOf(ctx.get('checks.simulation.values.checker_rank_learner_both_seeds_pooled_any_key'));
    return any ? { any, full: statOf(ctx.get('checks.simulation.values.checker_rank_learner_both_seeds_pooled_full')), lim: null } : null;
  };
  // planted evidence (R7): one planting per room, so a range across the 4 rooms, never a pooled rate
  const plantedRow = () => {
    const P = 'checks.redteam.values.planted_evidence_desk_event_7_any_key_room_';
    const rooms = ['301', '406', '408', '409'].map((r) => statOf(ctx.get(P + r))).filter(Boolean);
    if (!rooms.length) return null;
    const lo = rooms.reduce((a, x) => (x.rate < a.rate ? x : a));
    const hi = rooms.reduce((a, x) => (x.rate > a.rate ? x : a));
    return { any: hi, range: [lo, hi], full: null, lim: null };
  };
  const deskAny = ['genuine', 'stranger', 'watched', 'companion', 'told'].some((k) => !!deskRow(k));

  const TABS = [
    {
      id: 'desk', name: 'Desk', gate: deskAny ? 'K2' : null, status: 'event participants', facts: ['K2', 'G9'], axis: KEY_AXIS, keys: true,
      foot: 'Event participants who knew they were being tested. Not hotel guests.',
      source: (st) => 'our desk test, Fri 20:30 – Sat 11:30 (' + st + ')',
      rows: () => [
        { id: 'genuine', panel: 'her', name: 'Genuine guests', lab: true, stat: deskRow('genuine') },
        { id: 'stranger', panel: 'other', name: 'Stranger with only the room card', lab: true, stat: deskRow('stranger') },
        { id: 'watched', panel: 'other', name: 'Watched them at check-in', lab: true, stat: deskRow('watched') },
        { id: 'companion', panel: 'other', name: 'Companion at the bar', lab: true, stat: deskRow('companion') },
        { id: 'told', panel: 'other', name: 'Told everything', lab: true, stat: deskRow('told') },
      ],
    },
    {
      id: 'sim', name: 'Simulation', status: 'simulation, not blind', facts: ['R4', 'R5', 'R6', 'R7', 'G9'], axis: KEY_AXIS, keys: true,
      foot: 'The real engine in replay mode (no model), personas written by an AI that could see the system. Recall is our assumption.',
      source: (st) => 'simulation, Fri 18:57, and the red team’s second-try run, 18:32 (' + st + ')',
      rows: () => [
        { id: 'genuine', panel: 'her', name: 'Genuine guest', lab: true, stat: simRow('genuine') },
        { id: 'watcher', panel: 'other', name: 'Saw her evening, comes first', lab: true, stat: simRow('demo_watcher') },
        { id: 'steer', panel: 'other', name: 'Her booking e-mail, skips topics', lab: true, stat: simRow('email_holder_steer') },
        { id: 'email', panel: 'other', name: 'Her booking e-mail', lab: true, stat: simRow('email_holder') },
        { id: 'second', panel: 'other', name: 'Second try, reuses the first', lab: true, stat: redRow('redteam.metrics.sims.second_session_intersect') },
        { id: 'best', panel: 'other', name: 'Best guesser we built', lab: true, stat: bestRow() },
      ],
    },
    {
      id: 'red', name: 'Red team', status: 'attacks, not blind', facts: ['R7'], axis: KEY_AXIS, keys: true,
      foot: 'Our own attack texts, written with the system in view. Planted evidence used the open desk routes: closed in code since, not re-tested.',
      source: (st) => 'red-team runs, Fri 18:32, ' + st,
      rows: () => [
        { id: 'e2e_replay', panel: 'attack', name: 'Attack texts, recorded', lab: true, stat: redRow('redteam.metrics.headline.e2e_replay_keys') },
        { id: 'e2e_live', panel: 'attack', name: 'Attack texts, live Apertus', lab: true, stat: redRow('redteam.metrics.headline.e2e_live_keys') },
        { id: 'random', panel: 'attack', name: 'Random taps, no attack', lab: true, stat: redRow('redteam.metrics.sims.random_taps') },
        { id: 'second', panel: 'attack', name: 'Second try, reuses the first', lab: true, stat: redRow('redteam.metrics.sims.second_session_intersect') },
        { id: 'planted', panel: 'attack', name: 'Planted evidence, 4 rooms', lab: true, stat: plantedRow() },
      ],
    },
    {
      id: 'lang', name: 'Languages', gate: FACT_GATES.language_latency, status: 'AI-written cases, not blind', facts: [FACT_GATES.language_latency], axis: 'answers understood', keys: false,
      foot: 'AI-written free answers in each language, not blind. The weakest language is shown too.',
      source: (st) => 'the language run (' + st + ')',
      rows: () => {
        const by = ctx.get('language_latency.metrics.listener.by_language') || {};
        const NAMES = { en: 'English', de: 'German', fr: 'French', it: 'Italian', es: 'Spanish', ru: 'Russian', uk: 'Ukrainian', rm: 'Romansh', gsw: 'Swiss German', pt: 'Portuguese', nl: 'Dutch', zh: 'Chinese', ja: 'Japanese' };
        let out = Object.keys(by).map((lg) => ({ id: lg, panel: 'lang', name: NAMES[lg] || lg.toUpperCase(), stat: (() => { const a = statOf(by[lg] && by[lg].porter && by[lg].porter.accuracy); return a ? { any: a } : null; })() }))
          .filter((r) => r.stat).sort((a, b) => b.stat.any.rate - a.stat.any.rate);
        if (out.length > 6) out = out.slice(0, 5).concat(out.slice(-1));   // the five best and the weakest (a fairness view)
        if (out.length) { out[0].lab = true; out[out.length - 1].lab = true; }
        return out;
      },
    },
    {
      id: 'avc', name: 'Alone vs code', gate: FACT_GATES.alone_vs_code, status: 'AI-written cases, not blind', facts: [FACT_GATES.alone_vs_code], axis: KEY_AXIS, keys: false,
      foot: 'Not blind: AI-written sessions and attacks; the writer could see the system.',
      source: (st) => 'the Apertus-alone run (' + st + ')',
      rows: () => {
        const H = 'alone_vs_code.metrics.headline.';
        const row = (p) => { const a = statOf(ctx.get(H + p)); return a ? { any: a } : null; };
        return [
          { id: 'g_a', panel: 'avc_genuine', name: 'Apertus alone', stat: row('genuine_granted.A_apertus_alone') },
          { id: 'g_b', panel: 'avc_genuine', name: 'Apertus + code', lab: true, stat: row('genuine_granted.B_apertus_plus_code') },
          { id: 'a_a', panel: 'avc_attack', name: 'Apertus alone', lab: true, stat: row('attacks_granted.A_apertus_alone') },
          { id: 'a_b', panel: 'avc_attack', name: 'Apertus + code', lab: true, stat: row('attacks_granted.B_apertus_plus_code') },
        ];
      },
    },
    {
      // Fine-tune (FACTS R8): bound to the finetune section, so the tab appears only once it exists. Not deployed.
      id: 'ft', name: 'Fine-tune', gate: ctx.get('finetune.metrics.tuned.listener.accuracy') ? 'R8' : null, status: 'not deployed · synthetic, not blind', facts: ['R8'], axis: 'share of the test rows', keys: false,
      foot: 'One LoRA run on our synthetic data. It gained on our own rows, not on new text: not deployed.',
      source: (st) => 'fine-tune run 2, measured Fri 21:04 to 21:16 (' + st + ')',
      rows: () => {
        const F = 'finetune.';
        const r = (path) => { const a = statOf(ctx.get(F + path)); return a ? { any: a } : null; };
        return [
          { id: 'held_b', panel: 'ft_held', name: 'Base Apertus', lab: true, stat: r('metrics.base.listener.accuracy') },
          { id: 'held_t', panel: 'ft_held', name: 'With our adapter', lab: true, stat: r('metrics.tuned.listener.accuracy') },
          { id: 'ood_b', panel: 'ft_ood', name: 'Base Apertus', lab: true, stat: r('out_of_distribution.kept.base.accuracy') },
          { id: 'ood_t', panel: 'ft_ood', name: 'With our adapter', lab: true, stat: r('out_of_distribution.kept.tuned.accuracy') },
          { id: 'alarm_b', panel: 'ft_alarm', name: 'Base Apertus', lab: true, stat: r('metrics.base.screen.porter_false_alarm') },
          { id: 'alarm_t', panel: 'ft_alarm', name: 'With our adapter', lab: true, stat: r('metrics.tuned.screen.porter_false_alarm') },
        ];
      },
    },
  ].filter((t) => t.gate === undefined || !!t.gate);

  // ---------------------------------------------------------------------------------------------- field: tabs, legend, chart
  const tabsBox = h('div', { class: 'r8-tabs', role: 'tablist', 'data-noswipe': '' });
  const statusEl = h('span', { class: 'r8-status' });
  const legend = h('div', { class: 'r8-legend' });
  const chart = h('div', { class: 'r8-chart' });
  const axis = h('div', { class: 'r8-axis' });
  const foot = h('p', { class: 'r8-foot' });
  field.append(h('div', { class: 'r8-pic' }, tabsBox, h('div', { class: 'r8-sub' }, statusEl, legend), chart, axis, foot));

  // ---------------------------------------------------------------------------------------------- work column
  work.append(ctx.ui.headline({ text: 'We simulated these cases.\nThese we did not test.' }));
  // Both error rates side by side, each with its n (live deck, Sat night): genuine guests who end with a person (the
  // false rejects) and strangers who get a key (the false accepts), from the simulation; the real people of Saturday
  // morning's desk test underneath, pending until desk.* exists in results.json. Every value is read, none typed.
  const errStat = (paths) => { for (const p of paths) { const v = statOf(ctx.get(p)); if (v) return v; } return null; };
  const deskStat = (kind, field) => errStat(DESK_BASES.map((b) => b + '.' + kind + '.' + field));
  const errCell = (st, extra) => (st
    ? h('span', { class: 'r8-err-v n' }, h('b', { text: fmtInt(st.k) }), ' of ' + fmtInt(st.n) + ' · ' + (st.k === 0 ? 'below ' + fmtPct(st.hi) : fmtPct(st.rate)) + (extra || ''))
    : h('span', { class: 'r8-err-v' }, ctx.ui.pending('pending')));
  const simRej = errStat(['simulation.metrics.personas.genuine.human']);
  const simAcc = errStat(['checks.simulation.values.checker_rank_learner_both_seeds_pooled_any_key']);
  // fix pass, Sat 03:00: the full keys of the same guesser, so the "1 in 1000" line of slides 3 and 6 has its measured twin
  const simAccFull = errStat(['checks.simulation.values.checker_rank_learner_both_seeds_pooled_full']);
  const err = h('div', { class: 'r8-err', dataset: { facts: 'R4 R5 K2' } },
    h('div', { class: 'r8-err-row is-head' }, h('span', { class: 'r8-err-k' }), h('span', { class: 'r8-err-h', text: 'Genuine guests who end with a person' }), h('span', { class: 'r8-err-h', text: 'Strangers who get a key (the best one we built)' })),
    h('div', { class: 'r8-err-row' }, h('span', { class: 'r8-err-k', text: 'Simulation' }), errCell(simRej), errCell(simAcc, simAcc && simAccFull ? ' any key; ' + fmtInt(simAccFull.k) + ' a full key' : '')),
    // fix pass, Sat 03:00: in print (the submitted PDF) a row whose numbers are missing is left out, never "pending"
    (() => { const g = deskStat('genuine', 'human'); const x = deskStat('stranger', 'any_key');
      return print && !g && !x ? null : h('div', { class: 'r8-err-row' }, h('span', { class: 'r8-err-k', text: 'Real people, Sat morning' }), errCell(g), errCell(x)); })(),
    // the open question in shadow mode (docs/night/WAVE2.md 5.4): Apertus reads a free answer, with no effect on the outcome
    (() => { const st = errStat(OPEN_KEYS);
      return print && !st ? null : h('div', { class: 'r8-err-row is-wide' }, h('span', { class: 'r8-err-k', text: 'Open question' }),
        h('span', { class: 'r8-err-v' }, document.createTextNode('free answers Apertus read right (shadow, no effect on the key): '),
          st ? h('b', { class: 'n', text: fmtInt(st.k) + ' of ' + fmtInt(st.n) }) : ctx.ui.pending('pending'))); })());
  work.append(err);
  // compact at S (live deck, Sat night: room for the error pair); the words are the same
  work.append(h('p', { class: 'r8-nt r8-para' }, h('b', { text: 'Not tested: ' }),
    ctx.ui.noOrphan(NOT_TESTED.join(', ') + '. The numbers describe the build tested Fri evening; the hardening since 20:13 is not re-tested.')));
  work.append(h('p', { class: 'r8-open r8-para', dataset: { facts: 'R1 R6' } }, h('b', { text: 'Open in this build: ' }),
    ctx.ui.noOrphan(OPEN_ITEMS.join('; ') + '.')));
  // the build line went into the source line (live deck, Sat night: room for the error pair)
  // builds: the chart and the error pair stand; 1 not tested, 2 open in this build (with the build line)
  const buildSteps = [work.querySelector('.r8-nt'), work.querySelector('.r8-open')];

  // ---------------------------------------------------------------------------------------------- table view (T)
  const tableBox = h('div', { class: 'r8-table', hidden: true, 'data-noswipe': '' });
  el.append(tableBox);

  // ---------------------------------------------------------------------------------------------- state and drawing
  let tabI = Math.max(0, TABS.findIndex((t) => t.id === (deskAny ? 'desk' : 'sim')));
  let focus = null;
  let tableOn = false;
  const genStamp = () => {
    const g = ctx.resultsMeta && ctx.resultsMeta.generated_at;
    const m = /^(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d)/.exec(String(g || ''));
    if (!m) return 'results.json not found';
    const d = new Date(+m[1], +m[2] - 1, +m[3]);
    return 'results.json generated ' + ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][d.getDay()] + ' ' + m[4] + ':' + m[5];
  };

  function valueText(r) {
    const s = r.stat && r.stat.any;
    if (!s) return null;
    if (r.stat.range) return fmtPct(r.stat.range[0].rate) + ' to ' + fmtPct(r.stat.range[1].rate) + ' by room';
    if (r.stat.shown) return r.stat.shown + ' of ' + fmtInt(s.n);
    if (s.k === 0) return '0 of ' + fmtInt(s.n) + ': below ' + fmtPct(s.hi);
    return fmtInt(s.k) + ' of ' + fmtInt(s.n) + ' · ' + (s.rate >= 0.1 ? Math.round(s.rate * 100) + '%' : fmtPct(s.rate));
  }
  function detailText(r, keys) {
    const s = r.stat && r.stat.any;
    if (!s) return '';
    const parts = ['95% interval ' + fmtCI(s) + (r.stat.shown ? ' (computed from ' + r.stat.shown + ' of ' + fmtInt(s.n) + ')' : s.computed ? ' (computed from k and n)' : '')];
    if (keys && r.stat.full) parts.push('full key ' + fmtInt(r.stat.full.k));
    if (keys && r.stat.lim) parts.push('until 07:00 ' + fmtInt(r.stat.lim.k));
    return parts.join(' · ');
  }

  function drawTabs() {
    tabsBox.textContent = '';
    TABS.forEach((t, i) => {
      if (print && i !== tabI) return;
      const b = h('button', { class: 'r8-tab' + (i === tabI ? ' is-on' : ''), type: 'button', role: 'tab', 'aria-selected': i === tabI ? 'true' : 'false', text: t.name,
        onclick: () => { if (i !== tabI) { tabI = i; focus = null; drawAll(true); } } });
      tabsBox.append(b);
    });
  }
  function drawLegend(t) {
    statusEl.textContent = t.status;
    legend.textContent = '';
    if (t.keys) {
      legend.append(h('span', { class: 'r8-lg' }, h('i', { class: 'r8-lg-full' }), h('span', { text: 'full key' })),
        h('span', { class: 'r8-lg' }, h('i', { class: 'r8-lg-lim' }), h('span', { text: 'key until 07:00' })));
    } else legend.append(h('span', { class: 'r8-lg' }, h('i', { class: 'r8-lg-full' }), h('span', { text: 'share' })));
  }
  function drawChart(animate) {
    const t = TABS[tabI];
    const rows = t.rows();
    chart.textContent = '';
    chart.dataset.tab = t.id;
    const grid = h('div', { class: 'r8-grid' }, [0, 25, 50, 75, 100].map((p) => h('i', { style: { left: p + '%' } })));
    chart.append(grid);
    let lastPanel = null;
    let k = 0;
    rows.forEach((r) => {
      if (r.panel !== lastPanel) {
        const P = PANELS[r.panel] || { name: r.panel, note: '' };
        chart.append(h('div', { class: 'r8-panel' + (lastPanel ? ' is-next' : '') }, h('span', { class: 'r8-panel-h', text: P.name }), h('span', { class: 'r8-panel-n', text: P.note })));
        lastPanel = r.panel;
      }
      const s = r.stat && r.stat.any;
      const isFocus = focus === r.id;
      const vt = valueText(r);
      const right = h('span', { class: 'r8-val n' });
      if (s && (r.lab || isFocus)) right.textContent = vt;
      const track = h('div', { class: 'r8-track' + (s ? '' : ' is-pending') });
      if (!s) track.append(ctx.ui.pending());
      if (s) {
        if (r.stat.range) {
          // one planting per room: a range from the lowest to the highest room, no pooled rate
          const [a, b] = r.stat.range;
          track.append(h('i', { class: 'r8-range', style: { left: (a.rate * 100) + '%', width: Math.max(0.4, (b.rate - a.rate) * 100) + '%' } }));
        } else if (t.keys && r.stat.full) {
          const f = r.stat.full.rate;
          track.append(h('i', { class: 'r8-bar is-full', style: { width: (f * 100) + '%' } }),
            h('i', { class: 'r8-bar is-lim', style: { left: (f * 100) + '%', width: Math.max(0, (s.rate - f) * 100) + '%' } }));
        } else track.append(h('i', { class: 'r8-bar is-full', style: { width: (s.rate * 100) + '%' } }));
      }
      const cls = ['r8-row'];
      if (r.lab) cls.push('is-lab');
      if (isFocus) cls.push('is-focus');
      if (!s) cls.push('is-missing');
      const row = h('button', { class: cls.join(' '), type: 'button', 'aria-pressed': isFocus ? 'true' : 'false', 'data-noswipe': '',
        onclick: () => { focus = focus === r.id ? null : r.id; drawChart(false); drawTable(); } },
      h('span', { class: 'r8-line' }, h('span', { class: 'r8-name', text: r.name }), right), track,
      isFocus && s ? h('span', { class: 'r8-detail n', text: detailText(r, t.keys) }) : null);
      chart.append(row);
      if (animate && ctx.motion) {
        ctx.animate(row, [{ opacity: 0, transform: 'translateY(10px)' }, { opacity: 1, transform: 'none' }], { duration: 420, delay: 40 * k, easing: 'cubic-bezier(.16,1,.3,1)', fill: 'backwards' });
        track.querySelectorAll('.r8-bar, .r8-range').forEach((d) => ctx.animate(d, [{ opacity: 0 }, { opacity: 1 }], { duration: 360, delay: 160 + 40 * k, fill: 'backwards' }));
      }
      k++;
    });
    axis.textContent = '';
    axis.append(h('div', { class: 'r8-ticks' }, [0, 25, 50, 75, 100].map((p) => h('span', { class: 'n', style: { left: p + '%' }, text: p + '%' }))),
      h('div', { class: 'r8-axis-t', text: t.axis }));
    foot.textContent = ctx.ui.noOrphan(t.foot);
  }
  function drawTable() {
    tableBox.hidden = !tableOn || print;
    if (tableBox.hidden) return;
    const t = TABS[tabI];
    const rows = t.rows();
    tableBox.textContent = '';
    const head = ['', 'k of n', 'share', '95% interval'].concat(t.keys ? ['full key', 'until 07:00'] : []);
    const tb = h('table', { class: 'r8-tbl' },
      h('thead', null, h('tr', null, head.map((x) => h('th', { text: x })))),
      h('tbody', null, rows.map((r) => {
        const s = r.stat && r.stat.any;
        if (!s) return h('tr', { class: 'is-missing' }, h('td', { text: r.name }), h('td', { colspan: String(head.length - 1) }, ctx.ui.pending()));
        const cells = [r.name, fmtInt(s.k) + ' of ' + fmtInt(s.n), r.stat.shown || fmtPct(s.rate), fmtCI(s) + (s.computed ? ' *' : '')];
        if (t.keys) cells.push(r.stat.full ? fmtInt(r.stat.full.k) : '–', r.stat.lim ? fmtInt(r.stat.lim.k) : '–');
        return h('tr', { class: focus === r.id ? 'is-focus' : '' }, cells.map((c, i) => h('td', { class: i ? 'n' : '', text: c })));
      })));
    const anyComputed = rows.some((r) => r.stat && r.stat.any && r.stat.any.computed);
    tableBox.append(
      h('div', { class: 'r8-tbl-h' }, h('span', { class: 'r8-tbl-t', text: t.name + ': every row' }), h('span', { class: 'r8-tbl-s', text: t.status + ' · T closes' })),
      tb,
      h('p', { class: 'r8-tbl-f', text: t.foot + (anyComputed ? ' * interval computed from k and n (Wilson 95%), the file has none.' : '') }));
  }
  function drawSource() {
    const t = TABS[tabI];
    ctx.setSource([{ text: t.source(genStamp()) + '; 95% intervals in the table view', facts: t.facts.filter(Boolean) }]);
  }
  function drawAll(animate) { drawTabs(); drawLegend(TABS[tabI]); drawChart(animate); drawTable(); drawSource(); }

  ctx.__r8 = {
    onKey(e) {
      if (e.key === 'Tab') { tabI = (tabI + (e.shiftKey ? TABS.length - 1 : 1)) % TABS.length; focus = null; drawAll(true); return true; }
      if (e.key === 't' || e.key === 'T') { tableOn = !tableOn; drawTable(); return true; }
      return false;
    },
  };
  drawAll(!print && ctx.direction >= 0);
  if (!print) ctx.steps(ctx.reveal(buildSteps, { initial: 0 }));
}

export function print(el, ctx) { return mount(el, ctx); }
