# The modelling kit

Landmarks, vehicles, boats and street furniture are Python functions that call the primitives in `pipeline/kit/kit.py`. One function makes all three levels of
detail, the collision mesh and the baked light. The browser draws the result with `web/src/world/models.js`; there are no image textures, all surface patterns are
computed in the shader from the material's numbers and from texture coordinates in metres.

**Give materials the colour of clean stone.** `weathered()` in `models.js` makes the rough masonry of buildings old (not of props; rough above 0.7, no metal, patterns 0 to 2, 8 to 10, 12, 13, 15 on): pale stone loses 15 % of its light, places
that the rain does not reach get soot, walls get streaks. Do not paint soot into the palette, or it counts twice. Something that must stay white (plastic, new paint) has a roughness of 0.7 or less.

One strength of weathering holds for all buildings. It was chosen with eight of them on grey days: light of the stone over light of the paving before it, in the photograph and in the game (`ref/landmarks`, linear light, boxes chosen
by hand, 26 December 2026; one photograph each, so a single row may be wrong by half). Before means before the light of the sky on models was put right (`openness`, `hollow`) and with the old, stronger weathering.

| Building, photograph | Photograph | Before | Now |
|---|---|---|---|
| Parliament 04 (broken cloud) | 1.76 | 0.57 | 1.19 |
| Fisherman's Bastion 14 | 1.52 | 1.13 | 2.20 |
| National Museum 01 | 2.50 | 1.30 | 2.80 |
| Museum of Fine Arts 06 | 0.83 | 0.78 | 1.63 |
| Sándor Palace 01 | 1.92 | 1.01 | 1.61 |
| Matthias Church 07 | 2.46 | 0.82 | 1.84 |
| Gresham Palace 07 | 1.45 | 1.20 | 1.84 |
| Vigadó 01 | 1.22 | 0.66 | 0.97 |
| Game over photograph, geometric mean | | 0.56 | 1.04 |

The numbers of the photographs hang on where the boxes lie. An earlier choice in the same pictures gave 1.1 for the Parliament, 3.0 for the Bastion, 3.1 for the National Museum and 2.4 for the Museum of Fine Arts. With these four the
mean of the game over the photograph is 0.46 before and 0.86 now. So the stone was only half as bright as it should be, and is now right to about 15 %; the table cannot decide more than that. Opera, Zeneakadémia and the
Carmelite monastery were looked at as well, but have no paving in the photograph that can be compared.

Python: `/home/user/budapest-raw/venv/bin/python`. Run scripts from `pipeline/`.

## A model from start to end

```python
# pipeline/landmarks/example.py            run: python landmarks/example.py [preview]
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import Kit, export, rect, arched
from kit.kit import preview
from kit.site import Site

E, N, FRONT = 1036.0, 325.9, 261.5             # origin in the city and compass direction in which the main facade looks
site = Site(E, N, FRONT)

def build(k):
    k.material("stone", "#d8cdb6", pattern="ashlar", size=(1.1, 0.45))
    k.material("trim", "#e6dfd0")
    k.material("glass", "#20262b", rough=0.1, kind="window", pattern="panes", size=(0.6, 0.8), color2="#6b4a34", line=0.07)
    k.material("copper", "#6f9a88", rough=0.6, pattern="seams", size=(0.6, 1.0))
    windows = [arched(x, 1.2, 1.6, 3.6) for x in (3, 7, 17, 21)]
    with k.use("stone"), k.at(-12, -8):         # wall from x = -12 to 12 in the plane y = -8, looking towards -y
        k.wall(24, 11, windows)
        for w in windows:
            k.surround(w, mat="trim")
    with k.use("trim"):
        k.cornice([(-12, 8), (-12, -8), (12, -8), (12, 8)], 0.7, 0.8, z=10.6, closed=True)
    with k.use("copper"):
        k.dome(5, 5.5, z=16.4, ribs=8)
    k.flood(-8, -22, 0.5, 150)                  # floodlight at night

if __name__ == "__main__":
    if sys.argv[1:] == ["preview"]:
        preview(build, "/tmp/.../example.png")
    else:
        export("example", build, e=E, n=N, front=FRONT, replaces=["w313947864"], info={"name": "Example", "year": 1905})
```

