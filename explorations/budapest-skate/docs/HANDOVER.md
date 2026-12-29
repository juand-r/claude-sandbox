# Where the work stands

This page is about going on with Budapest. How everything was made, and how to begin another city: `another_city/README.md`.

28 December 2026, 19:00 UTC, paused at the wish of the person who ordered the game; it goes on in a few days. Version 5.1 is published, version 6 is half finished: **what to do first stands under "Version 6: state at the pause"**. Earlier pauses: 23 December, 26 to 28 December.

## Published

The game is on a page of the person who ordered the game (artifact `aed863bc-e1df-4f79-95c8-87a353f4c18e`, title "Pamacs: skate through Budapest"). Version 5.1 is live. The owner has made the page public since version 4, so every upload is seen by everybody who has the link; the calls need `shared_live: "public"` and the title of the page.

How to publish the next version:

1. `node tools/release.mjs <empty folder>` makes the release. It stops above 256 MiB, the most that the host takes for one version. Version 1 has 214 MiB in 426 files; the host takes 512 files.
2. Send only the files that changed, at most 256 files and 64 MiB in one call, each call on top of the version that the call before returned.
3. Compare the list of files on the server with the folder.

## Agreed order of the work

- [x] 1. Pack the whole city on the new heights.
- [x] 2. Publish a first playable version.
- [x] 3. Finish the 62 landmarks that nobody had compared with photographs (groups 1, 3, 7, 9 to 14). Reports: `handover/reports/finish_*.txt`.
- [ ] 4. Compare the whole city with photographs and repair what looks wrong. The briefs are `handover/round1.js` and `handover/round1_args.py`; the list of faults is `handover/issues.md`.
- [ ] 5. Run the long tests on that version and repair what they find:
      `ROBOT_MINUTES=20 ROBOT_LANDMARKS=all node --test tests/skate_robot.test.mjs`, `node --test tests/enemy_city.test.mjs`, `tests/*.page.mjs`, `node tests/missions_play.mjs --all`.

The review of the city (step 4) ran in rounds of agents, each owner on a branch of its own; the lead merges, packs (`pipeline/pack_all.sh`, 31 steps in the right order) and tests.
Briefs: `handover/round1.js` to `round5.js`; reports: `handover/reports/`.

| round | branches | on the main line |
|---|---|---|
| 1 | houses, light, play, street, land, speed | yes, in version 3 |
| 1 | solids (walls, railings and floors of the landmarks stop the skater where one sees them) | yes, in version 4 |
| 2 | night, shops, start | yes, in version 4 |
| 3 | places (old list of faults), views (famous views beside photographs) | yes, in version 4 |
| 3 | ground (pavements beside slopes, street things outside the thirteen districts), visitor (first hour) | yes, in version 4 |
| 4 | trees (shape of the crowns), squares (paving of famous squares, stone, lamps) | yes, in version 4 |
| 5 | light, bridges, things, houses: graphics only | merged 26 December, 19:15 UTC, in version 5 |

Version 2 (26 December, 10:55 UTC) is made from commit "Limit for the rival of the cogwheel race"; the houses and streets of the review come with version 3.
Version 3 (26 December, 14:09 UTC, artifact version 1798294134-3a9b, 446 files, 221.8 MB) is made from commit 1dfca518: houses, streets, ground, trees and speed of the first round, white paper, shorter way back.
Version 4 (26 December, 19:23 UTC, artifact version 1798312961-d7f6, 452 files, 236.2 MB) is made from commit aa1ddc65; besides the rounds in the table it has the calmer edges of the crowns in flight (docs/ENGINE.md, "Edges of the crowns").
Version 5 (26 December, 20:39 UTC, artifact version 1798317522-b796, 453 files, 236.5 MB) is made from commit 704b387f: round 5 of the table, sharper far trees, no more freezing under vaults, floors under two platform roofs.
Version 5.1 (28 December, 18:00 UTC, artifact version 1798480846-ec16, 462 files, 236.6 MB) is made from commit 4f9c40d3, which is on this branch below the merge 6b7e1546. It has two areas of round 6: the town map, which is now drawn by the graphics chip on the canvas of the game, with the way back to the same place after a lost picture, and less memory with a sharper picture on tablets and phones. The packed city is that of version 5: only 65 files of the program differ (0.86 MB, 9 of them new). Whether the map holds on a real iPad is not known; the person was asked to try it. Report: `handover/reports/round6_tablet.txt`.
Version 5.1.1 (29 December, 03:08 UTC, artifact version 1798513721-7666, 462 files) is version 5.1 with one other file, `web/src/core/gl.js`. Version 5.1 stopped at its start on the iPad of the person ("Something broke"), and probably on every device with a real graphics chip: the test of the packed textures (`core/compress.js`, `test()`) uses its programs right after they were made, and `Gpu.use()` did not wait for a chip that was not finished. Now it waits. The fault was imitated with a delay (`another_city/scripts/late_programs.mjs`): 5.1 stops with the same page, 5.1.1 starts, also after three failed starts in the same browser; a ride with the map open and a lost picture went without a fault in Chromium and WebKit, both with a delay of 1.2 s. Not yet known: whether it starts on the real iPad. The packed list of what is online, `handover/published_5_1.json`, has the new file.
On this branch 14 of 554 program tests fail, with the old and with the new `gl.js`: enemy_city, landing_stages, landmark_ways (6), lines, paving, rooms (3), traffic. Most likely the reason is that program and tests are those of version 6 and the packed city is still that of version 5; nobody has looked at them one by one.

