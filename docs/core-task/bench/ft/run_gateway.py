#!/usr/bin/env python3
"""Run a JSON-lines set through the FROZEN open-answer reader, with the model on the event's gateway.

  python3 run_gateway.py <set.jsonl> --model apertus-v1-5-70b [--name NAME] [--limit N] [--interval S]
          [--no-logprobs] [--no-template-kwargs]

Only the transport differs from the frozen bench/run.py:
  - the frozen prompts.py, reader.py, baseline.py and analyse.py are imported and used unchanged
    (their sha256 is checked against bench/FROZEN.txt before anything runs);
  - reader._chat is replaced by a function that sends the SAME request body to
    https://gateway.keera.ch/api/v1/chat/completions with an Authorization header;
  - fields the gateway does not accept can be left out (--no-logprobs, --no-template-kwargs; decided by probe);
  - a call that fails for a transport reason (HTTP 429/5xx, timeout) is retried with back-off; if it still
    fails, the case is NOT written, so a later resume asks again (the frozen run.py would instead score
    code's fallback match, which would mix transport faults into the model's numbers);
  - calls are spaced at least --interval seconds apart;
  - the timeout per call is 90 s (frozen: 30 s), since a 70B on a shared gateway can be slower.
Seed 7 as in the frozen run, so every case gets the same random labels and order as in the local run.
Writes ft/runs/<NAME>/rows.jsonl and meta.json in the frozen record format, then runs the frozen analyse.py.
The key is read from hemy/state/gateway.env (KEERA_API_KEY=...) and is never printed or written.
"""
import argparse
import datetime as dt
import hashlib
import json
import math
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

FT = Path(__file__).resolve().parent
BENCH = FT.parent
sys.path.insert(0, str(BENCH))
import baseline as B  # noqa: E402
import prompts as P  # noqa: E402
import reader as R  # noqa: E402
import run as RUN  # noqa: E402  (frozen: load_catalog, SEED, sha_file; its main() is not called)

GATEWAY = "https://gateway.keera.ch/api/v1"
KEY_FILE = BENCH.parents[2] / "state" / "gateway.env"
FROZEN_FILES = ("prompts.py", "reader.py", "baseline.py", "run.py", "analyse.py")
TIMEOUT = 90
MAX_TRIES = 8


class TransportError(Exception):
    pass


def load_key() -> str:
    for line in KEY_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("KEERA_API_KEY="):
            v = line.split("=", 1)[1].strip().strip("\"'")
            if v:
                return v
    sys.exit(f"No KEERA_API_KEY line in {KEY_FILE}")


def check_frozen():
    fz = BENCH / "FROZEN.txt"
    if not fz.exists():
        sys.exit("bench/FROZEN.txt does not exist yet: the harness is not frozen.")
    want = {}
    for line in fz.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) >= 2 and len(parts[0]) == 64:
            want[parts[-1].lstrip("*").split("/")[-1]] = parts[0]
    bad = [f for f in FROZEN_FILES if f in want and RUN.sha_file(BENCH / f) != want[f]]
    missing = [f for f in FROZEN_FILES if f not in want]
    if bad:
        sys.exit(f"Frozen files changed since FROZEN.txt: {bad}")
    return {"checked": [f for f in FROZEN_FILES if f in want], "not_listed": missing}


