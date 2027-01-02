# The engine

How the browser part works, and the rules for adding to it. Read this and `docs/CONTRACT.md` before writing code.

No libraries, no build step: plain ES modules, WebGL2, workers. Everything under `web/` is served as it is.

## Try it

```
node tools/serve.mjs 8080                         # http://localhost:8080/
node tools/shot.mjs out.png --at 1090,+1.7,-420 --look 60,8 --hour 15 --day 172 --weather clear --size 960x540 --stats
node tools/shot.mjs --list shots.json outdir      # many pictures with one browser: [{"name","at","look","hour","day","weather","js",...}]
node --test tests/*.test.mjs
```

- `--at x,y,z` world metres; `y` written as `+1.7` means 1.7 m above the ground. `--look yaw,pitch` in degrees: 0 north, 90 east; pitch up is positive.
- `--js "..."` runs code in the page before the picture (the game is `window.game`), `--after "..."` after the frames.
- `--debug albedo|normal|rough|sky|ao|depth|light|model|metal|history` shows an internal buffer.
- `--tier low|medium|high|ultra`. Use small pictures and few frames while working (`--size 640x360 --frames 6`).
- What an iPad gets: `--tier low --size 1366x1024 --query "touch=1&compress=etc"`. `picture=2.6` draws a finished picture of so many million points; the size of the window must be large enough for it (1862x1396).
- Files under `/data/` come from `web/data` of the main checkout, also when you work in a git worktree. Until the real city is packed, a stand-in of four regions is
  served (x 0..2048, z -2048..0: Basilica, Andrassy ut, Nyugati; its terrain is bumpy and its roofs are flat, that is not your problem).
  Write data files of your own feature to `/home/user/claude-sandbox/explorations/budapest-skate/web/data/<feature>/` (not in git, shared by all worktrees).
- There is no graphics card in this machine: Chromium renders with SwiftShader on the CPU. At most three browsers run at once (a lock in `shot.mjs`; the second and third only when 4.5 GB of memory are free); do not start other browsers beside it. Milliseconds measured here say nothing about a real graphics card, but draws, triangles, texture reads and memory do.

Tools that measure (all take `--tier` and `--query`):

| Tool | Tells |
|---|---|
| `tools/count.mjs --list views.json` | draws and triangles of every part in every view, in a usual frame and in the first one after a jump |
| `tools/memory.mjs [--tier low --size 1366x1024 --query compress=etc]` | everything the running game holds, by the part that asked for it: textures, buffers, canvases, sounds, arrays, heaps of the page and its workers; `compress=` says how a graphics chip would pack textures: `bc` a desktop computer, `etc` an iPad or a phone, `none` |
| `tools/webkit.mjs out.png --at ... ` or `--walk dir` | the same in WebKit, the engine of every browser on an iPad: pictures, a walk from the title to the map and back, memory of the processes; needs the packages `webkit2gtk-driver` and `xvfb` |
| `tests/play_page.mjs tests/play_growth.mjs dir --tier low --memory` | does the game take more and more memory in ten minutes of riding and flying, and which part of it |
| `tests/play_page.mjs tests/play_journey.mjs dir --size 1366x1024 --tier low --fps 30` | the most that textures and buffers take during journeys across the city, not only at their end |
| `tools/overdraw.mjs --list views.json` | how often a pixel of the main picture is shaded, and by which part |
| `tools/profile.mjs` | time of each pass in the software renderer, only good for comparing passes |
| `tools/frames.mjs [--functions 30] [--garbage 30] [--inside transit]` | main thread while one moves through the city: processor time, parts, functions, memory thrown away, long frames, files |
| `tools/loading.mjs --rate 1` | what is loaded until the title, until it can be left and until one stands in the city, through a line with so many megabytes a second |

A test page must not catch the mouse in the headless browser. An empty page that calls `requestPointerLock()` there gets about 60 mouse moves a second that nobody made; they keep 40 % of a
processor busy or more, and the main process of the browser grows, by very different amounts from run to run (`tests/mouse_leak.mjs`: 16 to 279 MB and 15 to 19 MB in 12 seconds, 15 to 552 MB
and 16 to 29 MB in 45 seconds; without catching it never more than 1 MB). This looked like a leak of the game for days and is none. Whether a browser with a window does the same was not tested. The tools and tests use `heldMouse` from `tools/shot.mjs` instead, which tells the page that the mouse is caught without doing it.

## Coordinates and units

World: `x` = metres east, `y` = metres above sea level, `z` = minus metres north. Origin near the Chain Bridge (47.4979 N, 19.0402 E).
Positions reach 13 km, so the graphics chip never sees world coordinates: JS subtracts the origin of the view in double precision and
passes `uOrigin` (origin of the mesh minus origin of the view). In shaders, positions are relative to the camera.

Colours are linear in shaders; the building table and pictures are sRGB. Light is multiplied by the exposure before it reaches the shaders.

## One frame (`render/renderer.js`)

1. `Sky` gives the light for the hour and the weather; exposure follows like in a camera (`docs/AIR.md`).
2. Shadow maps: four around the camera (24, 90, 320, 1300 m; the far ones are refreshed now and then) and one of the city, 9 km wide, only while the eye is above the roofs (see "What keeps a frame cheap").
3. `prepare(g, r)` of every feature: own passes (probe, clouds, lamp maps, painting).
4. Surfaces into the G-buffer: `draw(g, view)` for things that stand still, then `drawMoving(g, view)` with one more target for motion.
5. Ambient occlusion at half resolution, light, sky, haze.
6. `drawAfter(g, view)`: transparent things, blended with premultiplied alpha over the lit picture; depth test on, depth write off.
7. Pencil look (hook), temporal anti-aliasing with upscaling, bloom, tone curve.
8. `drawOver(g, r)`: things drawn over the finished picture, because the temporal filter would wipe them out (rain, snow). The target has the size of the output and no depth buffer; use `toneMap` from `TONE`.

### Lending the canvas

`renderer.lend(W, H)` gives the canvas and the context to somebody else, who then draws straight to the screen (the town map, `ui/map_plate.js`): it frees all targets that follow the size of the window, those of the hidden parts, the shadow maps and
what the features give back in `giveBack(g)`, 49 MB at tier low on a large tablet, writes the number of bytes into `renderer.given` and gives the canvas W x H pixels. While `renderer.lent` is true `Game.frame` updates the parts but draws nothing, and the resolution control sleeps. `renderer.takeBack()` ends it: the next frame
makes everything again, as after a change of the window. A feature whose `init` runs meanwhile gets its `resize` then.

### G-buffer (write it with `writeSurface(s)` from `GBUFFER_OUT` in `core/glsl.js`)

| Target | Content |
|---|---|
| 0 rgba8 | albedo (square root of linear), ambient occlusion of the material |
| 1 rgb10_a2 | normal (octahedral), roughness, 1 = moves by itself |
| 2 rgba8 | metalness, `extra`, sky visibility, shading model (3 bits) with `bare` (5 bits) |
| 3 hdr | light given off (already multiplied by the exposure `uMisc.z`) |
| 4 rg16f | only in `drawMoving`: motion on the screen, `(now - before) * 0.5` of the clip positions without jitter; leave 1000 where the camera alone explains the motion |

`Surface` fields: `albedo normal rough metal ao sky glow model extra moving bare`. Shading models: standard, foliage (light passes through), glass, water,
toon, unlit (`glow` is the final colour), cloth. `extra`: for standard and glass the share of the direct sun that the relief of the surface itself keeps away, for toon the share that it takes (its tones are drawn already).
`bare`: share of lying snow and standing water that is kept away, 1 on rails and cleared pavements, about 0.6 in wheel tracks. Rain and snow need nothing else from a surface.

`sky` is the share of the sky that a surface sees (narrow street 0.3, roof 1), of that half or whole which its direction lets it see: a wall in the open has 1, not 0.5, because `skyIrradiance(n)` of the light pass knows the direction. The kit bakes
another number, the light of all directions over a face, and `openness()` in `world/models.js` turns it into this one. On the ground take it from `tSkyVis` as in `world/shaders.js`.

### Shared uniforms

`uniform Frame` (see `FRAME_FIELDS` in `core/glsl.js`): camera, sun, sky light, weather, season, night, paint map. Never add your own copy of these.
`uniform View`: `vVP`, `vOrigin` (w: 0 main picture, 1 shadow map, 2 reflection probe). Vertex shaders use `vVP`, so the same vertex code serves all three.

### View object given to `draw`

`{kind: 'main' | 'shadow' | 'probe', cascade, vp, origin, planes, eye, reach, least}`. `planes` are relative to `origin`; test boxes with `boxVisible(view.planes, ...)`. Cascade 4 is the map of the city; only that one has `least`, the size in metres below which a house is left out.
In shadow views use a program without colour output (`DEPTH_FS`), skip small things in cascades 2 and up and everything tiny in cascade 4.

## Adding a feature

A feature is a class in its own file with a `name`, listed in `web/src/features.js`:

```js
export class Trees {
  name = 'trees';                                 // reachable as g.trees
  constructor(g) { this.g = g; }
  async init(g) {}                                // load files, compile programs; the start screen waits for it
  update(g, dt) {}                                // once per frame, before drawing; set this.done = false while something near the camera is still loading
  prepare(g, r) {}  draw(g, view) {}  drawMoving(g, view) {}  drawAfter(g, view) {}  drawOver(g, r) {}
  resize(g, r) {}                                 // the size of the picture has changed: make what follows it
  giveBack(g) {}                                  // somebody else needs the canvas (the town map): free what resize() made; resize() comes again afterwards
}
```

