"""Rule v1: which language Hemy answers in (docs/voice/VOICE.md, section 4). Pure code, no I/O, no model.

The reference functions `confident`, `suggestions`, `reply_lang_of`, `first_turn` and `settled_turn` were moved here
unchanged from src/tools/voice/rule_replay.py, which now imports them, so the replay of the benchmark files and the
service run the same code. `decide` is the stateful rule of VOICE.md 4.4 (sticky language, locks, pending switch).
The text checks of 4.2 (G2 decoding sanity, G3 content-free turns), the spoken language requests of 4.6 and the
Swiss spelling and lexical Swiss flag of 4.8 are here too, because they decide nothing without the rule.

Session state holds only the language, its source, one pending language, a turn counter, the last reason code and a
time stamp: never audio, text, probabilities, or anything that links to a room or a booking (VOICE.md 4.3, 7).
"""
from __future__ import annotations

import re
import unicodedata
import zlib
from dataclasses import dataclass, field

# ---------------------------------------------------------------------------------------------- rule v1 (4.1, 4.10)
SUPPORTED = ("de", "fr", "it", "en")          # reply languages (UI and Apertus)
# Whisper labels that short Swiss German turns drift to (bench.md 3.3: nl, no, da, sv ...). They are never
# folded into "de" for a decision (Dutch and Nordic guests exist); they only make "Deutsch" the first suggestion
# when Hemy has to ask.
GERMANIC_DRIFT = ("nl", "af", "no", "nn", "da", "sv", "lb", "yi")
DRIFT = GERMANIC_DRIFT                        # the name VOICE.md 4.1 uses
ALWAYS_DE = ("lb",)                           # Luxembourgish: reply in German (Whisper never said lb tonight)
SLAVIC_PAIR = ("uk", "ru")                    # the one confusion that survives 2 s (bench.md 3.5)

MIN_SPEECH_ANY = 0.30    # G1: below, no speech at all (VOICE.md 4.2); never reached by the 1 s+ crops here
MIN_SPEECH_ACT = 2.0     # below: never decide a language by voice
# P_ACT was 0.70 (dev calibration, VOICE.md 4.9). The held-out test failed A1 at 0.70 (3 wrong of 606 decided turns
# from 2 s, all Swiss German 3 s crops: en 0.8995, sl 0.8827, af 0.7794), so the pre-registered fallback of VOICE.md
# 8.4 applies: 0.90 (0 wrong of 545; at 2 s 127 instead of 156 of 184 first turns decided). EVAL.md section 7.
P_ACT = 0.90             # open-set top label probability needed to act (first language of a session)
P_STRONG = 0.90          # needed to switch an established language in one turn
SLAVIC_MIN_S = 3.0       # uk/ru: act below 3 s only with P_STRONG

UI_SOURCES = ("default", "tap", "auto")


def confident(top: str, p: float, speech_s: float) -> bool:
    """The acoustic gate: may Hemy act on Whisper's open-set top label?"""
    if speech_s < MIN_SPEECH_ACT or p < P_ACT:
        return False
    if top in SLAVIC_PAIR and speech_s < SLAVIC_MIN_S and p < P_STRONG:
        return False
    return True


def suggestions(probs: dict[str, float]) -> list[str]:
    """Order of the language buttons when Hemy asks: the four reply languages by Whisper's probability, with the
    Germanic drift labels counted for Deutsch."""
    score = {l: probs.get(l, 0.0) for l in SUPPORTED}
    score["de"] += sum(probs.get(l, 0.0) for l in GERMANIC_DRIFT)
    return sorted(SUPPORTED, key=lambda l: (-score[l], SUPPORTED.index(l)))


def reply_lang_of(top: str) -> str | None:
    if top in SUPPORTED:
        return top
    if top in ALWAYS_DE:
        return "de"
    return None


