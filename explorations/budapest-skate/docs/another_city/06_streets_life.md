# 6. Ground, streets, water, transport, people, trees, shops: what lives between the houses

This document covers everything in the city that is neither a house nor a landmark. For each part it says what the program does alone, which numbers belong to Hungary, what was made by hand, and what another city has to bring.

Numbers and line numbers were read in the code and the data of the main checkout on 28 and 29 December 2026. "(report)" means: taken from a report, not measured again. "(inferred)" means: my conclusion, not tried.

## 0. Before you start

Words are explained in [README.md](README.md). Four more: **the map** is OpenStreetMap, whose lines and points carry "tags", pairs such as `highway=residential`. A **near file** exists for each region and holds what is only seen from less than 900 m: road paint, street things, fences, wires, signs, walking lines. A **kind** is one sort of street thing, for example `lamp_park`. **By rule** means that the map is silent and the program decides.

Seven facts:

1. **The map gives lines, not surfaces.** Streets are middle lines. Widths, kerbs, pavements, lamps, half of the fences and every parked car are rules, and the rules were written after Budapest.
2. **Order:** heights, ground, objects and transport, packing. A change of the ground makes nearly all later steps necessary again: about three hours for the city.
3. **Some leftovers of Budapest stop the program, others act without a word.** The second sort is the danger: section 10.
4. **Traffic on the right is built in at many places.** There is no switch (section 5.3).
5. **Heights must lie between 0 and 655 m above the sea,** for moving cars below 527 m, for boats below 327 m (section 11).
6. **Signs can only show Latin letters** (section 8.4).
7. **No model of a street thing is in the repository, only the scripts that make them,** because `.gitignore` excludes `web/data/` (section 3.4).

Documents that stay valid and are not repeated here: ground [ground.md](../sources/ground.md), [terrain.md](../sources/terrain.md); things and where they stand [STREET.md](../STREET.md), [objects.md](../sources/objects.md); transport [transit.md](../sources/transit.md), [VEHICLES.md](../VEHICLES.md), [WIRES.md](../WIRES.md); fences, walls, steps [LINES.md](../LINES.md); [PEOPLE.md](../PEOPLE.md); [TREES.md](../TREES.md).

## 1. The ground

### 1.1 What is made, with which command

The ground is one net of polygons without gaps. Each has a class (carriageway, pavement, square, lawn, yard, track bed, water), a surface (what it is made of) and a lift (how far it lies above the road). Paint, kerbs, rails, fences and steps are lines on top of it.

```
cd pipeline ; PY=/home/user/budapest-raw/venv/bin/python
$PY ground.py --part 0 4       # and 1 4, 2 4, 3 4: side by side, if the memory allows
$PY ground.py --join           # -> BUILD/ground.pkl
$PY ground_check.py partition  # gaps and overlaps
$PY ground_check.py width      # our widths against streets that have a width tag
```

After a change in a `ground_*.py` file raise `VERSION` (`ground.py:30`). Otherwise kept results are used and you see no change.

**How one sees that it is right.** The test of gaps said 0.0006 percent, and yet the Danube was missing south of the Chain Bridge. Only a look at a picture found it. So draw the classes of the whole city and lay the real map beside them: rivers, parks, railway yards, motorways.

### 1.2 What comes from the map and what is a rule

| Thing | Known from the map | By rule | Where |
|---|---|---|---|
| Width of the carriageway, about 3,400 km (report) | width tag 195 km, number of lanes 1,117 km | measured between house fronts or fences 726 km, class of the street alone 1,359 km | `ground_roads.py:26-52` |
| Pavement | rarely | up to the house front in the dense town, else 2.2 or 1.6 m | `ground_roads.py:35-42` |
| Grass beside the road, yards, plots | nearly never | satellite picture, width of the space, kind of the houses | `ground_sides.py:20-28`, `rest_classes` (`ground_partition.py:237`) |
| Fences | 40,549 pieces | 48,250 pieces | [LINES.md](../LINES.md) |

The widths are 0.90 m wrong in the median (report). First task in another city: run `ground_check.py width` and change the lane widths until the middle of the error is near zero.

Greenness comes from the free satellite Sentinel-2. Tile and dates are values: `ground_green.py:24-30` (tile 34TCT, six dates with leaves, three without). The thresholds, 0.15 (`ground_sides.py:21`) and 0.20 (`ground_partition.py:43`), are for March, when trees are bare and lawns are green. Where trees never lose their leaves, or lawns are brown in winter, find the thresholds anew on places that you know from photographs.

### 1.3 Numbers that belong to Hungary

| What | Value | File and line |
|---|---|---|
| Lane by class | motorway 3.75, primary 3.3, unclassified 3.0, residential 2.9 m | `ground_roads.py:26-28` |
| Parked cars: parallel, slanting, upright, half on the pavement; cycle lane | 2.05, 4.6, 5.0, 1.1; 1.5 m | `ground_roads.py:32-34` |
| Corner radius | 1.5 to 10 m by class | `ground_roads.py:43` |
| Lift: pavement, tram bed, bus stop, tram stop, railway platform | 0.12, 0.06, 0.18, 0.30, 0.55 m | `ground_sources.py:31` |
| Kerb left at a crossing, at a drive | 0.02, 0.03 m | `ground_lines.py:27` |
| Track gauge 1435 mm | 1.505 m between the middles of the rails | `pack_marks.py:43`, `pack_lines.py:47` |
| Lines: normal, bus lane, stop line | 0.12, 0.25, 0.50 m | `ground_marks.py:15-17` |
| Dashes and gaps in town, on fast roads | 3 and 6, 6 and 12 m | `ground_marks.py:18` |
| Unbroken before a stop line, before a zebra | 20, 30 m | `ground_marks.py:19` |
| Zebra | stripes 0.5 m, 4 m long | `ground_marks.py:21` |
| Cycle lanes, line between walkers and cyclists, bus stops | yellow | `ground_marks.py:420,465,652-666` |
| Word on the road | BUSZ | `ground_marks.py:148` |

They come from the Hungarian highway code and the decree on road signs (11/2001 KoeViM). Every country has such a decree. Task for one helper: find it, fill this table with the paragraph for each number, change the constants.

