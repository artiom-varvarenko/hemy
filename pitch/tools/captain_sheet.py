#!/usr/bin/env python3
"""Bind the captain's sheet: pitch/captain-sheet.src.md -> pitch/CAPTAIN-SHEET.md.

Every number on the sheet is read from the evaluation's results files by its key; nothing is typed.
The product setting is ONE variable, the line "@PRODUCT = A" at the top of the source. Simulated numbers are read
from compare.json by that column (never from the headline file simulation.json).

Run from anywhere:

    python3 pitch/tools/captain_sheet.py                    # bind with the source's @PRODUCT
    python3 pitch/tools/captain_sheet.py --column B --out /tmp/x.md   # try another column without editing the source
    python3 pitch/tools/captain_sheet.py --pdf /tmp/x.pdf   # also print to PDF (headless Chromium) and count pages
    python3 pitch/tools/captain_sheet.py --check            # bind, write nothing, list every key and its value

Placeholders in the source (inside {{ }}):
  P, OTHER            the product column, and the column that differs from it only in HEMY_KEY_NEEDS_STAY_FACT
  NOEXTRA             the column with P's stay-fact rule and no extra questions (A -> C, B -> D); sim[NOEXTRA]:...
  P_SETTING, X_SETTING:<col>   the column's settings in words
  sim:<persona>.<field>        compare.metrics.columns.<P>.personas.<persona>.<field>   (sim[B]:..., sim[friday]:..., sim[OTHER]:...)
  raw:<path>                   the column's own simulation summary, in the folder compare.json names for it
                               (metrics.columns.<P>.raw); only for keys compare.json lacks (raw[friday]:...)
  lim:<key>                    compare.metrics.columns.<P>.limits.<key>
  best:any_key | best:full     compare.metrics.columns.<P>.best_guesser_<...> as k of n; bestwho:any_key names it
  r:<section>.<path>           pitch/data/results/<section>.json, walked by dotted path
  modifiers after "|":  int (an integer with separators), ms (a median in ms), bar (a bar such as ">= 0.85" as 85%),
                        pct (a rate alone, only where k of n stands next to it), kn ("k of n"),
                        short ("k of n (r%)", no interval: for spoken answers), raw
  worse:2-4                    items 2 to 4 of that ranked list (for a "details" line under worse:1)
  worse:N, better:N            the N largest moves from Friday to the product column whose 95% intervals do not overlap
  RT_COL, AVC_COL              the column whose settings the red team's end-to-end runs / alone-vs-code ran at
  BOUND_AT                     the time of binding (the laptop's clock)
Conditions: {{#if COND}} ... {{#else}} ... {{/if}} (may nest). COND is one of
  P==A, P!=A, stayfact (the product column needs a stay fact for every key), has:<ref>, zero:<ref> (k == 0),
  some:<ref> (a rate with n > 0, or a count above 0),
  set:NAME (the source's "@NAME = words" line is filled: not empty, not "unknown"; {{NAME}} prints the words),
  desk_ok (desk.json exists, counts sessions in its window and no labelled session fell outside it), rt_ok (the red team's end-to-end runs are
  the rerun with the staff login off), rt_atP, avc_atP (that run used the product column's settings),
  rt_other, avc_other (that run used the settings of column OTHER, which differs only at the decision);
  "not " before any of them negates it.
A value that does not resolve prints as "**pending**"; every key that did not resolve is listed when the tool runs.
Standard library only (the PDF needs the hemy .venv's "markdown" package and chromium).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
PITCH = HERE.parent
HEMY = PITCH.parent
RESULTS = PITCH / "data" / "results"
TIMELINE = HEMY / "src" / "data" / "eval" / "sat" / "live_timeline.jsonl"
SRC = PITCH / "captain-sheet.src.md"
OUT = PITCH / "CAPTAIN-SHEET.md"
VENV_PY = HEMY / ".venv" / "bin" / "python"

MISSING = object()
WHO = {  # the guide's slide 8 names for the guessing strategies (src/web/guide/slides/08-numbers.js)
    "naive_stranger": "taps at random",
    "smart_stranger": "taps the most common answer",
    "demo_smart_stranger": "the most common answer, at the rooms of guests with four events",
    "oracle_stranger": "knows the hotel's statistics",
    "odd_one_out": "picks the odd one out, our checker's attacker",
    "rank_learner": "learns the common answers, our checker's attacker",
}
# rows for worse:/better:  (kind, key, label, higher_is_better)
MOVES = [
    ("p", "genuine.any_key", "Genuine guests, any key", True),
    ("p", "genuine.full", "Genuine guests, key until check-out", True),
    ("p", "tired_08.any_key", "Genuine guests with 20% less recall, any key", True),
    ("p", "demo_genuine.any_key", "Guest with four events, any key", True),
    ("p", "coguest.any_key", "Registered co-guest, any key", True),
    ("p", "email_holder.any_key", "Holds the booking e-mail and guesses, any key", False),
    ("p", "email_holder_steer.any_key", "Holds the e-mail, says they used nothing, any key", False),
    ("p", "demo_watcher.any_key", "Watched a guest's evening (four events), goes first, any key", False),
    ("p", "companion.any_key", "Companion (tonight's minibar and bar), any key", False),
    ("p", "companion_evening.any_key", "Companion (the whole evening), any key", False),
    ("p", "naive_stranger.any_key", "Stranger, random taps, any key", False),
    ("p", "smart_stranger.any_key", "Stranger, most common answer, any key", False),
    ("p", "oracle_stranger.any_key", "Stranger who knows the hotel's statistics, any key", False),
    ("p", "odd_one_out.full", "Checker's odd-one-out attacker, key until check-out", False),
    ("p", "rank_learner.any_key", "Checker's rank learner, any key", False),
    ("l", "stranger_retry_second_any_key", "Stranger's second try on a room, any key", False),
    ("l", "watcher_after_guest_second_any_key", "Watcher after the guest's own session, any key", False),
    ("l", "genuine_after_stranger_second_any_key", "Genuine guest whose room a stranger tried first, any key", True),
    ("l", "spree_smart_nights_with_any_key", "Stranger going room to room: nights with any key", False),
    ("r", "limits.genuine_retry.second.any_key", "Genuine guest's second try after a first that went to the night manager, any key", True),
]


# ----------------------------------------------------------------------------- loading
def load_json(path: Path) -> object:
    """Read a results file; another role may be rewriting it, so retry a few times on a half-written file."""
    last = None
    for _ in range(6):
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return MISSING
        except (OSError, json.JSONDecodeError) as e:
            last = e
            time.sleep(1.5)
    raise SystemExit(f"captain_sheet: cannot read {path}: {last}")


class Data:
    def __init__(self, column: str):
        self.cache: dict[str, object] = {}
        self.col = column
        self.missing: list[str] = []      # keys asked for in the text that did not resolve
        self.not_yet: list[str] = []      # keys tested with has:/zero: that did not resolve
        self.used: list[tuple[str, str]] = []
        self.warnings: list[str] = []
        cols = self.get("r:compare.metrics.columns")
        if cols is MISSING or column not in cols:
            raise SystemExit(f"captain_sheet: compare.json has no column {column!r}")
        self.cols = cols

    def section(self, name: str) -> object:
        if name not in self.cache:
            self.cache[name] = load_json(RESULTS / f"{name}.json")
        return self.cache[name]

    # ---- the column's own simulation summary, for the few keys compare.json does not carry
    def raw_summary(self, col: str) -> object:
        key = f"raw:{col}"
        if key not in self.cache:
            raw = (self.cols.get(col) or {}).get("raw") if hasattr(self, "cols") else None
            self.cache[key] = MISSING
            if isinstance(raw, str):
                base = Path(raw) if Path(raw).is_absolute() else HEMY / raw
                for f in (base / "summary.json", base / "simulation" / "summary.json"):
                    if f.is_file():
                        self.cache[key] = load_json(f)
                        break
        return self.cache[key]

    # ---- columns
    def setting(self, col: str) -> dict:
        return (self.cols.get(col) or {}).get("settings") or {}

    def other(self, col: str) -> str | None:
        s = self.setting(col)
        for c, v in self.cols.items():
            if c == col or c == "friday":
                continue
            t = (v or {}).get("settings") or {}
            if t.get("HEMY_EXTRA_QUESTIONS") == s.get("HEMY_EXTRA_QUESTIONS") and \
                    t.get("HEMY_KEY_NEEDS_STAY_FACT") != s.get("HEMY_KEY_NEEDS_STAY_FACT"):
                return c
        return None

    def no_extra(self, col: str) -> str | None:
        """The column with the same stay-fact rule as col but no extra questions (A -> C, B -> D)."""
        s = self.setting(col)
        for c, v in self.cols.items():
            t = (v or {}).get("settings") or {}
            if c != "friday" and str(t.get("HEMY_EXTRA_QUESTIONS")) == "0" and \
                    t.get("HEMY_KEY_NEEDS_STAY_FACT") == s.get("HEMY_KEY_NEEDS_STAY_FACT"):
                return c
        return None

    def setting_words(self, col: str) -> str:
        s = self.setting(col)
        ex, sf = s.get("HEMY_EXTRA_QUESTIONS"), s.get("HEMY_KEY_NEEDS_STAY_FACT")
        if ex is None or sf is None:
            return f"column {col}"
        words = {"0": "no extra questions", "1": "one extra question", "2": "up to two extra questions"}
        a = words.get(str(ex), f"up to {ex} extra questions") + " when the answers sit between the two bars"
        b = ("every key needs one right answer about the stay" if sf == "on"
             else "a key until 07:00 may rest on booking facts alone")
        return f"column {col}: {a}; {b} (HEMY_EXTRA_QUESTIONS={ex}, HEMY_KEY_NEEDS_STAY_FACT={sf})"

    def col_of_settings(self, text: str) -> str | None:
        env = dict(re.findall(r"(HEMY_[A-Z_]+)=(\S+)", text or ""))
        for c, v in self.cols.items():
            if c == "friday":
                continue
            s = (v or {}).get("settings") or {}
            if s and all(env.get(k) == str(val) for k, val in s.items()):
                return c
        return None

    # ---- references
    def resolve_col(self, tag: str | None) -> str:
        if not tag:
            return self.col
        if tag == "OTHER":
            return self.other(self.col) or "?"
        if tag == "NOEXTRA":
            return self.no_extra(self.col) or "?"
        return tag

    def get(self, ref: str) -> object:
        m = re.fullmatch(r"(sim|lim|best|bestwho|raw)(?:\[(\w+)\])?:(.+)", ref)
        if m:
            kind, col, path = m.group(1), self.resolve_col(m.group(2)), m.group(3)
            if kind == "raw":
                return walk(self.raw_summary(col), path)
            base = (self.cols.get(col) if hasattr(self, "cols") else None) or {}
            if kind == "sim":
                node = walk(base.get("personas", MISSING), path)
            elif kind == "lim":
                node = walk(base.get("limits", MISSING), path)
            else:
                node = base.get(f"best_guesser_{path}", MISSING)
                if kind == "bestwho" and isinstance(node, dict):
                    node = WHO.get(node.get("who"), node.get("who", MISSING))
            return node
        if ref.startswith("r:"):
            section, _, path = ref[2:].partition(".")
            node = self.section(section)
            return walk(node, path) if path else node
        return MISSING


def walk(node: object, path: str) -> object:
    if node is MISSING:
        return MISSING
    for seg in path.split(".") if path else []:
        if isinstance(node, dict) and seg in node:
            node = node[seg]
        elif isinstance(node, list) and re.fullmatch(r"-?\d+", seg) and -len(node) <= int(seg) < len(node):
            node = node[int(seg)]
        else:
            return MISSING
    return node


# ----------------------------------------------------------------------------- formatting
def fmt_pct(x: float) -> str:
    p = 100.0 * x
    if p == 0:
        return "0%"
    if p == 100:
        return "100%"
    if abs(p) < 1:
        decimals = max(1, -math.floor(math.log10(abs(p))) + 1)   # two significant digits: 0.42%, 0.031%
        return f"{p:.{decimals}f}%"
    if 99.9 < p < 100:
        return f"{p:.2f}%"
    return f"{p:.1f}%"


def wilson(v: object) -> dict | None:
    """Normalise the three shapes in the results files to {k, n, rate, lo, hi}."""
    if not (isinstance(v, dict) and isinstance(v.get("k"), int) and isinstance(v.get("n"), int)):
        return None
    k, n = v["k"], v["n"]
    rate = k / n if n else v.get("rate", v.get("p"))      # from the counts: no double rounding
    lo, hi = v.get("lo"), v.get("hi")
    if (lo is None or hi is None) and isinstance(v.get("ci95"), (list, tuple)) and len(v["ci95"]) == 2:
        lo, hi = v["ci95"]
    if lo is None or hi is None:
        lo, hi = wilson_ci(k, n)
    return {"k": k, "n": n, "rate": rate, "lo": lo, "hi": hi}


def wilson_ci(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def fmt_wilson(w: dict) -> str:
    k, n = w["k"], w["n"]
    if n == 0:
        return "0 of 0 (nothing measured)"
    if k == 0:
        return f"0 of {n:,} (CI up to {fmt_pct(w['hi'])})"
    return f"{k:,} of {n:,} ({fmt_pct(w['rate'])}; CI {fmt_pct(w['lo']).rstrip('%')}–{fmt_pct(w['hi'])})"


def fmt_value(v: object, mod: str) -> str:
    if mod == "raw":
        return str(v)
    if mod == "int":
        return f"{int(v):,}" if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v)
    if mod == "ms":
        return f"{v:,.0f} ms" if isinstance(v, (int, float)) else str(v)
    if mod == "bar":
        m = re.search(r"([0-9.]+)", str(v))
        return fmt_pct(float(m.group(1))).replace(".0%", "%") if m else str(v)
    w = wilson(v)
    if mod == "kn" and w:
        return f"{w['k']:,} of {w['n']:,}"
    if mod == "short" and w:
        return f"{w['k']:,} of {w['n']:,} ({fmt_pct(w['rate'])})" if w["n"] else fmt_wilson(w)
    if mod == "pct":
        return fmt_pct(w["rate"]) if w else (fmt_pct(v) if isinstance(v, float) else str(v))
    if w:
        return fmt_wilson(w)
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, int):
        return f"{v:,}"
    if isinstance(v, float):
        return f"{v:,.2f}".rstrip("0").rstrip(".")
    if isinstance(v, str):
        return v
    return json.dumps(v, ensure_ascii=False)[:60]


# ----------------------------------------------------------------------------- special values
def timeline_col(d: Data, prefix: str, before: str | None) -> str | None:
    """Column whose settings the newest valid stage of a live section ran at (src/data/eval/sat/live_timeline.jsonl)."""
    try:
        lines = TIMELINE.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    best = None
    for ln in lines:
        try:
            row = json.loads(ln)
        except ValueError:
            continue
        st = str(row.get("stage", ""))
        # stage names mix spellings ("redteam_e2e_live_staffoff", "redteam e2e_live at column A"): compare with
        # spaces read as underscores
        if not st.replace(" ", "_").startswith(prefix) or re.search(r"SUPERSEDED|stopped|side run", st):
            continue
        if before and str(row.get("ended", ""))[:19] > before[:19]:
            continue                                   # ended after the section file was written
        if best is None or str(row.get("ended", "")) >= str(best.get("ended", "")):
            best = row
    return d.col_of_settings(best.get("settings", "")) if best else None


def gen_at(d: Data, section: str) -> str | None:
    """When the section file was written: a timeline stage that ended later cannot be in it."""
    sec = d.section(section)
    g = sec.get("generated_at") if isinstance(sec, dict) else None
    return str(g) if g else None


def rt_ok(d: Data) -> bool:
    """The red team's end-to-end numbers are shown only from the rerun with the staff login off (REMEASURE 07:08)."""
    rt = d.section("redteam")
    if rt is MISSING:
        return False
    gen = str(rt.get("generated_at", ""))
    live = walk(rt, "run.e2e_live_server.health.staff_auth")
    ok = gen >= "2026-12-05T07:08" and live is False and \
        wilson(walk(rt, "metrics.headline.e2e_live_keys")) is not None and \
        wilson(walk(rt, "metrics.headline.e2e_replay_keys")) is not None
    if not ok:
        d.warnings.append("red team end-to-end numbers left out: not the rerun with the staff login off "
                          f"(generated_at {gen or '?'}, staff_auth {live if live is not MISSING else '?'})")
    return ok


