# Faults seen by the lead (for the critique rounds)
- t1/terez.png: red house fronts far too saturated and too many (Terez korut); a dark kerb line, black like ink
- t5/bem.png: shade on asphalt far too blue (about 40,50,70); asphalt patches in the shade nearly black; river pale green with few reflections; granite of the kerb too coarse and contrasty
- t4/roofs.png: tall narrow dormers? white triangle slabs on roof at left (Jozsef Attila utca) look like loose sheets: check fire walls/gables
- t5/gellert.png: Erzsebet bridge, Buda end: deck piece lighter than the road (model against ground)
- Bastion: ways 1523120441 (walkway on the south wing), 37135102, 544121478, 544121479 (great stairs), perhaps 75502761, 295426667, 1308611882 must not be laid by the ground step: the model brings its own (group 4). A modern street lamp stands before the great stairs.
- Trees missing between the great stairs and the wings of the bastion and west of Szilagyi church (check after trees are packed)
- Szilagyi church: low wall and grass bank to the quay road missing; Magdalene ruin garden needs paving
- Clark Adam ter 5 to 6 m too high; waves in the streets; Hess Andras ter: terrain agent is on it (05:16)
- Prop models need info.edges (street team told)
- Under a terrace of the Buda castle (-17,149,197) a slot 1.6 m high; Gresham (562,104,-243) hidden feet of piers; Cave Church (971,1445) hole under the terrace
- Chase camera at 4.8 m: hero fills only 14 to 20 % of the picture height; try 3.8 m
- task texts call the Meszelo "it", his own texts say "he"
- Fo utca: blue curtain-wall office is fine, but its shop signs are primary colours (walls agent has the list)
- Courtyard on Castle Hill at "-300,+2,250" look "60,-3" hour 17: black window frames (about 2 x 3 m) and white sticks float in the air some metres before the walls, 3 to 4 of them; the walls behind have smaller windows of another raster. Near pieces at the wrong place (walls part).
- Grass near Clark Adam ter: flat, too yellow, blurred patches (trees/grass part has the new grass?)
- Shop signs in primary colours everywhere (walls part has the list)
- Group 8 wishes: opera needs M1 entrance (y=-66, x -6.6..3.4 local) and bollards; Nyugati: trees and masts 8 to 10 m before the front; Kodaly korond: big planes, hedges, iron fences; Vigszinhaz: statues of Petofi and Zrinyi; Lehel ter: tram terminus, trees; Szent Istvan park: pergola, evergreens
- run g8/overlap.py for all landmarks (city buildings that cut into a landmark); g8/fast/fast.py finds back faces
- GENERAL? Houses beside a landmark that replaces its neighbour: the shared wall may be missing up to the height of the replaced house (seen at Romkert beside Rudas bath, group 5). Check in walls step / pack_buildings: neighbours in replaces= must not count as party walls.
- Group 5: Citadella: no city paths or trees inside its walls; monument of Gellert: no trees in the waterfall (local x -7.4..10, y -43..-17), bushes beside it; Cave church and cliffs behind Rudas: bare rock and bushes
- Balconies (secession/balconies author): bal_glass needs a reflecting dark pane in NEAR_FS (pattern 9); no relief normals for M_BARS; pattern and iron colour by house seed; proposal $S/bal/walls.diff
- Budapest Eye must turn (nobody has the code): budapest_eye info axle [0,0,34.4], axis [0,1,0] kit frame, radius 30.4, 42 cabins, 480 s per turn; origin of budapest_eye_wheel is on the axle; turn within +-12.86 degrees and jump back (14-fold symmetry), so cabins stay nearly upright.
- Group 6 wishes for the city: Szent Istvan ter ornamental paving, no ground/trees/lamps inside the Basilica terrace; Szechenyi ter park and trees before the Gresham; Vigado ter fountain, firs, hedges, promenade railing with the Little Princess; road and lamps between the Klotild houses; Danubius fountain (w476450399) and paving beside the Eye; promenade before the hotels: paving, double-armed lamps, trees, planters, railing to the tram line; Marcius 15. ter light paving, light masts, fountain; ramp of Elisabeth bridge south of the church.
- kit wall(): draws a thin sheet across any opening that reaches the edge of the wall (doors through a plinth) - check all landmarks for blocked doors
- 26 Dec: the first picture of a release waits for 30 MB of packs (23 MB of data); measured by kind with a fresh browser: far 7.0, regions 5.1, props library 4.2, near files 2.4, sights 2.2, code 2.2, trees 3.1, lamps 1.1, pieces 1.4. Props, trees, lines, near files and pieces are not in the picture of the title: they should load after it (`init` returns, `done` stays false until they are there, nothing is drawn). Aim: 11 MB, as the title says.  After the late parts and the split of far.bin (26 Dec): 16.6 MB (far 4.6, regions 4.2, sights 2.2, code 2.1, lamps 1.1, the rest 2.4), as the page counts them, that is with the third that base64 adds; the page then promised 17 MB. After the smaller files and the packs for the first regions (same day): 14.2 MB over a server that sends packs as they are, 11.7 MB as the page counts on claude.ai; the page promises 12 MB.  Ideas for less: heights of far.bin in steps of 0.2 m, coarse landmarks only near the start.
- 26 Dec: blue shade SOLVED: the tone curve raised the contrast of each colour by itself, so dark tones became far too colourful (glsl.js TONE, DARK_COLOUR). A patch of asphalt in the shade of Fo utca went from B/R (linear) 1.74 to 1.52; the 2.94 of 23 Dec was measured elsewhere and not repeated.
- 26 Dec: Oktober 6. utca at night: the middle of the road and the zebra crossing are almost black between the lamps that hang over the street; check the light of lamps on wires after pack_lamps has run again.
- 26 Dec, asked for by the user: after packing, publishing, landmarks and the comparison with photographs, run the long tests on that version and repair what they find: `ROBOT_MINUTES=20 ROBOT_LANDMARKS=all DATA_DIR=<packed city> node --test tests/skate_robot.test.mjs`, `tests/enemy_city.test.mjs`, and the page tests (`tests/*.page.mjs`).

