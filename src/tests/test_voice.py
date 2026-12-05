"""Hemy voice service (docs/voice/VOICE.md): rule v1, text checks, audio, VAD, sessions, HTTP API, privacy P1-P6/P9.

Run from src/:   ../.venv/bin/python -m pytest tests/test_voice.py -q -p no:cacheprovider
Real Whisper:    HEMY_VOICE_REAL=1 OMP_WAIT_POLICY=PASSIVE ../.venv/bin/python -m pytest tests/test_voice.py -q -k real
                 (loads Whisper large-v3-turbo on the CPU: about 1.4 GiB, needs 2.6 GB of MemAvailable; skipped
                 otherwise, so `pytest tests` in release.sh never loads a speech model).

No test calls the network: the porter, Apertus and Piper are httpx.MockTransport fakes, and the router tests talk to
the voice app in-process. Silero VAD tests need ~/models/hemy-voice/silero-vad-v6.3 and the eval clips in
src/data/eval/voice (git-ignored); they skip when those are missing.
"""
from __future__ import annotations

import asyncio
import builtins
import importlib.util
import io
import json
import logging
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("python_multipart")
httpx = pytest.importorskip("httpx")
from fastapi import FastAPI, Request  # noqa: E402
from fastapi.responses import JSONResponse  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from hemy.voice import decide as D  # noqa: E402
from hemy.voice.asr import FakeEngine, FakeTurn  # noqa: E402
from hemy.voice.audio import AudioError, decode, parse_wav_pcm16, to_wav_pcm16, wav_info  # noqa: E402
from hemy.voice.lid import ApertusJudge, BusyError, SessionStore  # noqa: E402
from hemy.voice.settings import VoiceSettings  # noqa: E402
from hemy.voice.tts import pronounce  # noqa: E402
from hemy.voice.vad import Speech  # noqa: E402

SRC = Path(__file__).resolve().parent.parent
DATA = SRC / "data" / "eval" / "voice"
MODELS = Path(os.environ.get("HEMY_VOICE_MODELS") or Path.home() / "models" / "hemy-voice")
SILERO = MODELS / "silero-vad-v6.3" / "silero_vad.onnx"
SR = 16000
SID = "testSession_0123456789"
RESPONSE_KEYS = {"lang", "lang_name", "confidence", "dialect", "alternatives", "decision", "reply_lang", "transcript",
                 "ms", "speech_ms", "reason", "buttons", "offer", "heard", "locked", "turn", "engine"}


# ============================================================================================ helpers
def jsonl(name: str) -> list[dict]:
    p = DATA / name
    return [json.loads(l) for l in p.open(encoding="utf-8")] if p.exists() else []


def tone(seconds: float, amp: float = 0.3) -> np.ndarray:
    """A loud square wave: every sample counts as speech for the stub VAD."""
    n = int(seconds * SR)
    return (amp * np.where(np.arange(n) % 2 == 0, 1.0, -1.0)).astype(np.float32)


class StubVAD:
    """Energy gate for API tests (no model): samples above 0.02 are speech."""
    available = True

    def speech(self, audio):
        sp = audio[np.abs(audio) > 0.02]
        return Speech(sp.astype(np.float32), len(sp) / SR, [[0, len(audio)]] if len(sp) else [], None)


def piper_wav() -> bytes:
    return to_wav_pcm16(np.zeros(2205, np.float32), sr=22050)


