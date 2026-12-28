#!/bin/bash
# Export of the last model, then only my ten models packed in the private build, then the tests of their collision meshes.
set -euo pipefail
S=/tmp/claude-0/s/116568036333/scratchpad; W=/home/user/claude-sandbox/.claude/worktrees/wf_662a60c9-bd3-2/explorations/budapest-skate; C=$S/r6/known/city; PY=/home/user/budapest-raw/venv/bin/python
MINE="gerbeaud_house torok_bank_house rozsavolgyi_house servite_church thonet_house hotel_astoria orthodox_cathedral university_church franciscan_church reformed_kalvin"
eval "$($S/bin/own_build known_city)"
cd $W/pipeline
date -u; $PY landmarks/university_church.py
cp ../web/data/landmarks/university_church.bin ../web/data/landmarks/university_church.json $C/models/
date -u; $PY pack_landmarks.py $MINE
date -u; $PY ../tests/landmark_solids.py -v $MINE || echo "landmark_solids: exit $?"
date -u; echo ALL DONE
