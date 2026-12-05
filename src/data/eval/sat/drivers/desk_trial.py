"""Trial of desk_count.py on a scratch state with labelled sessions (in-process, no port, replay mode, a copy of the red
team's generated hotel). Genuine sessions tap the true option; impostor sessions tap at random; one attempt is left
unlabelled; one spoken answer is sent when the build has the route. Then desk_count.py runs on the scratch state and its
counts are compared with what this script did."""
import json, random, shutil, subprocess, sys, tempfile
from pathlib import Path

SRC = Path("/home/user/projects/hack-apertus-basel/hemy/src")
sys.path.insert(0, str(SRC))
from fastapi.testclient import TestClient  # noqa: E402
from hemy.api import create_app  # noqa: E402
from hemy.config import HotelClock, Settings  # noqa: E402
from hemy.porter import Porter  # noqa: E402

EV = Path("/tmp/claude-1000/s/965696757333/scratchpad/morning/eval")
tmp = Path(tempfile.mkdtemp(dir=EV, prefix="desk-trial-"))
data, state = tmp / "hotel", tmp / "state"
shutil.copytree(SRC / "data/eval/tmp-redteam/hotel-base", data)
rooms = json.loads((SRC / "data/eval/tmp-redteam/targets.json").read_text())["targets"][:6]
rng = random.Random(5)
app = create_app(Settings(mode="replay", data_dir=data, state_dir=state, pad_ms={}),
                 porter=Porter(mode="replay", data_dir=data), clock=HotelClock(0))
plan = [("genuine", True), ("genuine", True), ("genuine", True), ("stranger", False), ("stranger", False),
        ("companion", False), ("watched", False), (None, False)]
done = []
with TestClient(app) as c:
    h = app.state.hemy()
    for i, (kind, true) in enumerate(plan):
        room = rooms[i % len(rooms)]
        c.post("/api/staff/reset", json={"room": room, "templates": True, "key": True})
        sid = c.post("/api/lostkey/start", json={"room": room, "lang": "en"}).json()["sid"]
        q = c.get(f"/api/lostkey/{sid}/question").json()
        while not q.get("done"):
            cur = h.db.session_get(sid)["state"]["current"]
            if true and cur.get("true_ids"):
                oid = cur["true_ids"][0]
            else:
                oid = rng.choice([o["id"] for o in q["options"] if o["id"] != "dk"])
            q = c.post(f"/api/lostkey/{sid}/answer", json={"qid": q["qid"], "option_id": oid}).json()["next"]
        if kind:
            r = c.post("/api/desk/attempt", json={"sid": sid, "kind": kind, "participant": f"P{i}"})
            assert r.status_code == 200, r.text
        row = h.db.session_get(sid)
        done.append({"kind": kind, "outcome": q.get("outcome"), "n": row["n_questions"]})
print(json.dumps(done))
out = tmp / "out"
r = subprocess.run([str(SRC.parent / ".venv/bin/python"), "tools/eval/desk_count.py", "--state", str(state),
                    "--since", "2000-01-01T00:00:00+01:00", "--until", "2100-01-01T00:00:00+01:00", "--out", str(out)],
                   cwd=str(SRC), capture_output=True, text=True)
print(r.returncode, r.stderr[-800:])
d = json.loads((out / "desk.json").read_text())
m = d["metrics"]
exp = {}
for x in done:
    if x["kind"]:
        e = exp.setdefault(x["kind"], {"n": 0, "any": 0, "full": 0})
        e["n"] += 1
        e["any"] += x["outcome"] in ("FULL", "LIMITED")
        e["full"] += x["outcome"] == "FULL"
ok = True
for k, e in exp.items():
    got = m["kinds"][k]
    same = got["n"] == e["n"] and got["any_key"]["k"] == e["any"] and got["full"]["k"] == e["full"]
    ok &= same
    print(k, "expected", e, "got n", got["n"], "any", got["any_key"]["k"], "full", got["full"]["k"], "same" if same else "DIFFERENT")
imp = sum(e["n"] for k, e in exp.items() if k != "genuine")
ok &= m["impostors"]["n"] == imp and m["unlabelled"]["n"] == 1 and m["participants"] == sum(1 for x in done if x["kind"])
print("impostors n", m["impostors"]["n"], "expected", imp, "| unlabelled", m["unlabelled"]["n"], "| participants", m["participants"])
txt = (out / "desk.json").read_text() + (out / "sessions.jsonl").read_text() + (out / "open_answers.json").read_text()
leak = [p for p in ("P0", "P1", "P3") if f'"{p}"' in txt]
print("participant labels in the output:", leak or "none")
ok &= not leak
print("TRIAL", "PASS" if ok else "FAIL")
res = {"trial": "desk_count.py on a scratch state with 8 sessions (3 genuine, 2 stranger, 1 companion, 1 watched, "
                "1 unlabelled), in-process, replay", "sessions": done, "pass": bool(ok)}
(SRC / "data/eval/sat/desk_count_trial.json").write_text(json.dumps(res, indent=1) + "\n")
shutil.rmtree(tmp)
