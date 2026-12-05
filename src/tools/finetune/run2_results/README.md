# Run-2 results on llama.cpp Q4_K_M (fine-tune role, Fri 4 Dec 2026)

Builds `pitch/data/results/finetune.json` from raw rows only. No model call. Run from `src/`:

```
../.venv/bin/python tools/finetune/run2_results/leakage.py data/finetune/eval/mlx-run2/base.jsonl > data/finetune/eval/q4km-run2/analysis/leakage.json
../.venv/bin/python tools/finetune/run2_results/analyze.py data/finetune/eval/q4km-run2/analysis/analysis.json
../.venv/bin/python tools/finetune/run2_results/recheck.py data/finetune/eval/q4km-run2/analysis/recheck.json
../.venv/bin/python tools/finetune/run2_results/build_json.py
```

Inputs: `data/finetune/eval/q4km-run2/{base,tuned,ood-base,ood-tuned}.jsonl` (written by `tools/finetune/eval_q4km_lora.py`),
`data/finetune/eval/mlx-run2/{base,tuned}.jsonl` and `comparison.json` (the MLX job of 19:17), `data/finetune/{train,valid,test}.jsonl`,
`mlx/*.jsonl`, `structured/label_*.jsonl`, and the laptop's earlier base runs in `data/finetune/eval/laptop-q4km-base*.jsonl`.
The texts of `headline`, `caveats` and `not_shown` are in `build_json.py`; the counts in them are read from the analysis.
author_tool: claude.

Added Fri 4 Dec, 21:55, after the independent check of 21:41: `recheck.py` replays the stored replies through `hemy/porter.py`
(fake LLM, no model call), splits the listener by the "I don't know" option, compares the choose rows with what `engine._choose`
sends, and recounts leakage (choose remarks, screen remarks against every task, OOD containment). `build_json.py` also reads
`data/finetune/eval/q4km-run2/alt-latency.summary.json`, written by `tools/finetune/alt_latency.py` against a test server
(alternating LoRA scales; Mac Studio, Fri 21:49) and `proof-lora-scaled-0-recheck.json` (the 12-request check, `eval_q4km_lora.py proof`).
