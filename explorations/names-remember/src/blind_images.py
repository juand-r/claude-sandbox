"""Draw the coded images for the blind raters. Nothing on an image says where it is or which group it is in.

Each image shows one townland (or one part of a big one) at 1 metre per pixel, with
the outline of the townland and rulers in metres, so that marks can be read off.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio.features
from PIL import Image, ImageDraw, ImageFont
from rasterio.transform import from_origin
from scipy.ndimage import gaussian_filter, zoom
from shapely.geometry import box

import grid
import names
from common import CELL, PRIVATE
from render import FONT, shade

MARGIN_M = 40
MAX_SIDE_M = 1500      # larger townlands are cut into overlapping parts
OVERLAP_M = 120
PX = 1.0               # metres per pixel
DASH_M = 6
VISIBLE_M = 60         # land further than this outside the townland is blanked
BLANK = 0.75
EDGE = 34              # pixels for the ruler


STYLE = "tint"         # "tint" (light and shadow with colour) or "grey" (local height only)


def relief(survey, left, top, w, h, style=None):
    """Colour picture of relief: light and shadow for shape, brown for raised and blue for sunken ground."""
    pad = 80
    z = grid.window(survey, left - pad, top + pad, w + 2 * pad, h + 2 * pad)
    ok = np.isfinite(z)
    if not ok.any():
        return None, None
    base = np.nanmean(z)
    f = np.where(ok, z - base, grid.smooth(z - base, ok, 40)).astype("float32")
    local = f - grid.smooth(f, ok, 9)       # 9 m keeps banks and ditches, drops hills
    k = CELL / PX
    if (style or STYLE) == "grey":
        g = np.clip(zoom((f - grid.smooth(f, ok, 12)).astype("float32"), k, order=1) / 1.2 + 0.5, 0, 1)
        p = round(pad / PX)
        m = zoom(ok.astype("float32"), k, order=0) > 0.5
        return np.repeat(g[..., None], 3, 2)[p:-p, p:-p], m[p:-p, p:-p]
    big = zoom(gaussian_filter(f, 0.45), k, order=3)
    hs = 0.55 * shade(big, PX, azimuths=(315,), exaggeration=3.5) + 0.45 * shade(big, PX, exaggeration=3.5)
    flat = 0.55 * np.sin(np.radians(35)) + 0.45 * np.sin(np.radians(35))
    hs = np.clip(0.62 + (hs - flat) * 1.25, 0, 1)
    loc = np.tanh(zoom(local, k, order=1) / 0.25)[..., None]     # strong for faint banks, flat for big ones
    up, down = np.array([0.80, 0.45, 0.10]), np.array([0.10, 0.35, 0.85])
    grey = np.array([0.93, 0.93, 0.90])
    tint = np.where(loc > 0, grey + (up - grey) * loc * 0.9, grey + (down - grey) * -loc * 0.9)
    p = round(pad / PX)
    m = zoom(ok.astype("float32"), k, order=0) > 0.5
    return (hs[..., None] * tint * 1.12)[p:-p, p:-p], m[p:-p, p:-p]


def draw(geom, left, top, w, h, style=None):
    """The picture for a rectangle, finest survey first, with outline and rulers."""
    W, H = round(w / PX), round(h / PX)
    out, have = np.zeros((H, W, 3)), np.zeros((H, W), bool)
    for s in grid.SURVEY_ORDER:
        if have.all():
            break
        im, m = relief(s, left, top, w, h, style)
        if im is not None:
            new = m[:H, :W] & ~have
            out[new] = im[:H, :W][new]
            have |= new
    inside = rasterio.features.rasterize([geom.buffer(VISIBLE_M)], (H, W), transform=from_origin(left, top, PX, PX)) > 0
    out[~inside | ~have] = BLANK
    im = Image.fromarray((np.clip(out, 0, 1) * 255).astype("uint8"))
    d = ImageDraw.Draw(im)
    for g in getattr(geom, "geoms", [geom]):
        for ring in [g.exterior, *g.interiors]:
            for s in np.arange(0, ring.length, 3 * DASH_M):     # dashed, so it cannot be taken for a bank
                a, b = ring.interpolate(s), ring.interpolate(s + DASH_M)
                d.line([(a.x - left) / PX, (top - a.y) / PX, (b.x - left) / PX, (top - b.y) / PX], fill=(255, 0, 200), width=1)
    full = Image.new("RGB", (W + EDGE, H + EDGE), (255, 255, 255))
    full.paste(im, (EDGE, EDGE))
    d, font = ImageDraw.Draw(full), ImageFont.truetype(FONT, 12)
    for v in range(0, W, 50):
        big = v % 100 == 0
        d.line([EDGE + v, EDGE - (8 if big else 4), EDGE + v, EDGE], fill=0)
        if big:
            d.text((EDGE + v - 9, 8), str(v), fill=0, font=font)
    for v in range(0, H, 50):
        big = v % 100 == 0
        d.line([EDGE - (8 if big else 4), EDGE + v, EDGE, EDGE + v], fill=0)
        if big:
            d.text((1, EDGE + v - 7), str(v), fill=0, font=font)
    return full, (have & inside).sum() / inside.sum()


def parts(geom):
    """Rectangles that cover a townland, snapped to the grid."""
    l, b, r, t = geom.bounds
    l, b = CELL * np.floor((l - MARGIN_M) / CELL), CELL * np.floor((b - MARGIN_M) / CELL)
    r, t = CELL * np.ceil((r + MARGIN_M) / CELL), CELL * np.ceil((t + MARGIN_M) / CELL)

    def cuts(a, z):
        n = max(1, int(np.ceil((z - a - OVERLAP_M) / (MAX_SIDE_M - OVERLAP_M))))
        side = CELL * np.ceil(((z - a) + (n - 1) * OVERLAP_M) / n / CELL)
        return [(a + i * (side - OVERLAP_M), side) for i in range(n)]
    out = []
    for x, w in cuts(l, r):
        for y, h in cuts(b, t):
            if box(x, y, x + w, y + h).intersection(geom).area > 2000:
                out.append((x, y + h, w, h))
    return out


def render_one(job):
    code, geom, folder, style = job
    rows = []
    for k, (l, t, w, h) in enumerate(parts(geom)):
        im, cover = draw(geom, l, t, w, h, style)
        if cover < 0.05:
            continue
        f = f"{code}{'abcdefghijklmnopqrstuvwxyz'[k]}"
        im.save(folder / f"{f}.png", compress_level=4)
        rows.append((f, code, l, t, w, h))
    return rows


def render_all(key, folder, style=None, workers=4):
    """Draw every part of every townland in the key; return the table that maps images back to the ground."""
    _, _, _, geom = names.load()
    folder.mkdir(parents=True, exist_ok=True)
    jobs = [(c, geom[i], folder, style) for c, i in zip(key.code, key.townland)]
    with ProcessPoolExecutor(workers) as ex:
        rows = [r for rs in ex.map(render_one, jobs, chunksize=4) for r in rs]
    return pd.DataFrame(rows, columns=["image", "code", "left", "top", "width", "height"])


if __name__ == "__main__":
    # python src/blind_images.py KEY FOLDER [STYLE]; the folder lies outside the project so that
    # raters who list it find nothing but pictures
    key = pd.read_csv(PRIVATE / f"{sys.argv[1]}_key.csv")
    m = render_all(key, Path(sys.argv[2]), *sys.argv[3:4])
    m.to_csv(PRIVATE / f"{sys.argv[1]}_map.csv", index=False)
    print(len(m), "images for", key.code.nunique(), "townlands; widest", m.width.max(), "tallest", m.height.max())
