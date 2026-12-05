// Browser checks of src/web/shared/voice.js (5 Dec 2026, public test feedback T4, T5 and speech R8).
// Runs the real module in Chromium with a fake microphone (a WAV file) against a Hemy server that serves
// /static/shared/voice.js and forwards /api/voice/* (any scratch server; replay mode is enough). The voice service
// behind it is used only by the T5 block; every failure is simulated with Playwright routes, and /tts answers with
// WAVs from a Piper on PIPER (or a short tone when PIPER is not set).
//
//   BASE=http://127.0.0.1:8105 FAKE_WAV=/path/t5_pause_1200ms_48k.wav PIPER=http://127.0.0.1:8115 \
//     node src/tools/voice/voice_js_check.mjs [t5] [t4] [speak]
//   Chromium 106 (the robot): PW_DIR=<dir with node_modules/playwright-core 1.26> PW_MOD=playwright-core
//     PLAYWRIGHT_BROWSERS_PATH=<browsers with chromium-1024> ...
// Prints one PASS/FAIL line per check and exits 1 on any FAIL. Writes nothing.
import { createRequire } from 'module';
import fs from 'fs';

const require = createRequire(process.env.PW_DIR || '/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/');
const { chromium } = require(process.env.PW_MOD || 'playwright');
const BASE = (process.env.BASE || 'http://127.0.0.1:8105').replace(/\/$/, '');
const FAKE_WAV = process.env.FAKE_WAV;
const PIPER = process.env.PIPER || '';
const EXE = process.env.CHROME || (process.env.PW_MOD ? undefined : '/usr/bin/chromium');
const blocks = process.argv.slice(2).length ? process.argv.slice(2) : ['t5', 't4', 'speak'];
let fails = 0;
const ok = (name, cond, detail) => { if (!cond) fails++; console.log(`${cond ? 'PASS' : 'FAIL'}  ${name}${detail ? '  (' + detail + ')' : ''}`); };

const PAGE = `<!doctype html><meta charset="utf-8"><title>voice.js check</title><button id="b">tap</button><script type="module">
import { createVoice } from '/static/shared/voice.js';
window.__log = [];
window.__ctx = { made: 0, list: [] };
const RealAC = window.AudioContext;
window.AudioContext = function (o) { const c = o ? new RealAC(o) : new RealAC(); window.__ctx.made++; window.__ctx.list.push(c); return c; };
window.AudioContext.prototype = RealAC.prototype;
window.__open = () => window.__ctx.list.filter((c) => c.state !== 'closed').length;
window.__running = () => window.__ctx.list.filter((c) => c.state === 'running' && c.sampleRate === 16000).length;   // capture contexts
window.__srcActive = 0; window.__srcMax = 0;
const ps = AudioBufferSourceNode.prototype; const s0 = ps.start; const st0 = ps.stop;
ps.start = function (...a) { if (this.buffer && this.buffer.length > 1) { window.__srcActive++; window.__srcMax = Math.max(window.__srcMax, window.__srcActive); const me = this; const end = () => { if (!me.__done) { me.__done = true; window.__srcActive--; } }; this.addEventListener('ended', end); this.__end = end; } return s0.apply(this, a); };
ps.stop = function (...a) { if (this.__end) this.__end(); return st0.apply(this, a); };
window.__tracks = [];
const gum0 = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
window.__gumMode = 'real';
navigator.mediaDevices.getUserMedia = async (c) => {
  if (window.__gumMode === 'deny') throw new DOMException('denied', 'NotAllowedError');
  if (window.__gumMode === 'none') throw new DOMException('none', 'NotFoundError');
  const s = await gum0(c); s.getTracks().forEach((t) => window.__tracks.push(t)); return s;
};
window.__live = () => window.__tracks.filter((t) => t.readyState === 'live').length;
window.__make = (o) => {
  const v = createVoice(Object.assign({ base: '/api/voice', uiLang: 'en', uiSource: 'tap', endOnPageHide: false }, o || {}));
  ['listening', 'result', 'error', 'state', 'speaking'].forEach((k) => v.on(k, (e) => window.__log.push({ k, e, t: performance.now() })));
  return v;
};
window.__v = window.__make({ maxMs: 10000, silenceMs: 800 });
window.__startOpts = null;
document.getElementById('b').addEventListener('click', () => { window.__v.unlock(); window.__startRet = window.__v.start(window.__startOpts || undefined); });
window.__ready = true;
</script>`;

