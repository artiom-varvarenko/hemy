// End-to-end test of the language lab against the REAL voice service with the REAL engine (faster-whisper
// large-v3-turbo int8 on the CPU, Silero VAD, Piper TTS, replies from Apertus). No fake engine, no mock.
//
// Part 1, one Chromium per language (closed between languages): Chromium's fake microphone plays one clip
// (--use-file-for-fake-audio-capture) into /static/voice/index.html; the test taps the mic, the turn ends on
// silence, and it records: detected language and p, decision, reason, transcript, reply language and text,
// whether /tts answered with audio and the page entered 'speaking', and the times (/listen server ms, /listen wall,
// /reply wall, /tts wall, tap-to-speaking).
// Part 2, one Chromium, one session, 6 turns with code-switching (stickiness). Chromium's fake device plays one
// file per launch only, so here getUserMedia is replaced (in the page, before load) by a stream from an
// AudioContext that plays the next clip; voice.js itself is unchanged and still records, resamples and uploads.
//
// Run (voice service with the real engine and Piper on a test port, HEMY_VOICE_DEV=1):
//   VOICE_PORT=8044 PIPER_PORT=8045 HEMY_VOICE_DEV=1 HEMY_VOICE_REPLY=auto src/tools/voice/run_voice.sh &
//   BASE=http://127.0.0.1:8044/ node src/tests/e2e/voice_real_e2e.mjs
// Env: BASE, OUT (screenshots, default docs/voice/shots), RESULTS (JSON), PART (1, 2 or both), LANGS (subset).
import { createRequire } from 'module';
import { spawnSync } from 'child_process';
import fs from 'fs';
import os from 'os';
import path from 'path';

const PW_DIR = process.env.PLAYWRIGHT_DIR || '/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/';
const { chromium } = createRequire(PW_DIR)('playwright');
const BASE = (process.env.BASE || 'http://127.0.0.1:8044/').replace(/\/?$/, '/');
const VB = '/api/voice';
const HEMY = new URL('../../../', import.meta.url).pathname;
const AUDIO = HEMY + 'src/data/eval/voice/audio/';
const OUT = process.env.OUT || HEMY + 'docs/voice/shots';
const PART = process.env.PART || 'both';
const TMP = fs.mkdtempSync(path.join(process.env.TMP || os.tmpdir(), 'hemy-voice-real-'));
fs.mkdirSync(OUT, { recursive: true });
if (/:8000\/?$/.test(new URL(BASE).origin)) { console.error('not against :8000'); process.exit(2); }

const rows = [];
const fails = [];
function check(name, cond, detail) {
  console.log(`${cond ? 'PASS' : 'FAIL'}  ${name}${detail ? '  (' + detail + ')' : ''}`);
  if (!cond) fails.push(`${name}: ${detail || ''}`);
  return !!cond;
}

// parts: [{quiet: s} | {file, from, to}] -> one WAV PCM16 mono 16 kHz
function makeWav(name, parts) {
  const out = path.join(TMP, name + '.wav');
  const fmt = 'aformat=sample_fmts=fltp:sample_rates=16000:channel_layouts=mono';
  const args = ['-hide_banner', '-loglevel', 'error', '-y'];
  const chains = [];
  parts.forEach((p, k) => {
    if (p.quiet) {
      args.push('-f', 'lavfi', '-t', String(p.quiet), '-i', 'anoisesrc=color=pink:amplitude=0.0008:sample_rate=16000');
      chains.push(`[${k}:a]${fmt}[p${k}]`);
    } else {
      args.push('-i', AUDIO + p.file);
      chains.push(`[${k}:a]aresample=16000,${fmt},atrim=${p.from || 0}:${p.to},asetpts=PTS-STARTPTS[p${k}]`);
    }
  });
  args.push('-filter_complex', chains.join(';') + `;${parts.map((_, k) => `[p${k}]`).join('')}concat=n=${parts.length}:v=0:a=1[o]`,
    '-map', '[o]', '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le', out);
  const r = spawnSync('ffmpeg', args, { encoding: 'utf8' });
  if (r.status !== 0) throw new Error('ffmpeg: ' + r.stderr);
  return out;
}

