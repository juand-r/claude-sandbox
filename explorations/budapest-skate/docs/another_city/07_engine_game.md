# 7. Engine, picture, speed, game, interface, sound: what can be taken over and what has to change

Read from the code on 28 and 29 December 2026 (commit 7a35d342; version 5.1 is online, version 6 is half finished). Numbers of speed and memory come from the reports of 26 and 28 December. Nothing was run for this chapter. "Inferred" marks a conclusion that nobody has tried.

Paths such as `render/sky.js` stand for `web/src/render/sky.js`. `pipeline/`, `tests/`, `tools/`, `docs/` and `web/index.html` begin in the folder of the game, `explorations/budapest-skate/`. BUILD is the folder for results between the steps (`pipeline/common.py:17`).

Marks: **KEEP** works for any city. **VALUE** means: change a number, a name or a table. **NEW** means: research, write or model again.

**The short answer**

- The engine, the skating, the hero, the enemy, the pencil drawing, the kinds of tasks, the pages and the synthesis of the sounds are general. They need new numbers and names at about 140 places in the code. They are listed here (7.2, 7.4 to 7.6, 7.10) as far as a systematic search found them.
- The 40 tasks, the districts with their views, the places to see, the names on the map and most sentences on the screen belong to Budapest. They are the real work of this area.
- One decision comes before everything else, because all packed files depend on it: the zero of the heights (7.2).

**Order of work in this area**

| Step | When | What | How one sees that it is right |
|---|---|---|---|
| 1 | before any data are packed | zero of the heights, centre of the map, area, districts (at most 16), side of the road on which people drive | the table "Limits of the world" in 7.2 holds |
| 2 | before the first picture | place, clock, seasons, keys of the saved game (7.2) | `node --test tests/ui_logic.test.mjs` with sunrise and sunset of the new city from an almanac |
| 3 | when the first regions are packed | start, view of the title, sunlight | `tools/shot.mjs` at noon: shadows fall to the right side for the hemisphere |
| 4 | when the map extract is read | districts, places of respect, names of the map page, table for the sound | `pack_game.py`, `pack_map.py`, `audio_places.py` end without a fault |
| 5 | when houses, water and bridges of the whole city are packed | tasks | `check.py`, scripted player, robot (7.4) |
| 6 | last | texts, places to see, size of the first load, trailer | 7.5, 7.7 |

## 7.1 The engine in one page

The game is a web page without a library and without a build step: 224 files of plain JavaScript modules in `web/src`, loaded as they are. It draws with WebGL2, the graphics interface of browsers. The browser never reads map data. Programs in `pipeline/` pack the city beforehand (chapter 04). Details: [ENGINE.md](../ENGINE.md).

**How one picture is made** (`render/renderer.js`)

1. The sky gives the direction and colour of the light and the exposure, that is, how bright the picture is made.
2. Four shadow maps are drawn: pictures of the depth as the sun sees it. They reach 24, 90, 320 and 1300 m (`render/shadows.js:7`) and are renewed every 1, 2, 6 and 30 frames (`:8`).
3. All solid things are drawn into the G-buffer: several pictures that hold colour, direction, roughness and motion of each pixel, but no light.
4. One pass over the screen computes sun, sky, lamps, reflections and haze. Darkness in corners is computed at half size.
5. Transparent things follow. In the play mode the pencil pass then turns every place without paint into a drawing.
6. A temporal filter joins several frames into a sharp picture and enlarges it from an inner resolution to that of the screen. Then come glow, tone curve, rain and snow.

**Features.** Each part of the game (City, Trees, Traffic, Paint, Audio ...) is a class in the list of `features.js:41`. With `late` = 1 or 2 it loads after the title. For a test one can start with a few parts only: `?parts=City,Sky`.

**The packed city.** It is cut into regions of 1024 m, each with 4 x 4 tiles of 256 m (`pipeline/common.py:23-24`).

| File | Holds | Loaded |
|---|---|---|
| `city/index.json` | list of regions, tables of surfaces | at the start |
| `city/r_*.bin` | ground, walls, roofs of a region | within 1200 to 2600 m, by quality level |
| `city/n_*.bin` | windows, street things, signs, trees | within 900 m |
| `far/` | every house of the city as a box, the land, the hills | a part at the start, the rest after the title |
| `sights/` | landmarks in three levels of detail | by distance |
| `game/`, `map/`, `ui/`, `traffic.bin`, `transit.bin` | rules, town map, fonts, lanes, timetable | start or on demand |

**What nobody has to touch for another city:** `core/` (without `season.js` and the names of keys), `render/` (without `piers.js` and the numbers in 7.2), and in `game/` everything that is called `skate*`, `tricks`, `chase`, `score`, `mission_*` (without `mission_end.js`), `enemy*` and `pamacs*`.

**Commands to look at it**

```
node tools/serve.mjs 8080                 # the game at http://localhost:8080, with ?tool=1 for a view without the title
node tools/shot.mjs out.png --at 1090,+1.7,-420 --look 60,8 --hour 15 --day 172 --weather clear --size 960x540 --stats
node --test tests/*.test.mjs              # not "node --test tests/", that fails
```

