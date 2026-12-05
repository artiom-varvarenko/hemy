// End-to-end test of the voice front end (docs/voice/VOICE.md section 10, "Front end"; privacy P7 and P8).
// Chromium's fake microphone plays a clip from the development audio (FLEURS, CC-BY-4.0) as if a guest spoke:
// src/web/shared/voice.js records the turn in the language lab (src/web/voice/), posts WAV PCM16 to
// /api/voice/listen, and the page asks /api/voice/reply and plays /api/voice/tts.
//
// Checks per clip:
//   - FLEURS German -> result.reply_lang 'de'; FLEURS French -> 'fr'; quiet room -> reason 'no_speech'
//   - the /listen JSON has exactly the keys of VOICE.md 5.2 (no speaker, gender, age, emotion)
//   - the session id is 22 characters of base64url
//   - P7: when the result arrives every microphone track is 'ended' and no capture node is connected; the same
//     while Hemy speaks (half-duplex)
//   - P8: speechSynthesis, SpeechRecognition, webkitSpeechRecognition and MediaRecorder are replaced by counters
//     before the page loads and stay at 0; a static check finds none of them in the front-end code
//   - against the mock (src/tools/voice/mock_voice_service.py): the upload was WAV PCM16, mono, 16 kHz, at most 10 s
//
// Run (a voice service or the mock on 8042; never the real server on 8000):
//   .venv/bin/python -I src/tools/voice/mock_voice_service.py --port 8042 &        # or the real voice service
//   BASE=http://127.0.0.1:8042/ OUT=/abs/shots node src/tests/e2e/voice_listen.mjs
//   CASES=de,fr,silence runs a subset (the voice service's fake engine gives one fixed result per process)
// Env: BASE (server that serves /static/voice/ and /api/voice/*), VOICE_BASE (path of the voice routes, default
// /api/voice), OUT (screenshots), TMP (folder for the test WAVs; they are deleted at the end), PLAYWRIGHT_DIR.
import { createRequire } from 'module';
import { spawnSync } from 'child_process';
import fs from 'fs';
import os from 'os';
import path from 'path';

const PW_DIR = process.env.PLAYWRIGHT_DIR || '/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/';
const { chromium } = createRequire(PW_DIR)('playwright');
const BASE = (process.env.BASE || 'http://127.0.0.1:8042/').replace(/\/?$/, '/');
const VOICE_BASE = process.env.VOICE_BASE || '/api/voice';
const HEMY = new URL('../../../', import.meta.url).pathname;
const AUDIO = HEMY + 'src/data/eval/voice/audio/';
const OUT = process.env.OUT || '';
const TMP = fs.mkdtempSync(path.join(process.env.TMP || os.tmpdir(), 'hemy-voice-e2e-'));
if (OUT) fs.mkdirSync(OUT, { recursive: true });
if (/:8000\/?$/.test(new URL(BASE).origin) && !process.env.ALLOW_REAL) {
  console.error('voice_listen.mjs: not against :8000 (the real server). Use the voice service or the mock on a test port.');
  process.exit(2);
}

const KEYS = ['lang', 'lang_name', 'confidence', 'dialect', 'alternatives', 'decision', 'reply_lang', 'transcript', 'ms',
  'speech_ms', 'reason', 'buttons', 'offer', 'heard', 'locked', 'turn', 'engine'];
const results = [];
function ok(name, cond, detail) {
  results.push({ name, pass: !!cond, detail: detail || '' });
  console.log(`${cond ? 'PASS' : 'FAIL'}  ${name}${detail ? '  (' + detail + ')' : ''}`);
  return !!cond;
}

// ---------------------------------------------------------------- test audio: stretches of clips and of a quiet room
// parts: [{ quiet: s } | { file, from, to }], joined into one WAV PCM16 mono 16 kHz for Chromium's fake microphone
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
  const ins = parts.map((_, k) => `[p${k}]`).join('');
  args.push('-filter_complex', chains.join(';') + `;${ins}concat=n=${parts.length}:v=0:a=1[o]`, '-map', '[o]',
    '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le', out);
  const r = spawnSync('ffmpeg', args, { encoding: 'utf8' });
  if (r.status !== 0) throw new Error('ffmpeg: ' + r.stderr);
  return out;
}