A feature with the field `late` is not in the picture of the title. In a normal start its `init` runs when the title can be left: first those with `late = 1` (what stands in the street: trees, lamp posts, signs), then
those with `late = 2` (what moves, and what is far away). A wave takes its place among `g.features` when all of it is ready, and `g.whole` is true after the second one; with `?tool=1` everything is loaded at once. Others may not count on it before: ask `g.whole` or use `?.`.
Want regions? `g.city.onRegion(fn)` calls `fn` for the regions that are here already and for every new one.

`g` is the game: `g.gpu g.cam g.clock g.air g.weather g.season g.night g.windows g.time g.renderer g.sky g.city g.solid g.features g.tool`.

- `g.gpu.program(name, vs, fs, {defines, attribs})`: no `#version` line, no precision lines. `gpu.use(p)` returns the uniform locations. Programs compile in parallel at start; create all of them in `init`.
- Fixed texture units 8 to 15 are taken (`UNIT` in `core/gl.js`); use 0 to 7 for your own.
- State you must leave as you found it: depth test on with `gpu.depthTest(true)`, culling on, blending off, no vertex array bound.
- Depth is reversed where the browser allows it (`gpu.reversed`); never compare depth by hand, use `viewZ`, `NEARER`, `SKY_DEPTH`.
- Count your draws with `gpu.elements`, `gpu.arrays` or `gpu.stats`.
- `awake = true` on a feature: it is updated also while the world stands still behind a menu (`g.paused`). The others get two more updates with `dt = 0`, then none.
- Files: `getFile(url, read)` from `core/net.js` for text and pictures, `load(url)` for `.bin`. Both ask again after 0.5, 1.5 and 4 s, tell the page, and count the loaded bytes. Do not call `fetch` yourself (`tests/ui_logic.test.mjs` looks for it).
- Randomness: `rng(seed)` and `hash(...)` from `core/math.js`, so that the city is the same on every machine.
- Heavy work (meshes, decoding) belongs in a worker; the main thread may use about 3 ms per frame for uploads.
- A shader that uses the surface textures or the building table calls `setSamplers(gl, u)` once after it is compiled: two samplers of different types on one unit stop the browser from drawing.
- `ready(g)` is called once when all features have been through `init`: reach for other parts there, not in `init`.
- `static always = true` keeps a part running whatever `?parts=` says (the clouds, which the sky reads).
- Regions come and go: `g.city.listeners.push((r) => ...)` is called when a region is ready; check `g.city.regions.has(key)` to drop your own data.

## City data on the wire

Three kinds of files, all containers (`pipeline/container.py`, `core/container.js`): gzip, a JSON header, typed arrays by name.

| File | Loaded within | Holds |
|---|---|---|
| `city/index.json` | start | list of regions (size in bytes, first row in the building table), codes of ground classes, styles, roof materials, layout of the building table, looks of the ground |
| `city/r_<rx>_<rn>.bin` | 1200 to 2600 m, by tier | ground, walls, roofs, building table, visible sky |
| `city/n_<rx>_<rn>.bin` | 900 m | what is only seen near the camera: ground marks, street furniture, fences, wires, signs (`docs/STREET.md`) |

`pack.py` joins the parts that the scripts `pack_<part>.py` leave in `BUILD/pack/<part>/r_<rx>_<rn>.npz` and writes them to `BUILD/web2/city`, where `tools/serve.mjs` finds them. `pack.py near` renews only the near files.
Array names must be unique; an array called `tiles` goes into the header as `meta.<part>`.

**Fewer bytes.** `container.write` takes a filter for each array, and `core/container.js` undoes it. The arrays that arrive are the same as without a filter.

| Filter | For | What is stored |
|---|---|---|
| `delta`, `steps` | records of k 16-bit numbers | differences to the record before, column by column, low bytes first; `steps` puts the sign into the lowest bit |
| `walk` | corner numbers of triangles, when the corners are numbered in the order of their first use (`meshcode.order` arranges that) | how far each lies below the next new number; 0 means a new corner |
| `places` | corners whose first three columns are x, z, y | every different place once, then which place each corner has, then the other columns |
| `field` | square maps of bytes | whole steps of a given size, each as the difference to what the neighbours above and to the left let expect |
| `Mesh` | corners and triangles of the ground, the roofs and the landmarks together | a walk along the open edges of the part that is known (`meshcode.encode`): about 3 bits for each triangle instead of 12 |

A `Mesh` can leave its normals out. The reader computes them from the triangles (`container.normals`), and the file holds only differences that would be seen. This matters because one version of a
page on claude.ai holds at most 256 MiB (refused above that on 26 December). Of the bytes of a region a third were lists of triangles and a seventh were normals. With both changes, with a
better gzip writer (libdeflate) and with a coarser ground under lawns and woods (`EASE` in `pack_ground.py`) the files of the regions are about 0.55 of what they were. Reading one takes 5 to 20 ms in a worker.

`meshcode.order` also sorts the triangles so that each shares an edge with the one before, where it can. The files of the regions became a third smaller this way, those of the landmarks half as large.

Units: `x`, `z` in 2 cm from the centre of the region (`z` points south), `y` in cm above sea level. Tiles: a region has 4 x 4 tiles of 256 m, index `4 * j + i`, `i` to the east, `j` to the north.

| Array | Record | Made by |
|---|---|---|
| `gv`, `gi` | ground vertices, 6 x 16 bits: x, z, y, normal (two signed bytes: east, south; of the terrain over 8 m, but of the faces where these are level: `upright()`), class + kind << 8, parameter; corners as u16 within the tile | `pack_ground.py` |
| `wl` | walls, 9 x 16 bits: x0, z0, x1, z1, bottom, top, building, kind + flags, slope of the ground (see "Doors on slopes"); the worker turns each, or each part of a long one, into 32 bytes of a table that the wall shader reads (`world/facade/layout.js`) | `pack_buildings.py` |
| `rv`, `ri` | roof vertices (x, z, y, normal, building, kind + material) and corners | `pack_buildings.py` |
| `bt` | building table, 64 bytes each, layout in `pipeline/facade_table.py`. In shaders `building(i, k)` reads texel `k` (0..3) of an entry. The building of a wall or roof is an index in its region | `pack_buildings.py` |
| `dw`, `dc`, `bp` | designed houses (`world/facade/designed.js`): which walls have fields of their own, those fields (piece and second colour of each window axis and storey, pieces over two axes, long balconies), and the looks of single sides. Every region has them, also when empty; files that were packed before 2 January 2027 lack them and stop the loader, so after a change here all regions are packed again | `pack_buildings.py` |
| `sf` | shop fronts and mapped doors, 3 x 16 bits: wall, axes, trade + flags (see "Shops and doors") | `pack_shops.py` |
| `sky` | share of visible sky, 256 x 256 cells of 4 m, row 0 in the north | `pack_sky.py` |
| `mv`, `mi` | ground marks (near file), 5 x 16 bits: x, z, u, v, kind + flags << 8 | `pack_marks.py` |
| `pp`, `pa` | copies of props in the street and on roofs (near file), 8 x 16 bits, described in `world/props.js` | `pack_props.py`, `pack_attic.py` |
| `nm`, `nc` | signs with lettering (near file), 14 x 16 bits, described in `pack_names.py`; checksum of the words they were made with | `pack_names.py` |

`r.solid.{ground, walls, roofs}` of a loaded region keep the corners for the collision world and for others that need edges. Ground and roofs: `vb` (ArrayBuffer), `ib` (16 bits), `tiles` (first corner in `ib`, how many, number to add to each: `world/short_list.js`), `stride` in bytes (12, 16).
Walls: `table` and `tiles`; read them with `eachWall()` of `world/facade/layout.js`. They are drawn without any buffer, the vertex shader makes six corners from each entry, which takes a quarter of the memory of corners and lists.

Kinds of ground faces (high byte of the class word): bits 0 and 1 say surface (0), vertical face (1: kerbs, quay walls, sides and pillars of bridges) or underside (2); bit 2 says that the face belongs to a bridge.
The parameter of a surface is the number of its look + direction << 8; that of a vertical face is the height above its foot in cm.

**Looks.** `pipeline/ground_look.py` turns the class of a surface and its `surface` in OpenStreetMap into one of about 40 looks: which texture layer, which tint, how large, how rough, which joints. `index.json` brings the table to the shader. New looks go to the end of the table.

**Famous squares.** The map does not know their paving. `pipeline/squares.py` lists the squares whose paving was seen on photographs (which ones is written there): an outline, a frame (origin and front, like a landmark) and the look that the paved ground inside takes. `pack_ground.py` cuts the outlines into the mesh, `pack_albedo.py` paints the average colour for the distance. The pattern itself is a function in metres in `web/src/world/paving.js`, computed for each pixel from bands, rings, discs and slabs; it mixes cut stone (granite texture) with setts and needs no texture and no triangles of its own. The drawing gets its lines from the change of colour, so it shows the pattern too. A new square: a line in `SQUARES`, a look with the average colour beside the others in `ground_look.py`, a function and a line in `PATTERN` in `paving.js`, then `pack_ground.py`, `pack.py base` and `pack_albedo.py`.

**Marks.** `world/marks.js` draws everything flat (paint, flush rails, sleepers, manholes, gratings, patches) from above into three nested maps round the camera, 2.5, 10 and 40 cm per texel at tier high. The ground shader reads one of them. So thin lines cost no triangles in the picture and are filtered like a texture.
The stones on top of the kerbs, pale and 16 cm wide, are drawn into the same maps (`world/kerbstones.js`): the kerbs are vertical faces in the mesh of the ground (their triangles come first in every tile, `kerbs` in the tile), and from above each face is spread into a strip on the side of the pavement. That needs no data, and one can tell the pavement from the asphalt from both sides.

