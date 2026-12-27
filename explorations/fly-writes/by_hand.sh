#!/bin/sh
# Analyses that no driver script runs, needed to reproduce the report, in two parts:
#   ./by_hand.sh before   after the fly network's first 2,000 steps (night.sh) and before night8.sh,
#                         which compares against their output;
#   ./by_hand.sh after    after night9.sh (night8.sh's successor), which writes the files these read.
# Part "before":
# - The fly's step-2,000 analyses: night6.sh ran them at 21:10-21:15, then a machine restart
#   stopped it; its successors start at the degree run. strengths was rerun by hand at 21:26
#   to add the share of unchanged strengths; breakdown at 21:50 after the sums-twin fix, and again at
#   22:00 after the code-twin check (the file the report reads).
# - The graph analyses (distances from the input, reciprocity) were run by hand at 20:12-20:15,
#   and the signs analyses at 21:17 (NOTES.md 20:13 and 21:17).
set -eu
PY=.venv/bin/python
A=results/analysis
case "${1:-}" in
before)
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
# run by hand at 22:14 (CST, file time): the readout and the silencing groups' distances from the input;
# readout rerun at 22:41 after the fix that counts only scored moments (NOTES.md 22:41)
$PY analysis.py readout runs/fly runs/fly/ckpt_2000.pt
$PY analysis.py group_hops fly 0
# run by hand at 23:31-23:37 (log and file time): the cost of replacing one character, at the readouts after it (NOTES.md)
$PY analysis.py latest runs/fly runs/fly/ckpt_2000.pt
;;
after)
# the report reads a copy of the grid's live results file (the grid runs in night8.sh/night9.sh append to
# results.jsonl). The share of the gap kept by the layered shuffle and the latest-character analysis of the
# shuffles, first planned for this part, are run by night9.sh.
cp results.jsonl results/grid.jsonl
# latest-character checks added after the reading-rule review (NOTES.md, 27 December): the two shuffles
# against each other, and a quality-matched check (degree seed 1 at step 500 against the fly at 2,000)
$PY analysis.py latest_compare $A/latest_layered_2000.json $A/latest_degree_2000.json
# run by hand at 08:04-08:17 (CST, from the command's own clock lines; a first try at 07:53 was stopped before it
# wrote its file); the two compares at 08:18 (file time)
$PY analysis.py latest runs/degree_s1 runs/degree_s1/ckpt_500.pt
$PY analysis.py latest_compare $A/latest_fly_2000.json $A/latest_degree_s1_500.json
# added after the results (NOTES.md, 27 December): the same run against the layered shuffle, of about equal quality
$PY analysis.py latest_compare $A/latest_layered_2000.json $A/latest_degree_s1_500.json
# added after the results (NOTES.md, 27 December): the fly's second run at step 500, at 08:30-08:40 (CST, the
# command's own clock lines), and the compares across runs and steps at 08:40-08:41 (file time)
$PY analysis.py latest runs/fly_s1 runs/fly_s1/ckpt_500.pt
$PY analysis.py latest_compare $A/latest_fly_s1_500.json $A/latest_degree_s1_500.json
$PY analysis.py latest_compare $A/latest_fly_s1_500.json $A/latest_fly_2000.json
$PY analysis.py latest_compare $A/latest_degree_s1_500.json $A/latest_degree_2000.json
;;
*)
echo "usage: ./by_hand.sh before|after" >&2
exit 1
;;
esac
