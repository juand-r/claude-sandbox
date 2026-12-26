# The pencil world and the paint

In the play mode the city is a pencil drawing on paper. Paint turns it into the real city, whitewash turns it back. In the explore mode nothing of this runs.

| File | Content |
|---|---|
| `web/src/game/paint.js` | the map of the paint (`PaintMap`, plain data, runs in Node) and the feature `g.paint` that owns it |
| `web/src/render/pencil.js` | the feature `g.pencil`: textures, uniforms, order of the passes, the measured tone curve |
| `web/src/render/pencil_shaders.js` | all shaders |
| `web/src/render/pencil_lines.js` | finds the edges of the houses of a region (worker, runs in Node); reads the size of a corner from the mesh (`stride`: walls 28 bytes, roofs 12) |
| `web/src/render/pencil_marks.js` | makes the paper grain and the loops for leaves at the start (worker), so nothing has to be loaded |

Tests: `tests/paint.test.mjs`, `tests/pencil_lines.test.mjs`, `tests/pencil.test.mjs`, and `tests/paper.page.mjs` (colour of the paper in the real page).

## The drawing

It is made from the G-buffer and the lit picture, before temporal anti-aliasing (`renderer.hooks.pencil`), at the internal resolution:

1. **Trace** (full screen): for every pixel the strength of edges that run upwards and across (depth steps are heavy, corners medium, changes of colour thin), the tone, and the kind of
   surface with its direction in steps of 45 degrees. The tone says how much of the light of a sunlit place arrives, plus a little of the colour of the thing.
2. **Draw** (full screen): paper, strokes, outlines, paint, whitewash.
3. **Single strokes**: the edges of the houses within 1.5 times `q.near` of the camera as quads. A filter cannot do what these do: run past a corner, tremble as a whole, press harder at the ends, be drawn twice.
4. **Drops** that fly from a new splat.

**Strokes stick to the surfaces.** A set of parallel strokes is a set of parallel planes in the world, `dot(P, direction) = n * step`. The step is a power of two of metres that follows the
size of a pixel, and every second stroke fades out before the next step takes over, so strokes keep their distance on the screen and never slide. Length, start, pressure and offset of
a stroke come from its number. The place of the camera along each direction is computed in double precision on the processor. The strokes on the ground lie across the view: there are
sixteen directions, and two neighbours are mixed for a moment while the camera turns.

**The ground** is mostly white in the sun, and a skater on white paper cannot see how fast he is. So it gets loose patches of strokes, and near by small dashes and dots that stand still in the world
(`grit`, sizes 0.3 and 1.1 m from mark to mark). Markings, rails, lids and joints come from the G-buffer like everything else and are drawn as thin outlines; street furniture is outlined and hatched like walls.

**The light decides where a stroke is.** Every stroke reads the tone at a random place along itself, not at the pixel, so the border of a shadow is made of stroke ends.

**Leaves** are drawn with loops from a texture that holds, for each pixel, the tone from which on it is covered. The pattern stands on planes that face the eye, one for every 5.6 degrees.
Crowns get an outline, single leaves do not. A gap of one pixel gets no line either: it is a crack between walls, a railing far away, or a tree that dissolves in a chequered pattern between two levels of detail.

**Colours are defined on the screen.** The tone curve of the renderer is measured once (`measure`, without the deep tones of the day) and turned round; `bend` adds the deep tones of the moment, which change with night and rain. If the curve changes, the paper stays the same.

**Time of day**: white paper and dark pencil by day, grey paper with dark and light pencil at dusk, dark blue paper with light pencil at night; there the light pencil draws the light, and takes the colour of the lamps.

**Clouds** are a few calm curves where white turns into blue in the small picture of the sky (`g.sky.picture`), lighter than any line of a house.

**Weather**: white stands for the light of a sunlit place, or of an open one when clouds or fog keep the sun away (`sunlit`). Far things fade into the paper as far as haze and fog would hide them.

A stroke is drawn anew about 2.6 times per second, not all at the same time.

**What other parts have to know.** Whatever is written into the G-buffer becomes pencil by itself, with outlines, hatching and paint. `MODEL_TOON` and `MODEL_UNLIT` always keep their colours (Pamacs, the Meszelo, marks of the missions).
Things that move by themselves (`moving`) are hatched on the paper instead of in the world. What is blended in `drawAfter` has no depth and is not drawn: overhead wires, for example, have to go into the G-buffer, at least one pixel wide.
What is drawn in `drawOver` (rain, snow) lies on top of the paper as it is.

