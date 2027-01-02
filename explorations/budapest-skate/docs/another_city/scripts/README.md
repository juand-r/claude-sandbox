# Small scripts of the daily work

Written for Budapest, changed so that they work for any city, and tried out on 29 December 2026.

| Script | What for |
|---|---|
| `turn` | queue for heavy commands when several helpers work at the same time |
| `own_build` | a private copy of the built data that costs no room on the disk (tried with small folders in this version, used daily in the older one) |
| `own_models` | gives a git worktree its own `web/data`, a copy of 110 MB. It made links until a helper overwrote the far houses of everybody through one: some programs of the pipeline write to `web/data`, not to the build folder |
| `merge_branches.sh` | joins finished branches one after the other, stops at the first conflict |
| `last_words.py` | what a silent helper did last |
| `reports.py` | the final reports of a run as text files |
| `survey.py` | what the map knows about a city: houses with storeys or heights, trees, lamps, shops, borders; 50 seconds for a city |
| `districts.py` | borders of the districts for `common.py`; prints projection, area, number of regions and the box for the cut of the map |
| `first_km.py` | the first square kilometre of any city from its map extract alone; tried on Porto: 2,887 houses packed, no picture taken |
| `make_districts.py`, `make_ele.py` | two files that the pipeline needs and no other script makes: the borders of the districts (`districts.py` does the same and prints more), the heights written in the map |
| `feeds.py`, `feedcheck.py` | which open timetables cover a point; does a timetable hold what the scripts need |
| `fonts.sh` | loads the typefaces for signs, vehicles and menus |
| `photos.rq`, `sights.rq` | questions to Wikimedia Commons and Wikidata: all photographs with a place, the best-known sights |
| `commons_table.py` | table of all free photographs of a city on Wikimedia Commons with camera place, licence and year; tried on the middle of Porto: 17,861 pictures in 51 seconds |
| `photos_near.py` | free photographs near a place, the newest first, from that table; tried on the cathedral of Porto |
| `well_known_without_model.py` | named large buildings that have no model yet |
| `make_models.sh` | makes everything under `web/data` that does not belong to one city: textures, window pieces, street things, vehicles, people, trees, interface. Run in an empty checkout on 29 December: everything up to the second tram was made without a fault in about six minutes; then the trial was ended. The other vehicles and the last step, `pack_library.py`, were not reached |
| `check_references.py` | prints what stands at every `file:line` that a document names, and every link or path that is missing |
| `find_in_map.py`, `find_objects.py`, `find_near.py`, `find_signs.py` | find things by name in the map, by name in the packed tables, everything round a point, signs by their text |
| `priority.sh` | runs beside the work of a team and gives packing the first place on the processor, then pictures, then models and tests |
| `pub.py` | what has to be uploaded for a new version: only files that changed, in batches the host accepts; notes the sums of what is online |
| `compare_online.py` | is the published version the same as the release, file by file |
| `compare_releases.py` | which files differ between two release folders |
| `marks.mjs` | robots skate at every landmark, many short rides, and list every fault |
| `late_programs.mjs` | does the game start on a real graphics chip, which finishes its programs later than a software renderer? Before every publishing |
| `ground_sweep.mjs` | does every lane, parked car, walking line and thing in the street lie on the ground that is drawn? Lists the places that do not, over the whole city |
| `sheet.py` | several pictures with their names on one sheet |
| `views_across_the_city.mjs` | thirty places all over the city, looked at before a version is published |
| `style_test/` | how often the guessed style of a house is right: the method and the numbers for Budapest |
| `commons_titles/` | photographs that name street and number in their title |
| `measuring_places_budapest.json` | the 14 views in which draws and triangles were counted; make the same list for your city and never change it |
| `tablet/` | the ride in WebKit with the memory of a tablet, as it was used for version 5.1, with paths of the old machine |
| `trailer/` | how the places for the film were found, with paths of the old machine |

More of them, as they were used for the last round, with paths of the old machine that have to be changed: [../../handover/round6/scripts/](../../handover/round6/scripts/). The most useful there: `front_cam.py` (where to stand to see the front of a house), `near_photos.py` (free photographs near a building), `known/cam.py` and `known/joint.py` (find the camera of a photograph from points of a building whose place is known, so that the model can be drawn from the same spot), `known/heights.py` (heights of a building from the laser scan), `unit.sh` and `pytests.sh` (all tests in parts that run at the same time).