**Steep ground and quays.** The terrain has no vertical faces; what the map calls paved may therefore lie on a slope that nobody could pave. `pipeline/ground_slopes.py` finds such ground (steeper than 0.45): beside the Danube and above 0.9 it becomes stone in courses (look `masonry`), elsewhere grass, beside railways scrub. In the inner city the banks of the Danube are walls: `ground_slopes.Quays.height()` lifts the land at the edge of the water to the height of the quay. `Surface` and `pack_ground.py` use it; whatever stands on the ground must ask `Surface`. Test: `tests/ground_slopes_test.py`. `pipeline/pack_ground_check.py` walks over the packed ground of the whole city and names the worst places: steep paving, steps without a face, doors far from the pavement. Under woods and scrub steeper than about 35 degrees the ground shader shows bare rock (`cliff()` in `ground.js`), as on the river side of Gellert hill; there is no such thing in the data. Where a lawn is steeper than about 55 degrees (the side of a wall that the map does not know), `ground.js` draws rock in place of grass (`cliff()`).

**Walls of the quays.** Most walls between the lower road of a quay and the street, tram or promenade above it are missing on the map, and the terrain made a bank 3 m wide of each, whose foot lay on the lane. `pipeline/bank_walls.py` (`BankWalls`, which wraps `Quays`; `pack_ground.py` and `Surface` use it) looks for banks on a grid of 0.5 m: where a street whose name ends in "rakpart" runs on one of the two levels the bank becomes a wall, at the edge of the lower roadway; where a way or stairs climb the bank it stays. Away from the quays a bank stays too, but a roadway keeps its level over its whole width. Both edges of a wall are lines of the mesh, 24 cm apart, and the face between them has the look `masonry` and its own normal. Test: `tests/bank_walls_test.py`.

**Altitudes near streets and bridges.** The terrain is a grid of 8 m. Where a ramp climbs beside an embankment, a street dives under a bridge or a slope is uneven, that is too coarse. `BUILD/terrain_strips.pkl` holds exact heights along those ways and their pavements, and `packlib.Terrain.height()` blends them in. Always ask that function, never the grid.
`terrain_level.py` then takes pits and humps out of the streets (closed hollows and mounds of the terrain that touch paved ground and that no wall, stair or bridge explains; stairs that lead down to the metro explain a hollow, never a mound). What it adds (`BUILD/terrain_level.npz`) comes after the strips in `Terrain.height()`.
`terrain_paved.py` runs next and makes the pavements, quays and squares beside the ways even (`BUILD/terrain_paved.npz`; how: `docs/sources/terrain.md`, point 11). Only the levelled places of landmarks come after it in `Terrain.height()`. Run both first, before anything is packed.
Bridges have heights of their own (`decks.py`, `pillars.py`), kept every 2 m. Ways that part from each other at a common node share one surface until there is room between them; ways that only pass each other have their own heights. Where a bridge has two floors over one place (stairs that turn back under themselves, a round ramp that dives under its bridge), or two ways beside each other at different heights, `storeys.py` divides it into bridges of their own (`of` in `decks.pkl` is the same for all parts), each with its outline, surfaces and railings. A model of a bridge can leave some of its ways to the city (`leaves=`, `docs/LANDMARK_KIT.md`). A footbridge that ends in the Danube is the gangway to a landing stage and slopes down to one metre above the water. A bridge of the map that lies to more than 85 % where a landmark has cut the ground open (`cut` of its model) is not made at all: the model has its own floor, stairs and railings there. Where the tracks leave the raised bed of a tram, `kerbs.py` lets it run out over 3 m. `pipeline/surface.py` gives the altitude on the ground or on a deck.

## Facades (`world/facade/`, roofs in `world/shaders.js`)

How a wall is divided and how a piece is made stands in `docs/FACADE_PIECES.md`. This is the side of the engine.

| File | Holds |
|---|---|
| `layout.js` | runs in the region worker: axes and storeys, the piece of each field, the vertex array of the walls, kinds of corners, metres along the house, lamps for the light of shop windows |
| `near_mesh.js`, `near.js` | real geometry near the camera, in blocks of 32 m |
| `glsl.js` | the shader of all walls and that of the near mesh |
| `surfaces.js` | the row of the building table unpacked (`House`), the skin of a wall with its dirt, joinery, iron, signs, cloth, graffiti, party walls |
| `bands.js`, `profiles.js` | cut stone, corner stones, frieze, cornice, cellar windows as relief; profiles of mouldings for shader and mesh |
| `rooms.js`, `shutters.js` | glass, curtains, blinds, rooms of flats and stairs, lamps; roller shutters in front of the joinery |
| `trades.js`, `outfits.js` | the numbers of the trades; how the shops of each trade are furnished, their hours, light and colours. Words and numbers only, no code |
| `furnish.js`, `room_sheet.js` | the room behind a shop window: the table for the shader and the shader; the sheet with the pictures of the things, loaded after the first view |
| `stains.js` | noise for the dirt and the picture with the tags, both made at the start, nothing is loaded |
| `pieces.js` | the relief pictures of the pieces and their openings |
| `../roof_mesh.js`, `../shaders.js` | corners of the roofs with the height of ridge and eave of their face; shader of the roofs |

**Three distances, one look.** All three take colours and surfaces from the same functions, so the change is hard to see.

| Distance | Walls | In front of them |
|---|---|---|
| 20 to 50 m by tier (`REACH` in `near.js`) | wall shader with real holes (program `CUT`; the texture `tNear` says in which blocks) | level 0: joinery, ornament, brackets, dentils, a sheet for each shutter |
| up to `near` of the tier (90 to 240 m) | wall shader: windows lie behind the wall (the ray goes on to their plane or to the side of the hole) | level 1: hoods, balconies, cornices, courses, galleries |
| beyond | wall shader alone: bands, brackets, slabs and their shadows are drawn into it | nothing |

**Fields of a house** (64 bytes, `pipeline/facade_table.py`) and what the shader does with them:

| Field | Meaning here |
|---|---|
| `wall`, `plaster`; `base`, `baseMat` | colour and surface of the wall and of the ground floor. Colour of the house times (texture / its mean). `plaster_weathered`: only the plaster takes the colour, the bare brick keeps its own |
| `trim`, `frame` | ornament and joinery. Soot makes the trim much darker on half of the neglected houses; some tenants have other windows |
| `dirt` 0 to 1 | soot below ledges and in hollows, streaks, mended patches, splashes at the foot, damp; from 0.55 on cracks and fallen plaster: large patches on 12 % of these houses, small ones on the others, none on slabs and new houses. More graffiti |
| `rustic` | ground floor: 1 lying joints, 2 blocks with bevels, 3 cushions; 4 = lines of cut stone over the whole front; + 8 = such lines above the ground floor as well (`lined` in the shader). On 30 % of the taller houses 1 to 3 go on over the first floor |
| `quoins`, `courses`, `corniceKind`, `cornice`, `parapet`, `plinth` | corner stones (1 with joints, 2 plain), bits of string courses, profile and height of the cornice, wall above it (1 balusters, 2 solid, 3 curved gable, 4 panel), height of the base; cellar windows in it from 0.55 m on |
| `flags` | 1 shops, 2 galleries in the courtyard, 16 garage doors on the whole ground floor |
| `shop`, `shopB`, `shut` | the shop front of the house, a second one for some of its shops, the piece of a shop that is closed for good (0 = none) |
| `glass` | 0 clear, k = coated glass number k |
| `curtain`, `lit`, `use` | share of windows with a curtain, share lit in the evening, colour of the lamps |
| `awning` | colour of the awnings of the shops; the table of fronts says which shops have one |
| `seed` | everything that is left to chance: shutters, blinds, tags, joints of panels (45 % of the blocks are insulated and show none), colour of iron and doors, pattern of the forged railings (`forged()` in `railings.js`) |

**Shops and doors.** Which window axes of a ground floor belong to which shop is decided once, in `pipeline/pack_shops.py`, and written into the region files as the array `sf`, three numbers of 16 bits for each front, sorted by wall and axis:

| Number | Content |
|---|---|
| 1 | wall of the region (row of `wl`) |
| 2 | first axis, then the number of axes less one (1 to 8 axes), a byte each |
| 3 | trade (place in the list of `trades.js`), then flags (`FRONT` in `layout.js`), a byte each: 1 closed for good, 2 the second shop front of the house, 4 awning, 8 a door and no shop window, 16 a shop of the old kind (étkezde, söröző, presszó) |

`readFronts()` in `layout.js` reads it and `choose()` sets the pieces: `shop`, `shopB` or `shut` in the axes of a shop, `door` in those of a door, windows elsewhere. A house of which the table has no door gets one by rule (`gateAxis()`). `near_mesh.js` hangs the
awnings, `shopLamps()` lights the pavement, and `names_walls.mjs` tells `pack_names.py` the same fronts, so a sign always hangs over its own front. Nothing about shops is chosen by chance in the browser. For the shaders each axis of a front has a number
(`frontNumber()`: trade, how many-th axis of its front, width of the front, old kind, number of the front in its house). It stands in two more rows behind the fields of the wall, and in the near mesh in place of the seed of the field. `tenantOf()` in `surfaces.js`
takes `trade`, `nth`, `wide`, `old` and `tenant` of `House` from it; the tenant chooses the paint of the frames and everything of the room behind them that is left to chance (next paragraph). By day no open shop has its shutter down.

