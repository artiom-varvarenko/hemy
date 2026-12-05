"""Leakage check: held-out test rows vs training and validation rows (exact prompt, normalised surface text)."""
import os, json, re, sys, unicodedata, collections, hashlib
FT = os.path.join(os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..")), "src", "data", "finetune")
sel_ids = [json.loads(l)["id"] for l in open(sys.argv[1])]
def load(p): return [json.loads(l) for l in open(p)]
chat = {sp: load(f"{FT}/{sp}.jsonl") for sp in ("train", "valid", "test")}
mlx = {sp: load(f"{FT}/mlx/{sp}.jsonl") for sp in ("train", "valid", "test")}
def norm(s):
    s = unicodedata.normalize("NFKC", s).casefold()
    return "".join(ch for ch in s if ch.isalnum())
def surface(r):
    u = r["messages"][-1]["content"]
    if r["task"] in ("label", "screen"):
        m = re.search(r"The guest said: <<<(.*)>>>\s*$", u, re.S)
        return m.group(1) if m else u
    if r["task"] == "choose":
        m = re.search(r"- the guest said: (.*?)\n\nEligible", u, re.S)
        return m.group(1) if m else u
    return u  # phrase: template text + language line
def user(r): return r["messages"][-1]["content"]
def msgs(r): return json.dumps(r["messages"], ensure_ascii=False, sort_keys=True)
tv_prompts = {d["prompt"] for sp in ("train", "valid") for d in mlx[sp]}
tv_msgs = {msgs(r) for sp in ("train", "valid") for r in chat[sp]}
tv_user_norm = {(r["task"], norm(user(r))) for sp in ("train", "valid") for r in chat[sp]}
tv_surface = collections.defaultdict(set)
for sp in ("train", "valid"):
    for r in chat[sp]:
        tv_surface[r["task"]].add(norm(surface(r)))
test_prompt = {d["id"]: d["prompt"] for d in mlx["test"]}
out = {}
for name, rows in (("held_out_470", [r for r in chat["test"] if r["id"] in set(sel_ids)]), ("all_test_828", chat["test"])):
    res = {}
    for task in ("label", "screen", "choose", "phrase"):
        rr = [r for r in rows if r["task"] == task]
        ex_prompt = [r["id"] for r in rr if test_prompt[r["id"]] in tv_prompts]
        ex_msgs = [r["id"] for r in rr if msgs(r) in tv_msgs]
        nu = [r["id"] for r in rr if (task, norm(user(r))) in tv_user_norm]
        ns = [r for r in rr if norm(surface(r)) in tv_surface[task]]
        res[task] = {"n": len(rr), "exact_rendered_prompt_in_train_or_valid": len(ex_prompt),
                     "exact_messages_in_train_or_valid": len(ex_msgs),
                     "normalised_user_message_in_train_or_valid": len(nu),
                     "normalised_surface_text_in_train_or_valid": len(ns),
                     "surface_examples": sorted({surface(r)[:80] for r in ns})[:12],
                     "surface_overlap_by_kind": dict(collections.Counter(r["kind"] for r in ns))}
    out[name] = res
# the choose surface 'nothing besides the answers' is the empty-remark context: count it separately
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
out["files"] = {f"{sp}.jsonl": sha(f"{FT}/{sp}.jsonl") for sp in ("train", "valid", "test")}
out["files"].update({f"mlx/{sp}.jsonl": sha(f"{FT}/mlx/{sp}.jsonl") for sp in ("train", "valid", "test")})
out["held_out_ids_sha256"] = hashlib.sha256("\n".join(sel_ids).encode()).hexdigest()
out["n_train"] = len(chat["train"]); out["n_valid"] = len(chat["valid"])
print(json.dumps(out, indent=1, ensure_ascii=False))
