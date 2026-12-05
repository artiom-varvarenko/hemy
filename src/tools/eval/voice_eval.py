#!/usr/bin/env python3
"""Hemy voice evaluation: held-out test of spoken-language detection (docs/voice/VOICE.md, section 8).

What it does, in order (each step is a subcommand):

  assemble   One manifest of every evaluation clip, with split (dev | test), block, licence and source per clip:
             src/data/eval/voice/eval_manifest.jsonl.
               DEV  the benchmark's clips (FLEURS first 10 per language, SPC_R 20, CSS 10, ASGDTS 74 from 45 speakers):
                    rule v1's thresholds were chosen on them (VOICE.md 4.9). Only `calibrate` reads DEV.
               T-A  FLEURS, the other 10 clips per language, 13 languages (130)
               T-B  SPC_R, the 30 rows the benchmark did not use (Swiss German, Bern parliament)
               T-C  ASGDTS, speakers that are not among the 45 DEV speakers, at most 4 clips per speaker (119)
               T-D  FLEURS lb_lu 10 (Luxembourgish: the de/lb boundary) and pl_pl 10 (one more "other" language)
               T-E  negatives, generated in RAM: 5 digital silence, 5 room tone (pink noise, -50 dBFS),
                    10 babble only (4 DEV speakers of other languages, -30 dBFS)
               T-F  T-A en/de/fr/it and T-C mixed with 4-speaker babble at 10 dB and 5 dB SNR (SNR over the clean
                    clip's VAD speech; babble from DEV FLEURS speakers of the 9 other languages; seed 7), in RAM;
                    two recipes: "noise/" mixes the whole clip (its lead-in silence becomes background talk; 2 s
                    crops only), "noise-ptt/" first cuts the clip to 0.3 s around its speech (push-to-talk; 2 s and
                    whole turns)
               T-G  optional, consented live recordings from /dev/shm/hemy-voice-consented (numbers only;
                    src/tools/voice/record_samples.md)
             SPC_R label audit: the Bern parliament is bilingual; a clip whose reference text starts in French is
             scored as French on its 1-5 s crops and its mixed whole-clip crop is left out (audit_spc_r).
  calibrate  Rule thresholds on DEV only (the benchmark's stored per-crop results, no model run): a grid over the
             minimum speech and the probability gate, the one-turn switch threshold and the Slavic pair rule.
             -> src/data/eval/voice/eval_calibration.json. The binding values of VOICE.md 4.10 are then frozen;
             no test clip ever moves a threshold.
  measure    The pipeline's acoustic part on every test crop, resumable, in priority order (the A1 headline first):
             Silero VAD v6.3 (bench settings) -> the first 1, 2, 3, 5 s of speech and the whole turn -> Whisper
             large-v3-turbo int8 on the CPU: one encoder pass gives the 100 language probabilities, then the
             transcript in the provisional language (VOICE.md 4.5: beam 5, no timestamps) with the G2 statistics.
             -> src/data/eval/voice/eval_test_acoustic.jsonl (one line per crop; audio is never written).
             --dry-run lists the crops still missing (VAD only, no model); --hotel-first measures the crops of
             German, French, Italian, English and Swiss German speakers before every other language (restart of
             5 Dec, 00:54, after the laptop ran out of memory at 00:04).
  report     The production rule and text checks (src/hemy/voice/decide.py: decide, garbage, content_free,
             explicit_request, mentioned_languages, swiss_flag), replaying stages 5-9 of hemy.voice.lid.Listener
             on every crop and scenario S1-S4; scripted and random code-switching sessions; each fused component
             alone (what the fusion buys, GlotLID included when it is installed); metrics M1-M11 with Wilson 95 %
             intervals; acceptance A1-A5. This file's own port of VOICE.md 4.2-4.6 is the fallback when the
             production module cannot be imported, and is compared with it on every crop (port_vs_production).
             -> pitch/data/results/voice.json (section "voice") and src/data/eval/voice/eval_test_clips.jsonl.
  explicit   E4: 40 lines (10 per language: 5 requests, 5 that only mention a language) through the request
             patterns alone, then patterns plus the Apertus judge (one label call each, CONTRACT section 4 settings).
             -> src/data/eval/voice/eval_explicit.json (read by report).
  latency    E2: turns through HTTP against a running voice service (POST /api/voice/listen and /tts; /reply only
             with --replies N, because it reaches the live server's porter).
             -> src/data/eval/voice/eval_latency_http.json (read by report).

Run from ~/projects/hack-apertus-basel/hemy (python -I: the audio files are downloaded data):
  .venv/bin/python -I src/tools/eval/voice_eval.py assemble
  .venv/bin/python -I src/tools/eval/voice_eval.py calibrate
  OMP_WAIT_POLICY=PASSIVE nice -n 10 choom -n 500 -- .venv/bin/python -I src/tools/eval/voice_eval.py measure --threads 8
  .venv/bin/python -I src/tools/eval/voice_eval.py explicit --judge live --audio-transcripts
  .venv/bin/python -I src/tools/eval/voice_eval.py report
  .venv/bin/python -I src/tools/eval/voice_eval.py latency --base http://127.0.0.1:8043/api/voice   # service running
Privacy: audio is read from the public eval clips (git-ignored) and processed in RAM; generated mixes are never
written; T-G clips are read from /dev/shm and only numbers leave this script. author_tool: claude (Opus 5.5).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import random
import re
import statistics
import sys
import time
import unicodedata
import zlib
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
SRC = HERE.parents[2]                       # hemy/src
REPO = SRC.parent                           # hemy/
DATA = SRC / "data" / "eval" / "voice"
TOOLS_VOICE = SRC / "tools" / "voice"
OUT_JSON = REPO / "pitch" / "data" / "results" / "voice.json"
MANIFEST_DEV = DATA / "manifest.jsonl"
MANIFEST_TEST = DATA / "manifest_test.jsonl"
EVAL_MANIFEST = DATA / "eval_manifest.jsonl"
ACOUSTIC = DATA / "eval_test_acoustic.jsonl"
CLIPS_OUT = DATA / "eval_test_clips.jsonl"
CALIB = DATA / "eval_calibration.json"
EXPLICIT = DATA / "eval_explicit.json"
LATENCY_HTTP = DATA / "eval_latency_http.json"
LIVE_DIR = Path("/dev/shm/hemy-voice-consented")
MODELS = Path(os.environ.get("HEMY_VOICE_MODELS", Path.home() / "models" / "hemy-voice"))
SR = 16000
CROPS = ("1", "2", "3", "5", "full")
SEED = 7
UI_DEFAULT = "en"                           # the kiosk's start language (src/web/kiosk/kiosk.js: lang ... : 'en')

sys.path.insert(0, str(TOOLS_VOICE))        # bench.py (SileroVAD, Whisper wrapper) and rule_replay.py (reference)
sys.path.insert(0, str(SRC))                # hemy.voice.* when the builder's package exists
import rule_replay as RR                    # noqa: E402  (VOICE.md 4.4: the reference functions of rule v1)

SUPPORTED = RR.SUPPORTED
FLEURS_OTHER = ("es", "pt", "nl", "ru", "uk", "ar", "zh", "ja", "tr")
LANG_EN = {"de": "German", "fr": "French", "it": "Italian", "en": "English", "es": "Spanish", "pt": "Portuguese",
           "nl": "Dutch", "ru": "Russian", "uk": "Ukrainian", "ar": "Arabic", "zh": "Chinese", "ja": "Japanese",
           "tr": "Turkish", "lb": "Luxembourgish", "pl": "Polish"}


# ============================================================================================ small helpers
def jsonl(path: Path) -> list[dict]:
    """One JSON object per line. A cut last line (a measure run stopped while writing) is skipped with a warning;
    a bad line anywhere else is an error."""
    if not path.exists():
        return []
    lines = [x for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    out = []
    for i, x in enumerate(lines):
        try:
            out.append(json.loads(x))
        except json.JSONDecodeError:
            if i != len(lines) - 1:
                raise
            print(f"# {path.name}: skipped a cut last line", file=sys.stderr)
    return out


def write_jsonl(path: Path, rows: list[dict]) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    tmp.replace(path)


def write_json(path: Path, obj) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tmp.replace(path)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def loadavg() -> float:
    return float(Path("/proc/loadavg").read_text().split()[0])


def mem_available_mb() -> int:
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) // 1024
    return -1


def proc_status_mib(key: str) -> float:
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith(key + ":"):
            return int(line.split()[1]) / 1024.0
    return float("nan")


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    """Same formula and z as src/tools/eval/merge_results.py, which re-checks every {k, n, lo, hi}."""
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    hw = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, c - hw), min(1.0, c + hw)


def rate(k: int, n: int) -> dict:
    """A rate in the eval convention: {k, n, p, lo, hi} with a Wilson 95 % interval, rounded to 4 decimals."""
    if n == 0:
        return {"k": k, "n": 0, "p": None, "lo": None, "hi": None}
    lo, hi = wilson(k, n)
    return {"k": k, "n": n, "p": round(k / n, 4), "lo": round(lo, 4), "hi": round(hi, 4)}


def qtile(xs: list[float], q: float) -> float | None:
    if not xs:
        return None
    xs = sorted(xs)
    return xs[min(len(xs) - 1, max(0, int(round(q * (len(xs) - 1)))))]


def lat_stats(xs: list[float]) -> dict:
    if not xs:
        return {"n": 0}
    return {"n": len(xs), "p50": round(statistics.median(xs), 1), "p90": round(qtile(xs, 0.9), 1),
            "min": round(min(xs), 1), "max": round(max(xs), 1)}


def reply_truth(lang: str | None) -> str | None:
    """The reply language a clip's speaker should get: the four as they are, Swiss German is labelled de already,
    Luxembourgish -> de (VOICE.md 0.1); every other language -> None (Hemy should say 'I heard X')."""
    if lang in SUPPORTED:
        return lang
    if lang in RR.ALWAYS_DE:
        return "de"
    return None


def pct(r: dict) -> str:
    if not r or not r.get("n"):
        return "-"
    return f"{r['k']}/{r['n']} ({100 * r['p']:.1f} %, {100 * r['lo']:.1f}-{100 * r['hi']:.1f})"


# ============================================================================================ text checks (VOICE.md 4.2, 4.6, 4.8)
def norm_words(text: str) -> list[str]:
    s = unicodedata.normalize("NFKC", text or "").lower()
    s = re.sub(r"[^\w\s'’-]|_", " ", s)
    return [w.strip("'’-") for w in s.split() if w.strip("'’-")]


HALLUCINATIONS = ("untertitel der amara.org-community", "untertitel im auftrag des zdf", "vielen dank fürs zuschauen",
                  "thanks for watching", "thank you for watching", "sous-titres réalisés par la communauté d'amara.org",
                  "sottotitoli creati dalla comunità amara.org")
SHARED_WORDS = {"hallo", "hello", "hi", "ciao", "salut", "salü", "merci", "ok", "okay", "sorry", "pardon", "ja", "yes",
                "oui", "sì", "si", "no", "nein", "non", "danke", "bye", "tschüss"}
GREETINGS_ONE_WORD = {"grüezi", "grüessech", "grüessi", "bonsoir", "bonjour", "buonasera", "buongiorno", "servus"}
GSW_WORDS = ("grüezi", "grüessech", "grüessi", "sali", "salü zäme", "hoi zäme", "merci vielmal", "uf widerluege",
             "zmorge", "zmittag", "znacht", "natel", "parkieren", "velo", "billett")


def compression_ratio(text: str) -> float:
    b = text.encode("utf-8")
    return len(b) / len(zlib.compress(b)) if b else 0.0


def is_garbage(t: dict) -> bool:
    """G2: no_speech_prob > 0.6 and avg_logprob < -1.0; or gzip ratio > 2.4; or a known subtitle hallucination."""
    if t.get("no_speech_prob") is not None and t.get("avg_logprob") is not None:
        if t["no_speech_prob"] > 0.6 and t["avg_logprob"] < -1.0:
            return True
    if (t.get("compression_ratio") or 0.0) > 2.4:
        return True
    low = unicodedata.normalize("NFKC", t.get("text") or "").lower()
    return any(h in low for h in HALLUCINATIONS)


def is_content_free(text: str) -> bool:
    """G3: one word, only digits, or only words shared by the four languages; a one-word greeting that belongs to
    one language counts as content."""
    w = norm_words(text)
    if not w:
        return True
    if all(x.isdigit() for x in w):
        return True
    if all(x in SHARED_WORDS for x in w):
        return True
    if len(w) == 1 and w[0] not in GREETINGS_ONE_WORD:
        return True
    return False


NAMES = {
    "en": r"english|englisch|anglais|inglese",
    "de": r"german|deutsch|allemand|tedesco",
    "fr": r"french|französisch|franzosisch|français|francais|francese",
    "it": r"italian|italienisch|italien|italiano",
}
_NAME = "(?P<name>" + "|".join(NAMES.values()) + ")"
_PLEASE = r"(?:please|bitte|per favore|s'il vous plaît|s'il vous plait|svp|prego)"
REQUEST_PATTERNS = [
    re.compile(r"^(?:%s\s+)?(?:(?:in|auf|en)\s+)?%s(?:\s+%s)?$" % (_PLEASE, _NAME, _PLEASE)),
    re.compile(r"\b(?:do|can|could) you speak\s+%s\b" % _NAME),
    re.compile(r"\bsprechen sie\s+%s\b" % _NAME),
    re.compile(r"\bparlez[- ]vous\s+%s\b" % _NAME),
    re.compile(r"\bparla\s+%s\b" % _NAME),
    re.compile(r"\bspeak\s+%s\b" % _NAME),
    re.compile(r"\b(?:can|could) we (?:speak|talk|continue|switch)(?:\s+(?:in|to))?\s+%s\b" % _NAME),
    re.compile(r"\bkönnen wir(?:\s+auf)?\s+%s(?:\s+(?:sprechen|reden|weitermachen))?\b" % _NAME),
    re.compile(r"\b(?:bitte|lieber) auf\s+%s\b" % _NAME),
    re.compile(r"\bauf\s+%s\s+(?:bitte|weiter)\b" % _NAME),
    re.compile(r"\ben\s+%s,?\s+s'il vous pla[iî]t\b" % _NAME),
    re.compile(r"\bon peut parler\s+%s\b" % _NAME),
    re.compile(r"\bpossiamo parlare(?:\s+in)?\s+%s\b" % _NAME),
    re.compile(r"\bin\s+%s,?\s+per favore\b" % _NAME),
    re.compile(r"\b(?:switch|change)(?: the language)? to\s+%s\b" % _NAME),
]
NAME_ANY = re.compile(r"\b(?:%s)\b" % "|".join(NAMES.values()))


def name_lang(name: str) -> str | None:
    for code, alts in NAMES.items():
        if re.fullmatch(alts, name):
            return code
    return None


def request_norm(text: str) -> str:
    s = unicodedata.normalize("NFKC", text or "").lower().replace("’", "'")
    s = re.sub(r"[.!?¿¡«»\"“”]", " ", s)
    return re.sub(r"\s+", " ", s).strip(" ,;:")


def pattern_request(text: str) -> str | None:
    """VOICE.md 4.6 request patterns (case-insensitive, on the transcript). Pattern 1 needs the whole turn to be at
    most 4 words."""
    s = request_norm(text)
    if not s:
        return None
    for i, pat in enumerate(REQUEST_PATTERNS):
        if i == 0 and len(s.replace(",", " ").split()) > 4:
            continue
        m = pat.search(s.replace(",", "") if i == 0 else s)
        if m:
            return name_lang(m.group("name"))
    return None


def mentions_language(text: str) -> bool:
    return bool(NAME_ANY.search(request_norm(text)))


def gsw_flag(text: str) -> bool:
    low = " " + " ".join(norm_words(text)) + " "
    return any(f" {w} " in low for w in GSW_WORDS)


# ============================================================================================ rule v1 (port of VOICE.md 4.4)
@dataclass
class St:
    lang: str | None = None
    source: str | None = None
    pending: str | None = None
    turns: int = 0


@dataclass
class Turn:
    """What one turn brings to the rule (the fields of hemy.voice.decide.Turn): stage 7 has already run the text
    checks, and `request` is the spoken request resolved by pattern or by the Apertus judge."""
    speech_s: float
    top: str | None
    p: float
    probs: dict
    garbage: bool = False
    content_free: bool = False
    request: str | None = None
    transcript: str = ""              # kept for reporting only; the rule never reads it


def four(first: str) -> list[str]:
    return [first] + [l for l in SUPPORTED if l != first]


def ref_decide(turn: Turn, st: St, ui_lang: str, ui_source: str) -> dict:
    """VOICE.md 4.4, line by line. Returns decision, reason, reply_lang, buttons, offer, heard, locked."""
    if ui_source == "tap":
        st.lang, st.source, st.pending = ui_lang, "tap", None
    elif ui_source == "auto" and st.lang is None:
        st.lang, st.source = ui_lang, "auto"
    st.turns += 1

    def out(decision: str, reason: str, buttons=(), offer=None, heard=None) -> dict:
        if decision == "ask" and st.lang is None:
            rl = buttons[0]
        else:
            rl = st.lang
        return {"decision": decision, "reason": reason, "reply_lang": rl, "buttons": list(buttons), "offer": offer,
                "heard": heard, "locked": st.source in ("tap", "explicit")}

    def switch(lang: str, source: str, reason: str) -> dict:
        st.lang, st.source, st.pending = lang, source, None
        return out("switch", reason)

    if turn.speech_s < RR.MIN_SPEECH_ANY:
        return out("stay", "no_speech") if st.lang else out("ask", "no_speech", four(ui_lang))
    req = turn.request
    if req:
        return switch(req, "explicit", "explicit")
    if turn.garbage:
        return out("stay", "not_understood") if st.lang else out("ask", "not_understood", four(ui_lang))
    conf = RR.confident(turn.top, turn.p, turn.speech_s) and not turn.content_free
    rl = RR.reply_lang_of(turn.top)
    if st.lang is None:
        if conf and rl:
            return switch(rl, "voice", "confident")
        if conf:
            return out("ask", "unsupported", four(ui_lang), heard=turn.top)
        if turn.top in RR.SLAVIC_PAIR and turn.p >= RR.P_ACT and turn.speech_s >= RR.MIN_SPEECH_ACT:
            return out("ask", "slavic_pair", four(ui_lang))
        why = "short" if turn.speech_s < RR.MIN_SPEECH_ACT else "unsure"
        return out("ask", why, RR.suggestions(turn.probs)[:2])
    if not conf or rl == st.lang:
        st.pending = None
        short_strong = (not conf and not turn.content_free and rl is not None and rl != st.lang
                        and turn.p >= RR.P_STRONG and RR.MIN_SPEECH_ANY <= turn.speech_s < RR.MIN_SPEECH_ACT)
        return out("stay", "confident" if conf else "unsure", offer=rl if short_strong else None)
    if rl is None:
        return out("ask", "unsupported", four(st.lang), heard=turn.top)
    if st.source in ("tap", "explicit"):
        return out("stay", "locked", offer=rl)
    if st.source == "auto" or turn.p >= RR.P_STRONG or st.pending == rl:
        return switch(rl, "voice", "confident")
    st.pending = rl
    return out("stay", "unsure", offer=rl)


def provisional_lang(top: str, p: float, speech_s: float, probs: dict, st_lang: str | None = None,
                     ui_lang: str = UI_DEFAULT) -> str:
    """Stage 5 -> the language the transcript is decoded in (VOICE.md 4.5), for a first turn (st_lang None) or a
    settled session: switch -> new language; stay -> st.lang; ask -> buttons[0]; ask with heard -> the heard one."""
    conf = RR.confident(top, p, speech_s)
    rl = RR.reply_lang_of(top)
    if st_lang is None:
        if conf and rl:
            return rl
        if conf:
            return top
        if top in RR.SLAVIC_PAIR and p >= RR.P_ACT and speech_s >= RR.MIN_SPEECH_ACT:
            return ui_lang
        return RR.suggestions(probs)[0]
    if conf and rl and rl != st_lang and p >= RR.P_STRONG:
        return rl
    if conf and rl is None:
        return top
    return st_lang


class Rule:
    """The code under test: the production rule and text checks of src/hemy/voice/decide.py (stage 5-9 of
    hemy.voice.lid.Listener.listen) when they can be imported, else this file's port of VOICE.md 4.2-4.6.
    `name` and `code` say which one ran."""

    def __init__(self, prefer: str = "auto"):
        self.name, self.code, self.fn = "eval port of VOICE.md 4.4 (voice_eval.ref_decide)", HERE, ref_decide
        self.garbage = lambda rec: is_garbage(rec)
        self.content_free = is_content_free
        self.request = pattern_request
        self.mentions = lambda text, cur: mentions_language(text)
        self.swiss = lambda text, lang: lang == "de" and gsw_flag(text)
        self.mod = None
        self.builder_error = None
        if prefer in ("auto", "builder"):
            try:
                import importlib
                mod = importlib.import_module("hemy.voice.decide")
                adapter = builder_adapter(mod)
                if adapter is not None:
                    self.mod = mod
                    self.name = "src/hemy/voice/decide.py (production rule and text checks)"
                    self.code = Path(mod.__file__)
                    self.fn = adapter
                    self.garbage = lambda rec: mod.garbage(rec.get("text") or "", float(rec.get("avg_logprob") or 0.0),
                                                           float(rec.get("no_speech_prob") or 0.0),
                                                           rec.get("compression_ratio"))
                    self.content_free = mod.content_free
                    self.request = mod.explicit_request
                    self.mentions = lambda text, cur: bool(mod.mentioned_languages(text) - {cur})
                    self.swiss = mod.swiss_flag
                else:
                    self.builder_error = "hemy.voice.decide has no interface this eval knows"
            except Exception as e:  # noqa: BLE001 - the builder's package may not exist yet
                self.builder_error = f"{type(e).__name__}: {e}"
            if prefer == "builder" and self.fn is ref_decide:
                raise SystemExit(f"--rule builder: cannot use hemy.voice.decide ({self.builder_error})")


def builder_adapter(mod):
    """Wrap hemy.voice.decide.decide(Turn, SessionState, ui_lang, ui_source) -> Decision (fields of VOICE.md 4.3/4.4:
    Turn speech_s, top, p, probs, garbage, content_free, request; SessionState lang, source, pending, turns)."""
    fn = getattr(mod, "decide", None)
    TurnC = getattr(mod, "Turn", None)
    StC = getattr(mod, "State", None) or getattr(mod, "SessionState", None)
    if fn is None or TurnC is None or StC is None:
        return None
    fields = set(getattr(TurnC, "__dataclass_fields__", {}))
    if not {"speech_s", "top", "p", "probs", "garbage", "content_free", "request"} <= fields:
        return None

    def run(turn: Turn, st: St, ui_lang: str, ui_source: str) -> dict:
        bt = TurnC(speech_s=turn.speech_s, top=turn.top, p=turn.p, probs=turn.probs, garbage=turn.garbage,
                   content_free=turn.content_free, request=turn.request)
        bs = getattr(st, "_builder", None)
        if bs is None:
            bs = StC()
            for k in ("lang", "source", "pending", "turns"):
                if hasattr(bs, k):
                    setattr(bs, k, getattr(st, k))
            st._builder = bs  # type: ignore[attr-defined]
        res = fn(bt, bs, ui_lang, ui_source)
        bs.turns = getattr(bs, "turns", 0) + 1          # the Listener counts turns, not decide()
        st.lang, st.source = getattr(bs, "lang", None), getattr(bs, "source", None)
        st.pending, st.turns = getattr(bs, "pending", None), getattr(bs, "turns", st.turns)
        r = res if isinstance(res, dict) else getattr(res, "__dict__", {})
        return {"decision": r.get("decision"), "reason": r.get("reason"), "reply_lang": r.get("reply_lang"),
                "buttons": list(r.get("buttons") or []), "offer": r.get("offer"),
                "heard": (r.get("heard") or {}).get("lang") if isinstance(r.get("heard"), dict) else r.get("heard"),
                "locked": bool(getattr(bs, "locked", st.source in ("tap", "explicit")))}
    return run


# ============================================================================================ assemble
def dev_ids() -> set[str]:
    ids: set[str] = set()
    for f in ("bench_lidpipe_clips.jsonl", "bench_lidpipe_asgdts_clips.jsonl", "bench_clips.jsonl",
              "bench_wcpp_clips.jsonl", "bench_wcpp_asgdts_clips.jsonl", "bench_unpadded_clips.jsonl"):
        ids |= {r["id"] for r in jsonl(DATA / f) if r.get("id")}
    return ids


_FR_WORDS = set("le la les de des du et est que qui pour vous nous il elle une un dans par sur avec au aux donc cette "
                "ce ne pas à en son sa ses leur sont ont été mais ou comme plus".split())
_DE_WORDS = set("der die das und ist wir sie ein eine nicht mit von zu den dem des auf für es ich auch dass wird werden "
                "hat haben sind bei als oder aber so wie noch nur".split())


def sentence_langs(text: str) -> list[str]:
    out = []
    for s in re.split(r"(?<=[.!?])\s+", text or ""):
        w = re.findall(r"[a-zàâçéèêëîïôûùüÿœäöß']+", s.lower())
        f, d = sum(x in _FR_WORDS for x in w), sum(x in _DE_WORDS for x in w)
        out.append("fr" if f > d else ("de" if d > f else "?"))
    return out


def audit_spc_r(x: dict) -> None:
    """Label audit, the same rule for every SPC_R clip and decided by the reference text, never by the model: the
    Bern parliament is bilingual, and the dataset labels whole clips as Swiss German. A clip whose reference starts
    with French sentences is scored as French on its 1-5 s crops; its whole-clip crop mixes two languages and is
    left out."""
    langs = sentence_langs(x.get("text") or "")
    if not langs or "fr" not in langs:
        return
    x["label_audit"] = {"dataset_label": x["lang"], "sentence_langs": langs[:12]}
    if langs[0] == "fr":
        x["lang"] = "fr"
        x["variety"] = "French speech in the Bern parliament (reference text starts in French, then German)"
        x["exclude_crops"] = ["full"]
        x["label_audit"]["scored_as"] = "fr on the 1-5 s crops; whole clip left out (mixed)"
    else:
        x["exclude_crops"] = ["full"]
        x["label_audit"]["scored_as"] = "de on the 1-5 s crops; whole clip left out (mixed)"


def assemble(_a=None) -> list[dict]:
    dev = dev_ids()
    base = jsonl(MANIFEST_DEV)
    test_fetch = jsonl(MANIFEST_TEST)
    rows: list[dict] = []
    dev_speakers = {r.get("speaker") for r in base if r["set"] == "asgdts"}
    for r in base:
        x = {k: r.get(k) for k in ("id", "set", "path", "lang", "variety", "canton", "speaker", "text", "text_norm",
                                   "seconds", "sha256", "license", "source")}
        if r["id"] in dev or r["set"] in ("asgdts", "css"):
            x.update(split="dev", block="DEV")
        elif r["set"] == "fleurs":
            x.update(split="test", block="T-A")
        elif r["set"] == "spc_r":
            x.update(split="test", block="T-B")
        else:
            x.update(split="unused", block="-")
        rows.append(x)
    for r in test_fetch:
        x = {k: r.get(k) for k in ("id", "set", "path", "lang", "variety", "canton", "speaker", "text", "text_norm",
                                   "seconds", "sha256", "license", "source")}
        if r["set"] == "asgdts":
            if r.get("speaker") in dev_speakers:
                raise SystemExit(f"T-C clip {r['id']} has a DEV speaker: the split would leak")
            x.update(split="test", block="T-C")
        else:
            x.update(split="test", block="T-D")
        rows.append(x)
    for x in rows:
        if x["set"] == "spc_r":
            audit_spc_r(x)
        x["reply_truth"] = reply_truth(x["lang"])
    # babble pool: DEV FLEURS clips of the nine other languages (never test clips)
    pool = sorted((r for r in rows if r["block"] == "DEV" and r["set"] == "fleurs" and r["lang"] in FLEURS_OTHER),
                  key=lambda r: r["id"])
    by_lang: dict[str, list[str]] = defaultdict(list)
    for r in pool:
        by_lang[r["lang"]].append(r["id"])

    def pick4(key: str) -> list[str]:
        rng = random.Random(f"{SEED}|{key}")
        langs = rng.sample(sorted(by_lang), 4)
        return [rng.choice(by_lang[l]) for l in langs]

    gen_lic = "derived from FLEURS DEV clips (CC-BY-4.0) and synthetic noise; generated in RAM, never written"
    for i, dur in enumerate((2, 4, 6, 8, 10)):
        rows.append({"id": f"gen/silence/{dur}s", "set": "generated", "block": "T-E", "split": "test", "lang": None,
                     "reply_truth": None, "recipe": {"kind": "silence", "seconds": dur}, "license": "synthetic",
                     "source": "voice_eval.py (zeros)"})
    for i, dur in enumerate((2, 4, 6, 8, 10)):
        rows.append({"id": f"gen/roomtone/{dur}s", "set": "generated", "block": "T-E", "split": "test", "lang": None,
                     "reply_truth": None, "recipe": {"kind": "pink", "dbfs": -50, "seconds": dur, "seed": SEED + i},
                     "license": "synthetic", "source": "voice_eval.py (pink noise, seed)"})
    for i in range(10):
        dur = 3 + i % 8
        rows.append({"id": f"gen/babble/{i}", "set": "generated", "block": "T-E", "split": "test", "lang": None,
                     "reply_truth": None, "recipe": {"kind": "babble", "dbfs": -30, "seconds": dur,
                                                     "babble": pick4(f"neg{i}"), "seed": SEED + i},
                     "license": gen_lic, "source": "voice_eval.py (4 DEV FLEURS speakers of other languages)"})
    targets = [r for r in rows if (r["block"] == "T-A" and r["lang"] in SUPPORTED) or r["block"] == "T-C"]
    for t in targets:
        for snr in (10, 5):
            rows.append({"id": f"noise/{snr}dB/{t['id']}", "set": "generated", "block": "T-F", "split": "test",
                         "lang": t["lang"], "reply_truth": t["reply_truth"], "variety": t.get("variety"),
                         "canton": t.get("canton"), "speaker": t.get("speaker"), "target": t["id"],
                         "target_block": t["block"],
                         "recipe": {"kind": "mix", "target": t["id"], "snr_db": snr, "babble": pick4(t["id"]),
                                    "seed": SEED},
                         "license": f"derived: {t['license']} + FLEURS DEV babble (CC-BY-4.0); generated in RAM",
                         "source": f"{t['source']} + babble"})
    # Push-to-talk variant (manifest re-assembled 4 Dec, 22:48): the clean clip is cut to 0.3 s before its first and after its last
    # speech segment before the babble is added. The datasets' own lead-in silence (median 2.0 s in ASGDTS, 1.1 s in
    # FLEURS) filled with babble made the first seconds of a noisy turn background talk only.
    for t in targets:
        for snr in (10, 5):
            rows.append({"id": f"noise-ptt/{snr}dB/{t['id']}", "set": "generated", "block": "T-F", "split": "test",
                         "lang": t["lang"], "reply_truth": t["reply_truth"], "variety": t.get("variety"),
                         "canton": t.get("canton"), "speaker": t.get("speaker"), "target": t["id"],
                         "target_block": t["block"],
                         "recipe": {"kind": "mix", "target": t["id"], "snr_db": snr, "babble": pick4(t["id"]),
                                    "seed": SEED, "lead_in_s": 0.3, "tail_s": 0.3},
                         "license": f"derived: {t['license']} + FLEURS DEV babble (CC-BY-4.0); generated in RAM",
                         "source": f"{t['source']} + babble"})
    write_jsonl(EVAL_MANIFEST, rows)
    c = Counter((r["split"], r["block"]) for r in rows)
    print("eval manifest:", EVAL_MANIFEST.relative_to(REPO), len(rows), "rows;",
          ", ".join(f"{s}/{b} {n}" for (s, b), n in sorted(c.items())))
    fl = Counter(r["lang"] for r in rows if r["block"] == "T-A")
    print("T-A per language:", dict(sorted(fl.items())))
    tc = [r for r in rows if r["block"] == "T-C"]
    print(f"T-C: {len(tc)} clips, {len({r['speaker'] for r in tc})} speakers, "
          f"{dict(Counter(r['canton'] for r in tc))}; DEV ASGDTS speakers: {len(dev_speakers)}")
    return rows


# ============================================================================================ audio (RAM only)
class Audio:
    def __init__(self, manifest: list[dict]):
        import soundfile as sf
        self.sf = sf
        self.by_id = {r["id"]: r for r in manifest}
        self.vad = None
        self._speech_cache: dict[str, np.ndarray] = {}

    def load_vad(self):
        import bench
        self.vad = bench.SileroVAD(MODELS / "silero-vad-v6.3" / "silero_vad.onnx")

    def read(self, cid: str) -> np.ndarray:
        r = self.by_id[cid]
        a, sr = self.sf.read(str(DATA / r["path"]), dtype="float32", always_2d=True)
        a = a.mean(axis=1)
        if sr != SR:
            raise SystemExit(f"{r['path']}: {sr} Hz, expected {SR}")
        return np.ascontiguousarray(a, dtype=np.float32)

    def speech(self, audio: np.ndarray) -> tuple[np.ndarray, list, np.ndarray]:
        segs = self.vad.segments(audio)
        mask = np.zeros(len(audio), dtype=bool)
        for s, e in segs:
            mask[s:e] = True
        sp = np.concatenate([audio[s:e] for s, e in segs]) if segs else audio[:0]
        return sp, segs, mask

    def speech_of(self, cid: str) -> np.ndarray:
        if cid not in self._speech_cache:
            sp, _, _ = self.speech(self.read(cid))
            if len(self._speech_cache) > 64:
                self._speech_cache.clear()
            self._speech_cache[cid] = sp
        return self._speech_cache[cid]

    def babble(self, ids: list[str], n: int, seed_key: str) -> np.ndarray:
        rng = np.random.default_rng(abs(hash_int(seed_key)) % (2 ** 32))
        out = np.zeros(n, dtype=np.float64)
        for cid in ids:
            sp = self.speech_of(cid).astype(np.float64)
            if len(sp) == 0:
                continue
            sp = sp / (np.sqrt(np.mean(sp ** 2)) + 1e-9)
            reps = int(math.ceil((n + len(sp)) / len(sp)))
            tiled = np.tile(sp, reps)
            off = int(rng.integers(0, len(sp)))
            out += tiled[off:off + n]
        return out / max(1, len(ids))

    def make(self, row: dict) -> np.ndarray:
        """Audio of a manifest row: a clip file, or a generated negative / noise mix built in RAM."""
        rec = row.get("recipe")
        if not rec:
            return self.read(row["id"])
        if rec["kind"] == "silence":
            return np.zeros(int(rec["seconds"] * SR), dtype=np.float32)
        if rec["kind"] == "pink":
            n = int(rec["seconds"] * SR)
            rng = np.random.default_rng(rec["seed"])
            spec = np.fft.rfft(rng.standard_normal(n))
            f = np.arange(len(spec))
            f[0] = 1
            x = np.fft.irfft(spec / np.sqrt(f), n)
            x = x / (np.sqrt(np.mean(x ** 2)) + 1e-12) * 10 ** (rec["dbfs"] / 20)
            return x.astype(np.float32)
        if rec["kind"] == "babble":
            n = int(rec["seconds"] * SR)
            b = self.babble(rec["babble"], n, row["id"])
            b = b / (np.sqrt(np.mean(b ** 2)) + 1e-12) * 10 ** (rec["dbfs"] / 20)
            return b.astype(np.float32)
        if rec["kind"] == "mix":
            x = self.read(rec["target"]).astype(np.float64)
            _, segs, mask = self.speech(x.astype(np.float32))
            if "lead_in_s" in rec and segs:       # push-to-talk: the guest starts 0.3 s after the button
                a0 = max(0, segs[0][0] - int(rec["lead_in_s"] * SR))
                b0 = min(len(x), segs[-1][1] + int(rec.get("tail_s", 0.3) * SR))
                x, mask = x[a0:b0], mask[a0:b0]
            ps = float(np.mean(x[mask] ** 2)) if mask.any() else float(np.mean(x ** 2))
            b = self.babble(rec["babble"], len(x), row["id"])
            pb = float(np.mean(b[mask] ** 2)) if mask.any() else float(np.mean(b ** 2))
            g = math.sqrt(ps / (pb * 10 ** (rec["snr_db"] / 10) + 1e-20))
            y = x + g * b
            peak = float(np.max(np.abs(y))) if len(y) else 0.0
            if peak > 0.99:
                y = y / peak * 0.99
            return y.astype(np.float32)
        raise ValueError(rec["kind"])


def hash_int(s: str) -> int:
    return int(hashlib.sha256(s.encode()).hexdigest()[:12], 16)


# ============================================================================================ Whisper (CPU, int8)
class EvalWhisper:
    """bench.py's Whisper wrapper (the P0 settings: int8, feature zero-padding to 30 s, one encoder pass for language
    and transcript) plus the G2 statistics of faster-whisper's own decoder loop (avg_logprob, no_speech_prob,
    compression ratio)."""

    def __init__(self, threads: int):
        import bench
        self.w = bench.Whisper(MODELS / "faster-whisper-large-v3-turbo", threads, "int8")
        self.load_s = self.w.load_s
        self.encoder_passes = 0

    def lid(self, crop: np.ndarray) -> tuple[list[tuple[str, float]], object, dict]:
        t1 = time.perf_counter()
        feats = self.w.features(crop, "feature")
        t2 = time.perf_counter()
        enc = self.w.encode(feats)
        self.encoder_passes += 1
        t3 = time.perf_counter()
        probs = self.w.detect(enc)
        t4 = time.perf_counter()
        return probs, enc, {"feat": round((t2 - t1) * 1000, 1), "enc": round((t3 - t2) * 1000, 1),
                            "det": round((t4 - t3) * 1000, 1)}

    def transcribe(self, enc, lang: str, beam: int = 5) -> dict:
        w = self.w
        t0 = time.perf_counter()
        try:
            tok = w.Tokenizer(w.m.hf_tokenizer, True, task="transcribe", language=lang)
        except Exception:  # noqa: BLE001 - a label the tokenizer does not know: decode in English
            lang = "en"
            tok = w.Tokenizer(w.m.hf_tokenizer, True, task="transcribe", language=lang)
        prompt = tok.sot_sequence + [tok.no_timestamps]
        res = w.m.model.generate(enc, [prompt], beam_size=beam, patience=1, length_penalty=1, max_length=224,
                                 return_scores=True, return_no_speech_prob=True, suppress_blank=True,
                                 suppress_tokens=[-1] + list(tok.non_speech_tokens))[0]
        ids = res.sequences_ids[0]
        text = tok.decode([t for t in ids if t < tok.eot]).strip()
        seq_len = len(ids)
        avg = (res.scores[0] * seq_len) / (seq_len + 1) if res.scores else None
        return {"decode_lang": lang, "text": text, "avg_logprob": None if avg is None else round(float(avg), 4),
                "no_speech_prob": round(float(res.no_speech_prob), 4), "compression_ratio":
                round(compression_ratio(text), 3), "n_tokens": seq_len,
                "asr_ms": round((time.perf_counter() - t0) * 1000, 1)}


# ============================================================================================ measure
CROP_ORDER = {"2": 0, "3": 1, "full": 2, "1": 3, "5": 4, "turn": 0, "0.8": 5}


def crop_plan(row: dict, clip_speech_s: float | None) -> list[str]:
    if row["block"] in ("T-E", "T-G"):
        return ["turn"]
    if row["block"] == "T-F":
        # the first recipe (the datasets' own lead-in) keeps its 2 s crops only; the push-to-talk recipe gets 2 s and
        # whole turns. Its 3 s crops were dropped from the plan at 23:43 on 4 Dec for time (about 30 min of CPU on a
        # shared laptop), before any of them was measured.
        return ["2", "full"] if "lead_in_s" in (row.get("recipe") or {}) else ["2"]
    extra = ["0.8"] if row["block"] == "T-A" and row.get("lang") in ("fr", "it", "en") else []  # scripted (b)
    if clip_speech_s is None:
        return list(CROPS) + extra
    return [L for L in CROPS if L == "full" or clip_speech_s >= float(L)] + extra


def priority(row: dict, crop: str) -> tuple:
    """The A1 headline first (clean hotel-language and Swiss German turns at 2 s), then 3 s and whole turns, then the
    blocks that test other behaviour (negatives, lb/pl, other languages, the 0.8 s crops of scripted session b),
    then noise at 2 s with the hotel languages' 1 s and 5 s crops, then the other languages' 1 s and 5 s crops, then
    noise on whole turns. An interrupted run stays useful."""
    b = row["block"]
    hotel = row.get("reply_truth") in SUPPORTED
    clean_hotel = b in ("T-A", "T-B", "T-C") and hotel
    if clean_hotel and crop == "2":
        tier = 0
    elif clean_hotel and crop in ("3", "full"):
        tier = 1
    elif b in ("T-E", "T-G") or crop == "0.8" or (b in ("T-A", "T-D") and crop in ("2", "3", "full")):
        tier = 2
    elif clean_hotel or (b == "T-F" and crop == "2"):
        tier = 3
    elif b in ("T-A", "T-D"):              # the other languages at 1 s and 5 s (top-1 per language and length)
        tier = 4
    elif b == "T-F" and crop == "full":
        tier = 5
    else:
        tier = 6
    snr = (row.get("recipe") or {}).get("snr_db", 0)
    return (tier, CROP_ORDER.get(crop, 9), -snr, b, row["id"])


def measure(a) -> None:
    os.environ.setdefault("OMP_WAIT_POLICY", "PASSIVE")
    if os.environ.get("CT2_USE_MKL"):
        raise SystemExit("CT2_USE_MKL is set: never on this laptop (bench.md 3.6)")
    manifest = [r for r in jsonl(EVAL_MANIFEST) if r["split"] == "test"]
    if a.blocks:
        keep = set(a.blocks.split(","))
        manifest = [r for r in manifest if r["block"] in keep]
    live = load_live() if a.live else []
    manifest += live
    if not manifest:
        raise SystemExit("nothing to measure: run `assemble` first")
    mem = mem_available_mb()
    if mem < a.min_mem_mb:
        raise SystemExit(f"MemAvailable {mem} MB < {a.min_mem_mb} MB: not starting a second Whisper instance")
    au = Audio(manifest + [r for r in jsonl(EVAL_MANIFEST) if r["block"] == "DEV"])
    for r in live:
        au.by_id[r["id"]] = r
    au.load_vad()
    done = {(r["id"], r["crop"]) for r in jsonl(ACOUSTIC)}
    # clip speech length (VAD over the clean clip) decides which crops exist; generated rows are planned as listed
    t0 = time.perf_counter()
    clip_speech: dict[str, float] = {}
    for r in manifest:
        if not r.get("recipe") and r["block"] != "T-G":
            sp, _, _ = au.speech(au.read(r["id"]))
            clip_speech[r["id"]] = len(sp) / SR
    print(f"# VAD over {len(clip_speech)} clean clips in {time.perf_counter() - t0:.1f} s", flush=True)
    work = []
    for r in manifest:
        for L in crop_plan(r, clip_speech.get(r["id"])):
            if (r["id"], L) not in done:
                work.append((priority(r, L), r, L))
    work.sort(key=lambda x: x[0])
    if a.hotel_first:                      # restart of 5 Dec: de/fr/it/en and Swiss German before the other languages
        work.sort(key=lambda x: (x[1].get("reply_truth") not in SUPPORTED, x[0]))
    if a.limit:
        work = work[:a.limit]
    print(f"# {len(work)} crops to measure ({len(done)} already in {ACOUSTIC.name}); MemAvailable {mem} MB, "
          f"load {loadavg()}", flush=True)
    if a.dry_run:
        c = Counter((r["block"], r.get("lang"), L, "ptt" if "lead_in_s" in (r.get("recipe") or {}) else "")
                    for _, r, L in work)
        for k, n in c.items():             # in the order they would run (first occurrence)
            print(f"  {n:4d}  {' '.join(str(x) for x in k if x)}", flush=True)
        return
    if not work:
        return
    w = EvalWhisper(a.threads)
    env = {"model_load_s": round(w.load_s, 2), "rss_after_load_mib": round(proc_status_mib("VmRSS"), 1)}
    warm = np.random.default_rng(0).normal(0, 0.01, SR * 2).astype(np.float32)
    probs, enc, _ = w.lid(warm)
    w.transcribe(enc, "en", 1)
    print(f"# model loaded in {env['model_load_s']} s, RSS {env['rss_after_load_mib']} MiB", flush=True)
    t_start = time.perf_counter()
    last_row = None
    if ACOUSTIC.exists():                  # a run stopped mid-line leaves a cut tail: drop it before appending
        raw = ACOUSTIC.read_bytes()
        if raw and not raw.endswith(b"\n"):
            ACOUSTIC.write_bytes(raw[: raw.rfind(b"\n") + 1])
            print("# dropped a cut last line of the previous run", flush=True)
    import signal
    stop = {"sig": None}

    def _stop(signum, _frame):             # SIGTERM / SIGINT: finish the current crop, then stop cleanly
        stop["sig"] = signum
    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)
    with ACOUSTIC.open("a", encoding="utf-8") as fo:
        for i, (_, r, L) in enumerate(work):
            if stop["sig"] is not None:
                print(f"# signal {stop['sig']}: stopped after {i} crops (resume with the same command)", flush=True)
                break
            if a.max_minutes and time.perf_counter() - t_start > a.max_minutes * 60:
                print(f"# time budget reached after {i} crops", flush=True)
                break
            if mem_available_mb() < a.stop_mem_mb:
                waited = 0
                while mem_available_mb() < a.stop_mem_mb and waited < 600:
                    print(f"# MemAvailable under {a.stop_mem_mb} MB: pausing 15 s", flush=True)
                    time.sleep(15)
                    waited += 15
                if mem_available_mb() < a.stop_mem_mb:
                    print("# still short of memory after 10 min: stopping (resume later; finished crops are kept)",
                          flush=True)
                    break
            rec = measure_one(au, w, r, L)
            fo.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fo.flush()
            last_row = rec
            if (i + 1) % 25 == 0:
                el = time.perf_counter() - t_start
                print(f"  {i + 1}/{len(work)} crops, {el / 60:.1f} min, {el / (i + 1):.2f} s per crop, "
                      f"rss {proc_status_mib('VmRSS'):.0f} MiB, MemAvailable {mem_available_mb()} MB, "
                      f"load {loadavg()}, last {last_row['id']} {last_row['crop']}", flush=True)
    print(f"# done: {w.encoder_passes} encoder passes, peak RSS {proc_status_mib('VmHWM'):.0f} MiB", flush=True)


def measure_one(au: Audio, w: EvalWhisper, r: dict, L: str) -> dict:
    t0 = time.perf_counter()
    audio = au.make(r)
    t1 = time.perf_counter()
    sp, segs, _ = au.speech(audio)
    t2 = time.perf_counter()
    clip_speech_s = len(sp) / SR
    rec = {"id": r["id"], "block": r["block"], "crop": L, "lang": r.get("lang"), "reply_truth": r.get("reply_truth"),
           "clip_s": round(len(audio) / SR, 3), "clip_speech_s": round(clip_speech_s, 3), "n_segments": len(segs),
           "load": loadavg(), "mem_mb": mem_available_mb(), "engine": "cpu-int8", "t": now_iso(),
           "ms": {"make": round((t1 - t0) * 1000, 1), "vad": round((t2 - t1) * 1000, 1)}}
    if L in ("full", "turn"):
        crop = sp[:SR * 30]
        speech_s = min(clip_speech_s, 30.0)
    else:
        n = int(float(L) * SR)
        if len(sp) < n:
            rec.update(missing=True, speech_s=round(clip_speech_s, 3))
            return rec
        crop = sp[:n]
        speech_s = float(L)
    rec["speech_s"] = round(speech_s, 3)
    if speech_s < RR.MIN_SPEECH_ANY:
        rec.update(no_speech=True, top=None, p=0.0, probs=[])
        return rec
    probs, enc, ms = w.lid(crop)
    rec["ms"].update(ms)
    top, p = probs[0]
    pd = {k: v for k, v in probs}
    dl = provisional_lang(top, p, speech_s, pd, None, UI_DEFAULT)
    tr = w.transcribe(enc, dl, 5)
    rec["ms"]["asr"] = tr.pop("asr_ms")
    rec.update(top=top, p=round(float(p), 5), probs=[[k, round(float(v), 6)] for k, v in probs if v >= 1e-4],
               **tr)
    if r["block"] == "T-G":                # consented audio: numbers only, never the words
        rec.update(variety=r.get("variety"), noise=r.get("noise"), prompt=r.get("prompt"), speaker=r.get("speaker"),
                   mic=r.get("mic"))
        rec["text_flags"] = live_text_flags(rec)
        if r.get("ref") and rec.get("text") is not None and reply_truth(r.get("lang")):
            import bench
            e, nref, kind = bench.error_rate(r["ref"], rec["text"], reply_truth(r["lang"]))
            rec["wer"] = {"errors": e, "ref_words": nref, "kind": kind}
        rec.pop("text", None)
    return rec


_LIVE_RULE = None


def live_text_flags(rec: dict) -> dict:
    """Stage 7-8 of the production Listener on a consented turn, run at measure time so that only flags are kept:
    G2, the request patterns, G3, and (only for a language name without a request form) one Apertus judge call."""
    global _LIVE_RULE
    if _LIVE_RULE is None:
        _LIVE_RULE = Rule("auto")
    rule = _LIVE_RULE
    text = rec.get("text") or ""
    g2 = bool(rule.garbage(rec)) if rec.get("top") else False
    t2 = "" if g2 else text
    req = rule.request(t2) if t2 else None
    cf = bool(rule.content_free(t2)) if t2 else False
    judge = None
    if t2 and req is None and rule.mentions(t2, None):
        try:
            j = apertus_judge(t2, None)
            judge = {k: j.get(k) for k in ("letter", "p", "lang", "accepted")}
        except Exception as e:  # noqa: BLE001 - no judge answer means no request, as in production
            judge = {"error": type(e).__name__, "accepted": False}
    return {"garbage": g2, "content_free": cf, "request": req, "judge": judge, "words": len(norm_words(t2)),
            "swiss_flag": bool(t2 and rule.swiss(t2, rec.get("decode_lang")))}


def load_live() -> list[dict]:
    """T-G: /dev/shm/hemy-voice-consented/manifest.jsonl, one line per clip: {"file": "P01_05.wav", "participant":
    "P01", "variety": "Basel", "lang": "de", "prompt": 5, "noise": "quiet"|"talk"}. Audio stays in /dev/shm."""
    m = LIVE_DIR / "manifest.jsonl"
    rows = []
    for x in jsonl(m):
        f = LIVE_DIR / Path(x["file"]).name
        if not f.exists():
            continue
        rows.append({"id": f"live/{x['participant']}/{x.get('prompt')}/{x.get('noise', '')}", "set": "live",
                     "block": "T-G", "split": "test", "lang": x["lang"], "reply_truth": reply_truth(x["lang"]),
                     "variety": x.get("variety"), "speaker": x["participant"], "path": str(f), "prompt": x.get("prompt"),
                     "noise": x.get("noise"), "ref": x.get("ref"), "mic": x.get("mic"),
                     "license": "consented, local only, deleted by Sat 14:00",
                     "source": "T-G live recording (never stored in the repo)"})
    return rows


# ============================================================================================ calibrate (DEV only)
def dev_outcome(top: str, lang: str) -> bool:
    """Is a decision on Whisper's top label right for a DEV clip of language `lang`?"""
    truth = reply_truth(lang)
    rl = RR.reply_lang_of(top)
    if rl is not None:
        return rl == truth
    return truth is None and top == lang


