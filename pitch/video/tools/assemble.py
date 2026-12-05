"""Cut the clips into the storyboard's scenes, join them, burn in the captions and lay the voices under it.

    python3 -I pitch/video/tools/assemble.py WORK OUT.mp4 [--voice FILE]

- The cut (which clip, from where, how fast) is tools/cut.py's, the same one narrate.py placed the voices on.
  A good clip of this run replaces the last good one in pitch/video/clips/.
- Captions: the PNG bands of tools/captions.mjs (made from the spoken words), with a 0.2 s fade.
- Sound: WORK/narration.wav (every voice of the film, placed by narrate.py). --voice FILE (the captain's take)
  replaces the host lines: the take is laid under, and the guests' and the night manager's lines from narrate.py
  are mixed on top. Loudness -16 LUFS. AAC 192 kb/s.
- WORK/animations.json: every class change of the character (card and kiosk) on the film's clock, for check.py.
- Output: H.264 (High, yuv420p, CRF 18), 30 fps, 1920x1080, +faststart. One ffmpeg at a time.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
ROOM_TONE_AMP = 0.028  # brown noise, low-passed 60-700 Hz: about -47 dBFS RMS (measured with astats: 0.02 gave -50.1)
import cut as CUT  # noqa: E402


def run(cmd: list[str]) -> None:
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg failed: " + " ".join(cmd[:6]) + " ...\n" + r.stderr[-1500:])


def animations(rows: list[dict]) -> list[dict]:
    """[{start, end, name, kind: state|play|speaking, where}] on the film's clock, cut to what is in the film."""
    out = []
    for r in rows:
        log = r["meta"].get("anim") or []
        for j, (a, b) in enumerate(r.get("pieces") or [[r["start"], r["start"] + r["take"]]]):   # only what is in the film
            for k, e in enumerate(log):
                t0 = e["t"]
                t1 = log[k + 1]["t"] if k + 1 < len(log) else r["meta"].get("end", t0 + 1)
                lo, hi = max(t0, a), min(t1, b)
                if hi <= lo:
                    continue
                for c in e.get("on") or []:
                    kind = "speaking" if c == "hm-speaking" else ("state" if c.startswith("hm-state-") else "play")
                    name = "talk" if c == "hm-speaking" else c.split("-", 2)[2]
                    # a held frame after this piece keeps what was on screen at its end
                    out.append({"start": round(CUT.piece_film(r, j, lo), 2), "end": round(CUT.piece_film(r, j, hi, at_end=(hi >= b - 1e-6)), 2),
                                "name": name, "kind": kind, "where": e.get("where", "card"), "scene": r["scene"]})
    # join touching pieces of the same animation
    out.sort(key=lambda x: (x["where"], x["name"], x["kind"], x["start"]))
    merged: list[dict] = []
    for x in out:
        m = merged[-1] if merged else None
        if m and (m["where"], m["name"], m["kind"]) == (x["where"], x["name"], x["kind"]) and x["start"] - m["end"] < 0.05:
            m["end"] = max(m["end"], x["end"])
        else:
            merged.append(dict(x))
    return sorted(merged, key=lambda x: x["start"])


HOST_BOX = (1450, 828, 470, 252)   # x, y, w, h of the corner below the door panel where the host is laid (web/host.html)


def host_clip(work: str, report: list[str]) -> dict | None:
    """The host beside the robot screen (tools/shoot.mjs --host 1, recorded after the voices were placed)."""
    try:
        m = json.load(open(os.path.join(work, "clips", "host.json")))
    except Exception:  # noqa: BLE001
        report.append("HOST: no host clip in this run; the robot-screen scenes have no host in the corner")
        return None
    vid = os.path.join(work, "clips", "host.webm")
    if not m.get("ok") or not os.path.exists(vid) or "host" not in (m.get("marks") or {}):
        report.append("HOST: the host clip failed (" + str(m.get("error", "?")).split("\n")[0][:120] + "); no host in the corner")
        return None
    m["vid"] = vid
    return m


