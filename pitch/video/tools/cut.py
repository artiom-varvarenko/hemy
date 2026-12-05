"""Where each scene comes from: one place for narrate.py, assemble.py and check.py to agree on the cut.

cut(work, report) -> list of {scene, clip, vid, meta, start, take, speed, film_t, len}
to_film(rows, clip, t) -> film seconds of clip second t (None if that moment is not in the film)

- Clips: WORK/clips/<clip>.webm + .json from this run; a clip that failed (or is missing) falls back to the last
  good one in pitch/video/clips/ (reported). A good clip of this run replaces the last good one (only assemble.py
  copies; the others only read).
- Each scene is cut from its clip between its marker and the next scene's marker (or its own length for a clip's
  last scene). A segment that ran long is played faster (at most MAX_SPEED; beyond that its end is cut); one that
  ran short holds its last frame for the rest.
- A scene with 'hold' (scenes.json) holds one frame of the robot screen for 'dur' film seconds (the "I understood:
  ..." screen before the guest's Yes, found by hold_point from the recorded class changes); the rest of the scene
  shares the remaining seconds. Rows carry 'hold_after' (film seconds after each piece) and 'holds' (film time, for
  the line that starts on it and the frame's "still frame: held 2.2 s" label). piece_film maps a source second to
  the film for every consumer (narrate, assemble, check).
"""
from __future__ import annotations

import json
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
VIDEO = os.path.dirname(HERE)
GOOD = os.path.join(VIDEO, "clips")
MAX_SPEED = 1.35          # cards (never needed: they are shot to length)
MAX_SPEED_SCREEN = 1.6    # robot-screen scenes; above 1.08 the frame says "shown at 1.4x speed"
WAIT_MIN, KEEP_A, KEEP_B = 3.0, 0.8, 0.6   # a wait of the robot screen (its Hemy thinking) of 3 s or more is cut to
                                           # 1.4 s, and the frame says how much was cut ("9.4 s of waiting cut")


def scenes() -> dict:
    return json.load(open(os.path.join(VIDEO, "scenes.json"), encoding="utf-8"))


def clip_source(work: str, clip: str, report: list[str], keep: bool = False) -> tuple[str, dict]:
    meta_f = os.path.join(work, "clips", clip + ".json")
    vid_f = os.path.join(work, "clips", clip + ".webm")
    meta, why_old = None, False
    if os.path.exists(meta_f):
        try:
            meta = json.load(open(meta_f))
        except Exception:  # noqa: BLE001
            meta = None
    g_vid0 = os.path.join(GOOD, clip + ".webm")
    if meta and meta.get("ok") and os.path.exists(vid_f) and os.path.exists(g_vid0) and os.path.getmtime(g_vid0) > os.path.getmtime(vid_f) + 1:
        meta, why_old = None, True   # an older clip of this work folder (a re-cut did not shoot it): the newer last good one wins
    if meta and meta.get("ok") and os.path.exists(vid_f):
        if keep:
            os.makedirs(GOOD, exist_ok=True)
            shutil.copy2(vid_f, os.path.join(GOOD, clip + ".webm"))   # keeps the time: the work clip stays as new
            json.dump(meta, open(os.path.join(GOOD, clip + ".json"), "w"), indent=1)
            for u in meta.get("utters") or []:   # the guest's spoken words, for a re-cut after /tmp is gone
                if u.get("wav") and os.path.exists(u["wav"]):
                    os.makedirs(os.path.join(GOOD, "voice"), exist_ok=True)
                    shutil.copy2(u["wav"], os.path.join(GOOD, "voice", os.path.basename(u["wav"])))
        return vid_f, meta
    why = "not shot in this run" if why_old else (meta or {}).get("error", "no clip from this run").split("\n")[0][:160]
    g_meta = os.path.join(GOOD, clip + ".json")
    g_vid = os.path.join(GOOD, clip + ".webm")
    if os.path.exists(g_meta) and os.path.exists(g_vid):
        m = json.load(open(g_meta))
        if m.get("ok") and m.get("marks"):
            failed = os.path.exists(meta_f) and not why_old   # shot in this run and failed: a fallback; else simply reused
            report.append(f"FALLBACK {clip}: this run has no good clip ({why}); used the last good clip of {m.get('shot_at', '?')}" if failed
                          else f"REUSED {clip}: not shot in this run; the last good clip of {m.get('shot_at', '?')}")
            return g_vid, m
    raise RuntimeError(f"clip {clip} failed ({why}) and there is no last good clip in {GOOD}")


def variant_of(work: str, clip: str) -> str:
    for d in (os.path.join(work, "clips"), GOOD):
        try:
            m = json.load(open(os.path.join(d, clip + ".json")))
        except Exception:  # noqa: BLE001
            continue
        if m.get("ok"):
            return m.get("variant", "")
    return ""


