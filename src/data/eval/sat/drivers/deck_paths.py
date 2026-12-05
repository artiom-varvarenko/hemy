"""Which result paths of the deck (08-results.js) and the video (facts.json) resolve in the deck's copy of results.json."""
import json, re
from pathlib import Path

H = Path("/home/user/projects/hack-apertus-basel/hemy")
R = json.loads((H / "src/web/stage/data/results.json").read_text())


def get(d, p):
    for part in p.split("."):
        if isinstance(d, dict) and part in d:
            d = d[part]
        else:
            return None
    return d


SEC = r"(?:simulation|redteam|alone_vs_code|language_latency|desk|open_answers|core_task|voice|checks|finetune|compare|people|shadow|saturday|alternatives)"
for name, f in (("video facts.json", H / "pitch/video/facts.json"), ("deck 08-results.js", H / "src/web/stage/slides/08-results.js")):
    s = f.read_text()
    paths = sorted(set(re.findall(r"['\"](" + SEC + r"\.[A-Za-z0-9_.:\-]+)['\"]", s)))
    ok = [p for p in paths if get(R, p) is not None]
    miss = [p for p in paths if get(R, p) is None]
    print(f"{name}: {len(ok)} of {len(paths)} paths resolve")
    for p in miss:
        print("   missing:", p)
