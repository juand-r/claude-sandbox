# Area `ground`: pavements beside slopes, the quay below the Liberty Bridge, steep streets, wide bare plains

From the list of the person: "Ground: wavy pavements beside slopes, the hilly quay below Liberty Bridge, and one far too steep street in the east."

## What is known

- **Wavy pavements**: `--at 560,+2,990 --look 280,5` (Szent Gellért rakpart), x 1248 z 1258, x -84 z 328. 45,156 m2 of paving within 4.5 m of a carriageway lie more than 0.4 m off its height, in 1,605 squares of 60 m. Cause: the exact strips level only the
  roadway; the pavement follows the 8 m grid of the terrain. Four attempts failed (correction on a 2 m grid, smoothed, wider strips, strips of their own): each made new waves elsewhere (docs/handover/reports/round1_land.txt).
  The advice left there: cut the grid along the outer edge of the pavement in terrain_grid.py, as it is already cut along mapped walls, so that the slope begins behind the pavement.
- **Quay below the Liberty Bridge, Buda**: `--at 1003,+2,1478 --look 335,6`: the cobbled bank beside the road rises from 100.3 m to 101.8 m at the edge of the water. Recipe in docs/handover/issues.md: `terrain_beside.reach()`, `ground_slopes.shore()`; paved ground
  between a street and the river takes the height of the street up to the edge.
- **Ráday Gedeon utca**, far in the east: `--at 11707,+2,5006`, 55 percent: the bridge is 9 m long and the ground beside it lies 3.6 m lower. 504 pieces of 4 m on decks are steeper than 20 percent; 348 of them are gangways (owner `river`), 75 stairs, 56 paths, 25 streets and rails.
- **Plaza of the Athletics Centre** in waves: `--at 2120,+8,3990 --look 43,-5`.
- **Foot of the stairs of Verejték utca**: `--at 846,+3,1524 --look 312,0`: a path of 7 m with a slope of 52 percent.

New, seen today in chance views at tier low ($S/v6/views/low/):
- **Wide bare plains**: 07 (Kerékgyártó utca 19/b), 06 (Ilosvai Selymes utca 82), 10 (Vizafogó sétány): in the outer districts everything between carriageway and house is one grey pavement, up to 10 m wide, without a kerb that one could see. Really there is
  a pavement of 1.5 to 2.5 m and beside it a strip of grass with trees, drives to the gates, sometimes parking. Find the rule that fills this space (ground_*.py, surface.py, ground_green.py), look at photographs and at the map for twenty such streets in districts
  III, X, XI, XIII, XIV, and give these strips what is probable: grass where trees stand in rows and the space is wide, paving in the inner city. Do not touch streets inside the great ring and shopping streets.
- **Odd shapes of paving in the carriageway**: 15 (Mester utca 30-32): a bright triangle of slabs with a parked car on it, flush with the road; 12 (Rozgonyi utca 2-6): a beige patch in the asphalt. Find out what they are in the map (area of a pavement,
  island, parking?), how many there are, and give them a kerb, the paving of the road, or leave them out.
- At tier low asphalt and pavement can hardly be told apart from 5 m on. See whether kerb, tone and joints can carry the difference at no cost.

## To do

Repair in the order of what a skater notices. Begin with a measure that you trust: waves along pavements and along ways, before and after, for the whole city (terrain_waves.py, terrain_check.py, pack_ground_check.py), because every simple cure moved the waves
elsewhere. After a change of the heights nearly all steps have to run again, so test on your own build with regions around the examples ("0,-1 0,-2 1,-2 1,-1" and what you need), and give the lead exact commands and expected numbers. Doors, walls, trees, lamps, tracks and
landmarks must still fit the ground: look at ten other places on slopes (Castle Hill, Gellért Hill, Rózsadomb, Naphegy, Óbuda) before and after.
Tests: tests/ground_level_test.py, ground_slopes_test.py, ground_beside_test.py, squares_test.py, street_test.py.

The owner `river` works on walls, fences, gangways and bridges; you own the ground.
Reports before you: round1_land.txt, round3_ground.txt, round4_squares.txt, round5_bridges.txt.

## State on 28 December, 18:30 UTC: branch `round6-land`

`round6-river` and `round6-ground` are merged there and carried on together; everything is committed. Working notes: `$S/r6/land/notes.md`; pictures, version 5 beside now: `$S/r6/land/sheet_*.jpg`; build with eleven packed regions
(0,0 0,1 0,2 0,-1 0,-2 1,-1 1,-2 -1,-1 -1,0 2,-4 11,-5): `source $S/r6/land/env.sh`.

Done: even pavements, quays and squares (`terrain_paved.py`), Liberty quay, Ráday Gedeon utca, the slope beside the Athletics Centre, grass between kerb and pavement in the outer districts, flights of steps that end at the kerb, the open
edge at the gate of the Fisherman's Bastion and at 28 other models, level paving that was drawn as a slope.
Left: the places in issues.md, "Pavements beside slopes", "Steep ramps", "Stairs of Verejték utca".
The partition of the whole city is finished for 54 of 278 regions. Next commands, with all files to copy (`$S/r6/land/notes.md`, "For the lead", says more): `bash $S/r6/land/lead_copy.sh`; `python ground.py --part 0 2` and
`--part 1 2` side by side; `python ground.py --join`; `python terrain_strips.py`; `bash pack_all.sh`. In that order: the strips read the regions of the partition, and steps 1 and 2 of pack_all.sh read both.