// counters in place of the closed speech services, and a record of every microphone stream (P7, P8)
const TRAPS = () => {
  const calls = { speechSynthesis: 0, SpeechRecognition: 0, webkitSpeechRecognition: 0, MediaRecorder: 0, SpeechSynthesisUtterance: 0 };
  window.__calls = calls;
  const trap = (name) => new Proxy(function () {}, {
    get() { calls[name] += 1; return () => {}; },
    apply() { calls[name] += 1; },
    construct() { calls[name] += 1; return {}; },
  });
  Object.keys(calls).forEach((name) => {
    const p = trap(name);
    try { Object.defineProperty(window, name, { configurable: true, get() { calls[name] += 1; return p; } }); } catch (e) { /* ignore */ }
  });
  window.__streams = [];
  const md = navigator.mediaDevices;
  if (md && md.getUserMedia) {
    const orig = md.getUserMedia.bind(md);
    md.getUserMedia = async (c) => { const s = await orig(c); window.__streams.push(s); return s; };
  }
};

async function script(items) {
  const r = await fetch(BASE + 'mock/script', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ items }) });
  return r.ok;
}

const MOCK = await fetch(BASE + 'mock/last').then((r) => r.ok).catch(() => false);
const health = await fetch(BASE.replace(/\/$/, '') + VOICE_BASE + '/health').then((r) => r.json()).catch(() => ({}));
console.log(`INFO  server ${BASE} voice ${VOICE_BASE}: ${MOCK ? 'MOCK (test double)' : 'voice service'}; health ok=${health.ok} engine=${health.engine} mode=${health.mode}`);

