# What is still open

As of 26 December 2026, after the third round of repairs. Only open things stand here; a solved entry is deleted, and git keeps it. Each entry has a place and a cause.
A place is written as for `node tools/shot.mjs`: `--at x,+height above the ground,z --look compass direction,up`; "local" means the frame of the landmark (x right, y into the depth, front at -y).
Entries marked (wish) are things that the real place has and the game does not.

## Ground, streets and bridges
- **Flórián tér, flyover to the Árpád Bridge**: `--at 107,+2,-4728`. The flyover (w335395340) falls from 110.4 to 106.7 m within 12 m, a ramp of about 50 percent. Cause: `decks.solve` gives ways of one bridge that lie nearer than `BESIDE` = 9 m the same height, and the ramp w27834047 begins on the ground 3 m beside the flyover, so it pulls the flyover down. The heights are baked into `landmarks/arpad_bridge.py` (`graph()`, `lines()`).
  To do: do not couple a way with the part of another one that comes down to the ground; let the first 30 m of w27834047 be ground and not deck, because both lie within one outline and the ground step knows one height for each point; then export the model in full and run the ground steps from `decks.py`.
  Tried on 26 December: leaving out the coupling for points whose distance to a ground end differs by more than 20 m takes away the steep piece of the flyover and the one of the round ramp (pieces of 4 m steeper than 20 percent in the whole city 484 to 463), but the ramp beside the flyover then gets waves of up to 2 m, because one grid of 8 m holds both. So both changes are needed together.
- **Árpád Bridge, round ramp on Margaret Island**: `--at 1026,+2,-4428`. Way w27833777 climbs 69 percent for some metres where it goes under the bridge. Same cause: one height for each point, where two are needed.
- **Other ramps**: 343 pieces of 4 m on the decks of bridges are steeper than 20 percent. The worst that are not stairs: w998382257 (42 percent) and the Megyeri Bridge (49 percent). Found by measuring `decks.pkl`; cause not looked for one by one.
- **Pavements beside slopes rise and fall by up to 1 m**: `--at 560,+2,990 --look 280,5` (Szent Gellért rakpart); also x 1248, z 1258 and x -84, z 328. Cause: the exact strips level the roadway only, the pavement follows the 8 m grid of the terrain. Four attempts with wider or separate strips made new waves elsewhere (report `round1_land.txt`).
- **Quay below the Liberty Bridge, Buda**: `--at 1003,+2,1478 --look 335,6`. The cobbled bank to the right of the road is hilly. Cause: the terrain of the bank has only the 8 m grid.
- **Plaza of the Athletics Centre**: `--at 2120,+8,3990 --look 43,-5`. The paving runs in waves. Cause: the 8 m grid again; the model levels only the strip beside its walls.
- **Ground before the Hotel Gellért**: `--at 960.3,+1.7,1561 --look 242,2`. Bare brown earth with one narrow path. Cause: the map gives it as bare earth (class `dirt` in `ground.pkl`), perhaps because of the building works at the hotel. Older photographs show paving and flower beds.
- **Yard of the riding hall**: `--at -240,+30,190 --look 120,-35`. Faint pale patches. Cause not looked for.
- **Edge of the city**: `--at 3771,+1.7,-6934` (Újpest-központ). Wide bare roads. 468 stops of the timetable lie in packed regions, but outside the area for which street things were made. Cause: the `objects_*` steps cut to `common.core()` (230 km2) through `objects_osm.playable()`; the packed regions cover 291.5 km2.
- Pads end in a bank of 3 m (`packlib.Terrain.SLOPE`), so models on slopes lay rows of narrow pads (`shared_palace.graded`, `shared_ground.py`, `shared_group2.meet`). A width for each pad would do the same with one entry.
  Two models that lie beside each other must agree on one surface, as `shared_sandor_square.py` does; otherwise a dyke stands between them.

## Landmarks: what one sees
- **Buda Castle, way from the Lion Court to the river**: ends at a wall at local y = -56.4. Found when the collision meshes were mended; cause not looked for.
- **Southern railway bridge** changes its colour about 900 m away. Cause: its open lattice is a closed sheet at level 2. It needs a pattern with holes there.
- **Fence of the Castle Garden Bazaar** (150 m2) is marked `k.nocollide()`: one sees it and skates through it. Decide whether that is wanted.
- Models that take the ground at their origin when `ground=` is missing in `kit.export` move when the terrain changes; `promenade_hotels` stands 0.23 m too high because of that. Export it in full when it changes next.
- `k.wall()` fills an opening with an unknown `fill` with the material of the wall, without a word. `k.fence` has faces that lie in each other at levels 1 and 2. `k.statue` leaves some triangles without a surface. None of these shows in the pictures.

