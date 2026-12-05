#!/usr/bin/env python3
"""Run one evaluation tool with some of its module constants replaced (evaluation role, Sat 5 Dec 2026).

Why: the live tools hard-code their port (8032, 8034) and write their write-up to docs/eval/<section>.md. On Saturday
morning the evaluation may use only ports 8096 and 8097 and may not write docs/eval/. Rather than edit the tools,
this loads a tool as a module (as the checkers do), replaces the named constants, and calls its main() with the
remaining arguments. Nothing else in the tool changes; the replacements are printed and written next to the output.

    cd src && ../.venv/bin/python tools/eval/sat_run.py language_latency \
        --set PORT=8096 --set RESULT_MD=data/eval/language_latency/language_latency.md -- --seed 34 --write

A value that looks like an int becomes an int; anything else becomes a Path (relative paths are taken from src/).
Only constants that already exist in the module can be set (a typo stops the run before anything happens).

Check: ../.venv/bin/python tools/eval/sat_run.py --self-check   (loads every tool, sets nothing, calls nothing)
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

SRC = Path(__file__).resolve().parents[2]
TOOLS = SRC / "tools" / "eval"
KNOWN = ("language_latency", "alone_vs_code", "redteam", "check_language_latency", "check_alone_vs_code",
         "check_redteam", "check_simulation", "simulate", "editor_recount", "merge_results")


def load(name: str):
    path = TOOLS / f"{name}.py"
    mod_name = f"{name}_sat"
    spec = importlib.util.spec_from_file_location(mod_name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod          # forked workers and dataclasses find the module by name
    spec.loader.exec_module(mod)
    return mod


def value(text: str):
    try:
        return int(text)
    except ValueError:
        p = Path(text)
        return p if p.is_absolute() else (SRC / p).resolve()


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--self-check":
        bad = 0
        for name in KNOWN:
            try:
                load(name)
                print(f"ok   {name}")
            except SystemExit as e:  # a tool that exits on import is a failure of this check
                bad += 1
                print(f"FAIL {name}: exit {e.code}")
            except Exception as e:  # noqa: BLE001
                bad += 1
                print(f"FAIL {name}: {e!r}")
        return 1 if bad else 0
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    name, rest = argv[0], argv[1:]
    sets, tool_args = [], []
    if "--" in rest:
        i = rest.index("--")
        head, tool_args = rest[:i], rest[i + 1:]
    else:
        head = rest
    it = iter(head)
    for tok in it:
        if tok != "--set":
            raise SystemExit(f"unexpected argument {tok!r} (use --set NAME=VALUE ... -- TOOL ARGS)")
        sets.append(next(it))
    mod = load(name)
    done = {}
    for kv in sets:
        k, v = kv.split("=", 1)
        if not hasattr(mod, k):
            raise SystemExit(f"{name} has no constant {k}")
        old = getattr(mod, k)
        setattr(mod, k, value(v))
        done[k] = {"was": str(old), "now": str(getattr(mod, k))}
    stamp = datetime.now().astimezone().isoformat(timespec="seconds")
    print(json.dumps({"tool": name, "set": done, "args": tool_args, "at": stamp}, indent=1), flush=True)
    log = SRC / "data" / "eval" / "sat" / "sat_run.log.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"tool": name, "set": done, "args": tool_args, "at": stamp}) + "\n")
    sys.argv = [str(TOOLS / f"{name}.py")] + tool_args
    import inspect
    fn = mod.main
    rc = fn(tool_args) if inspect.signature(fn).parameters else fn()   # main(argv=None) or main()
    return int(rc or 0)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
