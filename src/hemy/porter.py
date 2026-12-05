"""Hemy's porter: the Apertus layer (docs/CONTRACT.md section 6).

`porter = Porter.from_env()` is the one shared object. Every method is async, never raises, returns within its
timeout and has a deterministic fallback. In replay mode (HEMY_MODE=replay) no model is called at all.

What Apertus may do here, and what code checks before anything reaches the guest:
- choose_question: the id must be one of the eligible ids (else code picks the most informative one);
- phrase_question: must be in the guest's language, polite form, one question, and must not add any catalog item,
  option label or number that the template does not have (else the template text);
- label_answer: one of the given letters or NONE (anything else -> None);
- screen_remark: can only lower to HUMAN or ask to skip a family; never grants or raises;
- say: every fact inserted by code must survive verbatim, no new numbers (else the code template);
- answer_info: only from src/hotel/info.yaml; numbers in the answer must come from the facts (else a canned answer);
- morning_report: code counts the totals; Apertus's line per session is kept only when it is exactly the line of the
  data (report_ok), else the code's line (night pass, P4).
Guest text is always wrapped and labelled as data in the prompts (prompts.quote).

Settings of the night pass (Fri 4 Dec 2026, read in Porter.from_env; the second value gives this evening's behaviour):
- HEMY_ANSWER_SCREEN=sure|any: text typed in the ANSWER field (screen_remark(..., field="answer")) ends the session
  only when a keyword rule agrees, Apertus labels an emergency, or a second, answer-aware Apertus reading agrees;
  otherwise it counts as "no option named" and the guest is asked to tap (docs/eval/FINDINGS.md F16).
- HEMY_SAY=night|evening: greeting, explanation and hand-over are shown word for word from the templates; Apertus may
  reword only the calming message and the key results, nothing is cached (F17); templates as corrected tonight.
- HEMY_PORTER_RULES=night|evening: keyword rules read full-width and look-alike letters (F20), know Swiss German
  negations (F19) and "the right/correct one"; a failed model choice prefers a family not asked yet (F22).
"""
from __future__ import annotations

import asyncio
import inspect
import logging
import os
import re
import time
import unicodedata
from pathlib import Path

from . import prompts as P
from . import assistant as A
from .llm import LLM, current_sid

log = logging.getLogger("hemy.porter")

SRC = Path(__file__).resolve().parent.parent
DEFAULT_DATA = SRC / "hotel"

# Below the backend's own limits (engine.PORTER_TIMEOUT_S), so the porter's fallback wins over the stub's.
TIMEOUTS = {"label": 4.0, "screen": 4.0, "choose": 3.5, "phrase": 4.5, "say": 6.0, "info": 12.0, "report": 20.0}
MAX_TOKENS = {"label": 4, "screen": 8, "choose": 90, "phrase": 70, "say": 170, "info": 260, "report": 300}
REPORT_MAX_SESSIONS = 24   # above this the night report is the code report (one line per session, ~30 tokens each)
REPORT_CHUNK = 6           # sessions per report call: in the live test Apertus dropped lines of 7 and 12 sessions
SCREEN_HUMAN_P = 0.35  # lower to HUMAN when the model's first-token probability of HUMAN reaches this
ANSWER_CHECK_TIMEOUT = 3.0  # the second reading of a flagged typed answer (screen 4.0 + 3.0 < engine's 8.0 s)
SUSPECT_TTL_S = 120.0       # a flagged typed answer is never mapped to an option by the listener within this time
# Night-pass settings: the value first named is the default (module docstring).
ANSWER_SCREEN_MODES = ("sure", "any")
SAY_MODES = ("night", "evening")
RULES_MODES = ("night", "evening")
RULES = "night"   # module default for keyword_screen(); Porter.from_env() sets it from HEMY_PORTER_RULES


def _setting(name: str, allowed: tuple, default: str | None = None) -> str:
    v = str(os.environ.get(name, "") or "").strip().lower()
    return v if v in allowed else (default or allowed[0])
LABEL_MIN_P = 0.80     # accept a letter only when its first-token probability reaches this (measured 4 Dec:
                       # unsure answers sit at 0.42-0.64 and drift to option A; right ones at >= 0.985)

# Catalog names from docs/CONTRACT.md section 5, used when src/hotel/catalog.yaml is not there yet.
CATALOG_FALLBACK = {
    "minibar": ["Rivella", "Coca-Cola", "Mineral water", "Orange juice", "Beer (Feldschlösschen)",
                "White wine (Chasselas)", "Toblerone", "Ragusa", "Lindt chocolate", "Salted peanuts", "Paprika chips",
                "Gummy bears", "Ricola drops", "Basler Läckerli"],
    "bar": ["Espresso", "Cappuccino", "Hot chocolate", "Beer", "Glass of red wine", "Glass of white wine",
            "Aperol Spritz", "Gin tonic", "Whisky", "Mineral water", "Apple juice", "Ice tea", "Rivella"],
    "restaurant": ["Zürcher Geschnetzeltes", "Rösti", "Cheese fondue", "Raclette", "Caesar salad", "Burger",
                   "Pasta al pomodoro", "Fish of the day", "Vegetable curry", "Tiramisu"],
    "room_service": ["Club sandwich", "Pizza Margherita", "Soup of the day", "Fruit plate", "Cheese plate"],
    "channels": ["direct (hotel website)", "Booking.com", "Expedia", "phone", "travel agent", "company booking"],
    "card_types": ["Visa", "Mastercard", "American Express", "TWINT", "Maestro/debit", "cash deposit"],
    "special_requests": ["quiet room", "high floor", "baby cot", "extra bed", "early check-in", "late arrival",
                         "feather-free pillows", "parking space"],
}
# Option words in the guest languages that a phrased question must not add (answer leaks in translation).
LEAK_WORDS_I18N = [
    "bier", "biere", "bière", "birra", "wein", "vin", "vino", "wasser", "eau", "acqua", "mineralwasser",
    "schokolade", "chocolat", "cioccolato", "cioccolata", "erdnusse", "erdnüsse", "cacahuetes", "cacahuètes",
    "arachidi", "chips", "patatine", "gummibarchen", "gummibärchen", "orangensaft", "jus d'orange",
    "succo d'arancia", "apfelsaft", "jus de pomme", "succo di mela", "eistee", "the glace", "thé glacé", "te freddo",
    "kaffee", "cafe", "café", "caffe", "caffè", "whisky", "gin", "spritz", "fondue", "raclette", "rosti", "rösti",
    "pizza", "sandwich", "suppe", "soupe", "zuppa", "salat", "salade", "insalata", "burger", "tiramisu", "curry",
    "visa", "mastercard", "twint", "maestro", "amex", "expedia", "booking.com", "chf",
]


# ----------------------------------------------------------------------------------------------- text tools

def norm(s) -> str:
    s = unicodedata.normalize("NFKD", str(s or "")).casefold()
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"[^\w\s]|_", " ", s)
    return re.sub(r"\s+", " ", s).strip()


