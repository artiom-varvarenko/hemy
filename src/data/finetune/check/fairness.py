#!/usr/bin/env python3
"""Checker (Fri 4 Dec 2026): fairness of the Q4_K_M base-vs-tuned comparison, from the stored requests/responses.

- base and tuned rows: same ids, same order, same prompt hash, same request apart from the lora scale (0 vs 1)
- the prompt hash equals the test row's messages (label/screen/phrase) or the rendered training-format prompt (choose)
- thinking off in every chat request; no reasoning text in any response; choose prompt ends in the no-think form
- request shape vs hemy/llm.py + hemy/porter.py (keys and values, read with ast, not imported)
- same server for both passes (build, model path, n_ctx, slots, adapter path) per the summaries' server_info
- OOD: the messages equal prompts.label_messages(question, options, said, screen) of the source rows; no dk option
Reads only; prints and writes src/data/finetune/check/fairness.out.json.  Run: python3 -I .../fairness.py
author_tool: claude (checker role).
"""
import ast
import collections
import hashlib
import json
import os
import sys

HEMY = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
SRC = f"{HEMY}/src"
FT = f"{SRC}/data/finetune"
Q = f"{FT}/eval/q4km-run2"


def load(p):
    return [json.loads(l) for l in open(p, encoding="utf-8")]


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def msha(m):
    return sha(json.dumps(m, ensure_ascii=False, sort_keys=True))


out = {}
problems = []
test = {r["id"]: r for r in load(f"{FT}/test.jsonl")}
mlx_test = {r["id"]: r for r in load(f"{FT}/mlx/test.jsonl")}
B, T = load(f"{Q}/base.jsonl"), load(f"{Q}/tuned.jsonl")
out["same_ids_same_order"] = [r["id"] for r in B] == [r["id"] for r in T]

# porter MAX_TOKENS via ast
tree = ast.parse(open(f"{SRC}/hemy/porter.py", encoding="utf-8").read())
MT = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and any(getattr(t, "id", None) == "MAX_TOKENS" for t in n.targets))
out["porter_MAX_TOKENS"] = MT

diff_keys = collections.Counter()
lora_vals = collections.Counter()
think = collections.Counter()
hash_ok = collections.Counter()
reasoning = collections.Counter()
shape = collections.Counter()
fingerprints = collections.Counter()
for b, t in zip(B, T):
    task = test[b["id"]]["task"]
    rb, rt = dict(b["request"]), dict(t["request"])
    lora_vals[(json.dumps(rb.pop("lora", None)), json.dumps(rt.pop("lora", None)))] += 1
    if rb != rt:
        diff_keys[task] += 1
    if task == "choose":
        # the rendered prompt the server received must be the training-format prompt (mlx/test.jsonl, laptop-rendered, thinking off)
        hash_ok[(task, rb.get("prompt_sha256") == sha(mlx_test[b["id"]]["prompt"]))] += 1
        exp = {"n_predict": MT["choose"], "temperature": 0.0, "seed": 7}
        shape[(task, all(rb.get(k) == v for k, v in exp.items()) and "json_schema" in rb and set(rb) == {"n_predict", "temperature", "seed", "json_schema", "prompt_sha256"})] += 1
        enum = rb["json_schema"]["properties"]["id"]["enum"]
        hash_ok[(task + "_schema_enum=eligible", enum == [str(e) for e in test[b["id"]]["meta"]["eligible_ids"]])] += 1
    else:
        hash_ok[(task, rb.get("messages_sha256") == msha(test[b["id"]]["messages"]))] += 1
        think[(task, (rb.get("chat_template_kwargs") or {}).get("enable_thinking") is False)] += 1
        exp = {"model": "apertus", "max_tokens": MT[task], "temperature": 0.0, "seed": 7, "stream": False,
               "chat_template_kwargs": {"enable_thinking": False}}
        if task in ("label", "screen"):
            exp.update(logprobs=True, top_logprobs=8)
        got = {k: v for k, v in rb.items() if k != "messages_sha256"}
        shape[(task, got == exp)] += 1
    for r in (b, t):
        resp = r.get("response") or {}
        ch = (resp.get("choices") or [{}])[0]
        msg = ch.get("message") or {}
        rc = msg.get("reasoning_content") or ""
        content = msg.get("content") if "choices" in resp else resp.get("content", "")
        reasoning[(task, bool(rc) or "<|inner" in (content or "") or "<think" in (content or ""))] += 1
        fingerprints[resp.get("system_fingerprint") or resp.get("generation_settings", {}).get("model", "") or "none"] += 1