`export` writes `web/data/landmarks/example.bin` and `.json`. After that: `python pack_landmarks.py` collects the coarse levels of all landmarks for the city, and

    node tools/model.mjs landmarks/example sheet.png            contact sheet in the real renderer, on an empty square
    node tools/shot.mjs out.png --at x,+1.7,z --look yaw,pitch   in the city

Always look at both the quick preview (surfaces with the wrong side out are magenta) and the contact sheet.

## Frame

- x to the right, y into the depth, z up, metres. The main facade looks towards **-y**; somebody who stands in front of it sees x grow to the right.
- z = 0 is the ground at the origin (`export` takes the terrain height there, or `ground=` a given altitude). Where the ground slopes, let walls reach 1.5 m
  below the lowest ground beside them: `site.ground(x, y)` gives heights relative to the origin.
- The model must fit the real footprint: its corners lie within half a metre of the OSM outline. Do not guess the direction; `site.facing(id)` measures it.

## The site

```python
site.list(120)                 # OSM buildings and parts within 120 m: id, area, extent, tags
site.outline("w313947864")     # footprint, polygon in the local frame
site.facing("w313947864")      # {compass direction: metres of wall that look there}
site.plot("site.png", 100)     # plan with ids and a 10 m grid
site.ground(x, y); site.altitude()
site.decks(200)                # surfaces of bridges as the map knows them: [(name, class, polygon)]; filled areas in the plan
```
`replaces` in `export` lists every OSM building that the model stands for. They disappear from the generated city (their `building:part`s too). Do not forget wings and
annexes, and do not list neighbours that you did not model.

### The ground at the model

The terrain is a smooth surface from measurements with a grid of 8 m. It does not know terraces, retaining walls, moats and flights of stairs. Where the model needs it:

- `export(..., cut=[polygon, ...])`: inside these polygons the city lays no ground at all, because the model brings its own floor (terraces, stairs, basins, a hall that can be
  entered at another height), and ponds and basins of the map are cut open too. The model must then be closed there.
- Where the ground meets the floor of a model at the edge of `cut=`, `pack_ground.py` closes the edge of the ground 0.4 m down like a kerb. Paving lies 0.12 m above the pads: a floor over which one skates out onto paving lies at pad + 0.12, else there is a step of a kerb.
- The ground of the map ends where the replaced building began, and that is the line of its eaves. The walls of a model stand further back, so the street goes on under the edge of the model as far as its walls (looked for 0.7 m above the ground), also into porches and passages, with
  the look of its neighbour (`edges()` in `pipeline/in_landmarks.py`), except where the model has a floor of its own between 3 m below and 0.35 m above the ground. Without that a strip up to 1.6 m wide lay open at the foot of many walls.
  So never draw `cut=` along the outline of the old building: at the Gellért Bath and the Museum of Ethnography that alone left strips of 1.25 and 1.6 m open. `FEET=<name> node --test tests/landmark_feet.test.mjs` shows it.
- Where a replaced building stood and the model leaves the map open (a courtyard, a corner that the new model does not have), the ground step lays a paved yard by itself
  (`bare()`, in the same file). `pack_ground.py` must run again when the outline of a model or its `replaces` change.
- `export(..., pads=[(polygon, z), ...])`: the ground is levelled to height z of the local frame, with a slope of 3 m around it (a flat square before a church, a platform).
  A longer slope is a row of narrow pads, 0.3 m wide and 3 m apart (`Ground.apron` in `landmarks/shared_ground.py`): the ground leads evenly from one to the next (`packlib.Terrain.ROW`).
  Where wider pads meet, the later one counts.
- Do neither when the terrain fits: walls that reach 1.5 m into the ground are enough for most houses.

### Bridges

The surface that one rides on (roadway, footways, kerbs, markings, rails) comes from the ground step, for all bridges in the same way. The model is everything else:
the body of the deck, beams, piers, towers, chains, railings, lamps, statues, stairs beside the bridge.

