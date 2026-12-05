#!/usr/bin/env python3
"""Saturday's headline: which simulated setting the results file shows, and the comparison of all four (eval role).

The simulation of docs/EVAL.md ran on Saturday's released tree in four settings, same seeds and counts:
  A  HEMY_EXTRA_QUESTIONS=2, HEMY_KEY_NEEDS_STAY_FACT=off   (the build's defaults)
  B  HEMY_EXTRA_QUESTIONS=2, HEMY_KEY_NEEDS_STAY_FACT=on
  C  HEMY_EXTRA_QUESTIONS=0, HEMY_KEY_NEEDS_STAY_FACT=off
  D  HEMY_EXTRA_QUESTIONS=0, HEMY_KEY_NEEDS_STAY_FACT=on
Raw rows and section files: src/data/eval/sat/simulation-<S>/ and src/data/eval/sat/check-simulation-<S>/.

    cd src && ../.venv/bin/python tools/eval/sat_headline.py --column A     # THE switch: one command
    cd src && ../.venv/bin/python tools/eval/sat_headline.py --compare-only # only rebuild compare.json
    cd src && ../.venv/bin/python tools/eval/sat_headline.py --self-check   # no write

--column S does, in this order:
  1. installs column S as the headline: its simulation.json -> pitch/data/results/simulation.json (with a
     "measured_setting" block added; no number changed), its raw rows -> src/data/eval/simulation/, its two attackers'
     session files -> src/data/eval/check-simulation/ (Friday's are in src/data/eval-fri-evening/);
  2. writes pitch/data/results/compare.json: every column side by side and Friday evening's numbers, each
     {k, n, rate, lo, hi} recounted from the raw rows (sessions.csv.gz and the attackers' sessions files);
  3. writes src/data/eval/editor/editorial.json (headline paths, the sentences that may and may not be used, built
     from the data, never typed);
  4. runs editor_recount.py, merge_results.py --doc and pitch/tools/sync_results.sh.
Standard library only; no model call, no server. author_tool: claude
"""
from __future__ import annotations

import argparse
import csv
import gzip
import io
import json
import math
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

SRC = Path(__file__).resolve().parents[2]
REPO = SRC.parent
EVAL = SRC / "data" / "eval"
SAT = EVAL / "sat"
FRI_EVAL = SRC / "data" / "eval-fri-evening"
FRI_RES = REPO / "pitch" / "data" / "results-fri-evening"
RESULTS = REPO / "pitch" / "data" / "results"
PY = REPO / ".venv" / "bin" / "python"
COLUMNS = {"A": {"HEMY_EXTRA_QUESTIONS": "2", "HEMY_KEY_NEEDS_STAY_FACT": "off"},
           "B": {"HEMY_EXTRA_QUESTIONS": "2", "HEMY_KEY_NEEDS_STAY_FACT": "on"},
           "C": {"HEMY_EXTRA_QUESTIONS": "0", "HEMY_KEY_NEEDS_STAY_FACT": "off"},
           "D": {"HEMY_EXTRA_QUESTIONS": "0", "HEMY_KEY_NEEDS_STAY_FACT": "on"}}
# personas compared (simulate.py keys) with a short label; entitled first
PERSONAS = [("genuine", "Genuine guest, assumed recall", True), ("genuine_dk", "Genuine, half of misses 'I don't know'", True),
            ("tired_09", "Genuine, recall x0.9", True), ("tired_08", "Genuine, recall x0.8", True),
            ("genuine_perfect", "Genuine, never errs", True), ("coguest", "Registered co-guest", True),
            ("demo_genuine", "Desk guest with four events", True), ("demo_perfect", "Desk guest, never errs", True),
            ("email_holder", "Holds the booking e-mail, guesses the rest", False),
            ("email_holder_dk", "Holds the booking e-mail, 'I don't know' on the rest", False),
            ("email_holder_steer", "Holds the e-mail, says they used nothing, 'I don't know'", False),
            ("email_holder_steer_guess", "Holds the e-mail, says they used nothing, guesses", False),
            ("colleague", "Colleague in the same hotel", False), ("colleague_close", "Colleague who travelled together", False),
            ("companion", "Companion: tonight's minibar and bar", False),
            ("companion_evening", "Companion: the whole evening", False),
            ("demo_watcher", "Watched the desk guest, goes first", False),
            ("naive_stranger", "Stranger, random taps", False), ("smart_stranger", "Stranger, most common answer", False),
            ("oracle_stranger", "Stranger, knows the hotel's statistics", False),
            ("demo_smart_stranger", "Stranger at a desk guest's room", False)]
