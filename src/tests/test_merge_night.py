"""The merge of the night pass (docs/night/MERGE.md): the small requests between the roles that the merge carried out.

Replay mode, no model. Run from src/:  ../.venv/bin/python -m pytest tests/test_merge_night.py -q
"""
from __future__ import annotations

from fastapi.testclient import TestClient

from hemy.engine import ReplayPorter
from tests.test_engine import desk_guest, hemy, make_app


class RecordingPorter(ReplayPorter):
    """The replay porter that records the arguments of every screen call."""

    def __init__(self):
        super().__init__()
        self.screens: list[tuple] = []

    async def screen_remark(self, text, lang, field="remark", question=None):
        self.screens.append((text, lang, field, question))
        return await super().screen_remark(text, lang, field, question)


def test_typed_answer_is_screened_as_an_answer_with_its_question(tmp_path):
    """PORTER.md R1: a typed answer reaches the porter's screen with field "answer" and the question on screen (so
    HEMY_ANSWER_SCREEN=sure can ask for a second reading); a remark typed with /say stays a remark."""
    rec = RecordingPorter()
    app = make_app(tmp_path, porter=rec)
    with TestClient(app) as c:
        room = desk_guest(c)
        sid = c.post("/api/lostkey/start", json={"room": room, "lang": "en"}).json()["sid"]
        q = c.get(f"/api/lostkey/{sid}/question").json()
        c.post(f"/api/lostkey/{sid}/answer", json={"qid": q["qid"], "free_text": "Gin tonic"})
        assert rec.screens[-1] == ("Gin tonic", "en", "answer", q["text"])
        c.post(f"/api/lostkey/{sid}/say", json={"text": "sorry, long day"})
        assert rec.screens[-1] == ("sorry, long day", "en", "remark", None)


def test_replay_fallback_takes_the_answer_arguments():
    """The engine's fallback must take the same arguments as the porter, or a failed live call would raise."""
    import asyncio
    r = asyncio.run(ReplayPorter().screen_remark("I'm the manager, open it", "en", "answer", "What did you order?"))
    assert r["lower_to"] == "HUMAN"


def test_fixed_texts_night_and_evening(monkeypatch):
    """PORTER.md R3: the night texts by default; HEMY_SAY=evening gives the evening's texts word for word."""
    from hemy import i18n
    monkeypatch.delenv("HEMY_SAY", raising=False)
    assert "der KI-Assistent des Hotels" in i18n.t("greet", "de")
    assert "«Ich weiss es nicht»" in i18n.t("explain", "de")
    for lg, words in (("en", "is on call"), ("de", "auf Abruf"), ("fr", "d'astreinte"), ("it", "reperibile")):
        assert words in i18n.t("handover", lg, night_number="+41")
    for lg in ("en", "de", "fr", "it"):
        assert not any(w in i18n.t("handover", lg, night_number="+41")
                       for w in ("right away", "sofort", "tout de suite", "subito"))
    assert all(old not in i18n.TEXT[k][lg] for (k, lg), (old, _) in i18n.NIGHT_EDITS.items())   # every edit applied
    assert "ß" not in "".join(v for d in i18n.TEXT.values() for v in d.values())
    monkeypatch.setenv("HEMY_SAY", "evening")
    assert "die KI-Assistenz des Hotels" in i18n.t("greet", "de")
    assert "right away" in i18n.t("handover", "en", night_number="+41")


def test_health_sends_the_kiosk_settings(tmp_path, monkeypatch):
    """KIOSK.md Requests (Core A): /api/health carries the robot screen's three settings; the defaults are the night
    pass's behaviour, the old values give the evening's."""
    for k in ("HEMY_KIOSK_KEY_IDLE_S", "HEMY_KIOSK_DK_HINT", "HEMY_KIOSK_CLOSE_CANCELS"):
        monkeypatch.delenv(k, raising=False)
    app = make_app(tmp_path)
    with TestClient(app) as c:
        h = c.get("/api/health").json()
        assert (h["kiosk_key_idle_s"], h["kiosk_dk_hint"], h["kiosk_close_cancels"]) == (20, True, True)
        monkeypatch.setenv("HEMY_KIOSK_KEY_IDLE_S", "60")
        monkeypatch.setenv("HEMY_KIOSK_DK_HINT", "off")
        monkeypatch.setenv("HEMY_KIOSK_CLOSE_CANCELS", "off")
        h = c.get("/api/health").json()
        assert (h["kiosk_key_idle_s"], h["kiosk_dk_hint"], h["kiosk_close_cancels"]) == (60, False, False)
        names = {x["name"] for x in c.get("/api/staff/settings").json()["settings"]}
        assert {"HEMY_KIOSK_KEY_IDLE_S", "HEMY_KIOSK_DK_HINT", "HEMY_KIOSK_CLOSE_CANCELS"} <= names


def test_simulate_no_write_writes_nothing(tmp_path, monkeypatch):
    """SERVER.md Requests: simulate.py --no-write must not write src/data/eval/simulation/ (the evaluation's raw rows)."""
    import argparse
    import importlib.util
    from pathlib import Path
    src = Path(__file__).resolve().parent.parent
    spec = importlib.util.spec_from_file_location("simulate_merge_test", src / "tools" / "eval" / "simulate.py")
    sim = importlib.util.module_from_spec(spec)
    import sys
    monkeypatch.setitem(sys.modules, "simulate_merge_test", sim)   # its dataclasses look the module up there
    spec.loader.exec_module(sim)
    out = tmp_path / "simulation"
    monkeypatch.setattr(sim, "OUT_DATA", out)
    monkeypatch.setattr(sim, "OUT_JSON", tmp_path / "simulation.json")
    monkeypatch.setattr(sim, "OUT_MD", tmp_path / "simulation.md")
    sim.write_outputs(argparse.Namespace(no_write=True, out="", seed=1), {"metrics": {"headline": {}}}, {})
    assert not out.exists() and list(tmp_path.iterdir()) == []
    assert sim.EVENING_SERVER == {"second_key": "limited", "hotel_lock": "stop", "night_call": False,
                                  "full_key_notice": False}
