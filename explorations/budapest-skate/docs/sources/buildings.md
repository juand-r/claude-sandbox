# Buildings

What this step makes: every house, hall, shed, tower and chimney of Budapest with its outline, height, roof, age, style and use, and the
surfaces of its walls and roof.

- `BUILD/buildings.pkl`: all buildings of the core and of the ring around it.
- `BUILD/walls.pkl`: the outer walls that can be seen, only for the buildings of the packed regions (`zone` is `core`).
- `BUILD/roofs.pkl`: the surfaces of the roofs, for the same buildings.

`zone` was `core` only inside the thirteen districts until 26 December 2026. The regions that touch them are packed whole, though, and 32,527 houses
on their far side were missing: their places were holes in the ground, into which the player fell. Now `buildings.py` gives `core` to every building
in a packed region, 135,234 in all. The steps before it (guess, style) still learn from the thirteen districts alone, so the numbers below are for those
districts. The fronts of 609 of their 102,707 houses change a little: invented shops are drawn again, and rows of twins now go on over the border.

The fields are described in `docs/CONTRACT.md`. This page says where the data are from, how the step works, how good the result is, and what is
only a guess.

Rebuild everything with `python pipeline/buildings.py`. This also trains the height model again. The files of 23 December 2026 use a model
trained shortly before the last corrections by hand, so a full rebuild gives slightly different heights. `python pipeline/buildings.py from style` starts at a later step. Downloads and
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
   A style that somebody has read from a photograph (`facades_ref/seen_colours.txt`, about 1,130 houses) goes before all this, for the houses themselves, and counts as a date for their neighbours.
8. `height` gives the final height. It trusts, in this order: a height in OpenStreetMap, storeys in OpenStreetMap, the laser, the storeys of a
   twin, the estimate. The storeys count with the usual storey height of the style. The laser corrects them if it is near. Estimated heights
   of houses that share a wall are pulled together, as in a real street.
   A height tag should mean the ridge but often means the eave. Where the storeys are known, the reading that comes nearer to them counts;
   before, such houses were pressed to 2.5 m a storey (Oktogon 1 to 4 had eaves of 13 m, now 19 m). The rule changes 125 houses of the core.
9. `roof` chooses shape, pitch, material and colour of the roof. Tags decide. Without a tag the aerial photograph of 2016 says whether the roof is
   flat, what covers it and in which colour ([aerial.md](aerial.md)). It also says how the roof slopes, where that is sure. Where it is not, the
   slope is drawn by lot, and the chances are those that tagged houses of the same style in Budapest have. Domes and onions come only from tags.
   A tag that the photograph plainly contradicts is overruled; these are listed in `BUILD/roofs_overruled.tsv`.
   Because the programs that read the photograph need the outlines and heights, a new city is built twice: `python buildings.py first`, then
   `roofs_lean.py`, `roofs_look.py`, `roofs_later.py`, `roofs_seen.py`, then `python buildings.py from assemble`. Without the table of
   `roofs_seen.py` the last step stops.
10. `landmarks` writes the key of the landmark on its buildings. The key is only information.
11. `walls` finds the parts of the walls that no neighbour covers, and says what kind of wall it is: street side, courtyard, fire wall without
    windows, or another open side.
12. `roofs` makes the surfaces of the roofs. Each street or courtyard side lets the roof slope down to it. Fire walls and gable ends stay
    upright. Every spot of the roof slopes to the nearest side that it can see. Where two surfaces meet at different heights, an upright piece
    closes the gap. About 3 roofs in 1,000 keep an open edge somewhere. Strips narrower than 0.35 m that would be left to a slope far away go to
    the slope beside them (`absorb_fins`), or they would stand on the roof as upright triangles, as on Fortuna utca 11. The
    surfaces are made in C++ (`cpp/buildings_roofs.cpp`), all roofs in about a minute and a half of computing time.

Nothing is random from run to run: every lot depends only on the id of the building.

## What is measured, what is estimated

Of the 102,707 buildings of the core

