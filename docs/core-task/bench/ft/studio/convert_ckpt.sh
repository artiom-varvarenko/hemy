#!/bin/bash
# Convert one saved reader1 checkpoint (MLX LoRA) to a GGUF LoRA for llama.cpp. Usage: ./reader1_convert.sh 400
# (or "final" for adapters.safetensors). Output: adapters/reader1-<N>-lora-f16.gguf
set -e
cd ~/hemy-finetune
N=$1
if [ "$N" = final ]; then SRC=adapters/reader1/adapters.safetensors; else SRC=adapters/reader1/$(printf "%07d" $N)_adapters.safetensors; fi
D=adapters/reader1-ckpt-$N
mkdir -p $D
cp adapters/reader1/adapter_config.json $D/
cp $SRC $D/adapters.safetensors
.venv/bin/python convert_adapter.py --adapter $D --out $D-peft
PYTHONPATH=tools/llama.cpp-b12977/gguf-py .venv/bin/python tools/llama.cpp-b12977/convert_lora_to_gguf.py \
  --base models/hf-config --outtype f16 --outfile adapters/reader1-$N-lora-f16.gguf $D-peft
shasum -a 256 $SRC adapters/reader1-$N-lora-f16.gguf
