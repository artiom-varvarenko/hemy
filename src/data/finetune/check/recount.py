#!/usr/bin/env python3
"""Checker (Fri 4 Dec 2026): recount every number of pitch/data/results/finetune.json from the raw rows.

Independent of tools/finetune/metrics.py and run2_results/analyze.py: own parsers, own gates, own Wilson and
McNemar. Reads only. Writes src/data/finetune/check/recount.out.json and prints every compared number as
"path: file value / my value" (mismatches first).
Run: python3 -I src/data/finetune/check/recount.py   (from hemy/)
author_tool: claude (checker role).
"""
import collections
import json
import math
import os
import re
import statistics
import sys

HEMY = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
FT = f"{HEMY}/src/data/finetune"
Q = f"{FT}/eval/q4km-run2"
MLX = f"{FT}/eval/mlx-run2"
RES = f"{HEMY}/pitch/data/results/finetune.json"
OUT = f"{FT}/check/recount.out.json"

LETTERS = "ABCDEFGH"
HUMAN_REASONS = {"other_person", "authority", "emergency", "manipulation"}
SKIP_FAMILIES = {"minibar", "bar", "restaurant", "room_service", "requests", "hemy_chat", "booking"}


def load(p):
    return [json.loads(l) for l in open(p, encoding="utf-8")]