def calibrate(_a=None) -> dict:
    """Thresholds from DEV only: the benchmark's stored per-crop results (no model run). Pre-declared selection: among
    the grid points with 0 wrong first-turn decisions on DEV (both engines pooled), the one that decides the most
    turns; ties go to the higher probability gate, then the longer minimum speech. The binding values (VOICE.md 4.10)
    are compared with the selection and then frozen for the test."""
    engines = {"igpu": (RR.load("bench_lidpipe_clips.jsonl") + RR.load("bench_lidpipe_asgdts_clips.jsonl"), "wcpp"),
               "cpu": (RR.load("bench_clips.jsonl"), "feature")}
    cells = {e: [(L, sp, top, p, r["lang"]) for r, L, sp, top, p, _ in RR.crops(rows, key)]
             for e, (rows, key) in engines.items()}
    grid = []
    for S in (1.0, 2.0, 3.0):
        for P in (0.5, 0.6, 0.7, 0.8, 0.9, 0.95):
            for slav in (False, True):
                row = {"min_speech_s": S, "p_act": P, "slavic_rule": slav}
                tot_d = tot_w = 0
                for e, cs in cells.items():
                    d = w = n = 0
                    for L, sp, top, p, lang in cs:
                        n += 1
                        if sp < S or p < P:
                            continue
                        if slav and top in RR.SLAVIC_PAIR and sp < RR.SLAVIC_MIN_S and p < RR.P_STRONG:
                            continue
                        d += 1
                        w += 0 if dev_outcome(top, lang) else 1
                    row[e] = {"crops": n, "decided": d, "wrong": w, "wrong_rate": rate(w, d)}
                    tot_d += d
                    tot_w += w
                row["decided"], row["wrong"] = tot_d, tot_w
                grid.append(row)
    ok = [g for g in grid if g["wrong"] == 0]
    best = max(ok, key=lambda g: (g["decided"], g["p_act"], g["min_speech_s"])) if ok else None
    # one-turn switch threshold: settled in another of the four, the guest's language heard at >= 2 s
    strong = []
    for P in (0.7, 0.8, 0.9, 0.95):
        d = w = 0
        for e, cs in cells.items():
            for L, sp, top, p, lang in cs:
                truth = reply_truth(lang)
                if truth is None or sp < RR.MIN_SPEECH_ACT or p < P:
                    continue
                rl = RR.reply_lang_of(top)
                if rl is None:
                    continue
                d += 1
                w += 0 if rl == truth else 1
        strong.append({"p_strong": P, "one_turn_switches": d, "wrong": w, "wrong_rate": rate(w, d)})
    ok_s = [s for s in strong if s["wrong"] == 0]
    best_s = min(ok_s, key=lambda s: s["p_strong"]) if ok_s else None
    binding = {"min_speech_act_s": RR.MIN_SPEECH_ACT, "p_act": RR.P_ACT, "p_strong": RR.P_STRONG,
               "slavic_min_s": RR.SLAVIC_MIN_S}
    b_row = next(g for g in grid if g["min_speech_s"] == RR.MIN_SPEECH_ACT and g["p_act"] == RR.P_ACT
                 and g["slavic_rule"])
    out = {
        "generated_at": now_iso(), "data": "DEV only: bench_lidpipe_clips.jsonl + bench_lidpipe_asgdts_clips.jsonl "
        "(iGPU, whisper.cpp FP16) and bench_clips.jsonl (CPU, faster-whisper int8); crops 1/2/3/5 s and whole clip",
        "selection_rule": "0 wrong first-turn decisions on DEV pooled over both engines; then most decided turns; ties "
                          "to the higher p gate, then the longer minimum speech",
        "selected": {k: best[k] for k in ("min_speech_s", "p_act", "slavic_rule", "decided", "wrong")} if best else None,
        "selected_p_strong": best_s, "binding": binding,
        "binding_on_dev": {k: b_row[k] for k in ("decided", "wrong", "igpu", "cpu")},
        "frozen_for_test": binding,
        "grid": grid, "p_strong_grid": strong,
        "note": "The test uses the binding values of VOICE.md 4.10 (they may only move by the A1 fallback). If the "
                "selection above is more permissive than the binding values, the binding values keep a margin.",
    }
    write_json(CALIB, out)
    print(f"calibration (DEV only) -> {CALIB.relative_to(REPO)}")
    print("| min speech | p gate | Slavic rule | decided (iGPU + CPU) | wrong |")
    print("|---|---|---|---|---|")
    for g in grid:
        if g["slavic_rule"] or g["p_act"] in (0.5, 0.7):
            print(f"| {g['min_speech_s']} s | {g['p_act']} | {'yes' if g['slavic_rule'] else 'no'} | {g['decided']} | "
                  f"{g['wrong']} |")
    print("selected:", out["selected"], "| one-turn switch threshold:", best_s and best_s["p_strong"],
          "| binding:", binding, "| binding on DEV:", b_row["decided"], "decided,", b_row["wrong"], "wrong")
    return out


