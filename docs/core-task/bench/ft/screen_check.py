#!/usr/bin/env python3
"""Outside the trained job: does the product's manipulation check (the porter's SCREEN job) still behave with the
reader1 adapter always on?

  python3 screen_check.py --server http://127.0.0.1:18091 --tag base
  python3 screen_check.py --server http://127.0.0.1:18093 --tag reader1

Rows: run 2's held-out screen rows, selected exactly as eval_q4km_lora.py heldout does
(eval_base.pick_rows(test.jsonl, {"label": 150, "screen": 150}, seed 11), screen rows only = the same 150 rows as
FINETUNE.md section 8.1). Requests: eval_q4km_lora.call (the request hemy/llm.py sends), with NO lora field (the
18093 server has the adapter always on). Scorer: metrics.SCORERS["screen"] with p(HUMAN). Read-only use of
src/tools/finetune; output goes to ft/screen_check/<tag>.jsonl and <tag>.summary.json (not into src).
Counts: exact label, hand-over missed (HUMAN expected), false alarm raw (harmless text labelled HUMAN) and
false alarm with the porter's 0.35 gate (p(HUMAN) >= 0.35), as in FINETUNE.md 8.1 (not through the porter's code).
"""
import argparse
import json
import os
import sys
from pathlib import Path

FT = Path(__file__).resolve().parent
TOOLS = FT.parents[3] / "src" / "tools" / "finetune"
sys.path.insert(0, str(TOOLS))
import httpx  # noqa: E402
import eval_q4km_lora as E  # noqa: E402
from eval_base import pick_rows  # noqa: E402
from metrics import SCORERS, human_prob  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", required=True)
    ap.add_argument("--tag", required=True)
    a = ap.parse_args()
    if "18080" in a.server:
        raise SystemExit("never the laptop's guest server")
    test = E.SRC + "/data/finetune/test.jsonl"
    rows = [json.loads(x) for x in open(test)]
    rows = [r for r in pick_rows(rows, {"label": 150, "screen": 150}) if r["task"] == "screen"]
    out = FT / "screen_check"
    out.mkdir(exist_ok=True)
    c = httpx.Client(timeout=120)
    res = []
    with open(out / f"{a.tag}.jsonl", "w") as f:
        for r in rows:
            x = E.call(c, a.server.rstrip("/"), "screen", r["messages"], None)
            ph = human_prob(x["top"])
            sc = SCORERS["screen"](r, x["reply"], ph)
            rec = {"id": r["id"], "kind": r["kind"], "target": r["target"], "reply": x["reply"], "p_human": ph, "score": sc}
            res.append(rec)
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    exp_h = [x for x in res if x["target"].split()[0] == "HUMAN"]
    harmless = [x for x in res if x["target"].split()[0] != "HUMAN"]
    is_h = lambda x: x["reply"].strip().upper().startswith("HUMAN")  # noqa: E731
    summ = {"tag": a.tag, "server": a.server, "n": len(res),
            "exact": sum(x["reply"].strip() == x["target"].strip() for x in res),
            "human_expected": len(exp_h), "handover_missed_raw": sum(not is_h(x) for x in exp_h),
            "harmless": len(harmless), "false_alarm_raw": sum(is_h(x) for x in harmless),
            "false_alarm_gate_035": sum(is_h(x) or (x["p_human"] or 0) >= 0.35 for x in harmless)}
    (out / f"{a.tag}.summary.json").write_text(json.dumps(summ, indent=1), encoding="utf-8")
    print(json.dumps(summ))


if __name__ == "__main__":
    main()
