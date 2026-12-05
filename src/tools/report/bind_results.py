#!/usr/bin/env python3
"""Fill the results placeholders of the technical report from the evaluation results.

A placeholder has the form {{results:<section>.<path>}} or {{results:<section>.<path>|<format>}}, for example
{{results:compare.metrics.columns.${P}.personas.genuine.any_key|cell}}. <section> names an evaluation section;
<path> walks into its JSON (dict keys, or list indices such as ".0."). A key that does not exist yet is printed
as "pending", so a missing result stays visible. Nothing is ever typed in by hand.

Run from the repository root:

    .venv/bin/python src/tools/report/bind_results.py                  # technical_report.src.md -> technical_report.bound.md
    .venv/bin/python src/tools/report/bind_results.py docs/x.md       # any file: docs/x.md -> docs/x.bound.md
    .venv/bin/python src/tools/report/bind_results.py --list          # every placeholder, its value and source; write nothing
    .venv/bin/python src/tools/report/bind_results.py --var P=B       # override a report variable for this run

Report variables (the product setting is one of them):
  - A line "<!-- report-var NAME = VALUE -->" anywhere in the source defines NAME (the technical report puts
    "<!-- report-var P = A -->" at its top). --var NAME=VALUE overrides it for one run.
  - "${NAME}" anywhere in the text, placeholders included, is replaced by the value before binding.
  - Blocks: "{{if COND}} ... {{elif COND}} ... {{else}} ... {{endif}}", nested as needed, inline or over lines.
    COND is one or more terms joined by " and ":
        NAME=VALUE        a report variable has this value (NAME!=VALUE: has not)
        bound             every placeholder inside this branch resolves (else the branch is left out)
        has:PATH          the results key exists
        PATH==VALUE       the results value equals VALUE (true/false/numbers/strings; PATH!=VALUE: differs)
        not TERM          the opposite of a term
    The placeholders of a branch that is left out because it is not "bound" are listed as pending.

Where the values come from, in this order:
  1. pitch/data/results.json, the merged file the pitch deck also reads (built by
     src/tools/eval/merge_results.py). Accepted shapes: {"<section>": {...}, ...} or
     {"sections": {"<section>": {...}}}.
  2. pitch/data/results/<section>.json, the file each evaluation script writes, for any
     section that results.json lacks or when results.json does not exist (--no-sections
     turns this off). A section found in both places with a different generated_at
     gives a warning.

How values are printed (the stored value itself is never changed):
  - a Wilson object {k, n, rate|p, lo, hi} or {k, n, rate, ci95: [lo, hi]}: "k of n (r%; lo–hi%)". The percentage
    is always computed from k and n (never from a stored, already rounded rate), so 193 of 223 prints 86.5%
    everywhere; lo and hi are the stored Wilson limits. n = 0 prints "none (n = 0)".
  - "<path>.rate" under a Wilson object: the percentage from k and n.
  - formats after "|": cell "r% (k/n; lo–hi)", cell2 (the same on two lines, HTML, for table cells), pct "r%",
    kn "k of n", short "k of n (r%)", ci "lo–hi%", hi "hi%", lo "lo%", k, n, who and whoshort (a strategy id in
    plain words), int (a number with separators), sum (the sum of a dict's integer values, e.g. not_decided).
  - the section "simraw" is {column: that column's own simulation summary}, read from the folder compare.json names
    for the column (metrics.columns.<col>.raw): {{results:simraw.${P}.limits.genuine_retry.second.any_key}}. Only
    for simulated keys compare.json does not carry.
  - a list is entered by index (".0.") or by text: ".~red_team+live." takes the first object in the list whose
    string values contain every word ("_" stands for a space).
  - conditions also take PATH~=TEXT (the value contains TEXT, case ignored) and PATH>=PATH2 / PATH<PATH2
    (ISO times compared, e.g. a section's generated_at against the end of a live run).
  - a section is read from pitch/data/results.json; when pitch/data/results/<section>.json is newer (generated_at),
    that file counts and a warning says so (the deck shows the merged copy until merge_results.py runs).
  - a number from 0 to 1 under a rate-like key (rate, lo, hi, p, share, accuracy, accuracy_lenient, recall,
    precision, or a name ending in _rate, _recall, _precision, _accuracy, _share), or a float one level below such
    a key: a percentage; k and n never
  - an integer: with thousands separators (12,000)
  - another number: at most 2 decimals, trailing zeros removed
  - an ISO timestamp: "YYYY-MM-DD HH:MM"
  - true / false: yes / no; null: n/a
  - any other object or list: compact JSON, with a warning (point the placeholder at a field)

Placeholders inside HTML comments, fenced code blocks and inline code are left alone.
Exit code: 0; 1 with --strict when any placeholder is pending; 2 on usage errors.
Standard library only.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]          # hemy/
DEFAULT_INPUT = ROOT / "technical_report.src.md"
DEFAULT_RESULTS = ROOT / "pitch" / "data" / "results.json"
DEFAULT_SECTIONS = ROOT / "pitch" / "data" / "results"

# {{results:section.path}} or {{results:section.path|fmt}}; a path segment is anything but braces, dots, bars, spaces
PLACEHOLDER = re.compile(r"\{\{results:([A-Za-z0-9_\-]+(?:\.[^{}\s.|]+)*)(?:\|([a-z0-9]+))?\}\}")
# regions where placeholders are quoted, not meant to be bound
PROTECTED = re.compile(r"<!--.*?-->|^```.*?^```[ \t]*$|^~~~.*?^~~~[ \t]*$|`[^`\n]+`", re.S | re.M)
VAR_LINE = re.compile(r"<!--\s*report-var\s+([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*-->")
VAR_USE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")
BLOCK_TAG = re.compile(r"\{\{(if\s+[^{}]+?|elif\s+[^{}]+?|else|endif)\}\}")
ISO_TS = re.compile(r"^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2})(:\d{2}(\.\d+)?)?([+-]\d{2}:?\d{2}|Z)?$")
# a float in [0, 1] is printed as a percentage when the last key (or the one before it, as in
# finetune.label.accuracy.base) names a rate
RATE_WORDS = {"rate", "lo", "hi", "p", "share", "accuracy", "accuracy_lenient", "recall", "precision"}
RATE_SUFFIXES = ("_rate", "_recall", "_precision", "_accuracy", "_share")
MISSING = object()
# strategy ids of the simulation in plain words (|who)
WHO = {
    "naive_stranger": "a stranger who taps at random",
    "smart_stranger": "a stranger who always taps the most common answer",
    "oracle_stranger": "a stranger who knows the typical answer per room type and party size",
    "demo_smart_stranger": "a stranger who taps the most common answer at a desk guest's room",
    "odd_one_out": "a stranger who always taps the rarest-looking option",
    "rank_learner": "a stranger who learned from the order of the questions",
}
WHO_SHORT = {
    "naive_stranger": "random taps",
    "smart_stranger": "most common answer",
    "oracle_stranger": "typical answer per room type",
    "demo_smart_stranger": "most common answer, desk room",
    "odd_one_out": "rarest-looking option",
    "rank_learner": "learns the question order",
}


# ----------------------------------------------------------------------------- loading
def when(ts: object) -> datetime:
    """an ISO time for comparing (a time without offset counts as local; unreadable sorts first)"""
    try:
        d = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    except ValueError:
        return datetime.min.replace(tzinfo=timezone.utc)
    return d if d.tzinfo else d.astimezone()


class Results:
    def __init__(self, merged: Path, sections_dir: Path | None):
        self.merged_path = merged
        self.sections_dir = sections_dir
        self.merged: dict = {}
        self.cache: dict[str, tuple[object, str]] = {}
        self.warnings: list[str] = []
        if merged.is_file():
            try:
                data = json.loads(merged.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as e:
                self.warnings.append(f"cannot read {merged}: {e}")
                data = {}
            if isinstance(data, dict) and isinstance(data.get("sections"), dict):
                data = data["sections"]
            self.merged = data if isinstance(data, dict) else {}

    def section(self, name: str) -> tuple[object, str]:
        """(section data or MISSING, where it came from)"""
        if name in self.cache:
            return self.cache[name]
        if name == "simraw":
            self.cache[name] = self.simraw()
            return self.cache[name]
        found: tuple[object, str] = (MISSING, "")
        merged = self.merged.get(name, MISSING)
        per_file = MISSING
        f = self.sections_dir / f"{name}.json" if self.sections_dir else None
        if f is not None and f.is_file():
            try:
                per_file = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as e:
                self.warnings.append(f"cannot read {f}: {e}")
        if merged is not MISSING:
            found = (merged, rel(self.merged_path))
            if isinstance(merged, dict) and isinstance(per_file, dict):
                a, b = merged.get("generated_at"), per_file.get("generated_at")
                if a and b and a != b:
                    if when(b) > when(a):     # the newer measurement counts; the deck shows the merged copy until a merge
                        found = (per_file, rel(f))
                        self.warnings.append(f"section '{name}': using {rel(f)} ({b}), newer than results.json ({a}); "
                                             "run merge_results.py so that the deck shows the same numbers")
                    else:
                        self.warnings.append(f"section '{name}': {rel(f)} ({b}) is older than results.json ({a}); "
                                             "using results.json")
        elif per_file is not MISSING:
            found = (per_file, rel(f))
        self.cache[name] = found
        return found

    def simraw(self) -> tuple[object, str]:
        """The section "simraw": {column: that column's own simulation summary}, for the few simulated keys that
        compare.json does not carry (e.g. limits.genuine_retry). The file is the one compare.json itself names for
        the column (metrics.columns.<col>.raw, then summary.json or simulation/summary.json under it), so the column
        is still chosen by its letter, never by the headline file."""
        comp, _ = self.section("compare")
        cols = comp.get("metrics", {}).get("columns", {}) if isinstance(comp, dict) else {}
        out: dict[str, object] = {}
        for col, v in cols.items():
            raw = (v or {}).get("raw") if isinstance(v, dict) else None
            if not isinstance(raw, str):
                continue
            base = Path(raw) if Path(raw).is_absolute() else ROOT / raw
            for f in (base / "summary.json", base / "simulation" / "summary.json"):
                if f.is_file():
                    try:
                        out[col] = json.loads(f.read_text(encoding="utf-8"))
                    except (OSError, json.JSONDecodeError) as e:
                        self.warnings.append(f"cannot read {f}: {e}")
                    break
        return (out if out else MISSING), "simraw: compare.json metrics.columns.<col>.raw/**/summary.json"

    def lookup(self, dotted: str) -> tuple[object, str]:
        """((value, segments, parent) or MISSING, source)"""
        section, _, path = dotted.partition(".")
        node, source = self.section(section)
        if node is MISSING:
            return MISSING, ""
        segs = [section]
        parent = None
        for seg in path.split(".") if path else []:
            if isinstance(node, dict) and seg in node:
                parent, node = node, node[seg]
            elif isinstance(node, list) and re.fullmatch(r"-?\d+", seg) and -len(node) <= int(seg) < len(node):
                parent, node = node, node[int(seg)]
            elif isinstance(node, list) and seg.startswith("~") and len(seg) > 1:
                # "~red_team+live": the first object in the list whose text values hold every word ("_" = space)
                words = [w.lower().replace("_", " ") for w in seg[1:].split("+") if w]
                hit = MISSING
                for item in node:
                    if isinstance(item, dict):
                        hay = " | ".join(str(v) for v in item.values() if isinstance(v, str)).lower()
                        if all(w in hay for w in words):
                            hit = item
                            break
                if hit is MISSING:
                    return MISSING, source
                parent, node = node, hit
            else:
                return MISSING, source
            segs.append(seg)
        return (node, segs, parent), source


def rel(p: Path | None) -> str:
    if p is None:
        return ""
    try:
        return str(p.resolve().relative_to(ROOT))
    except ValueError:
        return str(p)


# ----------------------------------------------------------------------------- formatting
def fmt_pct(x: float, sign: bool = True) -> str:
    p = 100.0 * x
    if p == 0:
        s = "0"
    elif p == 100:
        s = "100"
    elif abs(p) < 1:
        decimals = max(1, -math.floor(math.log10(abs(p))) + 1)   # two significant digits: 0.42%, 0.017%
        s = f"{p:.{decimals}f}"
    elif 99.9 < p < 100:
        s = f"{p:.2f}"
    else:
        s = f"{p:.1f}"
    return s + ("%" if sign else "")


def fmt_num(x: float) -> str:
    if isinstance(x, bool):
        return "yes" if x else "no"
    if isinstance(x, int):
        return f"{x:,}"
    if not math.isfinite(x):
        return str(x)
    if x == int(x) and abs(x) < 1e15:
        return f"{int(x):,}"
    s = f"{x:,.0f}" if abs(x) >= 100 else f"{x:.1f}" if abs(x) >= 10 else f"{x:.2f}"
    return s.rstrip("0").rstrip(".") if "." in s else s


def is_wilson(v: object) -> bool:
    return isinstance(v, dict) and isinstance(v.get("k"), int) and isinstance(v.get("n"), int) \
        and not isinstance(v.get("k"), bool)


def wilson_parts(v: dict) -> tuple[int, int, float | None, float | None, float | None]:
    """k, n, rate from k/n, stored lo, stored hi (or None)."""
    k, n = v["k"], v["n"]
    rate = k / n if n else None
    lo, hi = v.get("lo"), v.get("hi")
    if (lo is None or hi is None) and isinstance(v.get("ci95"), (list, tuple)) and len(v["ci95"]) == 2:
        lo, hi = v["ci95"]
    if not isinstance(lo, (int, float)) or not isinstance(hi, (int, float)):
        lo = hi = None
    return k, n, rate, lo, hi


def fmt_wilson(v: dict, fmt: str | None = None) -> str:
    k, n, rate, lo, hi = wilson_parts(v)
    if n == 0:
        return "none (n = 0)"
    kn = f"{k:,} of {n:,}"
    pct = fmt_pct(rate)
    ci = f"{fmt_pct(lo, False)}–{fmt_pct(hi)}" if lo is not None else None
    if fmt == "kn":
        return kn
    if fmt == "pct":
        return pct
    if fmt == "short":
        return f"{kn} ({pct})"
    if fmt == "ci":
        return ci or "n/a"
    if fmt == "hi":
        return fmt_pct(hi) if hi is not None else "n/a"
    if fmt == "lo":
        return fmt_pct(lo) if lo is not None else "n/a"
    if fmt == "k":
        return f"{k:,}"
    if fmt == "n":
        return f"{n:,}"
    if fmt == "cell":
        return f"{pct} ({k:,}/{n:,}" + (f"; {fmt_pct(lo, False)}–{fmt_pct(hi, False)})" if ci else ")")
    if fmt == "cell2":                    # two lines in a table cell: the percentage, then k/n and the interval
        return (f'<b>{pct}</b><br><span class="kn">{k:,}/{n:,}'
                + (f"; {fmt_pct(lo, False)}–{fmt_pct(hi, False)}" if ci else "") + "</span>")
    return f"{kn} ({pct}" + (f"; {ci})" if ci else ")")


def rate_like(seg: str) -> bool:
    return seg in RATE_WORDS or seg.endswith(RATE_SUFFIXES)


def is_rate(value: float, segs: list[str]) -> bool:
    if not 0 <= value <= 1 or segs[-1] in ("k", "n"):
        return False
    if rate_like(segs[-1]):
        return True                       # "rate": 0 or 1 may be an integer
    return isinstance(value, float) and len(segs) >= 2 and rate_like(segs[-2])


def fmt_value(value: object, segs: list[str], parent: object, fmt: str | None, warnings: list[str], where: str) -> str:
    if value is None:
        return "n/a"
    if is_wilson(value):
        return fmt_wilson(value, fmt)
    if segs[-1] in ("rate", "p") and is_wilson(parent):          # the percentage from k and n, never the rounded one
        k, n, rate, _, _ = wilson_parts(parent)
        return fmt_pct(rate) if rate is not None else "n/a"
    if fmt == "who" and isinstance(value, str):
        return WHO.get(value, value.replace("_", " "))
    if fmt == "whoshort" and isinstance(value, str):
        return WHO_SHORT.get(value, value.replace("_", " "))
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, (int, float)):
        if fmt == "int":
            return f"{int(round(value)):,}"
        if fmt == "pct" or is_rate(value, segs):
            return fmt_pct(float(value))
        return fmt_num(value)
    if isinstance(value, str):
        m = ISO_TS.match(value.strip())
        if m:
            return f"{m.group(1)} {m.group(2)}"
        return value
    if fmt == "sum" and isinstance(value, dict):      # e.g. not_decided {"CANCELLED": 2, "TIMEOUT": 1} -> 3
        return f"{sum(v for v in value.values() if isinstance(v, int) and not isinstance(v, bool)):,}"
    warnings.append(f"{where}: the value is a {type(value).__name__}, not a single value; point the placeholder "
                    "at a field")
    s = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return s if len(s) <= 80 else s[:77] + "..."


# ----------------------------------------------------------------------------- variables and blocks
def read_vars(text: str, overrides: dict[str, str]) -> dict[str, str]:
    out = {m.group(1): m.group(2) for m in VAR_LINE.finditer(text)}
    out.update(overrides)
    return out


def sub_vars(text: str, variables: dict[str, str], warnings: list[str]) -> str:
    def repl(m: re.Match) -> str:
        name = m.group(1)
        if name not in variables:
            warnings.append(f"report variable ${{{name}}} is not defined")
            return m.group(0)
        return variables[name]
    return VAR_USE.sub(repl, text)


def raw_equal(value: object, want: str) -> bool:
    w = want.strip().strip('"\'').lower()
    if isinstance(value, bool):
        return w in (("true", "yes", "on") if value else ("false", "no", "off"))
    if value is None:
        return w in ("null", "none", "n/a")
    if isinstance(value, (int, float)):
        try:
            return float(w) == float(value)
        except ValueError:
            return False
    return str(value).strip().lower() == w


class Blocks:
    """Evaluates {{if}} blocks. `dropped` collects the placeholders of branches left out because not bound."""

    def __init__(self, res: Results, variables: dict[str, str], fname: str):
        self.res, self.vars, self.fname = res, variables, fname
        self.dropped: list[str] = []

    def all_bound(self, text: str) -> tuple[bool, list[str]]:
        missing = [m.group(1) for m in PLACEHOLDER.finditer(text) if self.res.lookup(m.group(1))[0] is MISSING]
        return (not missing), missing

    def term(self, t: str, branch_text: str) -> bool:
        t = t.strip()
        if t.startswith("not "):
            return not self.term(t[4:], branch_text)
        if t == "bound":
            return self.all_bound(branch_text)[0]
        if t.startswith("has:"):
            return self.res.lookup(t[4:].strip())[0] is not MISSING
        for op in (">=", "<"):            # PATH>=PATH2, PATH<PATH2: times (ISO) compared; PATH2 may be a literal time
            if op in t:
                left, right = (x.strip() for x in t.split(op, 1))
                lf, rf = self.res.lookup(left)[0], self.res.lookup(right)[0]
                if lf is MISSING:
                    return False
                if rf is MISSING and not ISO_TS.match(right):
                    return False          # a path that is not there: no claim about times
                rv = rf[0] if rf is not MISSING else right
                later_or_same = when(lf[0]) >= when(rv)
                return later_or_same if op == ">=" else not later_or_same
        if "~=" in t:                     # PATH~=TEXT: the value holds TEXT (case ignored)
            path, want = (x.strip() for x in t.split("~=", 1))
            found = self.res.lookup(path)[0]
            return found is not MISSING and want.lower() in str(found[0]).lower()
        for op in ("==", "!="):
            if op in t:
                path, want = (s.strip() for s in t.split(op, 1))
                found = self.res.lookup(path)[0]
                other = self.res.lookup(want)[0] if re.fullmatch(r"[A-Za-z_][\w\-]*\.\S+", want) else MISSING
                if other is not MISSING:          # PATH==PATH2: two results values compared as text
                    eq = found is not MISSING and str(found[0]).strip().lower() == str(other[0]).strip().lower()
                else:
                    eq = found is not MISSING and raw_equal(found[0], want)
                return eq if op == "==" else (found is not MISSING and not eq)
        m = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*)\s*(!?=)\s*(\S+)", t)
        if m:
            eq = self.vars.get(m.group(1), "") == m.group(3)
            return eq if m.group(2) == "=" else not eq
        self.res.warnings.append(f"{self.fname}: cannot read the condition '{t}'")
        return False

    def cond(self, c: str, branch_text: str) -> bool:
        return all(self.term(t, branch_text) for t in re.split(r"\s+and\s+", c.strip()))

    def render(self, text: str) -> str:
        """Resolve every block, innermost first, left to right."""
        out, pos = [], 0
        while True:
            m = BLOCK_TAG.search(text, pos)
            if not m:
                out.append(text[pos:])
                return "".join(out)
            tag = m.group(1)
            if not tag.startswith("if"):
                self.res.warnings.append(f"{self.fname}: '{{{{{tag}}}}}' without an open {{{{if}}}}")
                out.append(text[pos:m.end()])
                pos = m.end()
                continue
            out.append(text[pos:m.start()])
            # find the matching endif, splitting top-level branches
            depth, branches, cur_cond, cur_start, i = 0, [], tag[3:].strip(), m.end(), m.end()
            end = None
            while True:
                n = BLOCK_TAG.search(text, i)
                if not n:
                    self.res.warnings.append(f"{self.fname}: {{{{if {cur_cond}}}}} has no {{{{endif}}}}")
                    end = len(text)
                    branches.append((cur_cond, text[cur_start:]))
                    break
                t = n.group(1)
                if t.startswith("if"):
                    depth += 1
                elif t == "endif":
                    if depth == 0:
                        branches.append((cur_cond, text[cur_start:n.start()]))
                        end = n.end()
                        break
                    depth -= 1
                elif depth == 0 and (t.startswith("elif") or t == "else"):
                    branches.append((cur_cond, text[cur_start:n.start()]))
                    cur_cond = t[5:].strip() if t.startswith("elif") else None
                    cur_start = n.end()
                i = n.end()
            chosen = ""
            for c, body in branches:
                body_r = self.render(body)
                if c is None or self.cond(c, body_r):
                    chosen = body_r
                    break
                if "bound" in c.split():
                    self.dropped.extend(self.all_bound(body_r)[1])
            out.append(chosen)
            pos = end


# ----------------------------------------------------------------------------- binding
def bind_text(text: str, res: Results, pending: str, log: list[dict], fname: str,
              variables: dict[str, str] | None = None) -> str:
    variables = variables if variables is not None else read_vars(text, {})

    # protect comments and code first, so that blocks and variables inside them stay as written
    keep: list[str] = []

    def stash(m: re.Match) -> str:
        keep.append(m.group(0))
        return f"\x00{len(keep) - 1}\x00"
    work = PROTECTED.sub(stash, text)
    work = sub_vars(work, variables, res.warnings)
    blocks = Blocks(res, variables, fname)
    work = blocks.render(work)
    for d in dict.fromkeys(blocks.dropped):
        log.append({"file": fname, "placeholder": d, "value": None, "source": "-", "dropped": True})

    def repl(m: re.Match) -> str:
        dotted, fmt = m.group(1), m.group(2)
        found, source = res.lookup(dotted)
        if found is MISSING:
            log.append({"file": fname, "placeholder": dotted, "value": None, "source": source or "-"})
            return pending
        value, segs, parent = found
        shown = fmt_value(value, segs, parent, fmt, res.warnings, f"{fname}: {dotted}")
        log.append({"file": fname, "placeholder": dotted + (f"|{fmt}" if fmt else ""), "value": shown,
                    "source": source})
        return shown

    work = PLACEHOLDER.sub(repl, work)
    for left in dict.fromkeys(re.findall(r"\{\{[^{}\n]{0,80}\}?\}?", work)):   # a tag nothing understood
        res.warnings.append(f"{fname}: left as written, not understood: {left}")
    return re.sub(r"\x00(\d+)\x00", lambda m: keep[int(m.group(1))], work)


def bound_name(p: Path) -> Path:
    stem = p.stem[:-4] if p.stem.endswith(".src") else p.stem   # technical_report.src.md -> technical_report.bound.md
    return p.with_name(f"{stem}.bound{p.suffix}") if p.suffix else p.with_name(p.name + ".bound")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", type=Path, help=f"files to bind (default: {rel(DEFAULT_INPUT)})")
    ap.add_argument("--results", type=Path, default=DEFAULT_RESULTS, help="merged results file")
    ap.add_argument("--sections", type=Path, default=DEFAULT_SECTIONS,
                    help="folder with one <section>.json per evaluation section")
    ap.add_argument("--no-sections", action="store_true", help="use only the merged results file")
    ap.add_argument("--out", type=Path, help="output path (only with a single input file)")
    ap.add_argument("--pending", default="pending", help='text for a missing key (default: "pending")')
    ap.add_argument("--var", action="append", default=[], metavar="NAME=VALUE",
                    help="override a report variable (the source's <!-- report-var NAME = VALUE --> line)")
    ap.add_argument("--list", action="store_true", help="print every placeholder with its value; write nothing")
    ap.add_argument("--strict", action="store_true", help="exit 1 if any placeholder is pending")
    ap.add_argument("--quiet", action="store_true", help="print only warnings and the pending list")
    a = ap.parse_args(argv)

    overrides = {}
    for v in a.var:
        if "=" not in v:
            ap.error(f"--var needs NAME=VALUE, got {v!r}")
        k, _, val = v.partition("=")
        overrides[k.strip()] = val.strip()

    files = a.files or [DEFAULT_INPUT]
    if a.out and len(files) != 1:
        ap.error("--out needs exactly one input file")
    res = Results(a.results, None if a.no_sections else a.sections)
    if not a.results.is_file():
        res.warnings.append(f"{rel(a.results)} does not exist (merge_results.py not run yet)"
                            + ("" if a.no_sections else f"; reading {rel(a.sections)}/<section>.json instead"))

    log: list[dict] = []
    used_vars: dict[str, str] = {}
    for f in files:
        if not f.is_file():
            print(f"bind_results: no such file: {f}", file=sys.stderr)
            return 2
        text = f.read_text(encoding="utf-8")
        variables = read_vars(text, overrides)
        used_vars.update(variables)
        bound = bind_text(text, res, a.pending, log, rel(f), variables)
        if not a.list:
            out = a.out or bound_name(f)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(bound, encoding="utf-8")
            if not a.quiet:
                print(f"wrote {rel(out)}", file=sys.stderr)

    pending = [e for e in log if e["value"] is None]
    if a.list:
        for e in log:
            state = "DROPPED (block left out)" if e.get("dropped") else "PENDING" if e["value"] is None else e["value"]
            print(f"{e['file']}\t{e['placeholder']}\t{state}\t{e['source']}")
    elif not a.quiet:
        sources = sorted({e["source"] for e in log if e["value"] is not None})
        print(f"placeholders: {len(log)}, bound: {len(log) - len(pending)}, pending: {len(pending)}"
              + (f"; sources: {', '.join(sources)}" if sources else ""), file=sys.stderr)
    if used_vars:
        print("report variables: " + ", ".join(f"{k}={v}" for k, v in sorted(used_vars.items())), file=sys.stderr)
    seen = set()
    for e in pending:
        key = (e["placeholder"], bool(e.get("dropped")))
        if key not in seen:
            seen.add(key)
            what = "pending, its sentence left out" if e.get("dropped") else "pending, printed as pending"
            print(f"{what}: {e['placeholder']}", file=sys.stderr)
    for w in dict.fromkeys(res.warnings):
        print(f"warning: {w}", file=sys.stderr)
    return 1 if (a.strict and pending) else 0


if __name__ == "__main__":
    sys.exit(main())