### 1.4 Squares with a paving of their own: made by hand

`squares.py:69-106` holds 19 squares and streets as polygons in metres, each with a pattern that the graphics chip computes (`web/src/world/paving.js`). Empty the list `SQUARES` first; the ordinary paving takes its place. Later take the ten squares that every visitor crosses, with photographs from above and from eye level, describe each in words and metres, then write one entry each. One helper did six in round 4 ([report](../handover/reports/round4_squares.txt)); five famous places stayed plain for want of photographs.

### 1.5 Fences, walls, steps

`lines_panels.py` makes 46 panels (pieces of fence, wall, railing, hedge). `pack_lines.py:70-81` holds the lists from which a fence without a tag gets its look, by the kind of house behind it: guesses by eye. Change the lists; model new panels only for what the city has and we do not. New panels go to the end of the list.

Six rules that cost three rounds of repair:

- **Height of walls.** The map gave a quay wall 8 m, counted from its foot under water; the program put 8 m on top of the quay, a false wall along the river. Now one rule holds (`wall_heights.py:24-32`): a wall that holds ground ends a little above the higher side. `python walls_check.py` lists walls that stand more than 1.3 m above the ground; look at the longest thirty.
- **Steps** have a usual height (0.155 m, `pack_lines.py:37`) and end at the kerb. The map draws them to the middle of the street: 1,060 of 4,161 flights.
- **Two levels side by side.** A height model has no walls, and the map lacks most of them: between the two roads of a quay lay a heap of stone that covered a lane. `bank_walls.py` makes a wall of such a bank. Look along every road that runs below another one.
- **Ends of bridges.** The concrete rim of a bridge (0.4 m wide, 12 cm high) also ran round its ends: a kerb across the road at 462 of 587 places, and nobody saw it for five versions, because all pictures were taken from the middle of bridges. Stand at the foot of ten ramps.
- **Undersides of bridges.** Whoever turns a triangle round so that it is seen from below must turn its heights round too. Ours kept the old order: level bridges looked right, and on every ramp black sheets stood up to some metres out of the road, from the first version to the sixth. The sweep over all lanes did not find it, because it asks for the surface that is nearest to the lane; one picture from a ramp did. Count: `pack_ground_check.py`, line "undersides"; test: `tests/deck_ends_test.py`.
- **Pavements beside slopes** are wavy if only the carriageway is levelled. `terrain_paved.py` (step 2 of `pack_all.sh`) levels them too.

### 1.6 Other faults that came up

| Fault | Cause | How to find it |
|---|---|---|
| 32,527 houses, and lamps, trees and cars on 62 km2 were missing | one step used the city, another all regions that touch it | use `common.packed()` in every step, never `core()`; count things for each region and look at the zeros |
| Grass and mud lay on the roadway of 366 bridges, 1.8 hectares in all; a main road was a meadow with lane markings on it | ground without a name lies 12 cm above the level of the street, also below a bridge that rests on the ground | `tests/bridges_ground.test.mjs` measures it over the whole city; `pack_ground.sink()` lowers the ground there |
| A kerb across the whole road where a bridge begins, at 462 of 587 ends | the raised edge of the bridge ran round its ends too | look along the road at the foot of five bridges; `ground_decks._onward()` |
| Two green triangles in the road at the same places, outside the city limit | a repair worked only inside the limit | choose two of the five bridges outside it |
| No lane markings on any bridge | "this surface is a bridge" was stored as 0.5 in a picture and asked for with "at least 0.5"; a picture rounds. Ask with a distance: 0.45 | the same five places |
| Grey plain, 10 m wide, between road and house | no rule for grass strips in outer districts | stand in ten ordinary streets far from the centre |

## 2. Water, bridges, boats

### 2.1 What is tied to the Danube

| What | Where | For another river |
|---|---|---|
| Name in the map; its polygons by number | `terrain_water.py:69-73`, `pack_traffic.py:392`; `:391` | name in the local language; numbers from the map |
| Usual level, fall by river kilometre, places of the kilometres | `terrain_water.py:22-23`, `river_km` in `terrain_extra.json`, used at `terrain_base.py:147`; 96.5 m once more for the boats, `pack_traffic.py:456` | NEW: a line along the river with distances, one level |
| Stretch where all banks are upright walls; heights of quays that no satellite saw | `ground_slopes.py:88`, `terrain_base.py:52-54` | NEW, or an empty range |
| Current: to the south, 0.9 m/s; colour: brown silt | `web/src/render/water.js:25,5` | measure the colour on photographs |
| Mist at 98 m above the sea | `web/src/render/sky.js:52`, once more `web/src/render/weather.js:136` | level of the water plus 1.5 m |
| Foam at the piers of bridges, 37 places typed in | `web/src/render/piers.js:6-16` | NEW. Do not empty the list: eight slots are always read, and an empty slot gives foam on all water (inferred from the formula). Put eight entries a thousand kilometres away |

Level and fall came from the laser satellite ICESat-2, 22 passes. It covers the world and is free. The usual height models put the river several metres too high.

### 2.2 Stages, stairs into the water, boats

`landing_stages.py` makes pontoons and gangways from the piers of the map, and 12 ships that never leave, by their numbers. Empty `SHIPS`, `PONTOON_AREAS` and `AFLOAT` (`:31-44`), run it, and see what the map gives. `river_stairs.py` cuts 35 stairs into the quay. The test that decides is `tests/landing_stages.test.mjs`: it walks every gangway from land to pontoon and back.

Moving boats: list `FLEET` in `web/src/world/traffic_boats.js:17-23` (model, how many by day and at night, speed). `pack_traffic.py` makes three ways: down, up, and a round that ends at 1600 and -1900 m north (`:429`): change both numbers.

### 2.3 Sea, canals, no river

**Sea coast: missing, NEW, large.** The map draws the sea not as an area but as a line, `natural=coastline`, with land on its left. Our programs read the line and make nothing of it; the sea would become a hole that is filled with yards (inferred). What to do:

