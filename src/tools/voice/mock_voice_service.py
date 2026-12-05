#!/usr/bin/env python3
"""A test double of Hemy's voice service (docs/voice/VOICE.md section 5) for front-end work and e2e screenshots.

It is NOT the voice service. It loads no speech model: no Whisper, no TTS voice. What it does:
  - serves src/web at /static (so /static/voice/ and /static/shared/voice.js load from the same origin);
  - POST /api/voice/listen: checks the upload like the real service (origin, size, WAV PCM16 mono 16 kHz, 30 s,
    fields), measures speech with Silero VAD (the bench settings of src/tools/voice/bench.py) when the model is on
    disk, then answers with the exact keys of VOICE.md 5.2 and engine "fake";
  - the "language ID" comes from a script: either a clip id of the development set, whose stored Whisper
    probabilities (src/data/eval/voice/bench_lidpipe*_clips.jsonl, real measurements) are replayed at the crop that
    matches the measured speech, or a probability vector given by the test. The transcript is the clip's reference
    text (FLEURS and the other sets are public) or the test's text;
  - the decision follows rule v1 (VOICE.md 4.4) with the reference functions of src/tools/voice/rule_replay.py,
    with session state in RAM (TTL 10 min, at most 32 sessions);
  - POST /api/voice/reply: a fixed, clearly marked test answer per language, or (with --api URL) the main server's
    /api/assistant/ask, the way the real service does it (room null);
  - POST /api/voice/tts: forwards to Piper (--piper URL) if given, else a short hum (a WAV placeholder);
  - POST /api/voice/end, GET /api/voice/health; GET /api/health (for the REPLAY badge check);
  - test control: POST /mock/script {"items": [...]} queues the next turns; GET /mock/last shows numbers about the
    last upload (sample rate, length, level, speech): never the audio. Audio stays in RAM and is dropped at once.

Run from ~/projects/hack-apertus-basel/hemy:
    .venv/bin/python -I src/tools/voice/mock_voice_service.py --port 8042
    open http://127.0.0.1:8042/static/voice/
"""
from __future__ import annotations

import argparse
import io
import json
import math
import re
import sys
import time
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1]
WEB = SRC / "web"
DATA = SRC / "data" / "eval" / "voice"
sys.path.insert(0, str(HERE))
import rule_replay as R  # noqa: E402  (the reference rule: confident, suggestions, reply_lang_of, thresholds)

from fastapi import FastAPI, Request  # noqa: E402
from fastapi.responses import JSONResponse, RedirectResponse, Response  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402

MAX_BODY = 1024 * 1024     # 5 Dec: as the real service (30 s per turn; was 512 KB)
MAX_SECONDS = 30.0         # 5 Dec: was 12 s
SESSION_RE = re.compile(r"^[A-Za-z0-9_-]{16,64}$")
MOCK_TTS_VOICES = {"de": "de_DE-kerstin-medium", "fr": "fr_FR-siwis-medium", "it": "it_IT-paola-medium",
                   "en": "en_GB-cori-medium", "ru": "ru_RU-dmitri-medium", "uk": "uk_UA-ukrainian_tts-medium"}
TTL_S = 600
MAX_SESSIONS = 32
KEYS = ["lang", "lang_name", "confidence", "dialect", "alternatives", "decision", "reply_lang", "transcript", "ms",
        "speech_ms", "reason", "buttons", "offer", "heard", "locked", "turn", "engine"]

