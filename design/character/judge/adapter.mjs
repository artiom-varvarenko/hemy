// Character judge: run rigs through the kiosk's real adapter (src/web/shared/character.js) on the night field.
// Per rig: mount asleep, setNight(true), setState('wake') (the adapter chains wake -> greet -> listen),
// then lookAt(0.9, 0.3) and play('nod'). Frames: sleep, wake mid, greet mid, listen, lookAt, nod.
// Writes judge/shots/adapter-chain-night.png (one labelled row per rig) and prints the root's classes after the
// chain; it warns when more than one hm-state-* class is left on the root.
//
// Usage:  node adapter.mjs                                   the three concepts
//         node adapter.mjs keytag final=/abs/hemy.svg,/abs/character.json
// Each rig gets its own throwaway folder and its own python3 http.server on 127.0.0.1:8031+ (the adapter loads
// /static/shared/character/ from the page's origin); every server is stopped before the script exits.
import { createRequire } from 'module';
import { spawn, execFileSync } from 'child_process';
import { mkdtempSync, mkdirSync, copyFileSync, writeFileSync, rmSync } from 'fs';
import { tmpdir } from 'os';
import { dirname, join } from 'path';
import { fileURLToPath } from 'url';
const require = createRequire('/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/');
const { chromium } = require('playwright');

const HERE = dirname(fileURLToPath(import.meta.url));
const HEMY = join(HERE, '..', '..', '..');
const ADAPTER = join(HEMY, 'src', 'web', 'shared', 'character.js');
const OUT = process.env.JUDGE_OUT || join(HERE, 'shots');
mkdirSync(OUT, { recursive: true });

const args = process.argv.slice(2);
const rigs = (args.length ? args : ['face', 'porter', 'keytag']).map((a) => {
  const [name, files] = a.split('=');
  if (!files) return { name, svg: join(HERE, '..', 'concepts', name, 'hemy.svg'), json: join(HERE, '..', 'concepts', name, 'character.json') };
  const [svg, json] = files.split(',');
  return { name, svg, json };
});

const PAGE = `<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;background:#4A0F0C}
body{--hemy-body:#E6D8CE;--hemy-ink:#0C0A0A;--hemy-accent:#C02E1E}
#hemy{position:absolute;left:60px;top:60px;width:358px;height:358px}
</style></head><body><div id="hemy"></div>
<script type="module">
import { mountCharacter } from '/static/shared/character.js';
const hemy = await mountCharacter(document.getElementById('hemy'), { placement: 'hero', state: 'sleep' });
hemy.setNight(true);
window.hemy = hemy;
document.body.dataset.ready = '1';
</script></body></html>`;

const wait = (ms) => new Promise((r) => setTimeout(r, ms));
async function up(port) {
  for (let i = 0; i < 50; i++) {
    try { const r = await fetch(`http://127.0.0.1:${port}/test.html`); if (r.ok) return; } catch (e) { /* not yet */ }
    await wait(100);
  }
  throw new Error('server on ' + port + ' did not start');
}

const browser = await chromium.launch();
const rows = [];
const report = [];
let port = 8031;
for (const rig of rigs) {
  const dir = mkdtempSync(join(tmpdir(), 'hemy-judge-'));
  mkdirSync(join(dir, 'static', 'shared', 'character'), { recursive: true });
  copyFileSync(ADAPTER, join(dir, 'static', 'shared', 'character.js'));
  copyFileSync(rig.svg, join(dir, 'static', 'shared', 'character', 'hemy.svg'));
  copyFileSync(rig.json, join(dir, 'static', 'shared', 'character', 'character.json'));
  writeFileSync(join(dir, 'test.html'), PAGE);
  const srv = spawn('python3', ['-m', 'http.server', String(port), '--bind', '127.0.0.1', '--directory', dir], { stdio: 'ignore' });
  try {
    await up(port);
    const ms = (JSON.parse(await (await fetch(`http://127.0.0.1:${port}/static/shared/character/character.json`)).text()).oneshot_ms) || {};
    const wake = Number(ms.wake) || 900, greet = Number(ms.greet) || 900;
    const p = await browser.newPage({ viewport: { width: 480, height: 480 }, deviceScaleFactor: 1 });
    const errs = [];
    p.on('pageerror', (e) => errs.push(e.message));
    p.on('console', (m) => { if (m.type() === 'warning' || m.type() === 'error') errs.push(m.text()); });
    await p.goto(`http://127.0.0.1:${port}/test.html`);
    await p.waitForSelector('body[data-ready="1"]', { state: 'attached' });
    await p.waitForTimeout(1500);
    const shots = [];
    const snap = async (n) => { const f = join(dir, `${n}.png`); await p.screenshot({ path: f }); shots.push(f); };
    await snap('0-sleep');
    const t0 = Date.now();
    await p.evaluate(() => { window.hemy.setState('wake'); });
    const at = async (t) => { const w = t - (Date.now() - t0); if (w > 0) await p.waitForTimeout(w); };
    await at(wake * 0.5); await snap('1-wake');
    await at(wake + greet * 0.45); await snap('2-greet');
    await at(wake + greet + 700); await snap('3-listen');
    const cls = await p.evaluate(() => document.querySelector('#hemy svg').getAttribute('class'));
    await p.evaluate(() => { window.hemy.lookAt(0.9, 0.3); });
    await p.waitForTimeout(500); await snap('4-lookat');
    await p.evaluate(() => { window.hemy.play('nod'); });
    await p.waitForTimeout(150); await snap('5-nod');
    await p.close();
    const row = join(OUT, `adapter-${rig.name}.png`);
    execFileSync('magick', [...shots, '+append', '-resize', '50%', '-gravity', 'West', '-background', '#4A0F0C', '-fill', '#F3E7DE',
      '-font', '/usr/share/fonts/noto/NotoSans-Bold.ttf', '-pointsize', '22', '-splice', '110x0', '-annotate', '+10+0', rig.name, row]);
    rows.push(row);
    const states = cls.split(/\s+/).filter((c) => c.indexOf('hm-state-') === 0);
    report.push({ rig: rig.name, classes_after_chain: cls, errors: errs.join(' | ') || 'none' });
    if (states.length !== 1) console.log(`WARN ${rig.name}: ${states.length} hm-state-* classes on the root after the chain (${states.join(' ')})`);
  } finally {
    srv.kill('SIGTERM');
    rmSync(dir, { recursive: true, force: true });
  }
  port++;
}
await browser.close();
execFileSync('magick', [...rows, '-append', join(OUT, 'adapter-chain-night.png')]);
console.log(JSON.stringify(report, null, 1));
console.log('wrote', join(OUT, 'adapter-chain-night.png'));
