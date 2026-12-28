# Area `river`: walls that do not exist, quays, landing stages, bridges from afar

The person: "Are these walls actually here? I don't remember them. Also, there is the issue that the plank/boardwalk to the boat is not accessible since it hits the wall (see image)". Look at the image first
(path in common.md): the free camera over the Danube at Széchenyi rakpart, looking south.

## What is known

- The walls do not exist. The cause is `retaining()` in pipeline/pack_lines.py: `top = max(high + over, low + (h if given else least))`. The map says that the quay wall is 8 m high, counted from its foot under water; the code puts these
  8 m on the quay, whose ground has already been lifted to 102 m by ground_slopes.Quays. Same picture: `--at 330,106,-640 --look 160,2 --hour 14 --tier low` ($S/v6/wall1.png).
- Walls beside the river with a height in the map: w1035208508 (8 m, x 348 to 371, z -630 to -498), w1035208509 (8, x 387, z -414), w1035208504 (8, x 400, z -348), w551963112 (8, x 420, z -248), w1037808017 (6, concrete, x 470, z 750,
  Buda), w488531828 (4, x 2057, z -9337), w865336152 and w837899182 (1.5, z -6915 to -6297). The list of all 41 lines beside the river: $S/quaywalls.pkl, scripts $S/quaywalls.py and quaywalls2.py.
- An iron fence with brick posts stands on the quay near x 348, z -620. Probably false too.
- Landing stages: pipeline/pack_traffic.py (`moored`), decks.py (`PONTOON`; about 97 gangways slope down to 1 m above the water; 348 pieces of 4 m are steeper than 20 percent), docs/STREET.md, tests/piers.test.mjs.
- Beyond 400 to 450 m the deck and the chains of the Chain Bridge vanish at tier low and are barely visible at high: `--at 330,106,-440 --look 165,2`, `--at 200,112,-640 --look 170,-1`; at 250 m all is well.

## To do

1. The rule for the height of walls, for the whole city and all kinds (retaining, city_wall, wall, fence, hedge, embankment): a wall that holds ground ends a little above the higher side. Decide what a height of the map means when both
   sides differ, write it down once, and count: every wall that stands more than 1.3 m above the higher ground beside it, with its place, sorted by length. Check the largest thirty against photographs or the map (castle, citadel,
   cemeteries and prisons really have high walls), and repair the rest.
2. Every landing stage in the city can be reached: from the quay over a gangway onto the pontoon, with nothing across it: no wall, fence, railing, post, tree, lamp, parked car, step higher than a kerb. The gangway has railings at its sides
   and looks like one (steel frame, planks; photographs of the boat stations of Budapest), not like a concrete ramp. Write a test that walks every gangway in the solid world of the game (web/src/world/collide.js, as in
   tests/piers.test.mjs) from 6 m inland to the pontoon and back, and make it pass for all of them. Where the map draws the way wrongly, say so and move its end to the quay's edge.
3. Fences, walls and hedges on the lower quays that no photograph shows.
4. Bridges from afar, all of them (Margaret, Chain, Elisabeth, Liberty, Petőfi, Rákóczi, Árpád, the railway bridges, Megyeri): thin parts must not vanish. Find the cause (coarser level? hidden-object test? distance?). A chain or a railing that is
   thinner than a pixel should get at least about a pixel, or become a fine flat shape, without flicker while one moves. Check at 300, 600, 1000 and 2000 m, by day and lit at night.
5. White specks on the water in still pictures at tier high: fault or only too few frames?
6. Then fly along both banks from the Árpád to the Rákóczi Bridge, 5 m above the water and 50 m from the quay, a picture every 250 m, and compare with photographs: gaps between quay and water, stairs into the river that are missing,
   false walls, cars at the edge, trees in the water, boats through pontoons. Repair what a visitor of the river would notice.
7. From issues.md, if time is left: strip of grass across the foot of the round ramp on Margaret Island; way from the Lion Court of the castle to the river that ends at a wall; foot of the stairs of Verejték utca.

The owner `ground` works on the ground of the quay below the Liberty Bridge and on pavements; you own walls, fences, gangways, pontoons and bridges.
Reports before you: round1_land.txt, round5_bridges.txt, round1_solids.txt; docs/LINES.md.

## State on 28 December, 18:30 UTC: branch `round6-land`

`round6-river` and `round6-ground` are merged there and carried on together; everything is committed. Working notes: `$S/r6/land/notes.md`; pictures, version 5 beside now: `$S/r6/land/sheet_*.jpg`; build with eleven packed regions
(0,0 0,1 0,2 0,-1 0,-2 1,-1 1,-2 -1,-1 -1,0 2,-4 11,-5): `source $S/r6/land/env.sh`.

Done: no wall stands higher above the quay than it holds ground, no fence crosses a carriageway at a bridge without need (140 places, now 77), gangways and stairs lead from the quay to the pontoon or into the water, the passage under the
royal palace goes through (`pipeline/landmarks/buda_castle.py`), the wall of the quay has no hole at the borders of regions.
Left: `tests/landing_stages.test.mjs` finds 8 of 160 ways with a fault. 7 lie in regions that were not packed again (gangways 27, 43, 45, 262, 264, stairs 117, 120); stairs 106 at 152,125 begin 1.3 m too low (issues.md, "Pavements beside
slopes"). After the whole city is packed: `DATA_DIR=... VERBOSE=1 node --test tests/landing_stages.test.mjs`, then the places that it names.
