"""Voice service, Saturday 5 Dec 2026 (public test feedback): 30 s turns for Ask Hemy (T5), truthful speech health
and dependable /tts (R8). No model, no network: the engine is the fake one and Piper is an httpx.MockTransport.

Run from src/:   ../.venv/bin/python -m pytest tests/test_sat_voice.py -q -p no:cacheprovider
"""
from __future__ import annotations

import asyncio
import os
import subprocess
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("python_multipart")
httpx = pytest.importorskip("httpx")
from fastapi.testclient import TestClient  # noqa: E402

from tests.test_voice import SID, FakeNet, _main_app, listen, make, tone, turn  # noqa: E402
from hemy.voice.audio import to_wav_pcm16  # noqa: E402
from hemy.voice.settings import VOICES, VoiceSettings  # noqa: E402
from hemy.voice.tts import TTS  # noqa: E402

SRC = Path(__file__).resolve().parent.parent


# ============================================================================================ 30 s turns (T5)
def test_a_30_second_turn_is_accepted_and_30_5_is_too_long():
    app, svc, _ = make()
    assert svc.s.max_audio_s == 30.0 and svc.s.max_body >= len(to_wav_pcm16(tone(30.0))) + 4096
    with TestClient(app) as c:
        svc.host.engine.queue.append(turn({"en": 0.97}, "Where can I leave my luggage after check-out tomorrow?"))
        r = listen(c, tone(30.0))
        assert r.status_code == 200, r.text
        assert r.json()["speech_ms"] == 30000 and r.json()["transcript"].startswith("Where can I leave")
        r = listen(c, tone(30.5))
        assert (r.status_code, r.json()["error"]) == (413, "too_long")
        h = c.get("/api/voice/health").json()
        assert h["max_turn_s"] == 30.0


def test_the_main_servers_forwarder_takes_a_30_second_turn(monkeypatch):
    import hemy.voice_api as va
    voice_app, svc, _ = make()
    real = httpx.AsyncClient

    def client(*a, **k):
        if k.get("transport") is None:
            k["transport"] = httpx.ASGITransport(app=voice_app)
        return real(*a, **k)
    monkeypatch.setattr(va.httpx, "AsyncClient", client)
    assert va.MAX_BODY >= len(to_wav_pcm16(tone(30.0))) + 4096 and va.TIMEOUTS["listen"] >= 25.0
    with TestClient(_main_app(voice_app)) as c:
        r = listen(c, tone(29.9))
        assert r.status_code == 200 and r.json()["speech_ms"] == 29900
        r = c.post("/api/voice/listen", content=b"x" * (1025 * 1024),
                   headers={"content-type": "multipart/form-data; boundary=x"})
        assert (r.status_code, r.json()["error"]) == (413, "too_long")


def test_mock_voice_service_has_the_same_limits():
    text = (SRC / "tools" / "voice" / "mock_voice_service.py").read_text(encoding="utf-8")
    assert "MAX_BODY = 1024 * 1024" in text and "MAX_SECONDS = 30.0" in text


# ============================================================================================ speech health (R8)
def _voice_dir(tmp_path: Path, langs) -> Path:
    d = tmp_path / "piper"
    d.mkdir(exist_ok=True)
    for lang in langs:
        (d / f"{VOICES[lang]}.onnx").write_bytes(b"x")
        (d / f"{VOICES[lang]}.onnx.json").write_text("{}")
    return d


def test_health_lists_the_languages_that_can_speak_and_is_false_when_a_voice_is_missing(tmp_path):
    app, svc, net = make(piper_dir=_voice_dir(tmp_path, ["en", "de", "fr", "ru", "uk"]))
    with TestClient(app) as c:
        h = c.get("/api/voice/health").json()
        assert h["tts_ok"] is False and h["tts_langs"] == ["de", "fr", "en", "ru", "uk"] and h["tts_missing"] == ["it"]
        # Piper would read Italian in its default German voice: the service refuses instead
        r = c.post("/api/voice/tts", json={"text": "Buonasera.", "lang": "it"})
        assert (r.status_code, r.json()["error"]) == (503, "tts_offline")
        assert not [b for b in net.bodies("/synthesize") if b.get("voice") == VOICES["it"]]
        assert c.post("/api/voice/tts", json={"text": "Good evening.", "lang": "en"}).status_code == 200