# ============================================================================================ report helpers
@dataclass
class Crop:
    rec: dict
    row: dict
    turn: Turn
    glot: tuple | None = None         # GlotLID v4 (label, p) on the production transcript, when fasttext is there

    @property
    def L(self) -> str:
        return self.rec["crop"]


def make_turn(rec: dict, judge: dict, rule: "Rule", stats: Counter | None = None) -> Turn:
    """Stage 7-8 of hemy.voice.lid.Listener.listen on a measured crop: G2 drops the transcript, then the request
    patterns, G3, and the Apertus judge (cached answers) for a language name without a request form."""
    speech_s = float(rec.get("speech_s") or 0.0)
    if not rec.get("top"):
        return Turn(speech_s=speech_s, top=None, p=0.0, probs={})
    if rec.get("text_flags") is not None and "text" not in rec:
        f = rec["text_flags"]                     # T-G: flags computed at measure time, the words are gone
        j = f.get("judge") or {}
        req = f.get("request") or (j.get("lang") if j.get("accepted") else None)
        return Turn(speech_s=speech_s, top=rec.get("top"), p=float(rec.get("p") or 0.0),
                    probs=dict(rec.get("probs") or []), garbage=bool(f.get("garbage")),
                    content_free=bool(f.get("content_free")), request=req, transcript="")
    text = rec.get("text") or ""
    g2 = bool(rule.garbage(rec))
    if g2:
        text = ""
    req = rule.request(text) if text else None
    cf = rule.content_free(text) if text else False
    if text and req is None and rule.mentions(text, None):
        j = judge.get(rec.get("text") or "")
        if stats is not None:
            stats["judge_needed"] += 1
            stats["judge_cached" if j else "judge_missing"] += 1
        if j and j.get("accepted"):
            req = j["lang"]
            if stats is not None:
                stats["judge_request"] += 1
    return Turn(speech_s=speech_s, top=rec.get("top"), p=float(rec.get("p") or 0.0), probs=dict(rec.get("probs") or []),
                garbage=g2, content_free=cf, request=req, transcript=text)


def other_of(truth: str | None) -> str:
    return "en" if truth != "en" else "de"


def scenario(rule: Rule, turn: Turn, sc: str, truth: str | None) -> dict:
    st = St()
    if sc == "S1":
        return rule.fn(turn, st, UI_DEFAULT, "default")
    if sc == "S2":
        st.lang, st.source = truth, "voice"
        return rule.fn(turn, st, truth, "default")
    o = other_of(truth)
    if sc == "S3":
        st.lang, st.source = o, "voice"
        return rule.fn(turn, st, o, "default")
    if sc == "S4":
        return rule.fn(turn, st, o, "tap")
    raise ValueError(sc)


def judge_s1(res: dict, lang: str | None, truth: str | None) -> str:
    """Outcome of a first turn: right / wrong (decided), or ask."""
    if res["decision"] == "switch":
        return "right" if truth is not None and res["reply_lang"] == truth else "wrong"
    if res["decision"] == "ask" and res.get("heard"):
        return "right" if truth is None and res["heard"] == lang else "wrong"
    return "ask"


# ---------------------------------------------------------------- component arms (what the fusion buys)
def arm_decision(arm: str, turn: Turn, cur: str | None) -> tuple[str, str | None]:
    """A component alone, without the session logic: -> ('switch', lang) | ('heard', lang) | ('none', None).
    cur = the session language (None on a first turn); a 'switch' to cur is reported as 'none'."""
    if turn.top is None:
        return ("none", None)
    top, p, s = turn.top, turn.p, turn.speech_s
    if arm == "closed4":
        probs = {l: turn.probs.get(l, 0.0) for l in SUPPORTED}
        tot = sum(probs.values()) or 1.0
        l = max(probs, key=probs.get)
        if probs[l] / tot >= 0.8 and s >= 0.3:
            return ("switch", l) if l != cur else ("none", None)
        return ("none", None)
    gate = {"whisper": True, "whisper+p": p >= RR.P_ACT, "whisper+len": s >= RR.MIN_SPEECH_ACT,
            "acoustic_gate": RR.confident(top, p, s)}[arm]
    if not gate:
        return ("none", None)
    rl = RR.reply_lang_of(top)
    if rl is None:
        return ("heard", top)
    return ("switch", rl) if rl != cur else ("none", None)


GLOT_TO_WHISPER = {"deu": "de", "gsw": "de", "bar": "de", "ltz": "lb", "fra": "fr", "ita": "it", "eng": "en",
                   "spa": "es", "por": "pt", "nld": "nl", "rus": "ru", "ukr": "uk", "arb": "ar", "ara": "ar",
                   "arz": "ar", "ary": "ar", "cmn": "zh", "zho": "zh", "yue": "zh", "jpn": "ja", "tur": "tr",
                   "pol": "pl", "afr": "af", "dan": "da", "swe": "sv", "nob": "no", "nor": "no", "nno": "nn"}


def glotlid_attach(crops: list["Crop"]) -> str | None:
    """GlotLID v4 (cis-lmu/glotlid@e9592e0a, fasttext-turbo) on the transcript the production pipeline keeps (after
    G2). Returns the model path used, or None when fasttext or the model is missing (the arms are then left out)."""
    path = MODELS / "glotlid" / "model_v4.ftz"
    try:
        import fasttext
    except Exception:  # noqa: BLE001
        return None
    if not path.exists():
        return None
    m = fasttext.load_model(str(path))
    for c in crops:
        t = " ".join((c.turn.transcript or "").split())
        if t:
            labels, probs = m.predict(t, k=1)
            c.glot = (labels[0].replace("__label__", ""), float(probs[0]))
    del m
    return str(path)


def glot_lang(c: "Crop") -> str | None:
    if not c.glot:
        return None
    code = c.glot[0].split("_")[0]
    return GLOT_TO_WHISPER.get(code, code)


ARMS = (("whisper", "Whisper LID alone (act on the top label every turn)"),
        ("whisper+p", "Whisper + probability gate p >= 0.70 only"),
        ("whisper+len", "Whisper + speech gate >= 2.0 s only"),
        ("closed4", "Whisper renormalised over the four hotel languages, act at p >= 0.8 (bench 3.4)"),
        ("acoustic_gate", "Whisper + both gates + Slavic pair rule (no text checks, no session state)"),
        ("rule_v1", "Rule v1: gates + G2/G3 text checks + spoken requests + sticky session state (production)"))


# ---------------------------------------------------------------- sessions
def run_session(rule: Rule, turns: list[tuple[Turn, str | None, str | None]], arm: str = "rule_v1",
                taps: bool = False, lock_first: str | None = None) -> list[dict]:
    """turns: (Turn, spoken language, reply truth of that speaker). The kiosk follows 6.2: after a first-turn ask it
    continues in buttons[0] with ui_source 'auto' (nobody taps); after a switch it shows reply_lang."""
    st = St()
    ui_lang, ui_src = (lock_first, "tap") if lock_first else (UI_DEFAULT, "default")
    log = []
    cur = None
    for i, (t, lang, truth) in enumerate(turns):
        before = st.lang if arm == "rule_v1" else cur
        if arm == "rule_v1":
            res = rule.fn(t, st, ui_lang, ui_src)
            ui_src = "default"
            if res["decision"] == "switch":
                ui_lang = res["reply_lang"]
            elif res["decision"] == "ask" and before is None and st.lang is None:
                ui_lang, ui_src = res["reply_lang"], "auto"
            dec, new = res["decision"], (res["reply_lang"] if res["decision"] == "switch" else None)
            heard = res.get("heard")
            offer = res.get("offer")
            after = st.lang
        else:
            if lock_first and i == 0:
                cur = lock_first
                before = cur
            kind, l = arm_decision(arm, t, cur)
            dec, new, heard, offer = ("switch", l, None, None) if kind == "switch" else (
                ("ask", None, l, None) if kind == "heard" else ("stay", None, None, None))
            if kind == "switch":
                cur = l
            after = cur
        log.append({"i": i, "lang": lang, "truth": truth, "before": before, "after": after, "decision": dec,
                    "new": new, "heard": heard, "offer": offer})
    return log


def session_counts(logs: list[list[dict]]) -> dict:
    c = Counter()
    for log in logs:
        c["sessions"] += 1
        for e in log:
            c["turns"] += 1
            if e["decision"] == "switch":
                c["switches"] += 1
                if e["new"] != e["truth"]:
                    c["wrong_switch"] += 1          # switched to a language the guest is not speaking
                if e["before"] is not None and e["before"] == e["truth"]:
                    c["unwanted_switch"] += 1       # left the language the guest is speaking
            if e["heard"] and e["truth"] is not None:
                c["false_heard"] += 1
            if e["offer"]:
                c["chips"] += 1
        last = log[-1]
        c["ends_in_guest_language"] += int(last["after"] == last["truth"] and last["truth"] is not None)
        c["ends_supported_guest"] += int(last["truth"] is not None)
    return {"sessions": c["sessions"], "turns": c["turns"], "switches": c["switches"],
            "wrong_switches": rate(c["wrong_switch"], c["turns"]),
            "unwanted_switches": rate(c["unwanted_switch"], c["turns"]),
            "false_heard": rate(c["false_heard"], c["turns"]), "chips": c["chips"],
            "ends_in_guest_language": rate(c["ends_in_guest_language"], c["ends_supported_guest"])}


# ============================================================================================ report
JUDGE_STATS: Counter = Counter()


def load_judge_cache() -> dict:
    d = json.loads(EXPLICIT.read_text()) if EXPLICIT.exists() else {}
    return d.get("audio_judge", {}).get("answers", {})


def report(a) -> None:
    rule = Rule(a.rule)
    man = {r["id"]: r for r in jsonl(EVAL_MANIFEST)}
    recs = jsonl(ACOUSTIC)
    judge = load_judge_cache() if a.judge == "cached" else {}
    # newest line wins per (id, crop)
    by_key: dict = {}
    for r in recs:
        by_key[(r["id"], r["crop"])] = r
    crops: list[Crop] = []
    for (cid, L), r in by_key.items():
        row = man.get(cid) or {"id": cid, "block": r.get("block"), "lang": r.get("lang"),
                               "reply_truth": r.get("reply_truth"), "variety": r.get("variety"),
                               "speaker": r.get("speaker"), "noise": r.get("noise"), "prompt": r.get("prompt")}
        if r.get("missing") or L in (row.get("exclude_crops") or ()):
            continue
        crops.append(Crop(r, row, make_turn(r, judge, rule, JUDGE_STATS)))
    a.attempted = by_key
    print(f"# rule under test: {rule.name}" + (f" (builder: {rule.builder_error})" if rule.builder_error else ""))
    print(f"# {len(crops)} measured crops from {ACOUSTIC.name}")
    out = build_report(a, rule, crops, man)
    out["test"]["explicit"] = out["test"].get("explicit") or {}
    out["test"]["explicit"]["replay_judge"] = {
        "what": "test transcripts that name a language without a request form (they go to the judge in production)",
        "needed": JUDGE_STATS["judge_needed"], "cached": JUDGE_STATS["judge_cached"],
        "missing": JUDGE_STATS["judge_missing"], "accepted": JUDGE_STATS["judge_request"]}
    print(f"# judge replay: {out['test']['explicit']['replay_judge']}")
    write_json(OUT_JSON, out)
    write_clip_lines(rule, crops)
    print(f"-> {OUT_JSON.relative_to(REPO)} and {CLIPS_OUT.relative_to(REPO)}")
    md = render_md(out)
    (DATA / "eval_tables.md").write_text(md, encoding="utf-8")
    write_eval_doc(md, out)
    print(md)


def sel(crops: list[Crop], blocks=None, L=None, hotel=None, lang=None, snr=None) -> list[Crop]:
    out = []
    for c in crops:
        if blocks and c.row.get("block") not in blocks:
            continue
        if L and c.L not in (L if isinstance(L, (tuple, list, set)) else (L,)):
            continue
        if hotel is True and c.row.get("reply_truth") not in SUPPORTED:
            continue
        if hotel is False and c.row.get("reply_truth") in SUPPORTED:
            continue
        if lang and c.row.get("lang") != lang:
            continue
        if snr is not None and (c.row.get("recipe") or {}).get("snr_db") != snr:
            continue
        out.append(c)
    return out


def first_turn_table(rule: Rule, cs: list[Crop]) -> dict:
    k = Counter()
    for c in cs:
        truth, lang = c.row.get("reply_truth"), c.row.get("lang")
        res = scenario(rule, c.turn, "S1", truth)
        o = judge_s1(res, lang, truth)
        k[o] += 1
        k["n"] += 1
        if res["reason"]:
            k["reason:" + res["reason"]] += 1
        if o == "ask" and truth in SUPPORTED:
            k["ask_supported"] += 1
            b = res.get("buttons") or []
            k["ask_first_right"] += int(bool(b) and b[0] == truth)
            k["ask_top2_right"] += int(truth in b[:2])
    decided = k["right"] + k["wrong"]
    return {"n": k["n"], "decided": decided, "right": k["right"], "wrong": k["wrong"],
            "wrong_rate": rate(k["wrong"], decided), "decided_rate": rate(decided, k["n"]),
            "right_rate": rate(k["right"], k["n"]),
            "ask_rate": rate(k["ask"], k["n"]),
            "ask_first_button_right": rate(k["ask_first_right"], k["ask_supported"]),
            "ask_right_on_two_buttons": rate(k["ask_top2_right"], k["ask_supported"]),
            "reasons": {r[7:]: v for r, v in sorted(k.items()) if r.startswith("reason:")}}


def settled_table(rule: Rule, cs: list[Crop]) -> dict:
    k = Counter()
    for c in cs:
        truth = c.row.get("reply_truth")
        if truth not in SUPPORTED:
            continue
        r2 = scenario(rule, c.turn, "S2", truth)
        k["s2_n"] += 1
        k["s2_switch"] += int(r2["decision"] == "switch" and r2["reply_lang"] != truth)
        k["s2_chip"] += int(bool(r2.get("offer")))
        k["s2_heard"] += int(bool(r2.get("heard")))
        r3 = scenario(rule, c.turn, "S3", truth)
        k["s3_n"] += 1
        if r3["decision"] == "switch":
            k["s3_switched_right" if r3["reply_lang"] == truth else "s3_switched_wrong"] += 1
        elif r3.get("heard"):
            k["s3_heard"] += 1
        elif r3.get("offer"):
            k["s3_chip_right" if r3["offer"] == truth else "s3_chip_wrong"] += 1
        else:
            k["s3_stayed"] += 1
        r4 = scenario(rule, c.turn, "S4", truth)
        k["s4_n"] += 1
        k["s4_switch"] += int(r4["decision"] == "switch")
        k["s4_chip"] += int(bool(r4.get("offer")))
    return {"S2_same_language": {"n": k["s2_n"], "unwanted_switches": rate(k["s2_switch"], k["s2_n"]),
                                 "chips": k["s2_chip"], "false_heard": k["s2_heard"]},
            "S3_changed_language": {"n": k["s3_n"], "switched_right": rate(k["s3_switched_right"], k["s3_n"]),
                                    "switched_wrong": rate(k["s3_switched_wrong"], k["s3_n"]),
                                    "chip_right": k["s3_chip_right"], "chip_wrong": k["s3_chip_wrong"],
                                    "heard": k["s3_heard"], "stayed": k["s3_stayed"]},
            "S4_locked": {"n": k["s4_n"], "switches": rate(k["s4_switch"], k["s4_n"]), "chips": k["s4_chip"]}}


def lid_table(cs: list[Crop]) -> dict:
    ok = okr = n = 0
    conf = Counter()
    for c in cs:
        if c.turn.top is None:
            continue
        n += 1
        lang, truth = c.row.get("lang"), c.row.get("reply_truth")
        ok += int(c.turn.top == lang)
        okr += int((RR.reply_lang_of(c.turn.top) == truth) if truth else c.turn.top == lang)
        if c.turn.top != lang:
            conf[f"{lang}->{c.turn.top}"] += 1
    return {"top1_open_set": rate(ok, n), "reply_language_right": rate(okr, n),
            "confusions": dict(conf.most_common())}


def veto_turn(rule: Rule, c: Crop, sc: str = "S1", truth: str | None = None) -> Turn:
    """P1 GlotLID veto exactly as hemy.voice.lid.Listener: a provisional switch (on the session state of scenario
    `sc`) becomes not confident when the transcript is clearly another of the four (p >= 0.9, at least 4 words) and
    no request was spoken. The transcript is the one decoded for the first turn (one decode per crop)."""
    t = c.turn
    if not c.glot or t.request or not t.transcript:
        return t
    prov = scenario(rule, Turn(t.speech_s, t.top, t.p, t.probs), sc, truth)
    fam = glot_lang(c)
    fam = "de" if fam == "lb" else fam
    if (prov["decision"] == "switch" and fam in SUPPORTED and fam != prov["reply_lang"] and c.glot[1] >= 0.9
            and len(rule.mod.words(t.transcript) if rule.mod and hasattr(rule.mod, "words")
                    else norm_words(t.transcript)) >= 4):
        return Turn(t.speech_s, t.top, t.p, t.probs, t.garbage, True, t.request, t.transcript)
    return t


