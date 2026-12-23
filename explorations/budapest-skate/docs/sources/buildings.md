# Buildings

What this step makes: every house, hall, shed, tower and chimney of Budapest with its outline, height, roof, age, style and use, and the
surfaces of its walls and roof.

- `BUILD/buildings.pkl`: all buildings of the core and of the ring around it.
- `BUILD/walls.pkl`: the outer walls that can be seen, core only.
- `BUILD/roofs.pkl`: the surfaces of the roofs, core only.

The fields are described in `docs/CONTRACT.md`. This page says where the data are from, how the step works, how good the result is, and what is
only a guess.

Rebuild everything with `python pipeline/buildings.py`. `python pipeline/buildings.py from style` starts at a later step. Downloads and
the photons of the laser are kept, so a second run needs no network.

## Sources

| Source | Address | Licence | Read on | Used for |
|---|---|---|---|---|
| OpenStreetMap, extract of BBBike | `RAW/bp.osm.pbf` | ODbL, (c) OpenStreetMap contributors | 22 December 2026 | outlines, parts, storeys, heights, names, addresses, years, roofs, land use, streets |
| ICESat-2 laser heights, ATL03, single photons (NASA) | see `terrain.md` | free, please cite NASA and NSIDC | 22 December 2026 | measured height of roofs along the paths of the satellite |
| Urban Atlas, building heights 2012, 10 m grid (Copernicus, EEA) | `image.discomap.eea.europa.eu`, service `UrbanAtlas/UA_BuildingHeights_2012_10m` | free with credit to the Copernicus Land Monitoring Service of the EEA | 22 December 2026 | rough height; which houses did not exist in 2012 |
| WSF3D V02, building height, 90 m grid (DLR) | `download.geoservice.dlr.de/WSF3D/files/global` | CC BY 4.0. Esch and others 2022, Remote Sensing of Environment 270, 112877 | 23 December 2026 | rough height of the surroundings |
| Overture Maps, release 2026-12-16.0, outlines made by Microsoft from pictures | `s3://overturemaps-us-west-2/release/2026-12-16.0/theme=buildings` | ODbL | 22 December 2026 | houses that OpenStreetMap lacks |
| Canopy height of Meta and the World Resources Institute | see `objects.md` | CC BY 4.0 | 22 December 2026 | to tell trees from houses among the outlines of Microsoft |
| GEDTM30, bare ground | see `terrain.md` | CC BY 4.0, OpenGeoHub | 22 December 2026 | first guess of the ground under the laser |
| Hungarian Wikipedia, "Budapest lakótelepeinek listája" | `hu.wikipedia.org` | CC BY-SA 4.0 | 23 December 2026 | names and years of the housing estates |
| Schell, reference page of the MVM Dome | `schell.eu/en/references/mvm-dome-budapest` | one fact | 23 December 2026 | height of the arena, 40.5 m |
| Hungarian State Opera, page on the Eiffel hall | `opera.hu/en/about-us/building/eiffel` | one fact | 23 December 2026 | year of the hall, 1886 |

Only compared with the result, nothing of them is in it:

| Source | Address | Licence | What came out |
|---|---|---|---|
| Copernicus GLO-30 | see `terrain.md` | free with credit | useless for single houses |
| EUBUCCO v0.2 | `s3.eubucco.com/eubucco/v0.2` | ODbL | its heights in Budapest come from OpenStreetMap and Urban Atlas, so it adds nothing |
| 3D-GloBFP | `figshare.com`, files 54032762 and 54032840 | CC BY 4.0 | no relation to the true heights in Budapest |
| GlobalBuildingAtlas, LoD1 | `data.source.coop/tge-labs/globalbuildingatlas-lod1` | CC BY-NC 4.0 | the best of all ready-made data, but not free for every use, so it stays out |

The building history of the quarters (`buildings_quarters.py`), the corrections of single houses (`buildings_byhand.py`) and the list of
known places (`buildings_places.py`) are written from general knowledge of the city. They were not checked against a book or a page, except
where a line says so.

## How it works

Each step is a script `pipeline/buildings_<name>.py`.

1. `osm` and `extra` read the outlines. OpenStreetMap is nearly complete. About half of the extra outlines of Microsoft are pools, terraces or lorries.
   So an extra outline is kept only if Urban Atlas saw a building there and no trees stand on it.
2. `geom` cleans the outlines. Afterwards no two buildings overlap, and houses that share a wall really touch. Where a house is drawn in
   parts, each spot belongs to the highest part. Only things that hover, such as canopies and bridges between houses, keep a height of
   their underside (`min_h`).
3. `sources` reads the outside height data at every outline.
4. `laser` looks for the roofs in the photons of the satellite. The path of the satellite is some metres off. So each path is moved to
   the place where its high and low photons fit the outlines best. The ground is taken from the same path. The photons over a house give the
   middle height of its roof.
5. `shape` measures the form of every outline: area, depth, courtyard, shared walls, distance to the street, and how densely the area is built.
   It also finds twins: houses with the same outline close to each other. Twins were built together, so they share height, age and roof.
6. `guess` estimates the height of the houses that nobody has measured. It learns from the laser and from the storeys in OpenStreetMap
   (boosted decision trees). It looks at Urban Atlas, WSF3D, the form of the outline, the surroundings and the known heights near by. Houses
   that Urban Atlas did not see in 2012 have a model of their own.
7. `style` estimates the period: before 1920, 1920 to 1945, 1946 to 1960, 1961 to 1990, or later. A year in OpenStreetMap decides at once. Without
   one it starts from the history of the quarter, and then weighs the storeys, the form of the outline, the dated houses near by, the
   name, and whether the house existed in 2012. The style follows from the period, the use and the quarter. The housing estates come from a list.
