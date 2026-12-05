"""Voice service, 5 Dec 2026 (stage switch): the ElevenLabs engine beside Piper, the fallback to Piper, the cache, the
X-Hemy-TTS-Engine header, health's "engines", and the Russian and Ukrainian voices. No network: Piper and ElevenLabs
are one httpx.MockTransport (tests.test_voice.FakeNet plus a fake ElevenLabs).

Run from src/:   ../.venv/bin/python -m pytest tests/test_sat_voice_engines.py -q -p no:cacheprovider
"""
from __future__ import annotations

import asyncio
import json
import logging
import struct

import pytest

pytest.importorskip("numpy")
pytest.importorskip("python_multipart")
httpx = pytest.importorskip("httpx")
from fastapi.testclient import TestClient  # noqa: E402

from tests.test_voice import FakeNet, make  # noqa: E402
from hemy.voice import eleven as eleven_mod  # noqa: E402
from hemy.voice.settings import VOICES, VoiceSettings  # noqa: E402

KEY = "sk-test-NEVER-SHOWN-0123456789"


class Net(FakeNet):
    """FakeNet (Piper) plus ElevenLabs' text-to-speech route."""

    def __init__(self):
        super().__init__()
        self.eleven_mode = "ok"          # ok | 401 | timeout | down | json
        self.eleven_calls: list[tuple[dict, dict, dict]] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if "/v1/text-to-speech/" in request.url.path:
            body = json.loads(request.content)
            self.eleven_calls.append((body, dict(request.url.params), dict(request.headers)))
            if self.eleven_mode == "timeout":
                raise httpx.ReadTimeout("slow", request=request)
            if self.eleven_mode == "down":
                raise httpx.ConnectError("refused", request=request)
            if self.eleven_mode == "401":
                return httpx.Response(401, json={"detail": {"status": "invalid_api_key", "message": "bad"}})
            if self.eleven_mode == "json":
                return httpx.Response(200, json={"oops": True})
            return httpx.Response(200, content=b"\x01\x00" * 22050, headers={"content-type": "audio/pcm"})
        return super().__call__(request)


def _app(tmp_path, key: str | None = KEY, **kw):
    env = None
    if key is not None:
        env = tmp_path / "elevenlabs.env"
        env.write_text(f"ELEVENLABS_API_KEY={key}\nELEVENLABS_BASE_URL=https://api.elevenlabs.io\n")
    net = Net()
    app, svc, _ = make(net, eleven_env=env, **kw)
    return app, svc, net


def _tts(c, text, lang="en", engine=None):
    body = {"text": text, "lang": lang}
    if engine is not None:
        body["engine"] = engine
    return c.post("/api/voice/tts", json=body)


def test_without_an_engine_field_piper_speaks_and_the_header_says_so(tmp_path):
    app, svc, net = _app(tmp_path)
    with TestClient(app) as c:
        for engine in (None, "piper", "nonsense"):
            r = _tts(c, "Good evening.", engine=engine)
            assert r.status_code == 200 and r.headers["x-hemy-tts-engine"] == "piper"
    assert net.eleven_calls == []


def test_elevenlabs_speaks_in_todays_wav_format_with_the_films_voice(tmp_path, caplog):
    caplog.set_level(logging.INFO, logger="hemy.voice")
    app, svc, net = _app(tmp_path)
    with TestClient(app) as c:
        r = _tts(c, "Good evening. I am Hemy.", engine="elevenlabs")
        assert r.status_code == 200 and r.headers["x-hemy-tts-engine"] == "elevenlabs"
        assert r.headers["content-type"] == "audio/wav" and r.content[:4] == b"RIFF"
        assert struct.unpack("<IHHIIHH", r.content[16:36])[1:4] == (1, 1, 22050)     # PCM, mono, 22 050 Hz
        body, params, headers = net.eleven_calls[0]
        assert body["text"] == "Good evening. I am Hemy." and body["model_id"] == "eleven_v4_turbo"
        assert body["language_code"] == "en" and body["voice_settings"]["stability"] == 0.5
        assert params == {"output_format": "pcm_22050"} and headers["xi-api-key"] == KEY
        assert set(body) == {"text", "model_id", "voice_settings", "language_code"}   # nothing else is sent
        h = c.get("/api/voice/health").json()
        assert h["engines"]["elevenlabs"]["ready"] is True and h["tts_last_engine"] == "elevenlabs"
        assert h["engines"]["elevenlabs"]["langs"] == ["en", "de", "fr", "it", "ru", "uk", "es", "pt", "nl", "pl", "tr"]
        assert h["engines"]["piper"]["langs"] == list(VOICES)
    log = "\n".join(caplog.messages)
    assert "chars=24" in log and "Good evening" not in log and KEY not in log


