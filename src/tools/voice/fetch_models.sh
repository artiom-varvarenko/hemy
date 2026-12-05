#!/usr/bin/env bash
# Hemy voice: download the open-weights speech models into ~/models/hemy-voice (never into the repo).
#
# Reproducible: every file is pinned to an immutable revision (Hugging Face commit / GitHub commit)
# and checked against its SHA-256 before it is moved into place. Re-running only verifies.
#
#   src/tools/voice/fetch_models.sh               # Whisper large-v3-turbo (CTranslate2) + Silero VAD v6.3  (~1.6 GB)
#   src/tools/voice/fetch_models.sh --with-ggml   # + whisper.cpp ggml weights, FP16 (1.6 GB; the file benchmarked on the iGPU)
#   src/tools/voice/fetch_models.sh --with-ggml-q5  # + the q5_0 quantisation (574 MB; not benchmarked)
#   src/tools/voice/fetch_models.sh --with-glotlid  # + GlotLID v4 text language ID (101 MB + 35 MB small; research role)
#   src/tools/voice/fetch_models.sh --with-piper    # + the four Piper voices (4 x 63 MB) and the Piper venv (TTS)
# A file that already exists elsewhere on disk with the same SHA-256 can be passed as a seed, e.g.
#   HEMY_VOICE_SEED=~/.local/share/voxtype/models/ggml-large-v3-turbo.bin src/tools/voice/fetch_models.sh --with-ggml
#
# Environment: HEMY_VOICE_MODELS (target folder, default ~/models/hemy-voice), HF_ENDPOINT (mirror).
# Licences (checked 4 Dec 2026 on the Hugging Face API / GitHub API): all MIT.
#   openai/whisper-large-v3-turbo (weights)            MIT
#   dropbox-dash/faster-whisper-large-v3-turbo (CT2)   MIT  (formerly mobiuslabsgmbh/...; faster-whisper's own "large-v3-turbo")
#   snakers4/silero-vad v6.3                           MIT
#   ggerganov/whisper.cpp (ggml conversions)           MIT
#   cis-lmu/glotlid (optional)                         "Apache License 2.0 plus notices" (LICENSE file; HF card: other)
#   rhasspy/piper-voices (optional, TTS)               de_DE-kerstin CC0, fr_FR-siwis CC BY 4.0, it_IT-paola CC0,
#                                                      en_GB-cori CC BY 4.0; all fine-tuned from hifi_tts_92 (Hi-Fi TTS,
#                                                      CC BY 4.0). Engine piper-tts[http] 1.9.0: GPL-3.0-or-later, in
#                                                      its own venv and process, never imported by Hemy code.
set -euo pipefail

DEST="${HEMY_VOICE_MODELS:-$HOME/models/hemy-voice}"
HF="${HF_ENDPOINT:-https://huggingface.co}"
GH_RAW="https://raw.githubusercontent.com"

WITH_GGML=0; WITH_GGML_Q5=0; WITH_GLOTLID=0; WITH_PIPER=0
for a in "$@"; do
  case "$a" in
    --with-ggml) WITH_GGML=1 ;;
    --with-ggml-q5) WITH_GGML_Q5=1 ;;
    --with-glotlid) WITH_GLOTLID=1 ;;
    --with-piper) WITH_PIPER=1 ;;
    -h|--help) sed -n '2,20p' "$0"; exit 0 ;;
    *) echo "unknown option: $a" >&2; exit 2 ;;
  esac
done

