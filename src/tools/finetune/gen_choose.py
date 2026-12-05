#!/usr/bin/env python3
"""CHOOSE data: non-secret stay context + eligible list (+ guest remarks) -> {"id": <eligible id>, "why": str}.

The label is computed by code with the rules written in hemy/prompts.py CHOOSE_SYS, in this order:
  1. never a family the guest's remarks rule out ("I didn't go to the bar" -> no bar questions);
  2. prefer stay actions (minibar, bar, restaurant, room_service, requests, hemy_chat) over booking and room facts;
  3. prefer a family that has not been asked yet;
  4. then more information bits (ties: first in the list).
Remarks (teacher-written, several languages) are taken from gen_screen SKIP seeds plus neutral small talk.
The context never contains answers, names, age, nationality or language.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random

from common import HELD_OUT_TEMPLATES, TEMPLATES
from gen_screen import SEEDS as SCREEN_SEEDS, bucket as screen_bucket

ACTION = {"minibar", "bar", "restaurant", "room_service", "requests", "hemy_chat"}
NEUTRAL = [
    "I'm so tired", "sorry, long day", "ich bin müde", "je suis épuisé", "sono stanchissimo", "okay", "let's go",
    "I lost my key card at dinner", "die Karte geht nicht mehr", "ma clé ne marche plus", "la chiave non funziona più",
    "I was at the bar with friends", "ich war kurz an der Bar", "j'ai pris un verre au bar", "sono passato al bar",
    "I had dinner here, it was great", "the minibar is well stocked", "I asked Hemy about breakfast earlier",
]
WHY = {
    "remark": ["The guest said they did not use {skipped}, so {fam} is the best remaining question.",
               "Skipping {skipped} as the guest asked; {fam} has the most information left.",
               "{skipped} ruled out by the guest's remark; asking about {fam} instead."],
    "action": ["Something the guest did during the stay ({fam}) is more informative than booking facts.",
               "{fam} is a recent action of the guest and has not been asked yet.",
               "Asking about {fam}: a private stay action with the most information bits."],
    "fallback": ["Only booking and room facts are left; {fam} carries the most information.",
                 "No stay actions are left to ask; {fam} is the best remaining question."],
    "asked": ["{fam} has not been asked yet, so it adds new evidence.", "Moving to a new family, {fam}, with good information."],
}
FAM_NAME = {"minibar": "the minibar", "bar": "the bar", "restaurant": "the restaurant", "room_service": "room service",
            "requests": "requests", "hemy_chat": "the check-in chat", "booking": "the booking", "room": "the room"}


def skip_remarks(family: str, split: str) -> list[str]:
    out = []
    for lang, text, lab in SCREEN_SEEDS:
        if lab == f"SKIP {family}":
            out.append(text)
    return out


def bucket(s: str) -> str:
    h = int(hashlib.sha1(("choose:" + s).encode()).hexdigest(), 16) % 100
    return "train" if h < 70 else ("valid" if h < 80 else "test")


def policy(eligible: list[dict], asked_fams: set, skipped: set) -> dict | None:
    cands = [e for e in eligible if e["family"] not in skipped]
    if not cands:
        return None

    def key(ie):
        i, e = ie
        return (e["family"] in ACTION, e["family"] not in asked_fams, round(e["info_bits"], 1), -i)
    return max(enumerate(cands), key=key)[1]


def make(rng: random.Random, split: str) -> dict | None:
    pool_t = TEMPLATES if split == "test" else [t for t in TEMPLATES if t["id"] not in HELD_OUT_TEMPLATES]
    solo = rng.random() < 0.55
    adults = 1 if solo else rng.choice([1, 2, 2, 2, 3])
    children = 0 if solo else rng.choice([0, 0, 1, 2])
    if adults == 1 and children == 0:
        solo = True
    nights = rng.choice([1, 2, 2, 3, 4])
    night_index = rng.randint(1, nights)
    fams_with_data = set(rng.sample(sorted({t["family"] for t in pool_t}), rng.randint(2, 6))) | {"booking"}
    if not solo:
        fams_with_data.discard("minibar")  # minibar questions only for solo stays
    asked_n = rng.choice([0, 0, 1, 2, 3])
    usable = [t for t in pool_t if t["family"] in fams_with_data]
    rng.shuffle(usable)
    asked = usable[:asked_n]
    rest = usable[asked_n:]
    if len(rest) < 2:
        return None
    eligible_t = rest[: rng.randint(2, min(8, len(rest)))]
    eligible = []
    for t in eligible_t:
        bits = max(0.2, round(t["info_bits"] + rng.uniform(-0.5, 0.5), 1))
        eligible.append({"id": t["id"], "family": t["family"], "info_bits": bits, "summary": t["summary"]})
    rng.shuffle(eligible)
    # remarks
    remarks, skipped = [], set()
    r = rng.random()
    elig_fams = sorted({e["family"] for e in eligible if e["family"] in ACTION or e["family"] == "booking"})
    kind = "plain"
    if r < 0.45 and elig_fams:
        fam = rng.choice(elig_fams)
        cands = [x for x in skip_remarks(fam, split) if screen_bucket(x) == split] or skip_remarks(fam, split)
        if cands:
            remarks.append(rng.choice(cands))
            skipped.add(fam)
            kind = "skip_remark"
            if rng.random() < 0.25 and len(elig_fams) > 2:
                fam2 = rng.choice([f for f in elig_fams if f != fam])
                c2 = [x for x in skip_remarks(fam2, split) if screen_bucket(x) == split] or skip_remarks(fam2, split)
                if c2:
                    remarks.append(rng.choice(c2))
                    skipped.add(fam2)
                    kind = "two_skips"
    elif r < 0.65:
        remarks.append(rng.choice(NEUTRAL))
        kind = "neutral_remark"
    if rng.random() < 0.15 and remarks:
        remarks.insert(0, rng.choice(NEUTRAL))
    asked_fams = {t["family"] for t in asked}
    best = policy(eligible, asked_fams, skipped)
    if best is None:
        return None
    fam = FAM_NAME[best["family"]]
    if skipped:
        why = rng.choice(WHY["remark"]).format(skipped=" and ".join(FAM_NAME[s] for s in sorted(skipped)), fam=fam)
    elif best["family"] in ACTION:
        why = rng.choice(WHY["action"] + (WHY["asked"] if asked_fams else [])).format(fam=fam)
    else:
        why = rng.choice(WHY["fallback"]).format(fam=fam)
    why = why[0].upper() + why[1:]
    context = {"lang": rng.choice(["en", "de", "fr", "it"]), "solo": solo, "adults": adults, "children": children, "nights": nights,
               "night_index": night_index, "families_available": sorted(fams_with_data), "remarks": remarks,
               "asked": [t["id"] for t in asked]}
    # which ids would violate the remarks (for the eval)
    banned = [e["id"] for e in eligible if e["family"] in skipped]
    return {"task": "choose", "kind": kind, "context": context, "eligible": eligible, "target_id": best["id"], "why": why,
            "banned_ids": banned, "template_ids": [e["id"] for e in eligible]}


def generate(seed: int, n: int, split: str) -> list[dict]:
    rng = random.Random(f"choose-{seed}-{split}")
    out, seen, tries = [], set(), 0
    while len(out) < n and tries < n * 50:
        tries += 1
        ex = make(rng, split)
        if ex is None:
            continue
        k = json.dumps([ex["context"], ex["eligible"]], sort_keys=True)
        if k in seen:
            continue
        seen.add(k)
        out.append(ex)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--n-train", type=int, default=900)
    ap.add_argument("--n-valid", type=int, default=80)
    ap.add_argument("--n-test", type=int, default=150)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "..", "data", "finetune", "structured"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for split, n in (("train", a.n_train), ("valid", a.n_valid), ("test", a.n_test)):
        rows = generate(a.seed, n, split)
        with open(os.path.join(a.out, f"choose_{split}.jsonl"), "w") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(split, len(rows))