def desk_ok(d: Data) -> bool:
    desk = d.section("desk")
    if desk is MISSING:
        d.not_yet.append("r:desk (pitch/data/results/desk.json, written at 12:00 by src/tools/eval/try_count.sh)")
        return False
    out = walk(desk, "metrics.window.labelled_outside_window")
    if out not in (0, MISSING):
        d.warnings.append(f"desk.json: {out} labelled session(s) started outside the count's window "
                          "(docs/EVAL.md, 'The test with people as it ran'): desk numbers left out until it is "
                          "counted again (src/tools/eval/try_count.sh writes no card label outside the window)")
        return False
    if walk(desk, "metrics.window.sessions_in_window") == 0:
        d.warnings.append("desk.json counts no session in its window (the wrong state, or the wrong window?): "
                          "desk numbers left out")
        return False
    return True


def moves(d: Data, n: int, worse: bool, first: int = 1) -> str:
    out = []
    for kind, key, label, up in MOVES:
        pre = {"p": "sim", "l": "lim", "r": "raw"}[kind]
        ref_now = f"{pre}:{key}"
        ref_fri = f"{pre}[friday]:{key}"
        a, b = wilson(d.get(ref_fri)), wilson(d.get(ref_now))
        if not a or not b or a["n"] == 0 or b["n"] == 0:
            continue
        if a["lo"] <= b["hi"] and b["lo"] <= a["hi"]:
            continue                                   # intervals overlap: may be chance
        better = (b["rate"] > a["rate"]) == up
        if better == worse:
            continue
        out.append((abs(b["rate"] - a["rate"]), label, a, b))
    out.sort(key=lambda x: (not x[1].startswith("Genuine"), -x[0]))   # genuine guests first, then by size
    if not out:
        return "none whose intervals are apart"
    items = [f"{lab}: Friday {fmt_wilson(a)}, now {fmt_wilson(b)}" for _, lab, a, b in out[first - 1:n]]
    if not items:
        return "no other row whose intervals are apart"
    more = len(out) - n
    return "; ".join(items) + (f" ({more} more rows whose intervals are apart)" if worse and more > 0 and n > 1 else "")


