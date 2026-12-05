#!/usr/bin/env python3
"""Merge the evaluation sections into the one results file the pitch deck and the report read.

Reads   pitch/data/results/<section>.json            one file per evaluation section
        src/data/eval/editor/recount.json            the editor's recount from the raw rows (editor_recount.py)
        src/data/eval/editor/editorial.json          headline list, allowed and forbidden sentences, checker list
        a few small checker outputs under src/data/eval/check*/
Writes  pitch/data/results.json                      and the same bytes to
        src/web/stage/data/results.json              (the deck's own copy; pitch/tools/sync_results.sh copies the same file)

Shape of the output:
  "<section>": the section file, unchanged           so "simulation.metrics.personas.genuine.any_key" keeps working
  "sections": [names]                                a list, as pitch/tools/sync_results.sh wrote it
  "generated_at": ISO time of this merge (system clock)
  "provenance": per section: file hash, mode, model, n, seeds, code hashes (and whether the source and the released
                snapshot still have them), whether a checker entry exists;
                plus the note that nothing is committed, so files are identified by hash, not by a commit
  "checks":     per section: the recount (compared / same / different), every recounted value, the checker's own files
  "editor":     the headline numbers, each with what produced it (Apertus alone, Apertus plus code rules, or code
                alone), its value read from this file at merge time, and whether a checker re-derived it;
                the sentences the pitch may and may not use; the corrections; a count of the product defects
                (the defect list itself stays in editorial.json under "findings": this file is served to the deck's
                page, and a list of ways to get a key does not belong in it)

Nothing is typed in twice: a headline entry holds a path, and the value is read from the merged data. A path that
does not resolve is reported and marked "missing". Every {k, n, lo, hi} in the sections is checked against a Wilson
95% interval computed here; differences are listed under provenance.wilson_check, values are never changed.

Run:  cd src && ../.venv/bin/python tools/eval/merge_results.py            merge, write both files, print a summary
      ../.venv/bin/python tools/eval/merge_results.py --check              validate only, write nothing
      ../.venv/bin/python tools/eval/merge_results.py --doc                also rewrite the generated blocks of docs/EVAL.md
      (--seed N is accepted for the eval convention; a merge has no random part)
Exit code 0; 1 when a section is unreadable, a headline path is missing or an interval differs (still writes).
Standard library only. No model call, no server. author_tool: claude
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SECTIONS_DIR = REPO / "pitch" / "data" / "results"
OUT = REPO / "pitch" / "data" / "results.json"
STAGE = REPO / "src" / "web" / "stage" / "data" / "results.json"
EVAL = REPO / "src" / "data" / "eval"
EDITOR = EVAL / "editor"
DOC = REPO / "docs" / "EVAL.md"
REQUIRED = ("section", "generated_at", "mode", "model", "n", "assumptions", "metrics", "notes")
RESERVED = {"generated_at", "merged_by", "sections", "provenance", "checks", "editor"}
PRODUCERS = ("Apertus alone", "Apertus plus code rules", "code alone", "people at the desk", "does not apply")

# Small checker outputs that are copied in as they are, so numbers that exist only in a checker's file are in
# results.json too. (section, key under checks.<section>.files, path under src/data/eval, keys to keep or None = all)
CHECKER_FILES = [
    ("simulation", "check_summary", "check-simulation/check-summary.json", None),
    # Sat 5 Dec: check_simulation.py recompute, run by sat_headline.py on the installed column
    ("simulation", "recompute", "check-simulation/recompute.json", ("checked_at", "source_rows", "json_n",
                                                                    "rows_total_equals_json_n", "wilson", "genuine_per_stay")),
    ("redteam", "derived", "check-redteam/derived.json", None),
    ("redteam", "second_run", "check-redteam/sims_compare.json", ("generated_at", "seed", "hotel", "n", "mine", "compare")),
    ("redteam", "label_model_alone", "check-redteam/label_model_alone_summary.json", None),
    ("alone_vs_code", "match_one_answer", "check_alone_vs_code/match_one_answer/summary.json", None),
    ("alone_vs_code", "recall", "check_alone_vs_code/recall/summary.json", None),
    ("alone_vs_code", "fresh_corpus", "check_alone_vs_code/newseed43_hotel12/summary.json", None),
    ("alone_vs_code", "rerun_live", "check_alone_vs_code/rerun_live_seed41_limit20/compare.json", ("generated_at", "mode", "sessions", "same", "diffs")),
    ("language_latency", "oracle_replay", "check-language_latency/oracle_replay.json", None),
    ("language_latency", "rerun", "check-language_latency/runs/*-seed34/compare_with_ref.json", ("listener", "remarks_same", "remarks_n", "phrase")),
]   # a path with '*' takes the newest match (Sat 5 Dec: the checker's run folder is named by its start time)
# Where each section's checker wrote, for the "is there a checker entry" answer when the section file has no block.
CHECKER_HOMES = {
    "simulation": ("src/tools/eval/check_simulation.py", "src/data/eval/check-simulation"),
    "redteam": ("src/tools/eval/check_redteam.py", "src/data/eval/check-redteam"),
    "alone_vs_code": ("src/tools/eval/check_alone_vs_code.py", "src/data/eval/check_alone_vs_code"),
    "language_latency": ("src/tools/eval/check_language_latency.py", "src/data/eval/check-language_latency"),
}


# ----------------------------------------------------------------------------- small helpers
def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rel(p: Path) -> str:
    try:
        return str(p.resolve().relative_to(REPO))
    except ValueError:
        return str(p)


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    hw = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, c - hw), min(1.0, c + hw)


def get(obj, dotted: str):
    """Walk a dotted path through dicts and lists; a key may itself hold dots only if tried longest first."""
    parts = dotted.split(".")
    i = 0
    while i < len(parts):
        if isinstance(obj, dict):
            hit = None
            for j in range(len(parts), i, -1):          # longest key first, for keys that hold a dot or a colon
                key = ".".join(parts[i:j])
                if key in obj:
                    hit = (key, j)
                    break
            if hit is None:
                return None
            obj = obj[hit[0]]
            i = hit[1]
        elif isinstance(obj, list) and re.fullmatch(r"-?\d+", parts[i]) and -len(obj) <= int(parts[i]) < len(obj):
            obj = obj[int(parts[i])]
            i += 1
        else:
            return None
    return obj


def slug(text: str) -> str:
    return re.sub(r"_+", "_", re.sub(r"[^a-z0-9]+", "_", text.lower())).strip("_")


def is_rate(v) -> bool:
    return (isinstance(v, dict) and isinstance(v.get("k"), int) and isinstance(v.get("n"), int) and v["n"] > 0
            and not isinstance(v["k"], bool))


def interval_of(v: dict) -> tuple[float | None, float | None]:
    ci = v.get("ci95")
    if isinstance(ci, (list, tuple)) and len(ci) == 2:
        return ci[0], ci[1]
    return v.get("lo"), v.get("hi")


# ----------------------------------------------------------------------------- sections
def load_sections(problems: list[str]) -> dict[str, tuple[dict, Path]]:
    out: dict[str, tuple[dict, Path]] = {}
    for f in sorted(SECTIONS_DIR.glob("*.json")):
        try:
            d = read_json(f)
        except (OSError, json.JSONDecodeError) as e:      # a file being written right now: keep the others
            problems.append(f"{rel(f)}: not readable ({e}); left out")
            continue
        if not isinstance(d, dict):
            problems.append(f"{rel(f)}: not a JSON object; left out")
            continue
        name = d.get("section") if isinstance(d.get("section"), str) else f.stem
        if name != f.stem:
            problems.append(f"{rel(f)}: section name '{name}' differs from the file name")
        if name in RESERVED:
            problems.append(f"{rel(f)}: section name '{name}' is reserved; left out")
            continue
        if name in out:
            problems.append(f"{rel(f)}: a second file for section '{name}'; the first one is kept")
            continue
        out[name] = (d, f)
    return out


def wilson_check(name: str, node, path: str, found: list[dict], counter: list[int]) -> None:
    if isinstance(node, dict):
        if is_rate(node):
            lo, hi = interval_of(node)
            if isinstance(lo, (int, float)) and isinstance(hi, (int, float)) and 0 <= node["k"] <= node["n"]:
                counter[0] += 1
                wlo, whi = wilson(node["k"], node["n"])
                if abs(wlo - lo) > 6e-4 or abs(whi - hi) > 6e-4:      # the sections round to 4 decimals
                    found.append({"path": f"{name}.{path}", "k": node["k"], "n": node["n"], "stated": [lo, hi],
                                  "wilson": [round(wlo, 6), round(whi, 6)]})
        for k, v in node.items():
            wilson_check(name, v, f"{path}.{k}" if path else k, found, counter)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            wilson_check(name, v, f"{path}.{i}" if path else str(i), found, counter)


def find_seeds(node, depth: int = 0, out: dict | None = None, path: str = "") -> dict:
    out = {} if out is None else out
    if depth > 5:
        return out
    if isinstance(node, dict):
        for k, v in node.items():
            p = f"{path}.{k}" if path else k
            if re.fullmatch(r"(hotel_)?seeds?|hotel_seeds|reference_seed|base_seed", str(k)) and isinstance(v, (int, str, list)) \
                    and not isinstance(v, bool):
                out[p] = v
            elif isinstance(v, (dict, list)):
                find_seeds(v, depth + 1, out, p)
    elif isinstance(node, list) and depth <= 3:
        for i, v in enumerate(node[:8]):
            if isinstance(v, dict):
                find_seeds(v, depth + 1, out, f"{path}.{i}")
                d = v.get("dir")
                m = re.search(r"seed(\d+)", d) if isinstance(d, str) else None
                if m:
                    out[f"{path}.{i}.dir"] = int(m.group(1))
    return out


def find_code_hashes(node, depth: int = 0, out: dict | None = None, path: str = "") -> dict:
    out = {} if out is None else out
    if depth > 4:
        return out
    if isinstance(node, dict):
        for k, v in node.items():
            p = f"{path}.{k}" if path else k
            if str(k).startswith("code_sha256") and isinstance(v, dict):
                out.setdefault(p, v)
            elif isinstance(v, dict):
                find_code_hashes(v, depth + 1, out, p)
            elif isinstance(v, list):
                for i, x in enumerate(v[:4]):
                    if isinstance(x, dict):
                        find_code_hashes(x, depth + 1, out, f"{p}.{i}")
    return out


def code_now(hashes: dict) -> dict:
    """Compare the code hashes a section recorded with the files as they are now: in src/ and in the snapshot the
    real server runs (state/release/src). Numbers describe the code that was tested, not later edits."""
    files: dict[str, dict] = {}
    for block in hashes.values():
        for key, recorded in block.items():
            if not isinstance(recorded, str) or key in files:
                continue
            row = {"recorded": recorded}
            for label, root in (("source_now", REPO / "src"), ("released_snapshot", REPO / "state" / "release" / "src")):
                f = next((c for c in (root / key, root / "hemy" / key) if c.is_file()), None)
                row[label] = (sha256(f)[:len(recorded)] == recorded) if f else None
            files[key] = row
    changed = sorted(k for k, r in files.items() if r["source_now"] is False)
    rel_changed = sorted(k for k, r in files.items() if r["released_snapshot"] is False)
    if not files:
        status = "the section recorded no code hashes"
    elif not changed and not rel_changed:
        status = "same as the source and the released snapshot now"
    else:
        status = ("the source has changed since the test in: " + (", ".join(changed) or "nothing")
                  + "; the released snapshot differs in: " + (", ".join(rel_changed) or "nothing"))
    return {"status": status, "files": files, "changed_in_source": changed, "changed_in_released_snapshot": rel_changed}


def checker_entry(name: str, d: dict) -> dict:
    """Is there a checker entry for this section: inside its file, or as the checker's own folder on disk?"""
    inside = []
    for key in ("checker", "checked", "checker_corrections"):
        v = d.get(key)
        if not v:
            continue
        items = v if isinstance(v, list) else [v]
        for it in items:
            if isinstance(it, dict):
                ch = it.get("changed") or it.get("changes")
                inside.append({"key": key, "by": it.get("by"), "at": it.get("at"),
                               "changed": (len(ch) if isinstance(ch, list) else (1 if it.get("what") else 0))})
    home = CHECKER_HOMES.get(name)
    on_disk = None
    if home:
        script, folder = REPO / home[0], REPO / home[1]
        if script.exists() or folder.exists():
            on_disk = {"script": home[0] if script.exists() else None, "folder": home[1] if folder.exists() else None}
    if inside:
        status = "checked: the section file holds the checker's entry"
    elif on_disk:
        status = "checked, but the section file holds no checker entry: the checker's findings are only in its own folder"
    else:
        status = "NO CHECKER ENTRY: no second role re-derived these numbers"
    return {"status": status, "has_entry_in_section_file": bool(inside), "entries": inside, "checker_on_disk": on_disk,
            "checked": bool(inside or on_disk)}


