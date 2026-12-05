// The night call end to end (docs/night/NIGHT-CALL.md, docs/night/NIGHT-CALL-BUILD.md), two browser contexts on a
// SCRATCH server in replay mode with fresh data:
//   1. kiosk context: a guest in house types the room and answers "I don't know" until Hemy hands over (HUMAN);
//   2. staff context (/staff, logged in with the token): the night calls panel shows the card;
//   3. the kiosk polls GET /api/lostkey/call/<id> (its manager screen; if the kiosk has none, this script
//      polls for it, so that the guest counts as present);
//   4. staff taps "Release key until 07:00": the route answers "key", the kiosk shows its key screen, the door opens.
// On a server with HEMY_NIGHT_CALL=off it checks instead that the routes answer 404, that no "help" appears and that
// /desk shows this evening's bar ("On my way") above the console.
// Screenshots of the staff card at 390 px (phone) and 1440 px (desk laptop) go to OUT when set.
//   BASE=http://127.0.0.1:8075/ HEMY_DATA=$S/hotel HEMY_STATE=$S/state OUT=$S/shots node src/tests/e2e/night_call.mjs
import { BASE, OUT, ok, info, finish, get, post, hotel, launch, apiLostKey, kiosk, screen, kioskLostKey, kioskAnswerAll, staffUrl, errors, watch } from './lib.mjs';

const h = await get('/api/health');
if (h.mode !== 'replay') { console.error('night_call.mjs: run it on a replay server (no model calls).'); process.exit(2); }
await post('/api/staff/reset', {});
const stays = hotel().filter((s) => s.status === 'in_house' && s.room && /^\d{3}$/.test(String(s.room)));
const room = String(stays[stays.length - 1].room);
await post('/api/staff/reset', { room, templates: true, key: true });

if (h.night_call === false) {
  // HEMY_NIGHT_CALL=off: the routes do not exist, no "help", and /desk shows this evening's bar ("On my way"),
  // now above the console instead of over it
  const g = await apiLostKey(room, 'en', 'dk');
  ok('off: the session ends HUMAN without "help"', g.result && g.result.outcome === 'HUMAN' && !('help' in g.result), JSON.stringify(g.result || g).slice(0, 160));
  ok('off: GET /api/staff/calls answers 404', (await get('/api/staff/calls'))._status === 404);
  ok('off: GET /api/lostkey/call/<id> answers 404', (await get('/api/lostkey/call/AAAAAAAAAAAAAAAAAAAAAA'))._status === 404);
  const browser = await launch();
  try {
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const dk = watch(await ctx.newPage(), 'desk');
    await dk.goto(staffUrl('desk'));
    await dk.waitForSelector('.o-handover.is-on', { timeout: 15000 });
    const text = (await dk.locator('.o-handover').innerText()).replace(/\s+/g, ' ');
    const free = await dk.evaluate(() => { const b = document.querySelector('.o-handover').getBoundingClientRect(); const d = document.querySelector('.desk').getBoundingClientRect(); return d.top >= b.bottom - 1 && d.bottom <= window.innerHeight + 1; });
    ok('off: /desk shows the evening\'s bar with "On my way", the console below it', /A guest is waiting at Hemy/.test(text) && /On my way/.test(text) && !/I.m on it/.test(text) && free, text.slice(0, 120));
    if (OUT) await dk.screenshot({ path: OUT + '/desk-off-1440.png' });
    await dk.locator('.o-handover button', { hasText: 'On my way' }).click();
    ok('off: "On my way" clears the bar in this browser', await dk.evaluate(() => !document.querySelector('.o-handover').classList.contains('is-on')));
    ok('no page errors', errors.length === 0, errors.slice(0, 5).join(' | '));
  } finally {
    await browser.close();
    await post('/api/staff/reset', { room, templates: true, key: true });
  }
  process.exit(finish({ room, night_call: false }) ? 1 : 0);
}
ok('health: night_call on', h.night_call === true, JSON.stringify({ mode: h.mode, night_call: h.night_call }));

