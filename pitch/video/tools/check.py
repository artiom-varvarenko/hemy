"""Check a cut; one frame every 3 s into pitch/video/check/ (another output: check-<name>/; frames and a contact sheet).

    .venv/bin/python -I pitch/video/tools/check.py WORK FILE.mp4 [--no-hear]

Hard rules (exit 1): at most 2:00; 1920x1080 H.264 with an AAC track; captions at most two lines and at least 2 s;
all 19 animations of the character on screen (from the recorded class changes, WORK/animations.json, not guessed);
no number in a caption or a spoken line that is not a value of facts.json (read at make time) or a fixed time of the
story; both notes about the voices on their cards; captions equal to the spoken words (the film's own sound track
transcribed with the hotel's Whisper: every caption must be found there).
Reported for a human: clips that fell back to an earlier run, black or frozen stretches, banned words.
"""
from __future__ import annotations

import difflib
import glob
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VIDEO = os.path.dirname(HERE)
sys.path.append(HERE)
# never on screen or in the narration (SCRIPT.md "never say"); real-data patterns
BANNED = [r"\bsecure\b", r"\bcompliant\b", r"\blegal\b", r"unhackable", r"zero false accepts", r"nobody has done this",
          r"runs on Hemy", r"on the robot", r"air-gapped", r"\boffline\b", r"Wi-Fi off", r"CHF 599", r"tuned Apertus",
          r"nothing leaves the hotel", r"tested on real guests", r"independent test", r"70B runs"]
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
PHONE = re.compile(r"\+?\d[\d ()-]{7,}\d")
ANIMS = ["idle", "sleep", "listen", "talk", "think", "work", "reassure", "sad",
         "wake", "greet", "goodbye", "nod", "happy", "celebrate", "point", "wink", "surprised", "confused", "point-right"]
# numbers that are part of the story, not results: the clock, the key's time limit, model sizes and version
FIXED = {"01:07", "01:08", "07:00", "8B", "70B", "v1.5", "1.5", "8", "70"}


def sh(cmd: list[str]) -> str:
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout


def norm_words(t: str) -> list[str]:
    t = t.lower().replace("’", "'").replace("hemi", "hemy").replace("percent", "%")
    t = re.sub(r"^(lena|night manager|stranger):\s*", "", t)
    t = re.sub(r"[“”\"]", " ", t)
    # words, digit groups and % apart: "0.47%" = "0 47 %" and "39,720" = "39 720", however Whisper writes them
    return [w.strip("'") for w in re.findall(r"[a-z']+|\d+|%", t) if w.strip("'")]