async function launch(fakeWav) {
  const args = ['--no-sandbox', '--disable-gpu', '--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream'];
  if (fakeWav) args.push('--use-file-for-fake-audio-capture=' + fakeWav);
  const browser = await chromium.launch(Object.assign({ args }, EXE ? { executablePath: EXE } : {}));
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  page.on('pageerror', (e) => { fails++; console.log('FAIL  page error: ' + e.message); });
  await page.route(BASE + '/__voice_check.html', (r) => r.fulfill({ status: 200, contentType: 'text/html', body: PAGE }));
  await page.goto(BASE + '/__voice_check.html');
  await page.waitForFunction(() => window.__ready === true);
  return { browser, page, version: browser.version() };
}
const since = (page, n) => page.evaluate((n) => window.__log.slice(n), n);
const logLen = (page) => page.evaluate(() => window.__log.length);
async function waitFor(page, n, pred, ms) {
  const t0 = Date.now();
  while (Date.now() - t0 < ms) {
    const l = await since(page, n);
    const hit = l.find(pred);
    if (hit) return { hit, log: l };
    await page.waitForTimeout(50);
  }
  return { hit: null, log: await since(page, n) };
}
const vstate = (page) => page.evaluate(() => ({ state: window.__v.state, capturing: window.__v.capturing, live: window.__live(), running: window.__running(), open: window.__open() }));
async function turn(page, opts) {
  await page.evaluate((o) => { window.__startOpts = o; }, opts || null);
  const n = await logLen(page);
  const t0 = Date.now();
  await page.click('#b');
  const r = await waitFor(page, n, (e) => e.k === 'result' || e.k === 'error' || (e.k === 'listening' && e.e.on === false && e.e.why === 'cancel'), 45000);
  return Object.assign(r, { ms: Date.now() - t0 });
}

// ------------------------------------------------------------------------------------------------ T5
async function t5() {
  if (!FAKE_WAV) { console.log('SKIP  t5: set FAKE_WAV'); return; }
  for (const [label, opts] of [['default silenceMs 800', null], ['start({silenceMs:1600, maxMs:30000})', { silenceMs: 1600, maxMs: 30000 }]]) {
    const { browser, page, version } = await launch(FAKE_WAV);
    const r = await turn(page, opts);
    const res = r.hit && r.hit.k === 'result' ? r.hit.e : null;
    const off = r.log.find((e) => e.k === 'listening' && e.e.on === false);
    console.log(`INFO  t5 ${label} on Chromium ${version}: ended by ${off && off.e.why}, speech_ms ${res && res.speech_ms}, wall ${r.ms} ms, transcript «${res ? res.transcript : '(' + (r.hit && r.hit.e && r.hit.e.code) + ')'}»`);
    const whole = !!res && /morning/i.test(res.transcript) && /luggage/i.test(res.transcript);
    if (opts) ok('T5: one sentence with a 1.2 s pause arrives whole with silenceMs 1600', whole, res && res.transcript);
    else ok('T5 baseline: with the old 800 ms the turn ends inside the pause (the bug the testers saw)', !!res && !whole, res && res.transcript);
    ok('T5 ' + label + ': ready again afterwards', (await vstate(page)).state === 'idle' && (await vstate(page)).live === 0);
    await browser.close();
  }
}