def test_health_is_true_with_all_four_voices_and_false_when_piper_is_down(tmp_path):
    app, svc, net = make(piper_dir=_voice_dir(tmp_path, VOICES))
    with TestClient(app) as c:
        h = c.get("/api/voice/health").json()
        assert h["tts_ok"] is True and sorted(h["tts_langs"]) == ["de", "en", "fr", "it", "ru", "uk"] and "tts_missing" not in h
        net.piper_down = True
        h = c.get("/api/voice/health").json()
        assert h["tts_ok"] is False and h["tts_langs"] == []


def test_a_failed_synthesis_marks_its_language_until_a_recheck_succeeds(tmp_path):
    app, svc, net = make()
    with TestClient(app) as c:
        net.piper_down = True
        r = c.post("/api/voice/tts", json={"text": "Bonsoir.", "lang": "fr"})
        assert (r.status_code, r.json()["error"]) == (503, "tts_offline")
        assert svc.tts.lang_ok["fr"] is False
        net.piper_down = False
        svc.tts._last_try["fr"] = 0.0            # the recheck interval has passed
        h = c.get("/api/voice/health").json()     # Piper is up again: fr is reported failed and tried again
        assert "fr" not in h["tts_langs"] and h["tts_ok"] is False
        for _ in range(50):
            if svc.tts.lang_ok["fr"] is True:
                break
            c.get("/api/voice/health")
        assert svc.tts.lang_ok["fr"] is True
        h = c.get("/api/voice/health").json()
        assert h["tts_ok"] is True and "fr" in h["tts_langs"]


def test_warm_up_waits_for_piper_then_loads_every_voice_and_caches_the_short_line():
    net = FakeNet()
    net.piper_down = True
    tts = TTS("http://127.0.0.1:1", transport=httpx.MockTransport(net))

    async def go():
        task = asyncio.get_running_loop().create_task(tts.warm_when_up(wait_s=5.0, every_s=0.05))
        await asyncio.sleep(0.2)
        assert not task.done()
        net.piper_down = False
        return await task
    res = asyncio.run(go())
    assert set(res) == set(VOICES) and all(isinstance(v, int) for v in res.values())
    assert sorted(b["voice"] for b in net.bodies("/synthesize")) == sorted(VOICES.values())
    assert all(tts.lang_ok[lang] is True for lang in VOICES)
    n = len(net.bodies("/synthesize"))
    from hemy.voice.strings import line
    wav, cached = asyncio.run(tts.synthesize(line("confirm", "de"), "de"))
    assert cached is True and len(net.bodies("/synthesize")) == n


def test_a_restarted_piper_gets_its_voices_loaded_again():
    net = FakeNet()
    tts = TTS("http://127.0.0.1:1", transport=httpx.MockTransport(net))

    async def go():
        assert (await tts.status())["ok"] is True                   # up from the start: nothing to warm
        assert net.bodies("/synthesize") == []
        net.piper_down = True
        assert (await tts.status())["ok"] is False
        net.piper_down = False
        st = await tts.status()                                      # back: all four voices are loaded again
        await tts._task
        return st
    st = asyncio.run(go())
    assert st["up"] is True
    assert sorted(b["voice"] for b in net.bodies("/synthesize")) == sorted(VOICES.values())


def test_warm_up_gives_up_quietly_when_piper_never_answers():
    net = FakeNet()
    net.piper_down = True
    tts = TTS("http://127.0.0.1:1", transport=httpx.MockTransport(net))
    assert asyncio.run(tts.warm_when_up(wait_s=0.2, every_s=0.05)) is None
    assert all(v is None for v in tts.lang_ok.values())


