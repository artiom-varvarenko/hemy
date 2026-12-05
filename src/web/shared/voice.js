// Hemy voice client (docs/voice/VOICE.md section 6.1, binding). Voice role.
// Plain ES module, ES2020, Chrome/WebView 106, no dependencies, no CDN, no build step.
//
//   import { createVoice } from '/static/shared/voice.js';
//   const voice = createVoice({
//     base: '/api/voice',                 // the proxy on the main server (or the voice service itself in dev)
//     uiLang: () => st.lang,              // 'en' | 'de' | 'fr' | 'it': the language on screen now
//     uiSource: () => st.langSource,      // 'default' | 'tap' | 'auto' (VOICE.md 4.3)
//     maxMs: 10000, silenceMs: 800,
//   });
//   voice.supported                       // false without a secure context, getUserMedia or AudioContext
//   voice.reason                          // null | 'insecure_context' | 'no_mic' | 'no_audio' (why not supported)
//   voice.on('level', ({ level, speaking, db }) => ...)   // level 0..1, about 30 per second while listening
//   voice.on('listening', ({ on, why }) => ...)           // on:false with why 'silence' | 'max' | 'stop' | 'cancel' | 'error'
//   voice.on('result', (res) => ...)                      // the /listen JSON of VOICE.md 5.2
//   voice.on('error', ({ code, message, status }) => ...)
//     codes: insecure_context, no_mic, permission_denied, voice_offline, busy, too_long, bad_audio, network,
//            playback, plus tts_offline (/tts down), cross_origin and bad_field (both mean a wiring bug), and
//            interrupted (5 Dec: the microphone track ended in the middle of a turn, e.g. another app took it)
//   voice.on('state', ({ state }) => ...)                 // extra: 'idle' | 'opening' | 'listening' | 'sending' | 'speaking'
//   voice.on('speaking', ({ on, lang }) => ...)           // extra: Hemy's audio starts / ends
//   await voice.start()       // only from a tap: opens the mic for one turn (stops playback first)
//   await voice.start({ silenceMs, maxMs })   // 5 Dec: the same, with this turn's own end-of-turn quiet and
//                             // longest turn (Ask Hemy: 1600 and 30000); without them the values of createVoice()
//   await voice.start({ silenceMs: 1600, maxMs: 30000, decode: 'heard' })   // Ask Hemy: the transcript in the
//                             // language the guest spoke (when the service is sure), not the screen's
//   import { heardLang } from '/static/shared/voice.js'; heardLang(result)  // 'en' | 'ru' | ... | null: Ask's heard_lang
//   voice.hold(true)          // push-to-talk: while held, silence does not end the turn; voice.stop() on release
//   voice.stop()              // ends the turn now and sends it
//   voice.cancel()            // ends the turn without sending
//   await voice.speak(text, lang)   // /tts and playback; the mic stays closed; resolves true when the audio has
//                                   // ended, false if it was stopped, failed or could not start (an 'error' event
//                                   // says why). Never throws. lang: a language code (missing: en); when the
//                                   // service has no voice for it (422 no_voice) it resolves false without a sound
//                                   // and without an 'error' event (5 Dec: the service, not the page, knows the voices)
//   voice.stopSpeaking()      // stops the sound at once (and the /tts request still on its way)
//   voice.unlock()            // call from any tap before the first speak(): browsers play sound only after a gesture
//   await voice.reply(text, lang, context)   // extra: POST /reply (VOICE.md 5.3) with this session's id
//   await voice.health()                     // extra: GET /health (VOICE.md 5.5); never throws
//   voice.end()               // the guest session is over: POST /end, release everything; next start() gets a new id
//
// Since 5 Dec (Saturday test): one sound at a time on the whole page (speak() on one voice object stops the
// others; start() on any object stops all speech, and speak() does not start while another object listens);
// a hidden tab cancels the turn being recorded ('listening' {on: false, why: 'cancel', hidden: true}) and stops the
// sound; after every failed turn the object is ready for the next start() (no open track, no stuck 'sending': the
// upload's timeout also covers reading the answer); end() closes the object's audio contexts (a later start() or
// unlock() makes new ones).
//
// Privacy (VOICE.md section 7): the microphone is opened per turn and every track is stopped when the turn ends
// ("I only listen while the ring is lit"). Audio lives in memory only for the turn and is dropped after the upload.
// Never used here: speechSynthesis, SpeechRecognition / webkitSpeechRecognition, MediaRecorder, storage, any CDN.
// On the robot the page must be a secure context: http://localhost:8000 through `adb reverse tcp:8000 tcp:8000`.

