# 08. How to see that it is right, and how to publish

This chapter is for the time from the first picture on. It says which tool answers which question, how to put a picture beside a photograph, which tests know Budapest, which conditions must be met before others see the game, and the exact way to put it online.

All commands run in the folder of the game, `explorations/budapest-skate`. `PY` stands for the Python of the virtual environment of the project (`pipeline/requirements.txt`). A "packed city" is the set of small files that the browser loads (folders `city/` and `sights/`). KEEP, VALUE and NEW are explained in [README.md](README.md). Line numbers are those of 28 December 2026.

## 0. The short version

| Step | When | What | Effort |
|---|---|---|---|
| 1 | first hour | Change the values without which tools and tests give wrong answers: sun, time zone, fixed paths (section 9). | small |
| 2 | first hour | Run the 38 test files that need no data (section 3.1). They must pass before you build anything. | small |
| 3 | first day | Write one file with the places of the city, and the tests for sun, clock and known heights (sections 3.4, 3.5). | small |
| 4 | first packed region | First pictures from the pavement, first photographs beside them (section 2). | small |
| 5 | first day | Publish this one region at a private link (section 6). That proves the whole chain. | medium |
| 6 | after every packing, after every merge | Pack checks, a ride of four minutes in the page, four pictures, memory of a tablet. | small each time |
| 7 | before every version that others see | The conditions of section 5; 24 to 30 views looked at by somebody who did not build them. | medium |

Three things came too late for Budapest:

1. The memory of a tablet was counted for the first time on 28 December, two days after the game had been made public. By then the page had lost its picture on the tablet of the person who ordered the game, as soon as the town map was opened. Memory is the most likely cause. It was never reproduced.
2. The distance of shop signs from their true door was measured for the first time on 28 December. A third of them hung more than 2 m off.
3. Robots played the whole game only after most parts were finished. They found the errors that ended the game after a minute. No test of a single part had found them.

## 1. The tools

### 1.1 What a machine without a graphics card can show

The machine had four processor cores, 16 GB of memory and no graphics card. Chromium drew with SwiftShader, a program that does the work of a graphics card on the processor. The first start of a browser takes 60 to 100 seconds, a view after that about half a minute.

Such a machine shows correctly what a picture contains, which errors the page reports, and how much is drawn, loaded and stored. The rest has to be replaced by a count or a measurement, or said openly:

| Cannot be seen here | What we did instead | What stayed open |
|---|---|---|
| speed on a real graphics card | counted draw calls, triangles, textures, and how often each pixel is shaded | nobody knows the frame rate on any real machine |
| flicker and trembling while moving | tests that measure it (`tests/leaves.page.mjs`, `tests/wires_motion.mjs`) | the person saw leaf edges tremble in flight; no still picture had shown it |
| faults of other browsers and drivers | the same game in WebKit, the engine of every browser on an iPad; Apple's rule for flat colours was imitated | faults of real drivers |
| the memory limit of a tablet | textures and buffers kept below 230 MB together | whether that is enough on the real tablet |
| how it sounds | loudness, peaks and spectrum compared with recordings | nobody has ever listened |
| fingers, and whether a new player understands it | scripted fingers in the page | no real person was watched |

Say this to the person with every version, in one or two sentences. For example: "Tested with a software renderer and by measurement, not on a real graphics card and not on your tablet; nobody has listened to the sound. Please open the town map first and tell me whether it holds." Name the one thing that changed and that you could not try.

### 1.2 Which tool answers which question

Coordinates in all tools: x metres to the east, y metres above the sea, z metres to the south (north is negative). `+1.7` as height means 1.7 m above the ground. `--look yaw,pitch` in degrees: yaw 0 is north, 90 is east, a positive pitch looks up. More options stand in the head of each file and in [../ENGINE.md](../ENGINE.md).

