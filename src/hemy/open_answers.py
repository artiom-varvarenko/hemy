"""WAVE2.md C: one open question in shadow mode (HEMY_OPEN_ANSWERS=shadow).

After the last scored answer the guest is asked one open question about the stay (no options). The frozen reader
(hemy.open_reader, a byte copy of docs/core-task/bench) maps the words to entries of the hotel's WHOLE list for
that kind; code compares them with the stay's record and stores the verdict for staff. Nothing here changes the
score, the outcome, the key, the night call or any event: the only purpose is to measure the reader on real people.

Rules this module keeps (tests/test_open_answers.py checks each):
- the kind is drawn from what the guest has already been shown (the trace's families), never from the record;
- the reader gets only the kind's whole list, the words and the language: never the room, name, sid, stay or record;
- the guest gets the same thanks for every verdict, after 600 ms plus 0 to 120 ms; the reply never waits for the
  reader (one call at a time in the background; a failure or time-out is stored as not_read);
- the words are stored only in open_answers.sqlite (staff only, deleted with the state folder), never in an event,
  the audit table or a log line.
"""
from __future__ import annotations

import asyncio
import json
import logging
import random
import secrets
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Callable

from .config import iso

log = logging.getLogger("hemy.open_answers")

KINDS = ("bar", "restaurant", "minibar", "request_kinds")
# question family in the session's trace -> open kind (what the guest has already been shown)
FAMILY_KIND = {"bar": "bar", "restaurant": "restaurant", "minibar": "minibar", "requests": "request_kinds"}

MAX_CHARS = 300
WAIT_S = 30
REPLY_PAD_MS = 600          # every /open-answer reply goes out 600 ms after arrival ...
REPLY_JITTER_MS = 120       # ... plus 0 to 120 ms, whatever was said and whatever the reader does
ASKED_TTL_S = 30 * 60       # the asked oid and kind, in memory only
QUEUE_MAX = 50              # waiting reader jobs; beyond that the answer is stored as not_read ("queue full")
READ_WAIT_S = 75.0          # outer bound on one reading (the frozen reader: 2 tries of at most 30 s each)
VIA = ("voice", "typed", "skip")

QUESTION = {
    "bar": {"en": "What did you order at our bar?",
            "de": "Was haben Sie an unserer Bar bestellt?",
            "fr": "Qu'avez-vous commandé à notre bar ?",
            "it": "Che cosa ha ordinato al nostro bar?"},
    "restaurant": {"en": "What did you eat in our restaurant?",
                   "de": "Was haben Sie in unserem Restaurant gegessen?",
                   "fr": "Qu'avez-vous mangé dans notre restaurant ?",
                   "it": "Che cosa ha mangiato nel nostro ristorante?"},
    "minibar": {"en": "What did you take from the minibar in your room?",
                "de": "Was haben Sie aus der Minibar in Ihrem Zimmer genommen?",
                "fr": "Qu'avez-vous pris dans le minibar de votre chambre ?",
                "it": "Che cosa ha preso dal minibar della Sua camera?"},
    "request_kinds": {"en": "What did you ask us for during your stay?",
                      "de": "Worum haben Sie uns während Ihres Aufenthalts gebeten?",
                      "fr": "Que nous avez-vous demandé pendant votre séjour ?",
                      "it": "Che cosa ci ha chiesto durante il soggiorno?"},
}
THANKS = {"en": "Thank you. This helps us test Hemy.",
          "de": "Danke. Das hilft uns, Hemy zu testen.",
          "fr": "Merci. Cela nous aide à tester Hemy.",
          "it": "Grazie. Ci aiuta a testare Hemy."}

VERDICTS = ("credited", "credited_nothing", "wrong", "too_many", "category", "none", "not_read", "skipped", "no_stay")
ROW_FIELDS = ("sid", "created", "kind", "lang", "via", "words", "named", "categories", "nothing", "none", "record",
              "verdict", "path", "ms", "primed")


def _lang(lang: Any) -> str:
    return lang if lang in THANKS else "en"


def question_text(kind: str, lang: str) -> str:
    return QUESTION[kind][_lang(lang)]


def thanks_text(lang: str) -> str:
    return THANKS[_lang(lang)]


