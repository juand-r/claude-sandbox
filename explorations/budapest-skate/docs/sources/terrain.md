# Terrain

What this step makes: the height of the bare ground for the whole city, without houses and trees, and the height of open water.

- `BUILD/terrain.npz`: 8 m grid, `h` (ground, and the river bed under water) and `water` (surface of the water, NaN on land).
- `BUILD/terrain_far.npz`: 120 m grid, 60 km x 60 km, for the hills on the horizon.
- `BUILD/terrain_strips.pkl`: 42,536 exact height profiles (1,768 km) of the ways wherever the 8 m grid cannot show them. `pipeline/strips.py` blends them into the grid.
- `pipeline/terrain.py`: `height(e, n)` of the grid alone and `water_level(e, n)` for arrays of points. The final height, with strips and with the levelled places of
  the landmarks, is `packlib.Terrain().height(e, n)`.
- Extra files that others may use, in `BUILD/terrain_cache`: `roads_z.pkl` (every street, path and track with its own height along the middle
  line and its half width), `edges.pkl` (all walls, quays, cliffs and shores as lines).

Rebuild everything with `python pipeline/terrain_build.py`. A name as argument starts at a later step, for example `terrain_build.py water`.
The step for the streets needs the list of bridges `BUILD/ground_cache/decks.pkl`, which `ground_decks.py` makes without the terrain.
Heights that were set by hand are in `pipeline/terrain_extra.json`, each with its reason, and with a word that says whether it was measured, published or inferred.

To try a change without touching the files that others use, name another folder: `TERRAIN_STAGE=<folder> python terrain_build.py known` writes everything from the step
"known" on into it. `BUDAPEST_BUILD=<folder> python terrain_waves.py` counts the waves in the streets of that terrain.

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
| Tunnel under the Castle hill: falls 1.8 percent, 6.1 m, towards the Danube | hu.wikipedia.org/wiki/Budai_Váralagút | facts only | height of its two gates |
| Funicular: track of 95 m, 50 m between its stations | hu.wikipedia.org/wiki/Budavári_Sikló | facts only | height of Clark Ádám tér |
| Newspapers on the gauge at Vigado ter (zero at 94.97 m) | economx.hu, vg.hu | facts only | choice of the normal level |

All were downloaded on 22 and 23 December 2026.

Looked at and not used: the terrarium tiles and Mapterhorn have no better source than GLO-30 for Hungary. The model of Hungary by "Sonny" is made from old
radar data. The national 1 m laser survey (Lechner centre) is sold, not free. The atlas of the river banks on archiv.budapest.hu could not be reached.

## How it works

1. A satellite with a laser crosses the city on parallel lines. One shot every 0.7 m gives a few returning photons. Between the houses the photons from
   the ground form a clear line. `terrain_laser.py` finds this line in 80 passes, which gives about 2 million ground points.
2. `terrain_base.py` bends the satellite model until it runs through these points. Some points are on roofs or trucks, so each point has a probability to
   be ground, which is worked out again in every round. Where more than about one fifth of the ground is built over, the satellite model stands on the
   roofs. There the low end of the laser points replaces it. The banks of the Danube between n = -800 and n = 2000 have hardly any laser
   points: none north of n = 200, and 62 points of 3 passes south of it. There the model rose to 110 to 115 m at the water, which is wrong. So the
   script limits the ground there to 102 m on the lower quay and 105.5 m on the upper quay. These
   limits come from the quays that the laser did see farther up and down the river: 101.4 to 102.3 m and 103.4 to 105.7 m.
3. `terrain_water.py` reads the river level from the laser. The level itself changed by several metres between the passes, but the fall along the
   river was the same. The game uses this fall, set to 96.5 m at Vigado ter. Lakes have their own level.
4. `terrain_known.py` bends the smooth surface to heights that are known from elsewhere: streets and squares at the foot of the Castle hill, on its plateau and in the Tabán, and
   the summits in OpenStreetMap. The bend fades out within 15 to 100 m and leaves good laser points alone. A summit is taken from the map only if no laser point is within 25 m
   and if the satellites do not see the top lower. The script also takes off three mounds that rest on laser points on roofs.