# ----------------------------------------------------------------------------- the template
TOKEN = re.compile(r"\{\{(#if [^}]+|#else|/if|[^{}#/][^{}]*)\}\}")


def cond(d: Data, expr: str) -> bool:
    expr = expr.strip()
    if expr.startswith("not "):
        return not cond(d, expr[4:])
    m = re.fullmatch(r"P\s*(==|!=)\s*(\w+)", expr)
    if m:
        return (d.col == m.group(2)) == (m.group(1) == "==")
    if expr == "stayfact":
        return d.setting(d.col).get("HEMY_KEY_NEEDS_STAY_FACT") == "on"
    if expr.startswith("set:"):   # a sheet variable that was filled in (not empty, not "unknown")
        return SHEET_VARS.get(expr[4:].strip(), "").strip().lower() not in ("", "unknown")
    if expr == "desk_ok":
        return desk_ok(d)
    if expr == "rt_ok":
        return rt_ok(d)
    if expr == "rt_atP":
        return timeline_col(d, "redteam_e2e_live", gen_at(d, "redteam")) == d.col
    if expr == "avc_atP":
        return timeline_col(d, "alone_vs_code", gen_at(d, "alone_vs_code")) == d.col
    if expr == "rt_other":      # the red team ran at the column that differs from P only in the stay-fact rule
        return timeline_col(d, "redteam_e2e_live", gen_at(d, "redteam")) == d.other(d.col)
    if expr == "avc_other":
        return timeline_col(d, "alone_vs_code", gen_at(d, "alone_vs_code")) == d.other(d.col)
    if expr.startswith("has:") or expr.startswith("zero:") or expr.startswith("some:"):
        kind, _, ref = expr.partition(":")
        v = d.get(ref.split("|")[0])
        if v is MISSING:
            d.not_yet.append(ref)
            return False
        if kind == "zero":
            w = wilson(v)
            return bool(w) and w["k"] == 0
        if kind == "some":   # a rate with n > 0 (no "0 of 0"), or a count above 0
            w = wilson(v)
            return w["n"] > 0 if w else (isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0)
        return True
    raise SystemExit(f"captain_sheet: unknown condition {expr!r}")