def waits(meta: dict) -> list[tuple[float, float]]:
    """The robot screen's waits: stretches where the kiosk's own character is in its 'think' state (the screen
    waits for the server: the voice service, Apertus), from the recorded class changes."""
    log = [a for a in meta.get("anim") or [] if a.get("where") == "kiosk"]
    out, t0 = [], None
    for a in log:
        th = "hm-state-think" in (a.get("on") or [])
        if th and t0 is None:
            t0 = a["t"]
        elif not th and t0 is not None:
            out.append((t0, a["t"]))
            t0 = None
    if t0 is not None:
        out.append((t0, meta.get("end", t0)))
    return [(a, b) for a, b in out if b - a >= WAIT_MIN]


def hold_point(meta: dict, spec: dict) -> float | None:
    """The source second to hold (scenes.json 'hold'): the robot screen showing what it heard and waiting for the
    guest's Yes. Found from the recorded class changes: after the guest's utterance number spec['after_utter'], the
    kiosk character speaks (talk) and then listens (listen); the frame just before that listen is held. None when
    the clip has no such moment (a tap-only clip)."""
    us = sorted(meta.get("utters") or [], key=lambda u: u["at"])
    k = int(spec.get("after_utter", 1)) - 1
    if not (0 <= k < len(us)):
        return None
    t_u = us[k]["at"]
    log = [a for a in meta.get("anim") or [] if a.get("where") == "kiosk" and a["t"] > t_u]
    talk = next((a["t"] for a in log if "hm-state-talk" in (a.get("on") or [])), None)
    if talk is None:
        return None
    lis = next((a["t"] for a in log if a["t"] > talk and "hm-state-listen" in (a.get("on") or [])), None)
    return None if lis is None else lis - 0.06


def piece_film(r: dict, j: int, t: float, at_end: bool = False) -> float:
    """Film second of source second t inside piece j of row r. A piece may be followed by a held frame
    (r['hold_after'][j] film seconds); at_end=True maps the piece's end past its hold."""
    ps = r.get("pieces") or [[r["start"], r["start"] + r["take"]]]
    ha = r.get("hold_after") or [0.0] * len(ps)
    off = sum(p1 - p0 for p0, p1 in ps[:j])
    f = r["film_t"] + (off + t - ps[j][0]) / r["speed"] + sum(ha[:j])
    if at_end and j < len(ha):
        f += ha[j]
    return f


def pieces_of(start: float, end: float, ws: list[tuple[float, float]]) -> tuple[list[list[float]], list[dict]]:
    """[start, end] without the middle of each long wait; skips: [{at (source second of the join), cut}]."""
    ps = [[start, end]]
    skips = []
    for a, b in ws:
        c0, c1 = a + KEEP_A, b - KEEP_B
        if c1 <= start or c0 >= end or c1 - c0 < 0.5:
            continue
        c0, c1 = max(c0, start), min(c1, end)
        nxt = []
        for p0, p1 in ps:
            if c1 <= p0 or c0 >= p1:
                nxt.append([p0, p1])
                continue
            if c0 > p0:
                nxt.append([p0, c0])
            if c1 < p1:
                nxt.append([c1, p1])
        ps = nxt
        skips.append({"at": c0, "to": c1, "cut": round(c1 - c0, 1)})
    return ps, skips


