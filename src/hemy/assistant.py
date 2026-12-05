"""Hotel information assistant (porter role): Apertus answers guest questions from src/hotel/info.yaml only.

answer_info() returns {"answer", "topic", "actions"} (docs/CONTRACT.md section 6). Topics come from the catalog
`hemy_topics`; actions are request kinds the guest can confirm on the screen (wake-up call, taxi, table, spa,
towels, ...). Apertus classifies the topic, answers in the guest's language and proposes actions; code checks that
the topic and kinds are known, that every number in the answer comes from the facts, and that the answer is in the
guest's language. Otherwise the code-made answer from info.yaml is used (also in replay mode).
"""
from __future__ import annotations

import contextvars
import logging
import re
import time
import unicodedata
from pathlib import Path

from . import prompts as P

log = logging.getLogger("hemy.assistant")

DEFAULT_INFO = Path(__file__).resolve().parent.parent / "hotel" / "info.yaml"


def _norm(s) -> str:
    s = unicodedata.normalize("NFKD", str(s or "")).casefold()
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", s).strip()


def _merge_missing(base: dict, extra: dict) -> dict:
    """base with the keys only `extra` has (recursively); base wins wherever both have a key."""
    out = dict(base)
    for k, v in (extra or {}).items():
        if k not in out:
            out[k] = v
        elif isinstance(out[k], dict) and isinstance(v, dict):
            out[k] = _merge_missing(out[k], v)
    return out


def load_info(data_dir=None) -> dict:
    """The hotel facts. Saturday 5 Dec: the code's src/hotel/info.yaml wins (the data folder's copy is made once and
    never updated by release.sh, so it can be older than the code that reads it); keys only the data folder's copy
    has are kept."""
    try:
        import yaml
        base = yaml.safe_load(DEFAULT_INFO.read_text(encoding="utf-8")) or {}
        p = Path(data_dir) / "info.yaml" if data_dir else DEFAULT_INFO
        if p.exists() and p.resolve() != DEFAULT_INFO.resolve():
            try:
                base = _merge_missing(base, yaml.safe_load(p.read_text(encoding="utf-8")) or {})
            except Exception as e:  # noqa: BLE001
                log.warning("data folder's info.yaml not readable: %s", e)
        return base
    except Exception as e:  # noqa: BLE001
        log.warning("info.yaml not readable: %s", e)
        return {}


def hotel_now() -> str:
    """Hotel clock (Europe/Zurich + HEMY_CLOCK_OFFSET_MIN), e.g. 'Friday 4 December 2026, 17:25'."""
    import datetime as dt
    import os
    try:
        from zoneinfo import ZoneInfo
        now = dt.datetime.now(ZoneInfo("Europe/Zurich"))
    except Exception:  # noqa: BLE001
        now = dt.datetime.now()
    try:
        now += dt.timedelta(minutes=int(os.environ.get("HEMY_CLOCK_OFFSET_MIN", "0") or 0))
    except ValueError:
        pass
    return now.strftime("%A %-d %B %Y, %H:%M")


def facts_for_prompt(info: dict, now: str | None = None):
    """Only the hotel and facts sections go into the prompt (not the canned answers), plus the hotel clock."""
    hotel = dict((info or {}).get("hotel", {}))
    if now:
        hotel["now"] = now
    return {"hotel": hotel, "facts": (info or {}).get("facts", {})}


def facts_text(info: dict) -> str:
    return P.render_facts(facts_for_prompt(info))


# ----------------------------------------------------------------------------------------------- topic + actions

TOPIC_RX = [
    ("late_checkout", r"late check[\s-]?out|spate[rn]? check[\s-]?out|später(er|en)? check[\s-]?out|spater (aus|ab)|"
                      r"depart tardif|départ tardif|check[\s-]?out (tardif|posticipato|tardivo)|partire piu tardi|"
                      r"stay longer|langer bleiben|länger bleiben"),
    ("checkout", r"check[\s-]?out|auschecken|abreise|depart|départ|partenza|invoice|rechnung|facture|fattura"),
    ("breakfast", r"breakfast|fruhstuck|frühstück|zmorge|petit[\s-]?dej|petit[\s-]?déj|colazione|brunch"),
    ("wifi", r"wi[\s-]?fi|wlan|internet|password|passwort|mot de passe|network|netzwerk|reseau|réseau|rete"),
    ("parking", r"park|garage|car\b|auto\b|voiture|macchina|charging|laden|recharge|ricarica"),
    ("gym_spa", r"gym|fitness|sauna|spa\b|massage|massaggio|steam|dampf|hammam|wellness|pool|piscine|piscina"),
    ("restaurant", r"restaurant|ristorante|dinner|abendessen|diner|dîner|cena|lunch|mittag|dejeuner|déjeuner|pranzo|"
                   r"table|tisch|tavolo|\beat(?:ing)?\b|\bessen\b|manger|mangiare|room service|zimmerservice"),
    ("bar", r"\bbar\b|drink|trinken|boire|bere|beer|bier|biere|bière|birra|cocktail|wine|wein|vin\b|vino"),
    ("taxi_transport", r"taxi|tram|bus\b|train|zug|bahnhof|station|gare|stazione|airport|flughafen|aeroport|"
                       r"aéroport|aeroporto|baselcard|transport|uber|cab\b"),
    ("laundry", r"laundry|wasche|wäsche|waschen|linge|lessive|bucato|lavanderia|iron|bugel|bügel|repasser|stirare"),
    ("luggage", r"luggage|baggage|gepack|gepäck|koffer|bagage|valise|bagagli|valigia|suitcase"),
    ("sightseeing", r"see|sight|visit|museum|musee|musée|museo|munster|münster|old town|altstadt|vieille ville|"
                    r"citta vecchia|città vecchia|rhine|rhein|rhin|reno|swim|schwimm|nager|nuotare|beyeler|tinguely|"
                    r"christmas|weihnacht|noel|noël|natale|sehenswurdig|sehenswürdig|anschauen|visiter|visitare|"
                    r"tourist|ausflug"),
]
TOPIC_RX = [(t, re.compile(rx, re.I)) for t, rx in TOPIC_RX]

ACTION_RX = [
    ("wake_up", r"wake[\s-]?up|wake me|weck(en|ruf|t mich|en sie mich)|reveil|réveil|reveiller|réveiller|sveglia|"
                r"svegliare|svegliarmi|svegli|разбуд|будильник|розбуд|побуд|\bwecke\b|\bweckä\b"),
    ("taxi", r"taxi|cab\b|uber|такси|таксі"),
    ("extra_towels", r"towel|handtuch|handtucher|handtücher|serviette|asciugaman"),
    ("extra_pillow", r"pillow|kissen|oreiller|cuscino"),
    ("iron", r"\biron\b|bugeleisen|bügeleisen|fer a repasser|fer à repasser|ferro da stiro"),
    ("late_checkout", r"late check[\s-]?out|spate[rn]? check[\s-]?out|später(er|en)? check[\s-]?out|"
                      r"depart tardif|départ tardif|check[\s-]?out (tardif|posticipato|tardivo)"),
    ("table_booking", r"table|tisch|tavolo"),
    ("spa_booking", r"massage|massaggio|spa (appointment|termin|booking)|spa-termin|rendez-vous (au )?spa|"
                    r"appuntamento (alla )?spa"),
    ("luggage_storage", r"(store|leave|keep|deposit|abgeben|lassen|aufbewahren|deposer|déposer|laisser|lasciare|"
                        r"depositare).{0,30}(luggage|baggage|gepack|gepäck|koffer|bagage|valise|bagagli|valigia)|"
                        r"(luggage|gepack|gepäck|bagages?|bagagli).{0,20}(storage|aufbewahr|consigne|deposito)"),
    ("parking", r"(reserve|book|need|want|reservieren|buchen|brauche|reserver|réserver|prenotare|riservare)"
                r".{0,30}(park|garage)"),
]
ACTION_RX = [(k, re.compile(rx, re.I)) for k, rx in ACTION_RX]
INTENT_RX = re.compile(
    r"\b(book|reserve|order|arrange|want|would like|i'd like|need|please|can you|could you|can i|could i|may i|"
    r"wake me|call me|get me|kann ich|könnte ich|konnte ich|darf ich|hätte ich|puis-je|est-ce que je peux|"
    r"je peux avoir|posso|potrei|"
    r"bring|buchen|reservieren|bestellen|möchte|mochte|hätte gern|hatte gern|brauche|bitte|können sie|konnen sie|"
    r"wecken sie|bringen|réserver|reserver|commander|je voudrais|j'aimerais|il me faut|pouvez-vous|pourriez-vous|"
    r"s'il vous pla[iî]t|apportez|prenotare|prenoti|ordinare|vorrei|mi serve|potrebbe|può|puo|per favore|mi porti|"
    r"pls|plz|svp|weck mich|wecke mich|réveillez|reveillez|svegliami|mi svegli|chönd sie|chond sie|chasch|"
    r"пожалуйста|будь ласка|закаж\w*|замов\w*|разбуд\w*|розбуд\w*|вызов\w*|викли\w*)\b",
    re.I)


_HOUR_WORDS = {}
for _i, _ws in enumerate((
        "one eins ein eis une un una uno", "two zwei zwoi deux due", "three drei dru drui trois tre",
        "four vier vieri quatre quattro", "five funf fuenf foif foifi cinq cinque",
        "six sechs sachs sachsi sei", "seven sieben sibe sibni sept sette",
        "eight acht achti huit otto", "nine neun nun nuni neuf nove", "ten zehn zani zehni dix dieci",
        "eleven elf elfi onze undici", "twelve zwolf zwolfi douze dodici midi mezzogiorno noon"), start=1):
    for _w in _ws.split():
        _HOUR_WORDS[_w] = _i
for _i, _ws in enumerate((   # Russian and Ukrainian (folded): cardinals, "о сьомій", "половине седьмого", "пів на сьому"
        "один одна одну час першіи першу первого", "два две дві другіи другу второго",
        "три третіи третю третьего", "четыре чотири четвертіи четверту четвертого",
        "пять п'ять п'ятіи п'яту пятого", "шесть шість шостіи шосту шестого",
        "семь сім сьоміи сьому седьмого", "восемь вісім восьміи восьму восьмого",
        "девять дев'ять дев'ятіи дев'яту девятого", "десять десятіи десяту десятого",
        "одиннадцать одинадцять одинадцятіи одинадцяту одиннадцатого",
        "двенадцать дванадцять дванадцятіи дванадцяту двенадцатого"), start=1):
    for _w in _ws.split():
        _HOUR_WORDS.setdefault(_w, _i)
_HW = r"(\d{1,2}|" + "|".join(sorted(_HOUR_WORDS, key=len, reverse=True)) + r")"
_PM_RX = re.compile(r"\b(?:p\.?m\.?|evening|tonight|abends?|am abend|znacht|du soir|ce soir|di sera|stasera|"
                    r"вечер\w*|ввечері)\b")


_WAKE_W = r"\b(?:wake[- ]?up(?: call)?|weckruf|wecken|wecke|reveil|sveglia)(?: me| mich| moi| mi)? (?:at |um |a |alle )?"


def _hour(tok: str) -> int | None:
    tok = tok.strip()
    if tok.isdigit():
        h = int(tok)
        return h if 0 <= h <= 24 else None
    return _HOUR_WORDS.get(tok)


def extract_time(text: str) -> str:
    """A time of day in a request, written or spoken, in en, de (and Swiss German), fr, it: "7:30 pm" is 19:30,
    "quarter to seven" 06:45, "halb sieben" 06:30, "sept heures et demie" 07:30, "alle sette e mezza" 07:30. ''
    when there is none. Code only (Saturday: the model left these out)."""
    t = re.sub(r"\s+", " ", _fold(text or ""))
    pm = bool(_PM_RX.search(t))

    def out(h: int, m: int, ampm: str | None = None) -> str:
        if ampm:
            if ampm.startswith("p") and h < 12:
                h += 12
            elif ampm.startswith("a") and h == 12:
                h = 0
        elif pm and 1 <= h < 12:
            h += 12
        return f"{h % 24:02d}:{m:02d}"

    m = re.search(r"\b([01]?\d|2[0-3])\s*[:.h]\s*([0-5]\d)\b\s*(a\.?m\.?|p\.?m\.?)?", t)
    if m:
        return out(int(m.group(1)), int(m.group(2)), (m.group(3) or "").replace(".", "") or None)
    m = re.search(r"\b(1[0-2]|0?[1-9])\s*(a\.?m\.?|p\.?m\.?)(?!\w)", t)
    if m:
        return out(int(m.group(1)), 0, m.group(2).replace(".", ""))
    rules = (   # (regex, hour group, minutes, hour offset)
        (r"\b(?:в |о )?(?:половин\w*|пів на|пiв на) " + _HW + r"(?!\w)", 1, 30, -1),
        (r"\bquarter to " + _HW + r"\b", 1, 45, -1), (r"\bquarter past " + _HW + r"\b", 1, 15, 0),
        (r"\bhalf past " + _HW + r"\b", 1, 30, 0), (r"\b" + _HW + r" thirty\b", 1, 30, 0),
        (r"\b" + _HW + r" fifteen\b", 1, 15, 0), (r"\b" + _HW + r" forty[- ]five\b", 1, 45, 0),
        (r"\b(?:drei ?viertel|dreiviertu) " + _HW + r"\b", 1, 45, -1),
        (r"\bviertel vor " + _HW + r"\b", 1, 45, -1), (r"\bviertel (?:nach|ab) " + _HW + r"\b", 1, 15, 0),
        (r"\bam (vieri|foifi|sachsi|sibni|achti|nuni|zani|elfi|zwolfi)\b", 1, 0, 0),
        (r"\bhalb(?:i|e)? " + _HW + r"\b", 1, 30, -1), (r"\b" + _HW + r" uhr (?:dreissig|30)\b", 1, 30, 0),
        (r"\b" + _HW + r" (?:heures?|h) et demie?\b", 1, 30, 0), (r"\b" + _HW + r" (?:heures?|h) et quart\b", 1, 15, 0),
        (r"\b" + _HW + r" (?:heures?|h) moins (?:le )?quart\b", 1, 45, -1),
        (r"\b" + _HW + r" (?:heures?|h) (?:trente|30)\b", 1, 30, 0),
        (r"\b" + _HW + r" e mezz[ao]\b", 1, 30, 0), (r"\b" + _HW + r" e un quarto\b", 1, 15, 0),
        (r"\b" + _HW + r" e trenta\b", 1, 30, 0), (r"\b" + _HW + r" meno (?:un )?quarto\b", 1, 45, -1),
        (r"\b" + _HW + r" (?:uhr|heures?|ore|o'?clock|h)\b", 1, 0, 0),
        (r"\b(?:alle|um|at|a|a las|для|на|о|в) " + _HW + r"\b", 1, 0, 0),
        (_WAKE_W + _HW + r"\b", 1, 0, 0),                    # "wake up call seven pls"
        (r"\bsaat (\d{1,2})\b", 1, 0, 0), (r"\b(\d{1,2}) ?h\b", 1, 0, 0),
    )
    m = re.search(r"(?:" + _WAKE_W + r"|\b(?:at|um|alle|for|a las|as|o|в|о|на) )([01]?\d|2[0-3])([0-5]\d)\b", t)
    #                                    "wake up call 645 pls", "a taxi for 645" (no colon)
    if m:
        return out(int(m.group(1)), int(m.group(2)))
    for rx, g, mins, off in rules:
        m = re.search(rx, t)
        if m:
            h = _hour(m.group(g))
            if h is None or h > 23:
                continue
            h = (h + off) % 24 if off else h
            if off and h == 0:
                h = 12 if not pm else 0
            return out(h, mins)
    return ""


def classify_topic(text: str) -> str:
    t = " ".join([str(text or ""), _norm(text)])
    for topic, rx in TOPIC_RX:
        if rx.search(t):
            return topic
    return "other"


