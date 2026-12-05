// Optional sound for the kiosk: off by default, on with ?sound=1. Web Audio tones only (no files, no speech).
// The AudioContext starts on the first tap (browsers allow sound only after a gesture).
const ON = new URLSearchParams(location.search).get('sound') === '1';
let ctx = null;

function audio() {
  if (!ON) return null;
  if (!ctx) {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return null;
    try { ctx = new AC(); } catch (e) { return null; }
  }
  if (ctx.state === 'suspended') ctx.resume().catch(() => {});
  return ctx;
}
function tone(freq, at, dur, vol, type) {
  const c = audio();
  if (!c) return;
  const t = c.currentTime + (at || 0);
  const o = c.createOscillator();
  const g = c.createGain();
  o.type = type || 'sine';
  o.frequency.value = freq;
  g.gain.setValueAtTime(0.0001, t);
  g.gain.exponentialRampToValueAtTime(vol || 0.06, t + 0.012);
  g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  o.connect(g);
  g.connect(c.destination);
  o.start(t);
  o.stop(t + dur + 0.05);
}

export const sound = {
  enabled: ON,
  tap() { tone(1046.5, 0, 0.05, 0.025, 'triangle'); },              // a light tick on every press
  stamp() { tone(196, 0, 0.08, 0.05, 'square'); },                   // a numeral stamped into the card
  mint() { tone(659.25, 0, 0.45, 0.05); tone(987.77, 0.11, 0.7, 0.045); },   // the card is ready
  soft() { tone(392, 0, 0.7, 0.04); tone(329.63, 0.16, 0.9, 0.035); },        // the calm hand-over
};
