#!/usr/bin/env python3
"""The desk host's "Fresh try", automatic, for Hemy's public test instance (docs/RUNBOOK.md section 8, protocol
point 1: "Every attempt is a first try ... After every attempt, tap Fresh try in the room's row on /staff").

Every few seconds it reads the instance's recent lost-key sessions (GET /api/desk/sessions, staff token). For every
session that has ended and was not handled yet, it sends exactly what the "Fresh try" button on /staff sends:
POST /api/staff/reset {"room": R, "templates": true, "key": true} (the room's tries, its asked questions and
tonight's key are reset). It waits while another session on the same room is still open (started in the last
15 minutes), so it never resets a room under a running attempt. Handled session ids are kept in --done.

Why: testers draw their cards at random from about a dozen rooms; without this the second tester on a room meets
the second-key rule, a capped second try and used-up questions, and the morning's numbers measure that instead of
Hemy. Stop it with: systemctl --user stop hemy-try-fresh
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path


def call(base: str, token: str, path: str, body: dict | None = None) -> dict:
    req = urllib.request.Request(base + path, method="POST" if body is not None else "GET")
    req.add_header("X-Hemy-Staff", token)
    data = None
    if body is not None:
        req.add_header("content-type", "application/json")
        data = json.dumps(body).encode()
    with urllib.request.urlopen(req, data=data, timeout=10) as r:
        return json.load(r)


def age_min(ts: str | None) -> float:
    try:
        t = datetime.fromisoformat(ts)  # the server's hotel clock (demo offset); compare with the server clock
    except (TypeError, ValueError):
        return 1e9
    return t.timestamp()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8200")
    ap.add_argument("--token-file", required=True)
    ap.add_argument("--done", required=True)
    ap.add_argument("--every", type=float, default=4.0)
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args()
    done_path = Path(a.done)
    done = set(done_path.read_text().split()) if done_path.exists() else set()
    first = not done_path.exists()
    while True:
        try:
            token = Path(a.token_file).read_text().strip()
            rows = call(a.base, token, "/api/desk/sessions?limit=200")["sessions"]
            now = datetime.fromisoformat(call(a.base, token, "/api/clock")["now"]).timestamp()
            if first:   # a restart of this helper on an old database: handle only what ends from now on
                done |= {r["sid"] for r in rows if r.get("ended")}
                done_path.write_text("\n".join(sorted(done)))
                first = False
            open_rooms = {str(r["room"]) for r in rows
                          if not r.get("ended") and now - age_min(r.get("started")) < 15 * 60}
            for r in sorted((r for r in rows if r.get("ended") and r["sid"] not in done), key=lambda r: r["ended"]):
                room = str(r["room"] or "")
                if room and room in open_rooms:
                    continue          # another attempt on this room is running: wait for it
                if room:
                    call(a.base, token, "/api/staff/reset", {"room": room, "templates": True, "key": True})
                    print(f"{time.strftime('%H:%M:%S')} fresh try for room {room} after session {r['sid'][:8]} "
                          f"({r.get('outcome') or r.get('status')}, {r.get('n_questions')} questions)", flush=True)
                done.add(r["sid"])
                done_path.write_text("\n".join(sorted(done)))
        except Exception as e:  # noqa: BLE001 - the server restarts, the token appears later: keep going
            print(f"{time.strftime('%H:%M:%S')} not now: {e!r}", flush=True)
        if a.once:
            return 0
        time.sleep(a.every)


if __name__ == "__main__":
    sys.exit(main())