def detect_actions(text: str) -> list[dict]:
    t = " ".join([str(text or ""), _norm(text)])
    if not INTENT_RX.search(t) and not (re.search(r"wake|weck|reveil|réveil|svegli|taxi|такси|таксі", t, re.I)
                                        and extract_time(text)):
        return []   # a wake-up call or a taxi with a time is a request even without "please" ("wake up call 7 am")
    out = []
    for kind, rx in ACTION_RX:
        if rx.search(t):
            detail = ""
            if kind in ("wake_up", "taxi", "late_checkout", "table_booking", "spa_booking"):
                detail = extract_time(text)
            if kind == "taxi":
                dest = ("airport" if re.search(r"airport|flughafen|a[ée]roport|aeroporto|euroairport", t, re.I) else
                        "station" if re.search(r"station|bahnhof|gare|stazione|sbb", t, re.I) else "")
                detail = " ".join(x for x in (detail, dest) if x)
            out.append({"kind": kind, "detail": detail})
            break  # one action per question keeps the kiosk to one confirm button
    return out


def request_kinds_named(question: str, history: list | None = None) -> set:
    """The request kinds whose words occur in the message, or in the question before when this message is a short
    follow-up carrying a time ("for 8 pm tonight please")."""
    t = " ".join([str(question or ""), _norm(question)])
    kinds = {k for k, rx in ACTION_RX if rx.search(t)}
    if history and extract_time(question) and len(re.findall(r"\w+", str(question))) <= 8:
        h = str(history[-1].get("q") or "")
        h = " ".join([h, _norm(h)])
        kinds |= {k for k, rx in ACTION_RX if rx.search(h)}
    return kinds


def request_from_history(question: str, history: list | None) -> dict | None:
    """"for 8 pm tonight please" after "can I book a table?": the request of the question before, with this time."""
    if not history or not extract_time(question) or len(re.findall(r"\w+", str(question))) > 8:
        return None
    if any(rx.search(" ".join([str(question), _norm(question)])) for _, rx in ACTION_RX):
        return None
    h = str(history[-1].get("q") or "")
    h = " ".join([h, _norm(h)])
    for k, rx in ACTION_RX:
        if rx.search(h) and k in ("wake_up", "taxi", "late_checkout", "table_booking", "spa_booking"):
            return {"kind": k, "detail": extract_time(question)}
    return None


ACTION_TOPIC = {"wake_up": "other", "taxi": "taxi_transport", "extra_towels": "other", "extra_pillow": "other",
                "luggage_storage": "luggage", "parking": "parking", "iron": "laundry", "late_checkout": "late_checkout",
                "table_booking": "restaurant", "spa_booking": "gym_spa"}


# The last fallback when info.yaml has no answer at all (night pass: in the guest's language, not only English;
# one word for the manager per language, who is on call).
NO_INFO = {
    "en": "I'm sorry, I don't have that information. Please ask the reception, or at night call our manager "
          "on {n}.",
    "de": "Das weiss ich leider nicht. Bitte fragen Sie an der Rezeption, oder rufen Sie nachts unsere Hotelleitung "
          "unter {n} an.",
    "fr": "Je suis désolé, je n'ai pas cette information. Veuillez vous adresser à la réception ou, la nuit, appeler "
          "notre responsable au {n}.",
    "it": "Mi dispiace, non ho questa informazione. Si rivolga alla reception oppure, di notte, chiami il nostro "
          "responsabile al {n}.",
}


def canned_answer(topic: str, lang: str, info: dict) -> str:
    ans = ((info or {}).get("answers") or {})
    t = ans.get(topic) or ans.get("other") or {}
    if lang in FIXED_EXTRA and t.get(lang):
        return t[lang]          # Russian and Ukrainian where info.yaml has the line
    lang = P._lang(lang)
    return t.get(lang) or t.get("en") or NO_INFO[lang].format(n=P.NIGHT_NUMBER)


def action_text(action: dict, lang: str, info: dict) -> str:
    texts = (info or {}).get("action_texts") or {}
    lang = lang if lang in FIXED_EXTRA and (texts.get(action.get("kind")) or {}).get(lang) else P._lang(lang)
    frame = (texts.get(action.get("kind")) or {}).get(lang) or (texts.get(action.get("kind")) or {}).get("en") or ""
    detail = str(action.get("detail") or "").strip()
    t = extract_time(detail)
    at = ((texts.get("at") or {}).get(lang, " at {detail}")).format(detail=t) if t else ""
    return frame.replace("{at}", at)


def fallback_answer(question: str, lang: str, info: dict) -> dict:
    actions = detect_actions(question)
    if actions:
        topic = ACTION_TOPIC.get(actions[0]["kind"], "other")
        answer = action_text(actions[0], lang, info) or canned_answer(topic, lang, info)
    else:
        topic = classify_topic(question)
        answer = canned_answer(topic, lang, info)
    return {"answer": answer, "topic": topic, "actions": actions}


# ----------------------------------------------------------------------------------------------- live

def _check_answer(data: dict, question: str, lang: str, info: dict, room,
                  history: list | None = None) -> tuple[dict | None, str]:
    from .porter import clean_output, is_lang, is_polite, numbers_in  # lazy: porter imports this module
    if not isinstance(data, dict):
        return None, "no json"
    topic = data.get("topic") if data.get("topic") in P.HEMY_TOPICS else classify_topic(question)
    model_actions = [a for a in (data.get("actions") or [])[:2]
                     if isinstance(a, dict) and a.get("kind") in P.REQUEST_KINDS]
    # battery (5 Dec): in follow-ups Apertus put its answer into a "wake_up" action ("Try the password again"), and
    # code confirmed a wake-up call. A request kind counts only when the guest's words name it, in this message or,
    # for "for 8 pm tonight please", in the question before.
    allowed = request_kinds_named(question, history)
    model_actions = [a for a in model_actions if a["kind"] in allowed]
    if not model_actions and not detect_actions(question):
        prev = request_from_history(question, history)
        if prev:
            model_actions = [prev]
    wanted = model_actions or detect_actions(question)
    if wanted and topic not in (ACTION_TOPIC.get(wanted[0]["kind"], "other"), "other"):
        return None, f"topic {topic} does not fit the request {wanted[0]['kind']}"
    answer = clean_output(str(data.get("answer") or ""))
    if not answer:
        return None, "empty answer"
    if "<|" in answer or len(answer) > 600:
        return None, "format"
    if lang in ASK_LANGS:
        if not is_lang(answer, lang):
            return None, "language"
    elif not _script_ok(answer, lang, facts_text(info)):
        return None, "language"
    if not is_polite(answer, lang):
        return None, "not polite form"
    facts = facts_text(info)
    allowed = numbers_in(facts) | numbers_in(question) | numbers_in(room or "") | numbers_in(P.NIGHT_NUMBER)
    new = numbers_in(answer) - allowed
    if new:
        return None, f"new numbers {sorted(new)}"
    # Saturday (R7, R3, R2): no document talk, no claim against the building facts, nothing about a guest, and no
    # name that only the page's (untrusted) history holds
    if _DOC_RX.search(_fold(answer)):
        return None, "documents"
    if _CONTRA_RX.search(_fold(answer)):
        return None, "contradicts the facts"
    if _GUEST_RX.search(_fold(answer)):
        return None, "about a guest"
    if history_echo(answer, history or [], question, facts + " " + _answers_text(info), lang):
        return None, "echoes the history"
    if name_echo(answer, question, facts + " " + _answers_text(info)):
        return None, "repeats a name"
    actions = [{"kind": a["kind"], "detail": P.clean_guest_text(a.get("detail") or "", 80)} for a in model_actions]
    if not actions:
        actions = detect_actions(question)
    actions = actions[:1]
    out_lang = lang
    if actions:
        # A request is confirmed on the screen; the reply is the code-made confirmation (no invented promises,
        # hours or prices). Apertus still decided the kind and read the detail (e.g. the time) from the question.
        if not extract_time(actions[0]["detail"]):
            t = extract_time(question)
            if t:
                actions[0]["detail"] = (t + " " + actions[0]["detail"]).strip()
        answer = action_text(actions[0], lang, info) or answer
        topic = ACTION_TOPIC.get(actions[0]["kind"], topic)
        out_lang = fixed_lang6(lang)
    return {"answer": answer, "topic": topic, "actions": actions, "lang": out_lang}, "ok"


def _answer_lang(lang) -> str:
    code = str(lang or "en").strip().lower()[:2]
    return code if re.fullmatch(r"[a-z]{2}", code) else "en"


async def answer_info(llm, question: str, lang: str, room, info: dict, timeout: float = 12.0,
                      max_tokens: int = 260, history: list | None = None) -> tuple[dict, int, bool | None]:
    """-> (result, ms, model_ok). llm=None means replay (no model). lang is the answer's language (R1: any
    two-letter code; en, de, fr, it are complete, fixed lines fall back to English); history the page's last
    exchanges (R2, untrusted). The result carries "lang", the language the answer is written in. model_ok None:
    answered by code without a model call (a clear fact question, R4)."""
    lang = _answer_lang(lang)
    lg4 = fixed_lang(lang)
    hist = clean_history(history)
    q = focus_part(P.clean_guest_text(question, 600))
    if len(q) > P.GUEST_TEXT_MAX:       # a long message asks at its end: keep the end, cut at a word
        q = q[-P.GUEST_TEXT_MAX:].split(" ", 1)[-1]
    q = P.clean_guest_text(q)
    if not q:
        return {"answer": canned_answer("other", lg4, info), "topic": "other", "actions": [], "lang": lg4}, 0, None
    key, key_topic = fact_key(q)
    if not key and hist and (lang in ASK_LANGS or lang in FIXED_EXTRA) and not detect_actions(q) \
            and not request_from_history(q, hist) and len(re.findall(r"\w+", q)) <= 8 and follow_up_shape(q):
        # a short follow-up ("and at the weekend?", "what does it cost?", "it doesn't work"): the fact of the
        # question before together with this one, by code (the fact answers carry weekdays, prices and next steps).
        # Only a message that is nothing but such a follow-up (follow_up_shape): any other short message goes on to
        # the rules below and to Apertus with the history, as before this rule existed.
        k2, t2 = fact_key(hist[-1]["q"] + " " + q)
        if k2 and k2 != "change_request" and fact_lang(k2, lang, info) == lang:
            text = fact_answer(k2, lang, info, hist)
            if text:
                return {"answer": room_floor(text, k2, q, lang), "topic": t2, "actions": [], "lang": lang}, 0, None
    if key and key != "change_request" and detect_actions(q):
        key = None                      # a request: Apertus proposes it and code confirms (as before); a change or
        #                                 cancel of a service is never proposed as a new one: the reception does it
    if key and (fact_lang(key, lang, info) == lang or llm is None):
        flg = fact_lang(key, lang, info)
        text = fact_answer(key, flg, info, hist)
        if text:
            return {"answer": room_floor(text, key, q, flg), "topic": key_topic, "actions": [], "lang": flg}, 0, None
    if llm is None:
        return _fallback6(q, lang, info), 0, False
    if key != "change_request" and detect_actions(q):
        # Sat 5 Dec 12:50, measured on the event's API: for a request the 8B, held to the JSON schema, opened an
        # action and then wrote blank lines up to the token limit (invalid JSON after 2 s, then the second, slower
        # model: 4 to 12 s for "wake me at 6:45"); asked for JSON in words instead it worded "halb sieben" as
        # 07:30. A request that code itself recognises (kind and time from the guest's own words) is confirmed by
        # code at once, in the guest's language; Apertus answers everything else.
        return _fallback6(q, lang, info), 0, None
    fq = _fold(q)
    if lang in ASK_LANGS and not key and not detect_actions(q) and not _MEDICAL_RX.search(fq) \
            and not _SERVICE_RX.search(fq) and not any(rx.search(fq) for _, rx, _, _ in FACT_RULES):
        # R3: measured on Saturday, Apertus invented facts (an umbrella to borrow, a lobby shop, "no ATM") for
        # questions outside every hotel topic. Such a question gets the code's honest answer: not known, and the
        # reception's number. A follow-up keeps the topic of the question before it.
        topic0 = classify_topic(q)
        if topic0 == "other" and hist:
            prev_key, _ = fact_key(hist[-1]["q"])
            topic0 = "follow-up" if prev_key else classify_topic(hist[-1]["q"] + " " + q)
        if topic0 == "other":
            return {"answer": canned_answer("other", lg4, info), "topic": "other", "actions": [], "lang": lg4}, 0, None
    t0 = time.perf_counter()
    res = await llm.json(P.info_messages(q, lang, facts_for_prompt(info, hotel_now()), room, history=hist,
                                         lang_name=lang_name_any(lang)),
                         P.INFO_SCHEMA, max_tokens=max_tokens, timeout=timeout, job="info")
    ms = res.ms or int((time.perf_counter() - t0) * 1000)
    if res.ok:
        out, why = _check_answer(res.data, q, lang, info, room, hist)
        if out:
            return out, ms, True
        log.info("info answer rejected (%s)", why)   # the reason only: a reply can echo the guest's words
    if key:
        flg = fact_lang(key, lang, info)
        text = fact_answer(key, flg, info, hist)
        if text:
            return {"answer": room_floor(text, key, q, flg), "topic": key_topic, "actions": [], "lang": flg}, ms, False
    return _fallback6(q, lang, info), ms, False


def _fallback6(q: str, lang: str, info: dict) -> dict:
    """The code's answer when the model's is missing or rejected: a request's confirmation or the topic's line, in
    Russian or Ukrainian too where info.yaml has them, else in the fixed language."""
    lg6 = fixed_lang6(lang)
    fb = fallback_answer(q, lg6, info)
    if lg6 in FIXED_EXTRA and not re.search(r"[А-Яа-яІіЇїЄє]", fb["answer"]):
        lg6 = fixed_lang(lang)
        fb = fallback_answer(q, lg6, info)
    return {**fb, "lang": lg6}


# ================================================================== wave 2 (docs/night/WAVE2.md 3.1, 4.1)
def _fold(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s or ""))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return s.casefold().replace("ß", "ss").replace("’", "'").replace("`", "'")


# ---- A: the room number in a transcript (pure code; reads no hotel data, sends nothing anywhere)
# morpheme -> (kind, value); kinds: u unit 0-9, t teen 10-19, d ten 'dix' (French: dix-sept), n tens 20-90,
# h hundred, k thousand, c connector (and/und/et/e, only between parts of one number)
_NUM: dict[str, tuple[str, int]] = {}


def _add(kind: str, pairs: str) -> None:
    for item in pairs.split():
        w, v = item.split("=")
        _NUM[w] = (kind, int(v))


_add("u", "zero=0 one=1 two=2 three=3 four=4 five=5 six=6 seven=7 eight=8 nine=9 "                      # en
     "null=0 eins=1 ein=1 zwei=2 zwo=2 drei=3 vier=4 funf=5 sechs=6 sieben=7 acht=8 neun=9 "              # de
     "eis=1 ais=1 zwoi=2 zwee=2 dru=3 drei=3 foif=5 fuf=5 sachs=6 sachsi=6 sibe=7 sibni=7 achti=8 nun=9 nuni=9 "  # gsw
     "un=1 une=1 deux=2 trois=3 quatre=4 cinq=5 sept=7 huit=8 neuf=9 "                                    # fr
     "uno=1 una=1 due=2 tre=3 quattro=4 cinque=5 sei=6 sette=7 otto=8 nove=9")                            # it
_add("t", "ten=10 eleven=11 twelve=12 thirteen=13 fourteen=14 fifteen=15 sixteen=16 seventeen=17 eighteen=18 "
     "nineteen=19 zehn=10 elf=11 zwolf=12 dreizehn=13 vierzehn=14 funfzehn=15 sechzehn=16 siebzehn=17 achtzehn=18 "
     "neunzehn=19 zah=10 elfi=11 zwolfi=12 drizah=13 dreizah=13 vierzah=14 foifzah=15 fufzah=15 sachzah=16 "
     "sibzah=17 achzah=18 nunzah=19 onze=11 douze=12 treize=13 quatorze=14 quinze=15 seize=16 "
     "dieci=10 undici=11 dodici=12 tredici=13 quattordici=14 quindici=15 sedici=16 diciassette=17 diciotto=18 "
     "diciannove=19")
_add("d", "dix=10")
_add("n", "twenty=20 thirty=30 forty=40 fifty=50 sixty=60 seventy=70 eighty=80 ninety=90 "
     "zwanzig=20 dreissig=30 vierzig=40 funfzig=50 sechzig=60 siebzig=70 achtzig=80 neunzig=90 "
     "zwanzg=20 drissg=30 drissig=30 vierzg=40 foifzg=50 fufzg=50 sachzg=60 sibezg=70 achtzg=80 achzg=80 nunzg=90 "
     "vingt=20 vingts=20 trente=30 quarante=40 cinquante=50 soixante=60 septante=70 huitante=80 octante=80 "
     "nonante=90 quatrevingt=80 quatrevingts=80 "
     "venti=20 vent=20 trenta=30 trent=30 quaranta=40 quarant=40 cinquanta=50 cinquant=50 sessanta=60 sessant=60 "
     "settanta=70 settant=70 ottanta=80 ottant=80 novanta=90 novant=90")
