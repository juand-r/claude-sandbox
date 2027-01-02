# The second part of version 6: what to do next

State of 2 January 2027. The person who ordered the game asked for a pause because of the use of tokens. All helpers have stopped. Their work is merged on `claude/gallant-galileo-egxsnh`; the city has NOT been packed with it. What is online is version 6 as described in `../../HANDOVER.md`, and nothing of this page is in it.

$S is the scratchpad of the session, `/tmp/claude-0/s/116568036333/scratchpad`. If the container is gone, $S, the raw data and the packed city are gone too; then begin with `../../../README.md` (loading and packing everything) and with the last section here.

## 1. Before the packing

From the folder of the game. `V=/home/user/budapest-raw/venv/bin/python`. Work in a build folder of your own (`. $S/r6b/lead/own_env` chooses the lead's, `$S/r6/lead6/build`, which holds the packed city of version 6), never in `/home/user/budapest-build` while helpers have private builds on top of it.

1. Models of landmarks. They lie in `web/data/landmarks` of the main checkout already (copied from the helpers). They can be made again with `pipeline/landmarks/<name>.py`. The newest exports of all helpers are there (162 models); `tests/landmark_solids` and `tests/landmark_ways` pass with them. The `cut=` of six models changed, so the ground under them has to be packed anew, which section 2 does.
2. Roofs: copy `$S/r6/roofs/upper-v6/roofs_seen.npz` and the folder `$S/r6/roofs/roofs_cache` into the build folder. Without the table `buildings.py` stops. Without $S: the four programs in `../../sources/aerial.md`, about 45 minutes. Do not run `roofs_seen.py` again without need, each run changes a few per cent of the roofs.
3. `ground_sources.py`, `ground.py`, `objects_furniture.py`, `objects.py join` (fountains, squares, stale regions of the ground).
4. `buildings.py from style` (styles and storeys from the readings, then walls and roofs; 304 and 753 houses at squares get a front).

## 2. Packing and tests

`bash pack_all.sh` from step 1 does the rest in the right order (35 steps, about 80 minutes when nobody else works on the machine). Every region has to be packed: words, colours of signs and the forms of houses have new numbers, and the game stops with a message when it meets an old region.

State of the tests after the merge, before any packing: of the 35 program tests 31 pass as they are. `landmark_places`, `bridges_ground` and `facade_shaders` pass when they are pointed to the packed city of version 6 (`DATA_DIR`, for the last one `CITY_INDEX`). `landmark_feet` fails on every city that was packed before the repair of the ground under landmarks, so it can pass only after the new packing. `facade_rules_test.py` passes over all 135,234 houses after `facade_table.py` (30 seconds) has made the table with the merged rules; before that it stops with a message. `traffic` and `traffic_crossings` pass with the new lanes in `web/data/traffic.bin`, which are made already.

Then, on the packed city:

- `tests/attic_test.py` first. It failed in the private build of the roofs: 221 of 71,879 things on roofs stood wrong, the limit is 144. The maker thinks that this came from houses of regions that were not packed; nobody has shown it.
- `tests/facade_rules_test.py`, `facade_designs_test.py`, `buildings_walls_test.py`, `walls_front_test.py`, `places_own_test.py`, `shops_test.py`, `roofs_seen_test.py`, `landmark_solids.py`; `names_text`, `landmark_ways`, `landmark_solids`, `bridges_ground`, `landing_stages`, `traffic`, `traffic_crossings`; `FEET=all` for `landmark_feet`, `PLACES=all` for `landmark_places`; `missions_play.mjs --reach --all`; `visit_page.mjs --only loading,skate` (the only test that begins like a player, at the title).
- `pack_ground_check.py`: the line "undersides" should be near 0; it was 13,171 in version 6.
- Memory at tier low (limit 230 MB, version 6 has 228.3) and the size of the release (limit 256 MiB, version 6 has 231.5).

Views that nobody has seen in the repaired state are named in the reports `../reports/round6b_*.txt`, each under "unchecked" and "lead_must".

Publishing: base version 1798862084-b8cd, list of files `$S/v6.sums.json`, rules in `../../HANDOVER.md`.

## 3. What was not begun

1. **The seven designers of houses.** They were stopped within a minute of their start. About 1,400 houses in seven lists, photograph open, then 610 more. Guide: `design_houses.md`; brief: `../round6_houses.js` (the preparation in it is done, so start only the designers); lists with title, maker, year and licence of every photograph: `../readings/lists.json.xz`. This is the largest part: seven helpers with 188 to 232 houses each.
2. **More well-known buildings, courtyards, heights at the river**: `../round6c.js`. Take out of its lists what has been built since: Red Hedgehog house, Anker palace.
3. People who walk on the roadway, for example Róbert Károly körút: 844 of about 45,000 points of walking lines in four regions (`pipeline/pack_walks.py`).
4. The open points in `../issues.md`.

## 4. Decisions of the person who ordered the game, 2 January 2027

- The address of the repository stays out of the credits. "Just leave the credits as they are now. I'll come back to it later." So no new lines in `web/src/ui/credits.js`, except where a licence demands one (the aerial photograph, CC BY 4.0, because roof colours in the game come from it). A line for the street photographs that were only looked at was taken out again.
- Photographs are to be open while houses are designed (`houses.md`, box at the top).
- No trial with another city until they say so, and then by another agent.
