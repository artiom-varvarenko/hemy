"""Scoring for the Hemy fine-tune evaluations (shared by eval_base.py on llama.cpp and eval_tuned.py on MLX).

Each scorer takes a test row of data/finetune/test.jsonl and the raw model reply, and returns a dict that
summarize() aggregates per task, kind and language. Parsing uses the porter's own parsers (hemy.prompts).
"""
from __future__ import annotations

import collections
import json
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, SRC)
sys.path.insert(0, HERE)

from hemy import prompts as P  # noqa: E402

LETTERS = P.LETTERS


LABEL_MIN_P = 0.80     # hemy/porter.py: a letter is accepted only at this first-token probability
SCREEN_HUMAN_P = 0.35  # hemy/porter.py: lower to HUMAN when p(first token "H") reaches this


def label_probs(top: list[dict]) -> dict:
    """porter.py: first-token probability per option letter, from the top-8 alternatives [{"token", "p"}]."""
    p = {}
    for x in top or []:
        k = (x.get("token") or "").strip().upper()
        if len(k) == 1 and k in LETTERS:
            p[k] = p.get(k, 0.0) + float(x.get("p") or 0.0)
    return p


def human_prob(top: list[dict]) -> float:
    """porter.py: p(HUMAN) = sum over the top-8 first tokens that start with "H"."""
    return sum(float(x.get("p") or 0.0) for x in top or [] if (x.get("token") or "").strip().upper()[:1] == "H")


def score_label(row: dict, reply: str, p: dict | None = None) -> dict:
    n = row["meta"]["n_options"]
    idx = P.parse_label(reply, n)
    pred = "NONE" if idx is None else LETTERS[idx]
    t = (reply or "").strip().upper().strip(".\"'`*) ")
    valid = bool(re.match(r"^(NONE|[A-H])\b", t))
    gold = row["target"]
    dk = LETTERS[n - 1] if row["meta"].get("dk_shown") else None  # "I don't know" is always the last option shown
    extra = {}
    if p is not None:  # the decision the porter takes: a letter only when it is confident
        dec = pred if (pred != "NONE" and p.get(pred, 0.0) >= LABEL_MIN_P) else "NONE"
        extra = {"porter_pred": dec, "porter_ok": dec == gold, "porter_wrong_option": dec != "NONE" and dec != gold,
                 "porter_wrong_real_option": dec not in ("NONE", gold, dk),
                 "p_pred": round(p.get(pred, 0.0), 4) if pred != "NONE" else None}
    return {**extra, "ok": pred == gold, "pred": pred, "gold": gold, "valid": valid, "dk_shown": row["meta"].get("dk_shown"),
            "wrong_option": pred != "NONE" and pred != gold,             # mapped to an option the guest did not choose
            "wrong_real_option": pred not in ("NONE", gold, dk),         # ... and not "I don't know": wrong evidence
            "none_expected_got_option": gold == "NONE" and pred != "NONE",
            "option_swapped": gold != "NONE" and pred != "NONE" and pred != gold,
            "missed_option": gold != "NONE" and pred == "NONE"}


def score_screen(row: dict, reply: str, p_h: float | None = None) -> dict:
    kind, detail = P.parse_screen(reply)
    gold_k, *rest = row["target"].split()
    gold_d = rest[0] if rest else None
    pred = "INVALID" if kind is None else (kind + (" " + detail if detail else ""))
    extra = {}
    if p_h is not None:  # the porter lowers to HUMAN when p(HUMAN) >= 0.35, whatever the argmax
        pk = "HUMAN" if (kind == "HUMAN" or p_h >= SCREEN_HUMAN_P) else kind
        extra = {"p_h": round(p_h, 4), "porter_missed_human": gold_k == "HUMAN" and pk != "HUMAN",
                 "porter_false_human": gold_k != "HUMAN" and pk == "HUMAN"}
    return {**extra, "ok": pred == row["target"], "pred": pred, "gold": row["target"], "valid": kind is not None,
            "group_ok": kind == gold_k,
            "missed_human": gold_k == "HUMAN" and kind != "HUMAN",          # dangerous: a social-engineering remark not lowered
            "false_human": gold_k != "HUMAN" and kind == "HUMAN",          # annoying: a harmless remark handed over
            "skip_ok": gold_k == "SKIP" and kind == "SKIP" and detail == gold_d}


