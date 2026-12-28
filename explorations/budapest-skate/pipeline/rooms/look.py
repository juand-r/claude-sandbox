"""Contact sheet of the things, to look at while modelling:   python rooms/look.py out.png [columns] [samples] [name or part of a name ...]"""
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image, ImageDraw

from draw import ROOM, TOOL, everything, tool
from thing import THINGS, picture_of


def main(out, columns=8, samples=24, *want):
    everything()
    tool()
    names = [n for n in THINGS if not want or any(re.search(w, n) for w in want)]
    with ThreadPoolExecutor(3) as pool:
        made = list(pool.map(lambda n: picture_of(n, samples, TOOL, 1), names))
    size, tiles = 210, []
    for n, (a, box, _) in zip(names, made):
        t = THINGS[n]
        rgb = a[..., :3]
        if t["paint"]:                                             # with example paints
            rgb = rgb @ np.array([[0.36, 0.06, 0.06], [0.22, 0.11, 0.05], [0.80, 0.78, 0.74]])
        c = rgb + (1 - a[..., 3:]) * np.array(ROOM)
        c = np.where(c > 0.0031, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - 0.055, 12.92 * c)
        im = Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8))
        k = min((size - 4) / im.width, (size - 18) / im.height)
        im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
        tile = Image.new("RGB", (size, size), (70, 66, 60))
        tile.paste(im, ((size - im.width) // 2, 16))
        ImageDraw.Draw(tile).text((3, 2), f"{n} {box[1] - box[0]:.2f}x{box[3] - box[2]:.2f} {a.shape[1]}x{a.shape[0]}", fill=(255, 230, 150))
        tiles.append(tile)
    rows = -(-len(tiles) // columns)
    page = Image.new("RGB", (columns * size, rows * size))
    for i, t in enumerate(tiles):
        page.paste(t, (i % columns * size, i // columns * size))
    page.save(out)
    print(len(names), "things,", sum(a.shape[0] * a.shape[1] for a, *_ in made) / 1e6, "million texels")


if __name__ == "__main__":
    main(sys.argv[1], *(int(v) for v in sys.argv[2:4]), *sys.argv[4:])
