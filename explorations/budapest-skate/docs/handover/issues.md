# What is still open

As of 26 December 2026, after the fifth round of repairs. Only open things stand here; a solved entry is deleted, and git keeps it. Each entry has a place and a cause.
A place is written as for `node tools/shot.mjs`: `--at x,+height above the ground,z --look compass direction,up`; "local" means the frame of the landmark (x right, y into the depth, front at -y).
Entries marked (wish) are things that the real place has and the game does not.

## Ground, streets and bridges
- **Steep ramps**: 349 pieces of 4 m on the decks of bridges are steeper than 20 percent (886 in version 5): 142 stairs, 108 on footpaths, 83 on streets and service ways, 16 on rails and cycle ways. Ráday Gedeon utca is no longer among them. The worst are service ways near x -5066, z 1729 (38 percent), Nyár utca (-5768,-7148, 31 percent), a street at 3651,-2432 (29) and Ferdinánd híd (1620,-1760, 28). They follow the ground under their ends. Measured on `decks.pkl` every 4 m along the ways.
- **Megyeri Bridge**: only its western end (x 2659 to 3072) lies in the packed city; the pylons would stand in the regions 3,11 and 4,11, which are not packed. No landmark model.
- **Pavements beside slopes**: `terrain_paved.py` evens them out. Of 5,588 waves higher than 12 cm in the eleven regions that were measured 4,750 are left. Places where one still sees them: Carl Lutz rakpart (`--at 676.2,+1.7,-2202.8 --look 207,-8`), where the bank of the upper quay reaches over the pavement, because the map has no wall there; the metro entrance at Deák tér (`--at 1130.4,+1.7,20.7 --look 316,-8`), a mound beside the stairs; Hunyadi János út (`--at -338.7,+1.7,-393.9 --look 185,-8`), a dip of 0.7 m where a path to the stairs leaves the pavement, because `terrain_roads.py` lets the path fall from the middle line of the street on (the same at the stairs into the river at 152,125: their head lies 1.3 m below the quay); Jane Haining rakpart (`--at 524.2,+1.7,33.9 --look 158,-8`), a bank of rock between tram and road.
- **Repaired on branch round6b-outer, needs the ground of the whole city**: black sheets on the roadway of all sloping bridges (undersides, 13,171 of 33,744 corners wrong; Kvassay híd, `--at 2414,+1.7,4118 --look 10,-4`); the heaps of stone between the two levels of the quays (`bank_walls.py`); cars that lean beside a bank (`pack_traffic.py`); parked cars on a lawn behind a kerb (Clark Ádám tér, `--at 104.8,+1.7,143.5 --look 20,-5`) and benches with people that hang on a wall (`--at -56.8,+1.7,-17.6 --look 300,-4`) (`pack_props.py`).
- **Repaired patches of asphalt have a toothed edge near the camera** at tier low (Szabó Ilonka utca, `--at -395.6,+1.7,-709.1 --look 340,3`), and they are darker near by than far away: `marks.js` draws the edge sharp at half of full cover, but a patch has a cover of 0.62 only.
- **Edges of tram rails in curves look like a zip** at tier low (Móricz Zsigmond körtér, `--at 560,+1.7,2230 --look 215,3`), and **white lines on bridges have waves** (Ferdinánd híd, `--at 1646.6,+1.7,-1784.1 --look 318,3`). For these and for the patches there is a change of `marks.js` that compiles but was never seen in a picture: `docs/handover/round6/marks_unproven.patch`. Its part for lines on bridges probably cures little: by the arithmetic the old rule is wrong only where hardly any paint lies.
- **A street runs through a house**: Lehel utca, 2080,-2736 (12 places of lanes), also -866,-7793 and -5401,1331.
- **Stairs of Verejték utca, Gellért Hill**: `--at 846,+3,1524 --look 312,0`. They begin at the kerb now, but on their upper right half the ground stands above the steps, as a heap of stone.
- **Walls whose height nobody has checked**: they have a height in the map, or are ruins, and stand more than 1.3 m above the ground on both sides: the civil amphitheatre of Aquincum (x 547 to 626, z -7704 to -7779, 6 m), the ruins of the Dominican convent on Margaret Island (x 788 to 882, z -3410 to -3509), the castle wall at -218,-219 (5 m), and iron fences of 3 to 5 m at 1588,-4524; 4123,-1250; 3953,-1115; -1000,-1317; -1504,-258. `python pipeline/walls_check.py` lists them. A photograph of each has to decide.
- **Quays**: the edge of the bank has no wall in the bays of Lágymányos (x 1600 to 1860, z 3240 to 3750): they are natural banks, and their edge runs unevenly between 95 and 103.4 m. The landing stage at 2814,7241 has its land end 5 m before a house. The footbridge w595902334 (686,-2315) ends in the river without a pontoon and is left out.
- **Ground before the Hotel Gellért**: `--at 960.3,+1.7,1561 --look 242,2`. Bare brown earth with one narrow path. Cause: the map gives it as bare earth (class `dirt` in `ground.pkl`), perhaps because of the building works at the hotel. Older photographs show paving and flower beds.
- **Yard of the riding hall**: `--at -240,+30,190 --look 120,-35`. Faint pale patches. Cause not looked for.
- **Edge of the city**: `--at 3771,+1.7,-6934` (Újpest-központ). Wide bare roads. 468 stops of the timetable lie in packed regions, but outside the area for which street things were made. Cause: the `objects_*` steps cut to `common.core()` (230 km2) through `objects_osm.playable()`; the packed regions cover 291.5 km2.
- Pads end in a bank of 3 m (`packlib.Terrain.SLOPE`), so models on slopes lay rows of narrow pads (`shared_palace.graded`, `shared_ground.py`, `shared_group2.meet`). A width for each pad would do the same with one entry.
  Two models that lie beside each other must agree on one surface, as `shared_sandor_square.py` does; otherwise a dyke stands between them.

