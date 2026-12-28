# Ground

What this step makes: everything that a skater rolls over. The ground of the whole city is cut into polygons that fit together without gaps
and without overlaps. Each polygon has a class (road, pavement, lawn, tram bed and so on), a surface (asphalt, setts and so on) and a height
over the carriageway. On top of that come the lines: kerbs, painted markings, rails, fences, walls, railings, steps, gates and speed humps.
Bridges are kept apart, and the ground below them stays whole.

Rebuild everything with `python pipeline/ground.py`. It runs each step whose result is missing, then all regions, then writes
`BUILD/ground.pkl`. Several processes can share the regions: `python pipeline/ground.py --part 0 4` to `--part 3 4`, then `--join`.
A finished region is used again as long as its sources and lines are the same. If only the lines have changed, its polygons are kept. After a change of the program itself, raise `VERSION` in
`ground.py`.

## Sources

| Source | Address | Licence | Date | Used for |
|---|---|---|---|---|
| OpenStreetMap, extract of BBBike | `RAW/bp.osm.pbf` | ODbL, (c) OpenStreetMap contributors | 19 December 2026 | streets, paths, tracks, land use, surfaces, crossings, barriers, steps, bridges |
| Sentinel-2 satellite pictures, 10 m, collection `sentinel-2-c1-l2a`, tile 34TCT | `earth-search.aws.element84.com/v1` | free with credit: contains modified Copernicus Sentinel data 2025 and 2026 | see below | how green a place is, in summer and in winter |
| `BUILD/buildings.pkl` | see `buildings.md` | see there | | outlines of the houses |
| ESA WorldCover 2021, version 200, tile N45E018 | `esa-worldcover.s3.eu-central-1.amazonaws.com` | CC BY 4.0, (c) ESA WorldCover project 2021, contains modified Copernicus Sentinel data | 2021 | only to check the result |
| Hungarian rules for road signs and markings, 11/2001 (III. 13.) KöViM, annex | `net.jogtar.hu/jogszabaly?docid=a0100011.kov` | law, free | read 22 December 2026 | widths of lanes, cycle lanes, bus lanes and parking strips |
| Hungarian road traffic rules (KRESZ), section 18 | `net.jogtar.hu/kresz` | law, free | read 22 December 2026 | colours of the markings |

Satellite pictures. With leaves: 15 June, 22 June and 2 July 2025, 3 May, 26 May and 29 June 2026. Without leaves: 27 February, 7 March and
14 March 2026. For each season the middle value of the pictures was taken, so that clouds do not matter.

## How it works

1. `ground_osm.py` reads the map file and sorts it into layers: streets and paths, tracks, barriers, houses, areas, other lines, points.
2. `ground_green.py` fetches the satellite pictures and computes the vegetation index: about 0 for asphalt, 0.5 for a lawn.
3. `ground_net.py` cuts the streets at their junctions into blocks. Every 4 metres it looks to both sides for the next house, fence, lawn,
   parking bay and platform, and notes the distance. It also makes a map of how densely the ground is built over.
4. `ground_roads.py` finds the width of the carriageway. The first thing on this list that is known decides:
   the width tag; the tags for lanes together with parking and cycle lanes; the free space between house fronts or fences; the class of the
   street. Mapped lawns, bays and platforms pull the kerb to their edge. Corners get a round kerb. Pavements reach to the house fronts in dense
   streets. Elsewhere they are strips of 1.6 or 2.2 metres.
   `ground_sides.py` looks at every side of a street where the houses stand 4.5 m or more behind the kerb. In the outer districts there is no paved plain, but grass with the trees of the street between the
   kerb and a pavement of 1.5 to 3.5 m. A side becomes green where the vegetation index of March, when the trees are bare, has a median of 0.15 or more. It stays paved inside the great ring, in shopping
   streets (three shops on 100 m), 9 m from junctions and 8 m from stops. Before a closed row the pavement runs along the houses, before single houses the grass lies at the kerb and a drive of 3 m
   leads through it to every house that has no mapped one.
   Checked against the aerial photograph of summer 2016 (docs/sources/aerial.md), sides chosen by lot: of 355 that became green 67 percent are green from above on more than 60 percent of the first 3 m
   behind the kerb, and 6 percent on less than a quarter. Of 424 that stayed paved 31 percent have hardly any green; 35 percent look green, and that counts the crowns of trees over paving.
   A paved footway that climbs more than 35 percent from one junction to the next is a flight of steps that the map does not name; the height comes from `terrain_cache/roads_z.pkl`.
   The map leads 1,060 of 4,161 flights of steps to the middle line of a street. They end at its kerb (`stairs_to_the_kerb()`), because steps have a higher rank than the carriageway: they lay on the
   road as a slab 12 cm high, and stairs into the Danube left a hole in it. Where the room behind the kerb is too short even for steps of 19 by 16 cm, they take what they need of the street. A flight that lies on a
   carriageway for more than 12 m runs along the street and stays whole. Test: `tests/ground_sides_test.py`.
