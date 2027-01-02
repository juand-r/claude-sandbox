# 8. How to see that it is right, and how to publish

For the time from the first picture on: which tool answers which question, how to put a picture beside a photograph, which tests know Budapest, what must be true before others see the game, and how to put it online.

All commands run in the folder of the game, `explorations/budapest-skate`. `PY` stands for the Python of the virtual environment of the project (`pipeline/requirements.txt`). A "packed city" is the set of small files that the browser loads (folders `city/` and `sights/`). KEEP, VALUE and NEW are explained in [README.md](README.md). Line numbers are those of 28 December 2026.

## 0. The short version

| Step | When | What |
|---|---|---|
| 1 | first hour | Change the values without which tools and tests give wrong answers: sun, time zone, fixed paths (section 9). |
| 2 | first hour | Run the 38 test files that need no data (section 3.1). They must pass before you build anything. |
| 3 | first day | Write one file with the places of the city, and the tests for sun, clock and known heights (sections 3.4, 3.5). |
| 4 | first packed region | First pictures from the pavement, first photographs beside them (section 2). |
| 5 | first day | Publish this one region at a private link (section 6). That proves the whole chain. |
| 6 | after every packing, after every merge | Pack checks, a ride of four minutes in the page, four pictures, memory of a tablet. |
| 7 | before every version that others see | The conditions of section 5; 24 to 30 views looked at by somebody who did not build them. |

Three things came too late for Budapest. The memory of a tablet was counted two days after the game was public; by then the page had lost its picture on the person's tablet when the town map was opened (memory is the most likely cause; it was never reproduced). The distance of signs from their true door was measured on the seventh day; a third hung more than 2 m off. Robots played the whole game only when most parts were finished; they found errors that ended it after a minute, which no single test had found.

## 1. The tools

### 1.1 What a machine without a graphics card can show

The machine had four processor cores, 16 GB of memory and no graphics card. Chromium drew with SwiftShader, a program that does the work of a graphics card on the processor. The first start of a browser takes 60 to 100 seconds, a view after that about half a minute.

Such a machine shows correctly what a picture contains, which errors the page reports, and how much is drawn, loaded and stored. The rest is counted, measured, or said openly:

| Cannot be seen here | What we did instead | What stayed open |
|---|---|---|
| speed on a real graphics card | counted draw calls, triangles, textures, and how often each pixel is shaded | nobody knows the frame rate on any real machine |
| flicker and trembling while moving | tests that measure it (`tests/leaves.page.mjs`, `tests/wires_motion.mjs`) | the person saw leaf edges tremble in flight; no still picture had shown it |
| faults of other browsers and drivers | the same game in WebKit, the engine of every browser on an iPad; Apple's rule for flat colours was imitated | faults of real drivers |
| the memory limit of a tablet | textures and buffers kept below 230 MB together | whether that is enough on the real tablet |
| how it sounds | loudness, peaks and spectrum compared with recordings | nobody has ever listened |
| whether a new player understands it | scripted fingers in the page | no real person was watched |

Say this to the person with every version, for example: "Tested with a software renderer and by measurement, not on a real graphics card and not on your tablet; nobody has listened to the sound. Please open the town map first and tell me whether it holds."

### 1.2 Which tool answers which question

Coordinates in all tools: x metres to the east, y metres above the sea, z metres to the south (north is negative). `+1.7` as height means 1.7 m above the ground. `--look yaw,pitch` in degrees: yaw 0 is north, 90 is east, a positive pitch looks up. More options stand in the head of each file and in [../ENGINE.md](../ENGINE.md).

| Question | Command | What it does not tell | Mark |
|---|---|---|---|
| How does a place look? | `node tools/shot.mjs out.png --at x,+1.7,z --look 90,4 --hour 15 --day 172 --weather fair --size 960x540 --frames 24`; many views with one browser: `--list shots.json outdir` (size and `--tier` count only on the command line, not in the list); one layer alone: `--debug albedo` (or `normal`, `sky`, `ao`, `depth`, `light`, `model`) | movement, speed | KEEP |
| Where is a street? | `cd pipeline; PY where.py "street name"` prints places in the form that `--at` wants | | KEEP |
| How much work is a frame? | `node tools/count.mjs --list views.json --brief` | milliseconds | KEEP |
| How much memory does the game hold? | `node tools/memory.mjs --tier low --size 1366x1024 --query compress=etc` (as a tablet); `compress=bc` (as a computer) | what the browser itself adds | VALUE: default place in line 88 |
| Does it work in the engine of an iPad? | `apt-get install webkit2gtk-driver xvfb`, then `node tools/webkit.mjs --walk outdir`; about 2 GB, slow | the limits of a real iPad | KEEP |
| Does it start on a real graphics chip? | `NODE_PATH=$(npm root -g) node docs/another_city/scripts/late_programs.mjs <release folder> out.png 1200`, once more with `"?compress=etc"` at the end; each takes half a minute | other faults of real drivers | KEEP. Version 5.1 was published without this check and stopped at its start with "Something broke" on the tablet of the person: a program was used before the chip had finished it. No browser on a machine without a chip shows that by itself |
| What must a visitor load? | `node tools/loading.mjs --rate 1 --stay 5` | | KEEP |
| Does the program itself get slow? | `node tools/frames.mjs --functions 25 --garbage 25` | the graphics card | VALUE: line 11 |
| Is one landmark right? | `node tools/model.mjs landmarks/<name> sheet.png`; with viewpoints of your own: `--views views.json` | its street | KEEP |
| Is a style of house right? | `node tools/facade.mjs out.png --styles a,b` draws an invented street; needs no city | | VALUE: line 13 |
| Is a shop room right? | `node tools/rooms.mjs out.png --trade cafe --hour 14,21.5` | | VALUE: line 9 |
| Is a sound right? | `node tools/sound.mjs --list` names the scenes, `node tools/sound.mjs outdir [scene ...]` renders them, then `PY tools/sound_report.py --png sheet.png outdir/*.wav` | whether it pleases | VALUE: places in `web/src/audio/scenes.js:11` |
| Do the packed files make sense? | `cd pipeline`; `check_stage1.py`, `terrain_check.py`, `buildings_check.py`, `ground_check.py`, `pack_ground_check.py`, `walls_check.py` (one minute for the whole city), `objects_check.py`, `materials_check.py`, `shops_check.py --list 20`, `transit_check.py` | how it looks | VALUE: known places inside, section 9 |