## Landmarks: what one sees
- **Details that are still missing in the new designs** (the person who ordered the game, 28 December, about the pictures they had been sent; their example was the last building in the picture of the Hotel Astoria). The picture is
  `--at 1489.6,+1.7,368.9 --look 198.5,14.9 --fov 46 --hour 13 --day 172`. Put beside photographs of 2023, 2024 and 2025 (makers in `../sources/known_city.md`), this is missing. It is not certain which of the houses the person meant, so repair all of them:
  - Hotel Astoria (`hotel_astoria`, w241524013): the big letters DANUBIUS HOTEL ASTORIA on their iron frame on the corner of the roof; the white frames of the windows (in the game the windows are dark holes); joints and lively light and dark patches of the
    yellow-brown stone (in the game one flat dark grey-brown); depth of the pilasters, ledges and carved fields under the windows; the letters over the canopy, the flags, and the lit shop fronts in the arcade with their gold letters.
  - The house at the right edge, Károly körút 2 (w228693186, no model of its own): in the game a bare grey wall. By its place it is the pink house with rich white stucco, wrought-iron balconies, a bay window, arcades of pale stone and a small dome on the corner
    (that it is this house is inferred from the place). It needs a model of its own.
  - Left of the hotel, Múzeum körút 1/b (w241524022): in the game a plain front of about 1930; in the photographs a front of blue-green glass between pale strips with a terrace on the roof. Beside it Múzeum körút 3 (r3257753) with its mansard roof.
  - On the crossing: tall lamps with five arms and railings round the stairs to the underpass, where the game has lanterns and masts of iron lattice.
  - Then the same for the other pictures that were sent (Operetta Theatre, Kádár étkezde, Gerbeaud) and for all 35 new models **with their direct neighbours**: photograph beside picture from the same place, a list of what is missing, the worst first. A
    fine model beside bare houses looks unfinished as a whole.
