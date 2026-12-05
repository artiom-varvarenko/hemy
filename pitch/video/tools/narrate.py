"""The film's voices: fill the lines of scenes.json with the numbers of the day, speak them (ElevenLabs through
tools/eleven.py, cached; Piper on this machine when there is no key file), place them on the film's clock, make the
captions from the spoken words, and write NARRATION.md.

    python3 -I pitch/video/tools/narrate.py WORK --plan        # before the shoot: render every line, WORK/plan.json
    python3 -I pitch/video/tools/narrate.py WORK               # after the shoot: WORK/narration.wav + narration.json
    python3 -I pitch/video/tools/narrate.py WORK --text-only   # only NARRATION.md (no voice, no sound)

Options are read from WORK/run.json (written by make.sh): mode "hemy" (Hemy hosts, first person) or "narrator"
(third person, the same pictures); engine "eleven" or "piper"; voices {role: name or id} to override CHOSEN.json.

- Lines: who = host (Hemy or the narrator), hemy (always Hemy), manager (placed at the stranger clip's 'coming' mark).
  A clip's variant picks 'variants'; 'line_sets' pick lines by the facts that are there; a line whose fact is
  missing says its 'pending' text or is left out (never a typed number).
- Fit: a line longer than its room (to the next line or the scene's end, minus 0.25 s) is rendered again faster
  with atempo (pitch kept, at most 1.15x; eleven_v4 ignores its own speed setting); if it still does not
  fit it is reported: shorten it in scenes.json.
- Captions = the spoken words: one caption per sentence group (at most about 95 characters, two lines), from the
  first to the last word of the group by the voice's own timings, at least 2 s. The guests' spoken words (from the
  clips' 'utters') get a caption with the speaker's name.
"""
from __future__ import annotations

import array
import datetime
import json
import os
import re
import subprocess
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
VIDEO = os.path.dirname(HERE)
sys.path.append(HERE)
import cut as CUT  # noqa: E402
import eleven  # noqa: E402

PIPER = os.path.expanduser("~/models/hemy-voice/piper-venv/bin/piper")
PIPER_VOICE = os.path.expanduser("~/models/hemy-voice/piper/en_GB-cori-medium.onnx")
PIPER_SAY_AS = {"Apertus": "Appertus"}
RATE = 48000
LABEL = {"lena": "Lena", "manager": "Night manager", "stranger": "Stranger"}
MAX_CAP = 78   # characters: two lines of the caption band at 42 px (measured: 89 characters made three)


def fill(text: str, facts: dict) -> tuple[str, list[str]]:
    missing: list[str] = []

    def sub(m: re.Match) -> str:
        name, _, form = m.group(1).partition(".")
        f = facts.get(name)
        if not f or f.get("state") != "ok" or f.get(form or "text") in (None, ""):
            missing.append(name)
            return "pending"
        return str(f.get(form or "text", ""))
    return re.sub(r"\{\{([a-z0-9_.]+)\}\}", sub, text), missing


def tc(t: float) -> str:
    return f"{int(t // 60)}:{t % 60:04.1f}"


def run_opts(work: str) -> dict:
    try:
        r = json.load(open(os.path.join(work, "run.json")))
    except Exception:  # noqa: BLE001
        r = {}
    r.setdefault("mode", "hemy")
    r.setdefault("engine", "eleven" if eleven.available() else "piper")
    r.setdefault("voices", {})
    return r


def lines_for(scene: dict, variant: str, facts: dict) -> list[dict]:
    lines = scene.get("lines", [])
    for ls in scene.get("line_sets", []):
        if all((facts.get(n) or {}).get("state") == "ok" for n in ls.get("need", [])):
            lines = ls["lines"]
            break
    if variant and variant in scene.get("variants", {}):
        lines = scene["variants"][variant]
    return lines


def role_of(line: dict, mode: str) -> str:
    who = line.get("who", "host")
    if who == "host":
        return "hemy" if mode == "hemy" else "narrator"
    return who