- `site.decks(400)` shows where roadway, footways and tracks lie. Put beams, railings and lamps beside them, not on them.
- The model says how high the road is: `export(..., deck=[[(x, y, altitude), ...]])`, a line along the middle of the bridge with the altitude of the road surface in metres
  above the sea, a point about every 15 to 25 m and at each change of slope. A bridge with an arm gets a second line. Begin and end where the road has come down to the
  terrain (`site.altitude() + site.ground(x, y)`), on the ramps if necessary; no slope may exceed 6 percent.
- Ramps that belong to the bridge on the map but run under it or beside it at another height are left to the city: `export(..., leaves=[ids of the ways])`. The city then builds them itself, with surface,
  sides, railings and pillars, and the model draws nothing there and gives no deck line for them (`arpad_bridge.py`: the flyover at Florian ter and the round ramp on Margaret Island).
- Everything of the model that lies below the surface stays at least 6 cm below that line (footways lie 12 cm above it), so that nothing shows through.

## Primitives

All sizes in metres, angles in degrees. "Front" means towards -y.

| Call | What it makes |
|---|---|
| `material(name, color, rough, metal, pattern, size, strength, color2, color3, vary, line, kind, tint, lit)` | defines a material (see below) |
| `with k.use(name):` | material for what follows |
| `with k.at(x, y, z, yaw, pitch, roll, scale):` | moves the frame; yaw counter-clockwise from above; scale may be a triple |
| `with k.along(p0, p1, z) as length:` | frame on a wall line, x from p0 to p1, outside is -y when p0 -> p1 runs counter-clockwise around the building |
| `for length in k.sides(poly, z):` | the frame of each outer wall of a footprint in turn |
| `for s in k.mirrored("x"):` | twice, the second time mirrored |
| `for a in k.ring(n, r, start, sweep):` | n frames on a circle, -y outwards |
| `for i in k.row(n, step, axis):` | n frames in a centred row |
| `with k.nocollide():` | nothing in here is solid for the skater |
| `box(w, d, h, x, y, z, bottom=False)` | stands on z, centred on x, y |
| `prism(poly, z0, z1, top, bottom, sides)`, `flat(poly, z)` | walls over a footprint, level surface; holes allowed |
| `lathe([(r, z), ...], n, x, y, z, a0, a1)` | turned body, profile from bottom to top |
| `cylinder`, `cone`, `sphere(r, x, y, z)`, `dome(r, h, r_top, ribs, rib=(w, d), rib_mat)` | |
| `sweep(profile, path, closed, z)` | moulding `[(out, up), ...]` along a level path with mitred corners; outside is right of the path. A plinth must stop at doors: `for part in gapped(path, [(x, y, width), ...]): k.sweep(profile, part)` |
| `cornice(path, out, h, z, closed, kind="classic" / "simple" / "string")` | ready profiles |
| `beam(a, b, w, h)`, `tube(path, r)`, `cable(a, b, sag, r)` | bars in space |
| `truss(a, b, h, panels, chord, web, kind="warren" / "pratt" / "x")` | lattice girder; h may be a function of 0..1 |
| `wall(w, h, openings, depth, x, z, outline, glass, frame, bars, door)` | wall in the plane y = 0 with openings and reveals |
| `rect(x, z, w, h, fill)`, `arched`, `segmental`, `pointed`, `round_(x, z, r)`, `polygon(points)` | openings: centre x, sill z, width, total height; fill "window", "door", "open" (a hole) or "blind" |
| `surround(opening, w, d, mat, sill)` | raised frame around an opening |
| `column(h, r, x, y, z, order="corinthian" / "ionic" / "doric" / "gothic" / "plain")`, `pilaster(w, d, h, x, z)` | |
| `balustrade(path, h, z, closed)`, `fence(path, h, z)` | |
| `pediment(w, h, d, z)`, `arch(w, h, thick, depth, z, kind)`, `plate(poly_xz, depth, y)` | gable of a portico, ring of an arch, any shape in x, z made solid |
| `hip_roof(poly, h, z, over)`, `gable_roof(w, d, h, z, over)`, `pyramid(poly, h, z)`, `frustum(poly, h, scale, z)` | roofs |
| `stairs(w, steps, rise, run, z)` | climbs towards +y |
| `statue(h, pose, x, y, z, yaw)`, `horse_rider(h, ...)`, `lion(length, ...)`, `eagle(span, ...)` | figures that look towards -y; poses standing, robe, raised, seated, wings |
| `blobs([...], res, smooth, tris)` | organic shapes from soft ellipsoids and capsules |
| `face(points)`, `mesh(v, f, uv, n)` | anything else; counter-clockwise from outside |
| `flood(x, y, z, power, aim)`, `lamp(x, y, z, power)` | light baked into the model: floodlight at night only, lamp always. Irradiance = power / (distance^2 + 1); 1 is well lit |

