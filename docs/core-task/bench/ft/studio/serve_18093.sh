#!/bin/bash
# Start the tuned reader server on 127.0.0.1:18093: the same binary and flags as the base server on 18091
# (ps, Sat 5 Dec 01:15), plus the adapter always on (--lora). Usage: ./reader1_serve.sh adapters/reader1-400-lora-f16.gguf
cd ~/hemy-finetune
LORA=$1
nohup /opt/homebrew/bin/llama-server -m /Users/user/models/apertus/apertus-v1.5-8b-text-q4_k_m.gguf \
  --host 127.0.0.1 --port 18093 -c 8192 -ngl 99 -np 1 --jinja --override-kv tokenizer.ggml.eos_token_id=int:68 \
  --alias apertus-v1.5-8b-q4km --lora "$LORA" --log-file /Users/user/hemy-finetune/logs/reader1-18093.log \
  > /Users/user/hemy-finetune/logs/reader1-18093.out 2>&1 &
echo $! > /Users/user/hemy-finetune/logs/reader1-18093.pid
echo "started pid $(cat /Users/user/hemy-finetune/logs/reader1-18093.pid) with $LORA"
