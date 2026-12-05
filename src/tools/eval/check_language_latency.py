#!/usr/bin/env python3
"""Adversarial re-run of the language_latency eval (checker role, team SPARK, Fri 4 Dec 2026).

Loads src/tools/eval/language_latency.py READ-ONLY as a module and points every output path at the checker's own
folders, so the eval agent's run folders, pitch JSON and docs are never touched:
  raw runs  -> src/data/eval/check-language_latency/runs/<stamp>-seed<n>/
  hotel     -> src/data/eval/tmp-check-language_latency/hotel   (tools/gen_hotel.py --seed <n> --rooms 40)
  state     -> src/data/eval/tmp-check-language_latency/state
The corpus is the eval agent's (src/data/eval/language_latency/listener_corpus.yaml), read only. No --write, no
server (the session part is not re-run). Default parts: listener (232 calls) and phrase (40 calls).

Then compares the new run item by item with a reference run (default: the eval agent's merged run).

--oracle-replay REPS (no model, no server): the engine in-process with the ReplayPorter and a perfect-recall guest
on EVERY in-house room of the eval agent's seed-34 hotel (copied), to see how far the 4 session rooms are from a
typical stay. Result: src/data/eval/check-language_latency/oracle_replay.json.

Usage (from src/):
  ../.venv/bin/python tools/eval/check_language_latency.py --seed 34
  ../.venv/bin/python tools/eval/check_language_latency.py --compare-only RUN_DIR   # no model calls
  ../.venv/bin/python tools/eval/check_language_latency.py --oracle-replay 5        # no model calls
"""
from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[2]
ORIG = SRC / "tools" / "eval" / "language_latency.py"
MY_DATA = SRC / "data" / "eval" / "check-language_latency"
MY_TMP = SRC / "data" / "eval" / "tmp-check-language_latency"
REF_RUN = SRC / "data" / "eval" / "language_latency" / "runs" / "_merged"


def load_orig():
    spec = importlib.util.spec_from_file_location("language_latency_ro", ORIG)
    ll = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ll)
    ll.DATA_DIR = MY_DATA                      # run folders go here
    ll.TMP = MY_TMP
    ll.HOTEL = MY_TMP / "hotel"
    ll.RESULT_JSON = MY_TMP / "never-written.json"   # publish() is never called (no --write)
    ll.RESULT_MD = MY_TMP / "never-written.md"
    return ll


def read_jsonl(p: Path) -> list:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