5. `ground_sources.py` turns all of it into polygons with a class, a surface, a height and a rank. The higher rank wins where two overlap. Where two streets with different paving meet, the paving of
   the greater one goes through, and asphalt when they are equal; the paving of the lesser one begins at the edge of the greater one, over the whole width of its mouth. (Before, a corner of setts or slabs
   could lie in the middle of the asphalt: 1,262 junctions have two kinds of paving.)
6. `ground_marks.py` paints the markings in the frame of each street: centre lines, lanes, arrows, stop and give-way lines, zebra crossings,
   cycle lanes, bus lanes, bus stops and parking bays.
7. `ground_lines.py` prepares rails, barriers, steps, gates and humps.
8. `ground_decks.py` makes the bridges. Each is a small partition of its own, with a list of what passes below.
9. `ground_partition.py` puts one region together. All outlines are drawn into one net of lines. Each cell of the net gets the class of the
   polygon with the highest rank. Cells that no source covers get their class from their neighbours, the land use and the satellite pictures.
   Cells narrower than 0.3 m or very small ones join a neighbour. Then cells of the same kind are melted together and the curves are
   simplified, shared edges together. This is why no gaps and no overlaps can appear.
10. `ground.py` runs all this, finds the kerbs on the edges between polygons of different height, and writes the result.

Helpers: `ground_check.py` measures the quality, `ground_preview.py` draws maps, `ground_view.py` draws views from eye level.

## The files

`BUILD/ground.pkl` is a dictionary with two sorts of keys.

- `(rx, rn)`, the number of a region: everything in this region, as below. This is the form for programs that work piece by piece.
- A class name such as `"road"`: a list of `(polygon, {"surface": ..., "lift": ...})` for the whole core. These are the same polygons again.

`BUILD/ground_cache/part/<rx>_<rn>.pkl` holds one region alone. Its first line holds two checksums, one of the sources and one of the
lines. The rest is the pickled region without
`deck` and `under`. Those two are in `BUILD/ground_cache/decks.pkl`.

One region is a dictionary. All positions are metres in the project's plane, east and north. Polygons and lines are cut at the edge of the region.

| Key | Content |
|---|---|
| `poly`, `attr` | inside the core: class -> list of polygons, and class -> list of (surface, lift) in the same order |
| `poly_outside`, `attr_outside` | the same for the part of the square that lies outside the core |
| `kerb` | `line` [k, 2], `h` [k] height of the step at each point, `kind` `kerb` or `edge`. The higher side is on the left |
| `marking` | `poly` ring [k, 2], `kind`, `color` `white` or `yellow`, `width` of the line |
| `rail` | `line`, `kind`, `gauge`, `embedded` (flush with the street), `id`. One entry for each rail, not for each track |
| `fence`, `wall`, `railing` | `line`, `kind`, `h` height, `material`, `id`. The id `guess` marks the ones that are not mapped |
| `steps` | `poly`, `line`, `width`, `up` (1 along the line, -1 against it, 0 not known), `count`, `count_src` `osm` or `guess`, `surface`, `storey`, `under`, `id` |
| `gate`, `hump` | `e`, `n`, `dir` direction of the way, `width`, `kind`; gates also `way`, the kind of way that passes |
| `bay` | array [k, 6]: e, n, direction e, direction n, kind (0 in line, 1 slanted, 2 upright, 3 on a car park), 1 = half on the kerb |
| `deck` | bridges whose middle is in the region: `name`, `layer`, `outline`, `poly`, `attr`, `way`, `marking`, `rail`, `railing`, `kerb` |
| `under` | tunnels, underpasses and passages through houses: `line`, `kind`, `half` width, `passage`, `layer`, `level`, `height`, `id`, `name` |
| `info` | counts for the log |

Lift is the height of a surface over the carriageway beside it: road 0, raised tram bed 0.06, pavement and all other ground 0.12, bus platform
0.18, tram platform 0.30, railway platform 0.55 metres. A kerb stands wherever two neighbours differ in lift. At crossings the kerb is lowered to
2 cm and at driveways to 3 cm, with ramps of 1 m. A program that builds the surface has to let the pavement slope down there. The kind `edge` has no
kerb stones: a road beside soft ground outside the town, with a step of 2 cm.

A bridge does not know its height, because the map does not have it. `way` tells where its ways meet the ground (`on_ground`) and what passes below
(`below`: distance along the way, kind). `decks.py` turns that and the terrain into heights.

## Quality

Fit. `ground_check.py partition` adds up the polygons of every region and compares the sum with the area of the core without its houses.
The state of 23 December 2026, 278 regions:

| What | Value |
|---|---|
| polygons | 124,307 with 4.28 million corners |
| ground | 197,430,039 m2 |
| core without houses | 197,431,167 m2 |
| difference | 1,128 m2, 0.0006 percent. The aim was 0.1 percent |
| largest difference in one region | 241 m2, region (2, 0) in the dense inner city |
| invalid polygons, overlaps | none |
| polygons narrower than 0.3 m everywhere | 274, together 36 m2 |