## From the landmarks on the repaired ground (26 December)
- A pad always ends in a bank of 3 m (packlib.Terrain.SLOPE).  On slopes the models therefore lay rows of narrow pads (landmarks/shared_ground.py, shared_palace.graded, shared_group2.meet).  A width of its own for each pad would do the same with one entry.
- decks.py ignores the deck line of a model without a word when less than half of the longest way runs inside the outline; it should fail.  kit.export takes the terrain at the origin when ground= is missing, also without a word.
- Walls are missing: Liberty Bridge, Buda (8 m above the quay, beside the ramp); Gellert Monument, left end of the road pad (7 m bank).
- Arpad Bridge, Florian ter: two ramps at different heights share one outline (w27834047 under w335395340): a step of 0.9 m and a ramp of 51 percent.
- Look in the game at: Margaret Bridge island arm, both ends of Petofi and Elisabeth Bridge (new steps), Clark Adam ter with the tunnel gate, front corner of Sandor Palace, wall behind the north arcade of the Castle Garden Bazaar, west edge of the riding hall yard, Kelenhegyi ut side of the Gellert Bath, slope round the athletics centre.
- great_market_hall.py line 1063 compares shapely rings with "is not": always true.
- transit_vehicles.py: front bogies of csmg, kcsv7 and tw6000 stand 1.2 to 1.4 m too far forward (proposal in the report of the street models: _jacobs(4.20, 6.00, 6.50) and _jacobs(4.30, 6.64, 6.40)).

## Seen on 26 December after trams, buses and people came in
- Chain Bridge from the footway ("261.8,+1.7,-114.3", look "74,-3", hour 17): the inner side of the stiffening girder beside the footway is pure black.
- Oktogon at night ("1777.5,+1.7,-801.2", look "-30,2", hour 22): the asphalt of the crossing is nearly black although lamps burn all round.
- 468 timetable stops lie in packed regions but outside the area for which street things were made (Újpest-központ, region 3,6, has 44): wide bare roads without lamps or stops.
- Buses of line 112 after 22 h have no way in the timetable between Keleti and Bosnyák tér; these eight runs are hidden.
- Holes in the collision meshes of landmarks: parts thinner than about 0.6 m are left out of level 1, from which the collision mesh is made, so one skates through pillars, posts and railings. Measured near the ground against level 0 (square metres of wall that one can pass): corvinus 525, castle_garden_bazaar 327, petofi_bridge 250, papp_laszlo_arena 236 (and 125 of invisible wall), elisabeth_bridge 235, klotild_palaces 234, mol_campus 201, siklo_tunnel 120, groupama_arena 117. Repaired: faluhaz, aquincum, arpad_bridge, margaret_bridge. The keys after tv_tower in the alphabet were not measured.
- Puskás Aréna and Papp László Sportaréna: the plazas have no lamps and are black at night.
- Bank of the Danube at both ends of the Bálna, before the National Theatre and Müpa: smooth grey slope, in reality a vertical stone wall.
- w236483268 (shop beside the south end of the Bálna) is drawn as a red corrugated shed; not in the photographs.
