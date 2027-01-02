# What is still open in this record

Found by the second readers: documents 05 to 08 on 29 December 2026, README, 01 to 04 and 09 on 2 January 2027. The weights: "stops the work", "costs hours", "costs minutes". The heaviest stand first.

## 04, 3.1; 09, phases 1 and 2: the whole chain from nothing

- Problem (stops the work): Nobody has run it from empty folders to a page that can be played. The order of 3.1 comes from reading what each script opens. Tried were: single scripts on another city (`first_km.py`), single functions with empty tables and the map of Budapest, each step of the packing on the machine of this project.
- Proposal: A free test that needs no other city: an empty RAW and BUILD, the extract of Budapest, one region, the order of 3.1. Write every stop and its repair into 04, 3.1 and 5.1. Who uses the record before that plans half a day for it (inferred).

## 04, 5.1: cities without a summit, an underground, a river or boats

- Problem (costs hours for each): That these stop was read in the code or tried in memory. The repairs named in 5.1 were not tried. 06, 2.3, calls a city without a river a small job and names three places; 5.1 and section 7 of 04 name all that were found.
- Proposal: Put the guards into the program, with a message that says what is missing: `terrain_known.py` when no summit is raised; `objects_names.py`, metro_doors(), without stations; `pack_traffic.py` without a river or without boats; `transit_vehicles.py`, options(), for a line without an entry; `pack_walks.py:118` without SPOTS; `game/districts.py:48` without "XIII"; `pack_map.py:257` for a district that ROMAN does not know.

## 03, 5: `buildings.py` with two empty rasters

- Problem (costs hours): The server of Urban Atlas has refused since 28 December, that of WSF3D broke off on 2 January 2027. The empty rasters were tried only in the functions that read them (mean error of the heights 1.99 m instead of 1.76 m), never in a whole run of `buildings.py`.
- Proposal: Run it once with both rasters empty into a private build (02, 3.4), and compare heights and styles with the present ones. Before a new city ask both servers again (03, section 1).

## 04, 4.2: the whole chain with a core of one region

- Problem (costs hours): Inferred. Tried were only: the small core (it gives one region), the check behind `pack_game.py --only none`, and the outlines of a district "XIII".
- Proposal: The same test as in the first entry covers it.

## docs/another_city/scripts/make_models.sh; 06, 3.4

- Problem (costs hours): The script never ran to its end: everything up to the second tram came without a fault, the other vehicles and `pack_library.py` were not reached. An empty container has no models without it. It also needs the typefaces and `transit.pkl` first (04, 3.1), which neither its head nor 06, 3.4 say. What both say about `names_glyphs.py` is too careful: step 21 of `pack_all.sh` runs it.
- Proposal: Run it once in an empty checkout after `fonts.sh` and `transit.py`, then replace the last two sentences of the first paragraph in 06, 3.4 by the result and the time.

## pipeline/objects_species.py:115; 06, 8.4

- Problem (costs hours): plain() throws away every letter that is not plain Latin. In a city with another script all street names become the same empty text, and lists by street fail without a message. The cure stands in the record, not in the program.
- Proposal: Put the line of 06, 8.4 into the program, with a test that Hungarian names give the same result as before.

## 07, 7.2 and 06, 11: moving the zero of the heights

- Problem (costs hours): The rule for high cities and cities by the sea is inferred. Nobody has moved the heights of a square and looked at mist, haze, clouds, lamps, paint and lanes.
- Proposal: Try it on the first square kilometre: add 100 m where the terrain is written, pack one square, take four pictures (morning mist, night, paint on a wall, cars), compare with the unmoved square.

## 06, 2.3, 5.3, 8.4; 07, 7.11; 08, 9.2

- Problem (costs hours): Left-hand traffic, sea coast, other scripts and southern seasons were read out of the code. None of them was tried.
- Proposal: The table "If the city ..." in 09, phase 0, names them. Give the kind of city that applies its own trial on the first square kilometre, before the other teams start.

## 04, 4.1: the picture of `first_km.py`

- Problem (costs minutes): Nobody has looked at the city that it makes. The installation of node and the test browser on an empty machine was not tried either.
- Proposal: Take the picture once with the middle of Budapest (`19.0402 47.4979`) and put the command that worked into 4.1.

## docs/landmarks.json and pipeline/landmarks_ref/sites.py:89, korszallo

- Problem (costs minutes): They say that the front looks to 108.4 degrees, the model uses 198.4. Known in handover/issues.md, still open.
- Proposal: Check on a photograph; if the model is right, write 198.4 in both files.

## tools/shot.mjs

- Problem (costs minutes): Without arguments it prints no help. It opens a browser and prints 404 lines.
- Proposal: Stop at once with the line of usage from the head of the file when no output path is given.

## pipeline/pack_traffic.py:456, web/src/render/weather.js:136

- Problem (costs minutes): 96.5 m (water) and 98.0 m (mist) are typed in a second time, far from the first place.
- Proposal: Take the level from terrain_water.py and the height of the mist from render/sky.js. Until then the record names both places.