def first_turn(top: str, p: float, speech_s: float, probs: dict[str, float] | None) -> tuple[str, str | None]:
    """Session start (no language chosen yet). -> (decision, language)
    decision: 'switch' (reply in language), 'unsupported' (heard language X, offer the four), 'ask' (two buttons;
    language = the first suggestion, used if nobody taps), 'ask4' (heard as uk/ru with p >= P_ACT but below the
    strict gate: four buttons and the English line, never "I heard X"), 'none' (under 0.3 s of speech, G1)."""
    if speech_s < MIN_SPEECH_ANY:
        return "none", None
    if confident(top, p, speech_s):
        rl = reply_lang_of(top)
        return ("switch", rl) if rl else ("unsupported", top)
    if top in SLAVIC_PAIR and p >= P_ACT and speech_s >= MIN_SPEECH_ACT:
        return "ask4", None
    return "ask", (suggestions(probs)[0] if probs else None)


def settled_turn(cur: str, top: str, p: float, speech_s: float) -> str:
    """Session already in language `cur`, chosen by voice (not locked). -> 'stay' | 'switch' | 'offer' |
    'unsupported' ('offer' = a non-blocking 'Continue in X?' chip; 'unsupported' = 'I heard X' chip)."""
    rl = reply_lang_of(top)
    if not confident(top, p, speech_s):
        return "offer" if short_offer(rl, cur, p, speech_s) else "stay"
    if rl == cur:
        return "stay"
    if rl is None:
        return "unsupported"
    return "switch" if p >= P_STRONG else "offer"


def short_offer(rl: str | None, cur: str | None, p: float, speech_s: float) -> bool:
    """A short turn (0.3 to 2 s) heard as another hotel language at p >= P_STRONG in a settled session: never a
    switch, only the non-blocking 'Continue in X?' chip, so "Sorry, English?" is not answered in German with nothing
    to tap (real e2e review, 5 Dec: 1.05 s of English at p 0.992 in a German session)."""
    return (rl is not None and cur is not None and rl != cur and p >= P_STRONG
            and MIN_SPEECH_ANY <= speech_s < MIN_SPEECH_ACT)


def rule_settings() -> dict:
    """The thresholds as /api/voice/health reports them (VOICE.md 5.5)."""
    return {"min_speech_act_s": MIN_SPEECH_ACT, "p_act": P_ACT, "p_strong": P_STRONG, "slavic_min_s": SLAVIC_MIN_S}


# ---------------------------------------------------------------------------------------------- session state (4.3)
@dataclass
class SessionState:
    lang: str | None = None          # None | de | fr | it | en
    source: str | None = None        # None | auto | voice | tap | explicit
    pending: str | None = None       # one confident but not strong turn in another language
    turns: int = 0
    seen: float = 0.0                # monotonic time of the last activity
    last_reason: str | None = None   # reason code of the last turn (the /reply confirm line needs "explicit")

    @property
    def locked(self) -> bool:
        return self.source in ("tap", "explicit")

    def copy(self) -> "SessionState":
        return SessionState(self.lang, self.source, self.pending, self.turns, self.seen, self.last_reason)


@dataclass
class Turn:
    """What one turn brings to the rule. Stage 5 (provisional) fills only the acoustic fields; stage 9 adds the
    text checks: garbage (G2), content_free (G3) and the spoken request (4.6). `request` is a language already
    resolved by pattern or by the Apertus judge; without it, `decide` runs the request patterns on `transcript`
    (patterns only, as in HEMY_MODE=replay), so replays and evals can pass a transcript alone."""
    speech_s: float
    top: str | None = None
    p: float = 0.0
    probs: dict[str, float] | None = None
    transcript: str | None = None
    garbage: bool = False
    content_free: bool = False
    request: str | None = None


@dataclass
class Decision:
    decision: str                    # switch | stay | ask
    reason: str                      # confident | short | unsure | slavic_pair | locked | explicit | unsupported |
                                     # no_speech | not_understood
    reply_lang: str
    buttons: list[str] = field(default_factory=list)
    offer: str | None = None
    heard: str | None = None         # Whisper label of a language Hemy does not speak (4.7)
    locked: bool = False             # the session language was tapped or explicitly requested (after this turn)

    @property
    def decode_lang(self) -> str:
        """The language the transcript is decoded in (VOICE.md 4.5)."""
        if self.decision == "ask" and self.heard:
            return self.heard
        if self.decision == "ask" and self.buttons:
            return self.buttons[0]
        return self.reply_lang