8. `height` gives the final height. It trusts, in this order: a height in OpenStreetMap, storeys in OpenStreetMap, the laser, the storeys of a
   twin, the estimate. The storeys count with the usual storey height of the style. The laser corrects them if it is near. Estimated heights
   of houses that share a wall are pulled together, as in a real street.
9. `roof` chooses shape, pitch, material and colour of the roof. Tags decide. Without a tag the shape is drawn by lot. The chances are those that
   tagged houses of the same style in Budapest have. Domes and onions come only from tags.
10. `landmarks` writes the key of the landmark on its buildings. The key is only information.
11. `walls` finds the parts of the walls that no neighbour covers, and says what kind of wall it is: street side, courtyard, fire wall without
    windows, or another open side.
12. `roofs` makes the surfaces of the roofs. Each street or courtyard side lets the roof slope down to it. Fire walls and gable ends stay
    upright. Every spot of the roof slopes to the nearest side that it can see. Where two surfaces meet at different heights, an upright piece
    closes the gap. So the roofs have no holes, whatever the outline.

Nothing is random from run to run: every lot depends only on the id of the building.

## What is measured, what is estimated

Of the @@CORE@@ buildings of the core

- @@TAG@@ have the height that OpenStreetMap gives,
- @@LEVELS@@ have the storeys of OpenStreetMap, and a height that follows from them,
- @@LASER@@ have a height measured by the laser,
- @@MODEL@@ have an estimated height. That is @@MODELSHARE@@ of the houses, but only @@MODELAREA@@ of the built area above 200 m2 of outline: most of them are family houses,
  garages and sheds.

A year is known for @@YEARS@@ buildings of the core. The age of all others is an estimate. Roof shapes come from a tag for @@ROOFTAG@@ buildings.

## Measured quality

### Outlines

The outlines of OpenStreetMap cover 58.34 km2 in the core and the ring. The result covers 58.19 km2. What is missing are slivers, things under
4 m2 and things that are no buildings. The overlaps that remain add up to 870 m2, and none is thicker than 30 cm. Of 10,904 outlines of
Microsoft without a house in OpenStreetMap 3,047 were kept. The rule was tested on places where OpenStreetMap does know the houses. There
73 to 93 of 100 outlines that pass it are real, the larger ones more often.

### Height

For the test the model learned without the laser of a whole square of 600 m by 600 m, and was then compared with the laser there. This was done for
the whole city, square by square. The table shows houses without storeys or height in OpenStreetMap. All numbers are metres, for the middle
height of the roof.

| Houses | Number | Middle difference | Half are within | Nine of ten are within |
|---|---|---|---|---|
| core and ring | 6,585 | +0.2 | 1.4 | 4.2 |
| core | 3,413 | +0.1 | 1.7 | 5.2 |
| core, above 200 m2 | 2,424 | +0.1 | 1.9 | 5.7 |
| core, 60 to 200 m2 | 928 | +0.1 | 1.4 | 3.7 |
| core, below 60 m2 | 61 | +0.7 | 1.8 | 3.4 |
| core, built after 2012 | 233 | +0.1 | 1.5 | 5.5 |
| for comparison: Urban Atlas alone, core | 3,133 | +1.8 | 2.9 | 7.4 |

@@NEIGHBOURS@@

The laser itself is not perfect. 1,528 houses were seen in more than one pass. The passes differ by 0.9 m in the middle, and by less than 3.4 m
for nine of ten. So a part of the differences in the table is the error of the laser. Of 19,317 houses that a path of the satellite
touches, 8,605 have enough photons for a height that can be trusted. 224 of these were left out because they contradict everything else.

The storeys in OpenStreetMap were also compared with the laser, in 1,632 houses of the core. Half are within 2.4 m, nine of ten within 8.4 m, and there is no
lean to one side. The large errors are houses with parts of different height, where the tag means the highest part.

@@HIDDEN@@

### Age and style

For 2,250 dated buildings of the core the year was hidden and the period estimated. It is right for 73 of 100, and right or one period off for 85 of
100. Rows are the true period, columns the estimate:

| | before 1920 | 1920-45 | 1946-60 | 1961-90 | later |
|---|---|---|---|---|---|
| before 1920 | 548 | 122 | 12 | 32 | 22 |
| 1920-45 | 25 | 449 | 4 | 53 | 16 |
| 1946-60 | 5 | 23 | 56 | 8 | 14 |
| 1961-90 | 23 | 47 | 3 | 307 | 14 |
| later | 41 | 59 | 3 | 72 | 292 |

Dated houses are better known houses, so for the others the share may be lower.

`python pipeline/buildings_places.py` compares the model with 58 streets, estates and houses that people who know Budapest agree on. The list was
written before the result was looked at. @@PLACES@@

### Walls and roofs

@@SURFACES@@

## What is still wrong

- Single houses without a tag and without a laser path can be one or two storeys off. Estimated ones among large and new buildings are the least certain.
- Pitch, material and colour of roofs without a tag are drawn by lot. They are right on average for a style, not for the single house.
- Blocks of flats of 1960 to 1990: whether they are built of panels (`panel`) or not (`slab60`) is certain only in the listed estates.
- Set-back top floors, bays, dormers, chimneys and lift houses are missing, unless somebody has drawn them as parts in OpenStreetMap.
- The ridges of two neighbours with the same height do not always meet, because each roof is made on its own.
- Very ragged outlines give roofs with many small faces.
- The kind of a wall is a rule, not a fact. A side is a street side if a street lies in front of it with no building between.
- Several landmarks are drawn in OpenStreetMap only as one block. They need the models made by hand.

## Landmarks

The key in `landmark` marks the buildings of these places:

@@LANDMARKS@@
