# Contract between the parts

Everyone who writes data or code for this project relies on this file. Change it only together with whoever
reads or writes the format.

## Places on disk

| Name | Path | In git |
|---|---|---|
| REPO | `/home/user/claude-sandbox/explorations/budapest-skate` | yes |
| RAW | `/home/user/budapest-raw` (downloads, Python venv in `venv/`) | no |
| BUILD | `/home/user/budapest-build` (intermediate results) | no |
| DATA | `REPO/web/data` (what the game loads) | only at release |

Python: `/home/user/budapest-raw/venv/bin/python`. New packages go into `REPO/pipeline/requirements.txt`.

## Coordinates

- Projection: `+proj=tmerc +lat_0=47.4979 +lon_0=19.0402 +k=1 +x_0=0 +y_0=0 +ellps=WGS84`, metres.
- In Python and in all intermediate files: `(e, n)` = metres east and north of that point (which lies between the
  Chain Bridge and Clark Adam ter). Heights are metres above sea level (the Danube is near 96-97).
- In the game: `x = e`, `y = height above sea level`, `z = -n`. Right-handed, Y up, north is -z.

## Area

- **core**: union of today's districts I, II, III, V, VI, VII, VIII, IX, X, XI, XII, XIII, XIV.
  Margaret Island belongs to no district and is added (`common.core()` fills the hole).
  Bounds e -8664..13673, n -7797..12475. Full detail, playable.
- **outer**: everything else within 3 km of the core. Backdrop only.
- `RAW/districts.pkl`: list of (name, WKB in lon/lat). Core names start with "I.", "II.", "III.", "V." ... "XIV.".
- **Region**: 1024 m square, index `(rx, rn) = (floor(e/1024), floor(n/1024))`. 278 regions touch the core.
- **Tile**: 256 m square, 4 x 4 per region.

## Raw data

- `RAW/bp.osm.pbf`: OpenStreetMap, 19 December 2026, lon 18.86..19.28, lat 47.385..47.655 (cut from BBBike's Budapest
  extract with complete ways and multipolygons).
- `RAW/budapest_bbbike.osm.pbf`: the uncut extract (lon 18.02..21.68, lat 46.82..48.39).
- `RAW/bkk_gtfs.zip`: timetable of BKK (trams, buses, metro, HEV).

## Intermediate files (BUILD), stage 1

All pickles hold plain Python objects, numpy arrays and shapely geometries in `(e, n)`.

### terrain.npz (owner: terrain)
- `h`: float32 `[ny, nx]`, bare-earth height on an 8 m grid. `h[j, i]` is at `e = e0 + 8*i`, `n = n0 + 8*j`,
  `e0 = -11264`, `n0 = -10240`, `nx = 3329`, `ny = 3073`.
- Under the Danube `h` is the river bed (3-5 m under the water). `water`: float32 height of the river surface, same grid,
  NaN away from open water.
- `terrain_far.npz`: `h` float32 on a 120 m grid, 60 km x 60 km around the origin, for the hills on the horizon.
- `REPO/pipeline/terrain.py` has `height(e, n)` (vectorised, bilinear).
- `terrain_strips.pkl`: exact height profiles along all ways where the 8 m grid is too coarse, at bridges and elsewhere (docs/sources/terrain.md, step 8); key "fade", optional: metres over which a strip fades out. `packlib.Terrain.height` blends them in; the packers ask only that function.
- `terrain_level.npz`: `cell` int16 [n, 2] column and row in the 8 m grid, `add` float32 [n, 5, 5] metres (rows to the north, every 2 m): what `terrain_level.py` adds to take pits and humps out of the streets; `packlib.Terrain.height` adds it.
- `terrain_paved.npz`: `cell` as above, `z` float32 [n, 5, 5] metres above the sea, `on` bool [n, 5, 5]: where it is true `packlib.Terrain.height` takes `z` instead of the height from all files above. Made by `terrain_paved.py`: even pavements, quays and squares.

### buildings.pkl (owner: buildings)
List of dicts, one for each building or building part that is drawn:

| Key | Meaning |
|---|---|
| `id` | `w123`, `r456` (OSM way or relation), with `/part` ids for parts |
| `poly` | shapely Polygon, valid, outer ring counter-clockwise, holes clockwise, no point closer than 5 cm to the line of its neighbours |
| `zone` | `core`: in a region of the game (`common.packed()`), with walls and roofs; `outer`: only seen from afar |
| `eave` | metres from the ground to the eave (top of the wall) |
| `min_h` | metres from the ground to the bottom (parts that hover), else 0 |
| `h_src` | where the height is from: `osm_height`, `osm_levels`, a dataset name, or `model` |
| `levels` | storeys, integer, at least 1 |
| `roof` | `flat gabled hipped half-hipped mansard pyramidal skillion dome onion saw round` |
| `roof_h` | metres from eave to ridge |
| `roof_mat` | `tile_red tile_brown tile_grey slate metal_green metal_grey metal_red bitumen gravel concrete glass grass` |
| `style` | code below |
| `year` | year of construction or None |
| `color` | `#rrggbb` when the source gives one, else None |
| `roof_color` | `#rrggbb` of the clean covering; the shader lays dust and lichen on it. From a tag, else from the aerial photograph. None only where the photograph was not asked (`buildings.py first`, houses drawn in the map after it was read) |
| `use` | `apartments house office retail public church industrial garage hotel transport sport other` |
| `name`, `street`, `number` | strings or None |
| `landmark` | key of the landmark this building belongs to, else None. Only information: the packer drops what a finished model lists in `replaces` (docs/LANDMARK_KIT.md) |