## The paint map

Two maps hold the same value: the whole city at 8 m per cell (2816 x 2560 bytes), and 1024 x 1024 m around the player at 1 m per cell. The fine one moves with the player in steps of
64 m, its cells wrap around, and what leaves it is kept in the coarse one.

The value is a slope, not a mask: 0.5 is the edge of the paint, 1 is reached 4.5 m inside, 0 is reached 10 m outside. Each fine cell has four bytes: value, dried value, height of the ground, how high the paint reaches.
The dried value follows the value within 1.3 s; a splat grows for 0.9 s.

**How paint gets onto houses.** A wall looks at the ground 0.8 m in front of it and takes paint from farther away than the ground does, more so the higher the place is: about 5 m at the foot of the wall
and 9 m at 20 m height. Flat roofs and the floors of balconies follow the walls. How high a splat reaches depends on its radius r: 2 (r - 1) metres, from r = 15 m on all the way to the roof. Fresh paint climbs from the street while it dries.

**The border** is watercolour in three washes that lie over each other: a pale one with a dark edge follows the paint, a stronger one and then the real picture follow the drying.

**Whitewash**: `erase` lowers the value but leaves the dried one. A dried value above the value therefore means that colour was covered here. Walls show it as strokes of a brush one metre wide over
the drawing, up to 11 to 15 m, with runs at the lower end; the outlines show through. The ground turns back into the plain drawing. New paint on it is wet again. Only the fine map knows about whitewash; more than about 450 m from the player it becomes plain paper.

| `g.paint` | |
|---|---|
| `splat(x, z, radius, y)` | paints; `y` is the height of the street and may be left out (then: the feet of the player). Sends `paint {pos, radius}` |
| `erase(x, z, radius)` | whitewash. Sends `erase {pos, radius}` |
| `wave(inside(x, z), x, z, speed)` | paints an area as a growing ring, metres per second; `Infinity`: at once |
| `at(x, z)` | 0 pencil .. 1 real, the edge is at 0.5; always 1 in the explore mode |
| `share`, `area` | painted share of the thirteen districts, painted square metres; kept up to date, costs nothing |
| `around`, `sky` | mean of the paint within 90 m of the player; how far the sky has taken colour from it |
| `save()`, `load()` | browser storage, run lengths in 16 steps; return whether it worked |
| `reset()`, `settle()` | everything white; finish all movement at once (pictures, start of a game) |
| `outside`, `uniform` | strength of the pencil world: 1 play, 0 explore, changes within 1.8 s; the vec4 `uPaint` |

Who paints when is decided elsewhere (`game/score.js`, `game/missions.js`, `game/enemy.js`).

## Cost

Counted in the shaders, for one pixel of the internal resolution; there is no graphics card on the machine where this was made, so there are no times.

| Pixel | Reads in the trace | Reads in the drawing |
|---|---|---|
| already real | 4 | 3 |
| wall by day | 14 | 15; at dusk 22, because dark and light strokes are drawn |
| ground | 14 | 15, and 6 more while the view turns from one direction of strokes to the next |
| leaves | 14 | 19 |
| sky | 6 | 19 |
| beside a step in depth | up to 4 more, twigs up to 8 | |
| in the edge of the paint | | 4 more |
| whitewash | | 2 more |

Outside the fine map, about 500 m from the player, each pass reads the coarse map once more. In the explore mode, and before the patterns are ready, no pass runs.

The single strokes are one draw call per region (two or three in most places), together 110 000 to 140 000 small triangles in the inner city if everything is in view; many of them are folded away in the vertex shader. A splat adds one draw call with
at most 520 triangles for less than a second.

Textures: trace 4 bytes per pixel, fine map 4.2 MB, coarse map 7.2 MB, patterns 0.7 MB, edges 0.1 to 0.3 MB per region. Nothing is loaded over the network.

Processor, measured in Node: a growing splat of 18 m 0.05 ms per frame, ten splats per second of 3 m 0.02 ms per frame, a wave over 5.8 square kilometres 2 ms per frame, moving the window of the fine map 2.7 ms (once every 100 m or so),
saving 35 ms, reading back 75 ms.

Two rules that keep the shaders correct on real graphics cards: positions are computed before the first `return`, because the neighbours take differences of them; and the
width of the edge of a wash is limited, because the difference to a pixel that has already returned is undefined.
