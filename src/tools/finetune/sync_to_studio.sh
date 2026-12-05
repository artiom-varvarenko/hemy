#!/bin/bash
# Copy the fine-tune scripts, the porter's prompt builders and the datasets to the Mac Studio work folder.
# Usage (from anywhere): bash src/tools/finetune/sync_to_studio.sh [host]
set -euo pipefail
HOST="${1:-mac-studio}"
HERE="$(cd "$(dirname "$0")" && pwd)"
SRC="$(cd "$HERE/../.." && pwd)"
ssh "$HOST" 'mkdir -p ~/hemy-finetune/hemy ~/hemy-finetune/data ~/hemy-finetune/eval'
rsync -a "$HERE"/{train_mlx.py,eval_tuned.py,metrics.py,rescore.py,gen_phrase.py,common.py,convert_adapter.py,post_train.sh} "$HOST":hemy-finetune/
rsync -a "$SRC/hemy/prompts.py" "$HOST":hemy-finetune/hemy/prompts.py
rsync -a "$SRC/data/finetune/mlx/"{train,valid,test}.jsonl "$HOST":hemy-finetune/data/
rsync -a "$SRC/data/finetune/test.jsonl" "$HOST":hemy-finetune/data/test_full.jsonl
echo "synced to $HOST:~/hemy-finetune"