AUTONYM = {
    "en": "English", "de": "Deutsch", "fr": "Français", "it": "Italiano", "es": "Español", "pt": "Português",
    "nl": "Nederlands", "ru": "Русский", "uk": "Українська", "ar": "العربية", "zh": "中文", "ja": "日本語",
    "tr": "Türkçe", "pl": "Polski", "lb": "Lëtzebuergesch", "sv": "Svenska", "da": "Dansk", "no": "Norsk",
    "nn": "Nynorsk", "af": "Afrikaans", "yi": "ייִדיש", "ko": "한국어", "cs": "Čeština", "hu": "Magyar",
    "el": "Ελληνικά", "ro": "Română", "fi": "Suomi", "he": "עברית", "hi": "हिन्दी", "sk": "Slovenčina",
    "sl": "Slovenščina", "hr": "Hrvatski", "sr": "Српски", "bs": "Bosanski", "sq": "Shqip", "fa": "فارسی",
}
HEARD_LINE = {
    "es": "Lo siento, hablo alemán, inglés, francés e italiano. ¿Cuál prefiere?",
    "nl": "Sorry, ik spreek Duits, Engels, Frans en Italiaans. Welke taal heeft uw voorkeur?",
    "pt": "Desculpe, falo alemão, inglês, francês e italiano. Qual prefere?",
    "tr": "Üzgünüm, Almanca, İngilizce, Fransızca ve İtalyanca konuşuyorum. Hangisini tercih edersiniz?",
    "pl": "Przepraszam, mówię po niemiecku, angielsku, francusku i włosku. Proszę wybrać język.",
    "zh": "抱歉，我会说德语、英语、法语和意大利语。请选择一种语言。",
    "ru": "Извините, я говорю по-немецки, по-английски, по-французски и по-итальянски. Пожалуйста, выберите язык.",
    "uk": "Вибачте, я розмовляю німецькою, англійською, французькою та італійською. Будь ласка, оберіть мову.",
    "ar": "عذرًا، أتحدث الألمانية والإنجليزية والفرنسية والإيطالية. يُرجى اختيار لغة.",
    "ja": "申し訳ありません。ドイツ語、英語、フランス語、イタリア語で対応しております。言語をお選びください。",
}
CONFIRM = {
    "en": "Of course, I'll speak English.",
    "de": "Grüezi! Gerne spreche ich Deutsch mit Ihnen.",
    "fr": "Volontiers, je parle français.",
    "it": "Volentieri, parlo italiano.",
}
# A fixed answer, marked as a test answer: the real one comes from Apertus through /api/assistant/ask.
TEST_REPLY = {
    "en": "Test answer: I am Hemy, the hotel's assistant. I can help with check-in, a lost key, breakfast and the city.",
    "de": "Testantwort: Ich bin Hemy, der Assistent des Hotels. Ich helfe beim Einchecken, bei einem verlorenen Schlüssel, beim Frühstück und mit Tipps für Basel.",
    "fr": "Réponse de test : je suis Hemy, l'assistant de l'hôtel. Je vous aide pour l'arrivée, une clé perdue, le petit-déjeuner et la ville.",
    "it": "Risposta di prova: sono Hemy, l'assistente dell'hotel. La aiuto con il check-in, una chiave persa, la colazione e la città.",
}
FALLBACK = {
    "en": "Please ask at the reception.", "de": "Bitte fragen Sie an der Rezeption.",
    "fr": "Veuillez vous adresser à la réception.", "it": "Si rivolga alla reception, per favore.",
}
SHARED_WORDS = {"hallo", "hello", "hi", "ciao", "salut", "salü", "merci", "ok", "okay", "sorry", "pardon", "ja", "yes",
                "oui", "sì", "si", "no", "nein", "non", "danke", "bye", "tschüss"}
SWISS_WORDS = ["grüezi", "grüessech", "grüessi", "sali", "salü zäme", "hoi zäme", "merci vielmal", "uf widerluege",
               "zmorge", "zmittag", "znacht", "natel", "parkieren", "velo", "billett"]
HALLUCINATIONS = ["untertitel der amara.org-community", "untertitel im auftrag des zdf", "vielen dank fürs zuschauen",
                  "thanks for watching", "thank you for watching", "sous-titres réalisés par la communauté d'amara.org",
                  "sottotitoli creati dalla comunità amara.org"]

NAMES = {
    "en": r"english|englisch|anglais|inglese",
    "de": r"german|deutsch|allemand|tedesco",
    "fr": r"french|französisch|franzosisch|français|francais|francese",
    "it": r"italian|italienisch|italien|italiano",
}
PLEASE = r"(?:please|bitte|s il vous plait|s'il vous plaît|s il vous plaît|svp|per favore|prego)"


