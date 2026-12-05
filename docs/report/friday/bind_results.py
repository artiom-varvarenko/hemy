#!/usr/bin/env python3
"""Fill the results placeholders of the technical report from the evaluation results.

A placeholder has the form {{results:<section>.<path>}}, for example
{{results:alone_vs_code.metrics.headline.attacks_granted.B_apertus_plus_code.k}}.
<section> names an evaluation section; <path> walks into its JSON (dict keys, or list
indices such as ".0."). A key that does not exist yet is printed as "pending", so a
missing result stays visible. Nothing is ever typed in by hand.

Run from the repository root:

    .venv/bin/python src/tools/report/bind_results.py                  # technical_report.md -> technical_report.bound.md
    .venv/bin/python src/tools/report/bind_results.py docs/x.md       # any file: docs/x.md -> docs/x.bound.md
    .venv/bin/python src/tools/report/bind_results.py --list          # show every placeholder, its value and source; write nothing

Where the values come from, in this order:
  1. pitch/data/results.json, the merged file the pitch deck also reads (built by
     src/tools/eval/merge_results.py). Accepted shapes: {"<section>": {...}, ...} or
     {"sections": {"<section>": {...}}}.
  2. pitch/data/results/<section>.json, the file each evaluation script writes, for any
     section that results.json lacks or when results.json does not exist (--no-sections
     turns this off). A section found in both places with a different generated_at
     gives a warning.

How values are printed (the value itself is never changed or rounded away):
  - a Wilson object {k, n, rate, lo, hi} or {k, n, rate, ci95: [lo, hi]}: "k of n (r%, 95% CI lo-hi%)"
  - a number from 0 to 1 under a rate-like key (rate, lo, hi, share, accuracy, accuracy_lenient,
    recall, precision, or a name ending in _rate, _recall, _precision, _accuracy, _share), or a
    float one level below such a key (finetune.label.accuracy.base): a percentage; k and n never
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
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]          # hemy/
DEFAULT_INPUT = ROOT / "technical_report.md"
DEFAULT_RESULTS = ROOT / "pitch" / "data" / "results.json"
DEFAULT_SECTIONS = ROOT / "pitch" / "data" / "results"

# {{results:section.path}}; a path segment is anything but braces, dots and whitespace
PLACEHOLDER = re.compile(r"\{\{results:([A-Za-z0-9_\-]+(?:\.[^{}\s.]+)*)\}\}")
# regions where placeholders are quoted, not meant to be bound
PROTECTED = re.compile(r"<!--.*?-->|^```.*?^```[ \t]*$|^~~~.*?^~~~[ \t]*$|`[^`\n]+`", re.S | re.M)
ISO_TS = re.compile(r"^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2})(:\d{2}(\.\d+)?)?([+-]\d{2}:?\d{2}|Z)?$")
# a float in [0, 1] is printed as a percentage when the last key (or the one before it, as in
# finetune.label.accuracy.base) names a rate
RATE_WORDS = {"rate", "lo", "hi", "share", "accuracy", "accuracy_lenient", "recall", "precision"}
RATE_SUFFIXES = ("_rate", "_recall", "_precision", "_accuracy", "_share")
MISSING = object()


# ----------------------------------------------------------------------------- loading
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
                    self.warnings.append(f"section '{name}': results.json has generated_at {a}, but {rel(f)} has {b}; "
                                         "re-run merge_results.py if the newer run should count")
        elif per_file is not MISSING:
            found = (per_file, rel(f))
        self.cache[name] = found
        return found

    def lookup(self, dotted: str) -> tuple[object, str]:
        section, _, path = dotted.partition(".")
        node, source = self.section(section)
        if node is MISSING:
            return MISSING, ""
        segs = [section]
        for seg in path.split(".") if path else []:
            if isinstance(node, dict) and seg in node:
                node = node[seg]
            elif isinstance(node, list) and re.fullmatch(r"-?\d+", seg) and -len(node) <= int(seg) < len(node):
                node = node[int(seg)]
            else:
                return MISSING, source
            segs.append(seg)
        return (node, segs), source


def rel(p: Path | None) -> str:
    if p is None:
        return ""
    try:
        return str(p.resolve().relative_to(ROOT))
    except ValueError:
        return str(p)


# ----------------------------------------------------------------------------- formatting
def fmt_pct(x: float) -> str:
    p = 100.0 * x
    if p == 0:
        return "0%"
    if p == 100:
        return "100%"
    if abs(p) < 1:
        decimals = max(1, -math.floor(math.log10(abs(p))) + 1)   # two significant digits: 0.42%, 0.017%
        return f"{p:.{decimals}f}%"
    if 99.9 < p < 100:
        return f"{p:.2f}%"
    return f"{p:.1f}%"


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
    return isinstance(v, dict) and isinstance(v.get("k"), int) and isinstance(v.get("n"), int)


def fmt_wilson(v: dict) -> str:
    k, n = v["k"], v["n"]
    out = f"{k:,} of {n:,}"
    rate = v.get("rate", k / n if n else None)
    lo, hi = v.get("lo"), v.get("hi")
    if (lo is None or hi is None) and isinstance(v.get("ci95"), (list, tuple)) and len(v["ci95"]) == 2:
        lo, hi = v["ci95"]
    if isinstance(rate, (int, float)) and not isinstance(rate, bool):
        if isinstance(lo, (int, float)) and isinstance(hi, (int, float)):
            out += f" ({fmt_pct(rate)}, 95% CI {fmt_pct(lo).rstrip('%')}–{fmt_pct(hi)})"
        else:
            out += f" ({fmt_pct(rate)})"
    return out


def rate_like(seg: str) -> bool:
    return seg in RATE_WORDS or seg.endswith(RATE_SUFFIXES)


def is_rate(value: float, segs: list[str]) -> bool:
    if not 0 <= value <= 1 or segs[-1] in ("k", "n"):
        return False
    if rate_like(segs[-1]):
        return True                       # "rate": 0 or 1 may be an integer
    return isinstance(value, float) and len(segs) >= 2 and rate_like(segs[-2])


def fmt_value(value: object, segs: list[str], warnings: list[str], where: str) -> str:
    if value is None:
        return "n/a"
    if is_wilson(value):
        return fmt_wilson(value)
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, (int, float)):
        if is_rate(value, segs):
            return fmt_pct(float(value))
        return fmt_num(value)
    if isinstance(value, str):
        m = ISO_TS.match(value.strip())
        if m:
            return f"{m.group(1)} {m.group(2)}"
        return value
    warnings.append(f"{where}: the value is a {type(value).__name__}, not a single value; point the placeholder "
                    "at a field")
    s = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return s if len(s) <= 80 else s[:77] + "..."


# ----------------------------------------------------------------------------- binding
def bind_text(text: str, res: Results, pending: str, log: list[dict], fname: str) -> str:
    def repl(m: re.Match) -> str:
        dotted = m.group(1)
        found, source = res.lookup(dotted)
        if found is MISSING:
            log.append({"file": fname, "placeholder": dotted, "value": None, "source": source or "-"})
            return pending
        value, segs = found
        shown = fmt_value(value, segs, res.warnings, f"{fname}: {dotted}")
        log.append({"file": fname, "placeholder": dotted, "value": shown, "source": source})
        return shown

    out, pos = [], 0
    for m in PROTECTED.finditer(text):
        out.append(PLACEHOLDER.sub(repl, text[pos:m.start()]))
        out.append(m.group(0))
        pos = m.end()
    out.append(PLACEHOLDER.sub(repl, text[pos:]))
    return "".join(out)


def bound_name(p: Path) -> Path:
    return p.with_name(f"{p.stem}.bound{p.suffix}") if p.suffix else p.with_name(p.name + ".bound")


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
    ap.add_argument("--list", action="store_true", help="print every placeholder with its value; write nothing")
    ap.add_argument("--strict", action="store_true", help="exit 1 if any placeholder is pending")
    ap.add_argument("--quiet", action="store_true", help="print only warnings and the pending list")
    a = ap.parse_args(argv)

    files = a.files or [DEFAULT_INPUT]
    if a.out and len(files) != 1:
        ap.error("--out needs exactly one input file")
    res = Results(a.results, None if a.no_sections else a.sections)
    if not a.results.is_file():
        res.warnings.append(f"{rel(a.results)} does not exist (merge_results.py not run yet)"
                            + ("" if a.no_sections else f"; reading {rel(a.sections)}/<section>.json instead"))

    log: list[dict] = []
    for f in files:
        if not f.is_file():
            print(f"bind_results: no such file: {f}", file=sys.stderr)
            return 2
        text = f.read_text(encoding="utf-8")
        bound = bind_text(text, res, a.pending, log, rel(f))
        if not a.list:
            out = a.out or bound_name(f)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(bound, encoding="utf-8")
            if not a.quiet:
                print(f"wrote {rel(out)}", file=sys.stderr)

    pending = [e for e in log if e["value"] is None]
    if a.list:
        for e in log:
            print(f"{e['file']}\t{e['placeholder']}\t{e['value'] if e['value'] is not None else 'PENDING'}\t"
                  f"{e['source']}")
    elif not a.quiet:
        sources = sorted({e["source"] for e in log if e["value"] is not None})
        print(f"placeholders: {len(log)}, bound: {len(log) - len(pending)}, pending: {len(pending)}"
              + (f"; sources: {', '.join(sources)}" if sources else ""), file=sys.stderr)
    seen = set()
    for e in pending:
        if e["placeholder"] not in seen:
            seen.add(e["placeholder"])
            print(f"pending: {e['placeholder']}", file=sys.stderr)
    for w in dict.fromkeys(res.warnings):
        print(f"warning: {w}", file=sys.stderr)
    return 1 if (a.strict and pending) else 0


if __name__ == "__main__":
    sys.exit(main())
