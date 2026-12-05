// Local test of the front door (src/worker.js) in plain node 22: no Cloudflare, no network, no wrangler.
//
//   node deploy/try-worker/tools/test_worker_local.mjs
//   BEFORE=/path/to/older/worker.js node deploy/try-worker/tools/test_worker_local.mjs
//       also sends the old routes to that older worker and compares status, headers and bytes
//
// The Worker gets a fake env: an in-memory KV (prefix, expirationTtl, metadata, the documented limits on key size,
// metadata size, minimum TTL and one write per second to a key; it can be switched to throw), a fake ORIGIN that
// plays the test copy (/api/health, /api/lostkey/start with a session id or an error, an echo for anything else),
// a fake ctx that collects waitUntil promises, and a clock the test moves. One line per check; exit code 1 on any
// failure.

const RealDate = Date;
let shift = 0;   // ms the clock is moved forward
globalThis.Date = class extends RealDate {
  constructor(...a) { if (a.length) super(...a); else super(RealDate.now() + shift); }
  static now() { return RealDate.now() + shift; }
};
const tick = (s) => { shift += s * 1000; };

const { default: worker } = await import(new URL('../src/worker.js', import.meta.url).href);
const before = process.env.BEFORE ? (await import(new URL('file://' + process.env.BEFORE).href)).default : null;

const HOST = 'https://hemy.vexeralabs.com';
const ORIGIN = 'http://127.0.0.1:8200';
const BOARD = 'board-secret-for-this-test-only';
const ROOMS = ['102', '105', '107', '201', '205', '306', '308', '309', '404', '406', '408', '409'];
const CARDS = {
  guests: ROOMS.map((room) => ({ name: 'Test guest ' + room, room, about: 'invented', facts: ['an invented fact'] })),
  strangers: ROOMS.map((room) => ({ room, hint: 'invented hint ' + room })),
  note: 'invented note',
};
const LINE = '<p class="muted">Play one card at a time, and type the room of the card you are playing.</p>';
const COOKIE_RE = /^hemy_cards=g([0-9A-Za-z]{1,8})\.s([0-9A-Za-z]{1,8})\.([0-9a-z]{10}); Path=\/; Max-Age=172800; Secure; SameSite=Lax$/;
const enc = (s) => new TextEncoder().encode(s);
const dec = (b) => new TextDecoder().decode(b);
const same = (a, b) => a.length === b.length && a.every((x, i) => x === b[i]);

// ------------------------------------------------------------------ checks
let failed = 0, total = 0;
function check(name, pass, detail) {
  total++;
  if (!pass) failed++;
  console.log(`${pass ? 'PASS' : 'FAIL'}  ${name}${detail ? '  -- ' + detail : ''}`);
}

// ------------------------------------------------------------------ fake KV
class FakeKV {
  constructor() { this.m = new Map(); this.fail = new Set(); this.ops = { get: 0, put: 0, list: 0 }; this.lastPut = new Map(); }
  check(op) {
    this.ops[op]++;
    if (this.fail.has(op) || this.fail.has('*')) throw new Error(`KV ${op.toUpperCase()} failed: 429 Too Many Requests`);
  }
  alive(e) { return !e.exp || e.exp > Date.now(); }
  async get(k) { this.check('get'); const e = this.m.get(k); return e && this.alive(e) ? e.v : null; }
  async put(k, v, o = {}) {
    this.check('put');
    if (typeof k !== 'string' || !k || enc(k).length > 512) throw new Error('KV PUT failed: 414 key too long');
    if (typeof v !== 'string') throw new Error('KV PUT failed: the test expects string values');
    if (o.expirationTtl !== undefined && !(Number.isInteger(o.expirationTtl) && o.expirationTtl >= 60)) throw new Error('KV PUT failed: 400 Invalid expiration_ttl');
    if (o.metadata !== undefined && enc(JSON.stringify(o.metadata)).length > 1024) throw new Error('KV PUT failed: 413 metadata too large');
    const now = Date.now();
    if (this.lastPut.has(k) && now - this.lastPut.get(k) < 1000) throw new Error('KV PUT failed: 429 Too Many Requests');
    this.lastPut.set(k, now);
    this.m.set(k, { v, exp: o.expirationTtl ? now + o.expirationTtl * 1000 : null, md: o.metadata === undefined ? null : JSON.parse(JSON.stringify(o.metadata)), ttl: o.expirationTtl });
  }
  async list({ prefix = '', cursor, limit = 1000 } = {}) {
    this.check('list');
    const names = [...this.m.keys()].filter((k) => k.startsWith(prefix) && this.alive(this.m.get(k))).sort();
    const from = cursor ? Number(cursor) : 0;
    const done = from + limit >= names.length;
    const keys = names.slice(from, from + limit).map((name) => {
      const e = this.m.get(name), k = { name };
      if (e.exp) k.expiration = Math.floor(e.exp / 1000);
      if (e.md) k.metadata = e.md;
      return k;
    });
    return done ? { keys, list_complete: true, cacheStatus: null } : { keys, list_complete: false, cursor: String(from + limit), cacheStatus: null };
  }
  seed(k, v, exp = null, md = null) { this.m.set(k, { v, exp, md }); }
  keys(prefix = '') { return [...this.m.keys()].filter((k) => k.startsWith(prefix) && this.alive(this.m.get(k))).sort(); }
  resetOps() { this.ops = { get: 0, put: 0, list: 0 }; }
}

