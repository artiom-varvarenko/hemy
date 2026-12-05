"""Integrator: the LLM circuit breaker. A hung model must cost a guest one timeout, not one per question."""
import asyncio
import time

from hemy import llm as L


def run(coro):
    return asyncio.run(coro)


def _hung_llm(monkeypatch):
    c = L.LLM("http://127.0.0.1:9/v1")
    calls = []

    async def hang(*a, **k):
        calls.append(1)
        await asyncio.sleep(10)

    monkeypatch.setattr(c, "_chat", hang)
    monkeypatch.setattr(c, "_json", hang)
    return c, calls


def test_timeout_trips_the_breaker_then_calls_skip_at_once(monkeypatch):
    monkeypatch.setattr(L, "BREAKER_S", 30.0)
    c, calls = _hung_llm(monkeypatch)
    r1 = run(c.chat([{"role": "user", "content": "x"}], timeout=0.2, job="phrase"))
    assert not r1.ok and r1.error == "timeout"
    t0 = time.perf_counter()
    r2 = run(c.chat([{"role": "user", "content": "x"}], timeout=5, job="phrase"))
    r3 = run(c.json([{"role": "user", "content": "x"}], {"type": "object"}, timeout=5, job="say"))
    assert time.perf_counter() - t0 < 0.5
    assert not r2.ok and r2.error.startswith("skipped") and not r3.ok and r3.error.startswith("skipped")
    assert len(calls) == 1                      # the model was not called again while the breaker was open
    c._down_until = 0.0                         # window over: the next call tries the model again
    r4 = run(c.chat([{"role": "user", "content": "x"}], timeout=0.2, job="label"))
    assert r4.error == "timeout" and len(calls) == 2


def test_background_report_neither_trips_nor_skips(monkeypatch):
    monkeypatch.setattr(L, "BREAKER_S", 30.0)
    c, calls = _hung_llm(monkeypatch)
    run(c.chat([{"role": "user", "content": "x"}], timeout=0.2, job="report"))
    assert c._down_until == 0.0
    run(c.chat([{"role": "user", "content": "x"}], timeout=0.2, job="phrase"))   # trips
    r = run(c.chat([{"role": "user", "content": "x"}], timeout=0.2, job="report"))
    assert r.error == "timeout" and len(calls) == 3


def test_breaker_off_with_zero(monkeypatch):
    monkeypatch.setattr(L, "BREAKER_S", 0.0)
    c, calls = _hung_llm(monkeypatch)
    run(c.chat([{"role": "user", "content": "x"}], timeout=0.2, job="phrase"))
    run(c.chat([{"role": "user", "content": "x"}], timeout=0.2, job="phrase"))
    assert len(calls) == 2


def test_a_slow_choose_does_not_switch_the_listener_off(monkeypatch):
    monkeypatch.setattr(L, "BREAKER_S", 30.0)
    c, calls = _hung_llm(monkeypatch)
    run(c.chat([{"role": "user", "content": "x"}], timeout=0.2, job="choose"))
    assert c._down_until == 0.0
    r = run(c.chat([{"role": "user", "content": "x"}], timeout=0.2, job="label"))
    assert r.error == "timeout" and len(calls) == 2          # the label call still tried the model