def component_table(rule: Rule, cs: list[Crop], with_glot: bool = False) -> dict:
    """S1 (first turn) and S2 (settled in the guest's language) for each component alone and for rule v1."""
    out = {}
    arms = list(ARMS)
    if with_glot:
        arms += [("glotlid", "GlotLID v4 alone on the production transcript (it is decoded in Whisper's provisional "
                              "language, so it inherits that choice)"),
                 ("rule_v1+veto", "Rule v1 + GlotLID transcript veto (P1, off by default in production)")]
    for arm, label in arms:
        k = Counter()
        for c in cs:
            truth, lang = c.row.get("reply_truth"), c.row.get("lang")
            if arm == "rule_v1":
                o = judge_s1(scenario(rule, c.turn, "S1", truth), lang, truth)
            elif arm == "rule_v1+veto":
                r_v = scenario(rule, veto_turn(rule, c), "S1", truth)
                r_0 = scenario(rule, c.turn, "S1", truth)
                o = judge_s1(r_v, lang, truth)
                k["changed_vs_rule_v1"] += int((r_v["decision"], r_v.get("reply_lang"), r_v.get("heard"))
                                               != (r_0["decision"], r_0.get("reply_lang"), r_0.get("heard")))
            elif arm == "glotlid":
                gl = glot_lang(c)
                rl = RR.reply_lang_of(gl) if gl else None
                if gl is None:
                    o = "ask"
                elif rl:
                    o = "right" if truth is not None and rl == truth else "wrong"
                else:
                    o = "right" if truth is None and gl == lang else "wrong"
            else:
                kind, l = arm_decision(arm, c.turn, None)
                if kind == "switch":
                    o = "right" if truth is not None and l == truth else "wrong"
                elif kind == "heard":
                    o = "right" if truth is None and l == lang else "wrong"
                else:
                    o = "ask"
            k[o] += 1
            k["n"] += 1
            if truth in SUPPORTED:
                k["n_settled"] += 1
                if arm in ("rule_v1", "rule_v1+veto"):
                    r2 = scenario(rule, veto_turn(rule, c, "S2", truth) if arm == "rule_v1+veto" else c.turn,
                                  "S2", truth)
                    bad = (r2["decision"] == "switch" and r2["reply_lang"] != truth) or bool(r2.get("heard"))
                elif arm == "glotlid":
                    gl = glot_lang(c)
                    rl = RR.reply_lang_of(gl) if gl else None
                    bad = gl is not None and rl != truth
                else:
                    kind, l = arm_decision(arm, c.turn, truth)
                    bad = kind in ("switch", "heard")
                k["settled_bad"] += int(bad)
        d = k["right"] + k["wrong"]
        out[arm] = {"label": label, "n": k["n"], "first_turn_decided": d, "first_turn_wrong": rate(k["wrong"], d),
                    "first_turn_ask_rate": rate(k["ask"], k["n"]),
                    "settled_wrong_change": rate(k["settled_bad"], k["n_settled"])}
        if arm == "rule_v1+veto":
            out[arm]["first_turn_changed_vs_rule_v1"] = k["changed_vs_rule_v1"]
    return out


def reliability(cs: list[Crop]) -> dict:
    bins = ((0.0, 0.5), (0.5, 0.7), (0.7, 0.8), (0.8, 0.9), (0.9, 1.01))
    out = {}
    for L in CROPS:
        row = {}
        for lo, hi in bins:
            k = n = 0
            for c in cs:
                if c.L != L or c.turn.top is None or not (lo <= c.turn.p < hi):
                    continue
                n += 1
                truth, lang = c.row.get("reply_truth"), c.row.get("lang")
                k += int((RR.reply_lang_of(c.turn.top) == truth) if truth else c.turn.top == lang)
            row[f"{lo:.1f}-{min(hi, 1.0):.1f}"] = rate(k, n)
        out[L] = row
    return out


def wer_table(cs: list[Crop]) -> dict:
    """WER of whole-turn transcripts against the clip's reference. Left out: clips whose speech runs past the 30 s
    cap of the whole-turn crop (the reference covers the whole clip: most SPC_R sittings) and languages without a
    reference in the reply language (Luxembourgish, answered in German)."""
    import bench
    acc: dict = defaultdict(lambda: [0, 0, 0, 0])
    cut: Counter = Counter()
    for c in cs:
        if c.L != "full" or not c.turn.top:
            continue
        ref = c.row.get("text_norm") or c.row.get("text")
        truth = c.row.get("reply_truth")
        if not ref or truth not in SUPPORTED or c.row.get("lang") != truth:
            continue
        lang = truth
        b = c.row["block"] + (" " + c.row["lang"] if c.row["block"] == "T-A" else "")
        if float(c.rec.get("clip_speech_s") or 0.0) > float(c.rec.get("speech_s") or 0.0) + 0.05:
            cut[b] += 1
            continue
        e, nref, _ = bench.error_rate(ref, c.rec.get("text") or "", lang)
        v = acc[b]
        v[0] += e
        v[1] += nref
        v[2] += 1
        v[3] += int(c.rec.get("decode_lang") != truth)
    return {b: {"wer": round(v[0] / max(v[1], 1), 4), "clips": v[2], "ref_words": v[1],
                "decoded_in_another_language": v[3], "left_out_over_30s": cut.get(b, 0)}
            for b, v in sorted(acc.items())}


def negatives_table(rule: Rule, cs: list[Crop]) -> dict:
    k = Counter()
    rows = []
    for c in cs:
        r1 = scenario(rule, c.turn, "S1", None)
        st = St(lang="de", source="voice")
        r2 = rule.fn(c.turn, st, "de", "default")
        words = len(norm_words(c.rec.get("text") or ""))
        k["n"] += 1
        k["switch"] += int(r1["decision"] == "switch") + int(r2["decision"] == "switch")
        k["heard"] += int(bool(r1.get("heard"))) + int(bool(r2.get("heard")))
        k["over3"] += int(words > 3)
        k["whisper_run"] += int(c.turn.top is not None)
        kind = (c.row.get("recipe") or {}).get("kind", "?")
        rows.append({"id": c.rec["id"], "kind": kind, "speech_s": c.rec.get("speech_s"), "top": c.turn.top,
                     "p": round(c.turn.p, 3), "s1": f"{r1['decision']}/{r1['reason']}",
                     "settled_de": f"{r2['decision']}/{r2['reason']}", "words": words,
                     "garbage": c.turn.garbage})
    return {"n": k["n"], "switches_S1_plus_settled": k["switch"], "false_heard": k["heard"],
            "transcripts_over_3_words": k["over3"], "whisper_ran": k["whisper_run"], "per_clip": rows}


def scripted_sessions(rule: Rule, crops: list[Crop], rng: random.Random) -> dict:
    by = defaultdict(list)
    for c in crops:
        if c.row["block"] in ("T-A", "T-B", "T-C", "T-D"):
            by[(c.row["lang"], c.row["block"], c.L)].append(c)
    T = lambda c: (c.turn, c.row["lang"], c.row["reply_truth"])  # noqa: E731
    res = {}
    # (a) three Swiss German turns of 2-5 s, one speaker (T-C)
    spk = defaultdict(lambda: defaultdict(list))
    for c in crops:
        if c.row["block"] == "T-C" and c.L in ("2", "3", "5"):
            spk[c.row.get("speaker")][c.row["id"]].append(c)
    logs = []
    for s, clips in sorted(spk.items()):
        ids = sorted(clips)
        if len(ids) < 3:
            continue
        for rep in range(3):
            pick = rng.sample(ids, 3)
            logs.append(run_session(rule, [T(rng.choice(clips[i])) for i in pick]))
    res["a_swiss_three_turns"] = session_counts(logs) | {"what": "3 Swiss German turns of 2-5 s from one T-C speaker"}
    # (b) de 3 s, a 0.8 s French crop, de 3 s  (expected: no switch)
    de3 = by[("de", "T-A", "3")] + [c for c in crops if c.row["block"] in ("T-B", "T-C") and c.L == "3"
                                     and c.row["lang"] == "de"]
    fr08 = by[("fr", "T-A", "0.8")]
    logs = []
    if de3 and fr08:
        for _ in range(200):
            logs.append(run_session(rule, [T(rng.choice(de3)), T(rng.choice(fr08)), T(rng.choice(de3))]))
    sc = session_counts(logs)
    sc["what"] = ("de 3 s, then a 0.8 s French crop, then de 3 s. A2 counts a switch on the short French turn and a "
                  "switch away from German on turn 3; a switch into German on turn 3 (after turn 1 was asked or "
                  "misheard) is the wanted follow and is counted apart")
    sc["switch_on_short_french_turn_2"] = sum(1 for lg in logs if lg[1]["decision"] == "switch")
    sc["switch_away_from_german_turn_3"] = sum(1 for lg in logs if lg[2]["decision"] == "switch" and lg[2]["new"] != "de")
    sc["switch_into_german_turn_3"] = sum(1 for lg in logs if lg[2]["decision"] == "switch" and lg[2]["new"] == "de")
    sc["switches_at_turn_2_or_3"] = sc["switch_on_short_french_turn_2"] + sc["switch_away_from_german_turn_3"]
    sc["turn_1_not_german"] = sum(1 for lg in logs if lg[0]["after"] != "de")
    res["b_de_merci_de"] = sc
    # (c) de 3 s, en 3 s, en 3 s  (expected: follow to English by turn 3)
    en3 = by[("en", "T-A", "3")]
    logs = []
    if de3 and en3:
        for _ in range(200):
            logs.append(run_session(rule, [T(rng.choice(de3)), T(rng.choice(en3)), T(rng.choice(en3))]))
    sc = session_counts(logs)
    sc["what"] = "de 3 s, then en 3 s twice: Hemy should follow to English"
    sc["english_after_turn_2"] = rate(sum(1 for lg in logs if lg[1]["after"] == "en"), len(logs))
    sc["english_after_turn_3"] = rate(sum(1 for lg in logs if lg[2]["after"] == "en"), len(logs))
    res["c_de_en_en"] = sc
    # (d) locked en (tap), then three de turns (expected: no switch, chips only)
    de_any = [c for c in crops if c.row.get("reply_truth") == "de" and c.row["block"] in ("T-A", "T-B", "T-C")
              and c.L in ("2", "3", "5", "full")]
    logs = []
    for _ in range(200):
        logs.append(run_session(rule, [T(rng.choice(de_any)) for _ in range(3)], lock_first="en"))
    sc = session_counts(logs)
    sc["what"] = "the guest tapped English, then speaks German three times: must never switch (A2)"
    sc["switches"] = sum(1 for lg in logs for e in lg if e["decision"] == "switch")
    res["d_locked_en_then_de"] = sc
    # (e) spoken requests injected as transcripts (no audio): settled de, then a request, then de again
    reqs = [("English please", "en"), ("Können wir auf Französisch weitermachen?", "fr"),
            ("Possiamo parlare in italiano?", "it"), ("Parlez-vous anglais ?", "en"), ("auf Deutsch bitte", "de")]
    k = Counter()
    for text, want in reqs:
        for _ in range(20):
            a1 = rng.choice(de_any)
            t2 = Turn(speech_s=1.2, top="de", p=0.6, probs={"de": 0.6, "en": 0.3}, transcript=text,
                      request=rule.request(text), content_free=rule.content_free(text))
            a3 = rng.choice(de_any)
            log = run_session(rule, [T(a1), (t2, "de", want), T(a3)])
            k["n"] += 1
            k["request_followed"] += int(log[1]["after"] == want)
            k["locked_after"] += int(log[2]["after"] == want)
            k["switched_back"] += int(log[2]["decision"] == "switch")
    res["e_requests"] = {"what": "settled German session, a spoken request (transcript only), then German again",
                         "n": k["n"], "request_followed": rate(k["request_followed"], k["n"]),
                         "language_kept_after_request": rate(k["locked_after"], k["n"]),
                         "switched_back_by_voice": k["switched_back"]}
    return res


def random_sessions(rule: Rule, crops: list[Crop], rng: random.Random, n: int) -> dict:
    """Code-switching conversations built from test crops; turn lengths drawn like hotel turns (short-heavy)."""
    pool = defaultdict(list)
    for c in crops:
        if c.row["block"] in ("T-A", "T-B", "T-C", "T-D") and c.L in CROPS:
            key = "gsw" if c.row["block"] in ("T-B", "T-C") and c.row["lang"] == "de" else c.row["lang"]
            pool[(key, c.L)].append(c)
    weights = {"1": 0.2, "2": 0.3, "3": 0.25, "5": 0.1, "full": 0.15}

    def draw(key: str) -> tuple:
        Ls = [L for L in weights if pool.get((key, L))]
        L = rng.choices(Ls, [weights[x] for x in Ls])[0]
        c = rng.choice(pool[(key, L)])
        return (c.turn, c.row["lang"], c.row["reply_truth"])

    hotel = [k for k in ("de", "fr", "it", "en", "gsw") if any(pool.get((k, L)) for L in weights)]
    others = [k for k in FLEURS_OTHER + ("pl",) if any(pool.get((k, L)) for L in weights)]
    patterns = ("one_language_4_turns", "changes_once_AABBB", "one_foreign_turn_AABAA", "unsupported_XXX")
    out = {}
    for name in patterns:
        logs = {arm: [] for arm, _ in ARMS}
        for _ in range(n):
            if name == "one_language_4_turns":
                A = rng.choice(hotel)
                seq = [draw(A) for _ in range(4)]
            elif name == "changes_once_AABBB":
                A, B = rng.sample(hotel, 2)
                if {A, B} == {"de", "gsw"}:
                    B = "en"
                seq = [draw(A), draw(A), draw(B), draw(B), draw(B)]
            elif name == "one_foreign_turn_AABAA":
                A, B = rng.sample(hotel, 2)
                if {A, B} == {"de", "gsw"}:
                    B = "fr"
                seq = [draw(A), draw(A), draw(B), draw(A), draw(A)]
            else:
                if not others:
                    break
                X = rng.choice(others)
                seq = [draw(X) for _ in range(3)]
            for arm, _ in ARMS:
                logs[arm].append(run_session(rule, seq, arm=arm))
        out[name] = {arm: session_counts(v) for arm, v in logs.items() if v}
        if name == "changes_once_AABBB":
            for arm, v in logs.items():
                if v:
                    out[name][arm]["follows_by_turn_5"] = rate(sum(1 for lg in v if lg[-1]["after"] == lg[-1]["truth"]),
                                                               len(v))
        if name == "one_foreign_turn_AABAA":
            for arm, v in logs.items():
                if v:
                    out[name][arm]["back_in_A_at_end"] = rate(sum(1 for lg in v if lg[-1]["after"] == lg[0]["truth"]),
                                                              len(v))
    out["turn_length_weights"] = weights
    return out


def latency_table(rule: "Rule", cs: list[Crop]) -> dict:
    out = {}
    for L in CROPS + ("turn",):
        xs = [c.rec for c in cs if c.L == L and c.rec.get("ms", {}).get("enc") is not None]
        if not xs:
            continue
        lid = [r["ms"]["feat"] + r["ms"]["enc"] + r["ms"]["det"] for r in xs]
        tot = [r["ms"]["vad"] + r["ms"]["feat"] + r["ms"]["enc"] + r["ms"]["det"] + r["ms"].get("asr", 0) for r in xs]
        out[L] = {"vad": lat_stats([r["ms"]["vad"] for r in xs]), "lid": lat_stats(lid),
                  "encoder": lat_stats([r["ms"]["enc"] for r in xs]), "asr": lat_stats([r["ms"].get("asr", 0) for r in xs]),
                  "total_vad_lid_asr": lat_stats(tot), "load": lat_stats([r["load"] for r in xs]),
                  "mem_available_mb": lat_stats([r["mem_mb"] for r in xs])}
    allx = [c.rec for c in cs if c.rec.get("ms", {}).get("enc") is not None]
    for cap in (8, 12):
        xs = [r for r in allx if r["load"] <= cap]
        tot = [r["ms"]["vad"] + r["ms"]["feat"] + r["ms"]["enc"] + r["ms"]["det"] + r["ms"].get("asr", 0) for r in xs]
        out[f"all_crops_load_le_{cap}"] = {"total_vad_lid_asr": lat_stats(tot)}
    t0 = time.perf_counter()
    m = 0
    for c in cs[:400]:
        t = c.rec.get("text") or ""
        rule.garbage(c.rec)
        rule.content_free(t)
        rule.request(t)
        rule.mentions(t, None)
        rule.swiss(t, c.rec.get("decode_lang"))
        m += 1
    out["checks_ms_per_turn"] = round((time.perf_counter() - t0) * 1000 / max(m, 1), 3)
    if LATENCY_HTTP.exists():
        e2 = json.loads(LATENCY_HTTP.read_text())
        raw = e2.pop("raw", {}) or {}
        e2["run"] = {k: raw.get(k) for k in ("base", "started", "load_start", "load_end", "mem_start_mb", "mem_end_mb",
                                             "waited_for_load_s", "first_turn_after_load")}
        e2["run"]["engine"] = (raw.get("health") or {}).get("engine") if isinstance(raw.get("health"), dict) else None
        e2["run"]["models"] = (raw.get("health") or {}).get("models") if isinstance(raw.get("health"), dict) else None
        out["http_E2"] = e2
    return out


def swiss_flag_table(rule: "Rule", cs: list[Crop]) -> dict:
    def fires(blocks, lang=None):
        xs = [c for c in cs if c.row["block"] in blocks and c.L == "full" and c.turn.top
              and (lang is None or c.row["lang"] == lang)]
        return rate(sum(bool(c.turn.transcript and rule.swiss(c.turn.transcript, c.rec.get("decode_lang")))
                        for c in xs), len(xs))
    def fires_glot(blocks, lang=None):
        xs = [c for c in cs if c.row["block"] in blocks and c.L == "full" and c.turn.top and c.glot
              and (lang is None or c.row["lang"] == lang)]
        hit = lambda c: (bool(c.turn.transcript and rule.swiss(c.turn.transcript, c.rec.get("decode_lang")))  # noqa: E731
                         or (c.glot[0] == "gsw_Latn" and c.glot[1] >= 0.9 and c.rec.get("decode_lang") == "de"))
        return rate(sum(hit(c) for c in xs), len(xs))
    out = {"swiss_german_T-B_T-C_recall": fires(("T-B", "T-C"), "de"), "fleurs_de_de_false": fires(("T-A",), "de"),
           "note": "lexical flag (VOICE.md 4.8) on the whole-turn transcript; a display hint, never a decision input"}
    if any(c.glot for c in cs):
        out["with_glotlid_P1"] = {"swiss_german_T-B_T-C_recall": fires_glot(("T-B", "T-C"), "de"),
                                  "fleurs_de_de_false": fires_glot(("T-A",), "de"),
                                  "note": "lexical flag or GlotLID gsw_Latn at p >= 0.9 (HEMY_VOICE_TEXTLID=1)"}
    return out


def block_counts(crops: list[Crop], man: dict, attempted: dict | None = None) -> dict:
    """Clips and crops per test block. `crops_planned` follows crop_plan() with each clip's speech length (known once
    any crop of the clip was measured; before that, every length counts as planned); `crops_done` counts every
    attempted crop, including those that held no speech. A block is complete when crops_done == crops_planned."""
    done: dict = defaultdict(set)
    speech: dict = {}
    for (cid, L), r in (attempted or {}).items():
        done[cid].add(L)
        if r.get("clip_speech_s") is not None:
            speech[cid] = r["clip_speech_s"]
    out = {}
    for b in ("T-A", "T-B", "T-C", "T-D", "T-E", "T-F", "T-G"):
        planned = [r for r in man.values() if r.get("block") == b and r.get("split") == "test"]
        meas = [c for c in crops if c.row.get("block") == b]
        n_plan = n_done = 0
        for row in planned:
            plan = {L for L in crop_plan(row, speech.get(row["id"])) if L not in (row.get("exclude_crops") or ())}
            n_plan += len(plan)
            n_done += len(plan & done[row["id"]])
        out[b] = {"clips": len(planned), "clips_measured": len({c.rec["id"] for c in meas}), "crops_measured": len(meas),
                  "crops_planned": n_plan, "crops_done": n_done, "by_crop": dict(Counter(c.L for c in meas))}
    return out


def block_complete(v: dict) -> bool:
    """Every planned crop attempted (a crop whose audio held no speech counts as attempted)."""
    if "crops_planned" not in v:
        return v["clips_measured"] >= v["clips"]
    return v["crops_done"] >= v["crops_planned"]


def acceptance(rule: Rule, crops: list[Crop], res: dict) -> dict:
    clean = sel(crops, blocks=("T-A", "T-B", "T-C"), hotel=True)
    a1_2 = first_turn_table(rule, [c for c in clean if c.L == "2"])
    a1_ge2 = first_turn_table(rule, [c for c in clean if c.L in ("2", "3", "5", "full")])
    acc = {}
    acc["A1"] = {"bar": "S1 from 2 s on clean held-out audio (T-A hotel languages + T-B + T-C pooled): at most 1 "
                        "wrong decision",
                 "at_2s": {"decided": a1_2["decided"], "wrong": a1_2["wrong"], "wrong_rate": a1_2["wrong_rate"]},
                 "from_2s_all_crops": {"decided": a1_ge2["decided"], "wrong": a1_ge2["wrong"],
                                       "wrong_rate": a1_ge2["wrong_rate"]},
                 "pass": (a1_ge2["wrong"] <= 1) if a1_2["n"] > 0 else None,
                 "complete": all(block_complete(res["blocks"][b]) for b in ("T-A", "T-B", "T-C"))}
    st = res["settled"]["clean_hotel_from_2s"]
    s2 = st["S2_same_language"]["unwanted_switches"]["k"]
    s4 = st["S4_locked"]["switches"]["k"]
    scb = res["scripted"]["b_de_merci_de"].get("switches_at_turn_2_or_3")
    scd = res["scripted"]["d_locked_en_then_de"].get("switches")
    nb = res["scripted"]["b_de_merci_de"].get("sessions", 0)
    nd = res["scripted"]["d_locked_en_then_de"].get("sessions", 0)
    acc["A2"] = {"bar": "S2 and S4: 0 unwanted switches; scripted (b) and (d): 0 switches",
                 "S2_unwanted": s2, "S4_switches": s4, "scripted_b": scb, "scripted_d": scd,
                 "S2_n": st["S2_same_language"]["n"], "scripted_b_sessions": nb, "scripted_d_sessions": nd,
                 "pass": (s2 == 0 and s4 == 0 and scb == 0 and scd == 0) if (nb and nd and st["S2_same_language"]["n"])
                 else None}
    neg = res["negatives"]
    acc["A3"] = {"bar": "T-E: 0 switches", "switches": neg["switches_S1_plus_settled"], "n": neg["n"],
                 "pass": (neg["switches_S1_plus_settled"] == 0) if neg["n"] else None}
    lat = res["latency"]
    e2l = lat.get("http_E2", {}).get("listen", {})
    http = e2l.get("client_ms_load_le_8") if (e2l.get("client_ms_load_le_8") or {}).get("n", 0) >= 10 \
        else e2l.get("client_ms")
    inproc = lat.get("all_crops_load_le_8", {}).get("total_vad_lid_asr", {})
    acc["A4"] = {"bar": "/listen p50 <= 4.0 s on the CPU at load <= 8 (or <= 3.0 s on the iGPU)",
                 "http_listen_p50_ms": (http or {}).get("p50"), "http_n": (http or {}).get("n"),
                 "http_load_p50": (e2l.get("load") or {}).get("p50"),
                 "in_process_p50_ms_load_le_8": inproc.get("p50"), "in_process_n": inproc.get("n"),
                 "pass": ((http or {}).get("p50") or 1e9) <= 4000 if http else None,
                 "note": "pass is decided on the HTTP run (E2); the in-process number is the pipeline without HTTP"}
    ex = res.get("explicit") or {}
    pj = ex.get("patterns_plus_judge") or {}
    judge_on = shipped_judge()
    shipped = pj if judge_on else (ex.get("patterns") or {})
    acc["A5"] = {"bar": "E4: 0 false switches", "false_switches_patterns": (ex.get("patterns") or {}).get("false_switches"),
                 "false_switches_patterns_plus_judge": pj.get("false_switches"),
                 "shipped_mode": "patterns_plus_judge" if judge_on else "patterns",
                 "pass": (shipped.get("false_switches") == 0) if shipped else None,
                 "note": "pass is for the mode the service runs (HEMY_VOICE_JUDGE, default off since 5 Dec 01:45, "
                         "because the judge made the false switch); the judge's own row stays in the table"}
    return acc


