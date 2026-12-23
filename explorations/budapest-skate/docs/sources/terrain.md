# Terrain

What this step makes: the height of the bare ground for the whole city, without houses and trees, and the height of open water.

- `BUILD/terrain.npz`: 8 m grid, `h` (ground, and the river bed under water) and `water` (surface of the water, NaN on land).
- `BUILD/terrain_far.npz`: 120 m grid, 60 km x 60 km, for the hills on the horizon.
- `pipeline/terrain.py`: `height(e, n)` and `water_level(e, n)` for arrays of points.
- Extra files that others may use, in `BUILD/terrain_cache`: `roads_z.pkl` (every street, path and track with its own height along the middle
  line and its half width), `edges.pkl` (all walls, quays, cliffs and shores as lines).

Rebuild everything with `python pipeline/terrain_build.py`. A name as argument starts at a later step, for example `terrain_build.py water`.

## Sources

| Source | Address | Licence | Used for |
|---|---|---|---|
| ICESat-2 laser heights, ATL03 (single photons) and ATL08, version 7, passes from 2018 to 2026 | openaltimetry.earthdatacloud.nasa.gov/data/api | NASA open data, free to use, please cite NASA and NSIDC | the true height of the ground, the level of the river and of lakes |
| GEDTM30 v1.2, bare ground, 30 m | s3.opengeohub.org/global/dtm/v1.2 | CC BY 4.0, OpenGeoHub | the shape of the ground between the laser lines, the far hills |
| Copernicus GLO-30, surface with houses and trees, 30 m | copernicus-dem-30m.s3.amazonaws.com | free with credit: (c) DLR e.V. 2010-2014 and (c) Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA, all rights reserved | comparison only |
| EGM2008, height of sea level | cdn.proj.org/us_nga_egm08_25.tif | public domain | turns heights above the ellipsoid into heights above sea level |
| OpenStreetMap | bp.osm.pbf in RAW | ODbL, (c) OpenStreetMap contributors | streets, walls, cliffs, embankments, water, steps, houses, spot heights |
| Decree 74/2014 (XII. 23.) BM, design flood levels of the Danube | njt.jog.gov.hu/jogszabaly/2014-74-20-0A | law, free of copyright | places of the river kilometres |
| Hungarian geoid 2014 (BME) | cdn.proj.org/hu_bme_geoid2014.tif | CC BY-SA 4.0 | comparison only: the Hungarian height system differs from EGM2008 by 2 to 5 cm in the city |
| Newspapers on the gauge at Vigado ter (zero at 94.97 m) | economx.hu, vg.hu | facts only | choice of the normal level |

All were downloaded on 22 and 23 December 2026.

Looked at and not used: the terrarium tiles and Mapterhorn have no better source than GLO-30 for Hungary. The model of Hungary by "Sonny" is made from old
radar data. The national 1 m laser survey (Lechner centre) is sold, not free. The atlas of the river banks on archiv.budapest.hu could not be reached.

## How it works

1. A satellite with a laser crosses the city on parallel lines. One shot every 0.7 m gives a few returning photons. Between the houses the photons from
   the ground form a clear line. `terrain_laser.py` finds this line in 80 passes, which gives about 2 million ground points.
2. `terrain_base.py` bends the satellite model until it runs through these points. Some points are on roofs or trucks, so each point has a probability to
   be ground, which is worked out again in every round. Where more than about one fifth of the ground is built over, the satellite model stands on the
   roofs. There the low end of the laser points replaces it.
3. `terrain_water.py` reads the river level from the laser. The level itself changed by several metres between the passes, but the fall along the
   river was the same. The game uses this fall, set to 96.5 m at Vigado ter. Lakes have their own level.
4. `terrain_roads.py` gives every street a smooth profile. Laser points on the street count most. Steps get the rise that their mapped number of
   treads asks for. Lanes, pavements and tram tracks side by side get one level.
5. The same script makes room under bridges. The satellites blur an embankment and the street beside it into one height. So the ends of the bridge must
   rise or the way below must sink until the clearance is there (4.9 m over a street, 6.2 m over a railway, plus 0.9 m for the bridge itself). The one
   whose height is known less well moves more. The slopes near the bridge stay below 1.5 % for railways, 6 % for main streets and 10 % for others.
6. `terrain_grid.py` makes the final 8 m grid. It adds a correction to the smooth surface. The correction bends like a thin plate which is cut along the
   mapped walls, quays and cliffs. Streets pull on it over their whole width, so they come out level from side to side. Beside a wall the blurred
   satellite model is hardly trusted. The two sides take their height from the ground farther away, from laser points and from streets.

An 8 m grid cannot hold a vertical wall. A wall becomes a steep slope one or two cells wide. The nodes in the water that are within 12 m of a quay wall
keep the height of the quay, so that the quay is level up to its edge. So `h` is not the river bed there. Compare with `water` before you use `h` as a bed.

## Measured quality

@@QUALITY@@

## What is still wrong

@@WRONG@@
