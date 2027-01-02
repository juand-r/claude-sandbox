# Area `places`: the right name on the right spot of the right house

The person: "some details are off. For example, Hotel Memories is not exactly in the right location (it is slightly off)". They know the city and look for places they know. The owner `rooms` furnishes what one sees
through the windows; you decide where every shop, restaurant and hotel is, how wide its front is, and what kind it is.

## What is known

- Of 16,570 named places with a sign, 35.4 % hang more than 2 m from their true place on the wall, 13.5 % more than 6 m, 6.7 % more than 10 m, 1 % more than 20 m. 1,208 named places have no sign at all (321 are churches, 78 restaurants,
  65 fast food, 65 beauty, 48 tobacco ...). Counted by $S/v6/moved.py.
- The cause: web/src/world/facade/layout.js chooses the shop windows of a wall by chance (`shopAxes(n, share, seed)`, always two axes together), and pipeline/pack_names.py (`match()`, `SKIP_COST = 25` m) moves the shops of the
  map to those windows, using the same layout.js through names_walls.mjs. The windows that are left get invented words (`unmapped()`).
- Hotel Memories Budapest: map node 10600964625 at x 1520.4, z 140.8, Wesselényi utca 4; its place on the wall is x 1522.8, z 147.6 (building r3479355, edge 2, 48.6 m along); the sign hangs at x 1510.2, z 162.3, 19 m away.
  **Corrected on 2 January 2027:** x 1522.8, z 147.6 is only the gate that the rules of the game chose. The door and the canopy with the name are on the cut corner, x 1525.8, z 142.3 (STREET.md, "Places of their own").
  The plate with the number 4 is at x 1514.8, z 157.0. Hotel Memories Oldtown: way 131234505, Bástya utca 33, sign at x 1535.3, z 914.8.
- Kádár Étkezde: node 2317052576 at x 1848.4, z -197.0, Klauzál tér 9; place on the wall x 1845.3, z -194.8; sign x 1849.3, z -189.1.
- The places come from pipeline/objects_places.py (`KINDS`, `fix_places`, `main_front`, `pack_walls`, `share_wall`; result `shop` in objects.pkl with e, n, dir, width, kind, floor, plate, name, building, edge, along).

## To do

1. **One table of shop fronts for each region, decided once in the pipeline and read by everybody.** A front: wall, first axis, last axis, trade (web/src/world/facade/trades.js, already in the main line), seed, whether it is closed for good,
   which of the two pieces of the house it uses, awning. First the places of the map stand where they really are, as wide as their kind and the neighbours allow; then the free part of a shopping street gets invented fronts with a trade of
   their own that fits their sign, or plain ground-floor windows. Read by layout.js (`choose`, `lift`, awnings, shop lamps, near mesh), by the signs (a sign always hangs over its own front) and by the wall shader (extra rows in the
   texture of the fields for walls with shops: trade and seed; `tenantOf()` in surfaces.js). No more chance in the browser.
2. **The true place.** A point of the map often lies inside the house or on the corner. Use what the map knows: the address (street and number) decides the wall, the point decides the metre along it, entrances and doors help; the place of a
   way or area is its own outline. A house on a corner has two streets. Where point and address disagree, count these cases and look at thirty of them.
3. **Hotels, theatres and other large houses** have their name over the entrance, not over a shop window: the main door stands at its true place too if the map has an entrance.
4. Named places without a sign: get them in (churches excepted). A place on an upper floor or in a courtyard gets its plate at the door, as today.
5. Two signs never cover each other; names stay readable; a door of the house is not covered.
6. Test over the whole city: share of signs within 1.5 m and 3 m of their place; target 97 % within 3 m, with a list of the rest and why. Add it as a unit test for a few regions.
   Then check fifty famous places by hand against what you find about them on the map and on photographs (Gerbeaud, New York Café, Gundel, Ruszwurm, Művész, Centrál, Szimpla Kert, Gettó Gulyás, Kádár, Pozsonyi Kisvendéglő, Bambi,
   Gresham, Astoria, Boscolo, Corvin, Átrium, Uránia, Puskin, the big bookshops, the market halls ...): right house, right wall, right metre, right word.

`shopShare` in facade_rules.py says how many ground floors have shops at all; keep the total number of fronts about as it is (compare with what the photographs show). Floors, slopes (`lift`) and the "second front" must go on working.
Working with `rooms`: that owner adds `int trade` to `struct House` in surfaces.js with a stand-in by chance; you supply the true number. Names and forms of signs stay in pipeline/names_rules.py.
The packed game may grow by about 1 MB for this.
Region for trying: "1,-1 1,0 0,0 0,-1" (inner Pest). Steps that change: pack_buildings.py or a new step before it, `pack_names.py words`, pack_names.py, `pack.py`.

Reports before you: round2_shops.txt, round1_street.txt, round1_houses.txt; docs/STREET.md, docs/ENGINE.md (Facades).