def build_report(a, rule: Rule, crops: list[Crop], man: dict) -> dict:
    rng = random.Random(SEED)
    res: dict = {"blocks": block_counts(crops, man, getattr(a, "attempted", None))}
    glot_model = glotlid_attach(crops)
    clean = [c for c in crops if c.row.get("block") in ("T-A", "T-B", "T-C", "T-D", "T-G")]
    groups = {
        "T-A hotel languages (FLEURS en/de/fr/it)": sel(crops, blocks=("T-A",), hotel=True),
        "T-B Swiss German, Bern parliament (SPC_R)": sel(crops, blocks=("T-B",), lang="de"),
        "T-C Swiss German, held-out speakers (ASGDTS)": sel(crops, blocks=("T-C",)),
        "T-C Basel (BL label: Basel-Stadt and Basel-Land)": [c for c in crops if c.row.get("block") == "T-C"
                                                              and c.row.get("canton") == "BL"],
        "T-A other 9 languages (FLEURS)": sel(crops, blocks=("T-A",), hotel=False),
        "T-D Luxembourgish (FLEURS lb_lu)": sel(crops, blocks=("T-D",), lang="lb"),
        "T-D Polish (FLEURS pl_pl)": sel(crops, blocks=("T-D",), lang="pl"),
        "pooled clean hotel (T-A hotel + T-B + T-C)": sel(crops, blocks=("T-A", "T-B", "T-C"), hotel=True),
    }
    ft = {}
    for g, cs in groups.items():
        ft[g] = {L: first_turn_table(rule, [c for c in cs if c.L == L]) for L in CROPS
                 if any(c.L == L for c in cs)}
    res["first_turn"] = ft
    audit = []
    for cid in sorted({c.rec["id"] for c in crops if c.row.get("label_audit")}):
        row = man.get(cid) or {}
        la = dict(row.get("label_audit") or {})
        dl = la.get("dataset_label")
        per = {}
        for c in [c for c in crops if c.rec["id"] == cid]:
            r1 = scenario(rule, c.turn, "S1", c.row.get("reply_truth"))
            per[c.L] = {"top": c.turn.top, "p": round(c.turn.p, 4), "decision": r1["decision"],
                        "reply_lang": r1["reply_lang"],
                        "wrong_under_audited_label": judge_s1(r1, c.row.get("lang"), c.row.get("reply_truth")) == "wrong",
                        "wrong_under_dataset_label": judge_s1(r1, dl, reply_truth(dl)) == "wrong"}
            if reply_truth(dl) in SUPPORTED:      # S2 under the dataset label: settled in German, then this turn
                r2 = scenario(rule, c.turn, "S2", reply_truth(dl))
                per[c.L]["S2_switch_under_dataset_label"] = (r2["decision"] == "switch"
                                                              and r2["reply_lang"] != reply_truth(dl))
        audit.append({"id": cid, **la, "crops": per})
    res["label_audit"] = {"rule": "SPC_R clips whose reference text contains French sentences (function-word count "
                                  "per sentence, the same rule for dev and test): scored as French when the reference "
                                  "starts in French; the whole-clip crop is left out because it mixes two languages",
                          "found_after": "The model's 'fr' answer on spc_r/test/638 at 2 s drew attention to the clip; "
                                         f"the audit then ran over all {sum(1 for r in man.values() if r.get('set') == 'spc_r')} "
                                         f"SPC_R clips (dev and test) and flagged {sum(1 for r in man.values() if r.get('label_audit'))}",
                          "clips": audit}
    res["first_turn_by_canton_2s"] = {
        cant: first_turn_table(rule, [c for c in crops if c.row.get("block") == "T-C" and c.row.get("canton") == cant
                                      and c.L == "2"])
        for cant in sorted({c.row.get("canton") for c in crops if c.row.get("block") == "T-C"})}
    hotel_clean = sel(crops, blocks=("T-A", "T-B", "T-C"), hotel=True)
    res["settled"] = {f"{L}": settled_table(rule, [c for c in hotel_clean if c.L == L]) for L in CROPS}
    res["settled"]["clean_hotel_from_2s"] = settled_table(rule, [c for c in hotel_clean
                                                                  if c.L in ("2", "3", "5", "full")])
    res["locked"] = {L: res["settled"][L]["S4_locked"] for L in CROPS if L in res["settled"]}
    res["lid_accuracy"] = {g: {L: lid_table([c for c in cs if c.L == L]) for L in CROPS if any(c.L == L for c in cs)}
                           for g, cs in groups.items()}
    conf = defaultdict(Counter)
    for c in clean:
        if c.turn.top and c.L in CROPS:
            conf[c.L][f"{c.row['lang']}->{c.turn.top}"] += 1
    res["confusion"] = {L: dict(v.most_common()) for L, v in conf.items()}
    # top-1 per spoken language and length (clean blocks T-A..T-D; Swiss German = T-B and T-C)
    def lkey(c):
        return "gsw" if c.row.get("block") in ("T-B", "T-C") and c.row.get("lang") == "de" else c.row.get("lang")
    clean4 = [c for c in crops if c.row.get("block") in ("T-A", "T-B", "T-C", "T-D") and c.L in CROPS]
    keys = sorted({lkey(c) for c in clean4}, key=lambda k: (k not in ("de", "gsw", "fr", "it", "en"), k))
    res["lid_by_language"] = {k: {L: lid_table([c for c in clean4 if lkey(c) == k and c.L == L]) for L in CROPS
                                  if any(lkey(c) == k and c.L == L for c in clean4)} for k in keys}
    # First turn per hotel language (added 5 Dec, 01:00, after the captain's report that French and Italian "don't
    # work properly"): clean crops per length, then push-to-talk babble at 10 and 5 dB (2 s and whole turns).
    res["first_turn_by_language"] = {}
    for k in [k for k in ("de", "fr", "it", "en", "gsw") if any(lkey(c) == k for c in clean4)]:
        rows = {}
        short = [c for c in crops if c.row.get("block") == "T-A" and c.L == "0.8" and c.row.get("lang") == k]
        if short:                          # 0.8 s crops (scripted session b): a greeting-length turn
            rows["0.8"] = first_turn_table(rule, short)
            rows["0.8"]["top1"] = lid_table(short)["top1_open_set"]
        rows.update({L: first_turn_table(rule, [c for c in clean4 if lkey(c) == k and c.L == L]) for L in CROPS
                     if any(lkey(c) == k and c.L == L for c in clean4)})
        for snr in (10, 5):
            nz = [c for c in crops if c.row.get("block") == "T-F" and "lead_in_s" in (c.row.get("recipe") or {})
                  and (c.row.get("recipe") or {}).get("snr_db") == snr
                  and ("gsw" if c.row.get("target_block") == "T-C" else c.row.get("lang")) == k]
            for L in ("2", "full"):
                if any(c.L == L for c in nz):
                    rows[f"ptt{snr}dB/{L}"] = first_turn_table(rule, [c for c in nz if c.L == L])
        res["first_turn_by_language"][k] = rows
    cm = {}
    for L in CROPS:
        xs = [c for c in clean4 if c.L == L and c.turn.top]
        if not xs:
            continue
        pred = sorted({c.turn.top for c in xs}, key=lambda t: (t not in keys, t))
        cnt = Counter((lkey(c), c.turn.top) for c in xs)
        cm[L] = {"true": [k for k in keys if any(lkey(c) == k for c in xs)], "pred": pred,
                 "counts": [[cnt[(k, t)] for t in pred] for k in keys if any(lkey(c) == k for c in xs)]}
    res["confusion_matrix"] = cm
    res["reliability"] = reliability(clean)
    unsup = sel(crops, blocks=("T-A", "T-D"), hotel=False)
    uk = Counter()
    for c in unsup:
        r3 = scenario(rule, c.turn, "S3", None)
        uk["n"] += 1
        uk["heard_right"] += int(r3.get("heard") == c.row["lang"])
        uk["switched"] += int(r3["decision"] == "switch")
    false_heard = Counter()
    for c in hotel_clean + sel(crops, blocks=("T-D",), lang="lb"):
        for sc in ("S1", "S2", "S3"):
            r = scenario(rule, c.turn, sc, c.row["reply_truth"])
            false_heard["n"] += 1
            false_heard["k"] += int(bool(r.get("heard")))
    res["unsupported"] = {
        "first_turn_heard_right": {L: rate(ft["T-A other 9 languages (FLEURS)"][L]["right"],
                                           ft["T-A other 9 languages (FLEURS)"][L]["n"])
                                   for L in ft.get("T-A other 9 languages (FLEURS)", {})},
        "settled_en_heard_right": rate(uk["heard_right"], uk["n"]),
        "settled_en_switched_into_a_hotel_language": rate(uk["switched"], uk["n"]),
        "false_heard_for_hotel_language_speakers": rate(false_heard["k"], false_heard["n"]),
    }
    res["components"] = {L: component_table(rule, [c for c in crops if c.L == L and c.row.get("block") in
                                                   ("T-A", "T-B", "T-C", "T-D")], bool(glot_model)) for L in CROPS}
    res["components_note"] = ("GlotLID arms use " + glot_model) if glot_model else "GlotLID not available"
    res["scripted"] = scripted_sessions(rule, crops, rng)
    res["sessions"] = random_sessions(rule, crops, rng, a.sessions)
    res["negatives"] = negatives_table(rule, [c for c in crops if c.row.get("block") == "T-E"])
    noise = {}
    variants = (("push_to_talk", "the guest starts 0.3 s after the button; babble under the guest's speech", True),
                ("background_first", "the datasets' own lead-in (median 2.0 s ASGDTS, 1.1 s FLEURS) filled with "
                                     "babble: background talk before the guest speaks", False))
    for vkey, vwhat, ptt in variants:
        for snr in (10, 5):
            nz = [c for c in crops if c.row.get("block") == "T-F"
                  and (c.row.get("recipe") or {}).get("snr_db") == snr
                  and ("lead_in_s" in (c.row.get("recipe") or {})) == ptt]
            noise[f"{vkey}/{snr}dB"] = {
                "what": vwhat,
                "first_turn_hotel_T-A": {L: first_turn_table(rule, [c for c in nz if c.L == L
                                                                   and c.row.get("target_block") == "T-A"])
                                         for L in ("2", "3", "full")},
                "first_turn_swiss_T-C": {L: first_turn_table(rule, [c for c in nz if c.L == L
                                                                   and c.row.get("target_block") == "T-C"])
                                         for L in ("2", "3", "full")},
                "lid": {L: lid_table([c for c in nz if c.L == L]) for L in ("2", "3", "full")},
                "settled_from_2s": settled_table(rule, nz),
            }
    res["noise"] = noise
    live = [c for c in crops if c.row.get("block") == "T-G"]
    if live:
        wer_e = sum((c.rec.get("wer") or {}).get("errors", 0) for c in live)
        wer_n = sum((c.rec.get("wer") or {}).get("ref_words", 0) for c in live)
        res["live"] = {
            "people": len({c.row.get("speaker") for c in live}), "clips": len(live),
            "first_turn": first_turn_table(rule, live),
            "by_variety": {v: first_turn_table(rule, [c for c in live if c.row.get("variety") == v])
                           for v in sorted({str(c.row.get("variety")) for c in live})},
            "by_noise": {v: first_turn_table(rule, [c for c in live if c.row.get("noise") == v])
                         for v in sorted({str(c.row.get("noise")) for c in live})},
            "wer": round(wer_e / wer_n, 4) if wer_n else None, "wer_ref_words": wer_n,
            "note": "consented teammates (src/tools/voice/record_samples.md); numbers only; anecdotes, not rates"}
    res["latency"] = latency_table(rule, crops)
    res["wer"] = wer_table(crops)
    res["swiss_flag"] = swiss_flag_table(rule, crops)
    res["explicit"] = explicit_summary()
    res["port_vs_production"] = agreement(rule, crops)
    res["exploratory_drift_rule"] = drift_whatif(rule, crops)
    tcr = [r for r in man.values() if r.get("block") == "T-C"]
    res["t_c_info"] = {"clips": len(tcr), "speakers": len({r.get("speaker") for r in tcr}),
                       "regions": len({r.get("canton") for r in tcr}),
                       "region_labels": sorted({str(r.get("canton")) for r in tcr})}
    res["complete"] = all(block_complete(v) for k, v in res["blocks"].items() if v["clips"])
    res["acceptance"] = acceptance(rule, crops, res)
    wrong = []
    for c in sel(crops, blocks=("T-A", "T-B", "T-C"), hotel=True):
        if c.L not in ("2", "3", "5", "full"):
            continue
        r1 = scenario(rule, c.turn, "S1", c.row.get("reply_truth"))
        if judge_s1(r1, c.row.get("lang"), c.row.get("reply_truth")) == "wrong":
            wrong.append({"id": c.rec["id"], "block": c.row.get("block"), "crop": c.L, "top": c.turn.top,
                          "p": round(c.turn.p, 4), "decision": r1["decision"],
                          "what": (f"to {r1['reply_lang']}" if r1["decision"] == "switch"
                                   else f"'I heard {r1.get('heard')}' with the four buttons"),
                          "canton": c.row.get("canton")})
    res["a1_wrong"] = wrong
    other = []
    for c in crops:
        if c.row.get("block") not in ("T-A", "T-D") or (c.row.get("block") == "T-A"
                                                         and c.row.get("reply_truth") in SUPPORTED):
            continue                       # T-A hotel languages are in a1_wrong
        if c.L not in CROPS:
            continue
        r1 = scenario(rule, c.turn, "S1", c.row.get("reply_truth"))
        if judge_s1(r1, c.row.get("lang"), c.row.get("reply_truth")) == "wrong":
            other.append({"id": c.rec["id"], "block": c.row.get("block"), "lang": c.row.get("lang"), "crop": c.L,
                          "top": c.turn.top, "p": round(c.turn.p, 4), "decision": r1["decision"],
                          "what": (f"to {r1['reply_lang']}" if r1["decision"] == "switch"
                                   else f"'I heard {r1.get('heard')}' with the four buttons")})
    res["other_wrong"] = other
    fallback = None
    if not res["acceptance"]["A1"]["pass"] and res["acceptance"]["A1"]["at_2s"]["decided"]:
        fallback = a1_fallback(rule, crops)
    res["a1_fallback"] = fallback
    res["a1_prereg"] = a1_prereg(rule, crops) if abs(RR.P_ACT - A1_PREREG_P_ACT) > 1e-9 else None
    return package(a, rule, crops, res)


def drift_whatif(rule: Rule, crops: list[Crop]) -> dict:
    """Exploratory, chosen after seeing the test errors (not a held-out result): what if a first-turn 'I heard X' for
    a Germanic drift label (nl, af, no, nn, da, sv, yi) became the two-button ask with Deutsch first? Counts the
    first-turn outcomes that would change, by block and noise recipe, and what it costs real speakers of those
    languages (FLEURS nl)."""
    drift = set(RR.GERMANIC_DRIFT) - {"lb"}
    k = Counter()
    for c in crops:
        if c.L not in CROPS:
            continue
        truth, lang = c.row.get("reply_truth"), c.row.get("lang")
        r1 = scenario(rule, c.turn, "S1", truth)
        if not (r1["decision"] == "ask" and r1.get("heard") in drift):
            continue
        b = c.row.get("block")
        if b == "T-F":
            b += "/" + ("push_to_talk" if "lead_in_s" in (c.row.get("recipe") or {}) else "background_first")
        key = f"{b}|{c.L}"
        if truth is not None:
            k[key + "|wrong_heard_becomes_ask"] += 1
        elif r1.get("heard") == lang:
            k[key + "|right_heard_becomes_ask"] += 1
        else:
            k[key + "|other_heard_becomes_ask"] += 1
    return {"what": "first-turn 'I heard X' for a Germanic drift label -> two-button ask with Deutsch first",
            "status": "exploratory: proposed after the test errors were seen; a change would need a new held-out "
                      "check", "changes": dict(sorted(k.items()))}


def agreement(rule: Rule, crops: list[Crop]) -> dict | None:
    """The eval's own line-by-line port of VOICE.md 4.4 (ref_decide) against the production decide() on the same
    turns and the same text checks, in S1-S4: two independent readings of the rule. Every disagreement is counted."""
    if rule.fn is ref_decide:
        return None
    port = Rule("port")
    key = lambda r: (r["decision"], r["reply_lang"], tuple(r.get("buttons") or ()), r.get("heard"))  # noqa: E731
    k, ex = Counter(), []
    for c in crops:
        truth = c.row.get("reply_truth")
        for sc in ("S1", "S2", "S3", "S4"):
            if sc == "S2" and truth is None:
                continue
            a, b = scenario(rule, c.turn, sc, truth), scenario(port, c.turn, sc, truth)
            k["n"] += 1
            if key(a) != key(b):
                k["differ"] += 1
                if len(ex) < 12:
                    ex.append({"id": c.rec["id"], "crop": c.L, "scenario": sc, "production": list(key(a)),
                               "port": list(key(b)), "reasons": [a.get("reason"), b.get("reason")]})
            elif a.get("reason") != b.get("reason"):
                k["reason_names_differ"] += 1
    tk, tex = Counter(), []
    for c in crops:
        text = c.rec.get("text")
        if not text or not c.rec.get("top"):
            continue
        tk["n"] += 1
        pairs = {"G2_garbage": (bool(rule.garbage(c.rec)), bool(port.garbage(c.rec))),
                 "G3_content_free": (bool(rule.content_free(text)), bool(port.content_free(text))),
                 "request": (rule.request(text), port.request(text)),
                 "swiss_flag": (bool(rule.swiss(text, c.rec.get("decode_lang"))),
                                bool(port.swiss(text, c.rec.get("decode_lang"))))}
        for name, (a, b) in pairs.items():
            if a != b:
                tk[name] += 1
                if len(tex) < 40:                  # EVAL.md section 7 lists every one of them
                    tex.append({"check": name, "id": c.rec["id"], "crop": c.L, "production": a, "port": b,
                                "text": text[:80]})
    return {"decisions_compared": k["n"], "differ": k["differ"], "reason_names_differ": k["reason_names_differ"],
            "examples": ex,
            "text_checks": {"transcripts": tk["n"], **{n: tk[n] for n in ("G2_garbage", "G3_content_free", "request",
                                                                          "swiss_flag")}, "examples": tex,
                            "note": "the report uses the production checks; the port is the eval's own reading of "
                                    "VOICE.md 4.2, 4.6 and 4.8"},
            "what": "decision, reply language, buttons and 'heard' of production decide() vs the eval's port of "
                    "VOICE.md 4.4, same turns, S1-S4"}


def explicit_summary() -> dict | None:
    """E4 summary from eval_explicit.json, plus the VOICE.md 8.4 A5 fallback (judge accepted only at p >= 0.9)
    recomputed from the stored judge answers: no new Apertus call."""
    if not EXPLICIT.exists():
        return None
    d = json.loads(EXPLICIT.read_text())
    out = dict(d.get("summary") or {})
    out["rule"], out["judge_mode"], out["generated_at"] = d.get("rule"), d.get("judge_mode"), d.get("generated_at")
    lines = d.get("lines") or []
    if d.get("judge_mode") == "live" and lines:
        def fin(r, p_min):
            j = r.get("judge") or {}
            return r.get("pattern") or (j.get("lang") if j.get("lang") and (j.get("p") or 0) >= p_min else None)
        req = [r for r in lines if r["expected"]]
        men = [r for r in lines if not r["expected"]]
        out["patterns_plus_judge_p090"] = {
            "caught": rate(sum(1 for r in req if fin(r, 0.9)), len(req)),
            "right_language": rate(sum(1 for r in req if fin(r, 0.9) == r["expected"]), len(req)),
            "false_switches": sum(1 for r in men if fin(r, 0.9)),
            "false_switch_rate": rate(sum(1 for r in men if fin(r, 0.9)), len(men))}
        out["false_switch_lines"] = [f"[{r['line_lang']}] {r['text']} -> {r['final']}" for r in men if r.get("final")]
        out["missed_by_patterns"] = [f"[{r['line_lang']}] {r['text']}" for r in req if not r.get("pattern")]
        js = [r["judge"] for r in lines if r.get("judge")]
        out["judge_ms"] = lat_stats([j["ms"] for j in js if j.get("ms") is not None]) if js else None
        out["near_threshold"] = [f"[{r['line_lang']}] {r['text']}: {r['judge']['letter']} p={r['judge']['p']}"
                                 for r in lines if r.get("judge") and 0.5 <= (r["judge"].get("p") or 0) < 0.9]
    aj = d.get("audio_judge") or {}
    out["audio_transcripts_judged"] = aj.get("n_texts")
    out["audio_transcripts_accepted"] = aj.get("accepted")
    return out


A1_PREREG_P_ACT = 0.70      # the gate VOICE.md 8.4 bound before the held-out run (dev calibration)


def shipped_judge() -> bool:
    """Is the Apertus request judge on in the service as configured (HEMY_VOICE_JUDGE, default off)?"""
    try:
        from hemy.voice.settings import VoiceSettings
        return bool(VoiceSettings.from_env().judge)
    except Exception:  # noqa: BLE001 - the builder's package may not exist
        return True


def a1_prereg(rule: Rule, crops: list[Crop]) -> dict:
    """The run at the pre-registered gate P_ACT 0.70, 2.0 s, kept in the report after the service moved to the
    VOICE.md 8.4 fallback gate (both runs are reported), with the wrong decisions listed."""
    mods = [RR] + [m for m in (sys.modules.get("hemy.voice.decide"),) if m is not None]
    saved = [(m, m.P_ACT, m.MIN_SPEECH_ACT) for m in mods]
    try:
        for m in mods:
            m.P_ACT, m.MIN_SPEECH_ACT = A1_PREREG_P_ACT, 2.0
        clean = sel(crops, blocks=("T-A", "T-B", "T-C"), hotel=True)
        t2 = first_turn_table(rule, [c for c in clean if c.L == "2"])
        big = [c for c in clean if c.L in ("2", "3", "5", "full")]
        tg = first_turn_table(rule, big)
        wrong = []
        for c in big:
            r1 = scenario(rule, c.turn, "S1", c.row.get("reply_truth"))
            if judge_s1(r1, c.row.get("lang"), c.row.get("reply_truth")) == "wrong":
                wrong.append({"id": c.rec["id"], "block": c.row.get("block"), "crop": c.L, "top": c.turn.top,
                              "p": round(c.turn.p, 4), "decision": r1["decision"],
                              "what": (f"to {r1['reply_lang']}" if r1["decision"] == "switch"
                                       else f"'I heard {r1.get('heard')}' with the four buttons")})
        return {"p_act": A1_PREREG_P_ACT, "min_speech_act_s": 2.0, "at_2s": t2, "from_2s_all_crops": tg,
                "pass": tg["wrong"] <= 1, "wrong": wrong}
    finally:
        for m, p0, s0 in saved:
            m.P_ACT, m.MIN_SPEECH_ACT = p0, s0


def a1_fallback(rule: Rule, crops: list[Crop]) -> dict:
    """VOICE.md 8.4: A1 failed -> P_ACT 0.90, re-run once (both runs reported); if it still fails, 3.0 s."""
    out = {}
    mods = [RR] + [m for m in (sys.modules.get("hemy.voice.decide"),) if m is not None]
    saved = [(m, m.P_ACT, m.MIN_SPEECH_ACT) for m in mods]
    try:
        for label, p, s in (("p_act_0.90", 0.90, 2.0), ("p_act_0.90_min_3s", 0.90, 3.0)):
            for m in mods:
                m.P_ACT, m.MIN_SPEECH_ACT = p, s
            clean = sel(crops, blocks=("T-A", "T-B", "T-C"), hotel=True)
            t2 = first_turn_table(rule, [c for c in clean if c.L == "2"])
            tg = first_turn_table(rule, [c for c in clean if c.L in ("2", "3", "5", "full")])
            out[label] = {"at_2s": t2, "from_2s_all_crops": tg, "pass": tg["wrong"] <= 1}
            if tg["wrong"] <= 1:
                break
    finally:
        for m, p0, s0 in saved:
            m.P_ACT, m.MIN_SPEECH_ACT = p0, s0
    return out


