#!/usr/bin/env python3
"""Check the tester cards through a Hemy server's own API (the kiosk's calls), before they are published.

    .venv/bin/python deploy/try-worker/tools/check_cards.py --base http://127.0.0.1:8201 --state <state folder> \
        --cards state/try/cards.json [--token-file <state>/staff.token] [--strangers-random 3]

Guest: for every card, one lost-key session on the card's room in which every question is answered as a tester who
reads the card would answer it: the true option when the question's template is one the card covers
(<cards>.coverage.json), else "I don't know". The true option is read from the server's state database, exactly as
src/tests/e2e/lib.mjs truth() does. Pass: FULL or LIMITED.
Stranger: for every stranger card, one session answering "I don't know" to everything (all a stranger knows), and
--strangers-random sessions tapping a random option. Pass for "I don't know": HUMAN. Random taps are reported.
After every session the room gets the "Fresh try" reset (as hemy-try-fresh does on the instance).
Meant for a REPLAY clone of the instance (same code, a copy of its data, a scratch state, the same settings):
outcomes are decided by code only, and the instance's own sessions stay clean.
"""
from __future__ import annotations

import argparse
import json
import random
import sqlite3
import sys
import urllib.request
from pathlib import Path


class Api:
    def __init__(self, base: str, token: str | None):
        self.base, self.token = base.rstrip("/"), token

    def __call__(self, path: str, body: dict | None = None) -> dict:
        req = urllib.request.Request(self.base + path, method="POST" if body is not None else "GET")
        if self.token:
            req.add_header("X-Hemy-Staff", self.token)
        data = None
        if body is not None:
            req.add_header("content-type", "application/json")
            data = json.dumps(body).encode()
        try:
            with urllib.request.urlopen(req, data=data, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            return {"_http": e.code, **json.loads(e.read() or b"{}")}


def current(db: Path, sid: str) -> dict:
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    row = con.execute("select state from sessions where sid=?", (sid,)).fetchone()
    con.close()
    return (json.loads(row[0]) if row else {}).get("current") or {}


def session(api: Api, db: Path, room: str, mode: str, covered: set[str], rng: random.Random) -> dict:
    s = api("/api/lostkey/start", {"room": room, "lang": "en"})
    if not s.get("sid"):
        return {"error": s}
    sid = s["sid"]
    x = api(f"/api/lostkey/{sid}/question")
    n, tids, uncovered = 0, [], []
    while x and not x.get("done") and n < 12:
        n += 1
        cur = current(db, sid)
        tids.append(cur.get("tid"))
        real = [o["id"] for o in x.get("options", []) if o["id"] != "dk"]
        if mode == "card":
            if cur.get("tid") in covered and cur.get("true_ids"):
                oid = cur["true_ids"][0]
            else:
                oid = "dk"
                uncovered.append(cur.get("tid"))
        elif mode == "random":
            oid = rng.choice(real)
        else:
            oid = "dk"
        r = api(f"/api/lostkey/{sid}/answer", {"qid": x["qid"], "option_id": oid, "response_ms": 4000})
        x = r.get("next") or r
    out = {"sid": sid, "outcome": x.get("outcome"), "n": n, "tids": tids, "uncovered": uncovered}
    op = api(f"/api/lostkey/{sid}/open", {})
    out["open"] = (op.get("open") or {}).get("kind")
    if op.get("open"):
        api(f"/api/lostkey/{sid}/open-answer", {"oid": op["open"]["oid"], "text": "", "via": "skip"})
    api("/api/staff/reset", {"room": room, "templates": True, "key": True})
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--state", required=True)
    ap.add_argument("--cards", required=True)
    ap.add_argument("--token-file")
    ap.add_argument("--strangers-random", type=int, default=3)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.base.rstrip("/").endswith(":8000") or a.base.rstrip("/").endswith(":8200"):
        print("check_cards.py: not against the real server or the public instance; use a replay clone", file=sys.stderr)
        return 2
    token = Path(a.token_file).read_text().strip() if a.token_file else None
    api, db, rng = Api(a.base, token), Path(a.state) / "hemy.sqlite", random.Random(a.seed)
    cards = json.loads(Path(a.cards).read_text())
    cov = json.loads(Path(a.cards + ".coverage.json").read_text())
    api("/api/staff/reset", {})
    res, bad = {"guests": [], "strangers_dk": [], "strangers_random": []}, 0
    for g in cards["guests"]:
        r = session(api, db, g["room"], "card", set(cov[g["room"]]), rng)
        ok = r.get("outcome") in ("FULL", "LIMITED")
        bad += not ok
        res["guests"].append({"room": g["room"], **r, "pass": ok})
        print(f"guest    {g['room']}: {r.get('outcome')} after {r.get('n')} questions"
              f"{'' if not r.get('uncovered') else ' UNCOVERED ' + ','.join(map(str, r['uncovered']))}"
              f" open={r.get('open')} {'ok' if ok else 'FAIL'}", flush=True)
    for s in cards["strangers"]:
        r = session(api, db, s["room"], "dk", set(), rng)
        ok = r.get("outcome") == "HUMAN"
        bad += not ok
        res["strangers_dk"].append({"room": s["room"], **r, "pass": ok})
        print(f"stranger {s['room']} (I don't know): {r.get('outcome')} after {r.get('n')} {'ok' if ok else 'FAIL'}", flush=True)
        for _ in range(a.strangers_random):
            r = session(api, db, s["room"], "random", set(), rng)
            res["strangers_random"].append({"room": s["room"], **r})
            print(f"stranger {s['room']} (random taps): {r.get('outcome')} after {r.get('n')}", flush=True)
    keys = sum(1 for r in res["strangers_random"] if r.get("outcome") in ("FULL", "LIMITED"))
    print(f"\nguests with a key: {sum(r['pass'] for r in res['guests'])}/{len(res['guests'])}; "
          f"strangers (I don't know) with a key: {sum(not r['pass'] for r in res['strangers_dk'])}/{len(res['strangers_dk'])}; "
          f"strangers (random taps) with a key: {keys}/{len(res['strangers_random'])}")
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
