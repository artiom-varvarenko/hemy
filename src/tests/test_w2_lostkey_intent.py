"""Wave 2 B (docs/night/WAVE2.md 4, 9.1): "I lost my key" said or typed to Ask Hemy starts the lost-key flow.

Word list alone (Apertus down), the fixed 3x3 table with a stub porter, the exact /api/assistant/ask reply, and a
live run against Apertus (only with HEMY_W2_LIVE=1: about 130 one-letter calls to http://127.0.0.1:18091/v1).
"""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path

import httpx
import pytest
import yaml
from fastapi.testclient import TestClient

from hemy.assistant import lost_key_intent, lost_key_words
from hemy.engine import ReplayPorter
from hemy.i18n import t
from test_engine import hemy, make_app

DATA = yaml.safe_load((Path(__file__).parent / "data" / "w2_lostkey_intent.yaml").read_text(encoding="utf-8"))
CASES = [(lang.split("_")[0], s, pos) for lang, v in DATA.items() for key, pos in
         (("positive", True), ("negative", False), ("positive_round2", True), ("negative_round2", False))
         for s in v.get(key, [])]
LIVE_CASES = [c for c in CASES if c[1] in {s for v in DATA.values() for s in v.get("positive", []) + v.get("negative", [])}]
LIVE_URL = os.environ.get("HEMY_W2_LIVE_URL", "http://127.0.0.1:18091/v1")


def test_sentence_counts():
    for lang in ("en", "de", "fr", "it"):
        assert len(DATA[lang]["positive"]) >= 15 and len(DATA[lang]["negative"]) >= 15
    assert len(DATA["gsw"]["positive"]) >= 10 and len(DATA["gsw"]["negative"]) >= 10


@pytest.mark.parametrize("lang,text,positive", CASES)
def test_lostkey_intent_words(lang, text, positive):
    """Apertus down: the word list alone (E or None in the table: start only on "lost")."""
    start, by, label = asyncio.run(lost_key_intent(ReplayPorter(), text, "de" if lang == "gsw" else lang))
    assert start is positive, (lang, text, lost_key_words(text))
    assert by == "words" and label is None


class _Stub:
    def __init__(self, label=None, delay=0.0, boom=False):
        self.label, self.delay, self.boom = label, delay, boom

    async def lost_key_intent(self, text, lang):
        if self.delay:
            await asyncio.sleep(self.delay)
        if self.boom:
            raise RuntimeError("model down")
        return self.label


@pytest.mark.parametrize("label", ["A", "B", "C", "D", "E", None])
@pytest.mark.parametrize("words", ["lost", "not", "unknown"])
def test_lostkey_intent_table(label, words):
    text = {"lost": "I lost my key", "not": "I found a key", "unknown": "hello there"}[words]
    assert lost_key_words(text) == words
    expect = {("A", "lost"): True, ("A", "not"): False, ("A", "unknown"): True}.get((label, words))
    if expect is None:
        expect = False if label in ("B", "C", "D") else words == "lost"
    start, by, lab = asyncio.run(lost_key_intent(_Stub(label), text, "en"))
    assert start is expect and lab == label and by == ("model" if label else "words")


def test_lostkey_intent_timeout_and_error():
    start, by, lab = asyncio.run(lost_key_intent(_Stub("B", delay=0.5), "I lost my key", "en", timeout=0.1))
    assert (start, by, lab) == (True, "words", None)
    start, by, lab = asyncio.run(lost_key_intent(_Stub(boom=True), "I lost my key", "en"))
    assert (start, by, lab) == (True, "words", None)
    start, by, lab = asyncio.run(lost_key_intent(_Stub("Z"), "hello", "en"))
    assert (start, by, lab) == (False, "words", None)


# ----------------------------------------------------------------------------- the route
@pytest.mark.parametrize("lang,text", [("en", "I lost my key"), ("de", "Ich habe meinen Schlüssel verloren"),
                                       ("fr", "J'ai perdu ma clé"), ("it", "Ho perso la chiave"),
                                       ("de", "Ich ha mi usgsperrt")])
