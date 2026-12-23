#!/bin/sh
# Makes everything in build/ that comes from this folder: netlist.json, gates.c,
# gates.json, gates.so, gates.wasm, the same four with the name gates_forced, and
# glass_netlist.v. They belong together, so always make them together.
set -e
cd "$(dirname "$0")/.."
.venv/bin/python hw/glass.py
.venv/bin/python hw/gates.py
.venv/bin/python hw/gates_forced.py
.venv/bin/python hw/verilog.py
