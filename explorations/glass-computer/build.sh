#!/bin/sh
# Everything, from the gates to the finished page. It stops at the first problem.
#
#     ./build.sh            the chip and the page. About 25 minutes, 3 GB of memory
#     ./build.sh page       only the page; the chip in build/ stays as it is
#
# The recorded games of tests/runs and the opening of the page belong to one version of the game, so they
# are made again here.
set -e
cd "$(dirname "$0")"
[ "$1" = page ] || layout/build.sh game/blocks.pane            # circuit, cells, wires, checks, transistors
.venv/bin/python why/fets.py                                   # which transistors of a gate make its output
node game/record.mjs                                           # tests/runs
node web/record.mjs build/blocks.json build/demo.json          # the game that is running when the page opens
node web/build.mjs                                             # dist/index.html
.venv/bin/python tests/chip/page_data.py build/blocks.json --page dist/index.html