5. `terrain_roads.py` gives every street a smooth profile. Laser points on the street count most. Steps get the rise that their mapped number of
   treads asks for. Lanes, pavements and tram tracks side by side get one level. Seven quay streets have a height set by hand. Two of them rest on laser
   points nearby. Four lower quays near the Chain Bridge were set to 101.9 m like the measured ones, and a part of Bem rakpart to 105.0 m by estimate. The lines of step 4 hold the streets on them as well.
   Near quay walls only ways with the same name are tied, because two ways may lie on two levels there; but a path within 7 m of a tram track is lifted to the track if it would lie
   up to 3 m lower and the map has no wall between them (`tram_wish()`; the track stays where it is). Ramps that reach a passage under the track within 100 m stay down (Eötvös tér). Without that the promenades on both quays ran in false trenches up to 2.6 m deep between the track and the road.
   A side street begins at the edge of the main street, not at its middle line. So the first metres of a way, up to the edge of a wider street or of one that goes
   straight on, are level with that street.
6. The same script makes room under bridges. The satellites blur an embankment and the street beside it into one height. So the ends of the bridge must
   rise or the way below must sink until the clearance is there (4.9 m over a street, 6.2 m over a railway, plus 0.9 m for the bridge itself). The one
   whose height is known less well moves more. The slopes near the bridge should stay below 1.5 % for railways, 6 % for main streets and 10 % for others.
   The two ends of a bridge may not differ much in height either. This rule also holds for bridges over streams.
   A way that leaves the grid is cut at its edge. (Until 28 December 2026 such ways were left out. The main line below Ráday Gedeon utca in the far east was among them,
   so no room was made below that bridge, and its street rose by 35 to 58 percent.)
7. `terrain_grid.py` makes the final 8 m grid. It adds a correction to the smooth surface. The correction bends like a thin plate which is cut along the
   mapped walls, quays and cliffs. Streets pull on it over their whole width, so they come out level from side to side. Beside a wall the blurred
   satellite model is hardly trusted. The two sides take their height from the ground farther away, from laser points and from streets.
8. `terrain_strips.py` writes exact height profiles. "approach" is the last 16 m or more of a way before a place where a bridge meets the
   ground. "under" is a way that passes under a bridge, from 12 m before to 12 m after the crossing. "street" is any other stretch of a way where the grid lies more than 10 cm
   above or below the way, or makes waves in it, or is tilted sideways by more than 25 cm. The script looks at a place every 2 m of all ways, with the strips already in place,
   and goes on for four rounds, because a strip also moves the ways beside it.
   A pavement is level with its street too (`terrain_beside.py`). The surfaces of `ground.py` (`ground_cache/part`, so that step must have run once) say how far the pavement
   reaches on each side of a street. Where the ground beside the carriageway is off by more than 20 cm, the strip becomes as much wider, up to 6 m, and the slope begins
   behind the pavement. It stays narrow at the mouths of side streets and where a path on another level lies within the pavement. Pavements that are ways
   of their own on the map take the height of their street, if all is paved between them and they are less than 3 m off.
   Where a mapped wall that holds ground ends the pavement, the strip ends 0.3 m before the middle line of that wall and says nothing behind it (since 28 December 2026; before, such pavements
   were left out and climbed with the hill by up to 3 m). So the ground jumps there, and `pack_ground.py` lays two lines of its mesh along the wall, one at each side.
   A wider strip can bend another way. So the script first makes all strips without pavements, then with them, and where a way has a new wave of 0.25 m or a pavement one of 0.4 m
   the pavements within 12 m stay as they were, in four tries; `terrain_paved.py` evens out the lower ones. Where the grid lies more than 0.6 m off the street on the pavement (`GROSS`) the
   level piece stays in any case: the wave at its end is the smaller fault. (Until 28 December 2026 the limits were 0.12 and 0.3 m, and a wave of 0.14 m on a footpath was reason enough to let
   the pavement beside it climb by 2.4 m; on Palota út nearly all level pavements were given up that way.) The whole step takes about 10 minutes.
   Effect (26 December 2026, eight hilly regions, 2 m grid): paving within 4.5 m of a carriageway that lies more than 0.4 m off it 18,664 -> 13,904 m2; waves of ways over
   0.3 m 1,139 -> 1,151 of 570,679 places, over 1 m 216 -> 217; waves of pavements over 0.3 m 1,945 -> 1,952. In 40 regions drawn by lot: 2,636 -> 2,584 m2, 811 -> 814, 1,363 -> 1,372.
   Whole city with `terrain_waves.py` (12,214,165 places on ways): over 0.15 m 19,071 -> 18,982, over 0.3 m 3,626 -> 3,632, over 1 m 456 -> 458.
   What is left lies beside walls, on stairs, and on terraces above or below the street, where the map does not say where the edge is.
