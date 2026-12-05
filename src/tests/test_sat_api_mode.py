"""Two models (Sat 5 Dec 2026): HEMY_LLM_PRIMARY=api sends every Apertus call to the event's API first and to the
laptop's llama.cpp when the API does not answer usably; local (the default) is the behaviour before. No network:
each endpoint's _post is replaced by a fake."""
from __future__ import annotations

import asyncio
import json
import logging
import time
import types

import pytest

from hemy import api as hemy_api
from hemy import config
from hemy import llm as L

KEY = "sk-test-not-a-real-key-123"


class Resp:
    def __init__(self, status: int, data: dict | None = None):
        self.status_code = status
        self._d = data or {}
        self.text = json.dumps(self._d)

    def json(self):
        return self._d


def chat_ok(content: str, top: list | None = None) -> Resp:
    ch = {"message": {"content": content}, "finish_reason": "stop"}
    if top:
        ch["logprobs"] = {"content": [{"token": top[0][0], "top_logprobs": [{"token": t, "logprob": lp}
                                                                             for t, lp in top]}]}
    return Resp(200, {"choices": [ch], "usage": {"prompt_tokens": 10, "completion_tokens": 1}})


def fake(ep: L.LLM, answer, delay: float = 0.0, log_bodies: list | None = None):
    """answer: a Resp, an exception, or a function (url, body) -> Resp."""
    calls = []

    async def _post(url, body):
        calls.append((url, body))
        if log_bodies is not None:
            log_bodies.append((url, body))
        if delay:
            await asyncio.sleep(delay)
        if isinstance(answer, Exception):
            raise answer
        return answer(url, body) if callable(answer) else answer
    ep._post = _post
    return calls


@pytest.fixture
def api_env(monkeypatch):
    monkeypatch.setenv("HEMY_LLM_PRIMARY", "api")
    monkeypatch.setenv("KEERA_BASE_URL", "https://gateway.example.invalid/v1")
    monkeypatch.setenv("KEERA_API_KEY", KEY)
    monkeypatch.delenv("HEMY_LLM_API_ENV", raising=False)
    monkeypatch.delenv("HEMY_LLM_FALLBACK", raising=False)
    monkeypatch.delenv("HEMY_LLM_API_MODEL", raising=False)
    monkeypatch.setattr(L, "BREAKER_S", 30.0)
    yield


def run(coro):
    return asyncio.run(coro)


MSG = [{"role": "system", "content": "Answer with one letter."}, {"role": "user", "content": "invented question"}]


# ------------------------------------------------------------------------------------------ settings
def test_default_is_local_only(monkeypatch):
    monkeypatch.delenv("HEMY_LLM_PRIMARY", raising=False)
    monkeypatch.setenv("KEERA_BASE_URL", "https://gateway.example.invalid/v1")
    monkeypatch.setenv("KEERA_API_KEY", KEY)
    llm = L.LLM("http://127.0.0.1:9/v1", "apertus")
    assert not llm.routed and llm.route_status() is None
    calls = fake(llm, chat_ok("A"))
    res = run(llm.chat(MSG, max_tokens=4, timeout=1.0, job="label"))
    assert res.ok and res.text == "A" and res.llm == ""     # one endpoint: nothing new on the result
    assert calls and calls[0][0].startswith("http://127.0.0.1:9/v1")
    assert L.last_llm.get() is None


def test_settings_registered_and_defaults():
    for name, default in (("HEMY_LLM_PRIMARY", "local"), ("HEMY_LLM_FALLBACK", "on"),
                          ("HEMY_LLM_API_MODEL", "apertus-v1-5-8b"), ("HEMY_LLM_API_ENV", ""),
                          ("HEMY_LLM_FALLBACK_SHARE", "0.5")):
        assert config.PASS_SETTINGS[name].default == default
    # the key and the address are never settings (the staff page lists every setting's value)
    assert not any("KEY" in n or "URL" in n for n in config.PASS_SETTINGS if n.startswith("HEMY_LLM"))


def test_api_without_key_means_local(monkeypatch):
    monkeypatch.setenv("HEMY_LLM_PRIMARY", "api")
    monkeypatch.delenv("KEERA_API_KEY", raising=False)
    monkeypatch.delenv("KEERA_BASE_URL", raising=False)
    monkeypatch.delenv("HEMY_LLM_API_ENV", raising=False)
    assert not L.LLM("http://127.0.0.1:9/v1").routed


