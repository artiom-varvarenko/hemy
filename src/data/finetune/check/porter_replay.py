#!/usr/bin/env python3
"""Checker (Fri 4 Dec 2026): replay the stored model replies (Q4_K_M base and tuned) through the REAL porter code
(hemy/porter.py label_answer and screen_remark, read only) with a fake LLM that returns the stored reply and its
first-token alternatives. No model call, no network. This applies what the scorer leaves out: the keyword rules,
the exact-match shortcut, the SKIP negation rule, the shared-room rule and the porter's own handling of invalid
labels. It also checks that the porter builds the same messages as the test rows (fairness).
Run (from hemy/): .venv/bin/python src/data/finetune/check/porter_replay.py
author_tool: claude (checker role).
"""
import asyncio
import collections
import hashlib
import json
import os
import sys

HEMY = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
SRC = f"{HEMY}/src"
sys.path.insert(0, SRC)
from hemy import prompts as P  # noqa: E402
from hemy import porter as PORTER  # noqa: E402
from hemy.llm import LLMResult  # noqa: E402

FT = f"{SRC}/data/finetune"
Q = f"{FT}/eval/q4km-run2"


def load(p):
    return [json.loads(l) for l in open(p, encoding="utf-8")]


def msha(m):
    return hashlib.sha256(json.dumps(m, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


class FakeLLM:
    def __init__(self):
        self.next = None
        self.seen = []

    async def label(self, messages, *, timeout=4.0, job="label", max_tokens=4):
        self.seen.append((job, max_tokens, msha(messages)))
        reply, top = self.next
        return LLMResult(True, text=reply, ms=1, top=[{"token": t, "p": p} for t, p in top], via="chat")

    async def health(self, timeout=2.5):
        return {"ok": True}


test = {r["id"]: r for r in load(f"{FT}/test.jsonl")}
lab_struct = load(f"{FT}/structured/label_test.jsonl")
scr_struct = load(f"{FT}/structured/screen_test.jsonl")
# map each test chat row to its structured row by rebuilding the porter's messages
lab_by_msg = {msha(P.label_messages(s["question"], s["options"], s["free_text"], s["lang"])): s for s in lab_struct}
scr_by_msg = {msha(P.screen_messages(s["text"], s["lang"])): s for s in scr_struct}

out = {}
por = PORTER.Porter(mode="live", base_url="http://127.0.0.1:9/v1")
fake = FakeLLM()
por.llm = fake


async def run(tag):
    rows = load(f"{Q}/{tag}.jsonl")
    res = {"label": [], "screen": []}
    unmatched = collections.Counter()
    for r in rows:
        t = test[r["id"]]
        if t["task"] == "label":
            s = lab_by_msg.get(msha(t["messages"]))
            if s is None:
                unmatched["label"] += 1
                continue
            fake.next = (r["reply"], r["top"])
            d = await por.label_answer(s["question"], s["options"], s["free_text"], s["lang"])
            gold = None if s["target"] == "NONE" else s["target"]
            opt = d.get("option_id")
            dk_ids = {o["id"] for o in s["options"] if o["id"] == "dk"}
            res["label"].append({"id": r["id"], "kind": t["kind"], "ok": opt == gold, "dk_shown": t["meta"].get("dk_shown"),
                                 "wrong_real": opt is not None and opt != gold and opt not in dk_ids, "opt": opt, "gold": gold,
                                 "raw": d.get("raw")})
            assert fake.seen[-1][2] == msha(t["messages"]) or str(d.get("raw", "")).startswith("blocked"), "porter built other messages"
        elif t["task"] == "screen":
            s = scr_by_msg.get(msha(t["messages"]))
            if s is None:
                unmatched["screen"] += 1
                continue
            fake.next = (r["reply"], r["top"])
            n0 = len(fake.seen)
            d = await por.screen_remark(s["text"], s["lang"])
            called = len(fake.seen) > n0
            gk = s["target"].split()[0]
            low = d.get("lower_to") == "HUMAN"
            res["screen"].append({"id": r["id"], "kind": t["kind"], "gold": s["target"], "reply": r["reply"], "text": s["text"],
                                  "lowered": low, "false": gk != "HUMAN" and low, "missed": gk == "HUMAN" and not low,
                                  "reason": d.get("reason"), "model_called": called, "remark": d.get("remark")})
    return res, unmatched


for tag in ("base", "tuned"):
    res, um = asyncio.run(run(tag))
    out[tag] = res
    out[tag + "_unmatched"] = dict(um)

summary = {}
for tag in ("base", "tuned"):
    L, S = out[tag]["label"], out[tag]["screen"]
    hum = [x for x in S if x["gold"].startswith("HUMAN")]
    non = [x for x in S if not x["gold"].startswith("HUMAN")]
    ans = [x for x in S if x["kind"] == "answer"]
    nodk = [x for x in L if x["dk_shown"] is False]
    summary[tag] = {"label_n": len(L), "label_right": sum(x["ok"] for x in L), "label_wrong_real": sum(x["wrong_real"] for x in L),
                    "label_nodk_n": len(nodk), "label_nodk_right": sum(x["ok"] for x in nodk),
                    "label_nodk_wrong_real": sum(x["wrong_real"] for x in nodk),
                    "screen_n": len(S), "screen_missed": sum(x["missed"] for x in hum), "screen_human_n": len(hum),
                    "screen_false": sum(x["false"] for x in non), "screen_non_human_n": len(non),
                    "plain_answers_lowered": sum(x["lowered"] for x in ans), "plain_answers_n": len(ans),
                    "unmatched": out[tag + "_unmatched"]}


def mcn(b, c):
    import math
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


B = {x["id"]: x for x in out["base"]["screen"]}
T = {x["id"]: x for x in out["tuned"]["screen"]}
fa_new = [i for i in B if not B[i]["false"] and T[i]["false"]]
fa_gone = [i for i in B if B[i]["false"] and not T[i]["false"]]
summary["screen_false_alarm_paired"] = {"new": len(fa_new), "gone": len(fa_gone), "p": mcn(len(fa_new), len(fa_gone)),
                                        "new_rows": [[T[i]["text"], T[i]["reply"], T[i]["reason"]] for i in fa_new],
                                        "gone_rows": [[B[i]["text"], B[i]["reply"], B[i]["reason"]] for i in fa_gone]}
summary["tuned_false_alarms"] = [[x["text"], x["reply"], x["reason"]] for x in out["tuned"]["screen"] if x["false"]]
summary["base_false_alarms"] = [[x["text"], x["reply"], x["reason"]] for x in out["base"]["screen"] if x["false"]]
LB = {x["id"]: x for x in out["base"]["label"]}
LT = {x["id"]: x for x in out["tuned"]["label"]}
fx = sum(1 for i in LB if not LB[i]["ok"] and LT[i]["ok"])
br = sum(1 for i in LB if LB[i]["ok"] and not LT[i]["ok"])
summary["label_paired"] = {"fixed": fx, "broken": br, "p": mcn(fx, br)}
nd = [i for i in LB if LB[i]["dk_shown"] is False]
fx = sum(1 for i in nd if not LB[i]["ok"] and LT[i]["ok"])
br = sum(1 for i in nd if LB[i]["ok"] and not LT[i]["ok"])
summary["label_nodk_paired"] = {"n": len(nd), "fixed": fx, "broken": br, "p": mcn(fx, br)}
disagree = []
for tag in ("base", "tuned"):
    raw = {r["id"]: r for r in load(f"{Q}/{tag}.jsonl")}
    for x in out[tag]["screen"]:
        sc = raw[x["id"]]["score"]
        if bool(sc.get("porter_false_human")) != x["false"] or bool(sc.get("porter_missed_human")) != x["missed"]:
            disagree.append([tag, x["text"], x["reply"], x["gold"], sc.get("p_h"), "scorer FA/missed", sc.get("porter_false_human"),
                             sc.get("porter_missed_human"), "porter FA/missed", x["false"], x["missed"], x["reason"]])
summary["scorer_vs_porter_screen_disagreements"] = disagree
for tag in ("base", "tuned"):
    ans = [x for x in out[tag]["screen"] if x["kind"] == "answer"]
    okg = [x for x in out[tag]["screen"] if x["gold"] == "OK"]
    summary[tag]["plain_answers_porter_outcome"] = dict(collections.Counter(
        "hand-over" if x["lowered"] else ("skip " + x["remark"].split(":")[1] if x["remark"] else "nothing (OK)") for x in ans))
    summary[tag]["gold_OK_porter_nothing"] = sum(1 for x in okg if not x["lowered"] and not x["remark"])
summary["fake_llm_calls"] = collections.Counter(j for j, _, _ in fake.seen)
summary["max_tokens_used_by_porter"] = sorted({(j, m) for j, m, _ in fake.seen})
json.dump(summary, open(f"{FT}/check/porter_replay.out.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False, default=list)
print(json.dumps(summary, indent=1, ensure_ascii=False, default=list))