- **Fence of the Castle Garden Bazaar** (150 m2) is marked `k.nocollide()`: one sees it and skates through it. Decide whether that is wanted.
- Models that take the ground at their origin when `ground=` is missing in `kit.export` move when the terrain changes; `promenade_hotels` stands 0.23 m too high because of that. Export it in full when it changes next.
- `k.wall()` fills an opening with an unknown `fill` with the material of the wall, without a word. `k.fence` has faces that lie in each other at levels 1 and 2. `k.statue` leaves some triangles without a surface. None of these shows in the pictures.

- **Joints that are not drawn**: the pattern `panes` works only on materials of the kind `window` (`web/src/world/models.js:133`); on others the shader leaves it out without a word. Six models use it for joints or door panels: `arpad_bridge.py:261`, `balna.py:65`, `bme_main.py:54`, `elisabeth_bridge.py:72`, `great_market_hall.py:76`, and `faluhaz.py:33`, where the joints between all panels of the long block are missing. Either the shader draws it on all materials, or these models take another pattern.
- **Front of the Körszálló**: `docs/landmarks.json` and `pipeline/landmarks_ref/sites.py:89` say 108.4 degrees, the model stands at 198.4 (`korszallo.py:27`). Compare with a photograph and correct the wrong one.

## Landmarks: what stops the skater

## Houses
- **House 476 of region -1,0**, near x -481, z -578: seven shop fronts and one door are up to 4.4 m off the pavement. Cause: the ground before this one long wall rises and falls, and a wall record holds a straight line only.
- **Single houses that the pieces cannot show**: Andrássy út 63-65, József Attila utca 22, Ganz utca, Lajos utca 160-162, Országház utca 5, Mester utca 22. There are no pieces for blue tiles in a grid of stone, white fins, or giant pilasters in a second colour.
- **Style of a house**: where the map says nothing, a rule guesses it from use, height, year and quarter. On 156 houses that were compared with photographs and not used for the rule it is right in 54.5 percent (`docs/sources/buildings.md`, end; the scripts of this measurement are in `docs/another_city/scripts/style_test/`). About half of the unread houses may therefore have the wrong style.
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
- **Shadows** end about 1300 m from the eye; one sees it from Gellért Hill in the evening. Cause: `web/src/render/renderer.js:168` asks for `g.cityReady`, which nothing sets, so the map of the whole city is never drawn. Set it when the far city is loaded, with a map of 2048 at most, or the budget of textures breaks.
- **Towers above 127.5 m** are cut in the distance and in the far shadows: one byte of half metres in `pipeline/pack_far.py:124`. In Budapest this cuts three things: two chimneys of a heating plant (203 and 142 m, way 462163803) and the radio tower in Száva utca (153.5 m, way 188139144). A city with towers needs a unit of 1 m or a second byte, and the same change in `web/src/world/far.js`.
- **Gold of the floodlight** is a little paler than on photographs, and the statues of the Opera are too dark at night.

## Speed and size
- **Textures** take 346 MB at tier high in a window of 1920x1080; the budget is 350. In a window of 2560x1440 it would be about 60 MB more, computed and not measured. The numbers of `shot.mjs` and `count.mjs` are no measure, because the software renderer does not pack textures: use `tools/memory.mjs --query compress=bc` (a computer) or `compress=etc` (a tablet).
- **High views** are slightly above 2 million triangles: `--at 560,255,1230 --look 345,-8` 2.02, above the castle 2.33; before the Basilica in the evening slightly above 2 as well. Cause: regions have no coarser level, and the boxes of the far city have ten triangles each.
- **Until one stands in the city** about 35 MB are loaded (the title needs 7.6). Only smaller files or a smaller radius of detailed regions would help.
- **Main thread** above 5 ms in the software renderer: many small parts, transit and traffic first. Measure on a real computer before doing anything.
- **Memory of the headless browser** grew by about 7 MB a second in `tests/play_ride.mjs`. Settled: the headless browser does it by itself as soon as a page has caught the mouse, also with an empty page (`tests/mouse_leak.mjs`). `heldMouse()` in `tools/shot.mjs` avoids it.