def host_animations(h: dict, rows: list[dict]) -> list[dict]:
    w0, w1 = h["window"]
    mark = h["marks"]["host"]
    log = [e for e in h.get("anim") or [] if e.get("where") == "host"]
    out = []
    for k, e in enumerate(log):
        a = w0 + e["t"] - mark
        b = w0 + (log[k + 1]["t"] if k + 1 < len(log) else h.get("end", e["t"] + 1)) - mark
        a, b = max(a, w0), min(b, w1)
        if b <= a:
            continue
        scene = next((r["scene"] for r in rows if r["film_t"] <= a < r["film_t"] + r["len"]), "")
        for c in e.get("on") or []:
            kind = "speaking" if c == "hm-speaking" else ("state" if c.startswith("hm-state-") else "play")
            name = "talk" if c == "hm-speaking" else c.split("-", 2)[2]
            out.append({"start": round(a, 2), "end": round(b, 2), "name": name, "kind": kind, "where": "host", "scene": scene})
    return out


def main() -> int:
    work, out = sys.argv[1], sys.argv[2]
    voice = sys.argv[sys.argv.index("--voice") + 1] if "--voice" in sys.argv else None
    sc = CUT.scenes()
    fps, W, H = sc["fps"], sc["width"], sc["height"]
    report: list[str] = []
    segdir = os.path.join(work, "seg")
    import shutil
    shutil.rmtree(segdir, ignore_errors=True)
    os.makedirs(segdir)
    rows = CUT.cut(work, report, keep=True)
    segs = []
    for i, r in enumerate(rows):
        L, speed = r["len"], r["speed"]
        f = os.path.join(segdir, f"{i:02d}-{r['scene']}.mp4")
        tail = f"setpts=(PTS-STARTPTS)/{speed:.4f},fps={fps},tpad=stop_mode=clone:stop_duration={L + 1:.2f},trim=duration={L:.3f},setpts=PTS-STARTPTS,scale={W}:{H},format=yuv420p"
        ps = r.get("pieces") or [[r["start"], r["start"] + r["take"]]]
        ins, parts = [], []
        ha = r.get("hold_after") or [0.0] * len(ps)
        for k, (p0, p1) in enumerate(ps):   # the waits cut out of a robot-screen scene: its pieces joined
            ins += ["-ss", f"{p0:.3f}", "-t", f"{p1 - p0:.3f}", "-i", r["vid"]]
            # a held frame: the piece's last frame cloned (in source seconds: the scene's speed applies after the join)
            hold = f",tpad=stop_mode=clone:stop_duration={ha[k] * speed:.3f}" if k < len(ha) and ha[k] > 0 else ""
            parts.append(f"[{k}:v]fps={fps},setpts=PTS-STARTPTS{hold}[p{k}]")
        graph = ";".join(parts) + ";" + "".join(f"[p{k}]" for k in range(len(ps))) + f"concat=n={len(ps)}:v=1:a=0[j];[j]{tail}[v]"
        run(["ffmpeg", "-v", "error", "-y", *ins, "-an", "-filter_complex", graph, "-map", "[v]",
             "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-r", str(fps), f])
        segs.append(f)
    total = CUT.total()
    lst = os.path.join(work, "segments.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in segs))
    joined = os.path.join(work, "joined.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])
    anims = animations(rows)
    host = host_clip(work, report)
    if host:
        anims = sorted(anims + host_animations(host, rows), key=lambda x: x["start"])
    json.dump(anims, open(os.path.join(work, "animations.json"), "w"), indent=1)

    caps = json.load(open(os.path.join(work, "captions.json")))
    band = caps["band"]
    inputs = ["-i", joined]
    filt = []
    last = "hv" if host else "0:v"
    for k, c in enumerate(caps["captions"]):
        inputs += ["-loop", "1", "-t", f"{total:.2f}", "-i", c["png"]]
        a, b = c["start"], c["end"]
        filt.append(f"[{k + 1}:v]format=rgba,fade=t=in:st={a:.2f}:d=0.2:alpha=1,fade=t=out:st={max(a, b - 0.2):.2f}:d=0.2:alpha=1[c{k}]")
        filt.append(f"[{last}][c{k}]overlay=0:{H - band}:enable='between(t,{a:.2f},{b:.2f})'[v{k}]")
        last = f"v{k}"
    n_in = len(caps["captions"]) + 1
    for k, c in enumerate(caps.get("badges") or []):
        inputs += ["-loop", "1", "-t", f"{total:.2f}", "-i", c["png"]]
        a, b = c["start"], c["end"]
        filt.append(f"[{n_in + k}:v]format=rgba,fade=t=in:st={a:.2f}:d=0.2:alpha=1,fade=t=out:st={max(a, b - 0.2):.2f}:d=0.2:alpha=1[b{k}]")
        filt.append(f"[{last}][b{k}]overlay=0:0:enable='between(t,{a:.2f},{b:.2f})'[w{k}]")
        last = f"w{k}"
    ai = n_in + len(caps.get("badges") or [])
    if voice:
        # the captain's take for the host lines; the guests and the night manager from narrate.py on top
        nar = json.load(open(os.path.join(work, "narration.json")))
        others = [l for l in nar["lines"] if l["role"] not in ("hemy", "narrator") and l.get("wav")]
        inputs += ["-i", voice]
        names = [f"[{ai}:a]aresample=48000,apad,atrim=duration={total:.3f}[n0]"]
        mix = ["[n0]"]
        for j, l in enumerate(others):
            inputs += ["-i", l["wav"]]
            filt_l = f"[{ai + 1 + j}:a]aresample=48000,adelay={int(l['start'] * 1000)}:all=1[o{j}]"
            names.append(filt_l)
            mix.append(f"[o{j}]")
        filt += names
        filt.append("".join(mix) + f"amix=inputs={len(mix)}:duration=first:normalize=0,atrim=duration={total:.3f},loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[ln]")
    else:
        inputs += ["-i", os.path.join(work, "narration.wav")]
        filt.append(f"[{ai}:a]aresample=48000,apad,atrim=duration={total:.3f},loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[ln]")
    # room tone under the whole film, after the loudness step so that its level stays fixed (about -48 dBFS RMS):
    # whole seconds of digital silence sound like a drop-out in a hall (film critic, finding 9)
    inputs += ["-f", "lavfi", "-t", f"{total:.3f}", "-i", f"anoisesrc=color=brown:amplitude={ROOM_TONE_AMP}:sample_rate=48000:seed=5"]
    filt.append(f"[{len([i for i in inputs if i == '-i']) - 1}:a]lowpass=f=700,highpass=f=60[rt]")
    filt.append(f"[ln][rt]amix=inputs=2:duration=first:normalize=0,atrim=duration={total:.3f}[a]")
    if host:
        # the host's corner: its own background keyed out (the frame's #0d0a09), under the captions and the badges
        w0, w1 = host["window"]
        x, y, w, h = HOST_BOX
        inputs += ["-ss", f"{host['marks']['host']:.3f}", "-t", f"{w1 - w0:.3f}", "-i", host["vid"]]
        hi = len([i for i in inputs if i == "-i"]) - 1
        filt.insert(0, f"[{hi}:v]fps={fps},setpts=PTS-STARTPTS,crop={w}:{h}:{x}:{y},tpad=start_duration={w0:.3f}:color=0x0d0a09,"
                       f"format=rgba,colorkey=0x0d0a09:0.07:0.05[hk]")
        filt.insert(1, f"[0:v][hk]overlay={x}:{y}:enable='between(t,{w0:.2f},{w1:.2f})'[hv]")
        report.append(f"HOST: the host is laid in the corner ({x},{y}) from {w0:.1f} to {w1:.1f} s")
    graph = ";".join(filt)
    tmp = out + ".part.mp4"
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", graph, "-map", f"[{last}]", "-map", "[a]",
         "-c:v", "libx264", "-profile:v", "high", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(fps),
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{total:.3f}", "-movflags", "+faststart", tmp])
    os.replace(tmp, out)
    json.dump({"out": out, "total": total, "voice": voice or "film voices (narrate.py)", "report": report,
               "cut": [{k: v for k, v in r.items() if k not in ("meta", "vid")} for r in rows]},
              open(os.path.join(work, "assemble.json"), "w"), indent=1)
    for r in report:
        print("assemble: " + r)
    print(f"assemble: wrote {out} ({total:.1f} s, sound: {'the given take ' + voice if voice else 'the film voices'})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