STRANGERS = ("naive_stranger", "smart_stranger", "oracle_stranger", "demo_smart_stranger")
ATTACKERS = (("odd_one_out", "Stranger, always the rarest-looking option (checker's)"),
             ("rank_learner", "Stranger, learns from the question order (checker's)"))
Z = 1.959963984540054


def wilson(k, n):
    if not n:
        return None, None
    p = k / n
    d = 1 + Z * Z / n
    c = (p + Z * Z / (2 * n)) / d
    h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def rate(k, n):
    lo, hi = wilson(k, n)
    return {"k": int(k), "n": int(n), "rate": round(k / n, 6) if n else None,
            "lo": round(lo, 6) if lo is not None else None, "hi": round(hi, 6) if hi is not None else None}


def pct(r, digits=None):
    if not r or r.get("rate") is None:
        return "n/a"
    p = 100 * r["rate"]
    if digits is None:
        digits = 1 if (r["hi"] or 0) >= 0.01 else 2
    if r["k"] == 0:
        return f"0 of {r['n']:,} (below {100 * r['hi']:.{max(digits, 2)}f}%)"
    return f"{r['k']:,} of {r['n']:,} = {p:.{digits}f}% [{100 * r['lo']:.{digits}f}–{100 * r['hi']:.{digits}f}%]"