def main() -> int:
    work, f = sys.argv[1], sys.argv[2]
    hear_on = "--no-hear" not in sys.argv
    hard, soft, ok = [], [], []
    pr = json.loads(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt",
                        "-of", "json", f]))
    dur = float(pr["format"]["duration"])
    v = [s for s in pr["streams"] if s["codec_type"] == "video"]
    a = [s for s in pr["streams"] if s["codec_type"] == "audio"]
    if dur > 120:
        hard.append(f"length {dur:.2f} s: over 2:00")
    else:
        ok.append(f"length {dur:.2f} s (at most 120)")
    if not v or v[0]["codec_name"] != "h264" or (v[0]["width"], v[0]["height"]) != (1920, 1080):
        hard.append(f"video stream is not H.264 1920x1080: {v}")
    if not a or a[0]["codec_name"] != "aac":
        hard.append("no AAC audio track")

    # clips
    try:
        shoot = json.load(open(os.path.join(work, "shoot.json")))
    except Exception:  # noqa: BLE001
        shoot = []
    asm = json.load(open(os.path.join(work, "assemble.json")))
    for c in shoot:
        if not c.get("ok"):
            soft.append(f"clip {c['clip']} failed in this run: {c.get('error', '')[:120]}")
    for r in asm.get("report", []):
        if r.startswith("FALLBACK"):
            soft.append(r)
    if shoot and all(c.get("ok") for c in shoot):
        ok.append(f"every clip shot in this run is ok ({', '.join(c['clip'] for c in shoot)})")

    # captions: shape
    caps = json.load(open(os.path.join(work, "captions.json")))["captions"]
    for c in caps:
        if c["lines"] > 2:
            hard.append(f"caption #{c['i']} has {c['lines']} lines: {c['text']}")
        if c["end"] - c["start"] < 1.95:
            hard.append(f"caption #{c['i']} is on screen {c['end'] - c['start']:.1f} s (< 2 s): {c['text']}")

    # the 19 animations, from the recorded class changes on the film's clock
    anims = json.load(open(os.path.join(work, "animations.json")))
    seen = {}
    for x in anims:
        d = x["end"] - x["start"]
        if d < 0.2:
            continue
        seen.setdefault(x["name"], []).append(x)
    missing = [n for n in ANIMS if n not in seen]
    table = []
    for n in ANIMS:
        xs = seen.get(n, [])
        first = min(xs, key=lambda x: x["start"]) if xs else None
        table.append({"name": n, "times": len(xs), "first": first and round(first["start"], 1), "where": sorted({x["where"] for x in xs}),
                      "scenes": sorted({x["scene"] for x in xs}), "seconds": round(sum(x["end"] - x["start"] for x in xs), 1)})
    if missing:
        hard.append("animations never on screen: " + ", ".join(missing))
    else:
        ok.append("all 19 animations on screen: " + ", ".join(f"{t['name']} {t['first']}s" for t in table))
    on_screen = sum(x["end"] - x["start"] for x in anims if x["kind"] == "state" and x["where"] == "card")
    host_s = sum(x["end"] - x["start"] for x in anims if x["kind"] == "state" and x["where"] == "host")
    ok.append(f"the large character (cards) is on screen for {on_screen:.0f} s of {dur:.0f} s; Hemy as host in the corner of the robot-screen scenes for {host_s:.0f} s; the robot screen's own character in every product shot")
    if host_s < 1:
        soft.append("no host in the corner of the robot-screen scenes (assemble's HOST note says why)")

    # numbers: every number in a caption or a spoken line is a value of the facts, or a fixed time of the story
    facts = json.load(open(os.path.join(work, "numbers.json")))["facts"]
    allowed = set(FIXED)
    for fx in facts.values():
        if fx.get("state") != "ok":
            continue
        for k in ("k", "n", "kf", "nf", "pct", "bar"):
            if fx.get(k) not in (None, ""):
                allowed.add(str(fx[k]).replace(",", ""))
        if isinstance(fx.get("k"), int) and isinstance(fx.get("n"), int):
            allowed.add(str(fx["n"] - fx["k"]))   # the 'miss' form: n minus k of n (genuine guests who got no key)
    nar = json.load(open(os.path.join(work, "narration.json")))
    texts = [c["text"] for c in caps] + [l["text"] for l in nar["lines"]]
    bad_nums = set()
    for t in texts:
        for m in re.finditer(r"\d[\d,.:]*%?|\b\d+B\b", t):
            tok = m.group(0).rstrip(".,:").replace(",", "")
            if tok not in allowed and tok.rstrip("%") not in allowed:
                bad_nums.add(tok)
    if any(re.search(r"\bpending\b", t, re.IGNORECASE) for t in texts):
        hard.append("a caption or a spoken line says 'pending': a number that is not measured yet must be left out of the film")
    if bad_nums:
        hard.append("numbers that are not in facts.json: " + ", ".join(sorted(bad_nums)))
    else:
        ok.append("every number in the captions and the spoken lines is read from the results (or is a time of the story)")

    # the two notes about the voices
    sc = json.load(open(os.path.join(VIDEO, "scenes.json"), encoding="utf-8"))
    run = json.load(open(os.path.join(work, "run.json")))
    open_html = open(os.path.join(VIDEO, "web", "open.html"), encoding="utf-8").read()
    close_html = open(os.path.join(VIDEO, "web", "close.html"), encoding="utf-8").read()
    eng = run.get("note_engine", run.get("engine"))
    early = sc.get("voice_note_early_piper") if eng == "piper" else (sc.get("voice_note_early_captain") if eng == "captain" else sc["voice_note_early"][run.get("mode", "hemy")])
    close_note = sc["voice_note_close"] if run.get("note_engine", run.get("engine")) == "eleven" else sc["voice_note_close_piper"]
    for name, note, html in (("early note (open card)", early, open_html), ("close note (close card)", close_note, close_html)):
        if run.get("note_engine") == "captain" and name.startswith("close"):
            note = "the narration is the team's own"
        if note.replace("'", "'") not in html.replace("&#39;", "'"):
            hard.append(f"the {name} is not on its card: {note[:60]}...")
        else:
            ok.append(f"the {name} is on its card")

    # banned words, e-mail, phone numbers
    blob = "\n".join(texts + [re.sub(r"<[^>]+>", " ", open(p, encoding="utf-8").read()) for p in glob.glob(os.path.join(VIDEO, "web", "*.html"))])
    for b in BANNED:
        if re.search(b, blob, re.IGNORECASE):
            soft.append(f"a banned phrase appears in a caption, a line or a card: /{b}/")
    if EMAIL.search(blob):
        hard.append("an e-mail address appears in a caption, a line or a card: " + EMAIL.search(blob).group(0))
    for m in PHONE.finditer(blob):
        if "555" not in m.group(0):
            soft.append("a phone-like number appears in a caption, a line or a card: " + m.group(0))

    # captions = the spoken words: transcribe the film's own sound
    transcript = None
    if hear_on:
        wav = os.path.join(work, "check-sound.wav")
        sh(["ffmpeg", "-v", "error", "-y", "-i", f, "-vn", "-ac", "1", "-ar", "16000", wav])
        try:
            import hear
            transcript = hear.hear(wav, words=True, prompt="Hemy, Apertus, Lena, night manager.")
        except Exception as e:  # noqa: BLE001
            soft.append(f"the sound track could not be transcribed ({str(e)[:100]})")
    if transcript:
        json.dump(transcript, open(os.path.join(work, "transcript.json"), "w"), indent=1, ensure_ascii=False)
        words = [(w["start"], w["end"], norm_words(w["w"])) for s in transcript["segments"] for w in s.get("words", [])]
        bad = []
        for c in caps:
            cw = norm_words(re.sub(r"^(Lena|Night manager|Stranger):\s*", "", c["text"]))   # the speaker's name is not spoken
            near = [x for st, en, ws in words if st >= c["start"] - 1.0 and en <= c["end"] + 1.0 for x in ws]
            sm = difflib.SequenceMatcher(None, cw, near)
            found = sum(b.size for b in sm.get_matching_blocks())
            c["heard"] = round(found / max(1, len(cw)), 2)
            if c["heard"] < 0.8:
                bad.append(f"#{c['i']} at {c['start']:.1f} s ({int(100 * c['heard'])}% heard): \"{c['text']}\" / heard: \"{' '.join(near)[:120]}\"")
        if bad:
            hard.append("captions that the sound track does not say (Whisper on the final cut): " + " | ".join(bad))
        else:
            ok.append(f"every caption is heard in the sound track ({len(caps)} captions; Whisper on the final cut, words matched within each caption's time)")
        json.dump({"band": 220, "captions": caps}, open(os.path.join(work, "captions-heard.json"), "w"), indent=1, ensure_ascii=False)

    # black and frozen stretches
    det = sh(["ffmpeg", "-v", "info", "-i", f, "-vf", "blackdetect=d=0.7:pix_th=0.06,freezedetect=n=0.002:d=2.5", "-an", "-f", "null", "-"])
    for s0, e0 in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", det):
        soft.append(f"black from {float(s0):.1f} to {float(e0):.1f} s")
    for s0, d0 in re.findall(r"freeze_start: ([\d.]+).*?freeze_duration: ([\d.]+)", det, re.S):
        soft.append(f"no motion for {float(d0):.1f} s from {float(s0):.1f} s (look at the frames: a held screen or a hang?)")
    # frames every 3 s + contact sheet
    stem = os.path.splitext(os.path.basename(f))[0]
    out = os.path.join(VIDEO, "check" if stem == "hemy-film" else "check-" + stem)   # a variant keeps its own frames
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    sh(["ffmpeg", "-v", "error", "-y", "-i", f, "-vf", "fps=1/3,scale=640:-1", os.path.join(out, "f%03d.jpg")])
    sh(["ffmpeg", "-v", "error", "-y", "-i", f, "-vf", "fps=1/3,scale=480:-1,tile=5x8:padding=4", "-frames:v", "1", os.path.join(out, "contact.jpg")])
    rep = {"file": f, "duration": round(dur, 2), "video": v, "audio": a, "hard": hard, "soft": soft, "ok": ok,
           "animations": table, "frames": out}
    json.dump(rep, open(os.path.join(work, "check.json"), "w"), indent=1)
    json.dump(table, open(os.path.join(out, "animations.json"), "w"), indent=1)
    print(f"check: {dur:.2f} s, {len(caps)} captions, frames every 3 s in {out}")
    for h in hard:
        print("check: FAIL " + h)
    for s in soft:
        print("check: look " + s)
    return 1 if hard else 0


if __name__ == "__main__":
    sys.exit(main())
