# What is still open

As of 26 December 2026, after the fifth round of repairs. Only open things stand here; a solved entry is deleted, and git keeps it. Each entry has a place and a cause.
A place is written as for `node tools/shot.mjs`: `--at x,+height above the ground,z --look compass direction,up`; "local" means the frame of the landmark (x right, y into the depth, front at -y).
Entries marked (wish) are things that the real place has and the game does not.

## Ground, streets and bridges
- **Other ramps**: 368 pieces of 4 m on the decks of bridges are steeper than 20 percent: 142 stairs, 128 on footpaths, 83 on streets and service ways, 15 on rails and cycle ways (882 before the gangways of the landing stages stopped being decks). The worst street is Ráday Gedeon utca, far in the east (`--at 11707,+2,5006`, 58 percent): the bridge is 9 m long and the ground beside it lies 3.6 m lower. The others follow the ground under their ends. Measured on `decks.pkl` every 4 m along the ways.
- **Megyeri Bridge**: only its western end (x 2659 to 3072) lies in the packed city; the pylons would stand in the regions 3,11 and 4,11, which are not packed. No landmark model.
- **Pavements beside slopes rise and fall by up to 1 m**: `--at 560,+2,990 --look 280,5` (Szent Gellért rakpart); also x 1248, z 1258 and x -84, z 328. Cause: the exact strips level the roadway only, the pavement follows the 8 m grid of the terrain. Four attempts with wider or separate strips made new waves elsewhere (report `round1_land.txt`).
- **Foot of the stairs of Verejték utca, Gellért Hill**: `--at 846,+3,1524 --look 312,0`. The stairs end 4 m above Kelenhegyi út, and the short path from there to the street is a bank of rock with a slope of 52 percent. Cause: the map gives a path of 7 m there, the terrain falls 3.9 m on it. One can slide down. A count over all 3,475 flights of the map shows seven more that end more than 1 m above a street or pavement within 12 m: `-379,-511`, `-98,237`, `-4251,1910`, `-639,-197`, `-1009,-631`, `108,297`, `57,268`. To do for these eight: go on with the steps down to the edge of the street (lengthen `line` and `count` in `part["steps"]`).
- **Walls whose height nobody has checked**: they have a height in the map, or are ruins, and stand more than 1.3 m above the ground on both sides: the civil amphitheatre of Aquincum (x 547 to 626, z -7704 to -7779, 6 m), the ruins of the Dominican convent on Margaret Island (x 788 to 882, z -3410 to -3509), the castle wall at -218,-219 (5 m), and iron fences of 3 to 5 m at 1588,-4524; 4123,-1250; 3953,-1115; -1000,-1317; -1504,-258. `python pipeline/walls_check.py` lists them. A photograph of each has to decide.
- **Quays**: the edge of the bank has no wall in the bays of Lágymányos (x 1600 to 1860, z 3240 to 3750). The landing stage at 2814,7241 has its land end 5 m before a house. The footbridge w595902334 (686,-2315) ends in the river without a pontoon and is left out.
- **Quay below the Liberty Bridge, Buda**: `--at 1003,+2,1478 --look 335,6`. The cobbled bank to the right of the road rises from 100.3 m at the road to 101.4 to 101.8 m at the edge of the water. Cause: the terrain lies at the height of the road only as far as the road is wide; beyond it the smooth surface counts, which slopes from the upper quay (106.5 m) to the river (93 m) and passes through that height. `terrain_level.py` does not see it, because the ridge runs on into the upper quay and is no closed mound.
  To do: `terrain_beside.reach()` counts cobbles as carriageway and gives no width to a carriageway without an end within 6 m. Between a street and the river (`ground_slopes.shore()`) paved ground should get the height of the street up to the edge; then all steps from `terrain_strips.py` on have to run again, and `terrain_check.py` must show no new waves.
- **Plaza of the Athletics Centre**: `--at 2120,+8,3990 --look 43,-5`. The paving runs in waves. Cause: the 8 m grid again; the model levels only the strip beside its walls.
- **Ground before the Hotel Gellért**: `--at 960.3,+1.7,1561 --look 242,2`. Bare brown earth with one narrow path. Cause: the map gives it as bare earth (class `dirt` in `ground.pkl`), perhaps because of the building works at the hotel. Older photographs show paving and flower beds.
- **Yard of the riding hall**: `--at -240,+30,190 --look 120,-35`. Faint pale patches. Cause not looked for.
- **Edge of the city**: `--at 3771,+1.7,-6934` (Újpest-központ). Wide bare roads. 468 stops of the timetable lie in packed regions, but outside the area for which street things were made. Cause: the `objects_*` steps cut to `common.core()` (230 km2) through `objects_osm.playable()`; the packed regions cover 291.5 km2.
- Pads end in a bank of 3 m (`packlib.Terrain.SLOPE`), so models on slopes lay rows of narrow pads (`shared_palace.graded`, `shared_ground.py`, `shared_group2.meet`). A width for each pad would do the same with one entry.
  Two models that lie beside each other must agree on one surface, as `shared_sandor_square.py` does; otherwise a dyke stands between them.

## Landmarks: what one sees
- **Fence of the Castle Garden Bazaar** (150 m2) is marked `k.nocollide()`: one sees it and skates through it. Decide whether that is wanted.
- Models that take the ground at their origin when `ground=` is missing in `kit.export` move when the terrain changes; `promenade_hotels` stands 0.23 m too high because of that. Export it in full when it changes next.
- `k.wall()` fills an opening with an unknown `fill` with the material of the wall, without a word. `k.fence` has faces that lie in each other at levels 1 and 2. `k.statue` leaves some triangles without a surface. None of these shows in the pictures.

