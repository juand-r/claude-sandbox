# 5. Houses and landmarks: how a city gets its own face

For an AI that has this repository, a new city, and nobody to ask after the first hour: how ordinary houses and famous buildings are made, what has to be found out again, and in which order.

Three marks are used everywhere. **KEEP**: works for any city as it is. **VALUE**: change a number, a name or a table at the place named. **NEW**: research, write or model it again.

Paths are relative to the root of the game. Commands run in `pipeline/` unless they say otherwise. `PY` is the Python of the downloads folder, here `/home/user/budapest-raw/venv/bin/python`. RAW is the folder of downloads and BUILD the folder of results; both are set in `pipeline/common.py:16-18`.

Numbers were looked up in the code, in the reports of the agents and in the packed city on 28 and 29 December 2026. "Inferred" marks a conclusion that nobody has tested.

## 5.0 The short answer

1. A city is recognised by two things: some dozens of silhouettes, and the ordinary street front that repeats ten thousand times. Both need their own work.
2. The machinery stays: outlines, heights, walls, roofs, packing, drawing, modelling kit, collision, tests.
3. The content is new: the history of each quarter, the housing estates, the styles, the window pieces, the colours, what stands on roofs, the list of landmarks and their models.
4. Budapest has 135,234 houses in 18 styles with 54 house types and 98 window pieces, and 145 modelled buildings, 110 in version 5 and 35 more for version 6, made by 142 scripts (575 of the outlines belong to landmarks). Modelling took 44 agent-hours, about 20 minutes for each building, after two hours of research by one agent.
5. The rules guess the right style for only 54 of 100 houses that no photograph has shown them. Reading a photograph is far more reliable, though nobody has measured how much. So photographs of the streets where people arrive first are worth more than a cleverer rule, and **a house that has a photograph is designed with that photograph open**, not from a description of it (5.2, "Design with the photograph open").
6. Nothing about a building may come from memory. The map id of one famous house was written from memory into an order for the modellers; it belonged to another house.

### Words

| Word | Meaning |
|---|---|
| outline | the shape of a house on the map, seen from above |
| axis | one column of windows above each other; a front is a row of axes |
| piece | what fills one field of the grid of axes and storeys: a window with its frame, a balcony, a gate, a shop front |
| style | one of 18 words such as `eclectic` or `panel`; it decides storey heights, pieces, cornices and colours |
| house type | a variety inside a style, for example `eclectic` in brick |
| eave | the edge where wall ends and roof begins; heights of houses are heights of the eave |
| landmark | a building with a model of its own instead of a front made by rules |
| kit | the functions in `pipeline/kit/` that build a model from walls, columns, roofs |
| level | a version of a model: 0 near, 1 middle distance, 2 far |

## 5.1 From the map to the screen: how a house gets its look

Full description: [building model](../sources/buildings.md), [fronts](../facades.md), [brief for piece authors](../FACADE_PIECES.md). Here is the chain, and what of it moves to another city.

| Question | What answers it | Where | Mark |
|---|---|---|---|
| Outline | OpenStreetMap; gaps from Overture Maps (3,047 of 10,904 extra outlines were kept) | `buildings_fetch.py`, `buildings_extra.py` | KEEP code, VALUE box and tiles |
| Height | in this order: height tag, storeys tag, laser from orbit (ICESat-2), storeys of a twin house, estimate from neighbours and use | `buildings_height.py` | KEEP |
| Period | year in the map, dated neighbours, twins, history of the quarter | `buildings_guess.py`, `buildings_quarters.py:16-43` | table NEW |
| Style | a photograph if one was read; else tags, use, period, area, storeys, free or in a row | `buildings_style.py:268` | NEW |
| House type | weights for main street, side street and outer town, and years | `docs/facades.json` (`styles`), `facade_rules.py:394` | NEW |
| Storey heights | (eave - cornice) / (storeys - 1 + share of the ground floor + share of the frieze) | `facade_rules.py:365` | KEEP |
| Axes | length of the wall divided by the width of the piece; the rest becomes corner piers | `web/src/world/facade/layout.js` | KEEP |
| Pieces | one for the ground floor, first floor, middle floors, top floor, yard, balcony, gate, two shop fronts | `modules/*.py`, `facade_table.py` | NEW pieces |
| Colour | the photograph; else a draw by the weights of the style from 14 colour classes | `facade_rules.py:687` | VALUE |
| Dirt, fallen plaster | traffic of the street, age, luck; none on show streets | `facade_rules.py:36-45` | VALUE |
| Roof | form, covering and colour from tags, else from the aerial photograph; how it slopes, where the photograph is not sure, from the shares of the style | `roofs_seen.py`, `roofs_table.py`, `buildings_roof.py` | NEW: read 300 roofs of the new city by eye into `roofs_read.tsv`, 200 more for the test |
| Things on the roof | chimneys, dormers, aerials for so many square metres of each style | `pack_attic.py:40-56` | VALUE |
| Courtyard | plain windows, for old houses open galleries with iron railings; walls against a neighbour stay blank | `facade_table.py` (flag 2), piece `yard_gallery` | VALUE |
| Shop front | shops of the map get axes of the wall behind which they lie | `pack_shops.py` | KEEP |
| Room behind the glass | trade of the shop, then one of a few rooms of this trade | `web/src/world/facade/trades.js`, `outfits.js`, `pipeline/rooms/` | VALUE |

Three ideas, all KEEP:

- **One house is 64 bytes** (`facade_table.py`, list `FIELDS`): storeys, axes, piece numbers, colours. The drawing program knows no house by name.
- **Chance hangs on the house, not on the run.** Every choice is drawn from the map id of the house and the name of the question (class `Dice`, `facade_rules.py:69`). So the city is the same after each run, and a repair in one place changes nothing elsewhere.
- **A seen house beats every rule.** `facades_ref/seen_colours.txt` holds 1,132 houses with style and colour as read from a photograph. A line there goes before tags and tables.

### Commands