def _req_patterns(name: str) -> list[re.Pattern]:
    n = f"(?:{name})"
    pats = [
        rf"^(?:{PLEASE}\s+)?(?:(?:in|auf|en)\s+)?{n}(?:\s+{PLEASE})?$",
        rf"\b(?:do|can|could)\s+you\s+speak\s+{n}\b",
        rf"\bsprechen\s+sie\s+{n}\b",
        rf"\bparlez[\s-]vous\s+{n}\b",
        rf"\bparla\s+{n}\b",
        rf"\bspeak\s+{n}\b",
        rf"\b(?:can|could)\s+we\s+(?:speak|talk|continue|switch)\s+(?:(?:in|to)\s+)?{n}\b",
        rf"\bkönnen\s+wir\s+(?:auf\s+)?{n}\b",
        rf"\b(?:bitte|lieber)\s+auf\s+{n}\b",
        rf"\bauf\s+{n}\s+(?:bitte|weiter)\b",
        rf"\ben\s+{n}\s*,?\s+s.il\s+vous\s+pla[iî]t\b",
        rf"\bon\s+peut\s+parler\s+{n}\b",
        rf"\bpossiamo\s+parlare\s+(?:in\s+)?{n}\b",
        rf"\bin\s+{n}\s*,?\s+per\s+favore\b",
        rf"\b(?:switch|change)\s+(?:the\s+language\s+)?to\s+{n}\b",
    ]
    return [re.compile(p, re.I) for p in pats]


REQUESTS = {lang: _req_patterns(n) for lang, n in NAMES.items()}