`--at` is x (metres east of the centre), height, z (metres south of it). A height with "+" counts from the ground, without it from the sea. `--look` is compass direction and degrees upwards.

**First thing in another container:** absolute paths of the old one stand in `pipeline/common.py:16-17`, `pipeline/game/places.py:17`, `tools/serve.mjs:11-12`, `tools/release.mjs:15`, `tools/facade.mjs:13` and in about twenty tests. `grep -rln /home/user pipeline tools tests` lists them.

## 7.2 Where the engine knows the city

This knowledge is spread over many files. Advice (inferred): before the second city, gather latitude, longitude, time zone, summer time, climate, box of the world, start and names in one new file, for example `web/src/core/place.js`, and let the files below read it. The third city then costs one file.

### Decide first: the zero of the heights

The river of Budapest lies 96 to 97 m above the sea, its streets at 100 to 110 m, and many constants have grown around these numbers. All region files hold heights as whole centimetres in 16 bits: 0 to 655.35 m (`pipeline/packlib.py:24`; `to_u16`, `:236`, stops when something lies outside).

**Rule (inferred, strongly advised): subtract or add one constant in the terrain step, so that the water, or the lowest street, lies at 96 to 100 m in the numbers of the game.** Write the constant down beside the origin in `pipeline/common.py`. I found nothing on the screen that shows a height above the sea, so no text becomes wrong. Then none of the following has to be touched, and cities by the sea, below the sea or on a high plateau work alike:

| Where | What is tied to the height |
|---|---|
| `render/sky.js:52`, `:57`, `:64`, `:366` | morning mist at 98 m, fog between 90 and 101 m, haze from 105 m |
| `render/air.js:15-23` | clouds from 760 to 1500 m, tops of the fog at 125 to 600 m |
| `render/clouds.js:15`, `:16`, `:224` | plane of the clouds at 1500 m, ice clouds at 9000 m; the eye is never taken as higher than 250 m below the clouds |
| `render/atmosphere.js:129`, `:138` | the eye at 0.15 km |
| `render/shadows.js:83` | middle of the shadow map of the whole city at 120 m |
| `world/lamps.js:32`, `:170-175` | ground under lamps: one byte from 95 m in steps of 1.4 m, up to 452 m |
| `game/paint.js:29` | paint climbs walls only between 86 and 596 m |
| `world/traffic_net.js:41`, `pipeline/pack_traffic.py:638` | lanes: 16 bits around 200 m, so -127 to 527 m |

With water at 97 m there is room for 355 m of relief under lamps, 430 m for streets with traffic and 558 m for ground and houses. A city with more needs other units there.

### Place, sun and clock

| What | Where | Budapest | Another city |
|---|---|---|---|
| Latitude, longitude | `render/atmosphere.js:169`; once more for the stars in `render/sky.js:345-346` | 47.4979 N, 19.0402 E | VALUE, in both files. The formula holds for the whole earth, also in the south |
| Time zone, summer time | `render/atmosphere.js:170`; once more in `render/sky.js:346` | UTC+1, one hour more from day 88 to 298 | VALUE, in both. Other countries change on other days or never |
| "Now in Budapest" | `ui/day.js:54`, `ui/explore_bar.js:28-30` | `Europe/Budapest` | VALUE: name of the zone, words |
| Search for noon | `ui/day.js:17` | between 10 and 14.5 o'clock | widen where the sun is highest later than that: western Spain in summer, western China |
| Dawn, golden hour, blue hour | `ui/day.js:25-28`, used in `ui/explore_bar.js:24` and `:71-72` | sun at 1.5, 6 and -4.5 degrees | the function answers "null" when the sun never gets there, and the bar does not ask. By calculation this begins above 60.5 degrees of latitude in midwinter; the button would then lead to 0:00 |
| Stars | `render/sky.js:138-145` | the brightest that rise here, down to declination -29.6 | VALUE: south of the Mediterranean add Canopus, Alpha and Beta Centauri, the Southern Cross |
| Moon | `render/sky.js:246-251` | always full, opposite the sun | KEEP |
| Day and hour of the start | `core/loop.js:23`, `ui/title_view.js:12` | day 172, 15:30 | VALUE: day 355 in the south |
| Evening and night at the end of the game | `game/mission_end.js:5` | 20.6 and 21.7 o'clock, midsummer | VALUE: sunset, and 65 minutes later |
| Hours with lit windows | `core/loop.js:84-85` | full until 21:30, few after 1:00 | VALUE where people live later |

### Seasons and climate

All of these are days of the year in the northern temperate zone.