const RATE = 16000;                 // what the server takes: WAV PCM16 mono 16 kHz (VOICE.md 5.2)
const FRAME = 320;                  // 20 ms at 16 kHz: one level / end-pointing frame
const FLOOR_FRAMES = 10;            // the noise floor is the median of the first 200 ms
const FLOOR_MIN = -70;              // dBFS. Digital silence must not make every breath "speech"
const FLOOR_MAX = -40;              // dBFS. A guest who speaks at once must not lift the floor above speech
const SPEECH_DB = 10;               // speech starts at the floor + 10 dB ...
const SPEECH_FRAMES = 8;            // ... held for 150 ms (8 frames of 20 ms)
const QUIET_DB = 6;                 // after speech, frames below the floor + 6 dB count as quiet
const PEAK_DROP_DB = 30;            // ... and so do frames 30 dB under the turn's speech peak (AGC lifts the room)
const LEVEL_EVERY_MS = 33;          // about 30 level events per second
const MAX_TURN_MS = 30000;          // the service takes at most 30 s per turn (5 Dec; was 12 s)
const LISTEN_TIMEOUT_MS = 30000;    // the router gives up after 25 s with 503 voice_offline; plus 1 s per second
                                    // of audio above 12 s, for the upload of a long turn on a slow phone link
const REPLY_TIMEOUT_MS = 16000;     // router 15 s
const TTS_TIMEOUT_MS = 12000;       // router 10 s
const SMALL_TIMEOUT_MS = 3000;      // health and end: router 2 s
const TTS_MAX_CHARS = 380;          // /tts takes at most 400 characters: longer replies are spoken in parts
const UI_LANGS = ['en', 'de', 'fr', 'it'];
const UI_SOURCES = ['default', 'tap', 'auto'];
const CONSTRAINTS = { channelCount: 1, echoCancellation: true, autoGainControl: true, noiseSuppression: false };

// The capture worklet, loaded from a Blob URL so that voice.js stays one file. It only copies the input into
// chunks of about 20 ms and posts them (transferred, not copied) to the page.
const WORKLET_SRC = `
class HemyCapture extends AudioWorkletProcessor {
  constructor(options) {
    super();
    const o = (options && options.processorOptions) || {};
    this.size = Math.max(128, o.chunk | 0);
    this.buf = new Float32Array(this.size);
    this.n = 0;
    this.on = true;
    this.port.onmessage = (e) => { if (e.data === 'stop') this.on = false; };
  }
  process(inputs) {
    if (!this.on) return false;
    const ch = inputs[0] && inputs[0][0];
    if (ch) {
      let i = 0;
      while (i < ch.length) {
        const k = Math.min(ch.length - i, this.size - this.n);
        this.buf.set(ch.subarray(i, i + k), this.n);
        this.n += k; i += k;
        if (this.n === this.size) {
          this.port.postMessage(this.buf, [this.buf.buffer]);
          this.buf = new Float32Array(this.size);
          this.n = 0;
        }
      }
    }
    return true;
  }
}
registerProcessor('hemy-capture', HemyCapture);
`;

const MESSAGES = {
  insecure_context: 'The microphone works only on a secure page. Open Hemy at http://localhost:8000 (on the robot: adb reverse tcp:8000 tcp:8000) or over https.',
  no_mic: 'No microphone is available.',
  no_audio: 'This browser has no Web Audio.',
  permission_denied: 'The microphone is not allowed for this page.',
  voice_offline: 'The voice service is not running.',
  busy: 'Another turn is being processed. One person at a time, please.',
  too_long: 'The turn was too long.',
  bad_audio: 'The audio could not be read.',
  bad_field: 'The request had a bad field.',
  cross_origin: 'The voice service refused this page (origin).',
  network: 'No connection to the voice service.',
  playback: 'The reply could not be played.',
  tts_offline: 'Hemy\'s voice (text-to-speech) is not running.',
  interrupted: 'The microphone stopped in the middle of the turn.',
};

// Every voice object of the page (5 Dec): one sound at a time, and the guest's own turn wins over Hemy's voice.
const LIVE = new Set();

const clamp = (v, lo, hi) => (v < lo ? lo : v > hi ? hi : v);
const nowMs = () => (typeof performance !== 'undefined' && performance.now ? performance.now() : Date.now());

function median(a) {
  const s = a.slice().sort((x, y) => x - y);
  const m = s.length >> 1;
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
}

