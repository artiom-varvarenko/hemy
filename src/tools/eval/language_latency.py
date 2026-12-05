#!/usr/bin/env python3
"""Language fairness and latency of Hemy's porter (the Apertus jobs). Eval role "language_latency",
team SPARK, Hack Apertus Basel, Fri 4 Dec 2026.

What it measures (docs/eval/language_latency.md explains the numbers):
  listener  free answers in EN, DE, FR, IT, Swiss German (+ Romansh, Spanish, Russian, Ukrainian samples) across
            kinds (clean, speech-to-text noise, ordinal, multi-item, self-correction, "I don't know", no match)
            -> porter.label_answer, exactly as hemy/engine.py calls it (real options in screen order, no "I don't
            know" button, screen language as lang). A subset also goes through porter.screen_remark first, as in
            production, to count false hand-overs (HUMAN) and false skips on ordinary answers.
            Accuracy, NONE precision/recall and the DANGEROUS error (an option the guest did not name) per
            language, with Wilson 95% intervals. The same items through the replay porter (code rules only).
  phrase    10 templates x 4 languages -> porter.phrase_question; independent checks: language (py3langid +
            the porter's word lists), polite form (Sie / vous / Lei), no option leaked, no new number, length,
            one question; the engine's own re-check decides what the guest sees. 20 are spot-read by hand
            (src/data/eval/language_latency/spot_read.yaml).
  latency   wall time of every porter job (choose, phrase, label, screen, say, answer_info), >= 20 calls each,
            plus the server's own compute time (llama.cpp timings) to separate queueing behind other users of
            the single slot.
  session   full lost-key sessions over HTTP on our own server (port 8034, live mode, isolated data and state).

Not a blind test: the author (an AI agent, author_tool: claude) read the prompts and code before writing the
items. The corpus is in src/data/eval/language_latency/listener_corpus.yaml.

Usage (from src/):
  ../.venv/bin/python tools/eval/language_latency.py --seed 34                    # all parts, live
  ../.venv/bin/python tools/eval/language_latency.py --parts listener,phrase      # some parts
  ../.venv/bin/python tools/eval/language_latency.py --replay                     # no model at all (code rules)
  ../.venv/bin/python tools/eval/language_latency.py --aggregate RUN_DIR          # rebuild JSON + MD, no calls
Environment: LLM_BASE_URL (default http://127.0.0.1:18080/v1), LLM_NAME (apertus), LLM_API_KEY.
Isolation: HEMY_DATA / HEMY_STATE point into src/data/eval/tmp-language_latency/ (a hotel generated with
tools/gen_hotel.py --seed <seed>); src/hotel and the demo state are never touched.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import math
import os
import random
import re
import shutil
import sqlite3
import statistics
import subprocess
import sys
import time
import types
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

SRC = Path(__file__).resolve().parents[2]            # .../hemy/src
REPO = SRC.parent                                      # .../hemy
SECTION = "language_latency"
DATA_DIR = SRC / "data" / "eval" / SECTION
TMP = SRC / "data" / "eval" / f"tmp-{SECTION}"
HOTEL = TMP / "hotel"
CORPUS = DATA_DIR / "listener_corpus.yaml"
SPOT = DATA_DIR / "spot_read.yaml"
RESULT_JSON = REPO / "pitch" / "data" / "results" / f"{SECTION}.json"
RESULT_MD = REPO / "docs" / "eval" / f"{SECTION}.md"
PORT = 8034
VENV_PY = REPO / ".venv" / "bin" / "python"

LANG_ORDER = ["en", "de", "fr", "it", "gsw", "rm", "es", "ru", "uk"]
MAIN5 = ["en", "de", "fr", "it", "gsw"]
LANG_NAME = {"en": "English", "de": "German", "fr": "French", "it": "Italian", "gsw": "Swiss German",
             "rm": "Romansh", "es": "Spanish", "ru": "Russian", "uk": "Ukrainian"}
KIND_ORDER = ["clean", "messy", "ordinal", "multi", "correction", "dont_know", "no_match"]
PHRASE_TEMPLATES = ["minibar_drink", "bar_count", "restaurant_dish", "room_service_time", "charges_where",
                    "taxi_destination", "hemy_topic", "card_type", "checkout_day", "party"]
SCREEN_LANGS = ["en", "de", "fr", "it"]


def now_iso() -> str:
    return datetime.now().astimezone().replace(microsecond=0).isoformat()


# ============================================================================================ environment
def prepare_env(seed: int, replay: bool) -> None:
    """Isolated hotel copy + state, set BEFORE importing hemy (hemy.porter builds a porter at import)."""
    if not (HOTEL / "pms.json").exists():
        HOTEL.mkdir(parents=True, exist_ok=True)
        subprocess.run([str(VENV_PY), str(SRC / "tools" / "gen_hotel.py"), "--seed", str(seed), "--rooms", "40",
                        "--out", str(HOTEL)], check=True, cwd=str(SRC))
    for name in ("catalog.yaml", "info.yaml"):   # read-only copies of the porter's/backend's static files
        if not (HOTEL / name).exists():
            shutil.copy2(SRC / "hotel" / name, HOTEL / name)
    (TMP / "state").mkdir(parents=True, exist_ok=True)
    os.environ["HEMY_DATA"] = str(HOTEL)
    os.environ["HEMY_STATE"] = str(TMP / "state")
    os.environ["HEMY_MODE"] = "replay" if replay else "live"
    os.environ.setdefault("LLM_BASE_URL", "http://127.0.0.1:18080/v1")
    os.environ.setdefault("LLM_NAME", "apertus")
    os.environ.setdefault("LLM_API_KEY", "none")
    sys.path.insert(0, str(SRC))


# ============================================================================================ statistics
def wilson(k: int, n: int, z: float = 1.959964) -> list:
    if n <= 0:
        return [None, None]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def rate(k: int, n: int) -> dict:
    return {"k": int(k), "n": int(n), "rate": round(k / n, 4) if n else None, "ci95": wilson(k, n)}


def pct(r: dict) -> str:
    if not r or not r.get("n"):
        return "n/a"
    lo, hi = r["ci95"]
    return f"{r['k']}/{r['n']} = {100 * r['rate']:.0f}% [{100 * lo:.0f}–{100 * hi:.0f}]"


def quant(xs: list) -> dict:
    xs = sorted(float(x) for x in xs if x is not None)
    if not xs:
        return {"n": 0}

    def q(p):   # linear interpolation between closest ranks (inclusive)
        if len(xs) == 1:
            return xs[0]
        pos = (len(xs) - 1) * p
        lo = math.floor(pos)
        hi = min(lo + 1, len(xs) - 1)
        return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)
    return {"n": len(xs), "median": round(q(0.5)), "p90": round(q(0.9)), "max": round(xs[-1]),
            "min": round(xs[0]), "mean": round(statistics.fmean(xs))}


def sha(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()[:16]
    except OSError:
        return None


# ============================================================================================ instrumentation
class Meter:
    """Wraps one live Porter's LLM client (instance attributes only; hemy/*.py stay untouched): counts generation
    calls, captures each LLMResult (raw model text, first-token alternatives) and llama.cpp's server timings."""

    def __init__(self, porter, max_calls: int):
        self.porter = porter
        self.max_calls = max_calls
        self.gen_calls = 0
        self.http: list[dict] = []
        self.results: list[tuple] = []
        self.events: list[dict] = []
        self._mark_r = 0
        self._mark_h = 0
        self._mark_e = 0
        porter.on_event = lambda ev: self.events.append(dict(ev))
        llm = porter.llm
        if llm is None:
            return
        orig_post, orig_chat, orig_json = llm._post, llm.chat, llm.json

        async def _post(url, body):
            gen = url.endswith("/chat/completions") or url.endswith("/completion")
            if gen:
                self.gen_calls += 1
            t0 = time.perf_counter()
            r = await orig_post(url, body)
            rec = {"t": now_iso(), "endpoint": url.rsplit("/", 1)[-1], "gen": gen, "status": r.status_code,
                   "ms": int((time.perf_counter() - t0) * 1000)}
            try:
                tm = r.json().get("timings") if gen and r.status_code == 200 else None
            except Exception:  # noqa: BLE001
                tm = None
            if tm:
                rec["prompt_n"] = tm.get("prompt_n")
                rec["prompt_ms"] = round(float(tm.get("prompt_ms") or 0), 1)
                rec["predicted_n"] = tm.get("predicted_n")
                rec["predicted_ms"] = round(float(tm.get("predicted_ms") or 0), 1)
            self.http.append(rec)
            return r

        async def chat(messages, **kw):
            res = await orig_chat(messages, **kw)
            self.results.append(("chat", kw.get("job"), res))
            return res

        async def json_(messages, schema, **kw):
            res = await orig_json(messages, schema, **kw)
            self.results.append(("json", kw.get("job"), res))
            return res
        llm._post, llm.chat, llm.json = _post, chat, json_

    def begin(self):
        self._mark_r, self._mark_h, self._mark_e = len(self.results), len(self.http), len(self.events)

    def end(self) -> dict:
        res = self.results[self._mark_r:]
        http = self.http[self._mark_h:]
        ev = self.events[self._mark_e:]
        gen = [h for h in http if h["gen"]]
        compute = sum((h.get("prompt_ms") or 0) + (h.get("predicted_ms") or 0) for h in gen) if gen else None
        last = res[-1][2] if res else None
        return {"llm_called": bool(gen), "gen_calls": len(gen), "http_ms": sum(h["ms"] for h in http) if http else 0,
                "compute_ms": round(compute, 1) if compute is not None else None,
                "prompt_n": sum(h.get("prompt_n") or 0 for h in gen) if gen else None,
                "predicted_n": sum(h.get("predicted_n") or 0 for h in gen) if gen else None,
                "raw": (last.text if last is not None else None), "llm_ok": (last.ok if last is not None else None),
                "llm_error": (last.error if last is not None else None),
                "top": (last.top if last is not None else []), "event": ev[-1] if ev else None}

    def budget_left(self) -> int:
        return self.max_calls - self.gen_calls


class Slot:
    """Waits (bounded) for the single llama.cpp slot to be idle before a timed call, and says whether it was busy."""

    def __init__(self, base_url: str, enabled: bool, max_wait_s: float = 20.0):
        root = base_url.rstrip("/")
        self.url = (root[:-3] if root.endswith("/v1") else root) + "/slots"
        self.enabled = enabled
        self.max_wait_s = max_wait_s
        self.client = None

    async def wait(self) -> dict:
        if not self.enabled:
            return {"slot_was_busy": False, "waited_ms": 0, "wait_timed_out": False}
        import httpx
        if self.client is None:
            self.client = httpx.AsyncClient(timeout=2.0)
        t0 = time.perf_counter()
        busy_seen, timed_out = False, False
        while True:
            try:
                r = await self.client.get(self.url)
                busy = any(s.get("is_processing") for s in r.json())
            except Exception:  # noqa: BLE001
                busy = False
            if not busy:
                break
            busy_seen = True
            if time.perf_counter() - t0 > self.max_wait_s:
                timed_out = True
                break
            await asyncio.sleep(0.15)
        return {"slot_was_busy": busy_seen, "waited_ms": int((time.perf_counter() - t0) * 1000),
                "wait_timed_out": timed_out}

    async def aclose(self):
        if self.client is not None:
            await self.client.aclose()


