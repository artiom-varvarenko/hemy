"""Russian (5th) and Dutch (6th) guest language, Sat 5 Dec: hemy/i18n_more.py, questions.yaml, web/kiosk/strings.more.js.

What is pinned: every fixed text, option label and question exists in both languages with the same slots as English;
a whole lost-key session comes back in the language; Ask Hemy reads Dutch as Dutch and keeps a Russian or Dutch
screen; the four first languages are unchanged; a language Hemy has no texts for still gets English.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from hemy import assistant as A
from hemy import i18n, i18n_more
from hemy.questions import QuestionBank
from test_engine import desk_guest, make_app, run_session

SRC = Path(__file__).resolve().parent.parent
MORE = ("ru", "nl")
CYR = re.compile(r"[а-яё]", re.I)
SLOT = re.compile(r"\{(\w+)\}")


def _reads_as(text: str, lang: str) -> bool:
    """Russian text has Cyrillic letters; Dutch text has none."""
    return bool(CYR.search(text)) if lang == "ru" else not CYR.search(text)


def test_languages_are_six():
    assert i18n.LANGS == ("en", "de", "fr", "it", "ru", "nl")
    assert [i18n.lang_or_en(x) for x in ("ru", "nl", "RU", "nl-BE", "es", None, 7)] == ["ru", "nl", "ru", "nl", "en", "en", "en"]


@pytest.mark.parametrize("lang", MORE)
def test_every_fixed_text_exists_with_the_english_slots(lang):
    for table in (i18n.TEXT, i18n.TEXT_EVENING):
        for key, row in table.items():
            assert row.get(lang), f"{key}: no {lang} text"
            assert sorted(SLOT.findall(row[lang])) == sorted(SLOT.findall(row["en"])), key
            assert _reads_as(row[lang], lang) or lang == "ru", key
            assert not i18n.banned_terms_in(row[lang]), key
    # nothing tells a guest to show an ID (the lead's ruling R7), in any wording
    assert "паспорт" not in i18n.TEXT["granted_limited"]["ru"] and "документ" not in i18n.TEXT["granted_limited"]["ru"]
    assert "identiteit" not in i18n.TEXT["granted_limited"]["nl"] and "paspoort" not in i18n.TEXT["granted_limited"]["nl"]


@pytest.mark.parametrize("lang", MORE)
def test_every_option_label_exists(lang):
    values = list(i18n.VALUE_LABELS) + list(i18n.ID_LABELS)
    for v in values:
        assert v in i18n_more.LABELS_MORE, f"no {lang} label for {v!r}"
        lab = i18n.value_label(v, lang)
        assert lab and not i18n.banned_terms_in(lab), v
    assert i18n.value_label("a value nobody translated", lang) == "a value nobody translated"
    assert i18n.value_label("Rivella", lang) == "Rivella"                      # a brand name stays itself


def test_dates_parties_and_times():
    sun = dt.datetime(2026, 12, 6, 11, 0)
    assert i18n.date_label(sun.date(), "ru") == "Воскресенье, 6 декабря"
    assert i18n.date_label(sun.date(), "nl") == "Zondag 6 december"
    assert i18n.until_text(sun, "ru", False) == "11:00" and i18n.until_text(sun, "nl", False) == "11:00"
    assert i18n.until_text(sun, "ru", True) == "11:00, воскресенье, 6 декабря"
    assert i18n.until_text(sun, "nl", True) == "zondag 6 december om 11:00"
    assert i18n.value_label("before 18:00", "ru") == "До 18:00" and i18n.value_label("after 21:00", "nl") == "Na 21:00"
    assert [i18n.party_label(a, c, "ru") for a, c in ((1, 0), (2, 1), (3, 2), (5, 5), (11, 21))] == [
        "1 взрослый", "2 взрослых и 1 ребёнок", "3 взрослых и 2 ребёнка", "5 взрослых и 5 детей", "11 взрослых и 21 ребёнок"]
    assert [i18n.party_label(a, c, "nl") for a, c in ((1, 0), (2, 1), (2, 3))] == [
        "1 volwassene", "2 volwassenen en 1 kind", "2 volwassenen en 3 kinderen"]
    assert i18n.value_label("meal:dinner|1", "ru") == "Вчера, ужин" and i18n.value_label("meal:lunch|0", "nl") == "Vandaag, lunch"
    assert i18n.value_label("ch:bar+restaurant", "nl") == "De bar en het restaurant"
    # the first four are what they were
    assert i18n.date_label(sun.date(), "de") == "Sonntag, 6. Dezember" and i18n.party_label(2, 1, "en") == "2 adults and 1 child"
    assert i18n.value_label("Beer", "fr") == "Bière" and i18n.value_label("meal:dinner|1", "it") == "Ieri, cena"


@pytest.mark.parametrize("lang", MORE)
def test_every_question_has_a_text(lang):
    bank = QuestionBank()
    assert not bank.problems and len(bank.templates) >= 32
    for tid, tpl in bank.templates.items():
        txt = tpl.text.get(lang)
        assert txt and txt.endswith("?") and txt.count("?") == 1, tid
        assert _reads_as(txt, lang), tid
        assert not re.search(r"\d", txt), tid


@pytest.mark.parametrize("lang", MORE)
def test_a_whole_lost_key_session_in_the_language(tmp_path, lang):
    app = make_app(tmp_path)
    with TestClient(app) as c:
        room = desk_guest(c, first="Mila", participant="P21", lang=lang)
        st = c.post("/api/lostkey/start", json={"room": room, "lang": lang}).json()
        assert _reads_as(st["greeting"], lang) and "Hemy" in st["greeting"], st["greeting"]
        q = c.get(f"/api/lostkey/{st['sid']}/question").json()
        bank = QuestionBank()
        assert q["text"] in {t.text[lang] for t in bank.templates.values()}, q["text"]
        assert q["options"][-1]["label"] == i18n.t("dont_know", lang) or any(
            o["label"] == i18n.t("dont_know", lang) for o in q["options"])
        sid, res, n = run_session(c, app, room, lang=lang)
        assert res["done"] and res["outcome"] in ("FULL", "LIMITED"), res      # every answer was right
        assert _reads_as(res["message"], lang), res["message"]
        assert res["title"] in (i18n.t("title_full", lang), i18n.t("title_limited", lang))
        assert res["key"]["room"] == room and room in res["message"]


@pytest.mark.parametrize("lang", MORE)
def test_a_stranger_gets_the_manager_in_the_language(tmp_path, lang):
    app = make_app(tmp_path)
    with TestClient(app) as c:
        room = desk_guest(c, first="Noor", participant="P22", lang=lang)
        sid, res, n = run_session(c, app, room, lang=lang, strategy="dk")
        assert res["done"] and res["outcome"] == "HUMAN" and not res.get("key"), res
        assert res["title"] == i18n.t("title_human", lang) and _reads_as(res["message"], lang)


def test_ask_reads_dutch_and_keeps_the_screen():
    nl = ("Wanneer en waar is het ontbijt?", "Wat is het wifi-wachtwoord?", "Kan ik later uitchecken?",
          "Kunt u een taxi voor mij bestellen?", "Ik ben mijn sleutel kwijt", "Hoe laat is het zwembad open?")
    for text in nl:
        for screen in ("en", "de", "nl"):
            assert A.message_lang(text, screen) == "nl", (text, screen)
        assert A.message_lang(text, "en", "voice", "nl") == "nl", text
        assert A.message_lang(text, "en", "voice", "de") == "nl", text     # a Dutch turn that was labelled German
    # unsure and short: the screen's language, also a Russian or Dutch one
    assert [A.message_lang(x, "ru") for x in ("wifi", "214", "ok")] == ["ru", "ru", "ru"]
    assert [A.message_lang(x, "nl") for x in ("wifi", "214", "ok")] == ["nl", "nl", "nl"]
    assert A.message_lang("Dank u wel, tot ziens", "nl") == "nl"
    # the others are read as before
    assert A.message_lang("Когда и где завтрак?", "en") == "ru" and A.message_lang("Когда и где завтрак?", "nl") == "ru"
    assert A.message_lang("What time is breakfast?", "nl") == "en" and A.message_lang("What time is breakfast?", "ru") == "en"
    assert A.message_lang("Ich habe meinen Schlüssel verloren", "nl") == "de"
    assert A.message_lang("Wo isch s Zmorge?", "en") == "de" and A.message_lang("Het's no Zmorge?", "en") == "de"
    assert A.message_lang("Où est le petit-déjeuner ?", "nl") == "fr" and A.message_lang("Dov'è la colazione?", "ru") == "it"
    assert A.message_lang("wifi", "en") == "en" and A.message_lang("wifi", "de") == "de"
    assert A.message_lang("ok", "ru", "voice", "en") == "en"                # a spoken turn: what was heard


def test_ask_knows_a_lost_key_in_dutch():
    for text in ("Ik ben mijn sleutel kwijt", "Ik heb mijn sleutel verloren", "Mijn kamerkaart werkt niet",
                 "Ik ben mijn kamerkaart vergeten", "Ik kan mijn kamer niet in"):
        assert A.lost_key_words(text) == "lost", text
    assert A.lost_key_words("Ik heb een sleutel gevonden") == "not"
    assert A.lost_key_words("Waar is het ontbijt?") == "unknown"
    assert A.lost_key_words("I lost my key") == "lost" and A.lost_key_words("I found a key") == "not"


@pytest.mark.parametrize("lang", MORE)
def test_ask_hemy_answers_on_such_a_screen(tmp_path, lang):
    app = make_app(tmp_path)
    text = {"ru": "Я потерял ключ", "nl": "Ik ben mijn sleutel kwijt"}[lang]
    with TestClient(app) as c:
        r = c.post("/api/assistant/ask", json={"text": text, "lang": lang, "history": []})
        assert r.status_code == 200, r.text
        d = r.json()
        assert isinstance(d.get("answer"), str) and d["answer"].strip() and d.get("lang") in ("ru", "nl", "en"), d
        if lang == "ru":
            assert d["lang"] == "ru" and CYR.search(d["answer"]), d


def test_the_page_table_covers_every_key_of_the_page():
    """strings.more.js against strings.js and ask-strings.js: every key, the same slots and line breaks."""
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    script = r"""
const fs = require('fs'); const path = require('path'); const dir = process.argv[1];
const table = (file, name) => { const s = fs.readFileSync(path.join(dir, file), 'utf8');
  const a = s.indexOf('const ' + name + ' = {'); const b = s.indexOf('\n};', a);
  return (new Function('return ' + s.slice(a + ('const ' + name + ' = ').length, b + 2)))(); };
