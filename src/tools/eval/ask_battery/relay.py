#!/usr/bin/env python3
"""Model switch for the battery: a small OpenAI-compatible relay a scratch Hemy server is pointed at
(LLM_BASE_URL=http://127.0.0.1:PORT/v1), forwarding to one Apertus variant. The product's code is not touched.

  .venv/bin/python src/tools/eval/ask_battery/relay.py --port 8121 --target gw-8b --think off
  targets: local (http://127.0.0.1:18080, model "apertus"), gw-8b (apertus-v1-5-8b), gw-70b (apertus-v1-5-70b)

- Sets the model name and chat_template_kwargs.enable_thinking (off/on) on every call, and hands back only the final
  content (reasoning_content and <think> blocks are dropped). With --think on, max_tokens is raised by --think-budget
  so the thinking does not eat the answer.
- Serves llama.cpp's /apply-template + /completion (Hemy's JSON path): passed through for `local`; for the gateway
  emulated with one chat call (response_format json_schema when the gateway accepts it, else a JSON-only hint, as the
  product itself does on a gateway).
- Budgets (persisted across restarts in --state): --max-calls per target (default gateway 4000 in all, local 60),
  at most --conc calls at a time (gateway 4, local 1). Trips (refuses everything, 503) after 5 upstream errors in a
  row or 3 calls in a row slower than --slow-s; GET /relay/stats shows calls, left, errors, tripped, latencies.
- The gateway address and key are read from state/gateway.env (KEERA_BASE_URL, KEERA_API_KEY) at start; the key is
  never printed or logged.
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx

REPO = Path(__file__).resolve().parents[4]
GATEWAY_ENV = REPO / "state" / "gateway.env"
MODELS = {"local": "apertus", "gw-8b": "apertus-v1-5-8b", "gw-70b": "apertus-v1-5-70b"}
PREFIX = "<<RELAY-MESSAGES>>"


def read_env(path: Path) -> dict:
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.replace("export ", "").strip()
        out[k] = v.strip().strip('"').strip("'")
    return out


def final_text(c: str) -> str:
    """The answer without the reasoning. Apertus on the gateway writes its thinking INTO content between
    <|inner_prefix|> and <|inner_suffix|>; llama.cpp may use <think>...</think>. Thinking that ran out of tokens
    (a prefix without a suffix) leaves no answer at all."""
    c = str(c or "")
    if "<|inner_suffix|>" in c:
        c = c.split("<|inner_suffix|>")[-1]
    elif "<|inner_prefix|>" in c:
        c = ""
    c = re.sub(r"<think>.*?</think>", "", c, flags=re.S)
    if "</think>" in c:
        c = c.split("</think>")[-1]
    elif "<think>" in c:
        c = ""
    return c.strip()


class Relay:
    def __init__(self, a):
        self.a = a
        self.target = a.target
        self.model = MODELS[a.target]
        self.think = a.think == "on"
        if a.target == "local":
            self.root = a.local_url.rstrip("/")
            self.v1 = self.root + "/v1"
            self.headers = {}
            self.pool = "local"
            default_max = 60
        else:
            env = read_env(GATEWAY_ENV)
            base = env.get("KEERA_BASE_URL", "").rstrip("/")
            key = env.get("KEERA_API_KEY", "")
            if not base or not key:
                sys.exit("relay: KEERA_BASE_URL / KEERA_API_KEY missing in state/gateway.env")
            self.v1 = base if base.endswith("/v1") else base + "/v1"
            self.root = None
            self.headers = {"Authorization": f"Bearer {key}"}
            self.pool = "gateway"
            default_max = 4000
        self.max_calls = a.max_calls or default_max
        self.state = Path(a.state)
        self.state.mkdir(parents=True, exist_ok=True)
        self.count_file = self.state / f"relay_calls_{self.pool}.json"
        self.calls = json.loads(self.count_file.read_text())["calls"] if self.count_file.exists() else 0
        self.sem = threading.Semaphore(a.conc or (1 if self.pool == "local" else 4))
        self.lock = threading.Lock()
        self.errors = 0
        self.errors_row = 0
        self.slow_row = 0
        self.tripped = None
        self.lat: list[int] = []
        self.session_calls = 0
        self.no_extras = False        # the gateway refused logprobs/seed once
        self.schema_ok = True         # the gateway accepts response_format json_schema
        self.http = httpx.Client(timeout=a.timeout)

    # -------------------------------------------------- bookkeeping
    def take(self) -> str | None:
        """Count one upstream call in the budget file shared by every relay of this pool (file lock)."""
        import fcntl
        with self.lock:
            if self.tripped:
                return f"relay tripped: {self.tripped}"
            with open(self.state / f"relay_calls_{self.pool}.lock", "w") as lk:
                fcntl.flock(lk, fcntl.LOCK_EX)
                try:
                    self.calls = json.loads(self.count_file.read_text())["calls"] if self.count_file.exists() else 0
                    if self.calls >= self.max_calls:
                        return f"relay budget used up ({self.calls}/{self.max_calls} for {self.pool})"
                    self.calls += 1
                    self.count_file.write_text(json.dumps({"calls": self.calls}))
                finally:
                    fcntl.flock(lk, fcntl.LOCK_UN)
            self.session_calls += 1
        return None

    def done(self, ok: bool, ms: int, why: str = ""):
        with self.lock:
            self.lat.append(ms)
            if ok:
                self.errors_row = 0
            else:
                self.errors += 1
                self.errors_row += 1
                if self.errors_row >= 5:
                    self.tripped = f"5 upstream errors in a row (last: {why[:120]})"
            if ms > self.a.slow_s * 1000:
                self.slow_row += 1
                if self.slow_row >= 3:
                    self.tripped = f"3 calls in a row slower than {self.a.slow_s} s"
            else:
                self.slow_row = 0

    def stats(self) -> dict:
        lat = sorted(self.lat)
        return {"target": self.target, "model": self.model, "think": self.think, "pool": self.pool,
                "calls": self.calls, "session_calls": self.session_calls, "left": self.max_calls - self.calls,
                "max_calls": self.max_calls, "errors": self.errors, "tripped": self.tripped,
                "median_ms": lat[len(lat) // 2] if lat else None, "p90_ms": lat[int(len(lat) * 0.9)] if lat else None}

    # -------------------------------------------------- upstream
    def chat(self, body: dict) -> tuple[int, dict]:
        b = dict(body)
        b["model"] = self.model
        b.pop("reasoning_effort", None)
        kw = dict(b.get("chat_template_kwargs") or {})
        kw["enable_thinking"] = self.think
        b["chat_template_kwargs"] = kw
        if self.think:
            b["max_tokens"] = int(b.get("max_tokens") or 256) + self.a.think_budget
        if self.no_extras:
            for k in ("logprobs", "top_logprobs", "seed"):
                b.pop(k, None)
        why = self.take()
        if why:
            return 503, {"error": {"message": why}}
        t0 = time.perf_counter()
        ok, status, data = False, 599, {"error": {"message": "no answer"}}
        try:
            with self.sem:
                r = self.http.post(self.v1 + "/chat/completions", json=b, headers=self.headers)
                if r.status_code in (400, 422) and not self.no_extras and self.pool == "gateway":
                    self.no_extras = True
                    if self.take():
                        raise RuntimeError("budget")
                    for k in ("logprobs", "top_logprobs", "seed"):
                        b.pop(k, None)
                    r = self.http.post(self.v1 + "/chat/completions", json=b, headers=self.headers)
            status = r.status_code
            try:
                data = r.json()
            except Exception:  # noqa: BLE001
                data = {"error": {"message": r.text[:300]}}
            ok = status == 200
        except Exception as e:  # noqa: BLE001
            data = {"error": {"message": f"{type(e).__name__}"}}
        ms = int((time.perf_counter() - t0) * 1000)
        if ok:
            for ch in data.get("choices") or []:
                msg = ch.get("message") or {}
                msg.pop("reasoning_content", None)
                msg.pop("reasoning", None)
                msg["content"] = final_text(msg.get("content") or "")
        self.done(ok, ms, str(data.get("error"))[:200] if not ok else "")
        return status, data

    def completion(self, body: dict) -> tuple[int, dict]:
        """llama.cpp /completion with a prompt made by our /apply-template (gateway emulation)."""
        prompt = str(body.get("prompt") or "")
        if not prompt.startswith(PREFIX):
            return 400, {"error": "relay: /completion needs a prompt from /apply-template"}
        messages = json.loads(prompt[len(PREFIX):])
        cb = {"messages": messages, "max_tokens": body.get("n_predict", 300), "temperature": body.get("temperature", 0),
              "stream": False}
        schema = body.get("json_schema")
        st, d = None, None
        if schema and self.schema_ok and not self.think:   # a JSON grammar would leave no room for the thinking
            cb["response_format"] = {"type": "json_schema", "json_schema": {"name": "answer", "schema": schema}}
            st, d = self.chat(cb)
            if st in (400, 422):
                self.schema_ok = False
                cb.pop("response_format")
                st, d = None, None
        if st is None:
            keys = list((schema or {}).get("properties", {}).keys())
            hint = (" Reply with one JSON object only, with the keys " + ", ".join(keys) + ", and nothing else.") \
                if keys else " Reply with one JSON object only."
            msgs = [dict(m) for m in messages]
            if msgs and msgs[0].get("role") == "system":
                msgs[0]["content"] += hint
            else:
                msgs.insert(0, {"role": "system", "content": hint.strip()})
            cb["messages"] = msgs
            st, d = self.chat(cb)
        if st != 200:
            return st, {"error": d.get("error")}
        ch = (d.get("choices") or [{}])[0]
        u = d.get("usage") or {}
        return 200, {"content": (ch.get("message") or {}).get("content") or "",
                     "stop_type": "limit" if ch.get("finish_reason") == "length" else "eos",
                     "tokens_evaluated": u.get("prompt_tokens"), "tokens_predicted": u.get("completion_tokens")}

    def passthrough(self, path: str, body: dict | None, counted: bool) -> tuple[int, dict]:
        if counted:
            why = self.take()
            if why:
                return 503, {"error": why}
        t0 = time.perf_counter()
        try:
            with self.sem:
                if body is None:
                    r = self.http.get(self.root + path)
                else:
                    if path == "/apply-template" or path == "/completion":
                        if path == "/apply-template":
                            kw = dict(body.get("chat_template_kwargs") or {})
                            kw["enable_thinking"] = self.think
                            body = {**body, "chat_template_kwargs": kw}
                    r = self.http.post(self.root + path, json=body)
            ok = r.status_code == 200
            try:
                d = r.json()
            except Exception:  # noqa: BLE001
                d = {"raw": r.text[:300]}
        except Exception as e:  # noqa: BLE001
            ok, d, r = False, {"error": type(e).__name__}, None
        if counted:
            self.done(ok, int((time.perf_counter() - t0) * 1000), str(d)[:120])
        return (r.status_code if r is not None else 599), d


def make_handler(R: Relay):
    class H(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):   # quiet: no bodies, no headers
            pass

        def send(self, status: int, obj: dict):
            b = json.dumps(obj).encode()
            self.send_response(status)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def body(self) -> dict:
            n = int(self.headers.get("content-length") or 0)
            return json.loads(self.rfile.read(n) or b"{}")

        def do_GET(self):
            p = self.path.split("?")[0]
            if p == "/relay/stats":
                return self.send(200, R.stats())
            if p in ("/v1/models", "/models"):
                return self.send(200, {"object": "list", "data": [{"id": "apertus", "object": "model",
                                                                    "relay_target": R.model}]})
            if p == "/health":
                return self.send(200 if not R.tripped else 503, {"status": "ok" if not R.tripped else "tripped"})
            return self.send(404, {"error": "not found"})

        def do_POST(self):
            p = self.path.split("?")[0]
            try:
                b = self.body()
            except Exception:  # noqa: BLE001
                return self.send(400, {"error": "bad json"})
            if p in ("/v1/chat/completions", "/chat/completions"):
                if R.pool == "local":
                    b = dict(b)
                    b["model"] = R.model
                    kw = dict(b.get("chat_template_kwargs") or {})
                    kw["enable_thinking"] = R.think
                    b["chat_template_kwargs"] = kw
                    st, d = R.passthrough("/v1/chat/completions", b, True)
                    for ch in (d.get("choices") or []) if isinstance(d, dict) else []:
                        m = ch.get("message") or {}
                        m.pop("reasoning_content", None)
                        m["content"] = final_text(m.get("content") or "")
                    return self.send(st, d)
                return self.send(*R.chat(b))
            if p == "/apply-template":
                if R.pool == "local":
                    return self.send(*R.passthrough("/apply-template", b, False))
                return self.send(200, {"prompt": PREFIX + json.dumps(b.get("messages") or [], ensure_ascii=False)})
            if p == "/completion":
                if R.pool == "local":
                    st, d = R.passthrough("/completion", b, True)
                    if isinstance(d, dict) and "content" in d:
                        d["content"] = final_text(d["content"])
                    return self.send(st, d)
                return self.send(*R.completion(b))
            return self.send(404, {"error": "not found"})
    return H


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8121)
    ap.add_argument("--target", choices=sorted(MODELS), default="gw-8b")
    ap.add_argument("--think", choices=("off", "on"), default="off")
    ap.add_argument("--think-budget", type=int, default=1500)
    ap.add_argument("--local-url", default="http://127.0.0.1:18080")
    ap.add_argument("--max-calls", type=int, default=0, help="total budget for this pool (persisted)")
    ap.add_argument("--conc", type=int, default=0)
    ap.add_argument("--timeout", type=float, default=90.0)
    ap.add_argument("--slow-s", type=float, default=30.0)
    ap.add_argument("--state", default="/tmp/claude-1000/s/965696757333/scratchpad/fixes/battery")
    ap.add_argument("--check", action="store_true", help="one tiny call, print the answer and the stats, exit")
    a = ap.parse_args(argv)
    if "18091" in a.local_url:
        sys.exit("relay: port 18091 belongs to the public test copy; never used")
    R = Relay(a)
    if a.check:
        st, d = R.chat({"messages": [{"role": "user", "content": "Reply with the single word: ready"}],
                        "max_tokens": 8, "temperature": 0})
        msg = ((d.get("choices") or [{}])[0].get("message") or {}).get("content") if st == 200 else d
        print(json.dumps({"status": st, "content": msg, **R.stats()}, ensure_ascii=False))
        return
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), make_handler(R))
    print(f"relay on 127.0.0.1:{a.port} -> {R.target} ({R.model}), thinking {a.think}; "
          f"budget {R.calls}/{R.max_calls} used for {R.pool}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