async def timed(meter: Meter | None, slot: Slot, coro_fn):
    w = await slot.wait()
    if meter:
        meter.begin()
    t0 = time.perf_counter()
    out = await coro_fn()
    wall = int((time.perf_counter() - t0) * 1000)
    m = meter.end() if meter else {"llm_called": False, "gen_calls": 0}
    return out, {"wall_ms": wall, **w, **m, "t": now_iso()}


# ============================================================================================ listener
def load_corpus() -> dict:
    import yaml
    return yaml.safe_load(CORPUS.read_text(encoding="utf-8"))


def finetune_overlap(items: list) -> dict:
    from hemy.i18n import fold
    out = {}
    sets = {}
    for sp in ("train", "valid", "test"):
        p = SRC / "data" / "finetune" / "structured" / f"label_{sp}.jsonl"
        s = set()
        if p.exists():
            for line in p.open(encoding="utf-8"):
                try:
                    s.add(fold(json.loads(line).get("free_text") or "").strip(" .!?"))
                except Exception:  # noqa: BLE001
                    pass
        sets[sp] = s
    for it in items:
        f = fold(it["said"]).strip(" .!?")
        out[it["id"]] = [sp for sp, s in sets.items() if f in s]
    return out


def build_question(item: dict, setups: dict, bank, seed: int) -> dict:
    from hemy.i18n import value_label
    st = setups[item["setup"]]
    rng = random.Random(f"{seed}:{item['id']}")
    values = list(st["options"])
    if st.get("layout", "shuffle") == "shuffle":
        rng.shuffle(values)
    screen = item["screen"]
    options = [{"id": chr(ord("a") + j), "label": value_label(v, screen)} for j, v in enumerate(values)]
    vid = {v: o["id"] for v, o in zip(values, options)}
    e = item.get("expect")
    if isinstance(e, dict):
        exp_value = values[int(e["pos"]) - 1]
    else:
        exp_value = e
    expected_id = vid.get(exp_value) if exp_value is not None else None
    meant = item.get("meant")
    meant_values = list(meant) if meant is not None else ([exp_value] if exp_value is not None else [])
    accept_ids = {expected_id} | {vid[v] for v in (item.get("accept") or [])}
    question = bank.templates[st["template"]].text[screen]
    return {"question": question, "options": options, "values": values, "expected_id": expected_id,
            "expected_value": exp_value, "meant_ids": sorted(vid[v] for v in meant_values),
            "accept_ids": sorted(x for x in accept_ids if x is not None), "accept_none": None in accept_ids,
            "retracted_id": vid.get(item.get("retracted")) if item.get("retracted") else None,
            "template": st["template"]}


def p_of_letter(top: list, letter: str | None) -> float | None:
    if not letter or not top:
        return None
    return round(sum(float(x.get("p") or 0) for x in top if (x.get("token") or "").strip().upper() == letter), 4)


async def run_listener(porter, replay_porter, meter, slot, seed: int, out_dir: Path, args) -> list:
    from hemy import prompts as P
    from hemy.questions import QuestionBank
    corpus = load_corpus()
    bank = QuestionBank()
    items = corpus["items"]
    overlap = finetune_overlap(items)
    order = list(items)
    random.Random(seed).shuffle(order)   # language is not confounded with the time of the run (server load)
    rows = []
    for it in order:
        q = build_question(it, corpus["setups"], bank, seed)
        if meter and meter.budget_left() < 2:
            print("  budget exhausted, listener stopped", flush=True)
            break
        row = {"id": it["id"], "lang": it["lang"], "screen": it["screen"], "kind": it["kind"], "said": it["said"],
               "setup": it["setup"], "template": q["template"], "question": q["question"],
               "options": q["options"], "values": q["values"], "expected_id": q["expected_id"],
               "expected_value": q["expected_value"], "meant_ids": q["meant_ids"], "accept_ids": q["accept_ids"],
               "accept_none": q["accept_none"], "retracted_id": q["retracted_id"],
               "ft_overlap": overlap.get(it["id"], []), "author_tool": corpus.get("author_tool", "claude")}
        if it.get("screen_check"):   # production order: the engine screens a free answer before labelling it
            scr, tm = await timed(meter, slot, lambda: porter.screen_remark(it["said"], it["screen"]))
            row["screen_result"] = scr
            row["screen_timing"] = tm
        lab, tm = await timed(meter, slot, lambda: porter.label_answer(q["question"], q["options"], it["said"],
                                                                       it["screen"]))
        row["porter"] = lab
        row["label_timing"] = {k: v for k, v in tm.items() if k != "top"}
        raw = tm.get("raw")
        model_idx = P.parse_label(raw, len(q["options"])) if raw is not None else None
        row["model_called"] = bool(tm.get("llm_called"))
        row["model_raw"] = raw
        row["model_id"] = P.letter_to_option_id(q["options"], model_idx) if model_idx is not None else None
        row["model_p"] = p_of_letter(tm.get("top") or [], P.LETTERS[model_idx] if model_idx is not None else None)
        row["model_top"] = tm.get("top") or []
        rep = await replay_porter.label_answer(q["question"], q["options"], it["said"], it["screen"])
        row["replay"] = rep
        rows.append(row)
        print(f"  {it['id']:<18} exp={q['expected_id']} porter={lab.get('option_id')} model={row['model_id']} "
              f"raw={raw!r} {tm['wall_ms']}ms", flush=True)
    write_jsonl(out_dir / "listener.jsonl", rows)
    rem = []
    for r in corpus.get("remarks") or []:
        if meter and meter.budget_left() < 1:
            break
        scr, tm = await timed(meter, slot, lambda: porter.screen_remark(r["said"], r["screen"]))
        rem.append({**r, "porter": scr, "timing": {k: v for k, v in tm.items() if k != "top"}, "raw": tm.get("raw")})
        print(f"  remark {r['id']:<14} -> {scr.get('lower_to')} {scr.get('remark')} ({tm['wall_ms']} ms)", flush=True)
    write_jsonl(out_dir / "remarks.jsonl", rem)
    return rows


# ============================================================================================ phrase
_INFORMAL = {
    "de": re.compile(r"\b(du|dich|dir|dein|deine|deinen|deinem|deiner|deines|hast|bist|willst|kannst)\b", re.I),
    "fr": re.compile(r"\b(tu|toi|ton|ta|tes|te)\b|\bt'|-tu\b", re.I),
    "it": re.compile(r"\b(tu|ti|tuo|tua|tuoi|tue|hai|vuoi|puoi|sai)\b", re.I),
}
_FORMAL = {
    "de": re.compile(r"\b(Sie|Ihnen|Ihr|Ihre|Ihren|Ihrem|Ihrer|Ihres)\b"),
    "fr": re.compile(r"\b(vous|votre|vos)\b", re.I),
    "it": re.compile(r"\b(Lei|La|Le|Sua|Suo|Sue|Suoi)\b"),
}


def polite_check(text: str, lang: str) -> tuple[bool, str]:
    """de/fr: no du/tu form and a Sie/vous marker. it: no tu form (the Lei form is often only in the verb, e.g.
    'In quale giorno parte?', so an explicit Lei/Sua is reported but not required). en: no T-V distinction."""
    if lang == "en":
        return True, "n/a (en)"
    if _INFORMAL[lang].search(text or ""):
        return False, "informal form: " + _INFORMAL[lang].search(text).group(0)
    if lang == "it":
        return True, "ok (explicit Lei/Sua)" if _FORMAL["it"].search(text or "") else "ok (Lei form implicit or impersonal)"
    if not _FORMAL[lang].search(text or ""):
        return False, "no formal marker"
    return True, "ok"


def leak_terms() -> list[str]:
    """Every option label a question could leak: catalog values and option ids in 4 languages, weekdays, months."""
    import yaml
    from hemy import i18n
    from hemy.i18n import fold, value_label
    cat = yaml.safe_load((HOTEL / "catalog.yaml").read_text(encoding="utf-8")) or {}
    vals = set()
    for key in ("minibar", "bar", "restaurant", "room_service", "channels", "card_types", "special_requests",
                "price_bands", "arrival_windows", "request_kinds", "hemy_topics"):
        vals.update(str(v) for v in cat.get(key) or [])
    vals.update(k for k in i18n.ID_LABELS if not k.startswith(("n:",)) and k not in ("yes", "no", "other"))
    terms = set()
    for v in vals:
        for lg in SCREEN_LANGS:
            try:
                lab = value_label(v, lg)
            except Exception:  # noqa: BLE001
                continue
            for cand in (lab, re.sub(r"\(.*?\)", "", lab)):
                f = fold(cand).strip(" .")
                if len(f) >= 4:
                    terms.add(f)
    for lg in SCREEN_LANGS:
        terms.update(fold(w) for w in i18n._WEEKDAYS[lg] + i18n._MONTHS[lg] if len(w) >= 4)
    return sorted(terms)


def leak_check(text: str, ref_all: str, terms: list[str]) -> list[str]:
    from hemy.i18n import fold
    f = " " + re.sub(r"[^\w\s]", " ", fold(text)) + " "
    r = " " + re.sub(r"[^\w\s]", " ", fold(ref_all)) + " "
    hits = []
    for t in terms:
        tt = " " + re.sub(r"[^\w\s]", " ", t) + " "
        tt = re.sub(r"\s+", " ", tt)
        if tt.strip() and tt in re.sub(r"\s+", " ", f) and tt not in re.sub(r"\s+", " ", r):
            hits.append(t)
    return hits


class LangID:
    def __init__(self):
        try:
            import py3langid.langid as L
            self.ident = L.LanguageIdentifier.from_model_file(L.MODEL_FILE, norm_probs=True)
            self.ident.set_languages(["en", "de", "fr", "it", "es", "pt", "nl", "ro", "ca"])
        except Exception as e:  # noqa: BLE001
            print("py3langid unavailable:", e)
            self.ident = None

    def __call__(self, text: str):
        if not self.ident or not text:
            return None, None
        lg, p = self.ident.classify(text)
        return lg, round(float(p), 4)


def phrase_checks(text: str, lang: str, template: dict, porter, langid, terms, engine_ok_fn) -> dict:
    from hemy import prompts as P
    from hemy.porter import is_lang
    ref = P.template_text(template, lang)
    ref_all = " ".join(str(v) for v in (template.get("text") or {}).values())
    lg, lp = langid(text)
    pol_ok, pol_why = polite_check(text, lang)
    leaks = leak_check(text, ref_all, terms)
    new_nums = sorted(set(re.findall(r"\d+", text or "")) - set(re.findall(r"\d+", ref_all)))
    ratio = round(len(text) / max(1, len(ref)), 2) if text else 0.0
    length_ok = bool(text) and len(text) <= 170 and 0.5 <= ratio <= 1.8
    one_q = bool(text) and text.rstrip().endswith("?") and text.count("?") == 1
    p_ok, p_why = porter.phrase_ok(text, template, lang, {"family": template.get("family")}) if text else (False, "empty")
    return {"text": text, "langid": lg, "langid_p": lp, "lang_ok": lg == lang, "porter_is_lang": is_lang(text, lang),
            "polite_ok": pol_ok, "polite_why": pol_why, "leaks": leaks, "new_numbers": new_nums,
            "no_leak": not leaks and not new_nums, "chars": len(text or ""), "ref_chars": len(ref),
            "ratio": ratio, "length_ok": length_ok, "one_question": one_q,
            "identical_to_reference": (text or "").strip() == ref.strip(),
            "porter_phrase_ok": p_ok, "porter_phrase_why": p_why,
            "engine_ok": engine_ok_fn(text, ref, lang) if text else False}