A trap: for tests, server and pictures `DATA_DIR` is the folder of the packed city. For `tools/release.mjs` it is the place of `web/data`, and the packed city is `BUILD_DIR` (line 15). Run the release without `DATA_DIR`.

### 1.3 Browsers on a small machine

- A page with the whole city needs 2 to 3 GB. `tools/shot.mjs` therefore keeps a queue: at most three browsers (`PAMACS_SLOTS`, line 15), and a second one only when 4.5 GB are free (line 16). Every tool that opens a page must go through it.
- **Who goes first.** On this system every session gets the same share of the processors, however many programs run in it, and `nice` counts only inside a session. Twenty helpers therefore slow the packing of the city to a crawl. `scripts/priority.sh` gives one job precedence. A browser opens a session of its own and does not inherit it, so give it precedence separately, after it has started.
- The queue can take more than eight minutes. Start pictures in the background, never put `timeout` before them, and take none while the whole city is being packed. When memory runs out, the browser is stopped first ("Target crashed").
- Never stop programs by name (`pkill -f`). It ends the browsers of other helpers.
- The exit code is 1 when the page reported an error. "[page error]" without any place means a syntax error: run `node --check` on the files you changed.
- In your own scripts read the picture with `window.game.picture()` in the call that draws it; later it is empty. Use `heldMouse` from `tools/shot.mjs` for a caught mouse: with the real one the browser itself grew from 16 to 279 MB in 12 seconds in one run (`tests/mouse_leak.mjs`).

## 2. Taking pictures and reading them

### 2.1 Viewpoints

Use true places only. A camera put down by guess often stands inside a house; windows in the air then look like a fault of the city. The third number of a place is metres to the south, so north of the centre it is negative; with the wrong sign the picture shows another street, and looks plausible. Get the place of a street from `where.py`, that of a house from `front_cam.py` (below).

A review needs 24 to 30 views. Mix them:

- 8 famous places, from where visitors stand and take photographs;
- 8 ordinary streets, one in each kind of quarter (inner city, blocks of flats, villas, industry, the edge), because ordinary houses fill nearly every picture;
- 3 at the water: quay, bridge, the view from the other bank;
- 4 from the air at about 60, 150 and 330 m, and from the highest hill;
- 5 at other hours and weather: night, blue hour, overcast, rain, a winter day;
- 2 of the pencil drawing, in the mode in which one plays. A grey drawing instead of a white one was seen only there.

Take the same list after each round of repairs and for each version. For tablets add `--tier low --size 1366x1024 --query "touch=1&compress=etc"`. The list is a file like this (a place in Budapest):

```json
[{"name": "busy_square", "at": "1777,+1.7,-801", "look": "235,2", "fov": 65, "hour": 11, "day": 110, "weather": "clear", "frames": 24}]
```

Enough for Budapest were 12 places with photograph, old and new picture side by side to settle the light, 14 places to count the work of a frame, and 12 places old beside new at two tiers before version 5.1 went online. The 14 places are in `scripts/measuring_places_budapest.json`; `scripts/views_across_the_city.mjs` is a review with 30 views.

### 2.2 The photograph beside the picture

The scripts are in `docs/handover/round6/scripts/` ([list](../handover/round6/scripts/README.md)); paths inside them are those of the old container.

1. **Find photographs.** `commons_table.py` in [scripts/](scripts/) makes one table of all free photographs of Wikimedia Commons in a city, `photos_near.py` there lists those near a place, with year, distance and licence, the newest first. (In Budapest `docs/handover/round6/scripts/near_photos.py` did this with three tables of its own.)
2. **A standard view of a house.** `front_cam.py out.json "Street 4" "name=Other street 11/a"` writes a list for `shot.mjs --list`. It stands 1.7 m above the pavement before the longest street side, 6 to 45 m away (line 66), at one o'clock on 21 June (line 81). KEEP, except for towers: from 45 m one does not see the top.
3. **The camera of a photograph.** `known/cam.py` finds place, direction and angle of view from points that you can name in both worlds, for example corners of a house (x and z from the map, height from the building data) and their pixels in the photograph:

   ```python
   from cam import solve
   solve([((x, y, z), (u, v)), ...], (width, height), guess=(x, y, z, yaw, pitch, vertical_angle))
   ```

   It prints the camera and the error of each point in pixels. A large error at one point means a wrong point or a wrong model. `solve2` also finds unknown heights.
