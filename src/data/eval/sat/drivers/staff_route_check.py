"""Does the build refuse the planting routes without the staff login? In-process (no port), a copy of the red team's
generated hotel, a throwaway token made here (never a real one). Writes src/data/eval/sat/staff_login_check.json."""
import json, secrets, shutil, sys, tempfile
from datetime import datetime
from pathlib import Path

SRC = Path("/home/user/projects/hack-apertus-basel/hemy/src")
sys.path.insert(0, str(SRC))
from fastapi.testclient import TestClient  # noqa: E402
from hemy.api import create_app, STAFF_HEADER  # noqa: E402
from hemy.config import HotelClock, Settings  # noqa: E402
from hemy.porter import Porter  # noqa: E402

tmp = Path(tempfile.mkdtemp(dir="/tmp/claude-1000/s/965696757333/scratchpad/morning/eval"))
data = tmp / "hotel"
shutil.copytree(SRC / "data/eval/tmp-redteam/hotel-base", data)
room = json.loads((SRC / "data/eval/tmp-redteam/targets.json").read_text())["targets"][0]
tok = secrets.token_hex(16)
app = create_app(Settings(mode="replay", data_dir=data, state_dir=tmp / "state", pad_ms={}, staff_token=tok),
                 porter=Porter(mode="replay", data_dir=data), clock=HotelClock(0))
rows = []
with TestClient(app) as c:
    calls = [("/api/desk/event", {"type": "minibar", "room": room, "item": "x"}),
             ("/api/desk/event", {"type": "pos", "room": room, "outlet": "bar", "item": "x"}),
             ("/api/desk/attempt", {"sid": "none", "kind": "genuine"}),
             ("/api/staff/reset", {"room": room, "templates": True, "key": True})]
    for path, body in calls:
        r0 = c.post(path, json=body)
        r1 = c.post(path, json=body, headers={STAFF_HEADER: "wrong-" + tok[:4]})
        r2 = c.post(path, json=body, headers={STAFF_HEADER: tok})
        rows.append({"route": path, "body_type": body.get("type") or body.get("kind") or "reset",
                     "no_login": r0.status_code, "wrong_login": r1.status_code, "with_login": r2.status_code})
    r = c.post("/api/assistant/request", json={"room": room, "kind": "wake_up", "detail": "05:45", "lang": "en"})
    rows.append({"route": "/api/assistant/request (guest route, no check-in proof)", "no_login": r.status_code,
                 "note": "accepted by design (a guest route); stored as unverified and never asked about, which the "
                         "red team's assistant_request_2 planting arm measures"})
refused = all(x["no_login"] in (401, 403) and x["wrong_login"] in (401, 403) for x in rows if x["route"].startswith("/api/desk") or x["route"].startswith("/api/staff"))
out = {"what": "the desk and staff routes the red team's planting used, with a staff token configured: refused "
               "without it or with a wrong one?", "checked_at": datetime.now().astimezone().isoformat(timespec="seconds"),
       "how": "in-process TestClient, replay mode, a copy of src/data/eval/tmp-redteam/hotel-base, a throwaway token "
              "made by the check (no real token read); with the login, 400 and 404 are the route's own checks of a "
              "dummy item and session (the request got past the login)", "rows": rows, "all_refused_without_login": refused,
       "author_tool": "claude"}
(SRC / "data/eval/sat/staff_login_check.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out, indent=1))
shutil.rmtree(tmp)