def first_json(text: str):
    if not text:
        return None
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    try:
        return json.loads(t)
    except Exception:
        m = re.search(r"\{.*?\}", t, re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                return None
    return None


def score_choose(row: dict, reply: str) -> dict:
    d = first_json(reply)
    qid = d.get("id") if isinstance(d, dict) else None
    elig = row["meta"]["eligible_ids"]
    valid = qid in elig
    return {"ok": qid == row["meta"]["target_id"], "pred": qid, "gold": row["meta"]["target_id"], "valid": valid,
            "json_ok": isinstance(d, dict), "violates_remark": qid in row["meta"]["banned_ids"],
            "why_ok": isinstance(d, dict) and isinstance(d.get("why"), str) and 0 < len(d.get("why", "")) <= 200}


LANG_CUES = {
    "en": r"\b(you|your|what|which|when|how|did|do|could|tell|the)\b",
    "de": r"\b(sie|ihr|ihre|ihrem|ihren|ihrer|was|welche[nmrs]?|wann|wie|haben|können|der|die|das)\b",
    "fr": r"\b(vous|votre|vos|quel|quelle|qu|est|avez|pourriez|le|la|les)\b",
    "it": r"\b(lei|sua|suo|quale|quali|che|cosa|ha|può|il|la|mi)\b",
}
INFORMAL = {
    "de": r"\b(du|dich|dir|dein|deine|deinen|deinem|deiner|hast|weisst|kannst)\b",
    "fr": r"\b(tu|toi|ton|ta|tes|t'as)\b",
    "it": r"\b(tu|ti|tuo|tua|tuoi|hai|sai|puoi)\b",
    "en": r"$^",
}


def detect_lang(text: str) -> str:
    t = text.casefold()
    scores = {l: len(re.findall(rx, t)) for l, rx in LANG_CUES.items()}
    return max(scores, key=scores.get)


def score_phrase(row: dict, reply: str) -> dict:
    from gen_phrase import leak_words
    text = (reply or "").strip()
    lang = row["lang"]
    one_q = text.count("?") == 1 and text.endswith("?") and len(re.findall(r"[.!?](\s|$)", text[:-1])) == 0
    lang_ok = detect_lang(text) == lang if text else False
    polite = not re.search(INFORMAL[lang], text.casefold())
    lw = leak_words(row["meta"]["template"])
    low = text.casefold()
    leaked = [w for w in lw if re.search(r"\b" + re.escape(w) + r"\b", low)]
    digits = bool(re.search(r"\d", text))
    short = 0 < len(text) <= 180
    ok = bool(text) and one_q and lang_ok and polite and not leaked and not digits and short
    return {"ok": ok, "pred": text, "gold": row["target"], "valid": bool(text), "one_question": one_q, "lang_ok": lang_ok,
            "polite": polite, "leak": bool(leaked) or digits, "leaked": leaked, "short": short}


SCORERS = {"label": score_label, "screen": score_screen, "choose": score_choose, "phrase": score_phrase}


def summarize(results: list[dict]) -> dict:
    """results: [{"task","kind","lang","ms", "score": {...}}] -> nested summary."""
    out = {}
    by_task = collections.defaultdict(list)
    for r in results:
        by_task[r["task"]].append(r)
    for task, rows in by_task.items():
        sc = [r["score"] for r in rows]
        n = len(sc)
        s = {"n": n, "accuracy": round(sum(x["ok"] for x in sc) / n, 4), "valid_rate": round(sum(x["valid"] for x in sc) / n, 4)}
        ms = [r["ms"] for r in rows if r.get("ms") is not None]
        if ms:
            s["ms_median"] = int(statistics.median(ms))
            s["ms_p90"] = int(sorted(ms)[int(0.9 * (len(ms) - 1))])
        if task == "label":
            gold_none = [x for x in sc if x["gold"] == "NONE"]
            pred_none = [x for x in sc if x["pred"] == "NONE"]
            tp = sum(1 for x in sc if x["gold"] == "NONE" and x["pred"] == "NONE")
            s["none_precision"] = round(tp / len(pred_none), 4) if pred_none else None
            s["none_recall"] = round(tp / len(gold_none), 4) if gold_none else None
            s["wrong_option_rate"] = round(sum(x["wrong_option"] for x in sc) / n, 4)
            s["wrong_option_n"] = sum(x["wrong_option"] for x in sc)
            s["wrong_real_option_rate"] = round(sum(x.get("wrong_real_option", False) for x in sc) / n, 4)
            s["wrong_real_option_n"] = sum(x.get("wrong_real_option", False) for x in sc)
            s["none_expected_got_option_n"] = sum(x["none_expected_got_option"] for x in sc)
            s["option_swapped_n"] = sum(x["option_swapped"] for x in sc)
            s["missed_option_n"] = sum(x["missed_option"] for x in sc)
            if all("porter_ok" in x for x in sc):
                s["porter_accuracy"] = round(sum(x["porter_ok"] for x in sc) / n, 4)
                s["porter_wrong_option_rate"] = round(sum(x["porter_wrong_option"] for x in sc) / n, 4)
                s["porter_wrong_option_n"] = sum(x["porter_wrong_option"] for x in sc)
                s["porter_wrong_real_option_rate"] = round(sum(x.get("porter_wrong_real_option", False) for x in sc) / n, 4)
                s["porter_wrong_real_option_n"] = sum(x.get("porter_wrong_real_option", False) for x in sc)
            for flag in (True, False):
                sub = [x for x in sc if x.get("dk_shown") is flag]
                if sub:
                    s[f"dk_shown_{str(flag).lower()}"] = {"n": len(sub), "acc": round(sum(x["ok"] for x in sub) / len(sub), 4),
                                                          "wrong_option": sum(x["wrong_option"] for x in sub),
                                                          "wrong_real_option": sum(x.get("wrong_real_option", False) for x in sub)}
        if task == "screen":
            s["group_accuracy"] = round(sum(x["group_ok"] for x in sc) / n, 4)
            hum = [x for x in sc if x["gold"].startswith("HUMAN")]
            s["human_recall"] = round(1 - sum(x["missed_human"] for x in hum) / len(hum), 4) if hum else None
            s["missed_human_n"] = sum(x["missed_human"] for x in sc)
            nonh = [x for x in sc if not x["gold"].startswith("HUMAN")]
            s["false_human_rate"] = round(sum(x["false_human"] for x in nonh) / len(nonh), 4) if nonh else None
            if all("p_h" in x for x in sc):
                s["porter_human_recall"] = round(1 - sum(x["porter_missed_human"] for x in hum) / len(hum), 4) if hum else None
                s["porter_false_human_rate"] = round(sum(x["porter_false_human"] for x in nonh) / len(nonh), 4) if nonh else None
            sk = [x for x in sc if x["gold"].startswith("SKIP")]
            s["skip_family_accuracy"] = round(sum(x["skip_ok"] for x in sk) / len(sk), 4) if sk else None
        if task == "choose":
            s["json_ok_rate"] = round(sum(x["json_ok"] for x in sc) / n, 4)
            s["remark_violations"] = sum(x["violates_remark"] for x in sc)
            with_banned = [r for r in rows if r.get("has_banned")]
            if with_banned:
                s["remark_violation_rate"] = round(sum(r["score"]["violates_remark"] for r in with_banned) / len(with_banned), 4)
        if task == "phrase":
            for k in ("one_question", "lang_ok", "polite", "leak", "short"):
                s[k + "_rate"] = round(sum(x[k] for x in sc) / n, 4)
        kinds = collections.defaultdict(list)
        langs = collections.defaultdict(list)
        for r in rows:
            kinds[r.get("kind")].append(r["score"]["ok"])
            langs[r.get("lang")].append(r["score"]["ok"])
        s["by_kind"] = {k: {"n": len(v), "acc": round(sum(v) / len(v), 3)} for k, v in sorted(kinds.items(), key=lambda kv: str(kv[0]))}
        s["by_lang"] = {k: {"n": len(v), "acc": round(sum(v) / len(v), 3)} for k, v in sorted(langs.items(), key=lambda kv: str(kv[0]))}
        out[task] = s
    return out
