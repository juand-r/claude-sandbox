#!/bin/bash
# Build the voice engine: native library (16 voices at once) and, with "wasm", WebAssembly (1 voice).
set -e
cd "$(dirname "$0")"
F="-O3 -ffast-math -fno-finite-math-only -std=c++17 -Wall -Wno-unused-function"
clang++ $F -march=native -mprefer-vector-width=512 -fPIC -shared -DLANES=16 voice.cpp -o libvoice.so
if [ "$1" = "wasm" ]; then
  clang++ --target=wasm32 $F -fno-exceptions -fno-rtti -nostdlib -DLANES=1 \
    -Wl,--no-entry -Wl,--export-dynamic -Wl,--export=__heap_base -Wl,--allow-undefined -fvisibility=default -o voice.wasm voice.cpp
fi
