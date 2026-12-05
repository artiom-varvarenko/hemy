"""Async client for Apertus on an OpenAI-compatible endpoint (porter role).

Settings measured on Fri 4 Dec 2026 (docs/CONTRACT.md section 4):
- every request carries chat_template_kwargs.enable_thinking = false (else the text lands in reasoning_content);
- short answers: chat endpoint, no response_format;
- label calls: one letter or NONE, max_tokens 4, temperature 0, logprobs, top_logprobs 8;
- JSON: POST {root}/apply-template then POST {root}/completion with json_schema (llama.cpp); on a gateway without
  those endpoints: chat + parse the first JSON object in the reply.

Nothing here raises to callers: every call returns an LLMResult with ok=False and an error string on failure, and
always within its timeout. Timing is measured per call.
"""
from __future__ import annotations

import asyncio
import contextvars
import json
import logging
import math
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import httpx

log = logging.getLogger("hemy.llm")

THINK_OFF = {"enable_thinking": False}
SEED = 7
# Circuit breaker (integrator, Fri 4 Dec 19:50): when a guest-facing call times out or cannot connect, the model is
# skipped for BREAKER_S seconds, so a hung or busy server (one slot, other jobs queued) costs a guest one timeout and
# not one per question; every porter job has a code fallback. The background morning report never trips it.
BREAKER_S = float(os.environ.get("HEMY_LLM_BREAKER_S", "30") or 0)
# The hotel-information assistant ("info") sits on an open guest route: its timeouts must not switch the porter's
# lost-key jobs to keyword rules (it still skips the model while the breaker is open).
# "choose" neither (try page, 5 Dec 2026): its long prompt and 90 tokens in 3.5 s were the only job that timed out
# (5 times in the first hour with testers), and each trip switched every tester's listener and screen to code for
# 30 s; a spoken answer in such a window found no option. A model that really hangs trips on the next phrase call.
NO_TRIP_JOBS = {"report", "info", "choose"}
NO_SKIP_JOBS = {"report"}

# The backend may set this around porter calls so 'porter' SSE events carry the session id.
current_sid: contextvars.ContextVar[str | None] = contextvars.ContextVar("hemy_porter_sid", default=None)

# ---------------------------------------------------------------------------------------- two models (5 Dec 2026)
# HEMY_LLM_PRIMARY=api sends every call to the event's API first (OpenAI-style, model HEMY_LLM_API_MODEL, default
# apertus-v1-5-8b) and to the laptop's llama.cpp (LLM_BASE_URL) when the API does not answer usably; local (the
# default) is exactly the behaviour before: one endpoint, no second model. HEMY_LLM_FALLBACK=off keeps one model.
# The API's address and key come from the variables KEERA_BASE_URL and KEERA_API_KEY: read from the file named by
# HEMY_LLM_API_ENV (KEY=VALUE lines, read by this process only) or else from the environment. Never logged.
# Bound: the primary gets the job's own time limit T; the fallback gets what is left of T, but at least
# FALLBACK_SHARE x T: a call ends within T x (1 + FALLBACK_SHARE) (1.5 T by default), never two full limits. While
# the primary's breaker is open the call goes straight to the fallback with the full T.
API_MODEL_DEFAULT = "apertus-v1-5-8b"
FALLBACK_SHARE_DEFAULT = 0.5
# The staff page's stage switch (hemy.demo, Sat 5 Dec 2026): which model answers, changed while the server runs.
# local = the laptop alone; api-8b / api-70b = the event's API first (never a thinking variant), the laptop after.
STAGE_MODELS = {"api-8b": "apertus-v1-5-8b", "api-70b": "apertus-v1-5-70b"}
STAGE_CHOICES = ("local", "api-8b", "api-70b")
# Which endpoint answered the last model call of this task (for the porter's event line; "none" = neither).
last_llm: contextvars.ContextVar[str | None] = contextvars.ContextVar("hemy_llm_answered", default=None)

_THINK_RE = re.compile(r"<think>.*?</think>", re.S)