def value(d: Data, expr: str) -> str:
    expr = expr.strip()
    ref, _, mod = expr.partition("|")
    ref = ref.strip()
    if ref == "P":
        return d.col
    if ref == "OTHER":
        return d.other(d.col) or "?"
    if ref == "NOEXTRA":
        return d.no_extra(d.col) or "?"
    if ref == "P_SETTING":
        return d.setting_words(d.col)
    if ref.startswith("X_SETTING:"):
        return d.setting_words(d.resolve_col(ref.split(":", 1)[1]))
    if ref == "BOUND_AT":
        return datetime.now().astimezone().strftime("%a %d %b %Y, %H:%M")
    if ref in SHEET_VARS:
        return SHEET_VARS[ref]
    if ref == "RT_COL":
        return timeline_col(d, "redteam_e2e_live", gen_at(d, "redteam")) or "unknown"
    if ref == "AVC_COL":
        return timeline_col(d, "alone_vs_code", gen_at(d, "alone_vs_code")) or "unknown"
    m = re.fullmatch(r"(worse|better):(\d+)(?:-(\d+))?", ref)
    if m:
        if m.group(3):                                 # worse:2-4 = items 2 to 4 of the ranked list
            return moves(d, int(m.group(3)), m.group(1) == "worse", first=int(m.group(2)))
        return moves(d, int(m.group(2)), m.group(1) == "worse")
    v = d.get(ref)
    if v is MISSING:
        d.missing.append(ref)
        return "**pending**"
    shown = fmt_value(v, mod.strip())
    d.used.append((ref + (f"|{mod}" if mod else ""), shown))
    return shown