4. **Same light.** Set `--hour` and `--day` to those of the photograph; the shadows tell the hour.
5. **One sheet.** Photograph on the left, picture on the right, equal height (`sheet.py`, section 9.1).

Rules for photographs in this project: the newest first, never older than ten years (famous buildings may be of any year), and title, maker, year and licence written down. Settle the rule for the new city with the person at the start.

### 2.3 How to look so that faults are found

1. Look at each picture alone and in full size before you look at a sheet.
2. What gives away at once that this is not the real place? Write the ten strongest answers, each with place, seriousness (must, should, nice), evidence and repair. The brief for such critics is in [../handover/landmarks2.js](../handover/landmarks2.js), lines 94 to 103, the list of views in [../handover/round6/checks.md](../handover/round6/checks.md).
3. The critic must not be the builder, and must not change files.
4. Measure where the eye gets used to something. For the light we compared the brightness of twelve pairs. The table shows below which value (0 to 255) lie 1, 5, 25 and so on percent of the pixels:

   | | 1 | 5 | 25 | 50 | 75 | 95 | 99 |
   |---|---|---|---|---|---|---|---|
   | photographs | 18 | 38 | 99 | 125 | 172 | 214 | 235 |
   | game before | 55 | 80 | 126 | 147 | 175 | 204 | 221 |
   | game after | 31 | 56 | 105 | 141 | 180 | 210 | 228 |

   The game was milky: its dark tones were far too light. That became clear only beside photographs. The greens were too strong as well: green to red 1.31, in photographs 1.22, afterwards 1.22.
5. Take the same picture again after the repair.

### 2.4 Faults that pictures showed most often

- Light: milky day pictures, haze already at 400 m, greens like neon, monuments at night lit evenly like toys, the title nearly black after a visit at night.
- Houses: ordinary houses of the wrong kind, stone too clean and too white, a detailed landmark between bare neighbours.
- Ground: famous squares with plain paving, missing ground at the edges of landmarks and under roofs, things that float or sink on slopes, quays and stairs.
- Models: black faces and dark wedges where a model was cut or mirrored, trees like round balls.

### 2.5 Let a program look at every street first

On 2 January a program laid every lane (946,000 samples), every parked car (247,000), every walking line (2.57 million points) and every other thing in the street (255,000) on the ground that is drawn. It found 197 places where a lane lies more than 17 cm beside the ground, floating benches, a statue in the air. Only then send the eyes, to these places first. The program is [ground_sweep.mjs](scripts/ground_sweep.mjs).

### 2.6 False alarms

A picture needs about 40 frames until its fine dots settle; 24 are enough to judge a place. People and cars stand elsewhere in every picture. A region that is still loading looks like missing houses.

## 3. The tests

There are 63 test files of the program (`tests/*.test.mjs`), 33 of the pipeline (`tests/*_test.py`, `tests/test_*.py`), eight tests in a browser page (`tests/*.page.mjs`), and some players and measuring scripts. `node --test tests/` does not work; always name `tests/<name>.test.mjs`.

### 3.1 Tests that need no data

38 files. They check the program in small invented worlds; run them first in a new container. With three at a time they take 20 seconds on a quiet machine and 1.5 minutes on a busy one: 375 tests, on 29 December all passed.

```bash
D='edges|enemy_city|enemy_streets|far_title|ground_far|landing_stages|landmark_feet|landmark_solids|landmark_ways|lines|map_shapes|missions_data|names_text|paving|people_crowd|people_moves|people_walks|rooms|skate_robot|traffic|transit|ui_map|wires'
node --test $(ls tests/*.test.mjs | grep -vE "/($D)\.test")
```

- Skating, collisions, camera: skate, skate_moves, skate_chase, collide, hidden.
- Enemy: enemy_brain (the slowest: up to 86 s on a busy machine), enemy_rig, enemy_touch.
- Tasks and score on an invented stage: missions, score, save, districts, explore, visit.
- Drawing and light: paint, pencil, pencil_lines, pamacs, streaks, resolution, lampmap, gl_lists.
- Houses, trees, things: facade, stone, trades, trees, props, short_list, transit_movers.
- Files: container (its fixture is written by `tests/meshcode_test.py`), packs, rows, hours.
- These know Budapest (VALUE, section 3.4; all others are KEEP): air, audio, ui_logic, piers, tone.

`docs/handover/round6/scripts/unit.sh <game folder> <out folder> <part 0..2>` runs one third of the quick tests, each file on its own with a log. It leaves out hours, packs and rows; run these three by hand.

### 3.2 Tests that need a packed city

```bash
DATA_DIR=/abs/packed_city node --test tests/landmark_ways.test.mjs
node --test tests/traffic.test.mjs        # without DATA_DIR: it reads web/data/traffic.bin
```

Most skip themselves with a message when the data are missing, so count the passes. Seconds were measured on 28 December on the packed city of version 5. While there are no data yet, a stand-in city helps: set `BUDAPEST_BUILD` to another folder and `BUDAPEST_REGIONS="0,0 0,1 1,0 1,1"`, and the pipeline packs four regions from it.

