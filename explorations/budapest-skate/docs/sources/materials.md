# Surface textures

What this step makes: the pictures that cover streets, walls, roofs and the ground, and a few helper pictures for pencil strokes, clouds, water, dirt and
leaves. Everything is in `DATA/tex/`. The list of all files with their numbers is `DATA/tex/materials.json`.

Rebuild everything with `python pipeline/materials.py`. Names of layers as arguments rebuild only these. `python pipeline/materials_extra.py` makes the
helper pictures alone. `python pipeline/materials_check.py` measures the finished files. `python pipeline/materials_preview.py` draws every layer 3 x 3 times
under a low sun into `BUILD/preview/tex/`.

## Sources

Both libraries give their pictures away under CC0 1.0, which means no rights reserved. I read the licence pages on 23 December 2026:
https://docs.ambientcg.com/license/ and https://polyhaven.com/license. The files were downloaded on 23 December 2026, in the size 2k.
The table names the asset of each layer. Its page is https://polyhaven.com/a/NAME or https://ambientcg.com/a/NAME.

| Layer | Metres | Texels | Asset | Used |
|---|---|---|---|---|
| asphalt_smooth | 2 | 512 | Poly Haven `clean_asphalt` | colour, slopes, roughness |
| asphalt_worn | 2 | 512 | ambientCG `Asphalt031` | colour, slopes, roughness |
| asphalt_patched | 4 | 512 | ambientCG `Asphalt031`, Poly Haven `asphalt_track` | grain of the asphalt; patches, trench and cracks by code |
| concrete_smooth | 2 | 512 | Poly Haven `concrete_floor_worn_001` | colour, slopes, roughness |
| concrete_panels | 2.7 | 512 | Poly Haven `concrete_wall_008` | colour, slopes, roughness |
| concrete_rough | 3 | 256 | ambientCG `Concrete044A` | colour, slopes, roughness |
| sett_small | 2.5 | 512 | Poly Haven `patterned_cobblestone` | colour, slopes, roughness |
| sett_large | 2.52 | 512 | ambientCG `PavingStones046` | colour, slopes, roughness |
| paving_slabs | 1.8 | 512 | Poly Haven `concrete_pavement` | colour, slopes, roughness |
| brick_paving | 1.75 | 512 | ambientCG `PavingStones118` | colour, slopes, roughness |
| cobble | 2.4 | 512 | Poly Haven `cobblestone_floor_08` | colour, slopes, roughness |
| gravel | 1.6 | 256 | ambientCG `Gravel041` | colour, slopes, roughness |
| ballast | 1.5 | 256 | Poly Haven `gray_rocks` | colour, slopes, roughness |
| dirt | 2 | 256 | Poly Haven `dirt` | colour, slopes, roughness |
| sand | 2.5 | 256 | ambientCG `Ground054` | colour, slopes, roughness |
| grass_short | 1.4 | 512 | ambientCG `Grass004` | colour, slopes, roughness |
| grass_long | 1.6 | 256 | none | all by code |
| forest_floor | 1.6 | 256 | Poly Haven `dry_decay_leaves` | colour, slopes, roughness |
| autumn_leaves | 1.8 | 256 | ambientCG `Ground040` | colour, slopes, roughness |
| rock | 2.4 | 256 | Poly Haven `marble_rock_01` | colour, slopes, roughness |
| plaster_smooth | 2 | 512 | Poly Haven `plastered_wall` | colour, slopes, roughness |
| plaster_rough | 1.8 | 512 | Poly Haven `white_stucco_02` | colour, slopes, roughness |
| plaster_weathered | 4 | 512 | Poly Haven `medieval_red_brick`, Poly Haven `plastered_wall`, Poly Haven `gravel_concrete` | bricks, plaster and rough coat; the shapes of the holes by code |
| plaster_dirty | 3 | 512 | Poly Haven `worn_mossy_plasterwall` | colour, slopes, roughness |
| limestone_ashlar | 3 | 512 | Poly Haven `sandstone_blocks_08` | colour, slopes, roughness |
| limestone_rough | 3 | 512 | Poly Haven `sandstone_blocks_05` | colour, slopes, roughness |
| sandstone | 3 | 256 | Poly Haven `sandstone_cracks` | colour, slopes, roughness |
| granite | 1.2 | 256 | ambientCG `Granite002A` | colour, slopes, roughness |
| marble | 1.6 | 256 | ambientCG `Marble001` | colour, slopes, roughness |
| brick_red | 1.6 | 512 | Poly Haven `red_brick` | colour, slopes, roughness |
| brick_old | 2 | 512 | Poly Haven `medieval_red_brick` | colour, slopes, roughness |
| brick_yellow | 2.4 | 256 | ambientCG `Bricks105` | colour, slopes, roughness |
| roof_beaver | 2.16 | 512 | none | all by code |
| roof_interlocking | 2.6 | 256 | Poly Haven `clay_roof_tiles_03` | colour, slopes, roughness |
| roof_old | 2.16 | 256 | none | all by code |
| roof_slate | 1.8 | 256 | Poly Haven `grey_roof_tiles_02` | colour, slopes, roughness |
| roof_copper | 2.4 | 256 | none | all by code |
| roof_zinc | 2.4 | 256 | none | all by code |
| roof_bitumen | 3 | 256 | none | all by code |
| roof_zsolnay | 2.16 | 256 | none | all by code |
| metal_corrugated | 1.216 | 256 | none | all by code |
| metal_painted | 1.5 | 256 | Poly Haven `green_metal_rust` | colour, slopes, roughness |
| metal_rusted | 1.6 | 256 | ambientCG `Rust008` | colour, slopes, roughness |
| wood_planks | 1.2 | 256 | Poly Haven `brown_planks_03` | colour, slopes, roughness |
| wood_parquet | 1.8 | 256 | ambientCG `WoodFloor053` | colour, slopes, roughness |
| wood_painted | 1.6 | 256 | Poly Haven `distressed_painted_planks` | colour, slopes, roughness |
| fabric | 1 | 256 | ambientCG `Carpet016` | colour, slopes, roughness |
| bark | 1.2 | 256 | ambientCG `Bark007` | colour, slopes, roughness |
| moss | 1 | 256 | ambientCG `Moss002` | colour, slopes, roughness |
| snow | 2.5 | 256 | ambientCG `Snow010A` | colour, slopes, roughness |
| terrazzo | 1 | 256 | ambientCG `Terrazzo005` | colour, slopes, roughness |
| tiles_white | 1.2 | 256 | ambientCG `Tiles107` | colour, slopes, roughness |
| keramit | 1.6 | 512 | none | all by code |
| paving_blocks | 2.4 | 512 | Poly Haven `herringbone_pavement_03` | colour, slopes, roughness |
| concrete_washed | 1.5 | 256 | ambientCG `Concrete025` | colour, slopes, roughness |
| gravel_path | 3 | 512 | ambientCG `Ground062L` | colour, slopes, roughness |
| cliff | 12 | 256 | Poly Haven `marble_cliff_05` | colour, slopes, roughness |

