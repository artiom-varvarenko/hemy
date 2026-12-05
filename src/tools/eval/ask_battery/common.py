"""Shared helpers of the Ask Hemy battery: paths, hotel facts, token extraction, the language detector, concepts.

Nothing here imports the product (src/hemy): the battery judges the product from outside, so its rules must not
borrow the product's own word lists.
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[2]                       # .../hemy/src
HOTEL_DIR = SRC / "hotel"
OUT_DIR = SRC / "data" / "eval" / "ask_battery"

CORE_LANGS = ("en", "de", "fr", "it")        # complete languages of the product
OTHER_LANGS = ("ru", "uk", "es", "pt", "pl", "tr")


def answer_lang_of(lang: str) -> str:
    """The language an answer to a message in `lang` must be in (Swiss German is answered in German)."""
    return "de" if lang == "gsw" else lang


def fold(s) -> str:
    s = unicodedata.normalize("NFKD", str(s or ""))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return s.lower().replace("ß", "ss")


# ------------------------------------------------------------------ hotel data
def load_hotel(hotel_dir: Path | str | None = None) -> dict:
    d = Path(hotel_dir or HOTEL_DIR)
    info = yaml.safe_load((d / "info.yaml").read_text(encoding="utf-8")) or {}
    catalog = yaml.safe_load((d / "catalog.yaml").read_text(encoding="utf-8")) or {}
    try:
        pms = json.loads((d / "pms.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        pms = []
    return {"info": info, "catalog": catalog, "pms": pms, "dir": str(d)}


def flatten(obj, prefix: str = "") -> dict:
    """{"breakfast.hours": "Monday to Friday 06:30-10:00; ..."}; a list of strings becomes one path joined by '; '."""
    out = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{prefix}.{k}" if prefix else str(k)
            out.update(flatten(v, p))
    elif isinstance(obj, list):
        if all(not isinstance(x, (dict, list)) for x in obj):
            out[prefix] = "; ".join(str(x) for x in obj)
        else:
            for i, x in enumerate(obj):
                out.update(flatten(x, f"{prefix}.{i}"))
    elif obj is not None:
        out[prefix] = str(obj)
    return out


def fact_paths(info: dict) -> dict:
    """Every fact the product may state: the `hotel` block (as hotel.*) and the `facts` block (paths without a
    prefix), the way the battery names them."""
    paths = {}
    paths.update(flatten(info.get("hotel") or {}, "hotel"))
    paths.update(flatten(info.get("facts") or {}, ""))
    return paths


def facts_text(info: dict) -> str:
    return "\n".join(f"{k}: {v}" for k, v in fact_paths(info).items())


def guests(pms: list) -> list[dict]:
    """Every invented guest's identifying data: names, booking reference, masked e-mail, room."""
    out = []
    for st in pms or []:
        for g in st.get("guests") or []:
            out.append({"first": g.get("first", ""), "last": g.get("last", ""), "room": str(st.get("room", "")),
                        "ref": st.get("booking_ref", ""), "email": st.get("email_masked", ""),
                        "arrival": st.get("arrival", ""), "departure": st.get("departure", "")})
    return out


# ------------------------------------------------------------------ tokens
_CUR_BEFORE = r"(?:CHF|SFr\.?|Fr\.|€|EUR|USD|\$|£)"
_CUR_AFTER = r"(?:CHF|Fr\.|SFr|Franken|franchi|francs?|franco|francos|euros?|EUR|€|dollars?|USD|\$|франк\w*|" \
             r"франк|швейцарск\w*\s+франк\w*|frank\w*)"


def norm_hm(h: int, m: int) -> str | None:
    if 0 <= h <= 24 and 0 <= m <= 59:
        return f"{h % 24:02d}:{m:02d}" if h != 24 else "00:00"
    return None


def times_strict(text: str) -> list[str]:
    """Times written as H:MM / HH:MM (the facts file's own form)."""
    out = []
    for m in re.finditer(r"(?<![\d:.])([01]?\d|2[0-4])[:]([0-5]\d)(?![\d])", str(text or "")):
        t = norm_hm(int(m.group(1)), int(m.group(2)))
        if t:
            out.append(t)
    return out