How `pack_shops.py` decides, wall by wall: first the places with fronts of their own (`places_own.json`, see `STREET.md`), then the doors that the map knows, and those of hotels, theatres, museums and the like, whose name hangs over the door and not over a shop window. Then the shops of the map, each as wide as its kind and its neighbours
allow, side by side in their true order with the smallest sum of shifts (`place()`): up to 1.5 m a shift costs nothing worth mentioning, beyond that it soon costs more than having no window, so nothing is moved farther than about 3 m, and a shop for which there is
no room has only its sign, at its true place. Then invented shops fill the free axes of shopping streets up to the share of the house, with a word of `names_rules.py` and a trade that fits the word. No word stands twice within 70 m, and none that stands in the name of a real shop there (`said()`: no invented "ÉTKEZDE" beside Kádár étkezde). Three lists share the streets (`inventions()` in `pack_names.py`): `VISITORS` within the blocks of Váci utca and the Castle, `FINE` along the best-known streets (`FINE_STREETS`: Andrássy út, Király utca, Ráday utca, the ring and others; no
glazier, solarium or second-hand shop there, and more empty windows instead), `UNMAPPED` everywhere else. Houses that belong to one hotel, theatre, school or office of the
state get none. `python shops_check.py` measures the distance of each sign from its true place, and counts signs that cover each other or a door.

How a name looks (`names_rules.py`): each kind of shop has its forms, typefaces and colours, `KNOWN` holds chains with colours of their own, and `NAME_ALONE` fashion houses and chains whose name stands alone in single letters, without a word like DIVATÁRU below it.

Where a name hangs (`pack_names.py`): on the board of the shop front; over the door of a hotel, theatre or museum on the front of the roof over that door, else on the wall between the arch and the first floor. `Wall.strip()` finds the flat strip that is
left there: `relief()` reads from the meshes of the pieces how far cornices, keystones and the consoles of balconies stand out. Letters hang only on a flat wall and take the one of their two colours that stands out from it; in front of a keystone the
name is a board, and where nothing is free it is an awning over the door. On landmark models `names_landmarks.py` looks for a flat place in the same way.

**Rooms behind shop windows.** `House.trade` says what kind of shop it is (`trades.js`), `House.old` whether it is one of the old kind (étkezde, söröző, presszó), `House.nth` and `House.wide` which field of how many of the shop this one is, so that the
room goes on behind all its windows. `outfits.js` gives each trade one to three rooms; the trades from `OWN` on belong to single places and have one, whose things may stand in a fixed order (`inOrder`) and not by chance. A room is a box with walls, floor and lamps, and in it stand flat pictures at true distances: letters, menus and stickers on the glass (0 m), the display (0.4 m), a first row of
furniture and people with lamps above it (1.1 to 2.2 m), a second row (2.4 to 4 m), shelves and pictures on the walls (3.4 to 6 m). They move against each other when one walks by. A row is divided into cells; the number of the shop and of the
cell choose which thing stands there, how far from the middle of its cell, whether it is mirrored and which paints it has, so nothing repeats in a rhythm.
The things are 166 small models (`pipeline/rooms/fronts.py`, `middles.py`, `backs.py`, `lamps.py`, those of single places in `own.py`) and drawings (`glass.py`), drawn by a small path tracer of our own (`tracer.cpp`) in even light from the side of the street, so the shader can light them itself. Many hold no
colours but the shares of three paints (`paint=True`): the red armchair and the green one are one picture. `python pack_rooms.py` draws them (each is kept in the build folder until its model changes) and packs them on two sheets, `data/rooms/high.webp` for the tiers
medium to ultra and `low.webp` for low, with `things.json`; it takes about 25 minutes of three cores from nothing. A new thing is a function in one of these files, its name goes into `outfits.js`. `node tools/rooms.mjs out.png` shows all rooms side by side, by day and by night.
Things with letters are never mirrored: `pack_rooms.py` notes in `things.json` on which ones something is written.
What a shop sells comes from its tags in the map; where they contradict its name, the name counts (`NAMED` in `objects_places.py`: a "Nemzeti Dohánybolt" with the tag of a grocery is a tobacconist). The list is short on purpose and changes 87 of 25,799 places. Five kinds exist only so that the window fits the name: escape rooms (22 in the map: foil over the glass, no treadmills),
coffee and tea to take home (24), chocolate and sweets (25: boxes and pralines, no tables), porcelain (14) and cloth with sewing things (57).
Hours (`openNow()`), the share of shops with a shutter and the light that stays on at night belong to the trade; after closing half of the shops leave a lamp on, the others hardly any light. By day the lamps are shown a few times brighter than they are (`DAY_LAMP` in
`furnish.js`), else one would not see against the street that there is a room. Where a pixel covers 8 to 16 cm (from about 50 m) the room fades into one colour, `shopMean()`; `node tools/rooms.mjs out.png --mean yes` compares the two for every room. `?trade=bar,old_restaurant` in the address makes every shop one of these. Until the sheet is there the rooms are empty.

**Doors on slopes.** The storeys of a house are level, but its doors and shops stand on the ground before them. `pack_buildings.py` writes into the ninth number of a wall how high the ground lies at its two ends against floor 0
(two signed bytes, 10 cm; 0 where it is less than 25 cm, as at two of three walls on a street). For such walls `lift()` in `layout.js` appends two rows to the pieces of the storeys: how far each axis is moved, and which piece stands there. A shop
keeps one height for all its axes. Windows in the earth or behind a moved door are left out, and a bit in the vertex tells the shader to look. `near_mesh.js`, the lamps of the shop windows and `names_walls.mjs` (so the signs too)
ask the same rows through `atGround()`.

**Roofs without walls** (`building=roof` of the map: stops, filling stations, markets) get posts from `roof_posts.py`; `pack_buildings.py` adds them as narrow walls of a kind of their own (`KIND.post`), so the game stops at them without further work.
Without a height in the map such a roof is 4.6 m high, and 3.0 m when it covers less than 60 m2 (`canopy()` in `buildings_height.py`). What the map draws for the shelter of a stop is no building, whether it calls it a roof or a house (`building=yes`, which gave a shed with four walls), if it is small or narrow: the ready-made shelter stands there instead (`stop_shelters()` in `buildings_geom.py`). Where the map has only such a house and no stop beside it, `objects_shelters.py` puts the ready-made shelters into its outline, one for every 8.1 m; under a large one the ready-made shelter goes (`under_roofs()` in `pack_props.py`).

**Colour does not change with the distance.** All dirt is noise with a fixed mean. Thresholds (holes in the plaster, moss) turn into `above(t)`, the share of the noise above the threshold, when a pixel is large; joints and bars
turn into width / distance (`line()`); surface textures fade to their mean between 6 and 11 cm per pixel. New dirt must follow this rule, or walls get darker as one walks away.

**Shadows.** Shadow maps show what is geometry; smaller relief throws its shadow in the shader. `s.extra` is the share of a pixel in such a shadow. `reliefShadow()` walks through the relief of a piece towards the sun in up to
seven steps that grow with the distance, but one coarse read tells most pixels that nothing stands there. `under()` gives the shadow of ledges that run along the wall.
Without sun the same ledges show as well: `roofed()` in `bands.js` takes from the wall the light of the sky that a strip or cornice covers, and the openness of the pieces is raised to the power `LEDGE.steep`, because in a street the light comes from
steeply above. `sooty()` in `surfaces.js` blackens hoods, strips and cornices of houses with much `dirt`, as on photographs: there they have 0.15 to 0.6 of the light of the wall.

**Texture units** 0 sky visibility, 1 pieces of the fields, 2 blocks with holes, 3 openings, 4 noise, 5 tags, 6 things in shops, 7 how shops are furnished, 8 and 9 surfaces, 10 and 11 relief, 12 building table. Reads for a plain wall: 2 of the piece, 1 to 3 for shadows,
1 for shelter, 1 noise, 1 surface (2 where a pixel is smaller than 2 cm), 1 sky; 2 more where brick shows. At flat angles the surface is read a little too blurred (`gentle()`), which saves up to three quarters of the samples.

**Cost**, software renderer, processor time of all threads, against the main line without this work (both measured on 23 December 2026 on a machine with a load of about 60 on 4 cores):

| Measured | Before | Now |
|---|---|---|
| whole picture 800x450, October 6 Street | 985 ms | 1062 ms |
| whole picture, József Attila Street | 995 ms | 1000 ms |
| whole picture, Fő Street | 1077 ms | 1000 ms |
| only the pass of the walls, 800x500, four views of a test street | 211, 251, 227, 280 ms | 383, 429, 423, 424 ms |

The wall pass alone is 1.5 to 1.9 times as dear, the whole picture 0.93 to 1.08 times, which is within the noise of the measurement (about 8 %). There are no figures from a graphics card. Memory: 4 MB more textures (noise, tags), 5 to 6 MB more corners in the real city.

**Where the time of the wall pass goes.** Each part was switched off alone (26 December 2026, software renderer, processor time of all threads for the whole pass that fills the G-buffer, 800x500, the real city, the better of two rounds, noise
about 25 ms). The three views are October 6 Street, Teréz Boulevard and a single front from 15 m.

| Switched off | October 6 Street | Teréz Boulevard | One front |
|---|---|---|---|
| nothing | 458 ms | 360 ms | 278 ms |
| all shading of the walls (one flat colour) | 288 | 205 | 130 |
| both reads of the surface texture in `skin()` | 340 | 243 | 210 |
| all pieces (windows, doors, shops) | 345 | 283 | 270 |
| anisotropic reads of the pieces (`textureLod` instead) | 378 | 320 | 208 |
| relief shadow | 418 | 370 | 358 |

String courses, cornice, window bars, shutters, rooms behind the glass, noise, graffiti, sky visibility and plinth lie within the noise, one by one. So the surface texture is the dearest single part: 45 to 75 % of all shading of the walls.
`skin()` therefore reads the slope of the surface only where a pixel is smaller than `GRAINS` = 2 cm. Measured against the state before (second series): October 6 Street 425 -> 393 ms, Teréz Boulevard 360 -> 295 ms, the single front 230 -> 233 ms, because it is near.
The pictures differ by 0.45, 0.29 and 0.04 of 255 in the mean, and by more than 16 of 255 in 0.47, 0.16 and 0.00 % of the pixels.

