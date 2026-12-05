// Screenshots of every state of the language lab (src/web/voice/) for the design check and the pitch.
// Needs the MOCK voice service (src/tools/voice/mock_voice_service.py), whose /mock/script queue decides what each
// turn "heard": a development clip's stored Whisper probabilities, or a vector given here. Chromium's fake
// microphone plays a real FLEURS clip for every turn, so voice.js records, measures and uploads real audio.
// Every shot from the mock carries the page's "Test engine" badge: these are pictures of the interface, not results.
//
//   .venv/bin/python -I src/tools/voice/mock_voice_service.py --port 8042 &
//   BASE=http://127.0.0.1:8042/ OUT=/abs/dir node src/tests/e2e/voice_lab_shots.mjs [state ...]
// Env: SIZES=1920x1080,1280x800,1920x1200   TMP (test WAV folder, removed at the end)
import { createRequire } from 'module';
import { spawnSync } from 'child_process';
import fs from 'fs';
import os from 'os';
import path from 'path';

const PW_DIR = process.env.PLAYWRIGHT_DIR || '/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/';
const { chromium } = createRequire(PW_DIR)('playwright');
const BASE = (process.env.BASE || 'http://127.0.0.1:8042/').replace(/\/?$/, '/');
const OUT = process.env.OUT || path.join(os.tmpdir(), 'hemy-voice-shots');
const SIZES = (process.env.SIZES || '1920x1080,1280x800,1920x1200').split(',').map((s) => s.split('x').map(Number));
const HEMY = new URL('../../../', import.meta.url).pathname;
const TMP = fs.mkdtempSync(path.join(process.env.TMP || os.tmpdir(), 'hemy-voice-shots-'));
fs.mkdirSync(OUT, { recursive: true });

const MOCK = await fetch(BASE + 'mock/last').then((r) => r.ok).catch(() => false);
if (!MOCK) { console.error('voice_lab_shots.mjs needs the mock voice service (its /mock/script queue).'); process.exit(2); }

const DE = 'fleurs/de_de/10009182821551087671';
const DE2 = 'fleurs/de_de/10058186628567796965';
const EN = 'fleurs/en_us/10197164397713068203';
const FR = 'fleurs/fr_fr/10174413140250646001';
const ES = 'fleurs/es_419/10084850086754329587';
const UK = 'fleurs/uk_ua/10046655283476675991';

