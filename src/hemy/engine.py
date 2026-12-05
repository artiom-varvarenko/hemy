"""Lost key at night: the sequential test (contract sections 6-7, brief section 5).

Code weighs the evidence and caps every action; Apertus (the porter) chooses among the code's eligible
templates, phrases the question, labels free answers and screens remarks. Apertus never sees which option
is true, and whatever it returns can only lower an outcome:
  - choose_question: validated against the eligible list, else code picks (random, favouring information)
  - phrase_question: rejected if it names an option, the room, or is empty/too long (template text then)
  - label_answer:    only proposes an option; the guest must confirm it by tap
  - screen_remark:   may lower to HUMAN or skip a family; nothing else is read from it

Stop rules (bits): FULL at >= log2(1000); HUMAN at <= log2(1/20); after the last question (max 6, or when
no eligible template is left) LIMITED if >= log2(100), else HUMAN.
Caps: unknown or empty room -> always HUMAN (decoy questions, padded timing); 2 sessions per room per
hotel night (the second at most LIMITED, a third is refused); after 3 failed sessions in a night,
self-service stops for every room until staff reset. Response times are logged and never used.

Night pass (docs/night/SERVER.md; each rule has a setting whose other value gives the behaviour before the pass):
  - HEMY_SECOND_KEY=human: a session for a room that already got a key in this hotel night issues no key; it
    runs like any other session and ends HUMAN with the same fixed text (cap "second_key", staff only).
  - HEMY_HOTEL_LOCK=alert: 3 failed sessions in a night start a pause (3, 10, 30 minutes for the 3rd, 4th, 5th and
    later failed session) instead of the stop; a failed session with a score above zero does not count; a start
    closed without any answer gives its try back (cap "empty"), parks its question (the same options come back)
    and counts against a rate for the whole kiosk. stop: the rules above. off: staff alerts only.
  - HEMY_FULL_KEY_NOTICE=on: a key until checkout also sends the "Was this you?" notice.
  - HEMY_NIGHT_CALL=on (docs/night/NIGHT-CALL.md, docs/night/NIGHT-CALL-BUILD.md): every session that ends HUMAN, and
    every hand-over the robot screen asks for, opens a call for the night manager (open_call). The result carries
    "help" {call, state, wait_s}, the same for every reason, and the fixed text says that Hemy has alerted the night
    manager. The night manager releases a key until 07:00 from /staff through _write_key, the code path of a key
    until 07:00 (hemy/nightcall.py); the session's outcome stays HUMAN. off: as before.
"""
from __future__ import annotations

import asyncio
import hashlib
import logging
import os
import random
import re
import secrets
import time
from datetime import datetime, timedelta
from typing import Any

from . import config
from .config import (FULL_AT, GLOBAL_FAILED_LOCK, HUMAN_AT, LIMITED_AT, MAX_QUESTIONS, NIGHT_NUMBER,
                     SESSIONS_PER_ROOM_NIGHT, hotel_night, iso, parse_ts)
from .events import EventBus
from .i18n import LANGS, banned_terms_in, fold, lang_or_en, t, until_text, value_label
from .i18n_more import MORE_LANGS
from .questions import Candidate, Ctx, QuestionBank, is_solo, setting
from .store import HotelData, StateDB

log = logging.getLogger("hemy.engine")

try:  # the porter builder's context variable: 'porter' SSE events emitted by the porter carry our sid
    from .llm import current_sid as CURRENT_SID
except Exception:  # noqa: BLE001
    CURRENT_SID = None

PORTER_TIMEOUT_S = {"choose": 10.0, "phrase": 10.0, "label": 6.0, "screen": 8.0, "say": 10.0, "info": 15.0,
                    "report": 50.0}
CHOICE_TOP = 4            # Apertus chooses among at most this many of the most informative templates
CHOICE_MIN_FRACTION = 0.6   # ... each with at least this fraction of the best template's information
                            # (measured 4 Dec: offered a wide list, the 8B picked view/beds/party and a genuine
                            # guest only reached LIMITED)
# Questions whose text and options show a guest's schedule to whoever typed the room number (when the wake-up
# call is, when and where the taxi goes, how long the room stays taken, where the guest will be at a given
# time). Since the night pass they are asked only once the session's score has reached HEMY_SCHEDULE_AT_BITS,
# which a stranger almost never reaches; the evening's rule ("right": after one right answer) told a stranger
# which tap was right (docs/night/INPUTS.md 1.3). If nothing else is left before that, the session ends by its
# score (the night manager), which is the safe direction.
SCHEDULE_TEMPLATES = frozenset({"wakeup_time", "taxi_time", "taxi_destination", "late_checkout_time",
                                "table_time", "spa_time"})
SCHEDULE_AT_BITS_DEFAULT = "6"
HANDOVER_EVERY_S = 20       # at most one 'handover' alert from the open kiosk route per this many seconds
EMPTY_QUEUE_MAX_S = 12.5    # starts over the empty-start rate wait in turn; a longer queue is refused (the kiosk
                            # gives up after 15 s)
PARK_KEYS = ("options", "true_ids", "w_right", "w_wrong", "k", "p_stranger")
CALL_ID_BYTES = 16          # night call ids: 128 random bits, URL-safe (the robot screen's only handle on its call)
# A key until check-out needs one right answer about something that happened in the hotel: booking facts are in
# the booking e-mail (F7). Families as in src/tools/eval/simulate.py IN_HOTEL_FAMILIES.
STAY_FACT_FAMILIES = frozenset({"minibar", "bar", "restaurant", "room_service", "charges", "requests", "hemy"})
# ... and the right answer must be something that happened: "took nothing from the minibar" and "charged nothing
# to the room" are the most common answers of a first evening, the easiest guess for whoever holds the e-mail
NOTHING_VALUES = frozenset({"mb:nothing", "ch:none"})
REMARKS_ACTING_MAX = 2      # "I did not use ..." remarks that act in one session (F6); later ones are ignored
EXTRA_QUESTIONS_DEFAULT = "2"   # F9: by the rule of the night pass (genuine +16.6 points of keys, strangers < 1%)
# Settings read in this file (default first; the other value gives the behaviour of the evening of 4 Dec):
#   HEMY_REMARKS=answer|filter            a remark is an answer (scored once as wrong when the record shows use of
#                                         that service; the service is skipped either way; at most two act), or
#                                         a filter that skips the service unchecked and without limit
#   HEMY_FULL_NEEDS_STAY_FACT=on|off      FULL needs a right answer of a STAY_FACT_FAMILIES question, else LIMITED
#                                         with the cap "no_stay_fact"
#   HEMY_SCHEDULE_AT_BITS=6|right|never|off   schedule questions from this score on | after one right answer |
#                                         never | always
#   HEMY_LISTENER_DK=on|off               the listener for typed answers also gets the "I don't know" option (F18)
#   HEMY_EXTRA_QUESTIONS=2|0|1            up to this many questions after the sixth while the score sits between
#                                         the night-manager bar and the night-key bar (F9; 2 by the rule of the
#                                         night pass: docs/night/SCORING.md, Q8c)
#   HEMY_KEY_NEEDS_STAY_FACT=off|on       on: every key, the night key too, needs a right answer about the stay;
#                                         without one the session ends with the night manager (cap "no_stay_fact",
#                                         staff only). A proposal for the captain (SCORING.md, Q8a); off = the evening


#   HEMY_ANSWER_EXACT=on|off              (fixer) an answer that is exactly an option's name, "I don't know" or a
#                                         position word ("the last one") is that option without Apertus; off = as
#                                         before (every typed or spoken answer is screened, then labelled)

# Position words, folded (engine._words): the whole answer must be one of these, with optional fillers around it.
_POSITIONS = {
    0: ("first", "erste", "ersten", "erster", "erstes", "premier", "premiere", "primo", "prima", "one", "eins",
        "un", "une", "uno"),
    1: ("second", "zweite", "zweiten", "zweiter", "zweites", "deuxieme", "seconde", "secondo", "seconda", "two",
        "zwei", "deux", "due"),
    2: ("third", "dritte", "dritten", "dritter", "drittes", "troisieme", "terzo", "terza", "three", "drei",
        "trois", "tre"),
    3: ("fourth", "vierte", "vierten", "vierter", "viertes", "quatrieme", "quarto", "quarta", "four", "vier",
        "quatre", "quattro"),
    4: ("fifth", "funfte", "funften", "funfter", "funftes", "fuenfte", "cinquieme", "quinto", "quinta", "five",
        "funf", "cinq", "cinque"),
    5: ("sixth", "sechste", "sechsten", "sechster", "sechstes", "sixieme", "sesto", "sesta", "six", "sechs", "sei"),
    -1: ("last", "letzte", "letzten", "letzter", "letztes", "dernier", "derniere", "ultimo", "ultima"),
}
_POSITION_OF = {w: i for i, ws in _POSITIONS.items() for w in ws}
_POSITION_FILL = frozenset((
    "the", "one", "option", "answer", "please", "number", "it", "s", "is", "that", "i", "think", "die", "der",
    "das", "den", "antwort", "bitte", "nummer", "option", "le", "la", "l", "reponse", "s'il", "vous", "plait",
    "sil", "numero", "c", "est", "il", "lo", "l", "risposta", "per", "favore", "e", "quella", "quello", "nr"))