def test_key_from_env_file(monkeypatch, tmp_path, caplog):
    f = tmp_path / "gateway.env"
    f.write_text(f"KEERA_BASE_URL=https://gw.example.invalid\nKEERA_API_KEY='{KEY}'\n")
    monkeypatch.setenv("HEMY_LLM_PRIMARY", "api")
    monkeypatch.delenv("KEERA_API_KEY", raising=False)
    monkeypatch.delenv("KEERA_BASE_URL", raising=False)
    monkeypatch.setenv("HEMY_LLM_API_ENV", str(f))
    caplog.set_level(logging.DEBUG)
    llm = L.LLM("http://127.0.0.1:9/v1")
    assert llm.routed and llm._alt.base_url == "https://gw.example.invalid/v1" and llm._alt.api_key == KEY
    st = llm.route_status()
    assert st["primary"] == "api" and st["fallback"] == "local" and st["api"]["model"] == "apertus-v1-5-8b"
    blob = json.dumps(st) + caplog.text
    assert KEY not in blob and "gw.example" not in blob


# ------------------------------------------------------------------------------------------ routing
def test_api_answers_first(api_env):
    llm = L.LLM("http://127.0.0.1:9/v1")
    a = fake(llm._alt, chat_ok("B", [("B", -0.1), ("A", -2.0)]))
    loc = fake(llm, chat_ok("A"))
    res = run(llm.label(MSG, timeout=1.0, job="label"))
    assert res.ok and res.text == "B" and res.llm == "api" and not loc
    assert res.top and res.top[0]["token"] == "B"                   # logprobs come back from the API
    body = a[0][1]
    assert body["model"] == "apertus-v1-5-8b" and body["chat_template_kwargs"] == {"enable_thinking": False}
    st = llm.route_status()
    assert st["api"]["last_ok"] is True and st["local"]["last_ok"] is None


def test_api_timeout_goes_to_local_within_bound(api_env):
    llm = L.LLM("http://127.0.0.1:9/v1")
    fake(llm._alt, chat_ok("B"), delay=5.0)
    fake(llm, chat_ok("A"), delay=0.05)
    t0 = time.perf_counter()
    res = run(llm.label(MSG, timeout=0.4, job="label"))
    dt = time.perf_counter() - t0
    assert res.ok and res.text == "A" and res.llm == "local"
    assert dt < 0.4 * 1.5 + 0.15                                    # never two full limits
    st = llm.route_status()
    assert st["api"]["last_ok"] is False and st["api"]["breaker_open"] is True and st["local"]["last_ok"] is True


def test_slow_both_is_bounded(api_env):
    llm = L.LLM("http://127.0.0.1:9/v1")
    fake(llm._alt, chat_ok("B"), delay=5.0)
    fake(llm, chat_ok("A"), delay=5.0)
    t0 = time.perf_counter()
    res = run(llm.chat(MSG, timeout=0.4, job="info"))
    assert not res.ok and time.perf_counter() - t0 < 0.4 * 1.5 + 0.15


def test_api_error_or_empty_goes_to_local(api_env):
    for bad in (Resp(500, {"error": "x"}), chat_ok("   "), chat_ok("<|inner_prefix|>thinking that never ends")):
        llm = L.LLM("http://127.0.0.1:9/v1")
        fake(llm._alt, bad)
        fake(llm, chat_ok("A"))
        res = run(llm.chat(MSG, timeout=1.0, job="say"))
        assert res.ok and res.text == "A" and res.llm == "local"


def test_open_breaker_skips_primary_and_both_open_is_code(api_env):
    llm = L.LLM("http://127.0.0.1:9/v1")
    a = fake(llm._alt, chat_ok("B"))
    fake(llm, chat_ok("A"))
    llm._alt._down_until = time.monotonic() + 30
    res = run(llm.chat(MSG, timeout=1.0, job="label"))
    assert res.llm == "local" and not a
    llm._down_until = time.monotonic() + 30
    res = run(llm.chat(MSG, timeout=1.0, job="label"))
    assert not res.ok and res.error.startswith("skipped") and res.llm == "none"


def test_primary_trips_on_info_and_choose_too(api_env):
    """The primary's timeouts send the next calls to the other model (not to keyword rules), so every job but the
    report trips the API's own breaker; the local model keeps NO_TRIP_JOBS."""
    llm = L.LLM("http://127.0.0.1:9/v1")
    fake(llm._alt, chat_ok("B"), delay=5.0)
    fake(llm, chat_ok("A"), delay=5.0)
    run(llm.chat(MSG, timeout=0.2, job="info"))
    assert llm._alt._down_until > time.monotonic() and llm._down_until == 0.0


def test_fallback_off_is_api_alone(api_env, monkeypatch):
    monkeypatch.setenv("HEMY_LLM_FALLBACK", "off")
    llm = L.LLM("http://127.0.0.1:9/v1")
    fake(llm._alt, Resp(500, {}))
    loc = fake(llm, chat_ok("A"))
    res = run(llm.chat(MSG, timeout=1.0, job="say"))
    assert not res.ok and not loc and llm.route_status()["fallback"] == "off"


# ------------------------------------------------------------------------------------------ answers
def test_strip_reasoning():
    s = L.strip_reasoning
    assert s("A") == "A" and s("  plain text ") == "  plain text "     # no marker: unchanged
    assert s("<|inner_prefix|>let me think<|inner_suffix|>B") == "B"
    assert s("<|inner_prefix|>still thinking") == ""
    assert s("<think>hmm</think> NONE") == "NONE"
    assert s("<think>never closed") == ""
    assert s("x</think>C") == "C"


