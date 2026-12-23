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
- Files under `/data/` come from `web/data` of the main checkout, also when you work in a git worktree. Until the real city is packed, a stand-in of four regions is
  served (x 0..2048, z -2048..0: Basilica, Andrassy ut, Nyugati; its terrain is bumpy and its roofs are flat, that is not your problem).
  Write data files of your own feature to `/home/user/claude-sandbox/explorations/budapest-skate/web/data/<feature>/` (not in git, shared by all worktrees).
- There is no graphics card in this machine: Chromium renders with SwiftShader on the CPU. At most two browsers run at once (a lock in `shot.mjs`); do not start other browsers beside it. Milliseconds measured here say nothing about a real graphics card, but draws, triangles, texture reads and memory do.

## Coordinates and units

World: `x` = metres east, `y` = metres above sea level, `z` = minus metres north. Origin near the Chain Bridge (47.4979 N, 19.0402 E).
Positions reach 13 km, so the graphics chip never sees world coordinates: JS subtracts the origin of the view in double precision and
passes `uOrigin` (origin of the mesh minus origin of the view). In shaders, positions are relative to the camera.

Colours are linear in shaders; the building table and pictures are sRGB. Light is multiplied by the exposure before it reaches the shaders.

## One frame (`render/renderer.js`)

1. `Sky` gives the light for the hour and the weather; exposure follows like in a camera (`docs/AIR.md`).
2. Shadow maps: four around the camera (24, 90, 320, 1300 m; the far ones are refreshed now and then) and one of the city (12 km).
3. `prepare(g, r)` of every feature: own passes (probe, clouds, lamp maps, painting).
4. Surfaces into the G-buffer: `draw(g, view)` for things that stand still, then `drawMoving(g, view)` with one more target for motion.
5. Ambient occlusion at half resolution, light, sky, haze.
6. `drawAfter(g, view)`: transparent things, blended with premultiplied alpha over the lit picture; depth test on, depth write off.
7. Pencil look (hook), temporal anti-aliasing with upscaling, bloom, tone curve.
8. `drawOver(g, r)`: things drawn over the finished picture, because the temporal filter would wipe them out (rain, snow). The target has the size of the output and no depth buffer; use `toneMap` from `TONE`.

### G-buffer (write it with `writeSurface(s)` from `GBUFFER_OUT` in `core/glsl.js`)

| Target | Content |
|---|---|
| 0 rgba8 | albedo (square root of linear), ambient occlusion of the material |
| 1 rgb10_a2 | normal (octahedral), roughness, 1 = moves by itself |
| 2 rgba8 | metalness, `extra`, sky visibility, shading model (3 bits) with `bare` (5 bits) |
| 3 hdr | light given off (already multiplied by the exposure `uMisc.z`) |
| 4 rg16f | only in `drawMoving`: motion on the screen, `(now - before) * 0.5` of the clip positions without jitter; leave 1000 where the camera alone explains the motion |

`Surface` fields: `albedo normal rough metal ao sky glow model extra moving bare`. Shading models: standard, foliage (light passes through), glass, water,
toon, unlit (`glow` is the final colour), cloth. `extra`: for standard and glass the share of the direct sun that the relief of the surface itself keeps away.
`bare`: share of lying snow and standing water that is kept away, 1 on rails and cleared pavements, about 0.6 in wheel tracks. Rain and snow need nothing else from a surface.

`sky` is the share of the sky that a surface sees (narrow street 0.3, roof 1). On the ground take it from `tSkyVis` as in `world/shaders.js`.

### Shared uniforms

`uniform Frame` (see `FRAME_FIELDS` in `core/glsl.js`): camera, sun, sky light, weather, season, night, paint map. Never add your own copy of these.
`uniform View`: `vVP`, `vOrigin` (w: 0 main picture, 1 shadow map, 2 reflection probe). Vertex shaders use `vVP`, so the same vertex code serves all three.

### View object given to `draw`