class FakeNet:
    """The porter, Apertus and Piper, as one httpx.MockTransport. Records every request body."""

    def __init__(self):
        self.calls: list[tuple[str, dict]] = []
        self.porter_answer = "Das Frühstück gibt es von 06:30 bis 10:00 Uhr im Rheinsaal an der Rheinstraße."
        self.porter_status = 200
        self.porter_down = False
        self.judge_letter, self.judge_p = "E", 0.97
        self.direct_answer = "Gerne helfe ich Ihnen. Die Rezeption hilft Ihnen gern weiter."
        self.piper_down = False

    def __call__(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        body = json.loads(request.content or b"{}") if request.method == "POST" else {}
        self.calls.append((path, body))
        if path.endswith("/api/assistant/ask"):
            if self.porter_down:
                raise httpx.ConnectError("refused", request=request)
            return httpx.Response(self.porter_status, json={"answer": self.porter_answer, "topic": "breakfast",
                                                            "actions": [], "logged": False})
        if path.endswith("/chat/completions"):
            if body.get("max_tokens") == 4:          # the judge's label call
                lp = [{"token": self.judge_letter, "logprob": math.log(self.judge_p)},
                      {"token": "E" if self.judge_letter != "E" else "A", "logprob": math.log(1 - self.judge_p)}]
                return httpx.Response(200, json={"choices": [{"message": {"content": self.judge_letter},
                                                              "logprobs": {"content": [{"token": self.judge_letter,
                                                                                        "logprob": lp[0]["logprob"],
                                                                                        "top_logprobs": lp}]}}]})
            return httpx.Response(200, json={"choices": [{"message": {"content": self.direct_answer}}]})
        if path.endswith("/synthesize"):
            if self.piper_down:
                raise httpx.ConnectError("refused", request=request)
            return httpx.Response(200, content=piper_wav(), headers={"content-type": "audio/wav"})
        if path.endswith("/health"):
            return httpx.Response(503 if self.piper_down else 200, json={"status": "healthy"})
        return httpx.Response(404)

    def bodies(self, suffix: str) -> list[dict]:
        return [b for p, b in self.calls if p.endswith(suffix)]


def make(net: FakeNet | None = None, **kw):
    from hemy.voice_app import create_app
    net = net or FakeNet()
    s = VoiceSettings(engine="fake", models=Path("/nonexistent-hemy-voice-models"), **kw)
    app = create_app(s, transport=httpx.MockTransport(net))
    svc = app.state.voice
    svc.vad = svc.listener.vad = StubVAD()
    return app, svc, net


def listen(c, audio: np.ndarray | bytes | None = None, sid: str = SID, ui_lang: str = "en", ui_source=None, **kw):
    data = {"session": sid, "ui_lang": ui_lang}
    if ui_source:
        data["ui_source"] = ui_source
    raw = audio if isinstance(audio, bytes) else to_wav_pcm16(tone(2.5) if audio is None else audio)
    return c.post("/api/voice/listen", files={"audio": ("turn.wav", raw, "audio/wav")}, data=data, **kw)


def turn(probs: dict, text: str = "Ich hätte gern ein Taxi zum Bahnhof, bitte.", **kw) -> FakeTurn:
    return FakeTurn(probs=probs, text=text, **kw)


# ============================================================================================ rule v1: replay (4.9)
def _replay_module():
    spec = importlib.util.spec_from_file_location("rule_replay_t", SRC / "tools" / "voice" / "rule_replay.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


IGPU = jsonl("bench_lidpipe_clips.jsonl") + jsonl("bench_lidpipe_asgdts_clips.jsonl")
CPU_ROWS = jsonl("bench_clips.jsonl")
needs_bench = pytest.mark.skipif(not IGPU or not CPU_ROWS, reason="benchmark result files not in src/data/eval/voice")

G_FL, G_AS, G_BE, G_FR, G_OT = ("FLEURS en/de/fr/it", "Swiss German, ASGDTS (10 cantons)",
                                "Swiss German, parliament + voice messages", "French, CSS voice messages",
                                "FLEURS 9 other languages")


@needs_bench
def test_replay_reproduces_voice_md_4_9_counts(monkeypatch):
    """The dev counts of VOICE.md 4.9 were made at the dev gate P_ACT 0.70; the service runs 0.90 since the held-out
    test failed A1 (VOICE.md 8.4). The rule code is the same; only the constant differs."""
    monkeypatch.setattr(D, "P_ACT", 0.70)
    rr = _replay_module()
    assert rr.confident is D.confident and rr.first_turn is D.first_turn   # the replay runs the service's rule
    res = rr.replay(IGPU, "wcpp")
    first, settled = res["first"], res["settled"]

    def cell(g, L):
        f = first[(g, L)]
        return (f["switch_right"] + f["unsupported_right"], f["switch_wrong"] + f["unsupported_wrong"],
                f["ask"] + f["ask4"])
    # first turn: decided by voice right / wrong, asked
    want = {
        G_FL: {"1": (0, 0, 40), "2": (40, 0, 0), "3": (40, 0, 0), "full": (40, 0, 0)},
        G_AS: {"1": (0, 0, 74), "2": (58, 0, 15), "3": (56, 0, 8), "full": (72, 0, 2)},
        G_BE: {"1": (0, 0, 28), "2": (25, 0, 3), "3": (25, 0, 3), "full": (28, 0, 0)},
        G_FR: {"1": (0, 0, 2), "2": (1, 0, 1), "3": (2, 0, 0), "full": (2, 0, 0)},
        G_OT: {"1": (0, 0, 90), "2": (85, 0, 5), "3": (89, 0, 0), "full": (89, 0, 1)},
    }
    for g, row in want.items():
        for L, w in row.items():
            assert cell(g, L) == w, (g, L)
    pooled = [cell(g, "2") for g in want]
    assert sum(c[0] for c in pooled) == 209 and sum(c[1] for c in pooled) == 0 and sum(c[2] for c in pooled) == 24
    assert rr.wilson(0, 209)[1] == pytest.approx(0.018, abs=0.0005)          # "95 % upper bound 1.8 %"
    # button quality when Hemy asks: first button right / right language on one of the two buttons
    for g, L, w in [(G_FL, "1", (39, 40, 40)), (G_AS, "1", (65, 73, 74)), (G_AS, "2", (12, 15, 15)),
                    (G_AS, "3", (7, 8, 8)), (G_BE, "1", (26, 27, 28)), (G_BE, "2", (3, 3, 3)), (G_BE, "3", (3, 3, 3))]:
        f = first[(g, L)]
        assert (f["ask_first_button_right"], f["ask_top2_right"], f["ask_supported"]) == w, (g, L)
    # later turns: same language never switches or chips; changed language (switched / chip / stayed), 0 wrong
    for (g, L), s in settled.items():
        assert s["same_switch"] == 0 and s["same_offer"] + s["same_unsupported"] == 0, (g, L)
        assert s["changed_switch_wrong"] == 0, (g, L)
    for g, L, w in [(G_FL, "2", (39, 1, 0)), (G_FL, "3", (40, 0, 0)), (G_AS, "2", (43, 15, 15)),
                    (G_AS, "3", (52, 4, 8)), (G_BE, "2", (14, 11, 3)), (G_BE, "3", (21, 4, 3))]:
        s = settled[(g, L)]
        assert (s["changed_switch"], s["changed_offer"] + s["changed_unsupported"], s["changed_stay"]) == w, (g, L)
    # CPU (top-1 only): 0 wrong from 2 s; hotel languages 38/38, Swiss parliament 17/17, others 80 of 81 at 2 s
    cpu = rr.replay(CPU_ROWS, "feature")["first"]
    for (g, L), f in cpu.items():
        if L != "1":
            assert f["switch_wrong"] + f["unsupported_wrong"] == 0, (g, L)
    assert cpu[(G_FL, "2")]["switch_right"] == 38 and cpu[(G_BE, "2")]["switch_right"] == 17
    assert cpu[(G_OT, "2")]["unsupported_right"] == 80 and cpu[(G_OT, "2")]["n"] == 81


@needs_bench
def test_stateful_decide_agrees_with_reference_functions_on_every_bench_crop():
    rr = _replay_module()
    n = 0
    for r, L, speech, top, p, probs in rr.crops(IGPU, "wcpp"):
        n += 1
        ref, lang = D.first_turn(top, p, speech, probs)
        d = D.decide(D.Turn(speech, top, p, probs), D.SessionState(), "en")
        if ref == "switch":
            assert (d.decision, d.reply_lang, d.reason) == ("switch", lang, "confident")
        elif ref == "unsupported":
            assert (d.decision, d.heard, d.reason, len(d.buttons)) == ("ask", top, "unsupported", 4)
        elif ref == "ask4":
            assert (d.decision, d.reason, d.heard, len(d.buttons)) == ("ask", "slavic_pair", None, 4)
        else:
            assert d.decision == "ask" and d.buttons[0] == lang and len(d.buttons) == 2 and d.reply_lang == lang
        if r["lang"] in D.SUPPORTED:
            for cur in (r["lang"], "en" if r["lang"] != "en" else "de"):
                ref2 = D.settled_turn(cur, top, p, speech)
                st = D.SessionState(lang=cur, source="voice")
                d2 = D.decide(D.Turn(speech, top, p, probs), st, cur)
                expect = {"stay": ("stay", None, None), "offer": ("stay", D.reply_lang_of(top), None),
                          "switch": ("switch", None, None), "unsupported": ("ask", None, top)}[ref2]
                assert (d2.decision, d2.offer, d2.heard) == expect, (r["id"], L, cur)
                assert d2.locked is False
    assert n > 1000


# ============================================================================================ rule v1: sticky state
def T(top, p, s=2.5, probs=None, **kw):
    return D.Turn(s, top, p, probs or {top: p}, **kw)


def test_first_turn_short_asks_with_two_buttons_deutsch_first_for_drift_labels():
    st = D.SessionState()
    d = D.decide(T("nl", 0.97, s=1.4, probs={"nl": 0.6, "de": 0.3, "en": 0.05, "fr": 0.03}), st, "en")
    assert (d.decision, d.reason, d.buttons, d.reply_lang) == ("ask", "short", ["de", "en"], "de")
    assert st.lang is None                                            # asking never sets the language
    d = D.decide(T("de", 0.95, s=2.0), D.SessionState(), "en")
    assert (d.decision, d.reason, d.reply_lang, d.locked) == ("switch", "confident", "de", False)


def test_settled_language_needs_strong_or_two_confident_turns_to_move(monkeypatch):
    monkeypatch.setattr(D, "P_ACT", 0.70)        # the pending band exists only while P_ACT < P_STRONG
    st = D.SessionState()
    assert D.decide(T("de", 0.93), st, "en").decision == "switch"
    d = D.decide(T("en", 0.80), st, "de")                              # confident, not strong: a chip only
    assert (d.decision, d.reason, d.offer, d.reply_lang, st.pending) == ("stay", "unsure", "en", "de", "en")
    d = D.decide(T("en", 0.80), st, "de")                              # second confident turn in a row: switch
    assert (d.decision, d.reply_lang, st.lang, st.source, st.pending) == ("switch", "en", "en", "voice", None)
    d = D.decide(T("de", 0.95), st, "en")                              # strong: switch in one turn
    assert (d.decision, d.reply_lang) == ("switch", "de")


def test_pending_is_cleared_by_a_turn_in_the_session_language(monkeypatch):
    monkeypatch.setattr(D, "P_ACT", 0.70)
    st = D.SessionState(lang="de", source="voice")
    assert D.decide(T("fr", 0.8), st, "de").offer == "fr" and st.pending == "fr"
    assert D.decide(T("de", 0.9), st, "de").decision == "stay" and st.pending is None
    d = D.decide(T("fr", 0.8), st, "de")
    assert d.decision == "stay" and d.offer == "fr"                   # not two in a row any more


def test_short_or_unsure_turns_never_move_a_settled_language():
    st = D.SessionState(lang="de", source="voice")
    # a short turn at p >= P_STRONG in another hotel language gets the chip only (never a switch, never pending)
    for t, offer in ((T("en", 0.99, s=1.9), "en"), (T("en", 0.99, s=1.05), "en"), (T("fr", 0.69, s=4.0), None),
                     (T("fr", 0.89, s=4.0), None), (T("en", 0.89, s=1.5), None), (T("nl", 0.97, s=1.0), None),
                     (T("en", 0.99, s=0.2), None), (T("de", 0.99, s=1.0), None),
                     (T("en", 0.99, s=1.5, content_free=True), None)):
        d = D.decide(t, st, "de")
        assert (d.decision, d.reply_lang, d.offer, st.pending) == ("stay", "de", offer, None), t
    assert st.lang == "de"
    assert D.settled_turn("de", "en", 0.99, 1.05) == "offer" and D.settled_turn("de", "en", 0.89, 1.05) == "stay"


def test_held_out_gate_is_0_90_and_first_turns_below_it_ask():
    assert D.P_ACT == 0.90 and D.P_STRONG == 0.90 and D.MIN_SPEECH_ACT == 2.0
    for top, p in (("en", 0.8995), ("sl", 0.8827), ("af", 0.7794)):     # the 3 A1 failures of the held-out test
        d = D.decide(T(top, p, s=3.0, probs={top: p, "de": 1 - p}), D.SessionState(), "en")
        assert d.decision == "ask" and d.heard is None, (top, p)
    d = D.decide(T("fr", 0.95, s=2.5), D.SessionState(), "en")
    assert (d.decision, d.reply_lang) == ("switch", "fr")


def test_tap_and_explicit_requests_lock_the_language():
    st = D.SessionState()
    d = D.decide(T("en", 0.99, s=5.0), st, "de", "tap")               # the guest tapped Deutsch
    assert (d.decision, d.reason, d.offer, d.reply_lang, d.locked) == ("stay", "locked", "en", "de", True)
    for _ in range(3):
        assert D.decide(T("en", 0.99, s=5.0), st, "de", "tap").decision == "stay"
    assert st.lang == "de"
    st = D.SessionState(lang="de", source="voice")
    d = D.decide(D.Turn(1.1, "de", 0.6, {"de": 0.6}, request="en"), st, "de")
    assert (d.decision, d.reason, d.reply_lang, d.locked, st.source) == ("switch", "explicit", "en", True, "explicit")
    d = D.decide(T("de", 0.99, s=6.0), st, "en")                      # locked: German speech gives a chip only
    assert (d.decision, d.reason, d.offer, d.reply_lang) == ("stay", "locked", "de", "en")
    d = D.decide(D.Turn(1.2, "de", 0.9, {"de": 0.9}, request="de"), st, "en")
    assert (d.decision, d.reply_lang, d.locked) == ("switch", "de", True)   # a new request moves a lock


def test_transcript_requests_work_inside_decide_patterns_only():
    st = D.SessionState(lang="de", source="voice")
    d = D.decide(D.Turn(1.0, "de", 0.8, {"de": 0.8}, transcript="English please"), st, "de")
    assert (d.decision, d.reason, d.reply_lang) == ("switch", "explicit", "en")
    d = D.decide(D.Turn(2.5, "en", 0.9, {"en": 0.9}, transcript="English please", garbage=True), st, "en")
    assert d.reason == "not_understood"                               # a garbage transcript is never read


def test_auto_source_switches_on_any_confident_turn_and_default_never_sets_a_language(monkeypatch):
    monkeypatch.setattr(D, "P_ACT", 0.70)        # the auto rule below the strong gate needs P_ACT < P_STRONG
    st = D.SessionState()
    d = D.decide(T("de", 0.5, s=1.0), st, "fr", "default")
    assert st.lang is None and d.decision == "ask"
    D.decide(T("de", 0.5, s=1.0), st, "fr", "auto")                   # the ask timed out: French by default
    assert (st.lang, st.source) == ("fr", "auto")
    d = D.decide(T("de", 0.75), st, "fr", "auto")                     # confident German: switch at once
    assert (d.decision, d.reply_lang, st.source) == ("switch", "de", "voice")


def test_languages_hemy_does_not_speak():
    d = D.decide(T("es", 0.95), D.SessionState(), "fr")
    assert (d.decision, d.reason, d.heard, d.buttons, d.reply_lang, d.decode_lang) == (
        "ask", "unsupported", "es", ["fr", "de", "it", "en"], "fr", "es")
    st = D.SessionState(lang="de", source="voice")
    d = D.decide(T("es", 0.95), st, "de")
    assert (d.decision, d.heard, d.reply_lang, d.buttons[0], st.lang) == ("ask", "es", "de", "de", "de")
    d = D.decide(T("lb", 0.9), D.SessionState(), "en")                # Luxembourgish: German
    assert (d.decision, d.reply_lang) == ("switch", "de")


def test_slavic_pair_needs_three_seconds_or_strong(monkeypatch):
    monkeypatch.setattr(D, "P_ACT", 0.70)        # exercises the band P_ACT <= p < P_STRONG of rule v1
    d = D.decide(T("uk", 0.80, s=2.5), D.SessionState(), "en")
    assert (d.decision, d.reason, d.heard, len(d.buttons)) == ("ask", "slavic_pair", None, 4)
    d = D.decide(T("ru", 0.95, s=2.5), D.SessionState(), "en")
    assert (d.reason, d.heard) == ("unsupported", "ru")
    d = D.decide(T("uk", 0.80, s=3.2), D.SessionState(), "en")
    assert (d.reason, d.heard) == ("unsupported", "uk")


def test_gates_no_speech_garbage_and_content_free():
    d = D.decide(D.Turn(0.2), D.SessionState(), "it")
    assert (d.decision, d.reason, d.buttons) == ("ask", "no_speech", ["it", "de", "fr", "en"])
    st = D.SessionState(lang="de", source="voice")
    assert D.decide(D.Turn(0.1), st, "de").reason == "no_speech" and st.lang == "de"
    d = D.decide(T("fr", 0.99, garbage=True), st, "de")
    assert (d.decision, d.reason, st.lang) == ("stay", "not_understood", "de")
    d = D.decide(T("fr", 0.99, content_free=True), st, "de")          # "Merci merci" in a German session
    assert (d.decision, d.reply_lang, d.offer, st.lang) == ("stay", "de", None, "de")


def test_session_store_ttl_cap_and_end():
    now = [1000.0]
    ss = SessionStore(ttl_s=600, max_sessions=32, clock=lambda: now[0])
    st = ss.get("a" * 16)
    st.lang, st.source = "de", "tap"
    assert ss.get("a" * 16).lang == "de"
    now[0] += 601
    assert ss.get("a" * 16).lang is None                              # expired: a first turn again
    for i in range(40):
        ss.get(f"s{i:015d}")
    assert len(ss) == 32 and ss.peek("s" + "0" * 15) is None          # oldest dropped
    assert ss.end(f"s{39:015d}") is True and ss.peek(f"s{39:015d}") is None


# ============================================================================================ text checks
def test_g2_decoding_sanity():
    assert D.garbage("Untertitel der Amara.org-Community", -0.3, 0.1)
    assert D.garbage("Vielen Dank fürs Zuschauen!", -0.3, 0.1)
    assert D.garbage("Thank you for watching.", -0.3, 0.1)
    assert D.garbage("Sottotitoli creati dalla comunità Amara.org", -0.3, 0.1)
    assert D.garbage("ja ja ja ja ja ja ja ja ja ja ja ja ja ja ja ja ja ja ja ja", -0.3, 0.1)   # compression
    assert D.garbage("Hallo", -1.4, 0.8)                              # no speech and low log probability
    assert D.garbage("...", -0.2, 0.0)
    assert not D.garbage("Ich habe meinen Zimmerschlüssel verloren.", -0.25, 0.02)
    assert not D.garbage("Vielen Dank!", -0.3, 0.1)                   # a real thank-you is not a subtitle


def test_g3_content_free():
    for t in ("Merci", "ok ok", "Ja, danke.", "214", "Hallo hallo", "Sì, sì", "Okay, merci, tschüss"):
        assert D.content_free(t), t
    for t in ("Grüezi", "Bonsoir", "Buonasera", "Guten Abend", "Good evening", "Zimmer 214 bitte",
              "Ich habe meinen Schlüssel verloren"):
        assert not D.content_free(t), t


REQUESTS = [  # (expected language, text): 5 per language, plus cross-language forms
    ("en", "English please"), ("en", "Do you speak English?"), ("en", "Can we switch to English?"),
    ("en", "Could you speak English, please?"), ("en", "Speak English, please."),
    ("de", "Deutsch bitte"), ("de", "Sprechen Sie Deutsch?"), ("de", "Können wir auf Deutsch weitermachen?"),
    ("de", "Lieber auf Deutsch"), ("de", "Auf Deutsch, bitte."),
    ("fr", "En français, s'il vous plaît"), ("fr", "Parlez-vous français ?"), ("fr", "On peut parler français ?"),
    ("fr", "Pouvez-vous parler français ?"), ("fr", "Français, s'il vous plaît."),
    ("it", "In italiano, per favore"), ("it", "Parla italiano?"), ("it", "Possiamo parlare italiano?"),
    ("it", "Italiano per favore"), ("it", "Può parlare in italiano?"),
    ("en", "Parlez-vous anglais ?"), ("en", "Sprechen Sie Englisch?"), ("de", "Can we switch to German?"),
    ("en", "Possiamo parlare in inglese?"), ("de", "Change the language to German"), ("en", "Hallo, Englisch bitte"),
    ("fr", "Nein, auf Französisch bitte"), ("en", "I'd like to speak English"), ("de", "Ich spreche lieber Deutsch"),
    ("en", "Est-ce qu'on peut parler anglais ?"), ("it", "Scusi, parla italiano?"),
]
MENTIONS = [  # a language named, nothing asked: never a pattern match (A5: 0 false switches)
    "Do you have an English menu?", "Is there an English newspaper in the lobby?",
    "My wife does not speak English very well.", "Where can I buy an English book?",
    "We had an English breakfast yesterday.",
    "Gibt es die Speisekarte auf Deutsch?", "Haben Sie eine deutsche Zeitung?", "Ich suche das deutsche Konsulat.",
    "Mein Mann spricht kein Deutsch.", "Haben Sie die Karte bitte auf Deutsch?",
    "Avez-vous un journal français ?", "Je cherche un restaurant français.", "Mon mari ne parle pas français.",
    "Le menu est-il en français ?", "Où est le consulat français ?",
    "Avete un menu in italiano?", "Cerco un ristorante italiano.", "Mia moglie non parla italiano.",
    "C'è un giornale italiano?", "Il consolato italiano è lontano?",
    "Can you recommend an Italian restaurant?", "I would like an English breakfast, please.",
    "Ich möchte ein deutsches Bier.", "Je voudrais un café italien.", "Avete un menu in inglese, per favore?",
    "We speak German at home.", "Is the French bakery open?", "Ich war letztes Jahr in Italien.",
]


def test_explicit_requests_and_mentions():
    for want, text in REQUESTS:
        assert D.explicit_request(text) == want, text
    false = [t for t in MENTIONS if D.explicit_request(t)]
    assert false == []
    assert D.mentioned_languages("Gibt es die Speisekarte auf Englisch?") == {"en"}
    assert D.mentioned_languages("Avete un menu in inglese o tedesco?") == {"en", "de"}
    assert D.mentioned_languages("Wo ist der Bahnhof?") == set()
    assert D.short_request("Englisch bitte") and not D.short_request("Do you speak English? I lost my room key "
                                                                      "and need help")


def test_swiss_spelling_flag_and_pronunciation():
    assert D.swiss_spelling("Grüße aus der Rheinstraße, ẞ") == "Grüsse aus der Rheinstrasse, SS"
    assert D.swiss_flag("Grüezi, wann gibt es Zmorge?", "de")
    assert not D.swiss_flag("Guten Abend, wann gibt es Frühstück?", "de")
    assert not D.swiss_flag("Grüezi", "en")                           # only in a German transcript
    assert pronounce("Die Strasse ist gross, das macht Spass.", "de") == "Die Straße ist groß, das macht Spaß."
    assert pronounce("Strasse", "fr") == "Strasse"
    # docs/night/FR-IT.md defect 8: the Wi-Fi details are spoken letter by letter / without the hyphen, every voice
    assert (pronounce("Le réseau Wi-Fi s'appelle Apertus-Guest et le mot de passe est Rhein2026.", "fr")
            == "Le réseau Wi-Fi s'appelle Apertus Guest et le mot de passe est R, H, E, I, N, 2026.")
    assert (pronounce("La rete Wi-Fi si chiama Apertus-Guest e la password è Rhein2026.", "it")
            == "La rete Wi-Fi si chiama Apertus Guest e la password è R, H, E, I, N, 2026.")
    assert pronounce("Das Passwort ist Rhein2026, die Strasse ist gross.", "de") == ("Das Passwort ist R, H, E, I, N, "
                                                                                    "2026, die Straße ist groß.")
    assert pronounce("Room 104 at 11h00, breakfast 06:30.", "en") == "Room 104 at 11h00, breakfast 06:30."


# ============================================================================================ audio (G0)
def test_wav_pcm16_parses_exactly_and_limits_hold():
    a = (np.arange(-16000, 16000, dtype=np.int32).astype(np.int16)).astype(np.float32) / 32768.0
    assert np.array_equal(decode(to_wav_pcm16(a)), a)
    # streaming writers leave the data size at 0xFFFFFFFF
    raw = bytearray(to_wav_pcm16(a[:1600]))
    raw[40:44] = b"\xff\xff\xff\xff"
    assert len(decode(bytes(raw))) == 1600
    # WAVE_FORMAT_EXTENSIBLE with the PCM sub-format
    pcm = to_wav_pcm16(a[:800])[44:]
    fmt = (b"fmt " + (40).to_bytes(4, "little") + (0xFFFE).to_bytes(2, "little") + (1).to_bytes(2, "little")
           + (16000).to_bytes(4, "little") + (32000).to_bytes(4, "little") + (2).to_bytes(2, "little")
           + (16).to_bytes(2, "little") + (22).to_bytes(2, "little") + (16).to_bytes(2, "little")
           + (4).to_bytes(4, "little") + (1).to_bytes(2, "little")
           + b"\x00\x00\x00\x00\x10\x00\x80\x00\x00\xaa\x00\x38\x9b\x71")
    ext = b"RIFF" + (4 + len(fmt) + 8 + len(pcm)).to_bytes(4, "little") + b"WAVE" + fmt + b"data" + \
        len(pcm).to_bytes(4, "little") + pcm
    assert wav_info(ext)["format"] == 1 and len(parse_wav_pcm16(ext)) == 800
    with pytest.raises(AudioError) as e:
        decode(to_wav_pcm16(np.zeros(int(12.5 * SR), np.float32)))
    assert (e.value.code, e.value.status) == ("too_long", 413)
    with pytest.raises(AudioError) as e:
        decode(b"")
    assert e.value.code == "bad_audio"
    with pytest.raises(AudioError) as e:
        decode(b"OggS not really", allow_ffmpeg=False)
    assert e.value.code == "bad_audio"
    assert parse_wav_pcm16(to_wav_pcm16(a[:100], sr=48000)) is None   # another rate is not the fast path


@pytest.mark.skipif(not __import__("shutil").which("ffmpeg"), reason="ffmpeg not installed")
def test_other_containers_decode_through_an_ffmpeg_pipe():
    t = np.arange(int(1.5 * SR)) / SR
    a = (0.4 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
    enc = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "wav", "-i", "pipe:0", "-c:a",
                          "libopus", "-b:a", "32k", "-f", "ogg", "pipe:1"], input=to_wav_pcm16(a),
                         capture_output=True, check=True).stdout
    assert enc[:4] == b"OggS"
    out = decode(enc)
    assert abs(len(out) / SR - 1.5) < 0.1 and float(np.abs(out).max()) > 0.2
    # 48 kHz stereo float WAV: not the fast path, converted to 16 kHz mono
    st = np.stack([a, a], axis=1)
    wav48 = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "f32le", "-ar", "16000", "-ac", "2",
                            "-i", "pipe:0", "-ar", "48000", "-c:a", "pcm_f32le", "-f", "wav", "pipe:1"],
                           input=st.astype("<f4").tobytes(), capture_output=True, check=True).stdout
    assert abs(len(decode(wav48)) / SR - 1.5) < 0.05
    with pytest.raises(AudioError):
        decode(b"\x1a\x45\xdf\xa3 broken webm" * 10)
    # uploads that point ffmpeg at a file or URL never decode: pipes only (ffmpeg's own pipe rules, plus the
    # protocol whitelist as a second line)
    for body in (b"ffconcat version 1.0\nfile 'usr/share/sounds/alsa/Front_Center.wav'\n",
                 b"ffconcat version 1.0\nfile '/usr/share/sounds/alsa/Front_Center.wav'\n",
                 b"#EXTM3U\n#EXT-X-TARGETDURATION:10\n#EXTINF:10,\nfile:///etc/hostname\n#EXT-X-ENDLIST\n",
                 b"#EXTM3U\n#EXT-X-TARGETDURATION:10\n#EXTINF:10,\nhttp://127.0.0.1:9/a.wav\n#EXT-X-ENDLIST\n"):
        with pytest.raises(AudioError):
            decode(body)