// ------------------------------------------------------------------------------------------------ T4
async function t4() {
  const { browser, page, version } = await launch(FAKE_WAV);
  console.log('INFO  t4 on Chromium ' + version);
  const ready = async (name) => {
    const s = await vstate(page);
    ok(`T4 ${name}: ready for the next start() (idle, no live track, capture not running)`, s.state === 'idle' && !s.capturing && s.live === 0 && s.running === 0, JSON.stringify(s));
  };
  const listenRoute = async (fn) => { await page.unroute(BASE + '/api/voice/listen').catch(() => {}); if (fn) await page.route(BASE + '/api/voice/listen', fn); };
  const short = { silenceMs: 300, maxMs: 1500 };

  // 1. nothing heard: the service answers no_speech
  await listenRoute((r) => r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ transcript: '', decision: 'stay', reason: 'no_speech', speech_ms: 0 }) }));
  let r = await turn(page, short);
  ok('T4 nothing heard: a result with an empty transcript', r.hit && r.hit.k === 'result' && r.hit.e.transcript === '');
  await ready('nothing heard');
  // 2. service down (503 from the router)
  await listenRoute((r) => r.fulfill({ status: 503, contentType: 'application/json', body: JSON.stringify({ error: 'voice_offline', message: 'x' }) }));
  r = await turn(page, short);
  ok('T4 service down: error voice_offline', r.hit && r.hit.e.code === 'voice_offline', r.hit && JSON.stringify(r.hit.e));
  await ready('service down');
  // 3. upload failed (connection dropped)
  await listenRoute((r) => r.abort('failed'));
  r = await turn(page, short);
  ok('T4 upload failed: error network', r.hit && r.hit.e.code === 'network');
  await ready('upload failed');
  // 4. too long
  await listenRoute((r) => r.fulfill({ status: 413, contentType: 'application/json', body: JSON.stringify({ error: 'too_long' }) }));
  r = await turn(page, short);
  ok('T4 too long: error too_long', r.hit && r.hit.e.code === 'too_long');
  await ready('too long');
  // 5. busy, and an answer that is not JSON
  await listenRoute((r) => r.fulfill({ status: 429, contentType: 'application/json', body: '{"error":"busy"}' }));
  r = await turn(page, short);
  ok('T4 busy: error busy', r.hit && r.hit.e.code === 'busy');
  await ready('busy');
  await listenRoute((r) => r.fulfill({ status: 502, contentType: 'text/html', body: '<html>Bad gateway</html>' }));
  r = await turn(page, short);
  ok('T4 an HTML error page from a proxy: error voice_offline', r.hit && r.hit.e.code === 'voice_offline');
  await ready('HTML error page');
  // 6. permission refused, then no microphone
  await page.evaluate(() => { window.__gumMode = 'deny'; });
  r = await turn(page, short);
  ok('T4 permission refused: error permission_denied', r.hit && r.hit.e.code === 'permission_denied');
  await ready('permission refused');
  await page.evaluate(() => { window.__gumMode = 'none'; });
  r = await turn(page, short);
  ok('T4 no microphone: error no_mic', r.hit && r.hit.e.code === 'no_mic');
  await ready('no microphone');
  await page.evaluate(() => { window.__gumMode = 'real'; });
  // 7. the tab is hidden in the middle of a turn: cancelled, nothing sent
  let uploads = 0;
  await listenRoute((r) => { uploads++; r.fulfill({ status: 200, contentType: 'application/json', body: '{"transcript":"x"}' }); });
  await page.evaluate(() => { window.__startOpts = { silenceMs: 1600, maxMs: 30000 }; });
  let n = await logLen(page);
  await page.click('#b');
  await waitFor(page, n, (e) => e.k === 'listening' && e.e.on === true, 5000);
  await page.waitForTimeout(400);
  await page.evaluate(() => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => true }); document.dispatchEvent(new Event('visibilitychange')); });
  r = await waitFor(page, n, (e) => e.k === 'listening' && e.e.on === false, 3000);
  ok('T4 tab hidden mid-turn: the turn is cancelled (why cancel, hidden) and nothing is uploaded', r.hit && r.hit.e.why === 'cancel' && r.hit.e.hidden === true && uploads === 0, r.hit && JSON.stringify(r.hit.e));
  await page.evaluate(() => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => false }); document.dispatchEvent(new Event('visibilitychange')); });
  await ready('tab hidden');
  // 8. the microphone track ends under the turn (another app takes it)
  n = await logLen(page);
  await page.click('#b');
  await waitFor(page, n, (e) => e.k === 'listening' && e.e.on === true, 5000);
  await page.evaluate(() => { const t = window.__tracks[window.__tracks.length - 1]; t.dispatchEvent(new Event('ended')); });
  r = await waitFor(page, n, (e) => e.k === 'error' || e.k === 'result', 3000);
  ok('T4 track ended before speech: error interrupted', r.hit && r.hit.e.code === 'interrupted', r.hit && JSON.stringify(r.hit.e));
  await ready('track ended');
  // 9. after all that, a normal turn still works (real fake-mic audio through the route)
  await listenRoute((r) => { uploads++; r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ transcript: 'ok after failures' }) }); });
  r = await turn(page, short);
  ok('T4 a normal turn after every failure', r.hit && r.hit.k === 'result' && r.hit.e.transcript === 'ok after failures');
  await ready('normal turn');
  // 10. a stalled health answer resolves (no throw) within its timeout
  await page.route(BASE + '/api/voice/health', () => { /* never answers */ });
  const t0 = Date.now();
  const h = await page.evaluate(() => window.__v.health());
  ok('health() with a hung service resolves {ok:false} in about 3 s', h && h.ok === false && Date.now() - t0 < 5000, (Date.now() - t0) + ' ms');
  await page.unroute(BASE + '/api/voice/health');
  // 11. audio contexts do not pile up: 6 guests (new object, one turn, end)
  const before = await page.evaluate(() => window.__open());
  for (let i = 0; i < 6; i++) {
    await page.evaluate(() => { window.__v.end(); window.__v = window.__make({ maxMs: 10000, silenceMs: 800 }); });
    await turn(page, short);
  }
  await page.evaluate(() => window.__v.end());
  await page.waitForTimeout(300);
  const after = await page.evaluate(() => ({ open: window.__open(), made: window.__ctx.made }));
  ok('end() closes its audio contexts (6 guests later no more open contexts than before)', after.open <= before, `open before ${before}, after ${after.open}, made ${after.made}`);
  // 12. start() with no per-turn values keeps the createVoice values (backward compatible)
  await page.evaluate(() => { window.__v = window.__make({ maxMs: 1200, silenceMs: 5000, noSpeechMs: 0 }); });
  await listenRoute((r) => r.fulfill({ status: 200, contentType: 'application/json', body: '{"transcript":""}' }));
  r = await turn(page, null);
  const off = r.log.find((e) => e.k === 'listening' && e.e.on === false);
  ok('start() without values: createVoice maxMs still ends the turn', off && off.e.why === 'max', off && off.e.why);
  await browser.close();
}