const LANGS = [
  { name: 'de', file: 'fleurs/de_de/10058186628567796965.wav', to: 9.9, want: 'de' },
  { name: 'fr', file: 'fleurs/fr_fr/10138021779681596478.wav', to: 8.28, want: 'fr' },
  { name: 'it', file: 'fleurs/it_it/1006729518827641482.wav', to: 7.08, want: 'it' },
  { name: 'en', file: 'fleurs/en_us/10052240106321793346.wav', to: 8.76, want: 'en' },
  // Spanish is not a hotel language: expect "I heard Spanish" (unsupported) and an offer, no switch to es
  { name: 'es', file: 'fleurs/es_419/1008205615316519958.wav', to: 9.72, want: null },
  { name: 'gsw-BL', file: 'asgdts/027a7d53-5a43-4f70-b93b-62f049953549.wav', to: 10.47, want: 'de' },
  { name: 'gsw-ZH', file: 'asgdts/01de726d-2861-4c77-b12a-8e33521c006a.wav', to: 8.49, want: 'de' },
  // French and Italian get extra speakers, plus a short first turn (about 2 s of audio: Hemy may ask; then the
  // first button must be the guest's language)
  { name: 'fr2', file: 'fleurs/fr_fr/10043298898524273336.wav', to: 10.2, want: 'fr' },
  { name: 'fr3', file: 'fleurs/fr_fr/10221277978969763776.wav', to: 8.4, want: 'fr' },
  { name: 'fr-short', file: 'fleurs/fr_fr/10174413140250646001.wav', to: 2.8, want: 'fr' },
  { name: 'it2', file: 'fleurs/it_it/10127750728509182272.wav', to: 9.6, want: 'it' },
  { name: 'it3', file: 'fleurs/it_it/10168148107941542925.wav', to: 9.6, want: 'it' },
  { name: 'it-short', file: 'fleurs/it_it/1006729518827641482.wav', to: 2.8, want: 'it' },
];

// network timing of the voice routes, per page
function watch(page) {
  const log = [];
  const starts = new Map();
  page.on('request', (q) => { const u = new URL(q.url()).pathname; if (u.startsWith(VB)) starts.set(q, Date.now()); });
  page.on('response', async (x) => {
    const u = new URL(x.url()).pathname;
    if (!u.startsWith(VB)) return;
    const t0 = starts.get(x.request()) || Date.now();
    const e = { path: u.slice(VB.length), status: x.status(), wall: Date.now() - t0, at: Date.now(), type: x.headers()['content-type'] || '' };
    try {
      if (e.path === '/tts') e.bytes = (await x.body()).length;
      else if (e.type.includes('json')) e.json = await x.json();
      if (e.path === '/tts') e.req = JSON.parse(x.request().postData() || '{}');
    } catch (err) { e.err = String(err); }
    log.push(e);
  });
  return log;
}

async function waitFor(fn, ms) { const t = Date.now(); while (Date.now() - t < ms) { const v = fn(); if (v) return v; await new Promise((r) => setTimeout(r, 100)); } return null; }

async function oneTurn(page, log, label, { tapAt, shot }) {
  const n0 = log.length;
  const t0 = tapAt || Date.now();
  if (!tapAt) await page.click('#mic');
  const listen = await waitFor(() => log.slice(n0).find((e) => e.path === '/listen'), 60000);
  if (!listen) return { label, error: 'no /listen answer within 60 s' };
  const r = listen.json || {};
  const row = { label, status: listen.status, lang: r.lang, p: r.confidence, decision: r.decision, reason: r.reason,
    reply_lang: r.reply_lang, heard: r.heard, offer: r.offer, locked: r.locked, buttons: r.buttons, speech_ms: r.speech_ms,
    server_ms: r.ms, listen_wall: listen.wall, tap_to_result: listen.at - t0, transcript: r.transcript, turn: r.turn };
  if (listen.status !== 200) { row.error = JSON.stringify(r); return row; }
  const answers = r.decision !== 'ask' && r.reason !== 'no_speech';
  if (answers) {
    const rep = await waitFor(() => log.slice(n0).find((e) => e.path === '/reply'), 60000);
    if (rep) { row.reply_status = rep.status; row.reply_wall = rep.wall; row.reply_source = rep.json && rep.json.source; row.reply_text = rep.json && rep.json.reply; row.reply_lang_api = rep.json && rep.json.lang; }
  }
  // Hemy speaks: a /tts answer with audio, and the page in 'speaking'
  const tts = await waitFor(() => log.slice(n0).find((e) => e.path === '/tts'), answers ? 40000 : 6000);
  if (tts) { row.tts_status = tts.status; row.tts_bytes = tts.bytes; row.tts_wall = tts.wall; row.tts_lang = tts.req && tts.req.lang; row.tts_text = tts.req && String(tts.req.text || '').slice(0, 120); }
  const spoke = await page.waitForFunction(() => window.__lab.voice.state === 'speaking', null, { timeout: tts ? 15000 : 1000 }).then(() => true, () => false);
  row.spoke = spoke;
  if (spoke) row.tap_to_speaking = Date.now() - t0;
  row.screen = await page.evaluate(() => ({ answer: document.getElementById('answerText').textContent, body: document.body.innerText.slice(0, 600) }));
  if (shot) await page.screenshot({ path: path.join(OUT, shot) });
  if (spoke) await page.waitForFunction(() => window.__lab.voice.state !== 'speaking', null, { timeout: 60000 }).catch(() => {});
  await page.waitForTimeout(400);
  return row;
}

