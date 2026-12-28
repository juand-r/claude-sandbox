#!/bin/bash
# unit.sh <game folder> <out folder> <part 0..2>: every test file of its own, one log each; prints a line per file
G=$1; O=$2; P=$3; mkdir -p $O; cd $G
T="air audio collide container districts edges enemy_brain enemy_rig enemy_touch explore facade gl_lists hidden lampmap missions paint pamacs paving pencil pencil_lines piers props resolution save score short_list skate skate_chase skate_moves stone streaks tone trades transit_movers trees ui_logic visit"
i=0
for t in $T; do
  if [ $((i % 3)) = "$P" ]; then s=$(date +%s); timeout 600 nice -n 3 node --test --test-reporter=tap tests/$t.test.mjs > $O/$t.tap 2>&1; r=$?; echo "$t exit $r $(grep -E '^# (pass|fail) ' $O/$t.tap | tr '\n' ' ') $(( $(date +%s) - s )) s" >> $O/part$P.txt; fi
  i=$((i+1))
done
echo done >> $O/part$P.txt