// 16 random bytes, base64url: 22 characters of [A-Za-z0-9_-] (the server wants 16 to 64 of them)
function newSessionId() {
  const b = new Uint8Array(16);
  crypto.getRandomValues(b);
  let s = '';
  for (let i = 0; i < b.length; i++) s += String.fromCharCode(b[i]);
  return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

// Linear resampler to 16 kHz, used only when the browser will not run the capture context at 16 kHz.
function makeResampler(inRate) {
  const step = inRate / RATE;
  let t = 0;        // read position in the current chunk; -1 means the last sample of the previous chunk
  let prev = 0;
  return (x) => {
    const n = x.length;
    if (!n) return x;
    const out = new Float32Array(Math.max(0, Math.ceil((n - 1 - t) / step)) + 1);
    let k = 0;
    while (t < n - 1 && k < out.length) {
      const i = Math.floor(t);
      const f = t - i;
      const a = i < 0 ? prev : x[i];
      const b = x[i + 1];
      out[k++] = a + (b - a) * f;
      t += step;
    }
    t -= n;
    prev = x[n - 1];
    return out.subarray(0, k);
  };
}

// WAV: a 44-byte RIFF header plus Int16 little-endian samples, mono, 16 kHz.
export function encodeWav(samples, rate = RATE) {
  const n = samples.length;
  const buf = new ArrayBuffer(44 + n * 2);
  const v = new DataView(buf);
  const str = (o, s) => { for (let i = 0; i < s.length; i++) v.setUint8(o + i, s.charCodeAt(i)); };
  str(0, 'RIFF'); v.setUint32(4, 36 + n * 2, true); str(8, 'WAVE');
  str(12, 'fmt '); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
  v.setUint32(24, rate, true); v.setUint32(28, rate * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true);
  str(36, 'data'); v.setUint32(40, n * 2, true);
  let o = 44;
  for (let i = 0; i < n; i++, o += 2) {
    const s = clamp(samples[i], -1, 1);
    v.setInt16(o, s < 0 ? Math.round(s * 0x8000) : Math.round(s * 0x7fff), true);
  }
  return buf;
}

// Split a reply into parts of at most `max` characters, at sentence ends where possible.
export function splitForSpeech(text, max = TTS_MAX_CHARS) {
  const t = String(text || '').replace(/\s+/g, ' ').trim();
  if (t.length <= max) return t ? [t] : [];
  const parts = [];
  let rest = t;
  while (rest.length > max) {
    const win = rest.slice(0, max + 1);
    let cut = -1;
    const re = /[.!?…;:。！？](?=\s)|[,，](?=\s)/g;
    let m;
    let lastSentence = -1;
    let lastComma = -1;
    while ((m = re.exec(win))) {
      if (/[,，]/.test(m[0])) lastComma = m.index + 1; else lastSentence = m.index + 1;
    }
    cut = lastSentence > max * 0.4 ? lastSentence : lastComma > max * 0.4 ? lastComma : win.lastIndexOf(' ');
    if (cut <= 0) cut = max;
    parts.push(rest.slice(0, cut).trim());
    rest = rest.slice(cut).trim();
  }
  if (rest) parts.push(rest);
  return parts;
}

// The language a /listen answer heard, for Ask Hemy's heard_lang (contract of 5 Dec): two letters, or null when the
// service was not sure (the server then reads the language from the text). With start({decode: 'heard'}) the
// service says it itself (transcript_lang: the language the transcript is written in); otherwise the acoustic label
// counts only at p >= 0.9 with 2 s of speech (the service's own rule for acting on a language).
export function heardLang(res) {
  if (!res || typeof res !== 'object') return null;
  const ok = (x) => (typeof x === 'string' && /^[a-z]{2}$/.test(x) ? x : null);
  if (Object.prototype.hasOwnProperty.call(res, 'transcript_lang')) return res.transcript ? ok(res.transcript_lang) : null;
  if (!res.transcript) return null;
  return Number(res.confidence) >= 0.9 && Number(res.speech_ms) >= 2000 ? ok(res.lang) : null;
}

function errorCodeOf(status, data) {
  const e = data && typeof data.error === 'string' ? data.error : '';
  if (status === 429) return 'busy';
  if (status === 413) return 'too_long';
  if (status === 403) return 'cross_origin';
  if (status === 415) return 'bad_audio';
  if (status === 400) return e === 'bad_field' ? 'bad_field' : 'bad_audio';
  if (e === 'tts_offline') return 'tts_offline';
  if (status >= 500) return 'voice_offline';   // voice_offline | voice_loading | low_memory, or the router's own 503
  return 'network';
}

function gumCode(e) {
  const n = (e && e.name) || '';
  if (n === 'NotAllowedError' || n === 'PermissionDeniedError' || n === 'SecurityError') return 'permission_denied';
  return 'no_mic';   // NotFoundError, NotReadableError, OverconstrainedError, AbortError, TypeError
}

// The timeout covers the whole exchange, the answer's body included (5 Dec: a body that stalled after its headers
// used to leave the object in 'sending' for ever). read: undefined (the Response, body unread), 'json' or 'buf'
// (then { r, data } with the body read; a body that is not JSON gives data {}).
async function fetchWithTimeout(url, init, ms, read) {
  const ctrl = new AbortController();
  const outer = init && init.signal;
  if (outer) {
    if (outer.aborted) ctrl.abort();
    else outer.addEventListener('abort', () => ctrl.abort(), { once: true });
  }
  const t = setTimeout(() => ctrl.abort(), ms);
  try {
    const r = await fetch(url, Object.assign({}, init, { signal: ctrl.signal, cache: 'no-store', credentials: 'same-origin' }));
    if (!read) return r;
    let data;
    if (read === 'buf' && r.ok) data = await r.arrayBuffer();
    else {
      const txt = await r.text();
      try { data = txt ? JSON.parse(txt) : {}; } catch (e) { data = {}; }
      if (!data || typeof data !== 'object') data = {};
    }
    return { r, data };
  } finally { clearTimeout(t); }
}

export function createVoice(opts = {}) {
  // Same-origin paths only: one leading slash, no '//host', no scheme, no '..'. Anything else falls back to
  // '/api/voice', so audio can never be posted to another host (privacy, VOICE.md 7).
  const rawBase = String(opts.base || '/api/voice').replace(/\/+$/, '');
  const base = /^\/(?!\/)[A-Za-z0-9_\/-]*$/.test(rawBase) && !/(^|\/)\.\.(\/|$)/.test(rawBase) ? rawBase : '/api/voice';
  const maxMs = clamp(Number(opts.maxMs) || 10000, 1000, MAX_TURN_MS);   // the server takes at most 30 s
  const silenceMs = clamp(Number(opts.silenceMs) || 800, 200, 5000);
  const noSpeechMs = opts.noSpeechMs === 0 ? 0 : clamp(Number(opts.noSpeechMs) || 6000, 1000, 12000);
  const AC = typeof window !== 'undefined' ? (window.AudioContext || window.webkitAudioContext) : null;
  const secure = typeof window !== 'undefined' && window.isSecureContext !== false;
  const hasGum = !!(typeof navigator !== 'undefined' && navigator.mediaDevices && navigator.mediaDevices.getUserMedia);
  const reason = !secure ? 'insecure_context' : !hasGum ? 'no_mic' : !AC ? 'no_audio' : null;
  const useWorklet = !opts.forceScriptProcessor && typeof AudioWorkletNode === 'function';

  const handlers = {};
  let state = 'idle';
  let sid = null;
  let cur = null;           // the turn being captured
  let turnSeq = 0;          // bumps on every start/cancel: a late getUserMedia answer of an old turn is dropped
  let sendSeq = 0;
  let inflight = null;      // AbortController of the /listen upload
  let cap = null;           // { ctx, worklet: Promise|null }
  let pctx = null;          // playback AudioContext at the device's own rate
  let speakSeq = 0;
  let player = null;        // { stop() } of the audio playing now
  let speakingOn = false;
  let ttsCtrl = null;       // AbortController of the /tts requests of the line being spoken
  let ended = false;
  let api = null;           // this object, as returned (for LIVE)

  const val = (v, allowed, dflt) => {
    let x = typeof v === 'function' ? v() : v;
    x = x == null ? '' : String(x);
    return allowed.indexOf(x) >= 0 ? x : dflt;
  };

  function emit(name, data) {
    const list = handlers[name];
    if (!list) return;
    list.slice().forEach((fn) => { try { fn(data); } catch (e) { console.error('voice ' + name + ' handler', e); } });
  }
  function emitError(code, message, status, detail) {
    emit('error', { code, message: message || MESSAGES[code] || code, status: status || 0, detail: detail || null });
  }
  function setState(s) {
    if (state === s) return;
    state = s;
    emit('state', { state: s });
  }

  // ---------------------------------------------------------------------------------------------- capture
  async function captureContext() {
    if (cap && cap.ctx.state === 'closed') cap = null;   // closed by end() or by the browser: make a new one
    if (!cap) {
      let ctx = null;
      try { ctx = new AC({ sampleRate: RATE, latencyHint: 'interactive' }); } catch (e) { ctx = null; }
      if (!ctx) ctx = new AC();   // the main thread then resamples to 16 kHz
      cap = { ctx, worklet: null, workletOk: false };
    }
    const ctx = cap.ctx;
    // 'interrupted' is Safari's state after a call or a lock screen: it resumes like 'suspended'
    if (ctx.state === 'suspended' || ctx.state === 'interrupted') { try { await ctx.resume(); } catch (e) { /* resumes on the next gesture */ } }
    return ctx;
  }
  async function resetCaptureContext(atDeviceRate) {
    const old = cap;
    cap = null;
    if (old) { try { await old.ctx.close(); } catch (e) { /* ignore */ } }
    cap = { ctx: atDeviceRate ? new AC() : new AC({ sampleRate: RATE }), worklet: null, workletOk: false };
    if (cap.ctx.state === 'suspended') { try { await cap.ctx.resume(); } catch (e) { /* ignore */ } }
    return cap.ctx;
  }
  // No turn records: the capture context need not run (it holds no track). myTurn: the turn that is giving up; a
  // newer turn that is opening (or one that records) keeps the context running.
  function quietCapture(myTurn) {
    if (cur) return;
    if (state === 'opening' && myTurn !== undefined && myTurn !== turnSeq) return;
    if (cap && cap.ctx && cap.ctx.state === 'running') cap.ctx.suspend().catch(() => {});
  }
  async function ensureWorklet(ctx) {
    if (!useWorklet || !ctx.audioWorklet) return false;
    if (!cap.worklet) {
      const url = URL.createObjectURL(new Blob([WORKLET_SRC], { type: 'application/javascript' }));
      cap.worklet = ctx.audioWorklet.addModule(url).then(() => { cap.workletOk = true; return true; }, () => false)
        .then((ok) => { URL.revokeObjectURL(url); return ok; });
    }
    return cap.worklet;
  }

  async function openGraph(t) {
    let ctx = await captureContext();
    let src;
    try {
      src = ctx.createMediaStreamSource(t.stream);
    } catch (e) {
      // some engines refuse a stream whose rate differs from the context: capture at the device rate, resample here
      ctx = await resetCaptureContext(true);
      src = ctx.createMediaStreamSource(t.stream);
    }
    const sink = ctx.createGain();
    sink.gain.value = 0;                 // the graph must reach the destination to be pulled; nothing is heard
    sink.connect(ctx.destination);
    const rate = ctx.sampleRate;
    let node = null;
    if (await ensureWorklet(ctx)) {
      try {
        node = new AudioWorkletNode(ctx, 'hemy-capture', {
          numberOfInputs: 1, numberOfOutputs: 1, outputChannelCount: [1], channelCount: 1,
          channelCountMode: 'explicit', channelInterpretation: 'speakers',
          processorOptions: { chunk: Math.max(128, Math.round(rate * 0.02)) },
        });
        node.port.onmessage = (ev) => { if (cur === t) onChunk(t, ev.data, rate); };
        t.kind = 'worklet';
      } catch (e) { node = null; }
    }
    if (!node) {
      node = ctx.createScriptProcessor(2048, 1, 1);
      node.onaudioprocess = (ev) => { if (cur === t) onChunk(t, new Float32Array(ev.inputBuffer.getChannelData(0)), rate); };
      t.kind = 'script';
    }
    src.connect(node);
    node.connect(sink);
    t.ctx = ctx; t.src = src; t.node = node; t.sink = sink; t.rate = rate;
    t.rs = Math.abs(rate - RATE) < 1 ? null : makeResampler(rate);
  }

  function teardown(t) {
    if (!t) return;
    try { if (t.node && t.node.port) { t.node.port.postMessage('stop'); t.node.port.onmessage = null; } } catch (e) { /* ignore */ }
    try { if (t.node && 'onaudioprocess' in t.node) t.node.onaudioprocess = null; } catch (e) { /* ignore */ }
    [t.src, t.node, t.sink].forEach((n) => { try { if (n) n.disconnect(); } catch (e) { /* ignore */ } });
    if (t.stream) t.stream.getTracks().forEach((tr) => { try { tr.onended = null; tr.stop(); } catch (e) { /* ignore */ } });
    clearTimeout(t.guard);
    t.src = t.node = t.sink = null;
    t.stream = null;
    quietCapture(t.my);
  }

  function onChunk(t, x, rate) {
    if (cur !== t || !x || !x.length) return;
    let y = t.rs ? t.rs(x) : x;
    const room = t.maxSamples - t.total;
    if (room <= 0) { finish('max'); return; }
    if (y.length > room) y = y.subarray(0, room);
    t.chunks.push(y);
    t.total += y.length;
    for (let i = 0; i < y.length; i++) {
      const v = y[i];
      t.acc += v * v;
      if (++t.accN === FRAME) {
        const ms = t.acc / FRAME;
        t.acc = 0; t.accN = 0;
        frame(t, ms);
        if (cur !== t) return;   // the frame ended the turn
      }
    }
    if (t.total >= t.maxSamples) finish('max');
  }

  // One 20 ms frame: level, noise floor, speech start, end of turn (VOICE.md 6.1 "End of turn").
  function frame(t, meanSquare) {
    const db = 10 * Math.log10(meanSquare + 1e-12);   // dBFS of the frame's RMS
    const level = clamp((db + 60) / 50, 0, 1);         // -60..-10 dBFS onto 0..1
    t.frames += 1;
    let speakingNow = false;
    if (t.frames <= FLOOR_FRAMES) {
      t.floorBuf.push(db);
      if (t.frames === FLOOR_FRAMES) t.floor = clamp(median(t.floorBuf), FLOOR_MIN, FLOOR_MAX);
    } else {
      if (db < t.floor) t.floor = Math.max(db, FLOOR_MIN);     // a quieter room lowers the floor
      if (!t.heard) {
        t.loudRun = db >= t.floor + SPEECH_DB ? t.loudRun + 1 : 0;
        if (t.loudRun >= SPEECH_FRAMES) { t.heard = true; t.peak = db; }
        speakingNow = t.loudRun > 0;
        if (!t.heard && !t.hold && t.noSpeechMs && t.frames * 20 >= t.noSpeechMs) { finish('silence'); return; }
      } else {
        if (db > t.peak) t.peak = db;
        const quiet = db < t.floor + QUIET_DB || db < t.peak - PEAK_DROP_DB;
        t.quietRun = quiet ? t.quietRun + 1 : 0;
        speakingNow = !quiet;
        if (!t.hold && t.quietRun * 20 >= t.silenceMs) { emitLevel(t, 0, false, db, true); finish('silence'); return; }
      }
    }
    emitLevel(t, level, speakingNow, db, false);
  }
  function emitLevel(t, level, speaking, db, force) {
    const n = nowMs();
    if (!force && n - t.lastLevel < LEVEL_EVERY_MS) return;
    t.lastLevel = n;
    emit('level', { level, speaking, db: Math.round(db * 10) / 10 });
  }

  function finish(why) {
    const t = cur;
    if (!t) return;
    cur = null;
    const samples = why === 'cancel' ? null : joinChunks(t);
    t.chunks = [];
    teardown(t);
    if (!samples || samples.length < FRAME) {   // nothing captured (cancelled, or stopped before the mic opened)
      setState('idle');
      emit('listening', { on: false, why });
      return;
    }
    setState('sending');
    emit('listening', { on: false, why });
    send(samples, t.decode);
  }
  function joinChunks(t) {
    const out = new Float32Array(t.total);
    let o = 0;
    t.chunks.forEach((c) => { out.set(c, o); o += c.length; });
    return out;
  }

  async function send(samples, decode) {
    const my = ++sendSeq;
    const seconds = samples.length / RATE;
    let wav = encodeWav(samples);
    samples = null;
    const fd = new FormData();
    fd.append('audio', new Blob([wav], { type: 'audio/wav' }), 'turn.wav');
    wav = null;
    fd.append('session', sid || (sid = newSessionId()));
    fd.append('ui_lang', val(opts.uiLang, UI_LANGS, 'en'));
    fd.append('ui_source', val(opts.uiSource, UI_SOURCES, 'default'));
    if (decode === 'heard') fd.append('decode', 'heard');
    const ctrl = new AbortController();
    inflight = ctrl;
    let r = null;
    let data = {};
    try {
      const timeout = LISTEN_TIMEOUT_MS + Math.max(0, Math.ceil(seconds - 12)) * 1000;
      const got = await fetchWithTimeout(base + '/listen', { method: 'POST', body: fd, signal: ctrl.signal }, timeout, 'json');
      r = got.r; data = got.data;
    } catch (e) {
      if (my !== sendSeq) return;
      if (inflight === ctrl) inflight = null;
      setState('idle');
      emitError('network');
      return;
    }
    if (my !== sendSeq) return;   // the session ended meanwhile (end() has set 'idle')
    if (inflight === ctrl) inflight = null;
    setState('idle');
    if (!r.ok) { emitError(errorCodeOf(r.status, data), data && data.message, r.status, data && data.error); return; }
    emit('result', data);
  }

  // o: { hold, silenceMs, maxMs, noSpeechMs, decode }, all optional, for this turn only. decode: 'heard' (Ask Hemy)
  // asks the service to write the transcript in the language it heard when it is sure (the answer then carries
  // transcript_lang; see heardLang()); without it the transcript is in the rule's language, as before.
  async function start(o) {
    o = o || {};
    if (reason) { emitError(reason); return false; }
    if (state === 'opening' || state === 'listening' || state === 'sending') return false;
    ended = false;
    LIVE.add(api);
    LIVE.forEach((v) => { if (v !== api) v.stopSpeaking(); });   // the guest's turn wins over any of Hemy's sound
    stopSpeaking();
    unlock();
    if (!sid) sid = newSessionId();
    const my = ++turnSeq;
    const tMax = o.maxMs != null ? clamp(Number(o.maxMs) || maxMs, 1000, MAX_TURN_MS) : maxMs;
    const tSilence = o.silenceMs != null ? clamp(Number(o.silenceMs) || silenceMs, 200, 5000) : silenceMs;
    const tNoSpeech = o.noSpeechMs == null ? noSpeechMs : o.noSpeechMs === 0 ? 0 : clamp(Number(o.noSpeechMs) || noSpeechMs, 1000, 12000);
    setState('opening');
    // created and resumed now, inside the tap, before the permission prompt
    const ctxReady = captureContext().catch(() => {});
    // a turn that gives up waits for that resume() first, or the context would run on after it (a refusal Chrome
    // remembers comes back before the resume does)
    const giveUp = () => { ctxReady.then(() => quietCapture(my)); };
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: CONSTRAINTS, video: false });
    } catch (e) {
      giveUp();
      if (my !== turnSeq) return false;
      setState('idle');
      emitError(gumCode(e), e && e.message);
      return false;
    }
    if (my !== turnSeq || state !== 'opening') {   // cancelled while the permission prompt was open
      stream.getTracks().forEach((tr) => { try { tr.stop(); } catch (e) { /* ignore */ } });
      giveUp();
      return false;
    }
    const t = {
      stream, chunks: [], total: 0, maxSamples: Math.round(tMax * RATE / 1000), acc: 0, accN: 0, frames: 0,
      floorBuf: [], floor: FLOOR_MAX, loudRun: 0, quietRun: 0, heard: false, peak: -100, hold: !!o.hold,
      lastLevel: 0, guard: 0, maxMs: tMax, silenceMs: tSilence, noSpeechMs: tNoSpeech, my,
      decode: o.decode === 'heard' ? 'heard' : null,
    };
    try {
      await openGraph(t);
    } catch (e) {
      teardown(t);
      if (my === turnSeq) { setState('idle'); emitError('no_mic', 'The microphone could not be connected: ' + (e && e.message)); }
      return false;
    }
    if (my !== turnSeq || state !== 'opening') { teardown(t); return false; }
    cur = t;
    // the track can end under us (another app takes the microphone, the device goes): send what was said, or
    // give the turn back with 'interrupted' when nothing was heard yet
    stream.getAudioTracks().forEach((tr) => {
      tr.onended = () => {
        if (cur !== t) return;
        if (t.heard) { finish('stop'); return; }
        finish('cancel');
        emitError('interrupted');
      };
    });
    t.guard = setTimeout(() => { if (cur === t) finish('max'); }, tMax + 1500);   // a stalled audio thread
    setState('listening');
    emit('listening', { on: true, why: o.hold ? 'hold' : 'tap' });
    return true;
  }

  function hold(on) {
    if (cur) { cur.hold = !!on; cur.quietRun = 0; }
  }
  function stop() {
    if (state === 'opening') { cancel(); return; }
    if (cur) finish('stop');
  }
  function cancel() {
    turnSeq += 1;
    if (cur) { finish('cancel'); return; }
    if (state === 'opening') { setState('idle'); emit('listening', { on: false, why: 'cancel' }); }
  }

  // ---------------------------------------------------------------------------------------------- playback
  // From a tap: makes (or wakes) the playback context. Phones (Safari on iOS in particular) also need a sound
  // started inside the gesture before later sounds may play: a one-sample silent buffer does that.
  function unlock() {
    if (!AC) return;
    try {
      if (pctx && pctx.state === 'closed') pctx = null;
      if (!pctx) pctx = new AC();
      if (pctx.state === 'suspended' || pctx.state === 'interrupted') pctx.resume().catch(() => {});
      if (!pctx._hemyPrimed) {
        const b = pctx.createBuffer(1, 1, pctx.sampleRate);
        const s = pctx.createBufferSource();
        s.buffer = b;
        s.connect(pctx.destination);
        s.onended = () => { try { s.disconnect(); } catch (e) { /* ignore */ } };
        s.start(0);
        pctx._hemyPrimed = true;
      }
    } catch (e) { pctx = null; }
  }

  async function fetchTts(text, lang, signal) {
    try {
      const got = await fetchWithTimeout(base + '/tts', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text, lang }), signal,
      }, TTS_TIMEOUT_MS, 'buf');
      const r = got.r;
      if (!r.ok) return { ok: false, code: errorCodeOf(r.status, got.data), status: r.status, detail: got.data.error };
      const buf = got.data;
      if (!buf || buf.byteLength < 44) return { ok: false, code: 'playback' };
      return { ok: true, buf };
    } catch (e) {
      return { ok: false, code: 'network', aborted: !!(signal && signal.aborted) };
    }
  }

  function markSpeaking(on, lang) {
    if (speakingOn === on) return;
    speakingOn = on;
    emit('speaking', { on, lang: lang || null });
  }

  // Plays one WAV. Resolves true at its end, false when stopped or failed.
  function play(buf, lang, my) {
    return new Promise((resolve) => {
      let settled = false;
      let watchdog = 0;
      const done = (ok, code) => {
        if (settled) return;
        settled = true;
        clearTimeout(watchdog);
        if (player && player.my === my && player.done === done) player = null;
        if (!ok && code) emitError(code);
        resolve(ok);
      };
      const viaElement = () => {
        if (my !== speakSeq) { done(false); return; }
        let url = null;
        try {
          url = URL.createObjectURL(new Blob([buf], { type: 'audio/wav' }));
          const el = new Audio(url);
          const release = () => { try { URL.revokeObjectURL(url); } catch (e) { /* ignore */ } };
          player = { my, done, stop() { try { el.pause(); } catch (e) { /* ignore */ } release(); done(false); } };
          el.onended = () => { release(); done(true); };
          el.onerror = () => { release(); done(false, 'playback'); };
          markSpeaking(true, lang);
          const p = el.play();
          if (p && p.catch) p.catch(() => { release(); done(false, 'playback'); });
        } catch (e) {
          if (url) URL.revokeObjectURL(url);
          done(false, 'playback');
        }
      };
      if (!pctx) unlock();
      const ctx = pctx;
      if (!ctx) { viaElement(); return; }
      const begin = () => {
        ctx.decodeAudioData(buf.slice(0)).then((audio) => {
          if (my !== speakSeq) { done(false); return; }
          if (ctx.state !== 'running') { viaElement(); return; }   // no gesture yet: try the element
          const srcNode = ctx.createBufferSource();
          srcNode.buffer = audio;
          srcNode.connect(ctx.destination);
          player = { my, done, stop() { try { srcNode.onended = null; srcNode.stop(); srcNode.disconnect(); } catch (e) { /* ignore */ } done(false); } };
          srcNode.onended = () => { try { srcNode.disconnect(); } catch (e) { /* ignore */ } done(true); };
          watchdog = setTimeout(() => done(true), audio.duration * 1000 + 2500);
          markSpeaking(true, lang);
          srcNode.start();
        }, () => viaElement());
      };
      if (ctx.state === 'suspended' || ctx.state === 'interrupted') {
        // resume() may stay pending until the next gesture: wait at most 400 ms, then begin() takes the element path
        Promise.race([ctx.resume().catch(() => {}), new Promise((r) => setTimeout(r, 400))]).then(begin);
      } else begin();
    });
  }

  // Never throws; resolves false when it could not speak (no voice for the language, another object is listening,
  // the service is down, playback refused) or was stopped. One line at a time on the whole page.
  async function speak(text, lang) {
    try {
      const parts = splitForSpeech(text);
      if (!parts.length) return false;
      if (lang != null && lang !== '' && !/^[a-z]{2,3}$/.test(String(lang))) return false;   // not a language code
      const l = lang ? String(lang) : 'en';
      let other = false;
      LIVE.forEach((v) => { if (v !== api && (v.state === 'opening' || v.state === 'listening')) other = true; });
      if (other) return false;                                     // the guest is talking to another object
      if (state === 'opening' || state === 'listening') cancel();   // half-duplex: never listen while speaking
      LIVE.add(api);
      LIVE.forEach((v) => { if (v !== api) v.stopSpeaking(); });
      stopSpeaking();
      const my = ++speakSeq;
      const ctrl = new AbortController();
      ttsCtrl = ctrl;
      if (state === 'idle') setState('speaking');                  // an upload in flight keeps its 'sending'
      let ok = true;
      let next = fetchTts(parts[0], l, ctrl.signal);
      for (let i = 0; i < parts.length; i++) {
        const got = await next;
        if (my !== speakSeq) return false;
        if (i + 1 < parts.length) next = fetchTts(parts[i + 1], l, ctrl.signal);   // fetch the next part while this one plays
        if (!got.ok) {
          if (got.detail !== 'no_voice') emitError(got.code, null, got.status, got.detail);   // no voice: silent
          ok = false;
          break;
        }
        const played = await play(got.buf, l, my);
        if (my !== speakSeq) return false;
        if (!played) { ok = false; break; }
      }
      if (my === speakSeq) {
        if (ttsCtrl === ctrl) ttsCtrl = null;
        markSpeaking(false, l);
        if (state === 'speaking') setState('idle');
      }
      return ok;
    } catch (e) {
      try { stopSpeaking(); } catch (e2) { /* ignore */ }
      return false;
    }
  }

  function stopSpeaking() {
    speakSeq += 1;
    const c = ttsCtrl;
    ttsCtrl = null;
    if (c) { try { c.abort(); } catch (e) { /* ignore */ } }
    const p = player;
    player = null;
    if (p) { try { p.stop(); } catch (e) { /* ignore */ } }
    markSpeaking(false);
    if (state === 'speaking') setState('idle');
  }

  // ---------------------------------------------------------------------------------------------- other routes
  async function reply(text, lang, context) {
    if (!sid) sid = newSessionId();
    const body = { text: String(text || '').slice(0, 500), lang: UI_LANGS.indexOf(lang) >= 0 ? lang : 'en', session: sid, context: context === 'checkin' ? 'checkin' : 'lobby' };
    let r;
    let data;
    try {
      const got = await fetchWithTimeout(base + '/reply', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }, REPLY_TIMEOUT_MS, 'json');
      r = got.r; data = got.data;
    } catch (e) {
      const err = new Error(MESSAGES.network); err.code = 'network'; throw err;
    }
    if (!r.ok) { const err = new Error(data.message || MESSAGES[errorCodeOf(r.status, data)]); err.code = errorCodeOf(r.status, data); err.status = r.status; throw err; }
    return data;
  }

  async function health() {
    try {
      const got = await fetchWithTimeout(base + '/health', { method: 'GET' }, SMALL_TIMEOUT_MS, 'json');
      return Object.assign({ ok: false }, got.data, { status: got.r.status });
    } catch (e) {
      return { ok: false, error: 'voice_offline', status: 0 };
    }
  }

  function end() {
    turnSeq += 1;
    sendSeq += 1;                 // a result still on its way belongs to the old guest: drop it
    if (inflight) { try { inflight.abort(); } catch (e) { /* ignore */ } inflight = null; }
    if (cur) finish('cancel');
    else if (state === 'opening') emit('listening', { on: false, why: 'cancel' });
    stopSpeaking();
    setState('idle');
    const old = sid;
    sid = null;
    if (old && !ended) {
      fetchWithTimeout(base + '/end', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ session: old }), keepalive: true }, SMALL_TIMEOUT_MS)
        .catch(() => {});
    }
    ended = true;
    LIVE.delete(api);
    // 5 Dec: close the contexts (a kiosk makes a new voice object per guest; suspended ones piled up). A later
    // start() or unlock() makes new ones.
    const c = cap;
    cap = null;
    if (c && c.ctx && c.ctx.state !== 'closed') c.ctx.close().catch(() => {});
    const p = pctx;
    pctx = null;
    if (p && p.state !== 'closed') p.close().catch(() => {});
  }

  // A hidden tab (another app, the lock screen, a switched tab) cancels the turn being recorded and stops the sound:
  // half a turn from a hidden page is never sent, and Hemy does not talk from the background.
  function onHidden() {
    if (typeof document === 'undefined' || !document.hidden) return;
    if (state === 'opening' || cur) {
      turnSeq += 1;
      if (cur) {
        const t = cur;
        cur = null;
        t.chunks = [];
        teardown(t);
      }
      setState('idle');
      emit('listening', { on: false, why: 'cancel', hidden: true });
    }
    if (state === 'speaking' || speakingOn || player) stopSpeaking();
  }

  function on(name, fn) {
    (handlers[name] = handlers[name] || []).push(fn);
    return () => off(name, fn);
  }
  function off(name, fn) {
    const l = handlers[name];
    if (l) handlers[name] = l.filter((f) => f !== fn);
  }

  if (opts.endOnPageHide !== false && typeof window !== 'undefined') {
    window.addEventListener('pagehide', () => { if (sid) end(); });
  }
  if (typeof document !== 'undefined' && document.addEventListener) {
    document.addEventListener('visibilitychange', onHidden);
  }

  api = {
    supported: !reason,
    reason,
    get state() { return state; },
    get session() { return sid; },
    get capturing() { return !!(cur && cur.node); },   // capture nodes connected and tracks live (e2e P7)
    get speaking() { return speakingOn; },             // 5 Dec: Hemy's sound is playing now
    on, off, start, hold, stop, cancel, speak, stopSpeaking, unlock, reply, health, end,
  };
  return api;
}