```
PY=/home/user/budapest-raw/venv/bin/python; cd pipeline
$PY buildings.py                  # from download to walls and roofs -> BUILD/buildings.pkl, walls.pkl, roofs.pkl; in a new city the first time "buildings.py first", see 04, 3.1
$PY buildings.py from style       # after a change of the rule or the quarters (about 5 minutes)
$PY objects_fronts.py             # which shop stands in which wall
$PY facade_table.py               # about a minute -> BUILD/facades.pkl, the 64 bytes of each house
cd .. && node tools/facade.mjs out.png --pieces ecl_hood,ecl_frame --only 1      # an invented front in the real renderer
```

Packing the city afterwards is one script, `pack_all.sh`; see [the document on the pipeline](04_pipeline.md).

### How to see that it is right

1. Write down 50 places **before** the first run: street or square, styles and storeys that photographs show. Form: `buildings_places.py:17-43`. In Budapest 50 of 58 agreed at first.
2. Compare the storeys and heights with houses whose height is known. Budapest: half of the houses in the core within 1.7 m, nine of ten within 5.2 m.
3. Compare style and period with houses that have a year in the map: the right period for 74 of 100, right or next to it for 86.
4. Put photograph and game side by side for 20 houses from five kinds of street. Numbers did not find that all houses were too pale; this picture did.

### What went wrong here

| Fault | Cause | Lesson |
|---|---|---|
| Fronts washed out: colour strength 12.0 on photographs of 39 walls, 7.2 in the game | colours taken from pictures in shade, then mixed with grey | measure the finished picture against photographs |
| Offices and schools of 1957 to 1990 had balconies | the use of a house was not asked, only its age | style needs use as well as period |
| Grand old tenements pressed to 2.5 m a storey, first of all at Oktogon | a height tag was read as the ridge; mappers often mean the eave | take the reading that gives credible storeys (`from_tag` in `buildings_height.py`) |
| A church too high: eave at 27.5 m, on photographs at 17.6 m with the ridge at 28.3 m | the ridge was taken for the eave (inferred); other churches may have the same fault | model churches as landmarks, or give towers their own part |
| Old houses at squares showed the plain back of a courtyard to the square (756 of 135,234 houses) | a front was a wall with a street line before it; the map draws squares and parks as areas | the longest wall with open ground before it is the front of a house that has no other (`fronts_on_squares` in `buildings_walls.py`) |
| Large walls without windows at three places looked like a fault of the rules | two are landmark models whose end walls are blind in reality too, one is a hall with window bands; of 56,529 walls of 6 x 6 m and more within 32 m of a street 5 have no windows | count over the whole city before a rule is changed |
| Bare brick all over the boulevards | a rule for worn plaster, never counted | count first: 3 of 35 fronts |
| 32,527 houses missing at the edge | data were made for the districts, but the game loads whole squares | make data for every packed square |
| One window repeated over a whole front | one piece per style and storey | at least three house types for each common style |

## 5.2 How the styles of a city are found

### What was done in Budapest

| Question | Source | How much | Result |
|---|---|---|---|
| Which periods built which quarter? | general knowledge, no source; the weakest table here | 129 quarters | `buildings_quarters.py:16-43`: five shares and a kind for each quarter |
| Which estates were built at once? | list in the Hungarian Wikipedia, places from the map | 76 estates | `buildings_quarters.py:65`: style, years, centre, radius |
| What do the fronts look like? | Wikimedia Commons: 2,120 houses with a category of their own | 749 photographs looked at, 437 kept | 18 styles, 53 house types, 94 pieces (today 59 and 104) |
| How big is everything? | photographs straightened by computer, scale from the length of the street front in the map | 42 fronts | storey heights, axes, windows, depths |
| Which colours? | even light and neutral asphalt only, veil of the air removed | 560 fronts | 14 colour classes with weights for each style |
| Is it true? | laser from orbit; houses read from photographs | 1,739 heights; readings of 1,768 houses, 80 of them twice | three rules corrected; 54 of 100 styles right |

The research of the fronts and the building model took one agent two hours each. Method: [sources of the fronts](../sources/facades.md). Scripts: `pipeline/facades_ref/`, in the order of its `rebuild.sh`.

### The 18 styles and what decides them

Counted in the thirteen districts (102,707 houses) in the data of 26 December, those of version 5.1. [The fronts](../facades.md) still show the counts of the first rule, for example 367 `secession` and 1,232 `baroque`. Sizes are middle values; e means estimated, not measured.

| Style | Houses | What decides it (`buildings_style.py:268`) | Storeys in side streets; height of a storey, width of an axis in m | Own pieces |
|---|---|---|---|---|
| `eclectic` | 7,306 | period before 1920, nothing more special | 3-4; 4.39, 2.78 | `ecl_` 15 |
| `secession` | 867 | tag, else by lot: 5 % of low and 37 % of high houses before 1920, other shares in 8 quarters | 4-5; 3.97, 4.26 | `sec_` 6 |
| `baroque` | 641 | year before 1800, low houses before 1850, low rows in 8 old quarters | 2; 3.6e, 3.06 | `bar_` 5 |
| `modern30` | 6,289 | period 1920 to 1945 | 5-7; 3.49, 3.03 | `mod_` 5 |
| `socreal` | 737 | period 1946 to 1960 | 3-4; 3.1e | `soc_` 2 |
| `slab60` | 5,242 | period 1961 to 1990, not in a panel estate | 4-6; 2.91 | `s60_` 3 |
| `panel` | 1,931 | slab or tower inside one of 45 circles of the estate list | 10-11; 2.75 | `pan_` 7 |
| `new_res` | 1,721 | period after 1990, flats | 5-7; 2.95e | `new_` 4 |
| `new_office` | 896 | after 1990 and office, hotel or public | 5-7; 3.5e | `off_` 2 |
| `villa` | 9,008 | free-standing, before 1945, below 3.6 storeys, in quarters of villas | 2-3; 3.64 | `vil_` 3 |
| `house` | 43,043 | family house, below 3.3 storeys | 1-2; 2.9e | `hou_` 2 |
| `palace` | 226 | public, before 1920, free, over 1,500 m2 | | `pal_` 2 |
| `church` | 340 | use | | `chu_` 2 |
| `box` | 1,888 | malls, sport halls, low shops | | `box_` 2 |
| `industrial_brick`, `industrial_shed` | 1,885; 4,762 | use; brick in 16 old industrial quarters | | `ind_` 3 |
| `shed` | 15,826 | garages and small buildings below 90 to 120 m2 | | |
| `glasshouse` | 99 | tag | | `gla_` 1 |

