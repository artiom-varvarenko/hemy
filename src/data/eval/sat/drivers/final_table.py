"""Plain-text table of compare.json (columns A-D and Friday) for the final answer; every cell k/n, rate, 95% interval."""
import json
from pathlib import Path

d = json.loads(Path("/home/user/projects/hack-apertus-basel/hemy/pitch/data/results/compare.json").read_text())
C = d["metrics"]["columns"]
cols = [c for c in ("A", "B", "C", "D", "friday") if c in C]


def cell(r):
    if not isinstance(r, dict) or not r.get("n"):
        return "n/a"
    k, n = r["k"], r["n"]
    if k == 0:
        return f"0/{n} (95% upper {100 * r['hi']:.3f}%)"
    dg = 3 if r["hi"] < 0.001 else 2
    return f"{k}/{n} {100 * k / n:.{dg}f}% [{100 * r['lo']:.{dg}f}-{100 * r['hi']:.{dg}f}]"


rows = [("genuine", "any_key"), ("genuine", "full"), ("genuine", "human"), ("genuine", "questions_mean"),
        ("naive_stranger", "any_key"), ("naive_stranger", "full"), ("smart_stranger", "any_key"), ("smart_stranger", "full"),
        ("oracle_stranger", "any_key"), ("oracle_stranger", "full"), ("demo_smart_stranger", "any_key"),
        ("odd_one_out", "any_key"), ("odd_one_out", "full"), ("rank_learner", "any_key"), ("rank_learner", "full"),
        ("email_holder_dk", "any_key"), ("email_holder_dk", "full"), ("email_holder_dk", "questions_mean"),
        ("companion", "any_key"), ("companion", "full"), ("companion_evening", "any_key"),
        ("naive_stranger", "questions_mean"), ("smart_stranger", "questions_mean")]
out = ["setting | " + " | ".join(f"{c}" + (f" (extra {C[c]['settings'].get('HEMY_EXTRA_QUESTIONS')}, stay fact {C[c]['settings'].get('HEMY_KEY_NEEDS_STAY_FACT')})" if c != "friday" else " (Friday evening build)") for c in cols)]
for who, f in rows:
    vals = []
    for c in cols:
        v = (C[c]["personas"].get(who) or {}).get(f)
        vals.append(f"{v:.2f}" if isinstance(v, (int, float)) else cell(v))
    out.append(f"{who} {f} | " + " | ".join(vals))
out.append("best guesser any key | " + " | ".join(f"{C[c]['best_guesser_any_key']['who']} {cell(C[c]['best_guesser_any_key'])}" for c in cols))
out.append("best guesser full key | " + " | ".join(f"{C[c]['best_guesser_full']['who']} {cell(C[c]['best_guesser_full'])}" for c in cols))
print("\n".join(out))