## Game and tests
- **On the sloping walls of the castle** the picture jumps by up to half a metre while he climbs (x 12.6, height 134, z 392). Cause: he is set anew onto each facet of the wall (`skate_wall.js`).
- **Traces of the long rides**: in about 19 hours at the landmarks (two seeds) the robots still meet 22 shifts of 0.3 m and more, ten moments without a floor below them, five frames above the highest speed and one below the ground. Three of the ten were at one place in the Széchenyi Bath, 3182.5, -2298.1: no hole, he had been set down on a strip of ground under its wall (closed on 2 January, docs/SKATING.md).
- **Letters of 150 percent on an upright phone** (390x844): the Reset button lies 18 px over the hints while a task has four lines (`ui.css`, `.slim`).
- **Long tests** (`ROBOT_MINUTES=20 ROBOT_LANDMARKS=all DATA_DIR=<packed city> node --test tests/skate_robot.test.mjs`, `tests/enemy_city.test.mjs`, `tests/*.page.mjs`) have to run again on every release.
- `pipeline/facades_ref/build_json.py` (line 15) and `build_md.py` (line 79) write to a fixed path in the main checkout.
- Scripts of landmarks that sort their file after the export (`shared_group8.py` and those that import `publish` from it) rewrite whatever path `kit.export` returns. A script of your own that replaces `kit.export` must return its own path.

- **Order of the steps**: `pipeline/pack_walks.py:125` (step 25) reads a file that step 34 writes; on a machine where it is missing, run `pack_map.py` once before `pack_all.sh`. `pipeline/packlib.py:112-115` goes on without a message when files of heights are missing.

## Licences and data
- **Address of the programs in the credits**: the licence of the map asks that everybody can get the data made from it or the way they were made (`docs/another_city/03_data.md`, section 6.4). The repository is public, but its address contains the name of an account: ask the person before it is printed in the game.
- **Credits for version 6**: the aerial photograph of 2016 (Lechner Knowledge Center, CC BY 4.0) as soon as roofs or yards read from it are in the game. Look at `web/src/ui/credits.js`.
- **Names on street plates** are missing in six of the 23 districts, all in the outer area: `districts.pkl` was made from a cut that was too small (`pipeline/objects_names.py:245`). `docs/another_city/scripts/districts.py` makes all 23; the names of the streets have to be computed again afterwards.

## For another city: what goes wrong without a word
These do no harm in Budapest. `docs/another_city/` says what to do about each.
- `pipeline/pack_streets.py:161` turns the points of the streets for the map into 16-bit numbers without a check; beyond 16.4 km from the origin they are wrong.
- `plain()` in `pipeline/objects_species.py:115` makes names in other scripts empty and drops the German sharp s; every list by street name then fails.
- `pipeline/transit_gtfs.py` (lines 15 and 58 to 60) knows only four kinds of routes and only services that stand in `calendar_dates.txt`; everything else is left out.
- `web/src/world/names_text.js:51`: `toUpperCase()` writes the Turkish i wrongly.
- `pipeline/props/small.py:221`: the model `bin_plastic` is missing in `prop_kinds.py` and therefore never appears, in Budapest as well.

## Wishes
- Opera: entrance of the M1 (local y -66, x -6.6 to 3.4) and bollards.
- Szilágyi Dezső tér: low wall and grass bank to the quay road.
- Szent István tér: ornamental paving. Vigadó tér and the promenade: more of the planters, firs and double-armed lamps.
- Gellért Hill: bushes on the cliffs behind the Rudas Bath and beside the waterfall.
