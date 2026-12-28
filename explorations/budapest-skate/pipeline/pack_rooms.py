"""What stands in the rooms behind shop windows: draws the things of pipeline/rooms/ and puts them side by side on two sheets.

    python pack_rooms.py [samples] [processes]        about four minutes with 3 processes; what did not change since the last time is taken from BUILD/rooms_cache

Writes web/data/rooms/: high.webp and low.webp (colour, share; for a painted thing the shares of three paints) and things.json:
  sheets   {"high": [width, height], "low": ...}
  things   name -> size [width, height] in metres, foot: height of the lower edge above the foot of the thing, high and low: place on the sheet [x, y, width, height] in texels, first row on top,
           paint, own, open (only there while the shop is open), letters (it must not be mirrored), glow (how much it shines by itself), hang
The game reads them with web/src/world/facade/room_sheet.js and furnishes the shops with outfits.js.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent / "rooms"))
from draw import TOOL, everything, tool  # noqa: E402
from packlib import BUILD  # noqa: E402
from thing import THINGS, common, picture_of  # noqa: E402

OUT = common.DATA / "rooms"
CACHE = BUILD / "rooms_cache"
FINER = 1.25                                                       # drawn so much larger than named, then averaged down
MIPS = 3                                                           # with its two smaller copies a sheet takes 1 + 1/4 + 1/16 of its size, one byte a texel (blocks of 4 x 4 texels)
SHEETS = {"high": (2048, 4.0e6), "low": (1024, 1.5e6)}             # width, most bytes on the graphics chip
BLOCK = 4                                                          # everything lies on this grid; the gap between two things
QUALITY = 84


def draw(name, samples):
    everything()
    return picture_of(name, samples, TOOL, 1, FINER, CACHE)


def place(sizes, width):
    """Skyline: puts the boxes (w, h), tallest first, as low as they go.  -> places, height"""
    line, at = np.zeros(width // BLOCK, int), {}
    for n, (w, h) in sorted(sizes.items(), key=lambda s: (-s[1][1], -s[1][0], s[0])):
        w_, h_ = w // BLOCK + 1, h // BLOCK + 1                     # with the gap
        if w_ > len(line) + 1:
            return None, 1 << 30
        w_ = min(w_, len(line))
        tops = np.max(np.lib.stride_tricks.sliding_window_view(line, w_), axis=1)
        x = int(np.argmin(tops))
        y = int(tops[x])
        line[x:x + w_] = y + h_
        at[n] = (x * BLOCK, y * BLOCK)
    return at, int(line.max()) * BLOCK


def size_at(shape, k):
    return tuple(max(BLOCK, int(round(s * k / BLOCK)) * BLOCK) for s in (shape[1], shape[0]))


def sheet(pictures, width, most):
    """The largest scale at which everything has room.  -> picture [h, w, 4] in sRGB, places"""
    rows = int(most / width / sum(0.25 ** i for i in range(MIPS)) // 16) * 16
    lo, hi = 0.1, 1.0
    for _ in range(12):
        k = (lo + hi) / 2
        lo, hi = (k, hi) if place({n: size_at(a.shape, k) for n, a in pictures.items()}, width)[1] <= rows + BLOCK else (lo, k)
    sizes = {n: size_at(a.shape, lo) for n, a in pictures.items()}
    at, high = place(sizes, width)
    high = -(-(high - BLOCK) // 16) * 16
    page = np.zeros((high, width, 4), np.float32)
    for n, a in pictures.items():
        (x, y), (w, h) = at[n], sizes[n]
        small = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)
        share = np.clip(small[..., 3], 0, 1)
        page[y:y + h, x:x + w, 3] = share
        page[y:y + h, x:x + w, :3] = small[..., :3] / np.maximum(share, 1e-3)[..., None]
    empty = page[..., 3] < 0.04                                     # these take the colour of the next covered texel, so that the smaller copies have no dark seams
    y, x = distance_transform_edt(empty, return_distances=False, return_indices=True)
    page[..., :3] = page[y, x, :3]
    c = np.clip(page[..., :3], 0, 1)
    page[..., :3] = np.where(c > 0.0031308, 1.055 * c ** (1 / 2.4) - 0.055, 12.92 * c)
    print(f"  {width} x {high}, {lo * FINER:.2f} of the named density, {(page[..., 3] >= 0.04).mean():.0%} covered, {width * high * sum(0.25 ** i for i in range(MIPS)) / 1e6:.2f} MB")
    return (page * 255 + 0.5).astype(np.uint8), {n: [*at[n], *sizes[n]] for n in pictures}


def main(samples=160, processes=3):
    everything()
    tool()
    CACHE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(processes) as pool:
        made = dict(zip(THINGS, pool.map(draw, THINGS, [samples] * len(THINGS), chunksize=4)))
    pictures = {n: a for n, (a, _, _) in made.items()}
    table = {"sheets": {}, "things": {}}
    for n, (_, (x0, x1, z0, z1), letters) in made.items():
        t = THINGS[n]
        table["things"][n] = {"size": [round(x1 - x0, 3), round(z1 - z0, 3)], "foot": round(z0, 3), **{q: 1 for q in ("paint", "own", "hang") if t[q]}, **({"open": 1} if t["open_only"] else {}), **({"letters": 1} if letters else {}), **({"glow": t["glow"]} if t["glow"] else {})}
    for name, (width, most) in SHEETS.items():
        page, at = sheet(pictures, width, most)
        table["sheets"][name] = [page.shape[1], page.shape[0]]
        for n, a in at.items():
            table["things"][n][name] = a
        Image.fromarray(page, "RGBA").save(OUT / f"{name}.webp", quality=QUALITY, alpha_quality=90, method=6, exact=True)
        print(f"  {name}.webp {(OUT / f'{name}.webp').stat().st_size / 1e6:.2f} MB")
    (OUT / "things.json").write_text(json.dumps(table, separators=(",", ":")))
    print(f"{len(made)} things, {sum(a.shape[0] * a.shape[1] for a in pictures.values()) / FINER ** 2 / 1e6:.2f} million texels at the named density")


if __name__ == "__main__":
    main(*(int(a) for a in sys.argv[1:3]))