class Speaker:
    def __init__(self, opts: dict, work: str):
        self.opts = opts
        self.work = work
        self.dir = os.path.join(work, "narr")
        os.makedirs(self.dir, exist_ok=True)
        self.v = eleven.Voices(overrides=opts.get("voices")) if opts["engine"] == "eleven" else None

    def voice_name(self, role: str) -> str:
        if self.v:
            return self.v.describe(role)
        return "Piper en_GB-cori-medium" + (" (pitched)" if role != "hemy" and role != "narrator" else "")

    def say(self, role: str, text: str, name: str, room: float | None) -> dict:
        out = os.path.join(self.dir, name + ".wav")
        if self.v:
            r = self.v.cfg["roles"][role]
            base = dict(r.get("settings", self.v.cfg.get("default_settings", {})))
            info = None
            try:
                # eleven_v4 hardly changes its pace with the 'speed' setting (measured 06:05: 1.0, 1.08 and 1.15 gave
                # the same lengths within 2%), so a long line is shortened with atempo (pitch kept), at most 1.15x
                info = self.v.say(role, text, out)
                info["speed"] = 1.0
                if room is not None and room < info["dur"] <= room * 1.15:
                    f = info["dur"] / room
                    info = self.v.say(role, text, out, speed=f)
                    info["speed"] = round(f, 3)
                    info["atempo"] = True
            finally:
                r["settings"] = base
            return info
        # Piper: one local voice; Lena and the manager pitched apart so the voices differ
        spoken = text
        for a, b in PIPER_SAY_AS.items():
            spoken = spoken.replace(a, b)
        raw = out + ".22k.wav"
        for scale in (1.0, 0.92, 0.85):
            subprocess.run([PIPER, "-m", PIPER_VOICE, "-f", raw, "--length-scale", str(scale), "--sentence-silence", "0.25"],
                           input=spoken.encode("utf-8"), check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if room is None or wav_len(raw) <= room:
                break
        af = {"lena": "asetrate=22050*1.08,aresample=22050,atempo=0.926", "manager": "asetrate=22050*0.88,aresample=22050,atempo=1.136"}.get(role, "anull")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", af + ",silenceremove=start_periods=1:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse",
                        "-ac", "1", "-ar", str(RATE), "-c:a", "pcm_s16le", out], check=True)
        return {"wav": out, "dur": round(wav_len(out), 3), "words": [], "sent": spoken, "voice": "Piper en_GB-cori-medium", "model": "piper"}


def wav_len(path: str) -> float:
    with wave.open(path) as w:
        return w.getnframes() / float(w.getframerate())


def chunks(text: str) -> list[str]:
    sents = [s for s in re.split(r"(?<=[.?!])\s+", text.strip()) if s]
    out: list[str] = []
    for s in sents:
        while len(s) > MAX_CAP:   # a long sentence: split at a colon, semicolon or comma near the middle
            cut_at = [m.end() for m in re.finditer(r"[:;,]\s", s) if 25 < m.end() < len(s) - 15]
            if not cut_at:
                break
            k = min(cut_at, key=lambda x: abs(x - len(s) / 2))
            out.append(s[:k].strip())
            s = s[k:].strip()
        if out and len(out[-1]) + 1 + len(s) <= MAX_CAP and not out[-1].endswith((":", ";", ",")):
            out[-1] = out[-1] + " " + s
        else:
            out.append(s)
    return out


def caption_times(text: str, info: dict, t0: float) -> list[dict]:
    """Captions of one spoken line: [{start, end, text}] in film seconds."""
    parts = chunks(text)
    words = info.get("words") or []
    nwords = [len(p.split()) for p in parts]
    caps = []
    if words and sum(nwords) == len(words):
        i = 0
        for p, n in zip(parts, nwords):
            ws = words[i:i + n]
            i += n
            caps.append({"start": t0 + ws[0]["start"] - 0.1, "end": t0 + ws[-1]["end"] + 0.25, "text": p})
    else:   # proportional to the characters
        dur = info["dur"]
        total = sum(len(p) for p in parts) or 1
        t = 0.0
        for p in parts:
            d = dur * len(p) / total
            caps.append({"start": t0 + t, "end": t0 + t + d + 0.2, "text": p})
            t += d
    return caps


