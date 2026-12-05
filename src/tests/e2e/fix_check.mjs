// Fixer's browser check (docs/night/FIX.md items 5, 6, 7, 10) on a scratch server with a staff token.
// SHADOW=1: the server runs HEMY_OPEN_ANSWERS=shadow (privacy texts and the open screen's call ping are checked).
//   BASE=http://127.0.0.1:8078/ HEMY_STATE=$S/state HEMY_DATA=$S/hotel [SHADOW=1] node src/tests/e2e/fix_check.mjs
import { launch, kiosk, kioskLostKey, screen, tapText, ok, info, finish, get, post, staffUrl, watch, errors } from './lib.mjs';

const SHADOW = process.env.SHADOW === '1';
const browser = await launch();
try {
  // item 6: the privacy page in de follows HEMY_OPEN_ANSWERS
  {
    const p = watch(await browser.newPage({ viewport: { width: 1280, height: 800 } }), 'privacy');
    await p.goto(new URL('privacy?lang=de', process.env.BASE || 'http://127.0.0.1:8001/').href);
    await p.waitForTimeout(1500);
    const txt = await p.evaluate(() => document.body.innerText);
    ok(`privacy (shadow ${SHADOW}): "Keine Mitschrift" ${SHADOW ? 'with the test exception' : 'as before'}`,
      SHADOW ? /Keine Mitschrift, ausser der offenen Testfrage/.test(txt) && /Für den Test wird der Wortlaut/.test(txt)
             : /Keine Mitschrift/.test(txt) && !/Testfrage/.test(txt), txt.slice(0, 200).replace(/\s+/g, ' '));
    ok('privacy: no sharp s', !/ß/.test(txt));
    await p.close();
  }
  // item 5: a hand-over before any answer: /staff card without key button
  const ci = await post('/api/desk/checkin', { first: 'Nora', participant: 'PF1', lang: 'en', adults: 1, children: 0, nights: 2, breakfast: true });
  const room = ci.room;
  const st = await post('/api/lostkey/start', { room, lang: 'en' });
  await get(`/api/lostkey/${st.sid}/question`);
  const ho = await post('/api/lostkey/handover', { sid: st.sid, lang: 'en' });
  const cid = ho.help && ho.help.call;
  ok('hand-over before any answer opens a call', !!cid);
  const sp = watch(await browser.newPage({ viewport: { width: 390, height: 844 } }), 'staff');
  await sp.goto(staffUrl('staff'));
  const poll = setInterval(() => { get(`/api/lostkey/call/${cid}`).catch(() => {}); }, 2000);
  await get(`/api/lostkey/call/${cid}`);
  await sp.waitForSelector('.o-call', { timeout: 15000 });
  await sp.waitForTimeout(3500);
  const card = sp.locator('.o-call', { hasText: 'Room ' + room }).first();
  const ctext = (await card.innerText()).replace(/\s+/g, ' ');
  const disabled = await card.locator('.o-call-key').isDisabled();
  ok('staff card: "answered: 0", key button disabled, the reason shown', /answered: 0/.test(ctext) && disabled && /questions were not answered to the end/.test(ctext), ctext.slice(0, 220));
  const rel = await post(`/api/staff/call/${cid}`, { action: 'key', confirm: true });
  ok('staff route refuses the key with no_answer', rel._status === 409 && rel.error === 'no_answer', JSON.stringify(rel));
  clearInterval(poll);
  await post(`/api/staff/call/${cid}`, { action: 'coming' });
  // item 10: the "Fresh try" button in the rooms table
  await sp.reload();
  await sp.waitForTimeout(2500);
  const fresh = await sp.locator('button', { hasText: 'Fresh try' }).count();
  ok('staff: a "Fresh try" button per room row', fresh >= 1, String(fresh));
  await sp.close();
  // item 7: with shadow and the night call, the open screen keeps the call's guest present
  if (SHADOW) {
    const ci2 = await post('/api/desk/checkin', { first: 'Olga', participant: 'PF2', lang: 'en', adults: 1, children: 0, nights: 2, breakfast: true });
    const page = await kiosk(browser);
    const first = await kioskLostKey(page, ci2.room);
    let out = first.first;
    for (let i = 0; i < 10 && out === 'lk-question'; i++) {
      await page.waitForFunction(() => { const s = window.__hemy.st; return s.screen !== 'lk-question' || (s.lk && s.lk.q && !s.lk.busy && document.querySelector('.qblock:not(.locked) .opt')); }, null, { timeout: 30000 });
      if (await page.evaluate(() => window.__hemy.st.screen) !== 'lk-question') break;
      const n = await page.evaluate(() => window.__hemy.st.lk.q.n);
      const q = await page.evaluate(() => window.__hemy.st.lk.q);
      await page.locator('.qblock:not(.locked) .opt').nth(q.options.findIndex((o) => o.id === 'dk')).click();
      await page.waitForFunction((m) => { const s = window.__hemy.st; return s.screen !== 'lk-question' || (s.lk && s.lk.q && s.lk.q.n > m); }, n, { timeout: 30000 });
    }
    out = await Promise.race([screen(page, 'lk-open', 20000).then(() => 'lk-open'), screen(page, 'lk-human', 20000).then(() => 'lk-human'), screen(page, 'lk-key', 20000).then(() => 'lk-key')]).catch(() => 'none');
    ok('shadow: all "I don\'t know" ends on the open question first', out === 'lk-open', out);
    if (out === 'lk-open') {
      await page.waitForTimeout(5000);
      const calls = (await get('/api/staff/calls')).calls || [];
      const c = calls.find((x) => x.room === ci2.room);
      ok('shadow: during the open question /staff sees the guest at Hemy and can release', c && c.guest_present === true && c.can_key === true, JSON.stringify(c && { present: c.guest_present, can_key: c.can_key, answered: c.answered }));
      await tapText(page, 'Skip');
      const h = await screen(page, 'lk-human', 15000).then(() => true, () => false);
      ok('shadow: after Skip the manager screen', h);
      if (c) {
        const r = await post(`/api/staff/call/${c.id}`, { action: 'key' });
        const k = await screen(page, 'lk-key', 15000).then(() => true, () => false);
        ok('shadow: a key the manager releases reaches the robot', r.state === 'key' && k, JSON.stringify(r).slice(0, 120));
      }
    }
    await page.close();
  }
} catch (e) {
  ok('no exception', false, String(e && e.stack || e).split('\n').slice(0, 3).join(' | '));
}
ok('no page errors', errors.length === 0, errors.slice(0, 3).join(' | '));
await browser.close();
finish();