def norm(text: str) -> str:
    t = text.lower().replace("’", "'")
    t = re.sub(r"[.,!?;:¿¡«»\"()]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def explicit_request(transcript: str) -> str | None:
    t = norm(transcript)
    if not t or len(t.split()) > 14:
        return None
    for lang, pats in REQUESTS.items():
        if any(p.search(t) for p in pats):
            return lang
    return None


def content_free(transcript: str) -> bool:
    words = norm(transcript).split()
    if len(words) <= 1:
        return True
    if all(w.isdigit() for w in words):
        return True
    return all(w in SHARED_WORDS for w in words)


def garbage(transcript: str) -> bool:
    t = norm(transcript)
    return any(norm(h) in t for h in HALLUCINATIONS)


# ---------------------------------------------------------------------------------------------- development data
def load_clips() -> dict[str, dict]:
    rows = {}
    for name in ("bench_lidpipe_clips.jsonl", "bench_lidpipe_asgdts_clips.jsonl"):
        p = DATA / name
        if p.exists():
            for line in p.open(encoding="utf-8"):
                r = json.loads(line)
                rows[r["id"]] = r
    texts = {}
    m = DATA / "manifest.jsonl"
    if m.exists():
        for line in m.open(encoding="utf-8"):
            r = json.loads(line)
            texts[r["id"]] = r.get("text") or ""
    for k, r in rows.items():
        r["text"] = texts.get(k, "")
    return rows


CLIPS = load_clips()


def clip_probs(clip_id: str, speech_s: float) -> tuple[dict[str, float], str]:
    r = CLIPS[clip_id]
    lid = r["lid"]
    if speech_s >= 0.9 * float(r.get("speech_s") or 99) and "full|wcpp" in lid:
        key = "full"
    else:
        key = "1"
        for L in ("1", "2", "3", "5"):
            if speech_s >= float(L) - 0.05 and f"{L}|wcpp" in lid:
                key = L
    d = lid[f"{key}|wcpp"]
    probs = dict(d.get("top30") or d.get("top10") or [[d["top"], d["p"]]])
    return probs, key


# ---------------------------------------------------------------------------------------------- VAD
class Vad:
    def __init__(self) -> None:
        self.silero = None
        path = Path.home() / "models" / "hemy-voice" / "silero-vad-v6.3" / "silero_vad.onnx"
        try:
            from bench import SileroVAD  # the bench's own class: the same settings as the measurements
            if path.exists():
                self.silero = SileroVAD(path)
        except Exception as e:  # noqa: BLE001
            print("mock: Silero VAD not available, using an energy gate:", e, file=sys.stderr)

    def speech_s(self, audio: np.ndarray) -> float:
        if self.silero is not None:
            segs = self.silero.segments(audio)
            return sum(e - s for s, e in segs) / 16000.0
        # fallback: 20 ms frames 12 dB above the quietest 10 %
        n = len(audio) // 320
        if n == 0:
            return 0.0
        fr = audio[: n * 320].reshape(n, 320)
        db = 10 * np.log10((fr ** 2).mean(axis=1) + 1e-12)
        floor = np.percentile(db, 10)
        return float(((db > floor + 12) & (db > -55)).sum() * 0.02)


VAD = Vad()


# ---------------------------------------------------------------------------------------------- sessions
class Sess:
    def __init__(self) -> None:
        self.lang: str | None = None
        self.source: str | None = None
        self.pending: str | None = None
        self.turns = 0
        self.seen = time.monotonic()


SESSIONS: dict[str, Sess] = {}


def session(sid: str) -> Sess:
    now = time.monotonic()
    for k in [k for k, s in SESSIONS.items() if now - s.seen > TTL_S]:
        del SESSIONS[k]
    s = SESSIONS.get(sid)
    if s is None:
        while len(SESSIONS) >= MAX_SESSIONS:
            del SESSIONS[min(SESSIONS, key=lambda k: SESSIONS[k].seen)]
        s = SESSIONS[sid] = Sess()
    s.seen = now
    return s


def four(first: str) -> list[str]:
    order = ["de", "en", "fr", "it"]
    return [first] + [l for l in order if l != first]


def decide(st: Sess, speech_s: float, top: str | None, p: float, probs: dict[str, float], transcript: str,
           is_garbage: bool, ui_lang: str, ui_source: str) -> dict:
    """Rule v1, VOICE.md 4.4 (decision, reason, buttons, offer, heard_lang). Updates the session."""
    if ui_source == "tap":
        st.lang, st.source, st.pending = ui_lang, "tap", None
    elif ui_source == "auto" and st.lang is None:
        st.lang, st.source = ui_lang, "auto"

    def stay(reason, offer=None):
        return {"decision": "stay", "reason": reason, "buttons": [], "offer": offer, "heard": None, "reply": st.lang}

    def ask(buttons, reason, heard=None):
        return {"decision": "ask", "reason": reason, "buttons": buttons, "offer": None, "heard": heard,
                "reply": st.lang or buttons[0]}

    def switch(lang, source, reason):
        st.lang, st.source, st.pending = lang, source, None
        return {"decision": "switch", "reason": reason, "buttons": [], "offer": None, "heard": None, "reply": lang}

    if speech_s < R.MIN_SPEECH_ANY:
        return stay("no_speech") if st.lang else ask(four(ui_lang), "no_speech")
    req = explicit_request(transcript)
    if req:
        return switch(req, "explicit", "explicit")
    if is_garbage:
        return stay("not_understood") if st.lang else ask(four(ui_lang), "not_understood")
    conf = R.confident(top, p, speech_s) and not content_free(transcript)
    rl = R.reply_lang_of(top)
    if st.lang is None:
        if conf and rl:
            return switch(rl, "voice", "confident")
        if conf:
            return ask(four(ui_lang), "unsupported", heard=top)
        if top in R.SLAVIC_PAIR and p >= R.P_ACT and speech_s >= R.MIN_SPEECH_ACT:
            return ask(four(ui_lang), "slavic_pair")
        return ask(R.suggestions(probs)[:2], "short" if speech_s < R.MIN_SPEECH_ACT else "unsure")
    if not conf or rl == st.lang:
        st.pending = None
        # a short turn heard strongly as another of the four: the chip only (hemy.voice.decide.short_offer)
        short = (not conf and not content_free(transcript) and rl is not None and rl != st.lang
                 and p >= R.P_STRONG and R.MIN_SPEECH_ANY <= speech_s < R.MIN_SPEECH_ACT)
        return stay("confident" if conf else "unsure", offer=rl if short else None)
    if rl is None:
        return ask(four(st.lang), "unsupported", heard=top)
    if st.source in ("tap", "explicit"):
        return stay("locked", offer=rl)
    if st.source == "auto" or p >= R.P_STRONG or st.pending == rl:
        return switch(rl, "voice", "confident")
    st.pending = rl
    return stay("unsure", offer=rl)


# ---------------------------------------------------------------------------------------------- app
def make_app(args) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    state = {"queue": [], "last": None}

    def err(status: int, code: str, message: str) -> JSONResponse:
        return JSONResponse({"error": code, "message": message}, status_code=status)

    def origin_ok(request: Request) -> bool:
        o = request.headers.get("origin")
        if not o:
            return True
        host = request.headers.get("host", "")
        return o in (f"http://{host}", f"https://{host}")

    @app.middleware("http")
    async def guard(request: Request, call_next):
        if request.url.path.startswith("/api/") and request.method == "POST" and not origin_ok(request):
            return err(403, "cross_origin", "Origin is not this host.")
        return await call_next(request)

    @app.get("/")
    async def root():
        return RedirectResponse("/static/voice/")

    @app.get("/api/health")
    async def main_health():
        return {"ok": True, "mode": "live", "mock_voice": True}

    @app.get("/api/voice/health")
    async def health():
        return {"ok": True, "engine": "fake", "loaded": True, "busy": False, "mode": "mock",
                "models": {"whisper": None, "vad": "silero-v6.3" if VAD.silero is not None else "energy-gate",
                           "textlid": None, "tts": "piper" if args.piper else "placeholder-hum"},
                "tts_ok": True, "mem_available_mb": None,
                # 5 Dec: the two speech engines, as the real service (the mock never calls ElevenLabs)
                "engines": {"piper": {"langs": list(MOCK_TTS_VOICES)},
                            "elevenlabs": {"ready": False, "langs": [], "why_not": "the mock voice service"}},
                "rule": {"min_speech_act_s": R.MIN_SPEECH_ACT, "p_act": R.P_ACT, "p_strong": R.P_STRONG,
                         "slavic_min_s": R.SLAVIC_MIN_S}}

    @app.post("/mock/script")
    async def script(request: Request):
        body = await request.json()
        state["queue"] = list(body.get("items") or [])
        return {"ok": True, "queued": len(state["queue"]), "clips_known": len(CLIPS)}

    @app.get("/mock/last")
    async def last():
        return state["last"] or {}

    @app.post("/api/voice/listen")
    async def listen(request: Request):
        t0 = time.perf_counter()
        if not request.headers.get("content-type", "").startswith("multipart/form-data"):
            return err(415, "multipart_only", "listen takes multipart/form-data")
        body = b""
        async for chunk in request.stream():
            body += chunk
            if len(body) > MAX_BODY:
                return err(413, "too_long", "The upload is over 1024 KB.")

        async def _receive():
            return {"type": "http.request", "body": body, "more_body": False}
        req2 = Request(request.scope, _receive)
        form = await req2.form(max_files=1, max_fields=8)
        up = form.get("audio")
        sid = str(form.get("session") or "")
        ui_lang = str(form.get("ui_lang") or "")
        ui_source = str(form.get("ui_source") or "default")
        if not SESSION_RE.match(sid) or ui_lang not in R.SUPPORTED or ui_source not in ("default", "tap", "auto"):
            return err(400, "bad_field", "Bad session, ui_lang or ui_source.")
        if up is None or not hasattr(up, "read"):
            return err(400, "bad_audio", "No audio part.")
        raw = await up.read()
        try:
            with wave.open(io.BytesIO(raw), "rb") as w:
                ch, width, rate, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
                pcm = w.readframes(n)
        except Exception:  # noqa: BLE001
            return err(400, "bad_audio", "Not a WAV file.")
        if ch != 1 or width != 2 or rate != 16000:
            return err(400, "bad_audio", f"Need WAV PCM16 mono 16 kHz, got {ch} ch, {8 * width} bit, {rate} Hz.")
        audio = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768.0
        raw = pcm = None
        if len(audio) / 16000.0 > MAX_SECONDS:
            return err(413, "too_long", "Audio over 30 s.")
        t1 = time.perf_counter()
        speech_s = VAD.speech_s(audio)
        t2 = time.perf_counter()
        rms = float(np.sqrt((audio ** 2).mean())) if len(audio) else 0.0
        state["last"] = {"bytes": len(body), "rate": rate, "channels": ch, "bits": 8 * width,
                         "seconds": round(len(audio) / 16000.0, 3), "speech_s": round(speech_s, 3),
                         "rms_dbfs": round(20 * math.log10(rms + 1e-12), 1),
                         "peak": round(float(np.abs(audio).max()) if len(audio) else 0.0, 3),
                         "ui_lang": ui_lang, "ui_source": ui_source, "session_len": len(sid)}
        audio = None
        item = state["queue"].pop(0) if state["queue"] else {}
        if item.get("status"):
            return err(int(item["status"]), item.get("error", "busy"), item.get("message", "scripted error"))
        if item.get("speech_s") is not None:
            speech_s = float(item["speech_s"])
        if item.get("delay_ms"):
            import asyncio
            await asyncio.sleep(float(item["delay_ms"]) / 1000.0)
        transcript = ""
        crop = None
        if item.get("clip") in CLIPS:
            probs, crop = clip_probs(item["clip"], speech_s)
            transcript = CLIPS[item["clip"]].get("text", "")
        elif item.get("probs") or item.get("top"):
            probs = dict(item.get("probs") or {item["top"]: float(item.get("p", 0.9))})
        else:
            probs = {"en": 0.9, "de": 0.05, "fr": 0.03, "it": 0.02}
            transcript = "(test engine: no speech recognition in the mock)"
        if "transcript" in item:
            transcript = item["transcript"]
        ranked = sorted(probs.items(), key=lambda kv: -kv[1])
        top, p = ranked[0]
        st = session(sid)
        st.turns += 1
        is_garbage = bool(item.get("garbage")) or garbage(transcript)
        d = decide(st, speech_s, top, p, probs, transcript, is_garbage, ui_lang, ui_source)
        no_speech = d["reason"] == "no_speech"
        if d["reason"] in ("no_speech", "not_understood"):
            transcript = ""
        heard = None
        if d["heard"]:
            heard = {"lang": d["heard"], "lang_name": AUTONYM.get(d["heard"], d["heard"]),
                     "line": HEARD_LINE.get(d["heard"])}
        dialect = None
        if (d["reply"] == "de" or top == "de") and any(w in transcript.lower() for w in SWISS_WORDS):
            dialect = "gsw"
        t3 = time.perf_counter()
        ms_total = int((t3 - t0) * 1000) + int(item.get("delay_ms") or 0)
        res = {
            "lang": None if no_speech else top,
            "lang_name": None if no_speech else AUTONYM.get(top, top),
            "confidence": None if no_speech else round(float(p), 3),
            "dialect": dialect,
            "alternatives": [] if no_speech else [{"lang": l, "p": round(float(q), 4)} for l, q in ranked[1:4]],
            "decision": d["decision"], "reply_lang": d["reply"], "transcript": transcript,
            "ms": {"wav": int((t1 - t0) * 1000), "vad": int((t2 - t1) * 1000), "lid": 0, "asr": 0,
                   "checks": int((t3 - t2) * 1000), "judge": 0, "total": ms_total},
            "speech_ms": int(round(speech_s * 1000)), "reason": d["reason"], "buttons": d["buttons"],
            "offer": d["offer"], "heard": heard, "locked": st.source in ("tap", "explicit"), "turn": st.turns,
            "engine": "fake",
        }
        assert list(res) == KEYS
        if str(form.get("decode") or "rule") == "heard":
            # 5 Dec, as the real service (hemy/voice/lid.py heard_decode_lang): the language the transcript is in;
            # a scripted item may set it ("transcript_lang"), else the scripted top language when it is sure
            sure = (top in R.SUPPORTED and p >= 0.80) or (p >= 0.90 and speech_s >= 2.0)
            res["transcript_lang"] = None if no_speech else item.get("transcript_lang", top if sure else d["reply"])
        print(f"mock listen: {d['decision']} {d['reason']} top={top} p={p:.2f} speech={speech_s:.2f}s crop={crop}",
              file=sys.stderr)
        return res

    @app.post("/api/voice/reply")
    async def reply(request: Request):
        if not request.headers.get("content-type", "").startswith("application/json"):
            return err(415, "json_only", "reply takes JSON")
        b = await request.json()
        text, lang = str(b.get("text") or "")[:500], b.get("lang")
        if lang not in R.SUPPORTED:
            return err(400, "bad_field", "lang must be en, de, fr or it")
        t0 = time.perf_counter()
        if explicit_request(text) and len(text.split()) <= 6:
            out, source = CONFIRM[lang], "fixed"
        elif args.api:
            import httpx
            try:
                async with httpx.AsyncClient(timeout=13.0) as c:
                    r = await c.post(args.api.rstrip("/") + "/api/assistant/ask",
                                     json={"text": text, "lang": lang, "room": None, "context": "lobby"},
                                     headers={"Origin": args.api.rstrip("/")})
                out = r.json().get("answer") if r.status_code == 200 else None
                source = "porter" if out else "fallback"
                out = out or FALLBACK[lang]
            except Exception:  # noqa: BLE001
                out, source = FALLBACK[lang], "fallback"
        else:
            out, source = TEST_REPLY[lang], "fixed"
        if lang == "de":
            out = out.replace("ß", "ss")
        return {"reply": out, "lang": lang, "source": source, "ms": int((time.perf_counter() - t0) * 1000)}

    @app.post("/api/voice/tts")
    async def tts(request: Request):
        b = await request.json()
        text, lang = str(b.get("text") or "")[:400], b.get("lang")
        if not isinstance(lang, str) or not re.match(r"^[a-z]{2,3}$", lang) or not text:
            return err(400, "bad_field", "text and lang (a language code such as en, de, ru) are required")
        if lang not in MOCK_TTS_VOICES:          # 5 Dec: as the real service, the page then stays silent
            return JSONResponse({"error": "no_voice", "message": f"No voice for {lang}.", "lang": lang},
                                status_code=422)
        hdr = {"Cache-Control": "no-store", "X-Hemy-TTS-Engine": "piper"}
        if args.piper:
            import httpx
            body = {"text": text.lower() if lang == "uk" else text, "voice": MOCK_TTS_VOICES[lang]}
            if lang == "uk":
                body["speaker_id"] = 2
            try:
                async with httpx.AsyncClient(timeout=10.0) as c:
                    r = await c.post(args.piper.rstrip("/") + "/synthesize", json=body)
                if r.status_code == 200:
                    return Response(r.content, media_type="audio/wav", headers=hdr)
            except Exception:  # noqa: BLE001
                pass
            return err(503, "tts_offline", "Piper did not answer.")
        return Response(hum(text), media_type="audio/wav", headers=hdr)

    @app.post("/api/voice/end")
    async def end(request: Request):
        b = await request.json()
        SESSIONS.pop(str(b.get("session") or ""), None)
        return {"ok": True}

    app.mount("/static", StaticFiles(directory=str(WEB), html=True), name="static")
    return app


def hum(text: str, rate: int = 22050) -> bytes:
    """A soft hum with one swell per syllable-ish, 60 ms per character (at most 8 s): a stand-in for speech."""
    dur = min(8.0, max(0.6, 0.06 * len(text)))
    t = np.arange(int(dur * rate)) / rate
    env = 0.5 - 0.5 * np.cos(2 * np.pi * t / 0.22)
    env *= np.minimum(1.0, np.minimum(t / 0.05, (dur - t) / 0.05))
    sig = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((150, 0.5), (300, 0.25), (450, 0.12)))
    pcm = (0.25 * env * sig * 32767).astype("<i2")
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm.tobytes())
    return out.getvalue()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--port", type=int, default=8042)
    ap.add_argument("--api", default="", help="main server for /reply (e.g. http://127.0.0.1:8000); default: test answers")
    ap.add_argument("--piper", default="", help="Piper HTTP server for /tts (e.g. http://127.0.0.1:8012); default: a hum")
    args = ap.parse_args()
    import uvicorn
    uvicorn.run(make_app(args), host="127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