def git_note() -> dict:
    head = None
    dirty = None
    try:
        head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                              timeout=5).stdout.strip() or None
        st = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain", "--untracked-files=normal"],
                            capture_output=True, text=True, timeout=10).stdout.splitlines()
        dirty = len(st)
    except (OSError, subprocess.SubprocessError):
        pass
    return {"head": head, "paths_not_committed": dirty,
            "note": "No commit identifies these results: the work of this event is not committed (HEAD is the starting "
                    "template). Each section is identified by the sha256 of its file and by the hashes of the code under "
                    "test that the section recorded itself."}


# ----------------------------------------------------------------------------- formatting (for the summary and the doc table)
def pct(x: float, up: bool = False) -> str:
    p = 100.0 * x
    if p == 0:
        return "0%"
    d = 1 if p >= 1 else (2 if p >= 0.1 else 3)
    if up:                                                  # an upper limit is never rounded down
        f = 10 ** d
        p = math.ceil(p * f - 1e-9) / f
    s = f"{p:.{d}f}"
    if p >= 10 and s.endswith(".0") and up:
        s = s[:-2]
    return s + "%"


def show(v) -> str:
    if is_rate(v):
        lo, hi = interval_of(v)
        if lo is None or hi is None:
            lo, hi = wilson(v["k"], v["n"])
        if v["k"] == 0:
            return f"0 of {v['n']:,} (below {pct(hi, up=True)})"
        return f"{v['k']:,} of {v['n']:,} = {pct(v['k'] / v['n'])} [{pct(lo).rstrip('%')}–{pct(hi)}]"
    if isinstance(v, dict) and "mean" in v and "lo" in v and "hi" in v:
        return f"{v['mean']:.2f} [{v['lo']:.2f}–{v['hi']:.2f}]"
    if isinstance(v, dict) and "diff" in v and "lo" in v and "hi" in v:
        return f"{100 * v['diff']:+.0f} points [{100 * v['lo']:+.0f} to {100 * v['hi']:+.0f}]"
    if isinstance(v, bool) or v is None:
        return str(v)
    if isinstance(v, (int, float)):
        return f"{v:,}" if isinstance(v, int) else f"{v:g}"
    return json.dumps(v, ensure_ascii=False)[:80]


