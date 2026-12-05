// Final screenshots of every page at its target size, through real flows against a running backend, into
// design/shots/final/ (or OUT). It checks guests in and resets counters: run it ONLY against a scratch server:
//   S=$(mktemp -d); (cd src && PORT=8001 HEMY_MODE=replay HEMY_DATA=$S/hotel HEMY_STATE=$S/state ./run.sh) &
//   BASE=http://127.0.0.1:8001/ HEMY_DATA=$S/hotel HEMY_STATE=$S/state node src/tests/e2e/shots.mjs
// Kiosk 1920x1200 and 1280x800, day and night; audience 1920x1080; door 390x844; desk and staff 1440x900;
// privacy 390x844 in en/de/fr/it. Any request to a host other than this server fails the run (Wi-Fi off must work).
import fs from 'fs';
import {
  BASE, ok, info, finish, get, post, hotel, todayIso, apiLostKey, launch, watch, errors, screen, tapText,
  toHome, kioskLostKey, kioskAnswerAll, staffUrl,
} from './lib.mjs';

if (/:8000$/.test(new URL(BASE).origin) && !process.env.ALLOW_REAL) {
  console.error('shots.mjs checks guests in: refusing to run against :8000 (the real server). Use a scratch port.');
  process.exit(2);
}
const OUT = process.env.OUT || new URL('../../../design/shots/final/', import.meta.url).pathname;
fs.mkdirSync(OUT, { recursive: true });
const ORIGIN = new URL(BASE).origin;
const external = [];
const browser = await launch();
const ctx = await browser.newContext();
await ctx.route('**/*', (route) => {
  const u = route.request().url();
  if (!u.startsWith(ORIGIN) && !u.startsWith('data:') && !u.startsWith('blob:')) { external.push(u); return route.abort(); }
  return route.continue();
});
const newPage = async (vp, tag) => {   // BrowserContext.newPage takes no options: size each page explicitly
  const p = await ctx.newPage();
  await p.setViewportSize(vp);
  return watch(p, tag);
};
const snap = async (page, name, wait) => { await page.waitForTimeout(wait === undefined ? 1200 : wait); await page.screenshot({ path: `${OUT}/${name}.png` }); info('shot', name); };
const KIOSK = [['1920x1200', { width: 1920, height: 1200 }], ['1280x800', { width: 1280, height: 800 }]];

const h = await get('/api/health');
ok('health', h.ok, `mode ${h.mode}`);
await post('/api/staff/clock', { offset_minutes: 0 });
await post('/api/staff/reset', {});
const stays = hotel();
const today = todayIso();
const booked = stays.filter((s) => s.status === 'booked' && s.arrival === today && s.guests && s.guests[0]);
const usedRefs = new Set();

async function deskGuest(first) {
  const ck = await post('/api/desk/checkin', { first, participant: 'P' + (40 + Math.floor(Math.random() * 50)), lang: 'en', adults: 1, children: 0, nights: 2, breakfast: true, room: null, together_with: null });
  const room = String(ck.room);
  for (const e of [{ type: 'minibar', room, item: 'Ragusa' }, { type: 'pos', room, outlet: 'bar', items: ['Gin tonic'] },
    { type: 'request', room, kind: 'wake_up', detail: '06:30' }, { type: 'hemy_topic', room, topic: 'breakfast' }]) await post('/api/desk/event', e);
  return room;
}

