#!/usr/bin/env python3
"""Turn the (bound) technical report into one print-ready HTML file for Chromium.

    .venv/bin/python src/tools/report/md_to_html.py technical_report.bound.md out.html [--css report.css]

- python-markdown with tables, fenced code, sane lists, smart quotes, attr_list and md_in_html.
- An image alone in a paragraph, followed by an italic paragraph that starts with "Figure N.",
  becomes <figure> with that caption. An italic paragraph that starts with "Table N." right
  before a table becomes the table's <caption>.
- Everything after the "References" heading is wrapped in <div class="refs"> (smaller type).
- <base href> points at the folder of the Markdown file, so relative image paths keep working.
- The stylesheet is inlined. Fonts come from the system, plus the repository's own
  src/web/shared/fonts/ (Instrument Sans, Archivo), referenced by absolute file URL.
Needs the "markdown" package (build_pdf.sh installs it into .venv with uv if it is missing).
"""
from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path

import markdown

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FONTS = ROOT / "src" / "web" / "shared" / "fonts"


def convert(md_text: str, base_dir: Path, css: str, title: str) -> str:
    md = markdown.Markdown(
        extensions=["tables", "fenced_code", "sane_lists", "smarty", "attr_list", "md_in_html", "toc"],
        extension_configs={"toc": {"permalink": False}},
        output_format="html",
    )
    body = md.convert(md_text)

    # Figure N: image paragraph + italic caption paragraph -> <figure>
    body = re.sub(
        r"<p>\s*(<img [^>]+>)\s*</p>\s*<p>\s*<em>((?:Figure|Fig\.) \d+\..*?)</em>\s*</p>",
        r'<figure>\1<figcaption>\2</figcaption></figure>', body, flags=re.S)
    # lone images still get a figure box
    body = re.sub(r"<p>\s*(<img [^>]+>)\s*</p>", r"<figure>\1</figure>", body)
    # Table N: italic caption paragraph right before a table -> <caption>
    body = re.sub(r"<p>\s*<em>(Table \d+\..*?)</em>\s*</p>\s*<table>", r"<table><caption>\1</caption>",
                  body, flags=re.S)
    # wrap the references section
    m = re.search(r'<h2 id="references">', body)
    if m:
        body = body[:m.start()] + '<section class="refs">' + body[m.start():] + "</section>"
    # wrap the license section (small)
    body = re.sub(r'(<h2 id="license">.*?)(?=<section class="refs">|<h2 |$)', r'<section class="license">\1</section>',
                  body, count=1, flags=re.S)
    # the metadata list right after the title
    body = re.sub(r"(</h1>\s*)<ul>", r'\1<ul class="meta">', body, count=1)

    font_css = ""
    for fam, f in (("Instrument Sans", "InstrumentSans-var-latin.woff2"), ("Archivo", "Archivo-var-latin.woff2")):
        p = FONTS / f
        if p.is_file():
            font_css += (f"@font-face {{ font-family: '{fam}'; src: url('{p.as_uri()}') format('woff2'); "
                         "font-weight: 100 900; font-stretch: 62% 125%; }\n")
    base = base_dir.resolve().as_uri().rstrip("/") + "/"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<base href="{html.escape(base)}">
<title>{html.escape(title)}</title>
<style>
{font_css}{css}
</style>
</head>
<body>
<main>
{body}
</main>
</body>
</html>
"""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Markdown report -> print HTML")
    ap.add_argument("src", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--css", type=Path, default=HERE / "report.css")
    ap.add_argument("--base", type=Path, help="folder that relative links resolve against (default: the Markdown "
                                              "file's folder)")
    a = ap.parse_args(argv)
    text = a.src.read_text(encoding="utf-8")
    m = re.search(r"^#\s+(.+)$", text, re.M)
    title = re.sub(r"[`*_]", "", m.group(1)).strip() if m else a.src.stem
    out = convert(text, a.base or a.src.parent, a.css.read_text(encoding="utf-8"), title)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(out, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
