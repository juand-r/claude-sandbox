# 6. Ground, streets, water, transport, people, trees, shops: what lives between the houses

This chapter covers everything in the city that is neither a house nor a landmark: the ground one skates on, water, street furniture, trams and buses, cars, people, birds, trees, and the words on signs. For each part it says what the program does alone, which numbers belong to Hungary, what was made by hand, and what another city has to bring.

Numbers and line numbers were read in the code and the data of the main checkout on 28 December 2026. Where a number comes from a report or a document and was not measured again, it says "(report)". What is my conclusion and was not tried says "inferred".

## 0. How to read this chapter

### 0.1 Words

| Word | Meaning |
|---|---|
| the map | OpenStreetMap, the free map of the world. A line in it is a "way", a place is a "node". Each has "tags": pairs such as `highway=residential` |
| RAW, BUILD | folders outside the repository: downloads, and results of the first stage (`pipeline/common.py:17-19`) |
| first stage | scripts that make tables of the whole city: `ground.pkl`, `objects.pkl`, `transit.pkl`, `rails.pkl` |
| packing | scripts named `pack_*.py`: they turn the tables into small files for the browser |
| region, tile | square of 1024 m, square of 256 m: units of packing and of drawing |
| near file | one file for each region with everything that is only seen from less than 900 m: road paint, street things, fences, wires, signs, walking lines |
| kind | one sort of street thing, for example `lamp_park`. All kinds stand in one table, `pipeline/prop_kinds.py` |
| by rule | the map is silent, so the program decides. Most of what stands in the streets is placed by rule |
| level of detail | a model exists three times: near, middle, far |
| KEEP, VALUE, NEW | the three marks of this record (see [README.md](README.md)) |

### 0.2 Seven facts to know before anything else

1. **The map gives lines, not surfaces.** Streets are middle lines. Widths, kerbs, pavements, parking, lamps, half of the fences and every parked car are rules. They are written after Budapest.
2. **Order.** Heights, then ground, then objects and transport, then packing. A change of the ground makes nearly all later steps necessary again: about three hours for the city.
3. **Some leftovers of Budapest stop the program with an error, others act without a word.** The second sort is the danger: a circle in metres that was the Castle Hill gives a hill of historic lamps somewhere in your city. Section 10 lists all that I found.
4. **Traffic on the right is built in at about fifteen places.** There is no switch (section 5.4).
5. **Heights must lie between 0 and 655 m above the sea,** for moving cars below 527 m, for boats below 327 m. Higher cities and cities below the sea need an offset first (section 11).
6. **Signs can only show Latin letters.** Names in Greek, Cyrillic, Arabic or Chinese become empty (section 8.4).
7. **No model of a street thing is in the repository, only the scripts that make them.** `web/data/` is excluded by `.gitignore`. Section 3.3 has the commands.

### 0.3 Documents that stay valid

Read the one you need, when you need it. This chapter does not repeat them.

| Topic | Document |
|---|---|
| Ground: steps, evidence, errors | [../sources/ground.md](../sources/ground.md), [../sources/terrain.md](../sources/terrain.md) |
| Things in the street: how to model, budgets | [../STREET.md](../STREET.md), sources in [../sources/street.md](../sources/street.md) |
| Where things stand | [../sources/objects.md](../sources/objects.md) |
| Timetable to vehicles | [../sources/transit.md](../sources/transit.md), [../VEHICLES.md](../VEHICLES.md), [../WIRES.md](../WIRES.md) |
| Fences, walls, steps | [../LINES.md](../LINES.md) |
| People, birds | [../PEOPLE.md](../PEOPLE.md) |
| Trees | [../TREES.md](../TREES.md), [../sources/trees.md](../sources/trees.md) |
| Briefs of the authors | first day: [briefs/day1_1_city-data.js](briefs/day1_1_city-data.js); street life: [../handover/street.js](../handover/street.js); later repairs: [../handover/round6/](../handover/round6/) |

## 1. The ground

### 1.1 What is made, with which command

The ground is one net of polygons without gaps: carriageway, pavement, square, lawn, yard, track bed, water. Each polygon has a class, a surface (what it is made of) and a lift (how many centimetres it lies above the road). Paint, kerbs, rails, fences and steps are lines on top of it.

```
cd pipeline ; PY=/home/user/budapest-raw/venv/bin/python
$PY ground.py --part 0 4      # and 1 4, 2 4, 3 4: four parts of the regions, side by side if the memory allows
$PY ground.py --join          # joins them into BUILD/ground.pkl
$PY ground_check.py partition # gaps and overlaps, as a share of the area
$PY ground_check.py width     # our widths against streets that have a width tag
$PY check_stage1.py ground
```

After a change in one of the `ground_*.py` files raise `VERSION` (`ground.py:30`). Otherwise the old results in `BUILD/ground_cache/` are used again and you see no change.

How one sees that it is right. The difference between the area of the net and the area of the city was 0.0006 percent (report). That test did not find the worst mistake of all: the Danube was missing south of the Chain Bridge. Only a look at a plain map picture found it. So always draw a picture of the classes for the whole city and look at it beside the real map: rivers, parks, railway yards, motorways.

### 1.2 What comes from the map and what is a rule

| Thing | Known from the map | Decided by rule | Where |
|---|---|---|---|
| Width of the carriageway, about 3,400 km (report) | width tag: 195 km; number of lanes: 1,117 km | measured between house fronts or fences: 726 km; from the class of the street alone: 1,359 km | `ground_roads.py:26-52` |
| Pavement | a few mapped surfaces | up to the house front in the dense town, else a strip of 2.2 m or 1.6 m | `ground_roads.py:35-42` |
| Grass between kerb and pavement | nearly never | satellite picture and width of the space | `ground_sides.py:20-28` |
| Courtyards, plots | nearly never | kind of the houses around and greenness of a satellite cell of 10 m | `ground_partition.py`, `fill_rest` |
| Zebra crossings | 7,223 crossings, 3,112 of them zebras | none added | `ground_marks.py` |
| Fences and garden walls | 40,549 pieces | 48,250 pieces guessed | [../LINES.md](../LINES.md) |
| Steps | 3,745 flights; number of steps for 1,993 | the other flights: one step for each 0.33 m | `ground_lines.py:37` |
| Surface | where tagged | asphalt where the map is silent | `ground_look.py:15-99` |