def compare(new_dir: Path, ref_dir: Path) -> dict:
    """Item-by-item agreement of the new run with the reference run."""
    out = {"new": str(new_dir), "ref": str(ref_dir)}
    new = {r["id"]: r for r in read_jsonl(new_dir / "listener.jsonl")}
    ref = {r["id"]: r for r in read_jsonl(ref_dir / "listener.jsonl")}
    common = sorted(set(new) & set(ref))
    if common:
        def acc(rows, key):
            if key == "porter":
                return sum(1 for r in rows if (r.get("porter") or {}).get("option_id") == r["expected_id"])
            return sum(1 for r in rows if r.get("model_id") == r["expected_id"])

        def dang(rows):
            return sum(1 for r in rows if (r.get("porter") or {}).get("option_id") is not None
                       and (r.get("porter") or {}).get("option_id") not in r["meant_ids"])
        same_options = sum(1 for i in common if new[i]["options"] == ref[i]["options"])
        porter_same = [i for i in common if (new[i].get("porter") or {}).get("option_id") == (ref[i].get("porter") or {}).get("option_id")]
        model_same = [i for i in common if new[i].get("model_raw") == ref[i].get("model_raw")]
        scr = [i for i in common if new[i].get("screen_result") is not None and ref[i].get("screen_result") is not None]
        scr_same = [i for i in scr if (new[i]["screen_result"].get("lower_to"), new[i]["screen_result"].get("remark"))
                    == (ref[i]["screen_result"].get("lower_to"), ref[i]["screen_result"].get("remark"))]
        p_diff = []
        for i in common:
            pn, pr = new[i].get("model_p"), ref[i].get("model_p")
            if isinstance(pn, (int, float)) and isinstance(pr, (int, float)):
                p_diff.append(abs(pn - pr))
        out["listener"] = {
            "n_common": len(common), "same_option_order": same_options,
            "porter_same_prediction": len(porter_same), "model_same_raw_letter": len(model_same),
            "porter_changed": [{"id": i, "said": new[i]["said"], "ref": (ref[i].get("porter") or {}).get("option_id"),
                                "new": (new[i].get("porter") or {}).get("option_id"), "expected": new[i]["expected_id"],
                                "ref_p": ref[i].get("model_p"), "new_p": new[i].get("model_p")}
                               for i in common if i not in porter_same],
            "model_p_abs_diff_max": round(max(p_diff), 4) if p_diff else None,
            "porter_accuracy": {"new": acc([new[i] for i in common], "porter"), "ref": acc([ref[i] for i in common], "porter")},
            "model_accuracy": {"new": acc([new[i] for i in common], "model"), "ref": acc([ref[i] for i in common], "model")},
            "porter_dangerous": {"new": dang([new[i] for i in common]), "ref": dang([ref[i] for i in common])},
            "screen_same": f"{len(scr_same)}/{len(scr)}",
            "screen_changed": [{"id": i, "said": new[i]["said"], "ref": ref[i]["screen_result"], "new": new[i]["screen_result"]}
                               for i in scr if i not in scr_same],
        }
    rn = {r["id"]: r for r in read_jsonl(new_dir / "remarks.jsonl")}
    rr = {r["id"]: r for r in read_jsonl(ref_dir / "remarks.jsonl")}
    if rn:
        out["remarks_same"] = sum(1 for i in rn if i in rr and (rn[i]["porter"].get("lower_to"), rn[i]["porter"].get("remark"))
                                  == (rr[i]["porter"].get("lower_to"), rr[i]["porter"].get("remark")))
        out["remarks_n"] = len(rn)
    pn = {(r["template"], r["lang"]): r for r in read_jsonl(new_dir / "phrase.jsonl")}
    pr = {(r["template"], r["lang"]): r for r in read_jsonl(ref_dir / "phrase.jsonl")}
    if pn:
        ks = sorted(set(pn) & set(pr))
        allc = ("lang_ok", "polite_ok", "no_leak", "length_ok", "one_question")
        out["phrase"] = {
            "n_common": len(ks),
            "same_guest_text": sum(1 for k in ks if pn[k]["guest_sees"] == pr[k]["guest_sees"]),
            "new_all_checks": sum(1 for k in ks if all(pn[k]["final"][c] for c in allc)),
            "new_model_used": sum(1 for k in ks if pn[k]["model_used"]),
            "new_real_rewordings": sum(1 for k in ks if pn[k]["model_used"] and pn[k]["guest_sees"].strip() != pn[k]["reference"].strip()),
            "changed": [{"key": list(k), "ref": pr[k]["guest_sees"], "new": pn[k]["guest_sees"]} for k in ks
                        if pn[k]["guest_sees"] != pr[k]["guest_sees"]],
        }
    return out


