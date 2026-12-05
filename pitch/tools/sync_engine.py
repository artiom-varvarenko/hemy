#!/usr/bin/env python3
"""Read Hemy's scoring rules from the code and write them where the stage deck can read them.

    src/hemy/config.py     FULL_AT, LIMITED_AT, HUMAN_AT, WEIGHT_CAP, MAX_QUESTIONS, SESSIONS_PER_ROOM_NIGHT, ...
    src/hemy/questions.py  weights(): right = min(WEIGHT_CAP, max(0, log2(p_guest / p_str))),
                                      wrong = min(0, log2((1 - p_guest) / (1 - p_str)))
 -> src/web/stage/assets/engine-rules.json

The constants are read with the ast module (the code is not imported, so nothing in it runs). The weight formula is
checked against the two expressions the slides compute; if it changed, "formula_matches" is false and the slides say
so instead of showing a calculation that no longer matches the product. Settings that the night pass may add
(HEMY_EXTRA_QUESTIONS, HEMY_FULL_NEEDS_STAY_FACT, ...) are recorded with their default when the code has them.

Usage: pitch/tools/sync_engine.py [--src DIR] [--out FILE]      (defaults: hemy/src, hemy/src/web/stage/assets/...)
"""
import ast
import datetime
import hashlib
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HEMY = os.path.dirname(os.path.dirname(HERE))
CONSTS = ["FULL_AT", "LIMITED_AT", "HUMAN_AT", "WEIGHT_CAP", "MAX_QUESTIONS", "SESSIONS_PER_ROOM_NIGHT",
          "GLOBAL_FAILED_LOCK", "LIMITED_UNTIL", "CHECKOUT_TIME", "P_STRANGER_MAX"]
SETTINGS = ["HEMY_EXTRA_QUESTIONS", "HEMY_FULL_NEEDS_STAY_FACT", "HEMY_KEY_NEEDS_STAY_FACT", "HEMY_SCHEDULE_AT_BITS",
            "HEMY_NIGHT_CALL", "HEMY_REMARKS"]


def safe_eval(node, env):
    """Numbers, strings, + - * / ** and math.log2/log10/log on them; names already read. Anything else: None."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float, str)):
        return node.value
    if isinstance(node, ast.Name):
        return env.get(node.id)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        v = safe_eval(node.operand, env)
        return None if not isinstance(v, (int, float)) else (-v if isinstance(node.op, ast.USub) else v)
    if isinstance(node, ast.BinOp):
        a, b = safe_eval(node.left, env), safe_eval(node.right, env)
        if not isinstance(a, (int, float)) or not isinstance(b, (int, float)):
            return None
        ops = {ast.Add: lambda: a + b, ast.Sub: lambda: a - b, ast.Mult: lambda: a * b, ast.Div: lambda: a / b, ast.Pow: lambda: a ** b}
        f = ops.get(type(node.op))
        return f() if f else None
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) \
            and node.func.value.id == "math" and node.func.attr in ("log2", "log10", "log") and len(node.args) == 1:
        v = safe_eval(node.args[0], env)
        return getattr(math, node.func.attr)(v) if isinstance(v, (int, float)) and v > 0 else None
    return None


def read_consts(path):
    tree = ast.parse(open(path, encoding="utf-8").read(), path)
    env, src = {}, {}
    text = open(path, encoding="utf-8").read().splitlines()
    for node in tree.body:
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) and node.value else []
        for t in targets:
            if isinstance(t, ast.Name):
                v = safe_eval(node.value, env)
                if v is not None:
                    env[t.id] = v
                    src[t.id] = "%s:%d  %s" % (os.path.relpath(path, HEMY), node.lineno, text[node.lineno - 1].strip())
    return env, src


def read_settings(paths):
    out = {}
    for p in paths:
        if not os.path.exists(p):
            continue
        s = open(p, encoding="utf-8").read()
        for name in SETTINGS:
            if name in out:
                continue
            m = re.search(r'["\']%s["\']\s*,\s*["\']?([\w.\-|]+)' % name, s)
            if m:
                out[name] = {"default": m.group(1), "where": os.path.relpath(p, HEMY)}
            elif name in s:
                out[name] = {"default": None, "where": os.path.relpath(p, HEMY)}
    return out


def weights_source(path):
    s = open(path, encoding="utf-8").read()
    tree = ast.parse(s, path)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "weights":
            seg = ast.get_source_segment(s, node) or ""
            norm = re.sub(r"\s+", "", seg)
            ok = ("min(WEIGHT_CAP,max(0.0,math.log2(p_guest/p_str)))" in norm
                  and "min(0.0,math.log2((1-p_guest)/(1-p_str)))" in norm)
            return seg, ok, node.lineno
    return "", False, None


def sha16(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()[:16]


def main(argv):
    src = os.path.join(HEMY, "src")
    out = os.path.join(HEMY, "src", "web", "stage", "assets", "engine-rules.json")
    i = 0
    while i < len(argv):
        if argv[i] == "--src":
            src = argv[i + 1]; i += 2
        elif argv[i] == "--out":
            out = argv[i + 1]; i += 2
        else:
            print(__doc__); return 2
    cfg = os.path.join(src, "hemy", "config.py")
    qpy = os.path.join(src, "hemy", "questions.py")
    env, where = read_consts(cfg)
    qenv, qwhere = read_consts(qpy)
    for k in ("P_STRANGER_MAX",):
        if k in qenv and k not in env:
            env[k], where[k] = qenv[k], qwhere[k]
    seg, ok, line = weights_source(qpy)
    missing = [k for k in CONSTS[:5] if not isinstance(env.get(k), (int, float))]
    rules = {
        "generated_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "made_by": "pitch/tools/sync_engine.py (read with ast, nothing imported)",
        "source": {"config.py": sha16(cfg), "questions.py": sha16(qpy)},
        "bits": {"full": env.get("FULL_AT"), "limited": env.get("LIMITED_AT"), "human": env.get("HUMAN_AT"), "cap": env.get("WEIGHT_CAP")},
        "max_questions": env.get("MAX_QUESTIONS"),
        "sessions_per_room_night": env.get("SESSIONS_PER_ROOM_NIGHT"),
        "global_failed_lock": env.get("GLOBAL_FAILED_LOCK"),
        "limited_until": env.get("LIMITED_UNTIL"),
        "checkout_time": env.get("CHECKOUT_TIME"),
        "p_stranger_max": env.get("P_STRANGER_MAX"),
        "weights": {
            "right": "min(WEIGHT_CAP, max(0, log2(p_guest / p_stranger)))",
            "wrong": "min(0, log2((1 - p_guest) / (1 - p_stranger)))",
            "dont_know": "0",
            "formula_matches": ok,
            "where": "src/hemy/questions.py:%s weights()" % line,
        },
        "settings": read_settings([cfg, os.path.join(src, "hemy", "engine.py")]),
        "where": {k: where[k] for k in CONSTS if k in where},
        "missing": missing,
    }
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(rules, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, out)
    b = rules["bits"]
    print("engine rules: full %.2f, limited %.2f, human %.2f, cap %.2f bits, max %s questions, formula %s -> %s"
          % (b["full"] or float("nan"), b["limited"] or float("nan"), b["human"] or float("nan"), b["cap"] or float("nan"),
             rules["max_questions"], "matches" if ok else "CHANGED", os.path.relpath(out, HEMY)))
    if missing:
        print("warning: not found in config.py:", ", ".join(missing), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