- 1,581 have the height that OpenStreetMap gives,
- 19,911 have the storeys of OpenStreetMap, and a height that follows from them,
- 4,277 have a height measured by the laser,
- 76,938 have an estimated height. That is 75 % of the buildings. Two thirds of them are smaller than 200 m2: family houses, garages and sheds. Among the
  42,648 buildings above 200 m2 the estimate stands for 52 % of the built area, storeys for 32 %, the laser for 13 %, a tagged height for 4 %.

A year is known for 2,865 buildings of the core. The age of all others is an estimate. Roof shapes come from a tag for 10,377 buildings.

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

This table tests the estimate against all laser heights, also those that are not believed. The finished height contains one more step, in
which neighbours are pulled together. It was tested the same way, with the own data of each house hidden, but only against laser heights
that are believed:

| Houses | Number | Middle difference | Half are within | Nine of ten are within |
|---|---|---|---|---|
| core | 3,308 | 0.0 | 1.7 | 4.8 |
| core, above 200 m2 | 2,335 | 0.0 | 1.8 | 5.1 |
| core, 60 to 200 m2 | 913 | 0.0 | 1.4 | 3.5 |
| core, below 60 m2 | 60 | -1.0 | 1.7 | 4.4 |
| ring | 3,158 | +0.1 | 1.2 | 3.0 |

Next door neighbours: where OpenStreetMap knows the storeys of both tenements, their eaves differ by 2.6 m in the middle. Where both are
estimated, they differ by 0.95 m. So the estimated streets are more even than real ones.

The laser itself is not perfect. 1,528 houses were seen in more than one pass. The passes differ by 0.9 m in the middle, and by less than 3.4 m
for nine of ten. So a part of the differences in the table is the error of the laser. Of 19,317 houses that a path of the satellite
touches, 8,605 have enough photons for a height that can be trusted. 224 of these were left out because they contradict everything else.

The storeys in OpenStreetMap were also compared with the laser, in 1,632 houses of the core. Half are within 2.4 m, nine of ten within 8.4 m, and there is no
lean to one side. The large errors are houses with parts of different height, where the tag means the highest part.

The storeys were hidden too. For 1,993 buildings of the core above 60 m2 the estimate has exactly the tagged number for 52 of 100, at most one storey
off for 91, and at most two for 97. For 1,057 buildings above 200 m2 with three storeys or more it is 47, 88 and 97.

### Age and style

For 2,250 dated buildings of the core the year was hidden and the period estimated. It is right for 74 of 100, and right or one period off for 86 of
100. Rows are the true period, columns the estimate:

| | before 1920 | 1920-45 | 1946-60 | 1961-90 | later |
|---|---|---|---|---|---|
| before 1920 | 561 | 112 | 12 | 31 | 20 |
| 1920-45 | 31 | 444 | 4 | 53 | 15 |
| 1946-60 | 6 | 24 | 56 | 7 | 13 |
| 1961-90 | 23 | 47 | 3 | 307 | 14 |
| later | 44 | 57 | 3 | 72 | 291 |

Dated houses are better known houses, so for the others the share may be lower.

The rules were compared with photographs of 332 houses that had not been read before. 176 of them were looked at while the rules were changed, 156 only at the end. Each house was judged without its own photograph.

| Photographs | Houses | Right style before | Right style now |
|---|---|---|---|
| read earlier | 788 | 63 % | 70 % |
| new, used to change the rules | 176 | 56 % | 62 % |
| new, looked at only at the end | 156 | 51 % | 54 % |

The last line is the honest one: the gain is 5 houses of 156, which can be chance (one standard error is 4 %). Where only one of the two rules is right, it is the new one for 12 and the old one for 7 of these houses, and for 18 and 7 of the 176. The new photographs hold more plain houses and fewer show streets than the old ones, so the share is lower.
On 2 January 2027 the rule was counted again with 2,158 readings that are none of the 156 houses. Each fifth of them was judged with the other four as evidence. Three things were tried:

| tried | right style on the 2,158 | what it says |
|---|---|---|
| shares of the periods in each quarter mixed with the counted ones, in two strengths | 1,300 and 1,299 instead of 1,297 | the guessed table of the quarters is no worse than the counted one |
| weight of dated neighbours 1.6, 2.5, 4 | 1,279, 1,283, 1,280 | does not matter |
| share of secession as counted: 42 % of the houses above four storeys from before 1920 instead of 37 %, 10 % of the others instead of 5 %, more for six storeys | 1,279 instead of 1,297 | the right number of secession houses in each quarter (54 too many or too few instead of 82), but they are drawn by lot, and more lots mean fewer chance hits |

On the 156 houses the old rule with all new readings as evidence is right for 85, the new one for 86 (87 if the readings that the reader called a guess count as evidence too). That is 55 %, and with an uncertainty of 4 points no progress. `docs/another_city/scripts/style_test/readings.py` repeats the count. Two readers of the same photographs agree on the style in 75 to 80 % of the houses, so more than that cannot be asked; the distance to it will not be closed with the data of the map. This is the reason why every house with a photograph is designed from it.

What changed: secession is common only among high houses and differs from quarter to quarter; low old houses in the closed streets of Pest are eclectic, not baroque; a large public building in the row is no palace;
six storeys are more often from before 1920; detached houses in the outer Terézváros are villas.

`python pipeline/buildings_places.py` compares the model with 58 streets, estates and houses. The list was written from general knowledge of the
city, not taken from the model, but not checked against a source either. At first 50 of 58 agreed. The list then led to some corrections by hand, and
now 55 agree. So 50 is the honest measure. Still wrong are three estates (Kaszásdűlő, Vizafogó, Gyöngyösi utca), where the model has too few panel
houses inside the circle that is tested. These circles also hold offices and other blocks of flats.

### Walls and roofs

`walls.pkl` has 670,163 walls. Visible area: 18.8 km2 on streets, 9.5 km2 in courtyards, 1.4 km2 of fire walls, 30.9 km2 of other open sides. 66 buildings have no
visible wall, because others enclose them.

`roofs.pkl` has 102,707 roofs with 2,076,004 triangles, 14 in the middle, 726 at most. All roofs were checked:

- Every core building has a roof.
- Every roof covers its outline within 0.5 %.
- No ridge is more than 0.1 m below the height that the model gives.
- Two complete runs of the builder gave the same file. After the last small change this was repeated for 685 roofs only.
- 11 of 4,000 roofs have open edges above the eave, 7 m long in the worst case.
- 8 of 67,566 pitched roofs fall more than 0.3 m below the eave behind a small step of the wall, none more than 0.31 m.
- About 6 % of the pitched roofs with more than four corners have an upright face above 2 m inside the outline. Some belong there, others are left over from
  ragged outlines. `absorb_fins` took 27,500 of 390,000 m2 of upright faces from the 2,415 roofs that it changes (1,693 have less, 213 a
  little more). About 50 houses still have such a strip.

## What is still wrong

- Single houses without a tag and without a laser path can be one or two storeys off. Estimated ones among large and new buildings are the least certain.
- The pitch of roofs without a tag is drawn by lot. It is right on average for a style, not for the single house.
- Blocks of flats of 1960 to 1990: whether they are built of panels (`panel`) or not (`slab60`) is certain only in the listed estates.
- Set-back top floors, bays, dormers, chimneys and lift houses are missing, unless somebody has drawn them as parts in OpenStreetMap.
- A few large halls and shopping centres have a laser height that is too low. The clearest case is the Arena Mall (`w25268421`) with an eave of 3.8 m. The laser
  touched it on 510 photons, but it probably took a roof deck or a ramp for the ground. This was seen too late to repair it.
- Some towers and halls carry the height of their highest point for the whole outline in OpenStreetMap. The Opera (46 m eave) and the Vigadó (36 m) are such blocks here.
  The models made by hand replace them.