For all styles: 19 ground-floor pieces (six gates, two doors, five shop fronts, five windows and garages, one blank), 7 balconies, an old oriel, 3 for yards. Four more belong to two single houses. Names: `modules/layers.json`; never change the order there, only add at the end.

A photograph goes before everything. Then come entries by hand (`buildings_byhand.py`), tags, the estate list, dated neighbours, and last the history of the quarter mixed with storeys and form of the outline.

### How often the rule is right

- **Observation.** On 156 photographed houses that nobody had used while writing the rule, it gave the right style for 54 of 100 ([building model](../sources/buildings.md), line 167). On houses used while tuning it reached 62 and 70. The period was right for 74 of 100 dated houses.
- **Interpretation.** Only the first number says something about the rest of the city. The last improvement, from 51 to 54, can be chance: with 156 houses the uncertainty is 4 points.
- **Counted again on 2 January 2027** with 2,158 readings as evidence for the neighbours and for the shares: 55 of 100 on the same 156 houses, which is no progress beyond chance. More readings, other shares for the quarters and other weights all gave the same result ([building model](../sources/buildings.md), after the table). The map knows too little about the front of a house; only its photograph tells more.
- **Recommendation.** Put a random sample aside before the first line of the rule is written. Look at it once per version. `build(..., own=False)` in `buildings_style.py:368` judges every house without its own photograph. The programs that counted the right answers, with the houses and what the eye saw on them, are in [scripts/style_test/](scripts/style_test/).

### Reading houses in words

A reader looks at sheets of eight photographs and writes one line for each house: map id, letters for style and colour, storeys, how sure, year, address, and in fixed phrases what one sees. One does about 85 houses an hour, waiting for downloads included. Guide, letters and phrases: [readings](../handover/readings/read/README.md).

| File | Houses | Used by the game |
|---|---|---|
| `facades_ref/seen_colours.txt` | 1,132 with style and colour | yes: `seen_houses()` in `facade_rules.py`, `seen_styles()` in `buildings_style.py` |
| `docs/facades.json`, `landmark_facades` | 364: 283 on 20 famous streets, the others beside well-known buildings, with words | yes: `known_houses()` in `facade_rules.py`; 94 phrases in `WORDS` |
| `facades_ref/houses_described.txt` | 1,457 in words | style and colour, in the same two functions, as the start for houses that nobody has designed yet; the words only as help for the designers |
| `facades_ref/estates.json`, from `docs/handover/readings/estates/` | 1,372 blocks of 28 estates | yes: `estates.py`, colours and the places of the second colour |
| `facades_ref/designed/*.json` | 25 houses at the time of writing; the plan is every house that has a photograph | yes: `facade_designs.py`, before everything else |

How reliable are they? Two readers read 80 houses a second time without seeing the first answer: the same letter for the style in 75 and 80 percent, the same letter for the colour in 68 percent (83 if neighbouring pale shades count as one), the same number of storeys within one in all. This is agreement between readers with one guide, not truth. Two lessons: write the program that uses the lines before 900 lines are written, and let a second reader begin after the first sheet.

### Design with the photograph open

The person who ordered the game said it on 28 December and had to say it again on 2 January: the photographs are to be consulted while the houses are designed; a description in words is not enough. Words lose what makes somebody recognise a house: the order of the windows, which of them are wide or in pairs, one dark storey, a gable. What holds, and should hold in the next city from the first day:

1. Every house that has a photograph is designed with it open. Whoever designs decides from what is seen there, looks at the game from the same side, and corrects until both agree: rows and spacing of windows, their form, balconies, bays, gables, ground floor, roof edge, colours.
2. Descriptions only help to find the photograph that shows the front and the style to begin with. Where the two differ, the photograph is right.
3. Houses without a photograph of their own get the look of their kind, and each kind is designed with at least ten photographs of such houses open.
4. Looking is not copying: no texture, no cut-out, no tracing by a program. Title and year of the photographs are written beside each house.

How it is done since 2 January 2027:

- **Tool.** `tools/house_beside.mjs` puts the photograph beside the same house of the game, seen from the same side. It cuts the house out of the city, lets the code of the game make its walls, and draws them with a small ray tracer: no packing and no browser. Twenty houses take three minutes on a busy machine. Before this tool, one look at a changed house took the packing of its region and a browser.
- **Format.** One text for each storey, one letter for each window axis, and the colours ([guide for designers](../handover/round6/design_houses.md)). The files are small (the first twenty houses: 23 KB), several people can write at the same time, and a test refuses a piece that does not fit into its axis.
- **What the first twenty houses showed.** Two or three rounds from the photograph to agreement. Six pieces were missing for offices of 1957 to 1990 and for balconies of the 1930s; nobody had noticed this from the words. For eight houses of the lists the map had no side towards a street; the design opens such a side.
- **Recommendation.** Build this tool and this format on the first day, before rules for styles are refined. Then look at photographs, and use the rules only for houses without one. Plan seven or so designers with 190 to 230 houses each; the brief is [round6_houses.js](../handover/round6_houses.js). The designers have not begun yet (pause of 2 January), so how many houses an hour one of them does is not known.

### The same for another city, in this order

| Step | Question | How | Enough is | Effort |
|---|---|---|---|---|
| 1 | Which year does the game show, and which 4 to 6 periods built the city? | cut where the way of building changed: a fire, a war, a code, the lift, concrete. Count the year tags of the map by decade | every period has a reason | 1 h |
| 2 | Which quarter belongs to which period? | articles on quarters; one line each | all quarters inside the packed squares | 2 to 3 h (inferred) |
| 3 | Which estates were built at once? | lists of housing projects; centre and radius from the map | all above about 20 buildings | 1 to 2 h |
| 4 | What do ordinary houses look like? | **random** addresses, 30 in each of ten kinds of quarter; sort the photographs into heaps | 30 more houses bring no new heap | 3 h |
| 5 | How big are storeys, axes, windows? | straighten two or three fronts of each style (`facades_ref/rectify.py`, `view.py`, `measures.py`) | 40 fronts | 2 h |
| 6 | Which colours, and how common? | 20 to 40 fronts of each style, even light | 500 fronts | 2 h |
| 7 | Which pieces are missing? | compare with the sheet of all pieces | 3 to 6 windows for each common style | 5 authors, 2 to 3 h each |
| 8 | Does the rule agree? | the held sample, once | 150 houses | 1 h |
| 9 | What do the first streets really look like? | design every house there with its photograph open | the ten streets where the player starts | not measured yet; describing alone took one hour for 85 houses |

