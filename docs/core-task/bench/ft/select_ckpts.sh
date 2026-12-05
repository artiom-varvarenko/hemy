#!/bin/bash
# For each checkpoint given: convert it (if needed), start the tuned server on the Studio's 18093 with that adapter
# always on, run ft/val.jsonl through the frozen reader against it (val_run.py, tag tuned-<N>), stop that server.
# Usage: ./select_ckpts.sh 200 300 400        (the laptop reaches 18093 through the lead's hemy-studio-tunnel)
cd /home/user/projects/hack-apertus-basel/hemy/docs/core-task/bench/ft
for N in "$@"; do
  echo "$(date +%T) checkpoint $N"
  ssh mac-studio "cd ~/hemy-finetune && { test -f adapters/reader1-$N-lora-f16.gguf || ./reader1_convert.sh $N >/dev/null 2>&1; } && ./reader1_serve.sh adapters/reader1-$N-lora-f16.gguf"
  for i in $(seq 1 60); do curl -s -m 3 127.0.0.1:18093/health | grep -q '"ok"' && break; sleep 2; done
  curl -s -m 3 127.0.0.1:18093/lora-adapters; echo
  python3 -B val_run.py --base http://127.0.0.1:18093/v1 --tag tuned-$N > val_runs/tuned-$N.log 2>&1
  tail -18 val_runs/tuned-$N.log
  ssh mac-studio 'kill $(cat ~/hemy-finetune/logs/reader1-18093.pid)'
  for i in $(seq 1 20); do ssh mac-studio 'kill -0 $(cat ~/hemy-finetune/logs/reader1-18093.pid) 2>/dev/null' || break; sleep 1; done
done
echo "$(date +%T) SELECT DONE"
