#!/usr/bin/env python3
"""Checker (Fri 4 Dec 2026): independent leakage check of the fine-tune test rows and of the OOD listener sample.

1. held-out rows (the 470 evaluated, and all 828) vs training + validation rows:
   exact rendered prompt (mlx/*.jsonl), exact chat messages, normalised user message,
   normalised surface text (label answer, screen remark, screen seed, choose remark sentences, phrase template),
   label near-duplicates: same answer + same option SET (order ignored) [+ same question],
   fuzzy near-duplicates: character-trigram Jaccard >= 0.8 or difflib ratio >= 0.9 on the surface text.
2. OOD sample (164 typed answers of the language evaluation): every 'said' text vs every fine-tune text of any task
   and split (label answers, screen remarks and seeds, choose remarks): normalised equality, containment either way
   (whole words), fuzzy similarity. Reports what remains in the 124 kept items.
Reads only; writes src/data/finetune/check/leakage_check.out.json. Run: python3 -I src/data/finetune/check/leakage_check.py
author_tool: claude (checker role).
"""
import collections
import difflib
import json
import os
import re
import unicodedata

HEMY = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
FT = f"{HEMY}/src/data/finetune"


def load(p):
    return [json.loads(l) for l in open(p, encoding="utf-8")]


def norm(s):
    s = unicodedata.normalize("NFKC", s or "").casefold()
    return "".join(ch for ch in s if ch.isalnum())


def words(s):
    s = unicodedata.normalize("NFKC", s or "").casefold()
    return " ".join(re.findall(r"\w+", s))


def tri(s):
    s = " " + words(s) + " "
    return {s[i:i + 3] for i in range(max(0, len(s) - 2))}


