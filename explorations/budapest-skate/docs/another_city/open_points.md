# What is still open in this record

Found on 29 December 2026 by the second reader of documents 05 to 08. Documents 01 to 04 and 09 had no second reader.

## docs/another_city/scripts/make_models.sh; 06, 3.4

- Problem (costs hours): The script never ran to its end: everything up to the second tram came without a fault, the other vehicles and pack_library.py were not reached. An empty container has no models without it.
- Proposal: Run it once in an empty checkout before anything else of the pipeline, then replace the last sentence of the first paragraph in 06, 3.4 by the result and the time.

## pipeline/objects_species.py:115; 06, 8.4

- Problem (costs hours): plain() throws away every letter that is not plain Latin. In a city with another script all street names become the same empty text, and lists by street fail without a message. The cure stands in the record, not in the program.
- Proposal: Put the line of 06, 8.4 into the program, with a test that Hungarian names give the same result as before.

## 07, 7.2 and 06, 11: moving the zero of the heights

- Problem (costs hours): The rule for high cities and cities by the sea is inferred. Nobody has moved the heights of a square and looked at mist, haze, clouds, lamps, paint and lanes.
- Proposal: Try it on the first square kilometre: add 100 m where the terrain is written, pack one square, take four pictures (morning mist, night, paint on a wall, cars), compare with the unmoved square.

## 06, 2.3, 5.3, 8.4; 07, 7.11; 08, 9.2

- Problem (costs hours): Left-hand traffic, sea coast, other scripts and southern seasons were read out of the code. None of them was tried.
- Proposal: In 09_plan.md, give the kind of city that applies its own trial on the first square kilometre, before the other teams start.

## 08, line 258

- Problem (costs minutes): '27 of 40 rides ended after 1.3 km' : I found no source in the reports, errors.md or events.jsonl.
- Proposal: The lead names the source, or the sentence becomes 'Many rides ended after 1.3 km, because of the traffic; none after the repair'.

## docs/facades.md (table of styles), docs/TREES.md:17

- Problem (costs minutes): Both still show counts of 23 December without saying so. The chapters now explain the difference, the two pages do not.
- Proposal: One line above the table and one beside the number: 'Count of 23 December for the thirteen districts; version 5.1 has other numbers, see another_city/05 and 06'.

## 01_story.md:45 and 08, section 7: 62 landmarks

- Problem (costs minutes): The reports of the finishing round list 72 landmarks, HANDOVER.md and these two places say 62. Chapter 05 now explains it.
- Proposal: In 01_story.md write '72 landmarks compared with photographs, 62 of them for the first time'.

## docs/landmarks.json and pipeline/landmarks_ref/sites.py:89, korszallo

- Problem (costs minutes): They say that the front looks to 108.4 degrees, the model uses 198.4. Known in handover/issues.md, still open.
- Proposal: Check on a photograph; if the model is right, write 198.4 in both files.

## tools/shot.mjs

- Problem (costs minutes): Without arguments it prints no help. It opens a browser and prints 404 lines.
- Proposal: Stop at once with the line of usage from the head of the file when no output path is given.

## pipeline/pack_traffic.py:488, web/src/render/weather.js:136

- Problem (costs minutes): 96.5 m (water) and 98.0 m (mist) are typed in a second time, far from the first place.
- Proposal: Take the level from terrain_water.py and the height of the mist from render/sky.js. Until then the record names both places.