// ------------------------------------------------------------------ fake test copy (ORIGIN)
async function bytesOf(b) {
  if (b == null) return new Uint8Array(0);
  if (b instanceof Uint8Array) return new Uint8Array(b);
  if (b instanceof ArrayBuffer) return new Uint8Array(b);
  if (typeof b === 'string') return enc(b);
  return new Uint8Array(await new Response(b).arrayBuffer());   // a stream
}
function fakeOrigin() {
  let n = 0;
  const o = {
    down: false,
    seen: [],          // what reached the copy
    sent: null,        // the bytes of the copy's last answer
    startMode: 'copy', // copy: like api.py/engine.start; or a fixed answer { status, body }
    async fetch(url, init = {}) {
      if (o.down) throw new Error('tunnel down');
      const u = new URL(url), method = init.method || 'GET';
      const body = await bytesOf(init.body);
      o.seen.push({ url: String(url), method, headers: new Headers(init.headers || {}), body, redirect: init.redirect });
      let status = 200, text, headers = { 'content-type': 'application/json' };
      if (u.pathname === '/api/health') text = '{"ok":true}';
      else if (u.pathname === '/api/lostkey/start' && method === 'POST') {
        if (o.startMode !== 'copy') ({ status, body: text } = o.startMode);
        else {
          let b = null;
          try { b = JSON.parse(dec(body)); } catch (e) { /* invalid */ }
          const room = b && (typeof b.room === 'string' || typeof b.room === 'number') ? String(b.room).replace(/[^0-9]/g, '') : '';
          if (!b || typeof b !== 'object') { status = 400; text = '{"error":"invalid_json","message":"Body must be JSON."}'; }
          else if (room.length < 1 || room.length > 4) { status = 400; text = '{"error":"invalid_room","message":"Room number must be 1-4 digits."}'; }
          else text = JSON.stringify({ sid: 'S' + String(++n).padStart(8, '0') + 'x_-', greeting: 'Good evening, I am Hemy. Zürich «é»', max_questions: 6 });
        }
      } else if (u.pathname === '/redirect-me') { status = 307; text = ''; headers = { location: ORIGIN + '/api/elsewhere?a=1' }; }
      else {
        text = JSON.stringify({ method, path: u.pathname + u.search, body: dec(body), origin: new Headers(init.headers || {}).get('origin'), xfh: new Headers(init.headers || {}).get('x-forwarded-host') });
        headers['x-copy'] = 'echo';
      }
      o.sent = enc(text);
      return new Response(status === 307 ? null : o.sent, { status, headers });
    },
  };
  return o;
}

function makeEnv({ cards = CARDS, board = BOARD } = {}) {
  const KV = new FakeKV();
  if (cards) KV.seed('cards', JSON.stringify(cards));
  return { KV, ORIGIN: fakeOrigin(), BOARD_TOKEN: board };
}
function fakeCtx() { const ps = []; return { ps, waitUntil(p) { ps.push(p); }, passThroughOnException() {} }; }

const UA_ANDROID = 'Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36';
const UA_IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1';

// One request to a worker: { status, headers, bytes, text, json, rejected (waitUntil promises that failed) }.
async function call(env, path, { method = 'GET', headers = {}, body, stream = false, w = worker, ctx = fakeCtx() } = {}) {
  const h = new Headers(headers);
  const init = { method, headers: h };
  if (body !== undefined) {
    const b = typeof body === 'string' ? enc(body) : body;
    if (stream) { init.body = new Response(b).body; init.duplex = 'half'; }
    else { init.body = b; if (!h.has('content-length')) h.set('content-length', String(b.byteLength)); }
  }
  const res = await w.fetch(new Request(HOST + path, init), env, ctx);
  const bytes = new Uint8Array(await res.arrayBuffer());
  const settled = await Promise.allSettled(ctx.ps);
  let json = null;
  try { json = JSON.parse(dec(bytes)); } catch (e) { /* not JSON */ }
  return { status: res.status, headers: res.headers, bytes, text: dec(bytes), json, rejected: settled.filter((x) => x.status === 'rejected').length, waits: ctx.ps.length };
}
// a draw by the start page's own script: its fetch says Sec-Fetch-Site: same-origin (every browser since 2023)
const draw = (env, extra = {}) => call(env, '/try/cards', { ...extra, headers: { 'sec-fetch-site': 'same-origin', ...(extra.headers || {}) } });
const cookieOf = (r) => (r.headers.get('set-cookie') || '');
const IN = { cookie: 'hemy_try=1' };
// a phone that keeps its cookies: draws with the page's fetch, starts lost-key sessions, returns the label
function browser(env, ua = UA_ANDROID) {
  const jar = new Map([['hemy_try', '1']]);
  const ck = () => [...jar].map(([k, v]) => `${k}=${v}`).join('; ');
  return {
    jar,
    async draw() {
      const r = await draw(env, { headers: { cookie: ck() } });
      const sc = cookieOf(r);
      if (sc) { const kv = sc.split(';')[0]; jar.set(kv.slice(0, kv.indexOf('=')), kv.slice(kv.indexOf('=') + 1)); }
      return { g: r.json.guest.room, s: r.json.stranger.room, r };
    },
    async start(room) {
      const r = await call(env, '/api/lostkey/start', { method: 'POST', headers: { cookie: ck(), 'content-type': 'application/json', 'user-agent': ua, origin: HOST }, body: JSON.stringify({ room, lang: 'en' }) });
      const e = r.json && r.json.sid ? env.KV.m.get('role:' + r.json.sid) : null;
      return e ? JSON.parse(e.v) : null;
    },
  };
}