1. Get polygons of the sea: ready-made at https://osmdata.openstreetmap.de/data/water-polygons.html (page opened on 29 December; licence not read), or close the coastline at the border of the area.
2. Give them to `terrain_masks.river_and_lakes()` and to `ground_sources.py:128` as water, with one fixed level, 0 m.
3. Beach: the class `sand` exists. Harbour walls: the quay code, with your own range in `ground_slopes.py:88`.
4. Water to the horizon beyond the last region, longer waves (the table in `water.js` ends at 23 m), no current.

**Canals: small.** Canals of the map that lie within 40 m of the river take its level (`terrain_water.py:24`), others a level from their shore. Many low bridges come with them: the clear height over "the river" is 9.6 m (`decks.py:39`).

**No river: small** in this document; [04_pipeline.md](04_pipeline.md), 5.1 and 7, names every place that was found. Three places here expect one and stop (inferred): `terrain_base.py:147`, `measure_fall` in `terrain_water.py:81`, `river` in `pack_traffic.py`. Return empty results there and skip stages and stairs. Lakes and ponds work without a river. "The river" is elsewhere the largest piece of open water (`packlib.py:191`), so a large lake takes its place.

## 3. Things in the street

### 3.1 What there is

`pipeline/prop_kinds.py` lists 185 kinds: 156 stand in the street, 29 on roofs. Briefs: [street.js](../handover/street.js), keys `lamps`, `signs`, `small`, `figures`, `cars`, and `wires` for the roofs.

| File in `pipeline/props/` | Kinds | True only here (lines in `prop_kinds.py`) |
|---|---|---|
| `lamps.py` | 14 | park lantern `:16`, historic candelabra `:18-19`, ornate mast `:206` |
| `signals.py`, `signs.py` | 4, 10 | arm for traffic on the right `:27`, ZONA `:34`, BUDAPEST `:36`. The other signs look as in most of Europe |
| `stops.py`, `masts.py` | 9, 8 | stop posts of the transport company `:40-43`, metro `:46-47`, riveted tram mast `:51` |
| `seats.py`, `small.py` | 10, 38 | park bench `:59`, hire bicycle `:83-85`, letter box `:86`, blue pump `:87`, ticket machine `:91` |
| `boards.py`, `figures.py`, `play.py` | 16, 19, 14 | advertising column `:109`, flags `:117-119`, kiosk `:122`; words: section 8.2 |
| `cars.py` | 14 | Zhiguli `:171`, Trabant `:172`, yellow taxi `:173`, number plate |
| `attic.py` | 29 | white stacks of the Castle `:204`, many tall brick chimneys as such |

So about 25 of 156 kinds are the face of Budapest. The others can stay in a European city. Elsewhere look again at signs, signals, masts, power poles, hydrants, containers and cars.

### 3.2 How many, and where they come from

`python objects.py` makes `BUILD/objects.pkl` in eleven steps, about ten minutes ([objects.md](../sources/objects.md)).

| Thing | In the city | On the map | By rule |
|---|---|---|---|
| Lamps | 100,332 | 17,398 | 82,934 |
| Traffic lights | 8,329 | 6,553 | 1,776 |
| Signs | 15,247 | 3,074 | 12,173 |
| Shelters at stops | 1,804 | 617 | 1,187 |
| Masts for wires | 15,490 | 1,354 | 14,136 |
| Bollards | 6,127 | 2,534 | 3,593 |
| Parked cars, street name plates, tables of cafes | 242,739, 28,012, 7,365 | 0 | all |

Counted in the file of 26 December, that of version 5.1, over all 278 packed squares. [objects.md](../sources/objects.md) has smaller numbers: those of 23 December for the thirteen districts alone.

Only from the map: 11,311 benches, 9,361 bins, 10,140 hydrants, 3,642 stops, 3,092 statues and plaques, 21,851 shops and other places with a front. With a poor map these are missing without a message. Then write a rule, for example one bench each 40 m on park paths, one bin at each stop.

### 3.3 The way of one new kind, from research to the street

1. **What is missing?** Look at forty ordinary street photographs from ten districts. Write down each thing higher than 30 cm that is in three of them. Each one stays, gets another colour (`TINTS`, `prop_kinds.py:214`), or is new.
2. **Photographs.** `pipeline/facades_ref/commons.py` reads Wikimedia Commons slowly and keeps the pages; `pipeline/landmarks_ref/crawl.py` lists a category, `photos.py` loads chosen files with author and licence. Three views: front, side, in its street. Write title, author, licence and what you took from it into `docs/sources/street.md`. No pixel goes into the game.
3. **Words and metres first.** Height, width, parts, colours, distance between two of them, side of the pavement. Scale in the picture: a person 1.75 m, a kerb 0.12 m, a car 1.5 m high.
4. **Name.** One line at the **end** of `KINDS`: `"news_box": ("small", 250, "yellow box for newspapers, 1.2 high, window in front")`; 250 is the distance in metres at which it vanishes. The place in the list is the number stored in all packed files: never insert, never sort. At most 255.
5. **Model.** Metres, z up, origin on the ground, front towards -y:

```python
@prop("news_box")                                              # in pipeline/props/small.py
def news_box(k):
    k.material("paint", "#ffffff", rough=0.5, tint=True)      # white: takes the colour of the copy
    k.material("pane", "#20262a", rough=0.1, kind="glass")
    with k.use("paint"): k.box(0.45, 0.40, 1.20)               # width, depth, height
    if k.lod == 2: return                                      # seen from far: one box
    with k.use("pane"): k.box(0.36, 0.02, 0.35, 0, -0.205, 0.70)
```

   100 to 700 triangles near, a fifth of that in the middle, 30 far. Edges on which one can slide go into `info={"edges": ...}`. All rules: [STREET.md](../STREET.md), "Props".
6. **Export.** `python props/small.py preview /tmp/a.png news_box 0` draws it alone. `python props/small.py news_box`, then `python pack_library.py`. Kinds without a model are left out with a message, so the list may be ahead of the models.
7. **Place it.** If the map knows the thing: one line in `objects_furniture.py`, as `:543` for letter boxes, its group in `KINDS` there (`:36`), and the pair in `FROM` (`prop_kinds.py:227`; a name that stands twice is twice as likely). If not: a rule in the same file, after the pattern of `bollards` (`objects_furniture.py:230`). Then `python objects.py`: it runs only what is out of date.
8. **Look at it in a real street,** with two regions only:

