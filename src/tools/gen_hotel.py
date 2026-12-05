#!/usr/bin/env python3
"""Generate the synthetic mock hotel (Hotel Apertus Basel): pms.json and the event logs.

    cd src && ../.venv/bin/python tools/gen_hotel.py --seed 7 --rooms 40

All people and data are synthetic. Stays are dated around TODAY (system clock, Europe/Zurich): in-house
guests arrived over the last 3 days or today and leave in the next 1-4 days; about 8 bookings arrive today
with status "booked" (kiosk check-in finds them); a few earlier stays are already checked out (their log
lines must never count for the next guest of the room).

Distributions (so that the weights can be learned from the hotel's own data):
  - most guests take nothing from the minibar (about 1 in 7 takes something, usually one or two items)
  - 1-3 nights are common; solo travellers, couples, colleagues in twin rooms, families in family rooms
  - a minority uses the bar (~28%), the restaurant (~22%) or room service (~8%)
  - some requests (wake-up calls, taxis, towels, late check-out, table and spa bookings)
  - guests who checked in at Hemy sometimes asked it one question (breakfast and Wi-Fi most often)
Every log line carries the stay_id it belongs to (plus room and ts, as in the contract).
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SRC))

from hemy import config  # noqa: E402
from hemy.config import TZ, iso  # noqa: E402

FIRST = ["Lena", "Luca", "Mia", "Noah", "Laura", "Elias", "Anna", "Leon", "Sara", "David", "Julia", "Matteo", "Nina",
         "Simon", "Chiara", "Jonas", "Léa", "Louis", "Emma", "Gabriel", "Sophie", "Marco", "Elena", "Thomas", "Claudia",
         "Andreas", "Sandra", "Martin", "Nicole", "Daniel", "Céline", "Pascal", "Giulia", "Alessandro", "Francesca",
         "Lukas", "Hannah", "Felix", "Marie", "Tim", "Isabelle", "Fabian", "Manon", "Hugo", "Camille", "Lars", "Ingrid",
         "Pieter", "Sanne", "Oliver", "Charlotte", "James", "Amelia", "Tomasz", "Katarzyna", "Ana", "Pablo", "Inês",
         "Jan", "Eva", "Reto", "Corinne", "Urs", "Brigitte", "Beat", "Silvia", "Stefan", "Monika", "Nathalie", "Yves"]
KIDS = ["Mila", "Finn", "Lia", "Nico", "Lina", "Ben", "Zoe", "Tim", "Ella", "Luis", "Alma", "Leo"]
LAST = ["Meier", "Müller", "Schmid", "Keller", "Weber", "Huber", "Schneider", "Meyer", "Steiner", "Fischer", "Gerber",
        "Brunner", "Baumann", "Frei", "Zimmermann", "Moser", "Widmer", "Wyss", "Graf", "Roth", "Favre", "Rochat",
        "Bonvin", "Rossi", "Bernasconi", "Ferrari", "Bianchi", "Fontana", "Dubois", "Martin", "Lefebvre", "Girard",
        "Bauer", "Wagner", "Becker", "Hofmann", "de Vries", "Jansen", "Nielsen", "Andersson", "Smith", "Taylor",
        "Novak", "García", "Silva", "Kowalski", "Costa", "Lombardi", "Odermatt", "Sutter", "Kälin", "Ammann"]
DOMAINS = ["example.org", "example.com", "example.net", "mail.example.ch"]
REF_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

MINIBAR_W = {"Mineral water": 4, "Rivella": 3, "Coca-Cola": 3, "Beer (Feldschlösschen)": 3, "Toblerone": 2.5,
             "Salted peanuts": 2.5, "Ragusa": 1.5, "Lindt chocolate": 1.5, "Paprika chips": 1.5, "Orange juice": 1.2,
             "White wine (Chasselas)": 1, "Gummy bears": 1, "Ricola drops": 0.8, "Basler Läckerli": 0.8}
BAR_W = {"Beer": 4, "Glass of red wine": 3, "Glass of white wine": 2, "Aperol Spritz": 2, "Gin tonic": 2, "Espresso": 2,
         "Mineral water": 1.5, "Cappuccino": 1, "Whisky": 1, "Rivella": 1, "Apple juice": 0.7, "Ice tea": 0.7,
         "Hot chocolate": 0.7}
DISH_W = {"Zürcher Geschnetzeltes": 2, "Rösti": 1.5, "Cheese fondue": 2, "Raclette": 1, "Caesar salad": 1.5,
          "Burger": 2, "Pasta al pomodoro": 1.5, "Fish of the day": 1.2, "Vegetable curry": 1.2}
RS_W = {"Club sandwich": 3, "Pizza Margherita": 2.5, "Soup of the day": 1.5, "Fruit plate": 1, "Cheese plate": 1}
TOPIC_W = {"breakfast": 30, "wifi": 25, "checkout": 7, "parking": 7, "gym_spa": 6, "restaurant": 6, "bar": 4,
           "late_checkout": 4, "taxi_transport": 5, "sightseeing": 4, "laundry": 1, "luggage": 1, "other": 2}
CHANNEL_W = {"Booking.com": .35, "direct (hotel website)": .25, "Expedia": .12, "company booking": .12, "phone": .08,
             "travel agent": .08}
CARD_W = {"Visa": .35, "Mastercard": .33, "American Express": .10, "TWINT": .08, "Maestro/debit": .09,
          "cash deposit": .05}
WINDOWS = ["before 15:00", "15:00–18:00", "18:00–21:00", "after 21:00"]
WINDOW_HOURS = {"before 15:00": (13, 15), "15:00–18:00": (15, 18), "18:00–21:00": (18, 21), "after 21:00": (21, 24)}
DEST_W = {"airport": 3, "SBB station": 3, "Messe Basel": 1.5, "city centre": 1.5, "Badischer Bahnhof": 0.5}


def pick(rng: random.Random, weights: dict):
    keys = list(weights)
    return rng.choices(keys, weights=[weights[k] for k in keys])[0]


def hhmm(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


class Gen:
    def __init__(self, seed: int, rooms: int, now: datetime):
        self.seed = seed
        self.rng = random.Random(seed)
        self.now = now
        self.today = (now - timedelta(hours=6)).date()    # after midnight it is still last evening's hotel day
        self.rooms = config.all_rooms()[:rooms]
        self.stays: list[dict] = []
        self.logs: dict[str, list[dict]] = {"pos": [], "minibar": [], "requests": [], "hemy_checkin": []}
        self.refs: set[str] = set()
        self.n = 0

    # ---------------------------------------------------------------- helpers
    def ref(self) -> str:
        while True:
            r = "HA" + "".join(self.rng.choice(REF_CHARS) for _ in range(4))
            if r not in self.refs:
                self.refs.add(r)
                return r

    def sid(self) -> str:
        self.n += 1
        return f"S{self.n:04d}"

    def party(self, rtype: str) -> tuple[int, int]:
        r = self.rng.random()
        if rtype.startswith("Single"):
            return 1, 0
        if rtype.startswith("Double"):
            return (1, 0) if r < .45 else (2, 0)
        if rtype.startswith("Twin"):
            return (2, 0) if r < .7 else (1, 0)
        if rtype.startswith("Superior"):
            return (2, 0) if r < .7 else (1, 0)
        return (2, 1) if r < .45 else (2, 2) if r < .8 else (1, 1) if r < .9 else (2, 0)

    def guests(self, adults: int, children: int) -> list[dict]:
        last = self.rng.choice(LAST)
        g = [{"first": self.rng.choice(FIRST), "last": last}]
        if adults == 2:
            first2 = self.rng.choice([f for f in FIRST if f != g[0]["first"]])
            g.append({"first": first2, "last": last if self.rng.random() < .6 else self.rng.choice(LAST)})
        for _ in range(children):
            g.append({"first": self.rng.choice(KIDS), "last": last})
        return g

    def price_band(self, rtype: str) -> str:
        r = self.rng.random()
        if rtype.startswith("Single"):
            return "under CHF 150" if r < .6 else "CHF 150–200"
        if rtype.startswith(("Double", "Twin")):
            return "under CHF 150" if r < .1 else "CHF 150–200" if r < .7 else "CHF 200–260"
        if rtype.startswith("Superior"):
            return "CHF 200–260" if r < .5 else "over CHF 260"
        return "over CHF 260" if r < .6 else "CHF 200–260"

    def special_requests(self, adults: int, children: int, window: str) -> list[str]:
        n = self.rng.choices([0, 1, 2], weights=[.65, .30, .05])[0]
        w = {"quiet room": 3, "high floor": 3, "early check-in": 1.5, "late arrival": 4 if window == "after 21:00" else 1,
             "feather-free pillows": 1, "parking space": 1.5}
        if children:
            w.update({"baby cot": 3, "extra bed": 2})
        out = []
        for _ in range(n):
            x = pick(self.rng, {k: v for k, v in w.items() if k not in out})
            out.append(x)
        return out

    def booking(self, room: str | None, rtype: str, arrival: date, nights: int, status: str) -> dict:
        adults, children = self.party(rtype)
        g = self.guests(adults, children)
        channel = pick(self.rng, CHANNEL_W)
        window = self.rng.choices(WINDOWS, weights=[.15, .40, .35, .10])[0]
        return {
            "stay_id": self.sid(), "booking_ref": self.ref(), "room": room, "room_type": rtype,
            "guests": g, "adults": adults, "children": children, "solo": adults + children == 1,
            "arrival": arrival.isoformat(), "departure": (arrival + timedelta(days=nights)).isoformat(), "nights": nights,
            "channel": channel,
            "booked_by": "company" if channel == "company booking" else "agent" if channel == "travel agent" else "guest",
            "price_band": self.price_band(rtype),
            "breakfast": self.rng.random() < (.85 if channel == "company booking" else .6),
            "special_requests": self.special_requests(adults, children, window),
            "card_type": pick(self.rng, CARD_W), "arrival_window": window,
            "email_masked": g[0]["first"][0].lower().replace("é", "e").replace("î", "i") + "•••@" + self.rng.choice(DOMAINS),
            "lang": self.rng.choices(["de", "en", "fr", "it"], weights=[.45, .25, .20, .10])[0],
            "status": status, "checked_in_at": None, "checked_in_via": None, "participant": None, "source": "synthetic",
        }

    def checkin_time(self, arrival: date, window: str) -> datetime:
        if self.rng.random() < .15:
            window = self.rng.choice(WINDOWS)
        a, b = WINDOW_HOURS[window]
        m = self.rng.randint(a * 60, b * 60 - 30)
        return datetime.combine(arrival, time(m // 60, m % 60, self.rng.randint(0, 59)), tzinfo=TZ)

    def rand_time(self, day: date, lo_min: int, hi_min: int, after: datetime, before: datetime,
                  rng: random.Random | None = None) -> datetime | None:
        rng = rng or self.rng
        for _ in range(12):
            m = rng.randint(lo_min, hi_min)
            dt = datetime.combine(day, time(0, 0), tzinfo=TZ) + timedelta(minutes=m, seconds=rng.randint(0, 59))
            if after < dt < before:
                return dt
        return None

    def days(self, start: datetime, end: datetime) -> list[date]:
        d, out = start.date(), []
        while d <= end.date():
            out.append(d)
            d += timedelta(days=1)
        return out

    def log(self, _file: str, stay: dict, dt: datetime, **fields) -> None:
        self.logs[_file].append({"ts": iso(dt), "room": stay["room"], **fields, "stay_id": stay["stay_id"]})

    # ---------------------------------------------------------------- activity during a stay
    def activity(self, stay: dict, start: datetime, end: datetime) -> None:
        # each stay draws from its own stream: how much of the evening has passed (end = now) changes this
        # stay's lines only, never the people, rooms and bookings of the rest of the hotel
        rng = random.Random(f"{self.seed}/{stay['stay_id']}")
        days = self.days(start, end)
        if not days:
            return
        couple = stay["adults"] >= 2

        def evening(lo=17 * 60, hi=23 * 60 + 50):
            for _ in range(6):
                dt = self.rand_time(rng.choice(days), lo, hi, start, end, rng)
                if dt:
                    return dt
            return None

        # minibar: most guests take nothing (so "minibar: nothing" weighs about 0)
        if rng.random() < .15:
            for _ in range(rng.choices([1, 2, 3], weights=[.55, .30, .15])[0]):
                dt = evening()
                if dt:
                    self.log("minibar", stay, dt, item=pick(rng, MINIBAR_W))
        # bar
        if rng.random() < .28:
            for _ in range(rng.choices([1, 2], weights=[.7, .3])[0]):
                dt = evening(17 * 60, 23 * 60 + 30)
                if dt:
                    n = rng.choices([1, 2, 3, 4], weights=[.45, .35, .15, .05])[0] + (1 if couple and rng.random() < .5 else 0)
                    self.log("pos", stay, dt, outlet="bar", items=[pick(rng, BAR_W) for _ in range(n)])
        # restaurant
        if rng.random() < .22:
            lunch = rng.random() < .15
            dt = evening(12 * 60, 13 * 60 + 45) if lunch else evening(18 * 60 + 30, 21 * 60 + 30)
            if dt:
                items = [pick(rng, DISH_W) for _ in range(2 if couple else 1)]
                if rng.random() < .25:
                    items.append("Tiramisu")
                self.log("pos", stay, dt, outlet="restaurant", items=items)
        # room service
        if rng.random() < .08:
            dt = evening(19 * 60, 23 * 60 + 30)
            if dt:
                self.log("pos", stay, dt, outlet="room_service",
                         items=[pick(rng, RS_W) for _ in range(rng.choices([1, 2], weights=[.7, .3])[0])])
        # requests
        if rng.random() < .18:
            dt = evening(19 * 60, 23 * 60)
            if dt:
                self.log("requests", stay, dt, kind="wake_up", detail=hhmm(rng.randrange(5 * 60 + 45, 8 * 60 + 31, 15)))
        if rng.random() < .10:
            dt = evening(8 * 60, 22 * 60)
            if dt:
                dest = pick(rng, DEST_W)
                self.log("requests", stay, dt, kind="taxi", detail=f"{hhmm(rng.randrange(6 * 60, 20 * 60 + 1, 30))} {dest}")
        for kind, p in (("extra_towels", .08), ("extra_pillow", .05), ("iron", .03)):
            if rng.random() < p:
                dt = evening(15 * 60, 23 * 60)
                if dt:
                    self.log("requests", stay, dt, kind=kind, detail="")
        if rng.random() < .06:
            self.log("requests", stay, start + timedelta(minutes=rng.randint(3, 15)), kind="parking", detail="")
        if rng.random() < .04:
            self.log("requests", stay, start + timedelta(minutes=rng.randint(2, 20)), kind="luggage_storage", detail="")
        if rng.random() < .06:
            dt = evening(16 * 60, 23 * 60)
            if dt:
                self.log("requests", stay, dt, kind="late_checkout", detail=rng.choice(["13:00", "13:00", "15:00"]))
        if rng.random() < .06:
            dt = evening(10 * 60, 18 * 60)
            if dt:
                self.log("requests", stay, dt, kind="table_booking", detail=hhmm(rng.randrange(18 * 60 + 30, 21 * 60 + 1, 30)))
        if rng.random() < .05:
            dt = evening(9 * 60, 18 * 60)
            if dt:
                self.log("requests", stay, dt, kind="spa_booking", detail=hhmm(rng.randrange(9 * 60, 19 * 60 + 1, 30)))
        # what the guest asked Hemy at check-in (typed topic, never a transcript)
        if stay.get("checked_in_via") == "hemy" and rng.random() < .75:
            first = pick(rng, TOPIC_W)
            self.log("hemy_checkin", stay, start + timedelta(minutes=rng.randint(2, 6)), topic=first)
            if rng.random() < .15:
                second = pick(rng, {k: v for k, v in TOPIC_W.items() if k != first})
                self.log("hemy_checkin", stay, start + timedelta(minutes=rng.randint(7, 10)), topic=second)

    # ---------------------------------------------------------------- the hotel
    def run(self) -> None:
        rng, today, now = self.rng, self.today, self.now
        occupied: dict[str, dict] = {}
        for room in self.rooms:
            info = config.room_info(room)
            if rng.random() >= .78:
                continue
            # length first (1-3 nights common), then which of its nights tonight is: short stays leave soon
            nights = rng.choices([1, 2, 3, 4, 5], weights=[.30, .35, .20, .10, .05])[0]
            before = rng.randrange(0, min(nights, 4))          # nights already spent (arrived 0-3 days ago)
            if before == 0 and now.hour < 14 and nights > 1:
                before = 1                                     # nobody has checked in yet this early today
            nights = min(nights, before + 4)                   # leaves within the next 4 days
            arrival = today - timedelta(days=before)
            st = self.booking(room, info["room_type"], arrival, nights, "in_house")
            cin = self.checkin_time(arrival, st["arrival_window"])
            early = rng.randint(25, 120)                       # drawn always: the stream must not depend on the hour
            if cin > now - timedelta(minutes=20):
                cin = now - timedelta(minutes=early)
            st["checked_in_at"] = iso(cin)
            st["checked_in_via"] = "hemy" if rng.random() < .65 else "desk"
            self.stays.append(st)
            occupied[room] = st
            self.activity(st, cin, now)
        # earlier guests of some rooms, already checked out (their lines belong to them, not to the next guest)
        free = [r for r in self.rooms if r not in occupied]
        hist_rooms = rng.sample(free, min(3, len(free))) + rng.sample(
            [r for r, s in occupied.items() if s["arrival"] >= (today - timedelta(days=1)).isoformat()], 2)
        for room in hist_rooms:
            info = config.room_info(room)
            nxt = occupied.get(room)
            dep = date.fromisoformat(nxt["arrival"]) if nxt else today
            nights = rng.choice([1, 2])
            st = self.booking(room, info["room_type"], dep - timedelta(days=nights), nights, "checked_out")
            cin = self.checkin_time(date.fromisoformat(st["arrival"]), st["arrival_window"])
            cout = datetime.combine(dep, time(rng.randint(7, 10), rng.randint(0, 59)), tzinfo=TZ)
            if cout > now:
                cout = now - timedelta(hours=1)
            st.update(checked_in_at=iso(cin), checked_in_via="desk", checked_out_at=iso(cout))
            self.stays.append(st)
            self.activity(st, cin, cout)
        # bookings arriving today (kiosk check-in finds them; room assigned at check-in)
        types = ["Single, courtyard", "Double, courtyard", "Double, street", "Twin, street",
                 "Superior double, Rhine view", "Family room, courtyard"]
        for j in range(8):
            rtype = types[j % len(types)] if j < 6 else rng.choice(types[:3])
            st = self.booking(None, rtype, today, rng.choices([1, 2, 3], weights=[.35, .45, .20])[0], "booked")
            self.stays.append(st)
        for k in self.logs:
            self.logs[k].sort(key=lambda r: r["ts"])

    def write(self, out: Path) -> None:
        out.mkdir(parents=True, exist_ok=True)
        (out / "pms.json").write_text(json.dumps(self.stays, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        for k, lines in self.logs.items():
            (out / f"{k}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in lines),
                                            encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--rooms", type=int, default=40)
    ap.add_argument("--today", help="YYYY-MM-DD (default: today in Europe/Zurich); the 'now' is then 17:00 that day")
    ap.add_argument("--out", default=str(SRC / "hotel"))
    ap.add_argument("--if-stale", action="store_true",
                    help="only regenerate when the data is from an earlier hotel night (newest arrival before the "
                         "night now running) and holds no live desk/kiosk stays; used by run.sh so a fresh clone "
                         "works on any day")
    a = ap.parse_args(argv)
    now = datetime.now(TZ).replace(microsecond=0)
    if a.if_stale:
        p = Path(a.out) / "pms.json"
        try:
            stays = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            stays = []
        live = [s for s in stays if s.get("source") != "synthetic"]
        night = (now - timedelta(hours=12)).date().isoformat()     # the hotel night now running (12:00 to 12:00)
        newest = max((s.get("arrival") or "" for s in stays), default="")
        if live or newest >= night:                               # live desk/kiosk data is never wiped
            return 0
    if a.today and a.today != now.date().isoformat():
        now = datetime.combine(date.fromisoformat(a.today), time(17, 0), tzinfo=TZ)
    g = Gen(a.seed, a.rooms, now)
    g.run()
    g.write(Path(a.out))
    st = g.stays
    print(f"{len(st)} stays: {sum(s['status'] == 'in_house' for s in st)} in house, "
          f"{sum(s['status'] == 'booked' for s in st)} arriving today, {sum(s['status'] == 'checked_out' for s in st)} checked out; "
          + ", ".join(f"{k} {len(v)} lines" for k, v in g.logs.items()) + f"; now {iso(now)} -> {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