If something is missing, build it from these in your own file. Do not change `kit.py`; tell the lead if a primitive is wrong.

## Levels of detail

| Level | Used at | Features left out | Triangles |
|---|---|---|---|
| 0 | up to 220 m | none | small landmark up to 30 000, large one up to 150 000 (Parliament 300 000) |
| 1 | 220 to 900 m | smaller than 0.25 m | about a fifth, never more than 40 000 |
| 2 | beyond 900 m, loaded for the whole city at the start | smaller than 1.1 m | up to 1 500, the largest up to 4 000 |

The primitives leave out what is too small by themselves (the second largest dimension counts) and use fewer segments. `k.lod` is the current level, `k.min` its smallest
feature, `k.small(w, d, h)` answers whether a part would be dropped, `k.seg(n)` reduces a number of segments. For level 2 it is often better to write
`if k.lod == 2: ...` with a few boxes: the silhouette matters, nothing else. Every level must define the same materials in the same order (put them at the top).

The light is baked per corner, and `export` splits faces where the light changes, so big flat walls are fine. A corner of a large face stands for a large part of the wall, therefore its light is the brighter one of two: that of the place itself and that of a
place up to 45 cm in front of it (`LIFT_FROM`, `LIFT_SHARE`, `LIFT_MOST` in `kit.py`). Without this a hood, a console or a pilaster that just covers the corner of a wall square makes the whole square dark: dirty patches beside windows, dark wedges beside
the pilasters at a corner. For the same reason large walls between mouldings are laid out in squares (`wall`, `field` and `cells` of `landmarks/shared_known_city.py`): a wall that has corners at its edges only, all of them under a ledge, is dark all over.

`pack_landmarks.py` repairs two things that no script has to care about, without touching geometry, collision mesh or files in `web/data/landmarks`:

- A corner that lies inside another part (the web of a girder in its flange, a pilaster in its wall) sees no sky, and a face with all corners inside others would be black. It gets the light of the visible part of its
  faces (`landmark_light.py`). The floodlight of such corners stays as it was baked.
- A coarse level leaves out windows, joints and recesses and would be lighter than level 0. `landmark_colours.py` draws all levels from 16 sides and gives levels 1 and 2 copies of their materials (`stone@2`) in the mean
  colour that level 0 shows in the same pixels. It looks through the holes of the pattern `lattice` as the game does. Together a model may have 64 materials. `python landmark_colours.py [name ...]` prints the difference before and after for every landmark and fails above 6 CIELAB.

**Thin parts of the bridges from afar.** A chain, a cable or a handrail that is thinner than a pixel is missed by the points of most frames, and the filter over time (`TAA_FS`) then forgets it: from 450 m on at tier low the
Chain Bridge had neither chains nor deck. For the models named in `landmark_thin.py` (all bridges, the wheel of the Eye, the chairlift) `pack_landmarks.py` marks such parts in levels 1 and 2 (parts up to 2 m thick, no stone
and no lattice), and the vertex shader in `models.js` widens them to 1.1 pixels, but never beyond 0.6 m plus 3.5 times their thickness (`THIN` there). A row of hangers that would stay under half a pixel all the same vanishes as a whole.
Lamps are marked as well and send out no more light when they are drawn larger. It costs no triangle and no draw, only about 80 KB of the packed game, because the marked corners compress less well. So draw chains, flanges and
cables in level 2 as closed bars in their real thickness; they need not be made thicker for the distance.