// one fake-microphone file: a quiet lead-in, 4.4 s of a FLEURS German clip (from 2.0 s, where its speech starts:
// about 3.6 s of speech by Silero), a quiet tail. The mock replaces what it "heard"; the audio itself is real.
const WAV = path.join(TMP, 'turn.wav');
{
  const fmt = 'aformat=sample_fmts=fltp:sample_rates=16000:channel_layouts=mono';
  const noise = (t) => ['-f', 'lavfi', '-t', String(t), '-i', 'anoisesrc=color=pink:amplitude=0.0008:sample_rate=16000'];
  const r = spawnSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', ...noise(0.5),
    '-i', HEMY + 'src/data/eval/voice/audio/' + DE + '.wav', ...noise(4), '-filter_complex',
    `[0:a]${fmt}[a];[1:a]aresample=16000,${fmt},atrim=2.0:6.4,asetpts=PTS-STARTPTS[b];[2:a]${fmt}[c];[a][b][c]concat=n=3:v=0:a=1[o]`,
    '-map', '[o]', '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le', WAV], { encoding: 'utf8' });
  if (r.status !== 0) throw new Error(r.stderr);
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function script(items) {
  await fetch(BASE + 'mock/script', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ items }) });
}
async function open(browser, query, opts = {}) {
  const context = await browser.newContext({ viewport: { width: SIZES[0][0], height: SIZES[0][1] }, permissions: ['microphone'] });
  const page = await context.newPage();
  page.on('pageerror', (e) => console.log('PAGE ERROR', String(e)));
  await page.goto((opts.origin || BASE) + 'static/voice/index.html' + (query || ''));
  await page.waitForSelector('body[data-ready="1"]', { timeout: 15000 });
  return page;
}
// one spoken turn: queue what the mock "hears", tap the mic, wait for the /listen result
async function turn(page, item) {
  if (item.clip && item.clip.startsWith('asgdts:')) item = Object.assign({}, item, { clip: ASG });
  await script([item]);
  await page.evaluate(() => {
    const v = window.__lab.voice;
    window.__got = new Promise((resolve) => {
      const a = v.on('result', (r) => { a(); b(); resolve(r); });
      const b = v.on('error', (e) => { a(); b(); resolve({ error: e }); });
    });
  });
  await page.click('#mic');
  return page.evaluate(() => window.__got);
}
const waitPhase = (page, ph, ms = 20000) => page.waitForFunction((p) => document.body.dataset.phase === p, ph, { timeout: ms }).catch(() => null);
async function shoot(page, name, sizes = SIZES) {
  for (const [w, h] of sizes) {
    await page.setViewportSize({ width: w, height: h });
    await sleep(700);
    const file = path.join(OUT, `lab-${name}-${w}x${h}.png`);
    await page.screenshot({ path: file });
    // layout checks: nothing outside the screen, no text under 22 px in the guest-facing parts, taps >= 88 px
    const bad = await page.evaluate(() => {
      const out = [];
      const W = innerWidth; const H = innerHeight;
      document.querySelectorAll('.work *, .field *').forEach((el) => {
        if (el.closest('#debug') || el.closest('svg') || el.closest('#hemy') || el.closest('.corona')) return;
        const r = el.getBoundingClientRect();
        if (!r.width || !r.height) return;
        const cs = getComputedStyle(el);
        if (cs.visibility === 'hidden' || cs.display === 'none') return;
        if (r.right > W + 1 || r.bottom > H + 1 || r.left < -1 || r.top < -1) out.push('off-screen ' + (el.id || el.className));
        const hasText = Array.from(el.childNodes).some((n) => n.nodeType === 3 && n.textContent.trim());
        if (hasText && parseFloat(cs.fontSize) < 21.5) out.push('small text ' + (el.id || el.className) + ' ' + cs.fontSize);
        // text wider than its box and not cut on purpose (ellipsis or clamp)
        if (cs.overflow === 'visible' && cs.display !== 'inline' && el.scrollWidth > el.clientWidth + 1) out.push('overflow ' + (el.id || el.className) + ' ' + (el.scrollWidth - el.clientWidth) + 'px');
      });
      document.querySelectorAll('button').forEach((b) => {
        const r = b.getBoundingClientRect();
        if (r.width && r.height && b.offsetParent && r.height < 87.5) out.push('tap ' + (b.id || b.className) + ' ' + Math.round(r.height));
      });
      return out;
    });
    console.log(`shot ${path.basename(file)}${bad.length ? '  CHECK: ' + bad.slice(0, 6).join('; ') : ''}`);
  }
  await page.setViewportSize({ width: SIZES[0][0], height: SIZES[0][1] });
}

