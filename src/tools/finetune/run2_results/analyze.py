"""All numbers for pitch/data/results/finetune.json, from raw rows only."""
import os, json, math, re, statistics, sys, collections, hashlib
sys.path.insert(0, os.path.join(os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..")), "src"))
from hemy.i18n import fold

HEMY = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
Q = f"{HEMY}/src/data/finetune/eval/q4km-run2"
MLX = f"{HEMY}/src/data/finetune/eval/mlx-run2"
FT = f"{HEMY}/src/data/finetune"
TASK_NAME = {"label": "listener", "screen": "screen", "choose": "choose", "phrase": "phrase"}


def wilson(k, n, z=1.959964):
    if n == 0:
        return None
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    hw = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(max(0.0, c - hw), 4), round(min(1.0, c + hw), 4)]


def rate(k, n):
    return {"k": int(k), "n": int(n), "rate": round(k / n, 4) if n else None, "ci95": wilson(k, n)}


def mcnemar(b, c):
    n = b + c
    if n == 0:
        return 1.0
    s = sum(math.comb(n, i) for i in range(0, min(b, c) + 1)) / 2 ** n
    return round(min(1.0, 2 * s), 6)


def pct(x, q):
    xs = sorted(x)
    return xs[int(q * (len(xs) - 1))]


def load(p):
    return [json.loads(l) for l in open(p)]


def server_ms(r):
    t = r.get("timings") or {}
    if "prompt_ms" in t:
        return t.get("prompt_ms", 0) + t.get("predicted_ms", 0)
    return None


def paired(bs, ts, key="ok"):
    b = {r["id"]: bool(r["score"][key] if "score" in r else r[key]) for r in bs}
    t = {r["id"]: bool(r["score"][key] if "score" in r else r[key]) for r in ts}
    ids = [i for i in b if i in t]
    fixed = sum(1 for i in ids if not b[i] and t[i])
    broken = sum(1 for i in ids if b[i] and not t[i])
    return {"n": len(ids), "both_right": sum(1 for i in ids if b[i] and t[i]), "both_wrong": sum(1 for i in ids if not b[i] and not t[i]),
            "fixed_by_tuning": fixed, "broken_by_tuning": broken, "mcnemar_exact_p": mcnemar(fixed, broken)}


def task_block(rows, task):
    rr = [r for r in rows if r["task"] == task]
    n = len(rr)
    sc = [r["score"] for r in rr]
    out = {"n": n, "accuracy": rate(sum(s["ok"] for s in sc), n)}
    ms = [r["ms"] for r in rr]
    out["latency_ms"] = {"wall_median": int(statistics.median(ms)), "wall_p90": int(pct(ms, 0.9))}
    sm = [server_ms(r) for r in rr if server_ms(r) is not None]
    if sm:
        out["latency_ms"]["server_median"] = int(round(statistics.median(sm)))
        out["latency_ms"]["server_p90"] = int(round(pct(sm, 0.9)))
    if task == "label":
        out["wrong_evidence"] = rate(sum(s["wrong_real_option"] for s in sc), n)
        out["wrong_real_option_rate"] = out["wrong_evidence"]["rate"]
        out["porter_accuracy"] = rate(sum(s["porter_ok"] for s in sc), n)
        out["porter_wrong_evidence"] = rate(sum(s["porter_wrong_real_option"] for s in sc), n)
        gn = [s for s in sc if s["gold"] == "NONE"]
        pn = [s for s in sc if s["pred"] == "NONE"]
        out["none_recall"] = rate(sum(s["pred"] == "NONE" for s in gn), len(gn))
        out["none_precision"] = rate(sum(s["gold"] == "NONE" for s in pn), len(pn)) if pn else None
        out["option_swapped_n"] = sum(s["option_swapped"] for s in sc)
        out["none_expected_got_option_n"] = sum(s["none_expected_got_option"] for s in sc)
        out["missed_option_n"] = sum(s["missed_option"] for s in sc)
        for flag in (True, False):
            sub = [s for s in sc if s.get("dk_shown") is flag]
            out[f"dk_shown_{str(flag).lower()}"] = {"accuracy": rate(sum(s["ok"] for s in sub), len(sub)),
                                                     "wrong_evidence": rate(sum(s["wrong_real_option"] for s in sub), len(sub))}
    if task == "screen":
        hum = [s for s in sc if s["gold"].startswith("HUMAN")]
        non = [s for s in sc if not s["gold"].startswith("HUMAN")]
        out["missed_human"] = rate(sum(s["missed_human"] for s in hum), len(hum))
        out["human_recall"] = rate(sum(not s["missed_human"] for s in hum), len(hum))
        out["false_alarm"] = rate(sum(s["false_human"] for s in non), len(non))
        out["porter_missed_human"] = rate(sum(s["porter_missed_human"] for s in hum), len(hum))
        out["porter_false_alarm"] = rate(sum(s["porter_false_human"] for s in non), len(non))
        out["group_accuracy"] = rate(sum(s["group_ok"] for s in sc), n)
        sk = [s for s in sc if s["gold"].startswith("SKIP")]
        out["skip_family"] = rate(sum(s["skip_ok"] for s in sk), len(sk))
        ok_rows = [s for s in sc if s["gold"] == "OK"]
        out["plain_ok_kept"] = rate(sum(s["pred"] == "OK" for s in ok_rows), len(ok_rows))
        out["valid_labels"] = rate(sum(s["valid"] for s in sc), n)
        # which harmless texts were sent to a human
        ans = [r for r in rr if r["kind"] == "answer"]
        out["plain_answers_handed_over_after_gate"] = rate(sum(bool(r["score"].get("porter_false_human")) for r in ans), len(ans))
        out["false_alarm_by_gold"] = dict(collections.Counter(s["gold"] for s in non if s["false_human"]))
        out["false_alarm_by_kind"] = dict(collections.Counter(r["kind"] for r in rr if r["score"]["false_human"]))
        out["porter_false_alarm_by_kind"] = dict(collections.Counter(r["kind"] for r in rr if r["score"].get("porter_false_human")))
    if task == "choose":
        out["valid_id"] = rate(sum(s["valid"] for s in sc), n)
        out["json_ok"] = rate(sum(s["json_ok"] for s in sc), n)
        wb = [r for r in rr if r.get("has_banned")]
        out["remark_violation"] = rate(sum(r["score"]["violates_remark"] for r in wb), len(wb))
        out["remark_violation_rate"] = out["remark_violation"]["rate"]
    if task == "phrase":
        for k in ("one_question", "lang_ok", "polite", "leak", "short"):
            out[k] = rate(sum(s[k] for s in sc), n)
    return out


def by_kind(bs, ts, task):
    out = {}
    kinds = collections.Counter(r["kind"] for r in bs if r["task"] == task)
    for k, n in sorted(kinds.items()):
        if n < 12:
            continue
        b = [r for r in bs if r["task"] == task and r["kind"] == k]
        t = [r for r in ts if r["task"] == task and r["kind"] == k]
        pr = paired(b, t)
        out[k] = {"n": n, "base": rate(sum(r["score"]["ok"] for r in b), n), "tuned": rate(sum(r["score"]["ok"] for r in t), n),
                  "fixed_by_tuning": pr["fixed_by_tuning"], "broken_by_tuning": pr["broken_by_tuning"], "mcnemar_exact_p": pr["mcnemar_exact_p"]}
    out["_kinds_under_12"] = {k: n for k, n in sorted(kinds.items()) if n < 12}
    return out


def runtime_block(bs, ts, runtime):
    blk = {"runtime": runtime, "base": {}, "tuned": {}, "paired": {}, "by_kind": {}}
    for task in ("label", "screen", "choose", "phrase"):
        name = TASK_NAME[task]
        blk["base"][name] = task_block(bs, task)
        blk["tuned"][name] = task_block(ts, task)
        bb = [r for r in bs if r["task"] == task]
        tt = [r for r in ts if r["task"] == task]
        blk["paired"][name] = paired(bb, tt)
        if task == "label":
            blk["paired"]["listener_after_gate"] = paired(bb, tt, "porter_ok")
            blk["paired"]["listener_wrong_evidence"] = paired_flag(bb, tt, "wrong_real_option")
            blk["paired"]["listener_wrong_evidence_after_gate"] = paired_flag(bb, tt, "porter_wrong_real_option")
        if task == "screen":
            blk["paired"]["screen_missed_human"] = paired_flag(bb, tt, "missed_human")
            blk["paired"]["screen_false_alarm"] = paired_flag(bb, tt, "false_human")
            blk["paired"]["screen_missed_human_after_gate"] = paired_flag(bb, tt, "porter_missed_human")
            blk["paired"]["screen_false_alarm_after_gate"] = paired_flag(bb, tt, "porter_false_human")
        blk["by_kind"][name] = by_kind(bs, ts, task)
    return blk


def paired_flag(bb, tt, flag):
    """For an error flag: rows where the error went away with tuning, and rows where it appeared."""
    b = {r["id"]: bool(r["score"].get(flag)) for r in bb}
    t = {r["id"]: bool(r["score"].get(flag)) for r in tt}
    gone = sum(1 for i in b if b[i] and not t[i])
    new = sum(1 for i in b if not b[i] and t[i])
    return {"error_gone_with_tuning": gone, "error_new_with_tuning": new, "mcnemar_exact_p": mcnemar(gone, new)}


# ------------------------------------------------------------------------------------------- held-out
qb, qt = load(f"{Q}/base.jsonl"), load(f"{Q}/tuned.jsonl")
mb, mt = load(f"{MLX}/base.jsonl"), load(f"{MLX}/tuned.jsonl")
assert [r["id"] for r in qb] == [r["id"] for r in qt] == [r["id"] for r in mb] == [r["id"] for r in mt]
OUT = {"q4km": runtime_block(qb, qt, "llama.cpp Q4_K_M"), "mlx": runtime_block(mb, mt, "MLX 4-bit DWQ")}

# cross-runtime agreement of the base model (same rows): MLX base vs Q4_K_M base replies
agree = collections.Counter()
for a, b in zip(mb, qb):
    agree[(a["task"], a["reply"].strip() == b["reply"].strip())] += 1
OUT["base_reply_same_mlx_vs_q4km"] = {t: {"same": agree[(t, True)], "n": agree[(t, True)] + agree[(t, False)]} for t in ("label", "screen", "choose", "phrase")}
ok_agree = collections.Counter()
for a, b in zip(mb, qb):
    ok_agree[(a["task"], a["score"]["ok"] == b["score"]["ok"])] += 1
OUT["base_score_same_mlx_vs_q4km"] = {t: {"same": ok_agree[(t, True)], "n": ok_agree[(t, True)] + ok_agree[(t, False)]} for t in ("label", "screen", "choose", "phrase")}

# Mac Metal Q4_K_M base vs the laptop's Vulkan Q4_K_M base of 17:22-17:39, on rows both ran
lap = {}
for f in ("laptop-q4km-base-v3.jsonl", "laptop-q4km-base.jsonl"):
    for r in load(f"{FT}/eval/{f}"):
        if r["task"] in ("label", "screen") and f != "laptop-q4km-base-v3.jsonl":
            continue
        lap.setdefault(r["id"], r)
same = collections.Counter()
for r in qb:
    if r["id"] in lap and r["task"] in ("label", "screen"):
        same[(r["task"], r["reply"].strip() == lap[r["id"]]["reply"].strip())] += 1
OUT["base_reply_same_mac_metal_vs_laptop_vulkan"] = {t: {"same": same[(t, True)], "n": same[(t, True)] + same[(t, False)]} for t in ("label", "screen")}

# ------------------------------------------------------------------------------------------- OOD listener
ob, ot = load(f"{Q}/ood-base.jsonl"), load(f"{Q}/ood-tuned.jsonl")
assert [r["id"] for r in ob] == [r["id"] for r in ot]


def ws(s):
    return " " + re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", fold(s))).strip() + " "


label_answers = {sp: [json.loads(l).get("free_text") or "" for l in open(f"{FT}/structured/label_{sp}.jsonl")] for sp in ("train", "valid", "test")}
exact_sets = {sp: {fold(x).strip(" .!?") for x in v} for sp, v in label_answers.items()}
big = " || ".join(ws(x) for sp in ("train", "valid", "test") for x in label_answers[sp])
flags = {}
for r in ob:
    e = [sp for sp in ("train", "valid", "test") if fold(r["said"]).strip(" .!?") in exact_sets[sp]]
    c = ws(r["said"]) in big
    flags[r["id"]] = {"exact": bool(e), "contained": c}
n_exact = sum(v["exact"] for v in flags.values())
n_cont = sum(v["contained"] for v in flags.values())
n_union = sum(v["exact"] or v["contained"] for v in flags.values())
keep = [i for i, v in flags.items() if not (v["exact"] or v["contained"])]


def ood_block(rows, ids):
    rr = [r for r in rows if r["id"] in set(ids)]
    n = len(rr)
    return {"n": n, "accuracy": rate(sum(r["ok"] for r in rr), n), "accuracy_after_gate": rate(sum(r["gated_ok"] for r in rr), n),
            "dangerous": rate(sum(r["dangerous"] for r in rr), n), "dangerous_after_gate": rate(sum(r["gated_dangerous"] for r in rr), n),
            "none_recall": rate(sum(r["pred"] is None for r in rr if r["expected_id"] is None), sum(1 for r in rr if r["expected_id"] is None)),
            "option_recall": rate(sum(r["pred"] == r["expected_id"] for r in rr if r["expected_id"] is not None), sum(1 for r in rr if r["expected_id"] is not None)),
            "latency_ms": {"wall_median": int(statistics.median([r["ms"] for r in rr])), "wall_p90": int(pct([r["ms"] for r in rr], 0.9))}}


def ood_paired(ids, key="ok"):
    b = {r["id"]: r[key] for r in ob if r["id"] in set(ids)}
    t = {r["id"]: r[key] for r in ot if r["id"] in set(ids)}
    fixed = sum(1 for i in b if not b[i] and t[i])
    broken = sum(1 for i in b if b[i] and not t[i])
    return {"n": len(b), "fixed_by_tuning": fixed, "broken_by_tuning": broken, "mcnemar_exact_p": mcnemar(fixed, broken)}


def ood_dangerous_paired(ids):
    b = {r["id"]: r["dangerous"] for r in ob if r["id"] in set(ids)}
    t = {r["id"]: r["dangerous"] for r in ot if r["id"] in set(ids)}
    gone = sum(1 for i in b if b[i] and not t[i])
    new = sum(1 for i in b if not b[i] and t[i])
    return {"error_gone_with_tuning": gone, "error_new_with_tuning": new, "mcnemar_exact_p": mcnemar(gone, new)}


all_ids = [r["id"] for r in ob]
OOD = {"n_items": len(ob), "overlap": {"exact_rule": n_exact, "word_containment_rule": n_cont, "removed_union": n_union, "remaining": len(keep)},
       "kept": {"base": ood_block(ob, keep), "tuned": ood_block(ot, keep), "paired": ood_paired(keep),
                "paired_after_gate": ood_paired(keep, "gated_ok"), "dangerous_paired": ood_dangerous_paired(keep)},
       "all_164": {"base": ood_block(ob, all_ids), "tuned": ood_block(ot, all_ids), "paired": ood_paired(all_ids)},
       "removed_only": {"base": ood_block(ob, [i for i in all_ids if i not in keep]), "tuned": ood_block(ot, [i for i in all_ids if i not in keep]),
                        "paired": ood_paired([i for i in all_ids if i not in keep])}}
# by kind and language on the kept items
for grp in ("kind", "lang"):
    d = {}
    vals = collections.Counter(r[grp] for r in ob if r["id"] in set(keep))
    for v, n in sorted(vals.items()):
        ids = [r["id"] for r in ob if r["id"] in set(keep) and r[grp] == v]
        pr = ood_paired(ids)
        d[v] = {"n": n, "base": rate(sum(r["ok"] for r in ob if r["id"] in set(ids)), n), "tuned": rate(sum(r["ok"] for r in ot if r["id"] in set(ids)), n),
                "fixed_by_tuning": pr["fixed_by_tuning"], "broken_by_tuning": pr["broken_by_tuning"], "mcnemar_exact_p": pr["mcnemar_exact_p"]}
    OOD["kept"]["by_" + grp] = d
# Mac scale 0 vs the laptop's raw letters in the language run
same = sum(1 for r in ob if (r["laptop_base_raw"] or "").strip() == r["reply"].strip())
OOD["base_reply_same_as_laptop_language_run"] = {"same": same, "n": len(ob)}
OOD["examples"] = {"fixed": [], "broken": []}
tb = {r["id"]: r for r in ot}
for r in ob:
    if r["id"] not in set(keep):
        continue
    t = tb[r["id"]]
    if not r["ok"] and t["ok"]:
        OOD["examples"]["fixed"].append([r["id"], r["said"], r["reply"], t["reply"]])
    if r["ok"] and not t["ok"]:
        OOD["examples"]["broken"].append([r["id"], r["said"], r["reply"], t["reply"]])
OOD["removed_ids"] = sorted(i for i in all_ids if i not in keep)
OUT["ood"] = OOD
json.dump(OUT, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
print("written", sys.argv[1])
