#!/bin/bash
# Pictures of my models in the renderer of the game (tools/model.mjs queues by itself for a browser).
S=/tmp/claude-0/s/116568036333/scratchpad; W=/home/user/claude-sandbox/.claude/worktrees/wf_662a60c9-bd3-2/explorations/budapest-skate; C=$S/r6/known/city
cd $W
for k in "$@"; do date -u +%T; nice node tools/model.mjs landmarks/$k $C/studio/$k.png --size 800x800 --views $C/studio/$k.json 2>&1 | grep -v -E "\[pid|\[warning\]|^$" | tail -4; done
date -u +%T; echo STUDIO DONE