```
BUDAPEST_REGIONS="0,0 1,0" $PY pack_props.py
$PY near_test.py /tmp/try 0,0 1,0
DATA_DIR=/tmp/try node ../tools/shot.mjs /tmp/a.png --at 873,+1.7,-122 --look 262,-6 --hour 12.5 --size 960x540
```

9. **Judge** at 2, 10 and 40 m, by day and at night, beside the photograph.
10. **Whole city:** `python pack_props.py`, then `python pack.py near`.

What went wrong most often: things stood in each other, on crossings, in parked cars (`props_tidy.py` moves them now) or on the road (`masts_places.py`); a statue stood twice where a landmark brings its own (`landmark_solids.py`); shelters looked like sheds until their glass became a fine veil (`pattern="lattice"`).

### 3.4 Make all models again

`pack_all.sh` only joins the models. In a fresh container one script makes them. The typefaces of section 8.4 and the result of `transit.py` have to be there first (order: [04_pipeline.md](04_pipeline.md), 3.1):

```
cd pipeline; ../docs/another_city/scripts/make_models.sh
```

It makes everything under `web/data` that belongs to no city: surfaces, window pieces, panels of fences, street things, vehicles, people, trees, interface. Its last step, `pack_library.py`, joins them. It was tried once in an empty checkout: everything up to the second tram came without a fault in about six minutes, the rest was not reached.

Two things are not in it: the landmarks ([document 05](05_houses_landmarks.md)), and the letters for signs. `names_glyphs.py` takes them from the names of the city. Step 22 of `pack_all.sh` (`pack_names.py words`) runs it by itself.

### 3.5 Lamps decide the night

The kind follows from the place (`objects_lamps.py`): 31 to 34 m apart by class of street (`:39`), on wires between the houses in narrow streets (`:45`), 45 percent white light instead of yellow (`:37`, a guess). Two lists name the streets with historic lamps, `HISTORIC` (`:53`) and `LARGE` (`:62`), in small letters without accents. Replace both. If a name does not match, there is no message.

## 4. Public transport

### 4.1 From the timetable to moving vehicles

| Step | Command | Result |
|---|---|---|
| Timetable in the format GTFS: tables in a zip file, published by most large cities | download to `RAW/bkk_gtfs.zip` (`transit_base.py:12`) | trips of one weekday (`:17`) |
| Way of each line on rails or lanes, seconds instead of minutes, a vehicle for each trip | `python transit.py` (`--fresh` forgets kept results) | `transit.pkl`, `rails.pkl` |
| Heights along the ways | `python pack_transit.py times`, later `library` | `web/data/transit.bin`, 0.8 MB |
| Wires and their masts | `python pack_wires.py`, then `pack_props.py` | part of the near files |

Result here: 35 tram, 48 bus and 14 trolleybus lines, 5 suburban railways, a cogwheel railway, a funicular, a children's railway; about 580 vehicles at noon. `transit_check.py` compares with published lengths (`:28-29`) and places of squares (`:40`). Replace these tables, do not delete them.

### 4.2 What the reader of the timetable takes for granted

| Trap | Where | What to do |
|---|---|---|
| Days are read from `calendar_dates.txt` only. Many timetables put the weekdays into `calendar.txt`: then trips are missing **without a message** | `transit_gtfs.py:58-60` | read both, take away entries of type 2; compare the number of trips of ten lines with the web page of the company |
| Four kinds of routes are known: 0 tram, 11 trolleybus, 109 suburban railway, 3 bus. Others (900 tram, 700 bus, 2 railway, 4 ferry, 7 funicular) are left out **without a message** | `:15` | count the kinds in the file first, fill `ROUTE_MODE` |
| Seven tables must be there, also `shapes` and `pathways`, which not every city has | `:13` | without them it stops (inferred) |
| Line 3600 is the cogwheel railway, from 900 up are night buses | `:14,16` | change |
| Each line needs its types of vehicle | `transit_vehicles.py:190` | start with one usual type for each mode, fill in the table later |

### 4.3 No timetable

The pattern is `transit_extra.py`. It makes two lines without the file: the children's railway from typed minutes (`:24-36`) and the funicular from an interval (`:38-41`: 8 to 22 h, every 600 s, 95 s for the ride). `special_lines` (`:172`) adds them to the rest. For a whole city:

1. Take lines and stops from the map: relations with `type=route` and `route=tram` or `bus`. Our programs do not read them; this reader is NEW.
2. Write one table: line, first and last departure, minutes between two vehicles in the morning, by day, in the evening. The web page of the company nearly always says it. If not: 6, 10 and 15 minutes, marked as a guess.
3. Call `_pattern` (`:79`) for each direction with the distances of the stops.

Effort large.

### 4.4 A city without trams, or with other vehicles

Nothing has to be removed: rails, wires, masts and tram stops appear only where the data have them (inferred).

- **Buses** are alike in most of Europe (`vehicles/road_noses.py`, `road_bus.py`). First day: change colours (`transit_vehicles.py:21-35`) and the painted name of the city (list in section 12).
- **Trams and trains:** one script for each type. Two types of the busiest lines are enough for a first version.
- **Double-deck buses, monorails, cable cars, elevated railways:** NEW. Trains find a bridge that the map has; no program builds the columns and stations of an elevated line.
- **Displays** write line and destination with a typeface of the player's machine (`web/src/world/transit_signs.js:13`). Other scripts work there (inferred).
- **Metro:** only entrances and signs. Stations are typed in by line (`objects_names.py:76`); a station that is missing there stops the program.

Three faults to expect, all with rules by now ([VEHICLES.md](../VEHICLES.md)): several vehicles on the same metre of a stop, because timetables have whole minutes; trains that pass through each other on single tracks; old articulated trams that turn about the wrong points.

## 5. Cars, taxis, traffic lights

### 5.1 All of it is a guess, and easy to change