Random addresses matter because Commons shows famous, handsome and restored houses; an average of them makes the outer town too rich. A free source for ordinary streets is KartaView: 138 of 240 random addresses in Budapest had a picture within 30 m. It allows 100 requests an hour without an account. `scripts/commons_table.py` in this folder lists all Commons photographs with a place in a city. Other sources and the rules for licences: [photographs](../sources/photographs.md).

A heap becomes a style of its own when it needs another storey height, other pieces or another range of colours, and when it holds 2 of 100 houses or fills one famous street. Otherwise it is a house type of an existing style.

### A brief ready to copy

```
Find the kinds of houses of <CITY> so that a program can draw them. The game shows the year <YEAR>.
Read first: docs/another_city/05_houses_landmarks.md (5.1, 5.2), docs/facades.md, docs/FACADE_PIECES.md.
Write the result to its file after every step; you can be cut off without warning.

Rules
- Nothing from memory. Every year, height and share has a source or a count. What you conclude you call inferred.
- Photographs: look at those with a free licence (CC0, public domain, CC BY, CC BY-SA). Never copy, trace or cut out.
  Keep the photograph open while you design, for every style and for every house that has one. A description is no substitute.
  Houses and shops: the newest first, none older than ten years. No Google Street View, no Apple, no Bing.
  One request at a time, small pictures, stop at the answer 429. Note title, year, maker and licence of each.
- The sample of step 3 is made of random addresses, not of famous houses. Note the seed.

Steps and files
1. Periods: 4 to 6, first and last year, reason for each cut -> PERIODS in pipeline/buildings_quarters.py, LAST_YEAR in pipeline/buildings_style.py
2. Quarters: "Name share share share share share kind" -> _Q in buildings_quarters.py; estates -> ESTATES in the same file
3. Sample: 300 houses, 30 random addresses in each of 10 kinds of quarter. For each: map id, photograph, heap, storeys, axis width,
   wall colour, roof, what stands on the roof, ground floor -> pipeline/facades_ref/sample.tsv
   BEFORE any rule: move 150 of them by lot to sample_held.tsv. Nobody tunes on these.
4. Styles: name, years, storeys, what one sees from 30 m, share in the sample. For each of the 18 words in pipeline/packlib.py:34 say:
   keep, change, drop. Then the new ones.
5. Sizes: straighten two fronts of each style; heights of ground floor, storey, cornice; width of axis and window; depth of the window.
6. Pieces: sizes in cm, the nearest existing piece in pipeline/modules. 7. Colours: classes with a swatch and their share in each style.
8. Rule: style_of() in pipeline/buildings_style.py; run "buildings.py from style"; test ONCE on the held houses.

Report: table of styles with shares, right answers on the held houses out of how many, ten most doubtful points, what you left out.
```

The briefs used here: [fronts and pieces](briefs/day1_5_facades.js), [readers](briefs/day7_read_houses_from_photographs.js).

### What to replace: three examples

The cells for the three cities are general knowledge, not looked up. Use them as questions for step 4, not as answers.

| In Budapest | North American grid city | Mediterranean city | East Asian city |
|---|---|---|---|
| `eclectic`, `palace`, `secession`: rendered fronts, storeys of 4.4 m, hoods, corner stones | brick and brownstone rows, cast-iron shop fronts, brick walk-ups with fire escapes, early masonry towers | rendered or ashlar blocks with shutters and an iron balcony on every floor | shophouses with an arcade over the pavement, tiled fronts, timber town houses |
| `baroque`: low old rows | timber row houses with boards | whitewashed village houses | lane houses with tiled roofs |
| `villa`, `house`, `shed` | detached timber houses with porch, shingles, lawn and garage door | villas behind walls, flat roofs | small two-storey houses close together, balconies with washing |
| `modern30`, `socreal` | brick apartment houses with setbacks | rounded balconies, travertine | few; concrete shops |
| `slab60`, `panel` | brick towers in parks | concrete frames of 5 to 9 storeys, deep balconies with awnings on every floor | numbered slabs and towers of 10 to 40 storeys, open corridors |
| `new_res`, `new_office` | glass towers on a base with parking | low blocks with terraces | towers of 100 m and more over a mall |
| 19 ground-floor pieces: gates for carriages, arched shops | stoops, shop awnings, loading bays, garages | roller shutters, awnings, portals | shutters, sign on every floor |
| chimneys, dormers, sweep walkways (`pack_attic.py:40`) | flat roofs with cornice, water tanks, air conditioning | terraces, tanks, pantiles | tanks, added rooms, glazed tiles |
| courtyards with galleries, blank fire walls | back alleys, light wells | light shafts, patios | lanes |

Pieces that a new city can take over nearly as they are (inferred from their sizes): all of `mod_`, `s60_`, `pan_`, `new_`, `off_`, `box_`, `ind_`; `ecl_plain`, `ecl_frame`, `ecl_brick_window`; `vil_shutter`, `vil_wide`; `door_`, `shop_rect`, `shop_wide`, `shop_shutter`, `grd_`.

Typical for Budapest, to be replaced or left out: the other twelve of `ecl_` (hoods, pediments, cartouches, twin windows), `pal_`, `sec_`, `bar_`, `soc_`, `hou_old`, `vil_ornate`, `ori_old`, `bal_bowed`, `gate_arch`, `gate_baroque`, `gate_secession`, `shop_arch`, `shop_wood`, `yard_gallery`.

## 5.3 Landmarks

### How the list was made

The order asked for about 60 famous buildings. The research agent found 106 and gave each a rank: A, seen by every player and modelled as finely as the budget allows (30); B, a full model (47); C, small or simple (29). Later came the tunnel under the Castle, and in the last round 35 more: houses with a famous name, or houses at which every visitor stops and where the rules gave a wrong front.

