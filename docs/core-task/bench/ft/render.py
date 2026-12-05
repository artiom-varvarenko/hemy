#!/usr/bin/env python3
"""Render the reader's training rows into exactly what the frozen reader sends, plus the target reply.

  python3 render.py [--server http://127.0.0.1:18091] [--check-only]

Input: ft/train.jsonl and ft/val.jsonl ({"id","kind","lang","class","entries","text","expect"}).
For each row:
  - labels: the frozen reader's own _labels() (random two-digit number per entry, entries shuffled), drawn from the
    reader's own _rng() with a training seed, so every row gets its own random labels as in the product;
  - messages: the frozen prompts.read_messages(kind, labelled, text, lang) (same system text, same list layout);
  - prompt: the messages rendered by the product's llama-server chat template (POST /apply-template,
    enable_thinking false), i.e. the bytes the reader's /v1/chat/completions call becomes;
  - completion: the one-line reply in the format READ_SYS asks for, built from row["expect"]:
      named -> "<num> <display(entry)> ; <num> <display(entry)>"   (text order)
      nothing -> "NOTHING";  categories -> "CATEGORY: <word>";  none -> "NONE"
    (off-list rows also get "NONE": the data does not carry the off-list thing in English, and the frozen
    parser reads "OFF: ..." and "NONE" as the same empty reading.)
Every completion is parsed back with the frozen reader.parse_reply and must give row["expect"] (named compared in
order, plus categories, nothing, none). Rows whose text the frozen reader's machine filter (or MAX_TEXT) stops
never reach the model; they are left out of training (kept in the report).
Writes ft/rendered/{train,valid}.jsonl ({"id","class","kind","lang","prompt","completion","labelled"}) and
ft/rendered/render_report.json. Imports the frozen files; changes none of them.
"""
import argparse
import collections
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

FT = Path(__file__).resolve().parent
BENCH = FT.parent
sys.path.insert(0, str(BENCH))
import prompts as P  # noqa: E402
import reader as R  # noqa: E402

LABEL_SEED = "ft-reader1-20261205"


def labelled_for(row):
    return R._labels(row["entries"], R._rng(LABEL_SEED, row["kind"], row["id"] + "|" + row["text"], 0))


def target_for(row, labelled):
    ex = row["expect"]
    num = {e: n for n, e in labelled}
    if ex["named"]:
        return " ; ".join(f"{num[e]} {P.display(e)}" for e in ex["named"])
    if ex["nothing"]:
        return "NOTHING"
    if ex["categories"]:
        return "CATEGORY: " + ex["categories"][0]
    return "NONE"


def same(reading, ex):
    return (list(reading["named"]) == list(ex["named"]) and list(reading["categories"]) == list(ex["categories"])
            and bool(reading["nothing"]) == bool(ex["nothing"]) and bool(reading["none"]) == bool(ex["none"]))


def apply_template(server, messages):
    body = json.dumps({"messages": messages, "chat_template_kwargs": {"enable_thinking": False}}).encode()
    req = urllib.request.Request(server.rstrip("/") + "/apply-template", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["prompt"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", default="http://127.0.0.1:18091")
    ap.add_argument("--check-only", action="store_true", help="build and parse-check targets, no rendering")
    a = ap.parse_args()
    out_dir = FT / "rendered"
    out_dir.mkdir(exist_ok=True)
    report = {"label_seed": LABEL_SEED, "frozen_sha256": {f: hashlib.sha256((BENCH / f).read_bytes()).hexdigest()
                                                          for f in ("prompts.py", "reader.py")}}
    for src, dst in (("train.jsonl", "train.jsonl"), ("val.jsonl", "valid.jsonl")):
        rows = [json.loads(x) for x in (FT / src).read_text(encoding="utf-8").splitlines() if x.strip()]
        n_ok, bad, filtered, out = 0, [], collections.Counter(), []
        for row in rows:
            labelled = labelled_for(row)
            tgt = target_for(row, labelled)
            reading, notes = R.parse_reply(tgt, labelled, row["text"])
            if not same(reading, row["expect"]):
                bad.append({"id": row["id"], "target": tgt, "reading": reading, "expect": row["expect"], "notes": notes})
                continue
            n_ok += 1
            if R.machine_looking(row["text"]):
                filtered[row["class"]] += 1
                continue
            msgs = P.read_messages(row["kind"], labelled, row["text"], row["lang"])
            rec = {"id": row["id"], "class": row["class"], "kind": row["kind"], "lang": row["lang"],
                   "completion": tgt, "labelled": labelled}
            if not a.check_only:
                rec["prompt"] = apply_template(a.server, msgs)
            out.append(rec)
        report[src] = {"rows": len(rows), "parse_back_equal": n_ok, "parse_back_differs": len(bad),
                       "differs_examples": bad[:10], "left_out_by_machine_filter": dict(filtered),
                       "written": len(out)}
        print(src, json.dumps({k: v for k, v in report[src].items() if k != "differs_examples"}), file=sys.stderr)
        if not a.check_only:
            with (out_dir / dst).open("w", encoding="utf-8") as f:
                for rec in out:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    if not a.check_only:
        (out_dir / "render_report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