When only `k.lod == 0` of a script has changed, `python fine_level.py <folder> name` makes that level alone again and leaves the rest of the file as it is; `python fine_level.py <folder> name 012` makes all levels again and keeps only the collision mesh and the place. New materials go to the end of the list.

## What stops the skater

`export` makes the collision mesh from level 1 (`solid_level`) and mends it with level 0 where the skater can come (`kit/solids.py`; what he can reach is found by `kit/reach.py` from the
terrain, the pads, the bridges and the floors of the model). Near those floors, up to 1.75 m above them:

- walls, posts, railings and floors that level 1 leaves out are added from level 0. Rails with their posts and rows of thin posts become plain sheets, round things of up to 1.6 m prisms;
- walls of level 1 that stand more than 0.3 m from anything visible at level 0, and floors more than 0.2 m above or below the visible ones, are left out, and what one sees there takes
  their place;
- things lower than 0.45 m above the floor and pieces smaller than 0.4 m are not added: he rolls over them. A level face narrower than 0.2 m (the top of a rail) is no floor.

Where level 0 draws something across a passage that must stay free (a plinth that runs through a gate), give `export` the line through it: `ways=[[(x, y, z), ...]]`.

So a model needs no thick posts or extra sheets at level 1 for the sake of collisions. Put `with k.nocollide():` round what must not stop him; such surfaces are listed in the file
(`nv`, `ni`) for the check. `solid_level=0` takes level 0 as it is.

    python mend_landmark.py <folder> example            a new collision mesh for a finished file, without baking the light again (seconds; levels 0 to 2 stay byte for byte)
    python ../tests/landmark_solids.py -v [example]      square metres of visible wall that one can pass, of invisible wall, and of gaps in floors; without names all
    node --test ../tests/landmark_ways.test.mjs          gates, arcades, tunnels and the lanes and railings of the bridges

## Ornament, figures and ironwork

What makes a rich front of 1750 to 1914 look rich from across the street. All of it is in `landmarks/shared_known_city.py`; each function says in its first line what it draws.

| To show | Use | Costs |
|---|---|---|
| frieze, egg and dart, teeth under a cornice, meander, garlands in a row, braid | `carved(k, path, z, h, mat)`, upright or slanting on a wall `ribbon(k, a, b, w, mat)`; material with `pattern="carved"` and a `motif` | 2 triangles a side |
| wrought iron with scrolls | material `lattice` with `scrolls=True`; `rail`, `balcony`, `ironwork`, for a railing that swells outwards `bulging_rail` | 2 to 8 triangles a side |
| fence of upright bars with points | `bars`: real bars near by, a sheet farther away | 6 triangles a bar |
| saint, monk, nun, bishop, madonna, angel, woman | `figure(k, x, y, z, h, kind)`; the folds of the robe come from a material `folds` (pattern `corrugated`), not from triangles | 420 to 620 |
| relief with several people | `scene(k, people)` | 900 |
| mask, wreath, garland that hangs free, scroll of a frame, vase with a lid, small lump for leaves and heads | `mask`, `wreath`, `festoon`, `volute`, `vase`, `bud` | 8 to 240 |
| Corinthian column | `column`; a fluted shaft is a material of planks 16 cm wide | 200 |
| mosaic, painted tiles, coat of arms, any picture in flat colours | `seen(shapes)` cuts shapes painted one over the other so that they lie side by side in one plane, `inlay(k, parts, at)` draws them on any plane | as many as the picture needs: 5,500 for the mosaic of the Török bank house (`shared_torok_mosaic.py`), 1 to 2 for a tile |

Rules that came from looking at twelve houses beside their photographs:

- White paint: nothing lighter than about `#dcd8d1`. In the sun of the game lighter walls burn out and lose every moulding.
- Ornament is seen by its ground: `color2` of a carved band is the dark between the leaves, about a third darker than the stone, or dark brown where the photograph shows soot in the hollows.
- Roughness up to 0.7 stays clean, above it the renderer grows soot and streaks. A restored front gets `PAINT` (0.68).
- A shape that is seen from below needs its underside (`bottom=True`); the preview shows a missing one in magenta.