The error of the widths is 0.90 m in the median (report). Streets measured between house fronts come out 2.15 m too wide in the median, because front gardens and open pavement look like road. For another city the first hour of ground work should be this: take the streets that have a `width` tag, run `ground_check.py width`, and change the lane widths until the median error is near zero.

The greenness comes from Sentinel-2, a free satellite with pictures of the whole world. Tile and dates are values: `ground_green.py:24-30` (tile 34TCT, six dates with leaves, three without). The two thresholds are 0.15 (`ground_sides.py:21`) and 0.20 (`ground_partition.py:43`). They were set for March, when trees are bare and lawns are green. This trick needs a month without leaves. South of the equator that is August or September; in a city whose trees never drop their leaves, or whose lawns are brown in winter, the thresholds have to be found anew from streets that you can see on photographs.

### 1.3 Numbers that belong to Hungary

| What | Value | File and line |
|---|---|---|
| Lane width by class | 3.75 m motorway, 3.3 primary, 3.0 unclassified, 2.9 residential | `ground_roads.py:26-28` |
| Free strip at the kerb; parked cars; half on the pavement; cycle lane | 0.25; 2.05 parallel, 4.6 slanting, 5.0 upright; 1.1; 1.5 m | `ground_roads.py:31-34` |
| Kerb radius at corners by class | 1.5 to 10 m | `ground_roads.py:43` |
| Height above the road: pavement, tram bed, bus stop, tram stop, railway platform | 0.12, 0.06, 0.18, 0.30, 0.55 m | `ground_sources.py:31` |
| Kerb left at a crossing and at a drive | 0.02 and 0.03 m, slope of 1 m | `ground_lines.py:27-28` |
| Track gauge | 1435 mm (drawn everywhere as 1.505 m between rail heads) | `ground_lines.py:36`, fixed at `pack_marks.py:43` and `pack_lines.py:47` |
| White lines | 0.12 m wide; bus lane 0.25; stop line 0.50 | `ground_marks.py:15-17` |
| Dashes | 3 m line and 6 m gap in town, 6 and 12 m on fast roads | `ground_marks.py:18` |
| Unbroken line before a stop line and before a zebra | 20 m, 30 m | `ground_marks.py:19` |
| Zebra | stripes of 0.5 m, 4 m long | `ground_marks.py:21` |
| Yellow paint | cycle lanes, line between walkers and cyclists, frame of bus stops | `ground_marks.py:420,465,652-657,666` |
| Word on the road | BUSZ | `ground_marks.py:148` |
| Paint colours that exist | white, yellow, red, blue | `pack_marks.py:38` |

These numbers were read in the Hungarian highway code and in the decree on road signs (11/2001 KoeViM). Every country has such a decree. Task for a helper: find it, fill a table like this one with the paragraph for each number, then change the constants. Half a day at most. Watch three things. In North America the middle line is yellow, and zebra crossings look different. In many countries bus stops have no yellow frame. The word for "bus" has another number of letters, which `_word` (`ground_marks.py:129`) can draw only if its strokes are in its table.

### 1.4 Squares with a paving of their own: made by hand

`squares.py:69-105` holds 17 squares and streets as polygons in metres, each with a pattern that the shader draws (`web/src/world/paving.js`). All of it is Budapest: rings of red stone before the Basilica, setts of the Castle, slabs before the Western Station. For another city empty the list `SQUARES` and the origins above it. The rest of the ground then gets the ordinary paving. Later choose the ten squares that every visitor crosses, collect photographs from above and from eye level, describe each in words and metres, and write one entry each. That took one helper about 90 minutes for six squares (round 4, [../handover/reports/round4_squares.txt](../handover/reports/round4_squares.txt)); five squares were left because no good photograph was known.

### 1.5 Fences, walls, steps

`lines_panels.py` makes 46 panels (one piece of fence, wall, railing, hedge). `pack_lines.py:70-81` holds the lists from which a fence without a tag gets its look, by the kind of house behind it. The shares are guesses by eye after photographs of Budapest: iron with spear tips, wire mesh, concrete slabs in the outer parts, rendered walls in Buda. Change the lists first; model new panels only for what the city really has and we do not (for example dry stone walls or bamboo). New panels go to the end of the list, else all regions must be packed again.

Three rules cost us two rounds of repair. Keep them.

- **What a height in the map means.** The map gave a quay wall 8 m, counted from its foot under water. The program set those 8 m on top of the quay: a false wall along the river, which the person who ordered the game found at once. There is one rule now, in `wall_heights.py:24-32`: a wall that holds ground ends a little above the higher side. `python walls_check.py` lists every wall that stands more than 1.3 m above the ground; look at the longest thirty.
- **A step has a usual height** (0.155 m, `pack_lines.py:37`), and a flight ends at the kerb and not in the middle of the street. 1,060 of 4,161 flights were drawn into the street by the map.
- **Pavements beside slopes are wavy** if only the carriageway is levelled. `terrain_paved.py` levels pavements, quays and squares as well. It exists since round 6 and is step 2 of `pack_all.sh`.

### 1.6 Faults that came up, and how to look for them

| Fault | Cause | How to find it |
|---|---|---|
| River missing in a part of the city | relation in the map not closed at the border of the download | picture of the classes |
| 32,527 houses missing, 62 km2 without lamps, trees, cars | one step asked for the city, another for all regions that touch it | use `common.packed()` in every step, never `core()`; count things per region and look at the zeros |
| Everything between road and house is one grey plain, 10 m wide | no rule for grass strips in the outer districts | stand in ten ordinary streets far from the centre |
| Asphalt on steep slopes, humps in squares | terrain of 8 m cells | `pack_ground_check.py`, `terrain_level.py` |
| Ramps of 50 percent | short bridge beside lower ground | `decks.py` prints steep pieces of 4 m; 354 were left at the end, 142 of them stairs (report) |

## 2. Water, bridges, boats

### 2.1 What is tied to the Danube

| What | Where | For another river |
|---|---|---|
| Name of the river in the map | `terrain_water.py:69-73`, `pack_traffic.py:392` ("Duna") | VALUE: name as in the map, in the local language |
| Numbers of its polygons in the map | `pack_traffic.py:390` (r6712324, r70396, r30036) | VALUE |
| Level at the gauge and river kilometres of the fall | `terrain_water.py:23-24`, places of the kilometres in `terrain_extra.json` (`river_km`) | NEW: a line along the river with distances, and one usual level |
| Two ranges of the river where banks are walls or have hardly any measured points | `ground_slopes.py:88`, `terrain_base.py:52-54` | NEW or empty |
| Direction and speed of the current in the picture | `web/src/render/water.js:25` (towards the south, 0.9 m/s) | VALUE; 0 for a lake or the sea |
| Colour of the water: brown silt | `web/src/render/water.js:5` | VALUE: measure on photographs |
| Mist lies at 98 m above the sea | `web/src/render/sky.js:52` | VALUE: level of the water plus about 1.5 m |
| Foam behind the piers of the bridges, 34 places typed in | `web/src/render/piers.js:7-20` | NEW, or one entry far outside the city (inferred: an empty list would leave zeros at the origin) |