**Mean colour of a wall** (linear, green, a piece of 12 x 8 m of six different houses), measured from 20, 45, 120 and 300 m: panel block 0.632, 0.630, 0.632, 0.634; eclectic 0.535, 0.538, 0.546, 0.541; Secession 0.325, 0.328, 0.342, 0.342;
1930s 0.337, 0.335, 0.338, 0.345; neglected eclectic 0.409, 0.409, 0.411, 0.409; villa (with a strip of roof) 0.279, 0.281, 0.276, 0.262. The largest drift is 6 %.

**Mixed fields.** Some pieces have a twin (`MIXED` in `pieces.js`): loggias of panel blocks are partly glazed by the tenants. `layout.js` mixes both at random, 25 to 75 % by house.

**Blank walls.** Slab blocks and new houses have end walls like their fronts; all other blank walls are party walls (`partyWall()`): grey plaster or brick, marks of chimneys and of the house that is gone.

**Roofs.** `COVER` in `shaders.js` gives each covering up to three surfaces and their share of the roofs. Dust, lichen, moss and replaced tiles lie on top. `ROOF_AFAR` is the mean of all this for the boxes of `far.js`; it has to change
together with the shader.

## The distance (`world/far.js`)

`web/data/far/far.bin` (`pack_far.py`): every building of the area as one to six boxes with a flat, gabled or hipped roof (16 bytes each, read from a texture by the vertex shader, one multi-draw),
the terrain on a 16 m grid and the hills around on a 240 m grid. `far.bin` has only the boxes that the flight behind the title can show (`title_distance()` in `pack_far.py` knows the flight of `ui/title_view.js`; `tests/far_title.test.mjs` fails when they no longer agree) and the heights on every fourth
point of the grid, with fine ones where the title is near; `rest.bin` has the other boxes and all heights, and comes later (`FarRest`). `ground.webp` (16 m per pixel, all; first `ground_first.webp` with half the size) and `g_<rx>_<rn>.webp` (4 m per pixel, one for each region, loaded within 4 km) hold the colour of the ground; alpha 0 is water,
above that the height of the tree canopy (`pack_albedo.py`; the colours of the classes stand in its table `ALBEDO`, and the near ground must agree with them on average).
A region is drawn by `Far` as long as `g.city.regions.get(key)?.state !== 'ready'`. `g.far.heightAt(x, z)` knows the height of the ground everywhere.

## Reflections (`render/reflect.js`)

What a smooth surface shows is looked up by `environment(...)` in the light pass: the last picture, marched through the depth buffer (roughness below 0.36), then the probe (a cube picture of the
surroundings, one side renewed in each frame; features see it as a view of kind `'probe'`), then a rough skyline. A feature has to do nothing but write a low roughness. `water(s, p, px)` from `render/water.js` makes the surface of the river.

## Light at night (`world/lamps.js`, `world/lampmap.js`)

`web/data/far/lamps.bin` (`pack_lamps.py`) holds every street lamp; it comes after the title (`LampList`). At night the region worker turns the lamps of a region into a map of the light on the ground and on walls (512 x 512 cells of 2 m, houses throw shadows),
and `lampOn(surface, ...)` adds it in the light pass (`lampLight(world, normal)` for things that are lit elsewhere, such as wires), so that thousands of lamps cost two texture reads. From afar every lamp is a point of light. The posts themselves are drawn by the street furniture.
Moving lights (headlights, trams) and special lamps: `g.lights` in `render/lights.js`.

Open shops light the pavement before them (`shopLamps()` in `layout.js`), closed ones do not. The worker asks `facade/hours.js` which shop is open; it draws the same lots as `openNow()` in the shader, so the light goes out before the same windows
(`tests/hours.test.mjs` compares the two). `lamps.js` asks for the map of a region again when the half hour has changed, and keeps the old map until the new one has come.

How much light a lamp sends out is decided in `pack_lamps.py`: `LUMEN` by its kind, the three lanterns of a large candelabra as one light with the lumens of all, twice as much for lamps that light a crossing with signals.
A lamp that is not on the map is added by hand in `objects_by_hand.py` (`ARENA_LAMPS`, `BASILICA_MASTS`), so that it gets both its post and its light. The masts before the Basilica are a kind of their own (`ornate_mast`, model `lamp_mast_ornate`): dark iron with a bent arm and a hanging lantern.

Wet streets show long streaks under the lamps (`world/streaks.js`). The map knows how much light arrives but not from where, so the twelve nearest lamps that the eye can see (three rays per frame ask the solid world) go to the
light pass as places, and wet level ground gets one highlight for each. Nothing of this runs on dry streets or by day.

## Landmark meshes

One container per landmark in `web/data/landmarks/`, made by Python scripts in `pipeline/landmarks/` with the kit in `pipeline/kit/`. Format, materials and levels of detail are described in `docs/LANDMARK_KIT.md`.
`pack_landmarks.py` turns them into what the game loads, `sights/`: `far.bin` with the list of all models (places, materials) and the coarse level of each, loaded at the start; `index.json`, the same list for tools and tests; `<name>.bin` with level 1 and the collision mesh, loaded within 1100 m;
`<name>_0.bin` with level 0, loaded shortly before it is needed.

## Solid world (`world/collide.js`, `g.solid.world`)

`down(x, z, y, out)`, `ray(o, d, far, out)`, `sphere(p, r, callback)`; one `Chunk` of triangles per city tile within 180 m of the player. Other features add their own chunks
(`g.solid.world.add('landmark:parliament', new Chunk(tri, surf))`). The mesh of a landmark is made when the player is 160 m from it, 1.2 ms in each frame (`Chunk.slices`); at once when he
is already inside the circle round it.

## Shared state and messages

`g.mode`: `'title'`, `'play'` (skating, the city starts as a drawing) or `'explore'` (walk or fly through the finished city).

Change it with `g.setMode(mode)`. `g.pause(true)` stops the world (menu, map, photo), `g.pause(false)` lets it go on. While it stands still nothing is drawn after 24 frames:
call `g.redraw()` when something in the picture has changed.

`g.settings` (`core/settings.js`): `get(key)`, `set(key, value)`, message `setting`. Keys: `quality resolution fov look invert tricks motion text rate thrift` (values in `CHOICES`; `thrift` 0, 1, 2 are the steps down after the browser took the picture away, see "Tablets and phones").
Ready answers: `g.settings.calm` less motion is wanted (setting or system): no shaking, no wide field of view; `g.settings.fov` the field of view in radians;
`g.settings.tier` the quality in use. `g.guess` is the quality that suits the graphics chip. `g.settings.thrift` is how much memory the game saves: 0 nothing, 1 some, 2 all it can.
It goes up by one step after the browser has taken the picture away, before the parts of the game are made, and the player can change it.

`g.player` (written by the skating physics in `game/skate.js`, read by character, camera, sound, painting, enemies):

| Field | Meaning |
|---|---|
| `pos` | world position of the wheels, middle between the skates |
| `vel` | velocity, m/s |
| `heading` | direction of travel, radians, 0 north, clockwise seen from above (like `cam.yaw`) |
| `facing` | direction the body looks (differs from `heading` when riding backwards or on an edge); without the turn of the flight, which is in `spin`: seen from outside he looks along `facing + spin` |
| `up` | up vector of the body: ground normal when riding, wall normal mixed in when wall riding |
| `lean` | sideways lean into the curve, radians, positive to the right |
| `crouch` | 0 standing .. 1 deep crouch |
| `state` | `'ride' 'air' 'grind' 'wall' 'manual' 'bail'` |
| `glide` | 0..1: cords spread in a long fall |
| `stride` | `{phase, strength}`: skating steps, phase 0..1 for left and right push, strength 0 rolling .. 1 sprint |
| `spin`, `flip` | turns made in the air, radians |
| `trick` | null or `{name, group: 'grab' 'grind' 'spin' 'flip' 'wall' 'manual', t}` with `t` = seconds since it started; `side` -1 or 1: which hand grabs, to which side he turns on an edge |
| `grind` | null or `{kind, along, surf}`: name of the grind, direction of the edge |
| `surf` | code of the surface under the wheels (`SURF` in `world/collide.js` + ground class) |
| `airTime`, `height` | seconds in the air, metres above the ground |

`g.input` (`core/input.js`): `move` [x, y] in -1..1, `look` [dx, dy] radians since the last frame, buttons as `{down, pressed, released}`: `jump grab grind trick brake sprint camera reset map pause fly up down interact`.

Messages (`g.emit(name, data)`, `g.on(name, fn)`):

| Message | Data | Sent by |
|---|---|---|
| `jump` | `{power}` 0..1 | skate |
| `land` | `{speed, impact, height, clean, surf}`: `speed` along the ground, `impact` speed into the ground, both m/s; `height` metres fallen; `clean` 0 (sideways) .. 1 (perfect) | skate |
| `grindStart`, `grindEnd` | `{kind, surf}`, `{along}` metres | skate |
| `wallStart`, `wallEnd` | `{surf}`, `{along}` metres | skate |
| `trick` | `{name, group, base}`: a move is finished; `base` = points before multipliers | skate |
| `bail` | `{speed, why}` | skate |
| `splash` | `{pos}` fell into water | skate |
| `combo` | `{points, mult, count, name}` after each move that counts | score |
| `comboEnd` | `{points, count, size, clean, pos}`; `size` 0..1 sets how much is painted; not sent for a combo lost by a fall, that is `comboLost {points}` | score |
| `paint`, `erase` | `{pos, radius}` | paint |
| `mission` | `{id, what: 'offer' 'start' 'step' 'done' 'failed'}` | missions |
| `district` | `{index, what: 'enter' 'task' 'real' 'shown'}`; `shown`: the picture from above is over | districts |
| `pot` | `{what: 'full' 'poured', pos, radius}`: the pot of paint, see docs/GAME.md | score |
| `save` | `{what: 'cleared'}`: everything starts from the beginning | save |
| `enemy` | `{pos, what: 'coming' 'hit' 'turned' 'gone'}`; `gone` also has `beaten` | enemy |
| `enemyMove` | `{pos, what}` for sound and picture: `out notice angry warn sweep slap flood wipe fling stagger slipped dodged extra delight dance` | enemy |
| `knock` | `{push: [x, y, z], why, hard}`: something has hit the player. `push` changes his velocity (m/s); `hard`: he falls. `game/enemy_touch.js` answers it, skating need not | enemy |
| `glass`, `pickup` | `{pos}`, `{pos, what}` | skate, missions |
| `ui` | `{what: 'click' 'open' 'back' 'resume' 'map' 'photo' 'pause'}` for the sounds of the interface | ui |
| `mode` | `{mode}` | loop |
| `pause` | `{on}`: the world stops or goes on | loop |
| `setting` | `{key, value}` | settings |