def plan(work: str) -> int:
    """Render every line that the film may need (all variants and line sets) and write WORK/plan.json with the
    card scenes' speaking windows, so that the character's mouth moves with the real words while a card is shot."""
    opts = run_opts(work)
    facts = json.load(open(os.path.join(work, "numbers.json"), encoding="utf-8"))["facts"]
    sc = CUT.scenes()
    sp = Speaker(opts, work)
    out = {"mode": opts["mode"], "engine": opts["engine"], "scenes": {}}
    n = 0
    for s in sc["scenes"]:
        variants = [""] + list(s.get("variants", {}).keys())
        rows = {}
        for var in variants:
            lines = lines_for(s, var, facts)
            placed = []
            for j, ln in enumerate(lines):
                text, missing = fill(ln.get(opts["mode"]) or ln.get("hemy", ""), facts)
                if missing:
                    text = ln.get("pending", "")
                if not text:
                    continue
                role = role_of(ln, opts["mode"])
                nxt = next((x.get("at") for x in lines[j + 1:] if x.get("at") is not None), s["len"])
                room = (nxt - ln["at"] - 0.25) if ln.get("at") is not None else None
                info = sp.say(role, text, f"{s['id']}-{var or 'main'}-{j + 1}", room)
                n += 1
                speak = []
                if role == "hemy":   # the character's mouth moves only when Hemy speaks
                    ws = info.get("words") or [{"start": 0, "end": info["dur"]}]
                    for w in ws:
                        if speak and w["start"] - speak[-1]["end"] < 0.28:
                            speak[-1]["end"] = w["end"]
                        else:
                            speak.append({"start": w["start"], "end": w["end"]})
                    speak = [{"start": round(ln["at"] + x["start"], 2), "end": round(ln["at"] + x["end"], 2)} for x in speak] if ln.get("at") is not None else []
                placed.append({"j": j, "at": ln.get("at"), "mark": ln.get("mark"), "role": role, "text": text, "missing": missing,
                               "dur": info["dur"], "room": room, "speak": speak})
            rows[var or "main"] = placed
        out["scenes"][s["id"]] = rows
    json.dump(out, open(os.path.join(work, "plan.json"), "w"), indent=1, ensure_ascii=False)
    print(f"narrate: plan of {n} lines ({opts['engine']}, {opts['mode']} film) in {os.path.join(work, 'plan.json')}")
    return 0


