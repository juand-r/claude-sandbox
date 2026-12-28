# Things in the streets and parks: BUILD/objects.pkl

This step places everything that stands in the streets and parks of the packed regions (`common.packed()`): trees, lamps, traffic lights, signs, stops,
overhead wire masts, benches and other furniture, statues, parked cars, shop fronts, doors, cafe tables, house numbers,
street name plates and the names for the map.

Until 26 December 2026 it stopped at the border of the thirteen districts. The regions are packed whole, so 62 km2 of streets on their far side had no
lamp, sign, stop or tree, although one can skate there. Counts and shares below that name the core were measured before that and hold for the districts.
Street name plates carry the number of the district. `districts.pkl` does not have those that only touch the packed regions in the south and east, so
no plate is hung there.

## Run it

```
cd pipeline
python objects.py          # runs the steps whose result is missing or out of date, then writes BUILD/objects.pkl
python objects.py keep     # the same, but keeps the street layers after a small repair of ground.pkl or buildings.pkl
python objects.py all      # runs every step again
python objects_check.py    # counts and comparisons
python objects_check.py pictures oktogon var villa      # top views in BUILD/preview/obj_<name>.png
```

The eleven steps from the street layers on need 557 s of computing time. One step after the other took 11 minutes, on a machine that was busy with other work.
Reading the map takes 75 s more. The time for finding the crowns was not measured. Steps that do not need each other run side by side,
up to three at once. A further step only starts when 4.5 GB of memory are free. The largest step takes 2.7 GB. The results of the steps
are kept in BUILD/objects_cache, and what they print is kept in BUILD/objects_cache/log.

`python objects.py` looks at the dates of the files. A step runs again when its script, the OpenStreetMap file, ground.pkl,
buildings.pkl or the result of a step that it reads is newer than its own result. After a small repair of the ground or of a
house this is often not worth the time. Then `python objects.py join` is enough: it writes the file again from the finished
parts and leaves out trees that stand in new houses.

Roads, kerbs, car parks and painted parking bays come from ground.pkl. Without that file the edges of the roads are computed from
the tags of OpenStreetMap. This works, but then many signs and traffic lights stand on the roads that the game draws.

No number in the file depends on the heights of the ground. All heights are above the foot of the thing. The only exception is
`height` in `place_name`: it is the height above the sea that OpenStreetMap gives for a hill, 0 when it gives none.

## Sources

| Source | Address | Licence | Date | Used for |
|---|---|---|---|---|
| OpenStreetMap | RAW/bp.osm.pbf, cut from the Budapest extract of BBBike | ODbL 1.0, (c) OpenStreetMap contributors | 19 December 2026 | nearly all single things, names, addresses, parking rules |
| Canopy height map, version 2, of Meta and the World Resources Institute | `s3://dataforgood-fb-data/forests/v2/global/dinov3_global_chm_v2_ml3/chm/`, files 1202310303, 1202310312, 1202310321, 1202310330 | CC BY 4.0 | read on 22 December 2026 | place, height and crown of trees that nobody has mapped |
| buildings.pkl of this project | see docs/sources/buildings.md | | | outlines of the houses, numbers of the walls |
| Book of the city's park authority: 150 years of Fokert, 2017 | fotav.budapestikozmuvek.hu, section publications | only facts taken | 22 December 2026 | which trees grow in which avenue |
| Study plan of the Grand Boulevard, 2020 | https://budapest.hu/api/file/doc/_Nagykorut_tanulmanyterv_2020_osszefuzott_20220310_web.pdf | only facts taken | 22 December 2026 | number and species of its trees |
| Thesis on the trees of district XI, MATE, 2025 | https://stud.mater.uni-mate.hu/13129/1/839468622.pdf | only facts taken | 22 December 2026 | shares of the species in streets |
| We Love Budapest, article on avenues | https://welovebudapest.com/toplista/budapesti-fasorok-toth-arpad-setany-szilagyi-erzsebet-fasor/ | only facts taken | 22 December 2026 | species of some avenues |
| ICESat-2 laser heights (ATL08), through OpenAltimetry | see docs/sources/terrain.md | free of rights | 2018 to 2026 | only to check tree heights |
| Timetable of BKK | RAW/bkk_gtfs.zip | see docs/sources/transit.md | | only to check the stops |

