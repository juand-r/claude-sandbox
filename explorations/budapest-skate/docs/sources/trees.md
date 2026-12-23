# Sources of the vegetation

## Bark
Photographs of bark from Poly Haven, all under CC0 (https://polyhaven.com/license). Downloaded on 23 December 2026 through `https://api.polyhaven.com/files/<name>`
as 1k pictures (colour and normal). `pipeline/trees/bark.py` turns them into brightness and normal; the colours of the bark are our own (`pipeline/trees/species.py`).

| Used for | Address | Author | Published |
|---|---|---|---|
| Planes | https://polyhaven.com/a/japanese_sycamore | Charlotte Baglioni | 2023-03-16 |
| Hackberries | https://polyhaven.com/a/japanese_hackberry_bark | Charlotte Baglioni | 2023-06-13 |
| Limes, ashes, maples (furrowed) | https://polyhaven.com/a/tree_bark_03 | Rob Tuytel | 2019-03-26 |
| Robinias, poplars, willows, oaks (deep) | https://polyhaven.com/a/bark_willow_02 | Charlotte Baglioni | 2023-03-21 |
| Beeches, hornbeams, cherries (smooth) | https://polyhaven.com/a/chinese_hackberry_bark | Charlotte Baglioni | 2025-07-15 |
| Pines | https://polyhaven.com/a/pine_bark | Dimitrios Savva | 2023-09-05 |

Birch bark is painted by code (`pipeline/trees/bark.py`).

## Everything else is our own
- Shapes of the trees: grown by `pipeline/trees/grow.py`. The growth by competing for free points in space follows the idea of A. Runions, B. Lane and P. Prusinkiewicz,
  "Modeling Trees with a Space Colonization Algorithm" (2007); the program is written from scratch.
- Leaves and twigs: drawn by code (`pipeline/trees/leaves.py`, `pipeline/trees/twigs.py`); the outline and size of each species' leaf are our own drawing from general knowledge, not traced from a picture.
- Grass, flowers, fallen leaves, tree pits: made in the shader (`web/src/world/grass_shaders.js`).

## Places of the trees
Single trees, their species and the canopy of the forests come from the objects step of the pipeline (`objects.pkl`); its sources are listed with that step.
Hedges come from the lines of the ground step (`pipeline/ground_lines.py`, OpenStreetMap `barrier=hedge`, ODbL). A share of the guessed fences between gardens is drawn as a hedge: that is an assumption, not data.