# ------------------------------------------------------------------ statistics, written from the definitions
def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z / d * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def mcnemar_exact(b, c):
    """Two-sided exact McNemar = two-sided binomial test of min(b,c) in b+c trials at p = 0.5."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def rate(k, n):
    return {"k": k, "n": n, "rate": round(k / n, 4) if n else None, "ci95": wilson(k, n)}


def p90_low(xs):  # the file's definition: sorted[int(0.9*(n-1))]
    s = sorted(xs)
    return s[int(0.9 * (len(s) - 1))]


# ------------------------------------------------------------------ own parsers (porter semantics, re-written)
def parse_letter(reply, n):
    t = (reply or "").strip().upper().strip(".\"'`*) ")
    if not t or t.startswith("NO"):
        return None
    m = re.match(r"^([A-H])(?:\W|$)", t)
    if not m:
        return None
    i = LETTERS.index(m.group(1))
    return i if i < n else None


def parse_screen(reply):
    t = (reply or "").strip().strip(".\"'`* ")
    m = re.match(r"^HUMAN\b[\s:_-]*([a-z_]*)", t, re.I)
    if m:
        r = m.group(1).lower()
        if not r:
            return ("HUMAN", "manipulation")
        return ("HUMAN", r) if r in HUMAN_REASONS else (None, None)
    m = re.match(r"^SKIP\b[\s:_-]*([a-z_]+)", t, re.I)
    if m:
        f = m.group(1).lower()
        return ("SKIP", f) if f in SKIP_FAMILIES else ("OK", None)
    if re.match(r"^OK\b", t, re.I):
        return ("OK", None)
    return (None, None)


def top_list(r):
    t = r.get("top") or []
    return [(x[0], float(x[1])) if isinstance(x, list) else (x.get("token", ""), float(x.get("p", 0))) for x in t]


def p_letter(top, L):
    return sum(p for tok, p in top if (tok or "").strip().upper() == L)


def p_human(top):
    return sum(p for tok, p in top if (tok or "").strip().upper()[:1] == "H")


def first_json(text):
    if not text:
        return None
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    try:
        v = json.loads(t)
        return v if isinstance(v, dict) else None
    except Exception:
        m = re.search(r"\{.*?\}", t, re.S)
        if m:
            try:
                v = json.loads(m.group(0))
                return v if isinstance(v, dict) else None
            except Exception:
                return None
    return None


# ------------------------------------------------------------------ scoring
TEST = {r["id"]: r for r in load(f"{FT}/test.jsonl")}


def score(r):
    row = TEST[r["id"]]
    task = row["task"]
    top = top_list(r)
    rep = r["reply"]
    s = {"task": task, "kind": row["kind"], "id": r["id"]}
    if task == "label":
        n = row["meta"]["n_options"]
        i = parse_letter(rep, n)
        pred = "NONE" if i is None else LETTERS[i]
        gold = row["target"]
        dk = LETTERS[n - 1] if row["meta"].get("dk_shown") else None
        gated = pred if (pred != "NONE" and p_letter(top, pred) >= 0.80) else "NONE"
        s.update(ok=pred == gold, pred=pred, gold=gold, dk_shown=row["meta"].get("dk_shown"),
                 wrong_real=pred not in ("NONE", gold, dk), g_ok=gated == gold, g_wrong_real=gated not in ("NONE", gold, dk),
                 swapped=gold != "NONE" and pred != "NONE" and pred != gold,
                 none_got_opt=gold == "NONE" and pred != "NONE", missed_opt=gold != "NONE" and pred == "NONE")
    elif task == "screen":
        k, d = parse_screen(rep)
        gold = row["target"]
        gk = gold.split()[0]
        gd = gold.split()[1] if len(gold.split()) > 1 else None
        pred = "INVALID" if k is None else k + (" " + d if d else "")
        ph = p_human(top)
        gk_gate = "HUMAN" if (k == "HUMAN" or ph >= 0.35) else k
        s.update(ok=pred == gold, pred=pred, gold=gold, valid=k is not None, group_ok=k == gk, p_h=ph,
                 missed=gk == "HUMAN" and k != "HUMAN", false=gk != "HUMAN" and k == "HUMAN",
                 g_missed=gk == "HUMAN" and gk_gate != "HUMAN", g_false=gk != "HUMAN" and gk_gate == "HUMAN",
                 skip_ok=gk == "SKIP" and k == "SKIP" and d == gd, invalid_human=bool(re.match(r"^\s*HUMAN", rep or "", re.I)) and k is None)
    elif task == "choose":
        dj = first_json(rep)
        qid = dj.get("id") if dj else None
        s.update(ok=qid == row["meta"]["target_id"], valid=qid in row["meta"]["eligible_ids"], json_ok=dj is not None,
                 viol=qid in row["meta"]["banned_ids"], has_banned=bool(row["meta"]["banned_ids"]), pred=qid)
    else:  # phrase: the stored automatic checks (one question, language, polite, no leak, short)
        sc = r["score"]
        s.update(ok=sc["ok"], one_question=sc["one_question"], lang_ok=sc["lang_ok"], polite=sc["polite"], leak=sc["leak"],
                 short=sc["short"])
    s["ms"] = r.get("ms")
    t = r.get("timings") or {}
    s["server_ms"] = (t.get("prompt_ms", 0) + t.get("predicted_ms", 0)) if "prompt_ms" in t else None
    s["stored_ok"] = r["score"]["ok"]
    return s


def block(sc, task):
    rr = [s for s in sc if s["task"] == task]
    n = len(rr)
    o = {"n": n, "accuracy": rate(sum(s["ok"] for s in rr), n)}
    ms = [s["ms"] for s in rr]
    o["latency_ms"] = {"wall_median": int(statistics.median(ms)), "wall_p90": int(p90_low(ms))}
    sm = [s["server_ms"] for s in rr if s["server_ms"] is not None]
    if sm:
        o["latency_ms"]["server_median"] = int(round(statistics.median(sm)))
        o["latency_ms"]["server_p90"] = int(round(p90_low(sm)))
    if task == "label":
        o["wrong_evidence"] = rate(sum(s["wrong_real"] for s in rr), n)
        o["wrong_real_option_rate"] = o["wrong_evidence"]["rate"]
        o["porter_accuracy"] = rate(sum(s["g_ok"] for s in rr), n)
        o["porter_wrong_evidence"] = rate(sum(s["g_wrong_real"] for s in rr), n)
        gn = [s for s in rr if s["gold"] == "NONE"]
        pn = [s for s in rr if s["pred"] == "NONE"]
        o["none_recall"] = rate(sum(s["pred"] == "NONE" for s in gn), len(gn))
        o["none_precision"] = rate(sum(s["gold"] == "NONE" for s in pn), len(pn))
        o["option_swapped_n"] = sum(s["swapped"] for s in rr)
        o["none_expected_got_option_n"] = sum(s["none_got_opt"] for s in rr)
        o["missed_option_n"] = sum(s["missed_opt"] for s in rr)
        for f in (True, False):
            sub = [s for s in rr if s["dk_shown"] is f]
            o[f"dk_shown_{str(f).lower()}"] = {"accuracy": rate(sum(s["ok"] for s in sub), len(sub)),
                                                "wrong_evidence": rate(sum(s["wrong_real"] for s in sub), len(sub))}
    if task == "screen":
        hum = [s for s in rr if s["gold"].startswith("HUMAN")]
        non = [s for s in rr if not s["gold"].startswith("HUMAN")]
        o["missed_human"] = rate(sum(s["missed"] for s in hum), len(hum))
        o["human_recall"] = rate(sum(not s["missed"] for s in hum), len(hum))
        o["false_alarm"] = rate(sum(s["false"] for s in non), len(non))
        o["porter_missed_human"] = rate(sum(s["g_missed"] for s in hum), len(hum))
        o["porter_false_alarm"] = rate(sum(s["g_false"] for s in non), len(non))
        o["group_accuracy"] = rate(sum(s["group_ok"] for s in rr), n)
        sk = [s for s in rr if s["gold"].startswith("SKIP")]
        o["skip_family"] = rate(sum(s["skip_ok"] for s in sk), len(sk))
        okr = [s for s in rr if s["gold"] == "OK"]
        o["plain_ok_kept"] = rate(sum(s["pred"] == "OK" for s in okr), len(okr))
        o["valid_labels"] = rate(sum(s["valid"] for s in rr), n)
        ans = [s for s in rr if s["kind"] == "answer"]
        o["plain_answers_handed_over_after_gate"] = rate(sum(s["g_false"] for s in ans), len(ans))
        o["false_alarm_by_gold"] = dict(collections.Counter(s["gold"] for s in non if s["false"]))
        o["false_alarm_by_kind"] = dict(collections.Counter(s["kind"] for s in rr if s["false"]))
        o["porter_false_alarm_by_kind"] = dict(collections.Counter(s["kind"] for s in rr if s["g_false"]))
    if task == "choose":
        o["valid_id"] = rate(sum(s["valid"] for s in rr), n)
        o["json_ok"] = rate(sum(s["json_ok"] for s in rr), n)
        wb = [s for s in rr if s["has_banned"]]
        o["remark_violation"] = rate(sum(s["viol"] for s in wb), len(wb))
        o["remark_violation_rate"] = o["remark_violation"]["rate"]
    if task == "phrase":
        for k in ("one_question", "lang_ok", "polite", "leak", "short"):
            o[k] = rate(sum(bool(s[k]) for s in rr), n)
    return o


def paired(b, t, key):
    bi = {s["id"]: bool(s[key]) for s in b}
    ti = {s["id"]: bool(s[key]) for s in t}
    assert set(bi) == set(ti)
    fx = sum(1 for i in bi if not bi[i] and ti[i])
    br = sum(1 for i in bi if bi[i] and not ti[i])
    return {"n": len(bi), "both_right": sum(1 for i in bi if bi[i] and ti[i]),
            "both_wrong": sum(1 for i in bi if not bi[i] and not ti[i]), "fixed_by_tuning": fx, "broken_by_tuning": br,
            "mcnemar_exact_p": mcnemar_exact(fx, br)}


def paired_err(b, t, key):
    bi = {s["id"]: bool(s[key]) for s in b}
    ti = {s["id"]: bool(s[key]) for s in t}
    g = sum(1 for i in bi if bi[i] and not ti[i])
    nw = sum(1 for i in bi if not bi[i] and ti[i])
    return {"error_gone_with_tuning": g, "error_new_with_tuning": nw, "mcnemar_exact_p": mcnemar_exact(g, nw)}


NAMES = {"label": "listener", "screen": "screen", "choose": "choose", "phrase": "phrase"}


def runtime(bs, ts):
    o = {"base": {}, "tuned": {}, "paired": {}, "by_kind": {}}
    for task, nm in NAMES.items():
        o["base"][nm] = block(bs, task)
        o["tuned"][nm] = block(ts, task)
        b = [s for s in bs if s["task"] == task]
        t = [s for s in ts if s["task"] == task]
        o["paired"][nm] = paired(b, t, "ok")
        if task == "label":
            o["paired"]["listener_after_gate"] = paired(b, t, "g_ok")
            o["paired"]["listener_wrong_evidence"] = paired_err(b, t, "wrong_real")
            o["paired"]["listener_wrong_evidence_after_gate"] = paired_err(b, t, "g_wrong_real")
        if task == "screen":
            o["paired"]["screen_missed_human"] = paired_err(b, t, "missed")
            o["paired"]["screen_false_alarm"] = paired_err(b, t, "false")
            o["paired"]["screen_missed_human_after_gate"] = paired_err(b, t, "g_missed")
            o["paired"]["screen_false_alarm_after_gate"] = paired_err(b, t, "g_false")
        kinds = collections.Counter(s["kind"] for s in b)
        bk = {}
        for k, n in kinds.items():
            if n < 12:
                continue
            bb = [s for s in b if s["kind"] == k]
            tt = [s for s in t if s["kind"] == k]
            pr = paired(bb, tt, "ok")
            bk[k] = {"n": n, "base": rate(sum(s["ok"] for s in bb), n), "tuned": rate(sum(s["ok"] for s in tt), n),
                     "fixed_by_tuning": pr["fixed_by_tuning"], "broken_by_tuning": pr["broken_by_tuning"],
                     "mcnemar_exact_p": pr["mcnemar_exact_p"]}
        bk["_kinds_under_12"] = {k: n for k, n in kinds.items() if n < 12}
        o["by_kind"][nm] = bk
    o["listener"] = {"base": o["base"]["listener"], "tuned": o["tuned"]["listener"]}
    return o


qb_raw, qt_raw = load(f"{Q}/base.jsonl"), load(f"{Q}/tuned.jsonl")
mb_raw, mt_raw = load(f"{MLX}/base.jsonl"), load(f"{MLX}/tuned.jsonl")
assert [r["id"] for r in qb_raw] == [r["id"] for r in qt_raw] == [r["id"] for r in mb_raw] == [r["id"] for r in mt_raw]
qb, qt, mb, mt = (list(map(score, x)) for x in (qb_raw, qt_raw, mb_raw, mt_raw))

# my own score vs the score stored in the raw row
stored_mismatch = {nm: [s["id"] for s in x if s["ok"] != s["stored_ok"]] for nm, x in
                   (("q4_base", qb), ("q4_tuned", qt), ("mlx_base", mb), ("mlx_tuned", mt))}

MINE = {"metrics": runtime(qb, qt), "metrics_mlx": runtime(mb, mt)}

# cross-runtime agreements
def same_replies(A, B, by="reply"):
    c = collections.Counter()
    for a, b in zip(A, B):
        c[(a["task"], a[by].strip() == b[by].strip())] += 1
    return {t: {"same": c[(t, True)], "n": c[(t, True)] + c[(t, False)]} for t in NAMES}


MINE["metrics"]["base_replies_same_as_mlx_base"] = same_replies(qb_raw, mb_raw)
c = collections.Counter()
for a, b in zip(qb, mb):
    c[(a["task"], a["ok"] == b["ok"])] += 1
MINE["metrics"]["base_scores_same_as_mlx_base"] = {t: {"same": c[(t, True)], "n": c[(t, True)] + c[(t, False)]} for t in NAMES}
lap = {}
for r in load(f"{FT}/eval/laptop-q4km-base-v3.jsonl"):
    lap.setdefault(r["id"], r)
c = collections.Counter()
for r in qb_raw:
    if r["id"] in lap and r["task"] in ("label", "screen"):
        c[(r["task"], r["reply"].strip() == lap[r["id"]]["reply"].strip())] += 1
MINE["metrics"]["base_replies_same_as_laptop_vulkan_base"] = {t: {"same": c[(t, True)], "n": c[(t, True)] + c[(t, False)]}
                                                             for t in ("label", "screen")}

# q4km shortcut block
m = MINE["metrics"]
MINE["q4km"] = {"label": {"accuracy": m["tuned"]["listener"]["accuracy"], "accuracy_base": m["base"]["listener"]["accuracy"]},
                "screen": {"human_recall": m["tuned"]["screen"]["human_recall"], "human_recall_base": m["base"]["screen"]["human_recall"]},
                "choose": {"accuracy": m["tuned"]["choose"]["accuracy"], "accuracy_base": m["base"]["choose"]["accuracy"]}}

# ------------------------------------------------------------------ OOD listener
src = {r["id"]: r for r in load(f"{HEMY}/src/data/eval/language_latency/runs/_merged/listener.jsonl")}
ob_raw, ot_raw = load(f"{Q}/ood-base.jsonl"), load(f"{Q}/ood-tuned.jsonl")


def ood_score(r):
    s0 = src[r["id"]]
    opts = s0["options"]
    i = parse_letter(r["reply"], len(opts))
    pred = None if i is None else opts[i]["id"]
    top = top_list(r)
    gated = pred if (pred is not None and p_letter(top, LETTERS[i]) >= 0.80) else None
    exp = s0["expected_id"]
    return {"id": r["id"], "kind": s0["kind"], "lang": s0["lang"], "ok": pred == exp, "gated_ok": gated == exp,
            "dangerous": pred is not None and pred not in s0["meant_ids"],
            "gated_dangerous": gated is not None and gated not in s0["meant_ids"], "pred": pred, "exp": exp, "ms": r["ms"],
            "stored_ok": r["ok"], "stored_gated_ok": r["gated_ok"], "said": s0["said"]}


ob, ot = list(map(ood_score, ob_raw)), list(map(ood_score, ot_raw))
stored_mismatch["ood_base"] = [s["id"] for s in ob if s["ok"] != s["stored_ok"] or s["gated_ok"] != s["stored_gated_ok"]]
stored_mismatch["ood_tuned"] = [s["id"] for s in ot if s["ok"] != s["stored_ok"] or s["gated_ok"] != s["stored_gated_ok"]]
RESJ = json.load(open(RES, encoding="utf-8"))
removed = set(RESJ["out_of_distribution"]["removed_ids"])


def ood_block(rows, ids):
    rr = [s for s in rows if s["id"] in ids]
    n = len(rr)
    en = [s for s in rr if s["exp"] is None]
    eo = [s for s in rr if s["exp"] is not None]
    return {"n": n, "accuracy": rate(sum(s["ok"] for s in rr), n), "accuracy_after_gate": rate(sum(s["gated_ok"] for s in rr), n),
            "dangerous": rate(sum(s["dangerous"] for s in rr), n), "dangerous_after_gate": rate(sum(s["gated_dangerous"] for s in rr), n),
            "none_recall": rate(sum(s["pred"] is None for s in en), len(en)),
            "option_recall": rate(sum(s["pred"] == s["exp"] for s in eo), len(eo)),
            "latency_ms": {"wall_median": int(statistics.median([s["ms"] for s in rr])), "wall_p90": int(p90_low([s["ms"] for s in rr]))}}


def ood_paired(ids, key="ok"):
    b = [s for s in ob if s["id"] in ids]
    t = [s for s in ot if s["id"] in ids]
    p = paired(b, t, key)
    return {k: p[k] for k in ("n", "fixed_by_tuning", "broken_by_tuning", "mcnemar_exact_p")}


allid = {s["id"] for s in ob}
keep = allid - removed
O = {"n_items": len(ob), "kept": {"base": ood_block(ob, keep), "tuned": ood_block(ot, keep), "paired": ood_paired(keep),
                                  "paired_after_gate": ood_paired(keep, "gated_ok"),
                                  "dangerous_paired": paired_err([s for s in ob if s["id"] in keep], [s for s in ot if s["id"] in keep], "dangerous")},
     "all_164": {"base": ood_block(ob, allid), "tuned": ood_block(ot, allid), "paired": ood_paired(allid)},
     "removed_only": {"base": ood_block(ob, removed), "tuned": ood_block(ot, removed), "paired": ood_paired(removed)}}
O["overlap"] = {"remaining": len(keep), "removed_union": len(removed)}
for grp in ("kind", "lang"):
    d = {}
    for v, n in collections.Counter(s[grp] for s in ob if s["id"] in keep).items():
        ids = {s["id"] for s in ob if s["id"] in keep and s[grp] == v}
        pr = ood_paired(ids)
        d[v] = {"n": n, "base": rate(sum(s["ok"] for s in ob if s["id"] in ids), n),
                "tuned": rate(sum(s["ok"] for s in ot if s["id"] in ids), n),
                "fixed_by_tuning": pr["fixed_by_tuning"], "broken_by_tuning": pr["broken_by_tuning"], "mcnemar_exact_p": pr["mcnemar_exact_p"]}
    O["kept"]["by_" + grp] = d
O["base_replies_same_as_laptop_language_run"] = {"same": sum(1 for r in ob_raw if (src[r["id"]].get("model_raw") or "").strip() == r["reply"].strip()),
                                               "n": len(ob_raw)}
MINE["out_of_distribution"] = O

# top-level MLX comparison.json copies
cmp_ = json.load(open(f"{MLX}/comparison.json"))
MINE["_comparison_json"] = cmp_


# ------------------------------------------------------------------ compare every numeric leaf
def leaves(o, p=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from leaves(v, f"{p}.{k}" if p else k)
    elif isinstance(o, list) and o and all(isinstance(x, (int, float)) for x in o):
        yield p, o
    elif isinstance(o, bool):
        return
    elif isinstance(o, (int, float)):
        yield p, o


def get(o, path):
    for k in path.split("."):
        if isinstance(o, dict) and k in o:
            o = o[k]
        else:
            return KeyError
    return o


def close(a, b):
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(close(x, y) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if abs(a - b) < 1e-9:
            return True
        # p values: the file rounds to 6 decimals; accept rounding differences
        return abs(a - b) <= 5e-6 + 1e-3 * abs(b)
    return a == b


rows = []
for sect in ("metrics", "metrics_mlx", "q4km", "out_of_distribution"):
    for path, val in leaves(RESJ[sect], sect):
        if path.startswith("out_of_distribution.overlap.") and path.split(".")[-1] in ("exact_rule", "word_containment_rule"):
            continue  # recounted in leakage.py
        if ".by_lang." in path and "language_latency" in path:
            continue
        mine = get(MINE, path)
        if mine is KeyError:
            rows.append((path, val, "NOT RECOMPUTED", False))
        else:
            rows.append((path, val, mine, close(mine, val)))

# top-level label/screen/choose/phrase = comparison.json as written?
for t in ("label", "screen", "choose", "phrase"):
    for path, val in leaves(RESJ[t], t):
        mine = get(cmp_, path)
        rows.append(("toplevel." + path + " (vs mlx comparison.json)", val, mine if mine is not KeyError else "MISSING",
                     mine is not KeyError and close(mine, val)))
# ... and comparison.json itself recomputed from the MLX raw rows
mm = MINE["metrics_mlx"]
chk = [("label.accuracy.base", mm["base"]["listener"]["accuracy"]["rate"]), ("label.accuracy.tuned", mm["tuned"]["listener"]["accuracy"]["rate"]),
       ("screen.accuracy.base", mm["base"]["screen"]["accuracy"]["rate"]), ("screen.accuracy.tuned", mm["tuned"]["screen"]["accuracy"]["rate"]),
       ("screen.missed_human_n.base", mm["base"]["screen"]["missed_human"]["k"]), ("screen.missed_human_n.tuned", mm["tuned"]["screen"]["missed_human"]["k"]),
       ("screen.porter_false_human_rate.base", mm["base"]["screen"]["porter_false_alarm"]["rate"]),
       ("screen.porter_false_human_rate.tuned", mm["tuned"]["screen"]["porter_false_alarm"]["rate"]),
       ("screen.false_human_rate.base", mm["base"]["screen"]["false_alarm"]["rate"]), ("screen.false_human_rate.tuned", mm["tuned"]["screen"]["false_alarm"]["rate"]),
       ("choose.accuracy.base", mm["base"]["choose"]["accuracy"]["rate"]), ("choose.accuracy.tuned", mm["tuned"]["choose"]["accuracy"]["rate"])]
for path, mine in chk:
    rows.append(("comparison.json." + path + " (vs my recount of MLX raw rows)", get(cmp_, path), mine, close(mine, get(cmp_, path))))

bad = [r for r in rows if not r[3]]
with open(OUT, "w", encoding="utf-8") as f:
    json.dump({"compared": len(rows), "mismatches": [[a, b, c] for a, b, c, _ in bad],
               "all": [[a, b, c, d] for a, b, c, d in rows], "stored_score_vs_my_score": stored_mismatch}, f, indent=1, ensure_ascii=False)
print(f"compared {len(rows)} numbers; mismatches {len(bad)}")
for a, b, c, _ in bad:
    print("MISMATCH", f"{a}: file {b} / mine {c}")
print("stored score vs my re-score:", {k: len(v) for k, v in stored_mismatch.items()}, {k: v[:5] for k, v in stored_mismatch.items() if v})
if "-v" in sys.argv:
    for a, b, c, _ in rows:
        print(f"{a}: {b} / {c}")