9. `strips.py` blends the strips into the grid. A strip counts fully inside its half width (and over the pavement, where it has one) and fades out over the next 3 m. Where strips overlap, the height is a mean in which
   the strip whose middle line is near counts most. So the ground has no steps. Before, only the strongest strip counted, which made steps where another one took over.
   Ways shorter than 8 m that would be steeper than 30 % get no strip (`stub()`; it was 556 of 37 847): one of their ends has a wrong height, and they dug holes into the pavement.
10. `terrain_level.py` levels closed pits and humps in paved ground (more than 45 cm; at most 2500 and 1200 m2): it joins the ground around each one by a smooth surface. What walls, stairs, water,
   landmarks or bridges explain stays. The step reads the finished terrain and writes `terrain_level.npz`. Test: `tests/ground_level_test.py`.
   A way under a bridge counts more than the ways beside it. The road that leaves a bridge counts still more over its first metres, near its middle line.
11. `terrain_paved.py` makes pavements, quays and squares even. Point 8 gives exact heights to the ways and, where the houses leave room, to a strip of pavement; the rest of the paved ground still
   followed the 8 m grid. Now all paved ground of a street space is one thin elastic plate on a grid of 2 m. It is cut at its outer edge, at houses and at walls that hold ground, so the slope beside it
   does not bend it. It is held in the middle of all streets, tracks and paths. Near a carriageway it wants the height of the carriageway, further away the height that the ground has now; where that
   ground climbs faster than a street can, its height counts for nothing. Paved ground between a street and the Danube takes the height of the street up to its edge, and the paths on it too: the heights
   measured there mix the quay with the water. Two ways on two levels (0.6 m and 30 percent apart) keep the bank between them. Beside the plate the old ground takes over within a few metres, and before the next way.
   Flights of stairs are cut out of the plate and keep their slope; each end goes with the pavement that it meets, as long as that moves by less than 1.8 m. The ends of bridges stay where they are if the
   ground around them would move them by more than 0.5 m. (Without this the pavements at the foot and at the top of stairs met in the middle of the flight, in a step of up to 8 m.)
   Earlier cures moved the waves to other places. So all ways and pavements are measured after the solution, and around each place that has become worse by more than 5 cm the ground stays as it was;
   this is tried four times. The step writes `terrain_paved.npz` (heights at 5 x 5 points for some cells of the grid) and needs `ground_cache/part`. Test: `tests/ground_paved_test.py`.

An 8 m grid cannot hold a vertical wall. A wall becomes a steep slope one or two cells wide. The nodes in the water that are within 12 m of a quay wall
have the height of the nearest land, so that the quay is level up to its edge. So `h` is not the river bed there. Compare with `water` before you use `h` as a bed.

## Measured quality

The numbers under "Laser passes" and "Bridges" are for the files of 23 December 2026, 03:22 UTC. All others are for the repair, files of
26 December 2026, 05:09 UTC. The files before the repair are in `BUILD/old_terrain2`.

### The repair of 23 to 26 December

Three faults were repaired: wrong heights at the foot of the Castle hill and on its plateau, waves in the streets, and low hilltops.

**Heights.** No laser pass saw the ground between the Castle hill and the Danube. There the satellite model is a blur of the hill and the river, 5 to 15 m too high on the streets
behind the quay. "Basis" says what the new height rests on. All lines, with their reasons, are in `terrain_extra.json`.

