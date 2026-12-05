#!/usr/bin/env python3
"""Printable review sheet: every fixed text a hotel guest sees, side by side in EN / DE / FR / IT.

Run (from anywhere):
    hemy/.venv/bin/python -I hemy/docs/review/build_sheet.py            # HTML + PDF
    hemy/.venv/bin/python -I hemy/docs/review/build_sheet.py --no-pdf   # HTML only

Reads the sources as they are now; nothing that starts a server is imported:
  src/web/kiosk/strings.js     the module source plus a dump line, run by node from stdin (T is not exported)
  src/web/privacy/privacy.js   its T table sliced out (the rest of the module needs a browser), run by node
  src/hemy/i18n.py             loaded by file path (stdlib imports only); tables read with ast if that fails
  src/hemy/prompts.py, engine.py, config.py, questions.py   literal tables read with ast, never imported
  src/questions.yaml, src/hotel/catalog.yaml, src/hotel/info.yaml
Writes texts-4-languages.html and texts-4-languages.pdf next to this file (headless Chromium for the PDF).

Automatic flags (light highlight + a small tag in the cell):
  ß      German text with a sharp s (Swiss spelling uses ss)
  empty  the text is empty or missing in that language
  = EN   the text is identical to the English one (possible missing translation; names and brands are fine)
"""
from __future__ import annotations

import argparse
import ast
import html
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

import yaml

sys.dont_write_bytecode = True  # loading i18n.py by path must not write a cache file under src/

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SRC = ROOT / "src"
OUT_HTML = HERE / "texts-4-languages.html"
OUT_PDF = HERE / "texts-4-languages.pdf"
LANGS = ("en", "de", "fr", "it")
LANG_HEAD = {"en": "English", "de": "Deutsch", "fr": "Français", "it": "Italiano"}
WARN: list[str] = []


# ====================================================================== data model

@dataclass
class Row:
    key: str
    texts: dict
    no: int = 0
    flags: dict = field(default_factory=dict)


@dataclass
class Group:
    title: str
    source: str
    note: str = ""
    rows: list = field(default_factory=list)


def row4(key: str, vals) -> Row:
    """vals: a dict lang -> text, or a sequence in the order en, de, fr, it."""
    if isinstance(vals, dict):
        texts = {lg: vals.get(lg) for lg in LANGS}
    else:
        seq = list(vals) + [None] * 4
        texts = dict(zip(LANGS, seq[:4]))
    return Row(str(key), {lg: (None if v is None else str(v)) for lg, v in texts.items()})


def rel(p: Path) -> str:
    return str(p.relative_to(ROOT))


# ====================================================================== JavaScript sources (via node)

def js_literal_end(src: str, start: int) -> int:
    """Index just past the bracket closing the one at src[start], skipping strings and comments."""
    depth, i, n = 0, start, len(src)
    while i < n:
        c = src[i]
        if c in "'\"`":
            q = c
            i += 1
            while i < n and src[i] != q:
                if src[i] == "\\":
                    i += 1
                i += 1
        elif src.startswith("//", i):
            j = src.find("\n", i)
            i = n if j < 0 else j
            continue
        elif src.startswith("/*", i):
            j = src.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        elif c in "{[(":
            depth += 1
        elif c in "}])":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise ValueError("unbalanced literal")


def run_node(program: str, cwd: Path) -> dict:
    node = shutil.which("node")
    if not node:
        sys.exit("node is needed to read the .js sources")
    r = subprocess.run([node, "--input-type=module"], input=program, text=True, capture_output=True,
                       cwd=cwd, timeout=60)
    if r.returncode != 0 or "@@JSON@@" not in r.stdout:
        raise RuntimeError(f"node failed in {cwd}:\n{r.stderr[-3000:]}")
    return json.loads(r.stdout.rsplit("@@JSON@@", 1)[1])