The list lives in `landmarks_ref/catalog.py` (key, rank, names, picture categories), `landmarks_ref/sites.py` (map id, front direction) and `docs/landmarks.json`, which is built from both. The later buildings are **not** there; the 35 are only in `docs/handover/known.js` and [the reports](../sources/known_city.md).

For another city choose in this order. Take 40 to 60, not 106 (inferred: the first 40 carry most of the recognition).

1. Everything that is seen from far: towers, domes, bridges, hills with a building, wheels.
2. Stations, markets, stadiums, the main square, the promenade.
3. What visitors photograph: count the files in the Commons category of each candidate.
4. What stands within 300 m of the place where the player starts.
5. What the rules cannot build: spires, glass halls, round buildings, towers above the tallest ordinary style.

`scripts/well_known_without_model.py` in this folder lists large named buildings that have no model yet, the nearest first.

**Then go round the squares.** A list of names is long and says nothing about what is wrong. In Budapest the yellow palace with columns and tower that everybody sees on the busiest square of the underground was still missing after 140 models. The map has its name, so the script above would have named it, among some hundred others; what it looks like is not in the map, and the rules gave it a plain wall of red
brick. A brick house looks possible, so the pictures raised no doubt; it came out only when one photograph of the square was laid beside the picture of the game. So for each of the 20 best-known squares and crossings: take one photograph from eye level, draw the
game from the same place, and go from house to house. Each one that is wrong gets a model if it is the face of the square, otherwise one entry in `landmark_facades` of `docs/facades.json` (ten minutes each).

**Look at the houses on squares without a carriageway.** The rule "a wall that looks at a street gets the front" used only roads at first. On a square for people on foot no road runs along the houses, so 304 houses had a blank brick fire wall or the galleries of a courtyard on the side that everybody sees, among them most of the busiest square of restaurants in the city, and café signs hung on bare brick. Paved squares count as streets now (`squares()` in `buildings_walls.py`, test `tests/walls_front_test.py`). In another city look at two or three such squares before all houses are packed.

### What is collected for each

`docs/landmarks.json` holds for each building: map ids, origin, front direction, ground levels, dimensions with source, colours, photographs with maker and licence, neighbours, what must not be missing (`must`), what is unknown (`gaps`). In all: 339 dimensions, 164 heights measured on photographs, 203 colours, 1,232 photographs. How far each kind of source can be trusted is in [the page on landmarks](../sources/landmarks.md). Heights read from one photograph were mostly too high, by 5 % in the middle case.

### Cost and size

| | First version | Finishing | 35 famous houses |
|---|---|---|---|
| Models | 106 | 72 of them; 62 had never been compared with photographs | 35 |
| Agents and hours | 8 for 2.1 h, 6 for 1.4 h | 4 for 1.6 to 2.2 h | 4 for 2.8 to 3.0 h, then 4 checkers for 0.8 to 1.0 h |
| Models for each agent-hour | 3.4 and 5.8 | 9 | 3.1 |
| Text written by each agent | 210 to 533 thousand tokens | 130 to 251 | 600 to 681 |

| Triangles | Budget | Measured on 110 models: middle, largest |
|---|---|---|
| Level 0, up to 220 m | small 30,000; large 150,000; one of 300,000 | 27,658; 325,493 |
| Level 1, 220 to 900 m | a fifth, at most 40,000 | 6,777; 48,500 |
| Level 2, farther | 1,500; the largest 4,000 | 1,317; 4,743 |
| A famous house between others | 18,000 and 500 | |

A model file is 360 KB in the middle case and 4.95 MB at most; packed, all are 28 MB. Their far levels, 1.3 MB, are loaded at the start, so the skyline is there at once. A script has 88 to 2,246 lines.

### A recipe for one landmark

Read [the kit manual](../LANDMARK_KIT.md) first; it has the frame, all functions and a full example. This is the order of work around it. Briefs used here: [modellers](briefs/day1_4_landmarks.js), [critics](briefs/day5_3_landmarks_critics.js).

**1. Find it.** Look up the map id with `scripts/find_in_map.py` of this folder; never take it from memory. Read the front direction from the outline and check it on a photograph: it is the compass direction in which the main front looks. For 39 of 106 buildings the computed direction was corrected by hand, and one was wrong by 90 degrees, which nobody saw before the finishing round.

```
# landmarks_ref/catalog.py   "opera": ("A", "<local name>", "<English name>", ["<Commons category>"]),
# landmarks_ref/sites.py     "opera": {"main": ["w123456"], "front": 163.0},
cd pipeline/landmarks_ref
$PY osm_features.py && $PY crawl.py && $PY candidates.py     # map objects, list of files, numbered contact sheets
#   choose about 12 by eye -> selection.json: every side, one from above, one at night, one detail of a window, the newest one
$PY photos.py get && $PY photos.py describe
$PY articles.py                                              # sentences with measures; write what counts into facts/
$PY look.py ruler out.jpg opera/01                           # a ruler on the picture -> measured.txt, colours.txt
$PY build.py pictures && $PY check.py                        # docs/landmarks.json, sheet.jpg, plan.png
```

**2. Count before you model.** Write into the head of the script: axes on each side, storeys, steps before the door, heights with source, and what is a guess. Check whether the building was restored after the photograph was taken.

**3. Find the camera of the best photograph.** Take 6 to 10 points that you know in metres (corners of the outline, eave) and in pixels. `cam.py` in `docs/handover/round6/scripts/known/` finds place, direction and angle of view. An error of 1 to 7 pixels at 960 pixels of width is good. After that every height in the picture can be read, and the model can be drawn from the same place. The same camera measures the houses left and right of the landmark, whose heights the map often lacks: five eaves beside the landmarks of one quarter were wrong by 2 to 6 m. A house without a known neighbour can be checked by its bricks: one course with its joint is 7 to 7.5 cm high.

When the building is known only as an outline, take two to four photographs of the same front and solve all cameras together: the corners of the outline are known, a dozen places on the front (corners of windows, ends of ledges) that appear in several pictures are unknowns. For the telephone exchange in Horváth Mihály tér this gave every place on a front of 55 m within about 0.2 m, with a largest error of 6 pixels. Two things spoil it: a point that is not the same in two pictures (an error of 25 pixels came from two ledges one above the other), and parts that stand before the wall, which need their own depth.