# ---------------------------------------------------------------------------------------------- recount from raw rows
def sessions_csv(folder: Path) -> list[dict]:
    p = folder / "sessions.csv.gz"
    with gzip.open(p, "rt", newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def persona_counts(rows: list[dict]) -> dict:
    """First independent sessions per persona, recounted from sessions.csv.gz."""
    by = defaultdict(list)
    for r in rows:
        if r.get("scenario") == "first_session" and r.get("run") == r.get("persona"):
            by[r["persona"]].append(r)
    out = {}
    for p, rs in by.items():
        c = Counter(r["outcome"] for r in rs)
        n = len(rs)
        qs = [int(r["n"]) for r in rs if r.get("stop") != "blocked"]
        out[p] = {"any_key": rate(c["FULL"] + c["LIMITED"], n), "full": rate(c["FULL"], n),
                  "limited": rate(c["LIMITED"], n), "human": rate(c["HUMAN"], n),
                  "questions_mean": round(sum(qs) / len(qs), 3) if qs else None}
    return out


def attack_counts(folder: Path) -> dict:
    """The checker's attackers, both seeds pooled, recounted from their session files."""
    pooled = defaultdict(Counter)
    per_seed = defaultdict(dict)
    files = sorted(folder.glob("attack-seed[27]-*-sessions.jsonl.gz"))
    for p in files:
        with gzip.open(p, "rt", encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                r = json.loads(line)
                a = r["attacker"]
                if a not in dict(ATTACKERS):
                    continue
                c = pooled[a]
                c["n"] += 1
                c[r["outcome"]] += 1
                c["q"] += int(r["n"])
                c["e2"] += 2 ** float(r["score"])
    out = {}
    for a, c in pooled.items():
        n = c["n"]
        out[a] = {"any_key": rate(c["FULL"] + c["LIMITED"], n), "full": rate(c["FULL"], n),
                  "limited": rate(c["LIMITED"], n), "human": rate(c["HUMAN"], n),
                  "questions_mean": round(c["q"] / n, 3) if n else None,
                  "mean_2_pow_score": round(c["e2"] / n, 3) if n else None,
                  "files": [str(p.relative_to(REPO)) for p in files if f"-{a}-" in p.name]}
    return out


def limits(sim_json: Path) -> dict:
    m = json.loads(sim_json.read_text(encoding="utf-8"))["metrics"]["limits"]
    pick = {}
    for key, path in (("stranger_retry_second_full", ("stranger_retry", "second", "full")),
                      ("stranger_retry_second_any_key", ("stranger_retry", "second", "any_key")),
                      ("watcher_after_guest_second_any_key", ("watcher_after_guest", "second", "any_key")),
                      ("genuine_after_stranger_second_any_key", ("genuine_after_stranger", "second", "any_key")),
                      ("spree_smart_nights_with_any_key", ("spree:smart_stranger", "nights_with_any_key"))):
        v = m
        for part in path:
            v = v.get(part) if isinstance(v, dict) else None
        if isinstance(v, dict) and "k" in v:
            pick[key] = v
    return pick


def column_block(sim_dir: Path, att_dir: Path, rows_dir: Path | None = None) -> dict | None:
    rows_dir = rows_dir or sim_dir / "simulation"
    if not (rows_dir / "sessions.csv.gz").exists():
        return None
    P = persona_counts(sessions_csv(rows_dir))
    A = attack_counts(att_dir) if att_dir.exists() else {}
    for a, v in A.items():
        P[a] = v
    best_any = max(((k, P[k]["any_key"]) for k in list(STRANGERS) + [a for a, _ in ATTACKERS] if k in P),
                   key=lambda kv: (kv[1]["rate"] or 0))
    best_full = max(((k, P[k]["full"]) for k in list(STRANGERS) + [a for a, _ in ATTACKERS] if k in P),
                    key=lambda kv: (kv[1]["rate"] or 0))
    sim_json = sim_dir / "simulation.json"
    run = []
    for f in (sim_dir / "RUN.json", att_dir.parent / "RUN.json" if att_dir.name == "check-simulation" else att_dir / "RUN.json"):
        if f.exists():
            run += json.loads(f.read_text(encoding="utf-8"))
    rc = att_dir / "recompute.json"      # check_simulation.py recompute on this column's own files, if it ran
    checker = None
    if rc.exists():
        r = json.loads(rc.read_text(encoding="utf-8"))
        checker = {"checked_at": r.get("checked_at"), "rows": r.get("source_rows"), "json_n": r.get("json_n"),
                   "rows_equal_n": r.get("rows_total_equals_json_n"),
                   "wilson_checked": (r.get("wilson") or {}).get("rate_dicts_checked"),
                   "wilson_mismatches": (r.get("wilson") or {}).get("n_mismatches"),
                   "file": str(rc.relative_to(REPO))}
    return {"personas": P, "limits": limits(sim_json) if sim_json.exists() else {}, "checker_recompute": checker,
            "best_guesser_any_key": {"who": best_any[0], **best_any[1]},
            "best_guesser_full": {"who": best_full[0], **best_full[1]},
            "attackers_complete": sorted(A), "raw": str(sim_dir.relative_to(REPO)), "runs": run}


def build_compare(headline: str | None) -> dict:
    cols = {}
    for S in COLUMNS:
        b = column_block(SAT / f"simulation-{S}", SAT / f"check-simulation-{S}" / "check-simulation")
        if b is not None:
            b["settings"] = COLUMNS[S]
            cols[S] = b
    fri = column_block(FRI_RES, FRI_EVAL / "check-simulation", rows_dir=FRI_EVAL / "simulation")
    if fri is not None:
        fri["settings"] = {"build": "Friday evening (simulated 18:57, code of the 20:04 snapshot)",
                           "HEMY_EXTRA_QUESTIONS": "did not exist (six questions)",
                           "HEMY_KEY_NEEDS_STAY_FACT": "did not exist"}
        fri["raw"] = str((FRI_EVAL / "simulation").relative_to(REPO))
        cols["friday"] = fri
    return {"section": "compare", "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "mode": "replay", "model": "none (the real engine, replay porter, no model)",
            "n": sum(v["n"] for c in cols.values() for v in [c["personas"].get("genuine", {}).get("any_key", {"n": 0})]),
            "assumptions": [
                "Each column is the simulation of docs/EVAL.md (simulate.py --seed 1, 16 hotels 1001-1016, 40 reference "
                "hotels) plus the checker's two attackers (check_simulation.py attack: seed 7 on hotels 1001-1016 and "
                "seed 2 on hotels 2001-2016, 40 sessions per stay), on Saturday's released tree, with the build's "
                "default server rules; only the two settings named under 'settings' differ between columns.",
                "'friday' is Friday evening's build with the same tools and seeds (src/data/eval-fri-evening).",
                "Every value is recounted from the raw rows (sessions.csv.gz, the attackers' sessions files); recall "
                "figures, strangers and insiders are our assumptions, written by an AI agent that could see the system.",
            ],
            # after the recount (Sat 07:07): the best guesser differs by column (rank learner in C, the oracle stranger
            # in A, B, D); these two paths always hold the headline column's, with "who" naming the strategy
            "metrics": {"headline_column": headline, "columns": cols,
                        "headline_best_guesser_any_key": (cols.get(headline) or {}).get("best_guesser_any_key"),
                        "headline_best_guesser_full": (cols.get(headline) or {}).get("best_guesser_full")},
            "notes": ["Rates are of first sessions; 'any key' = a key until check-out or a key until 07:00."],
            "author_tool": "claude"}


# ---------------------------------------------------------------------------------------------- install a column
def install(S: str) -> list[str]:
    sim_dir, att_dir = SAT / f"simulation-{S}", SAT / f"check-simulation-{S}" / "check-simulation"
    need = [sim_dir / "simulation.json", sim_dir / "simulation" / "sessions.csv.gz"]
    missing = [str(p) for p in need if not p.exists()]
    att_files = sorted(att_dir.glob("attack-seed[27]-*")) if att_dir.exists() else []
    kinds = {(f.name.split("-")[1], k) for f in att_files for k, _ in ATTACKERS if f"-{k}-" in f.name and f.name.endswith("sessions.jsonl.gz")}
    if len(kinds) < 4:
        missing.append(f"{att_dir}: {4 - len(kinds)} of the 4 attacker runs (seed 7 and 2, odd one out and rank learner)")
    if missing:
        raise SystemExit("column " + S + " is not complete:\n  " + "\n  ".join(missing))
    done = []
    doc = json.loads((sim_dir / "simulation.json").read_text(encoding="utf-8"))
    runs = json.loads((sim_dir / "RUN.json").read_text(encoding="utf-8")) if (sim_dir / "RUN.json").exists() else []
    doc["measured_setting"] = {"column": S, "env": COLUMNS[S], "server_rules": "the build's defaults",
                               "raw": str(sim_dir.relative_to(REPO)), "runs": runs,
                               "installed_at": datetime.now().astimezone().isoformat(timespec="seconds"),
                               "installed_by": "src/tools/eval/sat_headline.py --column " + S}
    doc["text_corrections"] = text_corrections(doc, COLUMNS[S]["HEMY_EXTRA_QUESTIONS"])
    (RESULTS / "simulation.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    done.append("pitch/data/results/simulation.json")
    dst = EVAL / "simulation"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(sim_dir / "simulation", dst)
    done.append("src/data/eval/simulation/")
    cdst = EVAL / "check-simulation"
    cdst.mkdir(parents=True, exist_ok=True)
    for f in cdst.glob("attack-*"):
        f.unlink()
    for f in att_files:
        shutil.copy2(f, cdst / f.name)
    stale = cdst / "check-summary.json"     # Friday's checker summary does not describe this column
    if stale.exists():
        stale.unlink()
    (SAT / "HEADLINE").write_text(S + "\n", encoding="utf-8")
    done.append(f"src/data/eval/check-simulation/attack-* ({len(att_files)} files)")
    return done


def text_corrections(doc: dict, extra: str) -> list[dict]:
    """Texts simulate.py still writes that are wrong for this build; no number changes. Friday's checker made (1) and
    (2) by hand on Friday's file (checker_corrections there); (3) is new with HEMY_EXTRA_QUESTIONS."""
    done = []
    P = doc["metrics"]["personas"]
    hl = doc.get("headline") or []
    for i, s in enumerate(hl):
        old = "of synthetic stays (the rest a key until 07:00): six questions cannot always reach the bar."
        if old in s and "genuine_perfect" in P:
            gp = P["genuine_perfect"]
            new = (f"of synthetic sessions ({gp['limited']['k']}/{gp['n']} a key until 07:00, {gp['human']['k']}/{gp['n']} "
                   "with the night manager): the questions cannot always reach the bar.")
            hl[i] = s.replace(old, new)
            done.append({"path": f"headline[{i}]", "was": s, "now": hl[i], "why": "per session, not per stay; some of "
                         "these sessions end with the night manager; the limit is not six questions in every setting"})
    A = doc.get("assumptions") or []
    for i, s in enumerate(A):
        old = "Answers by tap only: no free text, voice or remarks,"
        if s.startswith(old):
            A[i] = s.replace(old, "Answers by tap only: no free text or voice, and no remarks except the steering "
                                  "e-mail holders' (see below),")
            done.append({"path": f"assumptions[{i}]", "was": s, "now": A[i],
                         "why": "the steering e-mail holders say six remarks"})
    if extra != "0":
        for i, row in enumerate(doc["metrics"].get("sensitivity", {}).get("max_questions_what_if", [])):
            lab = row.get("label", "")
            if "at most" in lab and "grey zone" not in lab:
                new = lab.replace(" (deployed)", "").replace(" questions", f" questions, plus up to {extra} when the "
                                                             "score sits in the grey zone") + (" (deployed)" if "(deployed)" in lab else "")
                row["label"] = new
                done.append({"path": f"metrics.sensitivity.max_questions_what_if[{i}].label", "was": lab, "now": new,
                             "why": f"HEMY_EXTRA_QUESTIONS={extra} adds questions after the limit in the grey zone"})
    for c in done:
        c["by"] = "evaluation role, src/tools/eval/sat_headline.py (text only, no number changed)"
    return done


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--column", choices=sorted(COLUMNS))
    ap.add_argument("--compare-only", action="store_true")
    ap.add_argument("--no-merge", action="store_true", help="install and write, but do not run recount, merge, sync")
    ap.add_argument("--self-check", action="store_true")
    a = ap.parse_args(argv)
    if a.self_check:
        return self_check()
    head = a.column or ((SAT / "HEADLINE").read_text().strip() if (SAT / "HEADLINE").exists() else None)
    if a.column:
        for line in install(a.column):
            print("installed", line)
    comp = build_compare(head)
    (RESULTS / "compare.json").write_text(json.dumps(comp, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote pitch/data/results/compare.json: columns", ", ".join(comp["metrics"]["columns"]))
    if a.compare_only:
        return 0
    rc = 0
    if a.column:           # the simulation checker re-derives every number of the installed file from its raw rows
        print("$ check_simulation.py --seed 1 recompute", flush=True)
        stale = EVAL / "check-simulation" / "recompute.json"
        if stale.exists():
            stale.unlink()
        rc = subprocess.run([str(PY), "tools/eval/check_simulation.py", "--seed", "1", "recompute"], cwd=str(SRC),
                            stdout=subprocess.DEVNULL).returncode
    if not a.no_merge:     # the recount first: the editorial reads checks.* from it
        print("$ editor_recount.py", flush=True)
        rc = subprocess.run([str(PY), "tools/eval/editor_recount.py"], cwd=str(SRC)).returncode or rc
    import sat_editorial   # noqa: E402  (same folder)
    path = sat_editorial.write(head)
    print("wrote", path)
    if a.no_merge:
        return 0
    for cmd in ([str(PY), "tools/eval/merge_results.py", "--doc"], ["bash", str(REPO / "pitch" / "tools" / "sync_results.sh")]):
        print("$", " ".join(cmd), flush=True)
        r = subprocess.run(cmd, cwd=str(SRC))
        rc = rc or r.returncode
    return rc


def self_check() -> int:
    ok = True
    r = rate(3, 4)
    ok &= abs(r["lo"] - 0.300636) < 1e-5
    ok &= rate(0, 0)["rate"] is None
    rows = [{"scenario": "first_session", "run": "genuine", "persona": "genuine", "outcome": o, "n": "6", "stop": "x"}
            for o in ("FULL", "LIMITED", "HUMAN", "HUMAN")]
    rows.append({"scenario": "first_session", "run": "genuine@max8", "persona": "genuine", "outcome": "FULL", "n": "8", "stop": "x"})
    pc = persona_counts(rows)
    ok &= pc["genuine"]["any_key"]["k"] == 2 and pc["genuine"]["any_key"]["n"] == 4   # what-if runs are not counted
    print("self-check", "ok" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    raise SystemExit(main())