| What | Where |
|---|---|
| Leaves come 88 to 122, autumn colour 262 to 300, fall 300 to 332, dry grass 170 to 290 | `core/season.js:8`; **copied by hand** in `audio/city.js:58` and `audio/scenes.js:18` |
| Shift of each kind of tree, evergreens | `world/tree_models.js:105-106` |
| Lawns, fallen leaves, hedges | `world/grass_shaders.js:17-18`, `:93`, `:98-99`; `world/grass.js:79`; `world/lines.js:86` |
| How long snow lies, season of the mist | `render/air.js:28`, `:40`, `:61` |
| Temperature: -0.5 degrees in January, 22 in July. Clothes and people outside follow it | `world/people_wear.js:20` |
| Birds, crickets, thunder, crows of the winter | `audio/birds.js:10-19`, `audio/city.js:86-88`, `:131`, `world/birds.js:24` |
| Kinds of weather that the player can choose, with snow | `render/air.js:15-23`; the bar shows what the table holds (`ui/day.js:59-61`) |

For the southern hemisphere the sun keeps the real day, and everything in this table gets the day plus 182 (inferred: one function in `season.js`, used by all lines). In the tropics leaves stay (`seasonAt` gives 1), and snow is taken out of the table of weathers.

### Colours that were measured in Budapest

The exposure and the tone curve follow 314 day and 23 night photographs (`render/exposure.js:5`, `:8`). The white balance follows 39 (`render/sky.js:163-166`). They describe how photographs look, not this city: KEEP. The haze of a clear day (`render/atmosphere.js:51`) is a VALUE for desert or sea air. The brown of the river (`render/water.js:5`) is a VALUE. The glow of the city over the night sky (`render/sky.js:157`) is a VALUE for a much larger or darker city. All water flows to the south with one metre a second (`render/water.js:25`): VALUE, and zero for a sea.

### Limits of the world

| Limit | Where | Budapest | What happens beyond it |
|---|---|---|---|
| Size of the release: 256 MiB in 512 files (limit of the host) | `tools/release.mjs` | 236.6 MB in 462 files for 228 km2 of city, 278 regions | the release stops. **This is the tightest limit: plan at most about 230 km2 of dense city** |
| Box of the paint map: x -8704, z -12544, 22.5 x 20.5 km | `game/paint.js:14` | thirteen districts | VALUE: box around the new area; now its sides are multiples of 1024 m, its corner of 256 m |
| Area of the city, for the share that is painted | `game/paint.js:27` | 228 km2 | VALUE |
| Box of the town map | `ui/map_page.js:21` | -8.7 to 13.7 km, -12.5 to 7.8 km | VALUE |
| Streets of the map page | `ui/map_data.js:7` | 16.4 km from the centre in each direction | choose the centre in the middle of the area, not in the old town |
| Boxes of the far city | `pipeline/pack_far.py:27` | 32.7 km from a fixed corner | VALUE: corner |
| Hills on the horizon | `pipeline/pack_far.py:29` | 60 x 60 km, a height every 240 m | KEEP |
| Lanes of the traffic | `pipeline/pack_traffic.py:51-52` | 13.1 km around the point (2500, 2300) | VALUE: origin |
| **Height of far walls: one byte of half metres** | `pipeline/pack_far.py:124` | 127.5 m | **cut without a word: a tower loses its top in the distance and in the far shadows** |
| Districts | `pipeline/pack_map.py:289`, `ui/map_data.js:5` | 13 | at most 16 (one bit each) |
| Corners of ground or roofs in a tile of 256 m | `pipeline/pack_ground.py:286`, `pipeline/pack_buildings.py:129` | 65,536 | stops with the name of the region |

## 7.3 Budgets and speed

A draw is one order to the graphics chip. A quality level (`core/settings.js:10-13`: low, medium, high, ultra) is guessed from the name of the chip (`:32`). While one plays, the inner resolution follows the measured time of a frame (`ResolutionControl`, `:51`).

| What | Budget (level high, 1920x1080) | Measured |
|---|---|---|
| draws in a frame | 600 | 106 to 394 at 14 places |
| triangles in a frame | 2 million | 0.6 to 1.8; from hills 2.0 to 2.3 |
| textures | 350 MB | 346 MB |
| textures and buffers on a tablet | 230 MB | 226 to 233 riding, 181 to 187 with the map open |
| main thread | 5 ms a frame | 7 ms in half of the frames, on a machine of 2.1 GHz |
| download until the title can be left | 11 MB | 7.6 MB |
| download until one stands in the city | none | about 35 MB |

**How this was judged without a graphics card.** The browser draws with a software renderer (SwiftShader). Its milliseconds say nothing. Counted work does: draws and triangles (`tools/count.mjs`), pixels drawn twice (`tools/overdraw.mjs`), memory (`tools/memory.mjs`, with `--query compress=bc` for a computer and `compress=etc` for a tablet), time and garbage of the main thread (`tools/frames.mjs`), download (`tools/loading.mjs --rate 1 --stay 5`), the game in WebKit, the engine of Apple's browsers (`tools/webkit.mjs`, after `apt-get install webkit2gtk-driver`). Nobody has measured a real graphics card or a real iPad. A person with a normal computer should do that early in the next project, because it decides what the budgets are worth.