| Question | Command | What it does not tell | Mark |
|---|---|---|---|
| How does a place look? | `node tools/shot.mjs out.png --at x,+1.7,z --look 90,4 --hour 15 --day 172 --weather fair --size 960x540 --frames 24`; many views with one browser: `--list shots.json outdir` | movement, speed | KEEP |
| Which layer is wrong? | the same with `--debug albedo` (or `normal`, `rough`, `sky`, `ao`, `depth`, `light`, `model`) | | KEEP |
| Where is a street? | `cd pipeline; PY where.py "street name"` prints places in the form that `--at` wants | | KEEP |
| How much work is a frame? | `node tools/count.mjs --list views.json --brief` | milliseconds | KEEP |
| How much memory does the game hold? | `node tools/memory.mjs --tier low --size 1366x1024 --query compress=etc` (as a tablet); `compress=bc` (as a computer) | what the browser itself adds | VALUE: default place in line 88 |
| Does it work in the engine of an iPad? | `apt-get install webkit2gtk-driver xvfb`, then `node tools/webkit.mjs --walk outdir`; about 2 GB, slow | the limits of a real iPad | KEEP |
| What must a visitor load? | `node tools/loading.mjs --rate 1 --stay 5` | | KEEP |
| Does the program itself get slow? | `node tools/frames.mjs --functions 25 --garbage 25` | the graphics card | VALUE: line 11 |
| Which step of the picture is dear? | `tools/profile.mjs --split`, `tools/overdraw.mjs --list shots.json` | times are only good for comparing | KEEP |
| Is one landmark right? | `node tools/model.mjs landmarks/<name> sheet.png`; with viewpoints of your own: `--views views.json` | its street | KEEP |
| Is a style of house right? | `node tools/facade.mjs out.png --styles a,b` draws an invented street; needs no city | | VALUE: line 13 |
| Is a shop room right? | `node tools/rooms.mjs out.png --trade cafe --hour 14,21.5` | | VALUE: line 9 |
| Is a sound right? | `node tools/sound.mjs outdir --list`, then `PY tools/sound_report.py --png sheet.png outdir/*.wav` | whether it pleases | KEEP |
| Do the packed files make sense? | `cd pipeline`; `check_stage1.py`, `terrain_check.py`, `buildings_check.py`, `ground_check.py`, `pack_ground_check.py`, `walls_check.py` (one minute for the whole city), `objects_check.py`, `materials_check.py`, `shops_check.py --list 20`, `transit_check.py` | how it looks | VALUE: known places inside, section 9 |
| Does a release run? | `WEB_DIR=<release folder> node tools/serve.mjs 8080` | | KEEP |

One trap: `DATA_DIR` has two meanings. For the tests, the server and the pictures it is the folder of the packed city. For `tools/release.mjs` it is the place of `web/data`, and the packed city is `BUILD_DIR` (line 15). Run the release without `DATA_DIR`.

### 1.3 Browsers on a small machine

- A page with the whole city needs 2 to 3 GB. `tools/shot.mjs` therefore keeps a queue: at most three browsers (`PAMACS_SLOTS`, line 15), and a second one only when 4.5 GB are free (line 16). Every tool that opens a page must go through it. ENGINE.md, line 24, still says two.
- The queue can take more than eight minutes. Start pictures in the background and never put `timeout` before them.
- Take no pictures while the whole city is being packed. When memory runs out, the browser is stopped first; the message is "Target crashed".
- Never stop programs by name (`pkill -f`). It ends the browsers of other helpers.
- The exit code is 1 when the page reported an error. "[page error]" without any place means a syntax error: run `node --check` on the files you changed.
- In your own scripts read the picture with `window.game.picture()` in the call that draws it; later it is empty. Use `heldMouse` from `tools/shot.mjs` for a caught mouse: with the real one the browser itself grew from 16 to 279 MB in 12 seconds in one run, which looked like a leak of the game for days (`tests/mouse_leak.mjs`).

## 2. Taking pictures and reading them

### 2.1 Viewpoints

Use true places only. A camera that was put down by guess often stands inside a house. The picture then shows windows in the air and looks like a fault of the city. Get the place of a street from `where.py`, that of a house from `front_cam.py` (below).

A review needs 24 to 30 views. Mix them:

| Kind | How many | Why |
|---|---|---|
| famous places, from where visitors stand and take photographs | 8 | the person knows them best |
| ordinary streets, one in each kind of quarter: inner city, blocks of flats, villas, industry, the edge | 8 | ordinary houses fill nearly every picture |
| water: quay, bridge, view from the other bank | 3 | walls, levels and railings go wrong there |
| from the air at about 60, 150 and 330 m, and from the highest hill | 4 | shows the far city, seams, colours |
| night, blue hour, overcast, rain, a winter day | 5 | faults of light hide at noon |
| the pencil drawing of the start, in the mode in which one plays | 2 | a grey drawing instead of a white one was seen only there |

