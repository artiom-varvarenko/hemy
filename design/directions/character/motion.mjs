// Click through both flows with motion ON, capture frames of the key moments, report JS errors.
// run: node motion.mjs   (static server on 8006)
import { createRequire } from 'module';
import { dirname, join } from 'path';
import { fileURLToPath } from 'url';
const require = createRequire('/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/');
const { chromium } = require('playwright');
const HERE = dirname(fileURLToPath(import.meta.url));
const BASE = 'http://127.0.0.1:8006/index.html';
const b = await chromium.launch({ executablePath: '/usr/bin/chromium', args: ['--no-sandbox', '--hide-scrollbars'] });
const p = await b.newPage({ viewport: { width: 1280, height: 800 } });
const errors = [];
p.on('pageerror', (e) => errors.push(e.message));
p.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
const shot = (n) => p.screenshot({ path: join(HERE, 'shots', `motion-${n}.png`) });
const frames = [];
const grab = async (n) => { await shot(n); frames.push(n); };

// lost key flow, night
await p.goto(`${BASE}?screen=attract&time=night`);
await p.waitForFunction(() => document.body.dataset.ready === '1');
await p.waitForTimeout(900);
await p.mouse.click(1100, 300);                 // tap: Hemy looks, squints happily, flies to the corner
await p.waitForTimeout(120); await grab('a1-tap-squint');
await p.waitForTimeout(700); await grab('a2-face-flight');
await p.waitForTimeout(900); await grab('a3-home');
await p.click('[data-go="lostkey-room"]');
await p.waitForTimeout(1300);
for (const k of ['2', '1', '4']) { await p.click(`.key[data-k="${k}"]`); await p.waitForTimeout(160); }
await grab('a4-keypad-dots');
await p.click('.key[data-k="go"]');
for (let i = 0; i < 3; i++) {
  await p.waitForTimeout(1200);
  if (i === 1) await grab('a5-question');
  await p.click('.opt[data-opt="dk"]');
}
await p.waitForTimeout(350); await grab('a6-mint-rising');
await p.waitForTimeout(500); await grab('a7-mint-digits');
await p.waitForTimeout(1600); await grab('a8-key-happy');
const okLost = await p.evaluate(() => location.search.includes('lostkey-full'));

// check-in flow, day
await p.goto(`${BASE}?screen=home&time=day`);
await p.waitForFunction(() => document.body.dataset.ready === '1');
await p.waitForTimeout(700);
await p.click('[data-go="checkin-scan"]');
await p.waitForTimeout(1500); await grab('b1-scan-looking-up');
await p.waitForTimeout(3600); await grab('b2-scan-read');
await p.click('.actions.when-read [data-go="checkin-key"]');
await p.waitForTimeout(700); await grab('b3-card-rising');
await p.waitForTimeout(2200); await grab('b4-card-done');
const okCheckin = await p.evaluate(() => location.search.includes('checkin-key'));

// contact sheet
const sheet = await b.newPage({ viewport: { width: 1920, height: 1500 } });
await sheet.goto(BASE + '?screen=attract&still=1'); // same origin, so the frames load over http
await sheet.setContent(`<body style="margin:0;background:#111;display:grid;grid-template-columns:repeat(4,1fr);gap:8px;padding:8px;font:14px sans-serif;color:#ccc">${frames.map((f) => `<figure style="margin:0"><img style="width:100%;display:block" src="http://127.0.0.1:8006/shots/motion-${f}.png"><figcaption>${f}</figcaption></figure>`).join('')}</body>`);
await sheet.waitForTimeout(500);
await sheet.screenshot({ path: join(HERE, 'shots', 'motion-contact-sheet.png'), fullPage: true });
await b.close();
console.log(JSON.stringify({ okLost, okCheckin, frames: frames.length, errors }, null, 1));
