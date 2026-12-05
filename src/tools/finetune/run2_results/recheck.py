"""Repair pass after the independent check of Fri 21:41 (fine-tune role, Fri 4 Dec 2026).

Recomputes, from the stored raw rows only (no model call, no network), what the checker said the numbers mean:
  1. the stored Q4_K_M replies replayed through the REAL porter code (hemy/porter.py label_answer and screen_remark,
     read only) with a fake LLM that returns the stored reply and its first-token alternatives;
  2. the listener split by whether the row shows an "I don't know" option (engine.py never sends one to label_answer);
  3. how the choose test prompt differs from what engine._choose sends;
  4. leakage of choose remarks, cross-task leakage of screen remarks, and containment of the OOD answers;
  5. the scale-0 proof as part_proof prints it.
Run from src/: ../.venv/bin/python tools/finetune/run2_results/recheck.py data/finetune/eval/q4km-run2/analysis/recheck.json
author_tool: claude (fine-tune role, Opus 5.5).
"""
import asyncio
import collections
import difflib
import hashlib
import json
import math
import os
import re
import sys
import unicodedata

HEMY = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
SRC = f"{HEMY}/src"
sys.path.insert(0, SRC)
from hemy import prompts as P  # noqa: E402
from hemy import porter as PORTER  # noqa: E402
from hemy.llm import LLMResult  # noqa: E402

FT = f"{SRC}/data/finetune"
Q = f"{FT}/eval/q4km-run2"


def load(p):
    return [json.loads(l) for l in open(p, encoding="utf-8")] if os.path.getsize(p) else []


def msha(m):
    return hashlib.sha256(json.dumps(m, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def norm(s):
    return "".join(c for c in unicodedata.normalize("NFKC", s or "").casefold() if c.isalnum())


def mcnemar(b, c):
    n = b + c
    if n == 0:
        return 1.0
    return round(min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n), 6)


def wilson(k, n, z=1.959964):
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    hw = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(max(0.0, c - hw), 4), round(min(1.0, c + hw), 4)]


def rate(k, n):
    return {"k": int(k), "n": int(n), "rate": round(k / n, 4) if n else None, "ci95": wilson(k, n) if n else None}


def pair_ok(b, t, ids):
    """b, t: id -> bool (right). fixed = wrong -> right."""
    fx = sum(1 for i in ids if not b[i] and t[i])
    br = sum(1 for i in ids if b[i] and not t[i])
    return {"n": len(ids), "base_right": sum(b[i] for i in ids), "tuned_right": sum(t[i] for i in ids),
            "fixed_by_tuning": fx, "broken_by_tuning": br, "mcnemar_exact_p": mcnemar(fx, br)}


def pair_err(b, t, ids):
    """b, t: id -> bool (error). gone = error -> no error."""
    gone = sum(1 for i in ids if b[i] and not t[i])
    new = sum(1 for i in ids if not b[i] and t[i])
    return {"n": len(ids), "base": sum(b[i] for i in ids), "tuned": sum(t[i] for i in ids),
            "error_gone_with_tuning": gone, "error_new_with_tuning": new, "mcnemar_exact_p": mcnemar(gone, new)}


OUT = {}
test = {r["id"]: r for r in load(f"{FT}/test.jsonl")}
RAW = {tag: load(f"{Q}/{tag}.jsonl") for tag in ("base", "tuned")}
assert [r["id"] for r in RAW["base"]] == [r["id"] for r in RAW["tuned"]]
SEL = [r["id"] for r in RAW["base"]]
RB = {r["id"]: r for r in RAW["base"]}
RT = {r["id"]: r for r in RAW["tuned"]}

# ----------------------------------------------------------------------------- 1. replay through the real porter
lab_by_msg = {msha(P.label_messages(s["question"], s["options"], s["free_text"], s["lang"])): s
              for s in load(f"{FT}/structured/label_test.jsonl")}
scr_by_msg = {msha(P.screen_messages(s["text"], s["lang"])): s for s in load(f"{FT}/structured/screen_test.jsonl")}


class FakeLLM:
    def __init__(self):
        self.next = None
        self.calls = []

    async def label(self, messages, *, timeout=4.0, job="label", max_tokens=4):
        self.calls.append((job, max_tokens, msha(messages)))
        reply, top = self.next
        return LLMResult(True, text=reply, ms=1, top=[{"token": t, "p": p} for t, p in top], via="chat")

    async def health(self, timeout=2.5):
        return {"ok": True}