Take the same list again after each round of repairs and for each version. For the version for tablets add `--tier low --size 1366x1024 --query "touch=1&compress=etc"`. The list is a file like this:

```json
[{"name": "busy_square", "at": "1777,+1.7,-801", "look": "235,2", "fov": 65, "hour": 11, "day": 110, "weather": "clear", "frames": 24}]
```

Numbers that were enough for Budapest: 12 places with photograph, old and new picture side by side to settle the light; 14 places to count the work of a frame; 12 places by day and night, old beside new, at the lowest and the high tier, before version 5.1 went online.

### 2.2 The photograph beside the picture

The scripts are in `docs/handover/round6/scripts/` ([list](../handover/round6/scripts/README.md)). Paths inside them are those of the old container.

1. **Find photographs.** `near_photos.py <map id of the building> 60` lists photographs of Wikimedia Commons within 60 m with year, distance and licence, the newest first. It reads three tables of all photographs of the city (`commons.tsv`, `g19.pkl`, `titles.pkl`; lines 19 to 25), which are not in the repository. For another city they have to be made anew: NEW, chapter [03_data.md](03_data.md).
2. **A standard view of a house.** `front_cam.py out.json "Street 4" "name=Other street 11/a"` writes a list for `shot.mjs --list`. It stands 1.7 m above the pavement before the longest street side, 6 to 45 m away (line 66), at one o'clock on 21 June (line 81). KEEP, except for towers: from 45 m one does not see the top.
3. **The camera of a photograph.** `known/cam.py` finds place, direction and angle of view from points that you can name in both worlds, for example corners of a house (x and z from the map, height from the building data) and their pixels in the photograph:

   ```python
   from cam import solve
   solve([((x, y, z), (u, v)), ...], (width, height), guess=(x, y, z, yaw, pitch, vertical_angle))
   ```

   It prints the camera and the error of each point in pixels. A large error at one point means that this point was named wrongly, or that the model is wrong there. `solve2` also finds unknown heights.
4. **Same light.** Set `--hour` and `--day` to those of the photograph. The date is usually in its description; the shadows tell the hour.
5. **One sheet.** Photograph on the left, picture on the right, equal height. Send both to somebody who did not build the thing.

Rules for photographs in this project: the newest first, never older than ten years (famous buildings may be of any year), and title, maker, year and licence written down. Settle the rule for the new city with the person at the start.

### 2.3 How to look so that faults are found

1. Look at each picture in full size, alone, before you look at a sheet.
2. Ask first: what gives away at once that this is not the real place? Write the ten strongest answers, each with place, seriousness (must, should, nice), evidence and a concrete repair. The brief for such critics is in [../handover/landmarks2.js](../handover/landmarks2.js), lines 94 to 103, the list of views in [../handover/round6/checks.md](../handover/round6/checks.md).
3. The critic must not be the builder, and must not change files.
4. Measure where the eye gets used to something. For the light we compared the brightness of twelve pairs. The table shows below which value (0 to 255) lie 1, 5, 25 and so on percent of the pixels:

   | | 1 | 5 | 25 | 50 | 75 | 95 | 99 |
   |---|---|---|---|---|---|---|---|
   | photographs | 18 | 38 | 99 | 125 | 172 | 214 | 235 |
   | game before | 55 | 80 | 126 | 147 | 175 | 204 | 221 |
   | game after | 31 | 56 | 105 | 141 | 180 | 210 | 228 |

   The game had been milky for days and nobody had noticed. The greens were too strong in the same way: green to red 1.31, in photographs 1.22, afterwards 1.22.
5. Take the same picture after the repair. A repair that was not looked at does not count.

### 2.4 Faults that pictures showed most often

| Fault | Where to look for it |
|---|---|
| milky day pictures, haze already at 400 m | views along a long street |
| greens like neon | parks, from the air |
| walls and stone too clean and too white | famous buildings in full sun |
| trees like round balls | avenues, from 20 to 60 m |
| famous squares with plain paving | from 1.7 m and from above |
| ordinary houses of the wrong kind | every quarter that the map describes badly |
| a detailed landmark between bare neighbours | the neighbours of each landmark |
| monuments at night lit evenly like toys | night views |
| black faces, dark wedges | models that were cut or mirrored |
| things that float or sink | slopes, quays, stairs |
| missing ground | edges of landmarks, places under roofs |
| the title nearly black after a visit at night | open the game twice, once at night |

