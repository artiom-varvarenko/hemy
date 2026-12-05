#!/usr/bin/env python3
"""Tester cards for Hemy's public test instance (https://hemy.vexeralabs.com/try), from the instance's own data
and with the engine's own question code.

    .venv/bin/python deploy/try-worker/tools/make_cards.py                  # writes state/try/cards.json
    .venv/bin/python deploy/try-worker/tools/make_cards.py --n 12 --out FILE

For every chosen stay the card covers every question the bank can ask that stay tonight (QuestionBank.applies on
every askable template, the same call the engine makes), so a tester who reads the card can answer any question
Hemy picks. Facts that are items of the hotel's lists (minibar, bar, restaurant, room service, requests, Hemy
topics, booking wishes) are DESCRIBED with an emoji and plain words, never with the list's own name
(deploy/try-worker/CARDS-RULE.md: the shadow open question must measure reading, not copying). Other facts (times,
counts, days, the booking channel, the price band, the room) are given in the words of the options.

A stranger card per guest room gives only what a stranger at the door would see: the number and its floor.
Output: {"guests": [...], "strangers": [...], "note": "..."} as src/worker.js reads it (KV key "cards"), plus
<out>.coverage.json (room -> template ids the card covers) for check_cards.py.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
T = REPO / "state" / "try"

ITEM = {
    # minibar
    "Rivella": "🥤 a bottle of the Swiss soft drink made from milk whey",
    "Coca-Cola": "🥤 a can of the famous dark cola",
    "Mineral water": "💧 a bottle of plain water",
    "Orange juice": "🍊 a small bottle of juice pressed from oranges",
    "Beer (Feldschlösschen)": "🍺 a bottle of Swiss lager",
    "White wine (Chasselas)": "🍷 a small bottle of pale, dry Swiss wine",
    "Toblerone": "🍫 the triangular chocolate bar with honey and almond nougat",
    "Ragusa": "🍫 a Swiss chocolate bar filled with praline and whole hazelnuts",
    "Lindt chocolate": "🍫 a bar of smooth milk chocolate from the chocolatier of Kilchberg near Zurich",
    "Salted peanuts": "🥜 a small bag of roasted, salty nuts",
    "Paprika chips": "🥔 a bag of potato crisps with red pepper spice",
    "Gummy bears": "🧸 a bag of chewy fruit sweets shaped like little animals",
    "Ricola drops": "🌿 Swiss herbal sweets for the throat",
    "Basler Läckerli": "🍪 the hard, spiced honey biscuits Basel is famous for",
    # bar
    "Espresso": "☕ a small, strong black coffee",
    "Cappuccino": "☕ a coffee with frothy milk on top",
    "Hot chocolate": "🍫 a warm cocoa drink made with milk",
    "Beer": "🍺 a glass of draught lager",
    "Glass of red wine": "🍷 a glass of the dark-coloured wine",
    "Glass of white wine": "🥂 a glass of the pale-coloured wine",
    "Aperol Spritz": "🍹 a bright orange, bitter-sweet aperitif topped with sparkling wine and soda",
    "Gin tonic": "🍸 a long drink with tonic water and a slice of lime",
    "Whisky": "🥃 a glass of Scotch, neat",
    "Apple juice": "🍏 a glass of juice made from apples",
    "Ice tea": "🧊 a cold, sweet tea",
    # restaurant
    "Zürcher Geschnetzeltes": "🍖 thin strips of veal in a creamy mushroom sauce, the Zurich way",
    "Rösti": "🥔 a crispy golden cake of grated potato",
    "Cheese fondue": "🫕 a pot of melted cheese to dip bread into",
    "Raclette": "🧀 melted cheese scraped onto small potatoes, with pickles",
    "Caesar salad": "🥗 a lettuce salad with croutons, parmesan and a creamy anchovy dressing",
    "Burger": "🍔 a beef patty in a soft bun",
    "Pasta al pomodoro": "🍝 pasta with a simple tomato sauce",
    "Fish of the day": "🐟 whatever fish the chef had fresh that day",
    "Vegetable curry": "🍛 a spicy stew of vegetables with rice",
    "Tiramisu": "🍰 the Italian dessert of coffee-soaked biscuits and mascarpone",
    # room service
    "Club sandwich": "🥪 a toasted triple-decker sandwich with chicken, bacon and egg",
    "Pizza Margherita": "🍕 a pizza with only tomato, mozzarella and basil",
    "Soup of the day": "🍲 whatever soup the kitchen made that day",
    "Fruit plate": "🍉 a plate of cut fresh fruit",
    "Cheese plate": "🧀 a board with a selection of cheeses",
}
BAR_ONLY = {"Mineral water": "💧 a glass of water", "Rivella": "🥤 a glass of the Swiss soft drink made from milk whey"}

REQUEST = {   # kind -> (emoji text without the time, takes a time)
    "wake_up": "⏰ you asked the reception to wake you by phone",
    "taxi": "🚕 you asked the reception to order a cab",
    "extra_towels": "🛁 you asked for more things to dry yourself with after a shower",
    "extra_pillow": "🛏️ you asked for one more thing to rest your head on",
    "luggage_storage": "🧳 you asked the reception to look after your suitcase for a while",
    "parking": "🚗 you asked where to leave your car",
    "iron": "👔 you asked to borrow something to get the creases out of a shirt",
    "late_checkout": "🕐 you asked to stay in your room longer on the day you leave",
    "table_booking": "🍽️ you asked the reception to reserve you a place to eat in the hotel restaurant",
    "spa_booking": "💆 you booked a slot in the hotel's wellness area",
}
TOPIC = {
    "breakfast": "🥐 when and where the morning meal is served",
    "wifi": "📶 how to get on the internet",
    "parking": "🚗 where to leave a car",
    "gym_spa": "🏋️ the fitness room and the wellness area",
    "restaurant": "🍽️ where to have dinner in the hotel",
    "bar": "🍸 where to get a drink in the hotel in the evening",
    "checkout": "🚪 by what time you have to leave the room",
    "late_checkout": "🕐 staying in the room longer on your last day",
    "taxi_transport": "🚋 getting around: cabs, trams and trains",
    "sightseeing": "🏛️ what to see in Basel",
    "laundry": "👕 getting clothes washed",
    "luggage": "🧳 leaving your bags somewhere",
    "other": "💬 something else that is not on the usual list",
}
WISH = {
    "quiet room": "🤫 a room away from noise",
    "high floor": "🏙️ a room high up in the building",
    "baby cot": "👶 a small bed for a baby",
    "extra bed": "🛏️ one more bed in the room",
    "early check-in": "🌅 getting into the room early",
    "late arrival": "🌙 that you would arrive late",
    "feather-free pillows": "🪶 pillows without feathers",
    "parking space": "🚗 a place for your car",
}
DEST = {"dest:airport": "to the airport", "dest:station": "to Basel SBB railway station",
        "dest:badischer": "to Basel Badischer Bahnhof", "dest:city_centre": "to the city centre",
        "dest:messe": "to Messe Basel, the exhibition centre"}


def load_code(src: Path):
    sys.path.insert(0, str(src))
    os.environ.setdefault("HEMY_MODE", "replay")
    os.environ.setdefault("HEMY_STAFF_TOKEN", "off")
    from hemy import config, i18n, questions, store   # noqa: E402  the instance's own copy of the code
    return config, i18n, questions, store


def when(ts: str, config) -> str:
    dt = config.parse_ts(ts)
    return f"on {dt.strftime('%A')} at {dt.strftime('%H:%M')}"


def day(d: str) -> str:
    x = date.fromisoformat(str(d)[:10])
    return f"{x.strftime('%A')} {x.day} {x.strftime('%B')}"


def card_for(stay: dict, logs: dict, applicable: dict, ctx, config, i18n) -> tuple[dict, list[str]]:
    lab = lambda v: i18n.value_label(v, "en")  # noqa: E731
    g = stay["guests"][0]
    name = f"{g['first']} {g['last']}"
    party = lab(f"party:{min(int(stay.get('adults') or 1), 2)}|{min(int(stay.get('children') or 0), 2)}")
    about = (f"{name}, room {stay['room']} ({party}). Arrived {day(stay['arrival'])}, "
             f"leaving {day(stay['departure'])}. Tonight is Friday night.")
    facts: list[str] = []
    ids = set(applicable)

    # booking and room (the words of the options)
    if "party" in ids:
        facts.append(f"Registered in your room: {party.lower()}.")
    facts.append(f"You check out on {day(stay['departure'])}.")   # always: it is on every key screen too
    if "price_band" in ids:
        facts.append(f"Your booking costs {lab(applicable['price_band'][0])} per night.".replace("costs Under", "costs under").replace("costs Over", "costs over"))
    if "channel" in ids:
        facts.append(f"You booked through: {lab(applicable['channel'][0])}.")
    if "card_type" in ids:
        facts.append(f"As the deposit you left: {lab(applicable['card_type'][0])}.")
    if "breakfast" in ids:
        facts.append("Breakfast is included in your booking." if applicable["breakfast"][0] == "bf:yes"
                     else "Breakfast is NOT included in your booking.")
    if "arrival_window" in ids:
        facts.append(f"When you booked, you said you would arrive {lab(applicable['arrival_window'][0])}.")
    if stay.get("checked_in_at"):
        facts.append(f"You checked in {when(stay['checked_in_at'], config)}.")
    if "special_request" in ids:
        facts.append("When you booked, you asked for: " + "; ".join(WISH.get(w, w) for w in applicable["special_request"]) + ".")
    if "room_view" in ids:
        facts.append(f"Your room looks out on {lab(applicable['room_view'][0]).replace('The ', 'the ', 1)}.")
    if "room_beds" in ids:
        facts.append(f"Beds in your room: {lab(applicable['room_beds'][0]).lower()}.")
    if "room_tv" in ids:
        facts.append("Your room has a TV." if applicable["room_tv"][0] == "yes" else "Your room has no TV.")

    # minibar (every line of the record; the minibar questions themselves are asked of one-guest rooms only)
    mb = [r for r in logs["minibar"] if r.get("item")]
    if mb:
        kinds = {("drink" if r["item"] in {"Rivella", "Coca-Cola", "Mineral water", "Orange juice",
                                          "Beer (Feldschlösschen)", "White wine (Chasselas)"} else "snack") for r in mb}
        what = ("both something to drink and something to eat" if len(kinds) == 2
                else "only something to drink" if kinds == {"drink"} else "only something to eat, nothing to drink")
        facts.append("From the minibar in your room you took: " + "; ".join(
            f"{ITEM.get(r['item'], r['item'])} ({when(r['ts'], config)})" for r in mb) + f". That was {what}.")
    else:
        facts.append("You took nothing from the minibar.")

    # bar, restaurant, room service: every order, with its time and number of things
    for outlet, place in (("bar", "At the hotel bar"), ("restaurant", "In the hotel restaurant"),
                          ("room_service", "From room service")):
        lines = [r for r in logs["pos"] if r.get("outlet") == outlet and r.get("items")]
        if not lines:
            facts.append({"bar": "You had nothing at the hotel bar.", "restaurant": "You did not eat in the hotel restaurant.",
                          "room_service": "You did not order room service."}[outlet])
            continue
        for j, r in enumerate(lines):
            last = " (your last order there)" if len(lines) > 1 and j == len(lines) - 1 else ""
            desc = "; ".join((BAR_ONLY.get(i) if outlet == "bar" and i in BAR_ONLY else ITEM.get(i, i)) for i in r["items"])
            n = len(r["items"])
            extra = ""
            if outlet == "restaurant" and "restaurant_meal" in ids and j == len(lines) - 1:
                extra = f" In the options that is: {lab(applicable['restaurant_meal'][0]).lower()}."
            facts.append(f"{place} {when(r['ts'], config)}{last} you ordered {n} thing{'s' if n > 1 else ''}: {desc}.{extra}")
    if "charges_where" in ids:
        v = applicable["charges_where"][0]
        facts.append("You charged nothing to your room (no bar, restaurant or room service)." if v == "ch:none"
                     else f"Where you charged something to your room: {lab(v).lower()}.")

    # requests at the reception
    reqs = [r for r in logs["requests"] if r.get("kind")]
    if reqs:
        parts = []
        for r in reqs:
            s = REQUEST.get(r["kind"], r["kind"])
            from_q = questions_parse_time(r.get("detail"))
            if from_q and r["kind"] in ("wake_up", "taxi", "late_checkout", "table_booking", "spa_booking"):
                s += f", for {from_q}"
            if r["kind"] == "taxi":
                d = questions_parse_dest(r.get("detail"))
                if d:
                    s += f", {DEST[d]}"
            parts.append(f"{s} ({when(r['ts'], config)})")
        facts.append("At the reception: " + "; ".join(parts) + ".")
    else:
        facts.append("You asked the reception for nothing during your stay.")
    topics = [r.get("topic") for r in logs["hemy_checkin"] if r.get("topic")]
    if topics:
        facts.append("At check-in you asked Hemy about: " + "; ".join(TOPIC.get(x, x) for x in dict.fromkeys(topics)) + ".")
    return {"name": name, "room": str(stay["room"]), "about": about, "facts": facts}, sorted(ids)


questions_parse_time = None
questions_parse_dest = None


def main() -> int:
    global questions_parse_time, questions_parse_dest
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(T / "src"))
    ap.add_argument("--data", default=str(T / "hotel"))
    ap.add_argument("--clock-offset-min", type=int, default=int(os.environ.get("TRY_CLOCK_OFFSET_MIN", "-420")))
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--min-questions", type=int, default=8, help="askable questions a stay needs (6 + margin)")
    ap.add_argument("--out", default=str(T / "cards.json"))
    a = ap.parse_args()
    config, i18n, questions, store = load_code(Path(a.src))
    questions_parse_time, questions_parse_dest = questions.parse_time, questions.parse_destination
    hotel = store.HotelData(Path(a.data))
    now = config.HotelClock(a.clock_offset_min).now()
    ctx = questions.Ctx(hotel, now)
    bank = questions.QuestionBank()
    rows = []
    for s in hotel.in_house():
        if s.get("source") != "synthetic" or not s.get("room"):
            continue                                   # only the mock hotel's invented guests
        logs = hotel.logs_for(s)
        applicable = {t.id: v for t in bank.templates.values() if t.ask for v in [bank.applies(t, s, logs, ctx)] if v}
        cands = bank.eligible_candidates(s, logs, set(), [], ctx)
        stay_facts = sum(1 for c in cands if c.template.family in ("bar", "restaurant", "minibar", "room_service", "requests", "hemy"))
        if len(cands) < a.min_questions:
            continue
        rows.append((stay_facts, len(cands), s, logs, applicable))
    rows.sort(key=lambda r: (-r[0], -r[1], r[2]["room"]))
    chosen, floors = [], {}
    for r in rows:                                     # spread over the floors: at most n/4 + 1 per floor
        f = str(r[2]["room"])[0]
        if floors.get(f, 0) >= a.n // 4 + 1:
            continue
        floors[f] = floors.get(f, 0) + 1
        chosen.append(r)
        if len(chosen) == a.n:
            break
    guests, strangers, coverage = [], [], {}
    for _, nq, s, logs, applicable in sorted(chosen, key=lambda r: r[2]["room"]):
        card, ids = card_for(s, logs, applicable, ctx, config, i18n)
        guests.append(card)
        coverage[card["room"]] = ids
        strangers.append({"room": card["room"],
                          "hint": f"You know only the number on the door: room {card['room']}, floor {card['room'][0]}. "
                                  "You have never met the guest and know nothing about their stay."})
    out = {"guests": guests, "strangers": strangers,
           "note": "All guests are invented (the test hotel's mock records). The guest card is your stay: answer "
                   "from it in your own words or by tapping; if something is not on the card, tap \"I don't know\". "
                   "Tonight is Friday night in the test hotel. On a phone, hold it upright: the robot screen is made for a "
                   "large landscape screen, and on a phone turned sideways some buttons are covered. A laptop or "
                   "tablet works best."}
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    Path(a.out + ".coverage.json").write_text(json.dumps(coverage, indent=1), encoding="utf-8")
    print(f"{len(guests)} guest cards, {len(strangers)} stranger cards -> {a.out} (hotel time {now:%a %H:%M}; "
          f"{len(rows)} stays had at least {a.min_questions} askable questions)")
    for g in guests:
        print(f"  {g['room']} {g['name']}: {len(g['facts'])} facts, covers {len(coverage[g['room']])} templates")
    return 0


if __name__ == "__main__":
    sys.exit(main())