class Transport:
    def __init__(self, key, model, interval, logprobs, template_kwargs):
        self.key, self.model, self.interval = key, model, interval
        self.logprobs, self.template_kwargs = logprobs, template_kwargs
        self.last = 0.0
        self.n_retries = 0
        self.served_models = {}

    def chat(self, messages: list) -> dict:
        body = {"model": self.model, "messages": messages, "max_tokens": R.MAX_TOKENS, "temperature": 0.0,
                "seed": R.SEED, "stop": ["\n"]}
        if self.logprobs:
            body.update({"logprobs": True, "top_logprobs": 5})
        if self.template_kwargs:
            body["chat_template_kwargs"] = {"enable_thinking": False}
        data = json.dumps(body).encode("utf-8")
        err = None
        for attempt in range(MAX_TRIES):
            wait = self.interval - (time.time() - self.last)
            if wait > 0:
                time.sleep(wait)
            self.last = time.time()
            t0 = time.time()
            try:
                req = urllib.request.Request(GATEWAY + "/chat/completions", data=data, headers={
                    "Content-Type": "application/json", "Authorization": "Bearer " + self.key})
                with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                    out = json.load(r)
                ms = round((time.time() - t0) * 1000)
                sm = out.get("model")
                self.served_models[sm] = self.served_models.get(sm, 0) + 1
                ch = out["choices"][0]
                lp = ((ch.get("logprobs") or {}).get("content")) or []
                seq_lp = sum(float(x.get("logprob") or 0.0) for x in lp)
                first_top = [{"t": y.get("token"), "p": round(math.exp(float(y.get("logprob") or -99)), 4)}
                             for y in (lp[0].get("top_logprobs") or [])] if lp else []
                text = ch["message"].get("content") or ""
                return {"text": text, "ms": ms, "p_reply": round(math.exp(seq_lp), 4) if lp else None,
                        "first_top": first_top, "error": None}
            except urllib.error.HTTPError as e:
                err = f"HTTP {e.code}"
                if e.code not in (408, 409, 425, 429, 500, 502, 503, 504):
                    try:
                        err += ": " + e.read().decode("utf-8", "replace")[:200]
                    except Exception:  # noqa: BLE001
                        pass
                    raise TransportError(err)
                ra = e.headers.get("Retry-After") if e.headers else None
                try:
                    back = float(ra) if ra else 0.0
                except ValueError:
                    back = 0.0
                back = max(back, min(120.0, 2.0 * 2 ** attempt))
            except Exception as e:  # noqa: BLE001  (timeouts, connection resets)
                err = f"{type(e).__name__}: {e}"
                back = min(120.0, 2.0 * 2 ** attempt)
            self.n_retries += 1
            print(f"[gw] {err}; retry in {back:.0f}s", file=sys.stderr)
            time.sleep(back)
        raise TransportError(err)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("set", type=Path)
    ap.add_argument("--model", required=True, choices=["apertus-v1-5-70b", "apertus-v1-5-8b"])
    ap.add_argument("--name", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--interval", type=float, default=1.0)
    ap.add_argument("--no-logprobs", action="store_true")
    ap.add_argument("--no-template-kwargs", action="store_true")
    a = ap.parse_args()
    frozen = check_frozen()
    key = load_key()
    tr = Transport(key, a.model, a.interval, not a.no_logprobs, not a.no_template_kwargs)
    R._chat = tr.chat          # the only change: transport
    R.MODEL = a.model
    R.BASE = GATEWAY
    cat = RUN.load_catalog(RUN.CATALOG)
    rows = [json.loads(x) for x in a.set.read_text(encoding="utf-8").splitlines() if x.strip()]
    if a.limit:
        rows = rows[:a.limit]
    name = a.name or f"gw-{a.model}-{a.set.stem}"
    out = FT / "runs" / name
    out.mkdir(parents=True, exist_ok=True)
    rows_f = out / "rows.jsonl"
    done = set()
    if rows_f.exists():
        for x in rows_f.read_text(encoding="utf-8").splitlines():
            if x.strip():
                done.add(json.loads(x)["id"])
    meta_f = out / "meta.json"
    old = json.loads(meta_f.read_text(encoding="utf-8")) if meta_f.exists() else {}
    meta = {
        "set": str(a.set.resolve()), "set_sha256": RUN.sha_file(a.set), "n_rows": len(rows), "seed": RUN.SEED,
        "base": GATEWAY, "model": a.model, "prompt_version": P.PROMPT_VERSION, "transport": "gateway",
        "logprobs_requested": not a.no_logprobs, "chat_template_kwargs_sent": not a.no_template_kwargs,
        "timeout_s": TIMEOUT, "interval_s": a.interval, "frozen_check": frozen,
        "settings": {k: getattr(R, k) for k in dir(R) if k.isupper() and isinstance(getattr(R, k), (bool, int, float))
                     and k not in ("SEED", "TIMEOUT_S")},
        "sha256": {f: RUN.sha_file(BENCH / f) for f in FROZEN_FILES} | {
            "ft/run_gateway.py": RUN.sha_file(Path(__file__).resolve())},
        "catalog_sha256": RUN.sha_file(RUN.CATALOG), "list_sizes": {k: len(v) for k, v in cat.items()},
        "started": old.get("started") or dt.datetime.now().isoformat(timespec="seconds"),
        "sessions": old.get("sessions", []) + [dt.datetime.now().isoformat(timespec="seconds")],
    }
    meta_f.write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    t_start = time.time()
    n_new, n_skip = 0, 0
    with rows_f.open("a", encoding="utf-8") as f:
        for row in rows:
            if row["id"] in done:
                continue
            kind = row["kind"]
            entries = cat[kind]
            truth = row.get("truth") or []
            info = {}
            try:
                reading = R.read_open_answer(kind, entries, row["text"], row.get("lang") or "",
                                             seed=RUN.SEED, info=info)
            except TransportError as e:
                n_skip += 1
                print(f"[gw] {row['id']}: transport failed ({e}); not written, resume later", file=sys.stderr)
                if n_skip >= 5 and n_new == 0:
                    sys.exit("[gw] five transport failures and no success: stopping")
                continue
            b_reading = B.read_open_answer(kind, entries, row["text"], row.get("lang") or "")
            rec = {
                "id": row["id"], "class": row["class"], "kind": kind, "lang": row.get("lang"),
                "truth": truth, "text": row["text"], "note": row.get("note", ""),
                "list_size": len(entries), "truth_not_in_list": [t for t in truth if t not in entries],
                "raw": [c["raw"] for c in info.get("calls", [])],
                "reader": {"reading": reading, "verdict": R.verdict(reading, truth),
                           "valid": R.valid_reading(reading, entries), "path": info.get("path"),
                           "notes": info.get("notes"), "ms": info.get("ms_total"), "calls": info.get("calls")},
                "baseline": {"reading": b_reading, "verdict": R.verdict(b_reading, truth),
                             "valid": R.valid_reading(b_reading, entries)},
            }
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            n_new += 1
            if n_new % 20 == 0:
                print(f"[gw] {n_new} new ({len(done) + n_new}/{len(rows)}), {time.time() - t_start:.0f}s, "
                      f"retries {tr.n_retries}", file=sys.stderr)
    meta["served_models"] = tr.served_models
    meta["retries_this_session"] = tr.n_retries
    meta["skipped_this_session"] = n_skip
    if n_skip == 0 and len(done) + n_new >= len(rows):
        meta["finished"] = dt.datetime.now().isoformat(timespec="seconds")
    meta_f.write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"[gw] {n_new} new, {n_skip} skipped, {time.time() - t_start:.0f}s -> {out}", file=sys.stderr)
    import subprocess
    subprocess.run([sys.executable, str(BENCH / "analyse.py"), str(out)], check=False,
                   stdout=subprocess.DEVNULL if n_skip else None)
    sys.exit(3 if n_skip else 0)


if __name__ == "__main__":
    main()