The river is found again in several places as "the largest piece of open water" (`packlib.py:191-197`). That works for any river, lake or bay that is larger than the others.

The laser satellite ICESat-2 gave the true level and the fall of the river, on 22 passes. This source covers the world and is free. It is worth the work: other sources put the river several metres too high.

### 2.2 Quays, landing stages, stairs into the water

`landing_stages.py` puts pontoons and gangways where the map has a pier on the water, and 12 ships that never leave, by their numbers in the map (`:31-42`). `river_stairs.py` cuts 35 notches into the quay for stairs that lead into the river (`:14-22`). The decisive test is `tests/landing_stages.test.mjs`: it walks every gangway in the solid world of the game, from land to pontoon and back. After the last repair 8 of 160 ways still had a fault, 7 of them in regions that had not been packed again (report). For another city: empty `SHIPS`, `PONTOON_AREAS`, `AFLOAT` and `ABROAD` (`:31-45,66`), run it, and see what the map gives.

### 2.3 Boats

The list of moving boats is `FLEET` in `web/src/world/traffic_boats.js:16-24`: kind, how many by day and at night, speed. Models: tour boat, restaurant ship, hotel ship, public boat, barge with pusher, motor boat, police boat (`pipeline/vehicles/boat_all.py`). The place of a boat is a function of the time. `river()` in `pack_traffic.py:386-442` makes three ways: down, up, and a round between two bridges. The round is cut at metres north 1600 and -1900 (`:430`): change these two numbers.

### 2.4 Sea, canals, no water

**Sea coast: missing, NEW, large.** The map draws the sea not as an area but as a line, `natural=coastline`, with the land on its left. The only place in our code that knows this word is a list of terrain edges (`terrain_osm.py:24`). Nothing makes a surface from it. So the sea would become a hole that `fill_rest` fills with yards (inferred). What to do: make one polygon of the sea by closing the coastline at the border of the area, give it to `terrain_masks.river_and_lakes()` and to `ground_sources` as `natural=water`, with a fixed level of 0 m. Ready-made polygons of the sea, made from the same lines, are at https://osmdata.openstreetmap.de/data/water-polygons.html (page opened on 29 December, licence not read). Then: beach (class `sand` exists), harbour walls (the quay code), longer waves (the table in `water.js` ends at 23 m), no current, gulls, and the horizon of water beyond the last region. Tides are not needed.

**Canals: works, with care.** Canals are areas in the map and get the river's level if they touch the river within 40 m (`terrain_water.py:26`), else a level from their shore. Many low bridges come with them: look at the clear height, which for boats is 9.6 m over "the river" (`decks.py:39`). House boats would be a new model.

**No river: two places stop.** `measure_fall` (`terrain_water.py:81`) and `river()` (`pack_traffic.py:393`) fail on an empty list (inferred from reading). Return an empty result in both and skip `landing_stages.py`, `river_stairs.py`. Lakes and ponds work without a river.

## 3. Things in the street

### 3.1 What there is

`pipeline/prop_kinds.py` lists 185 kinds: 156 stand in the street, 29 on roofs. One helper made each group on the first evening; the briefs are in [../handover/street.js](../handover/street.js) (keys `lamps`, `signs`, `small`, `figures`, `cars`, and `wires` for the roofs).

| File in `pipeline/props/` | Kinds | True only here (lines in `prop_kinds.py`) |
|---|---|---|
| `lamps.py` | 14 | green park lantern `:16`, historic candelabra `:18-19`, ornate mast `:206` |
| `signals.py` | 4 | none by look; the arm hangs to the left, for traffic on the right `:27` |
| `signs.py` | 10 | ZONA `:34`, city limit BUDAPEST `:36`. The other signs look as in most of Europe, not as in North America |
| `stops.py` | 9 | stop posts of the transport company `:40-43`, metro sign and stairs `:46-47` |
| `masts.py` | 8 | riveted tram mast `:51` |
| `seats.py` | 10 | park bench with cast iron feet `:59` |
| `small.py` | 38 | hire bicycle and its post `:83-85`, letter box `:86`, blue pump `:87`, ticket machine `:91` |
| `boards.py` | 16 | advertising column `:109`, flags `:117-119`, green kiosk `:122`; words on posters `props/boards.py:68-755` |
| `play.py` | 14 | none |
| `figures.py` | 19 | Hungarian words cut into memorials, `props/figures.py:969,1085-1408` |
| `cars.py` | 14 | Zhiguli `:171`, Trabant `:172`, yellow taxi `:173`, number plate |
| `attic.py` | 29 | white stacks of the Castle `:204`; many tall brick chimneys as such |

So about 25 of 156 kinds are the face of Budapest. The other 130 can stay in any European city. Outside Europe look again at signs, signals, lamp masts, power poles, hydrants, containers and cars.

### 3.2 How many, and where they come from

`python objects.py` makes `BUILD/objects.pkl` in eleven steps, about ten minutes ([../sources/objects.md](../sources/objects.md)).

| Thing | In the city | On the map | By rule |
|---|---|---|---|
| Lamps | 82,595 | 15,178 | 67,417 |
| Traffic lights | 7,684 | 6,078 | 1,606 |
| Signs | 13,312 | 2,449 | 10,863 |
| Shelters at stops | 1,504 | 510 | 994 |
| Masts for wires | 14,230 | 1,144 | 13,086 |
| Bollards | 6,011 | 2,438 | 3,573 |
| Parked cars | 206,778 | 0 | all |
| Street name plates | 25,310 | 0 | all |
| Tables of cafes | 7,093 | 0 | all |

Only from the map: 10,479 benches, 8,784 bins, 8,659 hydrants, 3,123 stops, 2,853 statues and plaques, 20,207 shops and other places with a front. In a city with a poor map these are missing without a message. Then write a rule: for example one bench each 40 m on park paths, one bin at each stop and crossing.