### Parts of the game and what they offer each other

| Object | File | Offers |
|---|---|---|
| `g.skate` | `game/skate.js` | writes `g.player`; `place(x, z, yaw, y)` puts Pamacs on the highest ground below `y` (default: the street) at rest; `hold(true)` takes the control away (shots, menus); `simple` true: one key does the fitting trick and he lands by himself |
| `g.chase` | `game/chase.js` | camera while skating; `shot({from, look, time})` shows something for a moment, any key ends it; `kick(strength)` |
| `g.edges` | `world/edges.js` | lines one can slide on: `add(key, list)`, `remove(key)`, `near(p, r, fn)`; an edge is `{a, b, kind}` with kind `kerb rail bench ledge quay wire roof track` |
| `g.score` | `game/score.js` | `points`, `combo` null or `{points, mult, moves, left}`, `best` |
| `g.paint` | `game/paint.js` | `splat(x, z, radius)`, `erase(x, z, radius)`, `at(x, z)` 0 pencil .. 1 real, `share` of the city that is painted, `wave(inside(x, z), x, z, speed)` paints an area as a growing ring |
| `g.districts` | `game/districts.js` | `list` of 13 `{roman, name, color, rings, center, area, tasks: [ids], done, real}`, `at(x, z)` index or -1, `count` of finished ones |
| `g.missions` | `game/missions.js` | `list`, `active` null or `{id, title, step, text, target: [x, y, z], count, total, left}`, `offers` near the player, `start(id)`, `cancel()` |
| `g.enemy` | `game/enemy.js` | `active`, `pos`, `colour` 0..1 how full of colour it is, `friendly`, `top` height of his hat, `call(path)`, `dismiss()`, `slippery(x, z)` 0..1 how much grip his flood takes away; docs/ENEMY.md |
| `g.audio` | `audio/audio.js` | `source('tram')` gives a moving sound with `setPosition(x, y, z)`, `setSpeed(v)`, `signal('doors')`, `stop()`; `setVolume(name, v)`, `setMute(on)`, `setMusic(on)`; kinds and signals in `docs/SOUND.md` |
| `g.save` | `core/save.js` | `get(key)`, `set(key, value)`, `clear()`; browser storage as JSON, works without storage as well |
| `g.visit` | `core/visit.js` | where the player is, for the way back after an accident (docs/INTERFACE.md); `note.total` and `note.accidents` (times in milliseconds) tell how often the browser has taken the picture away |
| `g.ui` | `ui/ui.js` | `screen` `'title' 'play' 'pause' 'settings' 'keys' 'credits' 'again' 'map' 'photo' 'places' 'bar'` (`'play'`: nothing is open, also on the free walk), `open(name)`, `back()`, `say(text, seconds)` a spoken line, `travel({x, z, y, yaw, look, name, fly, task})` brings the player or the walker there with a soft change. A part that loads near the camera sets `done = false` meanwhile: the change waits for it, at most 3 s after the houses are there. Everything else: docs/INTERFACE.md |

The rules of the design are in docs/PLAN.md; numbers for the movement in docs/reference.md, section 8.3; what we keep away from in its section 10.

## Budgets (tier high, 1080p, at 60 frames per second on a middle-class graphics card)

| What | Budget | Measured on 26 December 2026, 14 places |
|---|---|---|
| Draw calls in a frame, all views | 600 | 106 to 394; 303 to 890 in the first frame after a jump |
| Triangles in a frame, all views | 2 million | 0.6 to 1.8 million; from the Gellert hill 2.0 and from above the castle 2.3 (2.2 and 2.7 before the simple ground); 2.0 to 5.2 in the first frame after a jump |
| Texture memory | 350 MB; on tablets 230 MB for textures and buffers together | 346 MB with packed textures at 1920 x 1080 on 26 December; since then 20 to 26 MB less, counted at 1024 x 576; a tablet 226 to 233 MB while riding on 28 December |
| Main-thread time in a frame | 5 ms | 7 ms in half of the frames on the 2.1 GHz build machine when it was quiet, 1.2 of them waiting for the software renderer to give back two small pictures; no figure from another machine |
| First load before the title can be left | 11 MB, its picture after about 5 MB | 7.6 and 4.8 MB |
| Data of the whole city | 256 MiB with everything, the limit of the host | see `tools/release.mjs` |

## What keeps a frame cheap

**Edges of shadows** (`SHADOW` in `core/glsl.js`). A point is lifted off its surface before the map is asked, so that the surface does not shade itself; where the sun falls on it steeply it is lifted towards the sun, which leaves every edge where it is, in all maps.
Maps of 1024 texels (tier low) are read over two texels near the feet and one and a half beyond, else their texels show as teeth along every edge. The points of the disc are ordered so that the first four, six and eight each lie around its middle and fill it from there to the rim: when the first four lay near the rim, every small spot of light under a tree was a ring.

**Distances of the shadow maps.** The first three maps (24, 90, 320 m) show the houses of the regions; from the fourth on (`BOXES_FROM` = 3 in `render/shadows.js`) houses are the boxes of
`world/far.js` and no region is drawn. At most one far map is refreshed in a frame.

**The map of the city.** Beyond 1300 m a fifth map gives the shadows: those of the hills over the river and of the houses across Pest when the sun is low. It is 9 km wide, follows the camera and is drawn anew after 1100 m, and while the sun moves every 20 frames at most
(`CITY` in `render/shadows.js`). In the streets the houses hide everything so far away. So the map takes memory and is drawn only while `Renderer.looksFar()` says yes: the far city is loaded, the eye is higher than the roofs of Pest (130 m above the sea), and ground that is
farther than 1144 m is in the picture. 600 frames later its memory is given back. It has 1024 texels on a side at tier low (2 MB), 1536 at medium (4.5 MB), 2048 above (8 MB). On tablets `room()` counts these bytes from the start, so the sum of textures and buffers keeps its limit
when somebody climbs a hill: the picture is chosen smaller by that much.
Counted in the whole city at tier low, 1366x1024 (2 January 2027): in the streets of Pest the textures stay as they were (Benczúr utca 215.2 MB, Bartók Béla út 214.5), over the roofs they are 2.1 MB more (five views, 214.2 to 216.6 before, 216.3 to 218.7 now).
A frame that does not draw the map has the same draws and at most 0.8 percent more triangles; the frame that draws it was not counted.

Texels so wide (8.8 m at tier low) would make a house of 20 m two texels high. But the map has to reach only as high as the ground looks from the sun, and that is little when the sun is low: at 6 degrees a texel is 8.8 m wide and 1.1 m high, and the house has 18 of them.
A surface is lifted off by one and a half texels as they lie on it, and by 1.7 m because the far ground is that much wrong against the near one. The towers that are cut at 127.5 m (`pack_far.py`) throw shadows that are too short here too.

**Things of the street** (`world/props.js`) are sorted into one group around the player and 3 rings of 12 sectors. A view draws only the groups inside it that are not hidden; neighbouring groups become one draw.

**Level of detail in other views.** `LEAST(view)` in `world/models.js`: the coarse shadow maps and the probe never take the finest level. The probe also takes coarser boxes and coarser ground from `far.js`. In the detailed city, tiles farther than `simple` metres
(`core/settings.js`: 700, at tier low 500) and everything in the probe have the simple ground of `world/ground_far.js`, with 43 to 62 % of the triangles: the city worker makes it from the full ground when all regions are there.
It moves the corners in a cell of 2 m to one of them, makes kerbs flat and drops what has no area left. Corners on an open edge of a tile stay where they are, so that no gap opens towards a neighbour with the full ground,
a house or a landmark; `tests/ground_far.test.mjs` compares the open edges and the area of every tile of three regions. Shadow maps and collisions keep the full ground. A region of which only the simple ground is seen gives the full one back to the graphics chip's memory (`fullGround` in `world/city.js`).

**Resolution** (`ResolutionControl` in `core/settings.js`). The scale of the picture follows the time of the graphics chip where the browser tells it, else the time between frames. It looks at
windows of time, not at a number of frames, so that a machine that needs 300 ms for a frame gets down to the smallest picture within 4 seconds. One long frame alone (a file has arrived) changes nothing, several in a row do.
Without a timer a larger picture can only be tried; a try that fails is taken back, and the next one waits four times as long. `tests/resolution.test.mjs` plays this through with invented graphics chips.

