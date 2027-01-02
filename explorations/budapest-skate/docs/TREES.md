# Vegetation

Trees, forests, hedges, grass, flowers, fallen leaves. Two features: `Trees` (`web/src/world/trees.js`) and `Grass` (`web/src/world/grass.js`).

## From data to picture

| Step | File | What it does |
|---|---|---|
| Shapes | `pipeline/trees/` (`build.py`) | grows 30 shapes and paints leaves, twigs and bark -> `web/data/trees/` (`models.bin`, three `.webp`, `trees.json`) |
| Places | `pipeline/pack_trees.py` | `objects.pkl` (trees, forests) and the parts of the ground step (`ground_cache/part`, hedges) -> arrays `tr*`, `tf*` in each region file |
| Growing | `web/src/world/tree_field.js` | in the city worker: puts trees on the ground, grows forests from a map with 8 m cells |
| Low plants | `web/src/world/tree_ground.js` | what grows on which look of the ground (`PLANTS`); in the city worker: squares of 4 m with something on them, which tree drops its leaves where, turn of tree pits |
| Drawing | `trees.js`, `tree_shaders.js`, `tree_models.js`, `tree_impostors.js` | levels of detail, seasons, wind, shadows |
| Collision | `tree_trunks.js` | trunks and hedges within 60 m of the skater become part of `g.solid.world` |

Rebuild the shapes with `pipeline/trees/build.py`. The places of the whole city are one command: `pipeline/pack_trees.py` (10 seconds of computing, 700 MB of memory). It writes the part `trees`
of every region, which `pipeline/pack.py base` then joins with the other parts; 604 thousand trees, 254 km of hedges and 35 km2 of forest (count of 23 December 2026; version 6 has 769 thousand trees, 272 km of hedges and 46 km2 of forest) add 4.5 MB to all region files together (39 kB to the largest).
Afterwards run `pipeline/pack_albedo.py k/n` and `pack_albedo.py base` again: the pictures of the far ground show the same forests.
It reads `objects.pkl`, the canopy map of the objects step and the hedges from `ground_lines.py part`, and stops when one of them is missing.

## The shape of a crown
A real crown is no ball: its leaves stand in masses at the ends of the boughs, and between them one sees the sky, the fork of the trunk and dark hollows. `grow.py` strews the points that pull the branches in such masses
(`masses`, `mass_size` and `uneven` of a `Habit`; `_lumps_in_masses`): first at the tip of the trunk, then always where the most room is, at the end of a bough or on the rim. The boughs differ in length, and the side with more
light has longer ones. Conifers of closed outline, clipped globes, columns, bushes and hedges keep the even crown (`masses` = 0). Points strewn anywhere between the masses are wrong: they make single twigs without wood.
The large cards of the light mesh are drawn at 0.9 of their size there (`TIGHT` in `build.py`), or they would close the gaps that the near mesh has.
How much a crown resembles a ball: overlap of its outline with the ellipse around it, mean of four sides. Closed crowns had 0.86 to 0.93, crowns in masses have 0.65 to 0.80 (`tests/test_tree_shapes.py` keeps the limit at 0.82).

Which shape a tree gets (`choose()` in `tree_models.js`): all shapes of its species whose height differs by less than a third take part in a lot, so that neighbours differ without more pictures. `vase_s` is a small
tree that forks low into four boughs, `young_s` a thin and open street tree. The width of a crown comes from satellite pictures and is too large for small trees; more than the width of the shape counts only by its root (`crownWidth()`).

## How a tree leans
Few trees stand quite upright. On photographs of six streets (KartaView, 2018 to 2023, looked at by eye on 2 January 2027) about half of some twenty trunks lean towards the road, mostly by 2 to 12 degrees, old planes before high houses by 10 to 15
(Bartók Béla út). About a quarter stand upright within 2 degrees, and a few lean away from the road. An angle read from such a photograph is uncertain by about 3 degrees. Higher up the trunks grow upright again.

`lean()` in `tree_field.js` gives every tree an amount and a direction when the region is read; nothing is packed for it. The map of visible sky of the region tells where the light comes from: the sky 6 and 10 m to both sides of the trunk is compared.
In a street that points away from the houses, over the road. The amount grows with the height of the tree (3 to 13 m), so a young one hardly leans; a part that chance decides comes on top, and in parks and woods there is only that part.
Poplars, conifers, ginkgos and clipped globes get a third of it. Hedges stand straight. Counted in nine regions: half of the trees lean by more than 2.4 degrees at the foot, one in ten by more than 5 to 7, none by more than 12.4.
The numbers stand in `LEAN`.

The tree is pushed over, not turned: every point moves aside by lean x height x (1 - 0.35 x height / height of the tree) (`leanAt`, `BEND`), so the foot stays in its pit and the crown comes upright. Five things use the same function:
the meshes, the pictures for the distance (each corner moves as far as the axis of the tree does at its height), the outlines for the shadow maps, the trunks that one can hit, and the pencil drawing, which draws the same meshes and pictures. So a tree does not
jump where its mesh becomes a picture.

The record keeps the lean in bits that were free (see the head of `tree_field.js`), so the trees take no more memory.