fetch() { # fetch URL OUTFILE SHA256
  local url=$1 out=$2 sum=$3
  if [[ -f $out ]] && echo "$sum  $out" | sha256sum -c --status; then
    echo "ok   $out"; return 0
  fi
  mkdir -p "$(dirname "$out")"
  # Reuse an identical blob from the local Hugging Face cache (LFS blobs are stored under their SHA-256).
  local hit
  for hit in ${HEMY_VOICE_SEED:-} "${HF_HUB_CACHE:-$HOME/.cache/huggingface/hub}"/*/blobs/"$sum"; do
    if [[ -f $hit ]] && echo "$sum  $hit" | sha256sum -c --status; then
      cp --reflink=auto "$hit" "$out.part" && mv "$out.part" "$out"
      echo "ok   $out (copied from local file $hit)"; return 0
    fi
  done
  echo "get  $url"
  curl -fL --progress-bar --retry 5 --retry-delay 3 -C - -A "hemy-voice-fetch/1.0" -o "$out.part" "$url"
  if ! echo "$sum  $out.part" | sha256sum -c --status; then
    echo "CHECKSUM MISMATCH for $url (got $(sha256sum "$out.part" | cut -d' ' -f1), want $sum)" >&2
    rm -f "$out.part"; exit 1
  fi
  mv "$out.part" "$out"
  echo "ok   $out"
}

# 1. Whisper large-v3-turbo, CTranslate2 conversion (FP16 on disk; we load it as int8 on the CPU).
#    Same model.bin as deepdml/faster-whisper-large-v3-turbo-ct2 (identical SHA-256).
REPO=dropbox-dash/faster-whisper-large-v3-turbo
REV=0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf
W="$DEST/faster-whisper-large-v3-turbo"
fetch "$HF/$REPO/resolve/$REV/model.bin"                "$W/model.bin"                e76620f83d5f5b69efd3d87e3dc180c1bd21df9fbebacfd4335e5e1efcc018da
fetch "$HF/$REPO/resolve/$REV/config.json"              "$W/config.json"              b0253ea6c0d3bea6b1e19e91a02acfd3b53f4467362efcb5a3e6b16c9b3a9b7e
fetch "$HF/$REPO/resolve/$REV/preprocessor_config.json" "$W/preprocessor_config.json" 7ccc62c6f2765af1f3b46c00c9b5894426835a05021c8b9c01eecb6dfb542711
fetch "$HF/$REPO/resolve/$REV/tokenizer.json"           "$W/tokenizer.json"           297b13372ac43916285644fb9687add3cc62ee2a1adb60da3dc25cc94c1871fd
fetch "$HF/$REPO/resolve/$REV/vocabulary.json"          "$W/vocabulary.json"          c69260f2ab26d659b7c398f9a2b2b48ed0df16c3b47d7326782fd9cba71690c1
fetch "$HF/$REPO/resolve/$REV/README.md"                "$W/README.md"                b3068692728faed23580cce5cd569fc47ff76c690c032b2641ffd5554ea64d8f
# The MIT licence text of the Whisper weights (openai/whisper, tag v20240930), kept next to the model (VOICE.md 3.4).
fetch "$GH_RAW/openai/whisper/v20240930/LICENSE"       "$W/LICENSE.openai-whisper"   b5d65a59060e68c4ff940e1eddfa6f94b2d68fdf58ed7f4dd57721c997e35e9d

# 2. Silero VAD v6.3 (released 23 Nov 2026), ONNX. silero_vad.onnx = 8/16 kHz model the package loads;
#    silero_vad_16k_op15.onnx = 16 kHz only, no If nodes (simplest graph, e.g. for onnxruntime-web).
SREV=63d4a2a7bfce8cd9bb39ed8fa0afcb5236d73e01   # tag v6.3
V="$DEST/silero-vad-v6.3"
fetch "$GH_RAW/snakers4/silero-vad/$SREV/src/silero_vad/data/silero_vad.onnx"           "$V/silero_vad.onnx"           f6f4407b41e05e277e7f5cfd9b9ae957b1dfe763c6076a934734c0b448e09b31
fetch "$GH_RAW/snakers4/silero-vad/$SREV/src/silero_vad/data/silero_vad_16k_op15.onnx"  "$V/silero_vad_16k_op15.onnx"  59892301a48e373121ff29ef512598b4e5ff7ebba1a461e05d490fb3c21b354b
fetch "$GH_RAW/snakers4/silero-vad/$SREV/LICENSE"                                        "$V/LICENSE"                   2e63e9a38b6e8fc0c7bc37ce174caca1862870856c6daf5697cfb785e925520b

# 3. Optional: whisper.cpp ggml weights (only for the whisper.cpp / Vulkan iGPU comparison in docs/voice/bench.md).
GREPO=ggerganov/whisper.cpp
GREV=5359861c739e955e79d9a303bcbc70fb988958b1
G="$DEST/whisper.cpp"
if [[ $WITH_GGML == 1 ]]; then
  fetch "$HF/$GREPO/resolve/$GREV/ggml-large-v3-turbo.bin"      "$G/ggml-large-v3-turbo.bin"      1fc70f774d38eb169993ac391eea357ef47c88757ef72ee5943879b7e8e2bc69
fi
if [[ $WITH_GGML_Q5 == 1 ]]; then
  fetch "$HF/$GREPO/resolve/$GREV/ggml-large-v3-turbo-q5_0.bin" "$G/ggml-large-v3-turbo-q5_0.bin" 394221709cd5ad1f40c46e6031ca61bce88931e6e088c188294c6d5a55ffa7e2
fi

# 4. Optional: GlotLID v4 (fastText text language ID with gsw_Latn and roh_Latn), for typed input and transcripts.
#    Runs with the fasttext-turbo package (MIT). Fetched and smoke-tested by the research role (glotlid_smoke.py).
LREPO=cis-lmu/glotlid
LREV=e9592e0a9bc3b6f2a946de94faaa188d1dd6f522
L="$DEST/glotlid"
if [[ $WITH_GLOTLID == 1 ]]; then
  fetch "$HF/$LREPO/resolve/$LREV/model_v4.ftz"       "$L/model_v4.ftz"       42039e8e9d18a1f75ce334c8aa0b47e8de4b74b887538f0bc7780ab9ae52eab3
  fetch "$HF/$LREPO/resolve/$LREV/model_v4_small.ftz" "$L/model_v4_small.ftz" 27fa708eac9680a14e51ead8feb48e7d1b29db9af3d4f9038f50aa0781cd1d85
  fetch "$HF/$LREPO/resolve/$LREV/LICENSE"            "$L/LICENSE"            0f817bb60691dd6b649d9602a9fe2134a99c43cc20815a3b73c66d8f76f99ccd
fi

# 5. Optional: text-to-speech. Four Piper voices of one family (VOICE.md 3.1), pinned to one piper-voices commit.
#    .onnx SHA-256 = the LFS oid of the Hugging Face tree API at that commit; the small .onnx.json and MODEL_CARD
#    files were checked against their git blob ids there (21:14, 4 Dec 2026) and pinned by SHA-256 here. The MODEL_CARD
#    is kept next to each voice (licence and training line). Piper itself goes into its own venv.
PREPO=rhasspy/piper-voices
PREV=0e65c26a78e9a841beb05f417d0240aca74d38cb
P="$DEST/piper"
if [[ $WITH_PIPER == 1 ]]; then
  pv() { # pv DIR NAME ONNX_SHA JSON_SHA CARD_SHA
    fetch "$HF/$PREPO/resolve/$PREV/$1/$2.onnx"      "$P/$2.onnx"       "$3"
    fetch "$HF/$PREPO/resolve/$PREV/$1/$2.onnx.json" "$P/$2.onnx.json"  "$4"
    fetch "$HF/$PREPO/resolve/$PREV/$1/MODEL_CARD"   "$P/$2.MODEL_CARD" "$5"
  }
  pv de/de_DE/kerstin/medium de_DE-kerstin-medium \
     c56d70475fb99248a20e60dafbcd107475e60d7e01deec18ba65201d288d015d \
     cf620f4fa16400f7e49d16b08fda3979d50f12d245870c0657e3b2e7ebf05081 \
     839e83403012b52b1507510f28da2e782654b25d618aa99cabae5ae1a5e1a3b3
  pv fr/fr_FR/siwis/medium fr_FR-siwis-medium \
     b1d946fd68d0347155fa59bce0a018924abbef3c1561181db45ca463d83963ef \
     3b3efdbcdcae930c40d8255527170ec5c87bf05e510b67f53d75fd028df40f43 \
     f75d76ec577b5e7a49a7462883d31ef65383022387818a9a0b75bdaf90b9010c
  pv it/it_IT/paola/medium it_IT-paola-medium \
     f9b8658aa8c01f8280aa88488f6e7643a639b6225a81514c40440a01f6364a20 \
     10e46e8534dd2d4051f1534ba6542f189f854454acea44a6d45ff464a83260fa \
     5213acedfdf04bacd511b8635697741a753aac40b769e64d9c52a58b56f78950
  pv en/en_GB/cori/medium en_GB-cori-medium \
     2e0a55e140de672aa19b182602b407607bd2e6c35fc6020c0b1516053c02e995 \
     7204f5ead17759278419129290e51ebb414f09f7ac6cd0e567532592956bbbac \
     b1cdf93d1b0586941518677eb69c4ebd2db65573c57daeb7e45d3a658aae6cb8
  # 5 Dec 2026: Russian and Ukrainian (same commit; both CC0). dmitri is of the same hifi_tts_92 family as the four;
  # ukrainian_tts holds three voices, Hemy uses no. 2 "tetiana" (tts.py PIPER_VOICE_ID).
  pv ru/ru_RU/dmitri/medium ru_RU-dmitri-medium \
     9ed9941bac7373f2ec1be36627e0e71a349a59ca5522d4363fd50701db05193a \
     c3741c9c1558fc38e902fd80d39155c32a7d019d7d17e3a43eac66b7bd3fbe09 \
     4da875aca6642bd96f0327705e874cbbcc44bc1790ee1d08b3fc0eb266523e5d
  pv uk/uk_UA/ukrainian_tts/medium uk_UA-ukrainian_tts-medium \
     7920419ac5f6fd8b6450520f24b52ed5a319cb53dd018fbcd71c9e079cbac84f \
     4e96e72917ca9b94edc77d6ccfee03a73f450ba2fc1ca93c2e562bc014e5aa55 \
     ce09d0c9d1d90cdc98d1ea8a4ecbdeb5e937d44593876e4194302c5eabbaad9d
  if [[ ! -x "$DEST/piper-venv/bin/python" ]]; then
    uv venv "$DEST/piper-venv" --python 3.12
  fi
  uv pip install --python "$DEST/piper-venv/bin/python" 'piper-tts[http]==1.9.0'
  echo "ok   $DEST/piper-venv (piper-tts[http] 1.9.0, GPL-3.0-or-later; run by src/tools/voice/run_voice.sh)"
fi

cat > "$DEST/MANIFEST.txt" <<EOF
Hemy voice models (written by src/tools/voice/fetch_models.sh, $(date -Iseconds))
faster-whisper-large-v3-turbo/  $REPO@$REV  (openai/whisper-large-v3-turbo, MIT)  role: language ID + speech-to-text
silero-vad-v6.3/                snakers4/silero-vad@$SREV (v6.3, MIT)            role: voice activity detection
whisper.cpp/ (optional)         $GREPO@$GREV (MIT)  role: the same Whisper model for whisper.cpp (Vulkan iGPU path)
glotlid/ (optional)             $LREPO@$LREV (Apache-2.0 plus notices)  role: text language ID (typed input, transcripts)
piper/ (optional)               $PREPO@$PREV  de_DE-kerstin (CC0), fr_FR-siwis (CC BY 4.0), it_IT-paola (CC0), en_GB-cori (CC BY 4.0), ru_RU-dmitri (CC0), uk_UA-ukrainian_tts speaker tetiana (CC0)  role: text-to-speech
piper-venv/ (optional)          piper-tts[http] 1.9.0 (GPL-3.0-or-later, separate process)  role: TTS engine behind /synthesize
EOF
echo "done: $DEST"
du -sh "$DEST"/* 2>/dev/null || true