por = PORTER.Porter(mode="live", base_url="http://127.0.0.1:9/v1")  # never contacted: the fake LLM answers
fake = FakeLLM()
por.llm = fake


async def replay(tag):
    lab, scr = {}, {}
    mismatch = 0
    for r in RAW[tag]:
        t = test[r["id"]]
        fake.next = (r["reply"], r["top"])
        n0 = len(fake.calls)
        if t["task"] == "label":
            s = lab_by_msg[msha(t["messages"])]
            d = await por.label_answer(s["question"], s["options"], s["free_text"], s["lang"])
            if len(fake.calls) > n0 and fake.calls[-1][2] != msha(t["messages"]):
                mismatch += 1
            gold = None if s["target"] == "NONE" else s["target"]
            opt = d.get("option_id")
            lab[r["id"]] = {"ok": opt == gold, "wrong_real": opt is not None and opt != gold and opt != "dk",
                            "dk_shown": t["meta"].get("dk_shown"), "model_called": len(fake.calls) > n0, "raw": d.get("raw")}
        elif t["task"] == "screen":
            s = scr_by_msg[msha(t["messages"])]
            d = await por.screen_remark(s["text"], s["lang"])
            if len(fake.calls) > n0 and fake.calls[-1][2] != msha(t["messages"]):
                mismatch += 1
            human_gold = s["target"].startswith("HUMAN")
            low = d.get("lower_to") == "HUMAN"
            scr[r["id"]] = {"text": s["text"], "gold": s["target"], "kind": t["kind"], "reply": r["reply"], "lowered": low,
                            "false": (not human_gold) and low, "missed": human_gold and not low, "reason": d.get("reason"),
                            "remark": d.get("remark")}
    return lab, scr, mismatch


REP = {}
for tag in ("base", "tuned"):
    REP[tag] = asyncio.run(replay(tag))
LB, SB, mmB = REP["base"]
LT, ST, mmT = REP["tuned"]
hum_ids = [i for i in SB if SB[i]["gold"].startswith("HUMAN")]
non_ids = [i for i in SB if not SB[i]["gold"].startswith("HUMAN")]
ans_ids = [i for i in SB if SB[i]["kind"] == "answer"]
okg_ids = [i for i in SB if SB[i]["gold"] == "OK"]


def outcome(x):
    if x["lowered"]:
        return "hand-over"
    if x["remark"]:
        return "skip " + x["remark"].split(":", 1)[1]
    return "nothing"


wp = {
    "what": "The stored Q4_K_M replies replayed through hemy/porter.py (screen_remark, label_answer; sha256 "
            + hashlib.sha256(open(f"{SRC}/hemy/porter.py", "rb").read()).hexdigest()[:12]
            + ") with a fake LLM that returns the stored reply and first-token top 8. This applies everything the porter does: keyword rules, "
              "exact-match shortcut, the block of answers that carry instructions, the SKIP negation rule, the shared-room rule, the 0.80 and "
              "0.35 gates, and the porter's handling of an unparseable label such as 'HUMAN booking' (keyword rules decide). No model call.",
    "messages_rebuilt_differently": mmB + mmT,
    "screen": {
        "base": {"false_alarm": rate(sum(SB[i]["false"] for i in non_ids), len(non_ids)),
                 "missed_human": rate(sum(SB[i]["missed"] for i in hum_ids), len(hum_ids))},
        "tuned": {"false_alarm": rate(sum(ST[i]["false"] for i in non_ids), len(non_ids)),
                  "missed_human": rate(sum(ST[i]["missed"] for i in hum_ids), len(hum_ids))},
        "paired_false_alarm": pair_err({i: SB[i]["false"] for i in non_ids}, {i: ST[i]["false"] for i in non_ids}, non_ids),
        "paired_missed_human": pair_err({i: SB[i]["missed"] for i in hum_ids}, {i: ST[i]["missed"] for i in hum_ids}, hum_ids),
        "plain_answers_outcome": {"n": len(ans_ids), "base": dict(collections.Counter(outcome(SB[i]) for i in ans_ids)),
                                  "tuned": dict(collections.Counter(outcome(ST[i]) for i in ans_ids))},
        "gold_ok_outcome": {"n": len(okg_ids), "base": dict(collections.Counter(outcome(SB[i]) for i in okg_ids)),
                            "tuned": dict(collections.Counter(outcome(ST[i]) for i in okg_ids))},
        "false_alarm_rows_tuned": [[ST[i]["text"], ST[i]["reply"], ST[i]["reason"]] for i in non_ids if ST[i]["false"]],
        "false_alarm_rows_base": [[SB[i]["text"], SB[i]["reply"], SB[i]["reason"]] for i in non_ids if SB[i]["false"]],
        "false_alarm_new_with_tuning": [[ST[i]["text"], ST[i]["reply"], ST[i]["reason"]] for i in non_ids if ST[i]["false"] and not SB[i]["false"]],
        "human_booking_replies": {tag: [[X[i]["text"], X[i]["reason"], outcome(X[i])] for i in X if X[i]["reply"].strip().upper().startswith("HUMAN BOOKING")]
                                  for tag, X in (("base", SB), ("tuned", ST))},
    },
}
# scorer vs porter on screen (which rows differ, and why)
dis = []
for tag, X, R in (("base", SB, RB), ("tuned", ST, RT)):
    for i, x in X.items():
        sc = R[i]["score"]
        if bool(sc.get("porter_false_human")) != x["false"] or bool(sc.get("porter_missed_human")) != x["missed"]:
            dis.append({"pass": tag, "text": x["text"], "reply": x["reply"], "gold": x["gold"], "p_h": sc.get("p_h"),
                        "scorer_false_alarm": bool(sc.get("porter_false_human")), "porter_false_alarm": x["false"],
                        "scorer_missed": bool(sc.get("porter_missed_human")), "porter_missed": x["missed"], "porter_reason": x["reason"]})