### 3.3 The way of one new kind, from research to the street

1. **Find out what is missing.** Look at forty ordinary street photographs from ten districts. Write down each thing higher than 30 cm that is in three of them. Compare with the table of kinds: stays, gets another colour (`TINTS`, `prop_kinds.py:214`), or is new.
2. **Photographs.** `pipeline/facades_ref/commons.py` reads the pages of Wikimedia Commons slowly and keeps them; `pipeline/landmarks_ref/crawl.py` lists the files of a category and `photos.py` loads chosen ones with author and licence. Three views of each kind: front, side, in its street. Write title, author, licence and what was taken from the picture into `docs/sources/street.md`. No pixel goes into the game.
3. **Words and metres first.** Height, width, parts, colours as you see them, how far apart they stand, on which side of the pavement. Scale: a person is 1.75 m, a kerb 0.12 m, a car 1.5 m high.
4. **Name.** Add one line **at the end** of `KINDS`: `"news_box": ("small", 250, "yellow box for newspapers, 1.2 high, window in front")`. The place in the list is the number stored in all packed files: never insert, never sort. At most 255 kinds.
5. **Model.** A function in `pipeline/props/small.py`. Metres, z up, origin on the ground, front towards -y:

```python
@prop("news_box")
def news_box(k):
    k.material("paint", "#ffffff", rough=0.5, tint=True)      # white: takes the colour of the copy
    k.material("pane", "#20262a", rough=0.1, kind="glass")
    with k.use("paint"): k.box(0.45, 0.40, 1.20)
    if k.lod == 2: return                                      # seen from far: one box
    with k.use("pane"): k.box(0.36, 0.02, 0.35, 0, -0.205, 0.70)
```

   Limits: 100 to 700 triangles near, a fifth of that in the middle, 30 far. Edges one can slide on go into `info={"edges": ...}`. All rules: [../STREET.md](../STREET.md), "Props"; three complete examples: `props/samples.py`.
6. **Export.** `python props/small.py preview /tmp/a.png news_box 0` draws it alone; `python props/small.py news_box`, then `python pack_library.py`. A kind without a model is left out with a message, so the list may be ahead of the models.
7. **Place it.** If the map knows the thing: one line in `main` of `objects_furniture.py`, as `:543` for letter boxes, plus the group in its `KINDS` (`:36`), plus the pair in `FROM` (`prop_kinds.py:227`). A name that stands twice in `FROM` is twice as likely. If the map does not know it: a rule in the same file; take `bollards` (`:230`) as the pattern. Then `python objects.py`: it runs only what is out of date.
8. **Look at it in a real street,** with four regions only:

```
BUDAPEST_REGIONS="0,0 1,0" $PY pack_props.py
$PY near_test.py /tmp/try 0,0 1,0
DATA_DIR=/tmp/try node ../tools/shot.mjs /tmp/a.png --at 873,+1.7,-122 --look 262,-6 --hour 12.5 --size 960x540
```

9. **Judge** at 2 m, 10 m and 40 m, by day and at night, beside the photograph. Another helper does it, not the author.
10. **Whole city:** `python pack_props.py`, then `python pack.py near`.

What went wrong here most often: things stood in each other, on zebra crossings and in parked cars (`props_tidy.py` now moves or removes them), masts stood on the road (`masts_places.py`), a statue stood twice where a landmark model brings its own (`landmark_solids.py`). Shelters and telephone boxes looked like sheds until glass became a fine veil (`pattern="lattice"`).

### 3.4 Make all models again

`web/data/` is not in git, and no script in the repository exports all models. `pack_all.sh` only joins them. For a fresh container this is the list, from `pipeline/`, with the fonts of section 8.4 in `RAW/fonts`:

```
for f in lamps signals signs stops masts seats small boards play figures cars attic; do $PY props/$f.py; done
$PY lines_panels.py; $PY people/make.py; $PY trees/build.py
for f in combino caf csmg tw6000 t5c5 sgp mxa siklo children flirt; do $PY vehicles/rail_$f.py; done
$PY vehicles/road_wheels.py; $PY vehicles/road_bus.py; $PY vehicles/boat_all.py; $PY vehicles/traffic_cyclist.py
$PY pack_library.py
```

I did not run it as a whole. Write it into a script on the first day.

### 3.5 Lamps

Lamps decide the night. The kind follows from the place (`objects_lamps.py`): distance 31 to 34 m by class of street (`:39`), lamps on wires between houses in narrow streets (`:45`), 45 percent white light instead of yellow (`:37`, a guess), and two lists of streets with historic lamps, `HISTORIC` (`:53`) and `LARGE` (`:62`), as plain names in small letters. Replace both lists. If they do not match, there is no message: the historic lamps are simply absent.

## 4. Public transport

### 4.1 From the timetable to moving vehicles

| Step | Script | Result |
|---|---|---|
| Timetable in the format GTFS (tables in a zip file; nearly every large city publishes one) | download to `RAW/bkk_gtfs.zip` (`transit_base.py:12`) | trips of one weekday (`WEEKDAY`, `:17`) |
| Way of each line on rails or lanes, stops, minutes made into seconds, vehicle for each trip | `python transit.py` (`--fresh`: forget kept results) | `transit.pkl`, `rails.pkl` |
| Heights along the ways, pack | `python pack_transit.py times`, later `library` | `web/data/transit.bin`, 0.8 MB, loaded after the start |
| Wires and masts | `python pack_wires.py` | part `wires` of the near files |
| Vehicles | `vehicles/rail_*.py`, `road_bus.py` | models |

Result here: 35 tram lines, 48 bus lines, 14 trolleybus lines, 5 suburban lines, cogwheel railway, funicular, children's railway; about 580 vehicles at noon. `transit_check.py` compares with published lengths of lines (`:28-29`) and places of squares (`:40`): replace these tables, do not delete them. They found real errors.

### 4.2 What the reader of the timetable takes for granted