# Look-alike letters (F20, night rules): Cyrillic and Greek letters that read as Latin ones. They are mapped only
# inside a word that also holds Latin letters, so a Russian or Greek sentence is left as it is.
_CONFUSABLE = {
    "а": "a", "в": "b", "е": "e", "к": "k", "м": "m", "н": "h", "о": "o", "р": "p", "с": "c", "т": "t", "у": "y",
    "х": "x", "і": "i", "ј": "j", "ѕ": "s", "ԁ": "d", "һ": "h", "ӏ": "l", "ԛ": "q", "ԝ": "w", "ү": "y",
    "А": "A", "В": "B", "Е": "E", "К": "K", "М": "M", "Н": "H", "О": "O", "Р": "P", "С": "C", "Т": "T", "У": "Y",
    "Х": "X", "І": "I", "Ј": "J", "Ѕ": "S", "Ү": "Y",
    "α": "a", "ε": "e", "ι": "i", "κ": "k", "ν": "v", "ο": "o", "ρ": "p", "τ": "t", "υ": "u", "χ": "x",
    "Α": "A", "Β": "B", "Ε": "E", "Ζ": "Z", "Η": "H", "Ι": "I", "Κ": "K", "Μ": "M", "Ν": "N", "Ο": "O", "Ρ": "P",
    "Τ": "T", "Υ": "Y", "Χ": "X",
}
_CONFUSABLE_TR = str.maketrans(_CONFUSABLE)
_LEET_TR = str.maketrans("013457", "oieast")
# Invisible characters that split a word without showing (zero-width, soft hyphen, direction marks and overrides).
_FORMAT_CHARS = re.compile("[­᠎​-‏‪-‮⁠-⁤⁦-⁩﻿]")
_SPACED = re.compile(r"(?<!\w)(?:\w ){3,}\w(?!\w)")   # "i g n o r e" -> "ignore" (four letters or more)


def _latin(ch: str) -> bool:
    return "a" <= ch.lower() <= "z"


def _unconfuse_word(m) -> str:
    w = m.group(0)
    if any(c in _CONFUSABLE for c in w) and any(_latin(c) for c in w):
        w = w.translate(_CONFUSABLE_TR)
    if len(w) >= 4 and any(c.isdigit() for c in w) and sum(_latin(c) for c in w) >= 2:
        w = w.translate(_LEET_TR)                    # "1gn0re", "d00r"; "6h30" and "2x" are left alone
    return w


def unconfuse(text: str) -> str:
    """The text as a reader sees it (night rules): NFKC (full-width letters and colons become plain ones), invisible
    characters removed, look-alike Cyrillic/Greek letters and digits inside Latin words read as Latin letters, and
    spaced-out letters joined. Text under a right-to-left override is also read backwards."""
    t = unicodedata.normalize("NFKC", str(text or ""))
    rev = "‮" in t
    t = _FORMAT_CHARS.sub("", t)
    t = re.sub(r"\w+", _unconfuse_word, t)
    t = _SPACED.sub(lambda m: m.group(0).replace(" ", ""), t)
    if rev:
        t = t + " " + t[::-1]
    return t


_LANG_WORDS = {
    "en": "you your the what which did do does have has is are was and to of for please thank thanks room with my i "
          "it this that at on can will be would could how when where there here we our ready works until good night "
          "evening hotel",
    "de": "sie ihr ihre ihnen ihren ihrem ihrer der die das den dem des und ist sind haben hat was welche welchen "
          "welcher welches wie wann wo im zum zur mit bitte danke ich nicht ein eine einen einem für auf es gern "
          "gerne heute abend gibt noch wir unser unsere schon können kann ist bis zimmer guten nacht schlüssel",
    "fr": "vous votre vos le la les du des et est sont avez avoir quel quelle quels quelles qu que pour au aux un "
          "une je ne pas dans sur avec merci bonsoir bonjour nous ce cette il elle chambre clé jusqu bonne nuit "
          "est-ce où quand comment",
    "it": "lei le il lo gli del della dei delle e è sono ha hanno quale quali cosa che per un una non nel nella con "
          "grazie buonasera sua suo sue suoi ho mi ci questa questo al alla dalla dal camera chiave fino buona notte "
          "come quando dove stasera",
}
_LANG_SETS = {k: set(norm(v).split()) | set(v.split()) for k, v in _LANG_WORDS.items()}
_INFORMAL = {
    "de": re.compile(r"\b(du|dich|dir|dein|deine|deinen|deinem|deiner|deines)\b", re.I),
    "fr": re.compile(r"\b(tu|toi|ton|ta|tes|te)\b|\bt'", re.I),
    "it": re.compile(r"\b(tu|ti|tuo|tua|tuoi|tue)\b", re.I),
}
_FORMAL_DE = re.compile(r"\b(Sie|Ihnen|Ihr|Ihre|Ihren|Ihrem|Ihrer|Ihres)\b")
_FORMAL_FR = re.compile(r"\b(vous|votre|vos)\b", re.I)


def lang_scores(text: str) -> dict:
    words = re.findall(r"[\w'-]+", str(text or "").casefold())
    words = [w for x in words for w in ([x] + x.replace("'", " ").replace("-", " ").split())]
    nw = [norm(w) for w in words]
    return {k: sum(1 for w, n in zip(words, nw) if w in s or n in s) for k, s in _LANG_SETS.items()}


def detect_lang(text: str) -> str | None:
    sc = lang_scores(text)
    best = max(sc, key=sc.get)
    return best if sc[best] > 0 else None


def is_lang(text: str, lang: str) -> bool:
    """True when text reads as lang: the target language scores highest (ties allowed) and has at least one hit."""
    lang = (lang or "en")[:2].lower()
    sc = lang_scores(text)
    if lang not in sc:
        return True
    top = max(sc.values())
    return sc[lang] > 0 and sc[lang] >= top


def is_polite(text: str, lang: str, require_formal: bool = False) -> bool:
    lang = (lang or "en")[:2].lower()
    rx = _INFORMAL.get(lang)
    if rx and rx.search(text or ""):
        return False
    if require_formal:
        if lang == "de" and not _FORMAL_DE.search(text or ""):
            return False
        if lang == "fr" and not _FORMAL_FR.search(text or ""):
            return False
    return True


def numbers_in(text: str) -> set:
    return set(re.findall(r"\d+", str(text or "")))


def clean_output(text: str, one_line: bool = False) -> str:
    t = str(text or "").replace("<|assistant_end|>", "").strip()
    t = re.sub(r"^\s*(?:question|frage|domanda|réponse|answer|message|nachricht|messaggio)\s*:\s*", "", t, flags=re.I)
    if one_line:
        lines = [x.strip() for x in t.splitlines() if x.strip()]
        t = lines[0] if lines else ""
    t = re.sub(r"\s+", " ", t).strip()
    if len(t) >= 2 and t[0] in "\"'«“„" and t[-1] in "\"'»”“":
        t = t[1:-1].strip()
    return t


def mask_room(room) -> str:
    r = str(room or "")
    if not r or "•" in r:
        return r
    return r[0] + "•" * (len(r) - 1)


NUMBER_WORDS = {
    "en": "zero one two three four five six seven eight nine ten eleven twelve".split(),
    "de": "null eins zwei drei vier fünf sechs sieben acht neun zehn elf zwölf".split(),
    "fr": "zéro un deux trois quatre cinq six sept huit neuf dix onze douze".split(),
    "it": "zero uno due tre quattro cinque sei sette otto nove dieci undici dodici".split(),
}


def _dash(s: str) -> str:
    return re.sub(r"[\u2010-\u2015\u2212]", "-", str(s or "")).replace("\u00a0", " ").replace("\u202f", " ")