def render(d: Data, text: str) -> str:
    """Render {{...}} with nested {{#if}} blocks; a branch not taken is not evaluated."""
    pos = 0
    out: list[str] = []
    stack: list[list[bool]] = []          # per open #if: [this branch active, parent active, a branch was taken]

    def active() -> bool:
        return all(s[0] for s in stack)

    for m in TOKEN.finditer(text):
        if active():
            out.append(text[pos:m.start()])
        tok = m.group(1)
        if tok.startswith("#if "):
            parent = active()
            c = cond(d, tok[4:]) if parent else False
            stack.append([c, parent, c])
        elif tok == "#else":
            if not stack:
                raise SystemExit("captain_sheet: {{#else}} without {{#if}}")
            s = stack[-1]
            s[0] = (not s[2]) and s[1]
        elif tok == "/if":
            if not stack:
                raise SystemExit("captain_sheet: {{/if}} without {{#if}}")
            stack.pop()
        elif active():
            out.append(value(d, tok))
        pos = m.end()
    if stack:
        raise SystemExit("captain_sheet: an {{#if}} is not closed")
    out.append(text[pos:])
    return "".join(out)


SHEET_VARS: dict[str, str] = {}   # "@NAME = words" lines of the source's head: {{NAME}} prints them, set:NAME tests them