def test_cache_per_engine_language_and_text(tmp_path):
    app, svc, net = _app(tmp_path)
    with TestClient(app) as c:
        assert _tts(c, "Welcome.", engine="elevenlabs").headers["x-hemy-tts-cache"] == "miss"
        r = _tts(c, "Welcome.", engine="elevenlabs")
        assert r.headers["x-hemy-tts-cache"] == "hit" and r.headers["x-hemy-tts-engine"] == "elevenlabs"
        _tts(c, "Welcome.", lang="de", engine="elevenlabs")
        assert len(net.eleven_calls) == 2
        assert _tts(c, "Welcome.", engine="piper").headers["x-hemy-tts-engine"] == "piper"


@pytest.mark.parametrize("mode", ["401", "timeout", "down", "json"])
def test_a_failure_lets_piper_speak_the_same_line_and_is_remembered_for_30_s(tmp_path, mode, caplog):
    caplog.set_level(logging.INFO, logger="hemy.voice")
    app, svc, net = _app(tmp_path)
    net.eleven_mode = mode
    with TestClient(app) as c:
        r = _tts(c, "Which room are you staying in?", engine="elevenlabs")
        assert r.status_code == 200 and r.headers["x-hemy-tts-engine"] == "piper"
        assert net.bodies("/synthesize")[-1]["text"] == "Which room are you staying in?"
        r = _tts(c, "Thank you.", engine="elevenlabs")
        assert r.headers["x-hemy-tts-engine"] == "piper" and len(net.eleven_calls) == 1   # no second wait
        h = c.get("/api/voice/health")
        e = h.json()["engines"]["elevenlabs"]
        assert e["ready"] is False and e["why_not"] and KEY not in h.text
        svc.eleven.failed_until = 0.0                                                # 30 s later
        net.eleven_mode = "ok"
        assert _tts(c, "Thank you.", engine="elevenlabs").headers["x-hemy-tts-engine"] == "elevenlabs"
    assert KEY not in "\n".join(caplog.messages)


def test_the_time_limit_is_about_3_s_for_a_normal_line(tmp_path):
    app, svc, net = _app(tmp_path)
    assert svc.eleven.time_limit("x" * 100) == 3.0 and svc.eleven.time_limit("x" * 380) <= 6.0


def test_not_ready_without_the_setting_or_without_a_key(tmp_path):
    for key in (None, ""):
        app, svc, net = _app(tmp_path, key=key)
        with TestClient(app) as c:
            e = c.get("/api/voice/health").json()["engines"]["elevenlabs"]
            assert e["ready"] is False and "HEMY_ELEVENLABS_ENV" in e["why_not"]
            r = _tts(c, "Good evening.", engine="elevenlabs")
            assert r.status_code == 200 and r.headers["x-hemy-tts-engine"] == "piper"
        assert net.eleven_calls == []


def test_russian_and_ukrainian_by_piper_and_by_elevenlabs(tmp_path):
    app, svc, net = _app(tmp_path)
    with TestClient(app) as c:
        assert _tts(c, "Добрый вечер.", lang="ru").headers["x-hemy-tts-engine"] == "piper"
        assert _tts(c, "Добрий вечір.", lang="uk").status_code == 200
        ru, uk = net.bodies("/synthesize")[-2:]
        assert ru["voice"] == "ru_RU-dmitri-medium" and "speaker_id" not in ru
        assert uk["voice"] == "uk_UA-ukrainian_tts-medium" and uk["speaker_id"] == 2
        r = _tts(c, "Добрий вечір.", lang="uk", engine="elevenlabs")
        assert r.headers["x-hemy-tts-engine"] == "elevenlabs"
        assert [b["language_code"] for b, _, _ in net.eleven_calls if b["text"] == "Добрий вечір."] == ["uk"]