const browser = await launch();
let failed = 0;
try {
  // ---- 1. the guest at the kiosk ends HUMAN
  const kctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const kp = watch(await kctx.newPage(), 'kiosk');
  await kp.goto(BASE + '?' + new URLSearchParams({ noidle: '1', time: 'night', lang: 'en' }));
  await kp.waitForSelector('[data-screen="attract"]');
  const lk = await kioskLostKey(kp, room);
  const a = lk.first === 'lk-question' ? await kioskAnswerAll(kp, 'dk', room) : { out: lk.first };
  ok('kiosk: "I don\'t know" to every question ends with the manager', a.out === 'lk-human', a.out);
  const callId = await kp.evaluate(() => { const s = window.__hemy && window.__hemy.st; const c = s && (s.call || (s.lk && s.lk.call) || (s.lk && s.lk.result && s.lk.result.help)); return c ? (c.id || c.call || null) : null; });
  const kioskPolls = !!callId;
  info('kiosk manager screen', kioskPolls ? 'the kiosk keeps the call and polls it itself' : 'no call id in the kiosk state: this script polls the route instead');

  // the call id: from the kiosk, else from the staff list (the newest call of the room)
  const list0 = await get('/api/staff/calls');
  const c0 = (list0.calls || []).find((c) => c.room === room && c.open);
  ok('staff: GET /api/staff/calls lists the open call of the room', !!c0, c0 ? `${c0.state} · ${c0.reason}` : JSON.stringify(list0).slice(0, 200));
  const id = callId || (c0 && c0.id);
  let poller = null;
  if (!kioskPolls && id) poller = setInterval(() => { get('/api/lostkey/call/' + id).catch(() => {}); }, 2000);
  await get('/api/lostkey/call/' + id);
  const anonList = await get('/api/staff/calls', { anon: true });
  ok('staff route without the token: 401', anonList._status === 401, String(anonList._status));
  const anonKey = await post('/api/staff/call/' + id, { action: 'key' }, { anon: true });
  ok('release without the token: 401', anonKey._status === 401, String(anonKey._status));

  // ---- 2. the staff page shows the card (phone, then desk laptop)
  const sctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  const sp = watch(await sctx.newPage(), 'staff');
  await sp.goto(staffUrl('staff'));
  await sp.waitForSelector('.o-call', { timeout: 15000 });
  const cardText = (await sp.locator('.o-call').first().innerText()).replace(/\s+/g, ' ');
  ok('staff (390 px): the card shows the room, the reason and the guest at Hemy', cardText.includes('Room ' + room) && /could not be sure/.test(cardText), cardText.slice(0, 160));
  await sp.waitForFunction(() => { const b = document.querySelector('.o-call-key'); return b && !b.disabled; }, null, { timeout: 10000 }).catch(() => {});
  const canKey = await sp.evaluate(() => { const b = document.querySelector('.o-call-key'); return !!b && !b.disabled; });
  ok('staff: "Release key until 07:00" enabled while the guest waits at Hemy', canKey);
  const wide = await sp.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1);
  ok('staff (390 px): no sideways scrolling', wide);
  if (OUT) await sp.screenshot({ path: OUT + '/staff-call-390.png' });
  const dctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const dp = watch(await dctx.newPage(), 'staff-desk');
  await dp.goto(staffUrl('staff'));
  await dp.waitForSelector('.o-call', { timeout: 15000 });
  const headerVisible = await dp.evaluate(() => { const b = document.querySelector('.o-handover').getBoundingClientRect(); const s = document.querySelector('.s-band').getBoundingClientRect(); return s.top >= b.bottom - 1; });
  ok('staff (1440 px): the panel pushes the header down instead of covering it', headerVisible);
  if (OUT) await dp.screenshot({ path: OUT + '/staff-call-1440.png' });
  // /desk: the one-line bar, the console below it
  const dk = watch(await dctx.newPage(), 'desk');
  await dk.goto(staffUrl('desk'));
  await dk.waitForSelector('.o-handover.is-on', { timeout: 15000 });
  const deskBar = (await dk.locator('.o-handover').innerText()).replace(/\s+/g, ' ');
  const deskFree = await dk.evaluate(() => { const b = document.querySelector('.o-handover').getBoundingClientRect(); const d = document.querySelector('.desk').getBoundingClientRect(); return d.top >= b.bottom - 1 && d.bottom <= window.innerHeight + 1; });
  ok('desk: one line with "I\'m on it", "I\'m coming" and the link to /staff; the console is not covered', /I.m on it/.test(deskBar) && /I.m coming/.test(deskBar) && /staff/.test(deskBar) && !/Release key/.test(deskBar) && deskFree, deskBar.slice(0, 140));
  if (OUT) await dk.screenshot({ path: OUT + '/desk-call-1440.png' });
  await dk.close(); await dp.close(); await dctx.close();

  // ---- 3. release the key from the phone
  await sp.locator('.o-call-key').first().click();
  let st = null;
  for (let i = 0; i < 20; i++) { st = await get('/api/lostkey/call/' + id); if (st.state === 'key') break; await new Promise((r) => setTimeout(r, 300)); }
  ok('GET /api/lostkey/call/<id> answers key with the room and a time until 07:00', st.state === 'key' && st.key && st.key.room === room && /T0[0-7]:\d\d/.test(st.key.valid_until), JSON.stringify(st));
  await sp.waitForSelector('.o-call-note', { timeout: 10000 }).catch(() => {});
  if (OUT) await sp.screenshot({ path: OUT + '/staff-call-390-released.png' });
  const door = await get('/api/door/' + room);
  ok('the door mock opens', door.state === 'open', JSON.stringify(door));
  const twice = await post('/api/staff/call/' + id, { action: 'key', confirm: true });
  ok('a second release from the same call: 409 already_decided', twice._status === 409 && twice.error === 'already_decided', JSON.stringify(twice).slice(0, 120));
  if (kioskPolls) {
    const keyScreen = await screen(kp, 'lk-key', 10000).then(() => true).catch(() => false);
    ok('kiosk: the key screen follows the manager\'s release', keyScreen);
    if (OUT) await kp.screenshot({ path: OUT + '/kiosk-after-release.png' });
  }
  const rep = await get('/api/staff/report');
  const sess = (rep.sessions || []).find((s) => c0 && s.sid === c0.sid);
  ok('the session\'s own outcome stays HUMAN, with "released" beside it', sess && sess.outcome === 'HUMAN' && sess.released && sess.released.by === 'staff', JSON.stringify(sess && { outcome: sess.outcome, released: sess.released }));
  if (poller) clearInterval(poller);
  await sctx.close(); await kctx.close();
  ok('no page errors', errors.length === 0, errors.slice(0, 5).join(' | '));
} finally {
  await browser.close();
  await post('/api/staff/reset', { room, templates: true, key: true });
  failed = finish({ room });
}
process.exit(failed ? 1 : 0);
