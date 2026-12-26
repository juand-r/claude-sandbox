# Where the work stands

26 December 2026, 07:50 UTC. The work was paused on 23 December and went on in the night of 26 December.

## Published

Version 1 is on a private page of the person who ordered the game (artifact `aed863bc-e1df-4f79-95c8-87a353f4c18e`, title "Pamacs: skate through Budapest"). It has the whole city on
the repaired heights, skating, exploring, the Meszelo, 39 tasks and the last run. It has cars, but no trams, buses or people.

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

Life in the street is on the main line: wires, things on roofs, shop names, traffic, trams and buses, people. The review of the whole city (step 4) runs in six areas,
each on a branch `round1-<area>`; the lead merges them. Merged: houses, light, play, street (reports in `handover/reports/round1_*.txt`). Running since 11:00 UTC on
26 December: land, speed, and `round1-solids` (holes in the collision meshes of landmarks). `pipeline/pack_all.sh` packs everything in the right order.

Version 2 (26 December, 10:55 UTC) is made from commit "Limit for the rival of the cogwheel race"; the houses and streets of the review come with version 3.
Version 3 (26 December, 14:09 UTC, artifact version 1798294134-3a9b, 446 files, 221.8 MB) is made from commit 1dfca518: houses, streets, ground, trees and speed of the first round, white paper, shorter way back.
Not in it: solid railings (round1-solids) and the second round (round2-night, round2-shops, round2-start; brief in docs/handover/round2.js).

## Not known

- The speed on a real graphics card. Only a software renderer was available. Counted work is in docs/ENGINE.md.
- How the game sounds. Nobody has listened to it; the sounds were compared with recordings by measurement (docs/SOUND.md).

## Data that are not in git

`web/data/` and the packed city are ignored by git because of their size.

- `/home/user/budapest-raw` (6.4 GB): the sources, fetched by the scripts in `pipeline/`.
- `/home/user/budapest-build`: results between the steps. `web2/` holds the packed regions and landmarks that the game loads; `web/` is the same in an older format and can go
  when no worktree reads it any more.
- `web/data/`: everything else that the game loads, and the landmark models as the kit exports them.

They exist only in the container of this session and, packed, in the published version. On 23 December the data of that day were handed over as `budapest-data.zip`; its format is older than the code now.

## Long tests

First run on 26 December, between 12:20 and 12:35 UTC, on the packed city with the houses and streets of the review, before the ground, the speed and the collision meshes were merged:
four rides of 20 minutes by a robot, rides at all landmarks, the enemy in real streets (all pass); 40 of 40 tasks won by the robot; the five tests in the browser page pass
after two of them were corrected (mean error of the smallest tree pictures; what counts as a wall for the walker). To be repeated on the finished version.
