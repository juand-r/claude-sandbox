# Things in the streets and parks: BUILD/objects.pkl

This step places everything that stands in the streets and parks of the core: trees, lamps, traffic lights, signs, stops,
overhead wire masts, benches and other furniture, statues, parked cars, shop fronts, doors, cafe tables, house numbers,
street name plates and the names for the map.

## Run it

```
cd pipeline
python objects.py          # runs the steps whose result is missing or out of date, then writes BUILD/objects.pkl
python objects.py all      # runs every step again
python objects_check.py    # counts and comparisons
python objects_check.py pictures oktogon var villa      # top views in BUILD/preview/obj_<name>.png
```

A full run needs about @CPU@ minutes of computing time. Steps that do not need each other run side by side, up to three at once.
A further step only starts when 4.5 GB of memory are free. The largest step takes @PEAK@ GB. The results of the steps are kept in
BUILD/objects_cache, and what they print is kept in BUILD/objects_cache/log.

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

### Parked cars

About 400 km of kerb have mapped parking rules: in the lane, half on the kerb or on the pavement; in line, slanted or upright.
Cars follow them. In other small streets the width of the road and of the pavement decides. No cars are set by guess in
streets that are closed to traffic, in the large parks, on Margaret Island or on Heroes' Square.

Where the ground step has painted bays, cars stand exactly in these bays. Elsewhere they are lined up here.

The share of places that are taken is an estimate: 88 % in the inner city, 74 % in housing estates, 36 % in villa districts and 30 % in
streets of family houses. Types and colours are also estimates.

### Shops, doors and tables

Every shop, restaurant, office and public building of the map gets a stretch of wall. It belongs to the house in which it is mapped,
to the wall that looks at the street nearest to it, and to the point of that wall nearest to it. The width follows the kind.
Places on the same wall share it. Places deep inside malls, underground or upstairs are left out.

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
| `shop` | `width`, `importance`, `floor`, `plate` 1 = only a small plate beside a door, `tables`, `name`, `brand`, `building`, `edge`, `along` | out of the wall |
| `door` | `width`, `building`, `edge`, `along` | out of the wall |
| `kiosk`, `table` | `width`, `depth`, `name`; `seats`, `umbrella`, `color`, `place` number of the shop or -1 | the front |
| `address`, `nameplate` | `street`, `number`, `wall`; `name`, `district`, `mount` | out of the wall |
| `street_name` (list) | `name`, `class`, `length`, `importance`, `lines` | none |
| `place_name` | `radius`, `importance`, `height`, `name`, `name_en`, `osm` | none |
| `metro_door` | `station`, `lines`, `exit`, `building` 1 = inside a house | the way down; not a number when unknown |

`building` is the `id` in buildings.pkl. `edge` is the number of the edge in the outer ring of its polygon, `along` the distance in metres from the start of that edge.

@RESULTS@