| Place | Before (m) | Now (m) | Basis |
|---|---|---|---|
| Clark Ádám tér | 112.3 to 114.5 | 106.8 to 107.5 | published: funicular, tunnel, bridge. 107.7 m is the road at the end of the Chain Bridge |
| Fő utca, from the square to Batthyány tér | 113.0, 114.3, 111.6, 107.4, 103.4 | 107.0, 106.2, 105.0, 104.7, 103.5 | inferred: even fall between the square and laser points |
| Bem rakpart beside the bridge | up to 109.8 | 105.0 to 106.4 | inferred: quay road |
| Lánchíd utca, Ybl Miklós tér, Döbrentei utca | 111.3 to 105.3 | 106.3 to 104.7 | inferred: quay road, seen by the laser at 104.2 m farther south |
| Hunyadi János út | 114.1 to 137.8, steep at first | the same ends less 7 m at the foot, even climb of 6.4 % | inferred, laser at the upper end |
| Alagút utca at the west gate of the tunnel | 119.2 | 113.8 | published: 6.1 m above the east gate, laser farther west |
| Attila út and Krisztina körút in the Tabán | hump of 117.5 | even fall from 113.0 to 105.1 | inferred: valley of a covered stream, laser at both ends |
| Hess András tér, Fortuna utca | 168.9 to 171.4 | 166.3 to 167.5 | inferred: laser beside it, photographs show a level street. The old hump rested on two points on a roof |
| Szentháromság tér, east side of the Matthias Church | 162.7 to 166.5 | 166.8 to 167.3 | measured: paving surveyed with a satellite receiver, less the usual offset of 4.24 m |
| Széll Kálmán tér | 122.7 | 124.5 | measured, in the same way |
| Jászai Mari tér | 106.2 | 107.0 | measured, in the same way |
| Pavement of Szent Gellért rakpart at the hill | up to 114.2 | 104.4 to 107 | inferred: level with the lane 3 to 7 m beside it |
| Mounds at (3824, 40), (4880, 2952), (-1144, -3016) | 122.2, 116.3, 116.8 | 111.5, 110.4, 112.7 | the laser points were on roofs of a shopping centre, a factory and a tram depot |
| Summits of 62 hills | 1 to 17 m too low | height in OpenStreetMap | published: for example János-hegy 527 m, Hármashatár-hegy 495 m |

**Waves.** A wave is a place in a street that lies above or below the mean of the places 3 m before and behind it. `terrain_waves.py` looks at every metre of all streets, pavements,
paths and cycle ways in the core, in the middle and at both sides: 12.2 million places. The table counts those with a wave of more than the given height.

| Wave of more than | Ground before | Ground now | With the levelled places of the landmarks: before | now |
|---|---|---|---|---|
| 0.15 m | 24,904 | 17,193 | 26,257 | 20,097 |
| 0.3 m | 5,656 | 2,703 | 6,711 | 4,583 |
| 0.5 m | 1,654 | 729 | 2,393 | 2,000 |
| 1.0 m | 298 | 188 | 597 | 797 |

With landmarks the waves of more than 1 m have become more, because the levelled places of 26 models were fitted to the old ground. This ends when these models are fitted again.
In the eight regions of the inner city (x -1 and 0, n -2 to 1) the ground alone has 2,024 waves of more than 0.15 m, before 9,120.

12.2 percent of the land in the core changed by more than 5 cm, 6.9 percent by more than 15 cm and 1.1 percent by more than 1 m.

The waves had four causes. The 8 m grid cannot follow a street beside a wall, a quay or a steep slope. The grid nodes in the river pulled the edge of the quays down at every second
node. The exact profiles were used only at bridges, and only the strongest one counted, which left steps where two of them met. A side street climbed from the middle line of the main
street on, so it cut into its surface. The remaining waves are mostly places where two ways at different heights lie closer together than their widths: stairs and paths beside
walls, footbridges and platforms that the map does not mark as such, and levelled places of landmarks that were fitted to the old ground.

### Laser passes that were left out

This is the most independent test that we have. We left out 13 of 77 passes, made the smooth surface again without them, and compared it with their points on open
ground (30,721 points). The test measures the smooth surface of step 2 on a 16 m grid. It does not measure the streets, the walls, or the limit at the banks.
"Usual error" is half of the range that holds the middle 68 percent. Positive middle values mean that the laser is higher than the surface.

| Where | This surface: middle, usual error (m) | GEDTM30 | GLO-30 |
|---|---|---|---|
| all open ground | -0.04, 0.80 | 0.40, 1.29 | -0.61, 2.07 |
| plain, few houses (under 6 %) | -0.06, 0.56 | 0.64, 0.95 | -0.06, 1.86 |
| plain, dense houses (over 25 %) | 0.07, 1.27 | -1.25, 2.47 | -2.14, 2.80 |
| hills, few houses | 0.00, 1.48 | 0.43, 1.86 | -0.89, 4.24 |
| next used laser point 0 to 30 m away | -0.07, 0.26 | 0.51, 1.15 | -0.48, 2.04 |
| 30 to 80 m away | -0.11, 0.78 | 0.37, 1.34 | -0.88, 1.92 |
| 80 to 150 m away | 0.03, 1.07 | 0.41, 1.19 | -0.66, 1.89 |
| 150 to 300 m away | 0.12, 1.41 | 0.31, 1.31 | -0.66, 2.13 |

