// Shared helpers of every video page. The recorder (tools/shoot.mjs) calls these through page.evaluate.
(function () {
  const $ = (id) => document.getElementById(id);
  let capTimer = null;
  const V = {
    t0: null,
    // caption(text): show at once; caption('') hides. Text may hold <em>.
    caption(text) {
      const el = $('caption');
      if (!el) return;
      if (!text) { el.classList.remove('on'); return; }
      const swap = () => { el.innerHTML = text; el.classList.add('on'); };
      if (el.classList.contains('on')) { el.classList.remove('on'); clearTimeout(capTimer); capTimer = setTimeout(swap, 260); } else swap();
    },
    // timeline: [{at: seconds from start, text}] ; text '' hides
    timeline(list) {
      V.t0 = performance.now();
      for (const c of list || []) setTimeout(() => V.caption(c.text), Math.max(0, c.at * 1000));
    },
    tap(x, y) {
      const d = document.createElement('div');
      d.className = 'tap'; d.style.left = x + 'px'; d.style.top = y + 'px';
      $('taps').appendChild(d);
      setTimeout(() => d.remove(), 1000);
    },
    speech(text, x, y, who) {
      let s = document.querySelector('.speech');
      if (!s) { s = document.createElement('div'); s.className = 'speech'; document.body.appendChild(s); }
      if (!text) { s.classList.remove('on'); return; }
      s.innerHTML = '<small>' + (who || 'She says') + '</small>' + text;
      s.style.left = x + 'px'; s.style.top = y + 'px';
      requestAnimationFrame(() => s.classList.add('on'));
    },
    side(url, label) {
      const side = $('side');
      if (!url) { side.classList.remove('on'); return; }
      $('sideLabel').innerHTML = label || '';
      const f = $('sideFrame');
      if (f.getAttribute('src') !== url) f.setAttribute('src', url);
      side.classList.add('on');
    },
    badge(text) { const b = $('badge'); if (b) b.textContent = text || ''; },
    // the Apertus mark: shown when the server reports that Apertus did a job (live mode only), for ms
    apertus(text, ms) {
      let m = $('apertus');
      if (!m) { m = document.createElement('div'); m.id = 'apertus'; m.className = 'apertus'; document.body.appendChild(m); }
      m.innerHTML = '<i></i><b>Apertus</b> ' + text;
      m.classList.add('on');
      clearTimeout(V._apT);
      V._apT = setTimeout(() => m.classList.remove('on'), ms || 2600);
    },
  };
  window.V = V;
})();