The helper pictures (hatching, paper, noise, clouds, water, dirt, leaves) are drawn by code and use no source. The way to mix two kinds of noise for clouds follows
the talk "The real-time volumetric cloudscapes of Horizon Zero Dawn" (Schneider 2015). The texts and code of this step are our own.

Not in the texture lists of the two libraries: leaves of our tree species, red clay roofs with beaver-tail tiles, Zsolnay tiles, and keramit (the yellow glazed bricks of old
Budapest streets). These are drawn by code. The nearest matches on ambientCG are three single leaves of other plants (`Leaf001` to `Leaf003`) and grey roof tiles shaped like
scales (`RoofingTiles001`, `002`, `004`, `005`). I did not search the 3D models of Poly Haven for leaves. A search for photos of keramit on Wikimedia Commons was refused twice (server
busy, then too many requests), and I stopped. So the keramit layer follows general knowledge: yellowish glazed bricks of 20 x 10 cm. It has not been compared with a photo.

## How a layer is made

1. `materials_fetch.py` downloads the maps of an asset once: colour, slopes, roughness, heights and shade in hollows.
2. `materials_layers.py` holds one line for each layer: which asset, how many metres it covers, the wanted colour, and how much its contrast is changed.
3. Slow changes of brightness are divided out, because they would show the repeat. The mean colour is set to a plausible value. Plaster, painted metal, painted
   wood, fabric and Zsolnay tiles are set to grey, so that the game can give them any colour.
4. The heights are worked out from the slopes. So both always agree, and heights are in metres. The shade in hollows comes from the
   asset where it has one, otherwise it is worked out from the heights. Six assets had slopes with a wrong zero, so that the whole surface leaned by 2 to 13 degrees. This
   lean is taken out.
5. Surfaces without a good scan are built by `materials_gen.py`: every tile, brick or blade of grass is placed with its own height, tilt and colour.
   Slopes and shade come from these heights.