def pick_kind(trace: list, rng: Any) -> tuple[str, bool]:
    """The kind of the open question: uniform over the four kinds minus those whose family the guest has already
    been shown in this session's trace. Reads only the trace (what the guest saw), never the stay's record.
    All four shown: any of the four, primed = True."""
    shown = {FAMILY_KIND.get((e or {}).get("family")) for e in (trace or []) if isinstance(e, dict)}
    left = [k for k in KINDS if k not in shown]
    if not left:
        return rng.choice(list(KINDS)), True
    return rng.choice(left), False


def record_for(logs: dict, kind: str) -> list[str]:
    """Catalogue names in the stay's logs for the kind (code only; the reader never sees this)."""
    out: list[str] = []
    if kind in ("bar", "restaurant"):
        for r in logs.get("pos") or []:
            if r.get("outlet") == kind:
                out += [x for x in (r.get("items") or []) if isinstance(x, str)]
    elif kind == "minibar":
        out = [r.get("item") for r in logs.get("minibar") or [] if isinstance(r.get("item"), str)]
    elif kind == "request_kinds":
        out = [r.get("kind") for r in logs.get("requests") or [] if isinstance(r.get("kind"), str)]
    return list(dict.fromkeys(out))


def read_frozen(kind: str, entries: list, text: str, lang: str, base: str, model: str) -> tuple[dict, dict]:
    """One reading with the frozen reader. Only reader.BASE and reader.MODEL are set; seed stays None (labels from
    the system's randomness). Runs in a worker thread."""
    from .open_reader import reader as R
    R.BASE = (base or R.BASE).rstrip("/")
    R.MODEL = model or R.MODEL
    info: dict = {}
    reading = R.read_open_answer(kind, list(entries), text, lang, info=info)
    return reading, info


def judge(reading: dict, info: dict, record: list[str], known: bool) -> str:
    """Code's verdict. A reading the reader marks as failed (model error: its exact-name fallback) is not_read."""
    from .open_reader import reader as R
    if str(info.get("path") or "").startswith("fallback"):
        return "not_read"
    if not known:
        return "no_stay"
    return R.verdict(reading, record)


# ====================================================================== storage (staff only)
_SCHEMA = """
CREATE TABLE IF NOT EXISTS open_answers (
  sid TEXT PRIMARY KEY, oid TEXT, night TEXT, created TEXT, kind TEXT, lang TEXT, via TEXT, words TEXT,
  named TEXT DEFAULT '[]', categories TEXT DEFAULT '[]', "nothing" INTEGER DEFAULT 0, "none" INTEGER DEFAULT 0,
  record TEXT DEFAULT '[]', verdict TEXT, path TEXT, ms INTEGER, primed INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS open_answers_night ON open_answers (night);
"""
_JSON = ("named", "categories", "record")
_BOOL = ("nothing", "none", "primed")