def read_source(path: Path) -> tuple[str | None, str]:
    """The source's first lines starting with "@" are settings; "@PRODUCT = A" is the product column; any other
    "@NAME = words" line (NAME in capitals) is a sheet variable."""
    product = None
    body = []
    head = True
    for line in path.read_text(encoding="utf-8").splitlines(keepends=True):
        if head and line.startswith("@"):
            m = re.match(r"@PRODUCT\s*=\s*(\w+)", line)
            if m:
                product = m.group(1)
            v = re.match(r"@([A-Z][A-Z0-9_]*)\s*=\s*(.*?)\s*$", line)
            if v:
                SHEET_VARS[v.group(1)] = v.group(2)
            continue
        head = False
        body.append(line)
    return product, "".join(body)


# ----------------------------------------------------------------------------- PDF
def to_pdf(md_path: Path, pdf: Path) -> int | None:
    py = str(VENV_PY) if VENV_PY.exists() else sys.executable
    css = ("@page{size:A4;margin:11mm 12mm}body{font:8.6pt/1.28 'DejaVu Sans',Arial,sans-serif;color:#000}"
           "h1{font-size:12pt;margin:0 0 2pt}h2{font-size:9.6pt;margin:6pt 0 2pt;border-bottom:1px solid #888}"
           "p,li{margin:1.5pt 0}ul,ol{margin:1pt 0;padding-left:14pt}code{font-size:8pt}"
           "blockquote{margin:2pt 0;padding-left:6pt;border-left:2px solid #888}")
    html_path = pdf.with_suffix(".html")
    conv = ("import markdown,sys;t=open(sys.argv[1],encoding='utf-8').read();"
            "h=markdown.markdown(t,extensions=['sane_lists']);"
            "open(sys.argv[2],'w',encoding='utf-8').write('<!doctype html><meta charset=utf-8><style>'+sys.argv[3]+'</style>'+h)")
    subprocess.run([py, "-c", conv, str(md_path), str(html_path), css], check=True)
    mem = mem_available_gib()
    if mem is not None and mem < 4:
        print(f"captain_sheet: MemAvailable {mem:.1f} GiB < 4 GiB: no PDF now; try again in a minute", file=sys.stderr)
        return None
    chrome = os.environ.get("CHROME") or "chromium"
    with tempfile.TemporaryDirectory(prefix="captain-sheet-chrome-") as prof:
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={prof}",
                        f"--print-to-pdf={pdf}", html_path.as_uri()], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout
    m = re.search(r"Pages:\s+(\d+)", info)
    return int(m.group(1)) if m else None