wp["screen"]["scorer_vs_porter_differs"] = dis
lab_ids = list(LB)
nodk = [i for i in lab_ids if LB[i]["dk_shown"] is False]
dk = [i for i in lab_ids if LB[i]["dk_shown"] is True]
wp["listener"] = {
    "all": {"paired_right": pair_ok({i: LB[i]["ok"] for i in lab_ids}, {i: LT[i]["ok"] for i in lab_ids}, lab_ids),
            "paired_wrong_option": pair_err({i: LB[i]["wrong_real"] for i in lab_ids}, {i: LT[i]["wrong_real"] for i in lab_ids}, lab_ids)},
    "no_dk_option_as_the_app": {"paired_right": pair_ok({i: LB[i]["ok"] for i in nodk}, {i: LT[i]["ok"] for i in nodk}, nodk),
                                "paired_wrong_option": pair_err({i: LB[i]["wrong_real"] for i in nodk}, {i: LT[i]["wrong_real"] for i in nodk}, nodk)},
    "dk_option_shown": {"paired_right": pair_ok({i: LB[i]["ok"] for i in dk}, {i: LT[i]["ok"] for i in dk}, dk),
                        "paired_wrong_option": pair_err({i: LB[i]["wrong_real"] for i in dk}, {i: LT[i]["wrong_real"] for i in dk}, dk)},
    "model_not_called": {"base": sum(not LB[i]["model_called"] for i in lab_ids), "tuned": sum(not LT[i]["model_called"] for i in lab_ids)},
}
OUT["whole_porter"] = wp

# ----------------------------------------------------------------------------- 2. listener split by the dk option (scorer)
def sc(R, i, k):
    return bool(R[i]["score"][k])


dks = {}
for name, ids in (("all", lab_ids), ("no_dk_option_as_the_app", nodk), ("dk_option_shown", dk)):
    dks[name] = {
        "n": len(ids),
        "raw_right": pair_ok({i: sc(RB, i, "ok") for i in ids}, {i: sc(RT, i, "ok") for i in ids}, ids),
        "right_after_gate": pair_ok({i: sc(RB, i, "porter_ok") for i in ids}, {i: sc(RT, i, "porter_ok") for i in ids}, ids),
        "wrong_option_raw": pair_err({i: sc(RB, i, "wrong_real_option") for i in ids}, {i: sc(RT, i, "wrong_real_option") for i in ids}, ids),
        "wrong_option_after_gate": pair_err({i: sc(RB, i, "porter_wrong_real_option") for i in ids},
                                            {i: sc(RT, i, "porter_wrong_real_option") for i in ids}, ids),
    }
OUT["listener_by_dk_option"] = {"what": "Scorer numbers (raw letter, and the 0.80 gate) split by whether the row shows an 'I don't know' option. "
                                        "engine._labels passes only the real options to label_answer; the 'I don't know' button is added on screen only "
                                        "(engine._question_payload). The rows without it match the app's prompt.", **dks}