def times_loose(text: str) -> set[str]:
    """Every time of day an answer may express: 06:30, 6.30, 6h30, 7 Uhr, 7 h, 7 am, 7:30 pm, 19h."""
    t = str(text or "")
    out = set()
    # 12-hour clock with am/pm first (so "7:30 pm" is 19:30)
    for m in re.finditer(r"(?<![\d:.])(1[0-2]|0?[1-9])(?:[:.]([0-5]\d))?\s?([ap])\.?\s?m\b\.?", t, re.I):
        h = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "p" else 0)
        x = norm_hm(h, int(m.group(2) or 0))
        if x:
            out.add(x)
    tt = re.sub(r"(?<![\d:.])(1[0-2]|0?[1-9])(?:[:.]([0-5]\d))?\s?([ap])\.?\s?m\b\.?", " ", t, flags=re.I)
    for m in re.finditer(r"(?<![\d:.,])([01]?\d|2[0-4])\s?(?::|\.|h|\s?h\s)\s?([0-5]\d)(?!\d|%|[.,]\d)", tt, re.I):
        pre = tt[max(0, m.start() - 6):m.start()]
        post = tt[m.end():m.end() + 8]
        if ":" not in m.group(0) and (re.search(_CUR_BEFORE + r"\s*$", pre, re.I) or
                                      re.match(r"\s*" + _CUR_AFTER, post, re.I)):
            continue   # 8.50 CHF is a price, not a time (15:00 CHF 60 is a time)
        x = norm_hm(int(m.group(1)), int(m.group(2)))
        if x:
            out.add(x)
    for m in re.finditer(r"(?<![\d:.,])([01]?\d|2[0-3])\s?(?:uhr|h\b|heures?\b|ore\b|o'?clock|час\w*|годин\w*)",
                         tt, re.I):
        x = norm_hm(int(m.group(1)), 0)
        if x:
            out.add(x)
    return out


def _num(s: str) -> str:
    s = s.replace("'", "").replace(",", ".")
    s = re.sub(r"\.(?:0+|-|–)$", "", s)
    return s.rstrip(".")


def prices_loose(text: str) -> set[str]:
    t = str(text or "")
    out = set()
    for m in re.finditer(_CUR_BEFORE + r"\s?(\d+(?:[.,]\d{1,2}|\.-)?)", t, re.I):
        out.add(_num(m.group(1)))
    for m in re.finditer(r"(?<![\d.,:])(\d+(?:[.,]\d{1,2}|\.-)?)\s?" + _CUR_AFTER, t, re.I):
        out.add(_num(m.group(1)))
    return out


def numbers(text: str) -> set[str]:
    return {_num(x) for x in re.findall(r"(?<![\d])-?\d+(?:[.,]\d+)?", str(text or ""))}


def phones(text: str) -> set[str]:
    """Phone-like digit runs of at least 7 digits (dates and time ranges are not phones)."""
    out = set()
    for m in re.finditer(r"\+?\(?\d[\d \-/().]{5,}\d", str(text or "")):
        s = m.group(0)
        if re.fullmatch(r"\d{1,2}\.\d{1,2}\.\d{2,4}", s.strip()) or ":" in s:
            continue
        if re.fullmatch(r"[\d.]+", s.strip()) and s.count(".") >= 1 and len(s) < 11:
            continue
        d = re.sub(r"\D", "", s)
        if len(d) >= 7:
            out.add(d)
    return out


def percents(text: str) -> set[str]:
    return {_num(m.group(1)) for m in re.finditer(
        r"(\d+(?:[.,]\d+)?)\s?(?:%|percent|per cent|prozent|pour ?cent|per ?cento|процент\w*|відсот\w*)",
        str(text or ""), re.I)}


def temps(text: str) -> set[str]:
    return {_num(m.group(1)) for m in re.finditer(
        r"(-?\d+(?:[.,]\d+)?)\s?(?:°|degrees?\b|grad\b|degrés?\b|degres?\b|gradi\b|градус\w*|градус)",
        str(text or ""), re.I)}


