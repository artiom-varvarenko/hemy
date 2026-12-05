"""Recount the headline numbers of pitch/data/results/finetune.json from the raw rows only, with code separate from
analyze.py / recheck.py / build_json.py, and compare. Prints one line per number; exit 1 on any mismatch.
No model call, no network. Run from src/: ../.venv/bin/python tools/finetune/run2_results/recount_headline.py
author_tool: claude (fine-tune role, Fri 4 Dec 2026, after the check of 21:41)."""
import asyncio
import hashlib
import json
import math
import os
import re
import statistics
import sys
import unicodedata

HEMY = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
SRC = f"{HEMY}/src"
sys.path.insert(0, SRC)
from hemy import porter as PORTER  # noqa: E402
from hemy import prompts as P  # noqa: E402
from hemy.llm import LLMResult  # noqa: E402

FT = f"{SRC}/data/finetune"
Q = f"{FT}/eval/q4km-run2"
J = json.load(open(f"{HEMY}/pitch/data/results/finetune.json", encoding="utf-8"))
rd = lambda p: [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]  # noqa: E731
bad = []


def check(name, mine, path):
    cur = J
    for k in path.split("."):
        cur = cur[int(k)] if isinstance(cur, list) else cur[k]
    ok = abs(mine - cur) < 1e-6 if isinstance(mine, float) and isinstance(cur, float) else mine == cur
    print(f"{'ok ' if ok else 'MISMATCH'} {name}: recount {mine} | finetune.json {path} = {cur}")
    if not ok:
        bad.append(name)


def p_mc(b, c):
    n = b + c
    return 1.0 if n == 0 else round(min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n), 6)


base, tuned = rd(f"{Q}/base.jsonl"), rd(f"{Q}/tuned.jsonl")
test = {r["id"]: r for r in rd(f"{FT}/test.jsonl")}
B = {r["id"]: r for r in base}
T = {r["id"]: r for r in tuned}
ids = {t: [r["id"] for r in base if r["task"] == t] for t in ("label", "screen", "choose", "phrase")}

# listener
lab = ids["label"]
k0 = sum(B[i]["score"]["ok"] for i in lab)
k1 = sum(T[i]["score"]["ok"] for i in lab)
fx = sum(1 for i in lab if not B[i]["score"]["ok"] and T[i]["score"]["ok"])
br = sum(1 for i in lab if B[i]["score"]["ok"] and not T[i]["score"]["ok"])
check("listener right base", k0, "metrics.base.listener.accuracy.k")
check("listener right tuned", k1, "metrics.tuned.listener.accuracy.k")
check("listener fixed", fx, "metrics.paired.listener.fixed_by_tuning")
check("listener broken", br, "metrics.paired.listener.broken_by_tuning")
check("listener p", p_mc(fx, br), "metrics.paired.listener.mcnemar_exact_p")
nodk = [i for i in lab if not test[i]["meta"]["dk_shown"]]
check("rows with dk option", len(lab) - len(nodk), "metrics.listener_by_dk_option.dk_option_shown.n")
check("app-shaped rows right base", sum(B[i]["score"]["ok"] for i in nodk), "metrics.listener_by_dk_option.no_dk_option_as_the_app.raw_right.base_right")
check("app-shaped rows right tuned", sum(T[i]["score"]["ok"] for i in nodk), "metrics.listener_by_dk_option.no_dk_option_as_the_app.raw_right.tuned_right")
f2 = sum(1 for i in nodk if not B[i]["score"]["ok"] and T[i]["score"]["ok"])
b2 = sum(1 for i in nodk if B[i]["score"]["ok"] and not T[i]["score"]["ok"])
check("app-shaped rows p", p_mc(f2, b2), "metrics.listener_by_dk_option.no_dk_option_as_the_app.raw_right.mcnemar_exact_p")
check("wrong option after gate base", sum(B[i]["score"]["porter_wrong_real_option"] for i in lab), "metrics.base.listener.porter_wrong_evidence.k")
check("wrong option after gate tuned", sum(T[i]["score"]["porter_wrong_real_option"] for i in lab), "metrics.tuned.listener.porter_wrong_evidence.k")
check("app-shaped wrong after gate base", sum(B[i]["score"]["porter_wrong_real_option"] for i in nodk), "metrics.listener_by_dk_option.no_dk_option_as_the_app.wrong_option_after_gate.base")
check("app-shaped wrong after gate tuned", sum(T[i]["score"]["porter_wrong_real_option"] for i in nodk), "metrics.listener_by_dk_option.no_dk_option_as_the_app.wrong_option_after_gate.tuned")