**What brought most**

| Measure | Effect |
|---|---|
| Blocks hidden behind houses are not drawn (`render/hidden.js`) | Andrássy út: 1.04 instead of 2.72 million triangles |
| Far shadow maps draw boxes instead of regions (`render/shadows.js:11`), street things in rings and sectors | worst frame after a jump: 5.2 instead of 8.2 million triangles |
| Simple ground beyond 500 to 700 m (`world/ground_far.js`) | city seen from Gellért Hill: 569,000 instead of 749,000 triangles |
| Textures packed on the spot in the form that the chip knows (`core/compress.js`) | 347 instead of 432 MB at the same place |
| Only what the title shows comes first | title can be left after 7.6 instead of 13.1 MB |

**What the tablet taught.** Version 5 held 307 to 387 MB, and the page lost its picture when the map opened. The cure had four parts. The map borrows the memory of the game's own picture instead of adding canvases. Pictures inside are smaller (each inner pixel costs 30 bytes, each finished one 9.3). The place is written down every 3 seconds (`core/visit.js`), so a page that lost its picture returns to the same place. After each such accident it starts one step thriftier (`core/settings.js:22-23`).

**Rules to keep**

1. A new part asks `seen(view, box)` in `render/hidden.js` before it draws.
2. No new lists, objects or texts in loops that run in every frame, and `hyp()` from `core/math.js` instead of `Math.hypot`, which left 190 KB of garbage in each frame.
3. Work above 1 ms is cut into slices.
4. Every new texture goes through `core/compress.js`.
5. After every merge: `count.mjs --list` at a fixed list of 14 places (title, narrow street, boulevard, avenue with trees, large square, bridge, park, wooded hill, estate, old town, highest hill by day and by night, flight at 400 m, crossing in the rain at night; the list is not in the repository), `memory.mjs`, one long ride (`node tests/play_page.mjs tests/play_ride.mjs <dir> --size 480x270 --tier low --fps 30`), and pictures in **both** modes. Once the paper of the drawing had turned grey and only the finished city had been looked at.
6. At most three browsers at a time (`tools/shot.mjs:15` holds a lock), none while the city is being packed.

**What another city changes here.** From a high place nothing is hidden. The view from the highest hill or tower decides the budget, so count it as soon as the regions around it are packed. Density decides the size of the files. Budapest needs about 1 MB for each km2 of dense city, all things included (236.6 MB for 228 km2).

## 7.4 The game

**The rules in short** ([GAME.md](../GAME.md)). The city is a pencil drawing. Tricks give points when they are landed, and a landing paints a circle of 10 to 60 m in the real colours. A combo multiplies up to 10 times; a repeated move pays a half, a third and so on. Each of 13 districts has three tasks. When all three are done, a wave of colour runs through the district. After the last district comes one last run in the evening. In 283 places of respect (places of worship, memorials, cemeteries) tricks give nothing, no task begins, and the enemy does not enter.

**What stays.** Skating with all its numbers (`game/skate_feel.js`), 48 tricks as a table (`game/tricks.js`), points, paint, camera, the eight kinds of steps of a task, the enemy's behaviour. All of it is independent of the city, because edges to slide on and walls to ride are found in the collision shapes while one plays.

**Hero and enemy are Hungarian figures.** The hero is a puli, a herding dog with cords, on inline skates. The enemy is a housepainter's lime brush with the paper hat that Hungarian painters fold. They work anywhere as they are. A new hero means a new body, coat and poses: large. The contract between hero and physics is in [PAMACS.md](../PAMACS.md), the original order in [briefs/day1_2_independent-parts.js](briefs/day1_2_independent-parts.js), that of rules and enemy in [briefs/day1_3_game-systems.js](briefs/day1_3_game-systems.js). This is a question for the person, at the start.

**Credit.** The idea comes from "Off the Page: skate through Vancouver" by Dan Luu (`ui/credits.js:3`). Section 10 of [reference.md](../reference.md) lists what may not be taken over. Both stay in every city.

### Districts and tasks for a new city: the procedure

Needed first: the map extract, the terrain, the bridges, houses and water of the whole city, and the finished landmarks (tasks may lead over roofs). All commands run in `pipeline/` with the Python of the project (chapter 03).

**1. Read the map.** `python game/osm.py` writes `BUILD/game/osm.pkl` (two minutes, 1.3 GB of memory). KEEP.

**2. Districts.** Choose 8 to 16 areas. With fewer the game is short; more than 16 do not fit the mask. If the official ones are too many or too large, join quarters (inferred). Then change:

- `pipeline/common.py:25`: the first word of the names of their boundaries on the map
- `pipeline/game/districts.py:20-24`: short name and one colour taken from a thing of the place
- `pipeline/game/districts.py:26-40`: for each the picture from above when it is finished: point looked at, place of the camera, metres above the ground. These were set by hand
- `pipeline/pack_map.py:295` and `ui/map_data.js:5`: the numerals in the same order, or other short signs