**4. Masses first.** Outline, eave, roof, towers. Preview, and place it beside the photograph (`compare()` in `landmarks/shared_14.py:209`). Only then storeys, windows, ornament. Everything small stands behind `if k.lod == 0`.

```
cd pipeline
$PY landmarks/opera.py preview            # quick picture; magenta means a face looks the wrong way
$PY landmarks/opera.py                    # -> web/data/landmarks/opera.bin and .json, with the body for collisions
$PY landmark_colours.py opera             # do the three levels have the same colour? fails above a difference of 6
$PY ../tests/landmark_solids.py -v opera  # holes, invisible walls, gaps in floors
cd .. && node tools/model.mjs landmarks/opera sheet.png      # real renderer, empty square, day and evening
```

**5. Second pair of eyes.** Another agent gets only photograph and picture, gives a grade from 1 to 10 and names the three worst differences. Examples from the finishing round: 3, 5 and 6 at first, 8, 8 and 8.5 after the repair.

**6. Into the city.**

```
cd pipeline && $PY pack_landmarks.py opera
ONLY="1,0 1,-1" bash pack_all.sh          # column,row of the squares of 1,024 m round it: outlines, ground and trees change
node --test ../tests/landmark_ways.test.mjs
cd .. && node tools/shot.mjs out.png --at x,+1.7,z --look yaw,pitch     # from eye height, all the way round
```

It is finished when it stands in the city beside its neighbours, by day, on a grey day and at night. A picture on the empty square is not enough: none of the 35 famous houses had been seen in the city when their makers called them finished.

### What went wrong most often

| Sign | Cause | Remedy |
|---|---|---|
| In a passage or behind an open gate one sees the sky where the floor should be | the ground of the city has a hole under every house; the studio picture puts a floor there and hides it | the model brings its own floor: `cut=[outline]` and `paved` of `shared_known_lipot.py`; look at it in the packed city |
| Neighbours stick into the model, trees stand in the steps | an outline is missing in `replaces=`, porch not covered | list all outlines under the model; then `in_landmarks.py` leaves out trees, lamps and cars when the city is packed |
| The model hovers or sinks by 10 to 30 cm | no `ground=`, or paving laid 12 cm above a pad | give the ground height; `landmarks/shared_ground.py` |
| A bright strip along the foot of a wall: one sees the sky through the ground | the outline of the map follows the eaves; or `cut=` takes away more ground than the model has floor | `in_landmarks.edges()` closes the first by itself when the ground is packed; draw `cut=` along the outer side of the walls; `FEET=<name> node --test tests/landmark_feet.test.mjs` |
| All windows of a wing are lit or dark together | windows drawn as plain faces all get the number 0 | `lit_windows` of `shared_lights.py`; look at one night picture of each model |
| Floodlight shines away from the wall | `k.flood(aim=)` is a direction, not a point | write a direction |
| Window bars or stone joints are missing in the game | pattern `panes` is drawn only on a material with `kind="window"`; the quick preview shows no patterns at all | check with `tools/model.mjs`; use `paving` for stone slabs |
| Dark streaks and smudges on a large wall | light is stored at the corners of faces, and one corner lies behind a frame or under a hood | since January 2027 `kit.py` takes the light of large faces a little in front of them: export the model again. Before: let the wall end 6 cm outside raised parts (`plain_wall` of `shared_known_quarter.py`), cut it at ledges and give each window a piece of wall of its own (`calm_wall` of `shared_known_quarter_detail.py`) |
| A rich front looks bare although the masses are right | friezes, garlands, capitals and the small teeth under cornices are missing, windows are dark holes | flat ornament is drawn by the material (pattern `carved`), what throws a shadow is a shape; see "Ornament, figures and ironwork" in the kit manual |
| A fine model looks unfinished in the city | the houses beside it are bare | put photograph and game side by side from the middle of the square in four directions; most neighbours need only a line in `landmark_facades`, one or two a model |
| A house stands in the middle of a square | the table of footprints is older than the square | look at street photographs of the last two years; name the outline in `replaces=` of the model beside it |
| Halls black at noon | no light from the sky reaches the inside | `brighten_indoors` of `shared_g11.py` |
| Triangles triple at export | long faces are cut finer before the light is stored | `light_weight` of `shared_4.py`, or `REFINE` |
| One falls through steps, or a railing is not there | the body for collisions is coarser than the picture | `landmark_solids.py`; `mend_landmark.py` |
| `pack_landmarks.py` packs all models although one was named | it also packs every model whose file is newer than its packed one, and copied files got a new date | copy models with `cp -p` |
| Colours too strong | the renderer strengthens saturated colours | choose them duller than on the photograph |
| A theatre or palace is far too low beside its neighbours | the map counts storeys, and three high ones of a theatre count as ordinary ones: the Buda Vigadó came out 14.4 m high, its cornice lies at 21 m | such a house gets a model of its own; heights from two photographs solved together |
| The whole model is 2 to 3 m too low | a fence or parked cars hid the foot of the wall on the photograph, and its edge was taken for the ground | find the height of the horizon from people in the picture: their eyes are at about 1.6 m |
| A front is wider than it can be | the map shows the shell of a house that was being rebuilt | compare the outline with the aerial photograph before measuring anything with it |
| Broad stripes instead of fine joints | pattern `bands` paints wide bands | `pattern="rustic"` with a very long stone, for example `size=(60.0, 0.42)`, draws level joints only |
| Striped or dark sheets 30 m wide stand in the air | two numbers of a rectangle changed places, so a row of teeth became a wall. It happened twice, and only a picture showed it | give ends and heights by name (`span()` of `shared_known_lipot.py`); after every export compare the extent of each level with the outline |
| Bars in the windows stand where no bar is | the pattern of the panes runs on over the whole wall | start the pattern at the corner of each opening and stretch it to whole panes (`Row(..., bars=)` and `front()` of `shared_known_lipot.py`) |
| Carved ornament has hard facets | each face is lit as if it were flat | take the direction of the light from the fine shape and the triangles from the coarse one (`carve()` of `shared_known_carved.py`) |

### Ready parts worth reusing

Most parts in the 23 files `landmarks/shared_*.py` are ordinary European building history and fit elsewhere.