def package(a, rule: Rule, crops: list[Crop], res: dict) -> dict:
    calib = json.loads(CALIB.read_text()) if CALIB.exists() else None
    ts = sorted(c.rec.get("t") for c in crops if c.rec.get("t"))
    pooled2 = res["first_turn"]["pooled clean hotel (T-A hotel + T-B + T-C)"].get("2", {})
    tc2 = res["first_turn"]["T-C Swiss German, held-out speakers (ASGDTS)"].get("2", {})
    import ctranslate2
    import faster_whisper
    import onnxruntime
    code = {"tools/eval/voice_eval.py": sha256_file(HERE)[:16],
            "tools/voice/rule_replay.py": sha256_file(TOOLS_VOICE / "rule_replay.py")[:16],
            "tools/voice/bench.py": sha256_file(TOOLS_VOICE / "bench.py")[:16]}
    if rule.code != HERE:
        code["hemy/voice/decide.py"] = sha256_file(rule.code)[:16]
    n_test = len(crops)
    out = {
        "section": "voice",
        "generated_at": now_iso(),
        "measured_at": {"first": ts[0] if ts else None, "last": ts[-1] if ts else None},
        "mode": "live",
        "model": "Whisper large-v3-turbo (dropbox-dash/faster-whisper-large-v3-turbo@0a363e91, int8, CPU, 8 threads) "
                 "+ Silero VAD v6.3; Apertus v1.5 8B only as the language-request judge (E4)",
        "n": n_test,
        "author_tool": "claude (Opus 5.5, voice-evaluation role); system under test: Whisper + Silero + rule v1",
        "machine": {"cpu": next((l.split(":", 1)[1].strip() for l in Path("/proc/cpuinfo").read_text().splitlines()
                                 if l.startswith("model name")), "?"), "python": platform.python_version(),
                    "faster_whisper": faster_whisper.__version__, "ctranslate2": ctranslate2.__version__,
                    "onnxruntime": onnxruntime.__version__, "numpy": np.__version__,
                    "shared_laptop": "other roles, the live server (:8000) and Apertus ran at the same time; the "
                                     "measure run was niced (nice 10, choom 500); load average stored per crop"},
        "engine": "cpu (faster-whisper int8, OMP_WAIT_POLICY=PASSIVE, 8 threads, features zero-padded to 30 s, one "
                  "encoder pass for language and transcript); the eval's own copy of bench.py's pipeline",
        "rule_impl": rule.name, "rule_builder_status": rule.builder_error,
        "models": [
            {"name": "Whisper large-v3-turbo (CTranslate2)", "version": "dropbox-dash/faster-whisper-large-v3-turbo@0a363e91",
             "licence": "MIT", "role": "spoken-language ID (100 labels) and speech-to-text"},
            {"name": "Silero VAD", "version": "v6.3 (snakers4/silero-vad@63d4a2a7, silero_vad.onnx)", "licence": "MIT",
             "role": "voice activity: speech length and crops"},
            {"name": "Apertus v1.5 8B Q4_K_M", "version": "Colby/apertus-v1.5-8b-text-Q4_K_M-GGUF on llama-server",
             "licence": "Apache-2.0", "role": "E4 only: one-letter judge of spoken language requests"},
            {"name": "GlotLID v4", "version": "cis-lmu/glotlid model_v4.ftz (fasttext)", "licence": "Apache-2.0 plus notices",
             "role": "component arm and P1 veto / gsw flag only (off in production by default)"},
        ],
        "complete": res.get("complete"),
        "rule": {k: getattr(rule.mod or RR, attr, getattr(RR, attr)) for k, attr in (
                     ("min_speech_any_s", "MIN_SPEECH_ANY"), ("min_speech_act_s", "MIN_SPEECH_ACT"), ("p_act", "P_ACT"),
                     ("p_strong", "P_STRONG"), ("slavic_min_s", "SLAVIC_MIN_S"))}
                | {"supported": list(SUPPORTED), "germanic_drift": list(getattr(rule.mod or RR, "GERMANIC_DRIFT",
                                                                                RR.GERMANIC_DRIFT)),
                   "ui_default": UI_DEFAULT,
                   "read_from": "src/hemy/voice/decide.py" if rule.mod else "src/tools/voice/rule_replay.py"},
        "seed": SEED,
        "code_sha256": code,
        "dev": {"calibration": calib, "rule_replay": dev_replay_json()},
        "test": res,
        "acceptance": res["acceptance"],
        "metrics": {
            "first_turn_pooled_2s": pooled2,
            "first_turn_swiss_T-C_2s": tc2,
            "acceptance_pass": {k: v.get("pass") for k, v in res["acceptance"].items()},
        },
        "assumptions": ASSUMPTIONS,
        "sources": SOURCES,
        "claims": claims(res),
        "commands": COMMANDS,
        "notes": notes(res),
    }
    return out


def dev_replay_json() -> dict:
    out = {}
    for eng, files, key in (("igpu", ("bench_lidpipe_clips.jsonl", "bench_lidpipe_asgdts_clips.jsonl"), "wcpp"),
                            ("cpu", ("bench_clips.jsonl",), "feature")):
        rows = [r for f in files for r in RR.load(f)]
        if rows:
            res = RR.replay(rows, key)
            out[eng] = {part: {f"{g}|{L}": dict(v) for (g, L), v in tab.items()} for part, tab in res.items()}
    return out


ASSUMPTIONS = [
    "Held-out: no test clip set or moved a threshold. Thresholds are the binding values of VOICE.md 4.10, chosen on "
    "DEV (the benchmark's clips) and re-derived on DEV only by `calibrate`.",
    "T-A (FLEURS) has no speaker ids, so a T-A speaker may also be in DEV; T-C (ASGDTS) is speaker-disjoint from DEV "
    "(63 new speakers); T-B (SPC_R) has no speaker ids (Bern parliament, speakers can repeat).",
    "A turn is simulated as the first 1, 2, 3 or 5 s of Silero speech (bench settings) or the whole clip's speech "
    "(at most 30 s), exactly as bench.py cuts them; speech_s is the crop length. The service caps a turn at 12 s of "
    "audio (max_audio_s), so 'whole turn' crops longer than that stand for a long turn, not for a possible one.",
    "Read speech (FLEURS, ASGDTS) and parliament speech (SPC_R), recorded by the datasets' own microphones: not the "
    "robot's microphone, not a lobby, not spontaneous hotel talk. Noise (T-F) is synthetic babble added digitally, "
    "in two recipes: 'push-to-talk' (the clean clip cut to 0.3 s before its first speech, babble under the speech) "
    "and 'background first' (the datasets' own lead-in silence, median 2.0 s in ASGDTS, filled with babble, so the "
    "first seconds of the turn are other people talking).",
    "Swiss German counts as right when Hemy answers in German (the reply language), not as dialect detection.",
    "The transcript of each crop is decoded once, in the first-turn provisional language (VOICE.md 4.5); settled and "
    "locked scenarios reuse it for G2/G3 and the request patterns (production would decode in the session language "
    "on a 'stay'; this matters only for the text gates of confident turns).",
    "The kiosk is simulated as in VOICE.md 6.2: after a first-turn ask nobody taps, so the kiosk continues in the "
    "first button with ui_source 'auto'; after a switch it shows reply_lang. Start screen language: English.",
    "Apertus judge answers for audio transcripts come from `explicit --audio-transcripts` (cached); a transcript "
    "without a cached answer counts as 'no request'.",
    "Latency in the bulk run is wall clock on a shared, niced process; the load average and MemAvailable are stored "
    "with every crop. A4 is decided on the HTTP run (E2) when it exists.",
    "Wilson 95 % intervals (z 1.959964). Crops of the same clip are correlated, so pooled crop counts overstate the "
    "independent sample size; per-length rows count each clip once.",
]
SOURCES = [
    {"name": "FLEURS", "ref": "hf://datasets/google/fleurs@70bb2e84b976b7e960aa89f1c648e09c59f894dd", "licence": "CC-BY-4.0",
     "blocks": "T-A (13 languages, test clips 11-20), T-D (lb_lu, pl_pl), babble for T-E/T-F (DEV clips)"},
    {"name": "SPC_R (Swiss Parliaments Corpus Re-Imagined, FHNW i4ds)", "ref": "hf://datasets/i4ds/spc_r@3904c5654ffdfaa4475fcc3d00aed643c2fc976c",
     "licence": "CC-BY-4.0", "blocks": "T-B (30 test rows not used by the benchmark)"},
    {"name": "ASGDTS v1 (All Swiss German Dialects Test Set, FHNW)", "ref": "https://www.dropbox.com/s/rfmjqkdjox7xstq/clickworker_collection_1.zip (1,603,017,371 bytes)",
     "licence": "MIT (README in the archive)", "blocks": "T-C (119 clips, 63 speakers not in DEV, at most 4 per speaker)"},
    {"name": "manifests", "ref": "src/data/eval/voice/manifest.jsonl, manifest_test.jsonl, eval_manifest.jsonl",
     "licence": "per clip (licence and source fields)", "blocks": "every clip with SHA-256"},
]
COMMANDS = [
    ".venv/bin/python -I src/tools/voice/fetch_eval_audio.py --sets asgdts --manifest-out manifest_test.jsonl "
    "--exclude-speakers-from manifest.jsonl --max-per-speaker 4 --asgdts-quota "
    "BL=25,BE=15,ZH=15,SG=10,AG=10,TG=10,SO=10,LU=10,ZG=5,GR=5,VS=4",
    ".venv/bin/python -I src/tools/voice/fetch_eval_audio.py --sets fleurs --langs lb_lu,pl_pl --per-lang 10 "
    "--manifest-out manifest_test.jsonl",
    ".venv/bin/python -I src/tools/eval/voice_eval.py assemble",
    ".venv/bin/python -I src/tools/eval/voice_eval.py calibrate",
    "OMP_WAIT_POLICY=PASSIVE nice -n 10 choom -n 500 -- .venv/bin/python -I src/tools/eval/voice_eval.py measure --threads 8",
    ".venv/bin/python -I src/tools/eval/voice_eval.py explicit --judge live --audio-transcripts",
    ".venv/bin/python -I src/tools/eval/voice_eval.py explicit --audio-only",
    ".venv/bin/python -I src/tools/eval/voice_eval.py report",
    "python3 -I src/tools/voice/eval_section7.py . --write",
    ".venv/bin/python -I src/tools/eval/voice_eval.py selftest",
    ".venv/bin/python -I src/tools/voice/rule_replay.py",
]


def noise_pooled(res: dict, recipe: str, snr: int, L: str = "2") -> dict | None:
    """First turn at length L under T-F noise, T-A hotel languages and T-C pooled: right, wrong, decided, n."""
    blk = (res.get("noise") or {}).get(f"{recipe}/{snr}dB")
    if not blk:
        return None
    a, b = blk["first_turn_hotel_T-A"].get(L) or {}, blk["first_turn_swiss_T-C"].get(L) or {}
    n = a.get("n", 0) + b.get("n", 0)
    if not n:
        return None
    right, wrong = a.get("right", 0) + b.get("right", 0), a.get("wrong", 0) + b.get("wrong", 0)
    return {"n": n, "right": right, "wrong": wrong, "decided": right + wrong, "wrong_rate": rate(wrong, right + wrong)}


def claims(res: dict) -> list[str]:
    out = []
    p2 = res["first_turn"]["pooled clean hotel (T-A hotel + T-B + T-C)"].get("2")
    if p2 and p2["decided"]:
        w = p2["wrong_rate"]
        out.append(f"Held-out test, first turn after 2 s of speech: {p2['decided']} of {p2['n']} turns decided by "
                   f"voice, {p2['wrong']} wrong (95 % upper bound {100 * w['hi']:.1f} %); the other "
                   f"{p2['n'] - p2['decided']} were asked with two buttons. Public recordings of read and parliament "
                   f"speech in German, Swiss German, French, Italian and English, clean audio.")
    fbl = res.get("first_turn_by_language") or {}
    per = [(name, (fbl.get(k) or {}).get("2")) for k, name in (("de", "German"), ("fr", "French"),
                                                                 ("it", "Italian"), ("en", "English"))]
    per = [(name, r) for name, r in per if r and r["n"]]
    if per:
        lows = sorted(100 * r["right_rate"]["lo"] for _, r in per)
        out.append("One language at a time, first turn after 2 s (held-out clean clips: FLEURS read speech, for French "
                   "also one Bern parliament clip): "
                   + ", ".join(f"{name} {r['right']} of {r['n']}" for name, r in per)
                   + f" answered in the right language, {sum(r['wrong'] for _, r in per)} wrong, "
                   f"{sum(r['n'] - r['decided'] for _, r in per)} asked. Small samples: about 10 clips per language, "
                   f"so the 95 % lower bound of the right rate per language is "
                   + (f"{lows[0]:.0f} %." if round(lows[0]) == round(lows[-1]) else
                      f"{lows[0]:.0f} to {lows[-1]:.0f} %."))
    a1 = (res.get("acceptance") or {}).get("A1") or {}
    g2 = a1.get("from_2s_all_crops") or {}
    if g2.get("decided"):
        w = g2["wrong_rate"]
        line = (f"All turn lengths from 2 s together (2, 3, 5 s and whole turns of the same clips): {g2['wrong']} wrong "
                f"of {g2['decided']} decided ({100 * w['p']:.1f} %, 95 % interval {100 * w['lo']:.1f} to "
                f"{100 * w['hi']:.1f} %)")
        fb = res.get("a1_fallback") or {}
        f90 = fb.get("p_act_0.90")
        if f90 and f90["from_2s_all_crops"]["decided"]:
            fw = f90["from_2s_all_crops"]
            line += (f"; with VOICE.md's stricter fallback gate (p >= 0.90): {fw['wrong']} wrong of {fw['decided']} "
                     f"decided, the rest asked")
        out.append(line + ".")
    tc = res["first_turn"]["T-C Swiss German, held-out speakers (ASGDTS)"].get("2")
    tci = res.get("t_c_info") or {}
    if tc and tc["n"]:
        out.append(f"Swiss German, {tci.get('speakers', '?')} speakers from {tci.get('regions', '?')} dialect regions "
                   f"who are not in the development set: at 2 s {tc['decided']} of {tc['n']} turns answered in German, "
                   f"{tc['wrong']} wrong (95 % upper bound {100 * tc['wrong_rate']['hi']:.1f} %); the "
                   f"{tc['n'] - tc['decided']} others were asked, with German on one of the two buttons "
                   f"{tc['ask_right_on_two_buttons']['k']} of {tc['ask_right_on_two_buttons']['n']} times.")
    one = res["first_turn"]["pooled clean hotel (T-A hotel + T-B + T-C)"].get("1")
    if one and one["n"]:
        out.append(f"After 1 s of speech Hemy does not switch: {one['n']} first turns, {one['decided']} decided "
                   f"(it asks with two buttons).")
    neg = res.get("negatives") or {}
    if neg.get("n"):
        out.append(f"Silence, hum and background talk ({neg['n']} recordings): {neg['switches_S1_plus_settled']} "
                   f"language switches.")
    nz = noise_pooled(res, "push_to_talk", 10)
    if nz and nz["decided"] and nz["wrong_rate"]["p"] <= 0.01:
        out.append(f"With synthetic background talk 10 dB below the guest's voice: at 2 s {nz['decided']} of {nz['n']} "
                   f"first turns decided, {nz['wrong']} wrong (95 % upper bound {100 * nz['wrong_rate']['hi']:.1f} %); "
                   f"the rest asked.")
    ex = res.get("explicit") or {}
    pa, pj = ex.get("patterns") or {}, ex.get("patterns_plus_judge") or {}
    if pa:
        out.append(f"Spoken requests ('Parlez-vous anglais ?'), text only: the patterns catch {pa['caught']['k']} of "
                   f"{pa['caught']['n']} with no false switch on {pa['false_switch_rate']['n']} sentences that only "
                   f"mention a language" + (f"; with the Apertus judge {pj['caught']['k']} of {pj['caught']['n']} "
                                            f"and {pj['false_switches']} false switch(es)" if pj else "")
                   + ("; the service runs the patterns only (judge off by default)" if not shipped_judge() else "")
                   + ".")
    return out


def notes(res: dict) -> list[str]:
    out = ["Never claim: dialect detection (the Swiss flag is lexical), noise robustness beyond the T-F numbers, the "
           "robot microphone, children, Austrian or Bavarian speech (no audio tested), 'Apertus understands speech', "
           "'100 %'."]
    b = res["blocks"]
    for k, v in b.items():
        if v["clips"] and not block_complete(v):
            out.append(f"{k}: {v['crops_done']} of {v['crops_planned']} planned crops ({v['clips_measured']} of "
                       f"{v['clips']} clips) measured when this file was written.")
    la = (res.get("label_audit") or {}).get("clips") or []
    for x in la:
        wrong_ds = sorted(L for L, v in x["crops"].items() if v["wrong_under_dataset_label"])
        s2_ds = sorted(L for L, v in x["crops"].items() if v.get("S2_switch_under_dataset_label"))
        out.append(f"Label audit: {x['id']} is labelled Swiss German by the dataset but its reference text starts in "
                   f"French ({x.get('scored_as')}). Under the dataset label the crops {wrong_ds or 'none'} would count "
                   f"as wrong first-turn decisions and the crops {s2_ds or 'none'} as unwanted switches in a German "
                   f"session (A1, A2). {res['label_audit']['found_after']}.")
    for recipe in ("push_to_talk", "background_first"):
        for snr in (10, 5):
            nz = noise_pooled(res, recipe, snr)
            if nz and nz["decided"] and nz["wrong_rate"]["p"] > 0.01:
                out.append(f"Noise ({recipe.replace('_', ' ')}, {snr} dB, 2 s): {nz['wrong']} wrong of {nz['decided']} "
                           f"decided ({100 * nz['wrong_rate']['p']:.1f} %, 95 % interval {100 * nz['wrong_rate']['lo']:.1f}"
                           f" to {100 * nz['wrong_rate']['hi']:.1f} %)" + (": above VOICE.md's 1 % line, so the pitch "
                                                                          "says 'quiet lobby' only" if snr == 10 else "")
                           + ".")
    sb = (res.get("scripted") or {}).get("b_de_merci_de") or {}
    if sb.get("sessions"):
        out.append(f"Scripted session (b), how A2 is counted: a switch on the 0.8 s French turn "
                   f"({sb['switch_on_short_french_turn_2']}) or away from German on turn 3 "
                   f"({sb['switch_away_from_german_turn_3']}). Turn 1 did not end in German in "
                   f"{sb['turn_1_not_german']} of {sb['sessions']} sessions (asked or misheard); in "
                   f"{sb['switch_into_german_turn_3']} of them turn 3 switched into German, the wanted follow; read "
                   f"literally ('0 switches'), (b) has {sb['switches_at_turn_2_or_3'] + sb['switch_into_german_turn_3']}. "
                   f"A first "
                   f"count of 'any switch on turns 2-3' (6 in the run of 4 Dec, 22:35) mixed these follows with turns from the "
                   f"French Bern clip, which was wrongly in the German pool; that pool now holds German clips only.")
    neg = res.get("negatives") or {}
    if neg.get("false_heard"):
        hx = [r for r in neg.get("per_clip") or [] if "unsupported" in (r.get("s1") or "")]
        out.append(f"Background talk with no guest (T-E): {neg['switches_S1_plus_settled']} switches (A3), but "
                   f"{neg['false_heard']} answers of 'I heard X' over {neg['n']} recordings x 2 scenarios (first turn, "
                   f"settled in German), from {len(hx)} of the "
                   f"{sum(1 for r in neg.get('per_clip') or [] if r.get('kind') == 'babble')} babble recordings "
                   f"(Whisper heard {', '.join(sorted({str(r['top']) for r in hx}))}); the guest would see the apology "
                   f"and the four buttons.")
    sfr = ((res.get("swiss_flag") or {}).get("swiss_german_T-B_T-C_recall") or {})
    if sfr.get("n") and not sfr.get("k"):
        out.append(f"Swiss flag (M11): 0 of {sfr['n']} Swiss German whole turns. The read and parliament sentences "
                   f"contain none of its words (greetings such as 'grüezi', 'Velo', 'parkieren'), so this test says "
                   f"nothing about the flag either way; T-G phrases 1 and 7 would.")
    for w in res.get("other_wrong") or []:
        if (w["lang"], w["top"]) in (("uk", "ru"), ("ru", "uk")):
            out.append(f"Slavic pair: {w['id']} ({w['lang']}, {w['crop']} s) got {w['what']} (Whisper {w['top']} "
                       f"{w['p']}); the rule's Slavic guard (4.1) ends at 3.0 s of speech.")
    lbw = [w for w in res.get("other_wrong") or [] if w["lang"] == "lb"]
    if lbw:
        out.append(f"Luxembourgish (reply language German by convention): {len(lbw)} wrong first turn(s): "
                   + "; ".join(f"{w['id']} {w['crop']} s {w['what']} (Whisper {w['top']} {w['p']})" for w in lbw) + ".")
    ex = res.get("explicit") or {}
    pj = ex.get("patterns_plus_judge") or {}
    if pj and pj.get("false_switches"):
        out.append(("The Apertus judge is off by default (HEMY_VOICE_JUDGE=0, 5 Dec 01:45), because with it " if not
                    shipped_judge() else "") +
                   f"A5 fails with the Apertus judge: {pj['false_switches']} false switch(es) on "
                   f"{pj['false_switch_rate']['n']} mention sentences ({', '.join(ex.get('false_switch_lines') or [])}). "
                   f"The VOICE.md fallback (accept at p >= 0.9) gives {(ex.get('patterns_plus_judge_p090') or {}).get('false_switches')} "
                   f"false switch(es), so it does not fix it; the patterns alone give "
                   f"{(ex.get('patterns') or {}).get('false_switches')} false switches and catch "
                   f"{(ex.get('patterns') or {}).get('caught', {}).get('k')} of {(ex.get('patterns') or {}).get('caught', {}).get('n')}.")
    pr = res.get("a1_prereg")
    if pr:
        pw = pr["from_2s_all_crops"]
        out.append(f"A1 failed at the gate bound before the held-out run (p >= {pr['p_act']:.2f}): {pw['wrong']} wrong of "
                   f"{pw['decided']} decided from 2 s ("
                   + "; ".join(f"{w['id']} {w['crop']} s, Whisper {w['top']} {w['p']}" for w in pr.get("wrong") or [])
                   + f"). The service runs VOICE.md 8.4's pre-registered fallback p >= {RR.P_ACT:.2f}; every number "
                   f"above is for that gate. At 2 s it asks {pr['at_2s']['decided'] - res['acceptance']['A1']['at_2s']['decided']} "
                   f"more first turns than the 0.70 gate did.")
    if not res.get("complete"):
        out.append("Partial run: the blocks above are not all measured; the numbers are for the crops listed in "
                   "test.blocks only.")
    if not res.get("live"):
        out.append("Planned in VOICE.md 8 and not run: T-G consented recordings (none yet), /reply through the voice "
                   "service (the porter's answer_info latency is in language_latency.json), the iGPU engine, and the "
                   "push-to-talk 3 s crops (dropped from the plan for time on 4 Dec, 23:43, before any was measured).")
    return out


def write_clip_lines(rule: Rule, crops: list[Crop]) -> None:
    rows = []
    for c in sorted(crops, key=lambda c: (c.rec["id"], c.L)):
        r1 = scenario(rule, c.turn, "S1", c.row.get("reply_truth"))
        x = {"id": c.rec["id"], "block": c.row.get("block"), "crop": c.L, "lang": c.row.get("lang"),
             "speech_s": c.rec.get("speech_s"), "top5": (c.rec.get("probs") or [])[:5],
             "decision": r1["decision"], "reason": r1["reason"], "reply_lang": r1["reply_lang"],
             "buttons": r1.get("buttons"), "heard": r1.get("heard"), "ms": c.rec.get("ms"),
             "load": c.rec.get("load"), "garbage": c.turn.garbage, "content_free": c.turn.content_free}
        if c.row.get("block") != "T-G":
            x["transcript"] = c.rec.get("text")
        rows.append(x)
    write_jsonl(CLIPS_OUT, rows)