def strip_reasoning(text: str) -> str:
    """The answer without any reasoning text. The event's API writes a thinking model's reasoning INTO content between
    <|inner_prefix|> and <|inner_suffix|>; llama.cpp may use <think>...</think>. Reasoning that never closed (a
    prefix without a suffix) leaves no answer at all: better nothing (code fallback) than reasoning read as an answer.
    Text without any marker comes back unchanged."""
    c = str(text or "")
    if "<|inner_" not in c and "think>" not in c:
        return c
    if "<|inner_suffix|>" in c:
        c = c.split("<|inner_suffix|>")[-1]
    elif "<|inner_prefix|>" in c:
        c = ""
    c = _THINK_RE.sub("", c)
    if "</think>" in c:
        c = c.split("</think>")[-1]
    elif "<think>" in c:
        c = ""
    return c.strip()


def _read_env_file(path: str) -> dict:
    out: dict = {}
    try:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            out[k.replace("export ", "").strip()] = v.strip().strip('"').strip("'")
    except Exception as e:  # noqa: BLE001
        log.warning("HEMY_LLM_API_ENV: file not readable (%s)", type(e).__name__)
    return out


def route_config(env=None) -> dict:
    """The two-model settings from the environment: primary 'local'|'api', fallback on/off, the API's model, address
    and key (address and key never leave this process), share. A missing API address or key means local only."""
    env = os.environ if env is None else env
    prim = (env.get("HEMY_LLM_PRIMARY") or "local").strip().lower()
    if prim not in ("local", "api"):
        log.warning("HEMY_LLM_PRIMARY=%r is not one of local|api: using local", prim)
        prim = "local"
    fb = (env.get("HEMY_LLM_FALLBACK") or "on").strip().lower()
    fb = fb if fb in ("on", "off") else "on"
    try:
        share = float(env.get("HEMY_LLM_FALLBACK_SHARE") or FALLBACK_SHARE_DEFAULT)
    except ValueError:
        share = FALLBACK_SHARE_DEFAULT
    share = min(0.9, max(0.1, share))
    src = dict(env)
    if (env.get("HEMY_LLM_API_ENV") or "").strip():
        src = {**src, **_read_env_file(env["HEMY_LLM_API_ENV"].strip())}
    url = (src.get("KEERA_BASE_URL") or "").strip()
    key = (src.get("KEERA_API_KEY") or "").strip()
    model = (env.get("HEMY_LLM_API_MODEL") or API_MODEL_DEFAULT).strip()
    if prim == "api" and not (url and key):
        log.warning("HEMY_LLM_PRIMARY=api but KEERA_BASE_URL / KEERA_API_KEY are not set: using local only")
        prim = "local"
    return {"primary": prim, "fallback": fb == "on", "api_url": url, "api_key": key, "api_model": model,
            "share": share}


def api_ready(env=None) -> tuple[bool, str]:
    """Can this process reach the event's API: (True, "") or (False, why in plain words). Reads the file named by
    HEMY_LLM_API_ENV without logging; the address and key never leave this function."""
    env = os.environ if env is None else env
    path = (env.get("HEMY_LLM_API_ENV") or "").strip()
    src = dict(env)
    if path:
        try:
            for line in Path(path).read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    src[k.replace("export ", "").strip()] = v.strip().strip('"').strip("'")
        except Exception:  # noqa: BLE001
            return False, "The key file named by HEMY_LLM_API_ENV cannot be read by the server."
    if not ((src.get("KEERA_BASE_URL") or "").strip() and (src.get("KEERA_API_KEY") or "").strip()):
        return False, ("No key for the event's API: set HEMY_LLM_API_ENV to the key file and restart." if not path
                       else "The key file has no KEERA_BASE_URL or KEERA_API_KEY.")
    return True, ""


# Sat 5 Dec 12:50: held to a JSON schema, the event API's 8B sometimes stops writing JSON and writes blank lines up to
# the token limit (2 s, then invalid). Valid JSON never has a line of only spaces, so such a line ends the answer at
# once: the call fails fast and the fallback takes over. (A newline inside a JSON string is written as \n, never raw.)
JSON_RUNAWAY_STOP = ["\n\n", "\n \n", "\n  \n", "\n    \n"]