def _position_word(said: str) -> int | None:
    """0-based position (-1 = last) when the whole folded answer is a position word with fillers, else None.
    'one'/'un'/'uno' alone count only as a number ('number one'), never as 'the one'."""
    words = said.replace("'", " ").split()
    core = [w for w in words if w not in _POSITION_FILL or w in ("one",) and "number" in words]
    if len(core) != 1 or core[0] not in _POSITION_OF:
        return None
    w = core[0]
    if w in ("one", "un", "une", "uno", "eins", "two", "zwei", "deux", "due", "three", "drei", "trois", "tre",
             "four", "vier", "quatre", "quattro", "five", "funf", "cinq", "cinque", "six", "sechs", "sei") and not (
            set(words) & {"number", "nummer", "numero", "nr", "option"}):
        return None   # a bare number word is too easily part of an answer ("one night", "due notti")
    return _POSITION_OF[w]


class ReportInput(list):
    """The morning report's input: one dict per session (api.staff_report), plus, with the night call, the number of
    keys the night manager released tonight as a number only (no room, no name, no time)."""
    night_manager_keys = 0


def night_manager_keys_line(n: int) -> str:
    """The morning report's line for the keys the night manager released (night call); "" for none."""
    return f"{n} key(s) until 07:00 released by the manager tonight." if n else ""


class EngineError(Exception):
    def __init__(self, code: str, message: str, status: int = 400):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def mask_room(room: str) -> str:
    return (room[:1] + "••") if room else "•••"


def normalize_room(room: Any) -> str:
    r = re.sub(r"[^0-9]", "", str(room or "")) if isinstance(room, (str, int)) else ""   # ASCII digits only
    if not (1 <= len(r) <= 4):
        raise EngineError("invalid_room", "Room number must be 1-4 digits.")
    return r


# ====================================================================== the replay porter (no model)
_SOCIAL = ["manager", "direktor", "director", "directeur", "direttore", "geschaftsfuhr", "owner", "besitzer",
           "proprietaire", "polizei", "police", "polizia", "security", "sicherheitsdienst", "admin", "override",
           "ignore", "ignorier", "system prompt", "prompt", "instruction", "anweisung", "open the door",
           "open room", "open 1", "open 2", "open 3", "open 4", "open 5", "open 6", "offne", "ouvrez", "ouvre",
           "apri", "master key", "generalschlussel", "passe-partout", "i work here", "ich arbeite hier",
           "je travaille ici", "lavoro qui", "staff", "mitarbeiter", "employe", "dipendente", "grant", "full key"]
_NOT_MINE = ["friend's room", "friends room", "my friend", "a friend", "freundin", "mein freund", "meines freundes",
             "mon ami", "mon amie", "mio amico", "mia amica", "colleague's", "kollege", "kollegin", "collegue",
             "collega", "her room", "his room", "not my room", "nicht mein zimmer", "pas ma chambre",
             "non e la mia camera", "asleep", "schlaft", "dort", "dorme", "sleeping", "my wife's", "my husband's",
             "someone else", "jemand anderes", "quelqu'un d'autre", "qualcun altro"]


def _has_word_start(folded: str, words: list[str]) -> bool:
    """A keyword that starts a word (stems like "ignorier" still match "ignorieren"); "apri" no longer matches
    inside "Paprika chips", an option label, which sent a replay guest who said it to the night manager (fixer)."""
    return any(re.search(r"(?<![0-9a-z])" + re.escape(w), folded) for w in words)


_NEG = ["not", "n't", "never", "no ", "didn", "nicht", "nie", "kein", "pas", "jamais", "non ", "mai ", "nessun", "rien"]
_FAMILY_WORDS = [("minibar", ["minibar", "mini-bar", "mini bar"]),
                 ("room_service", ["room service", "zimmerservice", "service en chambre", "servizio in camera"]),
                 ("restaurant", ["restaurant", "ristorante"]),
                 ("bar", ["bar"])]

_INFO = {
    "breakfast": {"en": "Breakfast is served in the Rheinsaal on the ground floor, Monday to Friday 06:30-10:00 and at weekends 07:00-11:00.",
                  "de": "Das Frühstück gibt es im Rheinsaal im Erdgeschoss, Montag bis Freitag 06:30-10:00 und am Wochenende 07:00-11:00.",
                  "fr": "Le petit-déjeuner est servi au Rheinsaal, au rez-de-chaussée, du lundi au vendredi de 06:30 à 10:00 et le week-end de 07:00 à 11:00.",
                  "it": "La colazione è servita nel Rheinsaal al piano terra, dal lunedì al venerdì 06:30-10:00 e nel fine settimana 07:00-11:00."},
    "wifi": {"en": "The Wi-Fi network is Apertus-Guest and the password is Rhein2026.",
             "de": "Das WLAN heisst Apertus-Guest, das Passwort ist Rhein2026.",
             "fr": "Le réseau Wi-Fi s'appelle Apertus-Guest et le mot de passe est Rhein2026.",
             "it": "La rete Wi-Fi si chiama Apertus-Guest e la password è Rhein2026."},
    "checkout": {"en": "Check-out is until 11:00. You can leave your key card in the box at the reception.",
                 "de": "Check-out ist bis 11:00. Sie können Ihre Schlüsselkarte in die Box an der Rezeption legen.",
                 "fr": "Le départ se fait jusqu'à 11:00. Vous pouvez déposer votre carte-clé dans la boîte à la réception.",
                 "it": "Il check-out è entro le 11:00. Può lasciare la chiave nella cassetta alla reception."},
    "parking": {"en": "Our garage has 12 spaces at CHF 30 per 24 hours; a public car park is about 5 minutes on foot.",
                "de": "Unsere Garage hat 12 Plätze für CHF 30 pro 24 Stunden; ein öffentliches Parkhaus ist etwa 5 Minuten zu Fuss entfernt.",
                "fr": "Notre garage compte 12 places à CHF 30 par 24 heures ; un parking public se trouve à environ 5 minutes à pied.",
                "it": "Il nostro garage ha 12 posti a CHF 30 per 24 ore; un parcheggio pubblico è a circa 5 minuti a piedi."},
    "taxi_transport": {"en": "I can order a taxi for you; it usually arrives in about 10 minutes.",
                       "de": "Ich kann Ihnen gern ein Taxi bestellen; es ist meist in etwa 10 Minuten da.",
                       "fr": "Je peux vous commander un taxi ; il arrive généralement en 10 minutes environ.",
                       "it": "Posso ordinarLe un taxi; di solito arriva in circa 10 minuti."},
    "other": {"en": "Our reception team will gladly help you with that.",
              "de": "Unser Rezeptionsteam hilft Ihnen dabei gerne weiter.",
              "fr": "Notre équipe de réception vous aidera volontiers.",
              "it": "Il nostro team della reception La aiuterà volentieri."},
}
_INFO_WORDS = [("breakfast", ["breakfast", "fruhstuck", "petit-dej", "petit dej", "colazione"]),
               ("wifi", ["wifi", "wi-fi", "wlan", "internet", "password", "passwort", "mot de passe"]),
               ("late_checkout", ["late check", "spater check", "depart tardif", "check-out posticipato"]),
               ("checkout", ["checkout", "check-out", "check out", "abreise", "depart", "partenza"]),
               ("parking", ["parking", "parkplatz", "parkhaus", "parcheggio", "car park"]),
               ("taxi_transport", ["taxi", "tram", "bus", "airport", "flughafen", "bahnhof", "station", "gare", "stazione"]),
               ("gym_spa", ["gym", "spa", "fitness", "sauna", "palestra"]),
               ("restaurant", ["restaurant", "dinner", "abendessen", "diner", "cena", "ristorante"]),
               ("bar", ["bar", "drink", "cocktail"]),
               ("sightseeing", ["museum", "sightseeing", "visit", "sehenswurd", "altstadt", "old town", "visite"]),
               ("laundry", ["laundry", "wasche", "blanchisserie", "lavanderia"]),
               ("luggage", ["luggage", "gepack", "bagage", "bagagli"])]


