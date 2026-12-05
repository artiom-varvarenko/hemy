"""Saturday 5 Dec 2026 (captain's points): the two ways back into the room, and "call the night manager" from Ask.

- Ask: a lost key together with "no questions", "another way?" or "why?", or such a remark right after Hemy's lost-key
  offer -> the fixed two-ways line in the guest's language, offer ["lost_key", "call"], no start. A plain "I lost my
  key" still starts the check.
- Lost-key questions: the same remark sent to /say or /spoken -> {"explain": "two_ways", "text", "offer"} and nothing
  else changes (no score, no trace entry, no counter, the same question open); every other text as before.
- POST /api/assistant/call: a night call with reason "ask" (no room), at most 3 a minute; off -> {ok: false, number}.
- GET /api/catalog: call true/false. Ask answers that name the reception or the night manager carry offer ["call"].
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from hemy import assistant as A
from hemy.config import NIGHT_NUMBER
from hemy.i18n import t
from test_engine import desk_guest, hemy, make_app

REMARKS = {
    "en": ["I don't want to answer questions", "Is there another way?", "Why do you need to know that?",
           "no more questions please", "skip the questions", "why all these questions?"],
    "de": ["Ich will keine Fragen beantworten", "Gibt es einen anderen Weg?", "Warum fragen Sie das?",
           "Ich möchte nicht antworten", "Wozu die Fragen?"],
    "gsw": ["Ich wott kei Frage beantworte", "Git's en andere Weg?", "Wieso fröged Sie das?"],
    "fr": ["Je ne veux pas répondre à ces questions", "Il y a une autre solution ?", "Pourquoi ces questions ?",
           "Je ne veux pas répondre", "Pourquoi vous me demandez ça ?"],
    "it": ["Non voglio rispondere alle domande", "C'è un altro modo?", "Perché queste domande?",
           "Non voglio rispondere", "Perché mi chiede questo?"],
    "ru": ["Не хочу отвечать на вопросы", "Есть другой способ?", "Зачем эти вопросы?", "Почему вы спрашиваете?"],
    "uk": ["Не хочу відповідати на питання", "Є інший спосіб?", "Навіщо ці питання?", "Чому ви питаєте?"],
}
ANSWERS_NOT_REMARKS = ["I don't know", "I do not remember", "I don't know the answer", "Ich weiss es nicht",
                       "Weiss nöd", "je ne sais pas", "je ne me souviens pas", "non lo so", "non ricordo", "не знаю",
                       "не пам'ятаю", "no", "the second one", "Gin tonic", "Is there another towel?",
                       "we came by train", "I lost my key", "which way to the station?"]


@pytest.mark.parametrize("text", [x for xs in REMARKS.values() for x in xs])
def test_remark_words(text):
    assert A.two_ways_remark(text)


@pytest.mark.parametrize("text", ANSWERS_NOT_REMARKS)
def test_answers_are_not_remarks(text):
    assert not A.two_ways_remark(text)


def _client(tmp_path, **env):
    return TestClient(make_app(tmp_path))


LOST_AND_UNWILLING = [("I lost my key but I don't want to answer questions", "en"),
                      ("Ich habe meinen Schlüssel verloren, aber ich will keine Fragen beantworten", "de"),
                      ("J'ai perdu ma clé mais je ne veux pas répondre à des questions", "fr"),
                      ("Ho perso la chiave ma non voglio rispondere alle domande", "it"),
                      ("Ich ha min Schlüssel verlore, ich wott kei Frage beantworte", "de"),
                      ("Я потерял ключ, но не хочу отвечать на вопросы", "ru"),
                      ("Я загубив ключ, але не хочу відповідати на питання", "uk")]


@pytest.mark.parametrize("text,lang", LOST_AND_UNWILLING)
def test_ask_lost_and_unwilling_gets_two_ways(tmp_path, text, lang):
    with _client(tmp_path) as c:
        r = c.post("/api/assistant/ask", json={"text": text, "lang": "en", "history": []}).json()
    assert r["answer"] == A.TWO_WAYS[lang] and r["offer"] == ["lost_key", "call"] and "start" not in r
    assert r["lang"] == lang


@pytest.mark.parametrize("follow,lang", [("I don't want all these questions", "en"), ("Is there another way?", "en"),
                                         ("Gibt es einen anderen Weg?", "de"), ("Pourquoi ces questions ?", "fr"),
                                         ("Perché queste domande?", "it"), ("Есть другой способ?", "ru")])
def test_ask_remark_after_the_offer(tmp_path, follow, lang):
    with _client(tmp_path) as c:
        first = c.post("/api/assistant/ask", json={"text": "I lost my key", "lang": "en", "history": []}).json()
        assert first["start"] == "lost_key"
        hist = [{"q": "I lost my key", "a": first["answer"]}]
        r = c.post("/api/assistant/ask", json={"text": follow, "lang": "en", "history": hist}).json()
    assert r["answer"] == A.TWO_WAYS[lang] and r["offer"] == ["lost_key", "call"] and "start" not in r


def test_ask_plain_lost_key_still_starts_and_another_way_elsewhere_does_not_explain(tmp_path):
    with _client(tmp_path) as c:
        for text in ("I lost my key", "Ich habe meinen Schlüssel verloren", "J'ai perdu ma clé", "Ho perso la chiave"):
            r = c.post("/api/assistant/ask", json={"text": text, "lang": "en", "history": []}).json()
            assert r["start"] == "lost_key" and "offer" not in r, text
        hist = [{"q": "Where is the station?", "a": "The station is 10 minutes away."}]
        r = c.post("/api/assistant/ask", json={"text": "Is there another way?", "lang": "en", "history": hist}).json()
        assert r.get("offer") != ["lost_key", "call"]


def _open_session(c, lang="en"):
    room = desk_guest(c, lang=lang)
    sid = c.post("/api/lostkey/start", json={"room": room, "lang": lang}).json()["sid"]
    q = c.get(f"/api/lostkey/{sid}/question").json()
    return sid, q


@pytest.mark.parametrize("lang,text", [("en", "I don't want to answer questions"), ("de", "Gibt es einen anderen Weg?"),
                                       ("fr", "Pourquoi ces questions ?"), ("it", "Non voglio rispondere"),
                                       ("en", "Не хочу отвечать на вопросы")])
def test_lostkey_say_remark_changes_nothing(tmp_path, lang, text):
    app = make_app(tmp_path)
    with TestClient(app) as c:
        sid, q = _open_session(c, lang)
        before = hemy(app).db.session_get(sid)
        r = c.post(f"/api/lostkey/{sid}/say", json={"text": text}).json()
        assert r == {"explain": "two_ways", "text": A.TWO_WAYS_LK[lang], "offer": ["continue", "call"]}
        after = hemy(app).db.session_get(sid)
        assert after["state"] == before["state"] and after.get("score") == before.get("score")
        q2 = c.get(f"/api/lostkey/{sid}/question").json()
        assert q2["qid"] == q["qid"]                     # the same question stays open


def test_lostkey_spoken_remark_changes_nothing(tmp_path):
    app = make_app(tmp_path)
    with TestClient(app) as c:
        sid, q = _open_session(c, "de")
        before = hemy(app).db.session_get(sid)
        r = c.post(f"/api/lostkey/{sid}/spoken", json={"qid": q["qid"], "text": "Warum fragen Sie das?"})
        if r.status_code == 404:
            pytest.skip("HEMY_VOICE_ANSWERS off in this build")
        assert r.json() == {"explain": "two_ways", "text": A.TWO_WAYS_LK["de"], "offer": ["continue", "call"]}
        assert hemy(app).db.session_get(sid)["state"] == before["state"]
        assert c.get(f"/api/lostkey/{sid}/question").json()["qid"] == q["qid"]


def test_lostkey_say_other_text_as_before(tmp_path):
    app = make_app(tmp_path)
    with TestClient(app) as c:
        sid, q = _open_session(c)
        r = c.post(f"/api/lostkey/{sid}/say", json={"text": "I don't know"}).json()
        assert "explain" not in r and "next" in r
        r = c.post("/api/lostkey/nosuchsession0000000/say", json={"text": "Is there another way?"})
        assert "explain" not in r.text


def test_assistant_call_on_off_and_limit(tmp_path, monkeypatch):
    app = make_app(tmp_path)
    with TestClient(app) as c:
        assert c.get("/api/catalog").json()["call"] is True
        r = c.post("/api/assistant/call", json={"lang": "de"}).json()
        assert r["ok"] is True and r["number"] == NIGHT_NUMBER and isinstance(r["wait_s"], int)
        assert isinstance(r["call_id"], str) and len(r["call_id"]) == 22
        calls = c.get("/api/staff/calls").json()["calls"]
        mine = [x for x in calls if x["id"] == r["call_id"]]
        assert mine and mine[0]["reason"] == "ask" and mine[0]["room"] is None and mine[0]["open"]
        assert c.get(f"/api/lostkey/call/{r['call_id']}").json()["state"] == "calling"
        assert c.post("/api/assistant/call", json={"lang": "en"}).json()["ok"] is True
        assert c.post("/api/assistant/call", json={}).json()["ok"] is True
        r4 = c.post("/api/assistant/call", json={"lang": "en"}).json()      # the fourth within a minute
        assert r4["ok"] is False and r4["number"] == NIGHT_NUMBER
        hemy(app).settings.night_call = False
        assert c.get("/api/catalog").json()["call"] is False
        assert c.post("/api/assistant/call", json={"lang": "en"}).json() == {"ok": False, "number": NIGHT_NUMBER}


def test_way_out_answers_offer_the_call(tmp_path):
    with _client(tmp_path) as c:
        r = c.post("/api/assistant/ask", json={"text": "Is there a casino in the hotel?", "lang": "en",
                                               "history": []}).json()
        if A.names_way_out(r["answer"]):
            assert r["offer"] == ["call"]
        r = c.post("/api/assistant/ask", json={"text": "What is the Wi-Fi password?", "lang": "en",
                                               "history": []}).json()
        assert "offer" not in r
    assert A.names_way_out(t("lostkey_tap", "en")) is False
    for lg in ("en", "de", "fr", "it", "ru", "uk"):
        assert A.names_way_out(A.canned_answer("other", lg, A.load_info())), lg
