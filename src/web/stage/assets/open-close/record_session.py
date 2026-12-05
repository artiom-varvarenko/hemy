#!/usr/bin/env python3
"""Record one lost-key session as a replay file for stage slide 3 (and the porter rows of slide 4).

Open-close slide builder, Fri 4 Dec 2026. Two ways to use it:

  1. --own (default): starts a private backend on --port (8005) in LIVE mode (Apertus at LLM_BASE_URL), on SCRATCH
     copies of src/hotel and a fresh state folder, gives the synthetic stay S0030 ("Lena", room 405, German) the
     illustrative evening of slide 2 (check-in chat about breakfast, Rivella from the minibar, a wake-up call for
     07:30, two beers at the bar), sets the hotel clock to about 01:06, plays a genuine guest who taps the right
     option after a few seconds, and stops the backend. Nothing outside the scratch folder is touched.
  2. --url http://127.0.0.1:8000: only LISTENS to a running backend's /api/stream and records the NEXT session
     (session_started ... decision, key_issued, notice), for example the rehearsed demo on Saturday morning.

The file holds the events exactly as the backend sent them, with `t` = ms from the first event, and every raw
`room` replaced by `room_masked` ("•••"). The stage plays it under a REPLAY badge, captioned
"Recorded demo session (replay). Not a measurement."

  ../../../../.venv/bin/python record_session.py --out session-replay.json
"""
import argparse
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path

import httpx

HERE = Path(__file__).resolve().parent
HEMY = HERE.parents[4]                     # .../hemy
SRC = HEMY / "src"
VENV_PY = HEMY / ".venv" / "bin" / "python"


def mask(d):
    if isinstance(d, dict):
        out = {}
        for k, v in d.items():
            if k == "room":
                out.setdefault("room_masked", "•••")
                continue
            out[k] = mask(v)
        if "room_masked" in out:
            out["room_masked"] = "•••"
        return out
    if isinstance(d, list):
        return [mask(x) for x in d]
    return d


class SSE:
    """Reads /api/stream in a thread; keeps (monotonic s, event, data)."""

    def __init__(self, base):
        self.base = base
        self.events = []
        self.stop = threading.Event()
        self.ready = threading.Event()
        self.t = threading.Thread(target=self.run, daemon=True)

    def run(self):
        with httpx.Client(timeout=None) as c:
            with c.stream("GET", self.base + "/api/stream", headers={"Accept": "text/event-stream"}) as r:
                self.ready.set()
                name, data = None, []
                for line in r.iter_lines():
                    if self.stop.is_set():
                        return
                    if line == "":
                        if name and data:
                            try:
                                obj = json.loads("\n".join(data))
                            except ValueError:
                                obj = "\n".join(data)
                            self.events.append((time.monotonic(), name, obj))
                        name, data = None, []
                    elif line.startswith("event:"):
                        name = line[6:].strip()
                    elif line.startswith("data:"):
                        data.append(line[5:].lstrip())


def prepare_scratch(root: Path, clock_hhmm=(1, 6)):
    hotel = root / "hotel"
    state = root / "state"
    if root.exists():
        shutil.rmtree(root)
    shutil.copytree(SRC / "hotel", hotel)
    state.mkdir(parents=True)
    # Lena (S0030, room 405): arrival today, the evening of slide 2
    pms = json.loads((hotel / "pms.json").read_text())
    now = datetime.now().astimezone()
    today = now.date()
    for s in pms:
        if s.get("stay_id") == "S0030":
            s.update({"arrival": today.isoformat(), "departure": (today + timedelta(days=2)).isoformat(), "nights": 2,
                      "checked_in_at": f"{today}T18:52:10+01:00", "checked_in_via": "hemy", "status": "in_house"})
    (hotel / "pms.json").write_text(json.dumps(pms, ensure_ascii=False, indent=1))

    def rewrite(name, add):
        lines = [ln for ln in (hotel / name).read_text().splitlines() if ln.strip() and json.loads(ln).get("room") != "405"]
        lines += [json.dumps(x, ensure_ascii=False) for x in add]
        (hotel / name).write_text("\n".join(lines) + "\n")

    rewrite("hemy_checkin.jsonl", [{"ts": f"{today}T18:53:40+01:00", "room": "405", "topic": "breakfast", "stay_id": "S0030"}])
    rewrite("minibar.jsonl", [{"ts": f"{today}T19:15:02+01:00", "room": "405", "item": "Rivella", "stay_id": "S0030"}])
    rewrite("requests.jsonl", [{"ts": f"{today}T21:30:12+01:00", "room": "405", "kind": "wake_up", "detail": "07:30", "stay_id": "S0030"}])
    rewrite("pos.jsonl", [{"ts": f"{today}T22:40:31+01:00", "room": "405", "outlet": "bar", "items": ["Beer", "Beer"], "stay_id": "S0030"}])
    # hotel clock: about 01:06 tonight
    target = datetime.combine(today + timedelta(days=1), datetime.min.time()).replace(hour=clock_hhmm[0], minute=clock_hhmm[1]).astimezone()
    offset = int(round((target - now).total_seconds() / 60))
    return hotel, state, offset


