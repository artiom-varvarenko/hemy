#!/usr/bin/env python3
"""Copy the spoken cues of pitch/SCRIPT.md into the stage deck, one cue per build step, for the presenter view (N).

    SCRIPT.md section 1 (Timing table)        -> keys per slide (last column)
    SCRIPT.md section 2 (The 5:00 script)     -> steps: the first paragraph after "**Slide N ...**" is the slide's entry;
                                                 every paragraph that starts with "[Next" is one more press
    SCRIPT.md section 3 (The 7:00 version)    -> add7: the bullet lines per slide
 -> src/web/stage/assets/script-cues.json

Paragraphs that start with "Source", "Sources" or "Never" are notes, not steps; they are kept as "notes".
Usage: pitch/tools/sync_script.py [SCRIPT.md] [out.json]
"""
import datetime
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HEMY = os.path.dirname(os.path.dirname(HERE))


def sections(text):
    out, cur, buf = {}, None, []
    for ln in text.splitlines():
        m = re.match(r"^## (\d+)\.", ln)
        if m:
            if cur:
                out[cur] = "\n".join(buf)
            cur, buf = m.group(1), []
        elif cur:
            buf.append(ln)
    if cur:
        out[cur] = "\n".join(buf)
    return out


def by_slide(sec):
    """Split a section at "**Slide N ...**" headers: {N: (header, body)}."""
    out, cur, head, buf = {}, None, "", []
    for ln in sec.splitlines():
        m = re.match(r"^\*\*Slide (\d+)\b(.*?)\*\*(.*)$", ln.strip())
        if m:
            if cur:
                out[cur] = (head, "\n".join(buf))
            cur, head, buf = m.group(1), (m.group(2) + m.group(3)).strip(" ·:"), []
        elif cur:
            if ln.startswith("## "):
                break
            buf.append(ln)
    if cur:
        out[cur] = (head, "\n".join(buf))
    return out


def clean(s):
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    s = re.sub(r"(?<!\w)\*(.+?)\*(?!\w)", r"\1", s)
    s = s.replace("`", "")
    return s.strip()


def step_of(par):
    lines = [l for l in par.splitlines() if l.strip()]
    act, say = [], []
    for l in lines:
        t = l.strip()
        if t.startswith("- "):
            say.append(clean(t[2:]))
            continue
        m = re.match(r"^\[(.+?)\]\s*(.*)$", t)
        if m and not say:
            a = m.group(1)
            a = re.sub(r"^Next\s*(\((.*?)\))?\s*:?\s*", lambda mm: ("(" + mm.group(2) + ") " if mm.group(2) else ""), a)
            if a:
                act.append(clean(a))
            if m.group(2):
                say.append(clean(m.group(2)))
            continue
        say.append(clean(t))
    return {"act": " · ".join(act), "say": say}


def main(argv):
    src = argv[0] if argv else os.path.join(HEMY, "pitch", "SCRIPT.md")
    out = argv[1] if len(argv) > 1 else os.path.join(HEMY, "src", "web", "stage", "assets", "script-cues.json")
    text = open(src, encoding="utf-8").read()
    secs = sections(text)
    slides = {}
    for n, (head, body) in by_slide(secs.get("2", "")).items():
        pars = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
        steps, notes = [], []
        for p in pars:
            if re.match(r"^(Sources?|Never)\b", p):
                notes.append(clean(p))
                continue
            if p.startswith("[Next") or not steps:
                steps.append(step_of(p))
            else:
                st = step_of(p)
                steps[-1]["say"].extend(([st["act"]] if st["act"] else []) + st["say"])
        slides[n] = {"head": clean(head), "steps": steps, "notes": notes}
    for n, (head, body) in by_slide(secs.get("3", "")).items():
        adds = [clean(l.strip()[2:]) for l in body.splitlines() if l.strip().startswith("- ")]
        slides.setdefault(n, {"steps": []})["add7"] = ([clean(head)] if head else []) + adds
    for row in secs.get("1", "").splitlines():
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        if len(cells) >= 7 and cells[0].isdigit():
            slides.setdefault(cells[0], {"steps": []})["keys"] = clean(cells[6])
    data = {
        "generated_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "made_by": "pitch/tools/sync_script.py from pitch/SCRIPT.md",
        "slides": slides,
    }
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, out)
    print("script cues:", ", ".join("%s:%d" % (k, len(v.get("steps", []))) for k, v in sorted(slides.items(), key=lambda kv: int(kv[0]))),
          "->", os.path.relpath(out, HEMY))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