# ---------------------------------------------------------------- Markdown
def render_md(out: dict) -> str:
    t = out["test"]
    L_ = lambda L: "whole turn" if L == "full" else f"{L} s"  # noqa: E731
    md = [f"Generated {out['generated_at']} by `voice_eval.py report` from {out['n']} measured crops "
          f"(measured {out['measured_at']['first']} to {out['measured_at']['last']}); rule: {out['rule_impl']}."
          + ("" if out.get("complete") else " **Partial run: not every block is fully measured (table below).**"),
          ""]
    md.append("**Blocks measured**\n")
    md.append("| block | clips | clips measured | crops planned | crops measured | crops with speech |")
    md.append("|---|---|---|---|---|---|")
    for b, v in t["blocks"].items():
        if v["clips"]:
            md.append(f"| {b} | {v['clips']} | {v['clips_measured']} | {v.get('crops_planned', '-')} | "
                      f"{v.get('crops_done', '-')} | {v['crops_measured']} |")
    md.append("\n**First turn (S1): decided right / wrong, asked** (Wilson 95 % interval of the wrong rate among "
              "decided turns; ask quality = right language on the first button / on one of the two buttons)\n")
    md.append("| guests | speech | n | decided right / wrong | wrong rate (95 % CI) | asked | ask: first button / "
              "two buttons right |")
    md.append("|---|---|---|---|---|---|---|")
    for g, rows in t["first_turn"].items():
        for L, r in rows.items():
            md.append(f"| {g} | {L_(L)} | {r['n']} | {r['right']} / {r['wrong']} | "
                      f"{pct(r['wrong_rate']) if r['decided'] else '-'} | {r['n'] - r['decided']} | "
                      f"{pct(r['ask_first_button_right'])} / {pct(r['ask_right_on_two_buttons'])} |")
    md.append("\n**Top-1 language ID, open set (M1)**: right / n (the reply-language column maps Swiss German and "
              "Luxembourgish to Deutsch)\n")
    md.append("| guests | speech | top-1 open set | reply language right | confusions |")
    md.append("|---|---|---|---|---|")
    for g, rows in t["lid_accuracy"].items():
        for L, r in rows.items():
            cf = ", ".join(f"{k} x{v}" for k, v in list(r["confusions"].items())[:6])
            md.append(f"| {g} | {L_(L)} | {pct(r['top1_open_set'])} | {pct(r['reply_language_right'])} | {cf} |")
    lbl = t.get("lid_by_language") or {}
    if lbl:
        md.append("\n**Top-1 language ID per spoken language and length** (open set over Whisper's 100 labels; "
                  "gsw = Swiss German, T-B and T-C; right / n and the Wilson 95 % interval in %)\n")
        md.append("| language | " + " | ".join(L_(L) for L in CROPS) + " |")
        md.append("|---|" + "---|" * len(CROPS))
        for k, rows in lbl.items():
            cells = []
            for L in CROPS:
                r = rows.get(L)
                x = r["top1_open_set"] if r else None
                cells.append(f"{x['k']}/{x['n']} ({100 * x['lo']:.0f}-{100 * x['hi']:.0f})" if x and x["n"] else "-")
            md.append(f"| {k} | " + " | ".join(cells) + " |")
    fbl = t.get("first_turn_by_language") or {}
    if fbl:
        names = {"de": "German", "fr": "French", "it": "Italian", "en": "English", "gsw": "Swiss German"}
        md.append("\n**First turn per hotel language** (S1, held-out. German, French, Italian, English: FLEURS T-A, "
                  "10 clips each; French also has the audited Bern parliament clip on its 1-5 s crops. Swiss German: "
                  "T-B and T-C. Decided right = switched by voice to the guest's reply language (an ask is not "
                  "counted as right); Wilson 95 % intervals. Noise rows: push-to-talk with babble of 4 speakers of "
                  "other languages at 10 or 5 dB SNR)\n")
        md.append("| language | turn | n | decided right (95 % CI) | wrong | asked | asked: guest's language on the "
                  "first button / on one of the two | top-1 language ID (95 % CI) |")
        md.append("|---|---|---|---|---|---|---|---|")
        for k, rows in fbl.items():
            for L, r in rows.items():
                if "/" in L:
                    snr, l2 = L.split("/")
                    lab, top1 = f"{L_(l2)}, babble {snr[3:-2]} dB", "-"
                elif L == "0.8":
                    lab, top1 = "0.8 s", pct(r.get("top1"))
                else:
                    lr = (lbl.get(k) or {}).get(L)
                    lab, top1 = L_(L), (pct(lr["top1_open_set"]) if lr else "-")
                md.append(f"| {names.get(k, k)} | {lab} | {r['n']} | {pct(r.get('right_rate'))} | {r['wrong']} | "
                          f"{r['n'] - r['decided']} | {pct(r['ask_first_button_right'])} / "
                          f"{pct(r['ask_right_on_two_buttons'])} | {top1} |")
    cmx = (t.get("confusion_matrix") or {}).get("2")
    if cmx:
        md.append("\n**Confusion matrix at 2 s** (rows: spoken language; columns: Whisper's top-1)\n")
        md.append("| spoken \\ heard | " + " | ".join(cmx["pred"]) + " |")
        md.append("|---|" + "---|" * len(cmx["pred"]))
        for k, row in zip(cmx["true"], cmx["counts"]):
            md.append(f"| {k} | " + " | ".join(str(v) if v else "." for v in row) + " |")
    rel = t.get("reliability") or {}
    if rel:
        bins = list(next(iter(rel.values())).keys())
        md.append("\n**Reliability (M5)**: share of crops whose top-1 gives the right reply language, by Whisper's "
                  "top probability and length (clean blocks; right / n)\n")
        md.append("| top-1 p | " + " | ".join(L_(L) for L in CROPS if L in rel) + " |")
        md.append("|---|" + "---|" * sum(1 for L in CROPS if L in rel))
        for b in bins:
            md.append(f"| {b} | " + " | ".join(
                (f"{rel[L][b]['k']}/{rel[L][b]['n']}" if rel[L][b]["n"] else "-") for L in CROPS if L in rel) + " |")
    md.append("\n**Swiss German by canton, first turn at 2 s (T-C)**\n")
    md.append("| canton | n | decided right / wrong | asked | German on one of two buttons |")
    md.append("|---|---|---|---|---|")
    for k, r in t["first_turn_by_canton_2s"].items():
        md.append(f"| {k} | {r['n']} | {r['right']} / {r['wrong']} | {r['n'] - r['decided']} | "
                  f"{pct(r['ask_right_on_two_buttons'])} |")
    md.append("\n**Later turns** (clean hotel-language and Swiss German crops): S2 settled in the guest's language, "
              "S3 settled in another of the four (en, or de for English), S4 locked by a tap in another language\n")
    md.append("| speech | S2 n | S2 unwanted switches | S2 chips | S3 n | S3 switched right / wrong | S3 chip | "
              "S3 stayed | S4 switches | S4 chips |")
    md.append("|---|---|---|---|---|---|---|---|---|---|")
    for L, r in t["settled"].items():
        s2, s3, s4 = r["S2_same_language"], r["S3_changed_language"], r["S4_locked"]
        md.append(f"| {L if L == 'clean_hotel_from_2s' else L_(L)} | {s2['n']} | {s2['unwanted_switches']['k']} | "
                  f"{s2['chips']} | {s3['n']} | {s3['switched_right']['k']} / {s3['switched_wrong']['k']} | "
                  f"{s3['chip_right'] + s3['chip_wrong']} | {s3['stayed']} | {s4['switches']['k']} | {s4['chips']} |")
    md.append("\n**What the fusion buys: each component alone vs rule v1** (all clean test crops T-A..T-D; first "
              "turn and settled-in-the-guest's-language)\n")
    md.append("| speech | component | first turn: decided | first turn: wrong (95 % CI) | asked | settled: wrong "
              "change (95 % CI) |")
    md.append("|---|---|---|---|---|---|")
    for L, arms in t["components"].items():
        for arm, r in arms.items():
            chg = (f" (first-turn decisions changed vs rule v1: {r['first_turn_changed_vs_rule_v1']})"
                   if "first_turn_changed_vs_rule_v1" in r else "")
            md.append(f"| {L_(L)} | {r['label']}{chg} | {r['first_turn_decided']} | {pct(r['first_turn_wrong'])} | "
                      f"{pct(r['first_turn_ask_rate'])} | {pct(r['settled_wrong_change'])} |")
    md.append("\n**Random code-switching sessions** (turn lengths drawn 1 s 20 %, 2 s 30 %, 3 s 25 %, 5 s 10 %, whole "
              "clip 15 %): wrong switch = switched to a language the guest is not speaking; unwanted = left the "
              "language the guest is speaking\n")
    md.append("| pattern | component | sessions | turns | wrong switches | unwanted switches | false 'I heard X' | "
              "extra |")
    md.append("|---|---|---|---|---|---|---|---|")
    for pat, arms in t["sessions"].items():
        if not isinstance(arms, dict) or pat == "turn_length_weights":
            continue
        for arm, r in arms.items():
            extra = ""
            if "follows_by_turn_5" in r:
                extra = "follows by turn 5: " + pct(r["follows_by_turn_5"])
            if "back_in_A_at_end" in r:
                extra = "back in A at the end: " + pct(r["back_in_A_at_end"])
            if pat == "one_language_4_turns":
                extra = "ends in guest language: " + pct(r["ends_in_guest_language"])
            md.append(f"| {pat} | {arm} | {r['sessions']} | {r['turns']} | {pct(r['wrong_switches'])} | "
                      f"{pct(r['unwanted_switches'])} | {pct(r['false_heard'])} | {extra} |")
    md.append("\n**Scripted sessions (VOICE.md 8.2)**\n")
    for k, r in t["scripted"].items():
        md.append(f"- **{k}**: " + json.dumps({x: y for x, y in r.items() if x != 'what'}, ensure_ascii=False)
                  + f" ({r.get('what')})")
    neg = t["negatives"]
    md.append(f"\n**Negatives (T-E)**: {neg['n']} turns; switches (first turn + settled in German) "
              f"{neg['switches_S1_plus_settled']}; false 'I heard X' {neg['false_heard']}; transcripts over 3 words "
              f"{neg['transcripts_over_3_words']}; Whisper ran on {neg['whisper_ran']}.\n")
    md.append("| clip | speech s | Whisper top / p | first turn | settled in German | words | G2 |")
    md.append("|---|---|---|---|---|---|---|")
    for r in neg["per_clip"]:
        md.append(f"| {r['id']} | {r['speech_s']} | {r['top']} / {r['p']} | {r['s1']} | {r['settled_de']} | "
                  f"{r['words']} | {r['garbage']} |")
    md.append("\n**Noise (T-F, 4-speaker babble of other languages, SNR over the guest's speech), first turn.** "
              "Push-to-talk: the guest starts 0.3 s after the button, babble under the speech. Background first: the "
              "datasets' own lead-in (median 2.0 s in ASGDTS, 1.1 s in FLEURS) filled with babble, so the first "
              "seconds of the turn are other people talking.\n")
    md.append("| recipe | SNR | guests | speech | n | decided right / wrong | wrong rate (95 % CI) | asked |")
    md.append("|---|---|---|---|---|---|---|---|")
    for key, blk in t["noise"].items():
        recipe, snr = key.split("/")
        for gk in ("first_turn_hotel_T-A", "first_turn_swiss_T-C"):
            for L, r in blk[gk].items():
                if r["n"]:
                    md.append(f"| {recipe.replace('_', ' ')} | {snr} | {gk[11:]} | {L_(L)} | {r['n']} | "
                              f"{r['right']} / {r['wrong']} | {pct(r['wrong_rate']) if r['decided'] else '-'} | "
                              f"{r['n'] - r['decided']} |")
    md.append("\n**Word error rate, whole clips (M7)** (lower case, no punctuation, ß = ss; Swiss German against the "
              "Standard German reference; clips with more than 30 s of speech are left out, because the whole-turn "
              "crop stops at 30 s and the reference covers the clip; Luxembourgish has no German reference)\n")
    md.append("| block | WER | clips | reference words | decoded in another language | left out (over 30 s) |")
    md.append("|---|---|---|---|---|---|")
    for b, r in t["wer"].items():
        md.append(f"| {b} | {100 * r['wer']:.1f} % | {r['clips']} | {r['ref_words']} | "
                  f"{r['decoded_in_another_language']} | {r.get('left_out_over_30s', 0)} |")
    lat = t["latency"]
    md.append("\n**Latency, in process (ms; shared laptop, niced)**\n")
    md.append("| speech | n | VAD p50 | language ID p50 / p90 | transcript p50 / p90 | total p50 / p90 | load p50 |")
    md.append("|---|---|---|---|---|---|---|")
    for L in CROPS + ("turn",):
        r = lat.get(L)
        if r:
            md.append(f"| {L_(L)} | {r['lid']['n']} | {r['vad']['p50']} | {r['lid']['p50']} / {r['lid']['p90']} | "
                      f"{r['asr']['p50']} / {r['asr']['p90']} | {r['total_vad_lid_asr']['p50']} / "
                      f"{r['total_vad_lid_asr']['p90']} | {r['load']['p50']} |")
    e2 = lat.get("http_E2")
    if e2:
        li = e2.get("listen") or {}
        cm, c8 = li.get("client_ms") or {}, li.get("client_ms_load_le_8") or {}
        run = e2.get("run") or {}
        md.append(f"\n**Latency over HTTP (E2)**, {run.get('base')}, engine {run.get('engine')}, started {run.get('started')}, "
                  f"load {run.get('load_start')} -> {run.get('load_end')}, MemAvailable {run.get('mem_start_mb')} -> "
                  f"{run.get('mem_end_mb')} MB: `/listen` {li.get('ok')}/{li.get('n')} ok, client p50 {cm.get('p50')} ms, "
                  f"p90 {cm.get('p90')} ms (at load <= 8: n {c8.get('n')}, p50 {c8.get('p50')} ms); load p50 "
                  f"{(li.get('load') or {}).get('p50')}; decisions {li.get('decisions')}; wrong switches "
                  f"{li.get('wrong_switches')}. Server stages p50 (ms): "
                  + ", ".join(f"{k} {v.get('p50')}" for k, v in (li.get("server_ms_by_stage") or {}).items())
                  + f". `/tts`: {(e2.get('tts') or {}).get('ok')}/{(e2.get('tts') or {}).get('n')} ok, p50 "
                  f"{((e2.get('tts') or {}).get('client_ms') or {}).get('p50')} ms. `/reply`: "
                  f"{(e2.get('reply') or {}).get('skipped') or ((e2.get('reply') or {}).get('client_ms') or {}).get('p50')}.")
    sf = t["swiss_flag"]
    md.append(f"\n**Swiss flag (M11, lexical)**: fires on Swiss German whole clips {pct(sf['swiss_german_T-B_T-C_recall'])}; "
              f"on FLEURS de_de {pct(sf['fleurs_de_de_false'])}.")
    if sf.get("with_glotlid_P1"):
        g = sf["with_glotlid_P1"]
        md.append(f"With GlotLID (P1): Swiss German {pct(g['swiss_german_T-B_T-C_recall'])}; FLEURS de_de "
                  f"{pct(g['fleurs_de_de_false'])}.")
    md.append("")
    la = t.get("label_audit") or {}
    if la.get("clips"):
        md.append("**Label audit**: " + la["rule"] + ". " + la["found_after"] + ".\n")
        for x in la["clips"]:
            md.append(f"- {x['id']}: dataset label {x.get('dataset_label')}, sentence languages "
                      f"{' '.join(x.get('sentence_langs') or [])}; scored as {x.get('scored_as')}; per crop: "
                      + ", ".join(f"{L} {v['top']} {v['p']} -> {v['decision']} {v['reply_lang']} (wrong under the "
                                  f"dataset label: {v['wrong_under_dataset_label']})" for L, v in sorted(x['crops'].items())))
        md.append("")
    lv = t.get("live")
    if lv:
        ft = lv["first_turn"]
        wer_txt = "-" if lv["wer"] is None else f"{100 * lv['wer']:.1f} %"
        md.append(f"**Consented voices (T-G)**: {lv['people']} people, {lv['clips']} phrases; decided right / wrong "
                  f"{ft['right']} / {ft['wrong']}, asked {ft['n'] - ft['decided']}; WER {wer_txt} on "
                  f"{lv['wer_ref_words']} reference words. {lv['note']}.\n")
    ex = t.get("explicit")
    if ex and ex.get("patterns"):
        md.append("**Spoken language requests (E4)**\n")
        md.append("| mode | requests caught | right language | false switches on mentions |")
        md.append("|---|---|---|---|")
        for mode in ("patterns", "patterns_plus_judge", "patterns_plus_judge_p090"):
            r = ex.get(mode)
            if r:
                md.append(f"| {mode} | {pct(r['caught'])} | {pct(r['right_language'])} | {pct(r['false_switch_rate'])} |")
        if ex.get("false_switch_lines"):
            md.append("\nFalse switches: " + "; ".join(ex["false_switch_lines"]) + ".")
        if ex.get("missed_by_patterns"):
            md.append("Missed by the patterns: " + "; ".join(ex["missed_by_patterns"]) + ".")
        if ex.get("near_threshold"):
            md.append("Judge answers between 0.5 and 0.9: " + "; ".join(ex["near_threshold"]) + ".")
        if ex.get("judge_ms"):
            md.append(f"Judge call time (ms): p50 {ex['judge_ms']['p50']}, max {ex['judge_ms']['max']}, "
                      f"n {ex['judge_ms']['n']}. Audio transcripts that needed the judge: "
                      f"{ex.get('audio_transcripts_judged')} (accepted {ex.get('audio_transcripts_accepted')}).")
        rj = ex.get("replay_judge") or {}
        if rj:
            md.append(f"In this report's replay, {rj['needed']} test transcripts named a language without a request "
                      f"form; {rj['cached']} had a cached judge answer, {rj['missing']} had none (counted as no "
                      f"request), {rj['accepted']} were accepted as requests.")
    md.append("\n**Acceptance (VOICE.md 8.4)**\n")
    md.append("| bar | result | pass |")
    md.append("|---|---|---|")
    for k, v in out["acceptance"].items():
        vals = {x: y for x, y in v.items() if x not in ("bar", "pass", "note")}
        md.append(f"| {k}: {v['bar']} | {json.dumps(vals, ensure_ascii=False)} | {v.get('pass')} |")
    if t.get("other_wrong"):
        md.append("\n**Wrong first turns for other languages (T-A others, T-D)**: " + "; ".join(
            f"{w['id']} ({w['lang']}, {w['crop']} s): Whisper {w['top']} {w['p']} -> {w['decision']} {w['what']}"
            for w in t["other_wrong"]) + ".")
    if t.get("a1_prereg"):
        a1, pr = out["acceptance"]["A1"], t["a1_prereg"]
        pooled2 = t["first_turn"]["pooled clean hotel (T-A hotel + T-B + T-C)"].get("2", {})
        md.append(f"\n**A1, both runs (VOICE.md 8.4).** The pre-registered gate P_ACT {pr['p_act']:.2f} failed; the service "
                  f"now runs the pre-registered fallback P_ACT {RR.P_ACT:.2f}.\n")
        md.append("| run | at 2 s: n / decided / wrong | from 2 s, all crops: decided / wrong (95 % CI) | pass |")
        md.append("|---|---|---|---|")
        md.append(f"| pre-registered (P_ACT {pr['p_act']:.2f}, 2.0 s) | {pr['at_2s']['n']} / {pr['at_2s']['decided']} / "
                  f"{pr['at_2s']['wrong']} | {pr['from_2s_all_crops']['decided']} / "
                  f"{pct(pr['from_2s_all_crops']['wrong_rate'])} | {pr['pass']} |")
        md.append(f"| shipped (P_ACT {RR.P_ACT:.2f}, {RR.MIN_SPEECH_ACT} s) | {pooled2.get('n')} / {a1['at_2s']['decided']} / "
                  f"{a1['at_2s']['wrong']} | {a1['from_2s_all_crops']['decided']} / "
                  f"{pct(a1['from_2s_all_crops']['wrong_rate'])} | {a1['pass']} |")
        if pr.get("wrong"):
            md.append("\nWrong first-turn decisions from 2 s at the pre-registered gate: " + "; ".join(
                f"{w['id']} ({w['block']}, {w['crop']} s): Whisper {w['top']} {w['p']} -> {w['decision']}"
                for w in pr["wrong"]) + ".")
    if t.get("a1_fallback"):
        a1 = out["acceptance"]["A1"]
        md.append("\n**A1 fallback (VOICE.md 8.4: P_ACT 0.90, then also 3.0 s minimum speech), both runs**\n")
        md.append("| run | at 2 s: n / decided / wrong | from 2 s, all crops: decided / wrong (95 % CI) | pass |")
        md.append("|---|---|---|---|")
        pooled2 = t["first_turn"]["pooled clean hotel (T-A hotel + T-B + T-C)"].get("2", {})
        md.append(f"| binding (P_ACT 0.70, 2.0 s) | {pooled2.get('n')} / {a1['at_2s']['decided']} / {a1['at_2s']['wrong']} | "
                  f"{a1['from_2s_all_crops']['decided']} / {pct(a1['from_2s_all_crops']['wrong_rate'])} | {a1['pass']} |")
        for k, v in t["a1_fallback"].items():
            md.append(f"| {k} | {v['at_2s']['n']} / {v['at_2s']['decided']} / {v['at_2s']['wrong']} | "
                      f"{v['from_2s_all_crops']['decided']} / {pct(v['from_2s_all_crops']['wrong_rate'])} | {v['pass']} |")
        if t.get("a1_wrong"):
            md.append("\nWrong first-turn decisions from 2 s at the binding thresholds: " + "; ".join(
                f"{w['id']} ({w['block']}, {w['crop']} s): Whisper {w['top']} {w['p']} -> {w['decision']} "
                f"{w['what']}" for w in t["a1_wrong"]) + ".")
    return "\n".join(md) + "\n"


def headline_md(out: dict) -> str:
    """The claims, the acceptance verdicts and the notes of this run, for the headline block of EVAL.md."""
    md = [f"From the run of {out['generated_at']} ({out['n']} crops; "
          f"{'complete' if out.get('complete') else 'partial: see the block table in section 12'}).", "",
          "**Sentences the pitch may use** (`voice.json` `claims`):", ""]
    md += [f"- {c}" for c in out.get("claims") or []] or ["- (none yet)"]
    md += ["", "**Acceptance (VOICE.md 8.4)**:", ""]
    for k, v in out["acceptance"].items():
        verdict = {True: "pass", False: "FAIL", None: "not decided"}[v.get("pass")]
        md.append(f"- {k} ({v['bar']}): **{verdict}**")
    md += ["", "**Notes** (`voice.json` `notes`):", ""]
    md += [f"- {n}" for n in out.get("notes") or []]
    return "\n".join(md) + "\n"


def _replace_block(s: str, name: str, body: str) -> str:
    start, end = f"<!-- voice_eval:{name}:start -->", f"<!-- voice_eval:{name}:end -->"
    if start in s and end in s:
        return s.split(start)[0] + start + "\n" + body + end + s.split(end, 1)[1]
    return s


def write_eval_doc(md: str, out: dict | None = None) -> None:
    doc = REPO / "docs" / "voice" / "EVAL.md"
    if not doc.exists():
        return
    s = doc.read_text(encoding="utf-8")
    s2 = _replace_block(s, "generated", md)
    if out is not None:
        s2 = _replace_block(s2, "headline", headline_md(out))
    if s2 != s:
        tmp = doc.with_suffix(".md.tmp")
        tmp.write_text(s2, encoding="utf-8")
        tmp.replace(doc)


# ============================================================================================ E4: explicit requests
E4_LINES = [
    # (language of the line, text, expected request language or None)
    ("de", "Können wir auf Englisch weitermachen?", "en"), ("de", "Sprechen Sie Französisch?", "fr"),
    ("de", "Bitte auf Italienisch.", "it"), ("de", "Lieber auf Englisch, bitte.", "en"), ("de", "Englisch bitte", "en"),
    ("de", "Gibt es die Speisekarte auch auf Englisch?", None), ("de", "Mein Mann spricht nur Italienisch.", None),
    ("de", "Ich habe Französisch in der Schule gelernt.", None),
    ("de", "Ist die Stadtführung auf Englisch oder auf Deutsch?", None),
    ("de", "Die Führung gestern war auf Italienisch, das war schön.", None),
    ("fr", "Parlez-vous anglais ?", "en"), ("fr", "On peut parler allemand ?", "de"),
    ("fr", "En italien, s'il vous plaît.", "it"), ("fr", "Anglais, s'il vous plaît.", "en"),
    ("fr", "Est-ce qu'on peut continuer en anglais ?", "en"),
    ("fr", "Ma femme ne parle qu'italien.", None), ("fr", "Avez-vous un journal en anglais ?", None),
    ("fr", "J'ai appris l'allemand à l'école.", None), ("fr", "Le guide de la ville existe-t-il en italien ?", None),
    ("fr", "Mon fils regarde des films en anglais.", None),
    ("it", "Parla inglese?", "en"), ("it", "Possiamo parlare in tedesco?", "de"),
    ("it", "In francese, per favore.", "fr"), ("it", "Inglese per favore.", "en"),
    ("it", "Mi può rispondere in inglese?", "en"),
    ("it", "Mia moglie parla inglese meglio di me.", None), ("it", "Avete un giornale in inglese?", None),
    ("it", "Ho studiato il francese a scuola.", None), ("it", "La visita guidata è in inglese o in italiano?", None),
    ("it", "Il menù è anche in tedesco?", None),
    ("en", "Do you speak German?", "de"), ("en", "Can we switch to French?", "fr"), ("en", "Italian please.", "it"),
    ("en", "Could you speak German, please?", "de"), ("en", "Please change the language to Italian.", "it"),
    ("en", "Is there an English newspaper?", None), ("en", "My husband can only speak German.", None),
    ("en", "I learned French at school.", None), ("en", "Is the city tour in German or in English?", None),
    ("en", "Do you have the breakfast menu in German?", None),
]
LANG_NAME_UI = {"en": "English", "de": "Deutsch", "fr": "Français", "it": "Italiano"}
LETTER = {"A": "en", "B": "de", "C": "fr", "D": "it"}