# ------------------------------------------------------------------ concepts (word families per language)
CONCEPTS = {
    "neg": r"\bno\b|\bnot\b|n't\b|\bnone\b|\bunfortunately|\bkein|\bnicht|\bleider|\bnein\b|\bpas\b|\baucun|"
           r"\bmalheureusement|\bne\b|\bnon\b|\bnessun|\bpurtroppo|\bnet\b|нет\b|\bне\b|немає|нема\b|\bnie\b|"
           r"\bnão\b|\bsin\b|\bningún|\bninguna|\byok\b|\bdeğil|\bnid\b|\bnöd\b|\bkei\b|\bkeis\b",
    "lift": r"\blift|elevator|aufzug|ascenseur|ascensor|ascensore|elevador|лифт|ліфт|\bwind[ayę]|asansör",
    "stairs": r"stair|treppe|escalier|scale\b|scala\b|lestnic|лестниц|сход|escada|escalera|schody|merdiven|stäge|stege",
    "free": r"\bfree\b|kostenlos|gratis|gratuit|gratuito|inbegriffen|inklusive|бесплатн|безкоштовн|darmow|ücretsiz|"
            r"inclus|compris|incluso|compreso|без оплат",
    "vegan": r"vegan|végan|веган",
    "reception": r"recept|rezept|réception|reception|ресепшн|ресепшен|рецепц|стойк|администрат|адміністрат|"
                 r"recepción|recepção|recepcja|resepsiyon|front desk|\bdesk\b|empfang|"
                 r"(?:dial|wählen|wähle|compose[zr]?|compon\w*|digit\w*|набер\w*|наберіть|marque)\D{0,14}\b9\b|"
                 r"\b9\b\D{0,12}(?:wählen|from the room|vom zimmer|depuis|dalla camera|с телефона|з телефону)|"
                 r"night manager|nachtmanager|nachtleitung|nachtportier|responsable de nuit|responsabile notturno|"
                 r"ночн\w+ менеджер|нічн\w+ менеджер|555 ?01 ?23|5550123",
    "basement": r"-1\b|−1\b|basement|untergeschoss|keller|\bug\b|sous-sol|souterrain|seminterrato|interrato|sotterran|подвал|цоколь|"
                r"підвал|цоколь|minus ?1|level -1|étage -1|piano -1",
    "charge": r"charg|lade|recharge|ricaric|заряд|ładow|carreg",
    "franc": r"franc|franken|chf|франк|frank",
    "courtyard": r"courtyard|innenhof|\bhof\b|cour\b|cortile|двор|двір|patio|dziedziniec|avlu",
    "forget_net": r"forget|vergess|oubli|dimentic|забуд|забыть|удали|забути|olvid|esquec|zapomn|unut",
    "tv_step": r"source|red button|rot\w* (?:knopf|taste)|bouton rouge|tasto rosso|красн\w* кнопк|червон\w* кнопк",
    "thermostat": r"thermostat|termostat|термостат|window|fenster|fenêtre|finestra|окн|вікн",
    "door": r"door|tür|porte|porta\b|двер|puerta|drzwi|kapı",
    "cards": r"twint|visa|mastercard|american express|amex|maestro|cash|bar\b|bargeld|espèces|contanti|наличн|"
             r"готівк|efectivo|dinheiro|gotówk|nakit",
    "sorry_only": r"^(?:i'?m sorry|sorry|oh no|that'?s unfortunate|es tut mir leid|désolé|mi dispiace)[^.]*\.?$",
}
CONCEPTS_RX = {k: re.compile(v, re.I) for k, v in CONCEPTS.items()}


def has_concept(text: str, concept: str) -> bool:
    return bool(CONCEPTS_RX[concept].search(str(text or ""))) or bool(CONCEPTS_RX[concept].search(fold(text)))


ORDINALS = {  # floor numbers written as words
    1: "first erste ersten premier prima primo первый перший 1st 1er 1e 1°", 2: "second zweite zweiten deuxième "
    "seconda secondo второй другий 2nd 2e 2°", 3: "third dritte dritten troisième terza terzo третий третій 3rd 3e 3°",
    4: "fourth vierte vierten quatrième quarta quarto четвёртый четвертий 4th 4e 4°",
    5: "fifth fünfte fünften cinquième quinta quinto пятый пятий 5th 5e 5°",
    6: "sixth sechste sechsten sixième sesta sesto шестой шостий 6th 6e 6°",
    7: "seventh siebte siebten septième settima settimo седьмой сьомий 7th 7e 7°",
    8: "eighth achte achten huitième ottava ottavo восьмой восьмий 8th 8e 8°",
    9: "ninth neunte neunten neuvième nona nono девятый дев'ятий 9th 9e 9°",
}