| File | Needs | Seconds | What it proves | Mark |
|---|---|---|---|---|
| skate_robot | city, landmarks | 74 | robots skate without a fault (section 4) | VALUE |
| landmark_solids | landmarks, ground; Python | 120 | one is stopped by what one sees, and by nothing else | KEEP |
| landmark_feet | landmarks, ground | 10 | the ground reaches the walls of eleven landmarks; `FEET=all` asks all of them | VALUE: eleven names |
| landmark_ways | landmarks | 13 | one can walk through gates, up stairs, to platforms | NEW: ways inside |
| lines, wires | near files | 12, 3 | railings, fences, wires: size, place, what one can grind on | KEEP |
| edges | one region | 1 | edges to grind on are found | KEEP |
| ground_far | three regions | 2 | the simple ground has no gaps | VALUE |
| far_title | far city | 1 | the title shows nothing that is not yet loaded | KEEP |
| landing_stages | `traffic.bin` and quays | not noted | gangways reach the quay | VALUE; leave out without water |
| people_crowd, people_moves, people_walks | `people.bin`, near files | 8, 1, 1 | people keep to the pavement, nobody stands in a wall | KEEP |
| traffic | `traffic.bin` | 7 | cars stop, turn, do not crash, do not jam | VALUE |
| transit | `transit.bin` | not noted | vehicles follow the timetable | VALUE; needs a timetable |
| enemy_city, enemy_streets | streets, city | 8, 1 | the enemy finds his way between real houses | VALUE |
| missions_data | `web/data/game` | 5 | the tasks are complete and can be won in time | NEW with the tasks |
| names_text, rooms, paving | signs, rooms, squares | 5, not noted, 1 | letters fit on boards, rooms have what they need | VALUE |
| ui_map, map_shapes | `web/data/map` | 1, 1 | map below 2 MB, search, places to see | VALUE |

Known failure: "Oktogon at 17" in `traffic.test.mjs`, line 31. 36 cars stand still at the busiest crossing. The published version has this jam too.

### 3.3 Tests of the pipeline and tests in a page

`docs/handover/round6/scripts/pytests.sh <game folder> <out folder> <part> <parts>` runs every Python test on its own; seven minutes in two parts. Most of them use small invented shapes and need no data (KEEP). These need results of the pipeline or the packed city: `attic_test` (300 s), `facade_rules_test`, `ground_edges_test`, `ground_level_test`, `in_landmarks_test`, `places_own_test`, `shops_test` (217 s), `squares_test`, `street_test`, `test_trees`. After a rule in the pipeline has changed, they fail until the city is packed again.

| Test in a page | What it finds |
|---|---|
| `tests/paper.page.mjs` | the drawing is white by day and dark by night; run it after every change of a shader |
| `tests/gbuffer.page.mjs`, `tests/packing.page.mjs`, `tests/trees.page.mjs`, `tests/leaves.page.mjs` | layers of the picture, packed textures (`--only etc --tier low --webkit`), tree pictures, trembling of leaves |
| `tests/walk.page.mjs`, `tests/skate.page.mjs`, `tests/audio.page.mjs` | walking, skating, cost of the sound |
| `tests/visit_page.mjs --all` | takes the picture away and kills the page in many moments; the player must come back to the same place |
| `tests/ui_start.mjs`, `tests/ui_pages.mjs` | title and all pages of the interface; `ui_pages` needs `src/ui/demo.html`, which no release contains, so it runs only on the working folder |

### 3.4 Places of Budapest inside the tests

Each test holds its own numbers, and will fail or prove nothing in another city. First step (NEW, small): write `tests/places.json` with names and coordinates and let the tests read it. You need a start, the busiest crossing, two quiet streets, a hill, an old quarter, a bridge, a large station, a famous building with stairs, a street with trams. Coordinates come from `where.py`.