def cut(work: str, report: list[str] | None = None, keep: bool = False) -> list[dict]:
    report = report if report is not None else []
    try:   # the last good clips are the host film's: a narrator run (its cards say "the voices were added") keeps none
        if json.load(open(os.path.join(work, "run.json"))).get("mode") == "narrator":
            keep = False
    except Exception:  # noqa: BLE001
        pass
    sc = scenes()
    out = []
    sources: dict = {}
    film_t = 0.0
    ss = sc["scenes"]
    for i, s in enumerate(ss):
        clip = s["clip"]
        if clip not in sources:
            sources[clip] = clip_source(work, clip, report, keep)
        vid, meta = sources[clip]
        marks = meta.get("marks", {})
        if s["id"] not in marks:
            raise RuntimeError(f"clip {clip} has no marker for {s['id']}")
        start = marks[s["id"]]
        same = [x for x in ss[i + 1:] if x["clip"] == clip]
        end = marks.get(same[0]["id"]) if same else None
        screen = not s.get("page")
        if end is None:
            # a clip's last scene: a card is shot to its length; a robot-screen scene runs to the clip's end
            end = (meta.get("end", start + s["len"]) - 0.3) if screen else min(start + s["len"], meta.get("end", start + s["len"]))
        ps, skips = pieces_of(start, end, waits(meta) if screen else [])
        actual = max(0.1, sum(p1 - p0 for p0, p1 in ps))
        L = float(s["len"])
        # a held frame (scenes.json 'hold'): the piece is split there; the scene's other seconds share L minus the hold
        hold, hold_at = s.get("hold") if screen else None, None
        if hold:
            h = hold_point(meta, hold)
            if h is not None and any(p0 + 0.05 < h < p1 - 0.05 for p0, p1 in ps):
                nps = []
                for p0, p1 in ps:
                    if p0 + 0.05 < h < p1 - 0.05:
                        nps += [[p0, h], [h, p1]]
                    else:
                        nps.append([p0, p1])
                ps, hold_at = nps, h
            else:
                report.append(f"{s['id']}: no moment to hold found in clip {clip} ({'none' if h is None else f'{h:.2f} s is in a cut wait or outside the scene'}); not held")
        H = float(hold.get("dur", 0)) if hold and hold_at is not None else 0.0
        L_full, L = L, L - H
        cap = MAX_SPEED_SCREEN if screen else MAX_SPEED
        speed, take = 1.0, actual
        if actual > L:
            speed = min(cap, actual / L)
            take = min(actual, L * speed)
            if actual / L > cap:
                report.append(f"{s['id']}: ran {actual:.1f} s (after cutting waits) for {L:.0f} s; played at {speed:.2f}x and its last {actual - take:.1f} s cut")
            elif speed > 1.02:
                report.append(f"{s['id']}: ran {actual:.1f} s (after cutting waits) for {L:.0f} s; played at {speed:.2f}x")
        elif actual < L - 0.05 and L - actual > 1.5:
            report.append(f"{s['id']}: ran {actual:.1f} s for {L:.0f} s; its last frame is held {L - actual:.1f} s")
        # keep only 'take' seconds of the pieces
        left, kept = take, []
        for p0, p1 in ps:
            if left <= 0.01:
                break
            d = min(p1 - p0, left)
            kept.append([p0, p0 + d])
            left -= d
        for sk in skips:
            report.append(f"{s['id']}: {sk['cut']} s of waiting cut at {sk['at']:.1f} s of the clip")
        hold_after = [0.0] * len(kept)
        holds = []
        if H > 0:
            j = next((j for j, (p0, p1) in enumerate(kept) if abs(p1 - hold_at) < 1e-6 and j + 1 < len(kept)), None)
            if j is None:   # the held moment fell into the part cut at the scene's end: hold the last frame instead
                report.append(f"{s['id']}: the moment to hold ({hold_at:.2f} s) is past the part kept; not held")
            else:
                hold_after[j] = H
        row = {"scene": s["id"], "clip": clip, "vid": vid, "meta": meta, "start": start, "take": take,
               "speed": speed, "film_t": film_t, "len": L_full, "actual": actual, "pieces": kept, "skips": [],
               "hold_after": hold_after, "holds": holds}
        for j, hd in enumerate(hold_after):
            if hd > 0:
                f0 = piece_film(row, j, kept[j][1])
                holds.append({"film": round(f0, 2), "dur": hd, "src": round(kept[j][1], 3), "label": hold.get("label", f"still frame: held {hd:.1f} s")})
                report.append(f"{s['id']}: the frame at {kept[j][1]:.2f} s of the clip held {hd:.1f} s (film {f0:.1f} s), labelled")
        for sk in skips:
            ft = None
            for j, (p0, p1) in enumerate(kept):
                if abs(p1 - sk["at"]) < 0.02:
                    ft = piece_film(row, j, p1, at_end=True)
            if ft is not None:
                row["skips"].append({"film": round(ft, 2), "cut": sk["cut"]})
        out.append(row)
        film_t += L_full
    return out


def to_film(rows: list[dict], clip: str, t: float) -> float | None:
    """Film second of clip second t; None if that moment is not in the film (cut, or outside every scene)."""
    for r in rows:
        if r["clip"] != clip:
            continue
        for j, (p0, p1) in enumerate(r.get("pieces") or [[r["start"], r["start"] + r["take"]]]):
            if p0 <= t < p1:
                return piece_film(r, j, t)
    return None


def to_film_near(rows: list[dict], clip: str, t: float) -> float | None:
    """As to_film, but a moment inside a cut wait maps to the join (for a voice that started while the screen
    waited)."""
    f = to_film(rows, clip, t)
    if f is not None:
        return f
    for r in rows:
        if r["clip"] != clip:
            continue
        ps = r.get("pieces") or []
        for k, (p0, p1) in enumerate(ps):
            if k + 1 < len(ps) and p1 <= t < ps[k + 1][0]:
                return piece_film(r, k, p1, at_end=True)
    return None


def total() -> float:
    return sum(float(s["len"]) for s in scenes()["scenes"])