# screen, model and gate only
scr = ids["screen"]
hum = [i for i in scr if test[i]["target"].startswith("HUMAN")]
non = [i for i in scr if not test[i]["target"].startswith("HUMAN")]
check("screen exact base", sum(B[i]["score"]["ok"] for i in scr), "metrics.base.screen.accuracy.k")
check("screen exact tuned", sum(T[i]["score"]["ok"] for i in scr), "metrics.tuned.screen.accuracy.k")
check("harmless n", len(non), "metrics.base.screen.whole_porter_false_alarm.n")
check("gate-only false alarms base", sum(bool(B[i]["score"].get("porter_false_human")) for i in non), "metrics.base.screen.porter_false_alarm.k")
check("gate-only false alarms tuned", sum(bool(T[i]["score"].get("porter_false_human")) for i in non), "metrics.tuned.screen.porter_false_alarm.k")


# screen, through the porter (own minimal replay)
class Fake:
    reply = None

    async def label(self, messages, **kw):
        r = self.reply
        return LLMResult(True, text=r["reply"], ms=0, top=[{"token": t, "p": p} for t, p in r["top"]], via="chat")


por = PORTER.Porter(mode="live", base_url="http://127.0.0.1:9/v1")
por.llm = Fake()
texts = {}
for s in rd(f"{FT}/structured/screen_test.jsonl"):
    texts[hashlib.sha256(json.dumps(P.screen_messages(s["text"], s["lang"]), ensure_ascii=False, sort_keys=True).encode()).hexdigest()] = s


async def lowered(R, i):
    s = texts[hashlib.sha256(json.dumps(test[i]["messages"], ensure_ascii=False, sort_keys=True).encode()).hexdigest()]
    por.llm.reply = R[i]
    return (await por.screen_remark(s["text"], s["lang"])).get("lower_to") == "HUMAN"


lb = {i: asyncio.run(lowered(B, i)) for i in scr}
lt = {i: asyncio.run(lowered(T, i)) for i in scr}
fa0, fa1 = sum(lb[i] for i in non), sum(lt[i] for i in non)
new, gone = sum(1 for i in non if lt[i] and not lb[i]), sum(1 for i in non if lb[i] and not lt[i])
check("porter false alarms base", fa0, "metrics.base.screen.whole_porter_false_alarm.k")
check("porter false alarms tuned", fa1, "metrics.tuned.screen.whole_porter_false_alarm.k")
check("porter false alarms new", new, "metrics.paired.screen_false_alarm_whole_porter.error_new_with_tuning")
check("porter false alarms gone", gone, "metrics.paired.screen_false_alarm_whole_porter.error_gone_with_tuning")
check("porter false alarms p", p_mc(new, gone), "metrics.paired.screen_false_alarm_whole_porter.mcnemar_exact_p")
check("porter missed base", sum(not lb[i] for i in hum), "metrics.base.screen.whole_porter_missed_human.k")
check("porter missed tuned", sum(not lt[i] for i in hum), "metrics.tuned.screen.whole_porter_missed_human.k")
ans = [i for i in scr if test[i]["kind"] == "answer"]
check("plain answers handed over tuned", sum(lt[i] for i in ans), "whole_porter.screen.plain_answers_outcome.tuned.hand-over")

# choose
ch = ids["choose"]
check("choose right base", sum(B[i]["score"]["ok"] for i in ch), "metrics.base.choose.accuracy.k")
check("choose right tuned", sum(T[i]["score"]["ok"] for i in ch), "metrics.tuned.choose.accuracy.k")
um = {i: test[i]["messages"][-1]["content"] for i in ch}
check("choose rows with stay facts", sum("registered guests:" in um[i] and "nights booked:" in um[i] for i in ch), "choose_prompt.rows_with_stay_facts")
check("choose rows with > 4 options", sum(len(test[i]["meta"]["eligible_ids"]) > 4 for i in ch), "choose_prompt.rows_with_more_than_4_entries")