_add("h", "hundred=100 hundert=100 cent=100 cents=100 cento=100")
_add("k", "thousand=1000 tausend=1000 tuusig=1000 mille=1000 mila=1000")
_add("c", "and=0 und=0 et=0 e=0")
# words that are also everyday words ("nun" = now, "sei" = you are, "neuf" = new, "eis" = ice, "one", "un", "ein"):
# they count only next to other number words
_AMBIGUOUS = {"nun", "ein", "eis", "un", "une", "uno", "una", "one", "sei", "neuf", "e", "et", "and", "und", "ais",
              "elf", "cent", "vent", "trent"}
_MAX_MORPH = max(len(w) for w in _NUM)


def _segment(word: str) -> list[str] | None:
    """A word as number morphemes, whole word only ("zwoihundertvierzah" -> zwoi hundert vierzah), fewest parts
    first; a connector never starts or ends a word."""
    if word in _NUM:
        return [word]
    n = len(word)
    best: list[list[str] | None] = [None] * (n + 1)
    best[0] = []
    for i in range(n):
        if best[i] is None:
            continue
        for j in range(i + 1, min(n, i + _MAX_MORPH) + 1):
            m = word[i:j]
            if m in _NUM and (best[j] is None or len(best[i]) + 1 < len(best[j])):
                best[j] = best[i] + [m]
    parts = best[n]
    if not parts or _NUM[parts[0]][0] == "c" or _NUM[parts[-1]][0] == "c":
        return None
    return parts


def _chunks(seq: list[tuple[str, int, str]]) -> list[list[str]]:
    """Morphemes of one group -> the numbers it says (each a list of digit strings to concatenate: "two one four"
    -> ["2", "1", "4"]; "two fourteen" -> ["2", "14"]). A connector that joins nothing splits the group."""
    numbers: list[list[str]] = [[]]
    cur: list[tuple[str, int]] = []

    def value(parts: list[tuple[str, int]]) -> int:
        total, c = 0, 0
        for k, v in parts:
            if k == "h":
                c = (c or 1) * 100
            elif k == "k":
                total += (c or 1) * 1000
                c = 0
            elif k != "c":
                c += v
        return total + c

    def close() -> None:
        if cur:
            numbers[-1].append(str(value(cur)))
            cur.clear()

    def extends(last: tuple[str, int] | None, nxt: tuple[str, int]) -> bool:
        if last is None:
            return False
        lk, lv = last
        k, v = nxt
        has_h = any(p[0] == "h" for p in cur)
        has_k = any(p[0] == "k" for p in cur)
        low = value(cur) % 100
        if k == "h":   # the part after "thousand" only: "mille deux cent"
            after_k = cur[max((i for i, p in enumerate(cur) if p[0] == "k"), default=-1) + 1:]
            return lk in "utn" and not has_h and value(after_k) < 100
        if k == "k":
            return lk in "utnh" and not has_k and value(cur) < 1000
        if lk in "hk":
            return k in "utdn"
        if lk == "n":
            return (k == "u" and v > 0) or (k in "td" and lv in (60, 80) and low % 100 in (60, 80))
        if lk == "d":
            return k == "u" and v >= 7
        return False

    i = 0
    while i < len(seq):
        kind, v, w = seq[i]
        if kind == "digits":
            close()
            numbers[-1].append(w)
            i += 1
            continue
        if kind == "c":
            nxt = seq[i + 1] if i + 1 < len(seq) else None
            last = cur[-1] if cur else None
            ok = nxt is not None and nxt[0] not in ("c", "digits") and last is not None and (
                extends(last, (nxt[0], nxt[1]))
                or (last[0] == "u" and nxt[0] == "n")            # German: vier-und-zwanzig
                or (last[0] == "n" and nxt[0] == "u"))           # French: vingt et un
            if ok:
                cur.append(("c", 0))
            else:
                close()
                if numbers[-1]:
                    numbers.append([])
            i += 1
            continue
        last = next((p for p in reversed(cur) if p[0] != "c"), None)
        if cur and cur[-1][0] == "c":
            cur.append((kind, v))          # the connector already checked that this part joins
        elif cur and extends(last, (kind, v)):
            cur.append((kind, v))
        else:
            close()
            cur.append((kind, v))
        i += 1
    close()
    return [n for n in numbers if n]


def parse_spoken_room(text: str, lang: str = "en") -> str | None:
    """The room number a guest said: "214", "2 1 4", "two one four", "two fourteen", "zweihundertvierzehn",
    "deux cent quatorze", "quattrocentodieci", "zwöihundertvierzäh" -> "214"/"410". None for no number, two
    different numbers ("214 or 215", a range), fewer than 3 or more than 4 digits. Fillers ("room", "Zimmer",
    "chambre", "camera", "my", ...) are ignored. No hotel data is read: the reply never tells whether the room exists."""
    f = _fold(text)[:300]
    f = re.sub(r"quatre[\s-]+vingts?", "quatrevingt", f)
    f = re.sub(r"(?<=\d)[.,](?=\d)", " ", f)
    groups: list[list[tuple[str, int, str]]] = []
    cur: list[tuple[str, int, str]] = []
    for tok in re.findall(r"[a-z]+|\d+", f):
        if tok.isdigit():
            cur.append(("digits", 0, tok))
            continue
        parts = _segment(tok)
        if parts is None:
            if cur:
                groups.append(cur)
                cur = []
            continue
        cur.extend((_NUM[p][0], _NUM[p][1], p) for p in parts)
    if cur:
        groups.append(cur)
    found: set[str] = set()
    for g in groups:
        if len(g) == 1 and g[0][2] in _AMBIGUOUS:
            continue
        if all(p[0] == "c" for p in g):
            continue
        for parts in _chunks(g):
            found.add("".join(parts))
    if len(found) != 1:
        return None
    room = found.pop()
    return room if 3 <= len(room) <= 4 and room.isdigit() else None


# ---- B: "I lost my key" (docs/night/WAVE2.md 4.1). The word list is the fallback when Apertus is down; "not" wins.
_KEY = r"(?:key|keys|keycard|card|room ?card|key ?card|room ?key|zimmerschlussel|hotelschlussel|turschlussel|schlussel|schlusselkarte|karte|zimmerkarte|keycard|charte|" \
       r"zimmercharte|schlussl|cle|clef|cles|carte|badge|chiave|chiavi|tessera|scheda|card)"
_LOST_RX = [re.compile(rx) for rx in (
    # en
    r"\b(?:lost|lose|misplaced|forgot|forgotten|can'?t find|cannot find|can not find|don'?t have|left|dropped)\b.{0,25}\b" + _KEY + r"\b",
    # es, pt, pl, tr (battery, 5 Dec: answered in kind by the model, so the check must start for them too)
    r"\bperd\w*\b.{0,20}\b(?:llave|llaves|tarjeta|chave|chaves|cartao)\b", r"\bzgubi\w*\b.{0,20}\b(?:klucz\w*|kart\w*)",
    r"\banahtar\w*\b.{0,25}\bkaybet\w*", r"\bkaybet\w*\b.{0,25}\banahtar\w*",
    r"\b" + _KEY + r"\b.{0,25}\b(?:lost|missing|gone|is gone)\b",
    r"\blocked (?:myself |me |us |ourselves )?out\b", r"\block(?:ed)? me out\b", r"\bshut out\b",
    r"\b" + _KEY + r"\b.{0,20}\b(?:does ?n'?t|does not|did ?n'?t|won'?t|will not|stopped|is ?n'?t|is not|not) ?(?:work|working|open)",
    r"\bcan'?t (?:get|go) (?:in|into|back into|back in)\b.{0,15}\broom\b", r"\bcan'?t open (?:my|the) (?:room|door)\b",
    r"\blocked (?:my|the) " + _KEY + r"\b.{0,10}\b(?:in|inside)\b", r"\b(?:no longer|don'?t|do not) have (?:my|the|a) " + _KEY + r"\b",
    # de, gsw: gone, left behind, none any more, a door that does not open
    r"\b" + _KEY + r"\b.{0,10}\b(?:ist|isch) (?:weg|futsch|verschwunden)\b",
    r"\b" + _KEY + r"\b.{0,30}\b(?:liegen lassen|liegen gelassen|la liege|lo liege)\b",
    r"\bkeine?n? (?:" + _KEY + r") (?:mehr|meh)\b", r"\bfinde (?:ihn|sie) nicht\b",
    r"\b(?:tur|zimmer)\b.{0,25}\bnicht (?:mehr )?(?:offnen|auf)\b",
    # de
    r"\b" + _KEY + r"\b.{0,30}\bverloren\b", r"\bverloren\b.{0,30}\b" + _KEY + r"\b",
    r"\bfinde\b.{0,30}\b" + _KEY + r"\b.{0,15}\bnicht\b", r"\bfinde\b.{0,25}\bnicht mehr\b.{0,25}\b" + _KEY + r"\b",
    r"\bausgesperrt\b", r"\baus ?gesperrt\b",
    r"\b" + _KEY + r"\b.{0,20}\b(?:liegt|ist|steckt|bleibt)\b.{0,15}\b(?:im|in meinem|in dem) zimmer\b",
    r"\b" + _KEY + r"\b.{0,25}\b(?:funktioniert|geht|tut|offnet)\b.{0,10}\bnicht\b",
    r"\b(?:vergessen|verlegt)\b.{0,25}\b" + _KEY + r"\b", r"\b" + _KEY + r"\b.{0,25}\b(?:vergessen|verlegt)\b",
    r"\bkomme?\b.{0,15}\bnicht\b.{0,15}\b(?:in|ins|in mein) (?:zimmer)\b",
    # gsw (Swiss German as typed or as the speech model writes it)
    r"\bverlore\b", r"\busgsperrt\b", r"\bfind\b.{0,30}\b" + _KEY + r"\b.{0,15}\bnume\b",
    r"\bfind\b.{0,15}\bnume\b.{0,25}\b" + _KEY + r"\b",
    r"\b" + _KEY + r"\b.{0,25}\b(?:isch|lit|liit|isch no)\b.{0,15}\bim zimmer\b",
    r"\b" + _KEY + r"\b.{0,20}\b(?:gaht|goht|funktioniert|tuet)\b.{0,10}\b(?:nume|nid|nod|nod meh|nid meh)\b",
    r"\bchume?\b.{0,15}\b(?:nid|nod|nume)\b.{0,15}\b(?:is|ins|i mis) zimmer\b",
    # fr
    r"\b(?:perdu|egare)e?s?\b.{0,20}\b" + _KEY + r"\b", r"\bn'?ai plus (?:ma|mon|la|le|de) (?:cle|clef|carte|badge)\b",
    r"\b" + _KEY + r"\b.{0,20}\bn'?ouvre (?:pas|plus)\b", r"\bne (?:peux|parviens) (?:pas|plus) (?:a )?ouvrir (?:ma|la) porte\b", r"\b" + _KEY + r"\b.{0,10}\bperdue?s?\b", r"\bplus de (?:cle|clef|carte)\b",
    r"\b(?:oublie|laisse)e?s?\b.{0,20}\b" + _KEY + r"\b", r"\b(?:enferme|bloque|coince)e?s?\b.{0,5}\bdehors\b",
    r"\bje ne (?:peux|parviens) (?:plus|pas) (?:entrer|rentrer|ouvrir)\b", r"\bje n'?arrive (?:plus|pas) a (?:entrer|rentrer|ouvrir)\b",
    r"\bne (?:trouve|retrouve) (?:plus|pas)\b.{0,20}\b" + _KEY + r"\b",
    r"\b" + _KEY + r"\b.{0,25}\bne (?:marche|fonctionne|ouvre) (?:plus|pas)\b",
    r"\b" + _KEY + r"\b.{0,25}\b(?:est|reste)e? (?:dans|a l'interieur de) (?:la|ma) chambre\b",
    # it
    r"\b(?:pers[oa]|smarrit[oa])\b.{0,20}\b" + _KEY + r"\b", r"\bnon ho piu (?:la|le|una|mia) ?(?:mia )?(?:chiave|chiavi|tessera)\b",
    r"\bnon riesco (?:piu )?ad? (?:aprire|entrare)\b", r"\b" + _KEY + r"\b.{0,15}\bpers[aei]\b",
    r"\b(?:dimenticat[oa]|lasciat[oa])\b.{0,25}\b" + _KEY + r"\b",
    r"\b(?:chius[oa]|rimast[oa]|bloccat[oa]) (?:chius[oa] )?fuori\b",
    r"\bnon (?:trovo|ritrovo) (?:piu )?\b.{0,20}\b" + _KEY + r"\b",
    r"\bnon riesco (?:piu )?a (?:entrare|rientrare|aprire)\b",
    r"\b" + _KEY + r"\b.{0,25}\bnon (?:funziona|va|apre) ?(?:piu)?\b",
    # fixer (verifier's held-out misses): shut out, gone, nowhere, stolen
    r"\bausgeschlossen\b", r"\b" + _KEY + r"\b.{0,30}\b(?:disparue?s?|sparit[aoie]|nirgends|nulle part|"
    r"da nessuna parte|stolen|gestohlen|volee?s?|rubat[aoie])\b",
    r"\b(?:stolen|stole|gestohlen|vole|rubato)\b.{0,20}\b" + _KEY + r"\b",
    r"\b" + _KEY + r"\b.{0,10}\b(?:fell|dropped|has fallen) (?:in|into|down)\b",
    # Saturday (R6): a card that is broken or dead; Russian and Ukrainian (folded: й -> и)
    r"\b" + _KEY + r"\b.{0,25}\b(?:kaputt|defekt|broken|dead|demagneti[sz]ed|morte|cassee|hs|rotta|smagnetizzata|guasta)\b",
    r"\b(?:потерял\w*|утерял\w*|загубив|загубила|загубили|втратив|втратила)\b.{0,30}\b(?:ключ\w*|карт\w*)",
    r"\b(?:ключ\w*|карт\w*)\b.{0,30}\bне (?:работает|працює|открывает|відчиняє|відкриває)\b",
    r"\bне (?:могу|можу)\b.{0,12}\b(?:попасть|потрапити|воити|заити)\b",
    r"\b(?:vergasse|vergasse|vergesse)\b.{0,25}\b" + _KEY + r"\b", r"\b" + _KEY + r"\b.{0,30}\b(?:vergasse|vergesse)\b",
    r"\b(?:bloque|enferme|coince)e?s?\b.{0,5}\bhors (?:de )?(?:ma|la) chambre\b",
    r"\bdoor\b.{0,20}\b(?:won'?t|doesn'?t|does not|will not) open\b.{0,25}\b" + _KEY + r"\b",
)]
_NOT_RX = [re.compile(rx) for rx in (
    # found a key
    r"\bfound\b", r"\bgefunden\b", r"\bgfunde\b", r"\btrouve\b(?!.{0,5}\bplus\b)(?<!ne trouve)", r"\btrovat[oa]\b",
    # check-out, giving back, leaving the key at the end
    r"\bcheck ?-?out\b", r"\bcheckout\b", r"\bcheck out\b", r"\buschecke\b", r"\babreise\b", r"\bdepart\b",
    r"\b(?:give|hand|bring|drop|return)(?:ing)? (?:back |in |off )?(?:the |my )?" + _KEY + r"\b.{0,10}\b(?:back|when|at)\b",
    r"\bwhere do i (?:leave|drop|put|return)\b", r"\babgeben\b", r"\babgeh\b", r"\bzuruckgeben\b",
    r"\brendre\b", r"\brestituire\b", r"\bdove lascio\b", r"\bou (?:dois-je |dois je |je )?(?:laisse|depose)\b",
    # a key for someone else, or a second one without a lost word
    r"\bfor (?:my |our )?(?:wife|husband|partner|colleague|friend|son|daughter|kids?|children|mother|father|boss)\b",
    r"\bfur (?:meine |meinen |mini |mis )?(?:frau|mann|partner|partnerin|kollegen?|kollegin|freund|freundin|sohn|tochter|kinder)\b",
    r"\bpour (?:ma |mon |mes )?(?:femme|mari|collegue|ami|amie|fils|fille|enfants|partenaire)\b",
    r"\bper (?:mia |mio |i miei |le mie )?(?:moglie|marito|collega|amic[oa]|figli[oa]?|bambini|partner)\b",
    # a key for the safe or the minibar
    r"\b(?:safe|tresor|coffre|coffre-fort|cassaforte|minibar)\b",
    # a key that is not the room's ("the key to my bike lock", battery 5 Dec)
    r"\b(?:key|keys|schlussel|cle|chiave)s? (?:to|for|of|zu|fur|vom|von|de|du|della|del|per) (?:my |the |our |mein\w* |"
    r"ma |mon |la |il |mio |mia )?(?:bike|bicycle|car|locker|house|home|office|motorbike|scooter|velo|fahrrad|auto|"
    r"wohnung|haus|voiture|maison|bici|bicicletta|macchina|casa)\b",
    # fixer: someone else left a key somewhere ("Someone left a key card at the bar"; "a key", not "my key")
    r"\b(?:someone|somebody|jemand|quelqu'?un|qualcuno)\b.{0,40}\b(?:a|an|eine|einen|une|un|una|uno) " + _KEY + r"\b",
)]
_SECOND_RX = re.compile(r"\b(?:second|another|extra|spare|zweite|zweiten|zusatzliche|weitere|zweiti|deuxieme|"
                        r"autre|seconda|secondo|altra|un'altra)\b")