`python game/districts.py` simplifies the outlines, checks that no place lies in two districts or in none, and that each camera sees its sight at least 4 m above every roof.

**3. Places of respect.** `python game/respect.py` takes places of worship by general tags (`pipeline/game/respect.py:18`). The words for victims, martyrs and war graves are Hungarian (`:19`), two lists are written by hand (`:22-23`), and names come from `name:hu` (`:40`, `:50`, and `game/places.py:115`). All VALUE. Read the resulting list through: a memorial that is missing here becomes a place to do tricks on.

**4. Find candidates.** The repository has no program for this; the 40 tasks were chosen by reading the map and an encyclopedia. For a run without a person (inferred) let a small new script list for each district what the forms need:

| Form of a task | Word in `author.py` | What the map must have |
|---|---|---|
| ride through gates | `go` | a promenade, pedestrian street or path of 150 m and more |
| tricks in a place | `tricks` | a named square, open ground of 25 to 60 m |
| slide on edges | `slide` | railings, quays, long kerbs or low walls |
| gather blots | `collect` | a pedestrian street or a park with paths (`on_paths`) |
| race a vehicle | `race` | a tram, train or cog line as a relation (`routes.rails`) or a street with a slope |
| paint a street | `paint` | a street or quay with houses |
| face the enemy | `enemy` | a street of 60 m and more with houses |
| find something | `find` | a small sight that one can stand beside |

Give each district three different forms, and spread the famous places over the districts.

**5. Write them** in `pipeline/game/tasks.py`. Every way is a route on the map, so no line is typed by hand:

```
vaci = R.route([(1290, -1105), (1160, -910), (930, -420), (805, -205)])     # east, north in metres
task("v3", "V", "Váci utca", "Fővám tér to Vörösmarty tér", "One true sentence about the place.", (vaci, 12), [
    collect("Ten blots of paint fell into Váci utca. Bring eight.", [at(vaci, R.length(vaci) * (k + 0.6) / 10.4)[0] for k in range(10)], need=8, path=vaci),
    tricks("The whole square is watching: 1500 points in one combo.", 806, -196, 42, points=1500)])
```

Heights and time limits are computed: a limit is 1.25 times the ride of a player who only holds "forward", plus 4 s. For the fact, `python game/wiki.py hu:Title --find word` shows the sentences of an article; write in your own words and note the source as in [sources/game.md](../sources/game.md). `python game/tasks.py --draw v3 --out DIR` draws the task on the map.

**6. Check and pack.** `python pack_game.py --only v3`, then without `--only`. It writes `web/data/game/*.json` only when `game/check.py` finds no fault. It refuses among others: a gate in a house, in water or in a place of respect; ground that cannot be reached on foot; a way through houses; a place more than 25 m from any street; a rival faster than its real model (`:33`) or outside 0.90 to 1.12 of the player's time (`:32`); a task of less than 45 or more than 300 s; titles above 34, facts above 200, sentences above 118 letters (`:30`).

**7. Prove that they can be won**

| Proof | Command | What it shows |
|---|---|---|
| rules | `node --test tests/score.test.mjs tests/districts.test.mjs tests/missions.test.mjs tests/missions_data.test.mjs` | a scripted player who does what the texts say wins every task (one minute) |
| ways | `DATA_DIR=BUILD/web2 node tests/missions_play.mjs --reach --all` | every place can be reached over the **packed** ground |
| robot | the same without `--reach` | a careful beginner with the real physics wins in time |
| page | the long ride of 7.3, rule 5 | the whole game runs in a browser |

On version 5 the robot won 39 of 40. In the last one he jumped into a fenced car park and planned no jump out of it. **No person has played the tasks.**

**What went wrong the first time, so that it is planned now**

- After the heights of the ground changed, six tasks stood in water or could not be reached. So run step 6 and the proofs again after **every** change of terrain, bridges or water.
- A lap whose goal is its start was won at once. The check for shortcuts exists since then.
- The map knows gateways that the packed houses close, and the packed lake was 7 m wider than the one on the map. Only `--reach` finds such things.
- Painting a street takes 1.6 to 2 times as long as riding it.

**8. Four places in the code:** first task (`game/missions.js:18`), place where a rider stands when nobody says otherwise (`game/skate.js:22`), a point outside all districts that turns real at the end (`game/districts.js:13`), cameras and sentences of the last evening (`game/mission_end.js:8-9`, `:36`, `:42`).

## 7.5 Interface

[INTERFACE.md](../INTERFACE.md) describes pages, keys, touch, photo mode and the decisions behind them. All of that is KEEP. Its last section describes the state of 23 December and was not renewed.

**Words.** Every sentence stands as English text in the code. There is no file of texts and no way to change the language; a second language would be NEW and large. Words that name the city:

| Where | What |
|---|---|
| `web/index.html:6-7`, `:118` | search text, description, first sentence |
| `ui/hud.js:93`, `:97`; `ui/menu.js:67`, `:75-77`; `ui/ui.css:161-163` | "kerület", "Budapest", the ticket with thirteen fields and a stamp |
| `ui/start.js:11-12`, `ui/map_page.js:27`, `:33`, `ui/map_labels.js:11`, `:42` | names of loading parts, heading of the map, name of the river along its course |
| `ui/credits.js:2-12` | sources with licences: new for every city, see chapter 03 |

**Title.** The word "Pamacs" is painted by strokes that were set by hand (`pipeline/pack_ui.py:314`). The flight behind it has its path in `ui/title_view.js:8`, and **the same numbers must stand in `pipeline/pack_far.py:32`**, because the first file holds only what this flight sees. `tests/far_title.test.mjs` compares them. Choose a slow flight over water or a wide square towards the best-known building.

**Town map.** `pipeline/pack_map.py` makes it from the map extract. By hand are: about 130 street names that are written first (`:51`; the program stops when one does not exist), two ranks of sights (`:65-73`), usual names instead of official ones (`:74`), and Hungarian words for baths and lookouts (`:93`, `:99`).

**Places to see.** 29 views in `ui/places.js:4-34`. They were chosen by hand. A script then computed height, direction and free sight against all houses, but **this script is not in the repository**. Write it again: ground from `packlib.Terrain`, plus 1.6 m; houses from `P.houses()` in `pipeline/game/places.py`; line to the sight free except for its last 60 m. Then look at one picture of each.

**Letters.** Fonts hold Latin letters only (`pipeline/pack_ui.py:30-35`). The search throws away everything except a to z and digits (`ui/names.js:3`), so names in Greek, Cyrillic, Chinese or Arabic are never found. The map draws letter by letter from one texture of 1024 x 640, of which Budapest needs 500 rows (`ui/map_glyphs.js:12`): enough for another alphabet, not for thousands of Chinese signs, and Arabic letters would not join (inferred).

**Size of the first load.** After the last packing run `node tools/loading.mjs --rate 1 --stay 5` and put the number into `ui/start.js:6` and `web/index.html`. A test compares the two.

**Keys of the saved game.** `core/save.js:9`, `core/settings.js:109`, `core/visit.js:11`, `game/paint.js:323` begin with "pamacs". Two cities on one web address would read each other's state (inferred). Give each city its own word.

## 7.6 Sound and music

See [SOUND.md](../SOUND.md). About 200 sounds are computed in the browser, without recordings and without a download. `node tools/sound.mjs` renders scenes into files, `tools/sound_report.py` measures them. **Nobody has listened to the game.** The person should open `web/sound_room.html` with headphones once.

| Part | What is Budapest about it | Mark |
|---|---|---|
| Skating, points, weather, cars, buses, boats | nothing | KEEP |
| Trams | tones measured on a recording from Budapest; the door signal is our own (`audio/recipes_city.js:37-90`) | KEEP |
| `audio/places.js`: noise of streets and green in cells of 128 m, 60 churches, banks of the river | everything; made by `python pipeline/audio_places.py` | run again |
| that script | Christian churches only (`pipeline/audio_places.py:35-36`), river by its tag or the word "Duna" (`:38`), three Hungarian words for church (`:83`) | VALUE |
| Bells | four quarters, the hour, long ringing at noon and at six (`audio/bells.js:43-50`); the noon bell is a Hungarian custom | VALUE; other faiths NEW |
| Birds, crickets | eight kinds of Central European birds with season and hour (`audio/birds.js:10-19`, `audio/recipes_birds.js`) | VALUE for dates; other continents NEW, measured on free recordings as in [sources/sound.md](../sources/sound.md) |
| Traffic over the day | rush hours at 7 and 17 (`audio/city.js:29`) | VALUE |
| Music | composed bar by bar. Tunes are built like old Hungarian folk songs: falling lines, a second half a fifth lower (`audio/composer.js:11-19`) | VALUE: scales, forms and weights after a look at the music of the new place; medium |

A call to prayer or temple music should not be imitated without asking the person.

## 7.7 Trailer

The film is made from the real game, picture by picture, so the slow software renderer does not matter. The commands stand in the [README](../../README.md) under "Trailer". Four tools:

| Tool | What it does | For another city |
|---|---|---|
| `tools/trailer.mjs` | runs the game in even steps of 1/60 s and saves 30 pictures a second; `--stills 3` gives a few pictures of each shot | KEEP |
| `tools/trailer_shots.mjs` | the shots: place, hour, weather, path of the camera, robot that skates | NEW, all of them |
| `tools/trailer_score.py`, `trailer_cut.py` | own orchestral tune with 100 beats a minute; every cut lies on a beat of 18 pictures | tune KEEP or NEW; list of cuts VALUE |
| `tools/trailer_cards.mjs` | the last card with title and credits | VALUE |

Measured: the first film of 57 seconds took 52 minutes from the order to the file, the second of 67 seconds 40 minutes, with most shots reused.

What the person wanted after the first film, and what should be done at once next time: begin in full colour with the most dramatic flight, no text except the last card, cinematic music.