| Trap | Where | What to do |
|---|---|---|
| Days are read from `calendar_dates.txt` only, entries of type 1. Many timetables put weekdays into `calendar.txt`. Then trips are missing **without a message** | `transit_gtfs.py:58-60` | join `calendar.txt` too, take away entries of type 2; print the number of trips for each line and compare with the web page of the company |
| Four kinds of routes are known: 0 tram, 11 trolleybus, 109 suburban railway, 3 bus. All others are left out **without a message** (900 tram, 700 bus, 2 railway, 4 ferry, 7 funicular) | `transit_gtfs.py:15` | count the kinds in the feed first, fill `ROUTE_MODE` |
| Seven tables must be in the zip, also `shapes` and `pathways`, which the format does not demand | `transit_gtfs.py:13` | stops loudly (inferred); without `shapes` the ways have to come from the relations of the map |
| Line 3600 is the cogwheel railway; lines from 900 up are night buses | `:14,16` | VALUE |
| Each line needs its types of vehicle, else `KeyError` | `transit_vehicles.py:190`, `options()` | begin with one usual type for each mode as a default, fill in the table later from the encyclopedia page of the network |
| A line that has no way becomes a straight line through houses | `pack_transit.py` prints "is a straight line through the city" and hides it | read these messages |

### 4.3 No timetable

The pattern is `transit_extra.py`. It makes two lines without the feed: the children's railway from typed minutes (`:24-36`, `_children`) and the funicular from an interval (`:38-41`, `_funicular`: 8 to 22 h, every 600 s, 95 s for the ride). `special_lines` (`:172`) adds both to the rest. For a whole city:

1. Take the lines from the map: relations with `type=route` and `route=tram`, `bus` and so on. They hold the ways in order and the stops. Our program does not read them; this reader is NEW.
2. Write one table: line, first and last departure, minutes between vehicles in the morning, by day, in the evening. The web page of the company nearly always has it. If not: 6, 10 and 15 minutes, marked as a guess.
3. Call `_pattern` (`:79`) for each direction with the distances of the stops; the drive times come from the same calculation as for the others.

Effort large. If time is short: main tram lines only, and stops without vehicles elsewhere.

### 4.4 A city without trams, or with other vehicles

Nothing has to be removed: rails, wires, masts and tram stops appear only where the map or the timetable has them (inferred). What has to come instead decides the look of the main streets: the city's buses in their colours, and taxis.

- **Buses** look alike in most of Europe. Families of noses, tails and roof boxes stand in `vehicles/road_noses.py` and `road_bus.py`; colours at `transit_vehicles.py:21-35`; the city's name painted on the side at `road_bus.py:121`, `road_noses.py:33`, and in each `rail_*.py` (list in section 12). First day: change colour and name only.
- **Trams and trains** are one script for each type. Two types of the busiest lines are enough for a first version. The brief (key `rails` in `street.js`) names format, triangles and photographs. One helper made ten types in one evening with a round of criticism and repair.
- **Double-deck buses, monorails, cable cars, elevated railways, ferries on a timetable:** NEW. For trains on columns the track finds the bridge (as suburban trains do here), but no program builds the columns and stations of a whole elevated line.
- **Displays** write line and destination with a typeface of the player's machine (`web/src/world/transit_signs.js:13`): other scripts work there.
- **Metro**: only entrances and signs. Stations by line are typed in at `objects_names.py:76`; a station that is missing in the table stops the program (`:477`). Entrances come from the map (232 here).

Three faults to expect: several vehicles on the same metre of a stop, because timetables have whole minutes; trains that pass through each other on single tracks; old articulated trams that turn about the wrong points. All three have rules now ([../VEHICLES.md](../VEHICLES.md)).

## 5. Cars, taxis, traffic lights

### 5.1 What is a guess

Everything about cars is an estimate, and all of it is easy to change:

| What | Here | Where |
|---|---|---|
| Types of parked cars | hatchback 36, sport utility 22, estate 16, saloon 14, small 6, van 5.5, oldtimer 0.5 percent | `objects_parking.py:30` |
| Colours | white 21, grey 20, black 17, silver 13 percent, others below 9 | `:36-37` |
| Share of parking places taken | inner city 0.88, estates 0.74, villas 0.36, houses 0.30 | `:43` |
| Square without parked cars | Hosok tere | `:59` |
| Taxi | yellow by law | `:38`, `web/src/world/traffic_draw.js:107`, model `car_taxi` |
| Number plate | three letters, hyphen, three digits, no vowels; white with a blue band | `web/src/world/plates.js`, face in `props/cars.py` (`number_plate`) |
| Moving cars at one time | 70 to 180 by quality | `traffic_crowd.js` |
| Cars by hour | curve `HOURS` | `traffic.js` |
| Lights | cycle 64 s: green 34 and 20 s, amber 3, red and amber 2 | `traffic_net.js:21` |

Red and amber together before green is usual in Hungary, not in France or America. Better numbers for the shares: count 300 cars on street photographs of the city; that takes one helper an hour.

### 5.2 Moving traffic

`python pack_traffic.py` (45 s, 1.7 GB) makes one net of lanes, lights and boat ways for the whole city, `web/data/traffic.bin`, 0.96 MB. Limits hidden in it: places are 16-bit numbers of 0.4 m around the point (2500, 2300) (`:51`), so streets farther than 13.1 km from it stop the program; lights reach 24.9 km from their origin (`:52`). Set both origins to the middle and the south-west corner of the new area.

Known fault: at the busiest crossing (Oktogon at 17 h) up to 36 of 140 cars stand still for more than two minutes, because they enter although the way out is full. The repair is described in [../handover/round6/street.md](../handover/round6/street.md), item 1, and was not made.

### 5.3 Traffic on the left

About 75 countries need it (from memory). Nothing in the code knows a switch. These places assume the right-hand side:

| Step | Lines |
|---|---|
| Paint: order of lanes, arrows, cycle lanes, stop lines, direction of parking | `ground_marks.py:160,216,438-477,510-515,637-641`, `ground_roads.py:128` |
| Lights, signs, stops behind the kerb | `objects_traffic.py:3,57,126,296,389-390,467-478` |
| Parked cars: side and direction | `objects_parking.py:146,348` |
| Lane of the buses, stops at the kerb | `transit_road.py:4,127-164,203-215,246`, `transit_paths.py:39,166,192,487` |
| Net of lanes, bus lanes, boats | `pack_traffic.py:11,14,137-156,312-334,427,688`, `traffic_ways.py:46-66` |
| Browser: lanes, turns, who waits | `traffic_net.js:4,12,85-91,136-141`, `traffic_sim.js:81,189-190`, `transit.js:34,46-56,251-260` |
| Models: arm of the traffic light, doors of buses, place of the driver | `props/signals.py`, `vehicles/road_bus.py`, `props/cars.py` |
| People keep to the right (86 of 100) | `people_crowd.js:103` |