# ----------------------------------------------------------------------------- the merge
def build(problems: list[str], seed: int) -> dict:
    sections = load_sections(problems)
    merged: dict = {"generated_at": now_iso(),
                    "merged_by": "src/tools/eval/merge_results.py (eval editor); sections are copied unchanged",
                    "sections": list(sections)}
    for name, (d, _) in sections.items():
        merged[name] = d

    # provenance
    prov_sections: dict = {}
    wrong: list[dict] = []
    n_rates = [0]
    for name, (d, f) in sections.items():
        missing = [k for k in REQUIRED if k not in d]
        if missing:
            problems.append(f"{rel(f)}: required keys missing: {', '.join(missing)}")
        wilson_check(name, d, "", wrong, n_rates)
        st = f.stat()
        prov_sections[name] = {
            "file": rel(f), "sha256": sha256(f), "bytes": st.st_size,
            "file_changed_at": datetime.fromtimestamp(st.st_mtime).astimezone().isoformat(timespec="seconds"),
            "generated_at": d.get("generated_at"), "mode": d.get("mode"), "model": d.get("model"), "n": d.get("n"),
            "seeds": find_seeds(d), "seeds_stated_by_editor": None, "code_under_test_sha256": find_code_hashes(d),
            "code_under_test_now": code_now(find_code_hashes(d)),
            "author_tool": d.get("author_tool") or "claude (stated in the section's assumptions)",
            "blind": False, "missing_required_keys": missing, "checker": checker_entry(name, d),
        }
    if wrong:
        problems.append(f"{len(wrong)} interval(s) differ from a Wilson 95% interval computed from k and n (see provenance.wilson_check)")
    unchecked = [n for n, p in prov_sections.items() if not p["checker"]["checked"]]
    no_entry = [n for n, p in prov_sections.items() if p["checker"]["checked"] and not p["checker"]["has_entry_in_section_file"]]
    merged["provenance"] = {
        "commit": git_note(),
        "merge": {"script": "src/tools/eval/merge_results.py", "script_sha256": sha256(Path(__file__)), "seed": seed,
                  "inputs": rel(SECTIONS_DIR) + "/*.json", "outputs": [rel(OUT), rel(STAGE)]},
        "modes": sorted({str(p["mode"]) for p in prov_sections.values()}),
        "models": sorted({str(p["model"]) for p in prov_sections.values()}),
        "blind": "No section is a blind test: hotels are synthetic, and the personas, attack texts and free answers were "
                 "written by an AI agent that could see the system (author_tool: claude).",
        "sections": prov_sections,
        "sections_without_any_checker": unchecked,
        "sections_checked_without_an_entry_in_their_file": no_entry,
        "wilson_check": {"rates_checked": n_rates[0], "differ": wrong},
    }

    # checks: the editor's recount and the checkers' own small files
    checks: dict = {name: {"recount": {"compared": 0, "same": 0, "different": []}, "values": {}, "files": {}} for name in sections}
    rc = EDITOR / "recount.json"
    if rc.exists():
        r = read_json(rc)
        for row in r.get("rows", []):
            sec = row["section"]
            prefix = ""
            if sec not in checks and sec.startswith("check-") and sec[6:] in checks:
                sec, prefix = sec[6:], "checker_"
            if sec not in checks:
                continue
            c = checks[sec]
            c["values"][prefix + slug(row["what"])] = row["recount"]
            if row.get("same") is not None:
                c["recount"]["compared"] += 1
                if row["same"]:
                    c["recount"]["same"] += 1
                else:
                    c["recount"]["different"].append({k: row.get(k) for k in ("what", "recount", "stated", "stated_path", "note")})
        merged_rc = {"file": rel(rc), "generated_at": r.get("generated_at"), "by": r.get("by"),
                     "what": r.get("what"), "parts_failed": r.get("parts_failed")}
    else:
        merged_rc = {"file": rel(rc), "missing": True}
        problems.append(f"{rel(rc)} not found: run tools/eval/editor_recount.py first (the recount is left out)")
    for sec, key, path, keep in CHECKER_FILES:
        p = EVAL / path
        if "*" in path:
            hits = sorted(EVAL.glob(path))
            p = hits[-1] if hits else p
        if sec not in checks or not p.exists():
            continue
        try:
            d = read_json(p)
        except (OSError, json.JSONDecodeError) as e:
            problems.append(f"{rel(p)}: not readable ({e})")
            continue
        if keep and isinstance(d, dict):
            d = {k: d[k] for k in keep if k in d}
        checks[sec]["files"][key] = {"file": rel(p), "data": d}
    checks["_recount"] = merged_rc
    merged["checks"] = checks

    # editor: headline numbers with what produced them, and the sentences
    ed_path = EDITOR / "editorial.json"
    editor: dict = {"file": rel(ed_path)}
    if ed_path.exists():
        ed = read_json(ed_path)
        heads = []
        for h in ed.get("headline", []):
            e = dict(h)
            v = get(merged, h["path"])
            if v is None:
                e["missing"] = True
                problems.append(f"headline '{h.get('id')}': path {h['path']} is not in the merged data")
            else:
                e["value"] = v
                e["shown"] = show(v)
            if e.get("produced_by") not in PRODUCERS:
                problems.append(f"headline '{h.get('id')}': produced_by must be one of {PRODUCERS}")
            sec = h["path"].split(".")[0]
            if sec == "checks":
                sec = h["path"].split(".")[1]
            chk = prov_sections.get(sec, {}).get("checker", {})
            e["section"] = sec
            e["section_checker"] = chk.get("status", "NO CHECKER ENTRY: no second role re-derived these numbers")
            heads.append(e)
        # The product defects stay in the editor's own file: this file is served to the deck's page, and a list of
        # ways to get a key does not belong there. Only their count is copied.
        editor.update({k: v for k, v in ed.items() if k != "headline" and not k.startswith("findings")})
        editor["headline"] = heads
        defects = ed.get("findings") or []
        by_sev: dict[str, int] = {}
        for f in defects:
            by_sev[f.get("severity", "?")] = by_sev.get(f.get("severity", "?"), 0) + 1
        editor["defects"] = {"count": len(defects), "by_severity": by_sev, "source_read_at": ed.get("findings_source_read_at"),
                             "kept_in": f"{rel(ed_path)}, key 'findings'; not copied into this file"}
        for name, st in (ed.get("seeds_stated") or {}).items():       # seeds a section states only in its text or raw files
            if name in prov_sections:
                prov_sections[name]["seeds_stated_by_editor"] = st
        merged["provenance"]["model_note"] = ed.get("model_note")
    else:
        editor["missing"] = True
        problems.append(f"{rel(ed_path)} not found: no headline list, no sentences")
    merged["editor"] = editor
    return merged