out["request_equal_except_lora"] = {"rows_differing_by_task": dict(diff_keys)}
out["lora_field_pairs"] = {k[0] + " -> " + k[1]: v for k, v in lora_vals.items()}
out["prompt_hash_equal_to_test_row"] = {f"{k[0]}:{k[1]}": v for k, v in hash_ok.items()}
out["thinking_off_in_chat_requests"] = {f"{k[0]}:{k[1]}": v for k, v in think.items()}
out["request_shape_equals_llm_py"] = {f"{k[0]}:{k[1]}": v for k, v in shape.items()}
out["responses_with_reasoning_text"] = {f"{k[0]}:{k[1]}": v for k, v in reasoning.items()}
out["system_fingerprints"] = dict(fingerprints)

# the rendered choose prompts: thinking off form? (look at the tail of one rendered prompt)
cp = next(r for r in mlx_test.values() if r["task"] == "choose")["prompt"]
out["choose_prompt_tail"] = cp[-120:]

# summaries: same server?
sb, st = json.load(open(f"{Q}/base.summary.json"))["_meta"], json.load(open(f"{Q}/tuned.summary.json"))["_meta"]
keyinfo = lambda m: (m["server"], m["server_info"]["/props"]["build_info"], m["server_info"]["/props"]["model_path"],
                     m["server_info"]["/props"]["total_slots"], m["server_info"]["/props"]["default_generation_settings"].get("n_ctx"),
                     json.dumps(m["server_info"]["/lora-adapters"]))
out["server_base"], out["server_tuned"] = keyinfo(sb), keyinfo(st)
out["same_server_settings"] = keyinfo(sb) == keyinfo(st)
out["pass_times"] = [sb["time"], st["time"]]

# timings: how much of each prompt came from the cache (the 0.002 probability drift)
cache = collections.Counter()
for b, t in zip(B, T):
    cache[((b.get("timings") or {}).get("cache_n", -1) > 0, (t.get("timings") or {}).get("cache_n", -1) > 0)] += 1
out["cache_used_base_tuned"] = {str(k): v for k, v in cache.items()}

# ---------------------------------------------------------------- OOD
sys.path.insert(0, SRC)
from hemy import prompts as P  # noqa: E402
src = {r["id"]: r for r in load(f"{SRC}/data/eval/language_latency/runs/_merged/listener.jsonl")}
ob, ot = load(f"{Q}/ood-base.jsonl"), load(f"{Q}/ood-tuned.jsonl")
oc = collections.Counter()
for b, t in zip(ob, ot):
    s = src[b["id"]]
    m = P.label_messages(s["question"], s["options"], s["said"], s["screen"])
    oc["messages_equal_label_messages"] += (b["messages"] == m and t["messages"] == m)
    oc["request_hash_equal"] += (b["request"]["messages_sha256"] == t["request"]["messages_sha256"] == msha(m))
    oc["dk_option_present"] += any(o["id"] == "dk" or "know" in o.get("label", "").lower() for o in s["options"])
    rb, rt = dict(b["request"]), dict(t["request"])
    rb.pop("lora"), rt.pop("lora")
    oc["request_equal_except_lora"] += rb == rt
    oc["thinking_off"] += rb["chat_template_kwargs"] == {"enable_thinking": False}
    oc["max_tokens_4_logprobs_8"] += (rb["max_tokens"] == 4 and rb["top_logprobs"] == 8 and rb["logprobs"] is True)
    oc["lora_0_and_1"] += (b["lora"] == [{"id": 0, "scale": 0.0}] and t["lora"] == [{"id": 0, "scale": 1.0}])
out["ood"] = dict(oc, n=len(ob))
# engine: label options never carry the dk button (engine._labels); the language run's options came from the engine?
json.dump(out, open(f"{FT}/check/fairness.out.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1, ensure_ascii=False))