// ================================================================== A. cards and leases
{
  const env = makeEnv();
  env.KV.resetOps();
  const r = await draw(env);
  const g = r.json && r.json.guest && r.json.guest.room, s = r.json && r.json.stranger && r.json.stranger.room;
  check('cards: 200, ready, a guest card and a stranger card of different rooms', r.status === 200 && r.json.ready === true && ROOMS.includes(g) && ROOMS.includes(s) && g !== s, `guest ${g}, stranger ${s}`);
  check('cards: one draw = 1 read (the cards) + 1 list + 2 writes', env.KV.ops.get === 1 && env.KV.ops.list === 1 && env.KV.ops.put === 2, JSON.stringify(env.KV.ops));
  const m = COOKIE_RE.exec(cookieOf(r));
  check('cookie: hemy_cards=g<guest>.s<stranger>.<draw id>; Path=/; Max-Age=172800; Secure; SameSite=Lax', !!m && m[1] === g && m[2] === s, cookieOf(r).replace(/\.[0-9a-z]{10};/, '.<id>;'));
  const lg = env.KV.m.get('lease:' + g), ls = env.KV.m.get('lease:' + s);
  const ok = (e, as) => e && e.ttl === 480 && e.md && e.md.as === as && /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$/.test(e.md.at) && Object.keys(e.md).sort().join() === 'as,at' && e.v === (m && m[3]);
  check('leases: lease:<room> for both cards, TTL 480 s, metadata exactly { at, as }, value = draw id', ok(lg, 'guest') && ok(ls, 'stranger'), `lease:${g} as ${lg && lg.md.as}, lease:${s} as ${ls && ls.md.as}`);
  check('cards: the visitor does not wait for the lease writes (2 writes in waitUntil, none failed)', r.waits === 1 && r.rejected === 0);
  check('cards: answer body as before (ready, guest, stranger, note)', Object.keys(r.json).join() === 'ready,guest,stranger,note' && r.json.note === 'invented note' && r.headers.get('content-type') === 'application/json; charset=utf-8' && r.headers.get('cache-control') === 'no-store');
}
{
  let six = true, twelveG = true, twelveS = true, differ = true, oldest = true, detail = '';
  for (let rep = 0; rep < 40; rep++) {
    const env = makeEnv();
    const ds = [];
    for (let i = 0; i < 12; i++) { const r = await draw(env); ds.push([r.json.guest.room, r.json.stranger.room]); tick(2); }
    const first6 = ds.slice(0, 6).flat();
    if (new Set(first6).size !== 12) { six = false; detail = JSON.stringify(ds); }
    if (new Set(ds.map((d) => d[0])).size !== 12) { twelveG = false; detail = JSON.stringify(ds); }
    if (new Set(ds.map((d) => d[1])).size !== 12) { twelveS = false; detail = JSON.stringify(ds); }
    if (!ds.every((d) => d[0] !== d[1])) differ = false;
    for (let i = 6; i < 12; i++) if (ds[i][0] !== ds[i - 6][1] || ds[i][1] !== ds[i - 6][0]) { oldest = false; detail = JSON.stringify(ds); }
    tick(500);
  }
  check('six draws in a row (leases alive): 12 different rooms, no room twice in any role (40 runs)', six, six ? '' : detail);
  check('twelve draws in a row: twelve different guest rooms (40 runs)', twelveG, twelveG ? '' : detail);
  check('twelve draws in a row: twelve different stranger rooms (40 runs)', twelveS, twelveS ? '' : detail);
  check('every draw: guest room != stranger room', differ);
  check('draws 7-12 (all rooms leased) take the oldest leases: the rooms of draws 1-6, roles swapped', oldest, oldest ? '' : detail);
}
{
  // all twelve leased, of different ages: the guest card gets the oldest room, the stranger card the next oldest
  const env = makeEnv();
  const order = ROOMS.slice().sort(() => Math.random() - 0.5);
  const t0 = Date.now() - 400_000;
  order.forEach((room, i) => env.KV.seed('lease:' + room, 'x', Date.now() + 80_000 + i * 1000, { at: new Date(t0 + i * 10_000).toISOString(), as: i % 2 ? 'guest' : 'stranger' }));
  const r = await draw(env);
  check('all rooms leased: guest card = the oldest lease, stranger card = the second oldest', r.json.guest.room === order[0] && r.json.stranger.room === order[1], `oldest ${order[0]}, ${order[1]}; dealt ${r.json.guest.room}, ${r.json.stranger.room}`);
  // only one room free
  const env2 = makeEnv();
  const free = order[5];
  order.forEach((room, i) => { if (room !== free) env2.KV.seed('lease:' + room, 'x', Date.now() + 80_000, { at: new Date(t0 + i * 10_000).toISOString(), as: 'guest' }); });
  const r2 = await draw(env2);
  check('one room free: the guest card gets it, the stranger card the oldest lease', r2.json.guest.room === free && r2.json.stranger.room === order[0], `free ${free}, oldest ${order[0]}; dealt ${r2.json.guest.room}, ${r2.json.stranger.room}`);
  // leases without metadata (should not happen): their age comes from the expiration
  const env3 = makeEnv();
  order.forEach((room, i) => env3.KV.seed('lease:' + room, 'x', Date.now() + 60_000 + i * 5_000, null));
  const r3 = await draw(env3);
  check('leases without metadata: the oldest is the one that expires first', r3.json.guest.room === order[0] && r3.json.stranger.room === order[1]);
}
{
  const env = makeEnv();
  for (let i = 0; i < 6; i++) { await draw(env); tick(1); }
  const leased = env.KV.keys('lease:').length;
  tick(481);
  const after = env.KV.keys('lease:').length;
  const r = await draw(env);
  check('leases expire after 480 s; the next draw finds all rooms free again', leased === 12 && after === 0 && env.KV.keys('lease:').length === 2 && r.json.guest.room !== r.json.stranger.room, `leased ${leased}, after 481 s ${after}`);
}
{
  const env = makeEnv();
  env.KV.fail.add('list');
  env.KV.resetOps();
  const r = await draw(env);
  check('KV list fails: cards still 200 with two different rooms and the cookie, no lease writes', r.status === 200 && r.json.ready && r.json.guest.room !== r.json.stranger.room && COOKIE_RE.test(cookieOf(r)) && env.KV.ops.put === 0 && r.rejected === 0);
  const env2 = makeEnv();
  env2.KV.fail.add('put');
  const rs = [];
  for (let i = 0; i < 3; i++) rs.push(await draw(env2));
  check('KV writes fail (daily write limit): cards still 200 with the cookie, the failure stays inside waitUntil', rs.every((x) => x.status === 200 && x.json.ready && COOKIE_RE.test(cookieOf(x)) && x.rejected === 0) && env2.KV.keys('lease:').length === 0);
  const env3 = makeEnv();
  env3.KV.fail.add('list'); env3.KV.fail.add('put');
  const seen = new Set();
  for (let i = 0; i < 60; i++) { const x = await draw(env3); seen.add(x.json.guest.room); }
  check('KV list and writes fail: the draw is at random among all twelve rooms, as before', seen.size >= 10, `${seen.size} different guest rooms in 60 draws`);
  const env4 = makeEnv({ cards: null });
  env4.KV.resetOps();
  const r4 = await draw(env4);
  check('no cards in KV: { ready: false }, no cookie, no list, no writes (as before)', r4.text === '{"ready":false}' && !r4.headers.get('set-cookie') && env4.KV.ops.list === 0 && env4.KV.ops.put === 0);
  const env5 = makeEnv();
  env5.KV.seed('lease:205', 'x', Date.now() + 60_000, { at: new Date().toISOString(), as: 'guest' });
  let collide = false;
  for (let i = 0; i < 30; i++) { const x = await draw(env5); if (x.json.guest.room === '205' || x.json.stranger.room === '205') collide = true; tick(1); if (i % 5 === 4) tick(480); env5.KV.seed('lease:205', 'x', Date.now() + 60_000, { at: new Date().toISOString(), as: 'guest' }); }
  check('a room leased as somebody\'s guest card is not dealt as a stranger card (or guest card) meanwhile', !collide);
}

