#!/usr/bin/env python3
"""Pick real rows of the language run for slide 4's language picker ("choose a language and see what Apertus read").

    pitch/data/results/language_latency.json  -> runs[] (the live run directories)
    src/data/eval/language_latency/runs/<dir>/listener.jsonl  -> one row per typed answer: what was said, the options,
                                                                 what the guest meant, which option Apertus picked
 -> src/web/stage/assets/demo-how/listener-cases.json

Per language: up to three rows, read as they are: a messy answer Apertus read right, a correction or ordinal answer,
and the first row it got wrong, if there is one (where it stops). Nothing is rewritten; counts per language are not
copied here (the slide reads them from results.json).
Usage: pitch/tools/sync_stage_cases.py [run_dir]
"""
import ast
import datetime
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HEMY = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HEMY, "src", "web", "stage", "assets", "demo-how", "listener-cases.json")


def lit(v):
    if isinstance(v, str) and v[:1] in "[{":
        try:
            return ast.literal_eval(v)
        except Exception:
            return v
    return v


def main(argv):
    run = argv[0] if argv else None
    if not run:
        res = json.load(open(os.path.join(HEMY, "pitch", "data", "results", "language_latency.json"), encoding="utf-8"))
        live = [r for r in res.get("runs", []) if r.get("mode") == "live"]
        run = os.path.join(HEMY, live[0]["dir"]) if live else None
    path = os.path.join(run, "listener.jsonl") if run else ""
    if not path or not os.path.exists(path):
        print("no listener.jsonl found", file=sys.stderr)
        return 1
    rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    by = {}
    for r in rows:
        opts = lit(r.get("options")) or []
        porter = lit(r.get("porter")) or {}
        got = porter.get("option_id") if isinstance(porter, dict) else None
        accept = lit(r.get("accept_ids")) or []
        ok = (got in accept) if got else bool(r.get("accept_none"))
        label = {o.get("id"): o.get("label") for o in opts if isinstance(o, dict)}
        timing = lit(r.get("label_timing")) or {}
        item = {
            "id": r.get("id"), "lang": r.get("lang"), "kind": r.get("kind"), "said": r.get("said"),
            "question": r.get("question"), "options": [label[k] for k in sorted(label)],
            "meant": label.get(r.get("expected_id")) if r.get("expected_id") else None,
            "got": label.get(got) if got else None, "ok": ok,
            "ms": timing.get("wall_ms") if isinstance(timing, dict) else None,
        }
        by.setdefault(r.get("lang"), []).append(item)
    picked = {}
    for lg, items in by.items():
        out = []
        first = lambda pred: next((x for x in items if pred(x) and x not in out), None)
        for pred in (lambda x: x["ok"] and x["kind"] == "messy" and x["got"],
                     lambda x: x["ok"] and x["kind"] in ("correction", "ordinal", "multi") and x["got"],
                     lambda x: not x["ok"]):
            x = first(pred)
            if x:
                out.append(x)
        picked[lg] = out
    data = {
        "generated_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "made_by": "pitch/tools/sync_stage_cases.py",
        "run": os.path.relpath(run, HEMY),
        "note": "AI-written typed answers, not blind; Apertus v1.5 8B on the laptop GPU, Fri 18:04",
        "languages": picked,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    os.replace(OUT + ".tmp", OUT)
    print("listener cases:", ", ".join("%s %d" % (k, len(v)) for k, v in sorted(picked.items())), "->", os.path.relpath(OUT, HEMY))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
