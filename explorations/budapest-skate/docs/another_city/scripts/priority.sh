#!/bin/bash
# Keeps the order of work on the 4 cores: packing first, then browser pictures (everyone waits for them), then models and tests.  Only processes of this session; nothing is stopped.
while true; do
  ps -eo pid,ni,args --no-headers | while read -r pid ni args; do
    case "$args" in
      */bash*|bash*) continue;;
      *terrain*.py*|*terrain_solver*) want=-8;;
      *objects*.py*|*transit*.py*|*pack.py*|*pack_ground*|*pack_sky*|*pack_buildings*|*pack_far*|*pack_albedo*|*pack_lamps*|*pack_landmarks*|*pack_marks*|*pack_props*|*pack_library*|*pillars.py*|*facade_rules*|*decks.py*|*groundmesh*|*farboxes*|*modules.base*|*buildings_walls*|*facade_table*) want=-3;;
      *ground*.py*|*buildings*.py*) want=2;;
      *chrome-headless*|*chromium*) want=3;;
      */venv/bin/python*|*meshtool*|"node "*|*/bin/node*) want=7;;
      *) continue;;
    esac
    [ "$ni" -ne "$want" ] 2>/dev/null && renice -n "$want" -p "$pid" >/dev/null 2>&1
    # the kernel shares the processor between sessions first ("autogroup"), so the session needs the same number
    { read -r _ _ cur < "/proc/$pid/autogroup"; } 2>/dev/null && [ "$cur" != "$want" ] && echo "$want" 2>/dev/null > "/proc/$pid/autogroup"
  done
  sleep 5
done
