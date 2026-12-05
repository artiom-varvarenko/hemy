"""Check-in at Hemy (kiosk), walk-ins, the teammates' desk console and assistant logging.

Kiosk check-in: find the booking (or walk in) -> start -> mock document scan (synthetic fields consistent
with the booking; no image, nothing stored) -> confirm the registration form + one notice -> room key.
The desk console logs real desk events (check-ins, minibar box items, bar orders, requests, Hemy topics)
into the same mock hotel files the lost-key questions read.
"""
from __future__ import annotations

import hashlib
import random
import secrets
from datetime import date, datetime, timedelta
from typing import Any

from . import config
from .config import (BREAKFAST_HOURS, BREAKFAST_HOURS_WEEKEND, BREAKFAST_WHERE, CHECKOUT_TIME, SESSIONS_PER_ROOM_NIGHT,
                     WALKINS_PER_NIGHT, WIFI_NETWORK, at, hotel_night, iso)
from .engine import EngineError
from .events import EventBus
from .i18n import VALUE_LABELS, fold, lang_or_en
from .questions import parse_destination, parse_time
from .store import HotelData, StateDB

REF_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
_NATIONALITY = {"de": ["CHE", "DEU", "AUT"], "fr": ["CHE", "FRA", "BEL"], "it": ["CHE", "ITA"],
                "en": ["GBR", "IRL", "NLD", "USA"]}
_SYNTH_SURNAMES = ["Muster", "Beispiel", "Exemple", "Esempio", "Sample"]
# what is kept of a taxi request: the time and the kind of destination, never the guest's words
_DEST_WORDS = {"dest:airport": "airport", "dest:station": "station", "dest:badischer": "Badischer Bahnhof",
               "dest:messe": "Messe", "dest:city_centre": "city centre"}
_NO_DETAIL_KINDS = ("extra_towels", "extra_pillow", "luggage_storage", "parking", "iron")


def _h(*parts: Any) -> random.Random:
    """Deterministic RNG from text (mock scanner: the same booking always scans the same way)."""
    return random.Random(int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:12], 16))


def name_short(stay: dict) -> str:
    g = (stay.get("guests") or [{}])[0]
    first, last = (g.get("first") or "").strip(), (g.get("last") or "").strip()
    if first and last:
        return f"{first[0]}. {last}"
    return first or last or "Guest"


def match_item(stay: dict) -> dict:
    """What the kiosk's booking cards show (name, dates, nights, room type) and the reference to start with.
    Night pass: no party size and no breakfast (they are answers of lost-key questions, and the card does not
    show them)."""
    return {"booking_ref": stay["booking_ref"], "name": name_short(stay), "arrival": stay["arrival"],
            "departure": stay["departure"], "nights": stay["nights"], "room_type": stay.get("room_type")}


def _int(v: Any, lo: int, hi: int, default: int) -> int:
    try:
        x = int(v)
    except (TypeError, ValueError, OverflowError):   # OverflowError: int(float("inf"))
        return default
    return max(lo, min(hi, x))


WALKIN_PENDING_MIN = 15   # an unconfirmed kiosk walk-in is dropped after this long (night pass)
WALKIN_PENDING_MAX = 10   # at most this many unconfirmed walk-ins at once; a new one pushes out the oldest


