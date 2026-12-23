#!/bin/sh
# The whole chain, from the sources to the checked chip. It stops at the first problem.
#
#     layout/build.sh                         with the game, game/blocks.pane
#     layout/build.sh PROGRAM.pane            with another program in the memory of the chip
#     layout/build.sh PROGRAM.pane program    only what depends on the program. The circuit, the cells, the
#                                             placement and the wires stay as they are in build/
#
# The work from the drawing on is done on copies, in a folder of its own inside build/. The results move to build/
# together at the end, and only if every check has passed: the page is made from them. If a check fails, the
# folder stays there to be looked at.
#
# About 20 minutes on a busy machine and 3 GB of memory. Design rules and KLayout's comparison take most of it.
set -e
cd "$(dirname "$0")/.."
SOURCE="${1:-game/blocks.pane}"
PROGRAM="$(basename "$SOURCE" .pane).json"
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

W="$(mktemp -d build/chip.XXXXXX)"
cp build/netlist.json build/gates.json build/abstract.json build/placement.json build/routes.json "build/$PROGRAM" "$W"
step $PY layout/chip.py draw "$W/$PROGRAM" --build "$W"          # glass.oas
step $PY layout/chip.py check "$W/$PROGRAM" --build "$W"         # design rules; comparison with the circuit by KLayout
step $PY layout/extract.py "$W/$PROGRAM" --build "$W"            # extracted.tnet; a second, independent comparison
cp "$W/extracted.tnet" "$W/chip.tnet"                            # the page takes its transistors from here
cp "$W/extracted.tnet.json" "$W/chip.tnet.json"
step $PY web/export.py "$W"                                      # chip.json, chip.bin
step $PY tests/chip/page_data.py "$W/$PROGRAM" --build "$W"      # does the page show exactly this drawing?
step $PY tsim/lockstep.py "$W/$PROGRAM" --netlist "$W/extracted.tnet"     # do its transistors run the program?

for name in netlist.json gates.json abstract.json placement.json routes.json "$PROGRAM"; do
    cmp "$W/$name" "build/$name"                                 # if somebody has changed it meanwhile, begin again
done
(cd "$W" && mv glass.oas glass.check.json letters.json extracted.tnet extracted.tnet.json extracted.npz \
    chip.tnet chip.tnet.json chip.json chip.bin origin.json ..)
rm -r "$W"
echo
echo "== $(date +%H:%M:%S) all steps passed"