const health = await fetch(BASE + 'api/voice/health').then((r) => r.json()).catch(() => ({}));
console.log(`INFO health engine=${health.engine} loaded=${health.loaded} tts_ok=${health.tts_ok} models=${JSON.stringify(health.models)}`);
if (health.engine !== 'cpu' && health.engine !== 'igpu') { console.error('not the real engine'); process.exit(2); }
const URL_LAB = BASE + 'static/voice/index.html?debug=1&base=' + encodeURIComponent(VB);

// ---------------------------------------------------------------- part 1
if (PART !== '2') {
  const only = (process.env.LANGS || '').split(',').filter(Boolean);
  for (const c of LANGS) {
    if (only.length && !only.includes(c.name)) continue;
    const wav = makeWav(c.name, [{ quiet: 0.6 }, { file: c.file, to: c.to }, { quiet: 3 }]);
    const browser = await chromium.launch({ args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream',
      `--use-file-for-fake-audio-capture=${wav}%noloop`, '--autoplay-policy=no-user-gesture-required'] });
    try {
      const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, permissions: ['microphone'] });
      const page = await ctx.newPage();
      const errors = [];
      page.on('pageerror', (e) => errors.push(String(e)));
      const log = watch(page);
      await page.goto(URL_LAB);
      await page.waitForSelector('body[data-ready="1"]', { timeout: 15000 });
      const row = await oneTurn(page, log, c.name, { shot: `real-${c.name}-1280x800.png` });
      row.clip = c.file; row.want = c.want; row.page_errors = errors;
      rows.push(row);
      console.log('ROW ' + JSON.stringify(row));
      if (c.want) {
        if (row.decision === 'ask') check(`[${c.name}] Hemy asks; first button is ${c.want}`, (row.buttons || [])[0] === c.want, `lang ${row.lang} p ${row.p} speech ${row.speech_ms} ms reason ${row.reason} buttons ${JSON.stringify(row.buttons)}`);
        else check(`[${c.name}] reply language ${c.want}`, row.reply_lang === c.want,`lang ${row.lang} p ${row.p} decision ${row.decision} reason ${row.reason} reply_lang ${row.reply_lang}`);
        if (row.decision !== 'ask') {
          check(`[${c.name}] /reply in ${c.want}`, row.reply_status === 200 && row.reply_lang_api === c.want, `${row.reply_status} ${row.reply_source} ${row.reply_wall} ms: ${String(row.reply_text).slice(0, 100)}`);
          check(`[${c.name}] Hemy spoke (TTS audio, state speaking)`, row.spoke && row.tts_status === 200 && row.tts_bytes > 1000 && row.tts_lang === c.want, `tts ${row.tts_status} ${row.tts_bytes} B lang ${row.tts_lang} in ${row.tts_wall} ms`);
        }
      } else {
        check(`[${c.name}] unsupported language: no switch to it, heard reported`, row.reply_lang !== 'es' && row.heard, `lang ${row.lang} decision ${row.decision} reason ${row.reason} heard ${JSON.stringify(row.heard)} reply_lang ${row.reply_lang}`);
      }
      check(`[${c.name}] no page errors`, errors.length === 0, errors.join(' | '));
    } finally { await browser.close(); }
  }
}