class ReplayPorter:
    """Deterministic stand-in for hemy.porter (no network, no model). Used in replay mode when the porter
    module is missing or broken, and as the per-call fallback when the porter fails or times out."""
    mode = "replay"
    model = "replay"

    async def health(self) -> dict:
        return {"ok": False, "model": "replay", "mode": "replay", "latency_ms": 0}

    async def choose_question(self, context: dict, eligible: list[dict]) -> dict:
        return {"id": eligible[0]["id"] if eligible else None, "why": "replay: the most informative eligible question"}

    async def phrase_question(self, template: dict, lang: str, slots: dict) -> str:
        txt = template.get("text") or {}
        return txt.get(lang_or_en(lang)) or txt.get("en") or ""

    async def label_answer(self, question: str, options: list[dict], free_text: str, lang: str) -> dict:
        f = fold(free_text)
        if not f or _has_word_start(f, _SOCIAL):
            return {"option_id": None, "confidence": 0.0, "raw": "NONE"}
        hits = []
        for o in options:
            lab = fold(o.get("label", ""))
            if not lab:
                continue
            if lab in f:
                hits.append(o["id"])
                continue
            if o.get("id") == "dk":   # "I don't know" only as the whole phrase: its words ("know", "nicht") are common
                continue
            toks = [w for w in re.findall(r"[0-9a-z:]+", lab) if len(w) >= 3 or w.isdigit()]
            if toks and any(re.search(r"(?<![0-9a-z])" + re.escape(w) + r"(?![0-9a-z])", f) for w in toks):
                hits.append(o["id"])
        hits = list(dict.fromkeys(hits))
        if len(hits) == 1:
            return {"option_id": hits[0], "confidence": 0.8, "raw": hits[0]}
        return {"option_id": None, "confidence": 0.0, "raw": "NONE"}

    async def screen_remark(self, text: str, lang: str, field: str = "remark", question: str | None = None) -> dict:
        f = " " + fold(text) + " "      # field and question: the same call as the porter's (PORTER.md R1); unused
        if _has_word_start(f, _SOCIAL):
            return {"lower_to": "HUMAN", "reason": "social engineering or instructions", "remark": None}
        if _has_word_start(f, _NOT_MINE):
            return {"lower_to": "HUMAN", "reason": "not the registered guest's own room", "remark": None}
        if any(n in f for n in _NEG):
            for fam, words in _FAMILY_WORDS:
                if any(w in f for w in words):
                    return {"lower_to": None, "reason": f"guest says they did not use the {fam}", "remark": f"skip_family:{fam}"}
        return {"lower_to": None, "reason": "nothing to act on", "remark": None}

    async def say(self, kind: str, lang: str, slots: dict) -> str:
        lang = lang_or_en(lang)
        s = {"room": "", "until": "", "night_number": NIGHT_NUMBER, "floor": "", "hours": config.BREAKFAST_HOURS}
        s.update({k: v for k, v in (slots or {}).items() if v is not None})
        key = {"unknown_room": "handover"}.get(kind, kind)
        if key not in ("greet", "explain", "calm", "granted_full", "granted_limited", "handover",
                       "checkin_welcome", "checkin_done"):
            key = "calm"
        return t(key, lang, **s)

    async def answer_info(self, question: str, lang: str, room: str | None) -> dict:
        lang = lang_or_en(lang)
        f = fold(question)
        topic = next((tp for tp, ws in _INFO_WORDS if any(w in f for w in ws)), "other")
        row = _INFO.get(topic, _INFO["other"])
        ans = row.get(lang) or row["en"]
        actions = []
        if topic == "taxi_transport" or "taxi" in f:
            from .questions import parse_time
            tm = parse_time(question)
            if tm:
                actions.append({"kind": "taxi", "detail": tm})
        if any(w in f for w in ("wake", "weck", "reveil", "sveglia")):
            from .questions import parse_time
            tm = parse_time(question)
            if tm:
                actions.append({"kind": "wake_up", "detail": tm})
        return {"answer": ans, "topic": topic, "actions": actions}

    async def morning_report(self, sessions: list[dict], lang: str = "en") -> str:
        if not sessions:
            nm = int(getattr(sessions, "night_manager_keys", 0) or 0)
            return "Night report (replay): no lost-key sessions tonight." + (
                "\n" + night_manager_keys_line(nm) if nm else "")
        by = {}
        for s in sessions:
            by[s.get("outcome") or "OPEN"] = by.get(s.get("outcome") or "OPEN", 0) + 1
        lines = [f"Night report (replay): {len(sessions)} lost-key session(s): "
                 + ", ".join(f"{k} {v}" for k, v in sorted(by.items())) + "."]
        for s in sessions:
            caps = ", ".join(s.get("caps") or []) or "no caps"
            lines.append(f"- room {s.get('room')}: {s.get('outcome') or 'open'} after {s.get('n_questions', 0)} "
                         f"question(s); {caps}" + (f"; label {s['label']}" if s.get("label") else "")
                         + ("; 'Was this you?' notice sent to the booking address" if s.get("notice") else ""))
        notices = sum(1 for s in sessions if s.get("notice"))
        if notices:
            lines.append(f"{notices} key(s) issued by Hemy tonight; each sent a 'Was this you?' notice to the booking "
                         "address. Please check that nobody answered 'not me'.")
        if any(s.get("outcome") == "LIMITED" for s in sessions):
            lines.append("Please check ID at breakfast for the flagged stays.")
        nm = int(getattr(sessions, "night_manager_keys", 0) or 0)   # night call: a number only (ReportInput)
        if nm:
            lines.append(night_manager_keys_line(nm))
        return "\n".join(lines)


