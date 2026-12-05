#!/usr/bin/env python3
"""Check one extra screen language against the sources: tools/i18n/check.py es

Errors (exit 1): a missing or extra key, a different set of {placeholders}, a text that is not a string.
Warnings: a different number of hand-set line breaks, a text much longer than the English and German ones.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SLOT = re.compile(r"\{(\w*)\}")
errors, warnings = [], []


def leaf(path, src, got):
    """src: the English text (and German, or None); got: the translation."""
    en, de = src
    if not isinstance(got, str) or not got.strip():
        errors.append(f"{path}: not a text")
        return
    if sorted(SLOT.findall(en)) != sorted(SLOT.findall(got)):
        errors.append(f"{path}: placeholders differ: {SLOT.findall(en)} -> {SLOT.findall(got)}")
    if en.count("\n") != got.count("\n"):
        warnings.append(f"{path}: {en.count(chr(10))} line break(s) in English, {got.count(chr(10))} here")
    room = max(len(en), len(de or "")) * 1.25 + 6
    if len(got) > room:
        warnings.append(f"{path}: long ({len(got)} characters, English {len(en)}, German {len(de or '')}): {got!r}")


def walk(path, src, got):
    if isinstance(src, dict) and set(src) == {"en", "de"}:
        leaf(path, (src["en"], src["de"]), got)
    elif isinstance(src, dict):
        if not isinstance(got, dict):
            errors.append(f"{path}: must be an object")
            return
        for k in src:
            if k not in got:
                errors.append(f"{path}.{k}: missing")
            else:
                walk(f"{path}.{k}", src[k], got[k])
        for k in got:
            if k not in src:
                errors.append(f"{path}.{k}: not in the source")
    elif isinstance(src, list):
        if not isinstance(got, list) or len(got) != len(src):
            errors.append(f"{path}: must be a list of {len(src)}")
            return
        for n, (a, b) in enumerate(zip(src, got)):
            walk(f"{path}[{n}]", a, b)
    else:
        leaf(path, (src, None), got)


def main(lang):
    for name in ("kiosk", "server", "ask"):
        f = HERE / f"{name}.{lang}.json"
        if not f.exists():
            print(f"{f.name}: not there yet")
            continue
        src = json.loads((HERE / f"source.{name}.json").read_text(encoding="utf-8"))
        try:
            got = json.loads(f.read_text(encoding="utf-8"))
        except ValueError as e:
            errors.append(f"{f.name}: not valid JSON: {e}")
            continue
        walk(name, src, got)
    for w in warnings:
        print("warning:", w)
    for e in errors:
        print("ERROR:", e)
    print(f"{lang}: {len(errors)} error(s), {len(warnings)} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