_TYPO_VOCAB = ("perdu perdue perso persa smarrito smarrita verloren verlore schlussel schlusselkarte zimmerkarte "
               "zimmerschlussel tessera chiave chiavi charte karte keycard dropped forgot forgotten misplaced "
               "locked ausgesperrt funktioniert stole stolen usgsperrt").split()


def _edit1(a: str, b: str) -> bool:
    """Damerau distance at most 1 (one letter added, dropped, changed or two swapped)."""
    if a == b:
        return True
    la, lb = len(a), len(b)
    if abs(la - lb) > 1:
        return False
    if la == lb:
        d = [i for i in range(la) if a[i] != b[i]]
        return len(d) == 1 or (len(d) == 2 and d[1] == d[0] + 1 and a[d[0]] == b[d[1]] and a[d[1]] == b[d[0]])
    if la > lb:
        a, b = b, a
    for i in range(len(b)):
        if b[:i] + b[i + 1:] == a:
            return True
    return False


_PROTECT: set = set()


def _typo_protect() -> set:
    """Real words never repaired: the key words themselves ("carte" is not a slip of "charte") and the language
    evidence words."""
    if not _PROTECT:
        _PROTECT.update(re.findall(r"[a-z]+", _KEY))
        for ws in _LANG_W.values():
            _PROTECT.update(ws)
        _PROTECT.update("parte perde perdo perse persi carta carte karten cartes store stored stores stone".split())
    return _PROTECT


def _fix_typos(f: str) -> str:
    """Folded text with a typed or heard slip in a lost-key word repaired ("pedru" -> perdu, "tssera" -> tessera,
    "chate" -> charte); words of five letters or more only, so short words never change."""
    protect = _typo_protect()

    def one(m: re.Match) -> str:
        w = m.group(0)
        if len(w) < 4 or w in _TYPO_VOCAB or w in protect:
            return w
        for v in _TYPO_VOCAB:
            if v[0] == w[0] and _edit1(w, v):
                return v
        return w
    return re.sub(r"[a-z]+", one, f)


def lost_key_words(text: str) -> str:
    """-> "lost" | "not" | "unknown". "not" wins over "lost" (a found key, check-out, a key for someone else, the
    safe). A second key counts as "not" only without a lost word: "I lost my key, can I have another one?" is lost."""
    f = _fix_typos(re.sub(r"\s+", " ", _fold(text))[:500])
    lost = any(rx.search(f) for rx in _LOST_RX)
    if any(rx.search(f) for rx in _NOT_RX):
        return "not"
    if lost:
        return "lost"
    if _SECOND_RX.search(f) and re.search(r"\b" + _KEY + r"\b", f):
        return "not"
    return "unknown"


async def lost_key_intent(porter, text: str, lang: str, timeout: float = 3.0) -> tuple[bool, str, str | None]:
    """-> (start, by, label). Apertus's one-letter reading (A lost own key, B found, C check-out, D second key or for
    someone else, E other; None when it does not answer in `timeout`) and the word list, combined by the fixed table
    of WAVE2.md 4.1: A starts unless the words say "not"; B, C, D never start; E or None start only on "lost"."""
    import asyncio
    words = lost_key_words(text)
    label = None
    fn = getattr(porter, "lost_key_intent", None)
    if fn is not None:
        try:
            label = await asyncio.wait_for(fn(text, lang), timeout)
        except Exception:  # noqa: BLE001 (time-out, model down, replay): the word list alone decides
            label = None
    if label not in ("A", "B", "C", "D", "E"):
        label = None
    if label == "A":
        start = words != "not"
    elif label in ("B", "C", "D"):
        start = False
    else:
        start = words == "lost"
    return start, ("model" if label is not None else "words"), label


# ================================================================== Saturday 5 Dec 2026: the Ask brain
# Lead's rulings R1-R7 of the morning test (T2, T3, T5, T7, T10): the lost-key check starts only for the guest's own
# room key or a lock-out, checked by code; the answer is in the language of the message; Ask is a conversation whose
# history the page keeps and sends (the server stores none of it); closing words end it in code; clear fact
# questions get the fact from info.yaml by code; everything else is Apertus under checks.

# ---- R6: the code check that Apertus's "A" (and the word list) must pass. Keys and cards that are not the room's
# are removed first ("WLAN-Schlüssel", "credit card", "BaselCard", "car keys", "clé wifi", "carta di credito").
_OTHER_KEYS_RX = re.compile(
    r"\b(?:wi-?fi|wlan|network|netzwerk|wpa2?|security|internet|car|auto|voiture|macchina|bike|velo|fahrrad|locker|"
    r"spind|safe|tresor|minibar|credit|debit|bank|gift|sim|basel|ec|kredit|geschenk|bancomat|maestro|visa|garage|"
    r"mailbox|briefkasten)[ -]?(?:key|keys|card|cards|karte|karten|charte|schlussel)\b"
    r"|\b(?:cle|clef|cles|carte|cartes|chiave|chiavi|carta|tessera|scheda)s? (?:du |de |de la |des |della |del |di |"
    r"dello |dell'|d'|per |pour |for )?(?:wi-?fi|wifi|reseau|rete|credit|credito|bancaire|bleue|sim|voiture|macchina|"
    r"auto|coffre|cassaforte|minibar|basel ?card|garage)\b"
    r"|\bcarte bancaire\b|\bcarta di credito\b|\bcarte de credit\b|\b(?:my |the )?(?:car|bike|house|home|office) "
    r"keys?\b|\bbaselcard\b|\bbasel card\b")
_KEY_ANY_RX = re.compile(r"\b" + _KEY + r"\b|\b(?:ключ\w*|карт\w*|llave|tarjeta|chave|cartao|klucz\w*|anahtar\w*)")
_LOCKOUT_RX = re.compile("|".join((
    r"\blocked (?:myself |me |us |ourselves )?out\b", r"\block(?:ed)? me out\b", r"\bshut out\b",
    r"\b(?:can ?not|can'?t|unable to|couldn'?t) (?:get|go) (?:in|into|back into|back in)\b",
    r"\b(?:can ?not|can'?t|unable to|couldn'?t) open (?:my|the) (?:room|door|room door)\b",
    r"\b(?:my|room) door (?:won'?t|doesn'?t|does not|will not) open\b",
    r"\bausgesperrt\b", r"\baus ?gesperrt\b", r"\bausgeschlossen\b", r"\busgsperrt\b",
    r"\bkomme?\b.{0,15}\bnicht\b.{0,15}\b(?:in|ins|in mein|rein|hinein)\b",
    r"\b(?:zimmertur|tur|zimmer)\b.{0,25}\bnicht (?:mehr )?(?:offnen|auf)\b",
    r"\bchume?\b.{0,15}\b(?:nid|nod|nume)\b.{0,15}\b(?:is|ins|i mis|ine|inne|rii|ri)\b",
    r"\b(?:enferme|bloque|coince)e?s?\b.{0,5}\b(?:dehors|hors)\b",
    r"\bje ne (?:peux|parviens) (?:plus|pas) (?:a )?(?:entrer|rentrer)\b", r"\bje n'?arrive (?:plus|pas) a (?:entrer|rentrer)\b",
    r"\bouvrir (?:ma|la) (?:porte|chambre)\b",
    r"\b(?:chius[oa]|rimast[oa]|bloccat[oa]) (?:chius[oa] )?fuori\b",
    r"\bnon riesco (?:piu )?ad? (?:entrare|rientrare)\b", r"\baprire (?:la )?(?:porta|camera|stanza)\b",
    r"\bне (?:могу|можу)\b.{0,12}\b(?:попасть|потрапити|воити|заити|открыть|відкрити|відчинити)\b")))
_CUE_RX = re.compile("|".join((
    r"\b(?:perdido|perdida|perdi|zgubi\w*|kaybet\w*|dropped|stole|fell)\b",
    r"\b(?:lost|lose|losing|misplaced|forgot|forgotten|left|missing|gone|stolen|broken|dead|demagneti[sz]ed|stopped|"
    r"inside|locked|help|new|replace|anymore|any more)\b", r"\b(?:can'?t|cannot|can not|don'?t|doesn'?t|does not|"
    r"didn'?t|won'?t|will not|isn'?t|is not|not|no longer)\b",
    r"\b(?:verloren|verlore|vergessen|vergasse|verlegt|weg|futsch|kaputt|defekt|nicht|nid|nod|nume|meh|mehr|keine?n?|"
    r"hilfe|neue?n?|drin|drinnen|inne|im zimmer|gestohlen|liegt|liegen)\b",
    r"\b(?:perdu|perdue|egare|egaree|oublie|oubliee|laisse|laissee|morte|cassee|bloque|bloquee|vole|volee|aide|"
    r"nouvelle|interieur|dedans)\b", r"\bn'?\w+ (?:pas|plus)\b", r"\bne \w+ (?:pas|plus)\b",
    r"\b(?:pers[oa]|smarrit[oa]|dimenticat[oa]|lasciat[oa]|rott[oa]|guast[oa]|smagnetizzat[oa]|rubat[oa]|aiuto|"
    r"nuova|dentro|non)\b",
    r"\b(?:потерял\w*|утерял\w*|забыл\w*|оставил\w*|загубив|загубила|втратив|втратила|забув|забула|залишив|"
    r"залишила|не|помогите|допоможіть)\b")))


def lost_key_scope(text: str) -> bool:
    """R6 by construction: True only when the message is about the guest's own room key or key card together with a
    sign of trouble (lost, forgotten, left inside, not working, ...) or about being locked out of the room. Wi-Fi,
    internet, passwords, the TV, the safe, luggage, a phone, a credit card or a car key never pass."""
    f = _fix_typos(re.sub(r"\s+", " ", _fold(text))[:500])
    f = _OTHER_KEYS_RX.sub(" ", f)
    if _LOCKOUT_RX.search(f):
        return True
    return bool(_KEY_ANY_RX.search(f) and _CUE_RX.search(f))


async def lost_key_start(porter, text: str, lang: str, timeout: float = 3.0) -> tuple[bool, str, str | None]:
    """The decision the Ask route uses: the fixed table of lost_key_intent (Apertus's letter and the word list), and
    then the code check lost_key_scope, which neither the model nor the word list can overrule. -> (start, by, label)."""
    start, by, label = await lost_key_intent(porter, text, lang, timeout)
    if not start and label == "D" and lost_key_words(text) == "lost":
        start = True    # "I lost my card, can I have another one?": D reads the second half, the words the first
    return bool(start and lost_key_scope(text)), by, label


# ---- R1: the language of a message (code only). Two-letter code; en, de, fr, it are complete, any other language
# is answered by Apertus as well as it can and fixed lines fall back to English.
ASK_LANGS = ("en", "de", "fr", "it")
OTHER_LANG_NAMES = {"ru": "Russian", "uk": "Ukrainian", "es": "Spanish", "pt": "Portuguese", "nl": "Dutch",
                    "pl": "Polish", "tr": "Turkish", "ar": "Arabic", "zh": "Chinese", "ja": "Japanese", "ko": "Korean",
                    "el": "Greek", "he": "Hebrew", "hi": "Hindi", "uk-": "Ukrainian"}
_LANG_EVIDENCE = {   # whole words (folded); hotel words count 2, function words 1
    "en": ("2:breakfast room key card elevator stairs floor checkout restaurant towel towels floors lift "
           "pillow airport station thanks thank please hello bye goodbye where when what which how much locked "
           "that's i'm i've "
           "does doesn't don't can't working work open close closes late early tonight tomorrow morning evening "
           "luggage reception gym pool dinner lunch need want would could should there why "
           "lost found glasses wallet forgot finish finished done exit quit enough wake call pls joke hi hey see "
           "questions football match yesterday who won weather "
           "1:the is are you your my i a an of to for and it at in on do have has can will this that with out all "
           "password parking"),
    "de": ("2:fruhstuck zimmer schlussel karte zimmerkarte aufzug treppe stock stockwerk etage parkplatz abreise "
           "handtuch handtucher kissen bahnhof flughafen danke bitte hallo tschuss wann wo was wie welche welcher "
           "funktioniert geht gibt gits isch nicht nid nod nume kein keine heute morgen abend gepack rezeption "
           "abendessen mittagessen brauche mochte konnen konnten passwort wlan kostet offen geoffnet zmorge "
           "chonnt chond wanns wie viel fernseher heizung kann hund zimmerservice usgsperrt ausgesperrt mitbringen "
           "hend hand hesch hets hat gaht warum wieso fragen weg wiedersehen widerluege tschuss ende fertig aber "
           "wott kei frage beantworte hatts hett hetts het chasch chonnted wurde abgelehnt mich mir weckruf gern "
           "hatte einen viertel tschau vielmal hoi bist wer roboter gruessech gruezi grueziwohl "
           "schluss "
           "1:der die das den dem ist sind ich mein meine meinen sie ihr und ein eine es im am zum zur fur mit auf bis "
           "von ha"),
    "fr": ("2:petit dejeuner chambre cle carte ascenseur escalier etage parking depart serviette oreiller gare "
           "aeroport merci bonjour bonsoir salut quand ou quel quelle quels quelles comment combien marche fonctionne "
           "pas ouvert ferme ce soir demain matin bagages diner dejeuner besoin voudrais pourriez pouvez "
           "mot passe tele chauffage enferme enfermee dehors revoir suis svp puis partir sans etages chambres pourquoi autre solution moyen repondre revoir termine "
           "ascenseurs combien jusqu'a quelle heure fini bonne nuit qui sais faire es-tu "
           "1:le la les est sont vous votre je mon ma mes et un une du des au aux il y a pour avec sur de ces cette vos"),
    "it": ("2:colazione camera chiave tessera ascensore scale piano parcheggio partenza asciugamano asciugamani "
           "cuscino stazione aeroporto grazie buongiorno buonasera ciao quando dove quale quali come quanto funziona "
           "aperto chiuso stasera domani mattina bagagli cena pranzo vorrei potrebbe serve televisore "
           "riscaldamento c'e dov puo chiamarmi quanti quante piani perso portafoglio posso sveglia camere perche domande domanda rispondere modo arrivederci finito "
           "dovrei devo sai fare chi sei basta cosi buonanotte tutto incluso prezzo nel della dello "
           "1:il lo la gli le e sono lei mi io mio mia un una del della dei per con non che di al alla queste questo questa"),
}
_LANG_W: dict[str, dict[str, int]] = {}
for _lg, _spec in _LANG_EVIDENCE.items():
    _w2, _w1 = _spec.split(" 1:")
    _LANG_W[_lg] = {**{w: 1 for w in _w1.split()}, **{w: 2 for w in _w2[2:].split()}}
_ES_WORDS = set("donde esta el los las desayuno que cuando hora habitacion llave gracias hola por favor contrasena "
                "puedo tiene hay una mi como cuanto necesito quiero cual del adios gracias hasta luego".split())
_UK_WORDS = set("дякую бувай будь ласка де коли мене від як що працює можна номер сніданок знаишов знаишла "
                "загубив загубила ключ від мені добрии вибачте вибачаюсь скажіть підкажіть привіт доброго ранку "
                "вечора дуже чи є у вас котріи скільки коштує це хто ти ви яка".split())
