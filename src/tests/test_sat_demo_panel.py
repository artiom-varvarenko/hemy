"""Stage settings (Sat 5 Dec 2026, hemy/demo.py): the staff page's switch for which model answers (local, api-8b,
api-70b) and which voice speaks (local, elevenlabs), GET/POST /api/staff/demo, kept in <HEMY_STATE>/demo.json and
applied at start; the speech forwarder adds "engine" and passes on X-Hemy-TTS-Engine. No network: every endpoint is
a fake (the models' _post, the voice service through httpx.MockTransport)."""
from __future__ import annotations

import asyncio
import json
import logging

import httpx
import pytest
from fastapi.testclient import TestClient

from hemy import demo as D
from hemy import llm as L
from hemy.engine import ReplayPorter
from test_engine import make_app
from test_sat_api_mode import KEY, MSG, Resp, chat_ok, fake

URL = "https://gateway.example.invalid/v1"
TOKEN = "stage-test-token-0123456789"
STAFF = {"x-hemy-staff": TOKEN}


@pytest.fixture
def keys(monkeypatch):
    monkeypatch.delenv("HEMY_LLM_PRIMARY", raising=False)
    monkeypatch.delenv("HEMY_LLM_API_ENV", raising=False)
    monkeypatch.delenv("HEMY_LLM_API_MODEL", raising=False)
    monkeypatch.delenv("HEMY_LLM_FALLBACK", raising=False)
    monkeypatch.setenv("KEERA_BASE_URL", URL)
    monkeypatch.setenv("KEERA_API_KEY", KEY)
    monkeypatch.setattr(L, "BREAKER_S", 30.0)
    yield