## Not known

- The speed on a real graphics card. Only a software renderer was available. Counted work is in docs/ENGINE.md.
- How the game sounds. Nobody has listened to it; the sounds were compared with recordings by measurement (docs/SOUND.md).

## Version 6: state at the pause

Everything below is on this branch (`claude/gallant-galileo-egxsnh`), also what is half finished. **The program on this branch needs a city that is packed anew** (rooms, signs, shop fronts and ground have new forms); with the packed data of version 5 it does not run. To go back to what is published, take commit 6b7e1546.

| area | state | report, brief |
|---|---|---|
| map, memory | done, published as version 5.1 | `reports/round6_tablet.txt` |
| river, ground | done and joined. The false walls are gone, the gangways reach the quay, Ráday Gedeon utca is no longer steep, stairs end at the kerb. Eleven of 278 regions are packed; 224 regions of the divided ground are still to be made. | `reports/round6_land.txt` |
| shops, signs, rooms, Kádár étkezde | done and joined; eleven regions packed. Nobody except the makers has checked it. | `reports/round6_shops.txt`, brief `round6/kadar.md` |
| well-known buildings | 35 models finished, 11 of the list not begun (Saint Teréz, Madách theatre, Hotel Memories, Lutheran church on Deák tér, Wenckheim palace, Gundel, Rosary church, Reformed church in Pozsonyi út, Holy Trinity column, Red Hedgehog house, Museum of Military History). Second looks (somebody else beside the photographs) were cut short by the pause: what they had corrected by 18:52 UTC is in for all four groups, no report was written. Most models have not been seen in their street; the city is not packed with them. | `reports/round6_known_*.txt`, sources `docs/sources/known_*.md`, brief `round6/known.md` |
| roofs from the aerial photograph | begun: the lean of the photographs is solved, the colours are not read yet | `reports/round6_roofs_state.txt`, brief `round6/roofs.md` |
| courtyards and squares from the aerial photograph | begun: thirteen new pavings of squares are in, no courtyard yet | `reports/round6_yards_state.txt`, brief `round6/yards.md` |
| houses (styles, window types of offices 1957 to 1990, a hundred houses beside their photograph) | not begun | brief `round6/houses.md` |
| readings of houses in words | 1,120 of 1,768 houses, 3 of 23 estates, unchecked | `readings/README.md` |
| street life (jam at Oktogon, number of people, leaning trees, shadows beyond 1.3 km) | not begun | brief `round6/street.md` |
| checks (page tests, 30 views, floor of the Széchenyi Bath) | not begun | brief `round6/checks.md` |

(Paths from `docs/handover/`.)

Next steps, in this order:

0. If the container is still there: take the PAUSE note out of `/tmp/claude-0/s/116568036333/scratchpad/bin/turn` (it tells every team to stop; the script before the note is `r6/lead/turn.1801` in the same scratch folder) and out of the notes files of the teams. After a restart of the container the private builds of the teams (`own_build`) have to be mounted again. The joined worktree is `m6` in the scratch folder; its `web/data` holds only links, so nothing may be packed or released from there.
1. Bring the data of the teams together (container still there: `handover/round6/scripts/lead_copy.sh` for the ground, then the lists "LEAD MUST" in `handover/reports/round6_shops.txt` and `round6_known_*.txt`; all 35 models, exported once more from the joined scripts at the pause, lie in `/tmp/claude-0/s/116568036333/scratchpad/r6/known/final/`; use these, the folders that the reports name are older). Container gone: see "If the container is gone".
2. Finish the divided ground (`ground.py`), then the strips (`terrain_strips.py`), then the four commands in `docs/STREET.md`, "Before the next packing of the whole city", then the whole city: `bash pipeline/pack_all.sh`, 35 steps (the only full run with a log, 31 steps on 26 December, took 43 minutes; allow three hours). Free at least 8 GB of disk before (it was 95 percent full at the pause; old folders of rounds 1 to 5 in the scratch folder can go).
3. Somebody who has not built them compares the new models with the photographs (briefs: second half of `handover/known.js`), and Kádár étkezde with `handover/round6/kadar.md`: **the entrance as it is today, with the correction by the person**.
   **Missing details** (asked for by the person on 28 December): the first entry under "Landmarks: what one sees" in `handover/issues.md` says what is missing at the Hotel Astoria and the houses beside it; do the same for all new models and their neighbours.
