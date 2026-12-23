#!/bin/sh
# Builds engine T for this machine (used by the tests and by lockstep.py) and for the page.
set -e
cd "$(dirname "$0")"
mkdir -p ../build
cc -std=c11 -O3 -Wall -Wextra -fPIC -shared -fvisibility=hidden -o ../build/tsim.so tsim.c
clang --target=wasm32 -mbulk-memory -O3 -Wall -Wextra -nostdlib -fvisibility=hidden \
    -Wl,--no-entry -Wl,--export-dynamic -Wl,-z,stack-size=65536 -o ../build/tsim.wasm tsim.c
