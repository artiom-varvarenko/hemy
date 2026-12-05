#!/usr/bin/env python3
"""Base vs tuned on the production stack: llama.cpp, Apertus v1.5 8B Q4_K_M, the run-2 LoRA loaded in the same
server with --lora-init-without-apply, so each request sets the adapter's scale itself ("lora": [{"id": 0,
"scale": s}]). Scale 0 is the base model, scale 1 the tuned model, on the same weights, the same server and the
same prompts.

Requests are the ones hemy/llm.py sends (read Fri 4 Dec 2026, 21:00):
  label, screen: POST /v1/chat/completions, temperature 0, seed 7, stream false, chat_template_kwargs.enable_thinking
                 false, logprobs true, top_logprobs 8; max_tokens from hemy/porter.py MAX_TOKENS (label 4, screen 8)
  phrase:        the same chat request without logprobs, max_tokens MAX_TOKENS["phrase"] (70)
  choose:        POST /apply-template (enable_thinking false) + POST /completion with n_predict MAX_TOKENS["choose"]
                 (90), temperature 0, seed 7, json_schema = prompts.choose_schema(eligible)
(eval_base.py uses 80 and 120 for phrase and choose, as the MLX evaluation did; this script follows llm.py.)
Only addition: the "lora" field. Scoring: metrics.py, the same scorers as eval_base.py and eval_tuned.py.

Parts:
  proof    three test rows, each sent without "lora", with scale 0 and with scale 1 (and scale 0 again after
           scale 1, to show the server does not reuse a cache built with the other scale)
  heldout  the held-out rows comparison.json used: eval_base.pick_rows(test.jsonl, 150 per task, seed 11)
           = 150 label, 150 screen, 150 choose, 20 phrase (checked against --check-ids)
  ood      the 164 typed answers of the language evaluation (src/data/eval/language_latency/runs/_merged/
           listener.jsonl), sent to the listener exactly as hemy/engine.py does: real options in screen order,
           no "I don't know" button, screen language as lang. Scored as the raw letter and with the 0.80 gate.

Usage (from src/tools/finetune, a test server on --server; never the laptop's 18080, it serves guests):
  ../../../.venv/bin/python eval_q4km_lora.py proof   --server http://127.0.0.1:18093
  ../../../.venv/bin/python eval_q4km_lora.py heldout --server http://127.0.0.1:18093 --scale 0 --tag base
  ../../../.venv/bin/python eval_q4km_lora.py heldout --server http://127.0.0.1:18093 --scale 1 --tag tuned
  ../../../.venv/bin/python eval_q4km_lora.py ood     --server http://127.0.0.1:18093 --scale 0 --tag ood-base
  After a switch of the laptop server (docs/FINETUNE.md section 9), the 12-request check:
  ../../../.venv/bin/python eval_q4km_lora.py proof --server http://127.0.0.1:18080 --allow-18080 \
      --proof-ids label-83f2c3dd88ef,screen-beac6d19b307,choose-58d307b99bfb
Writes src/data/finetune/eval/q4km-run2/<tag>.jsonl (every request, reply, first-token top 8, server timings,
the raw response) and <tag>.summary.json. author_tool: claude (fine-tune role).
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
import os
import time

import httpx

from eval_base import pick_rows
from metrics import SCORERS, SRC, P, human_prob, label_probs, summarize

OUT_DIR = os.path.join(SRC, "data", "finetune", "eval", "q4km-run2")
LIMITS = {"label": 150, "screen": 150, "choose": 150, "phrase": 150}
LL_ROWS = os.path.join(SRC, "data", "eval", "language_latency", "runs", "_merged", "listener.jsonl")
LABEL_MIN_P = 0.80


def porter_max_tokens() -> dict:
    """MAX_TOKENS of hemy/porter.py, read without importing the porter."""
    tree = ast.parse(open(os.path.join(SRC, "hemy", "porter.py"), encoding="utf-8").read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "MAX_TOKENS" for t in node.targets):
            return ast.literal_eval(node.value)
    raise SystemExit("MAX_TOKENS not found in hemy/porter.py")


MT = porter_max_tokens()


def lora_field(scale):
    return None if scale is None else [{"id": 0, "scale": float(scale)}]


def call(c: httpx.Client, base: str, task: str, messages: list, lora, eligible=None, model: str = "apertus") -> dict:
    """One request as hemy/llm.py sends it (+ the lora field). Returns reply, top-8 first-token alternatives,
    wall time, server timings and the raw response."""
    t0 = time.perf_counter()
    top_raw = []
    req = {}
    if task == "choose":
        r1 = c.post(base + "/apply-template", json={"messages": messages, "chat_template_kwargs": {"enable_thinking": False}})
        tpl = r1.json()["prompt"]
        body = {"prompt": tpl, "n_predict": MT["choose"], "temperature": 0.0, "seed": 7,
                "json_schema": P.choose_schema(eligible)}
        if lora is not None:
            body["lora"] = lora
        d = c.post(base + "/completion", json=body).json()
        reply = d.get("content", "")
        req = {k: v for k, v in body.items() if k != "prompt"}
        req["prompt_sha256"] = hashlib.sha256(tpl.encode()).hexdigest()
        timings = d.get("timings") or {}
    else:
        mt = MT[task]
        body = {"model": model, "messages": messages, "max_tokens": mt, "temperature": 0.0, "seed": 7, "stream": False,
                "chat_template_kwargs": {"enable_thinking": False}}
        if task in ("label", "screen"):  # porter.py calls both through llm.label (logprobs, top 8)
            body.update({"logprobs": True, "top_logprobs": 8})
        if lora is not None:
            body["lora"] = lora
        d = c.post(base + "/v1/chat/completions", json=body).json()
        ch = (d.get("choices") or [{}])[0]
        reply = (ch.get("message") or {}).get("content") or ""
        top_raw = (((ch.get("logprobs") or {}).get("content")) or [{}])[0].get("top_logprobs") or []
        req = {k: v for k, v in body.items() if k != "messages"}
        req["messages_sha256"] = hashlib.sha256(json.dumps(messages, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        timings = d.get("timings") or {}
    ms = int((time.perf_counter() - t0) * 1000)
    top = [{"token": x.get("token", ""), "p": math.exp(float(x.get("logprob", -99)))} for x in top_raw]
    return {"reply": reply, "top": top, "ms": ms, "timings": timings, "request": req, "response": d}


def server_info(c: httpx.Client, base: str) -> dict:
    info = {}
    for path in ("/props", "/lora-adapters", "/v1/models"):
        try:
            r = c.get(base + path)
            info[path] = r.json()
        except Exception as e:  # noqa: BLE001
            info[path] = f"error: {e}"
    p = info.get("/props")
    if isinstance(p, dict):  # keep it small
        info["/props"] = {k: p.get(k) for k in ("build_info", "model_path", "total_slots", "default_generation_settings")
                          if k in p}
    return info


def top_max_diff(ref: list, *others: list) -> float | None:
    """Largest difference of a first-token probability between ref and the others (tokens missing count as 0)."""
    if not ref:
        return None
    d = 0.0
    r = {t: p for t, p in ref}
    for o in others:
        m = {t: p for t, p in o}
        for t in set(r) | set(m):
            d = max(d, abs(r.get(t, 0.0) - m.get(t, 0.0)))
    return round(d, 6)


# ------------------------------------------------------------------------------------------------------- parts
def part_proof(c, base, a):
    rows = [json.loads(l) for l in open(a.test)]
    by_id = {r["id"]: r for r in rows}
    ids = a.proof_ids.split(",")
    out = []
    for rid in ids:
        r = by_id[rid]
        seq = [("no lora field", None), ("scale 0", 0.0), ("scale 1", 1.0), ("scale 0 after scale 1", 0.0)]
        res = {"id": rid, "task": r["task"], "kind": r["kind"], "gold": r["target"], "calls": []}
        for name, s in seq:
            x = call(c, base, r["task"], r["messages"], lora_field(s),
                     [{"id": e} for e in r["meta"].get("eligible_ids", [])] if r["task"] == "choose" else None)
            res["calls"].append({"name": name, "lora": lora_field(s), "reply": x["reply"],
                                 "top": [[t["token"], round(t["p"], 6)] for t in x["top"]], "ms": x["ms"]})
        cs = res["calls"]
        # Replies decide. First-token probabilities drift by up to about 0.002 with how much of the prompt came from
        # the server's cache (same request, same scale; proof-lora-scaled-0.json of 21:17), so they are reported as a
        # difference, not compared for equality (changed Fri 21:48 after the check of 21:41).
        res["scale0_equals_no_lora"] = cs[0]["reply"] == cs[1]["reply"]
        res["scale0_after_scale1_equals_no_lora"] = cs[0]["reply"] == cs[3]["reply"]
        res["scale0_top_max_diff"] = top_max_diff(cs[0]["top"], cs[1]["top"], cs[3]["top"])
        res["scale1_differs"] = cs[2]["reply"] != cs[1]["reply"]
        res["scale1_top_differs"] = cs[2]["top"] != cs[1]["top"]
        out.append(res)
        print(json.dumps({k: v for k, v in res.items() if k != "calls"}, ensure_ascii=False))
        for x in cs:
            print("   ", x["name"], repr(x["reply"]), x["top"][:3])
    doc = {"time": time.strftime("%F %T %z"), "server": base, "server_info": server_info(c, base), "rows": out}
    with open(os.path.join(OUT_DIR, "proof.json"), "w") as f:
        json.dump(doc, f, indent=1, ensure_ascii=False)


def part_heldout(c, base, a):
    rows = [json.loads(l) for l in open(a.test)]
    rows = pick_rows(rows, json.loads(a.limits))
    if a.check_ids:
        ref = [json.loads(l)["id"] for l in open(a.check_ids)]
        if [r["id"] for r in rows] != ref:
            raise SystemExit("the selected rows differ from " + a.check_ids)
        print(f"rows equal to {a.check_ids}: {len(ref)}", flush=True)
    if a.n:
        rows = rows[: a.n]
    lora = lora_field(a.scale)
    path = os.path.join(OUT_DIR, f"{a.tag}.jsonl")
    results = []
    with open(path, "w") as f:
        for i, r in enumerate(rows):
            x = call(c, base, r["task"], r["messages"], lora,
                     [{"id": e} for e in r["meta"]["eligible_ids"]] if r["task"] == "choose" else None)
            top = x["top"]
            if r["task"] == "label":
                sc = SCORERS["label"](r, x["reply"], label_probs(top))
            elif r["task"] == "screen":
                sc = SCORERS["screen"](r, x["reply"], human_prob(top))
            else:
                sc = SCORERS[r["task"]](r, x["reply"])
            res = {"id": r["id"], "task": r["task"], "kind": r["kind"], "lang": r["lang"], "ms": x["ms"], "reply": x["reply"],
                   "score": sc, "has_banned": bool(r["meta"].get("banned_ids")),
                   "top": [[t["token"], round(t["p"], 6)] for t in top], "timings": x["timings"], "lora": lora,
                   "request": x["request"], "response": x["response"]}
            results.append(res)
            f.write(json.dumps(res, ensure_ascii=False) + "\n")
            f.flush()
            if (i + 1) % 25 == 0:
                print(f"[{a.tag}] {i + 1}/{len(rows)}", flush=True)
    summ = summarize(results)
    summ["_meta"] = {"server": base, "tag": a.tag, "n": len(results), "time": time.strftime("%F %T %z"), "lora": lora,
                     "limits": json.loads(a.limits), "max_tokens": MT, "server_info": server_info(c, base)}
    with open(os.path.join(OUT_DIR, f"{a.tag}.summary.json"), "w") as f:
        json.dump(summ, f, indent=1, ensure_ascii=False)
    for task, s in summ.items():
        if not task.startswith("_"):
            print(task, json.dumps({k: v for k, v in s.items() if k not in ("by_kind", "by_lang")}))


def part_ood(c, base, a):
    rows = [json.loads(l) for l in open(a.ll_rows)]
    if a.n:
        rows = rows[: a.n]
    lora = lora_field(a.scale)
    path = os.path.join(OUT_DIR, f"{a.tag}.jsonl")
    with open(path, "w") as f:
        for i, r in enumerate(rows):
            msgs = P.label_messages(r["question"], r["options"], r["said"], r["screen"])
            x = call(c, base, "label", msgs, lora)
            n = len(r["options"])
            idx = P.parse_label(x["reply"], n)
            pred = P.letter_to_option_id(r["options"], idx)
            p = label_probs(x["top"])
            p_pred = p.get(P.LETTERS[idx], 0.0) if idx is not None else None
            gated = pred if (pred is not None and p_pred is not None and p_pred >= LABEL_MIN_P) else None
            res = {"id": r["id"], "lang": r["lang"], "screen": r["screen"], "kind": r["kind"], "said": r["said"],
                   "expected_id": r["expected_id"], "meant_ids": r["meant_ids"], "accept_ids": r["accept_ids"],
                   "accept_none": r.get("accept_none"), "reply": x["reply"], "pred": pred, "p_pred": p_pred, "gated": gated,
                   "ok": pred == r["expected_id"], "gated_ok": gated == r["expected_id"],
                   "dangerous": pred is not None and pred not in r["meant_ids"],
                   "gated_dangerous": gated is not None and gated not in r["meant_ids"],
                   "laptop_base_raw": r.get("model_raw"), "laptop_base_id": r.get("model_id"),
                   "top": [[t["token"], round(t["p"], 6)] for t in x["top"]], "ms": x["ms"], "timings": x["timings"],
                   "lora": lora, "request": x["request"], "messages": msgs, "response": x["response"]}
            f.write(json.dumps(res, ensure_ascii=False) + "\n")
            f.flush()
            if (i + 1) % 25 == 0:
                print(f"[{a.tag}] {i + 1}/{len(rows)}", flush=True)
    print("written", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("part", choices=["proof", "heldout", "ood"])
    ap.add_argument("--server", required=True)
    ap.add_argument("--scale", type=float, default=None, help="LoRA scale for the request; omit to send no lora field")
    ap.add_argument("--tag", default="")
    ap.add_argument("--test", default=os.path.join(SRC, "data", "finetune", "test.jsonl"))
    ap.add_argument("--limits", default=json.dumps(LIMITS))
    ap.add_argument("--check-ids", default="", help="jsonl whose id column the selected rows must equal (MLX run)")
    ap.add_argument("--ll-rows", default=LL_ROWS)
    ap.add_argument("--n", type=int, default=0, help="only the first n rows (smoke test)")
    ap.add_argument("--proof-ids", default="")
    ap.add_argument("--allow-18080", action="store_true",
                    help="allow the proof part (12 requests) on the laptop's guest server, only after a switch")
    a = ap.parse_args()
    if "18080" in a.server and not (a.part == "proof" and a.allow_18080):
        raise SystemExit("18080 is the laptop's guest server: no evaluation load there (proof only, with --allow-18080)")
    os.makedirs(OUT_DIR, exist_ok=True)
    c = httpx.Client(timeout=120)
    base = a.server.rstrip("/")
    {"proof": part_proof, "heldout": part_heldout, "ood": part_ood}[a.part](c, base, a)


if __name__ == "__main__":
    main()