def four(first: str | None) -> list[str]:
    """The four reply languages with `first` first (the default after the ask times out)."""
    first = first if first in SUPPORTED else "en"
    return [first] + [l for l in SUPPORTED if l != first]


def apply_ui(st: SessionState, ui_lang: str, ui_source: str) -> None:
    """VOICE.md 4.3: 'tap' locks ui_lang; 'auto' fills an empty session; 'default' is never the guest's choice."""
    if ui_lang not in SUPPORTED:
        return
    if ui_source == "tap":
        if st.lang != ui_lang or st.source != "tap":
            st.pending = None
        st.lang, st.source = ui_lang, "tap"
    elif ui_source == "auto" and st.lang is None:
        st.lang, st.source = ui_lang, "auto"


def _switch(st: SessionState, lang: str, source: str, reason: str) -> Decision:
    st.lang, st.source, st.pending = lang, source, None
    return Decision("switch", reason, lang)


def _stay(st: SessionState, reason: str, offer: str | None = None) -> Decision:
    return Decision("stay", reason, st.lang or "en", offer=offer)


def _ask(st: SessionState, buttons: list[str], reason: str, heard: str | None = None) -> Decision:
    return Decision("ask", reason, st.lang or buttons[0], buttons=list(buttons), heard=heard)


def decide(turn: Turn, st: SessionState, ui_lang: str, ui_source: str = "default") -> Decision:
    """Rule v1 (VOICE.md 4.4). Mutates `st`; run it on `st.copy()` for the provisional decision of stage 5."""
    d = _decide(turn, st, ui_lang, ui_source)
    d.locked = st.locked
    return d


def _decide(turn: Turn, st: SessionState, ui_lang: str, ui_source: str) -> Decision:
    apply_ui(st, ui_lang, ui_source)
    if turn.speech_s < MIN_SPEECH_ANY:
        return _stay(st, "no_speech") if st.lang else _ask(st, four(ui_lang), "no_speech")
    req = turn.request
    if req is None and turn.transcript and not turn.garbage:
        req = explicit_request(turn.transcript)
    if req in SUPPORTED:
        return _switch(st, req, "explicit", "explicit")                   # locks
    if turn.garbage:
        return _stay(st, "not_understood") if st.lang else _ask(st, four(ui_lang), "not_understood")
    top = turn.top or ""
    conf = confident(top, turn.p, turn.speech_s) and not turn.content_free
    rl = reply_lang_of(top)
    if st.lang is None:                                                    # first language of this guest session
        if conf and rl:
            return _switch(st, rl, "voice", "confident")
        if conf:
            return _ask(st, four(ui_lang), "unsupported", heard=top)
        if top in SLAVIC_PAIR and turn.p >= P_ACT and turn.speech_s >= MIN_SPEECH_ACT:
            return _ask(st, four(ui_lang), "slavic_pair")                  # English line only, no "heard" (4.7)
        why = "short" if turn.speech_s < MIN_SPEECH_ACT else "unsure"
        probs = turn.probs if turn.probs else ({top: turn.p} if top else {})
        return _ask(st, suggestions(probs)[:2], why)                       # Deutsch first for drift labels
    if not conf or rl == st.lang:
        st.pending = None
        offer = rl if (not conf and not turn.content_free and short_offer(rl, st.lang, turn.p, turn.speech_s)) else None
        return _stay(st, "confident" if conf else "unsure", offer=offer)
    if rl is None:                                                         # e.g. Spanish in a German session
        return _ask(st, four(st.lang), "unsupported", heard=top)           # reply_lang stays
    if st.locked:
        return _stay(st, "locked", offer=rl)                               # chip "Continue in X?" only
    if st.source == "auto" or turn.p >= P_STRONG or st.pending == rl:
        return _switch(st, rl, "voice", "confident")
    st.pending = rl
    return _stay(st, "unsure", offer=rl)