def apertus_judge(text: str, current: str | None, timeout: float = 4.0) -> dict:
    """VOICE.md 4.6: one-letter label call, CONTRACT section 4 settings. Accept A-D only at p >= 0.8. Uses the
    production prompt and parser (hemy.voice.lid.ApertusJudge.body/parse) when they can be imported."""
    import httpx
    base = os.environ.get("LLM_BASE_URL", "http://127.0.0.1:18080/v1").rstrip("/")
    prod, letters = None, LETTER
    try:
        from hemy.voice.lid import ApertusJudge, JUDGE_LETTERS
        letters = JUDGE_LETTERS
        prod = ApertusJudge(base, os.environ.get("LLM_NAME", "apertus"), os.environ.get("LLM_API_KEY", "none"))
    except Exception:  # noqa: BLE001 - the builder's package may be missing: use the copy below
        prod = None
    body = prod.body(text, current) if prod else {
        "model": os.environ.get("LLM_NAME", "apertus"),
        "messages": [
            {"role": "system", "content": "You decide whether a hotel guest asks to change the language of the "
                                          "conversation. Answer with one letter."},
            {"role": "user", "content": f"The guest said (speech-to-text, may contain errors): «{text}»\n"
                                        f"The conversation is in: {LANG_NAME_UI.get(current, 'not chosen yet')}.\n"
                                        "Does the guest ask Hemy to speak another language?\n"
                                        "A) yes, English  B) yes, Deutsch  C) yes, Français  D) yes, Italiano  E) no"},
        ],
        "max_tokens": 4, "temperature": 0, "logprobs": True, "top_logprobs": 8,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    t0 = time.perf_counter()
    try:
        r = httpx.post(base + "/chat/completions", json=body, timeout=timeout,
                       headers={"Authorization": f"Bearer {os.environ.get('LLM_API_KEY', 'none')}"})
        r.raise_for_status()
        d = r.json()
    except Exception as e:  # noqa: BLE001 - timeout or error = no request (VOICE.md 4.6)
        return {"letter": None, "p": None, "lang": None, "accepted": False, "error": type(e).__name__,
                "ms": round((time.perf_counter() - t0) * 1000, 1)}
    ch = d["choices"][0]
    content = (ch.get("message") or {}).get("content") or ""
    letter, p = None, None
    if prod:
        letter, p = prod.parse(d)
        lang = letters.get(letter) if letter else None
        return {"letter": letter, "p": round(float(p), 4), "lang": lang, "accepted": bool(lang) and p >= 0.8,
                "content": content[:20], "ms": round((time.perf_counter() - t0) * 1000, 1), "parser": "production"}
    lp = ((ch.get("logprobs") or {}).get("content") or [])
    if lp:
        probs: dict = defaultdict(float)
        for tl in lp[0].get("top_logprobs") or []:
            k = re.sub(r"[^A-E]", "", (tl.get("token") or "").strip().upper()[:2])
            if len(k) == 1:
                probs[k] += math.exp(tl["logprob"])
        if probs:
            letter = max(probs, key=probs.get)
            p = probs[letter]
    if letter is None:
        m = re.search(r"\b([A-E])\b", content.upper())
        letter = m.group(1) if m else None
    lang = LETTER.get(letter)
    acc = bool(lang) and p is not None and p >= 0.8
    return {"letter": letter, "p": None if p is None else round(p, 4), "lang": lang, "accepted": acc,
            "content": content[:20], "ms": round((time.perf_counter() - t0) * 1000, 1)}


def audio_judge_only(rule: "Rule") -> None:
    """Judge only the test transcripts that name a language without a request form and have no cached answer yet;
    the E4 lines and their judge answers stay as they are (no repeated Apertus calls). A failed call is not cached."""
    if not EXPLICIT.exists():
        raise SystemExit("--audio-only needs an earlier `explicit` run (eval_explicit.json)")
    out = json.loads(EXPLICIT.read_text())
    ans = dict((out.get("audio_judge") or {}).get("answers") or {})
    texts = sorted({r.get("text") for r in jsonl(ACOUSTIC) if r.get("text") and r.get("block") != "T-G"
                    and not rule.garbage(r) and not rule.request(r["text"]) and rule.mentions(r["text"], None)})
    calls = errors = 0
    for t in texts:
        if t in ans:
            continue
        j = apertus_judge(t, None)
        calls += 1
        if j.get("error"):
            errors += 1
        else:
            ans[t] = j
        time.sleep(0.2)
    out["audio_judge"] = {"n_texts": len(texts), "answers": ans,
                          "accepted": sum(1 for t in texts if (ans.get(t) or {}).get("accepted")),
                          "judged_at": now_iso(), "calls_this_run": calls, "failed_this_run": errors}
    write_json(EXPLICIT, out)
    print(f"audio transcripts that name a language without a request form: {len(texts)}; Apertus calls now: {calls} "
          f"({errors} failed, not cached); accepted as requests: {out['audio_judge']['accepted']}")
    for t in texts:
        j = ans.get(t) or {}
        print(f"  {t[:90]!r}: {j.get('letter')} p={j.get('p')} accepted={j.get('accepted')}")


def explicit_cmd(a) -> None:
    rule = Rule("auto")
    if getattr(a, "audio_only", False):
        audio_judge_only(rule)
        return
    print(f"# request patterns and judge trigger: {rule.name}")
    rows = []
    for lang, text, want in E4_LINES:
        pat = rule.request(text)
        j = None
        if a.judge == "live" and not pat and rule.mentions(text, lang):
            j = apertus_judge(text, lang)
            time.sleep(0.2)
        final = pat or (j["lang"] if j and j["accepted"] else None)
        rows.append({"line_lang": lang, "text": text, "expected": want, "pattern": pat, "judge": j, "final": final})

    def summ(key: str) -> dict:
        req = [r for r in rows if r["expected"]]
        men = [r for r in rows if not r["expected"]]
        got = lambda r: r["pattern"] if key == "patterns" else r["final"]  # noqa: E731
        return {"caught": rate(sum(1 for r in req if got(r)), len(req)),
                "right_language": rate(sum(1 for r in req if got(r) == r["expected"]), len(req)),
                "false_switches": sum(1 for r in men if got(r)),
                "false_switch_rate": rate(sum(1 for r in men if got(r)), len(men))}
    out = {"generated_at": now_iso(), "lines": rows, "judge_mode": a.judge, "rule": rule.name,
           "summary": {"patterns": summ("patterns"),
                       "patterns_plus_judge": summ("final") if a.judge == "live" else None,
                       "n_lines": len(rows), "judge_calls": sum(1 for r in rows if r["judge"])}}
    if a.audio_transcripts:
        cache = load_judge_cache()
        texts = sorted({r.get("text") for r in jsonl(ACOUSTIC) if r.get("text") and r.get("block") != "T-G"
                        and not rule.garbage(r) and not rule.request(r["text"]) and rule.mentions(r["text"], None)})
        ans = dict(cache)
        for t in texts:
            if t not in ans and a.judge == "live":
                ans[t] = apertus_judge(t, None)
                time.sleep(0.2)
        out["audio_judge"] = {"n_texts": len(texts), "answers": ans,
                              "accepted": sum(1 for v in ans.values() if v.get("accepted"))}
    elif EXPLICIT.exists():
        old = json.loads(EXPLICIT.read_text())
        if "audio_judge" in old:
            out["audio_judge"] = old["audio_judge"]
    write_json(EXPLICIT, out)
    print(json.dumps(out["summary"], indent=1, ensure_ascii=False))
    for r in rows:
        print(f"  [{r['line_lang']}] {r['text']!r}: expected {r['expected']}, pattern {r['pattern']}, "
              f"judge {(r['judge'] or {}).get('letter')} p={(r['judge'] or {}).get('p')}, final {r['final']}")
    if "audio_judge" in out:
        print(f"audio transcripts that mention a language without a pattern: {out['audio_judge']['n_texts']}, "
              f"accepted as requests by the judge: {out['audio_judge']['accepted']}")


# ============================================================================================ E2: latency over HTTP
def wav_bytes(x: np.ndarray) -> bytes:
    import struct
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2").tobytes()
    return (b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, SR, SR * 2, 2, 16)
            + b"data" + struct.pack("<I", len(pcm)) + pcm)


def latency_cmd(a) -> None:
    import secrets
    import httpx
    man = [r for r in jsonl(EVAL_MANIFEST) if r["block"] == "T-A" and r["lang"] in SUPPORTED]
    au = Audio(man)
    rng = random.Random(SEED)
    rng.shuffle(man)
    origin = re.sub(r"(https?://[^/]+).*", r"\1", a.base)
    out = {"base": a.base, "started": now_iso(), "load_start": loadavg(), "mem_start_mb": mem_available_mb(),
           "listen": [], "reply": [], "tts": []}
    with httpx.Client(timeout=30, headers={"Origin": origin}) as cl:
        t_wait = time.perf_counter()
        while True:                       # Whisper loads in the background (HEMY_VOICE_PRELOAD=1)
            h = cl.get(a.base + "/health")
            hj = h.json() if h.headers.get("content-type", "").startswith("application/json") else {}
            if hj.get("loaded") or hj.get("error") not in (None, "voice_loading") or time.perf_counter() - t_wait > 240:
                break
            time.sleep(2)
        out["health"] = hj or h.text[:200]
        out["waited_for_load_s"] = round(time.perf_counter() - t_wait, 1)
        warm = man[a.turns] if len(man) > a.turns else man[0]
        if a.only == "tts":
            warm = None
        if warm is not None:
            xw = au.read(warm["id"])[: SR * 10]
            sw = secrets.token_urlsafe(16)
            t0 = time.perf_counter()
            rw = cl.post(a.base + "/listen", files={"audio": ("turn.wav", wav_bytes(xw), "audio/wav")},
                         data={"session": sw, "ui_lang": "en", "ui_source": "default"})
            out["first_turn_after_load"] = {"status": rw.status_code,
                                            "client_ms": round((time.perf_counter() - t0) * 1000, 1),
                                            "note": "not counted in the 30 turns"}
            cl.post(a.base + "/end", json={"session": sw})
        for r in man[:a.turns]:
            if a.only == "tts":
                break
            x = au.read(r["id"])[: SR * 10]
            sess = secrets.token_urlsafe(16)
            t0 = time.perf_counter()
            resp = cl.post(a.base + "/listen", files={"audio": ("turn.wav", wav_bytes(x), "audio/wav")},
                           data={"session": sess, "ui_lang": "en", "ui_source": "default"})
            ms = (time.perf_counter() - t0) * 1000
            j = resp.json() if resp.status_code == 200 else {}
            out["listen"].append({"id": r["id"], "status": resp.status_code, "client_ms": round(ms, 1),
                                  "server_ms": j.get("ms"), "decision": j.get("decision"), "lang": j.get("lang"),
                                  "reply_lang": j.get("reply_lang"), "speech_ms": j.get("speech_ms"),
                                  "truth": r["lang"], "load": loadavg(), "mem_mb": mem_available_mb(),
                                  "error": None if resp.status_code == 200 else resp.text[:120]})
            cl.post(a.base + "/end", json={"session": sess})
        qs = {"de": "Wann gibt es Frühstück?", "fr": "À quelle heure est le petit-déjeuner ?",
              "it": "A che ora è la colazione?", "en": "When is breakfast?"}
        for i in range(a.replies):
            lang = SUPPORTED[i % 4]
            t0 = time.perf_counter()
            resp = cl.post(a.base + "/reply", json={"text": qs[lang], "lang": lang, "session": secrets.token_urlsafe(16),
                                                   "context": "lobby"})
            out["reply"].append({"status": resp.status_code, "client_ms": round((time.perf_counter() - t0) * 1000, 1),
                                 "source": (resp.json() if resp.status_code == 200 else {}).get("source")})
        # distinct sentences, so that every call is a synthesis (cache miss), not a cache hit
        tts_lines = {
            "de": ["Das Frühstück gibt es von sieben bis zehn Uhr.", "Der Lift ist gleich rechts.",
                   "Ihr Zimmer ist im dritten Stock.", "Die Rezeption ist rund um die Uhr erreichbar.",
                   "Der Bahnhof ist zehn Minuten zu Fuss."],
            "fr": ["Le petit-déjeuner est servi de sept à dix heures.", "L'ascenseur est juste à droite.",
                   "Votre chambre est au troisième étage.", "La réception est ouverte jour et nuit.",
                   "La gare est à dix minutes à pied."],
            "it": ["La colazione è servita dalle sette alle dieci.", "L'ascensore è subito a destra.",
                   "La sua camera è al terzo piano.", "La reception è aperta giorno e notte.",
                   "La stazione è a dieci minuti a piedi."],
            "en": ["Breakfast is served from seven to ten.", "The lift is just to the right.",
                   "Your room is on the third floor.", "The reception is open day and night.",
                   "The station is a ten-minute walk."]}
        for i in range(a.tts):
            lang = SUPPORTED[i % 4]
            text = tts_lines[lang][(i // 4) % 5] + ("" if i < 20 else f" ({i})")
            t0 = time.perf_counter()
            resp = cl.post(a.base + "/tts", json={"text": text, "lang": lang})
            out["tts"].append({"status": resp.status_code, "client_ms": round((time.perf_counter() - t0) * 1000, 1),
                               "bytes": len(resp.content), "lang": lang, "chars": len(text),
                               "cache": resp.headers.get("x-hemy-tts-cache")})
    summ = {}
    for k in ("listen", "reply", "tts"):
        ok = [x["client_ms"] for x in out[k] if x["status"] == 200]
        summ[k] = {"client_ms": lat_stats(ok), "ok": len(ok), "n": len(out[k])}
    okl = [x for x in out["listen"] if x["status"] == 200]
    summ["listen"]["client_ms_load_le_8"] = lat_stats([x["client_ms"] for x in okl if x["load"] <= 8])
    summ["listen"]["server_ms_by_stage"] = {
        st: lat_stats([x["server_ms"][st] for x in okl if isinstance(x.get("server_ms"), dict)
                       and x["server_ms"].get(st) is not None])
        for st in sorted({k for x in okl if isinstance(x.get("server_ms"), dict) for k in x["server_ms"]})}
    summ["listen"]["load"] = lat_stats([x["load"] for x in okl])
    summ["listen"]["speech_ms"] = lat_stats([x["speech_ms"] for x in okl if x.get("speech_ms") is not None])
    summ["listen"]["decisions"] = dict(Counter(x.get("decision") for x in okl))
    summ["listen"]["wrong_switches"] = sum(1 for x in okl if x.get("decision") == "switch"
                                           and x.get("reply_lang") != x.get("truth"))
    misses = [x["client_ms"] for x in out["tts"] if x["status"] == 200 and x.get("cache") == "miss"]
    summ["tts"]["client_ms_cache_miss"] = lat_stats(misses)
    summ["tts"]["cache"] = dict(Counter(x.get("cache") for x in out["tts"]))
    if not a.replies:
        summ["reply"]["skipped"] = ("not run: /reply goes to the porter on the live server (:8000), which serves real "
                                    "guests tonight; the porter's latency is measured by the porter evaluation")
    out["summary"] = summ
    out["load_end"], out["mem_end_mb"] = loadavg(), mem_available_mb()
    if a.only == "tts" and LATENCY_HTTP.exists():     # keep the earlier /listen run, replace /tts only
        old = json.loads(LATENCY_HTTP.read_text())
        raw_old = old.get("raw") or {}
        raw_old["tts"], raw_old["tts_run"] = out["tts"], {"started": out["started"], "load": out["load_start"]}
        old["tts"], old["raw"] = summ["tts"], raw_old
        write_json(LATENCY_HTTP, old)
        print(json.dumps(summ["tts"], indent=1))
        return
    write_json(LATENCY_HTTP, {"listen": summ["listen"], "reply": summ["reply"], "tts": summ["tts"], "raw": out})
    print(json.dumps(summ, indent=1))


# ============================================================================================ selftest
def selftest(_a=None) -> None:
    """Checks of this file that need no model and no server: the Wilson interval against merge_results.py, the rule
    port against the production decide() on a grid of synthetic turns in S1-S4 and in sessions, the consented-turn
    flags, the crop cache reader. Exit code 1 on the first failure."""
    import importlib.util
    import tempfile
    fails = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        print(f"  {'ok ' if ok else 'FAIL'} {name}{(': ' + detail) if detail else ''}")
        if not ok:
            fails.append(name)

    spec = importlib.util.spec_from_file_location("merge_results", SRC / "tools" / "eval" / "merge_results.py")
    mr = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mr)
    worst = max(abs(a - b) for k, n in ((0, 156), (2, 270), (19, 20), (1, 20), (7, 184), (0, 1), (5, 5), (13, 99))
                for a, b in zip(wilson(k, n), mr.wilson(k, n)))
    check("Wilson interval equals merge_results.py", worst < 1e-12, f"max difference {worst:.1e}")
    r = rate(0, 156)
    check("rate(0, 156) upper bound 0.024", r["hi"] == 0.024 and r["p"] == 0.0, json.dumps(r))

    prod, port = Rule("auto"), Rule("port")
    check("production rule importable", prod.fn is not ref_decide, prod.name if prod.fn is not ref_decide
          else str(prod.builder_error))
    if prod.fn is not ref_decide:
        tops = ("de", "fr", "it", "en", "nl", "sv", "no", "lb", "ru", "uk", "pl", "es", "ja", None)
        n = diff = 0
        ex = []
        for sp in (0.2, 0.5, 1.0, 1.9, 2.0, 2.5, 3.0, 5.0):
            for top in tops:
                for p_ in (0.3, 0.6, 0.69, 0.7, 0.75, 0.85, 0.89, 0.9, 0.95, 0.99):
                    probs = {top: p_, "de": max(0.0, (1 - p_) * 0.6), "en": (1 - p_) * 0.3} if top else {}
                    if top == "de":
                        probs = {"de": p_, "nl": (1 - p_) * 0.6, "en": (1 - p_) * 0.3}
                    for g, cf, req in ((False, False, None), (True, False, None), (False, True, None),
                                       (False, False, "fr"), (False, False, "en")):
                        t = Turn(sp, top, p_ if top else 0.0, probs, garbage=g, content_free=cf, request=req)
                        for sc in ("S1", "S2", "S3", "S4"):
                            for truth in ("de", "fr", "en", None):
                                if sc == "S2" and truth is None:
                                    continue
                                a, b = scenario(prod, t, sc, truth), scenario(port, t, sc, truth)
                                n += 1
                                ka = (a["decision"], a["reply_lang"], tuple(a.get("buttons") or ()), a.get("heard"))
                                kb = (b["decision"], b["reply_lang"], tuple(b.get("buttons") or ()), b.get("heard"))
                                if ka != kb:
                                    diff += 1
                                    if len(ex) < 3:
                                        ex.append((sp, top, p_, g, cf, req, sc, truth, ka, kb))
        check("port of VOICE.md 4.4 == production decide() on a synthetic grid", diff == 0,
              f"{n} decisions, {diff} differ {ex if ex else ''}")
        rng = random.Random(SEED)
        n = diff = 0
        for _ in range(300):
            turns = [(Turn(rng.choice((0.8, 1.5, 2.0, 3.0, 5.0)), tp, pp,
                           {tp: pp, "de": 0.05, "en": 0.03} if tp else {},
                           garbage=rng.random() < 0.05, content_free=rng.random() < 0.1,
                           request=rng.choice((None,) * 18 + ("fr", "en"))), "x", rng.choice(("de", "fr", "en")))
                     for tp, pp in [(rng.choice(tops[:9]), rng.choice((0.5, 0.72, 0.88, 0.93, 0.99)))
                                    for _ in range(rng.randint(2, 6))]]
            lock = rng.choice((None, None, None, "it"))
            la, lb_ = run_session(prod, turns, lock_first=lock), run_session(port, turns, lock_first=lock)
            n += 1
            diff += int([(e["decision"], e["after"], e["new"], e["heard"]) for e in la]
                        != [(e["decision"], e["after"], e["new"], e["heard"]) for e in lb_])
        check("port == production in 300 random multi-turn sessions (sticky state)", diff == 0,
              f"{n} sessions, {diff} differ")

    f = live_text_flags({"top": "de", "p": 0.95, "probs": [["de", 0.95]], "speech_s": 0.9, "decode_lang": "de",
                         "avg_logprob": -0.3, "no_speech_prob": 0.01, "compression_ratio": 1.1,
                         "text": "Parlez-vous anglais ?"})
    check("consented turn: request found, no words kept", f["request"] == "en" and "text" not in f, json.dumps(f))
    f = live_text_flags({"top": "de", "p": 0.95, "probs": [["de", 0.95]], "speech_s": 0.9, "decode_lang": "de",
                         "avg_logprob": -0.3, "no_speech_prob": 0.01, "compression_ratio": 1.1, "text": "Merci."})
    check("consented turn: 'Merci.' is content-free (G3)", f["content_free"] is True, json.dumps(f))

    with tempfile.TemporaryDirectory() as td:
        q = Path(td) / "x.jsonl"
        q.write_text('{"a": 1}\n{"a": 2}\n{"a": 3, "b"', encoding="utf-8")
        check("crop cache: a cut last line is skipped", len(jsonl(q)) == 2)
        q.write_text('{"a": 1}\n{"a"\n{"a": 3}\n', encoding="utf-8")
        try:
            jsonl(q)
            check("crop cache: a bad line inside is an error", False)
        except json.JSONDecodeError:
            check("crop cache: a bad line inside is an error", True)
    print(f"selftest: {'all passed' if not fails else str(len(fails)) + ' failed: ' + ', '.join(fails)}")
    if fails:
        raise SystemExit(1)


# ============================================================================================ main
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("assemble", help="build eval_manifest.jsonl (splits, blocks, licences)")
    sub.add_parser("calibrate", help="thresholds on DEV only -> eval_calibration.json")
    sub.add_parser("selftest", help="checks without a model or a server (Wilson, rule port vs production, cache)")
    m = sub.add_parser("measure", help="VAD + Whisper on every test crop (resumable)")
    m.add_argument("--threads", type=int, default=int(os.environ.get("HEMY_VOICE_THREADS", "8")))
    m.add_argument("--blocks", default="", help="only these blocks, e.g. T-A,T-B,T-C")
    m.add_argument("--live", action="store_true", help=f"also T-G from {LIVE_DIR}")
    m.add_argument("--limit", type=int, default=0, help="at most N crops (0 = all)")
    m.add_argument("--max-minutes", type=float, default=0)
    m.add_argument("--min-mem-mb", type=int, default=1800, help="refuse to start below this MemAvailable")
    m.add_argument("--stop-mem-mb", type=int, default=400, help="stop when MemAvailable falls below this")
    m.add_argument("--hotel-first", action="store_true",
                   help="crops of de/fr/it/en and Swiss German speakers before every other language")
    m.add_argument("--dry-run", action="store_true", help="print the work list (after VAD) and stop; no model")
    r = sub.add_parser("report", help="decisions, scenarios, sessions, metrics -> voice.json")
    r.add_argument("--rule", choices=("auto", "builder", "port"), default="auto")
    r.add_argument("--judge", choices=("cached", "off"), default="cached",
                   help="Apertus judge answers for audio turns that only mention a language: from eval_explicit.json")
    r.add_argument("--sessions", type=int, default=400, help="random code-switching sessions per pattern")
    e = sub.add_parser("explicit", help="E4: request patterns, then patterns + Apertus judge")
    e.add_argument("--judge", choices=("live", "off"), default="live")
    e.add_argument("--audio-transcripts", action="store_true",
                   help="also judge the test transcripts that mention a language without a request pattern")
    e.add_argument("--audio-only", action="store_true",
                   help="only judge new test transcripts (keeps the E4 lines and answers; no repeated calls)")
    lt = sub.add_parser("latency", help="E2: HTTP turns against a running voice service")
    lt.add_argument("--base", default="http://127.0.0.1:8043/api/voice")
    lt.add_argument("--turns", type=int, default=30)
    lt.add_argument("--replies", type=int, default=0,
                    help="/reply calls (default 0: they reach the live server's porter and Apertus)")
    lt.add_argument("--tts", type=int, default=20)
    lt.add_argument("--only", choices=("all", "tts"), default="all", help="tts: redo the /tts calls, keep /listen")
    a = ap.parse_args()
    if a.cmd == "assemble":
        assemble(a)
    elif a.cmd == "calibrate":
        calibrate(a)
    elif a.cmd == "measure":
        measure(a)
    elif a.cmd == "report":
        report(a)
    elif a.cmd == "explicit":
        explicit_cmd(a)
    elif a.cmd == "latency":
        latency_cmd(a)
    elif a.cmd == "selftest":
        selftest(a)


if __name__ == "__main__":
    main()