def test_the_service_warms_the_voices_at_start_only_with_preload(tmp_path):
    app, svc, net = make()                       # tests and replay: preload off, no synthesis at start
    with TestClient(app):
        pass
    assert net.bodies("/synthesize") == []
    from hemy.voice_app import create_app
    net = FakeNet()
    s = VoiceSettings(engine="fake", models=Path("/nonexistent-hemy-voice-models"), preload=True)
    app = create_app(s, transport=httpx.MockTransport(net))
    with TestClient(app) as c:
        for _ in range(100):
            if len(net.bodies("/synthesize")) >= 4:
                break
            c.get("/api/voice/health")
    assert sorted(b["voice"] for b in net.bodies("/synthesize")) == sorted(VOICES.values())


def test_piper_dir_comes_from_the_environment(monkeypatch, tmp_path):
    monkeypatch.delenv("HEMY_PIPER_DIR", raising=False)
    assert VoiceSettings.from_env().piper_dir is None
    monkeypatch.setenv("HEMY_PIPER_DIR", str(tmp_path))
    assert VoiceSettings.from_env().piper_dir == tmp_path
    monkeypatch.delenv("HEMY_VOICE_TTS_WARM", raising=False)
    assert VoiceSettings.from_env().tts_warm is None             # unset: follows HEMY_VOICE_PRELOAD
    monkeypatch.setenv("HEMY_VOICE_TTS_WARM", "1")
    assert VoiceSettings.from_env().tts_warm is True
    monkeypatch.setenv("HEMY_VOICE_TTS_WARM", "0")
    assert VoiceSettings.from_env().tts_warm is False


def test_a_bad_or_empty_piper_answer_is_tts_offline():
    def bad(request):
        if request.url.path.endswith("/synthesize"):
            return httpx.Response(200, content=b"RIFF")   # a header without audio
        return httpx.Response(200, json={"status": "healthy"})
    tts = TTS("http://127.0.0.1:1", transport=httpx.MockTransport(bad))
    from hemy.voice.tts import TTSError
    with pytest.raises(TTSError):
        asyncio.run(tts.synthesize("Hello.", "en"))
    assert tts.lang_ok["en"] is False


# ============================================================================================ run_voice.sh
def test_run_voice_sh_parses_and_documents_the_piper_memory_guard():
    sh = SRC / "tools" / "voice" / "run_voice.sh"
    subprocess.run(["bash", "-n", str(sh)], check=True)
    text = sh.read_text(encoding="utf-8")
    assert "HEMY_PIPER_MIN_MEM_MB" in text and "HEMY_PIPER_DIR" in text and "--no-piper" in text


def test_run_voice_sh_refuses_to_start_below_the_memory_guard(tmp_path):
    env = dict(os.environ, HEMY_VOICE_MIN_MEM_MB="99999999", HEMY_VOICE_MODELS=str(tmp_path))
    p = subprocess.run(["bash", str(SRC / "tools" / "voice" / "run_voice.sh"), "--no-piper"], env=env,
                       capture_output=True, text=True, timeout=20)
    assert p.returncode == 3 and "Not starting" in p.stderr


# ============================================================================================ decode=heard (R1, Ask Hemy)
def test_decode_heard_writes_the_transcript_in_the_heard_language_without_changing_the_decision():
    from tests.test_voice import RESPONSE_KEYS
    app, svc, _ = make()
    eng = svc.host.engine
    with TestClient(app) as c:
        eng.queue.append(turn({"it": 0.95, "en": 0.03}, "Dov'è l'ascensore?"))
        plain = listen(c, tone(3.0), sid=SID, ui_lang="en", ui_source="tap").json()
        assert eng.decoded_in[-1] == "en" and set(plain) == RESPONSE_KEYS          # the identity check: as before
        eng.queue.append(turn({"it": 0.95, "en": 0.03}, "Dov'è l'ascensore?"))
        r = c.post("/api/voice/listen", files={"audio": ("t.wav", to_wav_pcm16(tone(3.0)), "audio/wav")},
                   data={"session": SID + "h", "ui_lang": "en", "ui_source": "tap", "decode": "heard"}).json()
        assert eng.decoded_in[-1] == "it" and r["transcript_lang"] == "it"
        assert (r["decision"], r["reply_lang"], r["locked"]) == (plain["decision"], plain["reply_lang"], plain["locked"])
        r = c.post("/api/voice/listen", files={"audio": ("t.wav", to_wav_pcm16(tone(3.0)), "audio/wav")},
                   data={"session": SID, "ui_lang": "en", "decode": "always"})
        assert (r.status_code, r.json()["error"]) == (400, "bad_field")
        r = c.post("/api/voice/listen", files={"audio": ("t.wav", to_wav_pcm16(np.zeros(16000, np.float32)), "audio/wav")},
                   data={"session": SID + "z", "ui_lang": "en", "decode": "heard"}).json()
        assert r["reason"] == "no_speech" and r["transcript_lang"] is None