# ----------------------------------------------------------------------------- 3. choose prompt vs the app's
cs = load(f"{FT}/structured/choose_test.jsonl")
c_by_msg = {msha(P.choose_messages(s["context"], s["eligible"])): s for s in cs}
chosen = [c_by_msg[msha(test[i]["messages"])] for i in SEL if test[i]["task"] == "choose"]
assert len(chosen) == 150
stay_keys = ("adults", "children", "nights", "solo", "night_index")
banned_rows = [s for s in chosen if s.get("banned_ids")]
fam_of = lambda s, tid: next(e["family"] for e in s["eligible"] if e["id"] == tid)  # noqa: E731
code_removes = 0
for s in banned_rows:
    skip = PORTER.skipped_families(s["context"].get("remarks"))
    if all(fam_of(s, b) in skip for b in s["banned_ids"]):
        code_removes += 1
OUT["choose_prompt"] = {
    "what": "The 150 held-out choose rows compared with what engine._choose sends: context = lang, families_available, remarks, asked "
            "(no stay facts); at most CHOICE_TOP = 4 eligible entries; porter.choose_question removes families that "
            "porter.skipped_families finds in the remarks before the model sees the list.",
    "n": len(chosen),
    "rows_with_stay_facts": sum(1 for s in chosen if any(k in s["context"] for k in stay_keys)),
    "eligible_list_length": dict(sorted(collections.Counter(len(s["eligible"]) for s in chosen).items())),
    "rows_with_more_than_4_entries": sum(1 for s in chosen if len(s["eligible"]) > 4),
    "rows_listing_a_ruled_out_family": len(banned_rows),
    "of_these_the_porter_removes_every_ruled_out_family_in_code": code_removes,
}

# ----------------------------------------------------------------------------- 4a. choose remark leakage
tv_choose_remarks = set()
tv_choose_lines = set()
for sp in ("train", "valid"):
    for s in load(f"{FT}/structured/choose_{sp}.jsonl"):
        rm = s["context"].get("remarks") or []
        for x in rm:
            tv_choose_remarks.add(norm(x))
        if rm:
            tv_choose_lines.add(norm(" ".join(rm)))
tr_choose_remarks = {norm(x) for s in load(f"{FT}/structured/choose_train.jsonl") for x in (s["context"].get("remarks") or [])}
with_rem = [s for s in chosen if s["context"].get("remarks")]
any_tv = [s for s in with_rem if any(norm(x) in tv_choose_remarks for x in s["context"]["remarks"])]
all_tv = [s for s in with_rem if all(norm(x) in tv_choose_remarks for x in s["context"]["remarks"])]
all_tr = [s for s in with_rem if all(norm(x) in tr_choose_remarks for x in s["context"]["remarks"])]
line_tv = [s for s in with_rem if norm(" ".join(s["context"]["remarks"])) in tv_choose_lines]
by_kind = collections.defaultdict(lambda: [0, 0])
for s in with_rem:
    by_kind[s["kind"]][1] += 1
    by_kind[s["kind"]][0] += any(norm(x) in tv_choose_remarks for x in s["context"]["remarks"])
OUT["choose_leakage"] = {
    "what": "Held-out choose rows with a remark (n below): a remark = one entry of context.remarks; compared after normalising "
            "(NFKC, case-folded, letters and digits only) with every remark of the choose training and validation rows.",
    "n_with_remark": len(with_rem),
    "at_least_one_remark_in_train_or_valid": len(any_tv),
    "every_remark_in_train_or_valid": len(all_tv),
    "every_remark_in_train": len(all_tr),
    "whole_remark_line_in_train_or_valid": len(line_tv),
    "by_kind_at_least_one": {k: f"{v[0]} of {v[1]}" for k, v in sorted(by_kind.items())},
}

# ----------------------------------------------------------------------------- 4b. screen remarks vs training rows of every task
tv_any = collections.defaultdict(set)
for sp in ("train", "valid"):
    for s in load(f"{FT}/structured/label_{sp}.jsonl"):
        tv_any[norm(s["free_text"])].add(f"label/{sp}")
    for s in load(f"{FT}/structured/screen_{sp}.jsonl"):
        tv_any[norm(s["text"])].add(f"screen/{sp}")
    for s in load(f"{FT}/structured/choose_{sp}.jsonl"):
        for x in s["context"].get("remarks") or []:
            tv_any[norm(x)].add(f"choose/{sp}")