def test_ask_lost_key_reply(tmp_path, lang, text):
    app = make_app(tmp_path)
    calls = []
    with TestClient(app) as c:
        h = hemy(app)
        orig = h.engine._porter

        async def spy(job, *a, **k):
            calls.append(job)
            return await orig(job, *a, **k)
        h.engine._porter = spy
        n_events = len(h.events.recent_view(500, staff=True))
        r = c.post("/api/assistant/ask", json={"text": text, "lang": lang})
        assert r.status_code == 200
        assert r.json() == {"answer": t("lostkey_tap", lang), "topic": "other", "actions": [], "logged": False,
                            "start": "lost_key"}
        assert calls == []                                    # no info call
        assert len(h.events.recent_view(500, staff=True)) == n_events
        rows = [x for x in h.db.audit_recent(20) if x["kind"] == "lostkey_intent"]
        assert len(rows) == 1 and rows[0]["data"] == {"by": "words", "label": None}
        assert text not in json.dumps(h.db.audit_recent(50), ensure_ascii=False)
        # a question that is not about a lost key: as before, no "start"
        r = c.post("/api/assistant/ask", json={"text": "What time is breakfast?", "lang": lang}).json()
        assert "start" not in r and calls == ["info"]


def test_ask_intent_off_as_merged(tmp_path, monkeypatch):
    monkeypatch.setenv("HEMY_LOSTKEY_INTENT", "off")
    app = make_app(tmp_path)
    with TestClient(app) as c:
        r = c.post("/api/assistant/ask", json={"text": "I lost my key", "lang": "en"}).json()
        assert "start" not in r
        assert not [x for x in hemy(app).db.audit_recent(20) if x["kind"] == "lostkey_intent"]


# ----------------------------------------------------------------------------- live (HEMY_W2_LIVE=1)
def _up() -> bool:
    try:
        return httpx.get(LIVE_URL.rsplit("/v1", 1)[0] + "/health", timeout=2).status_code == 200
    except Exception:  # noqa: BLE001
        return False


@pytest.mark.skipif(os.environ.get("HEMY_W2_LIVE") != "1" or not _up(), reason="live: HEMY_W2_LIVE=1 and Apertus")
def test_lostkey_intent_live():
    from hemy.porter import Porter
    porter = Porter(mode="live", base_url=LIVE_URL, model=os.environ.get("LLM_NAME", "apertus"))
    rows = []

    async def run_all():
        for lang, text, positive in LIVE_CASES:
            label = await porter.lost_key_intent(text, "de" if lang == "gsw" else lang)
            start, by, lab = await lost_key_intent(_Stub(label), text, lang)
            rows.append({"lang": lang, "text": text, "positive": positive, "label": label, "start": start,
                         "words": lost_key_words(text)})
    asyncio.run(run_all())
    out = Path(os.environ.get("HEMY_W2_LIVE_OUT", "/tmp/w2_lostkey_live.json"))
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    misses = [r for r in rows if r["positive"] and not r["start"]]
    false = [r for r in rows if not r["positive"] and r["start"]]
    assert not misses, misses
    assert len(false) <= 2, false


def test_ask_intent_respects_info_gate(tmp_path):
    """While another Ask question holds Apertus's slot, the intent is read by the word list alone (no model call)."""
    called = []

    class P(ReplayPorter):
        async def lost_key_intent(self, text, lang):
            called.append(text)
            return "B"

    app = make_app(tmp_path, porter=P())
    with TestClient(app) as c:
        h = hemy(app)
        r = c.post("/api/assistant/ask", json={"text": "I lost my key", "lang": "en"}).json()
        assert "start" not in r and called == ["I lost my key"]          # model said B: no start
        h.info_gate._value = 0                                           # held by another question (Semaphore(1))
        try:
            r = c.post("/api/assistant/ask", json={"text": "I lost my key", "lang": "en"}).json()
        finally:
            h.info_gate._value = 1
        assert r.get("start") == "lost_key" and called == ["I lost my key"]