def test_a_language_without_a_voice_answers_no_voice_and_a_bad_code_bad_field(tmp_path):
    app, svc, net = _app(tmp_path)
    with TestClient(app) as c:
        # 5 Dec 13:45: Spanish is one of the five languages only the cloud engine speaks (ELEVEN_LANGS, for the
        # "say hello in your language" opening): silent with the local voices, spoken by the cloud engine.
        # Japanese has a voice in neither engine.
        r = _tts(c, "Buenas noches.", lang="es", engine="piper")
        assert (r.status_code, r.json()["error"], r.json()["lang"]) == (422, "no_voice", "es")
        r = _tts(c, "Buenas noches.", lang="es", engine="elevenlabs")
        assert r.status_code == 200 and r.headers["x-hemy-tts-engine"] == "elevenlabs"
        assert net.eleven_calls[-1][0]["language_code"] == "es"
        for engine in ("piper", "elevenlabs"):
            r = _tts(c, "Konbanwa.", lang="ja", engine=engine)
            assert (r.status_code, r.json()["error"], r.json()["lang"]) == (422, "no_voice", "ja")
        for bad in ("EN", "english", None, 3):
            assert _tts(c, "Hello.", lang=bad).json()["error"] == "bad_field"


def test_choosing_elevenlabs_warms_the_lines_spoken_recently(tmp_path):
    app, svc, net = _app(tmp_path)
    with TestClient(app) as c:
        for t in ("Good evening, I am Hemy.", "Which room are you staying in?"):
            _tts(c, t)
        _tts(c, "Thank you.", engine="elevenlabs")
        for _ in range(100):
            if len(net.eleven_calls) >= 3:
                break
            c.get("/api/voice/health")
        sent = sorted(b["text"] for b, _, _ in net.eleven_calls)
        assert sent == ["Good evening, I am Hemy.", "Thank you.", "Which room are you staying in?"]
        r = _tts(c, "Good evening, I am Hemy.", engine="elevenlabs")
        assert r.headers["x-hemy-tts-cache"] == "hit" and r.headers["x-hemy-tts-engine"] == "elevenlabs"


def test_settings_read_the_key_path_and_the_voice_from_the_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("HEMY_ELEVENLABS_ENV", str(tmp_path / "k.env"))
    monkeypatch.setenv("HEMY_ELEVENLABS_SETTINGS", '{"stability": 0.4}')
    s = VoiceSettings.from_env()
    assert s.eleven_env == tmp_path / "k.env" and s.eleven_settings == {"stability": 0.4}
    assert s.eleven_voice_id == "cgSgspJ2msm6clMCkdW9" and s.eleven_model == "eleven_v4_turbo"   # 5 Dec 13:45: a younger voice
    monkeypatch.delenv("HEMY_ELEVENLABS_ENV")
    assert VoiceSettings.from_env().eleven_env is None


def test_wav_header_matches_the_pcm():
    wav = eleven_mod.wav_from_pcm(b"\x00\x00" * 100)
    assert wav[:4] == b"RIFF" and len(wav) == 244 and struct.unpack("<I", wav[40:44])[0] == 200
    asyncio.run(asyncio.sleep(0))


def test_one_request_per_line_while_it_is_on_its_way(tmp_path):
    env = tmp_path / "k.env"
    env.write_text(f"ELEVENLABS_API_KEY={KEY}\n")
    net = Net()
    el = eleven_mod.ElevenTTS(VoiceSettings(eleven_env=env), transport=httpx.MockTransport(net))

    async def go():
        return await asyncio.gather(el.synthesize("Good evening.", "en"), el.synthesize("Good evening.", "en"))
    (a, ca), (b, cb) = asyncio.run(go())
    assert a == b and len(net.eleven_calls) == 1 and sorted([ca, cb]) == [False, True]


def test_elevenlabs_is_raised_to_the_loudness_of_piper_without_clipping():
    import numpy as np
    quiet = (np.sin(np.arange(22050) / 5.0) * 3000).astype("<i2")
    out = np.frombuffer(eleven_mod.level_to_piper(quiet.tobytes()), dtype="<i2").astype(float)
    assert 4000 < np.sqrt(np.mean(out ** 2)) < 5000 and np.max(np.abs(out)) <= 0.95 * 32767 + 1
    loud = (np.sin(np.arange(22050) / 5.0) * 30000).astype("<i2").tobytes()
    assert eleven_mod.level_to_piper(loud) == loud