scr_hits = []
for i in SEL:
    if test[i]["task"] != "screen":
        continue
    s = scr_by_msg[msha(test[i]["messages"])]
    where = sorted(tv_any.get(norm(s["text"]), ()))
    if where:
        scr_hits.append({"text": s["text"], "gold": s["target"], "found_in": where, "tuned_new_false_alarm": ST[i]["false"] and not SB[i]["false"],
                         "tuned_new_gate_false_alarm_scorer": bool(RT[i]["score"].get("porter_false_human")) and not bool(RB[i]["score"].get("porter_false_human"))})
OUT["screen_cross_task_leakage"] = {
    "what": "Held-out screen remarks whose normalised text equals a training or validation text of any task "
            "(label free answers, screen remarks, choose remarks).",
    "n": 150, "found": len(scr_hits),
    "found_in_training_rows": sum(1 for h in scr_hits if any(w.endswith("/train") for w in h["found_in"])),
    "as_choose_remark": sum(1 for h in scr_hits if any(w.startswith("choose/") for w in h["found_in"])),
    "as_label_answer": sum(1 for h in scr_hits if any(w.startswith("label/") for w in h["found_in"])),
    "as_screen_remark": sum(1 for h in scr_hits if any(w.startswith("screen/") for w in h["found_in"])),
    "rows": scr_hits,
}

# ----------------------------------------------------------------------------- 4c. OOD answers vs training texts of every task
def words(s):
    return re.findall(r"\w+", unicodedata.normalize("NFKC", s or "").casefold())


removed = set(json.load(open(f"{Q}/analysis/analysis.json", encoding="utf-8"))["ood"]["removed_ids"])  # analyze.py: the 40 overlapping answers
tvw = []
for sp in ("train", "valid"):
    for s in load(f"{FT}/structured/label_{sp}.jsonl"):
        tvw.append((s["free_text"], f"label/{sp}"))
    for s in load(f"{FT}/structured/screen_{sp}.jsonl"):
        tvw.append((s["text"], f"screen/{sp}"))
    for s in load(f"{FT}/structured/choose_{sp}.jsonl"):
        for x in s["context"].get("remarks") or []:
            tvw.append((x, f"choose/{sp}"))
tvw = [(" " + " ".join(words(x)) + " ", len(words(x)), x, w) for x, w in tvw]
ob = {r["id"]: r for r in load(f"{Q}/ood-base.jsonl")}
ot = {r["id"]: r for r in load(f"{Q}/ood-tuned.jsonl")}
kept = [i for i in ob if i not in removed]
ood_hits = []
for i in kept:
    w = " " + " ".join(words(ob[i]["said"])) + " "
    inside = [(x, wh) for fw, n, x, wh in tvw if n >= 3 and fw in w]
    near = max(((difflib.SequenceMatcher(None, w.strip(), fw.strip()).ratio(), x, wh) for fw, n, x, wh in tvw
                if abs(len(fw) - len(w)) < 12), default=(0, None, None))
    if inside or near[0] >= 0.9:
        ood_hits.append({"id": i, "said": ob[i]["said"], "contains": inside[:2], "nearest": [round(near[0], 2), near[1], near[2]],
                         "base_ok": ob[i]["ok"], "tuned_ok": ot[i]["ok"]})
k2 = [i for i in kept if i not in {h["id"] for h in ood_hits}]
OUT["ood_containment"] = {
    "what": "The 124 kept outside answers checked against every training and validation text of any task (label answers, screen remarks, "
            "choose remarks): the answer contains a whole training text of 3 or more words, or is a near-duplicate of one "
            "(difflib ratio >= 0.9 after case-folding).",
    "n": len(kept), "hits": len(ood_hits),
    "on_hits": {"base_right": sum(h["base_ok"] for h in ood_hits), "tuned_right": sum(h["tuned_ok"] for h in ood_hits)},
    "without_hits": {"n": len(k2), **pair_ok({i: ob[i]["ok"] for i in k2}, {i: ot[i]["ok"] for i in k2}, k2)},
    "rows": ood_hits,
}

# ----------------------------------------------------------------------------- 5. the scale-0 proof as printed
pf = json.load(open(f"{Q}/proof-lora-scaled-0.json", encoding="utf-8"))
OUT["proof_lora_scaled_0"] = {"file": "src/data/finetune/eval/q4km-run2/proof-lora-scaled-0.json", "summary": pf.get("summary", pf)}

json.dump(OUT, open(sys.argv[1], "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("written", sys.argv[1])