def main() -> int:
    work = sys.argv[1]
    if "--plan" in sys.argv:
        return plan(work)
    text_only = "--text-only" in sys.argv
    opts = run_opts(work)
    facts = json.load(open(os.path.join(work, "numbers.json"), encoding="utf-8"))["facts"]
    sc = CUT.scenes()
    report: list[str] = []
    rows = None
    if not text_only:
        rows = CUT.cut(work, report)
    sp = Speaker(opts, work) if not text_only else None
    t = 0.0
    lines, problems, caps = [], [], []
    for i, s in enumerate(sc["scenes"]):
        var = CUT.variant_of(work, s["clip"]) if s.get("variants") else ""
        ls = lines_for(s, var, facts)
        row = rows[i] if rows else None
        for j, ln in enumerate(ls):
            text, missing = fill(ln.get(opts["mode"]) or ln.get("hemy", ""), facts)
            if missing:
                text = ln.get("pending", "")
            if not text:
                continue
            role = role_of(ln, opts["mode"])
            if ln.get("mark") == "hold":   # starts on the scene's held frame (cut.py), and runs to the next timed line
                if not row:
                    continue
                if not row.get("holds"):
                    problems.append(f"{s['id']}: no held frame in this cut; the line \"{text}\" is left out")
                    continue
                start = row["holds"][0]["film"] + 0.15
                nxt = next((x.get("at") for x in ls[j + 1:] if x.get("at") is not None), None)
                room = (t + nxt - start - 0.25) if nxt is not None else (t + s["len"] - start - 0.1)
            elif ln.get("mark"):
                if not row:
                    continue
                cm = (row["meta"].get("marks") or {}).get(ln["mark"])
                start = CUT.to_film(rows, s["clip"], cm) if cm is not None else None
                if start is None:
                    problems.append(f"{s['id']}: the '{ln['mark']}' mark ({cm}) is not in the film's part of the clip; the line \"{text}\" is left out")
                    continue
                room = t + s["len"] - start - 0.1
            else:
                start = t + ln["at"]
                nxt = next((x.get("at") for x in ls[j + 1:] if x.get("at") is not None), s["len"])
                room = nxt - ln["at"] - 0.25
            r = {"id": f"{s['id']}#{j + 1}", "scene": s["id"], "start": round(start, 2), "room": round(room, 1),
                 "text": text, "role": role, "missing": missing, "variant": var}
            if sp:
                info = sp.say(role, text, f"{s['id']}-{var or 'main'}-{j + 1}", room)
                r.update(wav=info["wav"], dur=info["dur"], voice=sp.voice_name(role), sent=info.get("sent"),
                         speed=info.get("speed", 1.0), words=info.get("words") or [])
                if info["dur"] > room + 0.05:
                    problems.append(f"{r['id']}: the spoken line takes {info['dur']:.1f} s, it has {room:.1f} s: shorten it")
                label = LABEL.get(role)
                for c in caption_times(text, info, start):
                    if label:
                        c["text"] = f"{label}: “{c['text']}”"
                    c["who"] = role
                    caps.append(c)
            lines.append(r)
        t += s["len"]
    total = t
    if not text_only:
        # the guests' own words: the same wav the fake microphone played, at the moment it played
        for row in rows:
            for u in row["meta"].get("utters") or []:
                ps = row.get("pieces") or [[row["start"], row["start"] + row["take"]]]
                if not (ps[0][0] <= u["at"] < ps[-1][1]):
                    continue
                ft = CUT.to_film_near(rows, row["clip"], u["at"])
                if u.get("wav") and not os.path.exists(u["wav"]):
                    # /tmp is lost when the laptop restarts: the guest's words are kept beside the last good clips
                    keep = os.path.join(CUT.GOOD, "voice", os.path.basename(u["wav"]))
                    if os.path.exists(keep):
                        u = dict(u, wav=keep)
                if ft is None or not os.path.exists(u.get("wav", "")):
                    problems.append(f"{row['scene']}: the guest's words \"{u.get('text', '')}\" have no sound file ({u.get('wav', '')}); left out")
                    continue
                d = wav_len(u["wav"])
                who = u.get("who", "lena")
                lines.append({"id": f"{row['scene']}:guest", "scene": row["scene"], "start": round(ft, 2), "text": u["text"],
                              "role": who, "wav": u["wav"], "dur": round(d, 2), "guest": True, "voice": u.get("voice", "")})
                caps.append({"start": ft - 0.05, "end": ft + d + 0.3, "text": f"{LABEL.get(who, who.title())}: “{u['text']}”", "who": who})
        lines.sort(key=lambda r: r["start"])
        # one track, the length of the film
        buf = array.array("i", [0] * int(total * RATE + RATE))
        for r in lines:
            src = r["wav"]
            tmp = os.path.join(work, "narr", "_mix.wav")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-ac", "1", "-ar", str(RATE), "-c:a", "pcm_s16le", tmp], check=True)
            with wave.open(tmp) as w:
                data = array.array("h", w.readframes(w.getnframes()))
            i0 = int(r["start"] * RATE)
            for k in range(min(len(data), len(buf) - i0)):
                buf[i0 + k] += data[k]
        out16 = array.array("h", (max(-32768, min(32767, x)) for x in buf[:int(total * RATE)]))
        with wave.open(os.path.join(work, "narration.wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
            w.writeframes(out16.tobytes())
        # captions: at least 2 s; a short one pushes the next one back a little; never past the film's end
        caps.sort(key=lambda c: c["start"])
        for k, c in enumerate(caps):
            c["start"] = max(0.0, round(c["start"], 2))
            if k and c["start"] < caps[k - 1]["end"] + 0.05:
                c["start"] = round(caps[k - 1]["end"] + 0.05, 2)
            c["end"] = round(min(max(c["end"], c["start"] + 2.0), total - 0.05), 2)
        # the frame's honest notes: waits that were cut, scenes played faster
        badges = []
        for row in rows:
            for hd in row.get("holds") or []:
                badges.append({"start": round(hd["film"], 2), "end": round(hd["film"] + hd["dur"], 2), "text": hd["label"], "kind": "hold"})
            for sk in row.get("skips") or []:
                badges.append({"start": round(sk["film"], 2), "end": round(sk["film"] + 2.2, 2), "text": f"{sk['cut']:.1f} s of waiting cut"})
            if row["speed"] > 1.08 and not any(s_["id"] == row["scene"] and s_.get("page") for s_ in sc["scenes"]):
                badges.append({"start": round(row["film_t"] + 0.2, 2), "end": round(row["film_t"] + row["len"] - 0.2, 2),
                               "text": f"shown at {row['speed']:.1f}\u00d7 speed", "kind": "speed"})
    json.dump({"total": total, "mode": opts["mode"], "engine": opts["engine"], "lines": lines, "captions": caps,
               "badges": badges if not text_only else [], "problems": problems, "cut_report": report}, open(os.path.join(work, "narration.json"), "w"), indent=1, ensure_ascii=False)

    now = datetime.datetime.now().astimezone().strftime("%a %d %b %Y, %H:%M")
    md = [
        "# Narration of the film (generated: do not edit by hand)",
        "",
        f"Generated by `tools/narrate.py` on {now}, {opts['mode']} film, voices: {opts['engine']}, with the numbers read from the results files at that moment. Edit the lines in `scenes.json`; `make.sh` writes this file again on every run.",
        "",
        "Speak it yourself (captain): one take of the host lines, each starting at its time; then `pitch/video/make.sh --voice take.wav` (the take replaces the host lines; the guests' words and the night manager stay). Numbers: say exactly the numbers written here.",
        "",
        "| Starts at | At most | Who | Line |",
        "|---|---|---|---|",
    ]
    for r in lines:
        md.append(f"| {tc(r['start'])} | {r.get('room', 0):.1f} s | {r['role']} | {r['text']} |")
    md += ["", f"Total: {tc(total)}.", ""]
    if any(r.get("missing") for r in lines):
        md.append("Lines that fell back to their 'pending' text because a number is not in the results yet: " +
                  ", ".join(r["id"] for r in lines if r.get("missing")) + ".")
        md.append("")
    if opts["engine"] == "eleven":
        vs = sorted({(r["role"], r.get("voice", "")) for r in lines if r.get("voice")})
        md.append("Voices: synthetic, made with ElevenLabs for the film only (" + "; ".join(f"{a}: {b}" for a, b in vs) + "). In the hotel, Hemy uses no cloud service.")
    else:
        md.append("Voices: synthetic, made on this laptop with Piper (open source), voice en_GB-cori-medium (CC BY 4.0).")
    md.append("")
    name = "NARRATION.md" if opts["mode"] != "narrator" else "NARRATION-narrator.md"   # the narrator film keeps its own
    open(os.path.join(VIDEO, name), "w", encoding="utf-8").write("\n".join(md))
    for p in problems:
        print("narrate: " + p)
    print(f"narrate: {len(lines)} lines, {len(caps)} captions, {tc(total)}" + ("" if text_only else f", track {os.path.join(work, 'narration.wav')}"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