## Landmarks: what stops the skater
- **Gellért Monument, upper grotto**: local (1.3, -19.5) to (1.3, -18). The collision mesh has no floor, so one falls through it from the bridge. The drawing has its floor now; the mesh needs a full export or `mend_landmark.py`.
- **Buda Castle, terrace**: x -17, z 197, 149 m above the sea. A slot 1.6 m high under the terrace in which a skater can get stuck; `tests/skate_robot.test.mjs` fails there. Close it with a wall.

## Houses
- **House 476 of region -1,0**, near x -481, z -578: seven shop fronts and one door are up to 4.4 m off the pavement. Cause: the ground before this one long wall rises and falls, and a wall record holds a straight line only.
- **28 shelters of stops** are drawn as small sheds with four walls. Cause: the map calls them `building=yes`, so nothing says that they are shelters.
- **Single houses that the pieces cannot show**: Andrássy út 63-65, József Attila utca 22, Ganz utca, Lajos utca 160-162, Országház utca 5, Mester utca 22. There are no pieces for blue tiles in a grid of stone, white fins, or giant pilasters in a second colour.
- **Goods in shop windows** look flat from less than a metre: `--at 1642.5,+1.6,-396.5 --look 110,-3`. They are flat shapes in the shader, 40 cm behind the glass.
- On Castle Hill a camera at `-300,+2,250` stands inside house w250264259 and sees window frames in the air. That is no fault of the house: walls have one side only, and a player cannot get there.

## Traffic, people and things in the street
- **Line 112 after 22 h**: eight runs are hidden, because the timetable gives them no way between Keleti and Bosnyák tér.
- **Buses near an oncoming lane**: on 0.57 km of 274 km they are nearer than 1.5 m. Cause: streets with parked cars and buses in both directions. List these places from the packed lanes and leave out parked cars on one side.
- **100E beside line 9**: x 1170, z 90, at 8 h, for about 9 s. Two stops lie next to each other.
- **Telephone boxes** look like empty frames, because the game has no clear glass for small things (`pipeline/props/small.py`, `phone_box`).
- Signs for priority roads are missing: no source for them was found.

- **Traffic jam at Oktogon**: `--at 1777,+1.7,-801 --look 235,0` at 17 h. In five minutes 0 to 36 of 140 cars get stuck for more than two minutes west of the crossing, depending on the seed, with the old and with the new street data (seeds 5, 15, 25, 35: old 0, 17, 12, 20; new 36, 5, 25, 2). `tests/traffic.test.mjs` allows 16 and tries one seed only. Cause not looked for; probably cars that enter the crossing although the way out is full.

## Light and picture
- **Flicker while moving**: wires, railings and ghosts behind the skater were never judged on a machine with a graphics chip.
- **No glass that one can look through** in small things, and no reflections of lamp heads.

## Speed and size
- **Textures** take 346 MB at tier high in a window of 1920x1080; the budget is 350. In a window of 2560x1440 it would be about 60 MB more, computed and not measured. The numbers of `shot.mjs` and `count.mjs` are no measure, because the software renderer does not pack textures: use `tools/textures.mjs --query compress=1`.
- **High views** are slightly above 2 million triangles: `--at 560,255,1230 --look 345,-8` 2.02, above the castle 2.33. Cause: regions have no coarser level, and the boxes of the far city have ten triangles each.
- **Until one stands in the city** about 35 MB are loaded (the title needs 7.6). Only smaller files or a smaller radius of detailed regions would help.
- **Main thread** above 5 ms in the software renderer: many small parts, transit and traffic first. Measure on a real computer before doing anything.
- **Memory of the headless browser** grows by about 7 MB a second in `tests/play_ride.mjs`. Play ten minutes in a real Chrome with its task manager open to see whether the game does it.

## Game and tests
- **Letters of 150 percent on an upright phone** (390x844): the Reset button lies 18 px over the hints while a task has four lines (`ui.css`, `.slim`).
- **Long tests** (`ROBOT_MINUTES=20 ROBOT_LANDMARKS=all DATA_DIR=<packed city> node --test tests/skate_robot.test.mjs`, `tests/enemy_city.test.mjs`, `tests/*.page.mjs`) have to run again on every release.
- `pipeline/facades_ref/build_json.py` (line 15) and `build_md.py` (line 79) write to a fixed path in the main checkout.
- Scripts of landmarks that sort their file after the export (`shared_group8.py` and those that import `publish` from it) rewrite whatever path `kit.export` returns. A script of your own that replaces `kit.export` must return its own path.

## Wishes
- Opera: entrance of the M1 (local y -66, x -6.6 to 3.4) and bollards.
- Szilágyi Dezső tér: low wall and grass bank to the quay road.
- Szent István tér: ornamental paving. Vigadó tér and the promenade: more of the planters, firs and double-armed lamps.
- Gellért Hill: bushes on the cliffs behind the Rudas Bath and beside the waterfall.