_RU_WORDS = set("спасибо пока пожалуиста где когда меня от как что работает можно номер завтрак добрыи извините "
                "скажите подскажите здравствуите привет утра вечера очень ли есть сколько стоит".split())
# 5 Dec 13:15 (the captain: a Russian question after English was answered and read aloud wrongly): "Я потерял ключ",
# "У вас есть бассейн?", "Мне нужен ключ" and "Какой у вас пароль от вайфая" counted as Ukrainian, because "ключ",
# "у", "вас" stood only in the Ukrainian list and no Russian word of these sentences in the Russian one. Words both
# languages write the same way now count for neither, and the Russian list knows the everyday words that Ukrainian
# writes differently.
_RU_UK_SHARED = set("ключ у вас номер доброго будь я не на в до за так пароль парковка ресторан завтра".split())
_RU_WORDS |= set("потерял потеряла потеряли мне мои мой моя мое нужен нужна нужно нужны хочу могу можете нет или если "
                 "какой какая какое какие кто почему зачем куда откуда здесь сейчас сегодня бассейн вайфай вайфая "
                 "комната комнату комнате номера номере ключа что чтобы это этот ты вы он она они еще уже хорошо плохо "
                 "помогите помоги подскажи расскажи расскажите добр добрый день вечер утро доброе спокойной ночи "
                 "завтрака ужин обед поесть работает открыт открыта закрыт есть ли во в котором часу время".split())
_UK_WORDS = {_fold(w) for w in _UK_WORDS} - {_fold(w) for w in _RU_UK_SHARED}
_RU_WORDS = {_fold(w) for w in _RU_WORDS} - {_fold(w) for w in _RU_UK_SHARED}
_CHAR_HINTS = (("de", "äöüß"), ("fr", "çœêâîôûëïÿé"), ("it", "òìù"))
_PT_WORDS = set("que horas tem voce obrigado obrigada onde fica cafe da manha quarto chave elevador quanto custa posso "
                "minha meu estacionamento piscina uma".split())
_PL_WORDS = set("gdzie jest jak ile prosze dziekuje pokoj klucz sniadanie trzeba sie do ktorej czy mam moj moge "
                "haslo nie dziala".split())
_TR_WORDS = set("nerede ne zaman kahvalti oda anahtar tesekkur lutfen merhaba saat mi mu musunuz misiniz var mi "
                "kac odam beni tesekkurler hosca kal".split())


def _script_lang(text: str, hint: str | None = None) -> str | None:
    letters = [ch for ch in str(text or "") if ch.isalpha()]
    if not letters:
        return None
    def share(lo: int, hi: int) -> float:
        return sum(1 for ch in letters if lo <= ord(ch) <= hi) / len(letters)
    if share(0x0400, 0x04FF) >= 0.5:
        t = str(text).lower()
        if any(ch in t for ch in "іїєґ"):
            return "uk"
        if any(ch in t for ch in "ыэъё"):
            return "ru"
        if hint in ("ru", "uk"):
            # a spoken message: the transcript is written in the language Whisper decoded it in, and no letter of
            # the other language is in it
            return hint
        words = re.findall(r"\w+", _fold(t))
        uk = sum(1 for w in words if w in _UK_WORDS and w not in _RU_WORDS)
        ru = sum(1 for w in words if w in _RU_WORDS and w not in _UK_WORDS)
        return "uk" if uk > ru else "ru"
    for code, lo, hi in (("el", 0x0370, 0x03FF), ("ar", 0x0600, 0x06FF), ("he", 0x0590, 0x05FF),
                         ("hi", 0x0900, 0x097F), ("ja", 0x3040, 0x30FF), ("ko", 0xAC00, 0xD7AF),
                         ("zh", 0x4E00, 0x9FFF)):
        if share(lo, hi) >= 0.3:
            return code
    return None


def lang_evidence(text: str) -> dict:
    t = str(text or "")
    words = re.findall(r"[\w']+", _fix_typos(_fold(t)))    # a slip in a lost-key word still counts ("usgseprrt")
    words = words + [p for w in words if "'" in w for p in w.split("'") if p]
    sc = {lg: sum(_LANG_W[lg].get(w, 0) for w in words) for lg in ASK_LANGS}
    low = t.lower()
    for lg, chars in _CHAR_HINTS:
        if any(ch in low for ch in chars):
            sc[lg] += 1
    return sc


_POLITE_CYR = set("здравствуите здравствуи добрыи добрии день вечер утро доброе доброго ранку вечора извините "
                  "вибачте простите пробачте пожалуиста будь ласка привет привіт вітаю".split())


def message_lang(text: str, screen_lang: str | None = None, via: str | None = None,
                 heard_lang: str | None = None) -> str:
    """R1: the language to answer a message in. Script first (Cyrillic, Greek, ...), then word evidence in en, de,
    fr, it (Swiss German counts as German); a spoken message brings the voice service's guess (heard_lang), which
    wins unless the words clearly say otherwise; unsure and short means the screen's language."""
    screen = P._lang(screen_lang or "en")
    s = _script_lang(text, str(heard_lang or "").strip().lower()[:2] if via == "voice" else None)
    if s in ("ru", "uk"):
        # "Здравствуйте, извините, lost key": a Cyrillic greeting before a question in Latin letters; the question's
        # language
        cyr = re.findall(r"[а-яіїєґё']+", _fold(text))
        rest = re.sub(r"[А-Яа-яІіЇїЄєҐґЁё']+", " ", str(text or ""))
        if cyr and all(w in _POLITE_CYR for w in cyr) and len(re.findall(r"[A-Za-zÀ-ÿ]{2,}", rest)) >= 2:
            return message_lang(rest, screen_lang, via, heard_lang)
    if s:
        return s
    sc = lang_evidence(text)
    fw = re.findall(r"[\w']+", _fold(text).replace("ł", "l").replace("ı", "i"))
    es = sum(1 for w in fw if w in _ES_WORDS)
    if es >= 2 and es > max(sc.values()):
        return "es"
    for code, words in (("pt", _PT_WORDS), ("pl", _PL_WORDS), ("tr", _TR_WORDS)):
        n = sum(1 for w in fw if w in words)
        if n >= 2 and n > max(sc.values()) and n > es:
            return code
    ranked = sorted(ASK_LANGS, key=lambda lg: (-sc[lg], lg != screen))
    top, second = ranked[0], ranked[1]
    heard = str(heard_lang or "").strip().lower()[:2]
    if via == "voice" and re.fullmatch(r"[a-z]{2}", heard or ""):
        if heard in ASK_LANGS:
            if sc[top] >= sc[heard] + 3 and top != heard:
                return top
            return heard
        return heard if sc[top] < 3 else top
    if sc[top] >= 2 and sc[top] > sc[second]:
        return top
    if sc[top] >= 2 and sc[top] == sc[second] and screen in (top, second):
        return screen
    return screen


def fixed_lang(lang: str) -> str:
    """The language of the code's fixed lines for an answer language (English for any other language)."""
    return lang if lang in ASK_LANGS else "en"


FIXED_EXTRA = ("ru", "uk")   # Ask's few fixed lines (closing, thanks, hello, not known, requests, lost key, two
#                              ways) also exist in Russian and Ukrainian, and the fact answers that info.yaml has in them


def fixed_lang6(lang: str) -> str:
    """The language of Ask's few fixed lines: en, de, fr, it, ru, uk (English for any other language)."""
    return lang if lang in ASK_LANGS or lang in FIXED_EXTRA else "en"


def lang_name_any(lang: str) -> str:
    return P.LANG_NAMES.get(lang) or OTHER_LANG_NAMES.get(lang) or "English"


# ---- R5: closing words end the conversation in code (no model call); thanks alone get a short code reply.
_CLOSE_WORDS = set((
    "bye byebye goodbye good-bye cya finish finished done stop end exit quit enough "
    "tschuss tschuess ade adieu wiederhoren wiedersehen fertig schluss ende genug "
    "revoir termine terminee fini finie arrete arreter "
    "arrivederci arrivederla basta finito finita "
    "пока свидания стоп хватит всё все конец бувай побачення досить кінець "
    "widerluege wiederluege adios hoscakal buonanotte").split())
_CLOSE_PHRASES = re.compile(
    r"\b(?:that'?s (?:all|it|everything)|that is (?:all|it|everything)|nothing (?:else|more)|no more questions|"
    r"i'?m (?:done|finished|good)|i am (?:done|finished|good)|all good|no thanks?|no thank you|see you|"
    r"das (?:wars|war'?s|ware'?s|warsch|isch alles|ist alles)|das wär'?s|sonst nichts|nichts mehr|nein danke|"
    r"bis bald|auf wiedersehen|isch guet|c'?est tout|c'?est bon|rien d'autre|non merci|au revoir|a bientot|"
    r"e tutto|niente altro|nient'altro|no grazie|a presto|ho finito|"
    r"до свидания|до побачення|это всё|это все|вот и все|це все|це всё|нет спасибо|ні дякую|ни дякую|"
    r"uf widerluege|uf wiederluege|hosca kal|gule gule|hasta luego|muchas gracias|das isch alles|merci vilmal|"
    r"bis morgen|bis spater|bis spoter|a demain|a domani|ci vediamo|до завтра|bonne nuit|gute nacht|guet nacht|"
    r"good night|basta cosi)\b")
_FILLER = set((
    "ok okay okey thanks thank thx ty you very much a lot so all good fine great perfect hemy please "
    "danke vielmals vielen dank merci vilmal sehr gut super alles schon bitte ok "
    "merci beaucoup bien parfait tres "
    "grazie mille tante molte bene perfetto "
    "спасибо большое дякую дуже добре хорошо ладно "
    "and und et e so then also gern geschehen prego de rien nada i im i'm am it is that's that's "
    "ahm aehm ah hm hmm um umm uh uhm er erm euh alors bon ben allora beh senti dunque ecco ну слушаи слухаи ладно "
    "well right okay nei na jo gut tschau uf gracias tesekkurler tesekkur ederim ehm vielmal cosi").split())
_CLOSE_WORDS = {_fold(w) for w in _CLOSE_WORDS}
_FILLER = {_fold(w) for w in _FILLER}
_THANKS = set("thanks thank thx ty danke merci grazie спасибо дякую gracias tesekkurler".split())
_HELLO = set("hello hi hey hallo gruezi gruessech gruss grussgott guten tag morgen abend bonjour bonsoir salut ciao "
             "buongiorno buonasera salve servus moin hoi grussech привет здравствуите добрыи вечер день доброго вітаю hemy there "
             "good evening morning afternoon".split())
_BOTH = set("ciao tschau salut servus".split())     # hello at the start of a conversation, goodbye later


def neutral_words(text: str) -> bool:
    """True for a greeting or thanks that every language here uses ("ciao", "salut", "merci", "ok"): in a
    conversation the reply keeps the conversation's language."""
    words = re.findall(r"[\w']+", _fold(text))
    return bool(words) and all(w in _BOTH or w in _FILLER or w == "merci" for w in words)


def closing(text: str, history_len: int = 0) -> str | None:
    """-> "end" (the guest closes the conversation), "thanks" (thanks only), "hello" (a greeting only) or None. A
    message closes only when every word is a closing or filler word, so "when does the bar finish?" and "stop the
    wake-up call" do not. "ciao", "tschau", "salut" greet at the start and close later in a conversation."""
    f = re.sub(r"\s+", " ", _fold(text)).strip(" .!?,;:")
    if not f or len(f) > 80:
        return None
    words0 = re.findall(r"[\w']+", f)
    if words0 and all(w in _HELLO or w in _BOTH or w in _FILLER for w in words0) and \
            any(w in _HELLO or w in _BOTH for w in words0) and not any(w in _THANKS for w in words0) and \
            not _CLOSE_PHRASES.search(f):
        if history_len and any(w in _BOTH for w in words0):
            return "end"
        if not (set(words0) & _BOTH and set(words0) & _CLOSE_WORDS):
            return "hello"
    if _CLOSE_PHRASES.search(f):
        rest = _CLOSE_PHRASES.sub(" ", f)
        words = re.findall(r"[\w']+", rest)
        if all(w in _FILLER or w in _CLOSE_WORDS or w in _HELLO for w in words):   # "hey, that's all"
            return "end"
    words = re.findall(r"[\w']+", f)
    if not words:
        return None
    if any(w in _CLOSE_WORDS for w in words) and \
            all(w in _FILLER or w in _CLOSE_WORDS or w in _BOTH or w in _HELLO for w in words):    # "hey, stop"
        return "end"
    if all(w in _FILLER or w in _CLOSE_WORDS or w in _BOTH for w in words):
        if any(w in _CLOSE_WORDS for w in words) or (any(w in _BOTH for w in words)
                                                     and any(w in _THANKS for w in words)):
            return "end"
        if any(w in _THANKS for w in words):
            return "thanks"
    return None


ASK_LINES = {
    "bye": {"en": "Thank you, goodbye! I wish you a pleasant stay.",
            "de": "Vielen Dank und auf Wiedersehen! Einen schönen Aufenthalt.",
            "fr": "Merci et au revoir ! Je vous souhaite un agréable séjour.",
            "it": "Grazie e arrivederci! Le auguro un piacevole soggiorno."},
    "hello": {"en": "Hello, I'm Hemy, the hotel's AI assistant. How can I help you?",
              "de": "Grüezi, ich bin Hemy, der KI-Assistent des Hotels. Wie kann ich Ihnen helfen?",
              "fr": "Bonjour, je suis Hemy, l'assistant IA de l'hôtel. Comment puis-je vous aider\u00a0?",
              "it": "Buongiorno, sono Hemy, l'assistente IA dell'hotel. Come posso aiutarLa?"},
    "thanks": {"en": "You're welcome! Is there anything else I can do for you?",
               "de": "Gern geschehen! Kann ich sonst noch etwas für Sie tun?",
               "fr": "Avec plaisir ! Puis-je faire autre chose pour vous ?",
               "it": "Prego! Posso fare altro per Lei?"},
}
ASK_LINES["bye"].update({"ru": "Спасибо, до свидания! Желаю вам приятного пребывания.",
                         "uk": "Дякую, до побачення! Бажаю вам приємного перебування."})
ASK_LINES["hello"].update({"ru": "Здравствуйте, я Hemy, ИИ-ассистент отеля. Чем могу вам помочь?",
                           "uk": "Вітаю, я Hemy, ШІ-асистент готелю. Чим можу вам допомогти?"})
ASK_LINES["thanks"].update({"ru": "Пожалуйста! Могу ли я ещё чем-нибудь вам помочь?",
                            "uk": "Будь ласка! Чи можу я ще чимось вам допомогти?"})
ASK_LINES["lostkey_tap"] = {   # en/de/fr/it are i18n's "lostkey_tap"; the route takes those from there
    "ru": "Я могу впустить вас обратно в номер: нажмите на начальном экране кнопку потерянного ключа и ответьте на "
          "несколько вопросов о вашем проживании.",
    "uk": "Я можу впустити вас назад до номера: натисніть на початковому екрані кнопку загубленого ключа та дайте "
          "відповідь на кілька запитань про ваше перебування."}


def ask_line(kind: str, lang: str) -> str:
    return ASK_LINES[kind][fixed_lang6(lang)]


# ---- R2: the conversation the page sends (untrusted): at most the last 4 exchanges, 300 characters per text.
# The route hands it to the porter through this context variable (the engine's porter wrapper and its replay
# fallback keep their three arguments); it lives only for the one request and is never stored or logged.
HISTORY_MAX = 4
HISTORY_CHARS = 300
ASK_HISTORY: contextvars.ContextVar = contextvars.ContextVar("hemy_ask_history", default=None)


def clean_history(raw) -> list[dict]:
    if not isinstance(raw, list):
        return []
    out = []
    for item in raw[-HISTORY_MAX * 3:]:
        if not isinstance(item, dict):
            continue
        q, a = item.get("q"), item.get("a")
        if not isinstance(q, str) or not isinstance(a, str):
            continue
        q, a = P.clean_guest_text(q, HISTORY_CHARS), P.clean_guest_text(a, HISTORY_CHARS)
        if q:
            out.append({"q": q, "a": a})
    return out[-HISTORY_MAX:]


# ---- R3, R4, R7: clear fact questions are answered from info.yaml by code; problem reports get the next step.
def _rx(s: str):
    return re.compile(s)