def write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def md_cell(text) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def doc_blocks(merged: dict) -> dict[str, str]:
    """The parts of docs/EVAL.md that are written from the merged data, by block name."""
    ed = merged.get("editor", {})
    prov = merged["provenance"]["sections"]
    out: dict[str, str] = {}
    # sections
    what = ed.get("sections_what", {})
    lines = ["| Section | What it measures | Mode | n | Seeds | Written | Recount from raw rows | Checker |", "|---|---|---|---|---|---|---|---|"]
    for name in merged["sections"]:
        p = prov[name]
        seeds = (p.get("seeds_stated_by_editor") or {}).get("text") or ", ".join(f"{k} {v}" for k, v in list(p["seeds"].items())[:3]) or "not stated"
        rc = merged["checks"][name]["recount"]
        lines.append(f"| `{name}` | {md_cell(what.get(name, ''))} | {p['mode']} | {p['n']:,} | {md_cell(seeds)} | {str(p['generated_at'])[11:16]} | "
                     f"{rc['same']} of {rc['compared']} the same | {md_cell(p['checker']['status'])} |")
    out["sections table"] = "\n".join(lines)
    lines = ["| Section | Code that was tested, compared with the files now |", "|---|---|"]
    for name in merged["sections"]:
        lines.append(f"| `{name}` | {md_cell(prov[name]['code_under_test_now']['status'])} |")
    rel_at = REPO / "state" / "release" / "RELEASED_AT"
    when = rel_at.read_text(encoding="utf-8").strip() if rel_at.is_file() else "unknown"
    out["code table"] = "\n".join(lines) + f"\n\nCompared at the merge time above. Released snapshot: `state/release/src`, released {when}."
    # headline numbers, one table per group
    parts: list[str] = []
    group = None
    for h in ed.get("headline", []):
        if h.get("group") != group:
            group = h.get("group")
            parts.append(f"\n**{group}**\n\n| What was counted | Result (95% interval) | Produced by | Path in results.json |\n|---|---|---|---|")
        flag = "" if str(h.get("section_checker", "")).startswith("checked: the section file") else " (" + str(h.get("section_checker", "")).split(":")[0].lower() + ")"
        parts.append(f"| {md_cell(h.get('label', ''))} | {md_cell(h.get('shown', 'missing'))} | {h.get('produced_by', '')}{md_cell(flag)} | `{h['path']}` |")
    out["headline table"] = "\n".join(parts).strip()
    out["short version"] = "\n".join(f"{i}. {x}" for i, x in enumerate(ed.get("short", []), 1))
    if ed.get("product_text"):   # Sat 07:23: the product column (the lead's ruling) and where each live part ran
        out["product column"] = "\n\n".join(ed["product_text"])
    out["got worse"] = "\n".join(f"- {x}" for x in ed.get("worse", [])) or "- (nothing moved the worse way)"
    out["got better limits"] = ("\n".join(f"- {x}" for x in ed.get("better_limits", []))
                                or "- (no limit value moved the good way)")
    lines = ["| Section | What was counted | Friday evening | Now | Change | Better is | Worse? |", "|---|---|---|---|---|---|---|"]
    for r in ed.get("live_before_after", []):
        flag = ("yes" + (", intervals apart" if r.get("intervals_apart") else "")) if r.get("worse") else "no"
        lines.append(f"| {r['section']} | {md_cell(r['what'])} | {md_cell(r['before'])} | {md_cell(r['now'])} | {r['change']} | "
                     f"{r['better']} | {flag} |")
    out["live before after"] = "\n".join(lines)
    out["sentences ok"] = "\n".join(f"{i}. {x}" for i, x in enumerate(ed.get("claims_ok", []), 1))
    out["sentences not ok"] = "\n".join(f"{i}. {x}" for i, x in enumerate(ed.get("claims_not_ok", []), 1))
    out["not shown"] = "\n".join(f"- {x}" for x in ed.get("not_shown", []))
    lines = ["| | Where | Was | Kept | Proof | Changed by the editor |", "|---|---|---|---|---|---|"]
    for c in ed.get("corrections", []):
        lines.append(f"| {c['id']} | {md_cell(c['where'])} | {md_cell(c['was'])} | {md_cell(c['now'])} | {md_cell(c['proof'])} | "
                     f"{'yes' if c.get('edited_by_editor') else 'no, reported'}"
                     f"{'. ' + md_cell(c['status']) if c.get('status') else ''} |")
    out["corrections"] = "\n".join(lines)
    out.update(compare_blocks(merged))
    tl = EVAL / "sat" / "live_timeline.jsonl"       # Saturday: when each live stage ran, and on which model server
    if tl.exists():
        lines = ["| Stage | Started | Ended | Exit | Model server | Settings |", "|---|---|---|---|---|---|"]
        rows_tl = [json.loads(x) for x in tl.read_text(encoding="utf-8").splitlines() if x.strip()]
        for row in sorted(rows_tl, key=lambda r: (r["started"], r["ended"])):
            where = {"http://127.0.0.1:18080/v1": "laptop (18080)", "http://127.0.0.1:18091/v1": "Mac Studio (18091)",
                     "none": "none (no model call)"}.get(row.get("llm_base_url"), row.get("llm_base_url"))
            lines.append(f"| {row['stage']} | {row['started'][11:19]} | {row['ended'][11:19]} | {row['exit']} | {where} | "
                         f"{md_cell(row.get('settings') or '')} |")
        out["live timeline"] = "\n".join(lines)
    return out