- Five buildings have storeys that do not fit their height: a houseboat, a part of the Parliament, a station roof, a dome, and one more.
- The ridges of two neighbours with the same height do not always meet, because each roof is made on its own.
- Very ragged outlines give roofs with many small faces.
- The kind of a wall is a rule, not a fact. A side is a street side if a street lies in front of it with no building between. The map draws squares and parks as areas without a street line, so a house that stands in a row at a square had courtyards on all sides. Since 2 January 2027 the longest wall with 32 m of open ground before it counts as the street side of such a house, if it has no other (756 houses, for example Liszt Ferenc tér 10; `fronts_on_squares` in `buildings_walls.py`).
- Several landmarks are drawn in OpenStreetMap only as one block. They need the models made by hand.

## Landmarks

The key in `landmark` marks the buildings of these places:

| Key | Buildings |
|---|---|
| academy_of_sciences | `r11772` |
| agora_tower | `w689388449` (3 parts) |
| allee | `r10785083` |
| applied_arts | `w240902171` |
| aquincum | `w253077458`, `w253046062`, `w253077462`, `w784886682`, `w253077463`, `w784886683`, `w784886681`, `w253046063` and 12 more |
| arena_mall | `w25268421` |
| arkad | `w76136941` (2 parts) |
| athletics_centre | `r17534030` |
| balna | `w1214545019` (3 parts) |
| batthyany_market | `w50880840` |
| bme_main | `w24727135` (7 parts) |
| buda_castle | `r6486918` (2 parts), `w306003619`, `w592850906`, `w1385658763` (2 parts), `w486454446` |
| carmelite_monastery | `r165909` |
| castle_garden_bazaar | `w250256590`, `w375466379`, `w250256587`, `w375466378`, `w250256594` |
| chain_bridge | `w197110388`, `w197110387` |
| chairlift | `w741762142`, `w179310817` |
| citadella | `r20421437`, `mseb9219a4-49d6-4de5-82f1-b084bf229c4f`, `w828709363`, `w345057628` (3 parts) |
| corvin_plaza | `w83180446` |
| corvinus | `w25043411` (3 parts) |
| deli_station | `w706621044` |
| dohany_synagogue | `w223530620` (3 parts), `w223530623`, `w385832061`, `w223530626`, `w223530625` |
| duna_arena | `w503447204` |
| duna_plaza | `w26836537` |
| duna_tower | `w159555865` (6 parts) |
| elisabeth_lookout | `w270298735` (4 parts) |
| elte_btk | `w35069971` |
| elte_law | `r15839`, `w252018246` |
| etele_plaza | `w932642500` |
| ethnography_museum | `r13957874` (2 parts) |
| europe_tower | `w155440036` |
| europeum | `w308551954` |
| expo_hotel | `w192355320` (2 parts) |
| faluhaz | `w40664437` |
| finance_ministry | `r5639456` |
| fishermans_bastion | `r17948384` |
| gellert_bath | `w46769968` |
| gellert_monument | `w722158598` |
| geological_institute | `r3444325` |
| great_market_hall | `w24323859` |
| gresham_palace | `r11847` |
| groupama_arena | `r3346783` |
| gul_baba | `w37126204` |
| house_of_music | `w759007872` |
| house_of_terror | `r2203495` |
| ice_rink | `w25228492` |
| inner_city_church | `w24321885` (4 parts) |
| island_water_tower | `w135302046` |
| kelenfold_power_station | `w459864182`, `w459864181`, `w510463639`, `n4555913931`, `n4555913930`, `n4555913928`, `n4555913929` |
| keleti_station | `r9906133` (12 parts) |
| kiraly_bath | `w249666309`, `w481583656`, `r7094384`, `w481583655` |
| klotild_palaces | `w24324019`, `r14580` |
| kobanya_church | `w1009647917` (3 parts) |
| kodaly_korond | `r3463897`, `r3461792`, `r2832063`, `r2834398` |
| korszallo | `w415556517` (2 parts), `w166221494` |
| lehel_market | `w130102072` |
| liberty_bridge | `w197315955`, `w197315956` |
| ludovika | `r2897635` |
| madach_houses | `w259518694`, `w259518704`, `w259518702`, `w259518705` |
| magdalene_tower | `w250071203` (2 parts) |
| mammut | `w50847315`, `w156980496` |
| matthias_church | `w37135081` (43 parts) |
| metro4_gellert | `w114812517` |
| military_amphitheatre | `w198706419`, `w198702416`, `w198733679`, `w198702414`, `w198702418`, `w198733680`, `w198702410`, `w198702413` and 23 more |
| mol_campus | `w743811204` (2 parts) |
| mom_park | `w197546072` |
| mta_kutatohaz | `w202338331` |
| mucsarnok | `w25216715` |
| mupa | `w35779030` (9 parts) |
| museum_fine_arts | `w25216718` |
| national_archives | `w25540067`, `w306002212` |
| national_museum | `r12963` |
| national_theatre | `w127065014`, `w543285043` |
| new_york_palace | `w259011268` |
| novotel_tower | `w170168546` |
| nyugati_station | `w24000268` (19 parts) |
| nyugdijfolyosito | `w114465303` (2 parts) |
| obuda_chimney | `w462163803` (4 parts) |
| obuda_gasworks | `w253040247`, `w253040244`, `w253040245`, `w253040248` |
| opera | `w24000390` |
| palace_of_justice | `r11766` |
| papp_laszlo_arena | `w25266203` |
| parisi_udvar | `w24324025` |
| parliament | `r3199085` (143 parts) |
| police_headquarters | `r9421714` |
| postal_savings_bank | `r11846` |
| promenade_hotels | `w24050409`, `w191243451` (11 parts) |
| puskas_arena | `r8766354`, `r10981440` |
| rakoczi_bridge | `w911018467`, `w911018466`, `w911018465`, `w911018468`, `w911018469` |
| riding_hall | `w753428261`, `w753428262` |
| rudas_bath | `w345055301`, `w345055302`, `w345055304`, `w345055305`, `w345055308`, `r9096453`, `w345055303`, `w345055306` and 1 more |
| sandor_palace | `r165910` |
| savoya_park | `w102022716` |
| schonherz | `w776062316` (15 parts) |
| siklo_tunnel | `w293068538`, `w33300733`, `w347623537` |
| sote_tower | `w681986337` (4 parts) |
| st_anne_church | `w243689215` |
| st_elizabeth_church | `w25277227` |
| st_stephens_basilica | `w313947864` (19 parts) |
| sugar | `w69307107` |
| svabhegy_water_tower | `w317775604` |
| szabadsag_ter | `r11832`, `r11844` |
| szava_utca_tower | `w188139144` (3 parts) |
| szechenyi_bath | `r19023` |
| szell_kalman_ter | `w487173839` (2 parts), `w532777789`, `w595413637`, `w595413639`, `w595413636`, `w532777790`, `w595413638` |
| szent_imre_church | `w53040448` (10 parts) |
| szent_istvan_park | `r1974696` |
| szilagyi_church | `w249932064` |
| tatai_water_tower | `w123837132` |
| tuskecsarnok | `w42816882`, `w268559472` (3 parts) |
| tv_tower | `w135931007` |
| uvaterv | `w183435085` |
| vajdahunyad | `r18446911`, `w1344462345`, `w496365726`, `w1344462344`, `w131749460`, `r19016`, `w25221552`, `w1070741272` and 4 more |
| varosmajor_church | `w250716920`, `w250716921`, `w375364524`, `w471044188`, `w464999554`, `w730313069`, `w692356205` |
| vigado | `w24038230` |
| vigszinhaz | `w24054231` |
| westend | `w24000485` |
| zeneakademia | `r156392` |
| zoo | `w419586780`, `w25225151`, `w25225154`, `r6221648` |

These places have no building of their own in OpenStreetMap, so the key is not in the file: national_unity_memorial, budapest_eye, liberty_statue, bem_statue,
heroes_square, memorial_1956, and the bridges elisabeth, margaret, petofi, southern_railway, arpad, k and northern_railway.
