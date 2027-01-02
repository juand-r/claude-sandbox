# Where the work stands

This page is about going on with Budapest. How everything was made, and how to begin another city: `another_city/README.md`.

2 January 2027: work goes on. Version 6 is published since 03:54 UTC; the second part (richer buildings, houses after photographs, roofs, street life) is being made: see "Version 6: state on 2 January 2027" below. Earlier pauses: 23 December, 26 to 28 December, 29 December to 2 January.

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

Version 6 (2 January 2027, 03:54 UTC, artifact version 1798862084-b8cd, 471 files, 231.5 MiB) is made from commit 89a45b2e: new ground without false walls along the river, 35 more modelled buildings, signs and rooms that belong to their shops, Kádár étkezde after photographs, bridges without grass, kerbs and missing lane markings, coming down from a flight onto the street. Its packed city lies in the build folder of the lead (scratch folder, `r6/lead6/build`), made from `/home/user/budapest-build` by `ground_decks.py`, `decks.py`, `pack_ground.py`, `pack_game.py`, `pack_props.py`, `pack.py all`, `pack_lamps.py`; the release itself lies in the scratch folder under `p6`. Known faults that went online with it: the jam at Oktogon (repaired on branch `round6b-street`), two flights of stairs into the river, a stone heap on a lane of Raoul Wallenberg rakpart, people walking on the roadway of Róbert Károly körút.

## Version 6: state on 2 January 2027, 04:00 UTC

Everything below is on this branch (`claude/gallant-galileo-egxsnh`). **The program on this branch needs a city that is packed anew** (rooms, signs, shop fronts and ground have new forms); with the packed data of version 5 it does not run. To go back to what is published, take commit 6b7e1546 and the one file of version 5.1.1.

The whole city is packed for version 6 since 02:48 UTC (`/home/user/budapest-build/web2`): new ground of all 278 regions, strips, signs, shops, rooms, 145 landmarks. The pack stopped twice on the way, at a flight of stairs whose head lies under water and at a shop door in a bare wall; both are repaired. What is under test now is this base; it is published as version 6 as soon as nothing bad is left. The richer buildings, roofs, houses, courtyards and the street life come with a second pack.

| area | state | report, brief |
|---|---|---|
| map, memory | done, published as version 5.1 | `reports/round6_tablet.txt` |
| river, ground | done and packed. The false walls are gone, all 124 gangways reach the quay (`landing_stages.test.mjs`), two of 48 stairs into the river have something in the way. Of 39,441 waves over 0.12 m on pavements 26,922 are left. | `reports/round6_land.txt`; brief for the rest: `ground` in `round6c.js` |
| shops, signs, rooms, Kádár étkezde | done and packed; being checked | `reports/round6_shops.txt`, `round6/kadar.md` |
| well-known buildings | 35 new models packed. Four helpers give them and the houses beside them the missing details that the person asked for on 28 December. Ten of the list are not begun. | `round6b.js` (running), `round6c.js` (ten buildings) |
| roofs from the aerial photograph | running | `round6b.js`, brief `round6/roofs.md` |
| courtyards and squares from the aerial photograph | begun: thirteen new pavings of squares are in, no courtyard yet | `round6c.js`, brief `round6/yards.md` |
| houses: every house that has a photograph is designed with that photograph open (the person said so twice); kinds of windows of offices 1957 to 1990, panel blocks | running: first the tools, then seven designers | `round6_houses.js`, brief `round6/houses.md` (the box at its top) |
| readings of houses in words | done: all 1,768 houses, 80 of them read twice; the 23 estates are being read | `readings/README.md` |
| street life (jam at Oktogon, number of people, leaning trees, shadows beyond 1.3 km) | running; the jam is down from 449 to 65 stuck cars in the measured crossings | `round6b.js`, brief `round6/street.md` |
| checks (long rides, tasks, pages, tablet, views of the whole city) | running, three checkers | `round6_checks.js`, brief `round6/checks.md` |

(Paths from `docs/handover/`.)

Next steps, in this order:

1. Done: the base is online as version 6.
2. When four or so helpers have finished: start `docs/handover/round6c.js`, about nine helpers at a time.
3. Join the branches (`round6b-...`), copy the models of the helpers to `web/data/landmarks`, pack the city a second time. Work in a copy of the build: the private builds of the helpers lie on top of `/home/user/budapest-build`, which must not change while they are mounted.
4. Tests, a look with fresh eyes at tier low, publish, bring `handover/issues.md` and the record (`another_city/`) up to date.

Programs of the lead for this (scratch folder, `r6b/lead/`): `chain.sh` (packing with a log), `datatests.sh` (31 tests that read the packed city), `views_base.json` (73 views), `who.py` (what each helper does), `prio.sh` (start something with precedence over the helpers).

### If the container is gone

Nothing of the work is lost, but the data have to be made again: fetch the sources with the scripts in `pipeline/` (8 GB), export every landmark model again from `pipeline/landmarks/*.py`, make the objects, the ground and the houses, then `pack_all.sh`. The packed files of version 5.1 can also be read back from the published page. The photographs that were used for looking are not kept anywhere; their titles stand in `docs/sources/`.

### Faults that are known and still open

`handover/issues.md`, and the lists "OPEN" at the end of each report in `handover/reports/round6_*.txt`. Not before somebody asks for it: another layer of things for other times (`ERAS.md`) and new game mechanics.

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