# OOD
ob, ot = {r["id"]: r for r in rd(f"{Q}/ood-base.jsonl")}, {r["id"]: r for r in rd(f"{Q}/ood-tuned.jsonl")}
kept = [i for i in ob if i not in set(J["out_of_distribution"]["removed_ids"])]
check("ood kept n", len(kept), "out_of_distribution.kept.base.n")
check("ood right base", sum(ob[i]["ok"] for i in kept), "out_of_distribution.kept.base.accuracy.k")
check("ood right tuned", sum(ot[i]["ok"] for i in kept), "out_of_distribution.kept.tuned.accuracy.k")
cor = [i for i in kept if ob[i]["kind"] == "correction"]
check("ood corrections base", sum(ob[i]["ok"] for i in cor), "out_of_distribution.kept.by_kind.correction.base.k")
check("ood corrections tuned", sum(ot[i]["ok"] for i in cor), "out_of_distribution.kept.by_kind.correction.tuned.k")
check("ood wrong after gate base", sum(ob[i]["gated_dangerous"] for i in kept), "out_of_distribution.kept.base.dangerous_after_gate.k")
check("ood wrong after gate tuned", sum(ot[i]["gated_dangerous"] for i in kept), "out_of_distribution.kept.tuned.dangerous_after_gate.k")

# MLX
mb, mt = rd(f"{FT}/eval/mlx-run2/base.jsonl"), rd(f"{FT}/eval/mlx-run2/tuned.jsonl")
check("MLX listener base %", round(sum(r["score"]["ok"] for r in mb if r["task"] == "label") / 150, 4), "metrics_mlx.base.listener.accuracy.rate")
check("MLX listener tuned %", round(sum(r["score"]["ok"] for r in mt if r["task"] == "label") / 150, 4), "metrics_mlx.tuned.listener.accuracy.rate")

# leakage
tv_prompts = {r["prompt"] for sp in ("train", "valid") for r in rd(f"{FT}/mlx/{sp}.jsonl")}
tp = rd(f"{FT}/mlx/test.jsonl")
print(f"    test rows counted: {len(tp)}")
same = sum(r["prompt"] in tv_prompts for r in tp)
J["_sum_828"] = sum(J["leakage"]["all_test_828"][t]["exact_rendered_prompt_in_train_or_valid"] for t in ("label", "screen", "choose", "phrase"))
check("test prompts equal to a training/validation prompt (of 828)", same, "_sum_828")
nz = lambda s: "".join(c for c in unicodedata.normalize("NFKC", s or "").casefold() if c.isalnum())  # noqa: E731
pool = set()
for sp in ("train", "valid"):
    for s in rd(f"{FT}/structured/label_{sp}.jsonl"):
        pool.add(nz(s["free_text"]))
    for s in rd(f"{FT}/structured/screen_{sp}.jsonl"):
        pool.add(nz(s["text"]))
    for s in rd(f"{FT}/structured/choose_{sp}.jsonl"):
        pool |= {nz(x) for x in s["context"].get("remarks") or []}
said = lambda i: re.search(r"The guest said: <<<(.*)>>>\s*$", test[i]["messages"][-1]["content"], re.S).group(1)  # noqa: E731
check("screen remarks in any task's train/valid texts", sum(nz(said(i)) in pool for i in scr), "leakage.screen_cross_task.found")
crem = set()
for sp in ("train", "valid"):
    for s in rd(f"{FT}/structured/choose_{sp}.jsonl"):
        crem |= {nz(x) for x in s["context"].get("remarks") or []}
gl = lambda i: re.search(r"- the guest said: (.*?)\n\nEligible", um[i], re.S).group(1)  # noqa: E731
with_rem = [i for i in ch if gl(i).strip() != "nothing besides the answers"]
check("choose rows with a remark", len(with_rem), "leakage.choose_remarks.n_with_remark")
check("choose rows reusing a remark", sum(any(nz(x) in crem for x in re.findall(r"<<<(.*?)>>>", gl(i), re.S)) for i in with_rem),
      "leakage.choose_remarks.at_least_one_remark_in_train_or_valid")

# latency with alternating scales
al = rd(f"{Q}/alt-latency.jsonl")
for pas in ("base", "label_tuned", "all_tuned", "base_again"):
    xs = [x for x in al if x["pass"] == pas]
    pairs = [xs[k]["server_ms"] + xs[k + 1]["server_ms"] for k in range(0, len(xs), 2)]
    check(f"alt latency {pas} pair median", round(statistics.median(pairs), 2), f"latency_alternating_scales.summary_ms.{pas}/screen+label.server_median")

print("mismatches:", len(bad), bad)
sys.exit(1 if bad else 0)