def js_sections(src: str, decl: str):
    """key -> the '// ---- name' section comment above it, inside the object literal `decl = {...}`."""
    m = re.search(decl, src)
    if not m:
        return lambda key: ""
    brace = src.index("{", m.start())
    region = src[brace:js_literal_end(src, brace)]
    marks = [(mm.start(), mm.group(1).strip()) for mm in re.finditer(r"//\s*-{6,}\s*(.+)", region)]

    def section_of(key: str) -> str:
        km = re.search(r"(?m)^[ \t]*['\"]?" + re.escape(key) + r"['\"]?\s*:", region)
        pos = km.start() if km else -1
        sec = ""
        for p, name in marks:
            if p < pos:
                sec = name
        return sec
    return section_of


KIOSK_EXAMPLES = [  # (row key, JS expression with L = language)
    ("longDate", "longDate('2026-12-06', L)"),
    ("shortDate", "shortDate('2026-12-06', L)"),
    ("dayRange, one month", "dayRange('2026-12-04', '2026-12-06', L)"),
    ("dayRange, two months", "dayRange('2026-11-30', '2026-12-02', L)"),
    ("birthDate", "birthDate('1988-03-12', L)"),
    ("floorText 1", "floorText(1, L)"),
    ("floorText 3", "floorText(3, L)"),
]


def read_kiosk() -> dict:
    path = SRC / "web/kiosk/strings.js"
    src = path.read_text(encoding="utf-8")
    pick = ", ".join(f"{n}: typeof {n} === 'undefined' ? null : {n}"
                     for n in ("T", "COUNTRY", "ROOM_TYPE", "WD", "WDS", "MO", "MOS"))
    dump = (
        "\n;const __EXAMPLES = " + json.dumps(KIOSK_EXAMPLES) + ";\n"
        "const __ex = {};\n"
        "for (const [__k, __code] of __EXAMPLES) { __ex[__k] = {};\n"
        "  for (const L of ['en', 'de', 'fr', 'it']) {\n"
        "    try { const v = eval(__code); __ex[__k][L] = v == null ? null : String(v); } catch (e) { __ex[__k][L] = null; } } }\n"
        "console.log('\\n@@JSON@@' + JSON.stringify({" + pick + ", examples: __ex}));\n"
    )
    data = run_node(src + dump, path.parent)
    data["section_of"] = js_sections(src, r"const\s+T\s*=\s*\{")
    data["path"] = path
    return data


def read_privacy() -> dict:
    path = SRC / "web/privacy/privacy.js"
    src = path.read_text(encoding="utf-8")
    body = re.sub(r"(?m)^\s*import\b[^;]*;[ \t]*$", "", src)
    m = re.search(r"const\s+T\s*=\s*\{", body)
    if not m:
        raise RuntimeError("privacy.js: no `const T = {` table")
    end = js_literal_end(body, body.index("{", m.start()))
    data = run_node(body[:end] + ";\nconsole.log('\\n@@JSON@@' + JSON.stringify(T));\n", path.parent)
    return {"T": data, "path": path}


# ====================================================================== Python sources (ast, or i18n by path)

def py_literals(path: Path, names) -> dict:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            targets, value = node.targets, node.value
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            targets, value = [node.target], node.value
        else:
            continue
        for t in targets:
            if isinstance(t, ast.Name) and t.id in names:
                try:
                    out[t.id] = ast.literal_eval(value)
                except ValueError:
                    WARN.append(f"{rel(path)}: {t.id} is not a plain literal, skipped")
    missing = [n for n in names if n not in out]
    if missing:
        WARN.append(f"{rel(path)}: not found: {', '.join(missing)}")
    return out