@dataclass
class LLMResult:
    ok: bool
    text: str = ""
    data: Any = None                 # parsed JSON for json calls
    ms: int = 0
    error: str | None = None
    top: list = field(default_factory=list)   # first-token alternatives [{"token": str, "p": float}]
    via: str = ""                    # "chat" | "completion" | "chat-json"
    tokens_in: int | None = None
    tokens_out: int | None = None
    llm: str = ""                    # which endpoint answered: "local" | "api" ("" = not routed)


def _root(base_url: str) -> str:
    b = (base_url or "").rstrip("/")
    return b[:-3] if b.endswith("/v1") else b


def first_json_object(text: str):
    """The first JSON object in text (handles ```json fences and chatter around it), or None."""
    if not text:
        return None
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    try:
        v = json.loads(t)
        return v if isinstance(v, dict) else None
    except Exception:  # noqa: BLE001
        pass
    start = t.find("{")
    while start != -1:
        depth, in_str, esc = 0, False, False
        for i in range(start, len(t)):
            ch = t[i]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
            elif ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    try:
                        v = json.loads(t[start:i + 1])
                        if isinstance(v, dict):
                            return v
                    except Exception:  # noqa: BLE001
                        break
                    break
        start = t.find("{", start + 1)
    return None


class LLM:
    """One shared async client. json_via: 'auto' (try llama.cpp /apply-template, fall back to chat on 404),
    'completion' or 'chat'."""

    def __init__(self, base_url: str = "http://127.0.0.1:18080/v1", model: str = "apertus", api_key: str = "none",
                 json_via: str = "auto", on_call: Callable | None = None, *, name: str = "local",
                 route: bool | None = None):
        self.base_url = (base_url or "http://127.0.0.1:18080/v1").rstrip("/")
        if not self.base_url.endswith("/v1"):
            self.base_url += "/v1"
        self.root = _root(self.base_url)
        self.model = model or "apertus"
        self.api_key = api_key or "none"
        # "schema" (the event's API): JSON by chat with response_format json_schema, the prompt unchanged
        self.json_via = json_via if json_via in ("auto", "completion", "chat", "schema") else "auto"
        self._template_ok: bool | None = None if self.json_via == "auto" else (self.json_via == "completion")
        self._schema_ok = self.json_via in ("auto", "schema")   # gateway JSON: response_format json_schema accepted
        self._send_kwargs = True       # chat_template_kwargs / logprobs accepted by the server
        self.on_call = on_call         # optional hook(dict) per HTTP-level call, for logging
        self._client: httpx.AsyncClient | None = None
        self._loop = None
        self._down_until = 0.0         # circuit breaker: monotonic time until which calls skip the model
        # ---- two models (HEMY_LLM_PRIMARY, module notes): this object is the local endpoint; _alt is the API's
        self.name = name
        self._last_ok: bool | None = None   # did this endpoint answer its last call usably (None: no call yet)
        self._trip_all = False         # the primary of two trips its own breaker on every job but the report
        self._tag = False              # two models: call records name the endpoint ("llm")
        self._alt: LLM | None = None
        self._fb_on = True
        self.share = FALLBACK_SHARE_DEFAULT
        self.choice: str | None = None  # the stage switch's choice (set_choice); None = the settings decide
        self._alts: dict[str, LLM] = {}   # API endpoints by model, kept so a switch never closes a running call
        self.last_call: dict | None = None   # the last call: which endpoint answered, how long, fallback used
        if route is None:
            route = name == "local"
        if route:
            cfg = route_config()
            if cfg["primary"] == "api":
                self._alt = LLM(cfg["api_url"], cfg["api_model"], cfg["api_key"], json_via="schema", on_call=on_call,
                                name="api", route=False)
                self._fb_on = bool(cfg["fallback"])
                self._alt._trip_all = self._fb_on
                self._tag = self._alt._tag = True
                self.share = cfg["share"]
                self._alts[self._alt.model] = self._alt
                log.info("Apertus: primary api (model %s), fallback %s; the API's address and key from "
                         "KEERA_BASE_URL / KEERA_API_KEY", self._alt.model, "local" if self._fb_on else "off")

    @property
    def routed(self) -> bool:
        return self._alt is not None

    def _order(self) -> list["LLM"]:
        return [self._alt, self] if self._fb_on else [self._alt]

    def current_choice(self) -> str:
        """The stage switch's name for what answers now: local | api-8b | api-70b (from the settings until switched)."""
        if self.choice:
            return self.choice
        if self._alt is None:
            return "local"
        return "api-70b" if self._alt.model == STAGE_MODELS["api-70b"] else "api-8b"

    def set_choice(self, choice: str) -> str:
        """The stage switch: local | api-8b | api-70b, from the next call on. A call that is running keeps the
        endpoint it started with (no client is closed here). Both breakers are reset. ValueError (plain words) when
        the choice is unknown or the API has no key."""
        if choice not in STAGE_CHOICES:
            raise ValueError("Unknown choice: use local, api-8b or api-70b.")
        if choice == "local":
            self._alt = None
            self._tag = False
        else:
            ok, why = api_ready()
            if not ok:
                raise ValueError(why)
            model = STAGE_MODELS[choice]
            alt = self._alts.get(model)
            if alt is None:
                cfg = route_config()
                alt = LLM(cfg["api_url"], model, cfg["api_key"], json_via="schema", on_call=self.on_call,
                          name="api", route=False)
                self.share = cfg["share"]
                self._alts[model] = alt
            alt._trip_all = True
            alt._tag = True
            self._fb_on = True
            self._tag = True
            self._alt = alt
        self.choice = choice
        self._down_until = 0.0
        for a in self._alts.values():
            a._down_until = 0.0
        log.info("Apertus: stage switch to %s", choice)
        return choice

    def _remember(self, r: "LLMResult", job: str, ep: "LLM | None", fallback: bool) -> None:
        self.last_call = {"llm": ep.name if ep is not None else "none", "model": ep.model if ep is not None else "",
                          "job": job, "ok": bool(r.ok), "ms": int(r.ms or 0), "fallback": bool(fallback),
                          "at": time.time()}

    def route_status(self) -> dict | None:
        """For GET /api/health: which endpoint is the primary and whether each answered its last call usably, and
        whether its breaker is open. No address, no key. None when only one model is configured (local) and the
        stage switch was never used. After a stage switch also "choice" and "last" (the last call)."""
        if self._alt is None and not self.choice:
            return None
        now = time.monotonic()
        if self._alt is None:
            out: dict = {"primary": "local", "fallback": "off",
                         "local": {"model": self.model, "last_ok": self._last_ok, "breaker_open": now < self._down_until}}
        else:
            out = {"primary": "api", "fallback": "local" if self._fb_on else "off"}
            for ep in self._order():
                out[ep.name] = {"model": ep.model, "last_ok": ep._last_ok, "breaker_open": now < ep._down_until}
        if self.choice:
            last = dict(self.last_call) if self.last_call else None
            if last:
                last["age_s"] = int(max(0.0, time.time() - last.pop("at", time.time())))
            out["choice"] = self.choice
            out["last"] = last
        return out

    async def _route(self, kind: str, call: Callable, timeout: float, job: str) -> LLMResult:
        """The same call to the primary, then once to the fallback when the primary did not answer usably. The
        primary gets `timeout`; the fallback what is left of it, at least share x timeout."""
        t0 = time.perf_counter()
        res: LLMResult | None = None
        first: tuple | None = None
        order = self._order()
        for ep in order:
            if ep._skip(job):
                continue
            t = timeout if first is None else max(timeout - (time.perf_counter() - t0), self.share * timeout)
            r = await call(ep, t)
            r.llm = ep.name
            ep._last_ok = bool(r.ok)
            if r.ok:
                if first is not None:
                    log.info("Apertus %s did not answer job %s (%s): answered by %s", first[0], job, first[1], ep.name)
                r.ms = int((time.perf_counter() - t0) * 1000)
                last_llm.set(ep.name)
                self._remember(r, job, ep, ep is not order[0])
                return r
            if first is None:
                first = (ep.name, (r.error or "")[:60])
            res = r
        last_llm.set("none")
        if res is None:   # both breakers open: the caller's code fallback
            res = LLMResult(False, ms=0, error="skipped: the model timed out recently", via=kind, llm="none")
            self._remember(res, job, None, True)
            return res
        res.ms = int((time.perf_counter() - t0) * 1000)
        self._remember(res, job, None, True)
        return res

    # ------------------------------------------------------------------------------------------ plumbing
    def _http(self) -> httpx.AsyncClient:
        loop = asyncio.get_running_loop()
        if self._client is None or self._client.is_closed or self._loop is not loop:
            headers = {"Content-Type": "application/json"}
            if self.api_key and self.api_key != "none":
                headers["Authorization"] = f"Bearer {self.api_key}"
            self._client = httpx.AsyncClient(headers=headers, timeout=httpx.Timeout(30.0, connect=2.0),
                                             limits=httpx.Limits(max_connections=8, max_keepalive_connections=4))
            self._loop = loop
        return self._client

    async def aclose(self):
        for alt in {id(a): a for a in [self._alt, *self._alts.values()] if a is not None}.values():
            await alt.aclose()
        if self._client is not None and not self._client.is_closed:
            try:
                await self._client.aclose()
            except Exception:  # noqa: BLE001
                pass

    async def _post(self, url: str, body: dict) -> httpx.Response:
        return await self._http().post(url, json=body)

    def _skip(self, job: str) -> bool:
        return job not in NO_SKIP_JOBS and time.monotonic() < self._down_until

    def _trip(self, job: str, why: str) -> None:
        # The primary of two models (a fallback model is there) trips on every job but the report: its timeouts
        # send the next calls to the other model, not to keyword rules.
        if BREAKER_S > 0 and (job not in NO_TRIP_JOBS or (self._trip_all and job not in NO_SKIP_JOBS)):
            self._down_until = time.monotonic() + BREAKER_S
            if self._trip_all:
                log.warning("Apertus %s %s (job %s): the other model for the next %.0f s", self.name, why, job,
                            BREAKER_S)
            else:
                log.warning("Apertus %s (job %s): code fallbacks for the next %.0f s", why, job, BREAKER_S)

    def _note(self, rec: dict):
        if self.on_call:
            if self._tag:
                rec = {**rec, "llm": self.name}
            try:
                self.on_call(rec)
            except Exception:  # noqa: BLE001
                pass

    # ------------------------------------------------------------------------------------------ calls
    async def chat(self, messages: list[dict], *, max_tokens: int = 200, temperature: float = 0.0,
                   logprobs: bool = False, top_logprobs: int = 8, timeout: float = 12.0, job: str = "chat",
                   stop: list[str] | None = None) -> LLMResult:
        if self._alt is not None:
            return await self._route("chat", lambda ep, t: ep._chat_one(
                messages, max_tokens=max_tokens, temperature=temperature, logprobs=logprobs,
                top_logprobs=top_logprobs, timeout=t, job=job, stop=stop), timeout, job)
        res = await self._chat_one(messages, max_tokens=max_tokens, temperature=temperature, logprobs=logprobs,
                                   top_logprobs=top_logprobs, timeout=timeout, job=job, stop=stop)
        return self._one_done(res, job)

    def _one_done(self, res: "LLMResult", job: str) -> "LLMResult":
        """One model (local): remember the call for the stage panel; the result itself is unchanged."""
        self._last_ok = bool(res.ok)
        self._remember(res, job, self if res.ok or res.ms else None, False)
        return res

    async def _chat_one(self, messages: list[dict], *, max_tokens: int = 200, temperature: float = 0.0,
                        logprobs: bool = False, top_logprobs: int = 8, timeout: float = 12.0, job: str = "chat",
                        stop: list[str] | None = None) -> LLMResult:
        t0 = time.perf_counter()
        if self._skip(job):
            res = LLMResult(False, ms=0, error="skipped: the model timed out recently", via="chat")
            self._note({"job": job, "via": "chat", "ok": False, "ms": 0, "error": res.error})
            return res
        try:
            return await asyncio.wait_for(self._chat(messages, max_tokens, temperature, logprobs, top_logprobs,
                                                     stop, t0, job), timeout)
        except asyncio.TimeoutError:
            res = LLMResult(False, ms=int((time.perf_counter() - t0) * 1000), error="timeout", via="chat")
            self._trip(job, "timed out")
        except Exception as e:  # noqa: BLE001
            res = LLMResult(False, ms=int((time.perf_counter() - t0) * 1000), error=f"{type(e).__name__}: {e}"[:300],
                            via="chat")
            if isinstance(e, httpx.TransportError):
                self._trip(job, type(e).__name__)
        self._note({"job": job, "via": "chat", "ok": False, "ms": res.ms, "error": res.error})
        return res

    async def _chat(self, messages, max_tokens, temperature, logprobs, top_logprobs, stop, t0, job,
                    response_format: dict | None = None) -> LLMResult:
        body: dict[str, Any] = {"model": self.model, "messages": messages, "max_tokens": max_tokens,
                                "temperature": temperature, "seed": SEED, "stream": False}
        if stop:
            body["stop"] = stop
        if response_format:
            body["response_format"] = response_format
        if self._send_kwargs:
            body["chat_template_kwargs"] = THINK_OFF
            if logprobs:
                body["logprobs"] = True
                body["top_logprobs"] = top_logprobs
        r = await self._post(self.base_url + "/chat/completions", body)
        if r.status_code in (400, 422) and response_format:
            ms = int((time.perf_counter() - t0) * 1000)
            return LLMResult(False, ms=ms, error=f"schema refused: http {r.status_code}", via="chat-schema")
        if r.status_code in (400, 422) and self._send_kwargs:
            # A gateway that rejects llama.cpp extras: retry once without them and remember.
            self._send_kwargs = False
            body.pop("chat_template_kwargs", None)
            body.pop("logprobs", None)
            body.pop("top_logprobs", None)
            body["reasoning_effort"] = "none"
            r = await self._post(self.base_url + "/chat/completions", body)
            if r.status_code in (400, 422):
                body.pop("reasoning_effort", None)
                r = await self._post(self.base_url + "/chat/completions", body)
        ms = int((time.perf_counter() - t0) * 1000)
        if r.status_code != 200:
            res = LLMResult(False, ms=ms, error=f"http {r.status_code}: {r.text[:200]}", via="chat")
            self._note({"job": job, "via": "chat", "ok": False, "ms": ms, "error": res.error})
            return res
        d = r.json()
        ch = (d.get("choices") or [{}])[0]
        msg = ch.get("message") or {}
        text = strip_reasoning(msg.get("content") or "")   # reasoning never reaches a guest or a parser
        top = []
        lp = ((ch.get("logprobs") or {}).get("content")) or []
        if lp:
            for x in lp[0].get("top_logprobs") or []:
                try:
                    top.append({"token": x.get("token", ""), "p": math.exp(float(x.get("logprob", -99)))})
                except Exception:  # noqa: BLE001
                    pass
        usage = d.get("usage") or {}
        ok = bool(text.strip())
        res = LLMResult(ok, text=text, ms=ms, top=top, via="chat", error=None if ok else "empty content",
                        tokens_in=usage.get("prompt_tokens"), tokens_out=usage.get("completion_tokens"))
        self._note({"job": job, "via": "chat", "ok": ok, "ms": ms, "tokens_in": res.tokens_in,
                    "tokens_out": res.tokens_out})
        return res

    async def label(self, messages: list[dict], *, timeout: float = 4.0, job: str = "label",
                    max_tokens: int = 4) -> LLMResult:
        """One letter or NONE: max_tokens 4, temperature 0, logprobs with top 8 first-token alternatives."""
        return await self.chat(messages, max_tokens=max_tokens, temperature=0.0, logprobs=True, top_logprobs=8,
                               timeout=timeout, job=job)

    async def text(self, messages: list[dict], *, max_tokens: int = 200, timeout: float = 12.0,
                   job: str = "text") -> LLMResult:
        return await self.chat(messages, max_tokens=max_tokens, temperature=0.0, timeout=timeout, job=job)

    async def json(self, messages: list[dict], schema: dict, *, max_tokens: int = 300, timeout: float = 12.0,
                   job: str = "json") -> LLMResult:
        """JSON constrained by schema: llama.cpp /apply-template + /completion; on a gateway chat with
        response_format json_schema (the prompt unchanged), or chat + parse when the gateway refuses that."""
        if self._alt is not None:
            return await self._route("json", lambda ep, t: ep._json_one(messages, schema, max_tokens=max_tokens,
                                                                        timeout=t, job=job), timeout, job)
        return self._one_done(await self._json_one(messages, schema, max_tokens=max_tokens, timeout=timeout, job=job),
                              job)

    async def _json_one(self, messages: list[dict], schema: dict, *, max_tokens: int = 300, timeout: float = 12.0,
                        job: str = "json") -> LLMResult:
        t0 = time.perf_counter()
        if self._skip(job):
            res = LLMResult(False, ms=0, error="skipped: the model timed out recently", via="json")
            self._note({"job": job, "via": "json", "ok": False, "ms": 0, "error": res.error})
            return res
        try:
            return await asyncio.wait_for(self._json(messages, schema, max_tokens, t0, job), timeout)
        except asyncio.TimeoutError:
            res = LLMResult(False, ms=int((time.perf_counter() - t0) * 1000), error="timeout", via="json")
            self._trip(job, "timed out")
        except Exception as e:  # noqa: BLE001
            res = LLMResult(False, ms=int((time.perf_counter() - t0) * 1000), error=f"{type(e).__name__}: {e}"[:300],
                            via="json")
            if isinstance(e, httpx.TransportError):
                self._trip(job, type(e).__name__)
        self._note({"job": job, "via": "json", "ok": False, "ms": res.ms, "error": res.error})
        return res

    async def _json(self, messages, schema, max_tokens, t0, job) -> LLMResult:
        if self._template_ok is not False:
            r = await self._post(self.root + "/apply-template", {"messages": messages,
                                                                 "chat_template_kwargs": THINK_OFF})
            if r.status_code == 200 and "prompt" in (r.json() or {}):
                self._template_ok = True
                prompt = r.json()["prompt"]
                c = await self._post(self.root + "/completion", {"prompt": prompt, "n_predict": max_tokens,
                                                                 "temperature": 0.0, "seed": SEED,
                                                                 "json_schema": schema})
                ms = int((time.perf_counter() - t0) * 1000)
                if c.status_code != 200:
                    res = LLMResult(False, ms=ms, error=f"http {c.status_code}: {c.text[:200]}", via="completion")
                    self._note({"job": job, "via": "completion", "ok": False, "ms": ms, "error": res.error})
                    return res
                d = c.json()
                text = strip_reasoning(d.get("content", "") or "")
                data = first_json_object(text)
                ok = isinstance(data, dict)
                res = LLMResult(ok, text=text, data=data, ms=ms, via="completion",
                                error=None if ok else ("truncated" if d.get("stop_type") == "limit" else "bad json"),
                                tokens_in=d.get("tokens_evaluated"), tokens_out=d.get("tokens_predicted"))
                self._note({"job": job, "via": "completion", "ok": ok, "ms": ms, "tokens_in": res.tokens_in,
                            "tokens_out": res.tokens_out})
                return res
            if r.status_code in (404, 405, 501):
                self._template_ok = False  # gateway: no llama.cpp endpoints
            else:
                ms = int((time.perf_counter() - t0) * 1000)
                return LLMResult(False, ms=ms, error=f"apply-template http {r.status_code}", via="completion")
        # Gateway: chat with response_format json_schema and the prompt unchanged (as llama.cpp's grammar does).
        if self._schema_ok and schema:
            rf = {"type": "json_schema", "json_schema": {"name": "answer", "schema": schema}}
            res = await self._chat(messages, max_tokens, 0.0, False, 0, JSON_RUNAWAY_STOP, t0, job, response_format=rf)
            if res.via != "chat-schema":
                data = first_json_object(res.text) if res.ok else None
                if isinstance(data, dict) or not res.ok:
                    return LLMResult(isinstance(data, dict), text=res.text, data=data, ms=res.ms, via="chat-schema",
                                     error=None if isinstance(data, dict) else (res.error or "bad json"),
                                     tokens_in=res.tokens_in, tokens_out=res.tokens_out)
                # Sat 5 Dec 12:55: the answer came back but is not JSON (the blank-line runaway, cut short by the stop
                # above after about 0.3 s). Asked in words, the same model answered 12 of 12 such questions as JSON in
                # about 0.6 s, so it is asked once more in words before the slower second model has to take over.
                # The callers check every field of the answer, as for any other JSON answer.
            else:
                self._schema_ok = False   # refused: ask for JSON in words from now on
        # Chat fallback (gateway): ask for JSON in words, parse the first object.
        keys = list((schema or {}).get("properties", {}).keys())
        msgs = [dict(m) for m in messages]
        hint = (" Reply with one JSON object only, with the keys " + ", ".join(keys) + ", and nothing else.") if keys \
            else " Reply with one JSON object only."
        if msgs and msgs[0].get("role") == "system":
            msgs[0]["content"] = msgs[0]["content"] + hint
        else:
            msgs.insert(0, {"role": "system", "content": hint.strip()})
        res = await self._chat(msgs, max_tokens, 0.0, False, 0, None, t0, job)
        data = first_json_object(res.text) if res.ok else None
        return LLMResult(isinstance(data, dict), text=res.text, data=data, ms=res.ms, via="chat-json",
                         error=None if isinstance(data, dict) else (res.error or "bad json"),
                         tokens_in=res.tokens_in, tokens_out=res.tokens_out)

    async def health(self, timeout: float = 2.5) -> dict:
        """{"ok", "latency_ms", "error"}: a cheap GET on /v1/models (works on llama.cpp and gateways). Two models:
        ok when the primary or the fallback answers (the primary 2.0 s, the fallback 1.5 s: inside the server's 4 s)."""
        if self._alt is None:
            return await self._health_one(timeout)
        h: dict = {"ok": False, "latency_ms": 0, "error": "no model"}
        for ep, t in zip(self._order(), (2.0, 1.5)):
            h = await ep._health_one(t)
            if h.get("ok"):
                return {**h, "llm": ep.name}
        return {**h, "llm": "none"}

    async def _health_one(self, timeout: float = 2.5) -> dict:
        t0 = time.perf_counter()
        try:
            r = await asyncio.wait_for(self._http().get(self.base_url + "/models"), timeout)
            ok = r.status_code == 200
            return {"ok": ok, "latency_ms": int((time.perf_counter() - t0) * 1000),
                    "error": None if ok else f"http {r.status_code}"}
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "latency_ms": int((time.perf_counter() - t0) * 1000),
                    "error": f"{type(e).__name__}: {e}"[:200] or type(e).__name__}


def tag_event(ev: dict) -> dict:
    """A porter event with the endpoint that answered its model call ("llm": "api" | "local" | "none"), when two
    models are configured; unchanged otherwise (the event of a call that did not route has no "llm")."""
    v = last_llm.get()
    if v and isinstance(ev, dict):
        last_llm.set(None)
        return {**ev, "llm": v}
    return ev


def from_env(on_call: Callable | None = None) -> LLM:
    return LLM(base_url=os.environ.get("LLM_BASE_URL", "http://127.0.0.1:18080/v1"),
               model=os.environ.get("LLM_NAME", "apertus"),
               api_key=os.environ.get("LLM_API_KEY", "none"),
               json_via=os.environ.get("LLM_JSON_VIA", "auto"),
               on_call=on_call)