4. The areas that have not begun or are half finished: roofs, courtyards, house styles, street life, checks (table above), about nine agents at a time: with 25 the usage limit of the account was reached after two and a half hours.
5. Tests with the packed data: `landing_stages`, `lines`, `landmark_ways`, `landmark_solids`, `rooms`, `people_*`, `traffic`, `shops_test.py`, `test_trees.py`, `street_test.py`, `facade_rules_test.py`; then the long ones ("Long tests" below), the pages and WebKit. Look at **Hotel Memories Budapest** by itself (the person named it): in version 5.1 its sign hangs 19 m away from its place on the wall, which is x 1522.8, z 147.6 (`round6/places.md`). The rule for signs has been changed since and the hotel is in the list `FAMOUS` of `shops_test.py`, but its own distance was not measured at the pause; `pipeline/shops_check.py` measures it after the pack (region 1,-1).
6. A look with fresh eyes at tier low, then publish version 6.

Tests at the pause, on the joined branch without new data: all 37 quick unit test files pass; the Python tests that need no new data pass. The others are waiting for the pack (step 5). `traffic` ("Oktogon at 17") fails in the published version too.

### If the container is gone

Nothing of the work is lost, but the data have to be made again: fetch the sources with the scripts in `pipeline/` (8 GB), export every landmark model again from `pipeline/landmarks/*.py`, make the objects, the ground and the houses, then `pack_all.sh`. The packed files of version 5.1 can also be read back from the published page. The photographs that were used for looking are not kept anywhere; their titles stand in `docs/sources/`.

### Faults that are known and still open

`handover/issues.md`, and the lists "OPEN" at the end of each report in `handover/reports/round6_*.txt`. From version 5: at 3182.5, -2298.1 in the Széchenyi Bath three rides stood without a floor below them; nobody has looked for the hole yet. Not before somebody asks for it: another layer of things for other times (`ERAS.md`) and new game mechanics.

## Data that are not in git

`web/data/` and the packed city are ignored by git because of their size.

- `/home/user/budapest-raw` (8 GB): the sources, fetched by the scripts in `pipeline/`.
- `/home/user/budapest-build`: results between the steps. `web2/` holds the packed regions and landmarks that the game loads; `web/` is the same in an older format and can go
  when no worktree reads it any more.
- `web/data/`: everything else that the game loads, and the landmark models as the kit exports them.

They exist only in the container of this session and, packed, in the published version. On 23 December the data of that day were handed over as `budapest-data.zip`; its format is older than the code now.

## Long tests

First run on 26 December, between 12:20 and 12:35 UTC, on the packed city with the houses and streets of the review, before the ground, the speed and the collision meshes were merged:
four rides of 20 minutes by a robot, rides at all landmarks, the enemy in real streets (all pass); 40 of 40 tasks won by the robot; the five tests in the browser page pass
after two of them were corrected (mean error of the smallest tree pictures; what counts as a wall for the walker). To be repeated on the finished version.

Second run on 26 December, 18:50 to 19:30 UTC, on version 4: the four rides of 20 minutes without a fault; the enemy in real streets passes; the pages for the G-buffer, the drawing, the trees, the walk and the leaves pass; a ride of four minutes
through the released files without an error. The rides at the landmarks were stopped after the first ones, because the landmarks of version 5 are new; they run on version 5.
Tasks: the scripted player won 39 of 40. Two more were won only after he had learned to look for another way where he gets no nearer (xii2, last run): railings stop him now where he used to pass through them.
In ix2 he jumps into the fenced car park at Ráday utca (1700, 1100) and does not find out again, because he plans no jump over more than 1.3 m; a player can jump out as he came in, or go back with the reset key. That is a limit of the scripted player.

Third run on 26 December, from 20:03 UTC, on version 5. The rides at the landmarks found the page standing still at two places: on a wall that bends over into a vault he climbed on until the surface was level above him; there his numbers were lost, and the search for the next wall never ended.
The fault was in all earlier versions too. He lets go now where the vault hangs over by more than 33 degrees (`skate_wall.js`, test "a wall that bends over him into a vault"). After that all 110 landmarks were ridden for 20 seconds 16 times each, with two seeds: 19 and 20 small faults; 223 on version 4 with one seed.
The four rides of 20 minutes ended without a fault, the enemy in real streets passes, the quick tests pass except the known traffic jam at Oktogon.
The pictures showed a second fault: under two roofs on posts (Rákospalota, 3768, -5745) there was no ground. `pack_ground.holes()` now lays a floor wherever there is neither ground nor house.