# ============================================================================================ Silero VAD
needs_silero = pytest.mark.skipif(not SILERO.exists(), reason=f"Silero VAD model missing ({SILERO})")


@needs_silero
def test_vad_silence_noise_and_speech():
    from hemy.voice.vad import VAD
    v = VAD(SILERO)
    assert v.speech(np.zeros(2 * SR, np.float32)).speech_s == 0.0
    rng = np.random.default_rng(1)
    assert v.speech((0.003 * rng.standard_normal(2 * SR)).astype(np.float32)).speech_s < 0.3   # room tone
    rows = [r for r in CPU_ROWS if r["set"] == "fleurs" and r["lang"] in ("de", "fr", "en")][:3]
    if not rows:
        pytest.skip("bench_clips.jsonl missing")
    sf = pytest.importorskip("soundfile")
    man = {r["id"]: r for r in jsonl("manifest.jsonl")}
    for r in rows:
        p = DATA / man[r["id"]]["path"]
        if not p.exists():
            pytest.skip("eval audio not fetched")
        a, sr = sf.read(str(p), dtype="float32", always_2d=True)
        sp = v.speech(a.mean(axis=1))
        assert abs(sp.speech_s - r["speech_s"]) <= 0.0101, r["id"]   # bench.py's speech_s within 10 ms
        assert sp.speech_s > 1.0 and sp.snr_db is not None