Style codes: `eclectic` (apartment house 1860-1914), `secession` (Art Nouveau), `baroque` (18th and early 19th century,
low: Castle, Vizivaros, old Obuda), `modern30` (1920-1945), `socreal` (1945-1960), `slab60` (1960-1990, not panel),
`panel` (prefabricated housing estate), `new_res` (after 1990, flats), `new_office` (after 1990, glass), `villa` (old detached
villa), `house` (detached family house), `industrial_brick`, `industrial_shed`, `shed` (garage, hut), `church`,
`palace` (historic public building), `box` (supermarket, mall, hall), `glasshouse`.

### roofs_seen.npz (owner: roofs)
What the aerial photographs show of each roof, made by `roofs_seen.py` and read by `buildings.py` through `roofs_table.py` ([aerial.md](sources/aerial.md)). `buildings.py` stops without it. The arrays are described at the head of `roofs_seen.py`.
`roofs_overruled.tsv` is written by `buildings.py`: tags of the map that the photograph plainly contradicts.

### roofs.pkl (owner: roofs)
Dict `id -> {"v": float32 [k,3], "f": uint16 [m,3], "kind": uint8 [m]}`: roof surface, `v` = (e, n, metres above the building's
ground). `kind`: 0 roof slope, 1 gable wall, 2 flat roof, 3 parapet or upstand.
`walls.pkl`: dict `id -> list of (e0, n0, e1, n1, z0, z1, kind)`: outer walls, walked counter-clockwise so that the outside is on the
right-hand side of p0->p1 when seen from above, `z` in metres above the building's ground, `kind`: 0 street side,
1 courtyard, 2 exposed party wall (fire wall, no windows), 3 other open side. Wall parts hidden by a neighbour are left out.
A paved square counts as a street, and so does a park for the houses that bear its name (until 2 January 2027 only roads counted: 304 houses, among them most of Liszt Ferenc tér, had a blank brick wall or the galleries of a yard as their front).

### ground.pkl (owner: ground)
Planar partition of the ground, without gaps or overlaps, once by class name (`"road"` -> list of polygons with surface and lift) and once by region (`(rx, rn)` -> everything in that region). Classes:
`yard grass forest scrub water road sidewalk plaza setts path ballast tram_paved tram_grass dirt sand pitch parking
concrete court playground rock garden cemetery bridge_deck stairs`.
Building footprints are left out of the partition (their floor is never seen).
A region has the keys `poly`, `attr`, `poly_outside`, `attr_outside`, `kerb`, `marking`, `rail`, `fence`, `wall`, `railing`, `steps`, `gate`, `hump`, `bay`, `deck`, `under`, `info`; docs/sources/ground.md describes each.
The packers read the regions one by one from `BUILD/ground_cache/part/<rx>_<rn>.pkl` and the bridges from `BUILD/ground_cache/decks.pkl`.

### objects.pkl (owner: objects)
Dict of numpy record arrays: `tree` (e, n, height, crown radius, species code), `lamp`, `bench`, `bin`, `signal`, `sign`, `stop`,
`column`, `bollard`, `mast`, `statue`, `parked_car`... each with e, n, direction and kind.

### transit.pkl and rails.pkl (owner: transit)

`transit.pkl` is a dict. `header` (becomes JSON) and `body` (bytes) go to the browser: every vehicle of a normal weekday; the decoder stands in docs/sources/transit.md. The same data in readable form: `paths` [dict(kind, xy (n,2) m, s, levels)],
`patterns` [dict(line, mode, dir, head, path, points, stops, side, with_passengers)], `stops` {id: dict(name, e, n)}, `types`, `line_types`, `taxi`, `metro`, `standing_trains`, `feed`. Distances are those of the front of the vehicle. No heights: take the ground,
or the deck where `levels` says bridge. `side` of a stop: -1 platform on the right, 1 left, 0 unknown. Look up a clock time at both `t` and `t + 86400`, because night trips run past midnight.

`rails.pkl` is a dict. `tracks`: list of dict(kind, state, gauge mm, service, bridge, tunnel, covered, layer, electrified, voltage, embedded, id, edge, xy (n,2) m, length, ways, zone). `overhead`: `masts`, `cross` (record arrays), `wires` [dict(kind, what, xyz)], `kinds`;
heights in metres above the rail. Metro tracks in tunnels are included with `tunnel` True: leave them out when drawing. Masts and wires come from here, not from `mast` and `span` of objects.pkl.

## Stage 2 (game files)

Described in docs/ENGINE.md ("City data on the wire") and docs/STREET.md. The order of the scripts stands in README.md.

## Rules for shared work

- The machine has 4 cores and 15 GB of memory for everyone together. Keep a process under 2.5 GB, use at most 2 threads,
  and split long jobs.
- Write only the files you own. The lead commits.
- Downloads must not carry personal data. Use the User-Agent `data-fetch/1.0`.
- Every outside source goes into `docs/sources/<topic>.md`: address, licence, date, what was used.
- Errors must be loud. No silent fallbacks.
- Check numbers against something independent, and look at pictures of the result.