def mem_available_gib() -> float | None:
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) / 1024 / 1024
    except OSError:
        pass
    return None


# ----------------------------------------------------------------------------- main
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--src", type=Path, default=SRC)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--column", help="override the source's @PRODUCT (for a trial build; write it elsewhere with --out)")
    ap.add_argument("--pdf", type=Path, help="also print the bound sheet to this PDF and report its page count")
    ap.add_argument("--results", type=Path, help="read the results files from this folder (trials only)")
    ap.add_argument("--check", action="store_true", help="write nothing; list every bound key and its value")
    a = ap.parse_args(argv)

    if a.results:
        global RESULTS
        RESULTS = a.results
    product, body = read_source(a.src)
    col = a.column or product
    if not col:
        raise SystemExit("captain_sheet: the source has no '@PRODUCT = <column>' line")
    d = Data(col)
    text = render(d, body)
    if not a.check:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(text, encoding="utf-8")
        print(f"wrote {a.out} (product column {col}{' from --column' if a.column else ' from the source'})")
    else:
        for ref, shown in d.used:
            print(f"{ref}\t{shown}")
    print(f"red team end-to-end ran at column {timeline_col(d, 'redteam_e2e_live', gen_at(d, 'redteam')) or 'unknown'}; "
          f"alone vs code at column {timeline_col(d, 'alone_vs_code', gen_at(d, 'alone_vs_code')) or 'unknown'}")
    for ref in dict.fromkeys(d.missing):
        print(f"NOT RESOLVED (printed as pending): {ref}")
    for ref in dict.fromkeys(d.not_yet):
        print(f"not there yet (its sentence left out or marked pending): {ref}")
    for w in dict.fromkeys(d.warnings):
        print(f"warning: {w}")
    print(f"keys bound: {len(d.used)}, not resolved: {len(set(d.missing))}, conditional keys not there yet: "
          f"{len(set(d.not_yet))}")
    if a.pdf and not a.check:
        pages = to_pdf(a.out, a.pdf)
        if pages is not None:
            print(f"pdf: {a.pdf}, {pages} page(s){'  OVER TWO PAGES' if pages > 2 else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