def py_sections(path: Path, name: str) -> dict:
    """key -> the last '# comment' line above it inside the dict literal assigned to `name`."""
    src = path.read_text(encoding="utf-8")
    lines = src.splitlines()
    for node in ast.parse(src).body:
        target = node.targets[0] if isinstance(node, ast.Assign) else getattr(node, "target", None)
        value = getattr(node, "value", None)
        if not (isinstance(target, ast.Name) and target.id == name and isinstance(value, ast.Dict)):
            continue
        comments = []
        for i in range(node.lineno - 1, node.end_lineno):
            cm = re.match(r"\s*#\s*(.+)", lines[i])
            if cm:
                comments.append((i + 1, re.sub(r"^-+\s*", "", cm.group(1)).strip()))
        res = {}
        for k in value.keys:
            if isinstance(k, ast.Constant):
                sec = ""
                for ln, c in comments:
                    if ln < k.lineno:
                        sec = c
                res[k.value] = sec
        return res
    return {}


def load_i18n():
    path = SRC / "hemy/i18n.py"
    try:
        spec = importlib.util.spec_from_file_location("_hemy_i18n_review", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception as e:  # noqa: BLE001 - a half-edited file must not stop the sheet
        WARN.append(f"src/hemy/i18n.py could not be loaded ({e!r}); tables read with ast, code-built labels skipped")
        return None


class I18n:
    """The four tables of i18n.py plus value_label (the real function when the module loads)."""

    def __init__(self):
        self.path = SRC / "hemy/i18n.py"
        self.mod = load_i18n()
        names = ("TEXT", "VALUE_LABELS", "EN_LABELS", "ID_LABELS", "_WEEKDAYS", "_MONTHS")
        if self.mod is not None:
            for n in names:
                setattr(self, n, getattr(self.mod, n, {}))
        else:
            lit = py_literals(self.path, names)
            for n in names:
                setattr(self, n, lit.get(n, {}))

    def label(self, value: str, lang: str) -> str:
        if self.mod is not None:
            return self.mod.value_label(value, lang)
        i = LANGS.index(lang)
        if value in self.ID_LABELS:
            return self.ID_LABELS[value][i]
        if lang == "en":
            return self.EN_LABELS.get(value, value)
        tr = self.VALUE_LABELS.get(value)
        return tr[i - 1] if tr else value


# ====================================================================== groups

KIOSK_SECTION = {
    "common": "Common words and buttons", "attract": "Attract screen (robot idle)", "home": "Home screen",
    "check-in": "Check-in", "ask": "Ask Hemy", "book": "Booking (table, spa, taxi, wake-up call)",
    "check-out": "Check-out", "breakfast": "Breakfast", "lost key": "Lost key",
}
TEXT_SECTION = {
    "": "Question screen: answers and retries",
    "porter 'say' kinds (replay / fallback texts)": "Hemy's messages, lost key and check-in (replay and fallback texts)",
}
CATALOG_TITLE = {
    "minibar": "minibar items", "bar": "bar orders", "restaurant": "restaurant dishes",
    "room_service": "room-service items", "request_kinds": "requests", "hemy_topics": "topics asked at check-in",
    "price_bands": "price per night", "channels": "how the stay was booked", "card_types": "payment method (deposit)",
    "arrival_windows": "arrival time", "special_requests": "special requests",
}


def cap(s: str) -> str:
    return s[:1].upper() + s[1:]


def kiosk_groups(k: dict) -> list[Group]:
    src = rel(k["path"])
    groups: dict[str, Group] = {}
    for key, vals in (k["T"] or {}).items():
        sec = k["section_of"](key)
        title = "Robot screen: " + KIOSK_SECTION.get(sec, cap(sec) or "Other")
        g = groups.setdefault(title, Group(title, src))
        g.rows.append(row4(key, vals))
    return list(groups.values())


def question_groups() -> list[Group]:
    path = SRC / "questions.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    rows, skipped = [], []
    for t in data.get("templates", []):
        if t.get("ask") is False:
            skipped.append(t.get("id"))
            continue
        rows.append(row4(str(t.get("id")), t.get("text") or {}))
    note = "Template wording. Apertus may rephrase a question live; this exact text is used whenever it does not."
    if skipped:
        note += f" Not listed (never asked): {', '.join(skipped)}."
    return [Group("Lost key: the stay questions", rel(path), note, rows)]


def option_groups(i18n: I18n) -> list[Group]:
    cat_path = SRC / "hotel/catalog.yaml"
    catalog = yaml.safe_load(cat_path.read_text(encoding="utf-8")) or {}
    src = f"{rel(cat_path)} + {rel(i18n.path)}"
    out, seen = [], set()
    first = True
    for sec, values in catalog.items():
        if not isinstance(values, list):
            continue
        rows = []
        for v in values:
            v = str(v)
            if v in seen:
                continue
            seen.add(v)
            rows.append(Row(v, {lg: i18n.label(v, lg) for lg in LANGS}))
        if rows:
            note = ("Answer buttons on the lost-key questions. Names with no translation entry are shown "
                    "unchanged in every language.") if first else ""
            first = False
            out.append(Group(f"Lost key: answer options, {CATALOG_TITLE.get(sec, sec.replace('_', ' '))}",
                             src, note, rows))

    sections = py_sections(i18n.path, "ID_LABELS")
    by_sec: dict[str, list] = {}
    for key, vals in i18n.ID_LABELS.items():
        if key in seen:
            continue
        seen.add(key)
        by_sec.setdefault(sections.get(key, ""), []).append(row4(key, vals))
    for sec, rows in by_sec.items():
        out.append(Group(f"Lost key: answer options, {sec or 'other'}", rel(i18n.path), "", rows))
    rest = [Row(v, {lg: i18n.label(v, lg) for lg in LANGS}) for v in i18n.VALUE_LABELS if v not in seen]
    if rest:
        out.append(Group("Lost key: answer options, other labels", rel(i18n.path), "", rest))

    if i18n.mod is not None:
        qpath = SRC / "hemy/questions.py"
        lists = py_literals(qpath, ("CHARGE_COMBOS", "MEALS", "PARTIES"))
        values = [v for v in lists.get("CHARGE_COMBOS", []) if "+" in v]
        values += lists.get("MEALS", []) + lists.get("PARTIES", [])
        rows = [Row(v, {lg: i18n.label(v, lg) for lg in LANGS}) for v in values]
        monday = date(2026, 12, 7)
        for d in (monday + timedelta(days=n) for n in range(7)):
            rows.append(Row(f"date:{d.isoformat()}", {lg: i18n.label(f"date:{d.isoformat()}", lg) for lg in LANGS}))
        m = i18n.mod
        if hasattr(m, "until_text"):
            rows.append(Row("until_text, time only", {lg: m.until_text(datetime(2026, 12, 5, 7, 0), lg, False)
                                                  for lg in LANGS}))
            rows.append(Row("until_text, with date", {lg: m.until_text(datetime(2026, 12, 6, 11, 0), lg, True)
                                                      for lg in LANGS}))
        out.append(Group("Lost key: answer options and times built by code (examples)",
                         f"{rel(i18n.path)} + src/hemy/questions.py",
                         "Combined from the word lists above; the dates and times are sample values.", rows))
    return out


def text_groups(i18n: I18n) -> list[Group]:
    sections = py_sections(i18n.path, "TEXT")
    groups: dict[str, Group] = {}
    for key, vals in i18n.TEXT.items():
        sec = sections.get(key, "")
        title = "Server messages: " + TEXT_SECTION.get(sec, cap(sec))
        g = groups.setdefault(title, Group(title, rel(i18n.path)))
        g.rows.append(row4(key, vals))
    return list(groups.values())


def prompts_groups() -> list[Group]:
    path = SRC / "hemy/prompts.py"
    lit = py_literals(path, ("SAY_TEMPLATES", "SLOT_I18N", "AI_INTRO"))
    out = []
    if lit.get("SAY_TEMPLATES"):
        out.append(Group("Hemy's spoken messages: base wording", rel(path),
                         "SAY_TEMPLATES: Apertus rewrites these live; replay mode and a rejected rewrite show them as "
                         "written. Same situations as the server messages above, with different wording.",
                         [row4(k, v) for k, v in lit["SAY_TEMPLATES"].items()]))
    rows = [row4(k, v) for k, v in (lit.get("SLOT_I18N") or {}).items()]
    if lit.get("AI_INTRO"):
        rows.append(row4("AI_INTRO", lit["AI_INTRO"]))
    if rows:
        out.append(Group("Words filled into questions and messages", rel(path),
                         "Fragments that code puts inside a sentence (they must fit the grammar there).", rows))
    return out


def info_groups() -> list[Group]:
    path = SRC / "hotel/info.yaml"
    info = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    out = []
    ans = info.get("answers") or {}
    if ans:
        out.append(Group("Ask Hemy: ready answers", rel(path),
                         "Used in replay mode and when the model fails.",
                         [row4(k, v) for k, v in ans.items() if isinstance(v, dict)]))
    acts = info.get("action_texts") or {}
    if acts:
        out.append(Group("Ask Hemy: confirming a request", rel(path),
                         "{at} is replaced by the \"at\" fragment (last row) or left out.",
                         [row4(k, v) for k, v in acts.items() if isinstance(v, dict)]))
    epath, cpath = SRC / "hemy/engine.py", SRC / "hemy/config.py"
    rows = [row4(k, v) for k, v in (py_literals(epath, ("_INFO",)).get("_INFO") or {}).items()]
    bw = py_literals(cpath, ("BREAKFAST_WHERE",)).get("BREAKFAST_WHERE")
    if bw:
        rows.append(row4("BREAKFAST_WHERE (config.py)", bw))
    if rows:
        out.append(Group("Ask Hemy: short fallback answers", f"{rel(epath)}, {rel(cpath)}",
                         "A second, shorter set of answers in the engine (when the assistant is not used).", rows))
    return out


def privacy_groups(p: dict) -> list[Group]:
    T = p["T"]
    en = T.get("en") or {}
    rows = []
    for key, v_en in en.items():
        vals = {lg: (T.get(lg) or {}).get(key) for lg in LANGS}
        if isinstance(v_en, str):
            rows.append(row4(key, vals))
        elif isinstance(v_en, list) and v_en and all(isinstance(x, list) for x in v_en):
            parts = ("title", "detail")
            for i, item in enumerate(v_en):
                for j in range(len(item)):
                    def get(lg):
                        try:
                            return vals[lg][i][j]
                        except (TypeError, IndexError, KeyError):
                            return None
                    rows.append(row4(f"{key}[{i + 1}].{parts[j] if j < 2 else j}", {lg: get(lg) for lg in LANGS}))
        elif isinstance(v_en, list) and any(isinstance(x, str) and x != x.strip() for x in v_en):
            # one sentence split around an inserted value (the phone number): shown joined
            rows.append(row4(key, {lg: "".join(map(str, vals[lg])) if isinstance(vals[lg], list) else vals[lg]
                                   for lg in LANGS}))
        elif isinstance(v_en, list):
            for i in range(len(v_en)):
                rows.append(row4(f"{key}[{i + 1}]", {lg: (vals[lg][i] if isinstance(vals[lg], list)
                                                          and i < len(vals[lg]) else None) for lg in LANGS}))
    return [Group("Privacy page (\"Your data\")", rel(p["path"]),
                  "Opened from the robot screen or by scanning a code with a phone.", rows)]


def table_groups(k: dict, i18n: I18n) -> list[Group]:
    src = rel(k["path"])
    out = []
    rows = [row4(c, v) for c, v in (k.get("COUNTRY") or {}).items()]
    if rows:
        out.append(Group("Countries (nationality on the registration form)", src, "", rows))
    rows = [row4(c, v) for c, v in (k.get("ROOM_TYPE") or {}).items()]
    if rows:
        out.append(Group("Room types", src, "", rows))

    rows = []
    WD, WDS, MO, MOS = (k.get(n) or {} for n in ("WD", "WDS", "MO", "MOS"))

    def pair(long_, short_, lg, i):
        try:
            return f"{long_[lg][i]} · {short_[lg][i]}"
        except (KeyError, IndexError, TypeError):
            return None
    if WD:
        for i in (1, 2, 3, 4, 5, 6, 0):  # kiosk tables start on Sunday; listed Monday first
            rows.append(Row(f"weekday {i}", {lg: pair(WD, WDS, lg, i) for lg in LANGS}))
    if MO:
        for i in range(12):
            rows.append(Row(f"month {i + 1}", {lg: pair(MO, MOS, lg, i) for lg in LANGS}))
    note = "Each cell: full name · short form."
    sw, sm = i18n._WEEKDAYS, i18n._MONTHS
    if WD and sw:
        same = all(sw.get(lg) == WD.get(lg, [])[1:] + WD.get(lg, [])[:1] for lg in LANGS) and \
            all(sm.get(lg) == MO.get(lg) for lg in LANGS)
        if same:
            note += " The server's own lists (i18n.py) are identical."
        else:
            note += " The server's own lists (i18n.py) differ: see the extra rows."
            for i in range(7):
                rows.append(Row(f"server weekday {i + 1}", {lg: (sw.get(lg) or [None] * 7)[i] for lg in LANGS}))
            for i in range(12):
                rows.append(Row(f"server month {i + 1}", {lg: (sm.get(lg) or [None] * 12)[i] for lg in LANGS}))
    if rows:
        out.append(Group("Weekdays and months", src, note, rows))
    ex = k.get("examples") or {}
    rows = [row4(key, ex[key]) for key, _ in KIOSK_EXAMPLES if key in ex]
    if rows:
        out.append(Group("Dates and floors as the robot screen writes them (examples)", src,
                         "Sample dates: Sunday 6 December 2026, a stay 4 to 6 December, born 12 March 1988.", rows))
    return out


# ====================================================================== flags

SZ = ("ß", "ẞ")


def has_letters(s: str) -> bool:
    return any(ch.isalpha() for ch in re.sub(r"\{\w+\}", "", s))


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def flag(rows: list[Row]) -> None:
    for r in rows:
        f = {lg: [] for lg in LANGS}
        for lg in LANGS:
            s = r.texts.get(lg)
            if s is None or not s.strip():
                f[lg].append("empty")
        de = r.texts.get("de") or ""
        if any(c in de for c in SZ):
            f["de"].append("sz")
        en = r.texts.get("en")
        if en and has_letters(en):
            for lg in ("de", "fr", "it"):
                s = r.texts.get(lg)
                if s and norm(s) == norm(en):
                    f[lg].append("same")
        r.flags = f


# ====================================================================== HTML

TAG = {"sz": "ß", "empty": "empty", "same": "= EN"}

CSS = r"""
@page {
  size: A4 landscape;
  margin: 10mm 9mm 11mm 9mm;
  @bottom-left { content: "Hemy: texts to check (EN / DE / FR / IT)"; font: 7.5pt "Noto Sans", sans-serif; color: #777; }
  @bottom-right { content: "Page " counter(page) " of " counter(pages); font: 7.5pt "Noto Sans", sans-serif; color: #777; }
}
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { margin: 0; font-family: "Noto Sans", "DejaVu Sans", Arial, sans-serif; font-size: 9.6pt; line-height: 1.32;
       color: #111; }
header { margin: 0 0 3mm; }
h1 { font-size: 13.5pt; line-height: 1.25; margin: 0 0 1.6mm; font-weight: 700; }
.how { margin: 0 0 1.2mm; font-size: 9pt; color: #222; max-width: 255mm; }
.meta { margin: 0; font-size: 7.8pt; color: #666; }
.lg { display: inline-block; padding: 0 1.4mm; border-radius: 1mm; margin-right: .6mm; }
table { width: 100%; border-collapse: collapse; table-layout: fixed; }
col.c-no { width: 11mm; } col.c-ok { width: 22mm; }
thead th { background: #1f2328; color: #fff; text-align: left; font-size: 8.6pt; font-weight: 600;
           padding: 1.4mm 2mm; }
thead th.ok { text-align: center; }
tr.grp th { text-align: left; background: #e9edf1; padding: 2.4mm 2mm 1.4mm; font-size: 10.4pt; font-weight: 700;
            border-top: 1.2pt solid #1f2328; break-after: avoid; }
tr.grp .src { font-weight: 400; color: #5b6570; font-size: 7.4pt; margin-left: 2.5mm;
              font-family: "Noto Sans Mono", monospace; }
tr.grp .note { display: block; font-weight: 400; font-size: 8pt; color: #3d4650; margin-top: .4mm; }
tr.r, tr.grp { break-inside: avoid; }
tr.grp { break-after: avoid; }
tbody.lead { break-inside: avoid; }
tr.r td { border-bottom: .4pt solid #b9c0c7; padding: 1.05mm 2mm 1.15mm; vertical-align: top;
          overflow-wrap: break-word; }
tr.r td + td { border-left: .3pt solid #dde2e6; }
td.no { font-weight: 700; padding-left: 1.6mm !important; padding-right: 1mm !important; }
.key { float: right; max-width: 42%; margin: .5mm 0 0 2mm; font-family: "Noto Sans Mono", monospace;
       font-size: 6pt; line-height: 1.3; color: #8a939c; text-align: right; overflow-wrap: anywhere; }
td.ok { border-left: .8pt solid #6b737b !important; }
.ph { font-family: "Noto Sans Mono", monospace; font-size: 8pt; background: #e6eaef; color: #2b4a6b;
      padding: 0 .5mm; border-radius: .8mm; white-space: nowrap; }
.nl { color: #8a939c; font-size: 8pt; }
.szc { background: #f5a3a3; border-radius: .6mm; padding: 0 .3mm; }
.missing { color: #8a6d00; font-style: italic; }
td.f-sz, .lg.f-sz { background: #ffe1e1; }
td.f-empty, .lg.f-empty { background: #fff0b3; }
td.f-same, .lg.f-same { background: #e1ebfa; }
.tag { float: right; margin: 0 0 .4mm 1.2mm; padding: 0 .8mm; border: .5pt solid #6a2a2a; border-radius: .8mm;
       font-size: 6.4pt; font-weight: 700; line-height: 1.5; color: #6a2a2a; background: rgba(255,255,255,.7); }
"""


def esc_key(key: str) -> str:
    e = html.escape(key)
    return re.sub(r"([_:.+|/\-·(])", r"\1<wbr>", e)


def cell(text: str | None, lang: str, flags: list[str], key: str = "") -> str:
    cls = f' class="f-{flags[0]}"' if flags else ""
    tags = "".join(f'<span class="tag">{TAG[f]}</span>' for f in flags)
    if key:
        tags += f'<span class="key" title="source key">{esc_key(key)}</span>'
    if text is None:
        body = '<span class="missing">(missing)</span>'
    elif not text.strip():
        body = '<span class="missing">(empty)</span>'
    else:
        body = html.escape(text, quote=False)
        body = re.sub(r"\{(\w+)\}", r'<span class="ph">{\1}</span>', body)
        body = body.replace("\n", '<span class="nl"> ↵</span><br>')
        if lang == "de":
            body = re.sub("([ßẞ])", r'<span class="szc">\1</span>', body)
    return f'<td lang="{lang}"{cls}>{tags}{body}</td>'


def render(groups: list[Group], sources: list[str]) -> str:
    n_rows = sum(len(g.rows) for g in groups)
    built = datetime.now().strftime("%-d %b %Y, %H:%M")
    out = [
        "<!doctype html>", '<html lang="en"><head><meta charset="utf-8">',
        "<title>Hemy: texts to check (EN / DE / FR / IT)</title>", f"<style>{CSS}</style></head><body>",
        "<header>",
        "<h1>Hemy: texts to check. Mark anything that sounds wrong or odd. "
        "Swiss spelling in German (ss, no sharp s).</h1>",
        '<p class="how">Write <b>OK</b> or your fix in the right-hand column. Name a text by row and language, '
        "for example <b>“row 37, German”</b>. "
        '<span class="ph">{room}</span> marks a value the system fills in: keep it as it is. '
        '<span class="nl">↵</span> is a forced line break. Highlighted cells were flagged automatically: '
        '<span class="lg f-sz">ß</span> German with a sharp s, '
        '<span class="lg f-empty">empty</span> text missing, '
        '<span class="lg f-same">= EN</span> same as the English (maybe not translated; names and brands are fine).</p>',
        f'<p class="meta">{n_rows} rows in {len(groups)} groups, built {built} from: '
        + ", ".join(html.escape(s) for s in sources) + ".</p>",
        "</header>",
        '<table><colgroup><col class="c-no"><col><col><col><col><col class="c-ok"></colgroup>',
        "<thead><tr><th>Row</th>" + "".join(f"<th>{LANG_HEAD[lg]}</th>" for lg in LANGS)
        + '<th class="ok">OK / fix</th></tr></thead>',
    ]
    for g in groups:
        note = f'<span class="note">{html.escape(g.note)}</span>' if g.note else ""
        out.append(f'<tbody class="lead"><tr class="grp"><th colspan="6">{html.escape(g.title)}'
                   f'<span class="src">{html.escape(g.source)}</span>{note}</th></tr>')
        for i, r in enumerate(g.rows):
            if i == 1:
                out.append("</tbody><tbody>")
            out.append(f'<tr class="r"><td class="no">{r.no}</td>'
                       + "".join(cell(r.texts.get(lg), lg, r.flags.get(lg, []), r.key if lg == "en" else "")
                                 for lg in LANGS)
                       + '<td class="ok"></td></tr>')
        out.append("</tbody>")
    out.append("</table></body></html>")
    return "\n".join(out)


def make_pdf() -> None:
    exe = shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome")
    if not exe:
        sys.exit("chromium not found: the HTML is written, make the PDF by printing it")
    with tempfile.TemporaryDirectory(prefix="hemy-review-") as profile:  # never touch a running browser's profile
        cmd = [exe, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-pdf-header-footer",
               f"--user-data-dir={profile}", f"--print-to-pdf={OUT_PDF}", OUT_HTML.as_uri()]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if r.returncode != 0 or not OUT_PDF.exists():
        sys.exit(f"chromium failed:\n{r.stderr[-2000:]}")


# ====================================================================== main

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--no-pdf", action="store_true", help="write the HTML only")
    args = ap.parse_args()

    kiosk = read_kiosk()
    privacy = read_privacy()
    i18n = I18n()
    groups = (kiosk_groups(kiosk) + question_groups() + option_groups(i18n) + text_groups(i18n)
              + prompts_groups() + info_groups() + privacy_groups(privacy) + table_groups(kiosk, i18n))
    groups = [g for g in groups if g.rows]
    n = 0
    for g in groups:
        flag(g.rows)
        for r in g.rows:
            n += 1
            r.no = n
    sources = sorted({part.strip() for g in groups for part in re.split(r"[,+]", g.source)})
    OUT_HTML.write_text(render(groups, sources), encoding="utf-8")
    if not args.no_pdf:
        make_pdf()

    print(f"rows: {n}  groups: {len(groups)}")
    print(f"html: {OUT_HTML}")
    if not args.no_pdf:
        print(f"pdf:  {OUT_PDF}")
    for kind, label in (("sz", "sharp s in German"), ("empty", "empty or missing"), ("same", "identical to English")):
        hits = []
        for g in groups:
            for r in g.rows:
                lgs = [lg.upper() for lg in LANGS if kind in r.flags.get(lg, [])]
                if lgs:
                    hits.append(f"{r.no}" + ("" if lgs == ["DE", "FR", "IT"] else " " + "/".join(lgs)))
        print(f"{label} ({len(hits)} rows): " + (", ".join(hits) if hits else "none"))
    for w in WARN:
        print("warning:", w)


if __name__ == "__main__":
    main()