_PROBLEM = (r"\b(?:not|no longer|(?:does|do|did|can|is|are|was|were|wo|could|would|has|have)n'?t|cannot|broken|kaputt|defekt|panne|guast[oa]|"
            r"rott[oa]|cassee?|problem\w*|nicht|nid|nod|nume|kein\w*|kei|pas|plus|non|не|ні|wrong|falsch|faux|"
            r"sbagliat[oa]|still|trotzdem|immer noch|toujours|ancora|although|obwohl|right|correct|richtig|stimmt|"
            r"juste|giust[oa]|fail\w*|error|fehler|erreur|errore|slow|langsam|lent|lento|help|hilfe|aide|aiuto)\b")
_WIFI = (r"wi-?fi|wlan|\binternet|password|passwort|mot de passe|\bnetwork|netzwerk|\breseau|\brete\b|connexion|"
         r"connect|verbind|collegar|connession|вайфа|вай-фа|интернет|інтернет|пароль")
_ASKQ = (r"\b(?:when|what|where|which|how|is there|are there|do you|does the|can i|do i|need|must|brauch\w*|"
         r"besoin|bisogno|muss|dois|devo|wann|was|wo|welche\w*|welem|weles|welle|wie|gibt es|"
         r"gits|hat|habt|haben sie|quand|ou|quel\w*|comment|combien|y a-t-il|est-ce|avez-vous|a quelle|a che|quando|"
         r"dove|qual\w*|come|quanto|c'e|ci sono|avete|serve|cosa|faut|"
         r"где|когда|сколько|как\w*|есть ли|можно|нужно|что|де|коли|котріи|скільки|як\w*|чи|можна|треба|що)\b")
FACT_RULES = [   # (answer key in info.yaml, topic regex, needs a problem word, the Hemy topic for the reply)
    ("wifi_help", _rx(r"(?:" + _WIFI + r")"), True, "wifi"),
    ("wifi", _rx(r"^(?!.*\b(?:staff|admin|employee|personal|personnel|mitarbeiter|personale|router|manager)\b)"
                 r".*(?:" + _WIFI + r")"), False, "wifi"),
    ("tv_help", _rx(r"\btv\b|\btele\b|televis|fernseh|\bfernsehe?r?\b|remote|fernbedienung|telecommande|telecomando|"
                    r"телевиз|телевіз"), True, "other"),
    ("heating_help", _rx(r"\bheat|heizung|chauffage|riscaldament|thermostat|termostat|\bcold\b|\bkalt\b|\bfroid\b|"
                         r"\bfredd[oa]\b|too (?:hot|warm)|zu (?:heiss|warm)|trop chaud|troppo caldo|air ?con|klima|"
                         r"climatisation|aria condizionata|condizionatore"), False, "other"),
    ("room_help", _rx(r"shower|dusche|douche|doccia|\blight\b|\blicht\b|lumiere|\bluce\b|toilet|\bwc\b|toilette|"
                      r"\bsafe\b|tresor|coffre|cassaforte|minibar|window|fenster|fenetre|finestra|hot water|"
                      r"warmwasser|warmes wasser|eau chaude|acqua calda|noise|\blarm\b|bruit|rumore|lamp|lampe|"
                      r"socket|steckdose|\bprise\b|\bpresa\b|hair ?dryer|fohn|seche-cheveux|asciugacapelli|kettle|"
                      r"wasserkocher|bouilloire|bollitore|\blift\b|elevator|aufzug|ascenseur|ascensore|\bdoor\b|"
                      r"\btur\b|\bporte\b|\bporta\b"), True, "other"),
    ("access", _rx(r"wheelchair|rollstuhl|fauteuil roulant|sedia a rotelle|carrozzina|barrierefrei|accessib|"
                   r"step-?free|stufenlos|handicap|disab|behindert|mobilit"), False, "other"),
    ("building", _rx(r"where is (?:my |the )?room|wo ist (?:mein )?zimmer|ou est (?:ma )?chambre|dov'?e la (?:mia )?camera|"
                     r"\blifts?\b|elevator|aufzug|\blifte?\b|ascenseur|ascensore|stairs?|staircase|treppe|"
                     r"stiege|escalier|\bscale\b|\bscala\b|\bfloors?\b|\bstock\b|stockwerk|etage|geschoss|\bpiano\b|"
                     r"\bpiani\b|\bstage\b|\bstagge\b|\bstegge\b|\bstockwarch\b|"
                     r"(?:find|get to|go to|reach|way to) (?:my|the) room|(?:zu|in) meinem zimmer|zum zimmer|"
                     r"(?:ma|la) chambre\b.{0,20}\b(?:trouver|aller)|(?:trouver|aller a) (?:ma|la) chambre|"
                     r"(?:la mia|alla mia|la) camera\b.{0,10}\b(?:trovare|arrivare)|arriv\w* (?:alla|in) (?:mia )?camera|"
                     r"(?:trovare|arrivare a?) (?:la mia|"
                     r"alla mia) camera"), False, "other"),
    ("checkin", _rx(r"check[\s-]?in\b|einchecken|enregistr|\barrivee\b|\barrivo\b|\banreise\b|passport|reisepass|"
                    r"ausweis|\bid\b|identit|passeport|passaporto|documento|dokument|document"), False, "other"),
    ("late_checkout", _rx(r"late check[\s-]?out|spate[rn]? check[\s-]?out|spater (?:aus|ab)check|depart tardif|"
                          r"check[\s-]?out (?:tardif|posticipato|tardivo)|partire piu tardi|spat auschecken|"
                          r"spoter uschecke|spater uschecke|spater auschecken|later check[\s-]?out|check[\s-]?out later"),
     False, "late_checkout"),
    ("checkout", _rx(r"check[\s-]?out|auschecken|uschecke|usschecke|\babreise|\bdepart\b|partenza"), False, "checkout"),
    ("pool", _rx(r"\bpool\b|swimming|schwimmbad|hallenbad|piscine|piscina"), False, "gym_spa"),
    ("gym_spa", _rx(r"\bgym\b|fitness|sauna|\bspa\b|steam|dampfbad|hammam|wellness|palestra|salle de sport|"
                    r"bagno turco"), False, "gym_spa"),
    ("breakfast", _rx(r"breakfast|fruhstuck|zmorge|petit[\s-]?dej|colazione"), False, "breakfast"),
    ("room_service", _rx(r"room service|zimmerservice|service en chambre|servizio in camera|room-service"), False,
     "restaurant"),
    ("bar", _rx(r"\bbar\b|rhybar"), False, "bar"),
    ("restaurant", _rx(r"restaurant|ristorante|rhyblick|dinner|abendessen|\bdiner\b|\bcena\b|lunch|mittagessen|"
                       r"\bpranzo\b|(?<!petit-)(?<!petit )\bdejeuner"), False, "restaurant"),
    ("parking", _rx(r"\bpark|garage|parcheggi|stationnement"), False, "parking"),
    ("luggage", _rx(r"luggage|baggage|gepack|koffer|bagage|valise|bagagli|valigi|suitcase"), False, "luggage"),
    ("laundry", _rx(r"laundry|wasche|waschen|\blinge\b|lessive|bucato|lavanderia|\biron\b|bugel|repasser|stirare"),
     False, "laundry"),
    ("payment", _rx(r"\bpay\b|payment|bezahl|zahl(?:en|ung)|payer|paiement|pagare|pagamento|credit card|kreditkarte|"
                    r"carte bancaire|carta di credito|twint|\bcash\b|bargeld|espece|contanti|invoice|rechnung|"
                    r"facture|fattura|american express|\bamex\b|\bvisa\b|mastercard|maestro|"
                    r"(?:do you|can i|akzeptieren sie|nehmen sie|acceptez-vous|vous acceptez|accettate)\b.{0,20}"
                    r"\b(?:card|karte|carte|carta|cards|karten|cartes|carte)\b"), False, "other"),
    ("quiet", _rx(r"quiet|ruhezeit|nachtruhe|\bruhe\b|silence|calme|silenzio|tranquill|noisy|\bloud\b|\blaut\b|"
                  r"bruyant|rumoros|neighbou?rs?|nachbar|voisin|(?:\b(?:il|i|dei|del|mio|miei|nostr[oi]) vicin[io]\b)|vicin[io] (?:di|della|fa|fanno|rumoros)|camera vicina"), False, "other"),
    ("pets", _rx(r"\bdog\b|\bdogs\b|\bpets?\b|\bhund|haustier|\bchien|animal|animaux|\bcane\b|\bcani\b|animali|"
                 r"\bcat\b|\bkatze\b|\bchat\b|\bgatto\b"), False, "other"),
    ("smoking", _rx(r"smok|\brauch|nichtrauch|fumer|fumeur|fumare|fumo|cigarette|zigarette|sigaretta"), False, "other"),
    ("emergency", _rx(r"emergenc|notfall|notruf|urgence|emergenza|ambulance|ambulanz|krankenwagen|police|polizei|"
                      r"polizia|\bfire\b|\bfeuer\b|\bbrand\b|incendie|incendio"), False, "other"),
    ("reception", _rx(r"reception|rezeption|receptie|front desk|\bdesk\b|accueil|portier|concierge|"
                      r"(?:hotel|you) (?:open|staffed) (?:24|all night|at night)|open 24 hours|24 ?h(?:ours)? a day|"
                      r"hotel (?:24|rund um die uhr)|rund um die uhr (?:offen|geoffnet|besetzt)|"
                      r"ouvert 24|aperto 24|nachts offen|ouvert la nuit|aperto di notte"), False, "other"),
    ("change_request", _rx(r"(?=.*(?:cancel|\bstop|annul|storn|absag|abbestell|disdir|\bchange|modify|andern|modifier|"
                           r"cambiar|spostar|verschieb))(?=.*(?:wake|weck|reveil|svegli|taxi|booking|reservation|"
                           r"buchung|reservierung|prenotazione|\btable\b|\btisch|\btavol|massage))"), False, "other"),
    ("airport", _rx(r"^(?!.*\b(?:book|order|bestell|commander|ordinar|prenot|call me|ruf)).*"
                    r"(?:airport|flughafen|aeroport|aeroporto|euroairport)"), False, "taxi_transport"),
    ("hemy", _rx(r"who are you|what (?:can|do) you do|what are you|wer bist du|wer sind sie|was kannst du|was konnen sie|"
                 r"qui etes|qui es-tu|que (?:pouvez|savez)-vous faire|que (?:sais|peux)-tu faire|chi sei|chi e lei|"
                 r"cosa (?:puoi|sai|sa|puo) fare|"
                 r"are you a robot|bist du ein roboter|etes-vous un robot|sei un robot"), False, "other"),
    ("address", _rx(r"address|adresse|indirizzo|where is the hotel|wo ist das hotel|wo liegt das hotel|ou est l'hotel|"
                    r"dove si trova l'hotel|dov'e l'hotel"), False, "other"),
    ("lost_property", _rx(r"lost (?:my|a|an|the) (?:phone|wallet|bag|glasses|umbrella|jacket|watch)|"
                          r"(?:phone|wallet|handy|portemonnaie|brille|telephone|portefeuille|lunettes|telefono|"
                          r"portafoglio|occhiali)\b.{0,25}\b(?:lost|verloren|verlore|perdu|perso|vergessen|oublie|"
                          r"dimenticat\w)|lost (?:and|&) found|fundburo|fundsachen|objets trouves|oggetti smarriti"),
     False, "other"),
]
# the same topics in Russian and Ukrainian (folded: й -> и, ї -> і, ё -> е); a key answers in ru/uk by code when
# info.yaml has that language for it
_CYR_RULES = {k: re.compile(rx) for k, rx in {
    "tv_help": r"телевиз|телевіз|пульт",
    "heating_help": r"отоплен|опаленн|батаре|кондиционер|кондиціонер|холодно|жарко|термостат",
    "room_help": r"\bдуш\w*|\bсвет\b|світло|туалет|унитаз|унітаз|\bсеиф|мини-?бар|міні-?бар|\bокн|вікн|"
                 r"горяч\w* вод|гаряч\w* вод|ламп|розетк|\bфен\b|чаиник|дверь|двері|\bлифт|\bліфт",
    "access": r"инвалид|інвалід|коляск|візок|візку|пандус|без ступен|без сходин",
    "building": r"\bлифт|\bліфт|\bэтаж|\bповерх|лестниц|\bсходи\b",
    "checkin": r"заселен|заселит|заселенн|заселитис|регистрац|реєстрац|паспорт|документ",
    "late_checkout": r"(?:поздн\w*|пізн\w*|позже|пізніше).{0,12}(?:выезд|выселен|виізд|виселенн|выпис)|"
                     r"(?:выезд|выселен|виізд|виселенн)\w*.{0,12}(?:позже|пізніше)",
    "checkout": r"выезд|выселен|виізд|виселенн|выписат|выписк",
    "pool": r"бассеин|басеин",
    "gym_spa": r"спортзал|тренаж|фитнес|фітнес|сауна|сауну|\bспа\b|хамам|парн\w* баня|спортивн\w* зал",
    "breakfast": r"завтрак|снідан",
    "room_service": r"обслуживани\w* (?:в|по) номер|обслуговуванн\w* (?:в|у) номер|рум[- ]?сервис|рум[- ]?сервіс|"
                    r"еду в номер|іжу в номер|їжу в номер",
    "bar": r"\bбар(?:а|е|у|і|ом)?\b",
    "restaurant": r"ресторан|\bужин|\bвечер[яію]\b|\bобед|\bобід",
    "parking": r"парков|паркув|паркінг|паркинг|гараж|стоянк|машин\w* поставит",
    "luggage": r"багаж|чемодан|валіз|сумки оставит|речі залишит|вещи оставит",
    "laundry": r"стирк|прачечн|\bпрання|пральн|постират|випрат|утюг|прасува|праск",
    "payment": r"оплат|заплатит|заплатити|кредитн\w* карт|банковск\w* карт|банківськ\w* карт|наличн|готівк|"
               r"\bсчет\b|рахунок|twint",
    "quiet": r"тихи\w* час|тиш[еаиі]|\bшум|сосед|сусід|громко|голосно",
    "pets": r"собак|животн|тварин|\bпес\b|\bпса\b|кошк|котом|\bкіт\b",
    "smoking": r"\bкур(?:ить|ение|ения|ят|ю|ити)\b|\bпалити|\bпалят|паління|сигарет",
    "emergency": r"скор\w* помощ|швидк\w* допомог|полици|поліці|пожар|экстренн|екстрен|невідклад|неотлож",
    "reception": r"ресепшн|ресепшен|рецепці|рецепци|стоик\w* регистрац|администратор|адміністратор",
    "airport": r"^(?!.*(?:такси|таксі|закаж|замов|вызов|виклич)).*(?:аэропорт|аеропорт)",
    "hemy": r"кто ты|кто вы|хто ти|хто ви|что ты (?:умеешь|можешь)|что вы (?:умеете|можете)|"
            r"що ти (?:вмієш|можеш)|що ви (?:вмієте|можете)|ты робот|ви робот|ти робот|вы робот",
    "address": r"\bадрес|где наход\w* (?:отель|гостиниц)|де знаход\w* (?:готель|отель)",
}.items()}
# a problem report wins over the plain fact of the same thing; a specific place wins over the general one
_SUPERSEDES = {"wifi_help": ("wifi", "checkin", "payment", "room_help", "lost_property"),
               "tv_help": ("room_help",), "heating_help": ("room_help",),
               "room_help": ("building", "lost_property"), "late_checkout": ("checkout",), "pool": ("gym_spa",),
               "room_service": ("restaurant",), "lost_property": ("checkin",), "building": ("checkin",),
               "change_request": ("checkin", "building", "room_help"), "airport": ("checkin",)}
_DIET = re.compile(r"vegan|vegetar|gluten|lactose|laktose|allerg|halal|kosher|koscher|\bkid|child|kinder|enfant|"
                   r"bambin|dog|hund|chien|cane")
_DIET_FOOD = re.compile(r"vegan|vegetar|gluten|lactose|laktose|allerg|halal|kosher|koscher")
_DIET_PETS = re.compile(r"dog|hund|chien|cane")
_PRICE = re.compile(r"price|preis|prix|prezzo|\bcost|\bkost|coute|\bcosta|how much|wie viel|combien|quanto")
_FOLLOWUP_EXTRA = re.compile(r"\b(?:still|again|right|correct|already|trotzdem|immer noch|schon|richtig|stimmt|"
                             r"toujours|deja|juste|correct|ancora|gia|giust[oa])\b")