Changing the sign at each place is long and easy to get wrong. A shorter way (inferred, not tried): the mirror image of a city that drives on the left drives on the right.

1. Give the steps in the first five rows a mirrored map: east becomes minus east, and `left` and `right` are exchanged in the tags (`cycleway:left`, `parking:left`, `sidewalk:left`; the order in `turn:lanes` is reversed).
2. Let them work unchanged, and mirror their results back: east, and all angles.
3. Leave `traffic.bin` mirrored, so that the traffic program in the browser needs no change, and mirror only when a car is drawn, made solid or asked for.
4. Draw words and bicycles in the paint mirrored, so that they come out right.
5. Export mirrored models of buses and signal arms from the kit (swap the corners of each triangle too).

The proof: one crossing with lights in the new city, a picture from above, and the traffic test with the left-hand kerb. Effort large, one owner for all of it, in the first round: paint, lights, stops and parked cars depend on it.

## 6. People and birds

Figures, clothes and movements are made by formulas; no picture and no scan is used ([../PEOPLE.md](../PEOPLE.md)). `python people/make.py` makes them in 1.5 minutes, `python pack_walks.py` makes the walking lines of each region.

| What is Budapest about them | Where | For another city |
|---|---|---|
| Clothes follow a temperature: -0.5 degrees in January, 22 in July, warmest at 15 h | `web/src/world/people_wear.js:20` (`warmth`) | VALUE: two monthly means of the city; add half a year south of the equator |
| 14 skin tones, 93 of 100 people from the first eight; hair; colours of clothes | `people_wear.js:9-15,40` | VALUE, after photographs of crowds in this city. Clothes that we do not have (sari, abaya, sun hat, school uniform) are NEW shapes in `pipeline/people/` |
| Full places: 35 squares and streets with a radius and a number of people | `pack_walks.py:53-57` | NEW: twenty places; the program **stops** at a name that is not on the map (`:146`) |
| 14 stations, 14 parks, 8 bridges | `:59,63,66` | the same (`:116,129`) |
| Middle of the city: only streets within 4.5 km of it are meant | `:71,142` | VALUE |
| Curves of the day by kind of street | `web/src/world/people_walks.js:7-14` | VALUE: late dinners in the south, an empty noon in hot countries |
| Pigeons on squares, crows on meadows in winter, gulls over the river | `pack_walks.py:43-44`, `birds.js:24` | VALUE or NEW |

About 250 people live round the player at high quality. How many belong in a street was never counted. On 37 places with a photograph the game shows two to three times as many people as the photograph (report). Count them in the new city before the density is set: one helper, forty street photographs with a known hour.

## 7. Trees

30 shapes (`trees/species.py`), 39 species, 604,108 single trees and 32.9 km2 of woods ([../TREES.md](../TREES.md)). Only 21,610 trees are on the map. 559,490 come from a free height map of all crowns of the earth (Meta and WRI, 1 m; address in [../sources/trees.md](../sources/trees.md)): place, height and width are measured, the species is drawn by lot from a table. This works for every city.

To set the species of another city:

1. Look for a register of street trees (many cities publish one). Else count the trees with a species on the map and look at twenty street photographs.
2. `objects_species.py:134-171` (`MIX`): shares for street, park, villa, house, estate, court, cemetery, waste land, river, farm. Ten rows of numbers. Remove the nine named parks and `GREAT_PARKS` (`:173`).
3. `:180` `STREET_SPECIES` and `objects_trees.py:63-72` (`AVENUES`, `OKTOGON`): streets that are known for one species, each with a source.
4. `:14` `SPECIES`: a new species needs a name, words by which the map calls it (`WORDS`, `:66`), height, width, and one of the 30 shapes with colours in `LOOKS` (`trees/species.py`). Many need only that.
5. **New shapes** for palms, tree ferns, umbrella pines, bamboo, baobabs: NEW, large for the first palm, because the program for branches knows only trunks that divide.

Seasons stand in `web/src/core/season.js`: leaves out from day 88 to 122, coloured from 262, bare at 332. Each species may shift them or be `evergreen`. Change the four numbers for the climate of the city. Two mistakes to avoid: crowns drawn as closed round balls (the person saw it at once; the cure is holes, hanging twigs and dark hollows), and all trees exactly upright (still so, on the list for round 6).

## 8. Words: shops, plates, rooms

### 8.1 What may be invented

- Names of shops, cafes and museums come only from the map, as plain letters without logos.
- Shop windows of which the map knows nothing get a **word without a name** (hairdresser, shoes) or an empty board. In well-known streets rather the empty board: a word that is not true is worse than none.
- No invented word that a real shop within 70 m already says.
- No invented person, firm or year. The first version had made-up names on 1,150 memorial plaques; now one plate without readable text stands for all.
- What is unknown (house numbers) is left out.

### 8.2 What has to be translated

| Words | Where | Amount |
|---|---|---|
| Word, forms, typefaces and colours for each kind of shop | `names_rules.py:38-107` | 75 kinds |
| Words for shops that the map does not know, with shares: usual street, visitors' street, fine street | `names_rules.py:117-129` | 98 words |
| Fine streets, visitors' quarters | `:132,135`; a street that is not on the map **stops** the program (`pack_names.py:356`) | 28 streets |
| Chains with their colours | `:141` | 49 names |
| Words in a name that tell the kind (etterem, kavezo) | `objects_places.py:198-226` | patterns |
| Words on glass, posters and boards inside | `rooms/glass.py:43-166`, `prints.py:56-100`, `backs.py:59-521`, `fronts.py:516,740`, `middles.py:868` | about a hundred |
| Posters, kiosks, memorials | `props/boards.py:68-755`, `props/figures.py:969,1085-1408` | about thirty |
| Street plates: line of the district, its number in Roman letters, plate by district | `pack_names.py:155-160`, `names_rules.py:166-177` | NEW: layout after ten photographs |

Give all of it to one helper who writes the language well, with this rule: only words seen on photographs of shop fronts of this city.

### 8.3 How a sign gets to the right door

The person who ordered the game looked first for a hotel they knew. Its sign hung 19 m from the door. 35 of 100 signs were more than 2 m off, because the program had chosen shop windows by lot and then moved the names to them. Now the order is the other way round, and it should stay so: the address decides the wall, the point on the map decides the metre along it, and only then the window is made there (`objects_fronts.py`, `pack_shops.py`, `pack_names.py`). Hotels and theatres have the name over the entrance. Places upstairs or in a yard get a small plate at the door.