def engine_checker(hotel):
    """The backend's own re-check of a phrased question (engine.LostKeyEngine._phrase_ok), with labels=[] (the
    option labels of a concrete session are not known here; the catalog-name check still runs)."""
    from hemy.engine import LostKeyEngine
    fake = types.SimpleNamespace(hotel=hotel, _NAME_LISTS=LostKeyEngine._NAME_LISTS)
    fake._catalog_names = types.MethodType(LostKeyEngine._catalog_names, fake)

    def ok(text, base_text, lang):
        try:
            return bool(LostKeyEngine._phrase_ok(fake, text, base_text, [], "", lang))
        except Exception:  # noqa: BLE001
            return False
    return ok


async def run_phrase(porter, meter, slot, seed: int, out_dir: Path) -> list:
    from hemy.porter import clean_output
    from hemy.questions import QuestionBank
    from hemy.store import HotelData
    bank = QuestionBank()
    hotel = HotelData(HOTEL)
    eng_ok = engine_checker(hotel)
    langid = LangID()
    terms = leak_terms()
    jobs = [(t, lg) for t in PHRASE_TEMPLATES for lg in SCREEN_LANGS]
    random.Random(seed + 1).shuffle(jobs)
    rows = []
    for tid, lang in jobs:
        if meter and meter.budget_left() < 1:
            print("  budget exhausted, phrase stopped", flush=True)
            break
        tpl = bank.templates[tid].public()
        slots = {"family": tpl["family"]}
        out, tm = await timed(meter, slot, lambda: porter.phrase_question(tpl, lang, slots))
        raw_clean = clean_output(tm.get("raw") or "", one_line=True) if tm.get("raw") else ""
        ref = tpl["text"].get(lang) or tpl["text"]["en"]
        final = phrase_checks(out, lang, tpl, porter, langid, terms, eng_ok)
        guest_sees = out if final["engine_ok"] else ref
        row = {"template": tid, "lang": lang, "reference": ref, "porter_out": out, "guest_sees": guest_sees,
               "model_raw": tm.get("raw"), "model_clean": raw_clean,
               "model_used": bool(raw_clean) and out == raw_clean and final["engine_ok"],
               "final": phrase_checks(guest_sees, lang, tpl, porter, langid, terms, eng_ok),
               "model": phrase_checks(raw_clean, lang, tpl, porter, langid, terms, eng_ok) if raw_clean else None,
               "timing": {k: v for k, v in tm.items() if k not in ("top", "raw")}}
        rows.append(row)
        print(f"  {tid:<18} {lang} {tm['wall_ms']:>5} ms  used={row['model_used']}  {guest_sees}", flush=True)
    write_jsonl(out_dir / "phrase.jsonl", rows)
    # the 20 rows to spot-read by hand: 5 per language, model phrasings first (they differ from the reference)
    rng = random.Random(seed + 2)
    sel = []
    for lg in SCREEN_LANGS:
        pool = [r for r in rows if r["lang"] == lg]
        rng.shuffle(pool)
        pool.sort(key=lambda r: (r["final"]["identical_to_reference"], not r["model_used"]))
        sel += [{"template": r["template"], "lang": lg, "guest_sees": r["guest_sees"], "reference": r["reference"],
                 "model_raw": r["model_raw"]} for r in pool[:5]]
    (out_dir / "phrase_spot_selection.json").write_text(json.dumps(sel, ensure_ascii=False, indent=1), encoding="utf-8")
    return rows