@pytest.fixture
def nokeys(monkeypatch):
    for k in ("HEMY_LLM_PRIMARY", "HEMY_LLM_API_ENV", "KEERA_BASE_URL", "KEERA_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    yield


def run(coro):
    return asyncio.run(coro)


class StagePorter(ReplayPorter):
    """The replay porter with a real (faked) model client, as the live porter has one."""

    def __init__(self, llm):
        self.llm = llm


def secret_free(text: str) -> bool:
    return KEY not in text and "gateway.example" not in text and "sk-" not in text


# ------------------------------------------------------------------------------------------ the model switch
def test_three_choices_each_send_to_their_endpoint(keys):
    llm = L.LLM("http://127.0.0.1:9/v1")
    assert llm._alt is None and llm.current_choice() == "local" and llm.route_status() is None
    local = fake(llm, chat_ok("A"))

    llm.set_choice("api-8b")
    api8 = fake(llm._alt, chat_ok("B"))
    r = run(llm.label(MSG, timeout=1.0))
    assert (r.ok, r.text, r.llm) == (True, "B", "api")
    assert api8[-1][1]["model"] == "apertus-v1-5-8b" and api8[-1][0].startswith(URL)
    assert api8[-1][1]["logprobs"] is True and api8[-1][1]["chat_template_kwargs"] == {"enable_thinking": False}

    llm.set_choice("api-70b")
    api70 = fake(llm._alt, chat_ok("C"))
    r = run(llm.label(MSG, timeout=1.0))
    assert (r.text, r.llm) == ("C", "api") and api70[-1][1]["model"] == "apertus-v1-5-70b"
    assert "thinking" not in api70[-1][1]["model"]
    st = llm.route_status()
    assert st["choice"] == "api-70b" and st["api"]["model"] == "apertus-v1-5-70b"
    assert st["last"]["llm"] == "api" and st["last"]["model"] == "apertus-v1-5-70b" and not st["last"]["fallback"]
    assert secret_free(json.dumps(st))

    llm.set_choice("local")
    n8, n70 = len(api8), len(api70)
    r = run(llm.label(MSG, timeout=1.0))
    assert r.text == "A" and len(local) == 1 and (len(api8), len(api70)) == (n8, n70)
    st = llm.route_status()
    assert st["primary"] == "local" and st["choice"] == "local" and st["last"]["llm"] == "local"


def test_api_choice_falls_back_to_the_laptop(keys):
    llm = L.LLM("http://127.0.0.1:9/v1")
    fake(llm, chat_ok("A"))
    llm.set_choice("api-70b")
    fake(llm._alt, Resp(500, {}))
    r = run(llm.chat(MSG, timeout=1.0, job="say"))
    assert (r.ok, r.llm) == (True, "local")
    assert llm.last_call["llm"] == "local" and llm.last_call["fallback"] is True


def test_switch_resets_breakers_and_keeps_a_running_call(keys):
    llm = L.LLM("http://127.0.0.1:9/v1")
    fake(llm, chat_ok("A"))
    llm.set_choice("api-8b")
    first = llm._alt
    fake(first, chat_ok("B"), delay=0.2)

    async def go():
        t = asyncio.create_task(llm.chat(MSG, timeout=2.0, job="phrase"))
        await asyncio.sleep(0.05)
        llm.set_choice("local")           # the running call keeps the API endpoint it started with
        return await t
    r = run(go())
    assert (r.text, r.llm) == ("B", "api") and llm._alt is None
    llm._down_until = 1e12
    first._down_until = 1e12
    llm.set_choice("api-8b")
    assert llm._alt is first and llm._down_until == 0 and first._down_until == 0   # same client, breakers reset


def test_api_choice_needs_the_key(nokeys):
    llm = L.LLM("http://127.0.0.1:9/v1")
    ok, why = L.api_ready()
    assert not ok and "HEMY_LLM_API_ENV" in why
    with pytest.raises(ValueError):
        llm.set_choice("api-8b")
    with pytest.raises(ValueError):
        llm.set_choice("api-70b-thinking")
    assert llm._alt is None and llm.choice is None


def test_api_ready_reads_the_key_file_quietly(nokeys, monkeypatch, tmp_path, caplog):
    f = tmp_path / "gateway.env"
    f.write_text(f"KEERA_BASE_URL={URL}\nKEERA_API_KEY={KEY}\n", encoding="utf-8")
    monkeypatch.setenv("HEMY_LLM_API_ENV", str(f))
    caplog.set_level(logging.DEBUG)
    assert L.api_ready() == (True, "")
    llm = L.LLM("http://127.0.0.1:9/v1")
    llm.set_choice("api-8b")
    assert llm._alt.api_key == KEY and llm._alt.base_url == URL
    monkeypatch.setenv("HEMY_LLM_API_ENV", str(tmp_path / "missing.env"))
    ok, why = L.api_ready()
    assert not ok and "cannot be read" in why
    assert secret_free(caplog.text)


# ------------------------------------------------------------------------------------------ the routes
def staff_app(tmp_path, llm=None, **kw):
    return make_app(tmp_path, porter=StagePorter(llm or L.LLM("http://127.0.0.1:9/v1")), staff_token=TOKEN, **kw)


def test_routes_need_the_staff_token(keys, tmp_path):
    with TestClient(staff_app(tmp_path)) as c:
        assert c.get("/api/staff/demo").status_code == 401
        assert c.post("/api/staff/demo", json={"llm": "api-8b"}).status_code == 401
        assert c.get("/api/staff/demo", headers=STAFF).status_code == 200
    assert not (tmp_path / "state" / D.FILE).exists()


def test_default_is_todays_behaviour_and_get_writes_nothing(keys, tmp_path):
    llm = L.LLM("http://127.0.0.1:9/v1")
    with TestClient(staff_app(tmp_path, llm)) as c:
        d = c.get("/api/staff/demo", headers=STAFF).json()
        assert d["llm"]["choice"] == "local" and d["llm"]["answering"] is None
        assert [x["id"] for x in d["llm"]["choices"]] == ["local", "api-8b", "api-70b"]
        assert all(x["available"] for x in d["llm"]["choices"])
        assert d["voice"]["choice"] == "local" and d["voice"]["last_engine"] is None
        assert set(d["voice"]["langs"]) == {"local", "elevenlabs"}
        assert "llm_route" not in c.get("/api/health").json()
    assert llm.choice is None and llm._alt is None
    assert not (tmp_path / "state" / D.FILE).exists()


def test_switch_is_stored_and_applied_at_start(keys, tmp_path, monkeypatch):
    llm = L.LLM("http://127.0.0.1:9/v1")
    with TestClient(staff_app(tmp_path, llm)) as c:
        d = c.post("/api/staff/demo", json={"llm": "api-70b"}, headers=STAFF).json()
        assert d["llm"]["choice"] == "api-70b" and llm._alt.model == "apertus-v1-5-70b"
        assert d["llm"]["answering"]["choice"] == "api-70b"
        h = c.get("/api/health").json()
        assert h["llm_route"]["primary"] == "api" and h["llm_route"]["api"]["model"] == "apertus-v1-5-70b"
        assert secret_free(json.dumps(d)) and secret_free(json.dumps(h))
    assert json.loads((tmp_path / "state" / D.FILE).read_text()) == {"llm": "api-70b"}
    # a restart: the stored choice wins over HEMY_LLM_PRIMARY
    monkeypatch.setenv("HEMY_LLM_PRIMARY", "api")
    llm2 = L.LLM("http://127.0.0.1:9/v1")
    assert llm2._alt.model == "apertus-v1-5-8b"
    with TestClient(staff_app(tmp_path, llm2)) as c:
        assert c.get("/api/staff/demo", headers=STAFF).json()["llm"]["choice"] == "api-70b"
        assert llm2._alt.model == "apertus-v1-5-70b"
        c.post("/api/staff/demo", json={"llm": "local"}, headers=STAFF)
    llm3 = L.LLM("http://127.0.0.1:9/v1")
    with TestClient(staff_app(tmp_path, llm3)):
        assert llm3._alt is None and llm3.current_choice() == "local"


def test_bad_or_unavailable_choices_are_refused(nokeys, tmp_path):
    llm = L.LLM("http://127.0.0.1:9/v1")
    with TestClient(staff_app(tmp_path, llm)) as c:
        d = c.get("/api/staff/demo", headers=STAFF).json()
        api = [x for x in d["llm"]["choices"] if x["id"] != "local"]
        assert all(not x["available"] and x["why_not"] for x in api)
        r = c.post("/api/staff/demo", json={"llm": "api-8b"}, headers=STAFF)
        assert r.status_code == 409 and "HEMY_LLM_API_ENV" in r.json()["message"]
        assert c.post("/api/staff/demo", json={"llm": "gpt"}, headers=STAFF).status_code == 400
        assert c.post("/api/staff/demo", json={"colour": "red"}, headers=STAFF).status_code == 400
        assert c.post("/api/staff/demo", json={"voice": "robot"}, headers=STAFF).status_code == 400
    assert llm._alt is None and not (tmp_path / "state" / D.FILE).exists()


def test_replay_server_offers_no_model_choice(keys, tmp_path):
    with TestClient(make_app(tmp_path, staff_token=TOKEN)) as c:
        d = c.get("/api/staff/demo", headers=STAFF).json()
        assert d["llm"]["choice"] == "local" and not any(x["available"] for x in d["llm"]["choices"])
        assert c.post("/api/staff/demo", json={"llm": "local"}, headers=STAFF).status_code == 409


# ------------------------------------------------------------------------------------------ the voice
WAV = b"RIFF\x24\x00\x00\x00WAVEfmt " + b"\x00" * 28


class FakeVoice:
    """The voice service's side of the contract (points 2 to 4)."""

    def __init__(self, ready=True, fallback=False, up=True):
        self.ready, self.fallback, self.up = ready, fallback, up
        self.bodies: list[dict] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if not self.up:
            raise httpx.ConnectError("refused", request=request)
        if request.url.path == "/api/voice/health":
            return httpx.Response(200, json={
                "ok": True, "tts_ok": True, "tts_langs": ["en", "de", "fr", "it", "ru", "uk"],
                "engines": {"piper": {"langs": ["en", "de", "fr", "it", "ru", "uk"]},
                            "elevenlabs": {"ready": self.ready, "langs": ["en", "de", "fr", "it", "ru", "uk"],
                                           "why_not": "" if self.ready else "No ElevenLabs key on the voice service."}}})
        if request.url.path == "/api/voice/tts":
            b = json.loads(request.content)
            self.bodies.append(b)
            eng = b.get("engine") if b.get("engine") in ("piper", "elevenlabs") else "piper"
            if self.fallback:
                eng = "piper"
            return httpx.Response(200, content=WAV, headers={"content-type": "audio/wav", "cache-control": "no-store",
                                                            "x-hemy-tts-cache": "miss", "x-hemy-tts-engine": eng})
        return httpx.Response(404, json={"error": "not_found"})


@pytest.fixture
def voice(monkeypatch):
    fv = FakeVoice()
    real = httpx.AsyncClient

    def client(*a, **k):
        k["transport"] = httpx.MockTransport(fv)
        return real(*a, **k)
    monkeypatch.setattr(D.httpx, "AsyncClient", client)
    monkeypatch.setenv("HEMY_VOICE_ANSWERS", "on")
    monkeypatch.setenv("HEMY_SPEAK", "on")
    monkeypatch.setattr(D, "VOICE_HEALTH_S", 0.0)
    yield fv


def test_forwarder_adds_the_engine_and_passes_the_header(keys, voice, tmp_path):
    with TestClient(staff_app(tmp_path)) as c:
        # a page cannot choose the engine: the stored choice decides (local -> piper)
        r = c.post("/api/voice/tts", json={"text": "Good evening.", "lang": "en", "engine": "elevenlabs"})
        assert r.status_code == 200 and r.content == WAV and r.headers["x-hemy-tts-engine"] == "piper"
        assert r.headers["content-type"] == "audio/wav" and r.headers["x-hemy-tts-cache"] == "miss"
        assert voice.bodies[-1] == {"text": "Good evening.", "lang": "en", "engine": "piper"}

        d = c.post("/api/staff/demo", json={"voice": "elevenlabs"}, headers=STAFF).json()
        assert d["voice"]["choice"] == "elevenlabs" and d["voice"]["langs"]["elevenlabs"][-2:] == ["ru", "uk"]
        r = c.post("/api/voice/tts", json={"text": "Добрый вечер.", "lang": "ru"})
        assert r.headers["x-hemy-tts-engine"] == "elevenlabs" and voice.bodies[-1]["engine"] == "elevenlabs"
        v = c.get("/api/staff/demo", headers=STAFF).json()["voice"]
        assert v["last_engine"] == "elevenlabs" and v["fallback"] is False and v["speaking"] is True

        voice.fallback = True   # ElevenLabs did not answer: the voice service spoke with Piper and says so
        r = c.post("/api/voice/tts", json={"text": "Добрий вечір.", "lang": "uk"})
        assert r.headers["x-hemy-tts-engine"] == "piper"
        v = c.get("/api/staff/demo", headers=STAFF).json()["voice"]
        assert v["last_engine"] == "piper" and v["fallback"] is True
        assert "Добрий" not in json.dumps(v, ensure_ascii=False)   # no spoken text in the panel's data
    assert json.loads((tmp_path / "state" / D.FILE).read_text()) == {"voice": "elevenlabs"}
    with TestClient(staff_app(tmp_path)) as c:   # kept after a restart
        c.post("/api/voice/tts", json={"text": "Hello.", "lang": "en"})
        assert voice.bodies[-1]["engine"] == "elevenlabs"


def test_elevenlabs_not_ready_or_voice_service_down(keys, voice, tmp_path):
    voice.ready = False
    with TestClient(staff_app(tmp_path)) as c:
        d = c.get("/api/staff/demo", headers=STAFF).json()
        el = [x for x in d["voice"]["choices"] if x["id"] == "elevenlabs"][0]
        assert not el["available"] and "key" in el["why_not"]
        r = c.post("/api/staff/demo", json={"voice": "elevenlabs"}, headers=STAFF)
        assert r.status_code == 409 and r.json()["message"] == el["why_not"]
        voice.up = False
        d = c.get("/api/staff/demo", headers=STAFF).json()
        el = [x for x in d["voice"]["choices"] if x["id"] == "elevenlabs"][0]
        assert not el["available"] and "not reachable" in el["why_not"]
        assert d["voice"]["langs"] == {"local": [], "elevenlabs": []} and d["voice"]["reachable"] is False
        assert [x for x in d["voice"]["choices"] if x["id"] == "local"][0]["available"]   # going back stays possible
        r = c.post("/api/voice/tts", json={"text": "Hello.", "lang": "en"})
        assert r.status_code == 503 and r.json()["error"] == "voice_offline"
        assert c.post("/api/staff/demo", json={"voice": "local"}, headers=STAFF).status_code == 200


def test_no_speech_route_without_voice_answers(keys, tmp_path, monkeypatch):
    monkeypatch.setenv("HEMY_VOICE_ANSWERS", "off")
    with TestClient(staff_app(tmp_path)) as c:
        assert c.post("/api/voice/tts", json={"text": "Hello.", "lang": "en"}).status_code == 404
        d = c.get("/api/staff/demo", headers=STAFF).json()
        assert not any(x["available"] for x in d["voice"]["choices"]) and d["voice"]["speaking"] is False