| What | Here | Where |
|---|---|---|
| Types of parked cars | hatchback 36, sport utility 22, estate 16, saloon 14, small 6, van 5.5, oldtimer 0.5 percent | `objects_parking.py:30` |
| Colours | white 21, grey 20, black 17, silver 13 percent, others below 9 | `:36-37` |
| Parking places taken | inner city 88, estates 74, villas 36, houses 30 percent | `:43` |
| Taxi | yellow by law | `:38`, `web/src/world/traffic_draw.js:107`, model `car_taxi` |
| Number plate | three letters without vowels, hyphen, three digits; white, blue band | `web/src/world/plates.js`, `number_plate` in `props/cars.py` |
| Moving cars: by class of street, by hour, at most | 70 to 180 by quality | `traffic_crowd.js:15`, `traffic.js:27` |
| Lights | cycle 64 s: green 34 and 20, amber 3, red with amber 2 | `traffic_net.js:21` |

Red with amber before green is not used everywhere: look it up.

### 5.2 Moving traffic

`python pack_traffic.py` (45 s, 1.7 GB) makes one net of lanes, lights and boat ways, `web/data/traffic.bin`, 0.96 MB. Places are 16-bit numbers of 0.4 m round the point (2500, 2300) (`pack_traffic.py:51`): streets farther than 13.1 km from it stop the program. Lights reach 24.9 km from a corner in the south-west (`pack_traffic.py:52`). Set both to the new area.

Jams that never end had four causes here, and every map has them (found on 2 January 2027; details in [VEHICLES.md](../VEHICLES.md), "How the cars drive"): cars drove into a crossing that was full behind (`web/src/world/traffic_cross.js` keeps them out); lanes ended in a hook of a few centimetres and had no way on; lanes of the two carriageways of a wide road lay in each other (`pipeline/lanes_apart.py`); and lanes went on counting cars that were gone. To find them in a new city, put your busiest crossings into `tests/traffic_crossings.test.mjs` first: it says for each who stands, who was taken away, who touched whom. Four sets of drivers for each crossing, because one alone showed a jam only in some of them.

### 5.3 Traffic on the left

Britain, Ireland, Japan, India, Australia and others need it. These places assume the right-hand side:

| Step | Lines |
|---|---|
| Paint: order of lanes, arrows, cycle lanes, parking | `ground_marks.py:160,216,438-477,510-515,637-641`, `ground_roads.py:93-128` |
| Lights, signs, stops behind the kerb | `objects_traffic.py:3,57,126,296,389-390,467-478`; `objects_furniture.py:533` |
| Parked cars: side and direction | `objects_parking.py:146,348` |
| Lane of the buses, stops at the kerb | `transit_road.py:4,127-164,203-215,246`, `transit_paths.py:39,166,192,487` |
| Net of lanes, boats | `pack_traffic.py:11,14,137-156,312-334,427,688`, `traffic_ways.py:46-66` |
| Browser: lanes, turns, who waits | `traffic_net.js:4,13,99-105,153-158`, `traffic_sim.js:84`, `traffic_cross.js:82-83`, `transit.js:34,46-56,251-260` |
| Models: signal arm, doors of buses, seat of the driver | `props/signals.py`, `vehicles/road_bus.py`, `props/cars.py` |
| 86 of 100 people keep to the right | `people_crowd.js:103` |

To change the sign at each place is long and easy to get wrong. A shorter way (inferred, not tried): the mirror image of a city that drives on the left drives on the right.

1. Give the steps of the first five rows a mirrored map: east becomes minus east; `left` and `right` change places in the tags (`cycleway:left`, `parking:left`, `sidewalk:left`), and the order in `turn:lanes` is reversed.
2. Let them work unchanged, and mirror their results back: east, and all angles.
3. Leave `traffic.bin` mirrored, so that the traffic program needs no change, and mirror only where a car is drawn, made solid or asked for.
4. Draw words and bicycles in the paint mirrored, so that they come out right.
5. Export mirrored models of buses and signal arms (turn the corners of each triangle round too).

Proof: one crossing with lights, a picture from above, and the traffic tests. One owner for all of it, in the first round, because paint, lights, stops and parked cars depend on it.

## 6. People and birds

Figures, clothes and movements are made by formulas, without any picture or scan ([PEOPLE.md](../PEOPLE.md)). `python people/make.py` makes them in 1.5 minutes, `python pack_walks.py` makes the walking lines.

| What is Budapest about them | Where | For another city |
|---|---|---|
| Clothes follow a temperature: -0.5 degrees in January, 22 in July | `web/src/world/people_wear.js:20` | two monthly means of the city |
| 14 skin tones, 93 of 100 people from the first eight; hair; colours of clothes | `people_wear.js:9-15,40` | after photographs of crowds there. Clothes that we do not have (sari, abaya, sun hat) are NEW shapes in `pipeline/people/` |
| 35 full squares and streets with radius and number of people | `pack_walks.py:53-57` | NEW: about twenty. A name that is not on the map **stops** the program |
| 14 stations, 14 parks, 8 bridges | `:59,67,70` | the same |
| How full ordinary streets are: small ones, main roads by metres from the middle, pedestrian streets | `:62-66` | count, as described below; the metres follow the size of the inner town |
| Middle of the city: same names farther than 4.5 km from it are not meant | `:75,146,414` | change |
| Curves of the day by kind of street | `web/src/world/people_walks.js:7-13` | late dinners in the south, an empty noon in hot countries |
| Pigeons on squares, crows on meadows in winter, gulls over the river | `pack_walks.py:43-44`, `birds.js:24` | other birds are NEW |

About 250 people live round the player at high quality. How many belong in a street was counted only at the end, on 98 street photographs with a known place, direction and hour: the guesses were three times too high, on main roads outside the centre ten times ([PEOPLE.md](../PEOPLE.md), "The count"). Count before you set the density. It takes one helper one to two hours: photographs from a service of street pictures (KartaView, Mapillary), a detector of people that runs without a graphics chip, thirty pictures by eye to know its faults, and the crowd of the game asked for the same views without drawing. Leave out the years of the pandemic, and do not count people whom parked cars would hide. Then set `SIDE` and `MAIN` in `pack_walks.py`.

## 7. Trees

30 shapes, 39 species, 769,614 single trees, 43.4 km2 of woods ([TREES.md](../TREES.md); its 604 thousand are the count of 23 December, without the squares round the thirteen districts). Only 23,719 trees are on the map. 718,646 come from a free height map of all crowns of the earth (Meta and WRI, 1 m, [trees.md](../sources/trees.md)): place, height and width are measured, the species is drawn by lot from a table. That works for every city.

