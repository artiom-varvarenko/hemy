"""In-process pub/sub for the live event stream (GET /api/stream, Server-Sent Events).

Event names and payloads: contract section 9. Never put an answer or a correct option into an event.

Two views (docs/HARDENING.md): staff (with the staff token) get every event as published. Everyone else gets
the public view: only `key_issued`, cut down to what the door page shows. No session id, no question text, no
evidence, weight or score, no room of a check-in ever reaches a client without the token.
"""
from __future__ import annotations

import asyncio
import json
import time
from collections import deque
from typing import Any, AsyncIterator

from .config import parse_ts

EVENT_NAMES = ("session_started", "question", "evidence", "decision", "key_issued", "checkin", "notice", "porter",
               "handover", "alert",   # alert (night pass): staff-only alerts {kind, at, night, room, ...}
               "call")                # call (night call): staff-only {id, state, room, reason, at} on every change


def night_key_end(valid_until: Any) -> str | None:
    """The end of a key as a client without the staff token may see it: only when it is the public 07:00 of a
    night key. Any other end (a key until checkout, or a night key cut at 11:00 on the departure morning) would
    tell the departure day, which is the answer to a lost-key question."""
    ts = parse_ts(valid_until)
    return valid_until if ts is not None and (ts.hour, ts.minute) == (7, 0) else None


def public_view(event: str, data: dict[str, Any]) -> dict[str, Any] | None:
    """What a client without the staff token may see of an event; None = nothing.
    key_issued: the room and, only when the key ends at the public 07:00, that end (night_key_end)."""
    if event != "key_issued" or not isinstance(data, dict):
        return None
    end = night_key_end(data.get("valid_until"))
    return {"room": data.get("room"), "valid_until": end, "until_checkout": end is None}


class EventBus:
    def __init__(self, history: int = 200):
        self._subs: set[asyncio.Queue] = set()
        self.recent: deque[dict] = deque(maxlen=history)   # for late subscribers and debugging
        self._seq = 0

    def publish(self, event: str, data: dict[str, Any]) -> None:
        """Non-blocking; safe to call from any coroutine on the server's event loop."""
        self._seq += 1
        item = {"id": self._seq, "event": event, "data": data, "t": time.time()}
        self.recent.append(item)
        for q in list(self._subs):
            try:
                q.put_nowait(item)
            except asyncio.QueueFull:   # a stuck client loses events rather than blocking Hemy
                pass

    def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=500)
        self._subs.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        self._subs.discard(q)

    def recent_view(self, limit: int = 50, staff: bool = False) -> list[dict]:
        """The last events as {"event", "data"}; without the staff token only their public view."""
        limit = max(1, min(int(limit), self.recent.maxlen or 200))
        out = []
        for e in list(self.recent)[-limit:]:
            data = e["data"] if staff else public_view(e["event"], e["data"])
            if data is not None:
                out.append({"event": e["event"], "data": data})
        return out

    async def sse(self, ping_s: float = 15.0, staff: bool = False) -> AsyncIterator[dict]:
        """Async generator of sse-starlette messages (staff: every event; else the public view only)."""
        q = self.subscribe()
        try:
            while True:
                try:
                    item = await asyncio.wait_for(q.get(), timeout=ping_s)
                except asyncio.TimeoutError:
                    yield {"comment": "ping"}
                    continue
                data = item["data"] if staff else public_view(item["event"], item["data"])
                if data is None:
                    continue
                msg = {"event": item["event"], "data": json.dumps(data, ensure_ascii=False)}
                if staff:   # the running number would tell a public client how many events it did not get
                    msg["id"] = str(item["id"])
                yield msg
        finally:
            self.unsubscribe(q)