async def oracle_replay(hotel_dir: Path, reps: int, session_rooms: list[str]) -> dict:
    """No model, no server: LostKeyEngine in-process with the ReplayPorter, no padding, a fresh state DB per
    session. A genuine guest with perfect recall (taps true_ids[0], as in language_latency's sessions) on EVERY
    in-house room, `reps` times each (the engine's rng is SystemRandom, so option order and code choice vary)."""
    import os
    import shutil
    import statistics
    os.environ["HEMY_DATA"] = str(hotel_dir)
    os.environ["HEMY_MODE"] = "replay"
    sys.path.insert(0, str(SRC))
    from hemy.config import HotelClock
    from hemy.engine import LostKeyEngine, ReplayPorter
    from hemy.events import EventBus
    from hemy.questions import Ctx, QuestionBank
    from hemy.store import HotelData, StateDB
    hotel = HotelData(hotel_dir)
    bank = QuestionBank()
    ctx = Ctx(hotel, HotelClock(0).now())
    rooms = []
    for s in hotel.in_house():
        c = bank.eligible_candidates(s, hotel.logs_for(s), set(), [], ctx)
        rooms.append((round(sum(x.info_bits for x in c[:6]), 2), s["room"]))
    rooms.sort(reverse=True)
    work = MY_TMP / "oracle-state"
    rows = []
    for rank, (bits, room) in enumerate(rooms, 1):
        for rep in range(reps):
            sd = work / f"{room}-{rep}"
            if sd.exists():
                shutil.rmtree(sd)
            sd.mkdir(parents=True)
            eng = LostKeyEngine(hotel, StateDB(sd), bank, ReplayPorter(), EventBus(), HotelClock(0), pad_ms={})
            st = await eng.start(room, "en")
            cur = await eng.question(st["sid"])
            n = 0
            while not cur.get("done") and n <= 8:
                n += 1
                true_ids = (eng.db.session_get(st["sid"])["state"].get("current") or {}).get("true_ids") or []
                r = await eng.answer(st["sid"], cur["qid"], option_id=true_ids[0] if true_ids else "dk")
                cur = r.get("next") or r
            rows.append({"room": room, "rank": rank, "top6_bits": bits, "rep": rep, "outcome": cur.get("outcome"),
                         "n_questions": n, "session_room": room in session_rooms})
            shutil.rmtree(sd)
    out = {"n_rooms": len(rooms), "reps": reps, "sessions": len(rows)}
    for name, sel in (("all_rooms", rows), ("session_rooms", [r for r in rows if r["session_room"]]),
                      ("other_rooms", [r for r in rows if not r["session_room"]]),
                      ("bottom_half_rooms", [r for r in rows if r["rank"] > len(rooms) // 2])):
        if sel:
            out[name] = {"n": len(sel), "outcomes": dict(sorted(Counter_(r["outcome"] for r in sel).items())),
                         "questions_median": statistics.median(r["n_questions"] for r in sel)}
    out["per_room"] = [{"room": room, "rank": rk, "top6_bits": b,
                        "outcomes": dict(Counter_(r["outcome"] for r in rows if r["room"] == room))}
                       for rk, (b, room) in enumerate(rooms, 1)]
    return out


def Counter_(it):
    from collections import Counter
    return Counter(it)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--oracle-replay", type=int, metavar="REPS",
                    help="no model: perfect-recall guest on every in-house room of --hotel, REPS sessions each")
    ap.add_argument("--hotel", default=str(MY_TMP / "hotel-orig-copy"),
                    help="hotel folder for --oracle-replay (default: copy of the eval agent's seed-34 hotel)")
    ap.add_argument("--seed", type=int, default=34)
    ap.add_argument("--parts", default="listener,phrase")
    ap.add_argument("--max-calls", type=int, default=300)
    ap.add_argument("--timeout-scale", type=float, default=3.0)
    ap.add_argument("--ref", default=str(REF_RUN), help="reference run folder to compare with")
    ap.add_argument("--compare-only", metavar="RUN_DIR")
    args = ap.parse_args()
    if args.oracle_replay:
        hotel = Path(args.hotel)
        if not (hotel / "pms.json").exists() and hotel == MY_TMP / "hotel-orig-copy":
            import shutil   # read-only copy of the hotel the eval agent's sessions ran on
            shutil.copytree(SRC / "data" / "eval" / "tmp-language_latency" / "hotel", hotel)
        res = asyncio.run(oracle_replay(Path(args.hotel), args.oracle_replay, ["203", "410", "310", "110"]))
        MY_DATA.mkdir(parents=True, exist_ok=True)
        (MY_DATA / "oracle_replay.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps({k: v for k, v in res.items() if k != "per_room"}, ensure_ascii=False, indent=1))
        return 0
    if args.compare_only:
        res = compare(Path(args.compare_only), Path(args.ref))
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0
    if "session" in args.parts:
        print("the checker does not start a server; drop 'session' from --parts", file=sys.stderr)
        return 2
    ll = load_orig()
    ll.prepare_env(args.seed, replay=False)
    before = set((MY_DATA / "runs").glob("*")) if (MY_DATA / "runs").exists() else set()
    ns = argparse.Namespace(seed=args.seed, parts=args.parts, replay=False, max_calls=args.max_calls,
                            timeout_scale=args.timeout_scale, n_latency=20, sessions="", write=False, merge=[],
                            aggregate=None)
    asyncio.run(ll.main_async(ns))
    new_dirs = sorted(set((MY_DATA / "runs").glob("*")) - before)
    run_dir = new_dirs[-1]
    res = compare(run_dir, Path(args.ref))
    (run_dir / "compare_with_ref.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
