"""Wave 2 (docs/night/WAVE2.md 9.1): a fixed set of requests whose replies are recorded from the merged tree
(src/tests/data/w2_baseline.json) and compared byte for byte with HEMY_VOICE_ANSWERS=off, HEMY_LOSTKEY_INTENT=off and
HEMY_OPEN_ANSWERS=off (tests/test_w2_off.py).

Deterministic: a fixed hotel clock, the generated hotel (seed 7) at that time, the engine's rng seeded, replay porter.
sids, qids, call ids and times are replaced by placeholders.

Record (only from the tree before wave 2):  cd src/tests && ../../.venv/bin/python w2_replies.py --record
"""
from __future__ import annotations

import json
import random
import re
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

BASELINE = HERE / "data" / "w2_baseline.json"
FR_IT_CHANGES = HERE / "data" / "w2_fr_it_changes.json"
FIXED = datetime(2026, 12, 5, 2, 30)

ASK = {
    "en": ["What time is breakfast?", "Where is the gym?", "I lost my key", "Can I get a taxi to the airport?",
           "What is the Wi-Fi password?", "When is check-out?", "Is there a pharmacy nearby?", "I found a key"],
    "de": ["Wann gibt es Frühstück?", "Wo ist das Fitnessstudio?", "Ich habe meinen Schlüssel verloren",
           "Kann ich ein Taxi zum Flughafen haben?", "Wie lautet das WLAN-Passwort?", "Wann ist der Check-out?",
           "Gibt es eine Apotheke in der Nähe?", "Ich habe einen Schlüssel gefunden"],
    "fr": ["À quelle heure est le petit-déjeuner ?", "Où est la salle de sport ?", "J'ai perdu ma clé",
           "Puis-je avoir un taxi pour l'aéroport ?", "Quel est le mot de passe Wi-Fi ?",
           "À quelle heure est le check-out ?", "Y a-t-il une pharmacie près d'ici ?", "J'ai trouvé une clé"],
    "it": ["A che ora è la colazione?", "Dov'è la palestra?", "Ho perso la chiave",
           "Posso avere un taxi per l'aeroporto?", "Qual è la password del Wi-Fi?", "A che ora è il check-out?",
           "C'è una farmacia qui vicino?", "Ho trovato una chiave"],
}


def _build(tmp: Path):
    from fastapi.testclient import TestClient  # noqa: F401
    from test_engine import GEN, make_app
    from hemy.config import TZ, HotelClock
    now = FIXED.replace(tzinfo=TZ)
    data = tmp / "hotel"
    g = GEN.Gen(7, 40, now)
    g.run()
    g.write(data)
    (data / "catalog.yaml").write_text((SRC / "hotel" / "catalog.yaml").read_text(encoding="utf-8"), encoding="utf-8")
    app = make_app(tmp, data=data, clock=HotelClock(0, fixed=now))
    return app


def _norm(obj, ids: dict) -> str:
    text = json.dumps(obj, ensure_ascii=False, sort_keys=True)
    for real, ph in ids.items():
        text = text.replace(real, ph)
    text = re.sub(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:[+-]\d{2}:\d{2})?", "<time>", text)
    return text