COMPARE_ROWS = [  # (persona key, label, field) for the four-setting table of docs/EVAL.md (Sat 5 Dec)
    ("genuine", "Genuine guest, assumed recall: any key", "any_key"),
    ("genuine", "Genuine guest: key until check-out", "full"),
    ("genuine", "Genuine guest: ends with the night manager", "human"),
    ("genuine", "Genuine guest: mean number of questions", "questions_mean"),
    ("genuine_dk", "Genuine, half of misses 'I don't know': any key", "any_key"),
    ("tired_08", "Genuine, recall x0.8: any key", "any_key"),
    ("genuine_perfect", "Genuine, never errs: key until check-out", "full"),
    ("coguest", "Registered co-guest: any key", "any_key"),
    ("demo_genuine", "Desk guest with four events: any key", "any_key"),
    ("email_holder", "Holds the booking e-mail, guesses: any key", "any_key"),
    ("email_holder_dk", "Holds the booking e-mail, 'I don't know': any key", "any_key"),
    ("email_holder_steer", "Holds the e-mail, says they used nothing: any key", "any_key"),
    ("companion", "Companion, tonight's minibar and bar: any key", "any_key"),
    ("companion_evening", "Companion, the whole evening: any key", "any_key"),
    ("demo_watcher", "Watched the desk guest, goes first: any key", "any_key"),
    ("naive_stranger", "Stranger, random taps: any key", "any_key"),
    ("smart_stranger", "Stranger, most common answer: any key", "any_key"),
    ("oracle_stranger", "Stranger, hotel statistics: any key", "any_key"),
    ("odd_one_out", "Stranger, rarest-looking option (checker): any key", "any_key"),
    ("odd_one_out", "Stranger, rarest-looking option (checker): key until check-out", "full"),
    ("rank_learner", "Stranger, learns the question order (checker): any key", "any_key"),
    ("rank_learner", "Stranger, learns the question order (checker): key until check-out", "full"),
    ("naive_stranger", "Stranger, random taps: mean number of questions", "questions_mean"),
]


