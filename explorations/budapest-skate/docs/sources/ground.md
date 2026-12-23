# Ground

What this step makes: everything that a skater rolls over. The ground of the whole city is cut into polygons that fit together without gaps
and without overlaps. Each polygon has a class (road, pavement, lawn, tram bed and so on), a surface (asphalt, setts and so on) and a height
over the carriageway. On top of that come the lines: kerbs, painted markings, rails, fences, walls, railings, steps, gates and speed humps.
Bridges are kept apart, and the ground below them stays whole.

Rebuild everything with `python pipeline/ground.py`. It runs each step whose result is missing, then all regions, then writes
`BUILD/ground.pkl`. Several processes can share the regions: `python pipeline/ground.py --part 0 4` to `--part 3 4`, then `--join`.
A finished region is used again as long as its sources and lines are the same. After a change of the program itself, raise `VERSION` in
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
5. `ground_sources.py` turns all of it into polygons with a class, a surface, a height and a rank. The higher rank wins where two overlap.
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

`BUILD/ground_cache/part/<rx>_<rn>.pkl` holds one region alone. Its first line is a checksum, the rest is the pickled region without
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