The licence of the canopy map was checked on 23 December 2026. The register of open data on AWS has an entry of its own for version 2,
and it covers the folder that we used: https://registry.opendata.aws/dataforgood-fb-forestsv2/. It says CC BY 4.0. There is no licence file
in the folder beside the data. The licence asks us to name the source. The register gives this text for it:

> Meta and World Resources Institute (WRI) - 2026. Version 2 High Resolution Canopy Height Maps (CHMv2). Source imagery for CHM
> (c) 2016 Vantor. Accessed 22 December 2026.

The city has a register of its trees, called BP Fatar (https://infogardenweb.hu/bpfatar/). It can be opened in a browser, but it
states no licence for the use of its data. It was therefore not used, and nothing was copied from it.

## How the things are placed

### Trees

A tree comes from one of four sources, in this order of trust.

1. Mapped one by one in OpenStreetMap. The place is exact. Species and size are used where they are given.
2. Known avenues, planted on both sides at a regular distance behind the kerb. These are the boulevards, Bartok Bela ut and Stefania ut.
3. Rows of trees that are drawn as a line in OpenStreetMap. Crowns in the canopy map show where the trees stand. Gaps are filled at
   regular distances.
4. All other crowns in the canopy height map. Its pixels are about 0.8 m wide. A crown is a local peak of the height. Crowns that are too wide for their height are
   split into several trees.

The canopy map takes edges of roofs for small crowns. Close to the walls of houses it shows many more small crowns than farther away,
but not more wide ones. Small crowns right at a wall are therefore left out: 14,814 in all. By our estimate about half of them are real
trees that are lost by this rule. Crowns within 3 m of a mapped statue are left out too, 39 in all.

The canopy map lies beside the true place by up to 6 m, in most parts of the city by about 3 m to the south. It is therefore first moved, region by region, onto the mapped trees and houses.

Trees keep clear of houses, carriageways, tracks and water. Street trees stand about 1 m behind the kerb.

The species comes from the tags when there are any. Otherwise it comes from the street, when enough trees of the street have a known
species. Otherwise it is drawn by chance from a mixture for that kind of place: street, park, villa garden, family house,
housing estate, courtyard, cemetery, river bank. The large parks have mixtures of their own.

Woods larger than one hectare are not listed tree by tree. They are polygons with a number of trees per hectare, a mixture of
species and a range of heights. The game fills them in.

### Lamps

Mapped lamps keep their place. They are moved only when they would stand on a road, on a track or in a house. Gaps along streets, squares, lit paths
and pedestrian streets are filled at usual distances of 24 to 36 m, by the kind of street.

The kind follows the place. Candelabra stand in the Castle, on Andrassy ut, on the quays and bridges and on a list of squares.
Lamps hang on wires in narrow inner streets with houses on both sides. Masts stand on large roads, single poles in garden districts, low lamps in parks.

### Crossings, traffic lights, signs, stops

Crossings lie where they are mapped, at a right angle to the road. Junctions with mapped traffic lights get lights for every
direction from which traffic may arrive, and two small lights for each crossing on foot. `phase` says which lights are green at the same time.

Signs are set by the rules of the road: priority signs where they are mapped, one-way, no entry, speed zones, crossings and parking by rule from the tags.

Stops are the mapped platforms and poles. They look at the arriving traffic. Shelters stand where the tags say that there is one.

### Masts and wires

Masts of the railway are mostly mapped. For trams and trolleybuses a support is set every 30 m. In narrow streets the wire
runs from house to house, elsewhere between two masts. A mast that would stand within 1.3 m of a lamp shares its post.

### Furniture and statues

Benches, bins, bicycle stands, post boxes, fountains, playground devices, machines, hydrants, advertising columns and statues are
mapped as points. They are moved by at most 3 m to stand clear. Things that belong to a house, such as cash points and lockers, are pushed onto the
nearest wall. Playgrounds without mapped devices get a usual set of them. Some inner streets get a row of bollards by rule.
Mapped bollards near the edge of a road are set behind its kerb. Those on the line of a street stay, because they close it.

### Parked cars

About 400 km of kerb have mapped parking rules: in the lane, half on the kerb or on the pavement; in line, slanted or upright.
Cars follow them. In other small streets the width of the road and of the pavement decides. No cars are set by guess in
streets that are closed to traffic, in the large parks, on Margaret Island or on Heroes' Square.

Where the ground step has painted bays, cars stand exactly in these bays. Elsewhere they are lined up here. These cars keep driveways
and the aisles of car parks free.

The share of places that are taken is an estimate: 88 % in the inner city, 74 % in housing estates, 36 % in villa districts and 30 % in
streets of family houses. Types and colours are also estimates.

### Shops, doors and tables

Every shop, restaurant, office and public building of the map gets a place on a wall. The house is the one in which it is mapped; a
point that lies at most 5 m beyond the party wall of the house with its address belongs to that house, and so does a point in the open at most
20 m before it (62 places, among them the Hotel Flandria and the museum Bajor Gizi; before, some of them stood as huts on the pavement).

The address decides which wall, the point decides the metre. A corner house has two streets: of 25,788 places 12,796 have an address
whose street their house looks at, and with 3,015 of them the nearest wall looks at another street. Where the wall of the address is at most 7 m
farther away than the nearest one (`OTHER_ADDRESS`), it wins; where the point lies right behind another wall, the point wins (shops in
passages and at the back of housing blocks, 36 maps looked at). Without a street in the address the nearest wall that looks at a street is taken.

A cut or rounded corner shorter than 3 m has no window: a shop with its point there stands on the wall beside it. A theatre, bar or workshop in a yard, whose own
house does not see the street of its address, has its name on the house before it, where one goes in: over the door for kinds that one enters through a
door (`AT_THE_DOOR`), else a plate. Five places are closed in the map, but their name still stands on the house, so they are kept (`STILL_THERE`): Ruszwurm, Mátyás Pince, the
Hotel Gellért and its bath, the market hall in Hold utca.  A place with a `shop` and an `amenity` as well is the restaurant, café or pharmacy (`SERVES`), unless the shop is
a confectioner, baker, butcher, wine merchant, bookshop or florist with a few tables (`WITH_TABLES`).  Five famous places have a front much wider than usual, which the map does not
say: Gerbeaud, Centrál, Művész, Bambi, Gundel (`WIDE_FRONTS`, in metres).

`along` is the metre of the point, not moved for neighbours. `from_` and `to` say how far the map lets the place reach along the wall:
both equal `along` for a point, and are the ends of the outline for a shop mapped as an area. A hotel, theatre or school whose house has a
door in the map stands at that door. The width follows the kind and what the neighbours leave; how many window axes a shop really gets is decided in
`pack_shops.py`. Shops and restaurants deep inside malls and those underground without a street are left out (about 1,500 of 24,000 in the playable city), cinemas and libraries
there are not: their name hangs outside. Places on upper floors get a plate beside the door.

Tables stand in front of places that are mapped with seats outside.

### Addresses and names

House numbers sit on the wall nearest to the mapped address. Street name plates are set at the corners of streets by rule: on a wall when a
house stands there, else on a lamp or a post. Names for the map carry an importance from 0 to 100. The importance of the best-known
places is a list made by hand.

## What is in the file

A dict. Each kind of thing is one numpy record array. `e` and `n` are metres. `dir` is a compass bearing in degrees: 0 north, 90 east.
The meaning of every code is in `meta["codes"][array][field]`.

`source` says where a thing is from: 0 mapped, 1 set by rule. Trees and cars have more values, see `meta["codes"]`.
`deck` = 1 means that the thing stands on a bridge, so its foot is at the height of the bridge and not of the ground.

| Array | Fields besides e, n, dir, kind, source, deck | Meaning of `dir` |
|---|---|---|
| `tree` | `h` height, `r` radius of the crown, `species`, `place`, `pit` 1 = in a paved surface, `rank` 0 = most important for the picture | none |
| `forest` (list) | `poly`, `density` trees per hectare, `h_low h_mid h_high`, `r_mid`, `mix` list of (species, share) | none |
| `lamp` | `h`, `arm`, `lights`, `tint`, `a` and `b` ends of the wire | the arm, towards the road; for lamps on wires along the street |
| `signal` | `arm` length of the arm, `junction`, `phase` | the way the light looks |
| `crossing` | `length`, `width`, `signals`, `island`, `road` width of the road, `a`, `b` ends | along the walk |
| `sign` | `value` for example 30 | the way the face looks |
| `stop`, `shelter` | `shelter`, `name`; `length`, `width` | the way it looks; the open side |
| `mast`, `span` | `h`, `arm`; `a`, `b`, `h`, `wall` 1 = fixed to houses | towards the track |
| furniture: `bench bin bollard bike_stand bike_share post_box drinking_fountain fountain playground fitness table_tennis flag atm machine hydrant cabinet phone parcel_locker container mirror clock column power_pole cycle_barrier info charger toilet` | `size`, `count` | the front; for a bench the view of those who sit on it |
| `statue` | `h`, `importance`, `name`, `material` | the front |
| `parked_car` | `color`, `stands` | the nose |
| `shop` | `width`, `importance`, `floor`, `plate` 1 = only a small plate beside a door, `tables`, `name`, `brand`, `building`, `edge`, `along`, `from_`, `to`, `osm` (n, w or r and the number in OpenStreetMap) | out of the wall |
| `door` | `width`, `building`, `edge`, `along` | out of the wall |
| `kiosk`, `table` | `width`, `depth`, `name`; `seats`, `umbrella`, `color`, `place` number of the shop or -1 | the front |
| `address`, `nameplate` | `street`, `number`, `wall`; `name`, `district`, `mount` | out of the wall |
| `street_name` (list) | `name`, `class`, `length`, `importance`, `lines` | none |
| `place_name` | `radius`, `importance`, `height`, `name`, `name_en`, `osm` | none |
| `metro_door` | `station`, `lines`, `exit`, `building` 1 = inside a house | the way down; not a number when unknown |

`building` is the `id` in buildings.pkl. `edge` is the number of the edge in the outer ring of its polygon, `along` the distance in metres from the start of that edge.

## How good it is

All numbers are from the file of 23 December 2026, 04:24 UTC. It is made from the ground.pkl of 04:11 and the buildings.pkl of 01:55.
Where another version was measured, the text says so.

### How much is mapped and how much is set by rule

| Thing | Number | Mapped | By rule |
|---|---|---|---|
| Trees, one by one | 604,108 | 21,610 | 1,384 in known avenues, 21,624 in mapped rows, 559,490 seen in the canopy map |
| Trees in 1,700 woods, 32.9 km2 | 734,359 when filled in | the outlines follow the canopy map | all |
| Lamps | 82,595 | 15,178 | 67,417 |
| Traffic lights | 7,684 | 6,078 | 1,606 |
| Signs | 13,312 | 2,449 | 10,863 |
| Shelters | 1,504 | 510 | 994, where a stop has the tag for a shelter |
| Masts for wires | 14,230 | 1,144 | 13,086 |
| Bollards | 6,011 | 2,438 | 3,573 |
| Playground devices | 3,272 | 1,611 | 1,661 |
| Parked cars | 206,778 | 0 | all: 47,739 where parking is mapped or painted, 59,167 on mapped car parks, 191 at taxi stands, 99,681 by guess |
| Name plates | 25,310 | 0 | all; the names are mapped |
| Tables | 7,093 | 0 | all, at 897 places that are mapped with seats outside |

Everything else is mapped: 7,059 crossings, 3,123 stops, 10,479 benches, 8,784 bins, 8,659 hydrants, 2,862 machines, 2,853 statues and plaques,
2,216 bicycle stands, 1,486 power poles, 1,480 advertising columns and boards, 20,207 places with a front, 9,933 doors, 249 kiosks, 74,530 addresses
and smaller groups. The kind, the direction or the size of a mapped thing is often set by rule.

### Nothing stands where it should not

`objects_check.py` tests the foot of every thing that stands on the ground.

- In houses: 0 of all things. The houses are read directly from buildings.pkl.
- On carriageways: 0 trees, lamps, lights, signs, stops, masts, benches and hydrants. There are 300 mapped bollards and 3 cycle barriers. Most of these
  bollards close a street. There are also 86 cars on car parks whose middle lies on an aisle.
- On tracks: 3 fountains, 2 cycle barriers and 1 mirror.
- In water: 37 fountains and 8 statues in ponds, and 4 machines.
- Things on bridges, on wires and on walls, and plates that lie flat in the ground are not part of this test.

The same test with the region files of the ground step, without the layers of this step, gives the same: only bollards, cycle barriers and 63 cars.
Of the cars that belong in the lane, 99.1 % have their middle on a carriageway.

All 120,358 shops, doors, house numbers and wall plates lie on their wall. Their numbers `building`, `edge` and `along` lead to the same point in buildings.pkl.
136 of them look into another house that stands less than 0.8 m away.

Of the cars, 32 touch a house. None touches another car or a trunk.

### Comparison with other sources

- Stops: the timetable of BKK has 3,019 stops in the core. A stop post stands within 10 m of 68.5 % and within 25 m of 89.5 % of them. 146 are farther than 40 m.
  Some of these are gates of depots.
- Lamps: 96.8 % of the main streets and 95.7 % of the small streets have a lamp within 25 m. For pedestrian streets it is 90.6 %.
- Boulevard trees: the study of 2020 counts 691 trees on the Grand Boulevard. An earlier version of the rule gave 642 without Ferenc korut. This was not counted again.
- Tree heights: the heights of the canopy map were compared with laser heights of ICESat-2 along 4,890 pieces of its path without houses. In dense wood
  the middle heights agree within about 2 m, for example 13.0 and 13.9 m, 19.0 and 18.0 m, 22.1 and 20.2 m. For single pieces the agreement is weak, the correlation is 0.49.
- Pictures: Oktogon, Varosliget, Margaret Island, the Castle, a street of villas, Heroes' Square and Kossuth ter were drawn from this file,
  seen from above, and looked at. The game itself was not looked at.

## What is wrong or unsure

- Trees from the canopy map have the right place within a few metres, but the species is a guess.
- All trees from the canopy map show the state of one satellite image of 15 October 2019. This is the date in the files beside the map. Trees that
  were planted or felled later are wrong. In mid October some trees may already have lost leaves.
- Some false trees are still there. Five small ones stand at the walls of the Parliament.
- 1,640 pairs of posts stand closer than 0.5 m. In 468 of them a mast shares the post of a lamp, as intended.
  In about 320 both posts are mapped so close. In the others, about 740, at least one was set by rule, and these could be improved.
- 1.5 % of the length of the main streets and 2.9 % of the small streets have no lamp within 45 m.
- The kinds of lamps are set by rules for places and streets. No register of lamps was used.
- The number of parked cars, their types and their colours are estimates. Nobody counted cars.
- Cars keep 1.2 m free on each side of the middle of a driveway. A car may still stand close to the corner of its mouth.
- 43 of the 232 entrances of the underground lie inside a house. They carry `building` = 1. 25 have no known direction.
- Of 11,871 mapped doors, 1,938 (16 %) found no wall and are not in the file. Of 83,648 mapped house numbers, 9,118 (11 %) are not in the file.
  Another 2,710 house numbers are in the file but have no wall.
- Statues of monuments and lamps on bridges may stand twice when the model of the landmark has them too.