try {
  // ------------------------------------------------------------ kiosk: attract and home, day and night
  for (const [vpName, vp] of KIOSK) {
    for (const time of ['day', 'night']) {
      const p = await newPage(vp, 'kiosk');
      await p.goto(BASE + '?' + new URLSearchParams({ noidle: '1', time, lang: 'en' }));
      await p.waitForSelector('[data-screen="attract"]');
      await snap(p, `kiosk-${vpName}-${time}-1-attract`, 2500);
      await toHome(p);
      await snap(p, `kiosk-${vpName}-${time}-2-home`, 1500);
      await p.close();
    }
  }

  // ------------------------------------------------------------ kiosk: check-in of a booked guest (day)
  for (const [vpName, vp] of KIOSK) {
    const pick = booked.find((s) => !usedRefs.has(s.booking_ref) && booked.filter((x) => x.guests[0].last === s.guests[0].last).length === 1);
    if (!pick) { ok(`booked arrival left for the ${vpName} check-in`, false); continue; }
    usedRefs.add(pick.booking_ref);
    const p = await newPage(vp, 'kiosk');
    await p.goto(BASE + '?' + new URLSearchParams({ noidle: '1', time: 'day', lang: 'en' }));
    await p.waitForSelector('[data-screen="attract"]');
    await toHome(p);
    await p.locator('.tile', { hasText: 'Check in' }).first().click();
    await screen(p, 'ci-find');
    await p.fill('.input-row-wrap .input', pick.guests[0].last);
    await tapText(p, 'Search');
    await p.waitForSelector('.ocard');
    await snap(p, `kiosk-${vpName}-day-3-checkin-found`, 900);
    await p.locator('.ocard', { hasText: pick.guests[0].last }).first().click();
    await screen(p, 'ci-doc');
    await p.locator('.ocard', { hasText: 'Passport' }).click();
    await p.waitForSelector('h1:has-text("Is this you?")', { timeout: 20000 });
    await snap(p, `kiosk-${vpName}-day-4-checkin-document`, 900);
    await tapText(p, 'That’s me');
    await screen(p, 'ci-form');
    await p.locator('.fr.input-row .input').first().fill('Basel');
    await tapText(p, 'Continue');
    await screen(p, 'ci-notice');
    await snap(p, `kiosk-${vpName}-day-5-checkin-notice`, 900);
    await tapText(p, 'Get my key');
    await screen(p, 'ci-key');
    await snap(p, `kiosk-${vpName}-day-6-checkin-keycard`, 3800);
    ok(`kiosk ${vpName}: check-in reached the key card`, true, pick.guests[0].last);
    await p.close();
  }

  // ------------------------------------------------------------ lost key at night: question, FULL, door, audience
  for (const [vpName, vp] of KIOSK) {
    await post('/api/staff/reset', {});
    const room = await deskGuest(vpName === '1920x1200' ? 'Noa' : 'Lio');
    const door = await newPage({ width: 390, height: 844 }, 'door');
    await door.goto(BASE + 'door/' + room);
    await door.waitForSelector('#door[data-state="locked"]');
    const aud = vpName === '1920x1200' ? await newPage({ width: 1920, height: 1080 }, 'audience') : null;
    if (aud) { await aud.goto(staffUrl('audience')); await aud.waitForSelector('#stage[data-mode="idle"]'); await snap(aud, 'audience-1920x1080-1-idle', 1200); await snap(door, 'door-390x844-1-locked', 300); }
    const p = await newPage(vp, 'kiosk');
    await p.goto(BASE + '?' + new URLSearchParams({ noidle: '1', time: 'night', lang: 'en' }));
    await p.waitForSelector('[data-screen="attract"]');
    await toHome(p);
    await p.locator('.tile', { hasText: 'Lost key' }).first().click();
    await screen(p, 'lk-room');
    for (const d of room) await p.locator('.pad .key', { hasText: new RegExp(`^${d}$`) }).first().click();
    await snap(p, `kiosk-${vpName}-night-3-lostkey-room`, 500);
    await p.locator('.pad .key.go').click();
    await p.waitForFunction(() => { const s = window.__hemy.st; return s.screen === 'lk-question' && s.lk && s.lk.q && !s.lk.busy; }, null, { timeout: 30000 });
    await snap(p, `kiosk-${vpName}-night-4-lostkey-question`, 1500);
    if (aud) { await aud.waitForSelector('#stage[data-mode="asking"]', { timeout: 8000 }).catch(() => {}); await snap(aud, 'audience-1920x1080-2-asking', 600); }
    const res = await kioskAnswerAll(p, 'true', room);
    ok(`kiosk ${vpName}: true answers give a key`, res.out === 'lk-key', `${res.out} after ${res.n} questions`);
    await snap(p, `kiosk-${vpName}-night-5-lostkey-key`, 4000);
    if (aud) {
      await aud.waitForSelector('#stage[data-mode="decided"]', { timeout: 8000 }).catch(() => {});
      await snap(aud, 'audience-1920x1080-3-decided', 2500);
      await door.waitForSelector('#door[data-state="open"]', { timeout: 6000 }).catch(() => {});
      await snap(door, 'door-390x844-2-open', 800);
    }
    await p.close(); await door.close(); if (aud) await aud.close();

    // an unknown room at night: the hand-over screen
    await post('/api/staff/reset', {});
    const q = await newPage(vp, 'kiosk');
    await q.goto(BASE + '?' + new URLSearchParams({ noidle: '1', time: 'night', lang: 'en' }));
    await q.waitForSelector('[data-screen="attract"]');
    const lk = await kioskLostKey(q, '999');
    const r2 = await kioskAnswerAll(q, 'random', '999');
    ok(`kiosk ${vpName}: unknown room ends with the manager`, lk.first === 'lk-question' && r2.out === 'lk-human', r2.out);
    await snap(q, `kiosk-${vpName}-night-6-lostkey-handover`, 2500);
    await q.close();
  }

  // ------------------------------------------------------------ desk and staff (1440x900)
  await post('/api/staff/reset', {});
  {
    const desk = await newPage({ width: 1440, height: 900 }, 'desk');
    await desk.goto(staffUrl('desk'));
    await desk.waitForFunction(() => document.querySelector('#ci input[name=participant]').value !== '');
    await snap(desk, 'desk-1440x900-1-start', 800);
    await desk.fill('#ci input[name=first]', 'Mira');
    await desk.click('#go');
    await desk.waitForSelector('#cardview:not([hidden]) .kc-room', { timeout: 15000 });
    await snap(desk, 'desk-1440x900-2-checked-in', 1500);
    await desk.click('#tabs button[data-tab=minibar]');
    await desk.locator('#g-minibar .d-chip', { hasText: 'Toblerone' }).first().click();
    await snap(desk, 'desk-1440x900-3-minibar-logged', 700);
    await desk.close();
    // a second try of one room tonight, so the staff page has a LIMITED key and its "Was this you?" mail
    const room = await deskGuest('Ines');
    await apiLostKey(room, 'en', 'true', { cancelAfter: 0 });
    await apiLostKey(room, 'en', 'true');
    const staff = await newPage({ width: 1440, height: 900 }, 'staff');
    await staff.goto(staffUrl('staff'));
    await staff.waitForSelector('#sessions tr', { timeout: 15000 });
    await snap(staff, 'staff-1440x900-1-top', 2500);
    await staff.evaluate(() => scrollTo(0, document.body.scrollHeight));
    await snap(staff, 'staff-1440x900-2-bottom', 800);
    await staff.close();
  }

  // ------------------------------------------------------------ privacy (390x844) in four languages
  for (const lang of ['en', 'de', 'fr', 'it']) {
    const p = await newPage({ width: 390, height: 844 }, 'privacy');
    await p.goto(BASE + 'privacy?lang=' + lang);
    await p.waitForFunction(() => document.querySelectorAll('#used li').length > 0);
    await snap(p, `privacy-390x844-${lang}`, 600);
    await p.close();
  }
} catch (e) {
  ok('no exception', false, String(e && e.stack || e).split('\n').slice(0, 4).join(' | '));
}
ok('no request left this server (works with Wi-Fi off)', external.length === 0, external.slice(0, 5).join(' '));
ok('no page errors', errors.length === 0, errors.slice(0, 4).join(' | '));
await browser.close();
await post('/api/staff/reset', {});
info('screenshots in', OUT);
process.exit(finish() ? 1 : 0);