## Levels of detail of a tree
1. **Mesh** (3000 to 7000 triangles) while the tree is higher than 430 pixels: tubes of bark and cards with twigs.
2. **Light mesh** (400 to 2100 triangles) down to 125 pixels. Every bough goes on until its last card of twigs is near (`light_tubes()` in `mesh.py`); wood that ended at a smallest thickness left twigs in the air in winter, up to 11 m beyond the bough. It has fewer, larger cards; `dense` in `trees.json` thins them so that the crown lets as much light through as the full one.
3. **Picture**: a shallow pyramid of four triangles (two flat ones beyond 420 m) with one of 16 views (8 at eye height, 5 from 35 degrees, 3 from 68 degrees). The two nearest directions and heights are mixed by dithering.
   All of them are drawn with one call for each view, 64 trees to an instance.

The levels change into each other with a dither pattern that temporal anti-aliasing smooths. Where many trees stand close together, all distances shrink (`tight`) until the meshes
in the picture fit into 210 thousand triangles (times `q.trees`). In the distance the woods become thinner and the remaining trees wider.

The views are not downloaded. The browser takes them from the light mesh when a shape is first needed, and again when the leaves come or fall; the graphics chip presses them into
BC5 blocks where it can (`core/compress.js`). The same is done for four outlines as the sun sees them; these throw the shadows. Only trees within 42 m throw the shadow
of their mesh, into the first cascade.

The records of the trees lie in one texture that starts with 128 rows (2 MB) and grows when a region needs more; the Buda hills need the most, 326 rows at 2000 m.

## Coverage of leaves
Edges are decided by comparing the coverage of the twig picture with a noise that changes every frame. The smaller versions of a picture hold the mean coverage and are used as they
are, so a crown keeps its density at every distance and nothing shimmers. A test checks that the mean stays the same.

## Seasons
`core/season.js` gives the share of leaves and of autumn colour on each day. Each species has its own shift (chestnuts turn first, willows and planes last), and each tree its own small
deviation. `tree_models.js` writes one row of colours for each species into a small texture that all shaders read.
Two numbers bring the colours of the species table to photographs of Budapest (median of the green in 329 of them: 73, 92, 49): `OLIVE` in `core/season.js` takes green out of leaves and lawns, and `FRESH` in `tree_models.js` says how
far the leaves of April go towards the pale green of buds (a fifth of the way, or crowns glow).

## Low plants
Nothing is stored for a blade of grass. For each square of 4 m within 42 m the vertex shader throws tufts that are always the same ones, and finds the ground in a map (384 x 384 texels,
96 m) that is drawn from above when the camera has moved on by 8 m. A tuft is six strips of five blades, three flowers or six fallen leaves. Where the blades end, nothing changes in colour,
because the ground shader uses the same function (`lawn()` in `grass_shaders.js`) and the same colours (`ground_look.py`). Yards and gardens have places without grass (`trodden()`), and the
blades leave them out.
How a lawn goes through the summer depends on its base colour in `ground_look.py`: where green is more than 1.6 times red it is watered and only patches dry out (parks, squares), below 1.3 it turns yellow
as a whole (verges, meadows). Photographs of July show 1.45 to 1.9 for lawns in the sun. Plants write the roughness 1; the light pass (`MATT` in `passes.js`) then leaves out most of the shine of the sky,
which otherwise turned lawns turquoise at dusk.

`in_landmarks.py` leaves out trees whose trunk stands in a model, and those through the middle of whose crown a model goes; a tree beside a landmark is cut back to the room it has (`ROOM` in `pack_trees.py`).

## Checks
- `node --test tests/trees.test.mjs`: placement, forests, squares, texture blocks. `python tests/test_trees.py`: the packer. `node tests/trees.page.mjs`: pressed pictures equal the drawn ones.
- `g.trees.only = 0 | 1 | 2` in the console draws every tree with one level of detail, to compare them.

## Cost
Counted with the trees of the whole city and the real drawing code, but without a browser: 1920 x 1080, tier high, mean of a frame over all views (picture, shadow maps at their intervals,
reflections). Grass and leaves on the ground come on top: 4 to 5 draws and at most 45 to 105 thousand triangles, only in the picture itself.

| Place | Trees loaded | Draws | Triangles |
|---|---|---|---|
| Andrassy ut | 42 000 | 14 | 172 000 |
| City Park | 55 000 | 27 | 164 000 |
| Margaret Island | 71 000 | 24 | 151 000 |
| Inside the forest of the Buda hills | 307 000 | 28 | 527 000 |
| Above the Buda hills | 257 000 | 4 | 204 000 |

The inside of the forest is the only place above the budget of 500 thousand triangles; there are few houses there.

The main thread needs 0.2 to 0.3 ms for one frame in Pest and 0.8 ms inside the forest (processor time in node, not in a browser). Shapes and pictures of twigs and bark are 2.8 MB on the wire.

## Light on leaves
Crowns are drawn on cards and pictures, which are flat. Two things hide that in the light pass (`render/passes.js`): `extra` tells how deep a leaf of a picture lies behind the surface that
was drawn, and the shadow is looked up with some play in the depth, more of it further away. Without the play, shadows of twigs run over the crowns as long stripes along the light.
The shadow of a far tree has holes about a hand wide (`SPOTS` in `tree_shaders.js`), because the outline of the light mesh is denser than a real crown.

In the hollows of a crown, where the baked light is low, leaves get less of the sun too (`LEAF_HOLLOW` in `passes.js`): the twigs that shade them are finer than any shadow map.

## Open points
- Two trees of the same shape side by side differ only by turn, size and colour; a species has one to seven shapes of all heights, two or three of them for one height.
- Beyond 2.5 to 2.9 km there are no trees; from there on the far ground carries the colour and the height of the woods.
- Fallen leaves lie on the ground only within 42 m; further away the ground keeps its summer look in October.
- Nothing grows in the city's flower boxes and on its balconies.