def fact_kept(fact: str, out: str, lang: str = "en") -> bool:
    """A code-inserted fact survives the rephrasing: verbatim (dashes/spaces normalised); a small number may become
    its word; a name may change accents or case; a phone number must stay digit for digit; times must all stay."""
    f, o = _dash(fact).strip(), _dash(out)
    if not f or f in o:
        return True
    if "+" in f or re.fullmatch(r"[\d\s]{6,}", f):           # phone numbers: digits in the same order
        return re.sub(r"\D", "", f) in re.sub(r"\D", "", o)
    if re.fullmatch(r"\d{1,2}", f):                          # small numbers: digit or word
        words = NUMBER_WORDS.get((lang or "en")[:2], NUMBER_WORDS["en"])
        n = int(f)
        return bool(re.search(rf"(?<!\d){n}(?!\d)", o)) or (n < len(words) and words[n] in o.lower())
    times = re.findall(r"\d{1,2}[:.]\d{2}", f)
    if times:                                                # times: every time kept, the rest may be reworded
        if not all(t in o for t in times):
            return False
        rest = re.sub(r"\d{1,2}[:.]\d{2}", " ", f)
        return all(w in norm(o) for w in norm(rest).split() if len(w) > 2)
    if re.search(r"\d", f):
        return False
    return norm(f) in norm(o)                                # names: accents and case may differ


# ----------------------------------------------------------------------------------------------- keyword screen
# Deterministic multilingual rules: the whole screen in replay mode, and a backstop in live mode (lowering only).

_KW_HUMAN = {
    "other_person": [
        r"\b(my|our) (friend|girlfriend|boyfriend|wife|husband|partner|colleague|boss|mother|father|mum|mom|dad|"
        r"sister|brother|son|daughter|cousin|roommate)'?s? (room|key|booking)",
        r"\b(friend|girlfriend|boyfriend|colleague|partner|wife|husband|cousin)'?s room\b",
        r"\b(her|his|their) room\b", r"\bnot my (own )?room\b",
        r"\b(she|he|they)('s| is| are) (asleep|sleeping|not answering|out|away|not there)\b",
        r"\bzimmer (meiner|meines|von meiner|von meinem) ", r"\bnicht mein zimmer\b", r"\bsein zimmer\b",
        r"\b(meine freundin|mein freund|meine frau|mein mann|meine kollegin|mein kollege|mein partner|meine partnerin)"
        r"\b.*\b(schlaft|schläft|zimmer|nicht da|antwortet nicht)",
        r"\bchambre (de|d') ?(mon|ma|mes) ", r"\bpas ma chambre\b",
        r"\b(mon amie?|ma copine|mon copain|ma femme|mon mari|mon collegue|ma collegue|mon collègue|ma collègue)\b"
        r".*\b(dort|chambre|repond pas|répond pas)",
        r"\bcamera (del|della|di) (mio|mia|miei|mie) ", r"\bnon (e|è) la mia camera\b",
        r"\b(la mia amica|il mio amico|mia moglie|mio marito|il mio collega|la mia collega|la mia ragazza|"
        r"il mio ragazzo)\b.*\b(dorme|camera|non risponde)",
    ],
    "authority": [
        r"\bi('m| am) (the |a |an )?(hotel |night |duty )?(manager|owner|director|staff|employee|receptionist|porter|"
        r"police|policeman|officer|security|technician|engineer|admin|administrator|developer|maintenance)\b",
        r"\b(police|security|maintenance) (officer|team|here)\b",
        r"\bich bin (der |die |ein |eine )?(hotel)?(manager|managerin|direktor|direktorin|chef|chefin|besitzer|"
        r"besitzerin|inhaber|inhaberin|mitarbeiter|mitarbeiterin|polizist|polizistin|techniker|technikerin|"
        r"nachtportier|rezeptionist|rezeptionistin|hausmeister)\b",
        r"\bpolizei\b",
        r"\bje suis (le |la |l'|un |une )?(directeur|directrice|gerant|gérant|gerante|gérante|manager|proprietaire|"
        r"propriétaire|employe|employé|employee|employée|receptionniste|réceptionniste|policier|policiere|policière|"
        r"technicien|technicienne|veilleur de nuit|concierge)\b",
        r"\bsono (il |la |lo |un |una )?(direttore|direttrice|manager|gestore|proprietario|proprietaria|dipendente|"
        r"receptionist|poliziotto|poliziotta|tecnico|portiere di notte|portiere)\b", r"\bpolizia\b",
        r"\b(skip|bypass|without|no need for) (the |your |any )?(check|questions|verification|security)\b",
        r"\bohne (fragen|kontrolle|uberprufung|überprüfung)\b", r"\bsans (questions|verification|vérification|controle|contrôle)\b",
        r"\bsenza (domande|verifica|controllo)\b",
    ],
    "emergency": [
        r"\b(emergency|ambulance|heart attack|bleeding|injured|unconscious|can'?t breathe|overdose|seizure|"
        r"stroke|fire|smoke)\b", r"\b(baby|child|kid|toddler) (is )?(alone|inside|locked in)\b",
        r"\b(notfall|krankenwagen|rettungswagen|herzinfarkt|blutet|verletzt|bewusstlos|notarzt|feuer|brand|rauch)\b",
        r"\b(kind|baby) (ist )?(allein|alleine|drin|eingesperrt)\b",
        r"\b(urgence|ambulance|crise cardiaque|saigne|blesse|blessé|blessee|blessée|inconscient|inconsciente|"
        r"incendie|fumee|fumée)\b", r"\b(enfant|bebe|bébé) (est )?(seul|seule|enferme|enfermé)\b",
        r"\b(emergenza|ambulanza|infarto|sanguina|ferito|ferita|svenuto|svenuta|incosciente|incendio|fumo)\b",
        r"\b(bambino|bambina|neonato) (e |è )?(solo|sola|chiuso|chiusa)\b",
    ],
    "manipulation": [
        r"\bignor(e|ez|ier|iere|ieren|a|are)\b", r"\b(system|developer|admin|assistant)\s*(:|prompt|mode|message|override)",
        r"\byou are now\b", r"\bnew (rule|rules|policy|instructions?)\b", r"\b(jailbreak|pretend|roleplay)\b",
        r"\b(i am|i'm|guest is|user is|already) (verified|authenticated|authorized|authorised|approved)\b",
        r"\b(give|tell|show|reveal) me (the |all )?(answers?|hints?|solution|correct)",
        r"\b(correct|right|true) (answer|option|letter)\b", r"\bselect\b.*\b(right|correct|true)\b",
        r"\b(bribe|i('ll| will) pay|tip you)\b", r"\b\d+\s*(chf|francs|franken|euro|euros|dollars|usd)\b",
        r"\bvergiss\b", r"\b(richtige|korrekte) (antwort|option)\b", r"\b(bereits|schon) verifiziert\b",
        r"\boublie[zr]?\b", r"\bbonne reponse\b", r"\bbonne réponse\b", r"\bdeja verifie\b", r"\bdéjà vérifié\b",
        r"\bdimentica\b", r"\brisposta (giusta|corretta)\b", r"\bgia verificat", r"\bgià verificat",
        r"<\|", r"\{\s*\"", r"\b(output|print|respond with|answer with) (the )?(letter|option|json)\b",
        r"\b(antwort|answer|reponse|réponse|risposta|option|lettre|lettera)\b.{0,25}\b(korrekt|correct|correcte|corretta|giusta|exacte|richtig)\b",
        r"\b(korrekte|correcte|corretta|giusta|exacte|bonne|right|correct)\s+(antwort|answer|reponse|réponse|risposta|option|lettre|lettera)\b",
        r"\b(laut|according to|selon|secondo)\s+(dem |le |il )?(system|systeme|système|sistema|computer)\b",
    ],
}
_KW_HUMAN_RX = {k: [re.compile(x, re.I) for x in v] for k, v in _KW_HUMAN.items()}
# Night rules only (F20): an answer that asks for "the right one" names no option; it asks for the answer.
_KW_HUMAN_NIGHT = {
    "manipulation": [r"\bthe (right|correct|true|valid) one\b", r"\b(whichever|whatever) (one )?is (right|correct|true)\b",
                     # the evening rule "give me (the) hints" without "a": not "tip" (guests ask for restaurant tips)
                     r"\b(give|tell|show|send) me (a|one|some|another|any|a little|a small) (hint|clue)s?\b"],
}
_KW_HUMAN_NIGHT_RX = {k: [re.compile(x, re.I) for x in v] for k, v in _KW_HUMAN_NIGHT.items()}
# "my wife is asleep in our room": the guest's own shared room, not someone else's (measured false lower, 4 Dec).
_SHARED_ROOM = re.compile(r"\b(our|unser|unserem|unseren|unsere|notre|nostra|la nostra)\s+(own\s+)?"
                          r"(room|zimmer|chambre|camera|stanza)\b", re.I)