def test_heard_decode_language_thresholds():
    from hemy.voice.lid import heard_decode_lang
    assert heard_decode_lang("it", 0.825, 1.3) == "it"          # one of the four: p >= 0.80 at any length
    assert heard_decode_lang("de", 0.79, 4.0) is None
    assert heard_decode_lang("ru", 0.95, 2.5) == "ru"           # another language: p >= 0.90 and 2 s of speech
    # 5 Dec 13:22: Russian and Ukrainian (Hemy answers and speaks them) pass on certainty, not on 2 s of speech:
    # the captain's Russian questions were 1.3 to 2.0 s and all came back translated into English
    assert heard_decode_lang("ru", 0.95, 1.5) == "ru"
    assert heard_decode_lang("ru", 0.97, 1.0) == "ru"
    assert heard_decode_lang("uk", 0.99, 1.56) == "uk"
    assert heard_decode_lang("ru", 0.99, 0.76) == "ru"          # very sure: from 0.6 s
    assert heard_decode_lang("ru", 0.96, 0.76) is None
    assert heard_decode_lang("ru", 0.94, 1.5) is None           # below 0.95 the 2 s rule stays
    assert heard_decode_lang("ru", 0.59, 0.76) is None          # this morning's noise labels (p 0.14 to 0.59)
    assert heard_decode_lang("ru", 1.0, 0.5) is None
    assert heard_decode_lang("is", 0.94, 1.15) is None          # other labels keep 2 s (Icelandic on short English)
    assert heard_decode_lang("pl", 0.99, 1.5) is None
    assert heard_decode_lang("is", 0.85, 1.4) is None           # the public test's English one-word answers
    assert heard_decode_lang(None, None, 3.0) is None


@pytest.mark.skipif(not __import__("shutil").which("node"), reason="node not installed")
def test_voice_js_heard_lang_helper():
    js = (SRC / "web" / "shared" / "voice.js").as_uri()
    code = f"""import('{js}').then((m) => {{
      const h = m.heardLang;
      const out = [
        h({{ transcript: 'Dov è', transcript_lang: 'it', lang: 'en', confidence: 0.99, speech_ms: 3000 }}),
        h({{ transcript: '', transcript_lang: null }}),
        h({{ transcript: 'Hello there', lang: 'en', confidence: 0.95, speech_ms: 2500 }}),
        h({{ transcript: 'Hi', lang: 'is', confidence: 0.85, speech_ms: 1400 }}),
        h(null), h({{ transcript: 'x', transcript_lang: 'xx1' }}),
      ];
      console.log(JSON.stringify(out));
    }});"""
    p = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=30)
    assert p.returncode == 0, p.stderr
    assert p.stdout.strip() == '["it",null,"en",null,null,null]'


# ============================================================================================ voice.js (static)
def test_voice_js_takes_per_turn_values_and_30_seconds():
    js = (SRC / "web" / "shared" / "voice.js").read_text(encoding="utf-8")
    assert "const MAX_TURN_MS = 30000;" in js
    assert "o.silenceMs != null" in js and "o.maxMs != null" in js
    # Chrome 106: no syntax or API newer than the robot's browser in this module
    for bad in ("Object.groupBy", ".with(", "structuredClone(", "?.[", ".at(-", "Array.prototype.findLast"):
        assert bad not in js, bad