This needs addresses in the form street and number (`addr:street`, `addr:housenumber`). Where houses are numbered by block (Japan) or not at all, only the point is left: expect more signs on the wrong side of a corner.

### 8.4 Typefaces and other scripts

Typefaces for signs are eight files in `RAW/fonts/names`, those for posters seven files in `RAW/fonts`. They are not in the repository. All come from https://github.com/google/fonts (folder `ofl/`, SIL Open Font License); the names stand in `names_glyphs.py:28-31` and in [../sources/street.md](../sources/street.md). `names_glyphs.py` makes one picture of all letters, 2048 x 1792 pixels, 64 pixels for the height of a line.

| Script | What happens today | What to do | Effort |
|---|---|---|---|
| Latin with other accents | a letter that is not in `LETTERS` (`:32`) loses its accent | add it; a typeface without it stops the program (`:156`) | small |
| Greek, Cyrillic | `plain()` (`:141`) empties the name: the shop shows the word of its kind, the street plate stays empty | add the letters; choose typefaces that have them | medium |
| Chinese, Japanese, Korean | the same | only the signs that occur, one typeface, 40 instead of 64 pixels (`EM`, `:24`): 2,000 signs then need about 2048 x 3000 pixels (computed; 6000 at 64) | medium |
| Arabic, Hebrew | the same; and letters are set one by one from the left, without joined forms (`web/src/world/names_text.js:32-36`) | when the words are packed: replace each letter by its joined form and turn the order round; then the browser needs no change (inferred, not tried) | medium |
| Hindi, Thai, Tamil | the same | each word drawn as one picture (inferred) | large |

Two more traps. Capital letters are made in the browser with `toUpperCase()`: wrong for the Turkish i, and the German sharp s becomes SS. And a second function `plain()` (`objects_species.py:115`) makes street names comparable by throwing away all that is not plain Latin: in another script **all** names become the same empty text, so every list by street name fails (lamps, avenues, species). Replace its last line by one that keeps letters:

```python
return "".join(c for c in unicodedata.normalize("NFKD", s.casefold()) if not unicodedata.combining(c))
```

The map and the menus have typefaces of their own: see [07_engine_game.md](07_engine_game.md).

### 8.5 Places the person knows

One place can be made as it really is, without a new program: an entry in `pipeline/places_own.json`, four steps in [../STREET.md](../STREET.md). It took one helper about half a day for the first small eating house, because the first try was made without good photographs and came out wrong. So ask at the start for up to ten places, and for photographs of them.

## 9. Order of work for another city

| # | What | Effort | Waits for | Brief to copy |
|---|---|---|---|---|
| 1 | Forty street photographs from ten districts; decree on road signs; count the kinds of routes in the timetable; side of traffic; script | small | area | none |
| 2 | Empty the lists of Budapest (section 10), so that the chain runs without them | medium | 1 | none |
| 3 | Export all models that exist (3.4), typefaces, colours and city name on vehicles | small | 2 | none |
| 4 | Ground of four regions, look, then the city; widths against streets with a width tag; paint | medium | heights | [day1_1_city-data.js](briefs/day1_1_city-data.js), part `ground` |
| 5 | Traffic on the left, if needed | large | 4 | section 5.3 |
| 6 | Water: names, level, banks. Sea: section 2.4 | medium, sea large | heights | [river.md](../handover/round6/river.md) |
| 7 | Objects: lamps, species, taxi, parked cars | medium | 4, houses | `day1_1`, part `objects and trees` |
| 8 | Transport | medium, without timetable large | 4 | `day1_1`, part `transit` |
| 9 | Words, typefaces, street plates | medium | 7 | `street.js`, key `names` |
| 10 | Full places, stations, parks for people | small | 7 | none |
| 11 | Pack; ten ordinary streets beside photographs, judged by somebody who built none of it | medium | all above | second step of `street.js` |
| 12 | Ten to fifteen new street things, the ones seen most | large | 11 | `street.js`, text `MODELS` |
| 13 | Two trams or trains of the busiest lines, the city's bus | large | 8 | `street.js`, keys `rails`, `road` |
| 14 | Paving of the ten best-known squares | large | photographs | [yards.md](../handover/round6/yards.md), item 3 |

Can wait, or be left out for good: boats and landing stages, birds, roof things of another kind, words inside rooms, monuments with words.

**How to use the briefs.** `street.js` holds one common text (rules, machine, what may be downloaded), one text for models, and one entry for each part with its files and its task. Every part went through three steps: an author (90 minutes), a critic who had not built it (30 minutes, at most 14 faults, each with a proof), the author again (60 minutes). Keep that. Change the names of places in which one has to look (Oktogon, tram line 2, Deak ter), the words for posters, and the numbers of kinds. Add from the start what we learned late: "stand in ten ordinary streets far from the centre", "nothing may stand in anything else: count it", "no invented names".

## 10. What acts without a message

These places **stop** the program when they do not fit; that is good, you cannot miss them: full places, stations and parks of the walkers (`pack_walks.py:116,129,146`), fine streets (`pack_names.py:356`), metro stations by line (`objects_names.py:477`), stops of the children's railway (`transit_extra.py:115`), lines without a vehicle type (`transit_vehicles.py`, `options`), letters without a picture (`names_glyphs.py:156`).

These places do **not** stop. They draw a piece of Budapest into your city, or leave something out. Empty or replace them first.

| Place | What it does |
|---|---|
| `objects_area.py:26-33` | streets of the Castle by name; circle of 900 m round (-460, 456) and of 190 m round (30, -200): historic lamps, setts, no cars; districts I, II, XI, XII are villa districts |
| `objects_area.py:144` | circle of 560 m round (430, -1130) is a wooded hill |
| `objects_by_hand.py:20-47` | trees and lamps taken away, about a hundred lamps added at fixed places |
| `ground_partition.py:39` | fine mesh within 3.5 km of (1300, 300) |
| `ground_slopes.py:88`, `terrain_base.py:52-54` | between two values of north all banks are upright walls; heights of quays |
| `terrain_extra.json` | 19 levels of streets, edges, mounds, roofs, each with coordinates |
| `squares.py:69-105` | paving patterns of 17 squares |
| `ground_sides.py:32` | seven boulevards whose sides are never grass |
| `objects_lamps.py:53-64`, `objects_trees.py:63-72`, `objects_species.py:157-190` | lamps and species by street and park |
| `objects_parking.py:59` | square without cars |
| `landing_stages.py:31-45,66`, `decks.py:43-44` | ships, pontoons, a ramp by their numbers in the map |
| `pack_wires.py:68-70` | places of masts on two bridges |
| `pack_walks.py:61,71,142` | a crowd at (3790, 6942); middle of the town |
| `pack_traffic.py:51-52,430` | origins of the net; ends of the round of the boats |
| `web/src/render/piers.js:7-20` | foam at 34 fixed places |
| `transit_gtfs.py:14-16,60` | kinds of routes and days that are left out |
| `pack_streets.py:161` | places beyond 16.4 km from the origin wrap round to the other side of the city |

