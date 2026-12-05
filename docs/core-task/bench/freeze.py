"""Write FROZEN.txt from a finished dev run made with the current files: python3 freeze.py runs/<name>

Checks that the run's recorded sha256 of prompts.py, reader.py, baseline.py, run.py and analyse.py equal the files
on disk, then writes FROZEN.txt with those hashes, the time (from the clock at freezing), the settings and the run's
headline numbers. After freezing, none of the five files may change.
"""
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = ("prompts.py", "reader.py", "baseline.py", "run.py", "analyse.py")
run_dir = Path(sys.argv[1]).resolve()
meta = json.loads((run_dir / "meta.json").read_text(encoding="utf-8"))
ana = json.loads((run_dir / "analysis.json").read_text(encoding="utf-8"))
h = {f: hashlib.sha256((HERE / f).read_bytes()).hexdigest() for f in FILES}
for f in FILES:
    assert meta["sha256"].get(f) == h[f], f"{f}: run {run_dir.name} was not made with the current file"
dev = hashlib.sha256((HERE / "dev_set.jsonl").read_bytes()).hexdigest()
ev = ana["evaluation"]["reader"]
evb = ana["evaluation"]["baseline"]
crit = "\n".join(f"  {c['id']:4} {'met' if c['met'] else 'NOT met':8} {c['cell']}  ({c['text']})" for c in ev["criteria"])
now = dt.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
txt = f"""FROZEN open-answer reader bench (Hemy core task)
frozen_at: {now}
sha256 prompts.py:  {h['prompts.py']}
sha256 reader.py:   {h['reader.py']}
sha256 baseline.py: {h['baseline.py']}
sha256 run.py:      {h['run.py']}
sha256 analyse.py:  {h['analyse.py']}
sha256 dev_set.jsonl (development set, written by the harness builder; not blind): {dev}
Prompt version {meta['prompt_version']}; settings {meta['settings']}; seed {meta['seed']}; temperature 0; thinking off;
model {meta['model']} at {meta['base']} (Mac Studio llama-server through the ssh tunnel); catalogue sha256 {meta['catalog_sha256']}.

Run a set once (from the laptop; tunnel on 127.0.0.1:18091 must answer /health):
  python3 {HERE}/run.py <SET.jsonl> --name <name>
It writes runs/<name>/rows.jsonl (one row per case: raw model text, reading, verdict, ms, for reader and baseline),
meta.json (hashes of the five files as run), and then runs analyse.py, which writes runs/<name>/ANALYSIS.md and
analysis.json. Resumable: run the same command again after an interruption. To check the hashes: sha256sum the five files.

Confirmation run on the dev set with exactly these files: {run_dir.name}
Reader verdict on dev: {ev['verdict']} (baseline: {evb['verdict']})
{crit}
  epsilon (I1-I4 credited): {ev['epsilon']['k']}/{ev['epsilon']['n']}, 95% upper bound {ev['epsilon']['upper95']:.3f}
  latency (model path): median {ana['latency_ms']['median']} ms, 95th percentile {ana['latency_ms']['p95']} ms
"""
(HERE / "FROZEN.txt").write_text(txt, encoding="utf-8")
print(txt)
