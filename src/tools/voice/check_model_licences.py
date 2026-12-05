#!/usr/bin/env python3
"""Re-check the licences, gating and sizes of the voice models named in docs/voice/research-models.md.

Queries the public Hugging Face model API (https://huggingface.co/api/models/<id>?blobs=true) for every
repository in MODELS, prints one line per model and flags any licence that differs from the one written in
the research note. Optionally checks local files against their published SHA-256 (--local).

Run from hemy/:  .venv/bin/python -I src/tools/voice/check_model_licences.py [--local]
Needs: Python 3.10+ standard library and network access (nothing is downloaded except JSON metadata).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

UA = "hemy-voice-licence-check/1.0"

# (role, repo id, licence as written in the research note, verdict in the note)
MODELS = [
    ("language ID + ASR", "openai/whisper-large-v3-turbo", "mit", "use"),
    ("language ID + ASR", "openai/whisper-large-v3", "apache-2.0", "only if turbo fails"),
    ("ASR Swiss German", "gcoli/whisper-large-v3-turbo-swiss-german-mit", "mit", "use (German family)"),
    ("ASR Swiss German", "gcoli/whisper-large-v3-swiss-german-mit", "mit", "optional, 2.4x slower"),
    ("ASR Swiss German", "corealis/whisper-large-v3-swiss-german-mit-ggml-q8_0", "mit", "optional whisper.cpp file"),
    ("ASR Swiss German", "Flix-AI/flix-swissgerman-full", "apache-2.0", "flag: research-exception data"),
    ("ASR Swiss German", "Flurin17/whisper-large-v3-turbo-swiss-german", "cc-by-nc-4.0", "reject (NC)"),
    ("ASR Swiss German", "jayr23/whisper-large-v3-turbo-swiss-german-ct2", "apache-2.0", "reject (NC base)"),
    ("ASR Swiss German", "gcoli/whisper-large-v3-swiss-german-gguf-q4_0", "other", "reject (NC SwissDial)"),
    ("language ID", "speechbrain/lang-id-voxlingua107-ecapa", "apache-2.0", "use as second opinion"),
    ("language ID", "handy-computer/lang-id-voxlingua107-ecapa-gguf", "apache-2.0", "GGUF for transcribe.cpp"),
    ("language ID", "FireRedTeam/FireRedLID", "apache-2.0", "evaluate only"),
    ("language ID", "facebook/mms-lid-126", "cc-by-nc-4.0", "reject (NC)"),
    ("ASR + language ID", "Qwen/Qwen3-ASR-0.6B", "apache-2.0", "alternative"),
    ("ASR (EU languages)", "nvidia/parakeet-tdt-0.6b-v3", "cc-by-4.0", "fallback"),
    ("ASR (1600+ languages)", "hf-audio/omniasr-llm-300m-v2", "apache-2.0", "not needed"),
    ("ASR", "CohereLabs/cohere-transcribe-03-2026", "apache-2.0", "no language ID"),
    ("text language ID", "cis-lmu/glotlid", "other", "use (Apache-2.0 plus notices)"),
    ("text language ID", "facebook/fasttext-language-identification", "cc-by-nc-4.0", "reject (NC)"),
    ("text language ID", "laurievb/OpenLID-v2", "gpl-3.0", "reject (GPL)"),
    ("TTS", "rhasspy/piper-voices", "mit", "use (check each MODEL_CARD)"),
    ("TTS", "kyutai/pocket-tts-without-voice-cloning", "cc-by-4.0", "candidate: one voice, 6 languages"),
    ("TTS", "Supertone/supertonic-3", "openrail", "flag: OpenRAIL-M"),
    ("TTS", "hexgrad/Kokoro-82M", "apache-2.0", "reject (no German)"),
    ("TTS", "ResembleAI/chatterbox", "mit", "too heavy"),
    ("TTS", "Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice", "apache-2.0", "too slow on CPU"),
    ("TTS Swiss German", "i4ds/voxcpm2_full_ref100_5ds_1epoch", "other", "not usable (gated, licence other)"),
    ("reply (core)", "swiss-ai/Apertus-v1.5-8B", "apache-2.0", "core model"),
    ("reply (core)", "Colby/apertus-v1.5-8b-text-Q4_K_M-GGUF", "apache-2.0", "local text-only GGUF"),
]

# Local files with the SHA-256 published on Hugging Face (LFS), checked with --local.
LOCAL = [
    (Path.home() / ".local/share/voxtype/models/ggml-large-v3-turbo.bin",
     "1fc70f774d38eb169993ac391eea357ef47c88757ef72ee5943879b7e8e2bc69", "ggerganov/whisper.cpp ggml-large-v3-turbo.bin"),
    (Path.home() / "models/hemy-voice/glotlid/model_v4.ftz",
     "42039e8e9d18a1f75ce334c8aa0b47e8de4b74b887538f0bc7780ab9ae52eab3", "cis-lmu/glotlid model_v4.ftz"),
    (Path.home() / "models/hemy-voice/glotlid/model_v4_small.ftz",
     "27fa708eac9680a14e51ead8feb48e7d1b29db9af3d4f9038f50aa0781cd1d85", "cis-lmu/glotlid model_v4_small.ftz"),
]


def hf_meta(repo: str) -> dict | None:
    url = f"https://huggingface.co/api/models/{repo}?blobs=true"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return {"_error": f"HTTP {e.code}"}
    except Exception as e:  # noqa: BLE001 - report and continue
        return {"_error": str(e)}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true", help="also hash the local model files in LOCAL")
    args = ap.parse_args()
    mismatches = 0
    print(f"{'repo':58s} {'licence now':28s} {'note says':14s} {'gated':6s} {'size GB':>7s}  revision")
    for role, repo, expected, verdict in MODELS:
        d = hf_meta(repo)
        if not d or "_error" in d:
            print(f"{repo:58s} {('ERROR ' + (d or {}).get('_error', '?')):28s} {expected:14s}")
            continue
        card = d.get("cardData") or {}
        lic = str(card.get("license"))
        name = card.get("license_name")
        shown = lic + (f" ({name})" if name else "")
        size = sum((s.get("size") or 0) for s in d.get("siblings", [])) / 1e9
        flag = "" if lic == expected else "   <-- differs from the note"
        mismatches += bool(flag)
        print(f"{repo:58s} {shown[:28]:28s} {expected:14s} {str(d.get('gated')):6s} {size:7.2f}  {d.get('sha', '')[:12]}{flag}")
    if args.local:
        print()
        for path, want, label in LOCAL:
            if not path.exists():
                print(f"missing  {path}  ({label})")
                continue
            got = sha256(path)
            print(f"{'OK      ' if got == want else 'MISMATCH'} {path}  ({label})")
            mismatches += got != want
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
