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

## 05, lines 16, 105, 151, 154 and 441: models and readings

- Problem (costs minutes): Line 16 speaks of "142 modelled buildings"; 142 scripts make 145 models. Its 44 hours are the modelling alone, 01 counts 68 hours with setting, comparing and closing. The other lines say that 1,120 houses were read and that the blind second readings never ran. Since 2 January 2027 all 1,768 houses are read and 80 of them twice: the same style letter in 75 and 80 percent, the same colour in 68 percent. This is agreement, not truth (`docs/handover/readings/README.md`).
- Proposal: Put these numbers into the five lines and into the table of `docs/HANDOVER.md`.

## 08, condition 15, section 7 and line 258: two numbers

- Problem (costs minutes): The reports of the finishing round list 72 landmarks compared with photographs, 62 of them for the first time. 01 and 02 say so now, 05 explains it, 08 still says 62 twice. The source of "27 of 40 rides ended after 1.3 km" is found (`docs/handover/reports/round1_play.txt:21`), but it says: 40 random rides of up to 1.4 km, 27 of them ended with an error, none after the repair.
- Proposal: Write "72 before version 2, 62 of them for the first time" in condition 15, "72 landmarks compared with photographs" in the table of section 7, and "27 of 40 random rides of up to 1.4 km ended with an error of the traffic; none after the repair" in line 258.

## README of the game, docs/handover/issues.md, docs/facades.md, docs/TREES.md:17

- Problem (costs minutes): The README of the game says that seven things have to be there before the first run; 04, 3.1 lists ten. issues.md, "Tools that stop", names `tools/facade.mjs` and `test_street.py`, both repaired on 2 January 2027. facades.md (table of styles) and TREES.md show counts of 23 December without saying so; 05 and 06 explain the difference.
- Proposal: "ten things" in the README; take out the entry of issues.md; one line above the table and one beside the number: "Count of 23 December for the thirteen districts; version 5.1 has other numbers, see another_city/05 and 06".

## 05 to 08: the word "chapter"

- Problem (costs minutes): README, 01 to 04 and 09 say "document". Documents 05 to 08 and the briefs still say "chapter" in about 25 places.
- Proposal: Change the word, or say in the README that both mean the same.

## docs/landmarks.json and pipeline/landmarks_ref/sites.py:89, korszallo

- Problem (costs minutes): They say that the front looks to 108.4 degrees, the model uses 198.4. Known in handover/issues.md, still open.
- Proposal: Check on a photograph; if the model is right, write 198.4 in both files.

## tools/shot.mjs

- Problem (costs minutes): Without arguments it prints no help. It opens a browser and prints 404 lines.
- Proposal: Stop at once with the line of usage from the head of the file when no output path is given.

## pipeline/pack_traffic.py:456, web/src/render/weather.js:136

- Problem (costs minutes): 96.5 m (water) and 98.0 m (mist) are typed in a second time, far from the first place.
- Proposal: Take the level from terrain_water.py and the height of the mist from render/sky.js. Until then the record names both places.