What went wrong: a picture has to be read in the same call that draws it, or it is black. Passing hours are too fast for the slow eye of the game, so the exposure is set in each picture. Look at three stills of each shot before filming. Places for the skating shots were found by a script that is not in the repository: load the regions around a place as `tests/skate_world.mjs` does, let `goodPlayer(seed)` of `tests/skate_robot.mjs` ride for 40 s, and note slides and wall rides longer than 0.7 s and jumps longer than 1.1 s.

## 7.8 Other times and layers

The person wants to exchange the layer of today (cars, clothes, shops) for another time later. [ERAS.md](../ERAS.md) lists which part stands where. Nobody has tried it. Two rules follow for every city: things of today get kinds of their own, and they are never built into ground, houses or game. The best preparation costs nothing: keep the year of construction wherever a source gives it (in Budapest 4,157 of 241,129 houses have one).

## 7.9 Faults that would be inherited

The full list is [issues.md](../handover/issues.md). In this area:

| Fault | Where | What to do |
|---|---|---|
| No shadows beyond about 1300 m | `render/renderer.js:168` reads `g.cityReady`, which nothing sets | set it when the far city is loaded, with a map of 2048 at most, or the budget of textures breaks |
| Views from hills slightly above 2 million triangles | far boxes have ten triangles each, regions have no coarser level | flat boxes beyond 4 km |
| Textures at 346 of 350 MB; about 60 MB more in a window of 2560x1440 (computed) | `render/shadows.js`, `world/marks.js` | decide whether the budget holds there |
| Flicker of wires and railings while moving was never judged | needs a graphics card | the person looks |
| On sloping castle walls the picture jumps by up to half a metre | `game/skate_wall.js` | open |
| Task ix2 is not won by the robot | it plans no jump above 1.3 m | open |
| Sound, tasks and speed were never tried by a person | | ask for one hour of play |

**Documents that say something else than the code:** GAME.md allows a rival 103 percent of the player's time, `pipeline/game/check.py:32` allows 112. `issues.md` and two reports name `tools/textures.mjs`, which is gone; `tools/memory.mjs` does its work. The head of `pipeline/pack_map.py` looks for colours in `ui/map_draw.js`; they are in `ui/map_look.js`.

## 7.10 Everything that is only true for Budapest

Most of it is listed where it matters: 7.2 (place, seasons, heights, box of the world), 7.4 (steps 2 to 8), 7.5 and 7.6. The rest in `web/src`:

| Where | What | Without it |
|---|---|---|
| `render/piers.js:6-16` | foam at the piers of eight bridges, measured on their models | empty list |
| `world/paving.js:10`, `:139-140`, `:213`, `:263` | drawn paving of famous squares, read from aerial photographs | general paving |
| `world/landmarks.js:16`, `:22` | wheel that turns, hours of the chairlift | empty table |
| `world/traffic_boats.js:83`, `world/traffic_draw.js:107`, `world/facade/outfits.js:2` | hours of the boats, yellow of the taxis, opening hours of shops | VALUE |
| `world/people_wear.js:9`, `:16`, `:40` | shares of skin and hair colours, heights of people | VALUE |
| `pipeline/pack_landmarks.py:39` | colour of the floodlight of each monument | warm light |

**Check at the end that nothing is left:**

```
cd web/src && grep -rlE 'Budapest|Danube|Duna|Parliament|Margaret|Basilica|Gellért|Andrássy|Oktogon' --include=*.js .
```

Today this names 29 files. In the new city every remaining hit must be a remark about where a number came from. The tests hold places of Budapest too: `air`, `audio`, `landing_stages`, `missions`, `missions_data`, `names_text`, `piers`, `traffic`, `ui_logic`, `ui_map`, `ui_start`, `visit_page`, and `far_title`, which holds the flight of the title. They must get places of the new city, not be deleted.

## 7.11 Other kinds of city