const STATES = {
  async fresh(b) { const p = await open(b, ''); await sleep(600); await shoot(p, '01-fresh'); },
  async listening(b) {
    const p = await open(b, '?lang=de');
    await page_click_and_wait(p, 'listening');
    await sleep(1700);
    await shoot(p, '02-listening', [SIZES[0], SIZES[1]]);
    await p.keyboard.press('Escape');
  },
  async thinking(b) {
    const p = await open(b, '');
    await script([{ clip: DE, delay_ms: 9000 }]);
    await p.click('#mic');
    await waitPhase(p, 'sending');
    await shoot(p, '03-thinking', [SIZES[0], SIZES[1]]);
  },
  async switchDe(b) {
    const p = await open(b, '');
    await turn(p, { clip: DE });
    await waitPhase(p, 'speaking');
    await sleep(500);
    await shoot(p, '04-switch-de');
  },
  async history(b) {
    const p = await open(b, '');
    await turn(p, { clip: DE });
    await waitPhase(p, 'speaking');
    await turn(p, { clip: DE2 });
    await waitPhase(p, 'speaking');
    await turn(p, { clip: EN });
    await waitPhase(p, 'speaking');
    await turn(p, { clip: FR });
    await waitPhase(p, 'speaking');
    await sleep(400);
    await shoot(p, '05-history-de-de-en-fr');
  },
  async askShort(b) {
    const p = await open(b, '');
    await turn(p, { clip: 'asgdts:first', speech_s: 1.4 });
    await sleep(900);
    await shoot(p, '06-ask-short', [SIZES[0], SIZES[1]]);
  },
  async heardEs(b) {
    const p = await open(b, '');
    await turn(p, { clip: ES });
    await sleep(900);
    await shoot(p, '07-heard-es', [SIZES[0], SIZES[1]]);
  },
  async slavic(b) {
    const p = await open(b, '');
    await turn(p, { clip: UK, speech_s: 2.0 });
    await sleep(900);
    await shoot(p, '08-slavic-pair', [SIZES[0], SIZES[1]]);
  },
  async noSpeech(b) {
    const p = await open(b, '?lang=fr');
    await turn(p, { speech_s: 0.1, probs: { en: 0.4, de: 0.3 } });
    await sleep(900);
    await shoot(p, '09-no-speech', [SIZES[0], SIZES[1]]);
  },
  async lockedOffer(b) {
    const p = await open(b, '');
    await p.click('.lb[data-lang="de"]');
    await sleep(500);
    await turn(p, { clip: EN });
    await sleep(900);
    await shoot(p, '10-locked-offer', [SIZES[0], SIZES[1]]);
  },
  async explicit(b) {
    const p = await open(b, '');
    await turn(p, { clip: DE });
    await waitPhase(p, 'speaking');
    await turn(p, { probs: { de: 0.62, en: 0.33, nl: 0.02 }, transcript: 'English, please.', speech_s: 1.3 });
    await sleep(900);
    await shoot(p, '11-explicit-english', [SIZES[0], SIZES[1]]);
  },
  async swiss(b) {
    const p = await open(b, '');
    await turn(p, { clip: 'asgdts:full', transcript: 'Grüezi, wann gibt es morgen Frühstück?' });
    await waitPhase(p, 'speaking');
    await sleep(500);
    await shoot(p, '12-swiss-flag', [SIZES[0], SIZES[1]]);
  },
  async offline(b) { const p = await open(b, '?base=/api/voice-off'); await sleep(600); await shoot(p, '13-offline', [SIZES[1]]); },
  async insecure(b) {
    const p = await open(b, '', { origin: 'http://hemy-lab.test:' + new URL(BASE).port + '/' });
    await sleep(600);
    await shoot(p, '14-insecure', [SIZES[1]]);
  },
  async night(b) {
    const p = await open(b, '?time=night');
    await turn(p, { clip: DE });
    await waitPhase(p, 'speaking');
    await sleep(500);
    await shoot(p, '15-night-switch-de', [SIZES[0], SIZES[1]]);
  },
};
async function page_click_and_wait(p, ph) { await p.click('#mic'); await waitPhase(p, ph); }

// ASGDTS ids are long; resolve "asgdts:first" (a Swiss German clip asked at 1 s with Deutsch first) from the bench file
async function resolveClips() {
  const rows = fs.readFileSync(HEMY + 'src/data/eval/voice/bench_lidpipe_asgdts_clips.jsonl', 'utf8').trim().split('\n').map((l) => JSON.parse(l));
  const pick = rows.find((r) => r.lid['2|wcpp'] && r.lid['2|wcpp'].top === 'de' && r.lid['1|wcpp'] && r.lid['1|wcpp'].top !== 'de' && r.lid['full|wcpp'].p > 0.95);
  return pick ? pick.id : rows[0].id;
}
const ASG = await resolveClips();
console.log('ASGDTS clip for the Swiss German states:', ASG);

const want = process.argv.slice(2);
const browser = await chromium.launch({
  args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', `--use-file-for-fake-audio-capture=${WAV}%noloop`,
    '--autoplay-policy=no-user-gesture-required', '--host-resolver-rules=MAP hemy-lab.test 127.0.0.1'],
});
try {
  for (const [name, fn] of Object.entries(STATES)) {
    if (want.length && want.indexOf(name) < 0) continue;
    const t0 = Date.now();
    try { await fn(browser); } catch (e) { console.log('STATE FAILED', name, e.message); }
    console.log(`state ${name} ${Date.now() - t0} ms`);
  }
} finally {
  await browser.close();
  fs.rmSync(TMP, { recursive: true, force: true });
}