`{kind: 'main' | 'shadow' | 'probe', cascade, vp, origin, planes, eye, reach}`. `planes` are relative to `origin`; test boxes with `boxVisible(view.planes, ...)`.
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
  resize(g, r) {}
}
```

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

`pack.py` joins the parts that the scripts `pack_<part>.py` leave in `BUILD/pack/<part>/r_<rx>_<rn>.npz` and writes them to `BUILD/web/city`, where `tools/serve.mjs` finds them. `pack.py near` renews only the near files.
Array names must be unique; an array called `tiles` goes into the header as `meta.<part>`.

**Fewer bytes.** `container.write` takes a filter for each array, and `core/container.js` undoes it. The arrays that arrive are the same as without a filter.

| Filter | For | What is stored |
|---|---|---|
| `delta`, `steps` | records of k 16-bit numbers | differences to the record before, column by column, low bytes first; `steps` puts the sign into the lowest bit |
| `walk` | corner numbers of triangles, when the corners are numbered in the order of their first use (`meshcode.order` arranges that) | how far each lies below the next new number; 0 means a new corner |
| `places` | corners whose first three columns are x, z, y | every different place once, then which place each corner has, then the other columns |

`meshcode.order` also sorts the triangles so that each shares an edge with the one before, where it can. The files of the regions became a third smaller this way, those of the landmarks half as large.

Units: `x`, `z` in 2 cm from the centre of the region (`z` points south), `y` in cm above sea level. Tiles: a region has 4 x 4 tiles of 256 m, index `4 * j + i`, `i` to the east, `j` to the north.

| Array | Record | Made by |
|---|---|---|
| `gv`, `gi` | ground vertices, 6 x 16 bits: x, z, y, normal (two signed bytes: east, south), class + kind << 8, parameter; corners as u16 within the tile | `pack_ground.py` |
| `wl` | walls, 9 x 16 bits: x0, z0, x1, z1, bottom, top, building, kind + flags, bays; the worker turns each into corners of 28 bytes | `pack_buildings.py` |
| `rv`, `ri` | roof vertices (x, z, y, normal, building, kind + material) and corners | `pack_buildings.py` |
| `bt` | building table, 64 bytes each, layout in `pipeline/facade_table.py`. In shaders `building(i, k)` reads texel `k` (0..3) of an entry. The building of a wall or roof is an index in its region | `pack_buildings.py` |
| `sky` | share of visible sky, 256 x 256 cells of 4 m, row 0 in the north | `pack_sky.py` |
| `mv`, `mi` | ground marks (near file), 5 x 16 bits: x, z, u, v, kind + flags << 8 | `pack_marks.py` |
| `pp`, `pa` | copies of props in the street and on roofs (near file), 8 x 16 bits, described in `world/props.js` | `pack_props.py`, `pack_attic.py` |

`r.solid.{ground, walls, roofs}` of a loaded region keep the corners for the collision world and for others that need edges: `vb` (ArrayBuffer), `ib`, `tiles`, `stride` in bytes (12, 28, 12).

Kinds of ground faces (high byte of the class word): bits 0 and 1 say surface (0), vertical face (1: kerbs, quay walls, sides and pillars of bridges) or underside (2); bit 2 says that the face belongs to a bridge.
The parameter of a surface is the number of its look + direction << 8; that of a vertical face is the height above its foot in cm.

**Looks.** `pipeline/ground_look.py` turns the class of a surface and its `surface` in OpenStreetMap into one of about 40 looks: which texture layer, which tint, how large, how rough, which joints. `index.json` brings the table to the shader. New looks go to the end of the table.

**Marks.** `world/marks.js` draws everything flat (paint, flush rails, sleepers, manholes, gratings, patches) from above into three nested maps round the camera, 2.5, 10 and 40 cm per texel at tier high. The ground shader reads one of them. So thin lines cost no triangles in the picture and are filtered like a texture.

**Altitudes near bridges.** The terrain is a grid of 8 m. Where a ramp climbs beside an embankment or a street dives under a bridge that is too coarse. `BUILD/terrain_strips.pkl` holds exact heights along those ways, and `packlib.Terrain.height()` blends them in. Always ask that function, never the grid.
Bridges have heights of their own (`decks.py`, `pillars.py`); `pipeline/surface.py` gives the altitude on the ground or on a deck.

## The distance (`world/far.js`)

`web/data/far/far.bin` (`pack_far.py`): every building of the area as one to six boxes with a flat, gabled or hipped roof (16 bytes each, read from a texture by the vertex shader, one multi-draw),
the terrain on a 16 m grid and the hills around on a 240 m grid. `ground.webp` (16 m per pixel, all) and `g_<rx>_<rn>.webp` (4 m per pixel, one for each region, loaded within 4 km) hold the colour of the ground; alpha 0 is water,
above that the height of the tree canopy (`pack_albedo.py`; the colours of the classes stand in its table `ALBEDO`, and the near ground must agree with them on average).
A region is drawn by `Far` as long as `g.city.regions.get(key)?.state !== 'ready'`. `g.far.heightAt(x, z)` knows the height of the ground everywhere.

## Reflections (`render/reflect.js`)

What a smooth surface shows is looked up by `environment(...)` in the light pass: the last picture, marched through the depth buffer (roughness below 0.36), then the probe (a cube picture of the
surroundings, one side renewed in each frame; features see it as a view of kind `'probe'`), then a rough skyline. A feature has to do nothing but write a low roughness. `water(s, p, px)` from `render/water.js` makes the surface of the river.

## Light at night (`world/lamps.js`, `world/lampmap.js`)

`web/data/far/lamps.bin` (`pack_lamps.py`) holds every street lamp. The region worker turns the lamps of a region into a map of the light on the ground and on walls (512 x 512 cells of 2 m, houses throw shadows),
and `lampLight(world, normal)` adds it in the light pass, so that thousands of lamps cost two texture reads. From afar every lamp is a point of light. The posts themselves are drawn by the street furniture.
Moving lights (headlights, trams) and special lamps: `g.lights` in `render/lights.js`.

## Landmark meshes

One container per landmark in `web/data/landmarks/`, made by Python scripts in `pipeline/landmarks/` with the kit in `pipeline/kit/`. Format, materials and levels of detail are described in `docs/LANDMARK_KIT.md`.
`pack_landmarks.py` turns them into what the game loads, `sights/`: `index.json`; `far.bin` with the coarse level of all, loaded at the start; `<name>.bin` with level 1 and the collision mesh, loaded within 1100 m;
`<name>_0.bin` with level 0, loaded shortly before it is needed.

## Solid world (`world/collide.js`, `g.solid.world`)

`down(x, z, y, out)`, `ray(o, d, far, out)`, `sphere(p, r, callback)`; one `Chunk` of triangles per city tile within 180 m of the player. Other features add their own chunks
(`g.solid.world.add('landmark:parliament', new Chunk(tri, surf))`).

## Shared state and messages

`g.mode`: `'title'`, `'play'` (skating, the city starts as a drawing) or `'explore'` (walk or fly through the finished city).

Change it with `g.setMode(mode)`. `g.pause(true)` stops the world (menu, map, photo), `g.pause(false)` lets it go on. While it stands still nothing is drawn after 24 frames:
call `g.redraw()` when something in the picture has changed.

`g.settings` (`core/settings.js`): `get(key)`, `set(key, value)`, message `setting`. Keys: `quality resolution fov look invert tricks motion text rate` (values in `CHOICES`).
Ready answers: `g.settings.calm` less motion is wanted (setting or system): no shaking, no wide field of view; `g.settings.fov` the field of view in radians;
`g.settings.tier` the quality in use. `g.guess` is the quality that suits the graphics chip.

`g.player` (written by the skating physics in `game/skate.js`, read by character, camera, sound, painting, enemies):

| Field | Meaning |
|---|---|
| `pos` | world position of the wheels, middle between the skates |
| `vel` | velocity, m/s |
| `heading` | direction of travel, radians, 0 north, clockwise seen from above (like `cam.yaw`) |
| `facing` | direction the body looks (differs in spins and when riding backwards) |
| `up` | up vector of the body: ground normal when riding, wall normal mixed in when wall riding |
| `lean` | sideways lean into the curve, radians, positive to the right |
| `crouch` | 0 standing .. 1 deep crouch |
| `state` | `'ride' 'air' 'grind' 'wall' 'manual' 'bail'` |
| `glide` | 0..1: cords spread in a long fall |
| `stride` | `{phase, strength}`: skating steps, phase 0..1 for left and right push, strength 0 rolling .. 1 sprint |
| `spin`, `flip` | turns made in the air, radians |
| `trick` | null or `{name, group: 'grab' 'grind' 'spin' 'flip' 'wall' 'manual', t}` with `t` = seconds since it started |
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
| `district` | `{index, what: 'enter' 'task' 'real'}` | districts |
| `enemy` | `{pos, what: 'coming' 'hit' 'turned' 'gone'}` | enemy |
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
| `g.enemy` | `game/enemy.js` | `active`, `pos`, `colour` 0..1 how full of colour it is, `call(path)`, `dismiss()` |
| `g.save` | `core/save.js` | `get(key)`, `set(key, value)`, `clear()`; browser storage as JSON, works without storage as well |
| `g.ui` | `ui/ui.js` | `screen` `'title' 'play' 'pause' 'settings' 'keys' 'credits' 'again' 'map' 'photo' 'places' 'bar'` (`'play'`: nothing is open, also on the free walk), `open(name)`, `back()`, `say(text, seconds)` a spoken line, `travel({x, z, y, yaw, look, name, fly, task})` brings the player or the walker there with a soft change. A part that loads near the camera sets `done = false` meanwhile: the change waits for it, at most 3 s after the houses are there. Everything else: docs/INTERFACE.md |

The rules of the design are in docs/PLAN.md; numbers for the movement in docs/reference.md, section 8.3; what we keep away from in its section 10.

## Budgets (tier high, 1080p, at 60 frames per second on a middle-class graphics card)

| What | Budget |
|---|---|
| Draw calls in a frame, all views | 600 |
| Triangles in a frame, all views | 2 million |
| Texture memory | 350 MB |
| Main-thread time in a frame | 5 ms |
| First load before one can play | 11 MB, the first picture (as a drawing) after about 5 MB |
| Data of the whole city | 80 MB |

## Style

Same as the files that exist: short functions, comments that say why, no dead code, numbers with a unit or a name. Errors are loud: throw, never swallow.

## Loading and publishing

Binary files are fetched only with `load(url)` from `core/container.js` (in workers too). The reason: a page on claude.ai may load text, pictures and sound, but its
visitors do not get binary files (tested on 23 December in the viewer: `.bin` gives status 415; json, txt, csv, wav, wasm, png, webp, jpg and svg are served).
One version of a page there also holds at most 512 files (refused with "manifest exceeds 512 entries", 23 December), and the game has more than 1,100.
`node tools/release.mjs <folder>` makes a copy of `web/` for that host and prints the upload batches. In it nearly all files of `data/` are joined in packs, `data/packs/<name>.json`,
with the files in base64. `tools/packs.mjs` puts together what is needed together: up to 2 x 2 neighbouring regions (at most 2 MB), 4 x 4 squares of the far ground, landmarks that stand
near each other, materials. `core/form.js` then holds the table of the packs, and `getFile` of `core/net.js` takes each file out of its pack; no other part of the game notices. Each thread
keeps the four packs used last, so neighbouring regions are always asked for by the same worker (`world/city.js`). All files are therefore fetched with `getFile` or `load`, never with `fetch`.
`WEB_DIR=<folder> DATA_DIR=/nonexistent node tools/shot.mjs ...` runs such a copy. Also tested in the viewer: module workers from own files, WebGL 2, audio worklets,
`localStorage` and gamepads work; there is no shared memory (`SharedArrayBuffer`).

`release.mjs` also writes the fonts of `index.html` into the page itself, because the guide of claude.ai promises fonts only from inside a page or from a few listed hosts. That host
sends JSON without its size; `core/net.js` then counts what arrives, so that the megabytes on the title stay true. Pictures from the photo mode can be saved there only when the
page is published with the capability `downloads` (read in the platform's own documentation, not tried).