def test_health_checks_the_key_and_the_characters_left_without_sending_text(tmp_path):
    app, svc, net = _app(tmp_path)
    seen = []

    def plan(request):
        if request.url.path == "/v1/user/subscription":
            seen.append(dict(request.headers))
            if net.eleven_mode == "401":
                return httpx.Response(401, json={"detail": {"status": "invalid_api_key"}})
            return httpx.Response(200, json={"character_count": 1000, "character_limit": 5000})
        return net(request)
    svc.eleven.transport = httpx.MockTransport(plan)
    with TestClient(app) as c:
        c.get("/api/voice/health")
        for _ in range(100):
            if svc.eleven.key_ok is not None:
                break
            c.get("/api/voice/health")
        h = c.get("/api/voice/health")
        assert h.json()["engines"]["elevenlabs"]["chars_left"] == 4000 and KEY not in h.text
        assert seen and seen[0]["xi-api-key"] == KEY
        net.eleven_mode = "401"
        svc.eleven._check_at = -1e9
        c.get("/api/voice/health")
        for _ in range(100):
            if svc.eleven.key_ok is False:
                break
            c.get("/api/voice/health")
        e = c.get("/api/voice/health").json()["engines"]["elevenlabs"]
        assert e["ready"] is False and "refused the key" in e["why_not"]
        assert _tts(c, "Good evening.", engine="elevenlabs").headers["x-hemy-tts-engine"] == "piper"


def test_a_slow_answer_is_cut_at_the_limit_and_piper_speaks(tmp_path):
    import time as _t
    env = tmp_path / "k.env"
    env.write_text(f"ELEVENLABS_API_KEY={KEY}\n")
    net = Net()

    async def slow(request):
        if "/v1/text-to-speech/" in request.url.path:
            await asyncio.sleep(3.0)                 # slower than the limit, though every read would be in time
        return net(request)
    from hemy.voice.eleven import ElevenTTS, Speech
    from hemy.voice.tts import TTS
    sp = Speech(TTS("http://piper", transport=httpx.MockTransport(slow)),
                ElevenTTS(VoiceSettings(eleven_env=env, eleven_timeout_s=0.5), transport=httpx.MockTransport(slow)))
    t0 = _t.perf_counter()
    wav, cached, used = asyncio.run(sp.speak("Good evening.", "en", "elevenlabs"))
    assert used == "piper" and wav[:4] == b"RIFF" and _t.perf_counter() - t0 < 1.5


# ---- 5 Dec 13:15: the line's own script decides the voice (a Russian answer was read aloud as gibberish)
def test_spoken_lang_follows_the_script_of_the_line():
    from hemy.voice.eleven import spoken_lang
    ru = "В отеле нет бассейна. Сауна и парная открыты."
    assert spoken_lang(ru, "en") == "ru"                      # never the English voice for Cyrillic text
    assert spoken_lang(ru, "de") == "ru"
    assert spoken_lang(ru, "ru") == "ru"
    assert spoken_lang("Завтрак подают в зале Rheinsaal на первом этаже: 06:30-10:00.", "en") == "ru"   # Latin names inside
    assert spoken_lang("Сніданок подають у залі Rheinsaal.", "en") == "uk"                               # і decides
    assert spoken_lang("Сніданок подають у залі Rheinsaal.", "ru") == "uk"
    assert spoken_lang("Это завтрак.", "uk") == "ru"                                                     # э decides
    assert spoken_lang("Ресторан поруч.", "uk") == "uk"            # no deciding letter: the given code of the two
    assert spoken_lang("Ресторан поруч.", "ru") == "ru"
    assert spoken_lang("Ресторан поруч.", "en") == "ru"
    assert spoken_lang("Breakfast is served in the Rheinsaal.", "ru") == "en"   # never a Cyrillic voice for Latin text
    assert spoken_lang("Breakfast is served in the Rheinsaal.", "en") == "en"
    assert spoken_lang("Das Frühstück gibt es im Rheinsaal.", "de") == "de"
    assert spoken_lang("06:30-10:00", "fr") == "fr"                                                      # no letters


def test_russian_is_not_taken_for_ukrainian():
    from hemy import assistant as A
    for q in ("Я потерял ключ", "У вас есть бассейн?", "Мне нужен ключ", "Какой у вас пароль от вайфая", "Ключ",
              "Во сколько завтрак", "Где ресторан"):
        assert A.message_lang(q, "en", "text") == "ru", q
        assert A.message_lang(q, "en", "voice", "ru") == "ru", q
        assert A.message_lang(q, "en", "voice", "en") == "ru", q
    for q in ("Я загубив ключ", "У вас є басейн?", "Можна ключ?", "Дякую", "Де ресторан", "Коли сніданок?"):
        assert A.message_lang(q, "en", "text") == "uk", q
        assert A.message_lang(q, "en", "voice", "uk") == "uk", q