// ---------------------------------------------------------------- part 2: one session, 6 turns, code-switching
const INJECT = () => {
  window.__clips = [];   // set by the test before each tap: the URL of the clip to play as the microphone
  const md = navigator.mediaDevices;
  md.getUserMedia = async () => {
    const url = window.__clips.shift();
    const ac = new AudioContext({ sampleRate: 48000 });
    const buf = await ac.decodeAudioData(await (await fetch(url)).arrayBuffer());
    const src = ac.createBufferSource(); src.buffer = buf;
    const dst = ac.createMediaStreamDestination();
    src.connect(dst); src.start();
    const s = dst.stream;
    s.getTracks().forEach((t) => { const stop = t.stop.bind(t); t.stop = () => { stop(); try { src.stop(); ac.close(); } catch (e) { /* ignore */ } }; });
    return s;
  };
};
if (PART !== '1') {
  const DE = 'fleurs/de_de/10058186628567796965.wav';
  const GSW = 'asgdts/027a7d53-5a43-4f70-b93b-62f049953549.wav';
  const EN = 'fleurs/en_us/10052240106321793346.wav';
  const FR = 'fleurs/fr_fr/10138021779681596478.wav';
  const FR2 = 'fleurs/fr_fr/10166091086920486572.wav';
  const IT = 'fleurs/it_it/1006729518827641482.wav';
  // expected session language after each turn (rule v1: a later turn moves only with p >= P_STRONG or two
  // confident turns; under 2 s of speech it never moves)
  const TURNS = [
    { name: 't1-de', parts: [{ quiet: 0.5 }, { file: DE, to: 9.9 }, { quiet: 3 }], expect: 'de' },
    { name: 't2-gsw', parts: [{ quiet: 0.5 }, { file: GSW, to: 10.47 }, { quiet: 3 }], expect: 'de' },
    { name: 't3-en-short', parts: [{ quiet: 0.5 }, { file: EN, from: 0.3, to: 1.6 }, { quiet: 3 }], expect: 'de', offer: 'en' },
    { name: 't4-fr', parts: [{ quiet: 0.5 }, { file: FR, to: 8.28 }, { quiet: 3 }], expect: 'fr' },
    { name: 't5-fr', parts: [{ quiet: 0.5 }, { file: FR2, to: 8.34 }, { quiet: 3 }], expect: 'fr' },
    { name: 't6-it', parts: [{ quiet: 0.5 }, { file: IT, to: 7.08 }, { quiet: 3 }], expect: 'it' },
  ];
  const wavs = Object.fromEntries(TURNS.map((t) => [t.name, fs.readFileSync(makeWav(t.name, t.parts))]));
  const browser = await chromium.launch({ args: ['--use-fake-ui-for-media-stream', '--autoplay-policy=no-user-gesture-required'] });
  try {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, permissions: ['microphone'] });
    await ctx.addInitScript(INJECT);
    const page = await ctx.newPage();
    await page.route('**/__clip/*', (route) => {
      const n = decodeURIComponent(new URL(route.request().url()).pathname.split('/').pop());
      route.fulfill({ status: 200, contentType: 'audio/wav', body: wavs[n] });
    });
    const errors = [];
    page.on('pageerror', (e) => errors.push(String(e)));
    const log = watch(page);
    await page.goto(URL_LAB);
    await page.waitForSelector('body[data-ready="1"]', { timeout: 15000 });
    const sessions = new Set();
    for (const t of TURNS) {
      await page.evaluate((u) => window.__clips.push(u), BASE + '__clip/' + t.name);
      const row = await oneTurn(page, log, 'conv ' + t.name, { shot: `real-conv-${t.name}-1280x800.png` });
      row.expect = t.expect;
      row.session = await page.evaluate(() => window.__lab.voice.session);
      sessions.add(row.session);
      rows.push(row);
      console.log('ROW ' + JSON.stringify(row));
      check(`[conv ${t.name}] session language ${t.expect}`, row.reply_lang === t.expect, `lang ${row.lang} p ${row.p} decision ${row.decision} reason ${row.reason} reply_lang ${row.reply_lang} speech ${row.speech_ms} ms`);
      // a short turn heard strongly as another of the four: the 'Continue in X?' chip, no switch (VOICE.md 4.4)
      if (t.offer) {
        check(`[conv ${t.name}] offer chip ${t.offer}`, row.offer === t.offer, `offer ${row.offer} p ${row.p} speech ${row.speech_ms} ms`);
        const chip = await page.evaluate(() => { const r = document.getElementById('offerRow'); return !!r && !r.hidden; });
        check(`[conv ${t.name}] chip shown on screen`, chip, String(chip));
      }
    }
    check('[conv] one session id for all 6 turns', sessions.size === 1, [...sessions].join(','));
    const endP = page.waitForResponse((x) => new URL(x.url()).pathname === VB + '/end', { timeout: 8000 }).catch(() => null);
    await page.click('#newGuest');
    const er = await endP;
    check('[conv] New guest posts /end', er && er.status() === 200, er ? String(er.status()) : 'none');
    check('[conv] no page errors', errors.length === 0, errors.join(' | '));
  } finally { await browser.close(); }
}

fs.rmSync(TMP, { recursive: true, force: true });
const res = process.env.RESULTS || path.join(OUT, 'voice_real_e2e.json');
fs.writeFileSync(res, JSON.stringify({ base: BASE, health, rows, fails }, null, 2));
console.log(`\n${fails.length} failed; results ${res}`);
process.exit(fails.length ? 1 : 0);
