#!/usr/bin/env python3
"""The 12:00 count of the test with people (evaluation role, Sat 5 Dec 2026): section "desk" and "open_answers".

Reads, READ-ONLY, a server's state folder (default: the real server's state/prod):
  hemy.sqlite          sessions (outcome, questions), attempts (the label the desk host gave each attempt on /desk:
                       genuine, stranger, watched, companion, told), audit rows "voice_answer" (spoken answers:
                       question number and outcome, never the words)
  open_answers.sqlite  the open question in shadow mode (kind, via, code's verdict; the words are NEVER read here)
Both are first copied with SQLite's backup API from a mode=ro connection into a scratch folder, so the live server's
files are never opened for writing and a write in progress cannot tear the count.

How an attempt is known to be a genuine guest's or an impostor's: the label on /desk (POST /api/desk/attempt, table
attempts; RUNBOOK section 4 "Label every lost-key attempt"). A session without a label is NOT guessed: it is counted
under "unlabelled" with its outcome, and the count says so. Optionally --tally FILE (CSV lines "HH:MM,room,kind",
written by hand at the desk) fills in sessions that have no label: the lines are taken in time order, and each line
joins the unlabelled session of that room whose start is closest in time (within 10 minutes) and not earlier than the
session the room's previous line joined; every tally line that joins nothing is reported, and every room with two or
more lines is listed under tally.check_by_hand (with minute-resolution times, two attempts on one room within a few
minutes can only be told apart by the host's notes).

Times are the HOTEL clock (the demo clock, HEMY_CLOCK_OFFSET_MIN or the /staff clock), not the wall clock: if the
clock is moved during the test, sessions fall outside --since/--until. The count then prints a WARNING with the
hotel-clock start times of the labelled sessions outside the window (window.labelled_outside_window_started); run it
again with --since/--until on the hotel clock. Changes of the clock in the state are listed under window.clock_changes.

Rates count only sessions that ended FULL, LIMITED or HUMAN: an attempt the participant gave up (cancelled, timed out,
still open) is listed under not_decided and is NOT in n. Say so next to any rate.

Writes (counts only; nothing a person typed or said; no nickname):
  pitch/data/results/desk.json           desk.metrics.kinds.<kind>.{any_key,full,limited,human} (the deck's shape),
                                          the same objects at desk.metrics.<kind> (the report's and the video's shape),
                                          desk.metrics.impostors (every label but genuine), spoken answers, participants
  pitch/data/results/open_answers.json   open_answers.metrics.credited (genuine guests' open answers read as the
                                          record has it), .shadow.accuracy (the same object), .impostors_credited
  src/data/eval/desk/sessions.jsonl      one line per counted session: sid, room, label, times, outcome, questions,
                                          spoken counts, the open answer's verdict (no words)
--out DIR writes all three under DIR instead (the trial on a copy).

    cd src && ../.venv/bin/python tools/eval/desk_count.py                       # the real count, at 12:00
    cd src && ../.venv/bin/python tools/eval/desk_count.py --state X --out Y     # a trial on a copy
    cd src && ../.venv/bin/python tools/eval/desk_count.py --self-check          # the checks below, no state needed

Standard library only. No model call, no server, no write anywhere but the outputs. author_tool: claude
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import math
import shutil
import sqlite3
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

SRC = Path(__file__).resolve().parents[2]
REPO = SRC.parent
KINDS = ("genuine", "stranger", "watched", "companion", "told")
IMPOSTOR_KINDS = KINDS[1:]
DECIDED = ("FULL", "LIMITED", "HUMAN")
CREDITED = ("credited", "credited_nothing")
READ = ("credited", "credited_nothing", "wrong", "too_many", "category", "none")   # verdicts where the reader read
Z = 1.959963984540054


def wilson(k: int, n: int) -> tuple[float | None, float | None]:
    if n <= 0:
        return None, None
    p = k / n
    d = 1 + Z * Z / n
    c = (p + Z * Z / (2 * n)) / d
    h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def rate(k: int, n: int) -> dict:
    lo, hi = wilson(k, n)
    return {"k": int(k), "n": int(n), "rate": round(k / n, 6) if n else None,
            "lo": round(lo, 6) if lo is not None else None, "hi": round(hi, 6) if hi is not None else None}


def snapshot(state: Path, name: str, scratch: Path) -> Path | None:
    """Copy one sqlite file through a read-only connection (the WAL is included by the backup)."""
    src = state / name
    if not src.exists():
        return None
    dst = scratch / name
    con = sqlite3.connect(f"file:{src}?mode=ro", uri=True)
    try:
        out = sqlite3.connect(str(dst))
        con.backup(out)
        out.close()
    finally:
        con.close()
    return dst


def parse_ts(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s)
    except ValueError:
        return None


def rows(con: sqlite3.Connection, sql: str, args=()) -> list[dict]:
    con.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in con.execute(sql, args)]
    except sqlite3.OperationalError:     # a table this build does not have
        return []


def outcome_block(sess: list[dict]) -> dict:
    c = collections.Counter(s["outcome"] for s in sess)
    n = sum(c[o] for o in DECIDED)
    return {"n": n, "any_key": rate(c["FULL"] + c["LIMITED"], n), "full": rate(c["FULL"], n),
            "limited": rate(c["LIMITED"], n), "human": rate(c["HUMAN"], n),
            "not_decided": {k: v for k, v in sorted(c.items()) if k not in DECIDED},
            "questions_mean": (round(sum(s["n_questions"] for s in sess if s["outcome"] in DECIDED) / n, 3)
                               if n else None)}


def load_tally(path: Path, since: datetime) -> list[dict]:
    day = since.date().isoformat()
    out = []
    with path.open(encoding="utf-8") as fh:
        for i, rec in enumerate(csv.reader(fh), 1):
            if not rec or rec[0].strip().startswith("#"):
                continue
            if len(rec) < 3:
                out.append({"line": i, "error": "fewer than 3 fields"})
                continue
            hhmm, room, kind = (x.strip() for x in rec[:3])
            try:
                ts = datetime.fromisoformat(f"{day}T{hhmm}").replace(tzinfo=since.tzinfo)
            except ValueError:
                out.append({"line": i, "error": "time is not HH:MM"})
                continue
            if kind not in KINDS:
                out.append({"line": i, "error": f"kind not one of {', '.join(KINDS)}"})
                continue
            out.append({"line": i, "ts": ts, "room": room, "kind": kind})
    return out


def count(state: Path, since: datetime, until: datetime, tally: Path | None) -> tuple[dict, dict, list[dict]]:
    scratch = Path(tempfile.mkdtemp(prefix="desk-count-"))
    try:
        db_path = snapshot(state, "hemy.sqlite", scratch)
        if db_path is None:
            raise SystemExit(f"no hemy.sqlite in {state}")
        oa_path = snapshot(state, "open_answers.sqlite", scratch)
        con = sqlite3.connect(str(db_path))
        sessions = rows(con, "SELECT sid, room, known, lang, started, ended, outcome, n_questions, caps, status, trace "
                             "FROM sessions ORDER BY started")
        labels = {r["sid"]: r for r in rows(con, "SELECT sid, kind, participant, ts FROM attempts")}
        voice = rows(con, "SELECT ts, sid, data FROM audit WHERE kind='voice_answer'")
        clock_rows = rows(con, "SELECT ts, data FROM audit WHERE kind='clock' ORDER BY id")
        con.close()
        oa = {}
        if oa_path is not None:
            oc = sqlite3.connect(str(oa_path))
            # never the words: only the columns below are read
            oa = {r["sid"]: r for r in rows(oc, "SELECT sid, created, kind, via, verdict, path FROM open_answers")}
            oc.close()
    finally:
        shutil.rmtree(scratch, ignore_errors=True)

    def in_window(s):
        t = parse_ts(s["started"])
        return t is not None and since <= t < until
    window = [s for s in sessions if in_window(s)]
    outside_labelled = sum(1 for s in sessions if s["sid"] in labels and not in_window(s))
    for s in window:
        lab = labels.get(s["sid"])
        s["label"] = lab["kind"] if lab else None
        s["label_from"] = "desk" if lab else None
        s["participant"] = (lab or {}).get("participant")

    tally_report = None
    if tally is not None:
        lines = load_tally(tally, since)
        bad = [x for x in lines if "error" in x]
        joined, unjoined = 0, []
        good = sorted((x for x in lines if "error" not in x), key=lambda x: (x["ts"], x["line"]))   # time order
        last_start: dict[str, datetime] = {}   # room -> start of the session its previous line joined
        for x in good:
            floor = last_start.get(x["room"])
            cands = [s for s in window if s["label"] is None and str(s["room"]) == x["room"]
                     and abs((parse_ts(s["started"]) - x["ts"]).total_seconds()) <= 600
                     and (floor is None or parse_ts(s["started"]) >= floor)]
            if not cands:
                unjoined.append({"line": x["line"], "reason": "no unlabelled session of that room within 10 minutes"})
                continue
            best = min(cands, key=lambda s: (abs((parse_ts(s["started"]) - x["ts"]).total_seconds()), s["started"]))
            best["label"], best["label_from"] = x["kind"], "tally"
            last_start[x["room"]] = parse_ts(best["started"])
            joined += 1
        per_room = collections.Counter(x["room"] for x in good)
        check = [{"room": r, "lines": [{"line": x["line"], "time": x["ts"].strftime("%H:%M")} for x in good
                                       if x["room"] == r]} for r, k in sorted(per_room.items()) if k >= 2]
        tally_report = {"lines": len(lines), "joined": joined, "unjoined": unjoined, "unreadable": bad,
                        "check_by_hand": check,
                        "join_rule": "lines in time order; each joins the closest unlabelled session of its room "
                                     "within 10 minutes, not earlier than the room's previously joined session"}

    # spoken answers per session (audit: question number n and outcome; never words)
    sp = collections.defaultdict(list)
    for v in voice:
        try:
            d = json.loads(v["data"] or "{}")
        except ValueError:
            d = {}
        sp[v["sid"]].append({"n": d.get("n"), "outcome": d.get("outcome")})
    raw = []
    for s in window:
        vs = sp.get(s["sid"], [])
        heard_qs = collections.Counter(x["n"] for x in vs if x["outcome"] == "heard")
        tries_q = collections.Counter(x["n"] for x in vs)
        o = oa.get(s["sid"])
        try:   # the scored answers (right, wrong, dont_know per question; no words in the trace)
            tr = [x for x in json.loads(s.get("trace") or "[]")
                  if isinstance(x, dict) and not str(x.get("tid", "")).startswith("remark:")]
        except ValueError:
            tr = []
        res = collections.Counter(x.get("result") for x in tr)
        raw.append({"answers": {"right": res["right"], "wrong": res["wrong"], "dont_know": res["dont_know"]},
                    "sid": s["sid"], "room": s["room"], "known": bool(s["known"]), "label": s["label"],
                    "label_from": s["label_from"], "started": s["started"], "ended": s["ended"],
                    "outcome": s["outcome"], "status": s["status"], "n_questions": s["n_questions"],
                    "spoken_attempts": len(vs), "spoken_heard": sum(heard_qs.values()),
                    "questions_heard": len(heard_qs),
                    # a heard answer followed by another spoken attempt on the same question: a "no" or a retry
                    "questions_heard_then_spoken_again": sum(1 for q, k in heard_qs.items() if tries_q[q] > k or k > 1),
                    "open": ({"kind": o["kind"], "via": o["via"], "verdict": o["verdict"]} if o else None)})

    by_kind = {k: [r for r in raw if r["label"] == k] for k in KINDS}
    imp = [r for r in raw if r["label"] in IMPOSTOR_KINDS]
    unl = [r for r in raw if r["label"] is None]
    kinds = {k: outcome_block(v) for k, v in by_kind.items() if v}
    for k, v in kinds.items():   # answers right among the scored answers of the decided sessions ("recall")
        dec = [r for r in by_kind[k] if r["outcome"] in DECIDED]
        right = sum(r["answers"]["right"] for r in dec)
        v["recall"] = rate(right, sum(sum(r["answers"].values()) for r in dec))
        v["answers"] = {a: sum(r["answers"][a] for r in dec) for a in ("right", "wrong", "dont_know")}
    M: dict = {"kinds": kinds}
    for k, v in kinds.items():
        M[k] = v                                   # desk.metrics.<kind>: the report's and the video's path
    M["knowers"] = outcome_block([r for r in raw if r["label"] in ("watched", "companion", "told")])
    M["impostors"] = outcome_block(imp)
    M["unlabelled"] = outcome_block(unl)
    M["participants"] = len({s["participant"] for s in window if s.get("label") and s.get("participant")})
    lab = [r for r in raw if r["label"]]
    spoken_heard = sum(r["spoken_heard"] for r in lab)
    spoken_again = sum(r["questions_heard_then_spoken_again"] for r in lab)
    M["spoken"] = {
        "sessions_with_a_spoken_attempt": rate(sum(1 for r in lab if r["spoken_attempts"]), len(lab)),
        "spoken_attempts": sum(r["spoken_attempts"] for r in lab),
        "heard": spoken_heard,
        "questions_heard": sum(r["questions_heard"] for r in lab),
        "questions_heard_then_spoken_again": spoken_again,
        "questions_heard_not_spoken_again": rate(sum(r["questions_heard"] for r in lab) - spoken_again,
                                                 sum(r["questions_heard"] for r in lab)),
        "not_measurable": ("whether the guest said 'no' to 'I understood ...' and then tapped: the robot sends the "
                           "tap that follows exactly like any tap, and the heard option is not stored. "
                           "'questions_heard_not_spoken_again' is therefore an upper bound on 'confirmed without a no'."),
    }
    clock_changes = []
    for c in clock_rows:
        try:
            d = json.loads(c["data"] or "{}")
        except ValueError:
            d = {}
        clock_changes.append({"hotel_time": c["ts"], "offset_minutes": d.get("offset_minutes")})
    M["window"] = {"since": since.isoformat(), "until": until.isoformat(), "clock": "hotel clock (demo clock)",
                   "sessions_in_window": len(window), "labelled_in_window": len(lab),
                   "unlabelled_in_window": len(unl), "labelled_outside_window": outside_labelled,
                   "labelled_outside_window_started": sorted(s["started"] for s in sessions
                                                             if s["sid"] in labels and not in_window(s)),
                   "clock_changes": clock_changes,
                   "labelled_by_tally": sum(1 for r in raw if r["label_from"] == "tally")}
    if tally_report is not None:
        M["tally"] = tally_report
    n_dec = M["impostors"]["n"] + (kinds.get("genuine") or {}).get("n", 0)
    desk = {"section": "desk", "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "mode": "people", "model": "Apertus v1.5 8B Q4_K_M on the laptop's llama.cpp (the real server, live mode)",
            "build": _build(),
            "n": n_dec,
            "assumptions": [
                "Who is genuine and who an impostor is the desk host's label on /desk for each attempt; a session "
                "without a label is not guessed: it is counted under 'unlabelled'.",
                "Rates count only sessions that ended with a decision (FULL, LIMITED, HUMAN); an attempt the "
                "participant gave up (cancelled, timed out or still open) is listed under not_decided with its "
                "count and is not in n.",
                "Times are the hotel (demo) clock; sessions started outside the window on that clock are not "
                "counted (window.labelled_outside_window).",
                "Participants are event visitors who knew they were tested; they are not hotel guests. Their stays "
                "were checked in at the desk the same day.",
                "Every rate has a Wilson 95% interval.",
                "'knowers' are the attempts labelled watched, companion or told (people who knew something of the "
                "stay); 'recall' is the share of a kind's scored answers (right, wrong, don't know) that were right, "
                "over its decided sessions.",
            ],
            "metrics": M, "notes": [], "author_tool": "claude",
            "source": {"state": str(state), "read": "sqlite backup from a mode=ro connection into a temporary folder"}}
    # open question (shadow): verdicts of code over Apertus's reading, never the words
    g_open = [r["open"] for r in by_kind["genuine"] if r["open"]]
    i_open = [r["open"] for r in imp if r["open"]]
    g_read = [o for o in g_open if o["verdict"] in READ]
    i_read = [o for o in i_open if o["verdict"] in READ]
    cred = rate(sum(o["verdict"] in CREDITED for o in g_read), len(g_read))
    O = {"credited": cred, "shadow": {"accuracy": cred},
         "impostors_credited": rate(sum(o["verdict"] in CREDITED for o in i_read), len(i_read)),
         "genuine_verdicts": dict(collections.Counter(o["verdict"] for o in g_open)),
         "impostor_verdicts": dict(collections.Counter(o["verdict"] for o in i_open)),
         "genuine_via": dict(collections.Counter(o["via"] for o in g_open)),
         "impostor_via": dict(collections.Counter(o["via"] for o in i_open)),
         "unlabelled_open_answers": sum(1 for r in unl if r["open"])}
    opn = {"section": "open_answers", "generated_at": desk["generated_at"], "mode": "people (shadow)",
           "model": desk["model"], "n": len(g_read) + len(i_read),
           "assumptions": [
               "One open question after the last scored answer (HEMY_OPEN_ANSWERS=shadow); it changes nothing the "
               "guest gets. Apertus reads the words against the kind's whole list; code compares the reading with "
               "the stay's record.",
               "'credited' counts the verdicts credited and credited_nothing among answers that were read; skipped, "
               "not_read and no_stay answers are listed but not in n.",
               "Labels as in the desk section.",
           ], "metrics": O, "notes": [], "author_tool": "claude"}
    return desk, opn, raw


def _build() -> str:
    try:
        t = (REPO / "state" / "release" / "RELEASED_AT").read_text(encoding="utf-8").strip()
        return f"the build released {t} (state/release/src)"
    except OSError:
        return "the build the server ran (no release stamp found)"


def write(desk: dict, opn: dict, raw: list[dict], out: Path | None) -> list[Path]:
    if out is None:
        res, data = REPO / "pitch" / "data" / "results", SRC / "data" / "eval" / "desk"
    else:
        res = data = out
    res.mkdir(parents=True, exist_ok=True)
    data.mkdir(parents=True, exist_ok=True)
    paths = [res / "desk.json", res / "open_answers.json", data / "sessions.jsonl"]
    paths[0].write_text(json.dumps(desk, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    paths[1].write_text(json.dumps(opn, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    with paths[2].open("w", encoding="utf-8") as fh:
        for r in raw:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    return paths


def self_check() -> int:
    """A synthetic state (written here, no person): labels, a tally line, spoken audit rows, open answers."""
    import random
    tmp = Path(tempfile.mkdtemp(prefix="desk-selfcheck-"))
    try:
        st = tmp / "state"
        st.mkdir()
        con = sqlite3.connect(str(st / "hemy.sqlite"))
        con.executescript("CREATE TABLE sessions (sid TEXT PRIMARY KEY, room TEXT, stay_id TEXT, known INTEGER, "
                          "lang TEXT, hotel_night TEXT, started TEXT, ended TEXT, outcome TEXT, score REAL, "
                          "n_questions INTEGER, caps TEXT, trace TEXT, seq INTEGER, status TEXT, state TEXT);"
                          "CREATE TABLE attempts (sid TEXT PRIMARY KEY, kind TEXT, participant TEXT, ts TEXT);"
                          "CREATE TABLE audit (id INTEGER PRIMARY KEY, ts TEXT, kind TEXT, sid TEXT, room TEXT, data TEXT);")
        rng = random.Random(5)
        plan = [("genuine", "FULL"), ("genuine", "LIMITED"), ("genuine", "HUMAN"), ("stranger", "HUMAN"),
                ("stranger", "LIMITED"), ("told", "HUMAN"), (None, "HUMAN"), (None, "CANCELLED"), ("genuine", "FULL")]
        for i, (kind, out) in enumerate(plan):
            sid = f"s{i}"
            ts = f"2026-12-05T{9 + i // 4:02d}:{(i * 7) % 60:02d}:00+01:00"
            con.execute("INSERT INTO sessions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (sid, str(500 + i), f"st{i}", 1, "en", "2026-12-04", ts, ts, out, 0.0, 6, "[]", "[]", 1,
                         "done" if out != "CANCELLED" else "cancelled", "{}"))
            if kind and i != 8:
                con.execute("INSERT INTO attempts VALUES (?,?,?,?)", (sid, kind, f"P{i:02d}", ts))
        # two unlabelled attempts on room 600 a minute apart (companion first, then the genuine guest), written in
        # the tally in the reverse order; one labelled session at 07:00 (outside the window, e.g. a moved clock)
        for sid, ts, out in (("r1", "2026-12-05T10:30:10+01:00", "HUMAN"), ("r2", "2026-12-05T10:31:30+01:00", "FULL"),
                             ("x0", "2026-12-05T07:00:00+01:00", "FULL")):
            con.execute("INSERT INTO sessions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (sid, "600" if sid != "x0" else "700", "st" + sid, 1, "en", "2026-12-04", ts, ts, out, 0.0, 4,
                         "[]", "[]", 1, "done", "{}"))
        con.execute("INSERT INTO attempts VALUES (?,?,?,?)", ("x0", "genuine", "P99", "2026-12-05T07:01:00+01:00"))
        # session 8 is labelled through the tally; session 0 has two spoken answers, one heard then spoken again
        for sid, n, o in (("s0", 1, "heard"), ("s0", 2, "heard"), ("s0", 2, "none"), ("s3", 1, "heard")):
            con.execute("INSERT INTO audit (ts, kind, sid, room, data) VALUES (?,?,?,?,?)",
                        ("2026-12-05T09:00:00+01:00", "voice_answer", sid, "500", json.dumps({"n": n, "outcome": o})))
        con.commit()
        con.close()
        oc = sqlite3.connect(str(st / "open_answers.sqlite"))
        oc.execute("CREATE TABLE open_answers (sid TEXT PRIMARY KEY, oid TEXT, night TEXT, created TEXT, kind TEXT, "
                   "lang TEXT, via TEXT, words TEXT, named TEXT, categories TEXT, \"nothing\" INTEGER, \"none\" INTEGER, "
                   "record TEXT, verdict TEXT, path TEXT, ms INTEGER, primed INTEGER)")
        for sid, v in (("s0", "credited"), ("s1", "wrong"), ("s2", "skipped"), ("s3", "credited"), ("s4", "none")):
            oc.execute("INSERT INTO open_answers (sid, kind, via, words, verdict) VALUES (?,?,?,?,?)",
                       (sid, "bar", "voice", "SECRET WORDS MUST NOT APPEAR", v))
        oc.commit()
        oc.close()
        tally = tmp / "tally.csv"
        tally.write_text("# time,room,kind\n11:56,508,genuine\n10:00,999,stranger\nbad line\n"
                         "10:31,600,genuine\n10:30,600,companion\n", encoding="utf-8")
        desk, opn, raw = count(st, datetime.fromisoformat("2026-12-05T08:00:00+01:00"),
                               datetime.fromisoformat("2026-12-05T12:00:00+01:00"), tally)
        out = tmp / "out"
        paths = write(desk, opn, raw, out)
        text = "".join(p.read_text(encoding="utf-8") for p in paths)
        M, O = desk["metrics"], opn["metrics"]
        checks = {
            "genuine n 5 (3 labels + 2 tally)": M["genuine"]["n"] == 5,
            "genuine any key 4": M["genuine"]["any_key"]["k"] == 4,
            "genuine full 3": M["genuine"]["full"]["k"] == 3,
            "deck path equals report path": M["kinds"]["genuine"] is M["genuine"],
            "impostors n 4, any key 1": M["impostors"]["n"] == 4 and M["impostors"]["any_key"]["k"] == 1,
            "tally in reverse file order: companion joins the earlier session (HUMAN)":
                M["companion"]["n"] == 1 and M["companion"]["human"]["k"] == 1,
            "room with two tally lines flagged": [c["room"] for c in M["tally"]["check_by_hand"]] == ["600"],
            "labelled session outside the window reported": M["window"]["labelled_outside_window"] == 1
                and M["window"]["labelled_outside_window_started"] == ["2026-12-05T07:00:00+01:00"],
            "unlabelled 2 sessions, 1 decided": M["window"]["unlabelled_in_window"] == 2 and M["unlabelled"]["n"] == 1,
            "cancelled listed, not in n": M["unlabelled"]["not_decided"] == {"CANCELLED": 1},
            "tally: 3 joined, 1 unjoined, 1 unreadable": (M["tally"]["joined"], len(M["tally"]["unjoined"]),
                                                         len(M["tally"]["unreadable"])) == (3, 1, 1),
            "knowers: told + companion, n 2": M["knowers"]["n"] == 2,
            "spoken: 3 heard, 1 spoken again": M["spoken"]["heard"] == 3
                                                and M["spoken"]["questions_heard_then_spoken_again"] == 1,
            "open: genuine 1 of 2 read credited (skipped not in n)": (O["credited"]["k"], O["credited"]["n"]) == (1, 2),
            "open: impostors 1 of 2 credited": (O["impostors_credited"]["k"], O["impostors_credited"]["n"]) == (1, 2),
            "no words in any output": "SECRET" not in text,
            "wilson 0 of 0 is empty": rate(0, 0)["lo"] is None,
            "wilson 3 of 4": abs(rate(3, 4)["lo"] - 0.30064) < 1e-4,
        }
        for name, ok in checks.items():
            print(("ok   " if ok else "FAIL ") + name)
        return 0 if all(checks.values()) else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--state", default=str(REPO / "state" / "prod"), help="state folder, read only")
    ap.add_argument("--since", default="2026-12-05T08:00:00+01:00")
    ap.add_argument("--until", default="2026-12-05T12:00:00+01:00")
    ap.add_argument("--tally", default="", help="optional CSV 'HH:MM,room,kind' for sessions the host did not label")
    ap.add_argument("--out", default="", help="write desk.json, open_answers.json and sessions.jsonl here instead")
    ap.add_argument("--self-check", action="store_true")
    a = ap.parse_args(argv)
    if a.self_check:
        return self_check()
    desk, opn, raw = count(Path(a.state), datetime.fromisoformat(a.since), datetime.fromisoformat(a.until),
                           Path(a.tally) if a.tally else None)
    paths = write(desk, opn, raw, Path(a.out) if a.out else None)
    M = desk["metrics"]
    g = M.get("genuine")
    print(json.dumps({"window": M["window"], "genuine": {k: g[k] for k in ("n", "any_key", "full", "human")} if g else None,
                      "impostors": {k: M["impostors"][k] for k in ("n", "any_key", "full")},
                      "spoken_heard": M["spoken"]["heard"], "open_credited": opn["metrics"]["credited"],
                      "open_impostors_credited": opn["metrics"]["impostors_credited"],
                      "tally": M.get("tally")}, indent=1))
    for p in paths:
        print("wrote", p)
    w = M["window"]
    if w["labelled_outside_window"]:
        print(f"WARNING: {w['labelled_outside_window']} labelled session(s) started outside the window on the hotel "
              f"clock (started {', '.join(w['labelled_outside_window_started'][:12])}). The demo clock was probably "
              f"moved. Run again with --since/--until on the hotel clock.", file=sys.stderr)
    if w["clock_changes"]:
        print(f"NOTE: the hotel clock was changed {len(w['clock_changes'])} time(s) in this state "
              f"(window.clock_changes); the window is on the hotel clock.", file=sys.stderr)
    t = M.get("tally") or {}
    if t.get("check_by_hand"):
        print("WARNING: rooms with two or more tally lines, check their labels by hand: "
              + ", ".join(f"{c['room']} ({len(c['lines'])} lines)" for c in t["check_by_hand"]), file=sys.stderr)
    if t.get("unjoined") or t.get("unreadable"):
        print(f"WARNING: tally lines not used: {len(t.get('unjoined', []))} joined no session, "
              f"{len(t.get('unreadable', []))} unreadable (see tally in desk.json)", file=sys.stderr)
    print("Rates count only sessions that ended FULL, LIMITED or HUMAN; given-up attempts are under not_decided.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