The gain comes from the laser. Farther than 150 m from a laser point our surface is no better than GEDTM30.

### Heights from maps and books

| Place | Known (m) | Terrain (m) | Remark |
|---|---|---|---|
| Janos-hegy | 527 | 525.8 | highest node, 1.2 m too low. The height itself was taken from the map |
| Harmashatar-hegy | 495 | 493.8 | the same |
| Gellert Hill | 235 | 229.8 at its highest node | At the mark in the map the grid has 221.1. The laser gives 230.0 near the statue |
| Castle plateau, Trinity Square | 150 to 170 | 167.2 | |
| Streets of inner Pest | 100 to 110 | 103.4 to 106.5 | the middle 90 percent of the street points |
| Danube, usual level | 96 to 97 | 96.53 at the Chain Bridge | set by us to 96.5 at Vigado ter, so this is a choice and not a test |

We also compared with all heights in OpenStreetMap. The numbers are terrain minus the height in the map: the middle, and the middle size of the difference.

| Kind | Places | Terrain | GEDTM30 | GLO-30 |
|---|---|---|---|---|
| peaks, highest node within 24 m | 85 | -0.95, 1.87 (before the repair -3.55, 4.82) | -4.23, 5.10 | 3.01, 4.11 |
| survey points | 18 | -1.85, 3.67 | -3.41, 4.26 | 3.75, 5.55 |
| saddles | 13 | 8.73, 8.73 | -1.04, 3.89 | 8.06, 8.06 |
| cave entrances | 24 | 0.97, 7.03 | 1.56, 5.39 | 3.62, 5.73 |

The peaks are no longer a test, because the heights of most of them were used. The others were left as they are: a laser point lies near, or the satellites, which see the tree tops, see less
than the map says plus 4 m. The largest difference is -19 m, at Les-hegy, where the map is doubtful. At the saddles our terrain is worse than GEDTM30. Some of the heights in the map are doubtful: at one saddle tagged 438 m the laser
gives 450.4 m at a distance of 16 m. We checked only this one.

80 points in the map were measured with satellite receivers. They all lie about 4.5 m above our terrain, and also 3.4 m above GEDTM30. We think that these points use another
zero or include the height of the antenna. The reason: in the middle of 22 passes the laser sees the river at 96.7 m at Vigado ter, and its usual level is 96 to 97 m.
A shift of 4.6 m would show there. But we did not compare single days with the gauge, so this is not proved. Without this common offset the usual error is
0.86 m (GEDTM30 3.89, GLO-30 4.11) and the largest 4.4 m. Beside laser points the offset is 4.24 m.

### Streets

Slopes of the 8 m grid along the middle line, in percent, sampled every 4 m, and the tilt from side to side.

| Class | km | Along: middle | 90 % | 99 % | 99.9 % | largest | Across: middle | 90 % | 99 % |
|---|---|---|---|---|---|---|---|---|---|
| primary | 140 | 0.4 | 2.4 | 6.9 | 12.4 | 43 | 0.2 | 2.0 | 8.5 |
| secondary | 167 | 0.4 | 2.4 | 7.3 | 11.0 | 31 | 0.1 | 1.6 | 8.2 |
| tertiary | 284 | 0.7 | 5.6 | 11.2 | 15.3 | 29 | 0.2 | 1.9 | 7.1 |
| residential | 1177 | 0.8 | 8.0 | 17.2 | 24.0 | 58 | 0.2 | 2.9 | 9.4 |
| living street | 212 | 1.3 | 8.1 | 18.0 | 27.3 | 33 | 0.6 | 4.8 | 16.4 |
| pedestrian | 82 | 0.3 | 1.6 | 7.5 | 16.8 | 36 | 0.2 | 2.0 | 14.3 |
| service | 1073 | 0.6 | 5.1 | 18.7 | 28.5 | 57 | 0.6 | 4.4 | 16.4 |
| footway | 1244 | 0.6 | 3.9 | 13.9 | 27.6 | 100 | 0.5 | 4.4 | 32.0 |
| cycleway | 117 | 0.5 | 2.5 | 7.3 | 16.4 | 33 | 0.5 | 7.4 | 46.1 |
| tram | 251 | 0.5 | 2.1 | 5.3 | 8.7 | 32 | 0.1 | 1.5 | 14.0 |
| railway | 526 | 0.2 | 0.8 | 2.9 | 17.6 | 70 | 0.2 | 2.8 | 14.6 |

