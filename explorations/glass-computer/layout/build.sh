#!/bin/sh
# The whole chain, from the sources to the checked chip. It stops at the first problem.
#
#     layout/build.sh                         with the game, game/blocks.pane
#     layout/build.sh PROGRAM.pane            with another program in the memory of the chip
#     layout/build.sh PROGRAM.pane program    only what depends on the program. The circuit, the cells, the
#                                             placement and the wires stay as they are in build/
#
# Everything is written into build/. The parts of a program that has changed are its bits in the memories.
# About 20 minutes on a quiet core and 3 GB of memory; design rules and KLayout's comparison take most of it.
set -e
cd "$(dirname "$0")/.."
SOURCE="${1:-game/blocks.pane}"
PROGRAM="build/$(basename "$SOURCE" .pane).json"
PY="nice -n 10 .venv/bin/python"

step() {
    echo
    echo "== $(date +%H:%M:%S) $*"
    "$@"
}

step node lang/cli.mjs "$SOURCE"
if [ "$2" != program ]; then
    step sh hw/build.sh                                 # the circuit: build/netlist.json
    step sh tsim/build.sh
    # These three write into the same file, build/abstract.json, so one after the other.
    step $PY layout/stdcells.py                         # draws and checks the standard cells
    step $PY layout/rom.py
    step $PY layout/ram.py
    step sh pnr/build.sh                                # places the cells and draws the wires
fi
step $PY layout/chip.py draw "$PROGRAM"                 # build/glass.oas
step $PY layout/chip.py check "$PROGRAM"                # design rules; comparison with the circuit by KLayout
step $PY layout/extract.py "$PROGRAM"                   # build/extracted.tnet; a second, independent comparison
step cp build/extracted.tnet build/chip.tnet            # the page takes its transistors from here
step cp build/extracted.tnet.json build/chip.tnet.json
step $PY web/export.py                                  # build/chip.json, build/chip.bin
step $PY tests/chip/page_data.py "$PROGRAM"             # does the page show exactly this drawing?
step $PY tsim/lockstep.py "$PROGRAM" --netlist build/extracted.tnet     # do its transistors play the program?
echo
echo "== $(date +%H:%M:%S) all steps passed"