| File and line | What it holds | What to do |
|---|---|---|
| `tests/air.test.mjs:51-56` | sun of 21 June and 15 January; "the noon sun stands in the south" | values of an almanac for your city; the north, if it lies in the south |
| `tests/ui_logic.test.mjs:22-25,38-42` | sunrise, sunset, clock with summer time | the same |
| `tests/ui_logic.test.mjs:54-58` | search without Hungarian accents | names in your script |
| `tests/audio.test.mjs:82-87` | a loud crossing, a quiet hill, the river, the Basilica | four places of yours |
| `tests/piers.test.mjs:8-12` | piers of the Chain Bridge, flow to the south | your bridge, or leave the test out |
| `tests/tone.test.mjs:17` | brightness of 314 photographs of Budapest by day | measure 100 to 300 photographs of your city |
| `tests/traffic.test.mjs:14,31,58,82` | cars keep to the right; four streets by hour; three crossings; a way out of town | left-hand traffic: turn line 14 round; your streets |
| `tests/transit.test.mjs:25,106,159` | 450 to 900 vehicles at noon; two and two places | your timetable |
| `tests/skate_robot.test.mjs:15,34` | eight regions, four landmarks | your regions and names |
| `tests/enemy_streets.test.mjs:73` | a street 13.5 m wide | one street that you know |
| `tests/landing_stages.test.mjs:24` | lowest step at 97.4 m, river at 96.2 to 97.1 m | your water level |
| `tests/ground_far.test.mjs:10` | regions 0_0, 1_1, -1_0 | three of yours, one with a slope |
| `tests/landmark_feet.test.mjs:8` | eleven landmarks | yours with the widest eaves |
| `tests/landmark_ways.test.mjs:12-37` | ways through ten landmarks and over ten bridges | new ways, one for each building one can enter |
| `tests/names_text.test.mjs:36,49` | Hungarian words, a street plate with a district | words of your language |
| `tests/ui_map.test.mjs:14,26-30,33,41,44` | name of the river, streets, limits of the city (height 96 to 560 m), a building beside the title | yours |
| `tests/missions_data.test.mjs:45,91` | 40 tasks, 13 districts with three each | your number |
| `tests/skate_paths.mjs:61-78` | two sloping streets | two of yours |
| `tests/play_ride.mjs:9`; `tests/play_growth.mjs:9,10`; `tests/play_journey.mjs:7` | nine targets and the start; a flight of 17 km at 220 m above the sea; five famous places | yours; flight 90 m above the highest roof |
| `tests/walk.page.mjs:9`, `tests/skate.page.mjs:11`, `tests/audio.page.mjs:14`, `tests/paper.page.mjs:11`, `tests/packing.page.mjs:31`, `tests/ui_start.mjs:39`, `tests/visit_page.mjs:82-97` | one place each | the start |
| `tests/shops_test.py:28,32-38,145`; `tests/facade_rules_test.py:169,180`; `tests/buildings_height_test.py:21`; `tests/buildings_roofs_test.py:11`; `tests/buildings_style_test.py:24-43`; `tests/squares_test.py:37`; `tests/in_landmarks_test.py:22`; `tests/ground_edges_test.py:12`; `tests/ground_level_test.py:122` | houses, quarters and squares that somebody knew | the same rule with a house of yours |

### 3.5 Which tests to write first

1. Sun and clock. Every picture depends on them.
2. Ten published heights and the water level, as in `pipeline/check_stage1.py`, lines 33 to 41. Everything stands on the ground.
3. One region opens without an error: `tools/shot.mjs` ends with exit code 0.
4. Memory of a tablet with one region, then again with every new part.
5. Ten addresses that the person knows: right house, right height, sign at the right door.
6. `landmark_solids` and a way through the first landmark.
7. The ride in the page with four targets, as soon as the hero can skate.

## 4. The robots that skate and play

A robot presses keys and watches what happens. This was the best tool of the project: it found every error that ended the game, except the lost picture on the tablet.

| Robot | Command | What it does |
|---|---|---|
| random player and sensible player | `DATA_DIR=<packed city> ROBOT_MINUTES=20 ROBOT_LANDMARKS=all node --test tests/skate_robot.test.mjs` | without a browser, on the true ground: four rides (random or sensible keys, simple or advanced mode), then landmarks. Default: 4 minutes and four landmarks. `ROBOT_SEED` sends them elsewhere. |
| player of the tasks | `node tests/missions_play.mjs --reach --all` (25 s), `node tests/missions_play.mjs --all` (about 8 minutes) | first: can every place of every task be reached? Then: a careful beginner plays all of them. A task is given up after 600 s. |
| pilot in the page | `node tests/play_page.mjs tests/play_ride.mjs dir --size 480x270 --tier low --fps 30` | the whole real game with real keys for four minutes, a trick every five seconds. `--url` plays a release. |
| growth | `node tests/play_page.mjs tests/play_growth.mjs dir --size 480x270 --tier low --fps 30 --memory` | five minutes riding, five flying: what became more? |
| landmarks many times | `DATA_DIR=<packed city> node docs/another_city/scripts/marks.mjs 0 3 16 1` (part, parts, rides, seed) | 16 rides of 20 s at every landmark, lists all faults |

What counts as a fault stands in `tests/skate_robot.mjs`: a number that is lost, faster than 27.5 m/s, below the ground, longer than 0.35 s inside a house, a jump of the picture of more than 0.3 m, stuck for more than 5.6 s. A ride must also reach every state (riding, air, grinding, wall, balancing), get on by more than 150 m a minute, and cost less than 0.6 ms a frame.

What they found:

| Fault | Found by |
|---|---|
| the enemy's first visit after 40 to 60 s ended the game | ride in the page |
| 27 of 40 random rides of up to 1.4 km ended with an error of the traffic; none after the repair (`docs/handover/reports/round1_play.txt`) | ride in the page |
| on a wall that bends into a vault the page stood still for ever; the fault was in all versions | rides at the landmarks |
| 223 small faults at the landmarks in version 4 (one seed), 19 and 20 in version 5 (two seeds) | rides at the landmarks |
| 10 of 282 places of tasks stood inside things; 3 after the repair | reach test |

Limits: the player of the tasks plans no jump over more than 1.3 m, reads no text, and does not notice what is confusing. He won 39 of 40 tasks; the last one is his limit.

For another city: KEEP the robots, change the places (section 3.4), and let the ride in the page run after every merge of work.

## 5. Acceptance: when is the city good enough

"Reached" is version 5.1 of Budapest, unless another is named. Conditions 1 to 5 hold from the first region on, 6 to 13 before others see the game, 14 to 20 before you call the city finished.