6.5 km of ways are steeper than is usual for their class. The worst of them lie at the ends of bridges, where the grid cannot hold an embankment beside a street. There the
strips replace the grid.

The grid follows the street profiles closely: 96 percent of the street points in the core differ by less than 0.25 m, and 99 percent by less than 1 m.

### Bridges

Before the rule for bridges, 1,356 of 1,816 crossings had too little room, by 3.5 m in the middle case. After it, 2 lack more than 0.3 m, the worst 0.4 m
(6 after the repair of 26 December, the worst also 0.4 m). These numbers come from
our own rule, so they show that the rule was met, not that the real bridges have this height.

The slope along the finished bridge decks, made by `decks.py` with these files. A value of 9 at 90 % means that 90 percent of the ways are less steep than 9 percent.

| Ways on bridges | Number | 50 % | 80 % | 90 % | 95 % | 99 % |
|---|---|---|---|---|---|---|
| railways and trams, core | 177 | 1.9 | 2.9 | 4.1 | 5.7 | 7.1 |
| streets, core | 329 | 3.0 | 6.5 | 8.9 | 10.9 | 23.1 |
| foot and cycle, core | 388 | 1.6 | 7.0 | 11.2 | 19.7 | 34.0 |
| railways and trams, outside | 24 | 1.9 | 3.1 | 3.2 | 3.7 | 9.6 |
| streets, outside | 92 | 3.6 | 6.3 | 8.4 | 12.3 | 26.4 |

The aim was 95 percent of streets under 9 percent and 95 percent of railways under 3.5 percent. In the core neither aim is met.

The repair changed the decks little: of 1,044 ways on bridges without a model, 14 have a place that is steeper by more than 10 percent than before, and 6 one that is less steep. At all 1,713 ends
of bridges that have a profile the ground meets the road within 0.2 m.

### Water

The river level comes from 22 passes. Their common fall along the river agrees within 2 cm. The middle depth of the river bed is 4.4 m. The bed is invented: a flat
trough 3 to 5 m deep, because no survey of it was free.

## What is still wrong

- The banks between n = 200 and n = 2000 are not measured, and those from n = -800 to 200 hardly. The heights of the quays there are a rule (see step 2). They can be wrong by one or two metres. On 11 laser
  points at the edge of this stretch the ground came out 1.4 m too low in the middle case.
- The heights called "inferred" in the table above can be wrong by about one metre. No measurement of Clark Ádám tér itself was found.
- Some summits are still too low, because the laser or the satellites contradict the map: Mária-hegy by 17 m, Les-hegy by 19 m, Sváb-hegy and Széchenyi-hegy by 7 m.
- The yard Öntőház udvar behind the Castle Garden Bazaar is set to 115.8 m by estimate. The passage w431094303 leaves it through the wall and falls 10 m within 3 m.
- 49 ends of bridges lie inside the assumed width of the way below. There the abutment stands on that way. In 18 of these places it stands in the inner 70 percent of the width,
  for example the railway bridges over Fehér út at (7652, -570) and a path at (2125, -6569). Either the assumed width or the end of the bridge in the map is wrong.
- Two footbridges to boats south of the Chain Bridge, at (156, -123) and (259, -371), start from a quay edge that is about 3 and 1.5 m too low.
- The mound at (3736, 2488) is the interchange at Kacsóh Pongrác út. It is real.
- At (-705, 510) on the Castle hill the ground rises to 171 m, 4 m above the street. Four laser passes agree on it, but it may be a roof.
- The bank to the right of the Vienna Gate is steep because the grid has no wall there. The wall of the castle is a matter of the models.
- 22 of 1,718 places where a bridge meets the ground are not in the street network. There the bridge starts from the grid and can be too steep.
- Where a wall stands between two ways that lie closer together than their widths, each point takes a mean of both heights. So the foot of such a wall is a slope of 1 to 3 m, except where it stands at the pavement of a street (point 8).
- 50 street points in the core lie below 97.5 m, on 36 ways. Those that we looked at are landing stages and paths at the water.
- 865 nodes in the water keep the height of the quay, on purpose (see above).