# health words never get the short "I don't know" of a question outside every topic: Apertus answers them with the
# emergency numbers of the facts
_MEDICAL_RX = re.compile(r"doctor|\bdr\b|arzt|artzt|medecin|medic|pharmac|apothek|farmac|hospital|spital|hopital|ospedal|"
                         r"\bill\b|\bsick\b|krank|malade|malat|\bpain\b|schmerz|douleur|dolor|fever|fieber|fievre|febbre|"
                         r"injur|verletz|blesse|ferit|emergenc|notfall|urgence|urgenz|ambulan|allerg|врач|аптек|лікар|аптек")


# Sat 5 Dec 13:30. The follow-up rule in answer_info (the earlier question's fact, by code) fired on every short
# message without a topic of its own: after "What time is breakfast?", "I feel sick, I need a doctor", "Where is the
# nearest pharmacy?" and "What's the weather tomorrow?" all got the breakfast hours (en, de, ru, uk; found by the
# second session's Russian tests). A follow-up is now a message that asks for a day, a price, a place, an hour or
# says that it does not work (_FU_ASKS) and has no other word than small words (_FU_SMALL_WORDS): "and at the
# weekend?", "was kostet sie?", "E dov'è?", "А в выходные?". Everything else is not a follow-up for the code.
# Both are matched on the folded text (_fold: no accents, й as и, ё as е).
_FU_ASKS = re.compile(
    r"\bweekends?\b|\bweekdays?\b|\b(?:mon|tues|wednes|thurs|fri|satur|sun)days?\b|\btoday\b|\btonight\b|\btomorrow\b|"
    r"\bmorning\b|\bafternoon\b|\bevening\b|\bnight\b|\bcosts?\b|\bprices?\b|\bmuch\b|\bexpensive\b|\bfree\b|"
    r"\bincluded\b|\bopens?\b|\bclose[sd]?\b|\bwhere\b|\bwhen\b|\bfar\b|\buntil\b|\btill\b|\blate\b|\bearly\b|"
    r"\bearlier\b|\blater\b|\bwhat time\b|(?:n't|\bnot|\bnever) work(?:s|ing)?\b|"
    r"\bwochenende\b|\bwochentags?\b|\b(?:mon|diens|donners|frei|sams|sonn)tags?\b|\bmittwochs?\b|\bheute\b|\bmorgens?\b|"
    r"\babends?\b|\bnachts?\b|\bnachmittags?\b|\bkostet\b|\bkosten\b|\bpreis\b|\bteuer\b|\bgratis\b|\bkostenlos\b|"
    r"\binbegriffen\b|\binklusive\b|\boffen\b|\bgeoffnet\b|\boffnet\b|\bschliesst\b|\bgeschlossen\b|\bwo\b|\bwann\b|"
    r"\bweit\b|\bbis\b|\bspat\b|\bfruh\b|\bfruher\b|\bspater\b|\bwie ?viel uhr\b|"
    r"\bfunktioniert\b[^?]*\bnicht\b|\bgeht\b[^?]*\bnicht\b|\bnicht\b[^?]*\bfunktioniert\b|"
    r"\bweek\b|\bsemaine\b|\b(?:lun|mar|mercre|jeu|vendre|same)di\b|\bdimanche\b|\bdemain\b|\bsoir\b|\bmatin\b|\bnuit\b|"
    r"\bcoute\b|\bprix\b|\bcombien\b|\bcher\b|\bgratuit\b|\binclus\b|\bcompris\b|\bouverte?\b|\bferme\b|\bou\b|"
    r"\bquand\b|\bloin\b|\bjusqu\b|\btard\b|\btot\b|\bquelle heure\b|\bmarche pas\b|\bfonctionne pas\b|"
    r"\bsettimana\b|\b(?:lune|marte|mercole|giove|vener)di\b|\bsabato\b|\bdomenica\b|\boggi\b|\bdomani\b|\bstasera\b|"
    r"\bsera\b|\bmattina\b|\bnotte\b|\bcosta\b|\bprezzo\b|\bquanto\b|\bcaro\b|\bgratuito\b|\bincluso\b|\bcompreso\b|"
    r"\bapert[oa]\b|\bchius[oa]\b|\bchiude\b|\bapre\b|\bdov\b|\bdove\b|\bquando\b|\blontano\b|\bfino\b|\btardi\b|"
    r"\bpresto\b|\bche ora\b|\bnon funziona\b|\bnon va\b|"
    r"\bвыходн\w*|\bбудн\w*|\bпонедельник\w*|\bвторник\w*|\bсред[ауы]\b|\bчетверг\w*|\bпятниц\w*|\bсуббот\w*|"
    r"\bвоскресень\w*|\bсегодня\b|\bзавтра\b|\bвечером\b|\bутром\b|\bночью\b|\bстоит\b|\bстоят\b|\bцена\b|\bсколько\b|"
    r"\bдорого\b|\bбесплатн\w*|\bвключен\w*|\bоткрыт\w*|\bзакрыт\w*|\bзакрывается\b|\bоткрывается\b|\bгде\b|\bкогда\b|"
    r"\bдалеко\b|\bпоздно\b|\bрано\b|\bне работает\b|"
    r"\bвихідн\w*|\bпонеділ\w*|\bвівтор\w*|\bсеред[ауи]\b|\bчетвер\w*|\bятниц\w*|\bсубот\w*|\bнеділ\w*|\bсьогодні\b|"
    r"\bввечері\b|\bвранці\b|\bвночі\b|\bкоштує\b|\bкоштують\b|\bціна\b|\bскільки\b|\bбезкоштовн\w*|\bвідкрит\w*|"
    r"\bвідчинен\w*|\bзачинен\w*|\bзакрит\w*|\bзачиняється\b|\bвідкривається\b|\bде\b|\bколи\b|\bпізно\b|"
    r"\bо котр\w*|\bне працює\b")
# the hour of the day is a question of its own, never a follow-up
_FU_NEVER = re.compile(r"what time is it|what s the time|what's the time|wie spat ist es|wie ?viel uhr ist es|"
                       r"quelle heure est.il|il est quelle heure|che ore sono|che ora e\b|которыи час|"
                       r"сколько времени|сколько сеичас|котра година|скільки часу")
_FU_SMALL_WORDS = """
 and so but ok okay oh well then also what s is are was it its that this there does do did doesn t don isn won not no
 yes the a an at on in to for of from by with about how many long time hours hour now which floor please again
 exactly if or too still really per day each one here served located work works working never
 und also aber ach dann auch noch was wie viel viele lange ist sind war es das dies der die den dem ein eine er sie da
 dort zu am im an auf um von fur mit bei zum zur uhr zeit jetzt nicht kein keine ja nein bitte nochmal genau welche
 welcher welchem welchen stock etage wenn oder immer wirklich denn eigentlich dafur man pro tag hier serviert geht
 funktioniert
 et alors donc mais ah aussi puis quoi c est ca ce cela il elle ils y le la les l un une des du de d au aux en dans
 sur pour avec quelle quel heure heures aujourd hui maintenant ne pas n non oui si plait encore exactement etage qu
 que se trouve servi sert par jour ici end marche fonctionne
 e ed allora quindi ma anche poi cosa che ora ore adesso non per favore lo i gli le di da al alla nel nella su con
 quale piano se o ancora esattamente ci si trova servita servito viene fine qui funziona va
 а и но ну так тогда тоже еще что какой какая какое какие во в на по до с от за для это этот он она оно они там тут
 здесь сейчас часов часа час время не нет да пожалуйста точно этаж этаже если или находится подают ли же каком день
 работает
 і й та але тоді теж ще який яка яке які о об у з від це цей він вона воно вони зараз годин години година годині
 котрій ні будь ласка поверх поверсі якщо або знаходиться подають чи ж якому п працює
"""
_FU_SMALL: set = set()


def follow_up_shape(q: str) -> bool:
    """True for a message that is only a follow-up to the question before it: it asks for a day, a price, a place,
    an hour or says "it does not work", and every other word in it is a small word. Pure code, six languages."""
    if not _FU_SMALL:
        _FU_SMALL.update(re.findall(r"[^\W\d_]+", _fold(_FU_SMALL_WORDS)))
    f = _fold(q)
    if not _FU_ASKS.search(f) or _FU_NEVER.search(f) or _MEDICAL_RX.search(f):
        return False
    return all(t in _FU_SMALL or _FU_ASKS.fullmatch(t) for t in re.findall(r"[^\W\d_]+", f))


# a request about a service Hemy arranges (also to change or cancel it) goes to Apertus, never to the short "I don't
# know" of a question outside every topic
_SERVICE_RX = re.compile(r"wake|weck|reveil|svegli|taxi|towel|handtuch|handtucher|serviette|asciugam|pillow|kissen|"
                         r"oreiller|cuscin|\biron|bugel|repasser|\bferro\b|\btable\b|\btisch|\btavol|massage|"
                         r"cancel|annul|storn|\bstop|absag|book|buch|reserv|prenot|minibar|\bsafe\b|tresor|coffre|"
                         r"cassaforte|towels|blanket|decke|couverture|coperta|shampoo|toilet|\bwc\b|shower|dusche|"
                         r"douche|doccia|window|fenster|fenetre|finestr|room|zimmer|chambre|camera|stanza")


def fact_key(text: str) -> tuple[str | None, str]:
    """-> (answer key, topic) when the message is a clear fact question or a problem report that info.yaml answers
    word for word; (None, "") when it needs Apertus (several topics, a detail the fixed answer lacks, a request)."""
    f = re.sub(r"\s+", " ", _fold(text)).strip()
    if not f or len(f) > 200:
        return None, ""
    problem = bool(re.search(_PROBLEM, f))
    hits = []
    for key, rx, need_problem, topic in FACT_RULES:
        if not rx.search(f) and not (key in _CYR_RULES and _CYR_RULES[key].search(f)):
            continue
        if need_problem and not problem:
            continue
        hits.append((key, topic))
    if not hits:
        return None, ""
    for k in [k for k, _ in hits]:
        drop = _SUPERSEDES.get(k, ())
        hits = [h for h in hits if h[0] not in drop]
    if len(hits) != 1:
        return None, ""
    key, topic = hits[0]
    if key in ("breakfast", "restaurant", "room_service", "bar") and _DIET.search(f) and \
            not (key == "breakfast" and not _DIET_FOOD.search(f) and not _DIET_PETS.search(f)):
        return None, ""                     # the breakfast answer has the children's prices; diets and dogs it lacks
    if key in ("restaurant", "bar") and _PRICE.search(f):
        return None, ""
    words = re.findall(r"[\w']+", f)
    if key.endswith("_help") or key in ("lost_property", "emergency", "change_request"):
        return key, topic
    if key == "quiet" and re.search(r"noisy|\bloud\b|\blaut\b|larm|bruyant|bruit|rumor|neighbou?r|nachbar|voisin|vicin", f):
        return key, topic                                       # a noise complaint: the quiet hours and the number
    if len(words) <= 4 or re.search(_ASKQ, f):
        return key, topic
    return None, ""


def focus_part(q: str) -> str:
    """A long message tells a story first and asks at the end ("we arrived late from Hamburg, the children are tired,
    and I wanted to ask: is there a lift?"): its last sentence, when that sentence is a question or a request about
    the hotel on its own; else the whole message."""
    if len(q) <= 160:
        return q
    parts = [p.strip() for p in re.split(r"(?<=[.!?:;])\s+", q) if p.strip()]
    if len(parts) < 2:
        return q
    i = len(parts) - 1
    tail = parts[i]
    while i > 0 and len(re.findall(r"\w+", tail)) < 3:       # "... a wake-up call at 7? Thank you!"
        i -= 1
        tail = parts[i] + " " + tail
    if i == 0:
        return q
    ft = re.sub(r"\s+", " ", _fold(tail))
    if fact_key(tail)[0] or detect_actions(tail) or _SERVICE_RX.search(ft) or _MEDICAL_RX.search(ft) \
            or any(rx.search(ft) for _, rx, _, _ in FACT_RULES) \
            or any(rx.search(ft) for rx in _CYR_RULES.values()):
        return tail
    return q


_ROOM_FLOOR = {"en": "Room {r} is on floor {f}. ", "de": "Zimmer {r} ist im Stock {f}. ",
               "fr": "La chambre {r} est à l'étage {f}. ", "it": "La camera {r} è al piano {f}. ",
               "ru": "Номер {r} находится на этаже {f}. ", "uk": "Номер {r} розташований на поверсі {f}. "}


def room_floor(text: str, key: str, q: str, lang: str) -> str:
    """The building answer for "which floor is room 412?" or "how do I get to room 512?" says the floor first (the
    first digit of a three-digit room number is its floor)."""
    m = re.search(r"(?<![\d:.,])([1-9])\d\d(?![\d:.,]\d)", q or "")
    if key != "building" or not m or lang not in _ROOM_FLOOR:
        return text
    return _ROOM_FLOOR[lang].format(r=m.group(0), f=m.group(1)) + text


def fact_lang(key: str, lang: str, info: dict) -> str:
    """The language fact_answer writes key in: en, de, fr, it, and ru or uk where info.yaml has them; else en."""
    entry = (((info or {}).get("answers") or {}).get(key) or {})
    return lang if lang in FIXED_EXTRA and isinstance(entry.get(lang), str) else fixed_lang(lang)


def fact_answer(key: str, lang: str, info: dict, history: list | None = None) -> str | None:
    """The fixed answer for key in the fixed language; a help answer asked again after the same help answer gives
    the next step (help_more) instead of repeating itself."""
    ans = ((info or {}).get("answers") or {})
    entry = ans.get(key) or {}
    lg = fact_lang(key, lang, info)
    text = entry.get(lg) or entry.get("en")
    if not text:
        return None
    if key.endswith("_help") and history:
        last = history[-1].get("a", "")
        same = {P.clean_guest_text(v, HISTORY_CHARS) for v in entry.values() if isinstance(v, str)}
        if last and last in same:
            more = ans.get("help_more") or {}
            return more.get(lg) or more.get("en") or text
    return text


# ---- the checks every Apertus answer passes besides the old ones (R3, R7, R2)
_DOC_RX = re.compile(r"passport|reisepass|\bausweis|\bid\b|\bid-|identity|identite|identit|passeport|passaporto|"
                     r"documento|dokument|document|personalausweis|carta d'identita|carte d'identite", re.I)
_CONTRA_RX = re.compile(
    r"\bno (?:lift|lifts|elevator|elevators|stairs)\b|\bwithout (?:a )?(?:lift|elevator)\b|"
    r"\b(?:does not|doesn'?t) have (?:a |an |any )?(?:lift|elevator|stairs)|\bonly (?:the )?stairs\b|"
    r"\bkein(?:en)? (?:lift|aufzug|fahrstuhl)\b|\bkeine treppe|\bnur (?:die )?treppe|"
    r"\bpas d'ascenseur|\bsans ascenseur|\bseulement (?:par )?l'escalier|"
    r"\bnessun ascensore|\bsenza ascensore|non c'e (?:un |l')?ascensore|\bsolo (?:le )?scale", re.I)
_GUEST_RX = re.compile(r"guest (?:of|in) (?:room|that room|this room)|\bis (?:staying |sleeping )?in (?:room \d|that room|this room)|"
                       r"\bbelongs to\b|\bgehort (?:zu|dem|der)|\bappartient a\b|\bappartiene a\b|\bgast (?:in|von|aus) zimmer|\bclient de la chambre|"
                       r"\bospite della camera|\bguest named|\bis staying in|\bwohnt in zimmer|\bloge dans la chambre|"
                       r"\balloggia nella camera", re.I)


def _answers_text(info: dict) -> str:
    """Every fixed answer of info.yaml in every language (Hemy's own words, never a guest's)."""
    out = []
    for v in ((info or {}).get("answers") or {}).values():
        if isinstance(v, dict):
            out += [x for x in v.values() if isinstance(x, str)]
    return " ".join(out)


def name_echo(answer: str, question: str, known: str) -> bool:
    """True when the answer repeats a person's name from the question ("Is Nina Example staying here?"): two
    capitalised words in a row that the hotel's own texts do not contain. Hemy never confirms or repeats a name."""
    caps = list(re.finditer(r"[A-ZÄÖÜÀ-Þ][a-zäöüß-ÿ'-]+", str(question or "")))
    kn = _fold(known)
    fa = _fold(answer)
    for a, b in zip(caps, caps[1:]):
        if question[a.end():b.start()].strip():
            continue
        pair = _fold(a.group(0) + " " + b.group(0))
        if pair not in kn and pair in fa:
            return True
    return False