## Landmarks: what stops the skater

## Houses
- **House 476 of region -1,0**, near x -481, z -578: seven shop fronts and one door are up to 4.4 m off the pavement. Cause: the ground before this one long wall rises and falls, and a wall record holds a straight line only.
- **Single houses that the pieces cannot show**: Andrássy út 63-65, József Attila utca 22, Ganz utca, Lajos utca 160-162, Országház utca 5, Mester utca 22. There are no pieces for blue tiles in a grid of stone, white fins, or giant pilasters in a second colour.
- **Style of a house**: where the map says nothing, a rule guesses it from use, height, year and quarter. On 156 houses that were compared with photographs and not used for the rule it is right in 54.5 percent (`tests/buildings_style_test.py`). About half of the unread houses may therefore have the wrong style.
- **Offices of 1957 to 1990** all have the same window. **Panel blocks** have their colour only on the parapets, not on whole columns or top storeys as some have.
- On Castle Hill a camera at `-300,+2,250` stands inside house w250264259 and sees window frames in the air. That is no fault of the house: walls have one side only, and a player cannot get there.

## Traffic, people and things in the street
- **Line 112 after 22 h**: eight runs are hidden, because the timetable gives them no way between Keleti and Bosnyák tér.
- **Buses near an oncoming lane**: on 0.57 km of 274 km they are nearer than 1.5 m. Cause: streets with parked cars and buses in both directions. List these places from the packed lanes and leave out parked cars on one side.
- **100E beside line 9**: x 1170, z 90, at 8 h, for about 9 s. Two stops lie next to each other.
- **People in ordinary streets** may be too many: at 37 places with a photograph the game shows two to three times as many. Photographs of houses are often taken when nobody passes, so this proves little; nothing was changed.
- **Trees** all stand exactly upright. The bright trees in Pozsonyi út are pagoda trees in the data; whether that is right is open.
- Signs for priority roads are missing: no source for them was found.

- **Traffic jam at Oktogon**: `--at 1777,+1.7,-801 --look 235,0` at 17 h. In five minutes 0 to 36 of 140 cars get stuck for more than two minutes west of the crossing, depending on the seed, with the old and with the new street data (seeds 5, 15, 25, 35: old 0, 17, 12, 20; new 36, 5, 25, 2). `tests/traffic.test.mjs` allows 16 and tries one seed only. Cause not looked for; probably cars that enter the crossing although the way out is full.

## Light and picture
- **Flicker while moving**: wires, railings and ghosts behind the skater were never judged on a machine with a graphics chip.
- **Shadows** end about 1300 m from the eye; one sees it from Gellért Hill in the evening.
- **Gold of the floodlight** is a little paler than on photographs, and the statues of the Opera are too dark at night.

## Speed and size
- **Textures** take 346 MB at tier high in a window of 1920x1080; the budget is 350. In a window of 2560x1440 it would be about 60 MB more, computed and not measured. The numbers of `shot.mjs` and `count.mjs` are no measure, because the software renderer does not pack textures: use `tools/textures.mjs --query compress=1`.
- **High views** are slightly above 2 million triangles: `--at 560,255,1230 --look 345,-8` 2.02, above the castle 2.33; before the Basilica in the evening slightly above 2 as well. Cause: regions have no coarser level, and the boxes of the far city have ten triangles each.
- **Until one stands in the city** about 35 MB are loaded (the title needs 7.6). Only smaller files or a smaller radius of detailed regions would help.
- **Main thread** above 5 ms in the software renderer: many small parts, transit and traffic first. Measure on a real computer before doing anything.
- **Memory of the headless browser** grows by about 7 MB a second in `tests/play_ride.mjs`. Play ten minutes in a real Chrome with its task manager open to see whether the game does it.

## Game and tests
- **On the sloping walls of the castle** the picture jumps by up to half a metre while he climbs (x 12.6, height 134, z 392). Cause: he is set anew onto each facet of the wall (`skate_wall.js`).
- **Traces of the long rides**: in about 19 hours at the landmarks (two seeds) the robots still meet 22 shifts of 0.3 m and more, ten moments without a floor below them, five frames above the highest speed and one below the ground. Three of the ten are at one place in the Széchenyi Bath, 3182.5, -2298.1: look for the hole there first.
- **Letters of 150 percent on an upright phone** (390x844): the Reset button lies 18 px over the hints while a task has four lines (`ui.css`, `.slim`).
- **Long tests** (`ROBOT_MINUTES=20 ROBOT_LANDMARKS=all DATA_DIR=<packed city> node --test tests/skate_robot.test.mjs`, `tests/enemy_city.test.mjs`, `tests/*.page.mjs`) have to run again on every release.
- `pipeline/facades_ref/build_json.py` (line 15) and `build_md.py` (line 79) write to a fixed path in the main checkout.
- Scripts of landmarks that sort their file after the export (`shared_group8.py` and those that import `publish` from it) rewrite whatever path `kit.export` returns. A script of your own that replaces `kit.export` must return its own path.

## Wishes
- Opera: entrance of the M1 (local y -66, x -6.6 to 3.4) and bollards.
- Szilágyi Dezső tér: low wall and grass bank to the quay road.
- Szent István tér: ornamental paving. Vigadó tér and the promenade: more of the planters, firs and double-armed lamps.
- Gellért Hill: bushes on the cliffs behind the Rudas Bath and beside the waterfall.
- Fisherman's Bastion: a thin bright gap in the floor between the arch at the top of the southern stairs and the square (seen in the trailer at 7 s, looking south from the arch). Not repaired.