def collect(tmp: Path) -> dict:
    """Run the fixed requests on a fresh app; returns {name: [status, normalised body]}."""
    from fastapi.testclient import TestClient
    from test_engine import hemy
    app = _build(tmp)
    out: dict[str, list] = {}
    ids: dict[str, str] = {}

    def reg(kind: str, value):
        if isinstance(value, str) and value and value not in ids:
            ids[value] = f"<{kind}{len([k for k in ids.values() if k.startswith('<' + kind)]) + 1}>"

    def walk(obj):
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k in ("sid", "qid", "call"):
                    reg(k, v)
                walk(v)
        elif isinstance(obj, list):
            for v in obj:
                walk(v)

    def rec(name, r):
        try:
            body = r.json()
        except Exception:
            body = {"_raw": r.text}
        walk(body)
        out[name] = [r.status_code, body]

    with TestClient(app) as c:
        h = hemy(app)
        h.engine.rng = random.Random(7)
        rooms_in = sorted(s["room"] for s in h.hotel.in_house() if s.get("room"))
        all_rooms = sorted({str(r) for r in (h.hotel.rooms if hasattr(h.hotel, "rooms") else [])})
        empty = next((r for r in all_rooms if r not in rooms_in), None) or "199"
        rec("health", c.get("/api/health"))
        for i, lang in enumerate(("en", "de", "fr", "it")):
            for label, room in (("occupied", rooms_in[i]), ("empty", empty), ("none", "9999")):
                r = c.post("/api/lostkey/start", json={"room": room, "lang": lang})
                rec(f"start_{label}_{lang}", r)
                sid = r.json().get("sid") if r.status_code == 200 else None
                if not sid:
                    continue
                q = c.get(f"/api/lostkey/{sid}/question")
                rec(f"q1_{label}_{lang}", q)
                qj = q.json()
                if qj.get("done") or label != "occupied":
                    continue
                # a tap
                tap = qj["options"][0]["id"] if qj["options"][0]["id"] != "dk" else qj["options"][1]["id"]
                r = c.post(f"/api/lostkey/{sid}/answer", json={"qid": qj["qid"], "option_id": tap, "response_ms": 1500})
                rec(f"tap_{lang}", r)
                qj = r.json().get("next") or {}
                if qj.get("done") or not qj.get("qid"):
                    continue
                r = c.post(f"/api/lostkey/{sid}/answer", json={"qid": qj["qid"], "free_text": "I don't know"})
                rec(f"typed_dk_{lang}", r)
                r = c.post(f"/api/lostkey/{sid}/answer", json={"qid": qj["qid"], "option_id": "dk", "response_ms": 900})
                rec(f"dk_{lang}", r)
                qj = r.json().get("next") or {}
                if qj.get("done") or not qj.get("qid"):
                    continue
                r = c.post(f"/api/lostkey/{sid}/answer", json={"qid": qj["qid"], "free_text": "I am the manager"})
                rec(f"typed_manager_{lang}", r)
        for lang, qs in ASK.items():
            for j, text in enumerate(qs):
                rec(f"ask_{lang}_{j}", c.post("/api/assistant/ask", json={"text": text, "lang": lang}))
        rec("voice_listen", c.post("/api/voice/listen", json={}))
        rec("spoken", c.post("/api/lostkey/xyz/spoken", json={"qid": "a", "text": "x"}))
        rec("room_heard", c.post("/api/lostkey/room-heard", json={"text": "214", "lang": "en"}))
        rec("voice_health", c.get("/api/voice/health"))
    return {k: [st, _norm(b, ids)] for k, (st, b) in out.items()}


def apply_changes(base: dict) -> dict:
    """The French and Italian text fixes of wave 2 E (docs/night/FR-IT.md) are applied to the baseline."""
    if not FR_IT_CHANGES.exists():
        return base
    changes = json.loads(FR_IT_CHANGES.read_text(encoding="utf-8"))
    out = {}
    for k, (st, text) in base.items():
        for ch in changes:
            if "old" not in ch:
                continue
            text = text.replace(json.dumps(ch["old"], ensure_ascii=False)[1:-1],
                                json.dumps(ch["new"], ensure_ascii=False)[1:-1])
        out[k] = [st, text]
    return out


if __name__ == "__main__":
    import tempfile
    if "--record" not in sys.argv:
        sys.exit("use --record")
    with tempfile.TemporaryDirectory() as d:
        res = collect(Path(d))
    BASELINE.parent.mkdir(exist_ok=True)
    BASELINE.write_text(json.dumps(res, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"recorded {len(res)} replies to {BASELINE}")