1. Look for a register of street trees; many cities publish one. Else count the trees with a species on the map and look at twenty street photographs.
2. `MIX` (`objects_species.py:134-172`): shares for street, park, villa, house, estate, court, cemetery, waste land, river, farm. Take out the nine named parks and `GREAT_PARKS` (`:173`).
3. `STREET_SPECIES` (`:180`) and `AVENUES` (`objects_trees.py:63-72`): streets known for one species, each with a source.
4. `SPECIES` (`objects_species.py:14`) and `WORDS` (`objects_species.py:66`): a new species needs a name, the words by which the map calls it, height, width, and one of the 30 shapes with colours in `LOOKS` (`trees/species.py:64`).
5. **Palms, umbrella pines, bamboo, baobabs: NEW,** large for the first palm, because the program grows only trunks that divide.

Seasons: `web/src/core/season.js:8`. Leaves come from day 88 to 122, turn from 262, are gone at 332. A species may shift them or be `evergreen`. Two mistakes to avoid: crowns as closed round balls (cure: holes, hanging twigs, dark hollows) and trees that all stand exactly upright. Since version 6 they lean towards the light, which the map of visible sky gives in any city; `STRAIGHT` in `web/src/world/tree_field.js` lists the species that grow straight and needs the new ones.

## 8. Words: shops, plates, rooms

### 8.1 What may be invented

- Names of shops, cafes and museums come only from the map, as plain letters without logos.
- A shop window of which the map knows nothing gets a **word without a name** (hairdresser, shoes) or an empty board; in well-known streets rather the empty board. A word that is not true is worse than none, and no word may repeat a real shop within 70 m.
- No invented person, firm or year. The first version had made-up names on 1,150 memorial plaques; now one plate without readable text stands for all.

### 8.2 What has to be translated

| Words | Where | Amount |
|---|---|---|
| Word, form, typeface, colours for each kind of shop | `names_rules.py:38-107` | 75 kinds |
| Words for shops that the map does not know: usual, visitors', fine streets | `names_rules.py:117-129` | 98 words |
| Fine streets (a name that is not on the map stops the program), visitors' quarters | `:132,135` | 28, 2 |
| Chains and their colours | `:141` | 49 |
| Words in a name that tell the kind of place | `objects_places.py:198-226` | patterns |
| Words on glass, posters, boards inside | `rooms/glass.py:43-166`, `prints.py:56-100`, `backs.py:59-521`, `fronts.py:516,740`, `middles.py:868` | many |
| Posters, kiosks, memorials outside | `props/boards.py:68-755`, `props/figures.py:969,1085-1408` | many |
| Street plates: line of the district, Roman number, plate by district | `pack_names.py:154-159`, `names_rules.py:166-177` | NEW layout after ten photographs |

Give all of it to one helper who writes the language well, with one rule: only words seen on photographs of shop fronts of this city.

### 8.3 How a sign gets to the right door

The first hotel that was checked had its sign 19 m from the door. 35 of 100 signs were more than 2 m off, because the program chose shop windows by lot and then moved the names to them. Keep the order that holds now: the address decides the wall, the point on the map decides the metre along it, and only then the window is made there (`objects_fronts.py`, `pack_shops.py`, `pack_names.py`). Hotels and theatres have the name over the entrance; places upstairs or in a yard get a small plate at the door.

Before you move one sign by hand, look at the place's own page or at a photograph. For the same hotel the notes of this project held a "right place" on the long wall for five days. The hotel's own page shows its door on the cut corner, under a half-round black canopy, which is where the program had put the sign.

This needs addresses with street and number. Where houses are numbered by block, as in Japan, only the point is left: expect signs on the wrong side of corners.

### 8.4 Typefaces and other scripts

Eight typefaces for signs belong in `RAW/fonts/names` (`names_glyphs.py:28-31`), six files for posters in `RAW/fonts` ([street.md](../sources/street.md)). They are not in the repository. All come from https://github.com/google/fonts, folder `ofl/`. `names_glyphs.py` makes one picture of all letters, 2048 x 1792 pixels, 64 for the height of a line.

| Script | Today | What to do | Effort |
|---|---|---|---|
| Latin, other accents | a letter missing in `LETTERS` (`:32`) loses its accent | add it; a typeface without it stops the program (`:156`) | small |
| Greek, Cyrillic | `plain()` (`:141`) empties the name: the shop shows the word of its kind (a message says so), the street plate stays empty (inferred) | add the letters, choose typefaces that have them (of the eight, Oswald, Playfair Display and Lobster have Cyrillic, none has Greek) | medium |
| Chinese, Japanese, Korean | the same | only signs that occur, one typeface, 40 instead of 64 pixels (`EM`, `:24`): 2,000 signs need about 2048 x 3000 pixels (computed; 6000 at 64) | medium |
| Arabic, Hebrew | the same; letters are set one by one from the left, without joined forms (`web/src/world/names_text.js:32-36`) | when the words are packed, replace each letter by its joined form and turn the order round; then the browser needs no change (inferred) | medium |
| Hindi, Thai, Tamil | the same | each word as one picture (inferred) | large |

Two more traps. Capitals are made in the browser with `toUpperCase()` (`names_text.js:51`): wrong for the Turkish i. And a second `plain()` (`objects_species.py:115`) makes street names comparable by throwing away what is not plain Latin: in another script **all** names become the same empty text, and every list by street fails (lamps, avenues, species). Its last line should be (tried on names in five scripts, not in the programs):

```python
return "".join(c for c in unicodedata.normalize("NFKD", s.casefold()) if not unicodedata.combining(c))
```

Map and menus have typefaces of their own: [07_engine_game.md](07_engine_game.md).

### 8.5 Places the person knows

One place can be made as it really is without a new program: an entry in `pipeline/places_own.json`, four steps in [STREET.md](../STREET.md). The first one, a small eating house, was made too elegant from guesses, and the person had to correct it twice ([kadar.md](../handover/round6/kadar.md)). So ask at the start for up to ten places, and for photographs of them.

## 9. Order of work for another city