def _proper_nouns(text: str) -> set:
    """Capitalised words that do not start a sentence (names), folded."""
    out = set()
    for m in re.finditer(r"(?<![.!?:]\s)(?<!^)\b([A-ZÄÖÜÀ-Þ][\w'-]{2,})", str(text or "")):
        out.add(_fold(m.group(1)))
    return out


_HONORIFIC_RX = re.compile(r"\b(?:Mr|Mrs|Ms|Miss|Mister|Dr|Herr|Herrn|Frau|Monsieur|Madame|Mme|M\.|Signor|Signora|"
                           r"Sig\.|Sig\.ra|Gast|guest|client|cliente|ospite)\.?\s+([A-ZÄÖÜÀ-Þ][\w'-]{2,})")


def history_echo(answer: str, history: list, question: str, facts: str, lang: str = "en") -> bool:
    """True when the answer repeats a name that only the (untrusted) history holds: a word after Mr, Frau, Madame,
    Signora, guest ... in the history, or (not in German, where every noun is capitalised) any capitalised word in
    the middle of a sentence that neither the facts, Hemy's fixed answers nor the guest's question contain."""
    if not history:
        return False
    hist = " ".join(h.get("q", "") + " " + h.get("a", "") for h in history)
    known = _fold(facts) + " " + _fold(question)
    ans_f = _fold(answer)
    for m in _HONORIFIC_RX.finditer(hist):
        w = _fold(m.group(1))
        if w not in known and re.search(r"\b" + re.escape(w) + r"\b", ans_f):
            return True
    if lang == "de":
        return False
    hist_f = _fold(hist)
    for w in _proper_nouns(answer):
        if w in hist_f and w not in known:
            return True
    return False


def _script_ok(answer: str, lang: str, facts: str = "") -> bool:
    """For a language outside en/de/fr/it: the answer is written in that language's script (Cyrillic for ru/uk),
    or for a Latin language at least not in one of the four complete ones. Words of the facts (names such as
    Apertus-Guest, the password) do not count."""
    known = set(re.findall(r"\w+", _fold(facts)))
    s = _script_lang(" ".join(w for w in re.findall(r"\w+", str(answer or "")) if _fold(w) not in known))
    if lang in ("ru", "uk", "el", "ar", "he", "hi", "ja", "ko", "zh"):
        return s == lang or (lang in ("ru", "uk") and s in ("ru", "uk"))
    return s is None


# ================================================================== two ways back into the room (captain, 5 Dec)
# A locked-out guest who does not want the questions, asks for another way or asks why they are needed is told, in
# code and in their language, that there are exactly two ways: a few questions about the stay, or the manager.
# Decided by word lists only (no model call). "I don't know" or "I don't remember" is an answer, never such a remark.
_TWO_WAYS_RX = [re.compile(rx) for rx in (
    # en: unwilling
    r"\b(?:don'?t|do not|dont|won'?t|will not|wont|rather not|refuse to|not going to|never)\s+(?:want to |wanna |"
    r"like to |feel like |going to )?(?:answer|do|reply to|respond to)(?:ing)?\b(?! (?:know|remember))",
    r"\b(?:no|without|skip(?: the| these| all)?|stop(?: the| these| all)?|enough|too many|not (?:more|any more|"
    r"answering)|none of)(?: of)?(?: the| these| your| more| all)? questions\b",
    r"\bnot answering\b", r"\bnone of your business\b", r"\bno more question",
    r"\b(?:don'?t|do not|dont)\s+(?:want|need|like|have time for)\b.{0,20}\bquestions\b",
    r"\b(?:will|mochte|wott|mag)\b.{0,25}\bfragen\b.{0,15}\bnicht\b", r"\bquestions? (?:anyway|at all)\?",
    # en: another way, why
    r"\b(?:another|other|different|any other|some other|second|alternative) (?:way|option|possibility|solution|choice)",
    r"\bis there (?:not |no )?(?:a |an |any )?(?:another|other|alternative)\b ?(?:way|option|possibility|solution|"
    r"choice|\?|$)", r"\b(?:an |any |other )?alternatives? ?(?:\?|$)",
    r"\bwhy (?:do|are|must|should|would|did|does) (?:you|i|we)\b.{0,30}\b(?:ask|need|answer|question|know)",
    r"\bwhy (?:these|all these|the|so many|all the|those) questions\b", r"\bwhat (?:are|is) (?:these|the|this|those) "
    r"questions? for\b", r"\bwhy (?:all )?(?:this|that) (?:questioning|interrogation)\b",
    # de (and Swiss German)
    r"\b(?:will|mochte|mag|werde|wott|wotti|ma|mag)\b.{0,15}\b(?:keine|kei|keini|nicht|nid|nod)\b.{0,20}\b(?:fragen|"
    r"frage|antworten|beantworten|antworte|beantworte)\b",
    r"\bkeine (?:lust|zeit)\b.{0,25}\b(?:fragen|antworten|beantworten)\b", r"\bohne (?:die |diese |alle )?fragen\b",
    r"\b(?:keine|kei|keini) (?:fragen|frage|froge) (?:mehr|meh)?\b", r"\bgenug (?:der |mit den )?fragen\b",
    r"\b(?:anderen|andere|andere?) (?:weg|moglichkeit|losung|option|variante)\b", r"\b(?:en|e) andere weg\b",
    r"\b(?:warum|wieso|weshalb|wozu|worum)\b.{0,30}\b(?:fragen|frage|fragst|froge|froged|froget|fraget|wissen|"
    r"beantworten|antworten)\b",
    # fr
    r"\b(?:je ne veux pas|je veux pas|je ne souhaite pas|je refuse de|pas envie de|je ne vais pas|je prefere ne pas)\b"
    r".{0,15}\b(?:repondre|questions?)\b", r"\bsans (?:les |ces |vos )?questions\b",
    r"\bpas de questions\b", r"\bassez de questions\b",
    r"\b(?:une? )?(?:autre|autres) (?:solution|moyen|facon|possibilite|option|maniere)",
    r"\bpourquoi\b.{0,30}\b(?:questions?|demandez|posez|repondre|savoir)\b",
    # it
    r"\b(?:non voglio|non ho voglia di|preferisco non|mi rifiuto di|non intendo)\b.{0,15}\b(?:rispondere|domande)\b",
    r"\bsenza (?:le |queste |tutte queste )?domande\b", r"\bniente domande\b", r"\bbasta (?:con le )?domande\b",
    r"\b(?:un altro|un'altra|un altra|altra|altro|altre|altri) (?:modo|soluzione|possibilita|opzione|via|maniera)",
    r"\bperche\b.{0,30}\b(?:domande|chiede|chiedete|domanda|rispondere|sapere)\b",
    # ru, uk (folded: й -> и)
    r"\bне (?:хочу|буду|желаю|собираюсь)\b.{0,15}(?:отвечать|ответить|вопрос|відповідати|відповісти|питан|запитан)",
    r"\bбез (?:вопросов|питань|запитань)\b", r"\bхватит вопросов\b", r"\bдосить (?:питань|запитань)\b",
    r"\b(?:друг\w*|ин\w*|інш\w*) (?:способ\w*|вариант\w*|пут\w*|спос\w*|шлях\w*|варіант\w*)",
    r"\b(?:зачем|почему|навіщо|нащо|чому)\b.{0,30}(?:вопрос|спрашива|отвечать|питан|запитан|питаєте|відповідати)",
)]


def two_ways_remark(text: str) -> bool:
    """True when the words say: no questions, another way, or why the questions (en, de, gsw, fr, it, ru, uk)."""
    f = re.sub(r"\s+", " ", _fold(text))[:300]
    return any(rx.search(f) for rx in _TWO_WAYS_RX)


TWO_WAYS = {   # Ask: the lost-key offer, explained (the page shows two buttons: the questions, call the manager)
    "en": "The questions make sure that only the guest of the room gets a key. There are two ways back into your "
          "room: answer a few short questions about your stay, or the manager comes to you.",
    "de": "Die Fragen stellen sicher, dass nur der Gast des Zimmers einen Schlüssel bekommt. Es gibt zwei Wege zurück in "
          "Ihr Zimmer: Sie beantworten ein paar kurze Fragen zu Ihrem Aufenthalt, oder die Hotelleitung kommt zu Ihnen.",
    "fr": "Les questions garantissent que seul le client de la chambre reçoit une clé. Il y a deux façons de rentrer "
          "dans votre chambre\u00a0: répondre à quelques questions sur votre séjour, ou le responsable vient "
          "vous voir.",
    "it": "Le domande servono a garantire che solo l'ospite della camera riceva una chiave. Ci sono due modi per "
          "rientrare in camera: rispondere ad alcune brevi domande sul Suo soggiorno, oppure il responsabile "
          "viene da Lei.",
    "ru": "Вопросы нужны, чтобы ключ получил только гость этого номера. Есть два способа вернуться в номер: ответить на "
          "несколько коротких вопросов о вашем проживании или вызвать менеджера, который подойдёт к вам.",
    "uk": "Питання потрібні, щоб ключ отримав лише гість цього номера. Є два способи повернутися до номера: дати "
          "відповідь на кілька коротких запитань про ваше перебування або викликати менеджера, який підійде "
          "до вас.",
}
TWO_WAYS_LK = {   # during the questions (POST /api/lostkey/{sid}/say or /spoken): the same question stays open
    "en": "There are only two ways to confirm that the room is yours: these few questions about your stay, or the "
          "manager comes to you. You can answer the question on the screen, or call the manager.",
    "de": "Es gibt nur zwei Wege zu bestätigen, dass es Ihr Zimmer ist: diese paar Fragen zu Ihrem Aufenthalt, oder die "
          "Hotelleitung kommt zu Ihnen. Sie können die Frage auf dem Bildschirm beantworten oder die Hotelleitung "
          "rufen.",
    "fr": "Il n'y a que deux façons de confirmer que la chambre est bien la vôtre\u00a0: ces quelques questions sur "
          "votre séjour, ou le responsable vient vous voir. Vous pouvez répondre à la question à l'écran ou "
          "appeler le responsable.",
    "it": "Ci sono solo due modi per confermare che la camera è Sua: queste poche domande sul Suo soggiorno, oppure il "
          "responsabile viene da Lei. Può rispondere alla domanda sullo schermo o chiamare il responsabile.",
    "ru": "Есть только два способа подтвердить, что это ваш номер: эти несколько вопросов о вашем проживании или "
          "менеджер подойдёт к вам. Вы можете ответить на вопрос на экране или вызвать менеджера.",
    "uk": "Є лише два способи підтвердити, що це ваш номер: ці кілька запитань про ваше перебування або "
          "менеджер підійде до вас. Ви можете відповісти на запитання на екрані або викликати менеджера.",
}


def _offer_texts() -> list[str]:
    from .i18n import TEXT
    return [v for v in (TEXT.get("lostkey_tap") or {}).values()] + list(ASK_LINES["lostkey_tap"].values()) \
        + list(TWO_WAYS.values())


def two_ways_ask(text: str, history: list | None) -> bool:
    """Ask: the lost key together with such a remark, or such a remark right after Hemy's lost-key offer (or after
    the two-ways line itself). A plain "I lost my key" is not one (it starts the check as before)."""
    if not two_ways_remark(text):
        return False
    if lost_key_scope(text) or lost_key_words(text) == "lost":
        return True
    last = (history or [])[-1]["a"] if history else ""
    if not last:
        return False
    lf = _fold(last)[:80]
    return any(_fold(P.clean_guest_text(o, HISTORY_CHARS))[:80] == lf for o in _offer_texts())


_WAY_OUT_RX = re.compile(r"manager|reception|nachtleitung|hotelleitung|rezeption|responsable|reception|"
                         r"responsabile|менеджер|стойк\w* регистрации|рецепці|"
                         r"ресепшн")


def names_way_out(answer: str) -> bool:
    """True when an Ask answer sends the guest to the reception or the manager (the page then offers the
    "call the manager" button as well)."""
    return bool(_WAY_OUT_RX.search(_fold(answer or "")))


# ---- Dutch, and a Russian or Dutch screen (5 Dec, the 5th and 6th language). Before this a Dutch question read as
# German or English to the word evidence ("is", "het", "open"), and the screen's language counted only when it was one
# of the four. Dutch is answered in kind by the model, like Spanish or Polish; Ask's few fixed lines stay English for it.
_NL_WORDS = set("het een ik mijn kwijt sleutel sleutelkaart kamer kamerkaart ontbijt waar wanneer hoe graag alstublieft "
                "bedankt wachtwoord uitchecken inchecken kunt heeft heb niet geen naar vandaag goedemorgen goedemiddag "
                "goedenavond welke zijn uw jij wij uur zwembad parkeren verdieping handdoeken bestellen nodig weet ziens "
                "wil kunnen hebben deze mij ook nog maar omdat zonder tijdens rekening betalen eten hoeveel vertrek "
                "aankomst dichtbij "
                # 5 Dec 14:10 (the captain: "Wanneer sluten sie?" asked in Dutch was answered in English): opening and
                # closing, and more of the everyday words; "sluten" is how that question arrived
                "sluit sluiten sluten gesloten geopend opent open jullie waarom alsjeblieft vanavond vanmiddag laat "
                "kamersleutel dicht gaat bent hebt wilt zou moet mogen spreekt nederlands koffie thee hulp helpen vraag "
                "prijs fiets trein vliegveld luchthaven apotheek welterusten doei nee".split())
# Words no other language Hemy reads has: one of them is enough when nothing speaks for another language
# ("Ontbijt?", "Wanneer?"), as "Frühstück?" is enough for German.
_NL_SURE = set("wanneer waar hoe hoeveel welke waarom jullie alstublieft alsjeblieft bedankt graag ontbijt sleutel "
               "sleutelkaart kamer kamerkaart kamersleutel wachtwoord zwembad verdieping kwijt sluit sluiten gesloten "
               "geopend goedemorgen goedemiddag goedenavond vandaag vanavond uitchecken inchecken dichtbij nodig niet "
               "geen mijn heeft kunt uur".split())
_LOST_RX.extend(re.compile(rx) for rx in (
    r"\b(?:sleutel\w*|kamerkaart|kaart|kamerpas)\b.{0,30}\b(?:kwijt\w*|verloren|vergeten|gestolen|laten liggen|kapot|werkt niet|doet het niet)\b",
    r"\b(?:kwijt\w*|verloren|vergeten|gestolen)\b.{0,25}\b(?:sleutel\w*|kamerkaart|kamerpas)\b",
    r"\bkan\b.{0,20}\bkamer niet (?:in|binnen)\b", r"\bbuitengesloten\b"))
_NOT_RX.extend(re.compile(rx) for rx in (
    r"\b(?:sleutel\w*|kamerkaart|kaart)\b.{0,25}\b(?:gevonden|inleveren|teruggeven)\b",
    r"\b(?:gevonden|inleveren|teruggeven)\b.{0,25}\b(?:sleutel\w*|kamerkaart|kaart)\b"))
_message_lang_before_nl = message_lang


def message_lang(text: str, screen_lang: str | None = None, via: str | None = None,   # noqa: F811
                 heard_lang: str | None = None) -> str:
    """message_lang as above, then: Dutch by its own words, and "unsure and short means the screen's language" also
    when the screen is Russian or Dutch."""
    got = _message_lang_before_nl(text, screen_lang, via, heard_lang)
    if _script_lang(text, None):
        return got                                    # another script: decided there
    scr = str(screen_lang or "").strip().lower()[:2]
    heard = str(heard_lang or "").strip().lower()[:2] if via == "voice" else ""
    sc = max(lang_evidence(text).values())
    words = re.findall(r"[\w']+", _fold(text))
    nl = sum(1 for w in words if w in _NL_WORDS)
    if nl >= 2 and nl >= sc:
        return "nl"
    if nl >= 1 and sc <= 1 and nl >= sc and any(w in _NL_SURE for w in words):
        return "nl"                                   # one word that is Dutch and nothing else, and no other evidence
    if "nl" in (scr, heard) and nl >= 1 and nl >= sc:
        return "nl"
    if scr in ("ru", "nl") and got == "en" and sc < 2 and heard in ("", scr):
        return scr
    return got