def true_option(state_db: Path, sid: str):
    con = sqlite3.connect(str(state_db))
    try:
        row = con.execute("SELECT state FROM sessions WHERE sid=?", (sid,)).fetchone()
    finally:
        con.close()
    st = json.loads(row[0]) if row else {}
    cur = st.get("current") or {}
    ids = cur.get("true_ids") or []
    return ids[0] if ids else "dk"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE / "session-replay.json"))
    ap.add_argument("--url", help="listen to this backend instead of starting one")
    ap.add_argument("--port", type=int, default=8005)
    ap.add_argument("--room", default="405")
    ap.add_argument("--lang", default="de")
    ap.add_argument("--think", default="3.2,2.6,3.6,2.9,3.1,2.7", help="seconds the guest takes per answer")
    ap.add_argument("--scratch", default=None)
    a = ap.parse_args()

    proc = None
    base = a.url.rstrip("/") if a.url else f"http://127.0.0.1:{a.port}"
    meta = {"kind": "recorded demo session", "label": "Recorded demo session (replay). Not a measurement."}
    try:
        if not a.url:
            root = Path(a.scratch or tempfile.mkdtemp(prefix="hemy-rec-"))
            hotel, state, offset = prepare_scratch(root)
            env = dict(os.environ, HEMY_MODE="live", HEMY_DATA=str(hotel), HEMY_STATE=str(state),
                       HEMY_CLOCK_OFFSET_MIN=str(offset), LLM_BASE_URL=os.environ.get("LLM_BASE_URL", "http://127.0.0.1:18080/v1"),
                       LLM_NAME=os.environ.get("LLM_NAME", "apertus"), LLM_API_KEY=os.environ.get("LLM_API_KEY", "none"))
            proc = subprocess.Popen([str(HEMY / ".venv/bin/uvicorn"), "hemy.api:app", "--host", "127.0.0.1", "--port", str(a.port),
                                     "--log-level", "warning"], cwd=str(SRC), env=env)
            for _ in range(80):
                try:
                    if httpx.get(base + "/api/health", timeout=1).json().get("ok"):
                        break
                except Exception:
                    pass
                time.sleep(0.25)
            meta["scratch"] = "synthetic stay S0030 with the illustrative evening of slide 2; hotel clock set to about 01:06"
        health = httpx.get(base + "/api/health", timeout=5).json()
        meta.update({"mode": health.get("mode"), "model": health.get("model"), "llm_ok": health.get("llm_ok"),
                     "hotel_clock_at_start": health.get("clock")})
        print("health:", health, file=sys.stderr)
        sse = SSE(base)
        sse.t.start()
        sse.ready.wait(5)
        time.sleep(0.6)
        if not a.url:
            thinks = [float(x) for x in a.think.split(",")]
            r = httpx.post(base + "/api/lostkey/start", json={"room": a.room, "lang": a.lang}, timeout=30).json()
            sid = r["sid"]
            print("greeting:", r.get("greeting"), file=sys.stderr)
            meta["greeting"] = r.get("greeting")          # Apertus's words; the SSE stream does not carry them
            time.sleep(2.0)
            q = httpx.get(f"{base}/api/lostkey/{sid}/question", timeout=30).json()
            i = 0
            while not q.get("done"):
                print(f"Q{q.get('n')}: {q.get('text')}", file=sys.stderr)
                opt = true_option(Path(env["HEMY_STATE"]) / "hemy.sqlite", sid)   # the guest knows her own evening
                time.sleep(thinks[i % len(thinks)])
                i += 1
                r = httpx.post(f"{base}/api/lostkey/{sid}/answer", json={"qid": q["qid"], "option_id": opt,
                                                                       "response_ms": int(thinks[(i - 1) % len(thinks)] * 1000)}, timeout=60).json()
                q = r.get("next") or {}
            print("result:", q.get("outcome"), q.get("title"), file=sys.stderr)
            meta["outcome"] = q.get("outcome")
            meta["result_title"] = q.get("title")
            msg = q.get("message") or ""
            meta["result_message"] = msg.replace(a.room, "•••")   # the beamer never shows a room number
            meta["questions"] = sum(1 for e in sse.events if e[1] == "question")
            time.sleep(2.5)
        else:
            print("listening for the next session ...", file=sys.stderr)
            while True:
                time.sleep(0.5)
                names = [e[1] for e in sse.events]
                if "session_started" in names and "decision" in names[names.index("session_started"):]:
                    time.sleep(2.5)
                    break
        sse.stop.set()
        evs = sse.events
        # keep the last session: from its session_started to the end
        starts = [i for i, e in enumerate(evs) if e[1] == "session_started"]
        if starts:
            k = starts[-1]
            sid0 = evs[k][2].get("sid") if isinstance(evs[k][2], dict) else None
            j = k
            while j > 0 and isinstance(evs[j - 1][2], dict) and sid0 and evs[j - 1][2].get("sid") == sid0:
                j -= 1                       # the greeting (porter say) comes just before session_started
            evs = evs[j:]
        sids = {e[2].get("sid") for e in evs if isinstance(e[2], dict) and e[2].get("sid")}
        t0 = evs[0][0] if evs else time.monotonic()
        out = []
        for (t, name, data) in evs:
            if name in ("ping",):
                continue
            if isinstance(data, dict) and data.get("sid") and data["sid"] not in sids:
                continue
            out.append({"event": name, "t": int(round((t - t0) * 1000)), "data": mask(data)})
        meta["recorded_at"] = datetime.now().astimezone().isoformat(timespec="seconds")
        Path(a.out).write_text(json.dumps({"meta": meta, "events": out}, ensure_ascii=False, indent=1) + "\n")
        print(f"wrote {a.out}: {len(out)} events, {out[-1]['t'] if out else 0} ms", file=sys.stderr)
    finally:
        if proc:
            proc.terminate()
            try:
                proc.wait(5)
            except Exception:
                proc.kill()


if __name__ == "__main__":
    main()