# ============================================================================================ HTTP API (fake engine)
def test_listen_response_has_exactly_the_documented_keys_and_decides(monkeypatch):
    monkeypatch.setattr(D, "P_ACT", 0.70)        # exercises the band P_ACT <= p < P_STRONG of rule v1
    app, svc, _ = make()
    with TestClient(app) as c:
        svc.host.engine.queue.append(turn({"de": 0.93, "en": 0.03, "nl": 0.02, "fr": 0.01},
                                          "Grüezi, wann gibt es Zmorge?"))
        r = listen(c, tone(2.5))
        assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
        j = r.json()
        assert set(j) == RESPONSE_KEYS                                  # P2/P3: no other output
        assert (j["lang"], j["lang_name"], j["decision"], j["reply_lang"], j["reason"]) == (
            "de", "Deutsch", "switch", "de", "confident")
        assert j["dialect"] == "gsw" and j["confidence"] == 0.93 and j["turn"] == 1 and j["engine"] == "fake"
        assert j["alternatives"] == [{"lang": "en", "p": 0.03}, {"lang": "nl", "p": 0.02}, {"lang": "fr", "p": 0.01}]
        assert set(j["ms"]) == {"wav", "vad", "lid", "asr", "checks", "judge", "total"}
        assert j["speech_ms"] == 2500 and svc.host.engine.decoded_in == ["de"]
        # second turn: English at 0.8 -> chip; the transcript is decoded in the session language
        svc.host.engine.queue.append(turn({"en": 0.8, "de": 0.1}, "Could you call me a taxi to the airport?"))
        j = listen(c, tone(3.0), ui_lang="de").json()
        assert (j["decision"], j["reason"], j["offer"], j["reply_lang"], j["turn"]) == ("stay", "unsure", "en", "de", 2)
        assert svc.host.engine.decoded_in[-1] == "de"
        # unsupported language: "I heard Español", decoded in Spanish
        svc.host.engine.queue.append(turn({"es": 0.96, "pt": 0.02}, "Perdone, ¿dónde está el ascensor?"))
        j = listen(c, tone(3.0), ui_lang="de").json()
        assert (j["decision"], j["reason"], j["reply_lang"]) == ("ask", "unsupported", "de")
        assert j["heard"] == {"lang": "es", "lang_name": "Español",
                              "line": "Lo siento, hablo alemán, inglés, francés e italiano. ¿Cuál prefiere?"}
        assert svc.host.engine.decoded_in[-1] == "es"
        assert svc.host.engine.encoder_passes == 3                      # one encoder pass per turn


