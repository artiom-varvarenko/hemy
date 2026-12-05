#!/usr/bin/env python3
"""Fill the values that the technical report still shows as "pending".

The report binds two sections that no evaluation script writes:

  desk         the desk test with event participants: counted from the server's own state database
               (the lost-key sessions and the labels that the desk gave them), never typed in
  submission   facts that exist only at submission time (team, video, commit, ...): typed in once, here

Both are written as section files into pitch/data/results/, where src/tools/report/bind_results.py and
src/tools/eval/merge_results.py pick them up. Without --write nothing is written and the JSON is only printed.

Run from the repository root (hemy/):

  .venv/bin/python docs/report/fill_pending.py desk                       # print the counts, write nothing
  .venv/bin/python docs/report/fill_pending.py desk --write               # write pitch/data/results/desk.json
  .venv/bin/python docs/report/fill_pending.py submission --show          # what is set and what is missing
  .venv/bin/python docs/report/fill_pending.py submission --write \\
      --team "A. Example, B. Example" --video https://example.org/v/1 --commit auto \\
      --wifi-off "done on 5 Dec at 10:20: three lost-key sessions, every screen loaded" \\
      --organisers "accepted (written answer, 5 Dec, 09:40)" --other-ai "none" --tests auto
  src/tools/report/build_pdf.sh --png /tmp/report-pages                   # then rebuild; must stay at 6 pages

desk: what is counted
  - A lost-key session counts when the desk labelled it (genuine, stranger, watched, companion, told) and it
    ended with a decision (FULL, LIMITED or HUMAN). Cancelled, abandoned and still open sessions are left out
    and reported under "left_out". Sessions without a label are never counted.
  - "any_key" is FULL or LIMITED. Every count has a Wilson 95% interval (z = 1.959964, as merge_results.py).
    The intervals treat attempts as independent; one participant can make several attempts.
  - "knowers" pools watched, companion and told: people who know something about the stay.
  - "recall" is over the answers of genuine attempts on real stays: right / asked, where "I don't know"
    counts as not right. This is the measured counterpart of the recall prior p_guest. Answers of one
    session are not independent, so its interval is too narrow.
  - The database is opened read-only. No answer text exists in it; participant codes are counted, not copied.

submission --tests auto
  Runs "python -m pytest tests -q" in src/ with LLM_BASE_URL set to a closed port, so that the tests which need a
  model server are skipped and the guests' server gets no load, and stores the line pytest prints with the date
  and time. A failing test is stored as it is printed. Takes about half a minute. Use the project's interpreter
  (.venv/bin/python), which has pytest.

The state database of the event server is state/prod/hemy.sqlite (docs/RUNBOOK.md); --db names another one.
With no attempt to count, "desk --write" writes nothing (exit code 3), so the report keeps "pending".
--out DIR writes somewhere else, for a trial that must not touch pitch/data/results.
Standard library only. No model call, no server. author_tool: claude
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sqlite3
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # hemy/
RESULTS = ROOT / "pitch" / "data" / "results"
DEFAULT_DB = ROOT / "state" / "prod" / "hemy.sqlite"
RELEASE = ROOT / "state" / "release"
KINDS = ("genuine", "stranger", "watched", "companion", "told")     # src/hemy/api.py ATTEMPT_KINDS
KNOWERS = ("watched", "companion", "told")
DECIDED = ("FULL", "LIMITED", "HUMAN")
NO_ATTEMPTS = "no attempts"
SUBMISSION_FIELDS = {       # argument -> (key in submission.json, what it is)
    "team": ("team_members", "names of the team members"),
    "video": ("demo_video_url", "address of the demo video"),
    "commit": ("commit", "commit of the submitted repository ('auto' reads git)"),
    "wifi_off": ("wifi_off_run", "result of a run with the network switched off, with date and time"),
    "organisers": ("organisers_on_community_build", "the organisers' ruling on the community 4-bit build, with date"),
    "other_ai": ("other_ai_tools", "AI tools of other team members and behind the video and the deck, or 'none'"),
    "tests": ("tests", "the line the unit tests print, with date and time ('auto' runs them without a model server)"),
}


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    hw = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, c - hw), min(1.0, c + hw)


def rate(k: int, n: int):
    """A Wilson object, or the text 'no attempts' when there is nothing to count (the binder prints text as it is)."""
    if n <= 0:
        return NO_ATTEMPTS
    lo, hi = wilson(k, n)
    return {"k": k, "n": n, "rate": round(k / n, 6), "lo": round(lo, 6), "hi": round(hi, 6)}


def outcome_block(rows: list[dict]) -> dict:
    n = len(rows)
    full = sum(r["outcome"] == "FULL" for r in rows)
    limited = sum(r["outcome"] == "LIMITED" for r in rows)
    human = sum(r["outcome"] == "HUMAN" for r in rows)
    capped = sum(1 for r in rows if set(r["caps"]) & {"room_session_limit", "global_lock"})
    return {"any_key": rate(full + limited, n), "full": rate(full, n), "limited": rate(limited, n),
            "human": rate(human, n), "attempts": n, "refused_by_a_cap": capped}


def read_rows(db: Path) -> tuple[list[dict], str | None]:
    """The sessions with their desk labels, and a hash of the database content as this read saw it.
    (The file alone is not enough for a hash: a running server keeps recent writes in the -wal file.)"""
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=5)
    con.row_factory = sqlite3.Row
    try:
        con.execute("BEGIN")
        try:
            digest = hashlib.sha256(con.serialize()).hexdigest()
        except (AttributeError, sqlite3.Error):
            digest = None
        cur = con.execute(
            "SELECT s.sid, s.room, s.known, s.hotel_night, s.started, s.ended, s.outcome, s.status, s.seq, "
            "s.n_questions, s.caps, s.trace, a.kind, a.participant "
            "FROM sessions s LEFT JOIN attempts a ON a.sid = s.sid ORDER BY s.started")
        rows = []
        for r in cur:
            d = dict(r)
            for col in ("caps", "trace"):
                try:
                    d[col] = json.loads(d[col]) if d[col] else []
                except (TypeError, json.JSONDecodeError):
                    d[col] = []
            rows.append(d)
        return rows, digest
    finally:
        con.close()


def build_text(rows: list[dict]) -> tuple[str, dict]:
    """Which snapshot served the counted attempts, from state/release (the server runs from a snapshot)."""
    info: dict = {"released_at": None, "previous_released_at": None, "staff_login_in_snapshot": None,
                  "attempts_before_this_release": None}

    def stamp(folder: Path):
        f = folder / "RELEASED_AT"
        return f.read_text(encoding="utf-8").strip() if f.exists() else None

    info["released_at"] = stamp(RELEASE)
    info["previous_released_at"] = stamp(ROOT / "state" / "release.prev")
    api = RELEASE / "src" / "hemy" / "api.py"
    if api.exists():
        info["staff_login_in_snapshot"] = "HEMY_STAFF_TOKEN" in api.read_text(encoding="utf-8", errors="replace")
    if not info["released_at"]:
        return "a build that was not recorded (no state/release/RELEASED_AT)", info
    hard = {True: "with the hardening pass", False: "before the hardening pass", None: "hardening state not known"}
    text = f"the snapshot released on {info['released_at']} ({hard[info['staff_login_in_snapshot']]})"
    try:
        rel = datetime.strptime(info["released_at"][:19], "%Y-%m-%d %H:%M:%S")
        before = 0
        for r in rows:
            started = datetime.fromisoformat(r["started"]).replace(tzinfo=None) if r.get("started") else None
            if started and started < rel:
                before += 1
        info["attempts_before_this_release"] = before
        if before:
            text += f"; {before} of the {len(rows)} attempts started before that release, on an earlier snapshot"
    except (ValueError, TypeError):
        pass
    return text, info


def desk_section(db: Path, build: str | None) -> dict:
    rows, digest = read_rows(db)
    labelled = [r for r in rows if r.get("kind") in KINDS]
    counted = [r for r in labelled if r.get("outcome") in DECIDED and r.get("status") == "done"]
    by_kind = {k: [r for r in counted if r["kind"] == k] for k in KINDS}
    kinds = {k: outcome_block(v) for k, v in by_kind.items()}
    knowers = outcome_block([r for r in counted if r["kind"] in KNOWERS])

    # recall of genuine attempts on real stays: right / asked ("I don't know" is not right)
    fam: dict[str, dict] = {}
    right = asked = dk = 0
    for r in by_kind["genuine"]:
        if not r.get("known"):
            continue
        for x in r["trace"]:
            res = x.get("result")
            if res not in ("right", "wrong", "dont_know"):
                continue
            d = fam.setdefault(str(x.get("family")), {"asked": 0, "right": 0, "wrong": 0, "dont_know": 0})
            d["asked"] += 1
            d[res] += 1
            asked += 1
            right += res == "right"
            dk += res == "dont_know"
    genuine = dict(kinds["genuine"])
    genuine["recall"] = rate(right, asked)
    genuine["answers"] = {"asked": asked, "right": right, "wrong": asked - right - dk, "dont_know": dk}
    genuine["by_family"] = {f: fam[f] for f in sorted(fam)}

    participants = sorted({str(r["participant"]) for r in counted if r.get("participant")})
    auto_build, build_info = build_text(counted)
    times = sorted(r["started"] for r in counted if r.get("started"))
    metrics = {"participants": len(participants), "kinds": dict(kinds, genuine=genuine), "knowers": knowers}
    for k in KINDS:                         # the report's paths: desk.metrics.<kind>.any_key
        metrics[k] = genuine if k == "genuine" else kinds[k]
    return {
        "section": "desk",
        "generated_at": now_iso(),
        "mode": "live",
        "model": "apertus (Apertus v1.5 8B Q4_K_M, local llama.cpp), as served to the desk test",
        "author_tool": "people at the desk; counted by docs/report/fill_pending.py",
        "n": len(counted),
        "build": build or auto_build,
        "assumptions": [
            "Counted: lost-key sessions that the desk labelled and that ended with FULL, LIMITED or HUMAN.",
            "The label (genuine, stranger, watched, companion, told) is what the person at the desk tapped.",
            "Wilson 95% intervals treat attempts as independent; a participant can make several attempts.",
            "Recall is right answers over questions asked in genuine attempts; 'I don't know' counts as not right; "
            "answers of one session are not independent.",
            "Participants are event visitors who chose to take part: not a sample of hotel guests, and not a blind test.",
        ],
        "metrics": metrics,
        "left_out": {
            "sessions_in_the_database": len(rows),
            "without_a_label": len(rows) - len(labelled),
            "labelled_but_cancelled_abandoned_or_open": len(labelled) - len(counted),
        },
        "run": {"database": str(db), "database_content_sha256": digest, "first_attempt": times[0] if times else None,
                "last_attempt": times[-1] if times else None, "build": build_info},
        "notes": "Counted from the server's state database; no number was typed in. "
                 "Readers: the report reads desk.metrics.<kind>.any_key, the deck desk.metrics.kinds.<kind>.",
    }


def git_commit() -> str | None:
    try:
        out = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True,
                             text=True, timeout=10)
        return out.stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def run_tests() -> str | None:
    """The unit tests as the report describes them (in src/, no model server): the line pytest prints, with the time."""
    env = dict(os.environ, LLM_BASE_URL="http://127.0.0.1:9/v1", PYTHONDONTWRITEBYTECODE="1")
    print("running the unit tests in src/ (no model server) ...", file=sys.stderr)
    try:
        out = subprocess.run([sys.executable, "-m", "pytest", "tests", "-q", "-p", "no:cacheprovider"],
                             cwd=str(ROOT / "src"), env=env, capture_output=True, text=True, timeout=1800)
    except (OSError, subprocess.SubprocessError) as e:
        print(f"tests: could not run pytest ({e}); nothing stored", file=sys.stderr)
        return None
    lines = [ln.strip().strip("=").strip() for ln in out.stdout.splitlines() if ln.strip()]
    summary = next((ln for ln in reversed(lines) if re.search(r"\b\d+ (passed|failed|errors?|skipped)\b", ln)), None)
    if not summary:
        print("tests: pytest printed no result line (is pytest installed for this interpreter?); nothing stored\n"
              + (out.stderr or out.stdout)[-400:], file=sys.stderr)
        return None
    if out.returncode != 0:
        print(f"tests: pytest ended with exit code {out.returncode}; the line is stored as printed", file=sys.stderr)
    now = datetime.now().astimezone()
    return f'"{summary}" ({now.day} {now.strftime("%b")}, {now.strftime("%H:%M")})'


def submission_section(args, old: dict) -> dict:
    d = {
        "section": "submission",
        "generated_at": now_iso(),
        "mode": "typed in by the team",
        "model": "does not apply",
        "author_tool": "typed in with docs/report/fill_pending.py",
        "n": 0,
        "assumptions": ["Facts that exist only at submission time. Each value is text that the report prints as it is."],
        "metrics": {},
        "notes": "No measurement. Keys: " + ", ".join(k for k, _ in SUBMISSION_FIELDS.values()) + ".",
    }
    for arg, (key, _) in SUBMISSION_FIELDS.items():
        value = getattr(args, arg)
        if arg == "commit" and value == "auto":
            value = git_commit()
            if value:
                value = f"`{value}`"
        if arg == "tests" and value == "auto":
            value = run_tests()
        if value is None and isinstance(old.get(key), str):
            value = old[key]                # keep what an earlier run set
        if value:
            d[key] = value.strip()
    return d


def write_or_print(name: str, data: dict, write: bool, out_dir: Path) -> None:
    text = json.dumps(data, ensure_ascii=False, indent=1) + "\n"
    if not write:
        print(text, end="")
        print(f"(nothing written; add --write to save {out_dir / (name + '.json')})", file=sys.stderr)
        return
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"{name}.json"
    tmp = target.with_suffix(".json.tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(target)
    print(f"wrote {target}", file=sys.stderr)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("desk", help="count the desk test from the state database")
    d.add_argument("--db", type=Path, default=DEFAULT_DB, help=f"state database (default {DEFAULT_DB})")
    d.add_argument("--build", help="text for 'the desk test ran on ...' in place of the one read from state/release")
    d.add_argument("--write", action="store_true", help="write pitch/data/results/desk.json")
    d.add_argument("--allow-empty", action="store_true", help="write even when there is no attempt to count")
    d.add_argument("--out", type=Path, default=RESULTS, help="folder to write into (default pitch/data/results)")
    s = sub.add_parser("submission", help="set the facts that exist only at submission time")
    for arg, (key, what) in SUBMISSION_FIELDS.items():
        s.add_argument("--" + arg.replace("_", "-"), dest=arg, help=f"{what} -> submission.{key}")
    s.add_argument("--show", action="store_true", help="show what is set and what is missing; write nothing")
    s.add_argument("--write", action="store_true", help="write pitch/data/results/submission.json")
    s.add_argument("--out", type=Path, default=RESULTS, help="folder to read and write (default pitch/data/results)")
    args = ap.parse_args()

    if args.cmd == "desk":
        if not args.db.exists():
            print(f"no database at {args.db}", file=sys.stderr)
            return 2
        data = desk_section(args.db, args.build)
        if args.write and data["n"] == 0 and not args.allow_empty:
            print("desk: no labelled attempt with a decision in this database; nothing written, so the report keeps "
                  "'pending' (--allow-empty writes the zeros)", file=sys.stderr)
            return 3
        write_or_print("desk", data, args.write, args.out)
        m = data["metrics"]
        print(f"desk: {data['n']} counted attempts by {m['participants']} participants; " +
              "; ".join(f"{k} {m[k]['attempts']}" for k in KINDS) +
              f"; left out {data['left_out']}", file=sys.stderr)
        if data["n"] == 0:
            print("desk: nothing to count yet, so the report would print 'no attempts'", file=sys.stderr)
        return 0

    old: dict = {}
    target = args.out / "submission.json"
    if target.exists():
        try:
            old = json.loads(target.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            old = {}
    data = submission_section(args, old)
    missing = [key for key, _ in SUBMISSION_FIELDS.values() if key not in data]
    if args.show:
        for arg, (key, what) in SUBMISSION_FIELDS.items():
            print(f"{'set    ' if key in data else 'MISSING'}  submission.{key:32s} --{arg.replace('_', '-'):11s} {what}"
                  + (f"\n         = {data[key]}" if key in data else ""))
        return 0
    write_or_print("submission", data, args.write, args.out)
    if missing:
        print("still pending in the report: " + ", ".join("submission." + k for k in missing), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