class OpenStore:
    """open_answers.sqlite in the state folder that holds hemy.sqlite: deleted with it after the event."""

    def __init__(self, folder: Path):
        self.path = Path(folder) / "open_answers.sqlite"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self.db = sqlite3.connect(str(self.path), check_same_thread=False, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        with self._lock:
            self.db.execute("PRAGMA journal_mode=WAL")
            self.db.executescript(_SCHEMA)

    def get(self, sid: str) -> dict | None:
        with self._lock:
            r = self.db.execute("SELECT * FROM open_answers WHERE sid=?", (sid,)).fetchone()
        return self._out(r) if r else None

    def insert(self, row: dict) -> bool:
        """One row per session. False if the session already has one (nothing is stored again)."""
        cols = [c for c in row if c in _ALL_COLS]
        vals = [json.dumps(row[c], ensure_ascii=False) if c in _JSON else int(bool(row[c])) if c in _BOOL
                else row[c] for c in cols]
        with self._lock:
            cur = self.db.execute(f"INSERT OR IGNORE INTO open_answers ({','.join(f'"{c}"' for c in cols)}) "
                                  f"VALUES ({','.join('?' * len(cols))})", vals)
            return cur.rowcount == 1

    def update(self, sid: str, **cols: Any) -> None:
        keys = [c for c in cols if c in _ALL_COLS and c != "sid"]
        vals = [json.dumps(cols[c], ensure_ascii=False) if c in _JSON else int(bool(cols[c])) if c in _BOOL
                else cols[c] for c in keys]
        with self._lock:
            self.db.execute(f"UPDATE open_answers SET {', '.join(f'"{k}"=?' for k in keys)} WHERE sid=?",
                            (*vals, sid))

    def rows(self, night: str) -> list[dict]:
        with self._lock:
            rs = self.db.execute("SELECT * FROM open_answers WHERE night=? ORDER BY created", (night,)).fetchall()
        return [self._out(r) for r in rs]

    @staticmethod
    def _out(r: sqlite3.Row) -> dict:
        d = dict(r)
        for c in _JSON:
            try:
                d[c] = json.loads(d[c]) if d[c] else []
            except (TypeError, ValueError):
                d[c] = []
        for c in _BOOL:
            d[c] = bool(d[c])
        return d

    def close(self) -> None:
        with self._lock:
            self.db.close()


_ALL_COLS = {"sid", "oid", "night", "created", "kind", "lang", "via", "words", "named", "categories", "nothing",
             "none", "record", "verdict", "path", "ms", "primed"}


# ====================================================================== the service (one per app)
class OpenAnswers:
    """The open question of one server. `reader` can be replaced in tests (same signature as read_frozen)."""

    def __init__(self, hemy: Any, reader: Callable[..., tuple[dict, dict]] | None = None):
        self.h = hemy
        self.store = OpenStore(hemy.settings.state_dir)
        self.reader = reader or read_frozen
        self.rng = random.SystemRandom()
        self.asked: dict[str, dict] = {}       # sid -> {oid, kind, primed, t}: memory only, 30 min
        self.queue: asyncio.Queue | None = None
        self.worker: asyncio.Task | None = None
        self.read_wait_s = READ_WAIT_S
        self.pad_ms = REPLY_PAD_MS
        self.jitter_ms = REPLY_JITTER_MS

    # ------------------------------------------------------------ helpers
    def _session(self, sid: str) -> dict:
        from .engine import EngineError
        row = self.h.db.session_get(sid)
        if not row:
            raise EngineError("unknown_session", "No such session.", 404)
        return row

    def _sweep(self) -> None:
        now = time.monotonic()
        for k in [k for k, v in self.asked.items() if now - v["t"] > ASKED_TTL_S]:
            self.asked.pop(k, None)

    # ------------------------------------------------------------ POST /api/lostkey/{sid}/open
    def ask(self, sid: str) -> dict:
        from .engine import EngineError
        row = self._session(sid)
        st = row.get("state") or {}
        if row.get("status") == "cancelled":
            return {"open": None}
        if not st.get("result"):
            raise EngineError("not_finished", "The check is not finished yet.", 409)
        trace = row.get("trace") or st.get("trace") or []
        if not trace or self.store.get(sid):
            return {"open": None}
        self._sweep()
        a = self.asked.get(sid)
        if a is None:
            kind, primed = pick_kind(trace, self.rng)
            a = {"oid": secrets.token_hex(4), "kind": kind, "primed": primed, "t": time.monotonic()}
            self.asked[sid] = a
        lang = _lang(row.get("lang") or st.get("lang"))
        return {"open": {"oid": a["oid"], "kind": a["kind"], "text": question_text(a["kind"], lang),
                         "max_chars": MAX_CHARS, "wait_s": WAIT_S}}

    # ------------------------------------------------------------ POST /api/lostkey/{sid}/open-answer
    async def answer(self, sid: str, oid: Any, text: Any, via: Any) -> dict:
        """Store the answer (and queue the reading); the reply is the same for every case after 600 to 720 ms."""
        from .engine import EngineError
        t0 = time.monotonic()
        if not isinstance(oid, str):
            raise EngineError("stale_question", "This question is no longer open.", 409)
        if text is None:
            text = ""
        if not isinstance(text, str):
            raise EngineError("bad_text", "text must be a string.", 400)
        if via not in VIA:
            raise EngineError("bad_via", "via must be voice, typed or skip.", 400)
        row = self._session(sid)
        lang = _lang(row.get("lang") or (row.get("state") or {}).get("lang"))
        words = text.strip()[:MAX_CHARS]
        done = self.store.get(sid)
        if done is not None:
            if done.get("oid") != oid:
                raise EngineError("stale_question", "This question is no longer open.", 409)
        else:
            self._sweep()
            a = self.asked.get(sid)
            if a is None or a["oid"] != oid:
                raise EngineError("stale_question", "This question is no longer open.", 409)
            known, record = self._record(row, a["kind"])   # code only, for staff; the reply never depends on it
            base = {"sid": sid, "oid": oid, "night": row.get("hotel_night"), "created": iso(self.h.clock.now()),
                    "kind": a["kind"], "lang": lang, "via": via, "words": words, "named": [], "categories": [],
                    "nothing": False, "none": True, "record": record, "primed": a["primed"], "ms": None}
            if via == "skip" or not words:
                base.update(verdict="skipped", path="skip" if via == "skip" else "empty text", words="")
                self.store.insert(base)
            else:
                # stored at once as not_read (a crash or a full queue leaves it so); the worker fills in the reading
                base.update(verdict="not_read", path="queued")
                if self.store.insert(base):
                    self._enqueue(sid, a["kind"], words, lang, record, known)
            self.asked.pop(sid, None)
        await self._pad(t0)
        return {"ok": True, "text": thanks_text(lang)}

    async def _pad(self, t0: float) -> None:
        target = (self.pad_ms + self.rng.uniform(0, self.jitter_ms)) / 1000.0
        left = target - (time.monotonic() - t0)
        if left > 0:
            await asyncio.sleep(left)

    # ------------------------------------------------------------ the reader queue
    def _record(self, row: dict, kind: str) -> tuple[bool, list[str]]:
        """(the session has a stay, the stay's catalogue names of the kind). Never given to the reader."""
        stay = self.h.hotel.stay(row.get("stay_id")) if (row.get("known") and row.get("stay_id")) else None
        return stay is not None, (record_for(self.h.hotel.logs_for(stay), kind) if stay else [])

    def _enqueue(self, sid: str, kind: str, words: str, lang: str, record: list[str], known: bool) -> None:
        if self.h.mode == "replay":
            self.store.update(sid, verdict="not_read", path="replay")
            return
        if self.queue is None:
            self.queue = asyncio.Queue(maxsize=QUEUE_MAX)
        if self.worker is None or self.worker.done():
            self.worker = asyncio.get_running_loop().create_task(self._work())
        try:
            self.queue.put_nowait((sid, kind, words, lang, record, known))
        except asyncio.QueueFull:
            self.store.update(sid, verdict="not_read", path="queue full")

    async def _work(self) -> None:
        while True:
            job = await self.queue.get()
            try:
                await self._read_one(*job)
            except Exception as e:  # never let one answer stop the worker
                log.warning("open answer reading failed: %r", type(e).__name__)
                try:
                    self.store.update(job[0], verdict="not_read", path="error")
                except Exception:   # noqa: BLE001
                    pass
            finally:
                self.queue.task_done()

    async def _read_one(self, sid: str, kind: str, words: str, lang: str, record: list[str], known: bool) -> None:
        entries = [e for e in (self.h.hotel.catalog.get(kind) or []) if isinstance(e, str)]
        s = self.h.settings
        t0 = time.monotonic()
        task = asyncio.ensure_future(asyncio.to_thread(self.reader, kind, entries, words, lang,
                                                       s.llm_base_url, s.llm_name))
        try:
            reading, info = await asyncio.wait_for(asyncio.shield(task), self.read_wait_s)
        except asyncio.TimeoutError:
            self.store.update(sid, verdict="not_read", path="timeout", ms=int((time.monotonic() - t0) * 1000))
            try:   # one call at a time: wait for the thread before the next reading
                await task
            except Exception:   # noqa: BLE001
                pass
            return
        except Exception as e:  # noqa: BLE001
            self.store.update(sid, verdict="not_read", path=f"error: {type(e).__name__}",
                              ms=int((time.monotonic() - t0) * 1000))
            return
        verdict = judge(reading, info, record, known)   # code compares; the reader never saw the record
        self.store.update(sid, named=list(reading.get("named") or []), categories=list(reading.get("categories") or []),
                          nothing=bool(reading.get("nothing")), none=bool(reading.get("none")),
                          verdict=verdict, path=str(info.get("path") or "")[:60],
                          ms=int(info.get("ms_total") if info.get("ms_total") is not None
                                 else (time.monotonic() - t0) * 1000))

    async def drain(self) -> None:
        """Tests and tools: wait until every queued reading is stored."""
        if self.queue is not None:
            await self.queue.join()

    # ------------------------------------------------------------ GET /api/staff/open-answers
    def staff_rows(self, night: str) -> list[dict]:
        attempts = self.h.db.attempts()
        out = []
        for r in self.store.rows(night):
            srow = self.h.db.session_get(r["sid"]) or {}
            lab = attempts.get(r["sid"]) or {}
            row = {k: r.get(k) for k in ROW_FIELDS}
            row["outcome"] = srow.get("outcome")
            row["label"] = lab.get("kind") if isinstance(lab, dict) else None
            out.append(row)
        return out