| | Condition | Command | Reached |
|---|---|---|---|
| 1 | release: at most 256 MiB and 512 files | `node tools/release.mjs <empty folder>`; it stops above | 236.6 MB, 462 files |
| 2 | at most 11 MB until the title can be left, its picture after 5 MB | `node tools/loading.mjs --rate 1 --stay 5` | 7.6 and 4.8 MB; 36 MB until one stands in the city |
| 3 | at most 600 draw calls and 2 million triangles in each of 14 views | `node tools/count.mjs --list views.json --brief` | 106 to 394; 0.6 to 1.8 million, from two hills 2.0 and 2.3 |
| 4 | textures at most 350 MB on a computer | `node tools/memory.mjs --tier high --size 1920x1080 --query compress=bc` | 346 MB |
| 5 | textures and buffers at most 230 MB on a tablet, riding and with the map open | the same with `--tier low --size 1366x1024 --query compress=etc` | 226 to 233 and 181 to 193 MB; version 5: 307 to 387 |
| 6 | no growth in ten minutes of play and after opening the map three times | `play_growth.mjs`, section 4 | 229.5, 232.5, 232.5 MB after each closing |
| 7 | program at most 5 ms a frame | `node tools/frames.mjs` | 7 ms on a processor of 2.1 GHz; not met |
| 8 | all quick tests pass | sections 3.1, 3.2 | 56 of 57 files (the traffic jam) |
| 9 | four robot rides of 20 minutes without a fault | `skate_robot`, section 4 | none in versions 4 and 5 |
| 10 | 16 rides at every landmark: nothing that stops the page, few small faults | `marks.mjs`, section 4 | 110 landmarks, 19 and 20 small faults |
| 11 | every task can be reached; the robot wins all, or the reason is known | `missions_play.mjs`, section 4 | 39 of 40 |
| 12 | ride of four minutes in the released folder without an error, and a start with programs that are finished late | `play_page.mjs` with `--url`; `late_programs.mjs` | 0 errors; 5.1 failed the second, 5.1.1 passes |
| 13 | picture taken away or page killed: back at the same place | `tests/visit_page.mjs --all`, once with `--webkit` | 0.00 to 0.32 m away |
| 14 | per landmark at most 10 m2 of walls one passes through, of invisible walls, of holes in floors | `tests/landmark_solids.py -v`; limits in line 37 | largest: 8, 7, 5 m2 |
| 15 | every landmark compared with photographs by a critic who did not build it, no "must" left | brief in [../handover/landmarks2.js](../handover/landmarks2.js) | 72 before version 2, 62 of them for the first time; second looks at the 35 models of 28 December were cut short |
| 16 | 97 percent of the signs within 3 m of their true place | `cd pipeline; PY shops_check.py --list 20` | version 5: 35.4 percent more than 2 m off, 6.7 percent more than 10 m; repaired, not measured since for the whole city |
| 17 | style of ordinary houses right for as many as possible of 100 random houses | by eye, beside a street photograph; the houses must not have been used for the rules | 54.5 percent of 156 |
| 18 | brightness of day pictures like photographs | section 2.3 | mean distance 17 of 255, before 26 |
| 19 | 24 to 30 views seen by fresh eyes, nothing "must" left | section 2.1 | done only after version 5 was public |
| 20 | the ten places that the person named are right | by eye | not done; the person found the wrong ones |

Commands, limits and robots are KEEP. The places in them are VALUE (section 3.4). Conditions 17 and 20 are NEW work in every city.

Condition 20 is the cheapest and was missing. After version 5 the person named four faults in one message: the map that ended the game, a hotel sign on the wrong house, a restaurant that showed the inside of a clothes shop, and high walls at the river that do not exist. The robots and nearly all tests had passed.

## 6. Publishing

### 6.1 What a release is

`node tools/release.mjs /abs/rel_1` copies the game into an empty folder. The host gives no binary files to visitors. So the tool joins the small binary files into packs: JSON files with the content as text. It writes the fonts into `index.html`, leaves out the pages for makers, prints the size, and stops when the release is too large, has too many files or lacks a needed one. `tools/packs.mjs` decides what lies together. KEEP, with one VALUE: line 29 names the regions that must be there before the title can be left. When packs held more than these, the first load grew to 20 MB.

### 6.2 The host and its limits

Budapest is a page on claude.ai (an "artifact"). The limits were found between 23 and 28 December. Read the guide of the host first (tool `guide`, topic "pages"): limits change.

| What | Limit |
|---|---|
| one version | 512 files, 268,435,456 bytes in all |
| one call | 256 files, 64 MiB, 32 MiB for a file |
| served to visitors | html, js, json, txt, csv, svg, png, webp, jpg, wav, wasm; `.bin` and `.glsl` are refused (error 415) |
| works | WebGL 2, workers, sound, storage in the browser, gamepads |
| does not work | files from other hosts, memory shared between workers, alert and prompt, downloads |

`web/index.html` follows the rules of the host: `<!DOCTYPE html>`, title, search text and description (lines 5 to 7; the last two name Budapest: VALUE), relative paths, sound and full screen only after a click.

### 6.3 The first publication, step by step