| # | What | Effort | Waits for | Brief to copy |
|---|---|---|---|---|
| 1 | Forty street photographs from ten districts; decree on road signs; kinds of routes in the timetable; side of traffic; script | small | area | none |
| 2 | Empty the lists of Budapest (section 10) until the chain runs without them | medium | 1 | none |
| 3 | Typefaces; export all existing models (3.4); colours and city name on vehicles | small | 2 | none |
| 4 | Ground of four regions, look, then the city; widths; paint | medium | heights | [day1_1_city-data.js](briefs/day1_1_city-data.js), part `ground` |
| 5 | Traffic on the left, if needed | large | 4 | section 5.3 |
| 6 | River: names, level, banks. Sea: section 2.3 | medium, sea large | heights | [river.md](../handover/round6/river.md) |
| 7 | Objects: lamps, species, taxi, parked cars | medium | 4, houses | `day1_1`, part `objects and trees` |
| 8 | Transport | medium, without timetable large | 4 | `day1_1`, part `transit` |
| 9 | Words, typefaces, street plates | medium | 7 | `street.js`, key `names` |
| 10 | Full places, stations, parks for people | small | 7 | none |
| 11 | Pack; ten ordinary streets beside photographs, judged by somebody who built none of it | medium | all above | second step of `street.js` |
| 12 | Ten to fifteen new street things, those seen most | large | 11 | `street.js`, text `MODELS` |
| 13 | Two trams or trains of the busiest lines; the city's bus | large | 8 | `street.js`, keys `rails`, `road` |
| 14 | Paving of the ten best-known squares | large | photographs | [yards.md](../handover/round6/yards.md), item 3 |

Can wait: boats and stages, birds, roof things of another kind, words inside rooms, memorials with words.

**Tests of this area** (folder `tests/`; `python tests/x.py` or `node --test tests/x.test.mjs`): `street_test`, `squares_test`, `ground_level_test`, `ground_sides_test`, `lines`, `landing_stages`, `wires`, `transit`, `traffic`, `people_walks`, `trees`, `shops_test`, `names_text`. Eight of the thirteen hold typed places of Budapest (text search). Put known places of your city into them first, else a red test says nothing.

**How to use the briefs.** `street.js` holds a common text (rules, machine, downloads), one for models, and an entry for each part with its files and its task. Each part goes through three steps: an author (90 minutes), a critic who had not built it (30 minutes, at most 14 faults, each with a proof), an author again (60 minutes). Keep that. Change the places in which one has to look (Oktogon, tram line 2, Deak ter), the words for posters and the number of kinds. Add from the start what we learned late: stand in ten ordinary streets far from the centre; nothing may stand in anything else, count it; no invented names.

## 10. What acts without a message

These **stop** the program when they do not fit: `pack_walks.py:120,133,150`, `pack_names.py:356`, `objects_names.py:477`, `transit_extra.py:115`, `names_glyphs.py:156`, and lines without a type of vehicle (`options` in `transit_vehicles.py`).

These do **not** stop. They draw a piece of Budapest into your city, or leave something out. Empty or replace them first.

| Place | What it does |
|---|---|
| `objects_area.py:26-33,144` | the Castle: streets by name, 900 m round (-460, 456), 190 m round (30, -200); districts I, II, XI, XII count as villa districts; 560 m round (430, -1130) is a hill of its own kind |
| `objects_by_hand.py:20-47` | trees and lamps taken away; 86 lamps added round two arenas |
| `ground_partition.py:39` | finer ground within 3.5 km of (1300, 300) |
| `ground_slopes.py:88`, `terrain_base.py:52-54` | upright banks and heights of quays between two values of north |
| `terrain_extra.json` | heights of streets, edges, mounds, roofs, each with coordinates |
| `squares.py:69-106` | paving of 19 squares |
| `ground_sides.py:32` | seven boulevards that never have grass at their sides |
| `objects_lamps.py:53-64`, `objects_trees.py:63-72`, `objects_species.py:157-193` | lamps and species by street and park |
| `objects_parking.py:59` | a square without cars |
| `landing_stages.py:31-44,66`, `decks.py:43-44` | ships, pontoons, ramps by their numbers in the map |
| `pack_wires.py:64-71` | wires and masts on four bridges |
| `pack_walks.py:60,75,146,414` | a crowd at (3790, 6942); middle of the town |
| `pack_traffic.py:52,429,456` | origin of the lights; ends of the round of the boats; 96.5 m as level of the water where none is known |
| `web/src/render/piers.js:6-16` | foam at 37 places |
| `transit_gtfs.py:14-16,58-60` | kinds of routes and days that are left out |
| `pack_streets.py:161` | places beyond 16.4 km from the origin wrap round to the other side of the city |
| `objects_names.py:55-69,256,438`, `names_rules.py:138-177` | short names, fame of places, names that need no word, plates and names of the districts |
| `objects_places.py:178-187`, `rooms/own.py:180` | places by their number in the map; the wall of one eating house |

To find what I may have missed, from `pipeline/`:

```
grep -nE "\(-?[0-9]{2,5}(\.[0-9]+)?, *-?[0-9]{2,5}(\.[0-9]+)?\)" *.py          # pairs of numbers: places in metres
grep -nE "[áéíóöőúüű]|Duna|Buda|Pest" *.py */*.py ../web/src/*/*.js             # names and words
```

## 11. Other kinds of city

