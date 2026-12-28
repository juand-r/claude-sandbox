#!/bin/bash
# pytests.sh <game folder> <out folder> <part> <parts>: every Python test file of its own, one log each
G=$1; O=$2; P=$3; N=$4; mkdir -p $O; cd $G/tests; i=0
for t in *_test.py test_*.py; do
  [ -f "$t" ] || continue
  if [ $((i % N)) = "$P" ]; then s=$(date +%s); timeout 400 nice -n 5 /home/user/budapest-raw/venv/bin/python $t > $O/$t.log 2>&1; echo "$t exit $? $(tail -1 $O/$t.log | cut -c1-120) $(( $(date +%s) - s )) s" >> $O/part$P.txt; fi
  i=$((i+1))
done
echo done >> $O/part$P.txt