1. Ask at the start of the project: private link or public? A page starts private. Only its owner can share it, in the share menu.
2. `node tools/release.mjs /abs/rel_1`, without `DATA_DIR`. It prints megabytes and files.
3. Test the release itself, not the working folder. Serve it with `cd /abs/rel_1 && python3 -m http.server 8090`. Then:

   ```bash
   node tests/play_page.mjs tests/play_ride.mjs /abs/out --size 480x270 --tier low --fps 30 --url http://127.0.0.1:8090/
   ```

   It must end with 0 errors. Look at one picture of the title and one of the ride.
4. Search the release for private text (the person's name, mail address, folders of your machine): `grep -rIlE "<name>|<mail address>|/home/|/tmp/" /abs/rel_1`. In packed data only chance matches may remain.
5. `python3 docs/another_city/scripts/pub.py /abs/rel_1 none` makes batches of at most 110 files and 60 MB. `pub.py /abs/rel_1 --batch 0` prints the list for the first call.
6. Send them with the tool `publish_files`. The first call has a title, an icon and the files, and answers with the id of the page (`slug`) and a version. Each further call has `slug`, `base_version` (the version that the last call returned), `mode: "patch"` and the files of the next batch. Budapest needed seven calls. A helper can do this.
7. Call `list_files`, save the whole answer in a file, and compare: `python3 docs/another_city/scripts/compare_online.py /abs/rel_1 answer.txt`. It compares path, size and SHA-256 of every file and ends with OK or DIFFERENT.
8. `python3 docs/another_city/scripts/pub.py /abs/rel_1 --done docs/another_city/published.json` notes what is online (for Budapest: `docs/handover/published_5_1.json`). Commit this file. If it is lost, the answer of `list_files` holds the same sums.
9. Write version, commit, files, bytes and date into the handover document.
10. Send the person the link at once, with what to try first and what was not tested. After version 1 the person had to ask for it.

### 6.4 An update

Steps 2 to 4 as before, into a new folder. Then `pub.py /abs/rel_2 published.json`: it lists only files that changed. Version 5.1 changed 65 files with 0.86 MB, one call. Files that are gone are in `remove` of the first batch. Ask `get_artifact` for the version that is online now and use it as `base_version`. For a public page every call also needs `shared_live: "public"` and `artifact_title` with the present title. Compare, note, and tell the person what is new.

An update of several calls leaves old and new files mixed for some minutes, and open pages load again. Say so before you publish on a public page, or keep the change within one call.

### 6.5 What went wrong

| What | Why | Now |
|---|---|---|
| "manifest exceeds 512 entries" | 616 files | packs |
| the fifth of seven calls was refused; a broken game of 391 files stood at the private link until the data were smaller | the release had 303.5 MiB; the sum was not checked before | `tools/release.mjs`, line 21, stops before anything is sent; forms of the data were made smaller |
| the drawing was grey instead of white, found minutes before version 3 | pictures were taken only in the free walk | `tests/paper.page.mjs`, pictures in play mode |
| disk full | releases of 230 MB each, old copies | delete releases that are not online; a full pack needs 8 GB free |

### 6.6 Other places, and what needs the person's word

The same folder runs on any server for plain files. `release.mjs --plain` copies all files as they are, for a server of your own. Other hosts were not tried; read their limits first. The person also got a zip of the game (182 MB) and did not want 230 MB of data in git.

Ask before you: make a page public or change who can see it; publish anywhere else, also on other accounts of the person; publish a film or pictures of the game; use paid computers; publish anything made from data whose licence does not allow it. Never publish a new city on the page of Budapest. The page about the sources (`web/src/ui/about.js`) must be right for the new city before the first person sees it.

## 7. The published versions

December 2026 and January 2027, times in UTC; commits in [../HANDOVER.md](../HANDOVER.md).

| Version | When | Files, size | New | Answer of the person |
|---|---|---|---|---|
| 1 | 26th, 07:31 | 426, 224.7 MB | the whole city and the game; no trams, cars, people | asked for the link |
| 2 | 26th, 10:57 | 445, 221 MB | trams, cars, boats, people; 72 landmarks compared with photographs and repaired; end of the game after a minute repaired | none |
| 3 | 26th, 14:09 | 446, 221.8 MB | houses, streets, ground, trees, speed, white paper | loved it; saw leaves tremble in flight |
| 4 | 26th, 19:23 | 452, 236.2 MB | railings that stop one, night, shops, first load, squares | made the page public |
| 5 | 26th, 20:39 | 453, 236.5 MB | light, bridges, houses, far trees, no freezing at vaults | liked it; a day later the list of four faults (section 5) |
| 5.1 | 28th, 18:00 | 462, 236.6 MB | map drawn by the graphics chip, less memory on tablets, way back after a lost picture | "something broke" on the tablet at the start |
| 5.1.1 | 29th, 03:08 | 462, 236.6 MB | waits for a graphics chip that has not finished its programs | none yet |
| 6 | 2 January, 03:54 | 471, 242.7 MB | ground without false walls, 35 more buildings, signs and rooms that fit their shops, bridges, the way down from a flight | |

## 8. What was never checked, and what to check earlier

Never checked: everything in the right column of the table in section 1.1, a real phone, a gamepad. Of version 6 about 85 views, 31 test files on the packed city and 22 of the 40 tasks had been looked at when it went online; the rest was still running ([../HANDOVER.md](../HANDOVER.md)).

A next project gets most of it on the first day. Send the person the first region and ask: Does it jerk? Can you open the town map three times? How does it sound? Where did a friend stop who does not know the game?

Check earlier than we did: memory of a tablet and the known places of the person (first region), the whole game with robots (as soon as the hero can skate), signs and rooms (as soon as shops stand), walls along each river bank by eye, the drawing in play mode each time. Known open faults stand in [../handover/issues.md](../handover/issues.md).

## 9. What another city needs

### 9.1 Tests and tools

| Part | File and line | For Budapest | Mark | What to do | Effort |
|---|---|---|---|---|---|
| fixed folders | `tools/serve.mjs:11,12`; `tools/facade.mjs:13`; `tools/release.mjs:15`; 21 files in `tests/`; `docs/handover/round6/scripts/` | folders of the old container | VALUE | find them with `grep -rl "/home/user/" tools tests pipeline`; use the same folders or replace them | small |
| sun, stars, clock | `web/src/render/atmosphere.js:169,170`; `web/src/render/sky.js:345,346`; `web/src/ui/day.js:54` | 47.4979 N, 19.0402 E, one hour ahead of Greenwich, summer time from day 88 to 298 | VALUE | before the first picture | small |
| places in tests | section 3.4 | 35 files | VALUE | one common file, then test by test | medium |
| known heights, sizes, counts | `pipeline/check_stage1.py:12,30,33-41,47,53,60-64,115,122,123` | six heights, the river, 115,000 to 150,000 houses, 150,000 trees, one island, one district | VALUE | heights from two sources; counts from your first run, plus and minus 20 percent | small |
| known stops, known places | `pipeline/transit_check.py:40`; `pipeline/objects_check.py:32` | stops with an article in Hungarian; places to draw | VALUE | ten each | small |
| first regions | `tools/packs.mjs:29` | four regions behind the title, one at the start | VALUE | after the title view and the start are chosen; then measure condition 2 | small |
| size of the first load | `web/src/ui/start.js:6`; `web/index.html:135` | 8 MB | VALUE | after each full packing | small |
| default places of tools | `tools/memory.mjs:88`; `tools/frames.mjs:11`; `tools/trailer_shots.mjs:47-60` | inner city | VALUE | the start; the film anew | small |
| light in shop rooms | `tools/rooms.mjs:9` | brightness by hour in June | VALUE | read it again from the game | small |
| ways through landmarks | `tests/landmark_ways.test.mjs:12-37` | ten landmarks, ten bridges | NEW | one way for each building one can enter | small each |
| photographs | table for `photos_near.py`; 314 photographs in `tests/tone.test.mjs` | Wikimedia Commons | NEW | `commons_table.py`, document [03_data.md](03_data.md) | medium |
| critics, fresh eyes, ten places | sections 2.3, 5 | | NEW | after every round | medium each |
| robots, page tests, counting tools, release | sections 1, 4, 6 | | KEEP | | none |
| small scripts: `pub.py`, `compare_online.py`, `marks.mjs`, `sheet.py`, `compare_releases.py` | `docs/another_city/scripts/` | for section 6, the robots, sheets of pictures | KEEP | how to call each stands in its head | none |

### 9.2 Other kinds of city

| Kind | What fails or is missing in tests and tools |
|---|---|
| southern hemisphere | The formula of the sun takes any latitude. The test wants the noon sun in the south (`tests/air.test.mjs:56`). Day 172, the default of all pictures, is winter: use 355 (`front_cam.py:81`). In the invented street put the houses after `{"side": "south"}` to have them in the sun (`pipeline/test_street.py:6`). |
| other latitude or time zone | The three places in 9.1. Summer time is written as fixed days of the year; without summer time remove it in two files. |
| left-hand traffic | `tests/traffic.test.mjs:14` wants cars on the right. |
| other script | Words in `tests/names_text.test.mjs:36,49` and `tests/ui_logic.test.mjs:54-58`. Test first that the fonts have all letters of your signs. |
| sea coast | `tests/landing_stages.test.mjs:24` and `pipeline/check_stage1.py:39-41` know one level of a river. |
| no river | Leave out `piers`, `landing_stages` and the test at `tests/ui_map.test.mjs:33`. |
| towers over 150 m | `pipeline/check_stage1.py:60` fails above 205 m. `front_cam.py:66` stands at most 45 m away. The flight in `tests/play_growth.mjs:10` goes through towers. |
| high altitude | Heights above the sea are written as numbers: `tests/play_growth.mjs:10` (220), `tests/visit_page.mjs:83` (140), `tests/packing.page.mjs:31` (106.4), `tests/ui_map.test.mjs:41` (96 to 560), `tools/frames.mjs:17` (110). Write `+h` wherever a tool allows it. With the zero of the heights moved as in [document 07](07_engine_game.md), 7.2, they can stay (inferred). |
| poor map data | The least counts in `check_stage1.py:47,122` fail. Lower them only after you have looked at the map beside an aerial photograph. |
| no timetable | `transit.test.mjs` and `transit_check.py` have nothing to read; leave them out. |
| other climate | `tests/tone.test.mjs:17` (photographs) and `tests/air.test.mjs:45-49` (mist on October mornings). |
| wider than 64 km | `tools/packs.mjs:22-26` keeps neighbours together only within 32 km of the origin (inferred from the code). |
