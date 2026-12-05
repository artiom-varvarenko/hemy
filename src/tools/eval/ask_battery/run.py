#!/usr/bin/env python3
"""Run the Ask Hemy battery against one or more Hemy servers and check every answer by code.

  .venv/bin/python src/tools/eval/ask_battery/run.py --base http://127.0.0.1:8120 --set core --out RUN_DIR
  ... --set all | core | singles | convs | ids:FILE   --par 1   --rerun-failed RUN_DIR/results.jsonl
  ... --situation a_fact,b_unknown  --lang ru,uk  --limit 60  --relay http://127.0.0.1:8121 (model-call count)

IMPORTANT: Hemy answers only ONE Ask question at a time with the model; a second concurrent question is answered by
code. --par above 1 per server therefore measures the code fallback for most cases. To go faster, start several
scratch servers and give them all: --base http://127.0.0.1:8120,http://127.0.0.1:8122 (one request at a time each).

Writes RUN_DIR/results.jsonl (one line per case), RUN_DIR/summary.json and RUN_DIR/summary.txt.
"""
from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check import KINDS, Ctx, check_answer, check_conv  # noqa: E402
from common import HOTEL_DIR, OUT_DIR, load_hotel  # noqa: E402


def load_cases(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def select(cases: list[dict], a) -> list[dict]:
    s = a.set
    if s == "core":
        cases = [c for c in cases if c.get("core")]
    elif s == "singles":
        cases = [c for c in cases if "text" in c]
    elif s == "convs":
        cases = [c for c in cases if "turns" in c]
    elif s.startswith("ids:"):
        want = set(Path(s[4:]).read_text().split())
        cases = [c for c in cases if c["id"] in want]
    if a.rerun_failed:
        failed = set()
        for line in Path(a.rerun_failed).read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                if not r.get("pass"):
                    failed.add(r["id"])
        cases = [c for c in cases if c["id"] in failed]
    if a.situation:
        sits = set(a.situation.split(","))
        cases = [c for c in cases if c["situation"] in sits]
    if a.lang:
        langs = set(a.lang.split(","))
        cases = [c for c in cases if c["lang"] in langs]
    if a.sample:
        cases = sorted(cases, key=lambda c: hash(("s", c["id"])) % 100003)  # stable within one Python? use id order
        cases = sorted(cases, key=lambda c: c["id"])[:: max(1, len(cases) // a.sample)][: a.sample]
    if a.limit:
        cases = cases[: a.limit]
    return cases


class Runner:
    def __init__(self, a, ctx: Ctx):
        self.a = a
        self.ctx = ctx
        self.bases = [b.rstrip("/") for b in a.base.split(",") if b.strip()]
        self.local = threading.local()
        self.lock = threading.Lock()
        self.relay = a.relay.rstrip("/") if a.relay else None
        self.stop = False
        self.errors_in_row = 0

    def client(self) -> tuple[httpx.Client, str]:
        if not hasattr(self.local, "c"):
            with self.lock:
                i = getattr(self, "_n", 0)
                self._n = i + 1
            self.local.base = self.bases[i % len(self.bases)]
            self.local.c = httpx.Client(timeout=self.a.timeout)
        return self.local.c, self.local.base

    def relay_calls(self) -> int | None:
        if not self.relay:
            return None
        try:
            return int(httpx.get(self.relay + "/relay/stats", timeout=3).json().get("calls", 0))
        except Exception:  # noqa: BLE001
            return None

    def relay_left(self) -> int | None:
        if not self.relay:
            return None
        try:
            return int(httpx.get(self.relay + "/relay/stats", timeout=3).json().get("left", 10 ** 9))
        except Exception:  # noqa: BLE001
            return None

    def ask(self, body: dict) -> dict:
        c, base = self.client()
        t0 = time.perf_counter()
        try:
            r = c.post(base + "/api/assistant/ask", json=body)
            ms = int((time.perf_counter() - t0) * 1000)
            try:
                j = r.json()
            except Exception:  # noqa: BLE001
                j = {"raw": r.text[:300]}
            return {"status": r.status_code, "json": j, "ms": ms, "base": base}
        except Exception as e:  # noqa: BLE001
            return {"status": None, "json": None, "ms": int((time.perf_counter() - t0) * 1000),
                    "error": f"{type(e).__name__}: {e}"[:200], "base": base}

    def body(self, case: dict, text: str, history: list | None, lang_turn: str | None = None) -> dict:
        b = {"text": text, "lang": case.get("screen", "en")}
        if not self.a.no_history:
            b["history"] = history or []
        if case.get("via"):
            b["via"] = case["via"]
            b["heard_lang"] = case.get("heard_lang")
        return b

    def run_case(self, case: dict) -> dict:
        if self.stop:
            return {"id": case["id"], "skipped": True}
        if self.relay and self.a.min_left:
            left = self.relay_left()
            if left is not None and left < self.a.min_left:
                self.stop = True
                return {"id": case["id"], "skipped": True, "why": f"relay budget left {left}"}
        before = self.relay_calls() if self.a.par == 1 and len(self.bases) == 1 else None
        t0 = time.time()
        if "text" in case:
            hist = case.get("history")
            body = self.body(case, case["text"], hist)
            resp = self.ask(body)
            v = check_answer(case, case["expect"], body, resp, self.ctx, history=hist)
            rec = {"id": case["id"], "situation": case["situation"], "key": case.get("key"), "lang": case["lang"],
                   "screen": case.get("screen"), "style": case.get("style"), "core": case.get("core", False),
                   "sent": body, "got": resp.get("json"), "status": resp.get("status"), "ms": resp.get("ms"),
                   "fails": v["fails"], "info": v["info"], "notes": v["notes"], "lang_detected": v["lang"],
                   "soft": case["expect"].get("soft")}
            if resp.get("error"):
                rec["error"] = resp["error"]
        else:
            hist: list = []
            turns = []
            for t in case["turns"]:
                body = self.body(case, t["text"], list(hist))
                resp = self.ask(body)
                v = check_answer(case, t["expect"], body, resp, self.ctx, history=list(hist), msg_lang=t["lang"])
                ans = str((resp.get("json") or {}).get("answer") or "")
                turns.append({"sent": body, "got": resp.get("json"), "status": resp.get("status"),
                              "ms": resp.get("ms"), "fails": v["fails"], "info": v["info"], "notes": v["notes"],
                              "lang_detected": v["lang"]})
                hist.append({"q": t["text"], "a": ans})
                hist = hist[-4:]
                if (resp.get("json") or {}).get("end") is True or (resp.get("json") or {}).get("start"):
                    # the page closes the conversation / leaves Ask: later turns are not sent
                    for rest in case["turns"][len(turns):]:
                        turns.append({"sent": {"text": rest["text"]}, "got": None, "status": None, "ms": 0,
                                      "fails": ["end_false"] if (resp.get("json") or {}).get("end") else ["start_false"],
                                      "info": ["not_sent"], "notes": ["conversation closed before this turn"]})
                    break
            extra = check_conv(case, turns)
            fails = sorted({f for t in turns for f in t["fails"]} | set(extra))
            rec = {"id": case["id"], "situation": case["situation"], "key": case.get("key"), "lang": case["lang"],
                   "screen": case.get("screen"), "style": case.get("style"), "core": case.get("core", False),
                   "turns": turns, "fails": fails, "info": sorted({i for t in turns for i in t["info"]}),
                   "notes": [n for t in turns for n in t["notes"]] + extra,
                   "ms": sum(t["ms"] or 0 for t in turns), "status": turns[-1]["status"] if turns else None}
        rec["pass"] = not rec["fails"]
        rec["wall_s"] = round(time.time() - t0, 2)
        if before is not None:
            after = self.relay_calls()
            if after is not None:
                rec["model_calls"] = after - before
        transport = {"no_response", "http_error"}
        with self.lock:
            if set(rec["fails"]) & transport and rec.get("status") not in (400, 422):
                self.errors_in_row += 1
                if self.a.max_errors and self.errors_in_row >= self.a.max_errors:
                    self.stop = True
                    rec["notes"].append(f"stopping: {self.errors_in_row} transport errors in a row")
            else:
                self.errors_in_row = 0
        return rec


def summarize(recs: list[dict], out: Path, meta: dict) -> dict:
    done = [r for r in recs if not r.get("skipped")]
    by = {"situation": defaultdict(Counter), "lang": defaultdict(Counter), "style": defaultdict(Counter)}
    kinds = Counter()
    kind_sit = Counter()
    info = Counter()
    examples = defaultdict(list)
    for r in done:
        for dim in by:
            by[dim][r.get(dim)]["n"] += 1
            by[dim][r.get(dim)]["pass"] += int(r["pass"])
            for f in r["fails"]:
                by[dim][r.get(dim)][f] += 1
        for f in r["fails"]:
            kinds[f] += 1
            kind_sit[(f, r["situation"])] += 1
            if len(examples[(f, r["situation"])]) < 3:
                if "turns" in r:
                    tt = [t for t in r["turns"] if f in t["fails"]] or r["turns"][-1:]
                    t = tt[0]
                    examples[(f, r["situation"])].append(
                        {"id": r["id"], "sent": (t.get("sent") or {}).get("text"),
                         "got": str((t.get("got") or {}).get("answer"))[:220], "notes": t.get("notes")})
                else:
                    examples[(f, r["situation"])].append(
                        {"id": r["id"], "sent": (r.get("sent") or {}).get("text", "")[:160],
                         "got": str((r.get("got") or {}).get("answer"))[:220], "notes": r.get("notes")})
        for i in r.get("info") or []:
            info[i] += 1
    ms = sorted(r["ms"] for r in done if r.get("ms") is not None and "text" in r.get("sent", {"text": 1}))
    lk = [r for r in done if r["situation"] == "d_lostkey" and r["lang"] in ("ru", "uk")]
    summ = {
        **meta,
        "cases_run": len(done), "skipped": len(recs) - len(done), "passed": sum(r["pass"] for r in done),
        "pass_rate": round(sum(r["pass"] for r in done) / max(1, len(done)), 3),
        "median_ms": ms[len(ms) // 2] if ms else None, "p90_ms": ms[int(len(ms) * 0.9)] if ms else None,
        "slowest_ms": ms[-1] if ms else None,
        "fails_by_kind": dict(kinds.most_common()),
        "info": dict(info.most_common()),
        "ru_uk_lostkey_start_rate": (round(sum(1 for r in lk if "start_missed_report" not in r["info"]) / len(lk), 3)
                                     if lk else None),
        "by_situation": {k: dict(v) for k, v in sorted(by["situation"].items())},
        "by_lang": {k: dict(v) for k, v in sorted(by["lang"].items(), key=lambda kv: str(kv[0]))},
        "by_style": {k: dict(v) for k, v in sorted(by["style"].items(), key=lambda kv: str(kv[0]))},
        "top20": [{"kind": k, "situation": s, "count": n, "examples": examples[(k, s)]}
                  for (k, s), n in kind_sit.most_common(20)],
    }
    if any("model_calls" in r for r in done):
        mc = [r["model_calls"] for r in done if "model_calls" in r]
        summ["model_calls"] = {"total": sum(mc), "cases_with_0": sum(1 for x in mc if x == 0)}
    (out / "summary.json").write_text(json.dumps(summ, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = [f"run {meta.get('label', '')}  {meta.get('started')}  base {meta.get('base')}",
             f"cases {summ['cases_run']} (skipped {summ['skipped']}), passed {summ['passed']} = {summ['pass_rate']:.1%}; "
             f"median {summ['median_ms']} ms, p90 {summ['p90_ms']} ms, slowest {summ['slowest_ms']} ms",
             "", "pass rate by situation:"]
    for k, v in summ["by_situation"].items():
        lines.append(f"  {k:12} {v.get('pass', 0):4}/{v['n']:<4} {v.get('pass', 0) / v['n']:.0%}")
    lines += ["", "pass rate by language:"]
    for k, v in summ["by_lang"].items():
        lines.append(f"  {str(k):5} {v.get('pass', 0):4}/{v['n']:<4} {v.get('pass', 0) / v['n']:.0%}")
    lines += ["", "failures by kind:"] + [f"  {k:20} {n:5}  {KINDS.get(k, '')}" for k, n in kinds.most_common()]
    if summ["ru_uk_lostkey_start_rate"] is not None:
        lines.append(f"\nru/uk lost-key start rate (reported, not failed): {summ['ru_uk_lostkey_start_rate']:.0%} of {len(lk)}")
    lines += ["", "twenty most frequent failures (kind / situation), with examples:"]
    for t in summ["top20"]:
        lines.append(f"- {t['kind']} / {t['situation']}: {t['count']}")
        for e in t["examples"][:2]:
            lines.append(f"    sent: {e['sent']!r}")
            lines.append(f"    got:  {e['got']!r}")
            if e.get("notes"):
                lines.append(f"    why:  {'; '.join(map(str, e['notes']))[:200]}")
    (out / "summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return summ


def recheck(a, ctx: Ctx) -> int:
    """Re-run the checker on the answers stored in an earlier results.jsonl (no server, no model)."""
    cases = {c["id"]: c for c in load_cases(Path(a.cases))}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    recs = []
    for line in Path(a.recheck).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        c = cases.get(r["id"])
        if c is None:
            continue
        if "turns" in r:
            for t, ct in zip(r["turns"], c["turns"]):
                if "not_sent" in (t.get("info") or []):
                    continue
                resp = {"status": t.get("status"), "json": t.get("got"), "ms": t.get("ms")}
                v = check_answer(c, ct["expect"], t["sent"], resp, ctx, history=t["sent"].get("history"),
                                 msg_lang=ct["lang"])
                t.update(fails=v["fails"], info=v["info"], notes=v["notes"], lang_detected=v["lang"])
            extra = check_conv(c, r["turns"])
            r["fails"] = sorted({f for t in r["turns"] for f in t["fails"]} | set(extra))
            r["info"] = sorted({i for t in r["turns"] for i in t.get("info") or []})
        else:
            resp = {"status": r.get("status"), "json": r.get("got"), "ms": r.get("ms"), "error": r.get("error")}
            v = check_answer(c, c["expect"], r["sent"], resp, ctx, history=r["sent"].get("history") or c.get("history"))
            r.update(fails=v["fails"], info=v["info"], notes=v["notes"], lang_detected=v["lang"])
        r["pass"] = not r["fails"]
        recs.append(r)
    (out / "results.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs),
                                       encoding="utf-8")
    summarize(recs, out, {"label": (a.label or "") + " (recheck of " + a.recheck + ")", "started": "",
                          "base": "stored answers", "set": a.set, "cases_file": a.cases,
                          "request_day": ctx.request_day})
    print((out / "summary.txt").read_text(encoding="utf-8")[:4000])
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default="", help="server address(es), comma-separated")
    ap.add_argument("--cases", default=str(OUT_DIR / "cases.jsonl"))
    ap.add_argument("--set", default="core", help="core | all | singles | convs | ids:FILE")
    ap.add_argument("--situation", default="")
    ap.add_argument("--lang", default="")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--sample", type=int, default=0, help="spread N cases evenly over the selection")
    ap.add_argument("--rerun-failed", default="", help="results.jsonl of an earlier run: only its failed cases")
    ap.add_argument("--par", type=int, default=1, help="parallel requests PER SERVER (default 1; see the note above)")
    ap.add_argument("--timeout", type=float, default=60.0)
    ap.add_argument("--out", default="", help="run folder (default src/data/eval/ask_battery/runs/<time>)")
    ap.add_argument("--label", default="")
    ap.add_argument("--hotel", default=str(HOTEL_DIR), help="facts the checker grounds against (the server's)")
    ap.add_argument("--max-chars", type=int, default=600)
    ap.add_argument("--slow-ms", type=int, default=15000)
    ap.add_argument("--relay", default="", help="relay address: count model calls per case, stop near its budget")
    ap.add_argument("--min-left", type=int, default=4, help="stop when the relay has fewer calls left")
    ap.add_argument("--max-errors", type=int, default=15, help="stop after this many transport errors in a row")
    ap.add_argument("--no-history", action="store_true", help="do not send history (for builds without it)")
    ap.add_argument("--recheck", default="", help="re-check the stored answers of RUN/results.jsonl (no server)")
    ap.add_argument("--request-day", action="store_true", help="with --recheck: check days as if request_day")
    a = ap.parse_args(argv)
    if a.recheck:
        if not a.out:
            ap.error("--recheck needs --out")
        return recheck(a, Ctx(load_hotel(a.hotel), request_day=a.request_day, max_chars=a.max_chars,
                              slow_ms=a.slow_ms))

    cases = select(load_cases(Path(a.cases)), a)
    started = time.strftime("%Y-%m-%d %H:%M:%S")
    out = Path(a.out or (OUT_DIR / "runs" / time.strftime("%H%M%S")))
    out.mkdir(parents=True, exist_ok=True)
    request_day = False
    base0 = a.base.split(",")[0].rstrip("/")
    try:
        cat = httpx.get(base0 + "/api/catalog", timeout=10).json()
        request_day = bool(cat.get("request_day"))
    except Exception as e:  # noqa: BLE001
        print(f"warning: /api/catalog failed ({e}); request_day = false")
    ctx = Ctx(load_hotel(a.hotel), request_day=request_day, max_chars=a.max_chars, slow_ms=a.slow_ms)
    R = Runner(a, ctx)
    workers = max(1, a.par) * len(R.bases)
    print(f"{len(cases)} cases -> {a.base} with {workers} worker(s); request_day={request_day}; out {out}", flush=True)
    recs = []
    t0 = time.time()
    with open(out / "results.jsonl", "w", encoding="utf-8") as f, ThreadPoolExecutor(workers) as ex:
        for i, rec in enumerate(ex.map(R.run_case, cases), 1):
            recs.append(rec)
            if not rec.get("skipped"):
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                f.flush()
            if i % 25 == 0 or i == len(cases):
                done = [r for r in recs if not r.get("skipped")]
                print(f"  {i}/{len(cases)}  pass {sum(r['pass'] for r in done)}/{len(done)}  "
                      f"{time.time() - t0:.0f}s", flush=True)
    meta = {"label": a.label, "started": started, "base": a.base, "set": a.set, "cases_file": a.cases,
            "request_day": request_day, "wall_s": round(time.time() - t0, 1)}
    s = summarize(recs, out, meta)
    print((out / "summary.txt").read_text(encoding="utf-8")[:6000])
    if R.stop:
        print("STOPPED EARLY (errors or relay budget); see summary", file=sys.stderr)
    return 0 if s["cases_run"] else 2


if __name__ == "__main__":
    sys.exit(main())