| Needed | Take |
|---|---|
| dome | `k.dome`; ribs and lobes `shared_g7.lobed_dome`; on a square `shared_g13.flat_dome`; free shapes `shared_5` |
| tower, spire | baroque towers `shared_known_buda`; stone and tiled spires `shared_g10.spire`, `shared_lipotvaros.spire` |
| Gothic windows, buttresses, pinnacles, patterned roof tiles | `shared_4`, `shared_lipotvaros` |
| columns, capitals, balusters, brackets, mansard roofs | `shared_group8` (used by 43 models and 10 other shared files), `shared_palace`, `shared_6` |
| statues | `k.statue`, `k.lion`, `k.eagle`, `k.horse_rider`; better figures and horses `shared_g9`; sitting and lying `shared_figures` |
| reliefs, heads, scrolls, shields, leaves, shells, saints with their signs | `shared_known_carved`: each is a list of balls and rods, `carve()` melts them into one shape with as many triangles as you allow |
| arches, vaults | `k.arch`, `shared_g11.arch_shape`, `shared_known_quarter.ribbed_arch` |
| curved walls, clocks | `shared_14`, `shared_5` |
| bridges of iron and steel | `shared_group2`; ten bridges as examples: chains, cables, trusses, arches, plain girders |
| stadium, glass hall | `shared_group12`; `k.truss` |
| castle walls | `shared_g10` |
| ordinary rich town house | `shared_known_city`, `shared_known_quarter`, `shared_known_lipot` |
| ground, lit windows, hidden faces | `shared_ground`, `shared_lights`, `shared_hidden` |

Examples of towers: `mol_campus.py` (glass, 143 m), `sote_tower.py` (88 m). Only Hungarian: the ceramic flowers and vines of `shared_g13`, and `shared_sandor_square`. Not there as ready parts (NEW): curved eaves of temples, minarets, cable-stayed bridges, timber houses.

## 5.4 Places with a look of their own, and the rooms behind the glass

Every shop has a room behind its window: `web/src/world/facade/trades.js` has 48 trades, `outfits.js` a few furnished rooms for each, and `pipeline/rooms/` draws the things in them. For most shops this is enough.

It is not enough where the person knows the place. The example is a small lunch room, Kádár étkezde. It was invented twice and was wrong twice: first it looked like a clothing shop, then far too fancy. It became right after the person had supplied photographs. Where old and new photographs differ, the newer is right.

One table holds such places: `pipeline/places_own.json`. It says which axes of the wall belong to the place, which room lies behind them, what hangs outside, and which of the 64 bytes differ. `places_own.py` explains every word and refuses unknown ones. The four steps with commands are in [STREET.md](../STREET.md), "Places of their own".

It is worth the work for one to five places that the person names at the start. Without photographs of the room leave it to the trades. The mechanism is KEEP, the table and `rooms/own.py` are NEW.

## 5.5 What makes a building look unfinished

From the critics' reports and from "Landmarks: what one sees" in [the list of open issues](../handover/issues.md). Put photograph and picture side by side at the same size, from the same place, and go down the list.

| Look at | Unfinished | Finished |
|---|---|---|
| Outline, front | turned by some degrees; tower at the wrong corner | corners agree from two sides |
| Count | axes, storeys or columns differ | counted on the photograph, written in the script |
| Windows | dark holes | frames in their true colour, often white; bars, sill; glass 12 to 30 cm behind the wall; some lit at night |
| Wall | one flat colour | joints between stones, stones lighter and darker, another stone at the foot, soot below ledges |
| Depth | all in one plane | pilasters, ledges, carved fields and cornice throw shadows, also on a grey day |
| Ground floor | bare wall | lit shop windows with goods, doors, canopy, lamps, steps, flags |
| Letters | none | on roof, canopy and shops, spelled as on the photograph |
| Roof | a plain slope | chimneys, dormers, railings, statues; the line against the sky is right |
| Back and sides | blank where one can skate | at least as good as an ordinary house |
| Neighbours | bare grey wall next door | the direct neighbours are read from photographs. A fine model beside bare houses looks unfinished as a whole |
| Foot | gap, step, grass through the paving | the pavement meets the door; right lamps, no tree inside |
| Distance | colour or shape jumps at 220 m and 900 m | levels compared at both borders |
| Light | seen only in sunshine | noon, grey day, dusk, night |
| Time | a brand of today in the model | brands only in the layer of shops ([eras](../ERAS.md)) |

For ordinary fronts three more: one window over a whole front, colours paler than on photographs, windows too small.

## 5.6 Order and staffing

Aim: somebody who knows the city recognises it on the first evening. Silhouettes and the right mixture of styles do that; ornament does not.

| When | Agents | Work | Waits for |
|---|---|---|---|
| hour 0 to 1 | lead | questions to the person: year, places that must be right, own photographs, brands allowed or not, budget | |
| hour 0 to 2 | 1 | building model with new box and tables, all pieces still from Budapest | map data |
| hour 0 to 3 | 1 | styles, steps 1 to 4 of 5.2 | |
| hour 0 to 2 | 1 | list of 40 to 60 landmarks, photographs, front directions | map data |
| hour 2 to 4 | 6 to 8 | first version of all landmarks, 6 to 9 for each agent, grouped by quarter; masses of all first | list, terrain |
| hour 3 to 6 | 4 to 5 | sizes, colours, new pieces, rule | styles |
| hour 6 to 9 | 1 | pack, pictures from ten places | all |
| after that | 4 | finishing and second eyes, about 9 models for each agent-hour | packed city |
| after that | 4 to 6 | reading the houses of the first streets, 85 for each agent-hour | program that uses the lines |

Group landmarks by quarter: they share neighbours, stone and parts. Let one agent own each shared file. Both modelling runs here were cut off by a usage limit, and the stages for critics and improvements never ran. So every agent finishes one building completely, exports it and commits it before the next.

## 5.7 What is only true for Budapest, and where the code ends

The list in 5.8 comes from two searches. Run them again before you begin:

```
grep -nP '[áéíóöőúüűÁÉÍÓÖŐÚÜŰ]' pipeline/*.py pipeline/rooms/*.py web/src/world/*.js web/src/world/facade/*.js tests/*    # names
grep -nE '"[wnr][0-9]{6,}' pipeline/*.py    # map ids of single things
```