def test_listen_gates_no_speech_and_not_understood():
    app, svc, _ = make()
    with TestClient(app) as c:
        j = listen(c, np.zeros(SR, np.float32), ui_lang="fr").json()
        assert (j["decision"], j["reason"], j["lang"], j["buttons"], j["transcript"]) == (
            "ask", "no_speech", None, ["fr", "de", "it", "en"], "")
        assert svc.host.engine.encoder_passes == 0                      # G1: Whisper not called
        svc.host.engine.queue.append(turn({"de": 0.99}, "Untertitel der Amara.org-Community"))
        j = listen(c, tone(4.0)).json()
        assert (j["reason"], j["transcript"], j["decision"]) == ("not_understood", "", "ask")


def test_spoken_request_switches_and_locks_then_reply_is_the_fixed_confirm_line():
    app, svc, net = make()
    with TestClient(app) as c:
        svc.host.engine.queue.append(turn({"de": 0.95}, "Ich hätte gern ein Taxi zum Bahnhof."))
        assert listen(c, tone(3.0)).json()["reply_lang"] == "de"
        svc.host.engine.queue.append(turn({"de": 0.6, "en": 0.3}, "Englisch, bitte."))
        j = listen(c, tone(1.2), ui_lang="de").json()
        assert (j["decision"], j["reason"], j["reply_lang"], j["locked"]) == ("switch", "explicit", "en", True)
        r = c.post("/api/voice/reply", json={"text": "Englisch, bitte.", "lang": "en", "session": SID}).json()
        assert r["source"] == "fixed" and r["reply"] == "Of course, I'll speak English." and not net.calls
        svc.host.engine.queue.append(turn({"de": 0.99}, "Wo ist der Fitnessraum?"))
        j = listen(c, tone(4.0), ui_lang="en").json()
        assert (j["decision"], j["reason"], j["offer"], j["reply_lang"]) == ("stay", "locked", "de", "en")


def test_apertus_judge_is_off_by_default():
    """A5 failed with the judge on (EVAL.md): by default only the request patterns decide, no Apertus call."""
    net = FakeNet()
    app, svc, _ = make(net)
    with TestClient(app) as c:
        svc.host.engine.queue.append(turn({"en": 0.95}, "Do you have the breakfast menu in German?"))
        j = listen(c, tone(3.0)).json()
        assert (j["decision"], j["reply_lang"], j["reason"], j["locked"]) == ("switch", "en", "confident", False)
        assert net.bodies("/chat/completions") == [] and svc.judge.calls == 0
        svc.host.engine.queue.append(turn({"en": 0.95}, "Can we speak German, please?"))   # a pattern still works
        j = listen(c, tone(3.0)).json()
        assert (j["decision"], j["reason"], j["reply_lang"], j["locked"]) == ("switch", "explicit", "de", True)


def test_apertus_judges_only_a_language_name_without_a_request_form():
    net = FakeNet()
    app, svc, _ = make(net, judge=True)
    with TestClient(app) as c:
        svc.host.engine.queue.append(turn({"de": 0.95}, "Gibt es die Speisekarte auch auf Englisch?"))
        j = listen(c, tone(3.0)).json()                                 # the judge says E: no request
        assert (j["decision"], j["reply_lang"], j["reason"]) == ("switch", "de", "confident")
        jb = net.bodies("/chat/completions")
        assert len(jb) == 1 and jb[0]["max_tokens"] == 4 and jb[0]["temperature"] == 0
        assert jb[0]["chat_template_kwargs"] == {"enable_thinking": False} and jb[0]["top_logprobs"] == 8
        assert "not chosen yet" in jb[0]["messages"][1]["content"]
        net.judge_letter, net.judge_p = "A", 0.95                       # A at 0.95: a request for English
        svc.host.engine.queue.append(turn({"de": 0.95}, "Ich würde jetzt gern auf Englisch umsteigen, geht das?"))
        j = listen(c, tone(3.0)).json()
        assert (j["decision"], j["reason"], j["reply_lang"], j["locked"]) == ("switch", "explicit", "en", True)
        assert j["ms"]["judge"] >= 0 and "Deutsch" in net.bodies("/chat/completions")[-1]["messages"][1]["content"]
        net.judge_p = 0.6                                               # below 0.8: no request
        svc.host.engine.queue.append(turn({"en": 0.95}, "Is there a French newspaper?"))
        assert listen(c, tone(3.0)).json()["reason"] != "explicit"
        n = len(net.bodies("/chat/completions"))
        svc.host.engine.queue.append(turn({"en": 0.95}, "Is the English menu ready?"))   # names the session language
        listen(c, tone(3.0))
        assert len(net.bodies("/chat/completions")) == n


def test_judge_parser_and_replay_mode():
    lp = lambda p: math.log(p)  # noqa: E731
    resp = {"choices": [{"logprobs": {"content": [{"token": " B", "logprob": lp(0.85), "top_logprobs": [
        {"token": " B", "logprob": lp(0.85)}, {"token": "B", "logprob": lp(0.05)}, {"token": "E", "logprob": lp(0.1)}]}]}}]}
    letter, p = ApertusJudge.parse(resp)
    assert letter == "B" and p == pytest.approx(0.9)
    assert ApertusJudge.parse({"choices": [{"message": {"content": "B"}}]}) == (None, 0.0)
    j = ApertusJudge("http://127.0.0.1:9/v1", "apertus", live=False)
    assert asyncio.run(j.judge("auf Englisch?", "de")) is None and j.calls == 0


def test_errors_limits_and_origin():
    app, svc, _ = make()
    with TestClient(app) as c:
        assert listen(c, headers={"Origin": "http://evil.example"}).status_code == 403          # P9
        assert listen(c, headers={"Origin": "http://testserver"}).status_code == 200            # same origin
        # 5 Dec: a turn may last 30 s (Ask Hemy), so the caps are 1 MB and 30 s (were 512 KB and 12 s)
        r = c.post("/api/voice/listen", content=b"x" * (1025 * 1024), headers={"content-type": "multipart/form-data; b=1"})
        assert (r.status_code, r.json()["error"]) == (413, "too_long")
        r = listen(c, to_wav_pcm16(tone(30.5)))
        assert (r.status_code, r.json()["error"]) == (413, "too_long")
        r = c.post("/api/voice/listen", json={"session": SID})
        assert (r.status_code, r.json()["error"]) == (415, "multipart_only")
        assert listen(c, sid="short").json()["error"] == "bad_field"
        assert listen(c, ui_lang="es").json()["error"] == "bad_field"
        assert listen(c, ui_source="voice").json()["error"] == "bad_field"
        r = c.post("/api/voice/listen", data={"session": SID, "ui_lang": "en"}, files={"x": ("a", b"1")})
        assert (r.status_code, r.json()["error"]) == (400, "bad_audio")
        r = listen(c, b"RIFF....WAVEjunk")
        assert r.status_code == 400 and r.json()["error"] == "bad_audio"
        r = c.post("/api/voice/reply", content=b"text=hi", headers={"content-type": "text/plain"})
        assert (r.status_code, r.json()["error"]) == (415, "json_only")
        assert c.post("/api/voice/end", json={"session": "../../etc"}).json()["error"] == "bad_field"
        r = c.post("/api/voice/tts", json={"text": "x" * 401, "lang": "de"})
        assert (r.status_code, r.json()["error"]) == (413, "too_long")


