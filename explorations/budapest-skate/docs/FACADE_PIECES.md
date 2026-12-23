# Facades: how the houses of Budapest are put together

For the authors of facade pieces and of the rules that choose them. The engine side is described in docs/ENGINE.md, section "Facades".

## The idea

A wall is divided into window axes (side by side) and storeys (on top of each other). Every field of this grid gets one piece from a library: a window with its
surround, a balcony, a gate, a shop front. Cornices, string courses, rusticated ground floors, plinths, downpipes and courtyard galleries run along the whole wall and are
not part of the pieces. Colour, plaster, dirt and the choice of pieces belong to the single house, so that 100,000 houses look different although the library has fewer
than a hundred pieces.

One description makes three things: a relief picture (normals, height, openness, shares of materials) that the wall shader draws at every distance; a mesh of at most
900 triangles for the first 35 m or so, with real holes, joinery and rooms behind the glass; a mesh of at most 90 triangles up to 170 m with only what stands out.

## Who owns what

| File | Content |
|---|---|
| `pipeline/modules/eclectic.py`, `secession.py`, `modern.py`, `houses.py`, `ground.py`, `balconies.py` | the pieces, one file for each author |
| `pipeline/modules/base.py` | the format, baking, contact sheet (owner: lead) |
| `pipeline/facade_table.py` | the 64 bytes for each house: which pieces, how wide the axes, how high the storeys, colours, mouldings. Class `Choice` picks by role and tags |
| `docs/facades.json`, `docs/facades.md` | research: styles, shares by quarter and year, dimensions, colours, with sources |
| `web/src/world/facade/profiles.js` | profiles of cornices and string courses, for shader and mesh |
| `web/src/world/facade/railings.js` | patterns of railings, drawn by the shader |
| `web/src/world/facade/layout.js` | axes, storeys, which field gets which piece (gate, shops, balconies) |
| `web/src/world/facade/glsl.js` | the wall shader and the shader of the near mesh: plaster, brick, dirt, bands, rooms |

## Making a piece

Read the head of `pipeline/modules/base.py`, then `samples.py`. Work from `pipeline/` with `/home/user/budapest-raw/venv/bin/python`:

    python -m modules.base sheet out.png my_piece other_piece      # seconds: three axes in a row, seen from across the street with real shadows
    python -m modules.base bake my_piece                           # relief and meshes, about 10 s for each piece
    python pack_pieces.py                                          # all baked pieces -> web/data/pieces, numbers never change (modules/layers.json)
    cd .. && node tools/facade.mjs out.png --pieces my_piece,other_piece --look '{"wall":"#d9c49a"}'      # a house front in the real renderer

Rules that keep the pieces usable:

- The cell is the axis width and storey height that the piece was drawn for. Houses stretch it by 0.85 to 1.12 sideways and to their storey height. Keep ornament away from the
  outer 10 cm of the cell, except where it should join its neighbours (an arcade, a window band of the 1960s).
- Holes are cut with `k.window` or `k.opening` only. A window lies 12 to 30 cm behind the face of the wall. Without that depth a facade looks printed.
- The glass is lit by the shader: reflections, curtains, rooms, light in the evening. Do not model rooms.
- At level 0 spend triangles on silhouettes against the wall: surround, sill, lintel, consoles, pediment, frame and bars of the window, slats of a shutter only as relief.
- Level 1 holds only what makes a shadow or silhouette from 35 to 170 m: pediment, balcony slab, deep sill. Often it is empty. That is good.
- `special` gives the relief a fifth material (iron, wood, stone, sign, cloth). It costs nothing; choose the one that is seen best.
- Tags decide where a piece appears: the style (`baroque classicist eclectic secession modern socreal panel slab office contemporary villa house village industrial` as in
  `docs/facades.json`), the storey (`piano` for the richer first floor, `top` for the last one), wealth (`rich`, `plain`), year (`1870s` ...).

## Quality

Look at real house fronts all the time: photographs with licences are in `/home/user/budapest-raw/ref/facades`. A piece is finished when a photograph of such a window and the
picture from the renderer, both at 200 pixels, are hard to tell apart in shape and shadow. Typical mistakes: windows too small (Budapest's floors of 1880 are 4 m high and the
windows 2.2 to 2.6 m), surrounds too thin or too flat, no sill, bars too thick, everything of the same depth.
