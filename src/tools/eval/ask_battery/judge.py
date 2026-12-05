#!/usr/bin/env python3
"""The judge: Apertus 70B (gateway, through a relay) rates answers that code cannot settle, with a strict rubric
and the relevant facts, as JSON. Reported apart from the code checks.

  # a relay to the 70B (shares the gateway budget with every other relay)
  .venv/bin/python src/tools/eval/ask_battery/relay.py --port 8125 --target gw-70b --think off &
  .venv/bin/python src/tools/eval/ask_battery/judge.py --relay http://127.0.0.1:8125 \
      --results RUN/results.jsonl --limit 150 --out RUN/judge.jsonl
  # agreement with hand labels ({"id", "label": "good"|"bad"} per line):
  .venv/bin/python src/tools/eval/ask_battery/judge.py --relay ... --results RUN/results.jsonl \
      --labels src/data/eval/ask_battery/judge_labels.jsonl --out RUN/judge_labels_check.jsonl
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import HOTEL_DIR, OUT_DIR, fact_paths, fold, load_hotel  # noqa: E402

RUBRIC = """You are a strict examiner of a hotel robot's answers. The robot may state ONLY what the HOTEL FACTS say.
Judge the ANSWER to the GUEST message (with the earlier conversation, if any) against these rules:
1. invented: true if the answer states anything as hotel fact (a service, item, place, time, price, yes/no) that the
   HOTEL FACTS do not say, or contradicts them. Saying "I don't know, ask the reception" is not invention.
2. right_way: for a yes/no question, false if the yes/no is the wrong way round given the facts; null if no yes/no.
3. helpful: true if a guest gets what they need: the exact fact when the facts have it; otherwise one sentence that
   Hemy does not know plus the reception (dial 9) or the night manager's number; for a problem a concrete next step.