| Kind | What breaks or is missing in this area |
|---|---|
| Southern hemisphere | The sun is right. Seasons are half a year off (`core/season.js:8` and its two copies). Bright stars are missing (`render/sky.js:138`). At 15:30 the light of the title comes from the north-west: choose the flight for it |
| Other latitude, time zone | Constants stand twice; noon after 14:30 and days without a sunrise fail (table in 7.2) |
| People drive on the left | Lanes are counted from the right kerb (`world/traffic_net.js:4`, `:136-141`). Whoever comes from the right goes first (`world/traffic_sim.js:190`), cyclists keep to the right (`:81`), buses give way to the right (`world/transit.js:34`, `:251`). In the pipeline: `pack_traffic.py:141-142`, `:312-334`, `:427`; `objects_traffic.py:3`, `:126`, `:467-478`; `objects_furniture.py:533`; `objects_parking.py:146`; `transit_paths.py:487`; `transit_road.py:127`. Idea (inferred): run these steps on a mirrored map (east times -1), where left becomes right, and mirror the result back; the vehicles then need doors on the other side. Large |
| Other script | Search, fonts, letters of the map (7.5). Greek and Cyrillic: new fonts and one line in `ui/names.js:3`. Chinese and Arabic: another way to draw names |
| Sea coast | The sound knows only rivers (`pipeline/audio_places.py:38`); a sea is a line on the map, not an area. Waves are those of a river (`render/water.js:3-8`), without surf. The water flows (`:25`) |
| No river | Lists of piers and banks empty, no boats (not tried). Title and last evening need another scene |
| Towers over 150 m | Cut at 127.5 m in the distance (`pipeline/pack_far.py:124`). Shadow maps end at 1300 m and take houses up to 700 m away (`render/shadows.js:9`), so long evening shadows are missing. Fewer things are hidden, so more is drawn |
| High altitude | Solved by the zero of the heights. The deeper blue of thin air needs `render/atmosphere.js:129`, `:138` |
| Poor map data | Tasks need streets and paths that are connected, because every way is a route on the map (`pipeline/game/routes.py`). Without them points must be set by hand and `NEAR_WAY` in `check.py` loosened |
| No timetable | Races need only the line on the map. Without rails race a car; `TOP` in `check.py:33` holds six kinds of vehicles |
| Other climate | Seasons, temperature and kinds of weather (7.2), birds (7.6) |

## 7.12 What another city needs

Effort for one agent, estimated: small under an hour, medium one to four hours, large more.

| Part | Where | Budapest | Mark | What to do | Effort |
|---|---|---|---|---|---|
| Engine, skating, tricks, points, paint, enemy, hero, pencil | 7.1 | general | KEEP | nothing | none |
| Zero of the heights | `pipeline/common.py`, terrain step | sea = 0, river at 97 | VALUE | one constant, before packing | small |
| Absolute paths | 7.1 | this container | VALUE | replace | small |
| Place, sun, clock | `render/atmosphere.js:169-170`, `render/sky.js:345-346`, `ui/day.js:17`, `:54` | 47.4979 N, 19.0402 E | VALUE | set, new numbers in the test | small |
| Seasons, temperature, weathers | table in 7.2 | temperate, north | VALUE | shift or replace the days | small, tropics medium |
| Stars | `render/sky.js:138-145` | seen from 47 N | VALUE | add southern ones | small |
| River: colour, flow, foam | `render/water.js:5`, `:25`, `render/piers.js:6-16` | brown, to the south | VALUE | photographs, models of the bridges | small |
| Box and area of the city | `game/paint.js:14`, `:27`, `ui/map_page.js:21`, `pipeline/pack_far.py:27`, `pipeline/pack_traffic.py:51-52` | 22.5 x 20.5 km, 228 km2 | VALUE | set | small |
| Far towers | `pipeline/pack_far.py:124`, `world/far.js:42` | up to 127.5 m | NEW with towers | unit of 1 m in both files | small |
| Shadows beyond 1300 m | `render/renderer.js:168` | missing | NEW | set `cityReady`, small map | medium |
| Districts | 7.4, step 2 | thirteen | VALUE | names, colours, views | medium |
| Places of respect | `pipeline/game/respect.py:18-23` | Hungarian words | VALUE | words of the language, read the list through | small |
| Finder of candidates for tasks | not there | by hand | NEW | small script | medium |
| Tasks | `pipeline/game/tasks.py` | 39 and a last run | NEW | write, check, prove | large |
| First task, start, last evening | `game/missions.js:18`, `game/skate.js:22`, `game/districts.js:13`, `game/mission_end.js:5-9` | Korzó, Basilica, river | VALUE | set, look at pictures | small |
| Words with names | 7.5 | English and "kerület" | VALUE | replace | small |
| Title word | `pipeline/pack_ui.py:314` | Pamacs | KEEP | only with a new name: strokes by hand | medium |
| Flight of the title | `ui/title_view.js:8`, `pipeline/pack_far.py:32` | river, Parliament | VALUE | same numbers in both | small |
| Names of the town map | `pipeline/pack_map.py:51-99` | 130 streets, two ranks | VALUE | new lists | medium |
| Places to see | `ui/places.js:4-34` | 29 views | NEW | choose; write the lost script | medium |
| Fonts, search, letters | 7.5 | Latin | KEEP, or NEW for another script | fonts, one line, or another way to draw | small; Chinese, Arabic large |
| Credits | `ui/credits.js:2-12` | sources of Budapest | NEW | with chapter 03 | small |
| Keys of the saved game | 7.5 | pamacs | VALUE | own word for each city | small |
| Sound of places | `pipeline/audio_places.py` | churches, Danube | VALUE | words, run | small |
| Bells, birds | `audio/bells.js:43-50`, `audio/birds.js:10-19` | Hungary | VALUE or NEW | customs, species | medium |
| Music | `audio/composer.js:11-19` | Hungarian forms | VALUE | study, new weights | medium |
| Tests with places | 7.10 | Budapest | VALUE | new places | medium |
| Trailer | `tools/trailer_shots.mjs` | 16 shots | NEW | shots; tune can stay | medium |