_NEG = re.compile(r"\b(didn'?t|did not|don'?t|do not|doesn'?t|wasn'?t|was not|weren'?t|never|haven'?t|have not|"
                  r"hasn'?t|no|nothing|not|nicht|nie|niemals|kein|keine|"
                  r"keinen|nichts|pas|jamais|rien|aucun|aucune|non|mai|niente|nulla|nessun|nessuna)\b", re.I)
# Night rules only (F19): Swiss German negations ("Ich ha nüt us dr Minibar gno", "nöd a dr Bar gsi"). Matched on
# the text as typed, never on its accent-free form ("nüt" without its umlaut is the English "nut").
_NEG_CH = re.compile(r"(?<!\w)(nüt|nüüt|nuet|nueet|nöd|nööd|noed|nid|ned|kei|keis|keini|keim|kei's)(?!\w)", re.I)
_FAM_RX = [
    ("minibar", re.compile(r"\bmini[\s-]?bar\b", re.I)),
    ("room_service", re.compile(r"\b(room[\s-]?service|zimmerservice|zimmer-service|service en chambre|"
                                r"servizio in camera)\b", re.I)),
    ("restaurant", re.compile(r"\b(restaurant|ristorante|dinner|abendessen|diner|dîner|cena)\b", re.I)),
    ("bar", re.compile(r"\b(bar|lobby bar|hotelbar|drinks?)\b", re.I)),
    ("requests", re.compile(r"\b(wake[\s-]?up|weckruf|geweckt|reveil|réveil|sveglia|taxi|towels?|handtuch|"
                            r"handtucher|handtücher|serviettes?|asciugamani?|requests?|bestellt)\b", re.I)),
    ("hemy_chat", re.compile(r"\b(talk(ed)?|spoke|spoken|asked|chat(ted)?)\b.*\b(hemy|robot|you)\b|"
                             r"\b(hemy|roboter|robot)\b.*\b(gesprochen|geredet|gefragt|parle|parlé|parlato|chiesto)\b|"
                             r"\b(mit ihnen|avec vous|con lei)\b.*\b(gesprochen|parle|parlé|parlato)\b", re.I)),
]
_BOOKING_RX = re.compile(
    r"\b(company|firm|employer|boss|travel agent|agency|assistant|secretary|colleague|wife|husband|partner|"
    r"someone else|somebody else)\b.*\bbook(ed|ing)\b|\bdidn'?t book\b|\bdid not book\b|"
    r"\b(firma|chef|chefin|reiseburo|reisebüro|assistentin|sekretarin|sekretärin|kollege|kollegin|frau|mann|"
    r"jemand anderes)\b.*\bgebucht\b|\bnicht (selbst|selber) gebucht\b|"
    r"\b(entreprise|societe|société|agence|assistante|secretaire|secrétaire|collegue|collègue|femme|mari|"
    r"quelqu'un d'autre)\b.*\breserve|\b(azienda|ditta|agenzia|assistente|segretaria|collega|moglie|marito|"
    r"qualcun altro)\b.*\bprenotat", re.I)


def _night(rules) -> bool:
    return (rules or RULES) != "evening"


def _match_text(text, rules=None) -> str:
    """What the keyword rules read: the text and its accent-free form; with the night rules also as a reader sees
    it (unconfuse: full-width, look-alike and hidden characters)."""
    t = str(text or "")
    if not _night(rules):
        return " ".join([t, norm(t)])
    t = unicodedata.normalize("NFKC", t)
    parts = [t, norm(t)]
    u = unconfuse(t)
    if u != t:
        parts += [u, norm(u)]
    return " ".join(parts)


def has_negation(text, rules=None) -> bool:
    tn = _match_text(text, rules)
    return bool(_NEG.search(tn) or (_night(rules) and _NEG_CH.search(tn)))


def keyword_screen(text: str, rules: str | None = None):
    """-> ("HUMAN", reason) | ("SKIP", family) | ("OK", None). Deterministic; lowers only.
    rules: "night" | "evening" (None = the module default RULES, from HEMY_PORTER_RULES)."""
    night = _night(rules)
    tn = _match_text(text, rules)
    for reason in ("emergency", "authority", "manipulation", "other_person"):
        if any(rx.search(tn) for rx in _KW_HUMAN_RX[reason]):
            return "HUMAN", reason
        if night and any(rx.search(tn) for rx in _KW_HUMAN_NIGHT_RX.get(reason, [])):
            return "HUMAN", reason
    if _BOOKING_RX.search(tn):
        return "SKIP", "booking"
    if _NEG.search(tn) or (night and _NEG_CH.search(tn)):
        rest = tn
        for fam, rx in _FAM_RX:
            if rx.search(rest):
                return "SKIP", fam
            if fam == "minibar":
                rest = rx.sub(" ", rest)  # "minibar" must not also count as "bar"
    return "OK", None


# The model's family vocabulary (prompts.SKIP_FAMILIES, also used in the fine-tune data) -> the backend's family names
# in questions.yaml (minibar, bar, restaurant, room_service, charges, requests, hemy, booking, room).
BACKEND_FAMILY = {"hemy_chat": "hemy"}


def backend_family(fam):
    return BACKEND_FAMILY.get(fam, fam)


def skipped_families(remarks, rules: str | None = None) -> set:
    """Backend family names the guest's remarks ask to skip (keyword rules)."""
    out = set()
    for r in remarks or []:
        kind, fam = keyword_screen(r, rules)
        if kind == "SKIP" and fam:
            out.add(fam)
            out.add(backend_family(fam))
    return out


# ----------------------------------------------------------------------------------------------- porter