import('file://' + path.join(dir, 'strings.more.js')).then((m) => {
  const out = [];
  const check = (T, M, what) => { for (const lg of m.MORE_LANGS) for (const k of Object.keys(T)) {
    const en = T[k][0]; const x = (M[lg] || {})[k];
    if (typeof x !== 'string' || !x) { out.push(what + ' ' + lg + ' missing ' + k); continue; }
    const sl = (s) => JSON.stringify((s.match(/\{\w+\}/g) || []).sort());
    if (sl(en) !== sl(x)) out.push(what + ' ' + lg + ' slots ' + k);
    if (en.split('\n').length !== x.split('\n').length) out.push(what + ' ' + lg + ' line breaks ' + k);
  } };
  check(table('strings.js', 'T'), m.MORE, 'strings');
  check(table('ask-strings.js', 'A'), m.MORE_ASK, 'ask');
  console.log(JSON.stringify({ langs: m.MORE_LANGS, names: m.MORE_NAMES, problems: out }));
});
"""
    r = subprocess.run([node, "-e", script, str(SRC / "web" / "kiosk")], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    d = json.loads(r.stdout)
    assert d["langs"] == ["ru", "nl"] and d["names"] == {"ru": "Русский", "nl": "Nederlands"}
    assert d["problems"] == []


def test_the_page_uses_the_table():
    """The hooks in strings.js and ask-strings.js: both languages are in LANGS and t() answers in them."""
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    script = r"""
const path = require('path'); const dir = process.argv[1];
Promise.all([import('file://' + path.join(dir, 'strings.js')), import('file://' + path.join(dir, 'ask-strings.js'))]).then(([s, a]) => {
  console.log(JSON.stringify({ langs: s.LANGS, names: s.LANG_NAMES,
    t: [s.t('tLost', 'ru'), s.t('tLost', 'nl'), s.t('tLost', 'de'), s.t('tLost', 'xx'), s.t('roomHeard', 'ru', { room: '214' })],
    d: [s.longDate('2026-12-06', 'ru'), s.longDate('2026-12-06', 'nl'), s.shortDate('2026-12-06', 'nl'), s.longDate('2026-12-06', 'de')],
    c: [s.countryName('CHE', 'ru'), s.countryName('nld', 'nl'), s.countryName('CHE', 'fr'), s.roomType('Double, street', 'nl'), s.roomType('Double, street', 'it')],
    a: [a.at('askRetry', 'ru'), a.at('askRetry', 'nl'), a.at('askRetry', 'fr'), a.at('tLost', 'nl')] }));
});
"""
    r = subprocess.run([node, "-e", script, str(SRC / "web" / "kiosk")], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    d = json.loads(r.stdout)
    assert d["langs"] == ["en", "de", "fr", "it", "ru", "nl"]
    assert d["names"]["ru"] == "Русский" and d["names"]["nl"] == "Nederlands" and d["names"]["de"] == "Deutsch"
    assert d["t"] == ["Потерян ключ", "Sleutel kwijt", "Schlüssel verloren", "Lost key", "Номер 214: верно?"]
    assert [x.replace("\u00a0", " ") for x in d["d"]] == ["воскресенье 6 декабря", "zondag 6 december", "zo 6 dec", "Sonntag, 6. Dezember"]
    assert d["c"] == ["Швейцария", "Nederland", "Suisse", "Tweepersoonskamer, straatzijde", "Doppia, strada"]
    assert d["a"] == ["Спросить ещё раз", "Opnieuw vragen", "Redemander", "Sleutel kwijt"]