// ================================================================== B. labels on lost-key starts
const startOf = (env, room, cookie, ua = UA_ANDROID, extra = {}) => call(env, '/api/lostkey/start', {
  method: 'POST', headers: { cookie, 'content-type': 'application/json', 'user-agent': ua, origin: HOST, ...(extra.headers || {}) },
  body: extra.raw !== undefined ? extra.raw : JSON.stringify({ room, lang: 'en' }), ...extra,
});
const roleKeys = (env) => env.KV.keys('role:');
const lastRole = (env) => { const k = roleKeys(env); return k.length ? JSON.parse(env.KV.m.get(k[k.length - 1]).v) : null; };
{
  const env = makeEnv();
  const d = await draw(env);
  const c = cookieOf(d).split(';')[0];
  const [, g, s, id] = COOKIE_RE.exec(cookieOf(d));
  const other = ROOMS.find((x) => x !== g && x !== s);

  env.KV.resetOps();
  const r = await startOf(env, g, 'hemy_try=1; ' + c);
  const copy = env.ORIGIN.seen[env.ORIGIN.seen.length - 1];
  const sentBody = enc(JSON.stringify({ room: g, lang: 'en' }));
  check('start: the visitor gets the copy\'s answer byte for byte (status, content-type, body)', r.status === 200 && same(r.bytes, env.ORIGIN.sent) && r.headers.get('content-type') === 'application/json');
  check('start: the body reaches the copy unchanged (bytes, content-length, content-type, origin translated as before)', same(copy.body, sentBody) && copy.headers.get('content-length') === String(sentBody.length) && copy.headers.get('content-type') === 'application/json' && copy.headers.get('origin') === ORIGIN && copy.method === 'POST' && copy.url === ORIGIN + '/api/lostkey/start');
  const rec = lastRole(env), sid = r.json.sid, e = env.KV.m.get('role:' + sid);
  check('label: role:<sid> written once, TTL 7 days, after the answer (waitUntil)', roleKeys(env).length === 1 && e && e.ttl === 604800 && env.KV.ops.put === 1 && r.waits === 1 && r.rejected === 0);
  check('label: { at, sid, room, card, ago, draw, dev } and nothing else; metadata = the same record', rec && Object.keys(rec).join() === 'at,sid,room,card,ago,draw,dev' && JSON.stringify(e.md) === e.v && /Z$/.test(rec.at), e && e.v);
  check('label: the guest room of the cookie -> card "guest", ago 0, draw = the cookie\'s id', rec.card === 'guest' && rec.ago === 0 && rec.room === g && rec.draw === id && rec.sid === sid);
  check('label: device class only (android, Chrome major version)', JSON.stringify(rec.dev) === '{"os":"android","chrome":131}');

  await startOf(env, s, 'hemy_try=1; ' + c, UA_IPHONE);
  const rs = lastRole(env);
  check('label: the stranger room of the cookie -> card "stranger"; iPhone Safari -> { os: ios, chrome: null }', rs.card === 'stranger' && rs.room === s && rs.draw === id && JSON.stringify(rs.dev) === '{"os":"ios","chrome":null}');
  await startOf(env, other, 'hemy_try=1; ' + c, 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36');
  const ro = lastRole(env);
  check('label: another room -> card "none", ago null, the draw still recorded; Windows Chrome 142', ro.card === 'none' && ro.ago === null && ro.room === other && ro.draw === id && ro.dev.os === 'windows' && ro.dev.chrome === 142);
  await startOf(env, g, 'hemy_try=1', 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Safari/605.1.15');
  const rn = lastRole(env);
  check('label: no draw cookie -> card "none", draw null; Mac Safari', rn.card === 'none' && rn.draw === null && rn.ago === null && rn.room === g && rn.dev.os === 'mac' && rn.dev.chrome === null);
  await startOf(env, g, 'hemy_try=1; ' + c, 'curl/8.0');
  check('label: an unknown user agent -> { os: other, chrome: null }', JSON.stringify(lastRole(env).dev) === '{"os":"other","chrome":null}');
  // review-truth, medium: the team's headless outside check must not count as a tester on Linux
  await startOf(env, g, 'hemy_try=1; ' + c, 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/141.0.0.0 Safari/537.36');
  const rh = lastRole(env);
  await startOf(env, g, 'hemy_try=1; ' + c, 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36');
  const rl = lastRole(env);
  check('label: HeadlessChrome (the team\'s outside check) -> os "other"; Linux Chrome stays "linux"', rh.dev.os === 'other' && rh.dev.chrome === 141 && rl.dev.os === 'linux' && rl.dev.chrome === 141, JSON.stringify([rh.dev, rl.dev]));
}
{
  // review-safety + review-truth, low: the label's room is cleaned like the copy's normalize_room (ASCII digits only),
  // so a room typed with letters is labelled with the room the copy opened, and gets its card
  const env = makeEnv();
  const b = browser(env);
  const d = await b.draw();
  const typed = ['Anna' + d.g, d.g + 'a', 'Room ' + d.g, ' ' + d.g + ' ', Number(d.g)];
  const recs = [];
  for (const t of typed) recs.push(await b.start(t));
  check('label room = the copy\'s room: "Anna<g>", "<g>a", "Room <g>", " <g> ", <g> as a number -> room <g>, card "guest"', recs.every((r) => r && r.room === d.g && r.card === 'guest'), JSON.stringify(recs.map((r) => r && [r.room, r.card])));
  const rs = await b.start('Zimmer ' + d.s + ', bitte');
  check('label room: "Zimmer <s>, bitte" -> room <s>, card "stranger"; no letters reach KV', rs && rs.room === d.s && rs.card === 'stranger' && [...env.KV.m.values()].every((e) => !/Anna|Zimmer|bitte|Room/.test(e.v + JSON.stringify(e.md))));
}
{
  // hostile cookies: never read, the key stays role:<sid>
  const env = makeEnv();
  const bad = [
    // unicode: what arrives when a client sends UTF-8 bytes in a header (each byte one character)
    'hemy_cards=g../../x.s205.abcdefghij', 'hemy_cards=g205.s404.ABCDEFGHIJ', Buffer.from('hemy_cards=g２０５.s404.abcdefghij').toString('latin1'),
    'hemy_cards=g205.s404.' + 'a'.repeat(5000), 'hemy_cards=g205.s404.abcdefghij<script>', 'hemy_cards="g205.s404.abcdefghij"',
    'hemy_cards=g205;s404', 'hemy_cards=g205.s404.abcdefghi\'', 'hemy_cards=g2050000000.s404.abcdefghij',
  ];
  let allNone = true, n = 0;
  for (const b of bad) {
    const r = await startOf(env, '205', 'hemy_try=1; ' + b);
    const rec = lastRole(env);
    n++;
    if (!(r.status === 200 && rec && rec.sid === r.json.sid && rec.card === 'none' && rec.draw === null)) allNone = false;
  }
  check(`hostile draw cookies (${bad.length}): card "none", draw null, the visitor's answer unchanged`, allNone && roleKeys(env).length === bad.length);
}
{
  // hostile rooms: cleaned to ASCII digits (at most 8), like the copy's normalize_room; what the copy refuses gets no label
  const env = makeEnv();
  const d = await draw(env);
  const c = cookieOf(d).split(';')[0];
  const cases = [
    ['room 205, in the basement of the hotel', 200, '205'], ['2050000000000000000000', 400, null], ['../205', 200, '205'], ['"205"', 200, '205'], ["205'; DROP TABLE", 200, '205'],
    ['205<script>alert(1)</script>', 200, '2051'], [205, 200, '205'], ['２０５', 400, null], ['٢٠٥', 400, null],
    ['🔑', 400, null], [{ a: 1 }, 400, null], [['205'], 400, null], ['', 400, null], [null, 400, null],
  ];
  let ok = true, detail = [];
  for (const [room, status, want] of cases) {
    const n0 = roleKeys(env).length;
    const r = await startOf(env, room, 'hemy_try=1; ' + c);
    const rec = r.json && r.json.sid ? JSON.parse((env.KV.m.get('role:' + r.json.sid) || { v: 'null' }).v) : null;
    const good = r.status === status && same(r.bytes, env.ORIGIN.sent) && r.rejected === 0
      && (want === null ? roleKeys(env).length === n0 : rec && rec.room === want && /^[0-9]{0,8}$/.test(rec.room));
    if (!good) { ok = false; detail.push(JSON.stringify(room)); }
  }
  check(`hostile rooms (${cases.length}: long, unicode digits, "../", quotes, markup, number, object): cleaned or refused, answer unchanged`, ok, detail.join(' '));
  check('every key in KV is cards, lease:<room> or role:<sid> (nothing a visitor sent)', [...env.KV.m.keys()].every((k) => k === 'cards' || /^lease:[0-9A-Za-z]{1,8}$/.test(k) || /^role:[A-Za-z0-9_-]{6,32}$/.test(k)));
}
{
  const env = makeEnv();
  const d = await draw(env);
  const c = 'hemy_try=1; ' + cookieOf(d).split(';')[0];
  env.ORIGIN.startMode = { status: 400, body: '{"error":"invalid_room","message":"Room number must be 1-4 digits."}' };
  env.KV.resetOps();
  const r = await startOf(env, '205', c);
  check('a start the copy refuses (400 invalid_room): same answer, no label, no KV write', r.status === 400 && same(r.bytes, env.ORIGIN.sent) && roleKeys(env).length === 0 && env.KV.ops.put === 0);
  env.ORIGIN.startMode = { status: 500, body: '{"error":"server_error","message":"Something went wrong on our side. Please ask at the reception."}' };
  const r5 = await startOf(env, '205', c);
  check('a start the copy fails (500): same answer, no label', r5.status === 500 && same(r5.bytes, env.ORIGIN.sent) && roleKeys(env).length === 0);
  let broken = true;
  for (const sid of ['../../x', 'a'.repeat(100), 'ab', 'abc def ghi', 12345678, null, 'Zürich12345']) {
    env.ORIGIN.startMode = { status: 200, body: JSON.stringify({ sid, greeting: 'x', max_questions: 6 }) };
    const x = await startOf(env, '205', c);
    if (!(x.status === 200 && same(x.bytes, env.ORIGIN.sent) && roleKeys(env).length === 0 && x.rejected === 0)) broken = false;
  }
  env.ORIGIN.startMode = { status: 200, body: 'not json at all' };
  const nj = await startOf(env, '205', c);
  check('a 200 answer with a malformed sid or no JSON: same answer, never a key', broken && nj.text === 'not json at all' && roleKeys(env).length === 0);
}
{
  const env = makeEnv();
  const d = await draw(env);
  const c = 'hemy_try=1; ' + cookieOf(d).split(';')[0];
  env.KV.fail.add('*');
  const r = await startOf(env, '205', c);
  check('KV throws on every call: the start answer is still the copy\'s, byte for byte, nothing rejected', r.status === 200 && same(r.bytes, env.ORIGIN.sent) && r.rejected === 0 && r.waits === 1);
  const a = await call(env, '/api/anything', { method: 'POST', headers: { cookie: c, 'content-type': 'application/json' }, body: '{"x":1}' });
  check('KV throws on every call: other forwarded requests unchanged', a.status === 200 && same(a.bytes, env.ORIGIN.sent));
  env.ORIGIN.down = true;
  env.KV.fail.clear();
  const down = await startOf(env, '205', c);
  check('copy unreachable: the start gets the down page (503) as before, no label', down.status === 503 && down.text.includes('Hemy is not reachable right now') && roleKeys(env).length === 0);
}
{
  const env = makeEnv();
  const big = JSON.stringify({ room: '205', lang: 'en', pad: 'x'.repeat(9000) });
  const r = await startOf(env, null, 'hemy_try=1', UA_ANDROID, { raw: big });
  const got = env.ORIGIN.seen[env.ORIGIN.seen.length - 1];
  check('a start body over 8 KB: forwarded unchanged, answered by the copy, no label', r.status === 200 && same(got.body, enc(big)) && roleKeys(env).length === 0 && r.waits === 0);
  const s = await startOf(env, null, 'hemy_try=1', UA_ANDROID, { raw: JSON.stringify({ room: '205', lang: 'en' }), stream: true });
  const got2 = env.ORIGIN.seen[env.ORIGIN.seen.length - 1];
  check('a start without content-length (a stream): forwarded unchanged, no label', s.status === 200 && dec(got2.body) === '{"room":"205","lang":"en"}' && roleKeys(env).length === 0);
  const n0 = env.ORIGIN.seen.length;
  const no = await call(env, '/api/lostkey/start', { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{"room":"205","lang":"en"}' });
  check('a start without the entry cookie: refused here (403) as before, nothing reaches the copy, no label', no.status === 403 && no.json.error === 'open_the_start_page_first' && env.ORIGIN.seen.length === n0 && roleKeys(env).length === 0);
  const ans = await call(env, '/api/lostkey/abcdefghijkl/answer', { method: 'POST', headers: { cookie: 'hemy_try=1', 'content-type': 'application/json' }, body: '{"qid":"q1","option_id":"o2"}' });
  const getStart = await call(env, '/api/lostkey/start', { headers: { cookie: 'hemy_try=1' } });
  check('other lost-key calls and a GET of /api/lostkey/start: forwarded, no label', ans.status === 200 && ans.json.body === '{"qid":"q1","option_id":"o2"}' && getStart.json.method === 'GET' && roleKeys(env).length === 0);
}

// ================================================================== C. /try/roles.json
{
  const env = makeEnv();
  const d = await draw(env);
  const c = 'hemy_try=1; ' + cookieOf(d).split(';')[0];
  for (let i = 0; i < 3; i++) { await startOf(env, ROOMS[i], c); tick(5); }
  env.KV.seed('role:Valueonly123', JSON.stringify({ at: new Date().toISOString(), sid: 'Valueonly123', room: '102', card: 'none', draw: null, dev: { os: 'other', chrome: null } }), Date.now() + 1000_000, null);
  const no = await call(env, '/try/roles.json');
  const wrong = await call(env, '/try/roles.json?t=' + 'x'.repeat(BOARD.length));
  check('/try/roles.json without or with a wrong board key: 404, like the board', no.status === 404 && no.text === '<p>Not found.</p>' && wrong.status === 404);
  const yes = await call(env, '/try/roles.json?t=' + BOARD);
  const rows = yes.json || [];
  check('/try/roles.json with the board key: every label, newest first (also one stored without metadata)', yes.status === 200 && rows.length === 4 && rows.every((x, i) => i === 0 || rows[i - 1].at >= x.at) && rows[0].sid8 === 'Valueonl', rows.map((x) => x.card).join(','));
  // review-safety, medium: the list must not hand out the ids of running sessions (enough to cancel or answer them)
  const sids = roleKeys(env).map((k) => k.slice('role:'.length));
  check('/try/roles.json shows only the first 8 characters of each session id (sid8), never a whole id',
    rows.every((x) => !('sid' in x) && /^[A-Za-z0-9_-]{8}$/.test(x.sid8) && Object.keys(x).join() === 'at,sid8,room,card,ago,draw,dev') && sids.length === 4 && sids.every((s) => !yes.text.includes(s) && rows.some((x) => x.sid8 === s.slice(0, 8))), rows.map((x) => x.sid8).join(','));
  const noBoard = makeEnv({ board: '' });
  const nb = await call(noBoard, '/try/roles.json?t=');
  check('/try/roles.json when no board key is configured: 404', nb.status === 404);
}

// ================================================================== C2. the day's KV limits (review-safety, blocker)
{
  const env = makeEnv();
  env.KV.fail.add('put');
  const logs = [], log0 = console.log;
  console.log = (...a) => logs.push(a.join(' '));
  let fb, threw = null;
  try {
    fb = await call(env, '/try/feedback', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ who: 'Somebody', task: '1', lang: 'en', result: 'Other', text: 'words of a tester' }) });
  } catch (e) { threw = e; } finally { console.log = log0; }
  check('KV writes used up: /try/feedback answers 503 { ok: false, error: "storage_full" } instead of crashing (500)', !threw && fb.status === 503 && fb.json.ok === false && fb.json.error === 'storage_full', threw ? String(threw) : fb.text);
  check('KV writes used up: the log line names the failure only (no name, no words of the note)', logs.length === 1 && /^feedback not stored: /.test(logs[0]) && !/Somebody|words of a tester/.test(logs.join('\n')), logs.join(' | '));
  const env2 = makeEnv();
  env2.KV.fail.add('list');
  const res = {};
  for (const p of ['/try/board', '/try/board.json', '/try/roles.json']) {
    try { res[p] = await call(env2, p + '?t=' + BOARD); } catch (e) { res[p] = { status: 'threw ' + e.message }; }
  }
  check('KV lists used up: /try/board, /try/board.json and /try/roles.json answer 503 instead of crashing (500)',
    res['/try/board'].status === 503 && /cannot be read right now/.test(res['/try/board'].text) && res['/try/board.json'].status === 503 && res['/try/board.json'].json.error === 'kv_unavailable' && res['/try/roles.json'].status === 503 && res['/try/roles.json'].json.error === 'kv_unavailable', Object.entries(res).map(([k, v]) => k + ' ' + v.status).join(', '));
  const nt = await call(env2, '/try/roles.json');
  check('KV lists used up: without the board key still 404 (the guard comes first)', nt.status === 404 && nt.text === '<p>Not found.</p>');
  // a draw from anywhere but the start page's script: at random as before, no list, no write
  const env3 = makeEnv();
  const seen = new Set();
  let cheap = true, cookies = true;
  for (const site of [null, 'none', 'cross-site', 'same-site', 'SAME-ORIGINx']) {
    for (let i = 0; i < 12; i++) {
      env3.KV.resetOps();
      const h = site === null ? {} : { 'sec-fetch-site': site };
      const r = await call(env3, '/try/cards', { headers: h });
      seen.add(r.json.guest.room);
      if (!(env3.KV.ops.get === 1 && env3.KV.ops.list === 0 && env3.KV.ops.put === 0 && r.waits === 0 && r.json.guest.room !== r.json.stranger.room)) cheap = false;
      if (!COOKIE_RE.test(cookieOf(r))) cookies = false;
    }
  }
  check('a draw not made by the start page (no Sec-Fetch-Site: same-origin: typed address, curl, crawler): 1 read, 0 lists, 0 writes', cheap && env3.KV.keys('lease:').length === 0);
  check('such a draw is still at random over all rooms, with two different rooms and the cookie', seen.size >= 10 && cookies, `${seen.size} guest rooms in 60 draws`);
  const env4 = makeEnv();
  env4.KV.resetOps();
  await draw(env4);
  check('the start page\'s own draw (Sec-Fetch-Site: same-origin) still leases: 1 list, 2 writes', env4.KV.ops.list === 1 && env4.KV.ops.put === 2 && env4.KV.keys('lease:').length === 2);
}

// ================================================================== C3. labels from earlier draws (review-truth, high)
{
  // "Give me other cards", then the OLD guest room: still the guest card, from the draw before (ago 1)
  const env = makeEnv();
  const b = browser(env);
  const d1 = await b.draw(); tick(20);
  const d2 = await b.draw(); tick(20);
  const r = await b.start(d1.g);
  const ck = b.jar.get('hemy_cards');
  check('cookie keeps the last draws, newest first: g<g2>.s<s2>.<id>_g<g1>.s<s1>.<id>', new RegExp(`^g${d2.g}\\.s${d2.s}\\.[0-9a-z]{10}_g${d1.g}\\.s${d1.s}\\.[0-9a-z]{10}$`).test(ck), ck.replace(/[0-9a-z]{10}/g, '<id>'));
  const shared = d2.g === d1.g || d2.s === d1.g;
  check('"Give me other cards", then the old guest room -> card "guest", ago 1, draw = the earlier draw\'s id', shared || (r && r.card === 'guest' && r.ago === 1 && r.draw === ck.split('_')[1].slice(-10)), JSON.stringify(r));
  const r2 = await b.start(d2.s);
  check('then the stranger card on screen -> card "stranger", ago 0', r2 && r2.card === 'stranger' && r2.ago === 0, JSON.stringify(r2));
  // a fourth draw pushes the first out: at most three draws, and the oldest is forgotten
  await b.draw(); tick(20); await b.draw(); tick(20);
  const parts = b.jar.get('hemy_cards').split('_');
  check('the cookie holds at most three draws (about 100 bytes); the first draw is gone after the fourth', parts.length === 3 && !parts.some((x) => x.endsWith(ck.split('_')[1].slice(-10))) && b.jar.get('hemy_cards').length <= 100);
}
{
  // two tabs: tab 1 shows d1, tab 2 (opened later to re-read a card) deals d2; the tester plays tab 1's guest card
  const env = makeEnv();
  const b = browser(env);
  const d1 = await b.draw(); tick(5);
  const d2 = await b.draw();
  const r = await b.start(d1.g);
  check('two tabs: the first tab\'s guest card -> card "guest" (not "none")', (d2.s === d1.g) || (r.card === 'guest' && r.ago === 1), JSON.stringify(r));
}
{
  // back at /try after more than 8 minutes: the old guest room may now be dealt as this browser's stranger card;
  // replaying the old guest card must never be called "stranger" (the false impostor of the review): "mixed"
  let falseStranger = 0, mixed = 0, runs = 0;
  for (let rep = 0; rep < 300; rep++) {
    const env = makeEnv();
    const b = browser(env);
    const d1 = await b.draw();
    tick(540);
    const d2 = await b.draw();
    if (d2.s !== d1.g) continue;
    runs++;
    const r = await b.start(d1.g);
    if (r.card === 'stranger') falseStranger++;
    if (r.card === 'mixed' && r.ago === 0) mixed++;
  }
  check('old guest room now dealt as this browser\'s stranger card: "mixed", never "stranger"', runs > 0 && falseStranger === 0 && mixed === runs, `${runs} such runs of 300: ${mixed} mixed, ${falseStranger} stranger`);
}
{
  // the cookie carries only the Worker's own values: earlier draws whose rooms are not on today's cards are dropped,
  // and a cookie with one part out of form (or more than three parts) counts as no cookie at all
  const env = makeEnv();
  const ok1 = 'g205.s404.abcdefghij', bad = 'g999.s404.abcdefghij';
  const r1 = await draw(env, { headers: { cookie: `hemy_cards=${ok1}_${bad}` } });
  const v1 = cookieOf(r1).split(';')[0].slice('hemy_cards='.length).split('_');
  check('a re-dealt cookie keeps earlier draws only with rooms of today\'s cards (room 999 dropped)', v1.length === 2 && v1[1] === ok1, v1.join(' _ '));
  const r2 = await draw(env, { headers: { cookie: `hemy_cards=${ok1}_g205.s404.abc<x>` } });
  const r3 = await draw(env, { headers: { cookie: `hemy_cards=${ok1}_${ok1}_${ok1}_${ok1}` } });
  check('a cookie with a part out of form or more than three parts: forgotten, the new cookie holds the new draw only', COOKIE_RE.test(cookieOf(r2)) && COOKIE_RE.test(cookieOf(r3)));
  const s1 = await startOf(env, '205', `hemy_try=1; hemy_cards=${ok1}_g205.s404.abc<x>`);
  const s2 = await startOf(env, '205', `hemy_try=1; hemy_cards=g404.s205.bbbbbbbbbb_${ok1}`);
  const l2 = lastRole(env);
  check('label from such a cookie: "none" with draw null; a valid two-draw cookie gives "mixed" when the room had both roles', s1.status === 200 && s2.status === 200 && JSON.parse(env.KV.m.get('role:' + s1.json.sid).v).card === 'none' && JSON.parse(env.KV.m.get('role:' + s1.json.sid).v).draw === null && l2.card === 'mixed' && l2.ago === 0 && l2.draw === 'bbbbbbbbbb');
}

// ================================================================== D. the old routes
{
  const env = makeEnv();
  const robots = await call(env, '/robots.txt');
  check('/robots.txt as before', robots.status === 200 && robots.text === 'User-agent: *\nDisallow: /\n');
  const page = await call(env, '/try');
  const iCards = page.text.indexOf('<div class="card" id="cards">'), iLine = page.text.indexOf(LINE), iBtn = page.text.indexOf('id="deal"');
  check('/try: 200, "Test version is up", Open Hemy enabled', page.status === 200 && page.text.includes('Test version is up') && /<button >Open Hemy<\/button>/.test(page.text));
  check('/try: the one new line, once, under the cards and above "Give me other cards"', page.text.split(LINE).length === 2 && iCards < iLine && iLine < iBtn);
  env.ORIGIN.down = true;
  const pd = await call(env, '/try');
  check('/try with the copy down: "being set up", Open Hemy disabled', pd.text.includes('Test version is being set up') && pd.text.includes('<button disabled>Open Hemy</button>'));
  const hd = await call(env, '/try/health');
  env.ORIGIN.down = false;
  const hu = await call(env, '/try/health');
  check('/try/health: origin_up true and false', hu.text === '{"origin_up":true}' && hd.text === '{"origin_up":false}');
  const enter = await call(env, '/try/enter', { method: 'POST' });
  check('/try/enter: 303 to / with the entry cookie', enter.status === 303 && enter.headers.get('location') === '/' && enter.headers.get('set-cookie') === 'hemy_try=1; Path=/; Max-Age=172800; Secure; SameSite=Lax');
  const fb = await call(env, '/try/feedback', { method: 'POST', headers: { 'content-type': 'application/json', 'user-agent': UA_ANDROID }, body: JSON.stringify({ who: 'Tester', task: '1. Be the guest', lang: 'en', result: 'Other', text: 'an invented test note' }) });
  const fbGet = await call(env, '/try/feedback');
  const fbBad = await call(env, '/try/feedback', { method: 'POST', body: 'not json' });
  const fbEmpty = await call(env, '/try/feedback', { method: 'POST', body: '{"text":"   "}' });
  check('/try/feedback: POST stores a note (fb: key); GET 405; not JSON 400; empty 400', fb.text === '{"ok":true}' && env.KV.keys('fb:').length === 1 && fbGet.status === 405 && fbGet.json.error === 'post_only' && fbBad.status === 400 && fbEmpty.json.error === 'empty');
  const b0 = await call(env, '/try/board');
  const b1 = await call(env, '/try/board?t=' + BOARD);
  const b2 = await call(env, '/try/board.json?t=' + BOARD);
  check('/try/board: 404 without the key; with it the page and the JSON show the note', b0.status === 404 && b1.status === 200 && b1.text.includes('an invented test note') && b1.text.includes('Hemy test notes (1)') && Array.isArray(b2.json) && b2.json.length === 1);
  const nf = await call(env, '/try/nothing-here');
  check('/try/<anything else>: 404', nf.status === 404 && nf.text === '<p>Not found.</p>');
  const pg = await call(env, '/', { headers: { accept: 'text/html,application/xhtml+xml' } });
  const api = await call(env, '/api/hotel');
  check('without the entry cookie: a page goes to /try (302), an API call gets 403', pg.status === 302 && pg.headers.get('location') === HOST + '/try' && api.status === 403 && api.json.error === 'open_the_start_page_first');
  const n0 = env.ORIGIN.seen.length;
  const pp = await call(env, '/api/x', { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{"a":1}' });
  check('a POST without the entry cookie: 403, nothing reaches the copy', pp.status === 403 && env.ORIGIN.seen.length === n0);
  const fg = await call(env, '/api/x?y=2', { headers: IN });
  check('a forwarded GET with the entry cookie: echoed by the copy, x-forwarded-host set', fg.status === 200 && fg.json.method === 'GET' && fg.json.path === '/api/x?y=2' && fg.json.xfh === 'hemy.vexeralabs.com' && fg.headers.get('x-copy') === 'echo');
  const fpBody = '{"text":"Zürich «é» 🔑","n":1}';
  const fp = await call(env, '/api/assistant/ask', { method: 'POST', headers: { ...IN, 'content-type': 'application/json', origin: HOST }, body: fpBody });
  const seen = env.ORIGIN.seen[env.ORIGIN.seen.length - 1];
  check('a forwarded POST with the entry cookie: body unchanged, our origin translated to the copy\'s', fp.status === 200 && fp.json.body === fpBody && same(seen.body, enc(fpBody)) && fp.json.origin === ORIGIN);
  const fo = await call(env, '/api/x', { method: 'POST', headers: { ...IN, 'content-type': 'application/json', origin: 'https://evil.example' }, body: '{}' });
  check('a forwarded POST from another origin keeps that origin (the copy refuses it)', fo.json.origin === 'https://evil.example');
  const rd = await call(env, '/redirect-me', { headers: IN });
  check('a redirect of the copy points back to this Worker', rd.status === 307 && rd.headers.get('location') === HOST + '/api/elsewhere?a=1');
  const down = makeEnv();
  down.ORIGIN.down = true;
  const dn = await call(down, '/api/x', { headers: IN });
  check('copy unreachable: the down page (503)', dn.status === 503 && dn.text.includes('Hemy is not reachable right now'));
  check('no other cookie is set by the Worker than hemy_try (entry) and hemy_cards (draw)', !fg.headers.get('set-cookie') && !fp.headers.get('set-cookie') && !page.headers.get('set-cookie') && !b1.headers.get('set-cookie'));
}

// ================================================================== E. the same requests to the older worker (BEFORE=...)
if (before) {
  const reqs = [
    ['/robots.txt'], ['/try'], ['/try', {}, 'down'], ['/try/enter', { method: 'POST' }], ['/try/health'], ['/try/health', {}, 'down'],
    ['/try/feedback'], ['/try/feedback', { method: 'POST', body: 'nope' }], ['/try/feedback', { method: 'POST', body: '{"text":""}' }],
    ['/try/feedback', { method: 'POST', body: '{"text":"x"}' }], ['/try/board'], ['/try/board?t=' + BOARD], ['/try/board.json?t=' + BOARD],
    ['/try/roles.json'], ['/try/nothing'], ['/', { headers: { accept: 'text/html' } }], ['/api/x'],
    ['/api/x?q=1', { headers: IN }], ['/api/x', { method: 'POST', headers: { ...IN, 'content-type': 'application/json', origin: HOST }, body: '{"a":"é"}' }],
    ['/api/lostkey/start', { method: 'POST', headers: { ...IN, 'content-type': 'application/json', origin: HOST }, body: '{"room":"205","lang":"de"}' }],
    ['/api/lostkey/start', { method: 'POST', headers: { ...IN, 'content-type': 'application/json' }, body: '{"room":"abc","lang":"de"}' }],
    ['/redirect-me', { headers: IN }], ['/api/x', { headers: IN }, 'down'],
  ];
  let all = true;
  const diffs = [];
  for (const [path, opt = {}, mode] of reqs) {
    const mk = () => {
      const e = makeEnv();
      e.KV.seed('fb:2026-12-05T08:00:00.000Z:aaaaaa', JSON.stringify({ at: '2026-12-05T08:00:00.000Z', who: 'T', task: 'x', lang: 'en', result: 'Other', text: 'invented', device: 'x' }));
      if (mode === 'down') e.ORIGIN.down = true;
      return e;
    };
    const o = await call(mk(), path, { ...opt, w: before });
    const n = await call(mk(), path, { ...opt });
    const hs = (h) => JSON.stringify([...h.entries()].sort());
    let nb = n.text;
    if (path === '/try') nb = nb.replace(LINE + '\n', '');
    if (!(o.status === n.status && hs(o.headers) === hs(n.headers) && nb === o.text)) { all = false; diffs.push(path + (mode ? ' (' + mode + ')' : '')); }
  }
  check(`the older worker and this one answer ${reqs.length} old requests alike (status, headers, bytes; /try differs only by the new line)`, all, diffs.join(', '));
} else {
  console.log('info  BEFORE not set: the comparison with the older worker is skipped');
}

console.log(`\n${total - failed} of ${total} checks passed${failed ? `, ${failed} FAILED` : ''}`);
process.exit(failed ? 1 : 0);