def test_reasoning_never_reaches_text(api_env):
    llm = L.LLM("http://127.0.0.1:9/v1")
    fake(llm._alt, chat_ok("<|inner_prefix|>the guest seems to<|inner_suffix|>Good evening."))
    res = run(llm.text(MSG, timeout=1.0, job="say"))
    assert res.text == "Good evening." and "inner" not in res.text


def test_local_reasoning_stripped_too(monkeypatch):
    monkeypatch.delenv("HEMY_LLM_PRIMARY", raising=False)
    llm = L.LLM("http://127.0.0.1:9/v1")
    fake(llm, chat_ok("<think>x</think>A"))
    assert run(llm.label(MSG, timeout=1.0)).text == "A"


def test_json_on_api_uses_schema_and_keeps_prompt(api_env):
    llm = L.LLM("http://127.0.0.1:9/v1")
    bodies: list = []
    fake(llm._alt, lambda url, body: chat_ok('{"answer": "x", "topic": "parking"}'), log_bodies=bodies)
    schema = {"type": "object", "properties": {"answer": {"type": "string"}, "topic": {"type": "string"}}}
    res = run(llm.json(MSG, schema, timeout=1.0, job="info"))
    assert res.ok and res.data == {"answer": "x", "topic": "parking"} and res.llm == "api"
    url, body = bodies[0]
    assert url.endswith("/chat/completions") and body["response_format"]["json_schema"]["schema"] == schema
    assert body["messages"] == MSG                                       # no JSON hint added to the prompt


def test_json_schema_refused_falls_back_to_hint(api_env):
    llm = L.LLM("http://127.0.0.1:9/v1")
    bodies: list = []
    fake(llm._alt, lambda url, body: Resp(400, {"error": "no"}) if "response_format" in body
         else chat_ok('{"answer": "y"}'), log_bodies=bodies)
    res = run(llm.json(MSG, {"type": "object", "properties": {"answer": {"type": "string"}}}, timeout=1.0))
    assert res.ok and res.data == {"answer": "y"} and res.via == "chat-json" and llm._alt._schema_ok is False
    assert "JSON object only" in bodies[-1][1]["messages"][0]["content"]


def test_json_api_bad_then_local_completion(api_env):
    llm = L.LLM("http://127.0.0.1:9/v1")
    fake(llm._alt, chat_ok("not json at all"))

    def local(url, body):
        if url.endswith("/apply-template"):
            return Resp(200, {"prompt": "P"})
        return Resp(200, {"content": '{"answer": "z"}', "stop_type": "eos"})
    fake(llm, local)
    res = run(llm.json(MSG, {"type": "object", "properties": {"answer": {"type": "string"}}}, timeout=1.0))
    assert res.ok and res.data == {"answer": "z"} and res.llm == "local" and res.via == "completion"


# ------------------------------------------------------------------------------------------ health and logs
def test_health_and_event_tag(api_env):
    llm = L.LLM("http://127.0.0.1:9/v1")

    class G:
        def __init__(self, st):
            self.st = st

    async def get_ok(url):
        return Resp(200, {"data": []})

    async def get_bad(url):
        return Resp(503, {})
    for ep, g in ((llm._alt, get_bad), (llm, get_ok)):
        ep._http = (lambda gg: (lambda: types.SimpleNamespace(get=gg)))(g)
    h = run(llm.health())
    assert h["ok"] is True and h["llm"] == "local"
    # the porter's event line names the endpoint that answered, only when two models are configured

    async def one():
        fake(llm._alt, chat_ok("B"))
        await llm.chat(MSG, timeout=1.0, job="label")
        return L.tag_event({"job": "label", "ok": True, "ms": 5})
    assert run(one())["llm"] == "api"
    assert L.tag_event({"job": "x"}) == {"job": "x"}


def test_health_route_line(api_env):
    llm = L.LLM("http://127.0.0.1:9/v1")
    h = types.SimpleNamespace(porter=types.SimpleNamespace(llm=llm))
    st = hemy_api._llm_route(h)
    assert st["primary"] == "api" and set(st) == {"primary", "fallback", "api", "local"}
    assert KEY not in json.dumps(st) and "example" not in json.dumps(st)
    assert hemy_api._llm_route(types.SimpleNamespace(porter=types.SimpleNamespace())) is None


def test_on_call_records_name_endpoint(api_env):
    recs = []
    llm = L.LLM("http://127.0.0.1:9/v1", on_call=recs.append)
    fake(llm._alt, Resp(500, {}))
    fake(llm, chat_ok("A"))
    run(llm.chat(MSG, timeout=1.0, job="say"))
    assert [r.get("llm") for r in recs] == ["api", "local"]
    assert all("content" not in r and "messages" not in r for r in recs)   # no guest words in the records