@pytest.mark.skipif(not __import__("shutil").which("ffmpeg"), reason="ffmpeg not installed")
def test_service_takes_wav_only_unless_ffmpeg_is_turned_on():
    t = np.arange(int(2.5 * SR)) / SR
    a = (0.4 * np.sign(np.sin(2 * np.pi * 220 * t))).astype(np.float32)
    ogg = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "wav", "-i", "pipe:0", "-c:a",
                          "libopus", "-b:a", "48k", "-f", "ogg", "pipe:1"], input=to_wav_pcm16(a),
                         capture_output=True, check=True).stdout
    app, svc, _ = make()                                                # VOICE.md 5.7: not WAV PCM16 16 kHz -> 400
    assert svc.listener.s.ffmpeg is False and VoiceSettings.from_env().ffmpeg is False
    with TestClient(app) as c:
        r = listen(c, ogg)
        assert (r.status_code, r.json()["error"]) == (400, "bad_audio")
    app, svc, _ = make(ffmpeg=True)                                     # HEMY_VOICE_FFMPEG=1, standalone testing
    with TestClient(app) as c:
        svc.host.engine.queue.append(turn({"fr": 0.95}, "Je voudrais un taxi pour la gare, s'il vous plaît."))
        j = listen(c, ogg).json()
        assert (j["reply_lang"], abs(j["speech_ms"] - 2500) < 100) == ("fr", True)


def test_busy_when_another_turn_holds_whisper():
    app, svc, _ = make(busy_wait_s=0.2)
    eng = svc.host.engine
    real_encode = eng.encode

    def slow_encode(audio):
        time.sleep(0.8)
        return real_encode(audio)
    eng.encode = slow_encode
    wav = to_wav_pcm16(tone(2.5))

    async def two():
        return await asyncio.gather(svc.listener.listen(wav, SID, "en"), svc.listener.listen(wav, SID + "x", "en"),
                                    return_exceptions=True)
    res = asyncio.run(two())                                            # either turn may take the lock first
    assert sorted(type(r).__name__ for r in res) == ["BusyError", "dict"], res


def test_replay_mode_turns_voice_off():
    from hemy.voice_app import create_app
    app = create_app(VoiceSettings(engine="cpu", mode="replay", models=Path("/nonexistent")),
                     transport=httpx.MockTransport(FakeNet()))
    with TestClient(app) as c:
        h = c.get("/api/voice/health").json()
        assert (h["ok"], h["mode"], h["loaded"]) == (False, "replay", False)
        r = listen(c, tone(2.5))
        assert (r.status_code, r.json()["error"]) == (503, "voice_offline")


def test_missing_model_and_low_memory_answer_503(monkeypatch):
    from hemy.voice_app import create_app
    app = create_app(VoiceSettings(engine="cpu", models=Path("/nonexistent")), transport=httpx.MockTransport(FakeNet()))
    app.state.voice.vad = app.state.voice.listener.vad = StubVAD()
    with TestClient(app) as c:
        r = listen(c, tone(2.5))
        assert (r.status_code, r.json()["error"]) == (503, "voice_offline")
        h = c.get("/api/voice/health").json()
        assert h["ok"] is False and h["error"] == "voice_offline"
    if not (MODELS / "faster-whisper-large-v3-turbo" / "model.bin").exists():
        return
    import hemy.voice.asr as asr
    monkeypatch.setattr(asr, "mem_available_mb", lambda: 100)
    app = create_app(VoiceSettings(engine="cpu", models=MODELS), transport=httpx.MockTransport(FakeNet()))
    app.state.voice.vad = app.state.voice.listener.vad = StubVAD()
    with TestClient(app) as c:
        r = listen(c, tone(2.5))
        assert (r.status_code, r.json()["error"]) == (503, "low_memory")


def test_dev_mode_serves_src_web_and_first_turn_latency_is_logged_once(caplog):
    app, svc, _ = make()
    with TestClient(app) as c:                                          # default: no static files on the service
        assert c.get("/static/shared/voice.js").status_code == 404
    app, svc, _ = make(dev=True)                                        # HEMY_VOICE_DEV=1: standalone testing
    caplog.set_level(logging.INFO, logger="hemy.voice")
    with TestClient(app) as c:
        r = c.get("/", follow_redirects=False)
        assert r.status_code in (302, 307) and r.headers["location"] in ("/static/voice/", "/static/")
        r = c.get("/static/shared/voice.js")
        assert r.status_code == 200 and "javascript" in r.headers["content-type"]
        for _ in range(3):
            listen(c, tone(2.5))
    firsts = [m for m in caplog.messages if m.startswith("voice: first turn on engine fake")]
    assert len(firsts) == 1 and "lid" in firsts[0] and "asr" in firsts[0] and "load" in firsts[0]
    assert sum(m.startswith("voice turn: ") for m in caplog.messages) == 3


def test_health_reports_models_memory_and_rule():
    app, svc, net = make()
    with TestClient(app) as c:
        h = c.get("/api/voice/health").json()
        assert set(h) >= {"ok", "engine", "loaded", "busy", "mode", "models", "tts_ok", "mem_available_mb", "rule"}
        assert h["ok"] is True and h["tts_ok"] is True and h["models"]["vad"] == "silero-v6.3"
        assert h["models"]["tts"] == {"de": "de_DE-kerstin-medium", "fr": "fr_FR-siwis-medium",
                                      "it": "it_IT-paola-medium", "en": "en_GB-cori-medium",
                                      "ru": "ru_RU-dmitri-medium", "uk": "uk_UA-ukrainian_tts-medium"}
        assert h["rule"] == {"min_speech_act_s": 2.0, "p_act": 0.9, "p_strong": 0.9, "slavic_min_s": 3.0}
        net.piper_down = True
        assert c.get("/api/voice/health").json()["tts_ok"] is False


def test_reply_goes_to_the_porter_without_room_and_with_swiss_spelling():
    app, svc, net = make()
    with TestClient(app) as c:
        r = c.post("/api/voice/reply", json={"text": "Wann gibt es Frühstück?", "lang": "de", "session": SID,
                                             "context": "lobby"}).json()
        assert r["source"] == "porter" and "ß" not in r["reply"] and "Rheinstrasse" in r["reply"]
        body = net.bodies("/api/assistant/ask")[0]
        assert body == {"text": "Wann gibt es Frühstück?", "lang": "de", "room": None, "context": "lobby"}  # P4
        net.porter_down = True                                          # main server unreachable
        r = c.post("/api/voice/reply", json={"text": "Wann gibt es Frühstück?", "lang": "fr"}).json()
        assert (r["source"], r["reply"]) == ("fallback", "Veuillez vous adresser à la réception.")
        net.porter_down, net.porter_status = False, 500
        assert c.post("/api/voice/reply", json={"text": "Bar?", "lang": "it"}).json()["source"] == "fallback"
        assert not net.bodies("/chat/completions")                      # default mode never calls Apertus directly


def test_reply_auto_mode_asks_apertus_directly_only_when_the_porter_is_unreachable():
    net = FakeNet()
    app, svc, _ = make(net, reply_mode="auto")
    with TestClient(app) as c:
        net.porter_down = True
        r = c.post("/api/voice/reply", json={"text": "Wie geht es Ihnen?", "lang": "de"}).json()
        assert r["source"] == "apertus" and "ß" not in r["reply"]
        b = net.bodies("/chat/completions")[-1]
        assert b["chat_template_kwargs"] == {"enable_thinking": False} and "German" in b["messages"][0]["content"]


def test_tts_posts_pinned_voices_and_caches_only_fixed_lines():
    app, svc, net = make()
    with TestClient(app) as c:
        for lang, voice in (("de", "de_DE-kerstin-medium"), ("fr", "fr_FR-siwis-medium"),
                            ("it", "it_IT-paola-medium"), ("en", "en_GB-cori-medium")):
            r = c.post("/api/voice/tts", json={"text": "Test.", "lang": lang})
            assert r.status_code == 200 and r.content[:4] == b"RIFF" and r.headers["content-type"] == "audio/wav"
            assert r.headers["cache-control"] == "no-store" and net.bodies("/synthesize")[-1]["voice"] == voice
        assert c.post("/api/voice/tts", json={"text": "Die Strasse ist gross.", "lang": "de"}).status_code == 200
        assert net.bodies("/synthesize")[-1]["text"] == "Die Straße ist groß."
        n = len(net.bodies("/synthesize"))
        fixed = "Grüezi! Gerne spreche ich Deutsch mit Ihnen."
        assert c.post("/api/voice/tts", json={"text": fixed, "lang": "de"}).headers["x-hemy-tts-cache"] == "miss"
        assert c.post("/api/voice/tts", json={"text": fixed, "lang": "de"}).headers["x-hemy-tts-cache"] == "hit"
        c.post("/api/voice/tts", json={"text": "Ihr Taxi kommt um 7 Uhr.", "lang": "de"})
        c.post("/api/voice/tts", json={"text": "Ihr Taxi kommt um 7 Uhr.", "lang": "de"})
        assert len(net.bodies("/synthesize")) == n + 3                    # replies are never cached
        net.piper_down = True
        r = c.post("/api/voice/tts", json={"text": "Hallo zusammen.", "lang": "de"})
        assert (r.status_code, r.json()["error"]) == (503, "tts_offline")