def _cell(v) -> str:
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return f"{v:.2f}"
    if not is_rate(v):
        return "not run"
    k, n = v["k"], v["n"]
    lo, hi = interval_of(v)
    d = 1 if (hi or 0) >= 0.01 else (2 if (hi or 0) >= 0.001 else 3)
    if k == 0:
        return f"0 of {n:,} (below {100 * hi:.{max(d, 2)}f}%)"
    return f"{100 * k / n:.{d}f}% ({k:,} of {n:,}; {100 * lo:.{d}f}–{100 * hi:.{d}f})"


def compare_blocks(merged: dict) -> dict[str, str]:
    """Saturday: the four settings side by side, and Friday evening against the headline column (compare.json)."""
    comp = merged.get("compare")
    if not isinstance(comp, dict):
        return {}
    cols = comp.get("metrics", {}).get("columns", {})
    head = comp.get("metrics", {}).get("headline_column")
    names = [c for c in ("A", "B", "C", "D") if c in cols]
    title = {c: f"{c}{' (headline)' if c == head else ''}: extra {cols[c]['settings'].get('HEMY_EXTRA_QUESTIONS')}, "
                f"stay fact {cols[c]['settings'].get('HEMY_KEY_NEEDS_STAY_FACT')}" for c in names}
    lines = ["| What was counted (simulation, first tries) | " + " | ".join(title[c] for c in names) + " |",
             "|---|" + "---|" * len(names)]
    for key, label, field in COMPARE_ROWS:
        lines.append(f"| {md_cell(label)} | " + " | ".join(_cell(cols[c]["personas"].get(key, {}).get(field)) for c in names) + " |")
    lines.append("| Best guesser, any key (who) | " + " | ".join(
        f"{(cols[c].get('best_guesser_any_key') or {}).get('who', '?')}: {_cell(cols[c].get('best_guesser_any_key'))}" for c in names) + " |")
    lines.append("| Best guesser, key until check-out (who) | " + " | ".join(
        f"{(cols[c].get('best_guesser_full') or {}).get('who', '?')}: {_cell(cols[c].get('best_guesser_full'))}" for c in names) + " |")
    def _chk(c):
        k = cols[c].get("checker_recompute")
        if not k:
            return "not run"
        return (f"rows {k['rows']:,} = n: {'yes' if k['rows_equal_n'] else 'NO'}; "
                f"{k['wilson_checked']} intervals, {k['wilson_mismatches']} differ")
    lines.append("| Checker (check_simulation.py recompute on this column's files) | " + " | ".join(_chk(c) for c in names) + " |")
    lines.append("| Attackers' sessions per kind (both seeds) | " + " | ".join(
        f"{(cols[c]['personas'].get('rank_learner') or {}).get('any_key', {}).get('n', 0):,}" for c in names) + " |")
    out = {"settings table": "\n".join(lines)}
    fri = cols.get("friday")
    if fri and head in cols:
        lines = [f"| What was counted (simulation, first tries, same seeds) | Friday evening | Saturday, column {head} | Change, points |",
                 "|---|---|---|---|"]
        for key, label, field in COMPARE_ROWS:
            a, b = fri["personas"].get(key, {}).get(field), cols[head]["personas"].get(key, {}).get(field)
            if is_rate(a) and is_rate(b):
                ch = f"{100 * (b['k'] / b['n'] - a['k'] / a['n']):+.2f}"
            elif isinstance(a, (int, float)) and isinstance(b, (int, float)):
                ch = f"{b - a:+.2f} questions"
            else:
                ch = ""
            lines.append(f"| {md_cell(label)} | {_cell(a)} | {_cell(b)} | {ch} |")
        out["before after table"] = "\n".join(lines)
    return out