| Kind | What breaks, where | What to do | Effort |
|---|---|---|---|
| South of the equator | seasons, clothes and winter birds count the days of the north: `web/src/core/loop.js:86`, `tree_models.js:105`, `people_crowd.js:49`, `birds.js:24,29` | give all five the day plus 182, but not the sun; pictures for lawns from a leafless month there | small |
| Other latitude, time zone | nothing in this area; hours are local | temperatures, `people_wear.js:20` | small |
| Traffic on the left; other script; sea, canals, no river; no timetable | sections 5.3; 8.4; 2.3; 4.3 | | large; medium; large, small, small; large |
| Towers over 150 m | nothing here below 655 m above the sea; things on higher roofs stop the packing (inferred) | houses: document 05 | none |
| High city | heights are packed as centimetres in 16 bits: 655 m (`packlib.py:225,236`), moving cars 527 m (`pack_traffic.py:638`), boats 327 m (`:703`); all stop loudly. Typed heights do not: mist 98 m, haze 105 m (`web/src/render/sky.js:52,366`), lowest paint of the game 86 m (`web/src/game/paint.js:29`) | take one whole number of metres off all heights where the terrain is written, so that the water or the lowest street lies at 96 to 100 m. Then the typed heights can stay (inferred): [document 07](07_engine_game.md), 7.2 | medium |
| City at sea level | the typed heights; ground below 0 m stops the packing | add a number instead, in the same way | medium |
| Steep city | trams above 9 and buses above 16 percent are flattened (`pack_transit.py:29`) | raise the values | small |
| Wide city | 13.1 km for cars, 16.4 km for the streets of the enemy | move the origin, larger unit | small |
| Poor map | benches, bins, shops, names, addresses are missing | rules as in 3.2, words without names; tell the person | medium |
| Dry or tropical climate | thresholds for lawns, species, palms, clothes | sections 1.2, 6, 7 | large |

## 12. What another city needs

| Part | File and line (`pipeline/` where no folder is given) | For Budapest | Mark | What to do | Effort |
|---|---|---|---|---|---|
| Net of the ground, kerbs, partition | `ground.py`, `ground_net.py`, `ground_partition.py`, `kerbs.py`, `pack_ground.py` | program | KEEP | raise `VERSION` after changes | none |
| Lane widths, kerbs, paint | `ground_roads.py:26-52`, `ground_sources.py:31`, `ground_marks.py:15-28` | Hungarian code | VALUE | table from the decree of the country | medium |
| Colours of paint, word for bus | `ground_marks.py:148,420,465,652-666`, `pack_marks.py:38` | yellow cycle lanes, BUSZ | VALUE | the same | small |
| Track gauge | `pack_marks.py:43`, `pack_lines.py:47` | 1435 mm | VALUE | metre gauge, broad gauge | small |
| Satellite pictures for lawns | `ground_green.py:24-30`, `ground_sides.py:21`, `ground_partition.py:43` | tile 34TCT, March | VALUE | tile, dates, thresholds | medium |
| Paving of squares | `squares.py:69-106`, `web/src/world/paving.js` | 19 squares | NEW | empty first, ten later | large |
| Fences, walls | `pack_lines.py:70-81`, `lines_panels.py` | shares by eye | VALUE | lists by kind of house | small |
| River | `terrain_water.py:22-23,69-73`, `pack_traffic.py:391-392,456`, `web/src/render/water.js:5,25` | Duna, 96.5 m | VALUE, NEW | section 2.1 | medium |
| Sea | nothing | no sea | NEW | section 2.3 | large |
| Boats, stages | `traffic_boats.js:17-23`, `landing_stages.py:31-66` | river ships | VALUE | empty, or own list | small |
| Kinds of street things | `prop_kinds.py`, `props/*.py` | 156, about 25 of them local | KEEP, NEW | ten to fifteen new | large |
| Models that belong to no city | `docs/another_city/scripts/make_models.sh` | street things, vehicles, people, trees | KEEP | run it once (3.4) | none |
| Lamps by street; corrections by hand | `objects_lamps.py:37-64`; `objects_by_hand.py` | historic streets; landmarks | VALUE | two lists; empty | small |
| Signs of the road | `props/signs.py`, `objects_traffic.py:330` on | Vienna convention | KEEP in Europe, else NEW | redraw ten signs | medium |
| Side of traffic | section 5.3 | right | NEW for left | mirror | large |
| Timetable | `transit_base.py:12,17`, `transit_gtfs.py:13-16,60` | one company | VALUE | file, day, kinds of routes, calendar | medium |
| Types of vehicle by line | `transit_vehicles.py:109-219` | table by hand | NEW | default first, then table | medium |
| Lines without timetable | `transit_extra.py:24-41` | two lines | NEW | section 4.3 | small to large |
| Colours, city name on vehicles | `transit_vehicles.py:21-35`; `rail_caf.py:96-157`, `rail_combino.py:91-134`, `rail_csmg.py:116-204`, `rail_flirt.py:86`, `rail_mxa.py:45`, `rail_sgp.py:59`, `rail_t5c5.py:81`, `rail_tw6000.py:70-108`, `road_bus.py:121`, `road_noses.py:33`, `boat_all.py:731` (all in `vehicles/`) | yellow, blue, red; BUDAPEST | VALUE | the city's | small |
| Tram and train models | `vehicles/rail_*.py` | ten types | NEW | two types first | large |
| Metro | `objects_names.py:76` | stations by line | NEW | typed from the map | small |
| Parked cars, taxi, plates | `objects_parking.py:30-59`, `traffic_draw.js:107`, `plates.js` | estimates | VALUE | count 300 cars | small |
| Traffic, hours, lights | `traffic_crowd.js:15`, `traffic.js:27`, `traffic_net.js:21` | guesses | VALUE | phases without red and amber | small |
| People: climate, clothes, places | `people_wear.js:9-20`, `pack_walks.py:53-75` | Central Europe | VALUE | section 6 | medium |
| Species of trees | `objects_species.py:14-193`, `objects_trees.py:63-72` | 39 species | VALUE | ten rows of shares | medium |
| Shapes of palms and the like | `trees/species.py`, `trees/build.py` | none | NEW | new program for the shape | large |
| Words on shops | `names_rules.py:38-160`, `objects_places.py:179-226` | Hungarian | NEW | section 8.2 | medium |
| Street plates, numbers | `pack_names.py:84,154-159`, `names_rules.py:166-177`, `web/src/world/names_text.js:66` | enamel, district in Roman numbers | NEW | after ten photographs | medium |
| Letters | `names_glyphs.py:22-34,137-145`, `objects_species.py:115` | Latin | VALUE, other scripts NEW | section 8.4 | small to large |
| Sign on the right door | `objects_fronts.py`, `pack_shops.py` | by address | KEEP | test: share within 3 m | none |
| Known streets, short names, fame of places | `objects_names.py:50-76,256-261` | for the map and the names on screen | NEW | about sixty names | small |
| Own places | `places_own.json`, `places_own.py` | one eating house | NEW | ask the person | medium each |
