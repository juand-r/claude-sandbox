# Where the work stands

Stopped on 23 December 2026 at about 07:00 UTC, after 8 of the 24 hours, because the person who ordered it was running low on tokens. All agents were
stopped in the middle of their work.

There is no release yet. Nobody can play the game from a link. It runs from a checkout only where the packed data lie (see below).

## On the main line (branch claude/gallant-galileo-egxsnh)

Renderer, city data, house walls with all 97 pieces of house fronts, sky and weather, pencil look, Pamacs, skating, the Meszelo, sound, 13 districts with
39 tasks and the last run. The unit tests passed in parts as each piece was merged. They have not been run once all together on the last commit.

## Finished or nearly finished, not merged

`docs/handover/unmerged.bundle` holds four branches. Get them with
`git fetch explorations/budapest-skate/docs/handover/unmerged.bundle 'refs/heads/*:refs/heads/*'`.

| Branch | What | Merging into the main line |
|---|---|---|
| part-trees | trees, grass, parks | no conflicts by `git merge-tree`; its last report was never written |
| part-interface | menus, map, settings, touch, gamepad, loading screen | together with lead-packs |
| lead-packs | contains part-interface; packs the 1,700 files of the city into about 380 for hosting | conflicts in features.js, main.js, renderer.js, landmarks.js |
| part-lines | fences, railings, hedges | 1 conflicts; work in progress |

`docs/handover/feat.py` resolves the usual conflict in features.js.

## Not finished

- Life of the street: models of 157 props and 77 vehicles exist. Wires, shop names, moving trams, traffic and people were not started. Brief: `handover/street.js`.
- Landmarks: 111 model files exist. Groups 2, 4, 5, 6 and 8 were reported finished. Groups 1, 3 and 9 were being improved. Groups 7 and 10 to 14
  had no independent critique yet, and some of their files were being exported when everything stopped. Brief: `handover/landmarks2.js`.
- Heights: the repair of Clark Adam ter, Hess Andras ter, the waves in streets and the hilltops is in `pipeline/terrain*.py`. Its result was only in the
  staging folder and was not installed or checked. After it the whole city has to be packed again (README, steps 9 to 12, and `pack_game.py`).
  `buildings_walls.py` has run with the new rule for walls beside landmarks, but `pack_buildings.py` has not run since.
- The review rounds had not begun. The briefs for ten areas are ready: `handover/round1.js` with `handover/round1_args.py`.
- Publishing: the private artifact named "Loading test" holds an incomplete test, not the game.

## Known faults

The list is `docs/handover/issues.md`. The most visible one: asphalt in the shade is navy blue (47, 58, 77 on the screen). Raising GREY_SHADE in
`render/sky.js` from 0.3 to 0.65 changed it only to 49, 57, 74, so the cause lies elsewhere and is not known. The change was taken back; the message
of commit f6ee0389, which says that it worked, is wrong.

Not known: the speed on a real graphics card (only a software renderer was available), and how the game sounds (nobody has listened to it).

## Data that are not in git

`web/data/` and the packed city are ignored by git. They were handed over as `budapest-data.zip` (245 MB, 1,948 files). Unpack it in the top folder of the
repository; everything lands in `explorations/budapest-skate/web/data/`. This was tried with a fresh clone: the game starts without a missing file.

    cd explorations/budapest-skate
    node tools/serve.mjs 8080        # then open http://localhost:8080/

There are no menus on the main line, so the game opens in the free mode, above the roofs. To skate, type this into the console of the browser:

    game.mode = 'play'; game.paint.reset(); game.skate.place(1935, -1004, 3.927)

W A S D or the arrows steer, Space jumps (docs/SKATING.md has the rest).

Not in the zip: the raw sources (6.4 GB) and the results between the steps (6.8 GB). They are needed only to change the city itself, for example to install
the repaired heights. The scripts in `pipeline/` fetch and make them again, which takes several hours.