6. `materials.py` makes the files, reads them again, and writes the numbers of what it has read into the list.

## Files and how to read them

Layers near the skater have 512 texels, layers that are mostly seen from afar have 256 (`texels` in the list). `slot` is the place among the layers of the same
size, for two pairs of texture arrays. `layer` is the place in the whole list.

- `NAME_a.webp`: 512 x 512, colour in sRGB. Row 0 is the upper edge.
- `NAME_b.webp`: a grey picture that holds six maps side by side, 2 n wide and 1.5 n high (n = `texels`). Upper part: slope to the right, slope upwards, each
  n x n. Lower part: roughness, shade in hollows, height, tint, each n / 2 x n / 2.

Why not two pictures with four channels each: WebP keeps colour at half the resolution. I tested five materials. Slopes kept in red and green were wrong by 4.3
to 11.2 degrees and lost the fine grain. As a grey picture they were wrong by 3.1 to 4.4 degrees, at the same file size in total.

Values: slope = (2 * value - 1) * `normal`. Height in metres = (value - 0.5) * `height`. Roughness and shade are used as they are. The third part of the normal is
sqrt(max(0.01, 1 - x * x - y * y)). The limit is needed, because compression makes a few slopes longer than 1.

Load each picture with `createImageBitmap(blob, {colorSpaceConversion: "none", premultiplyAlpha: "none"})` and draw it once into its slot:

```glsl
// viewport n x n; a = colour picture with linear filter, b = grey picture; row 0 of the picture becomes row 0 of the texture
float low(ivec2 p, int k) {            // map k of the lower part, enlarged; wraps, so that neighbours in the picture do not mix
  int h = n / 2; vec2 q = (vec2(p) + 0.5) * 0.5 - 0.5; ivec2 i = ivec2(floor(q)); vec2 f = fract(q);
  float v[4]; for (int c = 0; c < 4; c++) v[c] = texelFetch(b, ivec2(k * h, n) + (i + ivec2(c & 1, c >> 1) + h) % h, 0).g;
  return mix(mix(v[0], v[1], f.x), mix(v[2], v[3], f.x), f.y);
}
ivec2 p = ivec2(gl_FragCoord.xy);
outA = vec4(texture(a, (vec2(p) + 0.5) / float(n)).rgb, low(p, 2));                                 // height in alpha
outB = vec4(texelFetch(b, p, 0).g, texelFetch(b, p + ivec2(n, 0), 0).g, low(p, 0), low(p, 1));      // slopes, roughness, shade
```

I ran this code in Chromium (WebGL2 in software) on one layer of each size and compared the result with a separate calculation. The largest difference was half a step of 255.

Coordinates on a surface: s = metres to the right / `size`, t = - metres upwards / `size`. The slopes then point right and up.

Colours: the near ground should agree with the far ground, which is drawn from a map of colours. So use texture / `albedo` * wanted colour. `albedo` is
the mean colour of the layer, linear. For layers with `tint` the wanted colour is that of the house. In `plaster_weathered` only the plaster takes the colour of the house,
not the bare bricks. The share is smoothstep(`tint_above`[0], `tint_above`[1], height value), and the divisor is `albedo_tinted`.

`roof_zsolnay` has an exact grid, so that the game can give every tile its own colour. One repeat has 12 tiles across and 14 rows on 2.16 m. A tile is 0.18 m wide, a
row is 2.16 / 14 m high, odd rows are shifted by half a tile, and the round end is 0.062 m high. To find the tile of a point (x to the right, y up the roof),
try down = 0, 1, 2, 3 and take the first that fits: row = floor(y / gauge + 0.12) - down; shift = 0.5 * (row mod 2); column = floor(x / 0.18 - shift);
u = (x - (column + 0.5 + shift) * 0.18) / 0.09; it fits if y - row * gauge > 0.062 * (1 - sqrt(1 - u * u)).

## Helper pictures

All are described under `extras` in the list: `side` is the size of one map, `columns` and `maps` say where each map lies in the picture.

- `hatch.webp`: pencil strokes in six tones, 1024 x 1024 each, to be shown at one texel per pixel. Every darker tone keeps the strokes of the lighter ones and adds more.
  Tones 1 to 3 have one direction, 4 and 5 add strokes across, 6 adds a third direction. To shade a point, take its darkness, find the two tones between which it
  lies (mean ink in `ink`, 0 = paper), and blend them. The strokes differ in length, pressure, width, bend and angle. Graphite stays where the pressure reaches down to the paper,
  so all strokes share the grain of one sheet.
