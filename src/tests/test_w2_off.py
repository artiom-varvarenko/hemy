"""Wave 2 (docs/night/WAVE2.md 9.1, test_w2_off_byte_equal): with HEMY_VOICE_ANSWERS=off, HEMY_LOSTKEY_INTENT=off and
HEMY_OPEN_ANSWERS=off every reply of a fixed set equals the merged tree's reply byte for byte.

The baseline (src/tests/data/w2_baseline.json) was recorded from a copy of the merged tree before any wave-2 edit
(w2_replies.py --record, 02:07). The French and Italian text fixes of wave 2 E are applied to it from
src/tests/data/w2_fr_it_changes.json; they have no switch (docs/night/WAVE2.md 12).
"""
from __future__ import annotations

import json

import w2_replies


def test_w2_off_byte_equal(tmp_path, monkeypatch):
    # HEMY_ANSWER_EXACT (fixer, docs/night/FIX.md item 2) also changes typed answers: off gives the merged tree
    for k, v in (("HEMY_VOICE_ANSWERS", "off"), ("HEMY_LOSTKEY_INTENT", "off"), ("HEMY_OPEN_ANSWERS", "off"),
                 ("HEMY_ANSWER_EXACT", "off")):
        monkeypatch.setenv(k, v)
    base = w2_replies.apply_changes(json.loads(w2_replies.BASELINE.read_text(encoding="utf-8")))
    now = w2_replies.collect(tmp_path)
    assert set(now) == set(base)
    diff = [k for k in sorted(base) if base[k] != now[k]]
    assert not diff, {k: (base[k], now[k]) for k in diff[:3]}


def test_w2_on_differs_only_where_expected(tmp_path, monkeypatch):
    """With the defaults (voice and intent on) only health, the lost-key questions of Ask and the new routes
    differ from the baseline."""
    for k in ("HEMY_VOICE_ANSWERS", "HEMY_LOSTKEY_INTENT", "HEMY_OPEN_ANSWERS"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("HEMY_ANSWER_EXACT", "off")   # the fixer's switch is tested in tests/test_fix_night.py
    base = w2_replies.apply_changes(json.loads(w2_replies.BASELINE.read_text(encoding="utf-8")))
    now = w2_replies.collect(tmp_path)
    diff = {k for k in base if base[k] != now[k]}
    lost = {f"ask_{lang}_2" for lang in ("en", "de", "fr", "it")}
    assert diff <= {"health", "voice_listen", "voice_health", "spoken", "room_heard"} | lost, diff
    assert lost <= diff and "health" in diff
    for lang in ("en", "de", "fr", "it"):
        assert '"start": "lost_key"' in now[f"ask_{lang}_2"][1]
        assert '"start"' not in now[f"ask_{lang}_7"][1]     # "I found a key"