### 2.5 False alarms

A picture needs about 40 frames until its fine dots settle; 24 are enough to judge a place. People and cars stand elsewhere in every picture. A region that is still loading looks like missing houses. Windows in the air mean a camera inside a house.

## 3. The tests

There are 60 test files of the program (`tests/*.test.mjs`), 33 of the pipeline (`tests/*_test.py`, `tests/test_*.py`), eight tests in a browser page (`tests/*.page.mjs`), and some players and measuring scripts. `node --test tests/` does not work, because the folder also holds other files. Always name `tests/<name>.test.mjs`.

### 3.1 Tests that need no data

38 files. They check the rules of the program with small invented worlds, so they are the first thing to run in a new container. All of them together take about 1.5 minutes with three runs side by side.

```bash
D='edges|enemy_city|enemy_streets|far_title|ground_far|landing_stages|landmark_solids|landmark_ways|lines|map_shapes|missions_data|names_text|paving|people_crowd|people_moves|people_walks|rooms|skate_robot|traffic|transit|ui_map|wires'
node --test $(ls tests/*.test.mjs | grep -vE "/($D)\.test")
```

| Area | Files | Mark |
|---|---|---|
| skating, collisions, camera | skate, skate_moves, skate_chase, collide, hidden | KEEP |
| enemy | enemy_brain (36 to 86 s, the slowest), enemy_rig, enemy_touch | KEEP |
| tasks and score, on an invented stage | missions, score, save, districts, explore, visit | KEEP |
| drawing and light | paint, pencil, pencil_lines, pamacs, streaks, resolution, lampmap, gl_lists | KEEP |
| houses, trees, things | facade, stone, trades, trees, props, short_list, transit_movers | KEEP |
| files | container (its fixture is written by `tests/meshcode_test.py`), packs, rows, hours | KEEP |
| these know Budapest | air, audio, ui_logic, piers, tone | VALUE, section 3.4 |

`docs/handover/round6/scripts/unit.sh <game folder> <out folder> <part 0..2>` runs one third of the quick tests, each file on its own with a log. It runs 37 files. It leaves out hours, packs and rows, which need no data; run these three by hand.

### 3.2 Tests that need a packed city

```bash
DATA_DIR=/abs/packed_city node --test tests/landmark_ways.test.mjs
node --test tests/traffic.test.mjs        # without DATA_DIR: it reads web/data/traffic.bin
```

Most of them skip themselves with a message when the data are missing. A line "skipped" is therefore not a pass; count the passes. Seconds were measured on 28 December on the packed city of version 5.

| File | Needs | Seconds | What it proves | Mark |
|---|---|---|---|---|
| skate_robot | city, landmarks | 74 | robots skate without a fault (section 4) | VALUE |
| landmark_solids | landmarks, ground; Python | 120 | one is stopped by what one sees, and by nothing else | KEEP |
| landmark_ways | landmarks | 13 | one can walk through gates, up stairs, to platforms | NEW: ways inside |
| lines, wires | near files | 12, 3 | railings, fences, wires: size, place, what one can grind on | KEEP |
| edges | one region | 1 | edges to grind on are found | KEEP |
| ground_far | three regions | 2 | the simple ground has no gaps | VALUE |
| far_title | far city | 1 | the title shows nothing that is not yet loaded | KEEP |
| landing_stages | `traffic.bin` and quays | not noted | gangways reach the quay | VALUE; leave out without water |
| people_crowd, people_moves, people_walks | `people.bin`, near files | 8, 1, 1 | people keep to the pavement, nobody stands in a wall | KEEP |
| traffic | `traffic.bin` | 7 | cars stop, turn, do not crash, do not jam | VALUE |
| transit | `transit.bin` | under 1 | vehicles follow the timetable | VALUE; needs a timetable |
| enemy_city, enemy_streets | streets, city | 8, 1 | the enemy finds his way between real houses | VALUE |
| missions_data | `web/data/game` | 5 | the tasks are complete and can be won in time | NEW with the tasks |
| names_text, rooms, paving | signs, rooms, squares | 5, 1, 1 | letters fit on boards, rooms have what they need | VALUE |
| ui_map, map_shapes | `web/data/map` | 1, 1 | map below 2 MB, search, places to see | VALUE |