Limits for other kinds of city, looked up in the code:

| City | Where it ends | Place | What to do |
|---|---|---|---|
| High above the sea | heights are centimetres in 16 bits, so 655 m above the sea is the end, roofs included. Packing stops with "out of the 16 bit range" | `packlib.py:236`, `pack_buildings.py` (wall height, roof height), `facade_table.py:26` | subtract one fixed height from the terrain when it is made: [document 07](07_engine_game.md), 7.2 |
| Flat coast, ground below the sea | the same check refuses negative heights; walls reach 0.4 m into the ground, so ground below 0.4 m fails already | the same | the same |
| Towers over 130 m | laser heights above 130 m are dropped; storeys are repaired only up to 59; no style for towers. 255 storeys and 655 m would fit | `buildings_laser.py:43`, `facade_rules.py:376`, `buildings_style.py:268` | raise both numbers, add a style, model the ten tallest as landmarks |
| Outside Europe | one height source covers Europe only | `buildings_fetch.py:19` | look for national laser or building data; the 90 m heights of WSF3D are global |
| Poor map | nothing: here heights were known for 25 and years for 3 of 100 houses | | the table of quarters and the random sample matter more |
| Other script | letters on models use DejaVu. Its Sans has Greek, Cyrillic, Hebrew and Arabic (letters not joined, inferred), its Serif only the first two; both lack Thai, Hindi, Chinese, Japanese and Korean. Of the five typefaces of the rooms three have Cyrillic, none Greek | `landmarks/shared_5.py:354`, `shared_6.py:418`, `shared_group8.py:736`, `rooms/prints.py:8` | a free typeface of that script |
| Timber houses | no wall of boards, no roof of shingles | `facade_rules.py:814`, `packlib.py:36`, `materials_layers.py` | NEW surfaces |
| Other climate | chimneys, dormers, air conditioners, soot | `pack_attic.py:40`, `facade_rules.py:36-45` | VALUE |
| South of the equator, left-hand traffic, no river, no timetable | nothing in this part: models store the light of the sky, not of the sun, and fronts know no compass direction | | KEEP |

Famous squares, signs and street names also hold Hungarian tables; see [the document on streets](06_streets_life.md).

One contradiction is still open: `docs/landmarks.json` and `landmarks_ref/sites.py:89` say that the front of the `korszallo` looks to 108.4 degrees, the model uses 198.4. It is on the [list of open issues](../handover/issues.md).

## 5.8 What another city needs

Effort: small, under one hour for one agent; medium, one to four hours; large, more. What is not listed is KEEP.

| Part | Place (in `pipeline/` if not said) | For Budapest | Mark | What to do | Effort |
|---|---|---|---|---|---|
| Box, tiles, sources | `buildings_fetch.py:17-24`, `buildings_extra.py:24` | corners, Urban Atlas cell, HU11, canopy tiles | VALUE | new box and file names | small |
| Periods | `buildings_quarters.py:14`, `buildings_style.py:32`, `:258` | 1919, 1945, 1960, 1990 | VALUE | 5.2 step 1 | small |
| Quarters | `buildings_quarters.py:16-62`, `buildings_guess.py:29`, `buildings_style.py:263`, `:275`, `:307` | 129 names with shares; special quarters; the Castle ("Vár") by name | NEW | step 2 | medium |
| Estates | `buildings_quarters.py:65-102` | 76 circles | NEW | step 3 | medium |
| Style words and rule | `packlib.py:34`, `buildings_style.py:268`; also `buildings_height.py:15`, `buildings_preview.py:13`, `facade_rules.py:173`, `pack_attic.py:40` | 18 styles | NEW | steps 4 and 8 | large |
| Sizes, types, colours | `facades_ref/rules.py`, `pieces.py`, `palettes.py`, `labels.py`, `street.py` -> `docs/facades.json` | measured fronts | NEW | steps 5 and 6, then `build_json.py` | large |
| Pieces | `modules/*.py`, `modules/layers.json` | 98 | part NEW | 5.2, last table | large |
| Paints and stones | `facade_rules.py:159-186` | Zsolnay colours, grey cast stone | VALUE | from the sample | small |
| Names and words | streets `facade_rules.py:36-46`, `:993`; words `buildings_style.py:70`, `pack_shops.py:49` | main, loud and tidy streets; centre; 4.5 km; words for new flats and old inns | VALUE | as in the map | small |
| Single houses | `buildings_byhand.py` (89 ids), `buildings_landmarks.py:20` (33) | repairs by hand | NEW | empty, fill after the first pictures | small |
| Read houses | `facades_ref/seen_colours.txt`, `houses_seen.txt`, `houses_described.txt` | 1,132; 283; 905 (and 1,768 in `docs/handover/readings/`) | NEW | empty, then step 9 | large |
| Test places | `buildings_places.py:17-43`, `buildings_preview.py:21`, `tests/buildings_style_test.py`, `facade_rules_test.py`, `shops_test.py:28`, `landmark_ways.test.mjs:12-37` | 58 places; houses, gates and bridges by name | NEW | before the first run | medium |
| Things on roofs | `pack_attic.py:40-66` | chimneys of old tenements | VALUE | count on aerial photographs | small |
| Rooms and menus | `web/src/world/facade/outfits.js:28-52`, `rooms/glass.py:43`, `rooms/prints.py:56-69` | lunch rooms, Hungarian words | VALUE | local inns and words | medium |
| Own places | `places_own.json`, `rooms/own.py`, `trades.js:52` | two houses, one lunch room | NEW | empty, then 5.4 | medium |
| List of landmarks | `landmarks_ref/catalog.py`, `sites.py`, `facts/`, `selection.json`, `measured.txt`, `colours.txt`, `division.txt`; languages of articles `articles.py:20`; bridge album `drawings.py` | 106 | NEW | 5.3; drop the album | medium |
| Models | `landmarks/*.py`; keep `shared_*.py` | 142 | NEW | about 20 minutes each, finishing included | large |
| Night colours, thin parts, wheel, chairlift | `pack_landmarks.py:39`, `landmark_thin.py:14`, `web/src/world/landmarks.js:16`, `:20-82`, `objects_by_hand.py:67` | names of models | VALUE | own names or empty | small |
