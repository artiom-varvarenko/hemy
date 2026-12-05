"""Hotel data access (mock PMS, tills, minibar, requests, Hemy check-in facts) and the sqlite state.

HotelData reads src/hotel/* (HEMY_DATA), keeps it in memory, reloads a file when it changes on disk,
and appends live desk/kiosk events to the same files (pms.json is rewritten atomically).

StateDB (HEMY_STATE/hemy.sqlite) keeps everything that must survive a restart: lost-key sessions,
templates used per stay, counters per room per hotel night, the global failed-session lock, the mock
outbox, flags, issued keys, attempt labels, kiosk check-in sessions and an audit log.
"""
from __future__ import annotations

import json
import os
import sqlite3
import threading
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import yaml

from .config import TZ, at, iso, parse_ts

LOG_KINDS = ("pos", "minibar", "requests", "hemy_checkin")


# ====================================================================== hotel data
class HotelData:
    def __init__(self, folder: Path):
        self.folder = Path(folder)
        self._lock = threading.RLock()
        self._mtimes: dict[str, float] = {}
        self.catalog: dict[str, list] = {}
        self.stays: list[dict] = []
        self.logs: dict[str, list[dict]] = {k: [] for k in LOG_KINDS}
        self._by_stay: dict[str, dict[str, list[dict]]] | None = None
        self.reload(force=True)

    # ---------------------------------------------------------------- loading
    def _path(self, name: str) -> Path:
        return self.folder / name

    def _files(self) -> dict[str, Path]:
        f = {"catalog": self._path("catalog.yaml"), "pms": self._path("pms.json")}
        for k in LOG_KINDS:
            f[k] = self._path(f"{k}.jsonl")
        return f

    def reload(self, force: bool = False) -> None:
        with self._lock:
            changed = False
            for key, p in self._files().items():
                m = p.stat().st_mtime if p.exists() else -1.0
                if not force and self._mtimes.get(key) == m:
                    continue
                self._mtimes[key] = m
                changed = True
                if key == "catalog":
                    self.catalog = yaml.safe_load(p.read_text(encoding="utf-8")) if p.exists() else {}
                elif key == "pms":
                    self.stays = json.loads(p.read_text(encoding="utf-8")) if p.exists() else []
                else:
                    self.logs[key] = self._read_jsonl(p)
            if changed:
                self._by_stay = None

    @staticmethod
    def _read_jsonl(p: Path) -> list[dict]:
        out = []
        if not p.exists():
            return out
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(rec, dict) and parse_ts(rec.get("ts")):
                out.append(rec)
        return out

    def fresh(self) -> "HotelData":
        """Reload whatever changed on disk (cheap: a few stat calls)."""
        self.reload()
        return self

    # ---------------------------------------------------------------- stays
    def stay(self, stay_id: str) -> dict | None:
        return next((s for s in self.stays if s.get("stay_id") == stay_id), None)

    def stay_by_ref(self, ref: str) -> dict | None:
        ref = (ref or "").strip().upper()
        return next((s for s in self.stays if (s.get("booking_ref") or "").upper() == ref), None)

    def in_house(self) -> list[dict]:
        return [s for s in self.stays if s.get("status") == "in_house"]

    def in_house_by_room(self, room: str) -> dict | None:
        cands = [s for s in self.in_house() if str(s.get("room")) == str(room)]
        if not cands:
            return None
        return max(cands, key=lambda s: s.get("checked_in_at") or "")

    def occupied_rooms(self, today) -> set[str]:
        occ = {str(s["room"]) for s in self.in_house() if s.get("room")}
        for s in self.stays:   # booked arrivals with a room already promised
            if s.get("status") == "booked" and s.get("room") and s.get("arrival", "") <= today.isoformat() < s.get("departure", ""):
                occ.add(str(s["room"]))
        return occ

    def save_stays(self) -> None:
        with self._lock:
            p = self._path("pms.json")
            tmp = p.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(self.stays, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            os.replace(tmp, p)
            self._mtimes["pms"] = p.stat().st_mtime
            self._by_stay = None

    def add_stay(self, stay: dict) -> dict:
        with self._lock:
            self.stays.append(stay)
            self.save_stays()
        return stay

    def remove_stays(self, stay_ids: set[str]) -> int:
        """Drop stays from pms.json (unconfirmed kiosk walk-ins that expired). Returns how many."""
        with self._lock:
            keep = [s for s in self.stays if s.get("stay_id") not in stay_ids]
            gone = len(self.stays) - len(keep)
            if gone:
                self.stays = keep
                self.save_stays()
            return gone

    def update_stay(self, stay_id: str, **fields) -> dict | None:
        with self._lock:
            s = self.stay(stay_id)
            if s is None:
                return None
            s.update(fields)
            self.save_stays()
            return s

    # ---------------------------------------------------------------- logs
    def append_log(self, kind: str, record: dict) -> dict:
        assert kind in LOG_KINDS
        with self._lock:
            p = self._path(f"{kind}.jsonl")
            with p.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
            self._mtimes[kind] = p.stat().st_mtime
            self.logs[kind].append(record)
            self._by_stay = None
        return record

    @staticmethod
    def stay_window(stay: dict) -> tuple[datetime, datetime]:
        """Time window in which un-tagged log lines of the room belong to this stay."""
        start = parse_ts(stay.get("checked_in_at"))
        if start is None:
            start = at(datetime.fromisoformat(stay["arrival"]).date(), "12:00")
        start = start - timedelta(minutes=30)
        end = parse_ts(stay.get("checked_out_at"))
        if end is None:
            end = at(datetime.fromisoformat(stay["departure"]).date(), "12:00")
        return start, end

    def _index(self) -> dict[str, dict[str, list[dict]]]:
        if self._by_stay is not None:
            return self._by_stay
        idx: dict[str, dict[str, list[dict]]] = {}
        by_room: dict[str, list[dict]] = {}
        for s in self.stays:
            if s.get("room") and s.get("status") in ("in_house", "checked_out"):
                by_room.setdefault(str(s["room"]), []).append(s)
        known_ids = {s.get("stay_id") for s in self.stays}
        for kind in LOG_KINDS:
            for rec in self.logs[kind]:
                if rec.get("verified") is False:
                    # written through a guest route without proof of the room (a request typed at the kiosk):
                    # kept for the reception, never evidence for a lost-key question, never in the answer shares
                    continue
                sid = rec.get("stay_id")
                if sid not in known_ids:
                    sid = None
                    ts = parse_ts(rec.get("ts"))
                    for s in by_room.get(str(rec.get("room")), []):
                        a, b = self.stay_window(s)
                        if ts and a <= ts < b:
                            sid = s["stay_id"]
                            break
                if sid:
                    idx.setdefault(sid, {k: [] for k in LOG_KINDS})[kind].append(rec)
        for d in idx.values():
            for k in LOG_KINDS:
                d[k].sort(key=lambda r: r.get("ts", ""))
        self._by_stay = idx
        return idx

    def logs_for(self, stay: dict | None) -> dict[str, list[dict]]:
        empty = {k: [] for k in LOG_KINDS}
        if not stay:
            return empty
        with self._lock:
            return self._index().get(stay.get("stay_id"), empty)

    def event_count(self, stay: dict) -> int:
        return sum(len(v) for v in self.logs_for(stay).values())


# ====================================================================== sqlite state
_SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS sessions (
  sid TEXT PRIMARY KEY, room TEXT, stay_id TEXT, known INTEGER, lang TEXT, hotel_night TEXT,
  started TEXT, ended TEXT, outcome TEXT, score REAL DEFAULT 0, n_questions INTEGER DEFAULT 0,
  caps TEXT DEFAULT '[]', trace TEXT DEFAULT '[]', seq INTEGER DEFAULT 1, status TEXT DEFAULT 'active',
  state TEXT DEFAULT '{}');
CREATE INDEX IF NOT EXISTS sessions_night ON sessions (hotel_night);
CREATE TABLE IF NOT EXISTS used_templates (stay_id TEXT, template_id TEXT, sid TEXT, ts TEXT,
  PRIMARY KEY (stay_id, template_id));
CREATE TABLE IF NOT EXISTS counters (room TEXT, hotel_night TEXT, sessions INTEGER DEFAULT 0,
  failed INTEGER DEFAULT 0, PRIMARY KEY (room, hotel_night));
CREATE TABLE IF NOT EXISTS nights (hotel_night TEXT PRIMARY KEY, failed INTEGER DEFAULT 0,
  locked INTEGER DEFAULT 0, reset_at TEXT);
CREATE TABLE IF NOT EXISTS outbox (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, kind TEXT, room TEXT,
  stay_id TEXT, sid TEXT, to_addr TEXT, text TEXT, status TEXT DEFAULT 'sent');
CREATE TABLE IF NOT EXISTS flags (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, stay_id TEXT, room TEXT,
  kind TEXT, sid TEXT, cleared INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS keys (room TEXT PRIMARY KEY, valid_until TEXT, outcome TEXT, sid TEXT, issued_at TEXT);
CREATE TABLE IF NOT EXISTS attempts (sid TEXT PRIMARY KEY, kind TEXT, participant TEXT, ts TEXT);
CREATE TABLE IF NOT EXISTS audit (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, kind TEXT, sid TEXT,
  room TEXT, data TEXT);
CREATE TABLE IF NOT EXISTS checkins (cid TEXT PRIMARY KEY, booking_ref TEXT, lang TEXT, created TEXT,
  step TEXT, data TEXT);
CREATE TABLE IF NOT EXISTS parked (owner TEXT, template_id TEXT, ts TEXT, data TEXT,
  PRIMARY KEY (owner, template_id));
CREATE TABLE IF NOT EXISTS calls (id TEXT PRIMARY KEY, sid TEXT, room TEXT, stay_id TEXT, lang TEXT, reason TEXT,
  created TEXT, hotel_night TEXT, state TEXT DEFAULT 'calling', decided_at TEXT, last_poll TEXT, key_until TEXT);
CREATE INDEX IF NOT EXISTS calls_night ON calls (hotel_night);
"""

_JSON_COLS = {"caps", "trace", "state", "data"}


class StateDB:
    def __init__(self, folder: Path):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.path = self.folder / "hemy.sqlite"
        self._lock = threading.RLock()
        self.db = sqlite3.connect(str(self.path), check_same_thread=False, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        with self._lock:
            self.db.execute("PRAGMA journal_mode=WAL")
            self.db.execute("PRAGMA synchronous=NORMAL")
            self.db.executescript(_SCHEMA)
            cols = {r[1] for r in self.db.execute("PRAGMA table_info(nights)").fetchall()}
            if "pause_until" not in cols:   # night pass: the growing pause after failed sessions
                self.db.execute("ALTER TABLE nights ADD COLUMN pause_until TEXT")

    def close(self) -> None:
        with self._lock:
            self.db.close()

    # ---------------------------------------------------------------- helpers
    def _rows(self, sql: str, args: tuple = ()) -> list[dict]:
        with self._lock:
            cur = self.db.execute(sql, args)
            out = []
            for r in cur.fetchall():
                d = dict(r)
                for k in _JSON_COLS & d.keys():
                    try:
                        d[k] = json.loads(d[k]) if d[k] else None
                    except (TypeError, json.JSONDecodeError):
                        pass
                out.append(d)
            return out

    def _row(self, sql: str, args: tuple = ()) -> dict | None:
        r = self._rows(sql, args)
        return r[0] if r else None

    def _exec(self, sql: str, args: tuple = ()) -> int:
        with self._lock:
            cur = self.db.execute(sql, args)
            return cur.lastrowid or cur.rowcount

    # ---------------------------------------------------------------- meta
    def meta_get(self, key: str, default: Any = None) -> Any:
        r = self._row("SELECT value FROM meta WHERE key=?", (key,))
        return json.loads(r["value"]) if r else default

    def meta_set(self, key: str, value: Any) -> None:
        self._exec("INSERT INTO meta(key, value) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                   (key, json.dumps(value)))

    # ---------------------------------------------------------------- sessions
    def session_insert(self, row: dict) -> None:
        row = dict(row)
        for k in _JSON_COLS & row.keys():
            row[k] = json.dumps(row[k], ensure_ascii=False)
        cols = ",".join(row)
        self._exec(f"INSERT INTO sessions({cols}) VALUES({','.join('?' * len(row))})", tuple(row.values()))

    def session_update(self, sid: str, **fields) -> None:
        if not fields:
            return
        sets, args = [], []
        for k, v in fields.items():
            sets.append(f"{k}=?")
            args.append(json.dumps(v, ensure_ascii=False) if k in _JSON_COLS else v)
        args.append(sid)
        self._exec(f"UPDATE sessions SET {', '.join(sets)} WHERE sid=?", tuple(args))

    def session_get(self, sid: str) -> dict | None:
        return self._row("SELECT * FROM sessions WHERE sid=?", (sid,))

    def sessions_for_night(self, night: str) -> list[dict]:
        return self._rows("SELECT * FROM sessions WHERE hotel_night=? ORDER BY started", (night,))

    def sessions_active(self) -> list[dict]:
        return self._rows("SELECT * FROM sessions WHERE status='active' ORDER BY started")

    def sessions_empty_since(self, ts: str) -> int:
        """Starts closed without any answer (cap "empty") that ended at or after ts (iso, same offset)."""
        r = self._row("SELECT COUNT(*) AS n FROM sessions WHERE ended >= ? AND caps LIKE '%\"empty\"%'", (ts,))
        return int(r["n"]) if r else 0

    def sessions_recent(self, limit: int = 50) -> list[dict]:
        return self._rows("SELECT * FROM sessions ORDER BY started DESC LIMIT ?", (limit,))

    # ---------------------------------------------------------------- templates used per stay
    def used_templates(self, stay_id: str) -> set[str]:
        return {r["template_id"] for r in self._rows("SELECT template_id FROM used_templates WHERE stay_id=?", (stay_id,))}

    def mark_used(self, stay_id: str, template_id: str, sid: str, ts: str) -> None:
        self._exec("INSERT OR IGNORE INTO used_templates(stay_id, template_id, sid, ts) VALUES(?,?,?,?)",
                   (stay_id, template_id, sid, ts))

    def clear_used(self, stay_id: str) -> None:
        self._exec("DELETE FROM used_templates WHERE stay_id=?", (stay_id,))
        self.park_clear(stay_id)

    def unmark_used(self, stay_id: str, template_id: str, sid: str) -> None:
        """A start without any answer gives its template back (only if this session used it up)."""
        self._exec("DELETE FROM used_templates WHERE stay_id=? AND template_id=? AND sid=?", (stay_id, template_id, sid))

    # ---------------------------------------------------------------- parked questions (night pass)
    # A question shown in a start without any answer keeps its options: the next time that template is asked for
    # the same stay (or the same unknown room), the same options come back. Repeated empty starts therefore
    # show nothing new (no option list to intersect) and use up none of the guest's questions.
    def park_put(self, owner: str, template_id: str, ts: str, data: dict) -> None:
        self._exec("INSERT INTO parked(owner, template_id, ts, data) VALUES(?,?,?,?) "
                   "ON CONFLICT(owner, template_id) DO NOTHING",
                   (owner, template_id, ts, json.dumps(data, ensure_ascii=False)))

    def park_get(self, owner: str, template_id: str) -> dict | None:
        r = self._row("SELECT data FROM parked WHERE owner=? AND template_id=?", (owner, template_id))
        return r["data"] if r and isinstance(r.get("data"), dict) else None

    def parked_templates(self, owner: str) -> set[str]:
        """The templates parked for this owner: shown without an answer (they still block related questions)."""
        return {r["template_id"] for r in self._rows("SELECT template_id FROM parked WHERE owner=?", (owner,))}

    def park_drop(self, owner: str, template_id: str) -> None:
        self._exec("DELETE FROM parked WHERE owner=? AND template_id=?", (owner, template_id))

    def park_clear(self, owner: str | None = None) -> None:
        if owner is None:
            self._exec("DELETE FROM parked")
        else:
            self._exec("DELETE FROM parked WHERE owner=?", (owner,))

    # ---------------------------------------------------------------- counters and lock
    def counter(self, room: str, night: str) -> dict:
        r = self._row("SELECT sessions, failed FROM counters WHERE room=? AND hotel_night=?", (room, night))
        return r or {"sessions": 0, "failed": 0}

    def counter_add(self, room: str, night: str, sessions: int = 0, failed: int = 0) -> dict:
        self._exec("INSERT INTO counters(room, hotel_night, sessions, failed) VALUES(?,?,?,?) "
                   "ON CONFLICT(room, hotel_night) DO UPDATE SET sessions=sessions+excluded.sessions, "
                   "failed=failed+excluded.failed", (room, night, sessions, failed))
        return self.counter(room, night)

    def counter_refund(self, room: str, night: str) -> dict:
        """A start without any answer uses up no try of the room (night pass, HEMY_HOTEL_LOCK alert or off)."""
        self._exec("UPDATE counters SET sessions=MAX(0, sessions-1) WHERE room=? AND hotel_night=?", (room, night))
        return self.counter(room, night)

    def counters_for_night(self, night: str) -> dict[str, dict]:
        return {r["room"]: {"sessions": r["sessions"], "failed": r["failed"]}
                for r in self._rows("SELECT * FROM counters WHERE hotel_night=? ORDER BY room", (night,))}

    def reset_room(self, room: str, night: str) -> None:
        self._exec("DELETE FROM counters WHERE room=? AND hotel_night=?", (room, night))

    def night(self, night: str) -> dict:
        r = self._row("SELECT failed, locked, reset_at, pause_until FROM nights WHERE hotel_night=?", (night,))
        return r or {"failed": 0, "locked": 0, "reset_at": None, "pause_until": None}

    def night_pause(self, night: str, until: str) -> None:
        """Self-service pauses until `until` (iso; the caller passes the later of the old and the new end)."""
        self._exec("INSERT INTO nights(hotel_night, pause_until) VALUES(?, ?) "
                   "ON CONFLICT(hotel_night) DO UPDATE SET pause_until=excluded.pause_until", (night, until))

    def night_fail(self, night: str, lock_at: int) -> dict:
        self._exec("INSERT INTO nights(hotel_night, failed) VALUES(?, 1) "
                   "ON CONFLICT(hotel_night) DO UPDATE SET failed=failed+1", (night,))
        n = self.night(night)
        if n["failed"] >= lock_at and not n["locked"]:
            self._exec("UPDATE nights SET locked=1 WHERE hotel_night=?", (night,))
            n = self.night(night)
        return n

    def night_reset(self, night: str, ts: str) -> None:
        self._exec("INSERT INTO nights(hotel_night, failed, locked, reset_at, pause_until) VALUES(?, 0, 0, ?, NULL) "
                   "ON CONFLICT(hotel_night) DO UPDATE SET failed=0, locked=0, reset_at=excluded.reset_at, "
                   "pause_until=NULL", (night, ts))
        self._exec("DELETE FROM counters WHERE hotel_night=?", (night,))

    # ---------------------------------------------------------------- outbox, flags, keys, labels
    def outbox_add(self, ts: str, kind: str, room: str, stay_id: str, sid: str, to_addr: str, text: str) -> int:
        return self._exec("INSERT INTO outbox(ts, kind, room, stay_id, sid, to_addr, text) VALUES(?,?,?,?,?,?,?)",
                          (ts, kind, room, stay_id, sid, to_addr, text))

    def outbox(self, limit: int = 100) -> list[dict]:
        return self._rows("SELECT * FROM outbox ORDER BY id DESC LIMIT ?", (limit,))

    def flag_add(self, ts: str, stay_id: str, room: str, kind: str, sid: str) -> None:
        self._exec("INSERT INTO flags(ts, stay_id, room, kind, sid) VALUES(?,?,?,?,?)", (ts, stay_id, room, kind, sid))

    def flags(self, limit: int = 100) -> list[dict]:
        return self._rows("SELECT * FROM flags WHERE cleared=0 ORDER BY id DESC LIMIT ?", (limit,))

    def key_issue(self, room: str, valid_until: str, outcome: str, sid: str, ts: str) -> None:
        self._exec("INSERT INTO keys(room, valid_until, outcome, sid, issued_at) VALUES(?,?,?,?,?) "
                   "ON CONFLICT(room) DO UPDATE SET valid_until=excluded.valid_until, outcome=excluded.outcome, "
                   "sid=excluded.sid, issued_at=excluded.issued_at", (room, valid_until, outcome, sid, ts))

    def key_get(self, room: str) -> dict | None:
        return self._row("SELECT * FROM keys WHERE room=?", (room,))

    def key_clear(self, room: str) -> None:
        self._exec("DELETE FROM keys WHERE room=?", (room,))

    def attempt_set(self, sid: str, kind: str, participant: str | None, ts: str) -> None:
        self._exec("INSERT INTO attempts(sid, kind, participant, ts) VALUES(?,?,?,?) "
                   "ON CONFLICT(sid) DO UPDATE SET kind=excluded.kind, participant=excluded.participant, ts=excluded.ts",
                   (sid, kind, participant, ts))

    def attempts(self) -> dict[str, dict]:
        return {r["sid"]: r for r in self._rows("SELECT * FROM attempts")}

    # ---------------------------------------------------------------- audit
    def audit(self, ts: str, kind: str, sid: str | None = None, room: str | None = None, data: Any = None) -> None:
        self._exec("INSERT INTO audit(ts, kind, sid, room, data) VALUES(?,?,?,?,?)",
                   (ts, kind, sid, room, json.dumps(data, ensure_ascii=False) if data is not None else None))

    def audit_recent(self, limit: int = 200) -> list[dict]:
        return self._rows("SELECT * FROM audit ORDER BY id DESC LIMIT ?", (limit,))

    def alerts_for_night(self, night: str, limit: int = 50) -> list[dict]:
        """Staff alerts (audit kind "alert") of one hotel night, newest first."""
        rows = self._rows("SELECT ts, room, data FROM audit WHERE kind='alert' ORDER BY id DESC LIMIT ?", (limit * 4,))
        out = [{"ts": r["ts"], "room": r["room"], **(r["data"] or {})} for r in rows
               if isinstance(r.get("data"), dict) and r["data"].get("night") == night]
        return out[:limit]

    # ---------------------------------------------------------------- night calls (docs/night/NIGHT-CALL.md)
    # One row per hand-over to the night manager: calling -> seen -> key | coming. The id is the robot screen's only
    # handle on its call (it is in no public event and no log line).
    def call_insert(self, rec: dict) -> None:
        cols = ("id", "sid", "room", "stay_id", "lang", "reason", "created", "hotel_night", "state")
        self._exec(f"INSERT INTO calls({','.join(cols)}) VALUES({','.join('?' * len(cols))})",
                   tuple(rec.get(c) for c in cols))

    def call_get(self, call_id: str) -> dict | None:
        return self._row("SELECT * FROM calls WHERE id=?", (call_id,))

    def calls_for_night(self, night: str) -> list[dict]:
        return self._rows("SELECT * FROM calls WHERE hotel_night=? ORDER BY created DESC, rowid DESC", (night,))

    def call_poll(self, call_id: str, ts: str) -> dict | None:
        """The robot screen asked for its call: stamp last_poll (the guest is still at Hemy). None: no such call."""
        with self._lock:
            cur = self.db.execute("UPDATE calls SET last_poll=? WHERE id=?", (ts, call_id))
            if cur.rowcount != 1:
                return None
        return self.call_get(call_id)

    def call_move(self, call_id: str, to: str, from_states: tuple, decided_at: str | None = None,
                  key_until: str | None = None) -> bool:
        """calling/seen -> `to`, only from one of `from_states` (check and change in one statement: two taps at the
        same moment cannot both release a key). True when this call changed the row."""
        marks = ",".join("?" * len(from_states))
        with self._lock:
            cur = self.db.execute(
                f"UPDATE calls SET state=?, decided_at=COALESCE(?, decided_at), key_until=COALESCE(?, key_until) "
                f"WHERE id=? AND state IN ({marks})", (to, decided_at, key_until, call_id, *from_states))
            return cur.rowcount == 1

    # ---------------------------------------------------------------- kiosk check-in sessions
    def checkin_put(self, cid: str, booking_ref: str, lang: str, created: str, step: str, data: dict,
                    restamp: bool = False) -> None:
        """restamp=True also replaces `created` (the moment the check-in was finished)."""
        self._exec("INSERT INTO checkins(cid, booking_ref, lang, created, step, data) VALUES(?,?,?,?,?,?) "
                   "ON CONFLICT(cid) DO UPDATE SET step=excluded.step, data=excluded.data, lang=excluded.lang"
                   + (", created=excluded.created" if restamp else ""),
                   (cid, booking_ref, lang, created, step, json.dumps(data, ensure_ascii=False)))

    def checkin_get(self, cid: str) -> dict | None:
        return self._row("SELECT * FROM checkins WHERE cid=?", (cid,))


def now_iso(clock) -> str:
    return iso(clock.now())


__all__ = ["HotelData", "StateDB", "LOG_KINDS", "TZ", "now_iso"]