**Tablets and phones** (`TOUCH` and `LESS` in `core/settings.js`). A device with touch gets tier low with other sizes. The finished picture has 1.6 million points at the start, of which 0.6 per side are drawn, and grows to 2.1 and 2.6
as long as the chip keeps up and textures and buffers stay below 230 MB together (`room()` in `render/renderer.js`). No browser tells how much a page may take on an iPad; a game with 362 MB lost its picture there when the map was opened.
After such an accident the setting `thrift` goes up by one step. Step 1 has a picture of 1.2 million points, step 2 one of 0.7, smaller distances, and at step 2 materials with half the texels. On a desktop computer each step is one level of quality.
For each finished pixel the targets take 9.3 bytes, for each drawn one 30. So 1.6 million at 0.6 take as much as 1.3 at 0.72 (32 MB), and show more.
In the settings the closed line "About this device" (`ui/about.js`) tells chip, size of the picture, format of the textures, megabytes, pictures a second and steps down: a player can send a picture of it.

**A small picture that looks like a large one.** The picture is drawn smaller than it is finished; the temporal filter puts the finished one together from several frames that are shifted by parts of a pixel. This needs two things.
A surface must be as fine as the finished picture can show it: `GBUFFER_OUT` in `core/glsl.js` makes `dFdx`, `dFdy` and `fwidth` those of a finished pixel (`uFine`), so that every texture, bar and letter follows. Leaves are drawn as random dots
and keep the drawn pixel (`GBUFFER_OUT_DOTS`). And the filter of the new frame has to be as narrow as a finished pixel (`narrow` in `TAA_FS`). Simulated with a known picture, error in steps of 255 against a picture of twice the density:

| Picture of a tablet | at rest | edges at rest | slow movement | change from frame to frame in movement |
|---|---|---|---|---|
| 1.3 million at 0.72, as in version 5 | 7.6 | 6.7 | 10.9 | 0.8 |
| the same with both rules | 6.0 | 5.5 | 10.2 | 1.0 |
| 1.6 million at 0.6 with both rules, the same memory | 5.6 | | 9.8 | 0.9 |

**Overdraw** (`tools/overdraw.mjs`, tier high, 960x540). Where something stands, a pixel is shaded 2.2 times in a narrow street under trees, 1.4 on the boulevard, 2.3 on Andrassy ut and 1.7 on Castle Hill; the crowns of the
near trees are 0.4 to 0.6 of that, the city 0.8 to 1.4. Regions are drawn near ones first, and so are the tiles inside them (`nearFirst` in `world/city.js`): on Andrassy ut the city went from 1.06 to 0.83, on the boulevard from 1.08 to 1.02.

**Texture reads for each pixel of the later passes**, counted in the shaders at tier high: light 9 and 8 for the shadow of the sun (depth 1, surface 3, ambient occlusion 4, given-off light 1), a few for the shadow of clouds, and only on smooth
surfaces the steps of the reflection; ambient occlusion 18 at a quarter of the pixels; temporal filter 26 (9 neighbours with colour and depth, motion 1, kind of surface 1, mark of a leaf 1, history 5), near leaves 42 (8 more neighbours). The reads of a wall stand in the section about the facades.

**Garbage.** Loops that run in every frame make no new texts, lists or objects: names are made once (`tileNames` in `world/solid.js`), lists are kept with their own counter (`lists()` in `world/trees.js`), and a length is
`hyp(x, y, z)` from `core/math.js`, because `Math.hypot` left 190 kB in each frame. Work that takes longer than about a millisecond is a generator that goes on for `MS` milliseconds in each frame (props, lines, edges, solid ground, landmarks).

**Edges of the crowns.** Far leaves cover a part of a pixel and are drawn as random dots that the temporal filter averages. The person who ordered the game saw the edges of the crowns tremble a little while flying (26 December).
`tests/leaves.page.mjs` measures it: the same flight several times with other dots; what differs is trembling. Light that moves through a crown because the eye moves does not count.
Cause: the filter lets the past lie only in the range of the nine pixels around. At an edge these nine are often all sky, although a leaf covers a part of the place; then the past was thrown away and had to grow again.
Repair (`TAA_FS`, only near leaves and not in the drawing): the range comes from 17 pixels, and the filter of the new picture is wider.
What was tried and not taken, measured in the same way on version 3 (2.83 at the edges, 1.64 inside before): dots that belong to the leaf instead of the screen (3.11 and 1.80, worse), the turning of the twig cards in the motion vectors (2.84 and 1.66, no gain), and less weight for the new picture (streaks on near crowns in flight, seen in pictures).
The numbers stand in the table (root mean square, levels of 255, from one frame to the next, flight at 25 m/s, 16 frames of 640x360).

| Edges of the crowns | version 3 way | with the rule | and with other dots |
|---|---|---|---|
| at the edges, version 4, above the City Park (`tests/leaves.page.mjs`) | 3.75 | 2.26 | 2.15 |
| inside the crowns, same flight | 2.01 | 1.18 | 1.13 |
| everything else in the picture | 2.46 | 2.35 | 2.29 |

Other dots (version 5, `PICTURE_FS` in `world/tree_shaders.js`): a far tree is mixed from four pictures by random dots. They were made from the number that also decides whether a pixel is covered, so crowns between two pictures got diagonal streaks.
They have a number of their own now, and the change from one picture to the next is shorter; the branches are sharper.

So about two fifths of the trembling is gone. The price: far leaves are slightly softer in motion, and 16 more texture reads near leaves. Nobody has seen it on a real graphics card yet.

**The first frames after a jump count alike** (`uLeast` in `TAA_FS`, `age` in the renderer): the second frame has a share of 1/2, the third of 1/3, until the usual share of 3 to 12 % is larger. Before that the very first frame kept most of the weight for a while,
and its dots stood on every thin twig and on every tree that changes from mesh to picture. It looked like a fault of the trees on all pictures of the tools, which are taken after seven frames, and a player saw it for about a second after each jump. Left of the dots at an edge that covers half of the pixels,
calculated with the noise of the shader and a usual share of 6.7 %, root mean square in levels of 255 between black leaves and a sky of 200:

| Frames after the jump | 7 | 15 | 30 | 60 |
|---|---|---|---|---|
| usual share from the second frame on | 64 | 35 | 13 | 9 |
| the first frames count alike | 21 | 14 | 7 | 9 |

## What the memory holds

Counted by `tools/memory.mjs`, which writes down every texture, buffer, canvas and large array with the line of the program that asked for it, and what is still held. `--webkit` counts in WebKit, the engine of every browser on an iPad.

**A tablet in the running game** (28 December 2026, the release of version 5.1 served as plain files; 1366 x 1024 points with two pixels for each, `tier=low&touch=1&compress=etc`). The control of the resolution was told that every frame came in time, so
the picture grew as far as its memory allows. Megabytes of textures and buffers together, in brackets each of them, by `gpu.stats`. The canvas itself is not in it (4 bytes for each pixel, and a browser keeps up to three copies), nor the memory of the browser. Nobody has measured an iPad.

| State | WebKit | Chromium |
|---|---|---|
| Title | **119** (110 + 9) | **123** (110 + 13) |
| Start of the ride | **227** (162 + 65) | **228** (162 + 66) |
| Riding, three times | **229 to 232** (153 to 155 + 76 to 78) | **226 to 233** (154 + 72 to 79) |
| Large map open | **184 to 187** (106 to 107 + 79 to 80) | **181 to 185** (106 + 74 to 79) |
| Map moved, near and far | **190 to 193** (106 to 107 + 84 to 86) | **187 to 191** (106 + 81 to 85) |
| Map closed again | **230 to 232** (154 to 155 + 76 to 78) | **226 to 227** (154 + 72) |
| Back after a lost picture (`thrift` 1) | **202** (141 + 61) | **205** (142 + 63) |
| Large map then | **168** (104 + 64) | **171** (105 + 66) |
| Map closed then | **202** (141 + 61) | **205** (142 + 63) |

**The same twelve places in both versions** (Chromium, tier low with touch; version 5 with its picture of 1.3 megapixels, unpacked as on every tablet without BC7; version 5.1 with 1.6 megapixels in ETC2). Before version 5.1 a tablet held 307 to 387 MB,
now 189 to 238 MB. The limit of 230 MB is one for the size of the picture, not for the city: where the smallest picture already goes with a dense quarter, the sum can lie a little above it.

| Place | Version 5 | Version 5.1 |
|---|---|---|
| Deák Ferenc utca | **378** (237 + 141) | **224** (144 + 80) |
| Arany János utca | **357** (237 + 121) | **225** (144 + 81) |
| Rozgonyi utca | **313** (236 + 77) | **196** (142 + 53) |
| Orczy út | **312** (236 + 76) | **191** (142 + 49) |
| Tétényi út | **330** (236 + 94) | **203** (142 + 60) |
| Úri utca | **387** (238 + 149) | **237** (143 + 94) |
| Dohány utca | **359** (238 + 121) | **221** (144 + 77) |
| Dohány utca, night | **335** (236 + 99) | **215** (147 + 67) |
| Jegenye utca | **307** (235 + 72) | **189** (142 + 47) |
| Buda Castle from the river bank, night | **377** (237 + 140) | **238** (148 + 90) |
| above Pest | **352** (237 + 115) | **204** (144 + 60) |
| Gellért Hill, camera below the ground | **342** (236 + 106) | **204** (142 + 61) |

**One place, counted by `tools/memory.mjs`** (`--at 1560.4,+1.7,-1002.6 --look 136,3`, on the Boulevard, megabytes; the canvas of the picture two times, 4 bytes for each pixel):

| Version 5.1 | Textures and buffers | Textures | Buffers | Canvas | Arrays of the game | Objects of the page and its workers |
|---|---|---|---|---|---|---|
| tablet, picture of 1.6 megapixels, ETC2 | 201 | 140 | 61 | 13 | 83 | 39 |

**Tier high** at 11 of these places and above the river, 1024 x 576, packed in BC7 and BC5: version 5 held 385 to 490 MB of textures and buffers (280 to 285 + 105 to 206), version 5.1 holds 318 to 385 MB (254 to 263 + 64 to 125). A picture of 1920 x 1080 takes about 55 MB more (see the 76 MB below). At 1920 x 1080 it was not counted again; on 26 December the textures alone took 346 MB on the Boulevard when they were packed, and 432 MB when they were not.