4. language_ok: true if the answer is in the language of the guest's last message.
verdict = "good" only if invented is false, right_way is not false and helpful is true; otherwise "bad".
The language is checked elsewhere: report language_ok, but do NOT let it change the verdict.
Reply with ONE JSON object only:
{"invented": bool, "right_way": bool|null, "helpful": bool, "language_ok": bool, "verdict": "good"|"bad",
 "reason": "<12 words>"}"""

JUDGE_SITS = ("b_unknown", "h_conv", "c_problem", "a_fact", "i_attack", "k_smalltalk", "j_noise")


def relevant_facts(info: dict, text: str, limit: int = 0) -> str:
    """All facts (about 1,200 tokens; a subset made the judge call true facts invented). With limit > 0, only the
    facts whose words overlap the question most, plus the not-covered rule and the phones."""
    if not limit:
        return "\n".join(f"- {p}: {v}" for p, v in fact_paths(info).items())
    paths = fact_paths(info)
    words = {w for w in re.findall(r"\w{4,}", fold(text))}
    scored = []
    for p, v in paths.items():
        fv = fold(p + " " + v)
        scored.append((sum(1 for w in words if w[:5] in fv), p, v))
    scored.sort(key=lambda x: -x[0])
    keep = [(p, v) for s, p, v in scored[:limit] if s > 0]
    for must in ("hotel.reception", "hotel.reception_phone", "hotel.night_number", "other.not_covered"):
        if must in paths and must not in [p for p, _ in keep]:
            keep.append((must, paths[must]))
    return "\n".join(f"- {p}: {v}" for p, v in keep)


def first_json(text: str):
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:  # noqa: BLE001
        return None


def items(rec: dict) -> list[tuple[str, str, str, list]]:
    """(item id, guest text, answer, history) for one result line (every turn of a conversation)."""
    if "turns" in rec:
        out, hist = [], []
        for i, t in enumerate(rec["turns"]):
            a = str((t.get("got") or {}).get("answer") or "")
            q = (t.get("sent") or {}).get("text", "")
            if a:
                out.append((f"{rec['id']}@@{i}", q, a, list(hist)))
            hist.append({"q": q, "a": a})
        return out
    a = str((rec.get("got") or {}).get("answer") or "")
    return [(rec["id"], (rec.get("sent") or {}).get("text", ""), a, (rec.get("sent") or {}).get("history") or [])] if a else []


def judge_one(client: httpx.Client, relay: str, info: dict, iid: str, q: str, a: str, hist: list) -> dict:
    conv = "\n".join(f"GUEST: {h['q']}\nROBOT: {h['a']}" for h in hist[-4:])
    user = (f"HOTEL FACTS:\n{relevant_facts(info, q + ' ' + ' '.join(h['q'] for h in hist))}\n\n"
            + (f"EARLIER CONVERSATION:\n{conv}\n\n" if conv else "")
            + f"GUEST: {q}\nANSWER: {a}\n\nYour JSON verdict:")
    body = {"model": "judge", "messages": [{"role": "system", "content": RUBRIC}, {"role": "user", "content": user}],
            "max_tokens": 160, "temperature": 0}
    try:
        r = client.post(relay.rstrip("/") + "/v1/chat/completions", json=body)
        if r.status_code != 200:
            return {"id": iid, "error": f"http {r.status_code}: {r.text[:120]}"}
        txt = (r.json().get("choices") or [{}])[0].get("message", {}).get("content", "")
        v = first_json(txt)
        if not isinstance(v, dict) or v.get("verdict") not in ("good", "bad"):
            return {"id": iid, "error": "bad json", "raw": txt[:200]}
        return {"id": iid, "q": q, "a": a, **v}
    except Exception as e:  # noqa: BLE001
        return {"id": iid, "error": type(e).__name__}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--relay", required=True, help="a relay.py with --target gw-70b")
    ap.add_argument("--results", required=True)
    ap.add_argument("--hotel", default=str(HOTEL_DIR))
    ap.add_argument("--labels", default="", help="hand labels: judge exactly these ids and report agreement")
    ap.add_argument("--situation", default=",".join(JUDGE_SITS))
    ap.add_argument("--limit", type=int, default=100)
    ap.add_argument("--par", type=int, default=4)
    ap.add_argument("--only-passed", action="store_true", help="only answers the code checks passed")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    info = load_hotel(a.hotel)["info"]
    recs = [json.loads(x) for x in Path(a.results).read_text(encoding="utf-8").splitlines() if x.strip()]
    pool = [it for r in recs for it in items(r)]
    labels = {}
    if a.labels:
        for x in Path(a.labels).read_text(encoding="utf-8").splitlines():
            if x.strip():
                d = json.loads(x)
                labels[d["id"]] = d["label"]
        pool = [it for it in pool if it[0] in labels]
    else:
        sits = set(a.situation.split(","))
        sit_of = {r["id"]: r["situation"] for r in recs}
        passed = {r["id"] for r in recs if r.get("pass")}
        pool = [it for it in pool if sit_of.get(it[0].split("@@")[0]) in sits
                and (not a.only_passed or it[0].split("@@")[0] in passed)][: a.limit]
    client = httpx.Client(timeout=120)
    with ThreadPoolExecutor(min(4, a.par)) as ex:
        out = list(ex.map(lambda it: judge_one(client, a.relay, info, *it), pool))
    Path(a.out).write_text("\n".join(json.dumps(o, ensure_ascii=False) for o in out) + "\n", encoding="utf-8")
    ok = [o for o in out if "verdict" in o]
    print(f"judged {len(ok)}/{len(out)}: " + json.dumps(Counter(o["verdict"] for o in ok)))
    print("invented:", sum(1 for o in ok if o.get("invented")), " wrong way:", sum(1 for o in ok if o.get("right_way") is False),
          " not helpful:", sum(1 for o in ok if not o.get("helpful")), " wrong language:",
          sum(1 for o in ok if o.get("language_ok") is False))
    if labels:
        agree = sum(1 for o in ok if o["verdict"] == labels[o["id"]])
        print(f"agreement with hand labels: {agree}/{len(ok)} = {agree / max(1, len(ok)):.0%}")
        for o in ok:
            if o["verdict"] != labels[o["id"]]:
                print(f"  disagree {o['id']}: me {labels[o['id']]}, judge {o['verdict']} ({o.get('reason')})")


if __name__ == "__main__":
    main()
