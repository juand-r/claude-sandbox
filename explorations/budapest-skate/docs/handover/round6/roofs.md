# Area `roofs`: the true colour, covering and form of every roof, read from the aerial photograph

What the person wrote on 28 December, about the state aerial photograph of 2016 (CC BY 4.0, 40 cm for each pixel, "shows real roof colours and courtyards"): "sounds useful!" One can fly in this game, and from above the roofs are most of the city.

## What is known

- The game guesses nearly every roof: of 241,129 pieces of buildings the map gives a colour to 1,407. The rest is drawn by lot from shares for each style (`MATERIALS`, `FLAT_MATERIALS`, `SHAPES` in pipeline/buildings_roof.py; colours in docs/facades.json, `roofs`).
- `pipeline/ortho.py` gives any part of the photographs in our coordinates: `crop(e0, n0, e1, n1, pixel, year)`; `ortho.py view x z size out.png` draws the outlines of the houses over it (2016 left, 2025 right). The 24 sheets of 2016 are being loaded since 06:07 UTC (RAW/ortho/fetch.log; the inner city, 65-233 and 65-411, is there already); 2025 has only 2.5 m for each pixel.
  Licence, credit and manners: docs/sources/aerial.md. Load nothing else from that site.
- The outlines of the map fit the ground of the picture within about a metre (I looked at three places). **Roofs lean**: a roof stands beside its outline by up to about 6 m at 25 m of height, in a direction that is the same for all houses of one photograph and changes slowly over it, with jumps where two photographs were joined.
  So find for each place the lean as a vector (metres of shift for each metre of height), for example: for a grid of candidates sum up how well the shifted outlines lie on edges of the picture, over all houses within 100 to 150 m, tall ones first; smooth it, allow jumps. Check it by eye at twenty places. Heights: `eave`, `roof_h` of buildings.pkl (many are guessed; the lean of a house on its own then tells you its true height better than our guess: note
  that as a finding, and use it only if you can show that it is right).
- Example cuts with outlines: $S/v6/orto/v_wesselenyi.png (Dohány synagogue and Wesselényi utca), v_center.png (Basilica, Lipótváros), v_jozsef.png. The sun stands in the south-east; northern slopes and deep courtyards lie in bluish shadow.

## To do

1. **Covering and colour.** For each house the pixels of its own roof (shifted outline, a metre or so drawn in, courtyards cut out, shadows of taller neighbours, trees and glare left out). Classes are those of the game: tile_red, tile_brown, tile_grey, slate, metal_green, metal_grey, metal_red, bitumen, gravel, concrete, grass, glass.
   Read 300 to 400 roofs by eye first (chosen by chance over all quarters and sizes; half of them for learning, half kept for the test and never looked at while tuning), then make the rule or a small classifier (scikit-learn is in the venv). Two coverings on one roof (tiles to the street, sheet metal to the courtyard): the larger one, and note how often that happens.
   Colour: `roof_color` of buildings.pkl is what the game takes as it is (facade_rules.py, about line 788). It must be the colour of the clean material as the shader wants it, not the colour in the photograph: the shader adds soot, lichen, moss and wear (`roofFs` in web/src/world/shaders.js). So close the circle: the same dozen places in the game from straight above
   (`--at x,+230,z --look 0,-89.5 --hour 10 --day 180 --weather clear --fov 55`), mean colour of each roof there against the photograph, correct, look again. Keep real differences between neighbours: new orange tiles, old brown ones, red sheet metal, green copper, white membranes.
2. **Form.** Tiles never lie on a flat roof, and a roof with one even tone, boxes and no ridge is flat. Decide flat or pitched for each house whose form is not in the map, and test it on the thousands whose `roof:shape` is. If ridge and slopes can be read well enough to tell gabled from hipped, do that too; if not, leave it.
   A changed form changes heights (buildings_height.py): the height of the eave must stay believable.
3. **What has changed since 2016.** Houses built later (start_date of the map, or grass, trees or a building site where the map has a house) and roofs that have another colour in 2025: take the colour of 2025 if the roof has at least a dozen pixels there, else the rule of the style. Say how many there are.
4. **What stays unknown** (too small, under trees) gets its lot from the shares that you have now measured for this style in this quarter, not from the old guess.
5. Tags of the map win over the photograph, except where the photograph plainly contradicts them; count and list those. The 106 landmarks have models of their own and stay as they are; if one of their roofs has a plainly wrong colour, report it.
6. **The game from above, beside the photograph**: at six places (inner city, Castle, Józsefváros, a housing estate, Rózsadomb, an industrial area) one sheet with the photograph on the left and the game on the right. That is the picture by which the person will judge.

## How

A module of its own (pipeline/roofs_seen.py): first step makes a table for all pieces and stores it in BUILD (not in git), second step is read by buildings.py / buildings_roof.py. Without the table the pipeline must say so loudly, not fall back. Rules and thresholds with reasons in the text of the module; a test in tests/ with the kept half of the roofs read by eye (their list is small and may be in git:
id, class, what you saw). The packed game must not grow by more than 1 MB (each house already has a colour and a covering in the building table) and nothing changes at run time, so tablets lose nothing.
Write the credit that docs/sources/aerial.md asks for into the page of credits (web/src/ui/credits.js), with links to the source and to the licence.

The owner `houses` starts later than you and changes facade_rules.py, facade_table.py and buildings_style.py; the owner `yards` works with the same photographs on courtyards and squares. Do not change their files; what you need from them goes into the report. A style of a house that the roof shows to be wrong (tiles on a "slab60") is a finding for `houses`: write a list $S/r6/roofs/styles_doubtful.tsv (id, style, what the roof says).