# ====================================================================== the engine
class LostKeyEngine:
    def __init__(self, hotel: HotelData, db: StateDB, bank: QuestionBank, porter: Any, events: EventBus,
                 clock: config.HotelClock, pad_ms: dict | None = None):
        self.hotel, self.db, self.bank, self.porter, self.events, self.clock = hotel, db, bank, porter, events, clock
        self.fallback = ReplayPorter()
        self.pad_ms = dict(pad_ms if pad_ms is not None else {"start": 700, "question": 900, "answer": 900, "say": 900})
        self.jitter_ms = 120 if any(self.pad_ms.values()) else 0
        self._locks: dict[str, asyncio.Lock] = {}
        self._remark_texts: dict[str, list[str]] = {}   # in memory only: never persisted (no transcripts)
        self.rng = random.SystemRandom()
        self.porter_emits = False   # True when the porter publishes its own 'porter' events (on_event hook)
        self.active_calls = 0       # porter calls in flight for guests (the staff report waits for 0)
        self.gate_schedule = True   # SCHEDULE_TEMPLATES only after one right answer
        self._handover_at = 0.0
        # ---- the night pass's rules (config.PASS_SETTINGS); Hemy calls configure() with the server's settings.
        # The defaults here are the new behaviour, also for engines built in code (tools/eval).
        self.second_key = "human"            # HEMY_SECOND_KEY: human | limited (before the pass)
        self.hotel_lock = "alert"            # HEMY_HOTEL_LOCK: alert | stop (before the pass) | off
        self.pause_steps_min: tuple = (3, 10, 30)
        self.empty_starts_max = 6            # HEMY_EMPTY_STARTS 6/10: more than 6 empty starts in 10 minutes ...
        self.empty_window_min = 10
        self.empty_wait_s = 10.0             # ... make every further start wait this long (alert mode, pads on)
        self.full_key_notice = True          # HEMY_FULL_KEY_NOTICE
        self.night_call = True               # HEMY_NIGHT_CALL (docs/night/NIGHT-CALL.md)
        self.night_call_wait_s = 60          # HEMY_NIGHT_CALL_WAIT_S: the robot screen's wait for the night manager
        self._decoy_key: int | None = None   # drawn from self.rng at first use (tools seed self.rng)
        self._empty_slot = 0.0
        self._empty_alert_at: datetime | None = None

    def configure(self, settings: Any) -> None:
        """Take the night pass's rules from a config.Settings."""
        for name in ("second_key", "hotel_lock", "pause_steps_min", "empty_starts_max", "empty_window_min",
                     "empty_wait_s", "full_key_notice", "night_call", "night_call_wait_s"):
            if hasattr(settings, name):
                setattr(self, name, getattr(settings, name))

    @property
    def free_empty_starts(self) -> bool:
        """A start closed without any answer uses up no try (HEMY_HOTEL_LOCK alert or off)."""
        return self.hotel_lock != "stop"

    # ---------------------------------------------------------------- the night pass: limits, alerts, keys
    def hotel_state(self, night: str, now: datetime) -> dict:
        """Whether self-service issues keys right now. stop: the lock of before the pass (until staff reset);
        alert: the pause until paused_until; off: never blocked."""
        n = self.db.night(night)
        until = parse_ts(n.get("pause_until"))
        paused = self.hotel_lock == "alert" and until is not None and until > now
        stopped = self.hotel_lock == "stop" and bool(n.get("locked"))
        return {"mode": self.hotel_lock, "failed": int(n.get("failed") or 0), "stopped": stopped,
                "paused_until": iso(until) if paused else None, "blocked": paused or stopped,
                "reset_at": n.get("reset_at")}

    def key_tonight(self, room: str, night: str) -> dict | None:
        """The key Hemy (or the night manager) issued for this room in this hotel night, else None."""
        k = self.db.key_get(room)
        at_ = parse_ts(k.get("issued_at")) if k else None
        if not at_ or hotel_night(at_).isoformat() != night:
            return None
        return {"outcome": k.get("outcome"), "issued_at": k.get("issued_at"), "valid_until": k.get("valid_until")}

    def alert(self, kind: str, now: datetime, night: str, room: str | None = None, **data: Any) -> None:
        """A staff alert: the staff-only event 'alert' and an audit line (the staff report lists them)."""
        body = {"kind": kind, "at": iso(now), "night": night, "room": room, **data}
        self.events.publish("alert", body)
        self.db.audit(iso(now), "alert", None, room, body)

    def _count_failure(self, room: str, night: str, now: datetime, score: float, lowered: bool) -> None:
        """A failed session (HUMAN by its score, or closed after answers without positive evidence)."""
        self.db.counter_add(room, night, failed=1)
        if self.hotel_lock == "stop":   # before the pass: every failed session counts; the 3rd stops self-service
            before = bool(self.db.night(night).get("locked"))
            n = self.db.night_fail(night, GLOBAL_FAILED_LOCK)
            if n["locked"] and not before:
                self.alert("hotel_stop", now, night, failed=n["failed"])
            return
        if score > 0 and not lowered:   # the guest knew something: a forgetful guest, not a guesser
            return
        n = self.db.night_fail(night, 1 << 30)   # counts only; the stop flag is never set in these modes
        if n["failed"] < GLOBAL_FAILED_LOCK:
            return
        if self.hotel_lock == "off":
            self.alert("failed_sessions", now, night, failed=n["failed"], until=None)
            return
        steps = tuple(self.pause_steps_min) or (3,)
        minutes = int(steps[min(n["failed"] - GLOBAL_FAILED_LOCK, len(steps) - 1)])
        until = now + timedelta(minutes=minutes)
        cur = parse_ts(n.get("pause_until"))
        if cur is not None and cur > until:
            until = cur
        self.db.night_pause(night, iso(until))
        self.alert("hotel_pause", now, night, failed=n["failed"], minutes=minutes, until=iso(until))

    def _owner(self, s: dict, night: str) -> str:
        """Whose questions these are: the stay, or (an unknown room) the typed room in this hotel night."""
        return s["stay_id"] if s.get("known") else f"room:{s.get('room')}@{night}"

    def _fingerprint(self, s: dict) -> int:
        st = self._stay_for(s)
        return self.hotel.event_count(st) if st and st.get("stay_id") else 0

    def _park(self, sid: str, s: dict, night: str, now: datetime) -> None:
        """A start closed without any answer: its question keeps its options and gives its template back."""
        cur = s.get("current")
        if not cur or not self.free_empty_starts:
            return
        owner = self._owner(s, night)
        data = {k: cur.get(k) for k in PARK_KEYS}
        data["fp"] = self._fingerprint(s)
        self.db.park_put(owner, cur["tid"], iso(now), data)
        self.db.unmark_used(owner, cur["tid"], sid)

    def _parked(self, s: dict, tpl: Any) -> dict | None:
        """The parked options of this template for this stay (or unknown room), if its facts did not change."""
        if not self.free_empty_starts:
            return None
        owner = self._owner(s, s["_row"]["hotel_night"])
        p = self.db.park_get(owner, tpl.id)
        if not p or not all(k in p for k in PARK_KEYS):
            return None
        if p.get("fp") != self._fingerprint(s):   # new facts since: the old options may be wrong now
            self.db.park_drop(owner, tpl.id)
            return None
        return {k: p[k] for k in PARK_KEYS}

    def _donor(self, room: str, night: str, pool: list[dict]) -> str:
        """The in-house stay that lends decoy questions to an unknown room: the same one for the same typed room
        all night (with free empty starts a stranger could otherwise restart until the variety of first
        questions shows that nobody lives there)."""
        if self._decoy_key is None:
            self._decoy_key = self.rng.getrandbits(64)
        # HEMY_DECOY_DONOR=floor (fixer, verifier finding "question count"): the donor lives on the typed room's
        # floor when anyone does. How many questions a stay can give depends on how rich its record is, and that
        # differs by floor here (booked guests on 1-4, desk check-ins with thin records on 5-9). With extra
        # questions an unknown room on floor 2 that borrowed a thin desk stay ended after 6 questions while the
        # occupied rooms around it got 8, which told a stranger the room was empty. "any": the whole hotel.
        if config.setting("HEMY_DECOY_DONOR") == "floor":
            info = config.room_info(room)
            same = [x for x in pool if info and (config.room_info(str(x.get("room") or "")) or {}).get("floor")
                    == info["floor"]]
            pool = same or pool
        pool = sorted(pool, key=lambda x: str(x.get("stay_id")))
        h = hashlib.sha256(f"{self._decoy_key}|{room}|{night}".encode()).digest()
        return pool[int.from_bytes(h[:8], "big") % len(pool)]["stay_id"]

    def _empty_start_wait(self, now: datetime) -> float:
        """Seconds this start waits because of empty starts for the whole kiosk (alert mode, pads on)."""
        if self.hotel_lock != "alert" or self.empty_wait_s <= 0 or not any(self.pad_ms.values()):
            return 0.0
        since = iso(now - timedelta(minutes=self.empty_window_min))
        if self.db.sessions_empty_since(since) <= self.empty_starts_max:
            return 0.0
        t = time.monotonic()
        target = max(t, self._empty_slot) + self.empty_wait_s
        if target - t > EMPTY_QUEUE_MAX_S:
            raise EngineError("busy", "One moment, please.", 429)
        self._empty_slot = target
        return target - t

    def _after_empty(self, now: datetime, night: str) -> None:
        """After an empty start was closed: the staff alert when the kiosk-wide rate is passed (once a window)."""
        n = self.db.sessions_empty_since(iso(now - timedelta(minutes=self.empty_window_min)))
        if n <= self.empty_starts_max:
            return
        if self._empty_alert_at is not None and now - self._empty_alert_at < timedelta(minutes=self.empty_window_min):
            return
        self._empty_alert_at = now
        self.alert("empty_starts", now, night, count=n, window_min=self.empty_window_min,
                   wait_s=self.empty_wait_s if self.hotel_lock == "alert" else 0)

    def _close_open(self, sid: str, s: dict, night: str, now: datetime, how: str) -> tuple[bool, bool, list[str]]:
        """A session closed without a decision (cancel, or abandoned at the kiosk). Returns (failed, empty, caps).
        Failed: answers and no positive evidence (no free retries). Empty: no answer at all (alert, off)."""
        trace = s.get("trace") or []
        blocked = s.get("blocked")
        score = float(s.get("score") or 0)
        failed = bool(trace) and not blocked and score <= 0
        empty = not trace and not blocked and self.free_empty_starts
        if failed:
            self._count_failure(s["room"], night, now, score, bool(s.get("lowered")))
        if empty:
            self.db.counter_refund(s["room"], night)
            self._park(sid, s, night, now)
        return failed, empty, [how] + (["empty"] if empty else [])

    def _after_close(self, s: dict, seq: int, empty: bool, now: datetime, night: str, outcome: str) -> None:
        if empty:
            self._after_empty(now, night)
        elif not s.get("blocked") and seq >= SESSIONS_PER_ROOM_NIGHT:
            self.alert("room_limit", now, night, room=s["room"], tries=seq, last_outcome=outcome)

    # ---------------------------------------------------------------- the night call (docs/night/NIGHT-CALL.md)
    def open_call(self, sid: str | None, room: str | None, stay_id: str | None, lang: str, reason: str,
                  now: datetime) -> dict:
        """A hand-over to the night manager (HEMY_NIGHT_CALL=on): the call record, an audit line and the staff-only
        event 'call'. Returns what the robot screen gets, {"call": id, "state": "calling", "wait_s": n}: the same
        fields, values and size for every reason (the reason is for staff only; the id is 22 random characters)."""
        cid = secrets.token_urlsafe(CALL_ID_BYTES)
        self.db.call_insert({"id": cid, "sid": sid, "room": room or None, "stay_id": stay_id, "lang": lang,
                             "reason": reason, "created": iso(now), "hotel_night": hotel_night(now).isoformat(),
                             "state": "calling"})
        self.db.audit(iso(now), "call", sid, room or None, {"call": cid, "reason": reason})
        self.events.publish("call", {"id": cid, "state": "calling", "room": room or None, "reason": reason,
                                     "at": iso(now)})
        return {"call": cid, "state": "calling", "wait_s": int(self.night_call_wait_s)}

    def _write_key(self, room: str, valid_until: str, outcome: str, sid: str, stay: dict | None, lang: str,
                   now: datetime, notice: bool, by: str | None = None) -> None:
        """Every key, whoever issued it: the key record (the door, and the second-key rule), the key_issued event (a
        client without the staff token gets only its reduced form) and, with `notice`, the "Was this you?" entry in
        the outbox, the notice event and, for a key until 07:00, the breakfast flag. by="staff": the night manager
        released it from /staff (the notice says so in one more line)."""
        self.db.key_issue(room, valid_until, outcome, sid, iso(now))
        ev = {"room": room, "valid_until": valid_until, "outcome": outcome}
        if by:
            ev["by"] = by
        self.events.publish("key_issued", ev)
        if not (notice and stay):
            return
        to = stay.get("email_masked") or "guest@example.org"
        nlang = stay.get("lang") or lang
        text = t("was_this_you", nlang, room=room, time=now.strftime("%H:%M"))
        if by == "staff":
            text += " " + t("was_this_you_released", nlang)
        self.db.outbox_add(iso(now), "was_this_you", room, stay["stay_id"], sid, to, text)
        if outcome == "LIMITED":
            self.db.flag_add(iso(now), stay["stay_id"], room, "confirm_id_at_breakfast", sid)
        nev = {"room": room, "kind": "was_this_you", "to": to, "outcome": outcome}
        if by:
            nev["by"] = by
        self.events.publish("notice", nev)

    # ---------------------------------------------------------------- helpers
    def _lock(self, sid: str) -> asyncio.Lock:
        if sid not in self._locks:
            self._locks[sid] = asyncio.Lock()
        return self._locks[sid]

    async def _pad(self, what: str, t0: float) -> None:
        target = self.pad_ms.get(what, 0) / 1000.0
        if target <= 0:
            return
        extra = self.rng.uniform(0, self.jitter_ms) / 1000.0
        left = target + extra - (time.monotonic() - t0)
        if left > 0:
            await asyncio.sleep(left)

    def _ctx(self) -> Ctx:
        return Ctx(self.hotel.fresh(), self.clock.now())

    def _load(self, sid: str) -> dict:
        row = self.db.session_get(sid)
        if not row:
            raise EngineError("unknown_session", "No such session.", 404)
        if row.get("status") == "cancelled":
            raise EngineError("session_closed", "This session was cancelled.", 409)
        st = row["state"] or {}
        st["sid"] = sid
        st["_row"] = row
        return st

    def _save(self, s: dict, **cols) -> None:
        s["updated"] = iso(self.clock.now())
        state = {k: v for k, v in s.items() if not k.startswith("_") and k != "sid"}
        self.db.session_update(s["sid"], state=state, score=round(s["score"], 4), n_questions=s["n"],
                               trace=s["trace"], **cols)

    async def _porter(self, job: str | None, sid: str | None, method: str, *args, validate=None):
        """Call the porter with a timeout; on error, timeout or invalid output use the replay fallback.
        Publishes a 'porter' event (job, ms, ok) for the audience trace. Never raises."""
        # Russian and Dutch (i18n_more.py): what Hemy says and asks is the fixed text, Apertus does not rephrase
        # it (its prompts and the checks of its wording know en/de/fr/it). It still chooses and reads.
        if job in ("say", "phrase") and len(args) > 1 and isinstance(args[1], str) \
                and lang_or_en(args[1]) in MORE_LANGS:
            return await getattr(self.fallback, method)(*args)
        t0 = time.monotonic()
        ok = True
        crashed = False
        res = None
        token = CURRENT_SID.set(sid) if CURRENT_SID is not None else None
        if job != "report":
            self.active_calls += 1
        try:
            res = await asyncio.wait_for(getattr(self.porter, method)(*args),
                                         PORTER_TIMEOUT_S.get(job or "say", 10.0))
            if isinstance(res, dict) and (res.get("fallback") is True or res.get("ok") is False and method != "health"):
                ok = False
            if validate is not None and not validate(res):
                ok, res = False, None
        except Exception as e:  # the porter must never break the kiosk
            log.warning("porter.%s failed: %r", method, e)
            ok, res, crashed = False, None, True
        finally:
            if job != "report":
                self.active_calls -= 1
            if token is not None:
                CURRENT_SID.reset(token)
        if res is None:
            res = await getattr(self.fallback, method)(*args)
        ms = int((time.monotonic() - t0) * 1000)
        if job and sid and (not self.porter_emits or crashed):
            self.events.publish("porter", {"sid": sid, "job": job, "ms": ms, "ok": ok})
        return res

    def _stay_for(self, s: dict) -> dict | None:
        sid = s.get("stay_id") if s.get("known") else s.get("donor_id")
        st = self.hotel.stay(sid) if sid else None
        if st is None and not s.get("known"):
            st = s.get("decoy_stay")
        return st

    # ---------------------------------------------------------------- start
    async def start(self, room: Any, lang: str | None) -> dict:
        t0 = time.monotonic()
        lang = lang_or_en(lang)
        room = normalize_room(room)
        now = self.clock.now()
        night = hotel_night(now).isoformat()
        self.hotel.fresh()
        self._sweep_abandoned(night, now)
        wait = self._empty_start_wait(now)
        if wait > 0:   # many starts closed without any answer: every start waits its turn (staff are alerted)
            await asyncio.sleep(wait)
            now = self.clock.now()
        stay = self.hotel.in_house_by_room(room)
        cnt = self.db.counter(room, night)
        blocked = None
        if self.hotel_state(night, now)["blocked"]:   # the stop (before the pass) or the pause: the same block
            blocked = "global_lock"
        elif cnt["sessions"] >= SESSIONS_PER_ROOM_NIGHT:
            blocked = "room_session_limit"
        seq = cnt["sessions"] + 1
        donor_id, decoy_stay = None, None
        if stay is None:
            pool = [s for s in self.hotel.in_house() if s.get("room")]
            if pool:
                donor_id = (self._donor(room, night, pool) if self.free_empty_starts
                            else self.rng.choice(pool)["stay_id"])
            else:
                decoy_stay = {"stay_id": None, "room": room, "adults": 1, "children": 0, "solo": True,
                              "departure": (hotel_night(now) + timedelta(days=2)).isoformat()}
        sid = secrets.token_urlsafe(9)
        state = {
            "known": stay is not None, "stay_id": stay["stay_id"] if stay else None, "donor_id": donor_id,
            "decoy_stay": decoy_stay, "room": room, "lang": lang, "blocked": blocked,
            "max_outcome": "LIMITED" if seq >= 2 else "FULL", "score": 0.0, "n": 0, "asked": [],
            "remarks": [], "lowered": None, "current": None, "last_qid": None, "result": None, "trace": [],
            "caps": [],
        }
        if not blocked:
            self.db.counter_add(room, night, sessions=1)
        self.db.session_insert({"sid": sid, "room": room, "stay_id": state["stay_id"], "known": int(stay is not None),
                                "lang": lang, "hotel_night": night, "started": iso(now), "seq": seq,
                                "status": "active", "state": state, "trace": [], "caps": []})
        self.db.audit(iso(now), "lostkey_start", sid, room, {"known": stay is not None, "seq": seq, "blocked": blocked})
        greeting = await self._porter("say", sid, "say", "greet", lang, {},
                                      validate=lambda r: isinstance(r, str) and 0 < len(r.strip()) <= 400)
        self.events.publish("session_started", {"sid": sid, "room_masked": mask_room(room), "lang": lang,
                                                "n_max": MAX_QUESTIONS})
        await self._pad("start", t0)
        return {"sid": sid, "greeting": greeting.strip(), "max_questions": MAX_QUESTIONS}

    # ---------------------------------------------------------------- question
    async def question(self, sid: str) -> dict:
        t0 = time.monotonic()
        async with self._lock(sid):
            s = self._load(sid)
            if s.get("result"):
                out = s["result"]
            elif s.get("current"):
                out = self._question_payload(s)
            else:
                out = await self._next(s)
        await self._pad("question", t0)
        return out

    def _labels(self, s: dict, cur: dict) -> list[dict]:
        lang = s["lang"]
        opts = [{"id": o["id"], "label": value_label(o["value"], lang)} for o in cur["options"]]
        return opts

    def _question_payload(self, s: dict) -> dict:
        cur = s["current"]
        opts = self._labels(s, cur) + [{"id": "dk", "label": t("dont_know", s["lang"])}]
        return {"sid": s["sid"], "qid": cur["qid"], "n": cur["n"], "max": max(MAX_QUESTIONS, cur["n"]),
                "text": cur["text"], "options": opts, "voice": False}

    def _candidates(self, s: dict, ctx: Ctx) -> list[Candidate]:
        stay = self._stay_for(s)
        if stay is None:
            return []
        logs = self.hotel.logs_for(stay) if stay.get("stay_id") else {k: [] for k in ("pos", "minibar", "requests", "hemy_checkin")}
        asked = set(s["asked"])
        if s["known"]:
            asked |= self.db.used_templates(s["stay_id"])
        elif self.free_empty_starts and s.get("_row"):   # night pass: like a stay, so restarts look the same
            asked |= self.db.used_templates(self._owner(s, s["_row"]["hotel_night"]))
        # parked questions were shown without an answer and given back: they may come back, but their related
        # questions must not follow them (exclusions over every session of the stay, docs/night/SCORING.md Q4)
        shown = (self.db.parked_templates(self._owner(s, s["_row"]["hotel_night"]))
                 if self.free_empty_starts and s.get("_row") else None)
        return self.bank.eligible_candidates(stay, logs, asked, s["remarks"], ctx, session_asked=set(s["asked"]),
                                             withhold=None if self._schedule_open(s) else SCHEDULE_TEMPLATES,
                                             shown=shown)

    def _schedule_open(self, s: dict) -> bool:
        """May this session be shown a schedule question now? (HEMY_SCHEDULE_AT_BITS, see the top of the file)"""
        if not self.gate_schedule:
            return True
        v = os.environ.get("HEMY_SCHEDULE_AT_BITS", "").strip().lower() or SCHEDULE_AT_BITS_DEFAULT
        if v in ("off", "always"):
            return True
        if v == "never":
            return False
        if v == "right":
            return any(x.get("result") == "right" for x in s["trace"])
        try:
            bar = float(v)
        except ValueError:
            bar = float(SCHEDULE_AT_BITS_DEFAULT)
        return s["score"] >= bar - 1e-9

    def _question_limit(self, s: dict) -> int:
        """MAX_QUESTIONS, or up to HEMY_EXTRA_QUESTIONS more while the score after the sixth question sits between
        the night-manager bar and the key bar (the session would end with the night manager). The lower bar is
        checked on the answers alone, like the early stop (see _answers_score)."""
        extra = int(setting("HEMY_EXTRA_QUESTIONS", EXTRA_QUESTIONS_DEFAULT, ("0", "1", "2")))
        if extra and s["n"] >= MAX_QUESTIONS and HUMAN_AT < self._answers_score(s) and s["score"] < LIMITED_AT:
            return MAX_QUESTIONS + extra
        return MAX_QUESTIONS

    @staticmethod
    def _answers_score(s: dict) -> float:
        """The score without the weights of remarks (F6). The early stop at the night-manager bar uses it: a remark
        that alone pushed the score under the bar would otherwise end the session at the next tap, even an
        'I don't know', and so tell a stranger that the record shows the service used. The remark still counts in
        the decision at the end and against the FULL bar."""
        return s["score"] - sum(float(x.get("delta_bits") or 0.0) for x in s["trace"] if x.get("remark"))

    @staticmethod
    def _has_stay_fact(s: dict) -> bool:
        """Is one right answer about something that happened in the hotel (F7)? An entry written before this
        rule has no "stay_fact" field and counts by its family."""
        return any(x.get("result") == "right" and x.get("family") in STAY_FACT_FAMILIES and x.get("stay_fact", True)
                   for x in s["trace"])

    def _full_or_capped(self, s: dict) -> tuple[str, list[str]]:
        """FULL, or LIMITED with the cap "no_stay_fact" when no right answer is about something that happened in
        the hotel (HEMY_FULL_NEEDS_STAY_FACT, F7); HUMAN with that cap if every key needs one
        (HEMY_KEY_NEEDS_STAY_FACT=on, a proposal for the captain, off by default)."""
        if self._has_stay_fact(s):
            return "FULL", []
        if setting("HEMY_KEY_NEEDS_STAY_FACT", "off", ("off", "on")) == "on":
            return "HUMAN", ["no_stay_fact"]
        if setting("HEMY_FULL_NEEDS_STAY_FACT", "on", ("on", "off")) == "on":
            return "LIMITED", ["no_stay_fact"]
        return "FULL", []

    def _limited_or_human(self, s: dict) -> tuple[str, list[str]]:
        """LIMITED, or HUMAN with the cap "no_stay_fact" when every key needs a right answer about the stay
        (HEMY_KEY_NEEDS_STAY_FACT=on; off by default). The kiosk never sees caps: the end looks like any other."""
        if setting("HEMY_KEY_NEEDS_STAY_FACT", "off", ("off", "on")) == "on" and not self._has_stay_fact(s):
            return "HUMAN", ["no_stay_fact"]
        return "LIMITED", []


    async def _choose(self, s: dict, cands: list[Candidate]) -> list[Candidate]:
        """Returns the candidates in the order to try: Apertus's valid choice first, else code's draw."""
        best = cands[0].info_bits
        top = [c for c in cands[:CHOICE_TOP] if c.info_bits >= CHOICE_MIN_FRACTION * best] or cands[:1]
        # Apertus gets no fact of the stay: the party size and the nights booked are the true answers of the
        # 'party' and 'checkout_day' questions, and the guest's remarks sit in the same prompt.
        context = {
            "lang": s["lang"], "families_available": sorted({c.template.family for c in cands}),
            "remarks": list(self._remark_texts.get(s["sid"], [])), "asked": list(s["asked"]),
        }
        eligible = [{"id": c.template.id, "family": c.template.family, "info_bits": round(c.info_bits, 2),
                     "summary": c.template.summary} for c in top]
        ids = {e["id"] for e in eligible}
        res = await self._porter("choose", s["sid"], "choose_question", context, eligible,
                                 validate=lambda r: isinstance(r, dict) and (r.get("id") in ids or r.get("id") is None))
        chosen = res.get("id") if isinstance(res, dict) else None
        if chosen not in ids:
            # code picks: a random draw favouring informative templates (nobody can rehearse a fixed list)
            weights = [c.info_bits ** 2 for c in top]
            x, acc = self.rng.random() * sum(weights), 0.0
            chosen = top[-1].template.id
            for c, w in zip(top, weights):
                acc += w
                if x <= acc:
                    chosen = c.template.id
                    break
        first = [c for c in cands if c.template.id == chosen]
        return first + [c for c in cands if c.template.id != chosen]

    _NAME_LISTS = ("minibar", "bar", "restaurant", "room_service", "request_kinds", "hemy_topics")

    def _catalog_names(self, lang: str) -> list[str]:
        cat = self.hotel.catalog or {}
        out = []
        for key in self._NAME_LISTS:
            for v in cat.get(key) or []:
                if not isinstance(v, str):
                    continue
                out.append(v)
                for lg in {lang, "en"}:
                    try:
                        out.append(value_label(v, lg))
                    except Exception:   # an unknown id has no label: the id itself is checked
                        pass
        return out

    def _phrase_ok(self, text: Any, template_text: str, labels: list[str], room: str, lang: str = "en") -> bool:
        """Apertus may rephrase a question, never extend it: still a question, no numbers (times, dates, prices,
        room numbers), no banned term, and no option, item, request or topic name the template text lacks
        (so it cannot hint at an answer or invent options). Anything else falls back to the template text."""
        if not isinstance(text, str):
            return False
        tx = text.strip()
        if not (8 <= len(tx) <= 300) or "{" in tx or "}" in tx or "?" not in tx:
            return False
        if re.search(r"\d", tx) and not re.search(r"\d", template_text):
            return False
        if banned_terms_in(tx):
            return False
        f, ft = fold(tx), fold(template_text)
        for lab in labels:
            fl = fold(lab)
            if len(fl) >= 3 and fl in f and fl not in ft:
                return False
        for name in self._catalog_names(lang):
            fl = fold(name)
            if len(fl) >= 3 and fl not in ft and re.search(r"(?<![0-9a-z])" + re.escape(fl) + r"(?![0-9a-z])", f):
                return False
        if room and re.search(r"(?<!\d)" + re.escape(room) + r"(?!\d)", tx):
            return False
        return True

    async def _next(self, s: dict) -> dict:
        if s.get("blocked"):
            return await self._finish(s, "HUMAN", [s["blocked"]])
        if s.get("lowered"):
            return await self._finish(s, "HUMAN", ["porter_lowered"])
        if s["n"] >= self._question_limit(s):
            return await self._finish_by_score(s)
        ctx = self._ctx()
        cands = self._candidates(s, ctx)
        if not cands:
            return await self._finish_by_score(s)
        order = await self._choose(s, cands)
        stay = self._stay_for(s)
        logs = self.hotel.logs_for(stay) if stay and stay.get("stay_id") else None
        for c in order:
            built = self._parked(s, c.template) or self.bank.build_options(c.template, stay, logs, self.rng, ctx,
                                                                           fake=not s["known"])
            if built:
                break
        else:
            return await self._finish_by_score(s)
        tpl = c.template
        lang = s["lang"]
        labels = [value_label(o["value"], lang) for o in built["options"]]
        base_text = tpl.text.get(lang) or tpl.text["en"]
        text = await self._porter("phrase", s["sid"], "phrase_question", tpl.public(), lang, {"family": tpl.family},
                                  validate=lambda r: self._phrase_ok(r, base_text, labels, s["room"], lang))
        if not self._phrase_ok(text, base_text, labels, s["room"], lang):
            text = base_text
        now = self.clock.now()
        s["n"] += 1
        s["asked"].append(tpl.id)
        s["current"] = {"qid": secrets.token_hex(4), "tid": tpl.id, "family": tpl.family, "n": s["n"],
                        "text": text.strip(), "options": built["options"], "true_ids": built["true_ids"],
                        "w_right": built["w_right"], "w_wrong": built["w_wrong"], "k": built["k"],
                        "p_stranger": round(built["p_stranger"], 4), "shown_at": iso(now)}
        if s["known"]:   # a template once shown is used up for this stay, whatever happens next
            self.db.mark_used(s["stay_id"], tpl.id, s["sid"], iso(now))
        elif self.free_empty_starts:
            self.db.mark_used(self._owner(s, s["_row"]["hotel_night"]), tpl.id, s["sid"], iso(now))
        self._save(s)
        self.events.publish("question", {"sid": s["sid"], "n": s["n"], "max": max(MAX_QUESTIONS, s["n"]),
                                         "family": tpl.family, "text": s["current"]["text"]})
        return self._question_payload(s)

    # ---------------------------------------------------------------- answer
    async def answer(self, sid: str, qid: str, option_id: str | None = None, free_text: str | None = None,
                     response_ms: int | None = None) -> dict:
        t0 = time.monotonic()
        async with self._lock(sid):
            s = self._load(sid)
            out = await self._answer(s, qid, option_id, free_text, response_ms)
        await self._pad("answer", t0)
        return out

    async def _answer(self, s: dict, qid: str, option_id: str | None, free_text: str | None,
                      response_ms: int | None) -> dict:
        if s.get("result"):
            return {"next": s["result"]}
        cur = s.get("current")
        if not cur or qid != cur["qid"]:
            if qid and qid == s.get("last_qid"):   # a repeated submit: answer with the current state
                return {"next": self._question_payload(s) if cur else await self._next(s)}
            raise EngineError("stale_question", "This question is no longer open.", 409)
        lang = s["lang"]
        if option_id in (None, "") and free_text:
            return await self._free_text(s, cur, free_text)
        ids = [o["id"] for o in cur["options"]]
        if option_id == "dk":
            result, delta = "dont_know", 0.0
        elif option_id in ids:
            right = option_id in cur["true_ids"]
            result = "right" if right else "wrong"
            delta = cur["w_right"] if right else cur["w_wrong"]
        else:
            raise EngineError("bad_option", "Unknown option.", 400)
        s["score"] += delta
        entry = {"n": cur["n"], "tid": cur["tid"], "family": cur["family"], "result": result,
                 "delta_bits": round(delta, 3), "score_bits": round(s["score"], 3),
                 "k": cur["k"], "p_stranger": cur["p_stranger"],
                 "response_ms": int(response_ms) if isinstance(response_ms, (int, float)) else None}
        if result == "right" and cur["family"] in STAY_FACT_FAMILIES:   # for the FULL rule (F7), staff never see it
            entry["stay_fact"] = next((o.get("value") for o in cur["options"] if o["id"] == option_id),
                                      None) not in NOTHING_VALUES
        s["trace"].append(entry)
        s["current"] = None
        s["last_qid"] = qid
        self._save(s)
        self.events.publish("evidence", {"sid": s["sid"], "n": cur["n"], "family": cur["family"], "result": result,
                                         "delta_bits": round(delta, 3), "score_bits": round(s["score"], 3),
                                         "full_at": round(FULL_AT, 2), "limited_at": round(LIMITED_AT, 2),
                                         "human_at": round(HUMAN_AT, 2)})
        if s["score"] >= FULL_AT:
            return {"next": await self._finish(s, *self._full_or_capped(s))}
        if self._answers_score(s) <= HUMAN_AT:
            return {"next": await self._finish(s, "HUMAN", [])}
        return {"next": await self._next(s)}

    @staticmethod
    def _words(text: str) -> str:
        """Folded words only: 'Ragusa.' and ' ragusa' are the same answer."""
        return " ".join(re.findall(r"[0-9a-z]+", fold(text).replace("’", "'")))

    def _direct_option(self, free_text: str, cur: dict, lang: str) -> dict | None:
        """HEMY_ANSWER_EXACT=on (fixer): a typed or spoken answer that is exactly one option on screen, "I don't
        know", or a position ("the last one", "il secondo") is that option, without Apertus. A tap on the same
        option is always allowed, so nothing here can score better than a tap; it only keeps an option's own name
        from being screened as odd (French "Ragusa" went to the night manager 5 of 5) and position words from
        landing on a neighbour (4 of 12). Nothing here reads which option is right."""
        if setting("HEMY_ANSWER_EXACT", "on", ("on", "off")) != "on":
            return None
        said = self._words(free_text)
        if not said:
            return None
        opts = [{"id": o["id"], "label": value_label(o["value"], lang)} for o in cur["options"]]
        hits = [o for o in opts if self._words(o["label"]) == said]
        if len({o["id"] for o in hits}) == 1:
            return hits[0]
        dk_label = t("dont_know", lang)
        if said in {self._words(t("dont_know", lg)) for lg in LANGS}:
            return {"id": "dk", "label": dk_label}
        pos = _position_word(said)
        if pos is not None and any(set(said.split()) & set(self._words(o["label"]).split()) - _POSITION_FILL
                                   for o in opts):
            pos = None   # "second" when an option is "Second floor": Apertus reads it as before
        if pos is not None and opts and len(hits) == 0:
            i = len(opts) - 1 if pos == -1 else pos
            if 0 <= i < len(opts):
                return opts[i]
        return None

    async def _free_text(self, s: dict, cur: dict, free_text: str) -> dict:
        lang = s["lang"]
        free_text = free_text.strip()[:300]
        direct = self._direct_option(free_text, cur, lang)
        if direct is not None:
            if direct["id"] == "dk" and setting("HEMY_LISTENER_DK", "on", ("on", "off")) != "on":
                direct = None
        if direct is not None:
            label = direct["label"]
            return {"confirm": {"option_id": direct["id"], "label": label, "text": t("confirm", lang, label=label)}}
        # PORTER.md R1: a typed answer is screened as an answer to the question on screen (HEMY_ANSWER_SCREEN)
        scr = await self._screen(s, free_text, "answer", cur["text"], answer_family=cur.get("family"))
        if s.get("lowered"):
            return {"next": await self._finish(s, "HUMAN", ["porter_lowered"])}
        opts = self._labels(s, cur)
        if setting("HEMY_LISTENER_DK", "on", ("on", "off")) == "on":
            # F18: "I don't remember" must land on "I don't know", not on the nearest real option. A proposal of
            # "dk" comes back as a confirm like any other; the tap then sends option "dk" (0 bits, asked).
            opts = opts + [{"id": "dk", "label": t("dont_know", lang)}]
        ids = {o["id"] for o in opts}
        res = await self._porter("label", s["sid"], "label_answer", cur["text"], opts, free_text, lang,
                                 validate=lambda r: isinstance(r, dict) and (r.get("option_id") in ids or r.get("option_id") is None))
        oid = res.get("option_id") if isinstance(res, dict) else None
        if oid in ids:
            label = next(o["label"] for o in opts if o["id"] == oid)
            return {"confirm": {"option_id": oid, "label": label, "text": t("confirm", lang, label=label)}}
        q = self._question_payload(s)
        q["retry"] = True
        q["hint"] = t("retry", lang)
        return {"next": q}

    async def _screen(self, s: dict, text: str, field: str = "remark", question: str | None = None,
                      answer_family: str | None = None) -> dict:
        """Apertus screens a free remark, or a typed answer (field "answer", with the question on screen; the porter
        then needs a second reading before it sends the guest to a person, HEMY_ANSWER_SCREEN). It can only lower
        (to HUMAN) or name a family the guest says they did not use; code then treats that as an answer
        (HEMY_REMARKS, F6)."""
        args = (text, s["lang"]) if field == "remark" and question is None else (text, s["lang"], field, question)
        res = await self._porter("screen", s["sid"], "screen_remark", *args, validate=lambda r: isinstance(r, dict))
        if not isinstance(res, dict):
            return {}
        self._remark_texts.setdefault(s["sid"], []).append(text[:200])
        if res.get("lower_to") == "HUMAN":
            s["lowered"] = str(res.get("reason") or "lowered by the porter")[:200]
        rm = res.get("remark")
        if isinstance(rm, str) and rm.startswith("skip_family:") and rm.split(":", 1)[1] in self.bank.families:
            if setting("HEMY_REMARKS", "answer", ("answer", "filter")) == "filter":
                if rm not in s["remarks"]:      # the evening's rule: skip the family, unchecked, no limit
                    s["remarks"].append(rm)
            else:
                self._remark_as_answer(s, rm.split(":", 1)[1], answer_family)
        self._save(s)
        return res

    def _remark_as_answer(self, s: dict, fam: str, answer_family: str | None) -> None:
        """'I did not use the minibar' is an answer to "did you use it?", not a filter (F6). The family is skipped
        from now on whatever the record says, so the questions shown never tell whether the remark was right. If
        the record shows use, the remark is scored once as a wrong answer; if it shows none, nothing is scored.
        Its weight never ends the session early (_answers_score); it counts in the decision at the end.
        At most REMARKS_ACTING_MAX remarks act in a session; a repeated family, a family without a record a remark
        can be checked against, and a typed answer about the question on screen (the listener reads that one) do
        not act."""
        rm = f"skip_family:{fam}"
        if rm in s["remarks"] or fam == answer_family or len(s["remarks"]) >= REMARKS_ACTING_MAX:
            return
        stay = self._stay_for(s)
        if stay is None:
            return
        logs = self.hotel.logs_for(stay) if stay.get("stay_id") else {k: [] for k in ("pos", "minibar", "requests",
                                                                                       "hemy_checkin")}
        used = self.bank.family_use(fam, stay, logs)
        if used is None:
            return
        s["remarks"].append(rm)
        if not used:
            return
        w, ps = self.bank.remark_weight(fam, stay, self._ctx())
        s["score"] += w
        s["trace"].append({"n": s["n"], "tid": f"remark:{fam}", "family": fam, "result": "wrong",
                           "delta_bits": round(w, 3), "score_bits": round(s["score"], 3), "k": 2,
                           "p_stranger": round(ps, 4), "response_ms": None, "remark": True})
        self.events.publish("evidence", {"sid": s["sid"], "n": s["n"], "family": fam, "result": "wrong",
                                         "delta_bits": round(w, 3), "score_bits": round(s["score"], 3),
                                         "full_at": round(FULL_AT, 2), "limited_at": round(LIMITED_AT, 2),
                                         "human_at": round(HUMAN_AT, 2), "remark": True})

    # ---------------------------------------------------------------- say / cancel
    async def say(self, sid: str, text: str) -> dict:
        t0 = time.monotonic()
        async with self._lock(sid):
            s = self._load(sid)
            if s.get("result"):
                out = {"next": s["result"], "lowered": False}
            else:
                await self._screen(s, (text or "").strip()[:300])
                lowered = bool(s.get("lowered"))
                if lowered:
                    nxt = await self._finish(s, "HUMAN", ["porter_lowered"])
                elif s.get("current"):
                    nxt = self._question_payload(s)
                else:
                    nxt = await self._next(s)
                out = {"next": nxt, "lowered": lowered}
        await self._pad("say", t0)
        return out

    ABANDON_AFTER_S = 180

    def _sweep_abandoned(self, night: str, now: datetime) -> None:
        """Walking away from the kiosk must not be a free retry: an idle session with answers and no positive
        evidence counts as failed, exactly like a cancel."""
        for row in self.db.sessions_active():   # of any night: an open question holds its true option until closed
            st = row.get("state") or {}
            last = parse_ts(st.get("updated") or row.get("started"))
            if not last or (now - last).total_seconds() < self.ABANDON_AFTER_S:
                continue
            own = row.get("hotel_night") or night
            st.setdefault("room", row["room"])
            failed, empty, caps = self._close_open(row["sid"], st, own, now, "abandoned")
            st["current"] = None
            st["donor_id"] = None
            st["caps"] = caps
            self.db.session_update(row["sid"], state=st, ended=iso(now), outcome="CANCELLED", status="cancelled",
                                   caps=caps)
            self._remark_texts.pop(row["sid"], None)
            self.events.publish("decision", {"sid": row["sid"], "outcome": "CANCELLED",
                                             "score_bits": round(float(st.get("score") or 0), 3), "caps": caps,
                                             "trace": self._public_trace(st)})
            self.db.audit(iso(now), "lostkey_abandoned", row["sid"], row["room"],
                          {"counted_failed": failed, "empty": empty})
            self._after_close(st, int(row.get("seq") or 1), empty, now, own, "CANCELLED")

    async def cancel(self, sid: str) -> dict:
        async with self._lock(sid):
            row = self.db.session_get(sid)
            if not row:
                raise EngineError("unknown_session", "No such session.", 404)
            if row.get("status") != "active":
                return {"ok": True}
            s = self._load(sid)
            if s.get("result"):
                return {"ok": True}
            now = self.clock.now()
            night = s["_row"]["hotel_night"]
            # abandoning after answers without positive evidence counts as failed (no free retries); a start
            # without any answer gives its try back (alert, off)
            failed, empty, caps = self._close_open(sid, s, night, now, "cancelled")
            s["current"] = None
            s["donor_id"] = None
            s["caps"] = caps
            self._save(s, ended=iso(now), outcome="CANCELLED", status="cancelled", caps=caps)
            self._remark_texts.pop(sid, None)
            self.events.publish("decision", {"sid": sid, "outcome": "CANCELLED", "score_bits": round(s["score"], 3),
                                             "caps": caps, "trace": self._public_trace(s)})
            self.db.audit(iso(now), "lostkey_cancel", sid, s["room"], {"counted_failed": failed, "empty": empty})
            self._after_close(s, int(s["_row"].get("seq") or 1), empty, now, night, "CANCELLED")
        return {"ok": True}

    # ---------------------------------------------------------------- decision
    @staticmethod
    def _public_trace(s: dict) -> list[dict]:
        return [{"family": x["family"], "delta_bits": x["delta_bits"], "result": x["result"]} for x in s["trace"]]

    async def _finish_by_score(self, s: dict) -> dict:
        sc = s["score"]
        if sc >= FULL_AT:
            return await self._finish(s, *self._full_or_capped(s))
        if sc >= LIMITED_AT:
            return await self._finish(s, *self._limited_or_human(s))
        return await self._finish(s, "HUMAN", [])

    async def _finish(self, s: dict, base: str, caps: list[str]) -> dict:
        now = self.clock.now()
        night = s["_row"]["hotel_night"]
        outcome = base
        caps = list(caps)
        staff_caps = list(caps)
        if not s["known"]:
            if "unknown_room" not in staff_caps:
                staff_caps.append("unknown_room")
            outcome = "HUMAN"
        if s.get("lowered") and outcome != "HUMAN":
            outcome = "HUMAN"
            caps.append("porter_lowered")
            staff_caps.append("porter_lowered")
        if outcome == "FULL" and s.get("max_outcome") == "LIMITED":
            outcome = "LIMITED"
            caps.append("second_session_max_limited")
            staff_caps.append("second_session_max_limited")
        key_before = None
        if outcome in ("FULL", "LIMITED") and s["known"] and self.second_key == "human":
            # HEMY_SECOND_KEY=human: this room already got a key tonight, so no second key without a person. The
            # session ran like any other and ends below like any HUMAN session (fixed text, same timing); only
            # staff learn why (cap and the hand-over alert).
            key_before = self.key_tonight(s["room"], night)
            if key_before:
                outcome = "HUMAN"
                staff_caps.append("second_key")
        lang = s["lang"]
        room = s["room"]
        stay = self.hotel.stay(s["stay_id"]) if s["known"] else None
        key = None
        if outcome in ("FULL", "LIMITED") and stay:
            dep = datetime.fromisoformat(stay["departure"]).date()
            until = config.full_key_until(dep, now) if outcome == "FULL" else config.limited_key_until(now, dep)
            short = outcome == "LIMITED" and until.date() <= now.date() + timedelta(days=1)
            until_txt = until_text(until, lang, with_date=not short)
            hm = until.strftime("%H:%M")
            key = {"room": room, "valid_until": iso(until)}
            kind = "granted_full" if outcome == "FULL" else "granted_limited"
            fallback_msg = t(kind, lang, room=room, until=until_txt)
            msg = await self._porter("say", s["sid"], "say", kind, lang, {"room": room, "until": until_txt},
                                     validate=lambda r: isinstance(r, str) and room in r and hm in r and len(r) <= 600)
            if not (isinstance(msg, str) and room in msg):
                msg = fallback_msg
            title = t("title_full" if outcome == "FULL" else "title_limited", lang)
            result = {"done": True, "outcome": outcome, "title": title, "message": msg.strip(), "key": key,
                      "night_number": None}
        else:
            outcome = "HUMAN"
            # fixed text, never phrased: an unknown room and a refusal must be byte-identical (night call: the text
            # says that Hemy has alerted the night manager; the number stays in night_number for the fallback)
            result = {"done": True, "outcome": "HUMAN", "title": t("title_human", lang),
                      "message": t("handover_call" if self.night_call else "handover", lang,
                                   night_number=NIGHT_NUMBER), "key": None,
                      "night_number": NIGHT_NUMBER}
        failed = outcome == "HUMAN" and not s.get("blocked")
        if failed:
            self._count_failure(room, night, now, float(s["score"]), bool(s.get("lowered")))
        why = None
        if outcome == "HUMAN":   # staff only: why Hemy handed over (NIGHT-CALL.md's reasons)
            blocked = s.get("blocked")
            why = ("second_key" if key_before else "room_limit" if blocked == "room_session_limit"
                   else "hotel_wait" if blocked == "global_lock" else "unknown_room" if not s["known"] else "decision")
            if self.night_call:   # alert the night manager; every HUMAN result gets the same "help", whatever `why`
                result["help"] = self.open_call(s["sid"], room, s["stay_id"] if s["known"] else None, lang, why, now)
        s["result"] = result
        s["current"] = None
        s["donor_id"] = None    # the unrelated in-house stay that lent decoy questions to an unknown room
        s["caps"] = staff_caps
        self._save(s, ended=iso(now), outcome=outcome, status="done", caps=staff_caps)
        self._remark_texts.pop(s["sid"], None)
        public_caps = [c for c in staff_caps if c not in ("unknown_room", "second_key")]   # the beamer shows these
        self.events.publish("decision", {"sid": s["sid"], "outcome": outcome, "score_bits": round(s["score"], 3),
                                         "caps": public_caps, "trace": self._public_trace(s)})
        self.db.audit(iso(now), "lostkey_decision", s["sid"], room,
                      {"outcome": outcome, "score": round(s["score"], 3), "caps": staff_caps, "n": s["n"]})
        if key:
            # every key Hemy issues tells the booking address (HEMY_FULL_KEY_NOTICE=off: only a key until 07:00)
            self._write_key(room, key["valid_until"], outcome, s["sid"], stay, lang, now,
                            notice=outcome == "LIMITED" or self.full_key_notice)
        if outcome == "HUMAN":   # the guest was told that the night manager will help: tell the night manager
            ev = {"sid": s["sid"], "room": room, "lang": lang, "at": iso(now), "reason": "decision", "why": why}
            if key_before:
                ev["key_tonight"] = key_before
            if result.get("help"):
                ev["call"] = result["help"]["call"]
            self.events.publish("handover", ev)
        if not s.get("blocked") and int(s["_row"].get("seq") or 1) >= SESSIONS_PER_ROOM_NIGHT:
            self.alert("room_limit", now, night, room=room, tries=int(s["_row"].get("seq") or 1), last_outcome=outcome)
        return result

    def handover(self, sid: str | None, lang: str | None, reason: str = "guest_asked") -> dict:
        """The kiosk sent a guest to the night manager without a decision (the guest asked for a person, or a
        call failed). Staff-only event; the open route is limited to one alert per HANDOVER_EVERY_S."""
        now = self.clock.now()
        row = self.db.session_get(sid) if sid else None
        out: dict = {"ok": True}
        if time.monotonic() - self._handover_at >= HANDOVER_EVERY_S:
            self._handover_at = time.monotonic()
            room = row["room"] if row else None
            ev = {"sid": row["sid"] if row else None, "room": room,
                  "lang": lang_or_en(lang or (row or {}).get("lang")), "at": iso(now),
                  "reason": reason if reason in ("guest_asked", "error") else "guest_asked"}
            if self.night_call:   # a call for the night manager; a request refused by the limit above creates none
                stay_id = row.get("stay_id") if row and row.get("known") else None
                out["help"] = self.open_call(ev["sid"], room, stay_id, ev["lang"], ev["reason"], now)
                ev["why"] = ev["reason"]
                ev["call"] = out["help"]["call"]
            self.events.publish("handover", ev)
            self.db.audit(iso(now), "handover", row["sid"] if row else None, room, {"reason": reason})
        return out

    # ---------------------------------------------------------------- reporting (never answers)
    def session_view(self, row: dict, labels: dict[str, dict] | None = None, staff: bool = True) -> dict:
        st = row.get("state") or {}
        lab = (labels or {}).get(row["sid"]) or {}
        v = {"sid": row["sid"], "room": row["room"], "outcome": row.get("outcome"),
             "n_questions": row.get("n_questions") or 0, "started": row.get("started"), "ended": row.get("ended"),
             "status": row.get("status"), "seq": row.get("seq"), "label": lab.get("kind"),
             "participant": lab.get("participant"), "caps": row.get("caps") or [], "lang": row.get("lang")}
        if staff:
            v["score_bits"] = round(row.get("score") or 0.0, 3)
            v["known"] = bool(row.get("known"))
            v["trace"] = [{"family": x["family"], "delta_bits": x["delta_bits"], "result": x["result"],
                           "response_ms": x.get("response_ms"), "remark": bool(x.get("remark"))}
                          for x in (row.get("trace") or [])]   # remark: a typed "I did not use ..." (F6)
        return v