// ---------------------------------------------------------------- P8 static: no closed speech service in the front end
{
  const files = [HEMY + 'src/web/shared/voice.js', ...fs.readdirSync(HEMY + 'src/web/voice').filter((f) => f.endsWith('.js')).map((f) => HEMY + 'src/web/voice/' + f)];
  const hits = [];
  for (const f of files) {
    const code = fs.readFileSync(f, 'utf8').replace(/\/\*[\s\S]*?\*\//g, '').replace(/(^|[^:'"`])\/\/.*$/gm, '$1');
    for (const w of ['speechSynthesis', 'SpeechRecognition', 'MediaRecorder', 'SpeechSynthesisUtterance']) {
      if (code.includes(w)) hits.push(path.basename(f) + ':' + w);
    }
  }
  ok('P8 static: voice.js and the lab use no browser speech service and no MediaRecorder', hits.length === 0, hits.join(', ') || `${files.length} files`);
}

const ONLY = (process.env.CASES || '').split(',').filter(Boolean);
const DE = 'fleurs/de_de/10009182821551087671';    // speech at 2.21-3.65, 3.81-4.89, 5.31-8.93 s (Silero)
const FR = 'fleurs/fr_fr/10174413140250646001';
const CASES = [
  { name: 'de', clip: DE, parts: [{ quiet: 0.6 }, { file: DE + '.wav', to: 6.5 }, { quiet: 3 }],
    want: (r) => r.reply_lang === 'de' && r.lang === 'de', what: "reply_lang 'de'", why: 'silence' },
  { name: 'fr', clip: FR, parts: [{ quiet: 0.6 }, { file: FR + '.wav', to: 6.5 }, { quiet: 3 }],
    want: (r) => r.reply_lang === 'fr' && r.lang === 'fr', what: "reply_lang 'fr'", why: 'silence' },
  { name: 'silence', clip: null, parts: [{ quiet: 9 }],
    want: (r) => r.reason === 'no_speech' && r.lang === null, what: "reason 'no_speech'", why: 'silence' },
  // push-to-talk: a 1.6 s pause in the middle does not end the turn while the button is held; release sends
  { name: 'hold', clip: DE, holdMs: 6500,
    parts: [{ quiet: 0.6 }, { file: DE + '.wav', from: 2.0, to: 3.75 }, { quiet: 1.6 }, { file: DE + '.wav', from: 5.25, to: 7.0 }, { quiet: 3 }],
    want: (r) => r.reply_lang === 'de' && r.speech_ms >= 2800, what: 'push-to-talk keeps both parts (speech_ms >= 2800)', why: 'stop',
    upload: [5.0, 7.6] },
  // 13 s of speech without a pause: the turn stops at maxMs (10 s)
  { name: 'max', clip: DE,
    parts: [{ quiet: 0.3 }, { file: DE + '.wav', from: 2.1, to: 8.95 }, { file: DE + '.wav', from: 2.1, to: 8.95 }, { quiet: 2 }],
    want: (r) => r.reply_lang === 'de', what: "reply_lang 'de' after a 10 s cap", why: 'max', upload: [9.5, 10.05] },
];

for (const c of CASES) {
  if (ONLY.length && ONLY.indexOf(c.name) < 0) continue;
  const wav = makeWav(c.name, c.parts);
  const browser = await chromium.launch({
    args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream',
      `--use-file-for-fake-audio-capture=${wav}%noloop`, '--autoplay-policy=no-user-gesture-required'],
  });
  try {
    const context = await browser.newContext({ viewport: { width: 1280, height: 800 }, permissions: ['microphone'] });
    await context.addInitScript(TRAPS);
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', (e) => errors.push(String(e)));
    // HTTP errors are judged by URL: /api/health is the main server's (absent on the voice service alone), and
    // /api/voice/tts answers 503 while Piper is off; every other 4xx/5xx counts as a page error
    page.on('console', (m) => { if (m.type() === 'error' && !/^Failed to load resource/.test(m.text())) errors.push(m.text()); });
    page.on('response', (x) => {
      const u = new URL(x.url()).pathname;
      if (x.status() >= 400 && u !== '/api/health' && !(u === VOICE_BASE + '/tts' && health.tts_ok === false)) errors.push(`HTTP ${x.status()} ${u}`);
    });
    await page.goto(BASE + 'static/voice/index.html?debug=1&base=' + encodeURIComponent(VOICE_BASE));
    await page.waitForSelector('body[data-ready="1"]', { timeout: 15000 });
    if (MOCK) await script(c.clip ? [{ clip: c.clip }] : [{}]);
    await page.evaluate(() => {
      const v = window.__lab.voice;
      window.__got = new Promise((resolve) => {
        v.on('result', (r) => resolve({ ok: true, r }));
        v.on('error', (e) => resolve({ ok: false, e }));
      });
      window.__levels = 0;
      v.on('level', () => { window.__levels += 1; });
      v.on('listening', (x) => { if (!x.on) window.__why = x.why; });
    });
    const t0 = Date.now();
    if (c.holdMs) {
      const b = await page.locator('#mic').boundingBox();
      await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2);
      await page.mouse.down();
      await page.waitForTimeout(c.holdMs);
      await page.mouse.up();
    } else await page.click('#mic');
    const got = await page.evaluate(() => window.__got);
    const ms = Date.now() - t0;
    if (!got.ok) { ok(`[${c.name}] /listen answered`, false, JSON.stringify(got.e)); continue; }
    const r = got.r;
    const after = await page.evaluate(() => ({
      tracks: window.__streams.map((s) => s.getTracks().map((t) => t.readyState)).flat(),
      capturing: window.__lab.voice.capturing,
      session: window.__lab.voice.session,
      why: window.__why,
      levels: window.__levels,
    }));
    ok(`[${c.name}] ${c.what}`, c.want(r), `lang ${r.lang} p ${r.confidence} decision ${r.decision} reason ${r.reason} reply_lang ${r.reply_lang} speech ${r.speech_ms} ms engine ${r.engine}; turn ended by ${after.why} after ${ms} ms`);
    ok(`[${c.name}] exact response keys (VOICE.md 5.2)`, JSON.stringify(Object.keys(r).sort()) === JSON.stringify(KEYS.slice().sort()), Object.keys(r).join(','));
    ok(`[${c.name}] session id is 22 chars of base64url`, /^[A-Za-z0-9_-]{22}$/.test(after.session || ''), String(after.session).length + ' chars');
    ok(`[${c.name}] P7 every mic track ended after the turn`, after.tracks.length > 0 && after.tracks.every((s) => s === 'ended') && !after.capturing, `tracks ${after.tracks.join(',')}, capturing ${after.capturing}`);
    ok(`[${c.name}] level events while listening`, after.levels > 10, `${after.levels} events`);
    ok(`[${c.name}] turn ended by '${c.why}'`, after.why === c.why, `ended by ${after.why}`);
    if (MOCK) {
      const last = await fetch(BASE + 'mock/last').then((x) => x.json());
      ok(`[${c.name}] upload is WAV PCM16 mono 16 kHz, at most 10 s`, last.rate === 16000 && last.channels === 1 && last.bits === 16 && last.seconds <= 10.05, JSON.stringify(last));
      if (c.upload) ok(`[${c.name}] upload length ${c.upload[0]}-${c.upload[1]} s`, last.seconds >= c.upload[0] && last.seconds <= c.upload[1], `${last.seconds} s`);
    }
    if (r.transcript) console.log(`INFO  [${c.name}] transcript: ${r.transcript.slice(0, 120)}`);
    // the page answers (decided turns) and speaks: the mic stays closed while Hemy speaks
    if (r.decision !== 'ask' && r.reason !== 'no_speech') {
      const rep = await page.waitForFunction(() => window.__lab.st.reply, null, { timeout: 40000 }).then((h) => h.jsonValue(), () => null);
      ok(`[${c.name}] /reply answered in the reply language`, rep && rep.lang === r.reply_lang && rep.text, rep ? `source ${rep.source}, ${rep.wall} ms, lang ${rep.lang}: "${String(rep.text).slice(0, 90)}"` : 'no reply within 40 s');
      const spoke = health.tts_ok === false ? false
        : await page.waitForFunction(() => window.__lab.voice.state === 'speaking', null, { timeout: 30000 }).then(() => true, () => false);
      if (health.tts_ok === false) {
        // Piper is not running: the answer stays on screen with the note, and nothing breaks
        const note = await page.waitForFunction(() => document.getElementById('answerLine2').textContent, null, { timeout: 15000 }).then((h) => h.jsonValue(), () => '');
        ok(`[${c.name}] TTS offline: the answer stays on screen with a note`, !!note, `note "${note}"`);
        if (OUT) await page.screenshot({ path: path.join(OUT, `listen-${c.name}-tts-offline-1280x800.png`) });
      } else if (spoke) {
        const during = await page.evaluate(() => ({
          tracks: window.__streams.map((s) => s.getTracks().map((t) => t.readyState)).flat(),
          capturing: window.__lab.voice.capturing,
          reply: document.getElementById('answerText').textContent,
        }));
        ok(`[${c.name}] P7 no capture while Hemy speaks (half-duplex)`, !during.capturing && during.tracks.every((s) => s === 'ended'), `reply "${during.reply.slice(0, 80)}"`);
        if (OUT) await page.screenshot({ path: path.join(OUT, `listen-${c.name}-speaking-1280x800.png`) });
        await page.waitForFunction(() => window.__lab.voice.state !== 'speaking', null, { timeout: 60000 }).catch(() => {});
      } else ok(`[${c.name}] Hemy speaks the reply`, false, 'no speaking state within 30 s');
    } else if (OUT) await page.screenshot({ path: path.join(OUT, `listen-${c.name}-1280x800.png`) });
    // "New guest": voice.end() posts /end for this session and forgets the id (VOICE.md 6.2, session end)
    const sidBefore = await page.evaluate(() => window.__lab.voice.session);
    const endResp = page.waitForResponse((x) => new URL(x.url()).pathname === VOICE_BASE + '/end', { timeout: 8000 }).catch(() => null);
    await page.click('#newGuest');
    const er = await endResp;
    const endBody = er ? (er.request().postData() || '') : '';
    const sidAfter = await page.evaluate(() => window.__lab.voice.session);
    ok(`[${c.name}] New guest: POST /end for the session, id forgotten`, er && er.status() === 200 && endBody.indexOf(sidBefore) >= 0 && sidAfter === null,
      er ? `HTTP ${er.status()}, session after: ${sidAfter}` : 'no /end request');
    const calls = await page.evaluate(() => window.__calls);
    ok(`[${c.name}] P8 zero calls to speechSynthesis, SpeechRecognition, MediaRecorder`, Object.values(calls).every((n) => n === 0), JSON.stringify(calls));
    ok(`[${c.name}] no page errors`, errors.length === 0, errors.slice(0, 3).join(' | '));
  } finally {
    await browser.close();
  }
}

fs.rmSync(TMP, { recursive: true, force: true });
const failed = results.filter((r) => !r.pass).length;
console.log(`\n${results.length - failed} passed, ${failed} failed`);
if (process.env.RESULTS) fs.writeFileSync(process.env.RESULTS, JSON.stringify({ base: BASE, mock: MOCK, results }, null, 2));
process.exit(failed ? 1 : 0);
