// Hemy shared client: fetch JSON + live events. ES2020, Chrome 106-safe, no dependencies. Extend, do not break.
export async function api(path, body, opts = {}) {
  const init = { method: body === undefined ? 'GET' : 'POST', headers: {} };
  if (body !== undefined) { init.headers['Content-Type'] = 'application/json'; init.body = JSON.stringify(body); }
  const ctrl = new AbortController();
  const t = setTimeout(() => ctrl.abort(), opts.timeoutMs || 15000);
  init.signal = ctrl.signal;
  try {
    const r = await fetch(path, init);
    const data = await r.json().catch(() => ({}));
    if (!r.ok) {
      if (r.status === 401 && data.error === 'staff_only') staffLoginNeeded();
      const e = new Error(data.message || ('HTTP ' + r.status)); e.status = r.status; e.data = data; throw e;
    }
    return data;
  } finally { clearTimeout(t); }
}

// The desk, staff and audience pages need the staff token (docs/HARDENING.md). When the server refuses this
// browser (cookie expired, token changed), say so and offer the login: a reload
// shows the server's login form and comes back to this page.
const STAFF_PAGE = /^\/(desk|staff|audience)\/?$/.test(location.pathname);
function staffLoginNeeded() {
  if (!STAFF_PAGE || document.getElementById('staff-login-bar')) return;
  const bar = document.createElement('div');
  bar.id = 'staff-login-bar'; bar.setAttribute('role', 'alert');
  bar.style.cssText = 'position:fixed;left:0;right:0;top:0;z-index:10000;display:flex;align-items:center;justify-content:space-between;gap:16px;padding:12px 20px;background:#111;color:#fff;font:600 18px/1.3 sans-serif;';
  const text = document.createElement('span');
  text.textContent = 'Staff login needed. This page is not connected to Hemy until you log in.';
  const btn = document.createElement('button');
  btn.type = 'button'; btn.textContent = 'Log in';
  btn.style.cssText = 'font:inherit;padding:8px 18px;border-radius:8px;border:0;background:#fff;color:#111;cursor:pointer;';
  btn.addEventListener('click', () => location.reload());
  bar.appendChild(text); bar.appendChild(btn);
  document.body.appendChild(bar);
}

// stream({question(d){...}, decision(d){...}}) -> close(). Reconnects by itself (EventSource does).
export function stream(handlers) {
  const es = new EventSource('/api/stream');
  // a staff page whose login is gone still gets a stream, but only the public part of it: ask a staff route on
  // every (re)connect, so that the login bar appears instead of a page that silently shows nothing
  if (STAFF_PAGE) es.addEventListener('open', () => { api('/api/desk/sessions').catch(() => {}); });
  for (const name of Object.keys(handlers)) {
    es.addEventListener(name, (ev) => { try { handlers[name](JSON.parse(ev.data)); } catch (err) { console.error(name, err); } });
  }
  return () => es.close();
}

// Shows a small REPLAY badge when the server runs without a model.
export async function replayBadge() {
  try {
    const h = await api('/api/health');
    if (h.mode === 'replay' && !document.getElementById('replay-badge')) {
      const b = document.createElement('div');
      b.id = 'replay-badge'; b.textContent = 'REPLAY';
      b.style.cssText = 'position:fixed;right:12px;bottom:12px;z-index:9999;padding:4px 10px;border-radius:999px;background:#111;color:#fff;font:600 13px/1.4 sans-serif;letter-spacing:.04em;opacity:.8';
      document.body.appendChild(b);
    }
    return h;
  } catch (e) { return null; }
}