# ---------------------------------------------------------------------------------------------- text checks (4.2)
def fold(text: str) -> str:
    """Lower case, no accents, punctuation and apostrophes as spaces: 'S'il vous plaît !' -> 's il vous plait'."""
    t = unicodedata.normalize("NFKD", text or "")
    t = "".join(c for c in t if not unicodedata.combining(c)).lower().replace("ß", "ss")
    t = re.sub(r"[^\w\s]|_", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def words(text: str) -> list[str]:
    return fold(text).split()


def compression_ratio(text: str) -> float:
    b = (text or "").encode("utf-8")
    return len(b) / len(zlib.compress(b)) if b else 0.0


# G2: subtitle lines Whisper writes for silence or noise (seed list of VOICE.md 4.2, plus close variants).
HALLUCINATIONS = tuple(fold(s) for s in (
    "Untertitel der Amara.org-Community", "Untertitel im Auftrag des ZDF", "Untertitelung im Auftrag des ZDF",
    "Untertitelung des ZDF", "Vielen Dank fürs Zuschauen", "Danke fürs Zuschauen", "Thanks for watching",
    "Thank you for watching", "Subtitles by the Amara.org community",
    "Sous-titres réalisés par la communauté d'Amara.org", "Sous-titrage Société Radio-Canada",
    "Merci d'avoir regardé", "Sottotitoli creati dalla comunità Amara.org", "Sottotitoli e revisione a cura di QTSS",
    "Grazie per la visione",
))
NO_SPEECH_P = 0.6
LOW_LOGPROB = -1.0
MAX_COMPRESSION = 2.4


def garbage(text: str, avg_logprob: float, no_speech_prob: float, ratio: float | None = None) -> bool:
    """G2 decoding sanity: True means 'not_understood' (transcript dropped, language unchanged)."""
    if no_speech_prob > NO_SPEECH_P and avg_logprob < LOW_LOGPROB:
        return True
    if (compression_ratio(text) if ratio is None else ratio) > MAX_COMPRESSION:
        return True
    f = fold(text)
    if not f:
        return True
    return any(h and h in f for h in HALLUCINATIONS)


# G3: words that every hotel language shares; a turn made only of these never changes the language.
SHARED_WORDS = frozenset(fold(w) for w in (
    "hallo", "hello", "hi", "ciao", "salut", "salü", "merci", "ok", "okay", "sorry", "pardon", "ja", "yes", "oui",
    "sì", "si", "no", "nein", "non", "danke", "bye", "tschüss"))
# One-word greetings that belong to one language count as content (VOICE.md 4.2: Grüezi, Bonsoir, Buonasera).
ONE_WORD_GREETINGS = frozenset(fold(w) for w in (
    "grüezi", "grüessech", "grüessi", "bonjour", "bonsoir", "buongiorno", "buonasera", "buonanotte"))


def content_free(text: str) -> bool:
    """G3: one word, only digits, or only shared words. 'Merci' in a Swiss German session stays German."""
    ws = words(text)
    if not ws:
        return True
    if all(w.isdigit() for w in ws):
        return True
    if all(w in SHARED_WORDS or w.isdigit() for w in ws):
        return True
    return len(ws) == 1 and ws[0] not in ONE_WORD_GREETINGS


# ---------------------------------------------------------------------------------------------- requests (4.6)
NAMES = {
    "en": ("english", "englisch", "anglais", "inglese"),
    "de": ("german", "deutsch", "allemand", "tedesco"),
    "fr": ("french", "franzosisch", "francais", "francese"),
    "it": ("italian", "italienisch", "italien", "italiano"),
}
_NAME_OF = {n: lang for lang, ns in NAMES.items() for n in ns}
_NAME = "(?P<name>" + "|".join(sorted(_NAME_OF, key=len, reverse=True)) + ")"
# Words a request may open with ("Hallo, Englisch bitte"); folded forms.
_OPEN = r"(?:(?:hallo|hello|hi|hey|gruezi|gruessech|bonjour|bonsoir|buongiorno|buonasera|salut|ciao|ok|okay|ah|ahm|" \
        r"eh|ehm|euh|um|uh|also|sorry|pardon|entschuldigung|excuse me|scusi|mi scusi|scusa|oh|yes|ja|oui|si|" \
        r"no|nein|non|und|and|et|e) )*"
_PLEASE = r"(?:please|bitte|s il vous plait|svp|per favore|per piacere|merci|danke|grazie|thanks|thank you)"
_END = r"(?: " + _PLEASE + r")*$"

# Whole-turn forms (anchored): short requests whose words would otherwise appear inside ordinary questions.
_FULL = [
    # "Englisch bitte", "in English please", "italiano per favore", "auf Deutsch", "en français s'il vous plaît"
    r"^" + _OPEN + r"(?:" + _PLEASE + r" )?(?:(?:in|auf|en|im|to) )?" + _NAME + r"(?: (?:language|sprache|langue|lingua))?" + _END,
    # "Lieber auf Deutsch", "bitte auf Englisch weiter", "auf Deutsch bitte"
    r"^" + _OPEN + r"(?:(?:bitte|lieber|doch|gerne|gern) )+auf " + _NAME + r"(?: (?:bitte|weiter|sprechen|reden|danke))*$",
    r"^" + _OPEN + r"auf " + _NAME + r" (?:bitte|weiter)(?: (?:bitte|weiter|sprechen|reden|danke))*$",
    # "Speak English, please", "please speak English"
    r"^" + _OPEN + r"(?:please )?speak (?:in )?" + _NAME + r"\b",
    # "Parla inglese?", "Lei parla inglese?", "Parli italiano?"
    r"^" + _OPEN + r"(?:lei |tu )?(?:parla|parli) (?:anche )?(?:in )?" + _NAME + r"\b",
    # "I prefer English", "we'd prefer German"
    r"^" + _OPEN + r"(?:i|we) (?:d |would )?prefer (?:to (?:speak|talk|continue) )?(?:in )?" + _NAME + _END,
]
# Forms that ask for a language wherever they appear in the turn.
_FREE = [
    r"\b(?:do|can|could|would|will) you (?:also |please |maybe |perhaps )?speak (?:in )?" + _NAME + r"\b",
    r"\b(?:can|could|shall|may) we (?:please |maybe |perhaps |also )?(?:speak|talk|continue|switch|go on|change)"
    r"(?: (?:in|to|into))? " + _NAME + r"\b",
    r"\b(?:switch|change) (?:the language |language )?(?:to|into) " + _NAME + r"\b",
    r"\bsprechen sie (?:auch |bitte |vielleicht |eventuell )?" + _NAME + r"\b",
    r"\bsprichst du (?:auch )?" + _NAME + r"\b",
    r"\b(?:konnen|konnten|kannst) (?:sie|du) (?:auch |bitte |vielleicht )?(?:auf )?" + _NAME + r" (?:sprechen|reden)\b",
    r"\b(?:konnen|konnten) wir (?:bitte |auch |vielleicht )?(?:auf |in )?" + _NAME +
    r"(?: (?:sprechen|reden|weitermachen|weiterreden|weiter|fortfahren))?\b(?! \w)",
    r"\b(?:konnen|konnten) wir (?:bitte |auch |vielleicht )?(?:auf |in )?" + _NAME +
    r" (?:sprechen|reden|weitermachen|weiterreden|weiter|fortfahren)\b",
    r"\b(?:wechseln|umstellen|umschalten)(?: sie)?(?: bitte)? (?:auf|zu|nach|ins) " + _NAME + r"\b",
    r"\bauf " + _NAME + r" (?:wechseln|umstellen|umschalten)\b",
    r"\bich (?:spreche|rede) lieber " + _NAME + r"\b",
    r"\bich (?:mochte|mochten|wurde gern|wurde gerne|will) (?:lieber |gern |gerne )?(?:auf )?" + _NAME +
    r" (?:sprechen|reden)\b",
    r"\bparlez vous (?:aussi |un peu )?" + _NAME + r"\b",
    r"\b(?:vous parlez|tu parles) (?:aussi |un peu )?" + _NAME + r"\b",
    r"\b(?:on|nous) (?:peut|pourrait|pouvons|pourrions) (?:parler|continuer)(?: en)? " + _NAME + r"\b",
    r"\bpouvez vous (?:parler|continuer)(?: en)? " + _NAME + r"\b",
    r"\bpass(?:er|ez|ons) (?:a l |au |en )" + _NAME + r"\b",
    r"\bje (?:prefere|prefererais|voudrais|veux) (?:parler |continuer )(?:en )?" + _NAME + r"\b",
    r"\bpossiamo (?:parlare|continuare)(?: in)? " + _NAME + r"\b",
    r"\b(?:puo|potrebbe|potete|puoi) (?:parlare|continuare)(?: in)? " + _NAME + r"\b",
    r"\bpass(?:are|iamo|i) (?:all |al |in )" + _NAME + r"\b",
    r"\b(?:preferisco|vorrei) (?:parlare |continuare )(?:in )?" + _NAME + r"\b",
    r"\b(?:i d|i would|we d|we would) (?:like|prefer) to (?:speak|talk|continue) (?:in )?" + _NAME + r"\b",
]
_FULL_RE = [re.compile(p) for p in _FULL]
_FREE_RE = [re.compile(p) for p in _FREE]
# Any language name or adjective (for the Apertus judge): "Gibt es die Speisekarte auf Englisch?"
_MENTION_RE = re.compile(
    r"\b(?P<w>english|englisch(?:e|en|er|es)?|anglais(?:e|es)?|inglese|inglesi|german|deutsch(?:e|en|er|es)?|"
    r"allemand(?:e|es|s)?|tedesc(?:o|a|i|e|hi|he)|french|franzosisch(?:e|en|er|es)?|francais(?:e|es)?|frances[ei]|italian|"
    r"italienisch(?:e|en|er|es)?|italien(?:ne|nes|s)?|italian[oaie])\b")


def explicit_request(text: str) -> str | None:
    """VOICE.md 4.6: a spoken request for one of the four languages, by strict pattern. -> language or None."""
    f = fold(text)
    if not f:
        return None
    for rx in _FULL_RE:
        m = rx.search(f)
        if m:
            return _NAME_OF[m.group("name")]
    for rx in _FREE_RE:
        m = rx.search(f)
        if m:
            return _NAME_OF[m.group("name")]
    return None


def mentioned_languages(text: str) -> set[str]:
    """Reply languages named anywhere in the turn (any form): candidates for the Apertus judge."""
    out = set()
    for m in _MENTION_RE.finditer(fold(text)):
        w = m.group("w")
        if w.startswith(("engl", "angl", "ingl")):
            out.add("en")
        elif w.startswith(("germ", "deut", "allem", "tedes")):
            out.add("de")
        elif w.startswith(("fren", "franz", "franc")):
            out.add("fr")
        else:
            out.add("it")
    return out


def short_request(text: str) -> bool:
    """A pure language request: a pattern match with nothing else (at most 6 words) gets the fixed confirm line."""
    return explicit_request(text) is not None and len(words(text)) <= 6


# ---------------------------------------------------------------------------------------------- Swiss (4.8)
def swiss_spelling(text: str) -> str:
    """Every German reply: ß -> ss (no exceptions in Swiss usage)."""
    return (text or "").replace("ß", "ss").replace("ẞ", "SS")


SWISS_WORDS = ("grüezi", "grüessech", "grüessi", "sali", "salü zäme", "hoi zäme", "merci vielmal", "uf widerluege",
               "zmorge", "zmittag", "znacht", "natel", "parkieren", "velo", "billett")
_SWISS_RE = re.compile(r"\b(?:" + "|".join(re.escape(fold(w)) for w in SWISS_WORDS) + r")\b")


def swiss_flag(text: str, decoded_lang: str) -> bool:
    """Lexical Swiss flag: a Swiss-only word in a German transcript. The voice itself never sets it."""
    return decoded_lang == "de" and bool(_SWISS_RE.search(fold(text)))