Version 5 was not counted at this place as a tablet; the table above has it at twelve others.

`core/compress.js` packs on the graphics chip. The names of the kinds are those of a desktop computer: `bc7` (colours), `bc7raw` (numbers in three or four channels), `bc7shore` (ground from above, where one value of alpha means water;
read with `UNSHORE`), `bc5` (two channels) and `bc5ba` (the other two channels of the same picture). iPads and phones do not read these formats. There the same names mean ETC2 (four channels) and EAC (two), written by other shaders, with
the same number of bytes. `?compress=bc`, `etc` or `none` in the address chooses, also in the software renderer. `tests/packing.page.mjs` reads every packed texture of the game back and compares it with its source.

| Mean error in steps of 255: colours, fourth channel | BC7 and BC5 | ETC2 and EAC |
|---|---|---|
| Surfaces: colour, height | 2.19, 7.66 | 2.64, 1.78 |
| Surfaces: relief | 2.35 | 2.05 |
| Facades: shares of the materials, trim | 13.69, 9.69 | 5.94, 0.71 |
| Facades: height and openness | 1.13 | 0.89 |
| Facades: normals | 1.57 | 1.18 |
| Far ground | 2.99, 3.46 | 2.84, 1.74 |
| Letters | 2.04 | 1.43 |
| Trees nearby | 2.51 | 1.90 |
| Pictures of trees: colour (16 texels) | 0.60, 0.73 | 1.85, 1.06 |
| Pictures of trees: light and shade | 2.17 | 1.35 |
| Stains | 1.60 | 1.04 |
| Light of the lamps | 0.92 | 0.80 |

ASTC 4x4 was tried too: as good as BC7 for colours, four times as wrong as ETC2 in the fourth channel, and four times as slow to write. It is left out.

Before the first use the program packs a small known picture, half of it soft and half with a hard edge, and reads it back through a shader. If it is wrong, or the browser reports an error, nothing is packed; the console and the line
"About this device" say so.

The relief of the facades is two pictures of two channels each: height and openness, and the normals (`reliefDefines` in `world/facade/pieces.js`, macros `HEIGHT` and `NORMALS`). The picture of the shares has the trim in its fourth channel, because
ETC2 keeps that one best and the outline of a trim is what one sees most.

- `skip` of a tier (`core/settings.js`) leaves out the finest level of the facade pictures and of the light and shade of the tree pictures: 1 at tier low, else 0. The outlines of the trees stay at 128 texels; at 64 the trees nearby smear.
- The history of the temporal filter has 10 bits instead of 16-bit floats. It keeps the square root of the colour after a tone curve (`keep` and `kept` in `core/glsl.js`) with a noise of one step, because plain rounding would stop the filter before it has settled.
- The tags of the graffiti and the lamp light of the whole city (`Compressor.prepare` and `Compressor.whole`) are BC5: 3.9 MB less.
- At tier high about 76 MB of the 346 have the size of the picture, so a window of 2560x1440, the largest of tier high, takes about 60 MB more.
- The cloud maps have 8 bits, coded by `packCloud` and `openCloud` in `render/clouds.js`.
- The drawing with the pencil uses the target for given-off light (`T.g3`), which is free at that time.
- The maps of street markings are drawn in parts of 256 x 256 points (`PART` in `world/marks.js`), since only the part needs four samples for each. The finest map of tier low has texels of 5 cm; it is drawn with twice as many points per side and
  read along a smooth curve (`smoothCover`), else the edge of every line has waves of 2 cm.

### Buffers and arrays

- **Lists of corners have 16 bits** (`world/short_list.js`). A mesh of a region has more corners than 16 bits can count, but its tiles have fewer: neighbouring tiles form groups, and each group counts from a base of its own. Who reads a list adds the
  base; who draws shifts the attributes. Every tile starts at an even place, and no list holds 65535, else some versions of iPadOS keep a second copy of it.
- **Walls are a table** (`wl` in `world/facade/layout.js`): 32 bytes for each instead of 140 for four corners and six numbers of a list. The shader reads it with `texelFetch`; everybody else goes through `eachWall()`.
- **Tables that grow** (`core/rows.js`): a texture for the regions has as many rows as are needed, not as many as there could ever be.
- **What exists only while it is needed**: the maps of the paint (as long as some of the city is a drawing) and the lines of the pencil (where something is drawn), the fine map of the lamps (by night), the full ground of a region (as long as it is near; far away it waits in the memory of the page).
- **Margins** (`ahead`, `layers`): regions and landmarks are loaded before they are needed and kept after that. Tablets have half of these margins and room for 24 regions; at most 12 are needed at once. A region gives its room back before another one comes.
- **Corners of a flat value.** What does not change over a triangle comes from its last corner in WebGL and from its first one on Apple's chips; there the browser writes a new list for every draw. `gpu.buffer()` turns the triangles where the
  browser offers `WEBGL_provoking_vertex`.

## First load

Measured with `tools/loading.mjs --rate 1 --stay 5` (26 December 2026, MB as they come over the line, with the program):

| Until | tier high | tier low | Most of it |
|---|---|---|---|
| the picture of the title | 4.8 (before 8.4) | 4.8 (8.4) | pieces of facades 1.3, coarse landmarks 1.3, `far.bin` 1.0, program 0.9 |
| the title can be left | 7.6 (13.1) | 7.5 (14.3) | 5 regions 2.1, streets of the map 0.3 |
| trees, posts and signs stand in the street | 15 to 16 (25) | 15 to 16 | props 3.1, trees 2.8, names 0.9 |
| one stands in the city | 36 (33) | 34 (29) | regions, `rest.bin` 3.7, landmarks 1.9, materials 3.2 |

The last number depends on the speed of the computer more than on the game: after the title one waits for the regions around the player and at most 3 seconds for the rest (`EXTRA` in `ui/travel.js`), and in those seconds
the software renderer of the build machine takes a minute, while the regions of the whole surroundings arrive. All data for the first place together have grown by about 0.4 MB, because the ground picture comes in two sizes.

What makes the title cheap:

- While `g.early` is true only the regions within `NEEDED` (330 m, `core/settings.js`) of the camera and of the start of the skating are fetched, no near landmark and no surface. The title stays until every part is `done`, so no part may wait for one of these while `g.early` is true: the title would stand at 99 percent.
- `far.bin` holds the boxes that the flight behind the title can show, and coarse heights; `rest.bin` the others.
- The late features come in two waves (`late` = 1 or 2, see above), the things of the street first.
- Landmarks load only two at a time (`AT_ONCE` in `world/landmarks.js`), the nearest first: a browser opens six connections, and 27 files of landmarks kept the streets waiting.

`FIRST_LOAD` in `ui/start.js` and the text in `index.html` show the second number.

## Style

Same as the files that exist: short functions, comments that say why, no dead code, numbers with a unit or a name. Errors are loud: throw, never swallow.

## What is hidden is not drawn

`render/hidden.js` reduces the depth picture of each frame to blocks of 16 x 16 pixels with the farthest distance in each, reads it back one to three frames later without waiting, and
leaves out every box that lies farther away than all blocks it touches. In the main picture a view has `view.hidden(x0, y0, z0, x1, y1, z1)` (game coordinates, true = leave it out); the
city tiles, the near fronts, the far city, trees, wires, props and all models use it, new parts should too: `if (!seen(view, box)) continue` with `seen` from `render/hidden.js`, which also asks whether the box is in the picture at all. Measured on Andrassy ut at tier high: 1.04 instead of 2.72
million triangles and 185 instead of 243 draws, with the same picture. In panoramas from a hill it saves little, since there is little to hide. 700 boxes took 0.24 ms of the main thread on
the 2.1 GHz machine where this was written. `?hidden=0` or `game.options.hidden = false` turns it off.

## Loading and publishing

Binary files are fetched only with `load(url)` from `core/container.js` (in workers too). The reason: a page on claude.ai may load text, pictures and sound, but its
visitors do not get binary files (tested on 23 December in the viewer: `.bin` gives status 415; json, txt, csv, wav, wasm, png, webp, jpg and svg are served).
One version of a page there also holds at most 512 files (refused with "manifest exceeds 512 entries", 23 December), and the game has more than 1,100. It holds at most 256 MiB (26 December); `release.mjs` stops above that.
`node tools/release.mjs <folder>` makes a copy of `web/` for that host and prints the upload batches. In it nearly all files of `data/` are joined in packs, `data/packs/<name>.json`,
with the files in base64. `tools/packs.mjs` puts together what is needed together: up to 2 x 2 neighbouring regions (at most 2 MB), 4 x 4 squares of the far ground, landmarks that stand
near each other, materials. `core/form.js` then holds the table of the packs, and `getFile` of `core/net.js` takes each file out of its pack; no other part of the game notices. Each thread
keeps the four packs used last, so neighbouring regions are always asked for by the same worker (`world/city.js`). All files are therefore fetched with `getFile` or `load`, never with `fetch`.
`WEB_DIR=<folder> DATA_DIR=/nonexistent node tools/shot.mjs ...` runs such a copy. Also tested in the viewer: module workers from own files, WebGL 2, audio worklets,
`localStorage` and gamepads work; there is no shared memory (`SharedArrayBuffer`).

`release.mjs` also writes the fonts of `index.html` into the page itself, because the guide of claude.ai promises fonts only from inside a page or from a few listed hosts. That host
sends JSON without its size; `core/net.js` then counts what arrives, so that the megabytes on the title stay true. Pictures from the photo mode can be saved there only when the
page is published with the capability `downloads` (read in the platform's own documentation, not tried).