# ============================================================================================ privacy
def test_p1_listen_writes_no_file(monkeypatch, tmp_path):
    tmp = tmp_path / "tmpdir"
    tmp.mkdir()
    monkeypatch.setenv("TMPDIR", str(tmp))
    monkeypatch.setattr(tempfile, "tempdir", None)

    def no_rollover(self, *a, **k):
        raise AssertionError("a multipart part rolled over to disk")
    monkeypatch.setattr(tempfile.SpooledTemporaryFile, "rollover", no_rollover)
    real_open, real_os_open, writes = builtins.open, os.open, []

    def guarded_open(file, mode="r", *a, **k):
        if any(ch in str(mode) for ch in "wax+"):
            writes.append(str(file))
            raise AssertionError(f"opened for writing: {file}")
        return real_open(file, mode, *a, **k)

    def guarded_os_open(path, flags, *a, **k):
        if flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT):
            writes.append(str(path))
            raise AssertionError(f"opened for writing: {path}")
        return real_os_open(path, flags, *a, **k)
    watched = [SRC, SRC / "hemy", SRC / "hemy" / "voice"]
    before = {d: {p.name for p in d.iterdir()} for d in watched}
    app, svc, _ = make()
    with TestClient(app) as c:
        listen(c, tone(1.0))                                             # warm the app outside the guard
        with monkeypatch.context() as m:
            m.setattr(builtins, "open", guarded_open)
            m.setattr(io, "open", guarded_open)
            m.setattr(os, "open", guarded_os_open)
            # negative controls: the guards do catch a write, a temporary file and a spooled part going to disk
            for probe in (lambda: open(tmp / "probe", "wb"), tempfile.TemporaryFile,
                          lambda: tempfile.SpooledTemporaryFile(max_size=4).write(b"0123456789")):
                with pytest.raises(AssertionError):
                    probe()
            writes.clear()
            for _ in range(3):
                svc.host.engine.queue.append(turn({"de": 0.95}, "Ich habe meinen Schlüssel verloren."))
                assert listen(c, tone(10.0)).status_code == 200          # a 320 KB upload, the 10 s cap
            assert c.post("/api/voice/end", json={"session": SID}).status_code == 200
    assert writes == [] and list(tmp.iterdir()) == []
    assert {d: {p.name for p in d.iterdir()} for d in watched} == before


@needs_silero
def test_p1_onnxruntime_telemetry_is_off(tmp_path):
    """onnxruntime 1.32 writes TMPDIR/.ses and a telemetry queue under ~/.cache/Microsoft/DeveloperTools/ (and can
    upload it) unless ORT_DISABLE_TELEMETRY is set before it is imported; importing hemy.voice sets it."""
    tmp, cache = tmp_path / "tmp", tmp_path / "cache"
    tmp.mkdir()
    cache.mkdir()
    env = {k: v for k, v in os.environ.items() if k != "ORT_DISABLE_TELEMETRY"}
    env.update(TMPDIR=str(tmp), XDG_CACHE_HOME=str(cache), PYTHONPATH=str(SRC), PYTHONDONTWRITEBYTECODE="1")
    code = ("import numpy as np; from hemy.voice.vad import VAD; import sys; "
            "v = VAD(sys.argv[1]); print(v.speech((0.1 * np.random.default_rng(0).standard_normal(32000))"
            ".astype(np.float32)).speech_s >= 0)")
    out = subprocess.run([sys.executable, "-c", code, str(SILERO)], cwd=SRC, env=env, capture_output=True, text=True,
                         timeout=120)
    assert out.returncode == 0 and out.stdout.strip() == "True", out.stderr[-2000:]
    assert list(tmp.iterdir()) == [] and [p for p in cache.rglob("*")] == []


def test_p4_import_graph_and_no_hotel_data():
    code = ("import sys, hemy.voice_app, hemy.voice_api; "
            "print(' '.join(sorted(m for m in sys.modules if m == 'hemy' or m.startswith('hemy.'))))")
    env = {**os.environ, "HEMY_VOICE_ENGINE": "fake", "PYTHONPATH": str(SRC)}
    mods = subprocess.run([sys.executable, "-c", code], cwd=SRC, env=env, capture_output=True, text=True,
                          check=True).stdout.split()
    banned = {"hemy.store", "hemy.engine", "hemy.checkin", "hemy.questions", "hemy.api", "hemy.config", "hemy.porter",
              "hemy.llm", "hemy.assistant", "hemy.events", "hemy.i18n"}
    assert "hemy.voice_app" in mods and not banned & set(mods)
    code = "import sys, hemy.voice_api; print(' '.join(sorted(m for m in sys.modules if m.startswith('hemy'))))"
    mods = subprocess.run([sys.executable, "-c", code], cwd=SRC, env=env, capture_output=True, text=True,
                          check=True).stdout.split()
    assert mods == ["hemy", "hemy.voice_api"]                          # the router holds no model and no hemy code
    files = sorted((SRC / "hemy" / "voice").glob("*.py")) + [SRC / "hemy" / "voice_app.py", SRC / "hemy" / "voice_api.py"]
    for f in files:
        t = f.read_text(encoding="utf-8")
        assert "HEMY_DATA" not in t and "HEMY_STATE" not in t, f
        assert not re.search(r"\b(gender|age|emotion|speaker|voiceprint|embedding)\b", t, re.I), f   # P2/P3


def test_p2_no_model_other_than_whisper_silero_and_glotlid():
    """P2: the only models hemy/voice* loads are those of VOICE.md 3.1, each from its pinned local folder."""
    files = sorted((SRC / "hemy" / "voice").glob("*.py")) + [SRC / "hemy" / "voice_app.py", SRC / "hemy" / "voice_api.py"]
    loads = []
    for f in files:
        for i, l in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if re.search(r"InferenceSession\(|load_model\(|WhisperModel\(|ctranslate2\.models|from_pretrained|"
                         r"hf_hub_download|snapshot_download|\bpipeline\(|import torch|transformers|speechbrain|"
                         r"pyannote|resemblyzer|ecapa|wespeaker|nemo_toolkit", l):
                loads.append((f.name, l.strip().split("(")[0].split("=")[-1].strip()))
    assert sorted(loads) == [("asr.py", "WhisperModel"), ("lid.py", "fasttext.load_model"),
                             ("vad.py", "ort.InferenceSession")], loads
    from hemy.voice.settings import VoiceSettings as VS
    s = VS(models=Path("/m"))
    assert (s.whisper_dir, s.vad_path, s.glotlid_path) == (
        Path("/m/faster-whisper-large-v3-turbo"), Path("/m/silero-vad-v6.3/silero_vad.onnx"),
        Path("/m/glotlid/model_v4.ftz"))


def test_p5_no_transcript_or_session_in_logs(caplog):
    sentinel = "SENTINEL-ZIMMER-4242"
    net = FakeNet()
    net.porter_answer = f"Antwort {sentinel}"
    app, svc, _ = make(net)
    caplog.set_level(logging.DEBUG)
    with TestClient(app) as c:
        svc.host.engine.queue.append(turn({"de": 0.95}, f"Mein Zimmer ist {sentinel}, bitte."))
        assert listen(c, tone(3.0)).json()["transcript"].endswith(f"{sentinel}, bitte.")
        assert c.post("/api/voice/reply", json={"text": f"Zimmer {sentinel}", "lang": "de",
                                                "session": SID}).status_code == 200
        c.post("/api/voice/tts", json={"text": f"Zimmer {sentinel}", "lang": "de"})
    assert "voice turn: decision=switch" in caplog.text                 # the one line per turn is there
    assert sentinel not in caplog.text and SID not in caplog.text


