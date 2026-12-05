#!/usr/bin/env python3
"""MLX LoRA adapter -> PEFT adapter (-> GGUF LoRA with llama.cpp's convert_lora_to_gguf.py).

mlx-lm LoRALinear: y = W x + scale * (x @ lora_a) @ lora_b, lora_a: (in, r), lora_b: (r, out)
PEFT LoRA:         y = W x + (alpha / r) * B A x,             A: (r, in),     B: (out, r)
so A = lora_a.T, B = lora_b.T, alpha = scale * r. Module names are the Hugging Face ones (the MLX model keeps them).

Usage (Mac Studio, ~/hemy-finetune):
  .venv/bin/python convert_adapter.py --adapter adapters/run1 --out adapters/run1-peft
  # base config for llama.cpp: the MLX model's config.json without its quantization block
  .venv/bin/python convert_adapter.py --make-base-config models/apertus-v1.5-8b-mlx-4bit-dwq --out models/hf-config
  PYTHONPATH=tools/llama.cpp-b12977/gguf-py .venv/bin/python tools/llama.cpp-b12977/convert_lora_to_gguf.py \
      --base models/hf-config --outtype f16 --outfile adapters/run1-lora-f16.gguf adapters/run1-peft
Then on the laptop: llama-server ... -m apertus-v1.5-8b-text-q4_k_m.gguf --lora run1-lora-f16.gguf
"""
from __future__ import annotations

import argparse
import json
import os
import shutil

import numpy as np


def convert(adapter_dir: str, out_dir: str, base_id: str):
    import mlx.core as mx
    from safetensors.numpy import save_file

    cfg = json.load(open(os.path.join(adapter_dir, "adapter_config.json")))
    lp = cfg["lora_parameters"]
    r, scale = int(lp["rank"]), float(lp["scale"])
    w = mx.load(os.path.join(adapter_dir, "adapters.safetensors"))
    out, modules, layers = {}, set(), set()
    for k, v in w.items():
        if not (k.endswith(".lora_a") or k.endswith(".lora_b")):
            raise SystemExit(f"unexpected tensor {k}")
        base = k.rsplit(".", 1)[0]  # model.layers.N.self_attn.q_proj
        arr = np.array(v.astype(mx.float32)).T.copy()  # (in,r)->(r,in) for A, (r,out)->(out,r) for B
        name = "base_model.model." + base + (".lora_A.weight" if k.endswith(".lora_a") else ".lora_B.weight")
        out[name] = arr.astype(np.float16)
        modules.add(base.split(".")[-1])
        layers.add(int(base.split(".")[2]))
    os.makedirs(out_dir, exist_ok=True)
    save_file(out, os.path.join(out_dir, "adapter_model.safetensors"))
    peft = {"peft_type": "LORA", "task_type": "CAUSAL_LM", "base_model_name_or_path": base_id, "r": r, "lora_alpha": scale * r,
            "lora_dropout": 0.0, "bias": "none", "fan_in_fan_out": False, "target_modules": sorted(modules),
            "layers_to_transform": sorted(layers), "inference_mode": True, "init_lora_weights": True}
    json.dump(peft, open(os.path.join(out_dir, "adapter_config.json"), "w"), indent=2)
    print(f"wrote {len(out)} tensors, r={r}, alpha={scale * r}, modules={sorted(modules)}, layers {min(layers)}..{max(layers)} -> {out_dir}")


def make_base_config(mlx_model_dir: str, out_dir: str):
    os.makedirs(out_dir, exist_ok=True)
    c = json.load(open(os.path.join(mlx_model_dir, "config.json")))
    for k in ("quantization", "quantization_config"):
        c.pop(k, None)
    json.dump(c, open(os.path.join(out_dir, "config.json"), "w"), indent=2)
    for f in ("tokenizer.json", "tokenizer_config.json", "special_tokens_map.json", "generation_config.json", "chat_template.jinja"):
        p = os.path.join(mlx_model_dir, f)
        if os.path.exists(p):
            shutil.copy(p, os.path.join(out_dir, f))
    print("base config ->", out_dir)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--adapter", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--base-id", default="swiss-ai/Apertus-v1.5-8B")
    ap.add_argument("--make-base-config", default="", help="MLX model dir: write a plain HF config folder to --out")
    a = ap.parse_args()
    if a.make_base_config:
        make_base_config(a.make_base_config, a.out)
    else:
        convert(a.adapter, a.out, a.base_id)
