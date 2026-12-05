# docs/core-task: can Apertus do a core task? (Sat 5 Dec 2026)

- `OPEN-ANSWERS.md`: the final answer (8B: NO-GO; 70B on the gateway: GO WITH PRICING), formulas, shadow plan, pitch lines; below it, the 00:01 design spec kept as the record.
- `ALTERNATIVES.md`: the challenger's other core-task ideas and ranking. `REDTEAM.md`: impostor attacks, a live run of 170 texts, findings.
- `bench/`: the frozen reader (`prompts.py`, `reader.py`), code-only baseline (`baseline.py`), harness (`run.py`, `analyse.py`), hashes in `FROZEN.txt`.
- `bench/blind_set.jsonl` (880 rows, notes in `SET-README.md`), `dev_set.jsonl` and `DEV-LOG.md` (tuning), `attack_set.jsonl` (red team), `RESULTS.md` (the product reader's verdict).
- `bench/runs/blind/` is the product reader's one blind run; `bench/runs/redteam/` the attacks; `bench/ft/` the fine-tune data and the gateway runs (`ft/runs/gw-8b-blind`, `gw-70b-blind`).
- Repeat the blind test, step 1: `cd bench && sha256sum prompts.py reader.py baseline.py run.py analyse.py` and compare with `FROZEN.txt`.
- Step 2: `curl -s -m 3 http://127.0.0.1:18091/health` must say ok (Mac Studio; if not, `ssh -f -N -o ExitOnForwardFailure=yes -L 18091:127.0.0.1:18091 mac-studio`).
- Step 3: `python3 run.py blind_set.jsonl --name <new-name>` (another server: `READER_BASE_URL=http://.../v1`); the table is in `runs/<new-name>/ANALYSIS.md`. Never overwrite `runs/blind`; a changed prompt or reader needs a new, unseen set.