// ------------------------------------------------------------------------------------------------ speech (R8)
async function speak() {
  const { browser, page, version } = await launch(FAKE_WAV);
  console.log('INFO  speak on Chromium ' + version + (PIPER ? ', WAVs from Piper at ' + PIPER : ', test tones'));
  let ttsCalls = 0;
  let ttsMode = 'ok';
  const VOICES = { de: 'de_DE-kerstin-medium', fr: 'fr_FR-siwis-medium', it: 'it_IT-paola-medium', en: 'en_GB-cori-medium',
    ru: 'ru_RU-dmitri-medium', uk: 'uk_UA-ukrainian_tts-medium' };
  const ttsLangs = [];
  const tone = (sec) => { const n = Math.round(22050 * sec); const b = Buffer.alloc(44 + n * 2); b.write('RIFF', 0); b.writeUInt32LE(36 + n * 2, 4); b.write('WAVE', 8); b.write('fmt ', 12); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22); b.writeUInt32LE(22050, 24); b.writeUInt32LE(44100, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(n * 2, 40); for (let i = 0; i < n; i++) b.writeInt16LE(Math.round(3000 * Math.sin(i / 10)), 44 + i * 2); return b; };
  await page.route(BASE + '/api/voice/tts', async (r) => {
    ttsCalls++;
    if (ttsMode === 'down') return r.fulfill({ status: 503, contentType: 'application/json', body: '{"error":"tts_offline"}' });
    if (ttsMode === 'abort') return r.abort('failed');
    const b = JSON.parse(r.request().postData() || '{}');
    ttsLangs.push(b.lang);
    if (!VOICES[b.lang]) return r.fulfill({ status: 422, contentType: 'application/json', body: JSON.stringify({ error: 'no_voice', lang: b.lang }) });
    let wav = tone(1.5);
    if (PIPER) {
      const p = await fetch(PIPER + '/synthesize', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ text: b.text, voice: VOICES[b.lang] }) });
      wav = Buffer.from(await p.arrayBuffer());
    }
    return r.fulfill({ status: 200, contentType: 'audio/wav', body: wav });
  });
  await page.click('#b');   // a tap: unlock() and a start() (cancelled at once)
  await page.evaluate(() => window.__v.cancel());
  await page.waitForTimeout(200);
  let n = await logLen(page);
  const res = await page.evaluate(async () => { const t0 = performance.now(); const okk = await window.__v.speak('Good evening. Breakfast is served from half past six to ten.', 'en'); return { ok: okk, ms: performance.now() - t0 }; });
  const log = await since(page, n);
  ok('speak() resolves true at the end of the line, with speaking on and off', res.ok === true && log.some((e) => e.k === 'speaking' && e.e.on) && log.some((e) => e.k === 'speaking' && !e.e.on), Math.round(res.ms) + ' ms');
  const first = log.find((e) => e.k === 'speaking' && e.e.on);
  ok('the sound starts within 1.5 s of speak()', first && first.t - log[0].t < 1500);
  ok('the object is idle after speaking', (await vstate(page)).state === 'idle');
  // never two lines at once
  await page.evaluate(() => { window.__srcMax = 0; window.__p1 = window.__v.speak('This is the first line, and it is rather long so that it is still playing.', 'en'); });
  await page.waitForTimeout(700);
  const two = await page.evaluate(async () => { const p2 = window.__v.speak('Second line.', 'de'); const r1 = await window.__p1; const r2 = await p2; return { r1, r2, max: window.__srcMax }; });
  ok('a second speak() stops the first: never two lines at once', two.r1 === false && two.r2 === true && two.max <= 1, JSON.stringify(two));
  // two objects: still one sound
  await page.evaluate(() => { window.__w = window.__make({}); window.__srcMax = 0; window.__p1 = window.__v.speak('A line from the first object that plays for a while.', 'en'); });
  await page.waitForTimeout(700);
  const cross = await page.evaluate(async () => { const p2 = window.__w.speak('Une ligne.', 'fr'); const r1 = await window.__p1; const r2 = await p2; return { r1, r2, max: window.__srcMax }; });
  ok('speak() on another voice object stops the first one', cross.r1 === false && cross.r2 === true && cross.max <= 1, JSON.stringify(cross));
  // stopSpeaking is immediate
  await page.evaluate(() => { window.__p1 = window.__v.speak('Here is a long line that we will stop in the middle of a sentence without waiting.', 'it'); });
  await waitFor(page, await logLen(page) - 1, (e) => e.k === 'speaking' && e.e.on, 3000);
  await page.waitForTimeout(300);
  const stop = await page.evaluate(async () => { const t0 = performance.now(); window.__v.stopSpeaking(); const active = window.__srcActive; const r = await window.__p1; return { active, r, ms: performance.now() - t0 }; });
  ok('stopSpeaking() is immediate (no source left playing, speak() resolves false)', stop.active === 0 && stop.r === false && stop.ms < 100, JSON.stringify(stop));
  // stop while the /tts request is still on its way
  const callsBefore = ttsCalls;
  const mid = await page.evaluate(async () => { const p = window.__v.speak('Stopped before the audio arrives.', 'en'); window.__v.stopSpeaking(); return { r: await p, active: window.__srcActive }; });
  ok('stopSpeaking() during the /tts request: nothing plays later', mid.r === false && mid.active === 0, JSON.stringify(mid) + ', calls ' + (ttsCalls - callsBefore));
  await page.waitForTimeout(1500);
  ok('... and nothing started afterwards', (await page.evaluate(() => window.__srcActive)) === 0);
  // failures: false, never a throw
  ttsMode = 'down';
  n = await logLen(page);
  const down = await page.evaluate(async () => { try { return await window.__v.speak('Hello.', 'en'); } catch (e) { return 'threw ' + e; } });
  ok('speak() with /tts down resolves false with error tts_offline', down === false && (await since(page, n)).some((e) => e.k === 'error' && e.e.code === 'tts_offline'));
  ttsMode = 'abort';
  const ab = await page.evaluate(async () => { try { return await window.__v.speak('Hello.', 'en'); } catch (e) { return 'threw ' + e; } });
  ok('speak() with the connection dropped resolves false', ab === false);
  ttsMode = 'ok';
  // 5 Dec: the page asks the service for any language; the service's 422 no_voice means silence without an error
  const calls0 = ttsCalls;
  n = await logLen(page);
  const ru = await page.evaluate(async () => { try { return await window.__v.speak('Добрый вечер.', 'ru'); } catch (e) { return 'threw ' + e; } });
  ok('speak() in Russian asks for ru and is spoken', ru === true && ttsLangs[ttsLangs.length - 1] === 'ru');
  n = await logLen(page);
  const es = await page.evaluate(async () => { try { return await window.__v.speak('Buenas noches.', 'es'); } catch (e) { return 'threw ' + e; } });
  ok('speak() in a language without a voice (422 no_voice) resolves false, silently', es === false && ttsCalls === calls0 + 2 && !(await since(page, n)).some((e) => e.k === 'error'));
  const bad = await page.evaluate(async () => { try { return await window.__v.speak('Hello.', 'english!'); } catch (e) { return 'threw ' + e; } });
  ok('speak() with a malformed language resolves false and asks nothing', bad === false && ttsCalls === calls0 + 2);
  const empty = await page.evaluate(async () => [await window.__v.speak('', 'en'), await window.__v.speak(null, 'en')]);
  ok('speak() with no text resolves false', empty[0] === false && empty[1] === false);
  ok('the object is idle after the failures', (await vstate(page)).state === 'idle');
  // the guest's turn wins: start() stops speech; speak() while another object listens stays silent
  await page.route(BASE + '/api/voice/listen', (r) => r.fulfill({ status: 200, contentType: 'application/json', body: '{"transcript":""}' }));
  await page.evaluate(() => { window.__p1 = window.__w.speak('Hemy is talking while the guest taps the microphone now.', 'en'); window.__startOpts = { silenceMs: 1600, maxMs: 30000 }; });
  await page.waitForTimeout(600);
  n = await logLen(page);
  await page.click('#b');
  await waitFor(page, n, (e) => e.k === 'listening' && e.e.on === true, 5000);
  const win = await page.evaluate(async () => ({ r1: await window.__p1, active: window.__srcActive, during: await window.__w.speak('Should not play.', 'en') }));
  ok('start() on one object stops the sound of another; speak() while the guest talks stays silent', win.r1 === false && win.active === 0 && win.during === false, JSON.stringify(win));
  await page.evaluate(() => window.__v.cancel());
  // hidden tab stops the sound
  await page.evaluate(() => { window.__p1 = window.__v.speak('A line that is cut when the tab goes to the background.', 'en'); });
  await page.waitForTimeout(700);
  const hid = await page.evaluate(async () => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => true }); document.dispatchEvent(new Event('visibilitychange')); const r = await window.__p1; Object.defineProperty(document, 'hidden', { configurable: true, get: () => false }); return { r, active: window.__srcActive }; });
  ok('a hidden tab stops the sound', hid.r === false && hid.active === 0, JSON.stringify(hid));
  // a speak() after end(): new contexts, still works
  const again = await page.evaluate(async () => { window.__v.end(); return await window.__v.speak('After the end.', 'en'); });
  ok('speak() after end() still works (new playback context)', again === true);
  ok('max one source at any time over the whole run', (await page.evaluate(() => window.__srcMax)) <= 1);
  await browser.close();
}