- `paper.webp`: tooth of the paper, two sets of soft patches of about 16 texels, streaks. In each map all values are equally frequent.
- `blue.webp`: 512 x 512 noise without slow changes (blue noise), stored without loss. All values are equally frequent.
- `clouds.bin.gz`: 128 x 128 x 64 bytes, order z, y, x, repeats in all directions. It holds 64 different steps, which saves half the size.
- `water.webp`: slopes of two water surfaces, one repeat covers 36 m (swell) and 3 m (ripple), wind to the right. slope = (2 * value - 1) * `range`, with a standard deviation of 1. Scale it with the
  wind, about 0.03 to 0.15.
- `grime.webp`: 0 = clean, 1 = dirty. Streaks below a sill or cornice (upper edge = sill), splash zone (lower edge = ground), blotches, long runs below a broken
  gutter. All repeat to the sides, blotches also upwards.
- `leaves_a.webp` (colour and shape) and `leaves_b.webp` (slope to the right | slope upwards): 4 x 4 cells of 256 texels: single leaves and twigs of lime, plane, horse chestnut, maple, oak, robinia
  and pine, and a bare twig. Stems start in the middle of the lower edge of a cell. The last cell is empty.

## Measured quality

Size: 57 layers take 4.42 MB, the helper pictures 3.0 MB (hatching 1.71, clouds 0.50, blue noise 0.26, paper 0.21, leaves 0.18, dirt 0.08, water 0.07), together 7.45 MB. The
texture arrays take 88 MB on the graphics card with their smaller versions: 23 layers of 512 texels and 34 of 256. The helper pictures come on top of that.

`materials_check.py` reads the finished files with OpenCV, which has its own decoder, and measures them without the code that made them. Results of 23 December 2026:

| Measured | Result |
|---|---|
| Mean brightness, linear | plaster 0.36 to 0.45, asphalt 0.08 to 0.10, grass 0.08, brick 0.16 to 0.25, limestone, sandstone, granite, marble and rock 0.31 to 0.49: all inside the wanted ranges |
| Slow changes of brightness inside a tile | below 5 % in 53 layers, 5 to 6 % in weathered plaster, copper and the two clay roofs with round tiles |
| Change over the edge of a tile against the strongest line inside | colour at most 1.17, slopes at most 1.26 (1 = as strong as the strongest joint inside) |
| Lean of the whole surface | below 1.4 degrees, 2.8 to 3.3 degrees on the roofs with round tiles, which overlap and really lean |
| Slopes against heights | correlation 0.55 to 0.98. Exceptions: granite is polished flat, and in long grass the slopes are those of the single blades |
| Slopes that compression made longer than 1 | at most 0.9 % of the texels (rough limestone) |
| Hatching, mean ink of the six tones | 0.09, 0.19, 0.32, 0.48, 0.65, 0.82; ink that is lost from one tone to the next: 0.003 to 0.006 |
| Blue noise, power of slow changes | 0.00006 of the average; white noise would have 1 |
| Clouds, change over the seam against inside | 0.90, 0.99, 1.06 along z, y, x |

The build itself compares each file with the surface before compression. Colours are off by 1 to 8 of 255. Slopes are off by 0.6 to 6 degrees in the layers of 512 texels.
In the layers of 256 texels the loss is larger, up to 17 degrees in fallen leaves and long grass, which have the finest and steepest detail.

The test for seams was tried on pieces cut out of nine tiles, which do have a seam. It gave 1.4 to 2.5 for rock, setts, brick, wood, gravel, plaster and roofs. It cannot tell a seam
in fine asphalt (1.07) and hardly in short grass (1.2 to 1.3).

I looked at every layer as a finished file, 3 x 3 tiles under a sun 16 degrees above the surface, and at every helper picture. I saw no seams.

## What is weak or not checked

- Repeats can be seen where a tile has large single features: patched asphalt and weathered plaster (every 4 m), rock (every 2.4 m), marble veins, light streaks in dirty plaster,
  darker tufts in long grass (every 1.6 m).
  Use these layers only in places, blended with the plain ones, or shift the tile by chance from cell to cell.
- Colours are plausible values, not measured in Budapest. No layer has been compared with photos of the city.
- Keramit, beaver-tail tiles and Zsolnay tiles are drawn by code from general knowledge of their size and shape.
- Leaves are drawn from outlines, not scanned.
- Nothing has been tried on a real graphics card or inside the game.
