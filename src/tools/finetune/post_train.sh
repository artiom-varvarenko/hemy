#!/bin/bash
# After a training run on the Mac Studio: wait for it to end, convert the adapter for llama.cpp, then evaluate
# base vs tuned on the held-out test set. Runs only if the training log ends with "TRAINING DONE".
#
# Usage (on the Mac, in ~/hemy-finetune):
#   nohup bash post_train.sh run2 <training pid> > logs/post_run2.log 2>&1 &
# Results:
#   adapters/<run>-peft/                 PEFT copy of the adapter (convert_adapter.py)
#   adapters/<run>-lora-f16.gguf         GGUF LoRA for llama-server --lora (llama.cpp b12977 converter)
#   eval/<run>/{base,tuned}.jsonl, *.summary.json, comparison.json   (eval_tuned.py, 150 rows per task)
# The last line of the log is "POST-TRAIN DONE" when everything ran.
set -uo pipefail
RUN="${1:?run name, e.g. run2}"
PID="${2:-}"
cd ~/hemy-finetune || exit 1
stamp() { date '+%F %T'; }

echo "$(stamp) waiting for $RUN (pid ${PID:-none})"
if [ -n "$PID" ]; then
  while kill -0 "$PID" 2>/dev/null; do sleep 30; done
fi
if ! grep -q "TRAINING DONE" "logs/$RUN.log"; then
  echo "$(stamp) no 'TRAINING DONE' in logs/$RUN.log: nothing evaluated"
  exit 1
fi
grep -v Warning "logs/$RUN.log" | sed 's/\x1b\[[0-9;]*m//g' | tail -4
vm_stat | grep Swapouts

echo "$(stamp) convert MLX -> PEFT -> GGUF"
.venv/bin/python convert_adapter.py --adapter "adapters/$RUN" --out "adapters/$RUN-peft" 2>&1 | grep -v Warning
PYTHONPATH=tools/llama.cpp-b12977/gguf-py .venv/bin/python tools/llama.cpp-b12977/convert_lora_to_gguf.py \
  --base models/hf-config --outtype f16 --outfile "adapters/$RUN-lora-f16.gguf" "adapters/$RUN-peft" 2>&1 | tail -2
shasum -a 256 "adapters/$RUN-lora-f16.gguf"

echo "$(stamp) evaluate base vs tuned (MLX 4-bit, greedy)"
.venv/bin/python eval_tuned.py --model models/apertus-v1.5-8b-mlx-4bit-dwq --adapter "adapters/$RUN" \
  --test data/test_full.jsonl --rendered data/test.jsonl --out "eval/$RUN" --limit-per-task 150 2>&1 | grep -v Warning
vm_stat | grep Swapouts
echo "$(stamp) POST-TRAIN DONE"