Known failure: "Oktogon at 17" in `traffic.test.mjs`, line 31. 36 cars stand still for five minutes at the busiest crossing. The published version has this jam too.

### 3.3 Tests of the pipeline and tests in a page

`docs/handover/round6/scripts/pytests.sh <game folder> <out folder> <part> <parts>` runs every Python test on its own; seven minutes in two parts. Most of them use small invented shapes and need no data (KEEP). These need results of the pipeline or the packed city: `attic_test` (300 s), `facade_rules_test`, `ground_edges_test`, `ground_level_test`, `in_landmarks_test`, `places_own_test`, `shops_test` (217 s), `squares_test`, `street_test`, `test_trees`. After a rule in the pipeline has changed, they fail until the city is packed again.

| Test in a page | What it finds |
|---|---|
| `tests/paper.page.mjs` | the drawing is white by day and dark by night; run it after every change of a shader |
| `tests/gbuffer.page.mjs`, `tests/packing.page.mjs`, `tests/trees.page.mjs`, `tests/leaves.page.mjs` | layers of the picture, packed textures (`--only etc --tier low --webkit`), tree pictures, trembling of leaves |
| `tests/walk.page.mjs`, `tests/skate.page.mjs`, `tests/audio.page.mjs` | walking, skating (START, SECONDS), cost of the sound |
| `tests/visit_page.mjs --all` | takes the picture away and kills the page in many moments; the player must come back to the same place |
| `tests/ui_start.mjs`, `tests/ui_pages.mjs` | title and all pages of the interface; `ui_pages` needs `src/ui/demo.html`, which no release contains, so it runs only on the working folder |

### 3.4 Places of Budapest inside the tests

There is no common file of places. Each test holds its own numbers, and each will fail or prove nothing in another city. First step for a new city (NEW, small): write `tests/places.json` with names and coordinates and let the tests read it. You need a start, the busiest crossing, two quiet streets, a hill, an old quarter, a bridge, a large station, a famous building with stairs, a street with trams. Coordinates come from `where.py`.

| File and line | What it holds | What to do |
|---|---|---|
| `tests/air.test.mjs`:51 to 56 | sun of 21 June and 15 January; "the noon sun stands in the south" | values of an almanac for your city; the north, if it lies in the south |
| `tests/ui_logic.test.mjs`:22 to 25, 38 to 42 | sunrise, sunset, clock with summer time | the same |
| `tests/ui_logic.test.mjs`:54 to 58 | search without Hungarian accents | names in your script |
| `tests/audio.test.mjs`:82 to 87 | a loud crossing, a quiet hill, the river, the Basilica | four places of yours |
| `tests/piers.test.mjs`:8 to 12 | piers of the Chain Bridge, flow to the south | your bridge, or leave the test out |
| `tests/tone.test.mjs`:17 | brightness of 314 photographs of Budapest by day | measure 100 to 300 photographs of your city |
| `tests/traffic.test.mjs`:14, 31, 58, 82 | cars keep to the right; four streets by hour; three crossings; a way out of town | left-hand traffic: turn line 14 round; your streets |
| `tests/transit.test.mjs`:25, 106, 159 | 450 to 900 vehicles at noon; two and two places | your timetable |
| `tests/skate_robot.test.mjs`:15, 34 | eight regions, four landmarks | your regions and names |
| `tests/enemy_streets.test.mjs`:73 | a street 13.5 m wide | one street that you know |
| `tests/landing_stages.test.mjs`:24 | lowest step at 97.4 m, river at 96.2 to 97.1 m | your water level |
| `tests/ground_far.test.mjs`:10 | regions 0_0, 1_1, -1_0 | three of yours, one with a slope |
| `tests/landmark_ways.test.mjs`:12 to 36 | ways through eight landmarks or so | new ways, one for each building one can enter |
| `tests/names_text.test.mjs`:36, 49 | Hungarian words, a street plate with a district | words of your language |
| `tests/ui_map.test.mjs`:14, 26 to 30, 33, 41, 44 | name of the river, streets, limits of the city (height 96 to 560 m), a building beside the title | yours |
| `tests/missions_data.test.mjs`:45, 91 | 40 tasks, 13 districts with three each | your number |
| `tests/skate_paths.mjs`:61 to 78 | two sloping streets | two of yours |
| `tests/play_ride.mjs`:9; `tests/play_growth.mjs`:9, 10; `tests/play_journey.mjs`:7 | nine targets and the start; a flight of 17 km at 220 m above the sea; five famous places | yours; flight 90 m above the highest roof |
| `tests/walk.page.mjs`:9, `tests/skate.page.mjs`:11, `tests/audio.page.mjs`:14, `tests/paper.page.mjs`:11, `tests/packing.page.mjs`:31, `tests/ui_start.mjs`:39, `tests/visit_page.mjs`:82 to 97 | one place each | the start |
| `tests/shops_test.py`:28, 32 to 38, 145; `tests/facade_rules_test.py`:169, 180; `tests/buildings_height_test.py`:21; `tests/buildings_roofs_test.py`:11; `tests/buildings_style_test.py`:24 to 43; `tests/squares_test.py`:37; `tests/in_landmarks_test.py`:22; `tests/ground_edges_test.py`:12; `tests/ground_level_test.py`:122 | houses, quarters and squares that somebody knew | the same rule with a house of yours |

