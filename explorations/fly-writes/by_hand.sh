#!/bin/sh
# Analyses that no driver script runs, needed to reproduce the report. Run them after the fly
# network's first 2,000 steps (night.sh) and before night8.sh, which compares against their output.
# - The fly's step-2,000 analyses: night6.sh ran them at 21:10-21:15, then a machine restart
#   stopped it; its successors start at the degree run. strengths was rerun by hand at 21:26
#   to add the share of unchanged strengths; breakdown at 21:50, after the twin fix.
# - The graph analyses (distances from the input, reciprocity) were run by hand at 20:12-20:15,
#   and the signs analyses at 21:17 (NOTES.md 20:13 and 21:17).
set -eu
PY=.venv/bin/python
A=results/analysis
for a in perdoc strengths answers; do $PY analysis.py $a runs/fly runs/fly/ckpt_2000.pt; done
$PY analysis.py activity runs/fly runs/fly/ckpt_2000.pt 8
$PY analysis.py ablate runs/fly runs/fly/ckpt_2000.pt 32
$PY analysis.py breakdown $A/answers_fly_2000.json
$PY analysis.py graph fly 0
$PY analysis.py graph degree 0
$PY analysis.py graph degree 1
$PY analysis.py graph layered 0
$PY analysis.py signs degree 0
$PY analysis.py signs layered 0
# run by hand at 22:14 (CST, file time): the readout and the silencing groups' distances from the input
$PY analysis.py readout runs/fly runs/fly/ckpt_2000.pt
$PY analysis.py group_hops fly 0