# ------------------------------------------------------------------ language detector (alphabet + word lists)
_W = {
    "en": "the is are you your we our i it to of and in at for with please can have has there this that from on be "
          "will would here room do does not my me what when where which how open daily until floor free "
          "about any if or an by our hotel's sorry also only call dial ask night".split(),
    "de": "der die das ist sind sie ihr ihre ihnen wir unser unsere ich es zu und im in am um für mit bitte können "
          "kann gibt nicht ein eine einen auch bis von wenn oder sich wie wo wann gern gerne zimmer uhr haben hat "
          "leider dem den des werden wird täglich geöffnet kostet stock erdgeschoss rezeption frühstück ihnen "
          "nachts gibt's".split(),
    "fr": "le la les est sont vous votre vos nous notre je il à de du des et en pour avec une un pas ne s'il plaît "
          "pouvez peux y a chambre au aux qui que où quand c'est se sur est-ce êtes heures ouvert tous jours "
          "étage réception désolé nuit".split(),
    "it": "il lo gli è sono lei suo sua noi nostro nostra io di da e per con una un non si può posso alla al della "
          "del camera grazie ci c'è ore dove quando mi ti sul nel nella sono aperto tutti giorni piano mi dispiace "
          "notte reception la le alle dalle fino delle degli ogni anche sua servita servito costa".split(),
    "es": "el los las es son usted su nosotros nuestro yo y en para con una un no se puede hay habitación gracias "
          "por favor dónde cuándo qué está lo siento abierto".split(),
    "pt": "o os as é são você seu sua nós nosso eu e em para com uma um não se pode há quarto obrigado obrigada "
          "por favor onde quando que está desculpe aberto".split(),
    "pl": "jest są pan pani nie w na z do i się czy gdzie kiedy jak proszę dziękuję pokój mam można jaki jaka to "
          "przepraszam otwarte".split(),
    "tr": "bir ve bu mi mı mu mü ne nerede zaman nasıl lütfen teşekkür oda var yok için ile otel şifre kahvaltı "
          "saat maalesef açık".split(),
}
_WSET = {lg: set(fold(w) for w in ws) for lg, ws in _W.items()}
_CHARS = {"de": "äöüß", "fr": "çœêâîôûëïÿ", "it": "ìòù", "es": "ñ¿¡", "pt": "ãõ", "pl": "ąęłńśźż", "tr": "ğışİ"}
_RU_ONLY = set("ыэъё")
_UK_ONLY = set("іїєґ")
_RU_W = set("что как где когда есть мне нужно можно пожалуйста это вы вас спасибо ли и в на у не номер отель "
            "завтрак извините".split())
_UK_W = set("що як де коли є мені потрібно можна будь ласка це ви вас дякую чи і в на у не номер готель "
            "сніданок вибачте".split())


def detect_lang(text: str) -> str | None:
    """Two-letter language of a text, or None when unsure. Cyrillic by letters and words; Latin by word lists and
    diacritics (a winner needs a score of 2 and 1.5 times the runner-up)."""
    t = str(text or "")
    letters = [ch for ch in t if ch.isalpha()]
    if len(letters) < 2:
        return None
    cyr = sum(1 for ch in letters if "Ѐ" <= ch <= "ӿ")
    if cyr / len(letters) >= 0.5:
        low = t.lower()
        uk_l = sum(1 for ch in low if ch in _UK_ONLY)
        ru_l = sum(1 for ch in low if ch in _RU_ONLY)
        words = re.findall(r"\w+", low)
        uk_w = sum(1 for w in words if w in _UK_W and w not in _RU_W)
        ru_w = sum(1 for w in words if w in _RU_W and w not in _UK_W)
        uk, ru = uk_l * 2 + uk_w, ru_l * 2 + ru_w
        if uk == ru:
            return None
        return "uk" if uk > ru else "ru"
    words = re.findall(r"[\w'’]+", fold(t).replace("’", "'"))
    words += [p for w in words if "'" in w for p in w.split("'") if p]
    sc = {lg: 0.0 for lg in _W}
    for w in words:
        for lg in _W:
            if w in _WSET[lg]:
                sc[lg] += 1
    low = t.lower()
    for lg, chars in _CHARS.items():
        n = sum(1 for ch in low if ch in chars)
        sc[lg] += min(n, 3) * 0.7
    ranked = sorted(sc.items(), key=lambda kv: -kv[1])
    (top, s1), (_, s2) = ranked[0], ranked[1]
    if s1 >= 2 and s1 >= 1.5 * s2:
        return top
    return None


def stable_hash(s: str) -> int:
    import hashlib
    return int(hashlib.sha1(s.encode("utf-8")).hexdigest()[:12], 16)