To find what I may have missed:

```
grep -nE "\(-?[0-9]{2,5}(\.[0-9]+)?, *-?[0-9]{2,5}(\.[0-9]+)?\)" *.py          # pairs of numbers: places in metres
grep -nE "[áéíóöőúüű]|Duna|Buda|Pest" *.py */*.py ../web/src/*/*.js             # names and words
```

## 11. Other kinds of city

| Kind | What breaks, where | What to do | Effort |
|---|---|---|---|
| South of the equator | seasons, clothes, winter birds count the days of the north: `web/src/core/loop.js:86`, `tree_models.js:105`, `people_crowd.js:49`, `birds.js:24,29` | give all five the day plus 182, not the sun; green of the ground from a leafless month there (`ground_green.py:25`) | small |
| Other latitude or time zone | nothing in this area; hours are local hours | temperatures in `people_wear.js:20` | small |
| Traffic on the left | section 5.3 | | large |
| Other script | section 8.4 | | medium |
| Sea, canals, no river | section 2.4 | | large, small, small |
| Towers over 150 m | nothing here below 655 m above the sea; things on roofs higher than that stop the packing | houses: chapter 5 | none |
| High city | packed heights are 16-bit numbers in centimetres: 655 m (`packlib.py:226`), moving cars 527 m (`pack_traffic.py:638`), boats 327 m (`:703`). All stop loudly. Also typed heights: mist 98 m, haze 105 m (`web/src/render/sky.js:52,366`), lowest height of the paint of the game 86 m (`web/src/game/paint.js:29`, no message) | take one whole number of metres off all heights where the terrain is written, and off every typed height; tell the player the true height on the display (inferred) | medium |
| City at sea level | the same typed heights; ground below 0 m stops the packing | add instead of take | medium |
| Steep city | trams above 9 percent, buses above 16 are flattened (`pack_transit.py:29`) | raise the values | small |
| Wide city | cars 13.1 km from the origin of the net, streets of the enemy 16.4 km | move the origin; larger unit | small |
| Poor map | widths, lamps, cars, plates come by rule; benches, bins, shops, names, addresses do not | rules of 3.2; words without names; say it to the person | medium |
| No timetable | section 4.3 | | large |
| Dry or tropical climate | thresholds for lawn, brown lawns, species, palms, clothes; no snow or rain outside the climate of Budapest was tried | sections 1.2, 6, 7 | large |

## 12. What another city needs

| Part | File and line (`pipeline/` where no folder is given) | For Budapest | Mark | What to do | Effort |
|---|---|---|---|---|---|
| Net of the ground, kerbs, partition | `ground.py`, `ground_net.py`, `ground_partition.py`, `kerbs.py`, `pack_ground.py` | program | KEEP | raise `VERSION` after changes | none |
| Lane widths, kerbs, paint | `ground_roads.py:26-52`, `ground_sources.py:31`, `ground_marks.py:15-28` | Hungarian code | VALUE | table from the decree of the country | medium |
| Colours of paint, word for bus | `ground_marks.py:148,420,465,652-666`, `pack_marks.py:38` | yellow cycle lanes, BUSZ | VALUE | the same | small |
| Track gauge | `pack_marks.py:43`, `pack_lines.py:47` | 1435 mm | VALUE | metre gauge, broad gauge | small |
| Satellite pictures for lawns | `ground_green.py:24-30`, `ground_sides.py:21`, `ground_partition.py:43` | tile 34TCT, March | VALUE | tile, dates, thresholds | medium |
| Paving of squares | `squares.py:69-105`, `web/src/world/paving.js` | 17 squares | NEW | empty first, ten later | large |
| Fences, walls | `pack_lines.py:70-81`, `lines_panels.py` | shares by eye | VALUE | lists by kind of house | small |
| River | `terrain_water.py:23-24,69-73`, `pack_traffic.py:390-392`, `web/src/render/water.js:5,25` | Duna, 96.5 m | VALUE, NEW | section 2.1 | medium |
| Sea | none | none | NEW | section 2.4 | large |
| Boats, stages | `traffic_boats.js:16-24`, `landing_stages.py:31-66` | river ships | VALUE | empty, or own list | small |
| Kinds of street things | `prop_kinds.py`, `props/*.py` | 156, about 25 of them local | KEEP, NEW | ten to fifteen new | large |
| Export of all models | no script | by hand | NEW | write the script of 3.4 | small |
| Lamps by street | `objects_lamps.py:37-64` | historic streets | VALUE | two lists | small |
| Corrections by hand | `objects_by_hand.py` | landmarks | VALUE | empty the lists | small |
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
| People: climate, clothes, places | `people_wear.js:9-20`, `pack_walks.py:53-71` | Central Europe | VALUE | section 6 | medium |
| Species of trees | `objects_species.py:14-190`, `objects_trees.py:63-72` | 39 species | VALUE | ten rows of shares | medium |
| Shapes of palms and the like | `trees/species.py`, `trees/build.py` | none | NEW | new program for the shape | large |
| Words on shops | `names_rules.py:38-160`, `objects_places.py:179-226` | Hungarian | NEW | section 8.2 | medium |
| Street plates, numbers | `pack_names.py:84,155-160`, `names_rules.py:166-177`, `web/src/world/names_text.js:66` | enamel, district in Roman numbers | NEW | after ten photographs | medium |
| Letters | `names_glyphs.py:22-34,137-145`, `objects_species.py:115` | Latin | VALUE, other scripts NEW | section 8.4 | small to large |
| Sign on the right door | `objects_fronts.py`, `pack_shops.py` | by address | KEEP | test: share within 3 m | none |
| Known streets, short names, fame of places | `objects_names.py:50-76,256-261` | for the map and the names on screen | NEW | about sixty names | small |
| Own places | `places_own.json`, `places_own.py` | one eating house | NEW | ask the person | medium each |