### 3.5 Which tests to write first

1. Sun and clock (values of an almanac). Every picture depends on them.
2. Ten published heights and the water level, as in `pipeline/check_stage1.py`, lines 33 to 41. Everything stands on the ground.
3. One region opens without an error: `node tools/shot.mjs` ends with exit code 0.
4. Memory of a tablet with one region, then again with every new part.
5. Ten addresses that the person knows: the right house, the right height, the sign at the right door.
6. `landmark_solids` and a way through the first landmark, as soon as it stands.
7. The ride in the page (section 4) with four targets, as soon as the hero can skate.

## 4. The robots that skate and play

A robot presses keys and watches what happens. Nobody has to look. This was the best tool of the project: it found every error that ended the game.

| Robot | Command | What it does |
|---|---|---|
| random player and sensible player | `DATA_DIR=<packed city> ROBOT_MINUTES=20 ROBOT_LANDMARKS=all node --test tests/skate_robot.test.mjs` | without a browser, on the true ground: four rides (random or sensible keys, simple or advanced mode), then landmarks. Default: 4 minutes and four landmarks. `ROBOT_SEED` sends them elsewhere. |
| player of the tasks | `node tests/missions_play.mjs --reach --all` (25 s), `node tests/missions_play.mjs --all` (about 8 minutes) | first: can every place of every task be reached? Then: a careful beginner plays all of them. A task is given up after 600 s. |
| pilot in the page | `node tests/play_page.mjs tests/play_ride.mjs dir --size 480x270 --tier low --fps 30` | the whole real game with real keys for four minutes, a trick every five seconds. `--url` plays a release. |
| growth | `node tests/play_page.mjs tests/play_growth.mjs dir --size 480x270 --tier low --fps 30 --memory` | five minutes riding, five flying: what became more? |
| landmarks many times | `marks.mjs <part> <parts> 16 <seed>` | 16 rides of 20 s at every landmark, lists all faults. Not in the repository, see section 9. |

What counts as a fault stands in `tests/skate_robot.mjs`: a number that is lost, faster than 27.5 m/s, below the ground, longer than 0.35 s inside a house, a jump of the picture of more than 0.3 m, stuck for more than 5.6 s. A ride must also reach every state (riding, air, grinding, wall, balancing), get on by more than 150 m a minute, and cost less than 0.6 ms a frame.

What they found:

| Fault | Found by |
|---|---|
| the enemy's first visit after 40 to 60 s ended the game | ride in the page |
| 27 of 40 rides ended after 1.3 km, because of the traffic; none after the repair | ride in the page |
| on a wall that bends into a vault the page stood still for ever; the fault was in all versions | rides at the landmarks |
| 223 small faults at the landmarks in version 4 (one seed), 19 and 20 in version 5 (two seeds) | rides at the landmarks |
| 10 of 282 places of tasks stood inside things, 3 after the repair | reach test |

Limits: the player of the tasks plans no jump over more than 1.3 m, reads no text, and does not notice what is confusing. He won 39 of 40 tasks. The last one is his limit, not that of the game.

For another city: KEEP the robots, change the places (section 3.4). Let the ride in the page run after every merge of work, not only at the end.


(sections 5 to 9 are being written)