def test_p6_end_and_ttl_wipe_the_language():
    app, svc, _ = make()
    now = [5000.0]
    svc.sessions.clock = lambda: now[0]
    with TestClient(app) as c:
        svc.host.engine.queue.append(turn({"fr": 0.95}, "Je voudrais un taxi pour la gare."))
        assert listen(c, tone(3.0)).json()["reply_lang"] == "fr"
        assert listen(c, tone(1.0), ui_lang="fr").json()["reply_lang"] == "fr"    # short: stays French
        assert c.post("/api/voice/end", json={"session": SID}).json() == {"ok": True}
        j = listen(c, tone(1.0), ui_lang="en").json()
        assert (j["decision"], j["turn"], j["reply_lang"]) == ("ask", 1, "en")     # a first turn again
        svc.host.engine.queue.append(turn({"it": 0.95}, "Vorrei prenotare un tavolo per stasera."))
        assert listen(c, tone(3.0)).json()["reply_lang"] == "it"
        now[0] += 601                                                   # 10 minutes idle
        j = listen(c, tone(1.0), ui_lang="en").json()
        assert (j["decision"], j["turn"]) == ("ask", 1)


# ============================================================================================ router (main server)
def _main_app(voice_app):
    """A test main server: a copy of api.py's api_guard (origin rule; /api/voice/ exempt from JSON-only) and the
    voice router, which reaches the voice app in-process."""
    import hemy.voice_api as va

    class _E(Exception):
        def __init__(self, code, status):
            self.code, self.status = code, status

    async def api_guard(request: Request):
        if request.method in ("GET", "HEAD", "OPTIONS") or not request.url.path.startswith("/api/"):
            return
        origin = request.headers.get("origin")
        if origin is not None:
            host = (request.headers.get("host") or "").lower()
            if origin.lower() not in (f"http://{host}", f"https://{host}"):
                raise _E("cross_origin", 403)
        if request.url.path.startswith("/api/voice/"):
            return
        ctype = (request.headers.get("content-type") or "").split(";")[0].strip().lower()
        if ctype != "application/json":
            raise _E("json_only", 415)

    from fastapi import Depends
    app = FastAPI(dependencies=[Depends(api_guard)])

    @app.exception_handler(_E)
    async def _h(_, e):
        return JSONResponse({"error": e.code, "message": e.code}, status_code=e.status)
    app.include_router(va.router)
    return app


def test_router_forwards_multipart_and_guards_origin_and_size(monkeypatch):
    import hemy.voice_api as va
    voice_app, svc, _ = make()
    seen = []
    real = httpx.AsyncClient

    def client(*a, **k):                                                # only the router's client (no transport)
        if k.get("transport") is None:
            k["transport"] = httpx.ASGITransport(app=voice_app)
        return real(*a, **k)
    monkeypatch.setattr(va.httpx, "AsyncClient", client)
    orig_listen = svc.listener.listen

    async def counting(*a, **k):
        seen.append(1)
        return await orig_listen(*a, **k)
    svc.listener.listen = counting
    main = _main_app(voice_app)
    with TestClient(main) as c:
        svc.host.engine.queue.append(turn({"it": 0.95}, "Vorrei un taxi per la stazione, per favore."))
        r = listen(c, tone(3.0))
        assert r.status_code == 200 and r.json()["reply_lang"] == "it" and set(r.json()) == RESPONSE_KEYS
        r = listen(c, tone(3.0), headers={"Origin": "http://evil.example"})
        assert (r.status_code, r.json()["error"]) == (403, "cross_origin")
        r = c.post("/api/voice/listen", content=b"x" * (1100 * 1024),
                   headers={"content-type": "multipart/form-data; boundary=x"})
        assert (r.status_code, r.json()["error"]) == (413, "too_long")
        assert len(seen) == 1                                           # the voice service saw neither
        assert c.get("/api/voice/health").json()["ok"] is True
        r = c.post("/api/voice/tts", json={"text": "Buonasera!", "lang": "it"})
        assert r.status_code == 200 and r.content[:4] == b"RIFF" and r.headers["cache-control"] == "no-store"
        assert c.post("/api/voice/end", json={"session": SID}).json() == {"ok": True}


def test_router_answers_voice_offline_when_the_service_is_down(monkeypatch):
    monkeypatch.setenv("HEMY_VOICE_URL", "http://127.0.0.1:9")
    with TestClient(_main_app(make()[0])) as c:
        r = c.get("/api/voice/health")
        assert r.status_code == 503 and r.json()["ok"] is False and r.json()["error"] == "voice_offline"
        r = listen(c, tone(1.0))
        assert (r.status_code, r.json()["error"]) == (503, "voice_offline")


# ============================================================================================ real Whisper (opt-in)
def _real_ready() -> str | None:
    if os.environ.get("HEMY_VOICE_REAL") != "1":
        return "set HEMY_VOICE_REAL=1 to load Whisper large-v3-turbo (about 1.4 GiB) for these tests"
    if not (MODELS / "faster-whisper-large-v3-turbo" / "model.bin").exists() or not SILERO.exists():
        return "models missing in ~/models/hemy-voice (src/tools/voice/fetch_models.sh)"
    from hemy.voice.settings import mem_available_mb
    if (mem_available_mb() or 0) < int(os.environ.get("HEMY_VOICE_MIN_MEM_MB", "2600")):
        return "less MemAvailable than HEMY_VOICE_MIN_MEM_MB"
    return None


@pytest.fixture(scope="module")
def real_client():
    why = _real_ready()
    if why:
        pytest.skip(why)
    from hemy.voice_app import create_app
    s = VoiceSettings(engine="cpu", models=MODELS, min_mem_mb=int(os.environ.get("HEMY_VOICE_MIN_MEM_MB", "2600")))
    app = create_app(s, transport=httpx.MockTransport(FakeNet()))
    with TestClient(app) as c:
        yield c, app.state.voice


def _clips(set_name: str, lang: str, n: int) -> list[dict]:
    man = jsonl("manifest.jsonl")
    bench = {r["id"]: r for r in CPU_ROWS}
    rows = [r for r in man if r["set"] == set_name and r["lang"] == lang and (DATA / r["path"]).exists()
            and (set_name != "fleurs" or r["id"] in bench)]
    return rows[:n]


@pytest.mark.parametrize("lang", ["de", "fr", "it", "en"])
def test_real_lid_on_three_fleurs_clips_per_language(real_client, lang):
    sf = pytest.importorskip("soundfile")
    c, svc = real_client
    bench = {r["id"]: r for r in CPU_ROWS}
    clips = _clips("fleurs", lang, 3)
    assert len(clips) == 3
    for i, r in enumerate(clips):
        a, _ = sf.read(str(DATA / r["path"]), dtype="float32")
        before = svc.host.engine.encoder_passes
        j = listen(c, to_wav_pcm16(a[: 12 * SR]), sid=f"real{lang}{i:014d}").json()
        assert svc.host.engine.encoder_passes == before + 1            # one encoder pass per turn
        assert (j["lang"], j["decision"], j["reply_lang"], j["reason"]) == (lang, "switch", lang, "confident"), r["id"]
        assert j["confidence"] >= 0.9 and len(j["transcript"].split()) >= 4 and j["engine"] == "cpu"
        full = bench[r["id"]]["lid"].get("full|feature")
        if full and len(a) <= 12 * SR:
            assert full["top"] == j["lang"]                             # same label as the CPU benchmark


def test_real_swiss_german_basel_clips_come_out_german(real_client):
    sf = pytest.importorskip("soundfile")
    c, _ = real_client
    rows = [r for r in jsonl("manifest.jsonl") if r["set"] == "asgdts" and r.get("canton") == "BL"
            and (DATA / r["path"]).exists()][:3]
    if not rows:
        pytest.skip("ASGDTS clips not fetched")
    switched = 0
    for i, r in enumerate(rows):
        a, _ = sf.read(str(DATA / r["path"]), dtype="float32")
        j = listen(c, to_wav_pcm16(a[: 12 * SR]), sid=f"realBL{i:014d}").json()
        assert j["decision"] in ("switch", "ask"), r["id"]
        if j["decision"] == "switch":                                   # never a wrong language
            assert (j["reply_lang"], j["reason"]) == ("de", "confident"), r["id"]
            switched += 1
        else:                                                           # asked: Deutsch is on the first button
            assert j["buttons"][0] == "de", r["id"]
    assert switched >= 2


def test_real_p1_no_file_with_the_real_engine(real_client, monkeypatch, tmp_path):
    c, svc = real_client
    tmp = tmp_path / "tmpdir"
    tmp.mkdir()
    monkeypatch.setenv("TMPDIR", str(tmp))
    monkeypatch.setattr(tempfile, "tempdir", None)
    clips = _clips("fleurs", "de", 1)
    sf = pytest.importorskip("soundfile")
    a, _ = sf.read(str(DATA / clips[0]["path"]), dtype="float32")
    assert listen(c, to_wav_pcm16(a[: 10 * SR]), sid="realP1x0000000000").status_code == 200
    assert list(tmp.iterdir()) == []