def jacc(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


chat = {sp: load(f"{FT}/{sp}.jsonl") for sp in ("train", "valid", "test")}
mlx = {sp: load(f"{FT}/mlx/{sp}.jsonl") for sp in ("train", "valid", "test")}
st = {(t, sp): (load(f"{FT}/structured/{t}_{sp}.jsonl") if os.path.getsize(f"{FT}/structured/{t}_{sp}.jsonl") else [])
      for t in ("label", "screen", "choose", "phrase") for sp in ("train", "valid", "test")}
sel = [r["id"] for r in load(f"{FT}/eval/q4km-run2/base.jsonl")]
SEL = set(sel)
out = {"n_selected": len(sel)}


def user(r):
    return r["messages"][-1]["content"]


def guest_said(r):
    m = re.search(r"The guest said: <<<(.*)>>>\s*$", user(r), re.S)
    return m.group(1) if m else None


def choose_remarks(r):
    m = re.search(r"- the guest said: (.*?)\n\nEligible", user(r), re.S)
    if not m:
        return []
    return re.findall(r"<<<(.*?)>>>", m.group(1), re.S)


# ---------------------------------------------------------------- 1. exact and normalised
tv_prompt = {d["prompt"] for sp in ("train", "valid") for d in mlx[sp]}
tv_prompt_completion = {(d["prompt"], d.get("completion")) for sp in ("train", "valid") for d in mlx[sp]}
tv_msgs = {json.dumps(r["messages"], ensure_ascii=False, sort_keys=True) for sp in ("train", "valid") for r in chat[sp]}
tv_user = {(r["task"], norm(user(r))) for sp in ("train", "valid") for r in chat[sp]}
mlx_test = {d["id"]: d for d in mlx["test"]}
assert all(r["id"] in mlx_test for r in chat["test"]), "a test row has no rendered prompt"

# surface texts of training/validation per task
tv_label_ans = collections.defaultdict(list)
for sp in ("train", "valid"):
    for s in st[("label", sp)]:
        tv_label_ans[norm(s["free_text"])].append(s)
tv_screen_text = {norm(s["text"]) for sp in ("train", "valid") for s in st[("screen", sp)]}
tv_screen_seed = {norm(s["seed"]) for sp in ("train", "valid") for s in st[("screen", sp)]}
tv_choose_rem = collections.Counter(norm(x) for sp in ("train", "valid") for r in chat[sp] if r["task"] == "choose" for x in choose_remarks(r))
tv_phrase_tpl = {s["template"]["id"] for s in st[("phrase", "train")]}

# map test chat rows to structured rows (label: question+options+answer; screen: text) for seeds and option sets
lab_test_struct = st[("label", "test")]
scr_test_struct = st[("screen", "test")]


def label_key_struct(s):
    return (norm(s["question"]), tuple(norm(o["label"]) for o in s["options"]), norm(s["free_text"]))


def label_key_chat(r):
    u = user(r)
    q = re.search(r"Question on the screen: (.*?)\nOptions:", u, re.S).group(1)
    opts = re.findall(r"^[A-H]\) (.*)$", re.search(r"Options:\n(.*?)\n\nThe guest said", u, re.S).group(1), re.M)
    return (norm(q), tuple(norm(o) for o in opts), norm(guest_said(r)))


lab_struct_by_key = {label_key_struct(s): s for s in lab_test_struct}
scr_struct_by_text = collections.defaultdict(list)
for s in scr_test_struct:
    scr_struct_by_text[norm(s["text"])].append(s)

tv_label_set = collections.defaultdict(list)       # (answer, option set) -> rows
tv_label_qset = collections.defaultdict(list)      # (question, answer, option set) -> rows
for sp in ("train", "valid"):
    for s in st[("label", sp)]:
        k = (norm(s["free_text"]), frozenset(norm(o["label"]) for o in s["options"]))
        tv_label_set[k].append(s)
        tv_label_qset[(norm(s["question"]),) + k].append(s)

# fuzzy index per task
fz = {"label": [(s["free_text"], tri(s["free_text"])) for sp in ("train", "valid") for s in st[("label", sp)]],
      "screen": [(s["text"], tri(s["text"])) for sp in ("train", "valid") for s in st[("screen", sp)]],
      "choose": [(x, tri(x)) for x in {x for sp in ("train", "valid") for r in chat[sp] if r["task"] == "choose" for x in choose_remarks(r)}]}
inv = {}
for task, lst in fz.items():
    d = collections.defaultdict(set)
    for i, (_, g) in enumerate(lst):
        for t in g:
            d[t].add(i)
    inv[task] = d


def nearest(task, text):
    g = tri(text)
    cand = collections.Counter()
    for t in g:
        for i in inv[task].get(t, ()):
            cand[i] += 1
    best = (0.0, 0.0, None)
    for i, _ in cand.most_common(60):
        s, g2 = fz[task][i]
        j = jacc(g, g2)
        r = difflib.SequenceMatcher(None, words(text), words(s)).ratio()
        if (j, r) > best[:2]:
            best = (j, r, s)
    return best


for name, rows in (("held_out_470", [r for r in chat["test"] if r["id"] in SEL]), ("all_test_828", chat["test"])):
    res = {}
    for task in ("label", "screen", "choose", "phrase"):
        rr = [r for r in rows if r["task"] == task]
        o = {"n": len(rr),
             "exact_prompt": sum(mlx_test[r["id"]]["prompt"] in tv_prompt for r in rr),
             "exact_messages": sum(json.dumps(r["messages"], ensure_ascii=False, sort_keys=True) in tv_msgs for r in rr),
             "normalised_user_message": sum((task, norm(user(r))) in tv_user for r in rr)}
        if task == "label":
            hits, set_hits, qset_hits, fuzzy, unmapped = [], [], [], [], 0
            for r in rr:
                a = guest_said(r)
                if norm(a) in tv_label_ans:
                    hits.append(a)
                s = lab_struct_by_key.get(label_key_chat(r))
                if s is None:
                    unmapped += 1
                    continue
                k = (norm(s["free_text"]), frozenset(norm(x["label"]) for x in s["options"]))
                if k in tv_label_set:
                    set_hits.append([a, [x["label"] for x in s["options"]]])
                if (norm(s["question"]),) + k in tv_label_qset:
                    qset_hits.append(a)
                j, ra, near = nearest("label", a)
                if (j >= 0.8 or ra >= 0.9) and norm(near) != norm(a):
                    fuzzy.append([a, near, round(j, 2), round(ra, 2), r["kind"]])
            o.update(surface_answer=len(hits), surface_examples=sorted(set(hits)),
                     same_answer_same_option_set_any_order=len(set_hits), set_examples=set_hits[:10],
                     same_question_answer_option_set=len(qset_hits), fuzzy_near_duplicates=len(fuzzy), fuzzy_examples=fuzzy[:25],
                     unmapped_to_structured=unmapped)
        if task == "screen":
            hits, seed_hits, fuzzy, unm = [], [], [], 0
            for r in rr:
                a = guest_said(r)
                if norm(a) in tv_screen_text:
                    hits.append(a)
                ss = scr_struct_by_text.get(norm(a))
                if not ss:
                    unm += 1
                elif any(norm(s["seed"]) in tv_screen_seed for s in ss):
                    seed_hits.append([a, ss[0]["seed"], r["kind"]])
                j, ra, near = nearest("screen", a)
                if (j >= 0.8 or ra >= 0.9) and norm(near) != norm(a):
                    fuzzy.append([a, near, round(j, 2), round(ra, 2), r["kind"], r["target"]])
            o.update(surface_text=len(hits), surface_examples=sorted(set(hits)), seed_in_train_or_valid=len(seed_hits),
                     seed_examples=seed_hits[:40], fuzzy_near_duplicates=len(fuzzy), fuzzy_examples=fuzzy[:40], unmapped=unm)
        if task == "choose":
            with_rem = [r for r in rr if choose_remarks(r)]
            reuse = [r for r in with_rem if any(norm(x) in tv_choose_rem for x in choose_remarks(r))]
            allreuse = [r for r in with_rem if all(norm(x) in tv_choose_rem for x in choose_remarks(r))]
            fuzzy = []
            for r in with_rem:
                for x in choose_remarks(r):
                    if norm(x) in tv_choose_rem:
                        continue
                    j, ra, near = nearest("choose", x)
                    if j >= 0.8 or ra >= 0.9:
                        fuzzy.append([x, near, round(j, 2), round(ra, 2)])
            elig_n = collections.Counter(len(re.findall(r"^- \S+ \(family ", user(r).split("Eligible questions:")[1], re.M)) for r in rr)
            o.update(rows_with_remark=len(with_rem), rows_reusing_a_training_remark=len(reuse), rows_all_remarks_from_training=len(allreuse),
                     rows_without_remark=len(rr) - len(with_rem), fuzzy_near_duplicate_remarks=len(fuzzy), fuzzy_examples=fuzzy[:10],
                     eligible_count_histogram=dict(sorted(elig_n.items())),
                     rows_with_stay_facts=sum(("registered guests:" in user(r)) or ("nights booked:" in user(r)) for r in rr))
        if task == "phrase":
            tpls = {s["template"]["id"] for s in st[("phrase", "test")]}
            o.update(test_templates=sorted(tpls), test_templates_in_train=sorted(tpls & tv_phrase_tpl))
        res[task] = o
    out[name] = res

# held-out templates of the label task: really absent from train/valid?
held = {"restaurant_items", "minibar_snack", "table_time", "card_type", "room_beds"}
out["held_out_templates_in_train_or_valid"] = {t: sum(1 for sp in ("train", "valid") for s in st[("label", sp)] if s["template"] == t) for t in held}

# ---------------------------------------------------------------- 2. OOD
src = load(f"{HEMY}/src/data/eval/language_latency/runs/_merged/listener.jsonl")
fin = json.load(open(f"{HEMY}/pitch/data/results/finetune.json", encoding="utf-8"))
removed = set(fin["out_of_distribution"]["removed_ids"])
all_ft = []
for t in ("label", "screen", "choose"):
    for sp in ("train", "valid", "test"):
        for s in st[(t, sp)]:
            if t == "label":
                all_ft.append((s["free_text"], t, sp))
            elif t == "screen":
                all_ft.append((s["text"], t, sp))
                all_ft.append((s["seed"], t + "_seed", sp))
            else:
                for x in (s.get("context") or {}).get("remarks") or []:
                    all_ft.append((x, t, sp))
ft_norm = collections.defaultdict(set)
for x, t, sp in all_ft:
    ft_norm[norm(x)].add(f"{t}/{sp}")
ft_words = [(" " + words(x) + " ", t, sp, x) for x, t, sp in all_ft]
fz["ood"] = [(x, tri(x)) for x, _, _ in all_ft]
d = collections.defaultdict(set)
for i, (_, g) in enumerate(fz["ood"]):
    for t in g:
        d[t].add(i)
inv["ood"] = d
rows = []
for r in src:
    said = r["said"]
    w = " " + words(said) + " "
    exact = sorted(ft_norm.get(norm(said), ()))
    contained_in_ft = sorted({f"{t}/{sp}" for fw, t, sp, _ in ft_words if w.strip() and w in fw})
    ft_in_said = sorted({f"{t}/{sp}" for fw, t, sp, x in ft_words if len(words(x)) >= 6 and fw in w})
    j, ra, near = nearest("ood", said)
    rows.append({"id": r["id"], "kind": r["kind"], "lang": r["lang"], "said": said, "removed": r["id"] in removed,
                 "exact": exact, "said_inside_ft": contained_in_ft, "ft_inside_said": ft_in_said,
                 "nearest": near, "jacc": round(j, 2), "ratio": round(ra, 2), "src_ft_overlap": r.get("ft_overlap")})
kept = [x for x in rows if not x["removed"]]
kept_train = [x for x in kept if any(s.endswith("/train") or s.endswith("/valid") for s in x["exact"] + x["said_inside_ft"] + x["ft_inside_said"])]
kept_fuzzy = [x for x in kept if (x["jacc"] >= 0.8 or x["ratio"] >= 0.9) and not x["exact"]]
kept_fuzzy70 = [x for x in kept if (x["jacc"] >= 0.6 or x["ratio"] >= 0.8) and not x["exact"]]
out["ood"] = {"n": len(rows), "removed": len(removed), "kept": len(kept),
              "kept_with_exact_or_containment_in_train_or_valid_any_task": len(kept_train),
              "kept_examples_exact_or_containment": [[x["said"], x["exact"], x["said_inside_ft"], x["ft_inside_said"]] for x in kept_train][:30],
              "kept_fuzzy_near_dup_(jacc>=0.8_or_ratio>=0.9)": len(kept_fuzzy),
              "kept_fuzzy_examples": [[x["said"], x["nearest"], x["jacc"], x["ratio"], x["kind"]] for x in kept_fuzzy][:30],
              "kept_loose_similar_(jacc>=0.6_or_ratio>=0.8)": len(kept_fuzzy70),
              "kept_loose_examples": [[x["said"], x["nearest"], x["jacc"], x["ratio"], x["kind"]] for x in kept_fuzzy70][:40],
              "removed_but_no_overlap_found_by_me": [[x["said"], x["exact"], x["said_inside_ft"]] for x in rows if x["removed"] and not (x["exact"] or x["said_inside_ft"])],
              "src_ft_overlap_nonempty": sum(1 for x in rows if x["src_ft_overlap"]),
              "src_ft_overlap_nonempty_in_kept": [[x["said"], x["src_ft_overlap"]] for x in kept if x["src_ft_overlap"]]}
json.dump(out, open(f"{FT}/check/leakage_check.out.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1, ensure_ascii=False)[:20000])