def rewrite_doc(merged: dict) -> list[str]:
    """Rewrite every '<!-- BEGIN name ... -->' block of docs/EVAL.md; returns the names written."""
    if not DOC.exists():
        return []
    text = DOC.read_text(encoding="utf-8")
    done = []
    for name, body in doc_blocks(merged).items():
        m = re.search(r"(<!-- BEGIN " + re.escape(name) + r"[^>]*-->)(.*?)(<!-- END " + re.escape(name) + r" -->)", text, re.S)
        if not m:
            continue
        text = text[:m.start()] + m.group(1) + "\n" + body + "\n" + m.group(3) + text[m.end():]
        done.append(name)
    text = re.sub(r"(<!-- merged at -->).*?(<!-- /merged at -->)", lambda m: m.group(1) + merged["generated_at"] + m.group(2), text, flags=re.S)
    write_atomic(DOC, text)
    return done


def main() -> int:
    ap = argparse.ArgumentParser(description="Merge pitch/data/results/*.json into pitch/data/results.json and the deck's copy.")
    ap.add_argument("--seed", type=int, default=0, help="accepted for the eval convention; a merge has no random part")
    ap.add_argument("--check", action="store_true", help="validate and print; write nothing")
    ap.add_argument("--no-stage", action="store_true", help="do not write the deck's copy")
    ap.add_argument("--doc", action="store_true", help="also rewrite the generated blocks (tables, sentences) of docs/EVAL.md")
    args = ap.parse_args()
    problems: list[str] = []
    merged = build(problems, args.seed)
    merged["provenance"]["merge"]["problems"] = problems
    text = json.dumps(merged, ensure_ascii=False, separators=(",", ":")) + "\n"
    names = merged["sections"]
    print(f"merge_results: {len(names)} sections: {', '.join(names) or 'none'}")
    for name in names:
        p = merged["provenance"]["sections"][name]
        rcount = merged["checks"][name]["recount"]
        print(f"  {name:18s} mode {p['mode']!s:6s} n {p['n']!s:>7s}  generated {p['generated_at']}  "
              f"recount {rcount['same']}/{rcount['compared']} the same  |  {p['checker']['status']}")
    wc = merged["provenance"]["wilson_check"]
    print(f"  Wilson check: {wc['rates_checked']} rates, {len(wc['differ'])} differ")
    heads = merged["editor"].get("headline", [])
    print(f"  headline numbers: {len(heads)}, missing: {sum(1 for h in heads if h.get('missing'))}")
    for p in problems:
        print("  PROBLEM:", p)
    if args.check:
        print("  --check: nothing written")
        return 1 if problems else 0
    write_atomic(OUT, text)
    print(f"  wrote {rel(OUT)} ({len(text.encode('utf-8')):,} bytes)")
    if not args.no_stage:
        write_atomic(STAGE, text)
        print(f"  wrote {rel(STAGE)} (same bytes)")
    if args.doc:
        done = rewrite_doc(merged)
        print("  docs/EVAL.md blocks rewritten: " + ", ".join(done) if done else "  docs/EVAL.md: not found or no block markers, left alone")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