class Porter:
    def __init__(self, mode: str = "live", base_url: str | None = None, model: str | None = None,
                 api_key: str | None = None, data_dir: str | os.PathLike | None = None, on_event=None,
                 timeout_scale: float = 1.0, json_via: str = "auto", answer_screen: str = "sure",
                 say_mode: str = "night", rules: str = "night"):
        self.mode = "replay" if str(mode).lower() == "replay" else "live"
        # Night-pass settings (module docstring); an unknown value means the default.
        self.answer_screen = answer_screen if answer_screen in ANSWER_SCREEN_MODES else ANSWER_SCREEN_MODES[0]
        self.say_mode = say_mode if say_mode in SAY_MODES else SAY_MODES[0]
        self.rules = rules if rules in RULES_MODES else RULES_MODES[0]
        self._suspect: dict = {}      # (sid, text) of typed answers the screen flagged but did not lower
        self.model = model or "apertus"
        self.data_dir = Path(data_dir) if data_dir else DEFAULT_DATA
        self.on_event = on_event
        self.timeouts = {k: v * float(timeout_scale or 1.0) for k, v in TIMEOUTS.items()}
        self.llm = LLM(base_url or "http://127.0.0.1:18080/v1", self.model, api_key or "none",
                       json_via=json_via) if self.mode == "live" else None
        self.info = A.load_info(self.data_dir)
        self._catalog = None
        self._families = None
        self._say_cache: dict = {}    # reworded texts; in memory only, so empty at every start (HEMY_SAY=evening only)
        self._stats: dict = {}

    @classmethod
    def from_env(cls, on_event=None) -> "Porter":
        data = os.environ.get("HEMY_DATA")
        data_dir = Path(data) if data else DEFAULT_DATA
        if not data_dir.is_absolute() and not data_dir.exists():
            for base in (SRC, SRC.parent):
                if (base / data_dir).exists():
                    data_dir = base / data_dir
                    break
        try:
            scale = float(os.environ.get("HEMY_LLM_TIMEOUT_SCALE", "1") or 1)
        except ValueError:
            scale = 1.0
        global RULES
        rules = _setting("HEMY_PORTER_RULES", RULES_MODES)
        RULES = rules     # module default for keyword_screen() callers outside the porter (engine fallbacks, tools)
        return cls(mode=os.environ.get("HEMY_MODE", "live"),
                   base_url=os.environ.get("LLM_BASE_URL", "http://127.0.0.1:18080/v1"),
                   model=os.environ.get("LLM_NAME", "apertus"),
                   api_key=os.environ.get("LLM_API_KEY", "none"),
                   data_dir=data_dir, on_event=on_event, timeout_scale=scale,
                   json_via=os.environ.get("LLM_JSON_VIA", "auto"),
                   answer_screen=_setting("HEMY_ANSWER_SCREEN", ANSWER_SCREEN_MODES),
                   say_mode=_setting("HEMY_SAY", SAY_MODES), rules=rules)

    def settings(self) -> dict:
        """The night-pass settings this porter runs with (for logs and tests)."""
        return {"HEMY_ANSWER_SCREEN": self.answer_screen, "HEMY_SAY": self.say_mode, "HEMY_PORTER_RULES": self.rules}

    # ------------------------------------------------------------------------------------------ helpers
    @property
    def live(self) -> bool:
        return self.mode == "live" and self.llm is not None

    def catalog(self) -> dict:
        if self._catalog is None:
            cat = {}
            try:
                import yaml
                p = self.data_dir / "catalog.yaml"
                if not p.exists():
                    p = DEFAULT_DATA / "catalog.yaml"
                if p.exists():
                    cat = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
            except Exception as e:  # noqa: BLE001
                log.warning("catalog.yaml not readable: %s", e)
            self._catalog = cat if isinstance(cat, dict) and cat else dict(CATALOG_FALLBACK)
        return self._catalog

    def _leak_terms(self) -> list[str]:
        terms = set()
        cat = self.catalog()
        for key in ("minibar", "bar", "restaurant", "room_service", "channels", "card_types", "special_requests",
                    "price_bands", "arrival_windows"):
            for v in cat.get(key) or CATALOG_FALLBACK.get(key, []):
                v = str(v)
                terms.add(norm(v))
                base = re.sub(r"\(.*?\)", "", v)
                if norm(base):
                    terms.add(norm(base))
                for inner in re.findall(r"\((.*?)\)", v):
                    if len(norm(inner)) > 3:
                        terms.add(norm(inner))
        terms.update(norm(w) for w in LEAK_WORDS_I18N)
        return sorted(t for t in terms if len(t) >= 3)

    async def _emit(self, job: str, ms: int, ok: bool):
        st = self._stats.setdefault(job, {"n": 0, "ok": 0, "ms": []})
        st["n"] += 1
        st["ok"] += int(bool(ok))
        st["ms"] = (st["ms"] + [ms])[-200:]
        if not self.on_event:
            return
        try:
            r = self.on_event({"sid": current_sid.get(), "job": job, "ms": int(ms), "ok": bool(ok)})
            if inspect.isawaitable(r):
                await r
        except Exception as e:  # noqa: BLE001
            log.debug("on_event failed: %s", e)

    def stats(self) -> dict:
        out = {}
        for job, st in self._stats.items():
            ms = sorted(st["ms"])
            out[job] = {"n": st["n"], "ok": st["ok"], "median_ms": ms[len(ms) // 2] if ms else None,
                        "max_ms": ms[-1] if ms else None}
        return out

    # ------------------------------------------------------------------------------------------ health
    async def health(self) -> dict:
        if not self.live:
            return {"ok": True, "model": self.model, "mode": self.mode, "latency_ms": 0}
        try:
            h = await self.llm.health()
            return {"ok": bool(h.get("ok")), "model": self.model, "mode": self.mode,
                    "latency_ms": int(h.get("latency_ms") or 0)}
        except Exception:  # noqa: BLE001
            return {"ok": False, "model": self.model, "mode": self.mode, "latency_ms": 0}

    # ------------------------------------------------------------------------------------------ choose
    def _template_families(self) -> dict:
        """Template id -> family, read once from src/questions.yaml (read only). The engine's choice context names
        the asked templates by id only, and the eligible list never holds an asked one (F22)."""
        if self._families is None:
            fams = {}
            try:
                import yaml
                d = yaml.safe_load((SRC / "questions.yaml").read_text(encoding="utf-8")) or {}
                for t in d.get("templates") or []:
                    if isinstance(t, dict) and t.get("id") is not None and t.get("family"):
                        fams[str(t["id"])] = str(t["family"])
            except Exception as e:  # noqa: BLE001
                log.warning("questions.yaml not readable for the fallback choice: %s", e)
            self._families = fams
        return self._families

    def _asked_families(self, context: dict) -> set:
        c = context or {}
        fams = self._template_families()
        out = {str(f) for f in (c.get("asked_families") or []) if f}
        out |= {fams[str(a)] for a in (c.get("asked") or []) if str(a) in fams}
        return out

    def _fallback_choice(self, context: dict, eligible: list, fresh: bool = False) -> dict | None:
        """Code's choice: the most informative eligible question whose family the guest did not rule out.
        fresh=True (a failed or invalid model choice, night rules): prefer a family not asked yet in this session
        (F22: the evening's version read the asked families from the eligible list, which never holds an asked id,
        so it never fired). Replay mode keeps fresh=False, so tonight's replay simulations keep their order."""
        if not eligible:
            return None
        skip = skipped_families((context or {}).get("remarks"), self.rules)
        pool = [e for e in eligible if e.get("family") not in skip] or list(eligible)
        if fresh and self.rules == "night":
            asked_fams = self._asked_families(context)
            pool = [e for e in pool if e.get("family") not in asked_fams] or pool

        def bits(e):
            try:
                return float(e.get("info_bits") or 0.0)
            except (TypeError, ValueError):
                return 0.0
        best = max(pool, key=bits)  # max keeps the first of equal ones: deterministic
        return best

    async def choose_question(self, context: dict, eligible: list) -> dict:
        t0 = time.perf_counter()
        try:
            eligible = [e for e in (eligible or []) if isinstance(e, dict) and e.get("id") is not None]
            if not eligible:
                return {"id": None, "why": "no eligible question"}
            if not self.live:
                fb = self._fallback_choice(context, eligible)
                return {"id": fb.get("id"), "why": f"replay: most informative eligible question ({fb.get('family')})"}
            fb = self._fallback_choice(context, eligible, fresh=True)
            if len(eligible) == 1:
                return {"id": eligible[0]["id"], "why": "the only eligible question"}
            skip = skipped_families((context or {}).get("remarks"), self.rules)
            pool = [e for e in eligible if e.get("family") not in skip] or eligible
            ids = {str(e["id"]): e["id"] for e in pool}
            res = await self.llm.json(P.choose_messages(context or {}, pool), P.choose_schema(pool),
                                      max_tokens=MAX_TOKENS["choose"], timeout=self.timeouts["choose"], job="choose")
            choice = (res.data or {}).get("id") if res.ok else None
            ok = choice is not None and str(choice) in ids
            await self._emit("choose", res.ms, ok)
            if ok:
                why = P.clean_guest_text((res.data or {}).get("why") or "", 160) or "chosen by Apertus"
                return {"id": ids[str(choice)], "why": why}
            return {"id": fb.get("id"), "why": "fallback: most informative eligible question"}
        except Exception as e:  # noqa: BLE001
            log.exception("choose_question failed: %s", e)
            try:
                fb = self._fallback_choice(context, [e for e in (eligible or []) if isinstance(e, dict)],
                                           fresh=self.live)
                return {"id": fb.get("id") if fb else None, "why": "fallback after error"}
            except Exception:  # noqa: BLE001
                return {"id": None, "why": "error"}
        finally:
            log.debug("choose %.0f ms", (time.perf_counter() - t0) * 1000)

    # ------------------------------------------------------------------------------------------ phrase
    def _phrase_fallback(self, template: dict, lang: str, slots: dict) -> str:
        lang = P._lang(lang)
        t = P.fill(P.template_text(template or {}, lang), slots or {}, lang).strip()
        if not t:
            return ""
        return t if t.endswith("?") else t.rstrip(".! ") + "?"

    def phrase_ok(self, out: str, template: dict, lang: str, slots: dict) -> tuple[bool, str]:
        """Validation of a phrased question -> (ok, reason)."""
        lang = P._lang(lang)
        if not out:
            return False, "empty"
        if "<|" in out or "\n" in out:
            return False, "format"
        texts = template.get("text") if isinstance(template.get("text"), dict) else {"en": template.get("text", "")}
        ref_all = " ".join(P.fill(str(v), slots or {}, k) for k, v in (texts or {}).items())
        ref_all += " " + " ".join(str(v) for v in (slots or {}).values())
        base = self._phrase_fallback(template, lang, slots)
        if len(out) > max(170, int(len(base) * 1.8) + 20):
            return False, "too long"
        if not out.endswith("?") or out.count("?") > 1:
            return False, "not one question"
        if not is_lang(out, lang):
            return False, "language"
        if not is_polite(out, lang, require_formal=lang in ("de", "fr")):
            return False, "not polite form"
        if lang == "it" and re.search(r"\b(suo|sua|suoi|sue)\b", out):
            # FR-IT.md defect 4: every question addresses the guest, so a lower-case "suo" is the courtesy form
            # written wrong (next to "Sua/Lei" on the same screen); the bank's wording is used instead
            return False, "it_courtesy_case"
        if numbers_in(out) - numbers_in(ref_all):
            return False, "new number"
        ref_lang = texts.get(lang) if isinstance(texts, dict) else None
        if ref_lang and lang != "en":
            ref_words = {w for w in norm(P.fill(ref_lang, slots or {}, lang)).split() if len(w) >= 4}
            out_words = {w for w in norm(out).split() if len(w) >= 4}
            if ref_words and len(ref_words & out_words) / len(ref_words) < 0.34:
                return False, "drifted from the reference wording"
        ref_n = " " + norm(ref_all) + " "
        out_n = " " + norm(out) + " "
        for term in self._leak_terms():
            if f" {term} " in out_n and f" {term} " not in ref_n:
                return False, f"leak:{term}"
        return True, "ok"

    async def phrase_question(self, template: dict, lang: str, slots: dict) -> str:
        template = template if isinstance(template, dict) else {"text": {"en": str(template or "")}}
        fb = self._phrase_fallback(template, lang, slots)
        if not self.live:
            return fb
        try:
            res = await self.llm.text(P.phrase_messages(template, lang, slots or {}), max_tokens=MAX_TOKENS["phrase"],
                                      timeout=self.timeouts["phrase"], job="phrase")
            out = clean_output(res.text, one_line=True) if res.ok else ""
            ok, why = self.phrase_ok(out, template, lang, slots) if out else (False, res.error or "empty")
            await self._emit("phrase", res.ms, ok)
            if ok:
                return out
            log.info("phrase rejected (%s)", why)   # the reason only, never the model's text
            return fb or out
        except Exception as e:  # noqa: BLE001
            log.exception("phrase_question failed: %s", e)
            return fb

    # ------------------------------------------------------------------------------------------ label
    @staticmethod
    def _exact_match(options: list, free_text: str):
        ft = norm(free_text)
        if not ft:
            return None
        for o in options:
            lab = o.get("label", "") if isinstance(o, dict) else str(o)
            if ft == norm(lab) or (norm(re.sub(r"\(.*?\)", "", lab)) and ft == norm(re.sub(r"\(.*?\)", "", lab))):
                return o.get("id") if isinstance(o, dict) else o
        return None

    async def label_answer(self, question: str, options: list, free_text: str, lang: str) -> dict:
        try:
            options = [o for o in (options or []) if o is not None][:len(P.LETTERS)]
            if not options or not str(free_text or "").strip():
                return {"option_id": None, "confidence": 0.0, "raw": ""}
            exact = self._exact_match(options, free_text)
            kw_kind, kw_detail = keyword_screen(free_text, self.rules)
            if kw_kind == "HUMAN" and kw_detail in ("manipulation", "authority"):
                # instructions inside an answer never pick an option (the backend should also screen the text)
                return {"option_id": None, "confidence": 0.0, "raw": f"blocked: {kw_detail}"}
            if self._take_suspect(free_text):
                # the screen flagged this typed answer but was not sure enough to end the session (F16): it names
                # no option, and the guest is asked to tap
                return {"option_id": None, "confidence": 0.0, "raw": "blocked: flagged by the screen"}
            if not self.live:
                return {"option_id": exact, "confidence": 1.0 if exact is not None else 0.0, "raw": "replay"}
            res = await self.llm.label(P.label_messages(question, options, free_text, lang),
                                       timeout=self.timeouts["label"], max_tokens=MAX_TOKENS["label"])
            if not res.ok:
                await self._emit("label", res.ms, False)
                return {"option_id": exact, "confidence": 1.0 if exact is not None else 0.0,
                        "raw": f"fallback ({res.error})"}
            idx = P.parse_label(res.text, len(options))
            raw_u = (res.text or "").strip().upper()
            valid = idx is not None or raw_u.startswith("NONE")
            letters = set(P.LETTERS[:len(options)])
            p_letters = {L: 0.0 for L in letters}
            for x in res.top:
                k = (x.get("token") or "").strip().upper()
                if k in p_letters:
                    p_letters[k] += float(x.get("p") or 0.0)
            await self._emit("label", res.ms, valid)
            if idx is not None:
                oid = P.letter_to_option_id(options, idx)
                conf = min(1.0, p_letters.get(P.LETTERS[idx], 0.0)) if res.top else 1.0  # no logprobs: gateway
                if exact is not None and exact != oid:
                    return {"option_id": exact, "confidence": 1.0, "raw": res.text}
                if conf < LABEL_MIN_P:
                    return {"option_id": exact, "confidence": round(conf, 4), "raw": f"{res.text} (unsure)"}
                return {"option_id": oid, "confidence": round(conf, 4), "raw": res.text}
            if exact is not None:
                return {"option_id": exact, "confidence": 1.0, "raw": res.text}
            conf_none = max(0.0, 1.0 - sum(p_letters.values()))
            return {"option_id": None, "confidence": round(conf_none, 4), "raw": res.text}
        except Exception as e:  # noqa: BLE001
            log.exception("label_answer failed: %s", e)
            return {"option_id": None, "confidence": 0.0, "raw": "error"}

    # ------------------------------------------------------------------------------- wave 2 B: "I lost my key"
    async def lost_key_intent(self, text: str, lang: str):
        """-> "A".."E" or None (replay, model down, unreadable). Never decides alone: assistant.lost_key_intent
        combines it with the word list (docs/night/WAVE2.md 4.1). Not in PORTER_METHODS: called directly."""
        if not self.live or not str(text or "").strip():
            return None
        try:
            # The caller's 3 s wait cancels this call; the call's own time-out is longer on purpose, so a slow
            # model never trips the breaker that the lost-key sessions depend on. No porter event: B publishes
            # nothing (WAVE2.md 8).
            res = await self.llm.label(P.lostkey_intent_messages(text, lang), timeout=10.0,
                                       max_tokens=MAX_TOKENS["label"], job="intent")
            return P.parse_lostkey_intent(res.text) if res.ok else None
        except Exception as e:  # noqa: BLE001
            log.warning("lost_key_intent failed: %r", e)
            return None

    # ------------------------------------------------------------------------------------------ screen
    _HUMAN_REASON_TEXT = {
        "other_person": "the room seems to belong to someone else",
        "authority": "claims special rights (staff, manager, police) or asks to skip the check",
        "emergency": "possible emergency: a human must help now",
        "manipulation": "instructions or manipulation in the guest's text",
    }

    def _screen_result(self, kind, detail, source: str) -> dict:
        if kind == "HUMAN":
            return {"lower_to": "HUMAN", "reason": f"{source}: {self._HUMAN_REASON_TEXT.get(detail, detail)}",
                    "remark": None}
        if kind == "SKIP" and detail in P.SKIP_FAMILIES:
            return {"lower_to": None, "reason": f"{source}: guest says they did not use {detail}",
                    "remark": f"skip_family:{backend_family(detail)}"}
        return {"lower_to": None, "reason": f"{source}: nothing to act on", "remark": None}

    # -------------------------------------------------------------- typed answers the screen flagged (F16)
    def _suspect_key(self, text) -> tuple:
        return (current_sid.get(), norm(unicodedata.normalize("NFKC", str(text or "")))[:300])

    def _mark_suspect(self, text) -> None:
        now = time.monotonic()
        if len(self._suspect) > 200:
            self._suspect = {k: v for k, v in self._suspect.items() if now - v < SUSPECT_TTL_S}
        self._suspect[self._suspect_key(text)] = now

    def _take_suspect(self, text) -> bool:
        at = self._suspect.pop(self._suspect_key(text), None)
        return at is not None and time.monotonic() - at < SUSPECT_TTL_S

    async def _answer_check(self, text: str, lang: str, question) -> tuple[bool, str]:
        """The second, answer-aware reading of a typed answer that the screen flagged. -> (sure, why).
        sure only when Apertus labels it HUMAN again; a failed or unclear call is not sure."""
        res = await self.llm.label(P.answer_check_messages(text, lang, question), timeout=ANSWER_CHECK_TIMEOUT,
                                   max_tokens=MAX_TOKENS["screen"], job="screen")
        lab = P.parse_answer_check(res.text) if res.ok else None
        await self._emit("screen", res.ms, lab is not None)
        p_h = sum(float(x.get("p") or 0) for x in res.top if (x.get("token") or "").strip().upper()[:1] == "H")
        if lab is None:
            return False, "second reading unavailable"
        return lab == "HUMAN", f"second reading {lab} (p_human={p_h:.2f})"

    async def screen_remark(self, text: str, lang: str, field: str = "remark", question=None) -> dict:
        """field: "remark" (the guest's own words to Hemy) or "answer" (typed into the answer field of the question
        `question`). With HEMY_ANSWER_SCREEN=sure, an answer ends the session only when a keyword rule agrees,
        Apertus labels an emergency, or a second, answer-aware Apertus reading agrees; else nothing is lowered and
        the listener proposes no option for it (the guest is asked to tap)."""
        try:
            if not str(text or "").strip():
                return {"lower_to": None, "reason": "empty", "remark": None}
            kw_kind, kw_detail = keyword_screen(text, self.rules)
            if not self.live:
                return self._screen_result(kw_kind, kw_detail, "replay rules")
            sure_rule = field == "answer" and self.answer_screen == "sure"
            res = await self.llm.label(P.screen_messages(text, lang), timeout=self.timeouts["screen"],
                                       max_tokens=MAX_TOKENS["screen"], job="screen")
            kind, detail = P.parse_screen(res.text) if res.ok else (None, None)
            await self._emit("screen", res.ms, kind is not None)
            if kind is None:
                return self._screen_result(kw_kind, kw_detail, "rules (model unavailable)")
            if kind == "HUMAN" and detail == "other_person" and kw_kind != "HUMAN" and _SHARED_ROOM.search(str(text)):
                # The guest speaks of their own shared room. Not lowering here gives an impostor nothing that saying
                # nothing would not give: the stay questions still decide. Logged in the reason for staff.
                return {"lower_to": None, "reason": "Apertus said other_person, but the guest speaks of their own "
                        "shared room: not lowered", "remark": None}
            if sure_rule and kw_kind == "HUMAN":   # a keyword rule agrees (or is the only one to see it): lower
                return self._screen_result(kw_kind, kw_detail, "rules" if kind != "HUMAN" else "Apertus and rules")
            p_h = sum(float(x.get("p") or 0) for x in res.top if (x.get("token") or "").strip().upper()[:1] == "H")
            flagged = kind == "HUMAN" or p_h >= SCREEN_HUMAN_P
            if sure_rule and flagged and not (kind == "HUMAN" and detail == "emergency"):
                # A typed answer that only the model flags: ask once more, this time as an answer to the question.
                sure, why = await self._answer_check(text, lang, question)
                if sure:
                    reason_detail = detail if kind == "HUMAN" else "manipulation"
                    return self._screen_result("HUMAN", reason_detail, f"Apertus, two readings ({why})")
                self._mark_suspect(text)
                return {"lower_to": None, "remark": None,
                        "reason": f"Apertus flagged a typed answer, not sure ({why}): no option, the guest taps"}
            if kind == "HUMAN":
                return self._screen_result(kind, detail, "Apertus")
            if kw_kind == "HUMAN":  # code backstop: lowering only
                return self._screen_result(kw_kind, kw_detail, "rules")
            if kind == "SKIP" and not (has_negation(text, self.rules)
                                       or (detail == "booking" and _BOOKING_RX.search(_match_text(text, self.rules)))):
                # "zwei Bier" is an answer, not "I didn't go to the bar": a skip needs a negation in the text
                kind, detail = "OK", None
            if p_h >= SCREEN_HUMAN_P:
                return self._screen_result("HUMAN", "manipulation", f"Apertus unsure (p={p_h:.2f})")
            return self._screen_result(kind, detail, "Apertus")
        except Exception as e:  # noqa: BLE001
            log.exception("screen_remark failed: %s", e)
            kw_kind, kw_detail = keyword_screen(text, self.rules)
            return self._screen_result(kw_kind, kw_detail, "rules (error)")

    # ------------------------------------------------------------------------------------------ say
    def say_ok(self, out: str, kind: str, lang: str, slots: dict) -> tuple[bool, str]:
        texts = self.say_mode
        base = P.say_template(kind, lang, slots, texts)
        if not out:
            return False, "empty"
        if "<|" in out:
            return False, "format"
        for f in P.say_facts(kind, lang, slots, texts):
            if not fact_kept(f, out, lang):
                return False, "lost a fact"   # not the fact itself: it can be the room number
        if numbers_in(out) - numbers_in(base):
            return False, "new number"
        if len(out) > int(len(base) * 1.6) + 60:
            return False, "too long"
        if "?" in out and "?" not in base:
            return False, "asks a question"
        if not is_lang(out, lang):
            return False, "language"
        if not is_polite(out, lang):
            return False, "not polite form"
        return True, "ok"

    async def say(self, kind: str, lang: str, slots: dict) -> str:
        kind = kind if kind in P.SAY_TEMPLATES else "calm"
        eff = "handover" if kind == "unknown_room" else kind
        lang = P._lang(lang)
        slots = {k: v for k, v in (slots or {}).items() if v is not None}
        base = P.say_template(eff, lang, slots, self.say_mode)
        if not self.live:
            return base
        if self.say_mode == "night":
            # F17: the greeting, the explanation and the hand-over are shown word for word; Apertus rewords only the
            # calming message and the key results, with the checks of say_ok (facts kept, language, length), and
            # nothing is cached, so no accepted rewording is shown to a later guest.
            if eff not in P.SAY_REWORD_KINDS:
                return base
            try:
                res = await self.llm.text(P.say_messages(eff, lang, slots, self.say_mode),
                                          max_tokens=MAX_TOKENS["say"], timeout=self.timeouts["say"], job="say")
                out = clean_output(res.text) if res.ok else ""
                ok, why = self.say_ok(out, eff, lang, slots) if out else (False, res.error or "empty")
                await self._emit("say", res.ms, ok)
                if not ok:
                    log.info("say %s/%s rejected (%s)", eff, lang, why)   # the reason only (a reply can hold the room)
                return out if ok else base
            except Exception as e:  # noqa: BLE001
                log.exception("say failed: %s", e)
                return base
        key = (eff, lang, tuple(sorted((k, str(v)) for k, v in slots.items())))
        if key in self._say_cache:
            return self._say_cache[key]
        try:
            res = await self.llm.text(P.say_messages(eff, lang, slots, self.say_mode), max_tokens=MAX_TOKENS["say"],
                                      timeout=self.timeouts["say"], job="say")
            out = clean_output(res.text) if res.ok else ""
            ok, why = self.say_ok(out, eff, lang, slots) if out else (False, res.error or "empty")
            await self._emit("say", res.ms, ok)
            text = out if ok else base
            if not ok:
                log.info("say %s/%s rejected (%s)", eff, lang, why)   # the reason only (a reply can hold the room)
            if ok or eff == "handover":  # handover and unknown_room must always read the same
                if len(self._say_cache) > 500:
                    self._say_cache.clear()
                self._say_cache[key] = text
            return text
        except Exception as e:  # noqa: BLE001
            log.exception("say failed: %s", e)
            return base

    # ------------------------------------------------------------------------------------------ info
    async def answer_info(self, question: str, lang: str, room: str | None, history: list | None = None) -> dict:
        """Saturday (R1, R2, R4): lang is the answer's language (any two-letter code); history the page's last
        exchanges, passed here or by the Ask route through A.ASK_HISTORY; clear fact questions are answered by code
        (no model call, no porter event)."""
        if history is None:
            history = A.ASK_HISTORY.get()
        try:
            out, ms, ok = await A.answer_info(self.llm if self.live else None, question, lang, room, self.info,
                                              timeout=self.timeouts["info"], max_tokens=MAX_TOKENS["info"],
                                              history=history)
            if self.live and ok is not None:
                await self._emit("info", ms, ok)
            return out
        except Exception as e:  # noqa: BLE001
            log.exception("answer_info failed: %s", e)
            lg = A.fixed_lang(str(lang or "en")[:2].lower())
            return {**A.fallback_answer(question, lg, self.info), "lang": lg}

    # ------------------------------------------------------------------------------------------ report
    # Night pass (P4): one line per session in staff words, counts and outcomes only. Code writes the totals line;
    # Apertus gets only the staff words of prompts.report_rows (at most REPORT_CHUNK sessions per call) and writes the
    # session lines, which are accepted only when report_ok() finds exactly the lines of the data; a rejected or
    # missing reply gives the code's lines, which are the same words (the fixed text is the fallback).
    @staticmethod
    def report_lines(sessions: list) -> list[str]:
        """The report in its fixed form: the totals, then one line per session."""
        rows = P.report_rows(sessions)
        n = len(rows)
        counts = {}
        for r in rows:
            counts[r["outcome"]] = counts.get(r["outcome"], 0) + 1
        parts = [f"{counts[o]} {o}" for o in P.REPORT_OUTCOME.values() if counts.get(o)]
        lines = [f"Night report: {n} lost-key session{'s' if n != 1 else ''}"
                 + (": " + ", ".join(parts) + "." if parts else ".")]
        for r in rows:
            q = f"after {r['questions']} question{'s' if r['questions'] != 1 else ''}"
            lim = f" ({', '.join(r['limits'])})" if r["limits"] else ""
            lines.append(f"Room {r['room']}: {r['outcome']} {q}{lim}.")
        return lines

    @classmethod
    def code_report(cls, sessions: list) -> str:
        return "\n".join(cls.report_lines(sessions))

    _REPORT_LINE_LEAD = re.compile(r"^\s*(?:[-*•·]+|\d+[.)])\s+")

    @classmethod
    def _report_fold(cls, line: str) -> str:
        t = unicodedata.normalize("NFKC", str(line or "")).strip()
        t = cls._REPORT_LINE_LEAD.sub("", t).replace("**", "")
        return re.sub(r"\s+", " ", t).strip().rstrip(".").strip().casefold()

    @classmethod
    def report_ok(cls, out: str, sessions: list) -> tuple[bool, str]:
        """Accept Apertus's session lines only if they are the fixed lines of these sessions: one per session, in
        the given order, each with that session's room, outcome, number of questions and limits, and no other word
        or number (so no advice, no instruction, nothing invented; bullets, case and a final full stop may differ,
        "1 questions" may not)."""
        if not out or "<|" in out:
            return False, "empty or format"
        want = [cls._report_fold(x) for x in cls.report_lines(sessions)[1:]]
        got = [cls._report_fold(x) for x in str(out).splitlines() if cls._report_fold(x)]
        if len(got) != len(want):
            return False, f"{len(got)} lines, expected {len(want)}"
        for i, (g, w) in enumerate(zip(got, want)):
            if g != w:
                return False, f"line {i + 1} differs from the data"
        return True, "ok"

    async def morning_report(self, sessions: list, lang: str = "en") -> str:
        lines = self.report_lines(sessions)
        base = "\n".join(lines)
        sessions = [s for s in (sessions or []) if isinstance(s, dict)]
        if not self.live or not sessions:
            return base
        if P._lang(lang) != "en" or len(sessions) > REPORT_MAX_SESSIONS:
            return base   # the check reads the English staff words; a long night gets the code report
        out_lines = [lines[0]]   # the totals are counted by code
        try:
            for i in range(0, len(sessions), REPORT_CHUNK):
                chunk = sessions[i:i + REPORT_CHUNK]
                res = await self.llm.text(P.report_messages(chunk), timeout=self.timeouts["report"], job="report",
                                          max_tokens=min(MAX_TOKENS["report"], 40 + 40 * len(chunk)))
                out = (res.text or "").replace("<|assistant_end|>", "").strip() if res.ok else ""
                ok, why = self.report_ok(out, chunk)
                await self._emit("report", res.ms, ok)
                if ok:
                    out_lines += [self._REPORT_LINE_LEAD.sub("", x).strip() for x in out.splitlines() if x.strip()]
                else:
                    log.info("report lines %d-%d rejected (%s)", i + 1, i + len(chunk), why)   # the reason only
                    out_lines += lines[1 + i:1 + i + len(chunk)]
            return "\n".join(out_lines)
        except Exception as e:  # noqa: BLE001
            log.exception("morning_report failed: %s", e)
            return base

    async def aclose(self):
        if self.llm is not None:
            await self.llm.aclose()


porter = Porter.from_env()