Letters of today (names of shops, hotels, letters on an iron frame on the roof) are not part of a model, because shops change. They stand in the part `landmarks` of `pipeline/places_own.json` (`docs/STREET.md`). Letters in stone that belong to the architecture are made in the model.

## Materials

| Parameter | Meaning |
|---|---|
| `color`, `color2`, `color3` | `#rrggbb` as in a photograph taken in overcast light. color2: joints, window bars, second colour of the pattern |
| `pattern` | `none ashlar brick tiles diamond seams planks panes rustic paving bands scales lattice corrugated number carved` (`PATTERNS` in kit.py) |
| `size` | size of one block, brick, tile, pane, seam or band in metres (width, height) |
| `line` | width of joints, seams, bars |
| `color3` | on stone and brick (`ashlar`, `brick`, `rustic`): about a quarter of the blocks have this colour, the others lie between it and `color`. On windows: the colour of the blinds |
| `sash`, `inside` | for `kind="window"` with `panes`: `sash="grid"` (parts of the size of the pattern) or `"transom"` (casements as wide as the pattern under a light of their own); `inside="home"` (curtains, blinds), `"hall"` (shops, halls), `"plain"` (small panes, dark churches). Without them the name and the size of the panes decide. `line` is the width of the bars, `color2` the frame |
| `scrolls` | True on `lattice`: wrought iron with rings and scrolls instead of plain bars. `size` = width of one ornament and height of the railing, `line` = thickness of the iron |
| `motif` | for `carved`: relief in stone, stucco, wood or zinc that costs no triangles: `scroll leaves key rosettes braid garland eggs teeth net` (`MOTIFS`; teeth are the row of small blocks under a cornice, net is a mesh of pointed ovals that covers a whole wall, as on the tiles of the Thonet house). `size` = length of one piece and height of the band; its lower edge has to lie at v = 0 of the texture coordinates, which `shared_known_city.carved()` does, with whole pieces on every side. `strength` 1 = a ninth of the height deep. `color2` = the ground, darker by itself. Seen from so far that the band is only eight pixels high, it keeps its mean tone |
| `vary` | difference in tone between blocks and slow stains, 0.03 fresh to 0.2 old |
| `rough`, `metal` | 0.05 polished to 1 matt; metal 0 or 1 (old bronze about 0.6) |
| `kind` | `solid`; `window` (glass with bars, curtains, light in the evening for the share `lit` of all windows); `glass` (plain glass); `light` (glows at night) |
| `cold` | the floodlight on this material is cold white instead of warm (steel of Liberty Bridge). The colour for a whole building, warm, gold (sodium) or cold, is in the list `FLOODLIGHT` in `pack_landmarks.py` |
| `tint` | True: multiplied by the colour of the instance (vehicles) |

Typical values: limestone `#cfc3a8` ashlar (1.0, 0.45) line 0.012; plaster `#d9c9a3` none; brick `#9c5a43` brick (0.27, 0.078) line 0.012; old copper `#6f9a88` seams (0.6, 1);
clay tiles `#9a5238` tiles (0.2, 0.33); Zsolnay roof: diamond, size = one diamond, three colours; dark bronze `#4a4a3c` metal 0.6 rough 0.5; painted steel `#4f6f5f`.

The shader adds grain, stains and soot in places that rain does not reach. Colours come from daylight photographs; correct for warm evening light.

## Quality

A landmark is finished when somebody who knows Budapest recognises it at once from the street, from the river and from the air, and finds nothing missing within 20 m:
1. overall proportions checked against published dimensions (write them into the file's docstring with their source) and against photographs from the same viewpoint;
2. the right number of axes, windows, columns, towers, arches and statues;
3. roof, colours and materials right;
4. correct at night: floodlit where it is in reality;
5. reads well at all three levels; triangles within the table;
6. no magenta, no holes at the ground, no floating parts;
7. skateable: steps, ledges, parapets and railings are where they are in reality, because the player rides on them.