The difference comes from 1,353 narrow cracks between houses, together 1,150 m2.

Random points. `check_stage1.py ground` throws points on the core: none of 30,365 was without a polygon, none had two. A second test used 304,621
points and the outlines in `buildings.pkl`: 3 points were neither in a house nor on the ground, none lay on two polygons, and 1 lay in a house and on the
ground, 0.2 mm from the wall. None of the 101,726 houses in the core has its middle on a ground polygon.

Comparison with a map that was made in another way. ESA WorldCover 2021 is a land cover map with cells of 10 m, made from satellite pictures. The
centre of every cell in the core was looked up in both maps (2.30 million points).

- Water: 95 % of their water is water here, and 93 % of our water is water there.
- Sealed or green: the two maps agree on 80 % of the points. Much of the rest is probably trees over streets and yards, which the
  satellite sees and we do not: 30 % of our carriageways are tree cover there.
- Forest: 99 % of our forest is tree cover there. Cemeteries: 95 %, under old trees.
- Lawns are the weakest class: 48 % trees, 23 % grass, 26 % built-up there. Many of our lawns are strips between blocks of flats, narrower than a cell.

The first version had a bad mistake: the Danube was missing from a little north of the Lánchíd to the south. A look at the map of Clark Ádám tér found
it. The tests for gaps did not, because there was other ground in its place. The numbers above are from the corrected version.

Widths of the streets are the weakest number here. In the core and 1.5 km around it, only 195 km of about 3400 km have a width tag. 1117 km follow
from the number of lanes, 726 km from measured space between houses, fences or bays, and 1359 km only from the class of the street.

`ground_check.py width` computes the width of 1,955 tagged blocks without looking at their tag. The median error is 0.90 m, and 80 percent are within
1.60 m. One constant width for all streets would have a median error of 1.05 m, so the gain is small. Streets measured between house fronts come out too
wide: by 2.15 m in the median, on 156 blocks. About 300 km of streets get their width in this way.

Pictures. Maps at 0.25 m per pixel or finer were drawn and looked at: Oktogon, Deák tér, the Castle, Széll Kálmán tér, Móricz Zsigmond körtér,
the Rózsadomb, Kelenföld, Flórián tér, Clark Ádám tér, the Margit híd, the Lánchíd and the Erzsébet híd. They are in `BUILD/preview/ground/`.
The streets, squares, tram loops, islands and crossings look plausible to somebody who knows these places from maps and descriptions. This is a weak test:
nothing was laid over an aerial picture, and nobody measured on the spot.

## What is assumed and not measured

- The rules give widths of lanes but not the size of the paint. These are our choice: lines 12 cm wide, dashes of 3 m with gaps of 6 m in town and twice that on
  fast roads, zebra stripes and stop lines of 50 cm.
- Lanes are painted on main streets, on streets that the map calls painted, and on some smaller ones with more than two lanes, but only on asphalt or
  concrete. Lane arrows come from the turn tags, which cover 212 km.
- Zebra crossings come from the map. Of 7223 mapped crossings 3112 are marked as zebras.
- Parking bays along streets come from the parking tags. In car parks they are laid along the mapped driving lanes, 2.5 by 5 m. 2,017 bays are mapped
  one by one.
- Fences with the id `guess`, 48,250 of 88,799 pieces, stand where private plots meet the street and nothing is mapped. The fences between plots are missing.
- The number of steps is mapped for 1,993 of 3,745 flights. For the others it follows from a tread of 33 cm.
- Ground that nobody mapped gets its class from the land use, the houses beside it and the satellite pictures. A cell of the pictures is 10 m wide, so
  small patches can be wrong. Such ground has the surface `unknown`.
- Bare unmapped strips within 25 m of the Danube are taken to be stone quays.
- Surfaces are asphalt where the map says nothing. Streets with setts that are not mapped as such are therefore asphalt.
- Houses in `buildings.pkl` that begin more than 0.5 m above the ground leave the ground below them free.

## Known faults

- Narrow cracks between houses that touch nothing else belong to no polygon. A skater cannot reach them. They are counted above.
- Streets between house fronts are often too wide, see above.
- A computed car park can still have two cars that touch: 190 pairs in the last count.
- A few small pieces of carriageway lie inside tram beds at large junctions, for example at Oktogon.
- Kerbs wave a little at some corners where a mapped lawn or island and the computed kerb do not agree.
- 98 of the 99,640 parking bays have their middle on or next to a painted bus stop.
- The ground knows nothing of heights inside a region: slopes, quay walls and ramps come from the terrain and from `pack_ground.py`.
- The program has not been run in one go from an empty cache since its last corrections. The results of `ground_net.py` and `ground_roads.py` are older than
  the last correction of `ground_osm.py`. The one thing in them that mattered, 59 gangways to boats, was corrected with the same rule. A run from nothing would
  also see the edge of one more forest in the Buda hills, and could move some edges of streets there a little.
