# Area `yards`: what lies between the houses, read from the aerial photograph

What the person wrote on 28 December, about the state aerial photograph of 2016 (CC BY 4.0, 40 cm for each pixel, "shows real roof colours and courtyards"): "sounds useful!" You do the courtyards, gardens and squares; the owner `roofs` does the roofs.

## What is known

- The map leaves most courtyards, plots and factory yards without any cover. `fill_rest` (about lines 280 to 340 of pipeline/ground_partition.py) decides there from Sentinel pictures with 10 m for each pixel (pipeline/ground_green.py), which cannot see into a courtyard of 8 x 12 m, and from the kind of the houses around. The looks `court` (by chance concrete, asphalt or yellow ceramic brick) and `yard` (grass with trodden and paved places by chance)
  are in pipeline/ground_look.py and web/src/world/ground.js (about lines 59 to 100).
- `pipeline/ortho.py` gives any part of the photographs in our coordinates: `crop(e0, n0, e1, n1, pixel, year)`; `ortho.py view x z size out.png` draws the outlines of the houses over it (2016 left, 2025 right). The 24 sheets of 2016 are being loaded since 06:07 UTC (RAW/ortho/fetch.log; the inner city, 65-233 and 65-411, is there already); 2025 has only 2.5 m for each pixel.
  Licence, credit and manners: docs/sources/aerial.md. Load nothing else from that site.
- The ground is in its right place within about a metre, but houses lean over it by up to about 6 m, so a part of each narrow courtyard is hidden by a wall or a roof, and much of it lies in deep, bluish shadow. Colours in the shadow still tell green from grey.
- Example cuts with outlines: $S/v6/orto/v_wesselenyi.png, v_center.png, v_jozsef.png.

## To do

1. **Courtyards of the town houses** (blocks of the inner city): paved, planted with trees or grass, or covered (glass roof, sheet metal, a low building that the map does not have). Read 200 by eye first (chosen by chance; half for learning, half kept for the test), then a rule, then all of them. A courtyard that cannot be seen keeps a cover drawn from the shares that you have measured, not from the old guess. Trees: compare with the trees that the game has there
   (pipeline/objects_trees.py) and say how many yards have a tree in one and not in the other; add or remove only where the photograph is plain.
2. **Plots of villas and family houses, estates, factory and railway yards**: lawn, trees, paving, bare soil, tennis courts (red clay), pools. First the right look for each face of the ground. If one look for a whole plot is too coarse (half lawn, half drive), think about a small table for each region (for example one byte for each cell of 2 m, only where the map says nothing) that ground.js reads instead of its noise. Measure first what it costs
   (bytes in the packed game, memory and texture reads at tier low). Do it only if it stays below 4 MB in the packed game and 2 MB of memory on a tablet, and if it looks better from the street and from the air.
3. **Squares.** pipeline/squares.py lists the squares with a paving of their own and those whose paving nobody knew: Vörösmarty tér, Váci utca, Deák Ferenc tér, Erzsébet tér, Zrínyi utca; also Herzl Tivadar tér before the Dohány synagogue, which is red brick with pale lines on photographs and grey in the game. The photograph shows colour, joints and patterns from straight above. Describe each in words and metres, then draw it as the others are drawn
   (web/src/world/paving.js: a pattern computed in the shader, no texture). Check against newer photographs from the ground (rules in common.md: newest first; Commons by place in $S/v6/cc0/commons.tsv), because some of these squares were paved anew after 2016; the newer one is right. Look also at the squares that exist already (Szent István tér, Szentháromság tér, Kossuth tér, Nyugati, Castle courts): do rings, bands and joints lie where the photograph has them?
   Then the ten largest other squares and pedestrian streets that a visitor crosses (for example Hősök tere, Széll Kálmán tér, Kálvin tér, Ferenciek tere, March 15 tér, Clark Ádám tér, Ráday utca, Liszt Ferenc tér, Szabadság tér, József nádor tér).
4. **The game from above, beside the photograph**: at six places one sheet with the photograph on the left and the game on the right, and each square from the height of the eyes at tier low and high.

## How

A module of its own (pipeline/yards_seen.py): first step makes a table for all faces and stores it in BUILD (not in git), second step is read by ground_partition.py. Without the table the pipeline must say so loudly, not fall back. A test in tests/ with the kept half of the yards read by eye. The credit that docs/sources/aerial.md asks for belongs on the page of credits (web/src/ui/credits.js); the owner `roofs` writes it, you only check that it covers your use.

The owner `ground` works at the same time on heights, pavements beside slopes, the lower quay and the Bastion (ground_slopes.py, terrain_*.py, pack_ground.py); the owner `roofs` on roofs. Do not change their files; what you need from them goes into the report. Outlines and heights of the ground stay as they are: you change what a face is covered with, not where it is.