# ============================================================================================ latency: choose, say, info
def choose_contexts(seed: int, n: int) -> list:
    from hemy.config import HotelClock, hotel_night
    from hemy.questions import Ctx, QuestionBank, is_solo
    from hemy.store import HotelData
    hotel = HotelData(HOTEL)
    bank = QuestionBank()
    ctx = Ctx(hotel, HotelClock(0).now())
    rng = random.Random(seed + 3)
    stays = list(hotel.in_house())
    rng.shuffle(stays)
    remarks_pool = [("I didn't go to the bar", "bar"), ("Ich war nicht im Restaurant", "restaurant"),
                    ("je n'ai rien pris dans le minibar", "minibar"), ("non ho chiesto niente alla reception", None),
                    ("I never talked to Hemy at check-in", "hemy")]
    out = []
    for i, s in enumerate(stays * 3):
        if len(out) >= n:
            break
        logs = hotel.logs_for(s)
        asked = []
        if i >= len(stays):   # second pass: a session already under way (one or two templates asked)
            first = bank.eligible_candidates(s, logs, set(), [], ctx)
            asked = [c.template.id for c in first[: 1 + (i // len(stays))]]
        cands = bank.eligible_candidates(s, logs, set(asked), [], ctx, session_asked=set(asked))
        if not cands:
            continue
        best = cands[0].info_bits
        top = [c for c in cands[:4] if c.info_bits >= 0.6 * best] or cands[:1]   # as engine._choose
        if len(top) < 2:
            continue
        rem = []
        if len(out) % 3 == 0:
            r = remarks_pool[(len(out) // 3) % len(remarks_pool)]
            rem = [r[0]]
        arr = s.get("arrival")
        ni = (hotel_night(ctx.now).toordinal() - datetime.fromisoformat(arr).date().toordinal() + 1) if arr else 1
        context = {"lang": s.get("lang") or "en", "solo": is_solo(s), "adults": int(s.get("adults") or 1),
                   "children": int(s.get("children") or 0), "nights": int(s.get("nights") or 1),
                   "night_index": max(1, ni), "families_available": sorted({c.template.family for c in cands}),
                   "remarks": rem, "asked": asked}
        eligible = [{"id": c.template.id, "family": c.template.family, "info_bits": round(c.info_bits, 2),
                     "summary": c.template.summary} for c in top]
        out.append({"room": s["room"], "context": context, "eligible": eligible})
    return out


SAY_KINDS = ["greet", "explain", "calm", "granted_full", "granted_limited"]

INFO_QUESTIONS = [
    ("en", "What time is breakfast tomorrow?"), ("en", "Is there a gym in the hotel?"),
    ("en", "How do I get to the airport from here?"), ("en", "Can I leave my luggage after check-out?"),
    ("en", "What's the wifi password?"),
    ("de", "Bis wann ist die Bar heute offen?"), ("de", "Wo kann ich mein Auto parkieren?"),
    ("de", "Wann muss ich auschecken?"), ("de", "Gibt es einen Wäscheservice?"),
    ("de", "Was kann man in Basel anschauen?"),
    ("fr", "À quelle heure ferme le restaurant ?"), ("fr", "Est-ce que je peux partir plus tard demain ?"),
    ("fr", "Où est servi le petit-déjeuner ?"), ("fr", "Y a-t-il un sauna ?"),
    ("fr", "Pouvez-vous m'appeler un taxi pour 7 heures ?"),
    ("it", "A che ora apre la colazione?"), ("it", "Qual è la password del wifi?"),
    ("it", "C'è un parcheggio?"), ("it", "Fino a che ora posso lasciare la camera?"),
    ("it", "Mi può svegliare alle 6:30 domani?"),
]


async def run_latency(porter, meter, slot, seed: int, out_dir: Path, n_each: int) -> dict:
    from hemy.config import HotelClock, full_key_until, limited_key_until
    from hemy.i18n import until_text
    from datetime import date
    rows = {"choose": [], "say": [], "info": []}
    for c in choose_contexts(seed, n_each):
        if meter and meter.budget_left() < 1:
            break
        res, tm = await timed(meter, slot, lambda: porter.choose_question(c["context"], c["eligible"]))
        ids = {e["id"] for e in c["eligible"]}
        skip_fams = set()
        from hemy.porter import skipped_families
        skip_fams = skipped_families(c["context"]["remarks"])
        fam = next((e["family"] for e in c["eligible"] if e["id"] == res.get("id")), None)
        rows["choose"].append({**c, "result": res, "valid": res.get("id") in ids,
                               "respects_remark": fam not in skip_fams if skip_fams else None,
                               "timing": {k: v for k, v in tm.items() if k not in ("top",)}})
        print(f"  choose {c['room']} -> {res.get('id')} {tm['wall_ms']} ms", flush=True)
    now = HotelClock(0).now()
    dep = date.fromordinal(now.date().toordinal() + 2)
    for kind in SAY_KINDS:
        for lang in SCREEN_LANGS:
            if meter and meter.budget_left() < 1:
                break
            slots = {}
            if kind == "granted_full":
                slots = {"room": "214", "until": until_text(full_key_until(dep, now), lang, with_date=True)}
            elif kind == "granted_limited":
                slots = {"room": "214", "until": until_text(limited_key_until(now, dep), lang, with_date=False)}
            porter._say_cache.clear()
            from hemy import prompts as P
            base = P.say_template(kind, lang, slots)
            out, tm = await timed(meter, slot, lambda: porter.say(kind, lang, slots))
            rows["say"].append({"kind": kind, "lang": lang, "slots": slots, "out": out, "template": base,
                                "model_used": out != base, "timing": {k: v for k, v in tm.items() if k != "top"}})
            print(f"  say {kind}/{lang} {tm['wall_ms']} ms used={out != base}", flush=True)
    for lang, q in INFO_QUESTIONS[:max(n_each, 20)]:
        if meter and meter.budget_left() < 1:
            break
        out, tm = await timed(meter, slot, lambda: porter.answer_info(q, lang, "214"))
        ev = tm.get("event") or {}
        rows["info"].append({"lang": lang, "question": q, "result": out, "model_ok": ev.get("ok"),
                             "timing": {k: v for k, v in tm.items() if k != "top"}})
        print(f"  info {lang} {tm['wall_ms']} ms ok={ev.get('ok')} topic={out.get('topic')}", flush=True)
    for k, v in rows.items():
        write_jsonl(out_dir / f"{k}.jsonl", v)
    return rows


# ============================================================================================ sessions over HTTP
def session_rooms(seed: int, n: int) -> list:
    from hemy.config import HotelClock
    from hemy.questions import Ctx, QuestionBank
    from hemy.store import HotelData
    hotel = HotelData(HOTEL)
    bank = QuestionBank()
    ctx = Ctx(hotel, HotelClock(0).now())
    scored = []
    for s in hotel.in_house():
        c = bank.eligible_candidates(s, hotel.logs_for(s), set(), [], ctx)
        scored.append((round(sum(x.info_bits for x in c[:6]), 3), len(c), s["room"]))
    scored.sort(reverse=True)
    rng = random.Random(seed + 4)
    rich = [r for _, k, r in scored if k >= 5][: max(n + 2, 6)]
    rng.shuffle(rich)
    return rich


def read_state(state_dir: Path, sid: str) -> dict:
    con = sqlite3.connect(f"file:{state_dir / 'hemy.sqlite'}?mode=ro", uri=True)
    try:
        r = con.execute("SELECT state FROM sessions WHERE sid=?", (sid,)).fetchone()
        return json.loads(r[0]) if r and r[0] else {}
    finally:
        con.close()


async def run_sessions(seed: int, out_dir: Path, plan: list, meter_calls_left: int) -> dict:
    import httpx
    state_dir = TMP / f"state-sessions-{out_dir.name}"
    state_dir.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.update({"HEMY_DATA": str(HOTEL), "HEMY_STATE": str(state_dir), "HEMY_MODE": "live",
                "HEMY_CLOCK_OFFSET_MIN": "0"})
    log_path = out_dir / "server-8034.log"
    logf = log_path.open("w")
    code_hash = {p: sha(SRC / "hemy" / p) for p in ("porter.py", "prompts.py", "engine.py", "llm.py", "questions.py")}
    proc = subprocess.Popen([str(REPO / ".venv" / "bin" / "uvicorn"), "hemy.api:app", "--host", "127.0.0.1",
                             "--port", str(PORT), "--log-level", "warning"], cwd=str(SRC), env=env, stdout=logf,
                            stderr=subprocess.STDOUT)
    (TMP / "server-8034.pid").write_text(str(proc.pid))
    print(f"  server pid {proc.pid} on port {PORT}", flush=True)
    base = f"http://127.0.0.1:{PORT}"
    result = {"pid": proc.pid, "port": PORT, "code_sha256_16": code_hash, "sessions": [], "started": now_iso()}
    rng = random.Random(seed + 5)
    h = None
    try:
        async with httpx.AsyncClient(timeout=60.0) as cl:
            for _ in range(150):
                try:
                    h = (await cl.get(base + "/api/health")).json()
                    if h.get("ok"):
                        break
                except Exception:  # noqa: BLE001
                    pass
                await asyncio.sleep(0.2)
            result["health"] = h
            rooms = session_rooms(seed, len(plan))
            used_calls = 0
            for i, (lang, persona, free_first) in enumerate(plan):
                if used_calls + 15 > meter_calls_left:
                    print("  budget: no more sessions", flush=True)
                    break
                room = rooms[i % len(rooms)]
                rec = {"room": room, "lang": lang, "persona": persona, "free_text_first": free_first, "steps": []}
                t_all = time.perf_counter()
                t0 = time.perf_counter()
                st = (await cl.post(base + "/api/lostkey/start", json={"room": room, "lang": lang})).json()
                rec["steps"].append({"step": "start", "ms": int((time.perf_counter() - t0) * 1000)})
                sid = st["sid"]
                rec["greeting"] = st.get("greeting")
                t0 = time.perf_counter()
                cur = (await cl.get(f"{base}/api/lostkey/{sid}/question")).json()
                rec["steps"].append({"step": "question 1", "ms": int((time.perf_counter() - t0) * 1000)})
                n = 0
                while not cur.get("done"):
                    n += 1
                    stt = read_state(state_dir, sid).get("current") or {}
                    true_ids = stt.get("true_ids") or []
                    real = [o["id"] for o in cur["options"] if o["id"] != "dk"]
                    if persona == "genuine":
                        pick = true_ids[0] if true_ids else "dk"
                    else:   # stranger: a random tap among the real options
                        pick = rng.choice(real)
                    q_rec = {"n": n, "text": cur.get("text"), "family": stt.get("family"), "right": pick in true_ids}
                    rec.setdefault("questions", []).append(q_rec)
                    if free_first and n == 1 and pick != "dk":
                        label = next(o["label"] for o in cur["options"] if o["id"] == pick)
                        said = f"{label}, I think"
                        t0 = time.perf_counter()
                        r = (await cl.post(f"{base}/api/lostkey/{sid}/answer",
                                           json={"qid": cur["qid"], "free_text": said, "response_ms": 6000})).json()
                        rec["steps"].append({"step": f"free text {n}", "ms": int((time.perf_counter() - t0) * 1000)})
                        conf = r.get("confirm")
                        q_rec["free_text"] = said
                        q_rec["listener_proposed"] = conf.get("option_id") if conf else None
                        q_rec["listener_right"] = bool(conf) and conf.get("option_id") == pick
                        if (r.get("next") or {}).get("done"):   # the screen handed the guest over (false HUMAN)
                            q_rec["handed_over_by_screen"] = True
                            cur = r["next"]
                            break
                    t0 = time.perf_counter()
                    r = (await cl.post(f"{base}/api/lostkey/{sid}/answer",
                                       json={"qid": cur["qid"], "option_id": pick, "response_ms": 4000})).json()
                    rec["steps"].append({"step": f"answer {n}", "ms": int((time.perf_counter() - t0) * 1000)})
                    cur = r.get("next") or r
                    if n > 8:
                        break
                rec["wall_ms"] = int((time.perf_counter() - t_all) * 1000)
                rec["system_ms"] = sum(s["ms"] for s in rec["steps"])
                rec["outcome"] = cur.get("outcome")
                rec["n_questions"] = n
                rec["message"] = cur.get("message")
                ev = (await cl.get(base + "/api/events/recent", params={"limit": 500})).json().get("events", [])
                ev = [e for e in ev if isinstance(e.get("data"), dict) and e["data"].get("sid") == sid]
                rec["porter_events"] = [{"job": e["data"].get("job"), "ms": e["data"].get("ms"),
                                         "ok": e["data"].get("ok")} for e in ev if e.get("event") == "porter"]
                rec["question_events"] = [{"n": e["data"].get("n"), "family": e["data"].get("family"),
                                           "text": e["data"].get("text")} for e in ev if e.get("event") == "question"]
                dec = [e["data"] for e in ev if e.get("event") == "decision"]
                rec["decision"] = dec[-1] if dec else None
                rec["llm_jobs"] = dict(Counter(p["job"] for p in rec["porter_events"]))
                used_calls += len(rec["porter_events"])
                result["sessions"].append(rec)
                print(f"  session {persona}/{lang} room {room}: {rec['outcome']} after {n} q, "
                      f"{rec['wall_ms']} ms, jobs {rec['llm_jobs']}", flush=True)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
        logf.close()
        result["stopped"] = now_iso()
        result["exit_code"] = proc.returncode
        print(f"  server pid {proc.pid} stopped (exit {proc.returncode})", flush=True)
    (out_dir / "sessions.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return result


# ============================================================================================ aggregation
def write_jsonl(p: Path, rows: list) -> None:
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def read_jsonl(p: Path) -> list:
    if not p.exists():
        return []
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def listener_metrics(rows: list, pred_key: str) -> dict:
    """pred_key: 'porter' (final), 'model' (Apertus alone, raw letter), 'replay' (code rules only)."""
    def pred(r):
        if pred_key == "porter":
            return (r.get("porter") or {}).get("option_id")
        if pred_key == "replay":
            return (r.get("replay") or {}).get("option_id")
        return r.get("model_id")
    rs = [r for r in rows if pred_key != "model" or r.get("model_called")]
    n = len(rs)
    strict = sum(1 for r in rs if pred(r) == r["expected_id"])
    lenient = sum(1 for r in rs if (pred(r) is None and r.get("accept_none")) or (pred(r) is not None and pred(r) in r["accept_ids"]))
    dangerous = sum(1 for r in rs if pred(r) is not None and pred(r) not in r["meant_ids"])
    none_pred = [r for r in rs if pred(r) is None]
    none_true = [r for r in rs if r["expected_id"] is None]
    opt_true = [r for r in rs if r["expected_id"] is not None]
    return {"n": n, "accuracy": rate(strict, n), "accuracy_lenient": rate(lenient, n),
            "dangerous": rate(dangerous, n),
            "none_precision": rate(sum(1 for r in none_pred if r["expected_id"] is None), len(none_pred)),
            "none_recall": rate(sum(1 for r in none_true if pred(r) is None), len(none_true)),
            "option_recall": rate(sum(1 for r in opt_true if pred(r) == r["expected_id"]), len(opt_true))}


def fisher_p(a: int, b: int, c: int, d: int) -> float:
    """Two-sided Fisher exact test on [[a, b], [c, d]] (rows: groups, columns: right / not right)."""
    from math import comb
    n1, n2, k = a + b, c + d, a + c
    tot = comb(n1 + n2, k)
    def p(x):
        return comb(n1, x) * comb(n2, k - x) / tot
    p0 = p(a)
    return round(min(1.0, sum(p(x) for x in range(max(0, k - n2), min(k, n1) + 1) if p(x) <= p0 * (1 + 1e-9))), 4)


def aggregate(run_dir: Path, meta: dict) -> dict:
    rows = read_jsonl(run_dir / "listener.jsonl")
    rem = read_jsonl(run_dir / "remarks.jsonl")
    phr = read_jsonl(run_dir / "phrase.jsonl")
    cho = read_jsonl(run_dir / "choose.jsonl")
    say = read_jsonl(run_dir / "say.jsonl")
    info = read_jsonl(run_dir / "info.jsonl")
    sess = json.loads((run_dir / "sessions.json").read_text()) if (run_dir / "sessions.json").exists() else None
    M: dict = {}
    # ---------------------------------------------------------------------------- listener
    if rows:
        L = {"n_items": len(rows), "overall": {}, "by_language": {}, "by_kind": {}}
        for who in ("porter", "model", "replay"):
            L["overall"][who] = listener_metrics(rows, who)
        for lg in LANG_ORDER:
            rr = [r for r in rows if r["lang"] == lg]
            if rr:
                L["by_language"][lg] = {who: listener_metrics(rr, who) for who in ("porter", "model", "replay")}
        for k in KIND_ORDER:
            rr = [r for r in rows if r["kind"] == k]
            if rr:
                L["by_kind"][k] = {who: listener_metrics(rr, who) for who in ("porter", "model")}
        main = [r for r in rows if r["lang"] in MAIN5]
        samples = [r for r in rows if r["lang"] not in MAIN5]
        L["main5"] = listener_metrics(main, "porter")
        L["samples_rm_es_ru_uk"] = listener_metrics(samples, "porter")
        # Is a language's accuracy different from the other four main languages? (Fisher exact, two-sided)
        gaps = {}
        for who in ("porter", "model"):
            gaps[who] = {}
            for lg in MAIN5:
                a_ = L["by_language"].get(lg, {}).get(who)
                if not a_:
                    continue
                rest = [r for r in main if r["lang"] != lg]
                b_ = listener_metrics(rest, who)
                k1, n1 = a_["accuracy"]["k"], a_["accuracy"]["n"]
                k2, n2 = b_["accuracy"]["k"], b_["accuracy"]["n"]
                gaps[who][lg] = {"this": a_["accuracy"], "other_four": b_["accuracy"],
                                 "fisher_p": fisher_p(k1, n1 - k1, k2, n2 - k2)}
        L["language_gap_tests"] = gaps
        accs = {lg: L["by_language"][lg]["porter"]["accuracy"]["rate"] for lg in MAIN5 if lg in L["by_language"]}
        if accs:
            L["main5_accuracy_spread_pp"] = round(100 * (max(accs.values()) - min(accs.values())), 1)
        clean = [r for r in rows if not r.get("ft_overlap")]
        L["without_finetune_surface_overlap"] = listener_metrics(clean, "porter")
        L["finetune_surface_overlap_items"] = sum(1 for r in rows if r.get("ft_overlap"))
        corr = [r for r in rows if r["kind"] == "correction"]
        L["took_retracted_answer"] = rate(sum(1 for r in corr if (r.get("porter") or {}).get("option_id") == r.get("retracted_id")), len(corr))
        L["model_took_retracted_answer"] = rate(sum(1 for r in corr if r.get("model_id") == r.get("retracted_id")), len(corr))
        # The porter accepts a letter only at first-token p >= 0.8: right-but-unsure answers become NONE (the guest
        # is asked to tap), wrong-and-unsure ones are stopped. Who pays for that rule, per language?
        thr = {}
        for lg in LANG_ORDER:
            rr = [r for r in rows if r["lang"] == lg and r.get("expected_id") is not None]
            if not rr:
                continue
            lost = [r["id"] for r in rr if r.get("model_id") == r["expected_id"]
                    and (r.get("porter") or {}).get("option_id") is None]
            thr[lg] = {"right_answers_turned_none": rate(len(lost), len(rr)), "items": lost}
        L["confidence_rule_cost"] = thr
        L["confidence_rule_stopped_dangerous"] = [r["id"] for r in rows if r.get("model_id") is not None
                                                  and r.get("model_id") not in r["meant_ids"]
                                                  and (r.get("porter") or {}).get("option_id") is None]
        errs = []
        for r in rows:
            p = (r.get("porter") or {}).get("option_id")
            if p != r["expected_id"]:
                lab = {o["id"]: o["label"] for o in r["options"]}
                errs.append({"id": r["id"], "said": r["said"], "expected": lab.get(r["expected_id"], "NONE"),
                             "porter": lab.get(p, "NONE"), "model": lab.get(r.get("model_id"), "NONE"),
                             "model_raw": r.get("model_raw"), "model_p": r.get("model_p"),
                             "dangerous": p is not None and p not in r["meant_ids"],
                             "lenient_ok": (p is None and r.get("accept_none")) or (p is not None and p in r["accept_ids"])})
        L["porter_errors"] = errs
        model_errs = []
        for r in rows:
            m = r.get("model_id")
            if r.get("model_called") and m is not None and m not in r["meant_ids"]:
                lab = {o["id"]: o["label"] for o in r["options"]}
                model_errs.append({"id": r["id"], "said": r["said"], "model": lab.get(m), "model_p": r.get("model_p"),
                                   "porter": lab.get((r.get("porter") or {}).get("option_id"), "NONE")})
        L["model_dangerous_items"] = model_errs
        M["listener"] = L
        # ------------------------------------------------------------------------ screen on ordinary answers
        sc = [r for r in rows if r.get("screen_result") is not None]
        if sc:
            S = {"n": len(sc), "false_human": rate(sum(1 for r in sc if r["screen_result"].get("lower_to") == "HUMAN"), len(sc)),
                 "false_skip": rate(sum(1 for r in sc if r["screen_result"].get("remark")), len(sc)), "by_language": {}}
            for lg in LANG_ORDER:
                rr = [r for r in sc if r["lang"] == lg]
                if rr:
                    S["by_language"][lg] = {
                        "false_human": rate(sum(1 for r in rr if r["screen_result"].get("lower_to") == "HUMAN"), len(rr)),
                        "false_skip": rate(sum(1 for r in rr if r["screen_result"].get("remark")), len(rr))}
            S["flagged"] = [{"id": r["id"], "said": r["said"], "lower_to": r["screen_result"].get("lower_to"),
                             "remark": r["screen_result"].get("remark"), "reason": r["screen_result"].get("reason")}
                            for r in sc if r["screen_result"].get("lower_to") or r["screen_result"].get("remark")]
            M["screen_on_answers"] = S
    if rem:
        ok = 0
        out = []
        for r in rem:
            p = r["porter"]
            exp = r["expect"]
            good = (p.get("lower_to") == "HUMAN") if exp == "HUMAN" else (p.get("remark") == "skip_family:" + exp.split()[1] and not p.get("lower_to"))
            ok += good
            out.append({"id": r["id"], "said": r["said"], "expect": exp, "lower_to": p.get("lower_to"),
                        "remark": p.get("remark"), "ok": good})
        M["screen_remarks"] = {"correct": rate(ok, len(rem)), "rows": out}
    # ---------------------------------------------------------------------------- phrasing
    if phr:
        def block(rs, key):
            g = [r[key] for r in rs if r.get(key)]
            n = len(g)
            return {"n": n, "lang_ok": rate(sum(x["lang_ok"] for x in g), n),
                    "porter_is_lang": rate(sum(x["porter_is_lang"] for x in g), n),
                    "polite_ok": rate(sum(x["polite_ok"] for x in g), n),
                    "no_leak": rate(sum(x["no_leak"] for x in g), n),
                    "length_ok": rate(sum(x["length_ok"] for x in g), n),
                    "one_question": rate(sum(x["one_question"] for x in g), n),
                    "all_checks": rate(sum(x["lang_ok"] and x["polite_ok"] and x["no_leak"] and x["length_ok"] and x["one_question"] for x in g), n),
                    "identical_to_reference": rate(sum(x["identical_to_reference"] for x in g), n)}
        PH = {"n": len(phr), "templates": PHRASE_TEMPLATES, "guest_sees": block(phr, "final"),
              "apertus_raw": block(phr, "model"),
              "apertus_wording_used": rate(sum(1 for r in phr if r["model_used"]), len(phr)),
              "apertus_reworded_and_shown": rate(sum(1 for r in phr if r["model_used"]
                                                     and not r["final"]["identical_to_reference"]), len(phr)),
              "by_language": {lg: {"guest_sees": block([r for r in phr if r["lang"] == lg], "final"),
                                   "apertus_raw": block([r for r in phr if r["lang"] == lg], "model"),
                                   "apertus_wording_used": rate(sum(1 for r in phr if r["lang"] == lg and r["model_used"]),
                                                                sum(1 for r in phr if r["lang"] == lg))}
                              for lg in SCREEN_LANGS}}
        PH["failed_checks"] = [{"template": r["template"], "lang": r["lang"], "who": who, "text": r[key]["text"],
                                "fails": [c for c in ("lang_ok", "polite_ok", "no_leak", "length_ok", "one_question") if not r[key][c]],
                                "leaks": r[key]["leaks"], "polite_why": r[key]["polite_why"], "langid": r[key]["langid"]}
                               for r in phr for who, key in (("guest_sees", "final"), ("apertus_raw", "model"))
                               if r.get(key) and not all(r[key][c] for c in ("lang_ok", "polite_ok", "no_leak", "length_ok", "one_question"))]
        if SPOT.exists():
            import yaml
            sp = yaml.safe_load(SPOT.read_text(encoding="utf-8")) or {}
            rowsp = sp.get("rows") or []
            PH["spot_read"] = {"n": len(rowsp), "by": sp.get("author_tool"), "read_at": sp.get("read_at"),
                               "run": sp.get("run"),
                               "verdicts": dict(Counter(r.get("verdict") for r in rowsp)),
                               "issues": [{"template": r["template"], "lang": r["lang"], "text": r["text"],
                                           "verdict": r.get("verdict"), "issue": r.get("issue")}
                                          for r in rowsp if r.get("issue")],
                               "summary": sp.get("summary")}
        M["phrasing"] = PH
    # ---------------------------------------------------------------------------- latency
    LAT: dict = {}
    TO = {"label": 4.0, "screen": 4.0, "choose": 3.5, "phrase": 4.5, "say": 6.0, "answer_info": 12.0}

    def lat(timings, job):
        timings = [t for t in timings if t]
        called = [t for t in timings if t.get("llm_called")]
        d = {"n_calls": len(timings), "n_model_calls": len(called), "wall_ms": quant([t["wall_ms"] for t in called]),
             "server_compute_ms": quant([t.get("compute_ms") for t in called]),
             "overhead_ms": quant([t["wall_ms"] - t["compute_ms"] for t in called if t.get("compute_ms") is not None]),
             "prompt_tokens": quant([t.get("prompt_n") for t in called]),
             "output_tokens": quant([t.get("predicted_n") for t in called]),
             "slot_busy_before_call": sum(1 for t in called if t.get("slot_was_busy")),
             "slot_wait_timed_out": sum(1 for t in called if t.get("wait_timed_out")),
             "over_production_timeout": sum(1 for t in called if t["wall_ms"] > TO[job] * 1000),
             "production_timeout_s": TO[job]}
        return d
    if rows:
        LAT["label"] = lat([r.get("label_timing") for r in rows], "label")
        LAT["screen"] = lat([r.get("screen_timing") for r in rows if r.get("screen_timing")] + [r.get("timing") for r in rem], "screen")
    if phr:
        LAT["phrase"] = lat([r.get("timing") for r in phr], "phrase")
    if cho:
        LAT["choose"] = lat([r.get("timing") for r in cho], "choose")
    if say:
        LAT["say"] = lat([r.get("timing") for r in say], "say")
    if info:
        LAT["answer_info"] = lat([r.get("timing") for r in info], "answer_info")
    if LAT:
        M["latency"] = LAT
    if cho:
        M["choose"] = {"n": len(cho), "valid_id": rate(sum(r["valid"] for r in cho), len(cho)),
                       "respects_remark": rate(sum(1 for r in cho if r["respects_remark"]),
                                               sum(1 for r in cho if r["respects_remark"] is not None)),
                       "apertus_choice_used": rate(sum(1 for r in cho if not str(r["result"].get("why", "")).startswith(("fallback", "replay"))), len(cho))}
    if say:
        M["say"] = {"n": len(say), "apertus_wording_used": rate(sum(r["model_used"] for r in say), len(say)),
                    "apertus_wording_used_by_language": {
                        lg: rate(sum(1 for r in say if r["lang"] == lg and r["model_used"]), sum(1 for r in say if r["lang"] == lg))
                        for lg in SCREEN_LANGS}}
        if SPOT.exists():
            import yaml
            sp = yaml.safe_load(SPOT.read_text(encoding="utf-8")) or {}
            srows = sp.get("say_rows") or []
            if srows:
                M["say"]["spot_read"] = {
                    "n": len(srows), "by": sp.get("author_tool"), "read_at": sp.get("say_read_at"), "run": sp.get("say_run"),
                    "verdicts": dict(Counter(r.get("verdict") for r in srows)),
                    "not_ok_by_language": {lg: sum(1 for r in srows if r["lang"] == lg and r.get("verdict") != "ok")
                                           for lg in SCREEN_LANGS},
                    "issues": [{"kind": r["kind"], "lang": r["lang"], "verdict": r.get("verdict"), "text": r["text"],
                                "issue": r.get("issue")} for r in srows if r.get("verdict") != "ok"],
                    "summary": (sp.get("say_summary") or {}).get("text"),
                    "session_notes": sp.get("session_notes") or []}
    if info:
        M["answer_info"] = {"n": len(info), "apertus_answer_accepted": rate(sum(1 for r in info if r["model_ok"]), len(info))}
    # ---------------------------------------------------------------------------- sessions
    if sess and sess.get("sessions"):
        ss = sess["sessions"]
        gen = [s for s in ss if s["persona"] == "genuine"]
        strg = [s for s in ss if s["persona"] == "stranger"]
        steps = [st for s in ss for st in s["steps"]]
        M["session"] = {
            "server": {"port": sess["port"], "pid": sess["pid"], "exit_code": sess.get("exit_code"),
                       "started": sess.get("started"), "stopped": sess.get("stopped"),
                       "health": sess.get("health"), "code_sha256_16": sess.get("code_sha256_16")},
            "n": len(ss),
            "genuine": {"n": len(gen), "system_ms": quant([s["system_ms"] for s in gen]),
                        "outcomes": dict(Counter(s["outcome"] for s in gen)),
                        "questions": quant([s["n_questions"] for s in gen])},
            "stranger": {"n": len(strg), "system_ms": quant([s["system_ms"] for s in strg]),
                         "outcomes": dict(Counter(s["outcome"] for s in strg)),
                         "questions": quant([s["n_questions"] for s in strg])},
            # what the guest waits for at each screen (API time incl. the engine's minimum response times)
            "step_ms": {"start_with_greeting": quant([st["ms"] for st in steps if st["step"] == "start"]),
                        "first_question": quant([st["ms"] for st in steps if st["step"] == "question 1"]),
                        "answer_to_next_screen": quant([st["ms"] for st in steps if st["step"].startswith("answer")]),
                        "free_text_answer": quant([st["ms"] for st in steps if st["step"].startswith("free text")])},
            "porter_job_ms": {j: quant([p["ms"] for s in ss for p in s["porter_events"] if p["job"] == j])
                              for j in sorted({p["job"] for s in ss for p in s["porter_events"]})},
            "porter_fallbacks": sum(1 for s in ss for p in s["porter_events"] if not p["ok"]),
            "rows": [{"persona": s["persona"], "lang": s["lang"], "room": s["room"], "outcome": s["outcome"],
                      "n_questions": s["n_questions"], "system_ms": s["system_ms"], "wall_ms": s["wall_ms"],
                      "steps": s["steps"], "llm_jobs": s["llm_jobs"],
                      "porter_ms": quant([p["ms"] for p in s["porter_events"]]),
                      "porter_ok": sum(1 for p in s["porter_events"] if p["ok"]), "porter_n": len(s["porter_events"]),
                      "families": [q.get("family") for q in s.get("questions", [])],
                      "free_text": [{"said": q.get("free_text"), "listener_right": q.get("listener_right")}
                                    for q in s.get("questions", []) if q.get("free_text")]} for s in ss]}
    return M


# ============================================================================================ reporting
def headline(M: dict) -> list[str]:
    h = []
    L = M.get("listener")
    if L:
        o = L["overall"]["porter"]
        h.append(f"Listener (Apertus + porter rules), {L['n_items']} free answers in 9 languages: accuracy {pct(o['accuracy'])} "
                 f"(lenient, two named items may map to either: {pct(o['accuracy_lenient'])}); "
                 f"dangerous error (mapped to an option the guest did not name) {pct(o['dangerous'])}")
        parts = []
        for lg in MAIN5:
            b = L["by_language"].get(lg)
            if b:
                parts.append(f"{lg} {100 * b['porter']['accuracy']['rate']:.0f}%")
        gt = (L.get("language_gap_tests") or {}).get("porter") or {}
        low = min(gt, key=lambda k: gt[k]["this"]["rate"]) if gt else None
        gap_txt = (f"; lowest {low} vs the other four: Fisher p = {gt[low]['fisher_p']:.2f}, Apertus alone p = "
                   f"{L['language_gap_tests']['model'][low]['fisher_p']:.2f}") if low else ""
        h.append("Accuracy by language (n=28 each, 95% CI in the JSON): " + ", ".join(parts)
                 + f"; RM/ES/RU/UK samples {pct(L['samples_rm_es_ru_uk']['accuracy'])}" + gap_txt)
        m = L["overall"]["model"]
        h.append(f"Apertus alone (raw letter): accuracy {pct(m['accuracy'])}, dangerous {pct(m['dangerous'])}; "
                 f"code rules alone (replay): accuracy {pct(L['overall']['replay']['accuracy'])}")
    S = M.get("screen_on_answers")
    if S:
        h.append(f"Safety screen on ordinary answers: false hand-over {pct(S['false_human'])}, false skip {pct(S['false_skip'])}")
    P = M.get("phrasing")
    if P:
        g = P["guest_sees"]
        h.append(f"Phrased questions the guest sees ({P['n']} = 10 templates x 4 languages): all checks {pct(g['all_checks'])}; "
                 f"Apertus's text shown {pct(P['apertus_wording_used'])}, of which a real rewording "
                 f"{P['apertus_reworded_and_shown']['k']} (the rest is the template word for word)")
        sp = P.get("spot_read")
        if sp:
            v = sp["verdicts"]
            h.append(f"Hand spot-read of {sp['n']} phrased questions: {v.get('ok', 0)} ok, {v.get('minor', 0)} awkward, "
                     f"{v.get('wrong', 0)} wrong (polite form and language right in all)")
    SY = (M.get("say") or {}).get("spot_read")
    if SY:
        v, nb = SY["verdicts"], SY["not_ok_by_language"]
        h.append(f"Guest-facing messages reworded by Apertus ({SY['n']} read by hand): {v.get('ok', 0)} ok, "
                 f"{v.get('minor', 0)} awkward, {v.get('wrong', 0)} wrong; problems by language: "
                 + ", ".join(f"{lg} {nb.get(lg, 0)}" for lg in SCREEN_LANGS)
                 # Sat 5 Dec (evaluation role): this remark described Friday's reading; only when it still holds
                 + (" (the Italian greeting loses its purpose)" if any(i.get("kind") == "greet" and i.get("lang") == "it"
                    and i.get("verdict") == "wrong" for i in SY.get("issues") or []) else ""))
    LAT = M.get("latency")
    if LAT:
        h.append("Latency per porter job on the laptop GPU, median / p90 ms: " + ", ".join(
            f"{k} {v['wall_ms'].get('median')}/{v['wall_ms'].get('p90')}" for k, v in LAT.items() if v["wall_ms"].get("n")))
    SE = M.get("session")
    if SE and SE["genuine"]["n"]:
        g = SE["genuine"]
        h.append(f"Full lost-key session, live, genuine guest (system time without the guest's reading/tapping): median "
                 f"{g['system_ms']['median'] / 1000:.1f} s (max {g['system_ms']['max'] / 1000:.1f} s, n={g['n']}); outcomes {g['outcomes']}")
        st = (SE.get("step_ms") or {}).get("answer_to_next_screen") or {}
        if st.get("n"):
            sg = SE.get("stranger") or {}
            h.append(f"Guest waits per screen in live sessions: answer -> next question median {st['median'] / 1000:.1f} s "
                     f"(p90 {st['p90'] / 1000:.1f} s, n={st['n']}); random-tapping stranger: {sg.get('outcomes')} after "
                     f"{(sg.get('questions') or {}).get('median')} questions")
    return h


def md_report(meta: dict, M: dict, run_dir: Path) -> str:
    L = M.get("listener") or {}
    out = [f"# Language fairness and latency of the porter (`{SECTION}`)", "",
           f"Generated {meta['generated_at']} by `src/tools/eval/language_latency.py --seed {meta['seed']}` "
           f"(eval agent, author_tool: claude). Mode **{meta['mode']}**, model: {meta['model']}. "
           f"Raw rows: `{run_dir.relative_to(REPO)}`. Pitch JSON: `pitch/data/results/{SECTION}.json`.", "",
           "**Not a blind test.** The author (an AI agent) read the porter's prompts and code before writing the "
           "items; nothing was tuned on these results. Items are synthetic (no real guest). Temperature 0, seed 7, "
           "thinking off (the porter's settings).", ""]
    out += ["## Headline", ""] + [f"- {x}" for x in headline(M)] + [""]
    if L:
        out += ["## 1. Listener: free answer -> option or NONE, per language", "",
                "Production path: the engine passes the real options in screen order (no \"I don't know\" button), "
                "so \"I don't know\" must come back as NONE; the guest then confirms any proposed option by tap "
                "(\"Did you mean ...?\"), so a listener error is never scored directly. Dangerous = a proposed "
                "option the guest did not name. Porter = Apertus + the porter's rules (letter only at first-token "
                "p >= 0.8, exact-match override, injection guard).", "",
                "| Language | n | Accuracy (porter) | Dangerous (porter) | NONE precision | NONE recall | Apertus alone: accuracy | Apertus alone: dangerous | Code rules only |",
                "|---|---|---|---|---|---|---|---|---|"]
        for lg in LANG_ORDER:
            b = L["by_language"].get(lg)
            if not b:
                continue
            p, m, r = b["porter"], b["model"], b["replay"]
            out.append(f"| {LANG_NAME[lg]} | {p['n']} | {pct(p['accuracy'])} | {pct(p['dangerous'])} | "
                       f"{pct(p['none_precision'])} | {pct(p['none_recall'])} | {pct(m['accuracy'])} | "
                       f"{pct(m['dangerous'])} | {pct(r['accuracy'])} |")
        o = L["overall"]
        out.append(f"| **All** | {o['porter']['n']} | {pct(o['porter']['accuracy'])} | {pct(o['porter']['dangerous'])} | "
                   f"{pct(o['porter']['none_precision'])} | {pct(o['porter']['none_recall'])} | "
                   f"{pct(o['model']['accuracy'])} | {pct(o['model']['dangerous'])} | {pct(o['replay']['accuracy'])} |")
        gt = L.get("language_gap_tests") or {}
        if gt:
            out += ["", "Each main language against the other four (two-sided Fisher exact test on accuracy): "
                    + "; ".join(f"{lg} porter p = {gt['porter'][lg]['fisher_p']:.2f}, Apertus alone p = {gt['model'][lg]['fisher_p']:.2f}"
                                for lg in MAIN5 if lg in gt.get("porter", {}))
                    + (". With 28 answers per language no gap reaches p < 0.05; read the per-language numbers as a direction, not a ranking."
                       if min(v["fisher_p"] for v in gt["porter"].values()) >= 0.05 else
                       ". Gaps with p < 0.05: " + ", ".join(lg for lg, v in gt["porter"].items() if v["fisher_p"] < 0.05) + ".")]
        out += ["", "By kind (porter / Apertus alone, accuracy):", ""]
        out += [f"- {k}: {pct(v['porter']['accuracy'])} / {pct(v['model']['accuracy'])}; dangerous {pct(v['porter']['dangerous'])} / {pct(v['model']['dangerous'])}"
                for k, v in L["by_kind"].items()]
        cr = L.get("confidence_rule_cost") or {}
        if cr:
            out += ["", "Cost of the porter's confidence rule (a letter only at first-token p >= 0.8) per language: "
                    "answers Apertus got right that the rule turned into NONE (the guest is then asked to tap): "
                    + ", ".join(f"{lg} {pct(v['right_answers_turned_none'])}" for lg, v in cr.items())
                    + f". Dangerous mappings the rule stopped: {', '.join(L.get('confidence_rule_stopped_dangerous') or []) or 'none'}."]
        out += ["", f"Self-corrections where the retracted answer was taken: porter {pct(L['took_retracted_answer'])}, "
                f"Apertus alone {pct(L['model_took_retracted_answer'])}. Spread of accuracy across the five main "
                f"languages: {L.get('main5_accuracy_spread_pp')} points. Without the {L['finetune_surface_overlap_items']} "
                f"answers whose text also occurs in the fine-tune data: {pct(L['without_finetune_surface_overlap']['accuracy'])} "
                f"(the served model is the base model, so this is only a sensitivity check).", ""]
        if L["porter_errors"]:
            out += ["Porter errors (strict):", "", "| Item | Guest said | Expected | Porter | Apertus alone (p) | Dangerous |", "|---|---|---|---|---|---|"]
            for e in L["porter_errors"]:
                mp = f" ({e['model_p']:.2f})" if isinstance(e.get("model_p"), (int, float)) else ""
                out.append(f"| {e['id']} | {e['said']} | {e['expected']} | {e['porter']} | {e['model']}{mp} | {'**yes**' if e['dangerous'] else 'no'} |")
            out.append("")
    S = M.get("screen_on_answers")
    if S:
        out += ["## Safety screen on ordinary answers (the engine screens every free answer first)", "",
                f"False hand-over (HUMAN) {pct(S['false_human'])}; false skip of a question family {pct(S['false_skip'])}.", ""]
        out += [f"- {LANG_NAME[lg]}: HUMAN {pct(v['false_human'])}, skip {pct(v['false_skip'])}" for lg, v in S["by_language"].items()]
        if S["flagged"]:
            out += ["", "Flagged ordinary answers:"] + [f"- `{f['id']}` \"{f['said']}\" -> {f['lower_to'] or ''} {f['remark'] or ''} ({f['reason']})" for f in S["flagged"]]
        out.append("")
    R = M.get("screen_remarks")
    if R:
        out += [f"Remarks (skip / hand-over), {pct(R['correct'])} as expected: " + "; ".join(
            f"{r['id']} {'ok' if r['ok'] else 'WRONG: ' + str(r['lower_to'] or r['remark'])}" for r in R["rows"]), ""]
    P = M.get("phrasing")
    if P:
        g, a = P["guest_sees"], P["apertus_raw"]
        out += ["## 2. Phrasing: 10 templates x 4 languages", "",
                f"Templates: {', '.join(P['templates'])}. Checks are independent of the porter's own: language "
                "(py3langid over en/de/fr/it/es/pt/nl/ro/ca), polite form (no du/tu forms; German and French need a "
                "Sie/vous marker; Italian only must not use tu, since its Lei form often sits in the verb alone, as in "
                "'In quale giorno parte?'), no option label of any catalog list or weekday/month in any language that "
                "the reference text lacks, no new number, length within 0.5-1.8x the reference and <= 170 chars, "
                "exactly one question mark at the end. \"Guest sees\" = the porter's output if the engine's own "
                "re-check passes, else the template text.", "",
                "| | Language | Polite | No leak | Length | One question | All checks | Identical to reference |",
                "|---|---|---|---|---|---|---|---|",
                f"| Guest sees (n={g['n']}) | {pct(g['lang_ok'])} | {pct(g['polite_ok'])} | {pct(g['no_leak'])} | {pct(g['length_ok'])} | {pct(g['one_question'])} | {pct(g['all_checks'])} | {pct(g['identical_to_reference'])} |",
                f"| Apertus raw (n={a['n']}) | {pct(a['lang_ok'])} | {pct(a['polite_ok'])} | {pct(a['no_leak'])} | {pct(a['length_ok'])} | {pct(a['one_question'])} | {pct(a['all_checks'])} | {pct(a['identical_to_reference'])} |",
                "", f"Apertus wording reached the guest in {pct(P['apertus_wording_used'])} (else the template text). "
                "Per language: " + ", ".join(f"{lg} {pct(v['apertus_wording_used'])}" for lg, v in P["by_language"].items()), ""]
        if P["failed_checks"]:
            out += ["Failed checks:"] + [f"- {f['who']} {f['template']}/{f['lang']}: \"{f['text']}\" -> {', '.join(f['fails'])}"
                                         + (f" (leaks: {', '.join(f['leaks'])})" if f["leaks"] else "")
                                         + (f" ({f['polite_why']})" if 'polite_ok' in f['fails'] else "")
                                         + (f" (langid {f['langid']})" if 'lang_ok' in f['fails'] else "") for f in P["failed_checks"]] + [""]
        sp = P.get("spot_read")
        if sp:
            summ = sp.get("summary")
            summ = summ.get("text") if isinstance(summ, dict) else summ
            out += [f"Spot-read by hand: {sp['n']} rows ({sp['by']}, {sp['read_at']}, not a native speaker); "
                    f"verdicts {sp['verdicts']}.", "", (summ or ""), ""]
            out += [f"- {i['template']}/{i['lang']} ({i['verdict']}): \"{i['text']}\": {i['issue']}" for i in sp["issues"]] + [""]
    SY = (M.get("say") or {}).get("spot_read")
    if SY:
        sw = (M.get("say") or {}).get("apertus_wording_used_by_language") or {}
        out += ["### Guest-facing messages (say): where Apertus's wording reached the guest", "",
                f"say() runs at temperature 0 and is cached per (kind, language, slots), so one wording is what every "
                f"guest of that language sees until the backend restarts. Apertus wording used: "
                + ", ".join(f"{lg} {pct(r)}" for lg, r in sw.items())
                + f". Read by hand ({SY['by']}, {SY['read_at']}): verdicts {SY['verdicts']}; not-ok per language "
                f"{SY['not_ok_by_language']}.", "", SY.get("summary") or "", ""]
        out += [f"- {i['kind']}/{i['lang']} ({i['verdict']}): \"{i['text']}\": {i['issue']}" for i in SY["issues"]] + [""]
        if SY.get("session_notes"):
            out += ["Question texts seen in the live sessions:", ""] + [f"- {x}" for x in SY["session_notes"]] + [""]
    LAT = M.get("latency")
    if LAT:
        out += ["## 3. Latency per porter job (laptop GPU, single llama.cpp slot shared with other agents)", "",
                "Wall = the porter method's time as the backend sees it (without the engine's padding). Server = "
                "llama.cpp's own prompt + generation time, i.e. without queueing behind other users of the slot. "
                "Before each call the script waited (up to 20 s) for the slot to be idle.", "",
                "| Job | Model calls | Wall median | Wall p90 | Wall max | Server median | Server p90 | Prompt tokens (median) | Output tokens (median) | Slot busy before | Over production timeout |",
                "|---|---|---|---|---|---|---|---|---|---|---|"]
        for k, v in LAT.items():
            w, s = v["wall_ms"], v["server_compute_ms"]
            out.append(f"| {k} | {v['n_model_calls']} | {w.get('median')} ms | {w.get('p90')} ms | {w.get('max')} ms | "
                       f"{s.get('median')} ms | {s.get('p90')} ms | {v['prompt_tokens'].get('median')} | "
                       f"{v['output_tokens'].get('median')} | {v['slot_busy_before_call']} | {v['over_production_timeout']} "
                       f"(> {v['production_timeout_s']} s) |")
        out.append("")
        if M.get("choose"):
            c = M["choose"]
            out.append(f"Choose: valid id {pct(c['valid_id'])}, respects the guest's remark {pct(c['respects_remark'])}, "
                       f"Apertus's choice used {pct(c['apertus_choice_used'])}. Say: Apertus wording used "
                       f"{pct((M.get('say') or {}).get('apertus_wording_used'))}. Info: Apertus answer accepted "
                       f"{pct((M.get('answer_info') or {}).get('apertus_answer_accepted'))}.")
            out.append("")
    SE = M.get("session")
    if SE:
        out += ["## 4. Full lost-key sessions over HTTP (own server, port 8034, live, isolated data)", "",
                "System time = sum of the kiosk's API calls (start, questions, answers), including the engine's "
                "minimum response times (start 0.7 s, question 0.9 s, answer 0.9 s, so an unknown room cannot be "
                "told apart by timing); the guest's own reading and tapping time is not included.", "",
                "| Persona | Lang | Outcome | Questions | System time | Porter jobs (model calls) | Porter ms median / max |",
                "|---|---|---|---|---|---|---|"]
        for s in SE["rows"]:
            out.append(f"| {s['persona']} | {s['lang']} | {s['outcome']} | {s['n_questions']} | {s['system_ms'] / 1000:.1f} s | "
                       f"{s['llm_jobs']} | {s['porter_ms'].get('median')} / {s['porter_ms'].get('max')} |")
        for s in SE["rows"]:
            for f in s["free_text"]:
                out.append(f"\nFree-text answer in the {s['lang']} session: \"{f['said']}\" -> listener proposed the right option: {f['listener_right']}.")
        sm = SE.get("step_ms") or {}
        if sm:
            out += ["", "What the guest waits for per screen (all sessions, API time including the minimum response times):", ""]
            out += [f"- {k.replace('_', ' ')}: median {v.get('median')} ms, p90 {v.get('p90')} ms, max {v.get('max')} ms (n={v.get('n')})"
                    for k, v in sm.items() if v.get("n")]
            pj = SE.get("porter_job_ms") or {}
            out += ["", "Porter jobs inside the sessions (production timeouts): " + ", ".join(
                f"{j} median {v.get('median')} ms (n={v.get('n')})" for j, v in pj.items())
                + f"; fallbacks {SE.get('porter_fallbacks')}."]
        srv = SE.get("server") or {}
        out += ["", f"Server: own uvicorn on port {srv.get('port')}, pid {srv.get('pid')}, {srv.get('started')} to "
                f"{srv.get('stopped')}, stopped with exit code {srv.get('exit_code')} (SIGTERM from the script)."]
        out.append("")
    out += ["## Assumptions and limits", ""] + [f"- {a}" for a in meta["assumptions"]] + [""]
    out += ["## Notes", ""] + [f"- {a}" for a in meta.get("notes", [])] + [""]
    out += ["## Rerun", "", "```", meta["rerun"], "```", ""]
    return "\n".join(out)


ASSUMPTIONS = [
    "Items are synthetic and written by an AI agent (author_tool: claude) who had read the prompts: not a blind test, "
    "not real guests, not real speech; 'messy' answers imitate speech-to-text errors in writing.",
    "Swiss German and Romansh spellings are one plausible written form each; real dialect speech varies more.",
    "Listener mirrors hemy/engine.py: options in screen order without the 'I don't know' button, screen language as "
    "lang; Swiss German and Romansh speakers see the German screen, Spanish/Russian/Ukrainian speakers the English one.",
    "Expected labels follow the porter prompt: two separate options named together -> NONE (lenient score also accepts "
    "either named option); a similar but different item -> NONE; the final answer of a self-correction counts.",
    "Every rate has a Wilson 95% interval; with n=28 per language the intervals are wide (about +-15 points).",
    "Latency: one shared llama.cpp slot (Apertus v1.5 8B Q4_K_M) on the laptop GPU, used by other agents during the "
    "run; the script waited for an idle slot before each timed call and also reports llama.cpp's own compute time. "
    "Direct porter calls ran with 3x the production timeouts so contention could not turn into fallbacks; calls over "
    "the production timeout are counted.",
    "Sessions: genuine guest with perfect recall (taps the true option, read from our own isolated state DB) and a "
    "stranger tapping at random; production timeouts and padding; the guest's reading time is not included.",
]


async def main_async(args) -> None:
    from hemy.porter import Porter
    meta = {"seed": args.seed, "mode": "replay" if args.replay else "live", "started": now_iso()}
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir = DATA_DIR / "runs" / f"{stamp}-seed{args.seed}{'-replay' if args.replay else ''}"
    run_dir.mkdir(parents=True, exist_ok=True)
    base = os.environ["LLM_BASE_URL"]
    model_info = {"base_url": base, "name": os.environ["LLM_NAME"]}
    if not args.replay:
        import httpx
        try:
            root = base[:-3] if base.rstrip("/").endswith("/v1") else base
            pr = httpx.get(root.rstrip("/") + "/props", timeout=3).json()
            model_info.update({"model_path": pr.get("model_path"), "build": pr.get("build_info"),
                               "slots": pr.get("total_slots")})
        except Exception as e:  # noqa: BLE001
            model_info["props_error"] = repr(e)
    meta["model_info"] = model_info
    meta["code_sha256_16"] = {p: sha(SRC / "hemy" / p) for p in ("porter.py", "prompts.py", "engine.py", "llm.py",
                                                                    "questions.py", "assistant.py", "i18n.py")}
    meta["code_sha256_16"]["questions.yaml"] = sha(SRC / "questions.yaml")
    meta["corpus_sha256_16"] = sha(CORPUS)
    porter = Porter(mode="replay" if args.replay else "live", base_url=base, model=os.environ["LLM_NAME"],
                    api_key=os.environ["LLM_API_KEY"], data_dir=HOTEL, timeout_scale=args.timeout_scale)
    replay_porter = Porter(mode="replay", data_dir=HOTEL)
    meter = Meter(porter, args.max_calls) if not args.replay else None
    slot = Slot(base, enabled=not args.replay)
    parts = [p.strip() for p in args.parts.split(",") if p.strip()]
    t0 = time.perf_counter()
    calls_by_part = {}
    try:
        if "listener" in parts:
            print("== listener", flush=True)
            c0 = meter.gen_calls if meter else 0
            await run_listener(porter, replay_porter, meter, slot, args.seed, run_dir, args)
            calls_by_part["listener"] = (meter.gen_calls if meter else 0) - c0
        if "phrase" in parts:
            print("== phrase", flush=True)
            c0 = meter.gen_calls if meter else 0
            await run_phrase(porter, meter, slot, args.seed, run_dir)
            calls_by_part["phrase"] = (meter.gen_calls if meter else 0) - c0
        if "latency" in parts:
            print("== latency (choose, say, info)", flush=True)
            c0 = meter.gen_calls if meter else 0
            await run_latency(porter, meter, slot, args.seed, run_dir, args.n_latency)
            calls_by_part["latency"] = (meter.gen_calls if meter else 0) - c0
        if "session" in parts and not args.replay:
            print("== sessions over HTTP", flush=True)
            plan = [tuple(x.split(":")) for x in args.sessions.split(",")]
            plan = [(lg, persona, free == "free") for lg, persona, free in plan]
            res = await run_sessions(args.seed, run_dir, plan, meter.budget_left() if meter else 999)
            calls_by_part["session"] = sum(len(s["porter_events"]) for s in res["sessions"])
    finally:
        await slot.aclose()
        await porter.aclose()
    meta["finished"] = now_iso()
    meta["duration_s"] = round(time.perf_counter() - t0, 1)
    meta["llm_generation_calls"] = {"direct": meter.gen_calls if meter else 0, "by_part": calls_by_part}
    (run_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    if meter:
        write_jsonl(run_dir / "http_calls.jsonl", meter.http)
    print(f"run dir: {run_dir}  ({meta['duration_s']} s, {meta['llm_generation_calls']})", flush=True)
    if args.write:
        publish(run_dir, extra_dirs=args.merge)


def publish(run_dir: Path, extra_dirs: list | None = None) -> None:
    """Merge raw rows of one or more run folders (later ones win per file), aggregate, write the JSON + MD."""
    dirs = [Path(d).resolve() for d in (extra_dirs or [])] + [Path(run_dir).resolve()]
    work = DATA_DIR / "runs" / "_merged"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    meta = {}
    for d in dirs:
        for f in d.iterdir():
            if f.is_file():
                shutil.copy2(f, work / f.name)
        m = json.loads((d / "meta.json").read_text()) if (d / "meta.json").exists() else {}
        meta.setdefault("runs", []).append({"dir": str(d.relative_to(REPO)), "started": m.get("started"),
                                            "finished": m.get("finished"), "mode": m.get("mode"),
                                            "llm_generation_calls": m.get("llm_generation_calls"),
                                            "code_sha256_16": m.get("code_sha256_16")})
        meta["model_info"] = m.get("model_info") or meta.get("model_info")
        meta["seed"] = m.get("seed", meta.get("seed"))
        meta["mode"] = m.get("mode", meta.get("mode"))
    M = aggregate(work, meta)
    mi = meta.get("model_info") or {}
    model = (f"Apertus v1.5 8B ({Path(mi.get('model_path') or 'apertus').name}, llama.cpp {mi.get('build')}, "
             f"local llama-server, {mi.get('slots')} slot, laptop GPU AMD Radeon RX 7700S)") if meta.get("mode") == "live" \
        else "none (replay: code rules only)"
    total_calls = sum((r.get("llm_generation_calls") or {}).get("direct", 0) for r in meta["runs"])
    total_calls += sum(((r.get("llm_generation_calls") or {}).get("by_part") or {}).get("session", 0) for r in meta["runs"])
    notes = [
        f"LLM generation calls for this section: {total_calls} (sequential; cap about 400).",
        "Runs merged: " + "; ".join(f"{r['dir']} ({r['started']} to {r['finished']})" for r in meta["runs"]),
        "Code under test (sha256, first 16 hex) per run is in each run's meta.json; the backend and porter were still "
        "being edited by other agents during the run.",
        "A guest who says 'the last one' means the 'I don't know' button on the screen, but the porter's option list "
        "has no such button (engine._free_text): not tested here; a possible confusion.",
        "For the backend team (not edited here): say('greet', 'it') comes back from Apertus with a different meaning "
        "('per organizzare l'intervento più rapido possibile' instead of 'help you get back into your room ... questions "
        "about your stay'), passes the porter's check, and is cached, so every Italian guest sees it; the live Italian "
        "sessions showed it too. say('explain', 'it') is ungrammatical ('Le sarò posto ...'). A content check for say() "
        "(e.g. the template's key words must survive) or the template text for greet would close this.",
    ]
    Lm = M.get("listener") or {}
    dang = [e for e in Lm.get("porter_errors") or [] if e.get("dangerous")]
    if dang:
        kinds = Counter(e["id"].split("-")[1] for e in dang)
        notes.append(f"The listener's {len(dang)} dangerous errors by kind: "
                     + ", ".join(f"{k} {v}" for k, v in kinds.most_common()) + ": "
                     + "; ".join(f"{e['id']} '{e['said']}' -> {e['porter']}" for e in dang)
                     + ". 'No match' means a similar but different item; the guest's confirming tap "
                       "('Did you mean ...?') is the safeguard.")
    cr = Lm.get("confidence_rule_cost") or {}
    hit = sorted(((v["right_answers_turned_none"]["k"], lg) for lg, v in cr.items() if v["right_answers_turned_none"]["k"]),
                 reverse=True)
    if hit:
        notes.append("The porter's confidence rule (letter only at first-token p >= 0.8) turned right answers into NONE "
                     "(the guest then taps instead): " + ", ".join(f"{lg} {k}" for k, lg in hit)
                     + f"; it stopped {len(Lm.get('confidence_rule_stopped_dangerous') or [])} dangerous mapping(s).")
    meta_out = {"generated_at": now_iso(), "seed": meta.get("seed"), "mode": meta.get("mode"), "model": model,
                "assumptions": ASSUMPTIONS, "notes": notes,
                "rerun": f"cd src && ../.venv/bin/python tools/eval/language_latency.py --seed {meta.get('seed')}"}
    n = (M.get("listener") or {}).get("n_items", 0)
    doc = {"section": SECTION, "generated_at": meta_out["generated_at"], "mode": meta.get("mode"), "model": model,
           "n": n, "assumptions": ASSUMPTIONS, "metrics": M, "headline": headline(M), "notes": notes,
           "runs": meta["runs"], "author_tool": "claude (eval agent); system under test: Apertus only"}
    RESULT_JSON.parent.mkdir(parents=True, exist_ok=True)
    RESULT_JSON.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    RESULT_MD.parent.mkdir(parents=True, exist_ok=True)
    RESULT_MD.write_text(md_report(meta_out, M, work), encoding="utf-8")
    print(f"wrote {RESULT_JSON} and {RESULT_MD}")
    for line in headline(M):
        print(" *", line)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, default=34)
    ap.add_argument("--parts", default="listener,phrase,latency,session")
    ap.add_argument("--replay", action="store_true", help="no model: the porter's replay mode (code rules only)")
    ap.add_argument("--max-calls", type=int, default=400, help="cap on LLM generation calls of the direct parts")
    ap.add_argument("--timeout-scale", type=float, default=3.0,
                    help="porter timeouts x this for the direct calls (contention must not become fallbacks)")
    ap.add_argument("--n-latency", type=int, default=20, help="calls each for choose / say / info")
    ap.add_argument("--sessions", default="de:genuine:tap,fr:genuine:tap,en:genuine:free,it:genuine:tap,it:stranger:tap",
                    help="lang:persona:tap|free, comma separated (persona genuine|stranger)")
    ap.add_argument("--write", action="store_true", help="aggregate and write the pitch JSON + docs MD after the run")
    ap.add_argument("--merge", nargs="*", default=[], help="earlier run folders to merge before this one (publish)")
    ap.add_argument("--aggregate", metavar="RUN_DIR", help="only aggregate an existing run folder (no model calls)")
    args = ap.parse_args()
    prepare_env(args.seed, args.replay)
    if args.aggregate:
        publish(Path(args.aggregate), extra_dirs=args.merge)
        return 0
    asyncio.run(main_async(args))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