// ------------------------------------------------------------------------------------------------ real /tts (no route)
// BASE must serve /static and the real /api/voice/tts (the main server, or the voice service with HEMY_VOICE_DEV=1).
async function realtts() {
  const { browser, page, version } = await launch(FAKE_WAV);
  console.log('INFO  realtts on Chromium ' + version + ' against ' + BASE);
  await page.click('#b');
  await page.evaluate(() => window.__v.cancel());
  const lines = {
    en: 'Good evening. Breakfast is served from half past six to ten.',
    de: 'Guten Abend. Das Frühstück gibt es von halb sieben bis zehn Uhr.',
    fr: 'Bonsoir. Le petit-déjeuner est servi de six heures trente à dix heures.',
    it: 'Buonasera. La colazione è servita dalle sei e mezza alle dieci.',
    ru: 'Добрый вечер. Завтрак подают с половины седьмого до десяти.',
    uk: 'Добрий вечір. Сніданок подають з пів на сьому до десятої.',
  };
  for (const [lang, text] of Object.entries(lines)) {
    const n = await logLen(page);
    const r = await page.evaluate(async ([t, l]) => { const t0 = performance.now(); const ok = await window.__v.speak(t, l); return { ok, ms: Math.round(performance.now() - t0) }; }, [text, lang]);
    const log = await since(page, n);
    const on = log.find((e) => e.k === 'speaking' && e.e.on);
    ok(`real /tts ${lang}: spoken to the end`, r.ok === true && !!on, `sound after ${on ? Math.round(on.t - log[0].t) : '-'} ms, line ${r.ms} ms`);
  }
  await browser.close();
}

for (const b of blocks) {
  if (b === 't5') await t5();
  else if (b === 't4') await t4();
  else if (b === 'speak') await speak();
  else if (b === 'realtts') await realtts();
}
console.log(fails ? `${fails} FAILED` : 'ALL PASSED');
process.exit(fails ? 1 : 0);