class HotelOps:
    def __init__(self, hotel: HotelData, db: StateDB, events: EventBus, clock: config.HotelClock):
        self.hotel, self.db, self.events, self.clock = hotel, db, events, clock
        self.rng = random.SystemRandom()
        self.hotel_state = None   # engine.hotel_state (set by api.Hemy): the stop or pause for the desk list

    # ---------------------------------------------------------------- shared helpers
    def _today(self) -> date:
        return hotel_night(self.clock.now())

    def _new_ref(self) -> str:
        refs = {s.get("booking_ref") for s in self.hotel.stays}
        while True:
            r = "HA" + "".join(self.rng.choice(REF_CHARS) for _ in range(4))
            if r not in refs:
                return r

    def _new_stay_id(self) -> str:
        n = 0
        for s in self.hotel.stays:
            sid = str(s.get("stay_id") or "")
            if sid[1:].isdigit():
                n = max(n, int(sid[1:]))
        return f"S{n + 1:04d}"

    def all_rooms(self) -> list[str]:
        rooms = set(config.all_rooms())
        rooms |= {str(s["room"]) for s in self.hotel.stays if s.get("room") and config.room_info(str(s["room"]))}
        return sorted(rooms)

    def free_rooms(self) -> list[str]:
        occ = self.hotel.occupied_rooms(self._today())
        return [r for r in self.all_rooms() if r not in occ]

    def assign_room(self, room_type: str | None, adults: int, children: int) -> str:
        """A free room: the booked type, else one that fits the party, else any. Floors 5-9 first: the synthetic
        guests live on floors 1-4, and their rooms keep the departed guests' requests and bar orders in the lists
        by room (night pass, regression finding 5; the runbook promised floors 5-9)."""
        free = self.free_rooms()
        if not free:
            raise EngineError("hotel_full", "No free room.", 409)
        same = [r for r in free if room_type and config.room_info(r)["room_type"] == room_type]
        fits = [r for r in free if config.room_fits(config.room_info(r)["room_type"], adults, children)]
        high = lambda rooms: [r for r in rooms if config.room_info(r)["floor"] >= 5]   # noqa: E731
        return self.rng.choice(high(same) or high(fits) or same or fits or high(free) or free)

    @staticmethod
    def room_type_for(adults: int, children: int) -> str:
        if children:
            return "Family room, courtyard"
        return "Double, courtyard" if adults >= 2 else "Single, courtyard"

    def _publish_checkin(self, room: str, via: str) -> None:
        self.events.publish("checkin", {"room": room, "via": via})

    # ---------------------------------------------------------------- kiosk check-in
    def find(self, query: str, lang: str | None = None) -> dict:
        q = fold(query or "")
        if len(q) < 2:
            return {"matches": []}
        today = self._today()
        lo, hi = (today - timedelta(days=1)).isoformat(), (today + timedelta(days=1)).isoformat()
        out = []
        for s in self.hotel.fresh().stays:
            if s.get("status") != "booked" or not (lo <= s.get("arrival", "") <= hi):
                continue
            if s.get("walk_in"):   # a kiosk walk-in starts its check-in at once; nobody needs to search for it
                continue
            if q.upper() == (s.get("booking_ref") or "").upper() or fold(s.get("booking_ref") or "") == q:
                out.insert(0, s)
                continue
            # the whole first or last name, never a prefix: three letters must not list other people's bookings
            names = [fold(x) for g in (s.get("guests") or [])[:2] for x in (g.get("first"), g.get("last")) if x]
            if q in names:
                out.append(s)
        return {"matches": [match_item(s) for s in out[:3]]}

    def walkin(self, body: dict) -> dict:
        first = str(body.get("first") or "").strip()[:40]
        if not first:
            raise EngineError("missing_first", "First name is required.")
        lang = lang_or_en(body.get("lang"))
        nights = _int(body.get("nights"), 1, 3, 1)
        adults = _int(body.get("adults"), 1, 2, 1)
        children = _int(body.get("children"), 0, 2, 0)
        today = self._today()
        now = self.clock.now()
        pending = self._expire_walkins(now)
        # only walk-ins that were checked in count (night pass): unconfirmed ones expire after 15 minutes
        done = [s for s in self.hotel.stays if s.get("walk_in") and s.get("arrival") == today.isoformat()
                and s.get("status") != "booked"]
        if len(done) >= WALKINS_PER_NIGHT:   # the other free rooms stay for the reception desk
            raise EngineError("walkin_limit", "Please ask at the reception.", 409)
        if len(pending) >= WALKIN_PENDING_MAX:   # a flood of bare walk-ins pushes out the oldest, never blocks
            oldest = sorted(pending, key=lambda x: str(x.get("created_at") or ""))[:len(pending) - WALKIN_PENDING_MAX + 1]
            self.hotel.remove_stays({x["stay_id"] for x in oldest})
        stay = {
            "stay_id": self._new_stay_id(), "booking_ref": self._new_ref(), "room": None,
            "room_type": self.room_type_for(adults, children), "guests": [{"first": first, "last": ""}],
            "adults": adults, "children": children, "solo": adults + children == 1,
            "arrival": today.isoformat(), "departure": (today + timedelta(days=nights)).isoformat(), "nights": nights,
            "channel": None, "booked_by": "guest", "price_band": None, "breakfast": bool(body.get("breakfast")),
            "special_requests": [], "card_type": None, "arrival_window": None,
            "email_masked": f"{fold(first)[:1] or 'g'}•••@guest.example.org", "lang": lang,
            "status": "booked", "checked_in_at": None, "checked_in_via": None,
            "participant": (str(body.get("participant")).strip()[:12] or None) if body.get("participant") else None,
            "source": "hemy", "walk_in": True, "created_at": iso(now),
        }
        self.hotel.add_stay(stay)
        self.db.audit(iso(self.clock.now()), "walkin", None, None, {"stay_id": stay["stay_id"]})
        return match_item(stay)

    def _expire_walkins(self, now: datetime) -> list[dict]:
        """Drop kiosk walk-ins that were never confirmed within WALKIN_PENDING_MIN (no created_at: from before the
        night pass, dropped). Returns the unconfirmed walk-ins that are left."""
        cut = now - timedelta(minutes=WALKIN_PENDING_MIN)
        pending, gone = [], set()
        for s in self.hotel.fresh().stays:
            if not (s.get("walk_in") and s.get("status") == "booked"):
                continue
            made = config.parse_ts(s.get("created_at"))
            if made is None or made < cut:
                gone.add(s["stay_id"])
            else:
                pending.append(s)
        if gone:
            self.hotel.remove_stays(gone)
        return pending

    def clear_unconfirmed_walkins(self) -> int:
        """The staff reset: every kiosk walk-in that was not checked in is dropped."""
        ids = {s["stay_id"] for s in self.hotel.fresh().stays if s.get("walk_in") and s.get("status") == "booked"}
        return self.hotel.remove_stays(ids) if ids else 0

    def start(self, booking_ref: str, lang: str | None) -> dict:
        stay = self.hotel.fresh().stay_by_ref(booking_ref)
        if not stay:
            raise EngineError("unknown_booking", "No such booking.", 404)
        if stay.get("status") != "booked":
            raise EngineError("already_checked_in", "This booking is already checked in.", 409)
        cid = secrets.token_urlsafe(9)
        lang = lang_or_en(lang)
        self.db.checkin_put(cid, stay["booking_ref"], lang, iso(self.clock.now()), "started", {})
        return {"cid": cid, "stay": match_item(stay)}

    def _checkin(self, cid: str) -> tuple[dict, dict]:
        c = self.db.checkin_get(cid)
        if not c:
            raise EngineError("unknown_checkin", "No such check-in.", 404)
        stay = self.hotel.fresh().stay_by_ref(c["booking_ref"])
        if not stay:
            raise EngineError("unknown_booking", "No such booking.", 404)
        return c, stay

    def document(self, cid: str, kind: str | None) -> dict:
        """Mock scanner: synthetic fields consistent with the booking. No image is taken or stored."""
        c, stay = self._checkin(cid)
        kind = kind if kind in ("passport", "id_card") else "passport"
        g = (stay.get("guests") or [{}])[0]
        r = _h(stay["booking_ref"], kind)
        surname = (g.get("last") or "").strip() or r.choice(_SYNTH_SURNAMES)
        nat = r.choice(_NATIONALITY.get(stay.get("lang") or "en", _NATIONALITY["en"]))
        born = date(r.randint(1958, 2002), r.randint(1, 12), r.randint(1, 28))
        number = ("X" if kind == "passport" else "C") + "".join(str(r.randint(0, 9)) for _ in range(7))
        expiry = date(self._today().year + r.randint(1, 9), r.randint(1, 12), r.randint(1, 28))
        fields = {"surname": surname.upper(), "given_names": (g.get("first") or "").upper(), "nationality": nat,
                  "birth_date": born.isoformat(), "document_number_masked": number[0] + "•••••" + number[-3:],
                  "expiry": expiry.isoformat()}
        data = c.get("data") or {}
        data.update({"document_kind": kind, "scanned": True})   # the fields themselves are not stored
        self.db.checkin_put(cid, c["booking_ref"], c["lang"], c["created"], "document", data)
        return {"fields": fields, "kind": kind, "synthetic": True}

    def confirm(self, cid: str, registration: dict | None, notice_ack: Any) -> dict:
        c, stay = self._checkin(cid)
        if notice_ack is not True:
            raise EngineError("notice_not_acknowledged", "Please confirm the notice.")
        reg = registration or {}
        if not str(reg.get("surname") or "").strip() or not str(reg.get("given_names") or "").strip():
            raise EngineError("registration_incomplete", "Surname and given names are required.")
        if c.get("step") == "done" and stay.get("status") == "in_house" and stay.get("room"):
            # the same check-in confirmed again (the first answer was lost on the way): the same result
            return self._confirm_result(stay, str(stay["room"]), c["lang"])
        if stay.get("status") != "booked":
            raise EngineError("already_checked_in", "This booking is already checked in.", 409)
        now = self.clock.now()
        room = stay.get("room")
        taken = room and any(str(o.get("room")) == str(room) and o["stay_id"] != stay["stay_id"]
                             for o in self.hotel.in_house())
        if not room or taken or not config.room_info(str(room)):
            room = self.assign_room(stay.get("room_type"), int(stay.get("adults", 1)), int(stay.get("children", 0)))
        info = config.room_info(room)
        # Nothing of the registration form is kept (this demo has no police-register system behind it): not the
        # surname a walk-in typed, not the nationality, birth date, address or travel purpose.
        self.hotel.update_stay(stay["stay_id"], room=room, room_type=info["room_type"], status="in_house",
                               checked_in_at=iso(now), checked_in_via="hemy", registration_confirmed=True,
                               lang=c["lang"])
        # `created` restarts here: the minutes in which this check-in proves its room (api._use_proof,
        # HEMY_CHECKIN_PROOF_MIN)
        self.db.checkin_put(cid, c["booking_ref"], c["lang"], iso(now), "done", {"room": room}, restamp=True)
        self.db.audit(iso(now), "checkin", None, room, {"via": "hemy", "stay_id": stay["stay_id"]})
        self._publish_checkin(room, "hemy")
        return self._confirm_result(stay, room, c["lang"])

    def _confirm_result(self, stay: dict, room: str, lang: str) -> dict:
        now = self.clock.now()
        info = config.room_info(room)
        dep = date.fromisoformat(stay["departure"])
        tomorrow = now.date() + timedelta(days=1 if now.hour >= 11 else 0)
        return {
            "room": room, "room_type": info["room_type"], "floor": info["floor"],
            "key": {"valid_until": iso(at(dep, CHECKOUT_TIME))},
            "wifi": {"network": WIFI_NETWORK, "password": self.wifi_password(stay["stay_id"])},
            "breakfast": {"included": bool(stay.get("breakfast")),
                          "hours": BREAKFAST_HOURS_WEEKEND if tomorrow.weekday() >= 5 else BREAKFAST_HOURS,
                          "where": BREAKFAST_WHERE[lang_or_en(lang)]},
            "checkout": {"day": stay["departure"], "time": CHECKOUT_TIME},
        }

    @staticmethod
    def wifi_password(stay_id: str) -> str:
        return config.WIFI_PASSWORD   # one hotel-wide password (info.yaml); no per-guest secret is created

    # ---------------------------------------------------------------- desk console
    def desk_stays(self) -> dict:
        now = self.clock.now()
        night = hotel_night(now).isoformat()
        counters = self.db.counters_for_night(night)
        hs = self.hotel_state(night, now) if self.hotel_state else None
        locked_all = hs["blocked"] if hs else bool(self.db.night(night)["locked"])
        today = self._today().isoformat()
        out = []
        for s in self.hotel.fresh().stays:
            if s.get("status") == "in_house" or (s.get("status") == "booked" and s.get("arrival") == today):
                room = str(s.get("room") or "")
                cnt = counters.get(room, {"sessions": 0, "failed": 0})
                g = (s.get("guests") or [{}])[0]
                out.append({"room": room or None, "first": g.get("first"), "participant": s.get("participant"),
                            "status": s.get("status"), "solo": bool(s.get("solo")), "events": self.hotel.event_count(s),
                            "sessions_tonight": cnt["sessions"],
                            "locked": locked_all or cnt["sessions"] >= SESSIONS_PER_ROOM_NIGHT,
                            "stay_id": s["stay_id"], "booking_ref": s.get("booking_ref"), "last": g.get("last"),
                            "source": s.get("source"), "departure": s.get("departure"), "adults": s.get("adults"),
                            "children": s.get("children"), "lang": s.get("lang"),
                            "checked_in_at": s.get("checked_in_at"), "co_participants": s.get("co_participants") or []})
        live = sorted([x for x in out if x["source"] != "synthetic"], key=lambda x: x["checked_in_at"] or "", reverse=True)
        synth = sorted([x for x in out if x["source"] == "synthetic"], key=lambda x: x["room"] or "999")
        out = live + synth
        return {"stays": out, "paused_until": hs["paused_until"] if hs else None,
                "lock_mode": hs["mode"] if hs else None}

    def desk_checkin(self, body: dict) -> dict:
        first = str(body.get("first") or "").strip()[:40]
        participant = (str(body.get("participant")).strip()[:12] or None) if body.get("participant") else None
        if not first:
            raise EngineError("missing_first", "First name is required.")
        lang = lang_or_en(body.get("lang"))
        now = self.clock.now()
        self.hotel.fresh()
        tw = body.get("together_with")
        if tw:   # a registered co-guest joins an existing stay (entitled to a key)
            tw = str(tw).strip()
            host = next((s for s in self.hotel.in_house()
                         if s.get("participant") == tw or tw in (s.get("co_participants") or [])), None)
            if not host:
                raise EngineError("unknown_participant", f"No in-house stay for participant {tw}.", 404)
            guests = list(host.get("guests") or []) + [{"first": first, "last": ""}]
            adults = int(host.get("adults", 1))
            children = int(host.get("children", 0))
            if _int(body.get("children"), 0, 4, 0) > 0:   # the desk marks the joining person as a child
                children += 1
            else:
                adults += 1
            co = list(host.get("co_participants") or []) + ([participant] if participant else [])
            self.hotel.update_stay(host["stay_id"], guests=guests, adults=adults, children=children,
                                   solo=adults + children == 1, co_participants=co)
            self.db.audit(iso(now), "desk_checkin_together", None, host["room"], {"stay_id": host["stay_id"],
                                                                                 "participant": participant})
            self._publish_checkin(str(host["room"]), "desk")
            return {"room": str(host["room"]), "stay_id": host["stay_id"], "booking_ref": host["booking_ref"],
                    "departure": host["departure"], "room_type": host.get("room_type")}
        adults = _int(body.get("adults"), 1, 2, 1)
        children = _int(body.get("children"), 0, 2, 0)
        nights = _int(body.get("nights"), 1, 5, 1)
        room = str(body.get("room") or "").strip() or None
        if room:
            if not config.room_info(room):
                raise EngineError("invalid_room", f"Room {room} does not exist.", 400)
            if room in self.hotel.occupied_rooms(self._today()):
                raise EngineError("room_occupied", f"Room {room} is occupied.", 409)
        else:
            room = self.assign_room(None, adults, children)
        info = config.room_info(room)
        today = self._today()
        stay = {
            "stay_id": self._new_stay_id(), "booking_ref": self._new_ref(), "room": room,
            "room_type": info["room_type"], "guests": [{"first": first, "last": ""}],
            "adults": adults, "children": children, "solo": adults + children == 1,
            "arrival": today.isoformat(), "departure": (today + timedelta(days=nights)).isoformat(), "nights": nights,
            "channel": None, "booked_by": "guest", "price_band": None,
            "breakfast": bool(body.get("breakfast")) if body.get("breakfast") is not None else None,
            "special_requests": [], "card_type": None, "arrival_window": None,
            "email_masked": f"{fold(first)[:1] or 'g'}•••@guest.example.org", "lang": lang,
            "status": "in_house", "checked_in_at": iso(now), "checked_in_via": "desk", "participant": participant,
            "source": "desk",
        }
        self.hotel.add_stay(stay)
        self.db.audit(iso(now), "desk_checkin", None, room, {"stay_id": stay["stay_id"], "participant": participant})
        self._publish_checkin(room, "desk")
        return {"room": room, "stay_id": stay["stay_id"], "booking_ref": stay["booking_ref"],
                "departure": stay["departure"], "room_type": stay["room_type"]}

    def _canon(self, value: Any, allowed: list[str]) -> str | None:
        f = fold(str(value or ""))
        if not f:
            return None
        for a in allowed:
            if fold(a) == f:
                return a
            tr = VALUE_LABELS.get(a)
            if tr and any(fold(x) == f for x in tr):
                return a
        return None

    def desk_event(self, body: dict) -> dict:
        typ = body.get("type")
        room = str(body.get("room") or "").strip()
        self.hotel.fresh()
        stay = self.hotel.in_house_by_room(room)
        if not stay:
            raise EngineError("no_stay", f"No guest in house in room {room}.", 404)
        cat = self.hotel.catalog
        mins = _int(body.get("minutes_ago"), 0, 24 * 60, 0)
        ts = iso(self.clock.now() - timedelta(minutes=mins))
        base = {"ts": ts, "room": room}
        if typ == "minibar":
            raw = body.get("items") if isinstance(body.get("items"), list) else [body.get("item")]
            items = [self._canon(x, cat["minibar"]) for x in raw]
            if not items or None in items:
                raise EngineError("unknown_item", f"Minibar item not in the catalog: {raw}")
            for it in items:
                self.hotel.append_log("minibar", {**base, "item": it, "stay_id": stay["stay_id"]})
        elif typ == "pos":
            outlet = body.get("outlet") or "bar"
            if outlet not in ("bar", "restaurant", "room_service"):
                raise EngineError("unknown_outlet", f"Unknown outlet {outlet}.")
            raw = body.get("items") if isinstance(body.get("items"), list) else [body.get("item")]
            items = [self._canon(x, cat[outlet]) for x in raw]
            if not items or None in items:
                raise EngineError("unknown_item", f"Item not on the {outlet} menu: {raw}")
            self.hotel.append_log("pos", {**base, "outlet": outlet, "items": items, "stay_id": stay["stay_id"]})
        elif typ == "request":
            self.log_request(room, body.get("kind"), body.get("detail"), ts=ts)
        elif typ == "hemy_topic":
            topic = self._canon(body.get("topic"), cat["hemy_topics"])
            if not topic:
                raise EngineError("unknown_topic", f"Unknown topic {body.get('topic')}.")
            self.hotel.append_log("hemy_checkin", {**base, "topic": topic, "stay_id": stay["stay_id"]})
        else:
            raise EngineError("unknown_type", "type must be minibar, pos, request or hemy_topic.")
        self.db.audit(ts, "desk_event", None, room, {"type": typ})
        return {"ok": True}

    # ---------------------------------------------------------------- assistant logging
    def log_topic(self, room: str | None, topic: str) -> bool:
        stay = self.hotel.fresh().in_house_by_room(str(room)) if room else None
        if not stay or topic not in self.hotel.catalog.get("hemy_topics", []):
            return False
        self.hotel.append_log("hemy_checkin", {"ts": iso(self.clock.now()), "room": str(room), "topic": topic,
                                               "stay_id": stay["stay_id"]})
        return True

    def log_request(self, room: str | None, kind: Any, detail: Any, ts: str | None = None, verified: bool = True,
                    guest: bool = False) -> dict:
        """Desk (default): the room must have a guest; the line is evidence for the lost-key questions.
        guest=True (the kiosk's assistant route): kind and time are checked the same way for every room, a room
        without a guest gets the same answer and nothing is stored (no way to ask which rooms are taken).
        verified=False: stored for the reception with "verified": false, which store.HotelData never reads as
        evidence. The detail keeps a time and, for a taxi, the kind of destination; never the guest's words."""
        room = str(room or "").strip()
        stay = self.hotel.fresh().in_house_by_room(room)
        if not stay and not guest:
            raise EngineError("no_stay", f"No guest in house in room {room}.", 404)
        if not isinstance(kind, str) or kind not in self.hotel.catalog.get("request_kinds", []):
            raise EngineError("unknown_kind", "Unknown request kind.")
        detail = str(detail or "").strip()[:60]
        if kind in ("wake_up", "late_checkout", "table_booking", "spa_booking"):
            tm = parse_time(detail)
            if not tm:
                raise EngineError("missing_time", "This request needs a time (HH:MM).")
            detail = tm
        elif kind == "taxi":
            dest = _DEST_WORDS.get(parse_destination(detail) or "")
            detail = " ".join(x for x in (parse_time(detail), dest) if x)
        elif kind in _NO_DETAIL_KINDS:
            detail = ""
        rec = {"ts": ts or iso(self.clock.now()), "room": room, "kind": kind, "detail": detail,
               "stay_id": stay["stay_id"] if stay else None}
        if not verified:
            rec.update(verified=False, via="lobby")
        if stay:
            self.hotel.append_log("requests", rec)
        return rec
