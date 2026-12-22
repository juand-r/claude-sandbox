#!/bin/bash
# Rebuilds everything that is not in git, in the directory EMBER_ROOT. Steps skip what is already there, so the script can be repeated.
#
#   EMBER_ROOT=/big/disk/ember EMBER_THREADS=16 ./setup.sh [step ...]        (without a step: engine qwen3)
#
#   engine    virtual environment, both engines, test of the kernels
#   qwen3     Qwen3-0.6B and its drafter; 4-bit weights by GPTQ (10 minutes on 4 cores); the files that ember-qwen3 reads
#   tests     questions of GSM8K and IFEval and what is needed to score the answers
#   llamacpp  llama.cpp at the version used in all comparisons, and its 4-bit and 8-bit files of Qwen3-0.6B
#   lfm3      LFM3-1.7B and its drafter (without the sketch of its output layer, see docs/HANDOFF.md)
#
# Needs Linux, an Intel processor with AMX, g++ 13 or later, Python 3.12 or later, curl, git; unzip for tests; cmake and ninja for llamacpp.
set -euo pipefail
cd "$(dirname "$0")"
: "${EMBER_ROOT:?set EMBER_ROOT to a directory on a disk with 10 GB free}"
export EMBER_ROOT EMBER_THREADS=${EMBER_THREADS:-4}
PY=$EMBER_ROOT/venv/bin/python; Q=$EMBER_ROOT/models/qwen3; L=$EMBER_ROOT/models/lfm3; D=$EMBER_ROOT/data; HF=https://huggingface.co

# get FILE URL: downloads the file and compares it with data/SHA256SUMS (the files used here on 22 Dec 2026)
get() {
    [ -s "$EMBER_ROOT/$1" ] && return
    mkdir -p "$(dirname "$EMBER_ROOT/$1")"; echo "downloading $1"
    curl -fsSL --retry 3 -o "$EMBER_ROOT/$1.part" "$2"
    local want have; want=$(awk -v f="$1" '$2 == f { print $1 }' data/SHA256SUMS); have=$(sha256sum "$EMBER_ROOT/$1.part" | cut -d' ' -f1)
    [ "$want" = "$have" ] || { echo "error: $1 is not the file used before (sha256 $have, expected ${want:-an entry in data/SHA256SUMS})" >&2; exit 1; }
    mv "$EMBER_ROOT/$1.part" "$EMBER_ROOT/$1"
}

step_engine() {
    for f in amx_tile amx_int8 avx512_fp16 gfni; do grep -qw $f /proc/cpuinfo || { echo "error: this processor has no $f" >&2; exit 1; }; done
    [ -x "$PY" ] || python3 -m venv "$EMBER_ROOT/venv"
    "$PY" -m pip install -q -r requirements.txt
    make all build/quantize.so
    make test
}

step_qwen3() {
    for f in model.safetensors config.json tokenizer.json; do get models/qwen3/$f $HF/Qwen/Qwen3-0.6B/resolve/main/$f; done
    get models/qwen3/draft/model.safetensors $HF/QuanshengGu/Qwen3-0.6B-DSpark/resolve/main/model.safetensors
    get data/no_robots/train.parquet $HF/datasets/HuggingFaceH4/no_robots/resolve/main/data/train-00000-of-00001.parquet
    get data/gsm8k/train.parquet $HF/datasets/openai/gsm8k/resolve/main/main/train-00000-of-00001.parquet
    [ -s "$D/qwen3_sketch.bin" ] || cp data/qwen3_sketch.bin "$D/"
    if [ ! -s "$Q/gptq.pt" ]; then  # calibration: 195 requests and the model's own answers to them
        "$PY" py/calib_qwen3.py 300 400 7 > "$D/qcal_req_all.txt"; head -195 "$D/qcal_req_all.txt" > "$D/qcal_req.txt"; cp data/qcal_out.txt "$D/qcal_out.txt"
        MALLOC_MMAP_MAX_=0 MALLOC_TRIM_THRESHOLD_=100000000000 "$PY" py/gptq_qwen3.py "$Q/model.safetensors" "$D/qcal_req.txt" "$D/qcal_out.txt" "$Q/gptq.pt.part" 150
        mv "$Q/gptq.pt.part" "$Q/gptq.pt"
    fi
    [ -s "$Q/target_gptq.gguf" ] || "$PY" py/convert_qwen3.py target "$Q/model.safetensors" "$Q/target_gptq.gguf" "$Q/gptq.pt"
    [ -s "$Q/draft_n4.gguf" ] || "$PY" py/convert_qwen3.py draft "$Q/draft/model.safetensors" "$Q/draft_n4.gguf" n4
}

step_tests() {
    for f in tokenizer.json chat_template.jinja; do get models/lfm3/$f $HF/LiquidAI/LFM3-1.7B/resolve/main/$f; done  # answers are stored in LFM3's tokens
    get data/gsm8k/test.parquet $HF/datasets/openai/gsm8k/resolve/main/main/test-00000-of-00001.parquet
    get data/ifeval/input.jsonl $HF/datasets/google/IFEval/resolve/main/ifeval_input_data.jsonl
    get data/nltk/tokenizers/punkt_tab.zip https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/tokenizers/punkt_tab.zip
    [ -d "$D/nltk/tokenizers/punkt_tab/english" ] || unzip -q "$D/nltk/tokenizers/punkt_tab.zip" 'punkt_tab/english/*' -d "$D/nltk/tokenizers"
    mkdir -p "$D/eval"; for k in gsm8k:1319 ifeval:541; do [ -s "$D/eval/${k%:*}.jsonl" ] || "$PY" py/eval_data.py ${k%:*} ${k#*:} 0 > "$D/eval/${k%:*}.jsonl"; done
}

step_llamacpp() {
    local s=$EMBER_ROOT/ggml-org/llama.cpp
    [ -d "$s" ] || { git init -q "$s"; git -C "$s" fetch -q --depth 1 https://github.com/ggml-org/llama.cpp 71cc0a444e7dd81c600c660a3a863158bc7e2ddf; git -C "$s" checkout -q FETCH_HEAD; }
    [ -x "$s/build/bin/llama-server" ] || { cmake -S "$s" -B "$s/build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=ON -DLLAMA_CURL=OFF -DLLAMA_BUILD_TESTS=OFF > /dev/null; ninja -C "$s/build" llama-server llama-bench llama-perplexity | tail -1; }
    get models/qwen3/q8.gguf $HF/Qwen/Qwen3-0.6B-GGUF/resolve/main/Qwen3-0.6B-Q8_0.gguf
    get models/qwen3/q4_0.gguf $HF/unsloth/Qwen3-0.6B-GGUF/resolve/main/Qwen3-0.6B-Q4_0.gguf
}

step_lfm3() {
    get models/lfm3/LFM3-1.7B-QAD-Q4_0.gguf $HF/LiquidAI/LFM3-1.7B-GGUF/resolve/main/LFM3-1.7B-QAD-Q4_0.gguf
    get models/lfm3/LFM3-1.7B-DFlash2-Q4_0.gguf $HF/LiquidAI/LFM3-1.7B-DFlash2-GGUF/resolve/main/LFM3-1.7B-DFlash2-Q4_0.gguf
    for f in tokenizer.json chat_template.jinja; do get models/lfm3/$f $HF/LiquidAI/LFM3-1.7B/resolve/main/$f; done
}

for s in ${@:-engine qwen3}; do echo "== $s"; "step_$s"; done
echo "done: $EMBER_ROOT"
