# Facades: how the houses of Budapest are put together

For the authors of facade pieces and of the rules that choose them. The engine side is described in docs/ENGINE.md, section "Facades".

## The idea

A wall is divided into window axes (side by side) and storeys (on top of each other). Every field of this grid gets one piece from a library: a window with its
surround, a balcony, a gate, a shop front. Cornices, string courses, rusticated ground floors, plinths, downpipes and courtyard galleries run along the whole wall and are
not part of the pieces. Colour, plaster, dirt and the choice of pieces belong to the single house, so that 100,000 houses look different although the library has fewer
than a hundred pieces.

One description makes three things: a relief picture (normals, height, openness, shares of materials) that the wall shader draws at every distance; a mesh of at most
900 triangles for the first 35 m or so, with real holes, joinery and rooms behind the glass; a mesh of at most 90 triangles up to 170 m with only what stands out.

## Sources of truth

- `docs/facades.json` (text version: `docs/facades.md`, method and sources: `docs/sources/facades.md`) describes 100 pieces with full geometry (cell, openings, joinery, every part with place,
  size and depth in cm), 18 building styles with 59 house types (which piece on which storey, weights for main streets, side streets and outer districts, years), shares of balconies, shops, gates,
  colours, dirt, cornices. The entry `author_file` says who makes a piece, `priority` how often it is needed (1 = everywhere).
- Photographs: `/home/user/budapest-raw/ref/facades` (`seen_at` of a piece names the houses).
- Styles of buildings, everywhere the same words: `eclectic secession baroque modern30 socreal slab60 panel new_res new_office villa house industrial_brick industrial_shed shed church palace box glasshouse`.

## Who owns what

| File | Content |
|---|---|
| `pipeline/modules/eclectic.py`, `secession.py`, `modern.py`, `houses.py`, `ground.py`, `balconies.py`, `offices.py` | the pieces, one file for each author |
| `pipeline/modules/base.py` | the format, baking, contact sheet (owner: lead) |
| `pipeline/modules/layers.json` | number of each piece; all names of `facades.json` are in it already. Never change the order |
| `pipeline/facade_table.py` | the 64 bytes for each house: which pieces, how wide the axes, how high the storeys, colours, mouldings |
| `web/src/world/facade/profiles.js` | profiles of cornices and string courses, for shader and mesh |
| `web/src/world/facade/railings.js` | patterns of railings, drawn by the shader (owner: author of `balconies.py`) |
| `web/src/world/facade/layout.js` | axes, storeys, which field gets which piece (gate, shops, balconies) |
| `web/src/world/facade/glsl.js` | the wall shader and the shader of the near mesh: plaster, brick, dirt, bands, rooms |

## Making a piece

Read the head of `pipeline/modules/base.py`, then `samples.py`. Work from `pipeline/` with `/home/user/budapest-raw/venv/bin/python`. `PIECES=<your file without .py>` in the environment makes all
tools read only your own file, so that somebody else's half finished file cannot stop you:

    PIECES=eclectic python -m modules.base sheet out.png my_piece other_piece      # seconds: three axes in a row, seen from across the street with real shadows
    PIECES=eclectic python -m modules.base bake my_piece                           # relief and meshes, about 10 s for each piece when the machine is free
    cd .. && PIECES=eclectic node tools/facade.mjs out.png --pieces my_piece,other_piece --only 1 --look '{"wall":"#d9c49a"}'      # a house front in the real renderer

The contact sheet is the tool for daily work: it costs a few seconds. The real renderer runs without a graphics card and shares four cores with many others, so a picture takes minutes: use it for
several pieces at once, one or two views, about four times in all. `facade.mjs` bakes what is missing and builds its own library in a temporary folder, so nobody disturbs anybody. Do not run
`pack_pieces.py`; the lead does that. Fields of the building table that help in a test: `--look '{"mod1":"a","mod1b":"b"}'` puts two pieces in turn on the first upper floor.

Rules that keep the pieces usable:

- The cell is the axis width and storey height that the piece was drawn for. Houses stretch it by 0.85 to 1.12 sideways and to their storey height. Keep ornament away from the
  outer 10 cm of the cell, except where it should join its neighbours (an arcade, a window band of the 1960s).
- Holes are cut with `k.window` or `k.opening` only. A window lies 12 to 30 cm behind the face of the wall. Without that depth a facade looks printed.
- The glass is lit by the shader: reflections, curtains, rooms, light in the evening. Do not model rooms.
- At level 0 spend triangles on silhouettes against the wall: surround, sill, lintel, consoles, pediment, frame and bars of the window, slats of a shutter only as relief.
- Level 1 holds only what makes a shadow or silhouette from 35 to 170 m: pediment, balcony slab, deep sill. Often it is empty. That is good.
- `special` gives the relief a fifth material (iron, wood, stone, sign, cloth). It costs nothing; choose the one that is seen best.
- Tags: the styles that use the piece, from the list above, as in `facades.json`. Which house gets which piece is decided by its house type in `facade_table.py`, by name.

### Pieces of single houses

`shop_tall`, `shop_broad`, `grd_arch_bars` and `ecl_pair_frame` were drawn for Kádár étkezde and the house beside it (`STREET.md`, "Places of their own"). No rule chooses them, only `places_own.json` names them; whoever finds a house that looks like that may add them to a
house type. `shop_tall` and `shop_broad` have no board, so they are not in `SIGNS` and a shop of the rules never gets them.

### Pieces of offices and schools of 1957 to 1990

`pub_band`, `pub_panel`, `pub_grid` and `pub_ribs` (`offices.py`) go over the whole width of their cell, so that bands, posts and the concrete grid run on without a joint. The coloured sheets below the windows take the second colour of the house (`trim`);
a house type can have its own rule for it (`trim_rule` in `facades.json`). What was seen on photographs: `sources/houses_kinds.md`.

### Houses that were designed by eye

A file in `pipeline/facades_ref/designed/` says for a single house what stands in every window axis (`handover/round6/design_houses.md`, `facade_designs.py`, `web/src/world/facade/designed.js`). Such a house can do what the rules never do:
one piece over two axes, a balcony that runs over several axes, a second kind of shop front, windows that are wider than in the piece (`wide`), a second colour in single fields, gables and turrets on the edge of the roof (`facade_crowns.py`).

### Second colour of blocks of flats built of slabs

No piece and no texture is needed: `estates.py` gives each block one of the ways of painting (loggias, strips, staircases, bays, storeys, single fields) and `web/src/world/facade/painted.js` writes the second colour into the fields. The way stands in the byte `quoins`
of the house (16 and more; such blocks have no corner stones). Sources: `sources/estates.md`.

## Quality

Look at real house fronts all the time: photographs with licences are in `/home/user/budapest-raw/ref/facades`. A piece is finished when all openings and parts of its description in `facades.json` are there with these sizes (or you note why not) and a photograph of such a window and the
picture from the renderer, both at 200 pixels, are hard to tell apart in shape and shadow. Typical mistakes: windows too small (Budapest's floors of 1880 are 4 m high and the
windows 2.2 to 2.6 m), surrounds too thin or too flat, no sill, bars too thick, everything of the same depth.
