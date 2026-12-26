"""Stage 2, colours of the ground for the distance: web/data/far/g_<rx>_<rn>.webp (256 x 256, 4 m per pixel) and ground.webp (16 m, the grid of far.bin),
with ground_first.webp of half the size, which stands in for it until the title can be left.

Colour: sRGB, as average of the ground class, darkened where little sky is seen.  Alpha: 0 = open water, 1 = no trees, above: height of the canopy * 255 / 24 m.
Usage: pack_albedo.py k/n   (regions, split over n processes), then pack_albedo.py base.  Needs pack_trees.py (forests) and pack_sky.py.
"""
import sys

import numpy as np
import rasterio.features
import rasterio.transform
import shapely
from PIL import Image, ImageDraw

import common
import ground_look
import packlib as P
import squares
from pack_ground import load_part

FINE = 1024                                                        # pixels per region while drawing (1 m)
COLOURS = np.array([ground_look.LOOKS[n][1] for n in ground_look.NAMES], np.float32)
CROWN = (0.040, 0.060, 0.020)                                      # leaves from above in summer
WOOD = 0.93                                                        # share of the ground that a closed forest covers
STEPS = 12                                                         # heights of crowns in the alpha channel; few, because it is stored without loss: a lossy one makes water of dry ground (0 and 1)


def srgb(a):
    a = np.clip(a, 0, 1)
    return np.where(a > 0.0031308, 1.055 * a ** (1 / 2.4) - 0.055, a * 12.92)


def ground(rx, rn):
    """Colour (linear) and water of the ground of a region, 1 m per pixel, row 0 in the north.  Colours: ground_look.py, the same as in the near ground."""
    r = load_part(rx, rn)
    geo, look, own = [], [], squares.near(shapely.box(rx * P.REGION, rn * P.REGION, (rx + 1) * P.REGION, (rn + 1) * P.REGION))
    for poly, attr in (("poly_outside", "attr_outside"), ("poly", "attr")):
        for cls, items in r.get(poly, {}).items():
            geo += items
            look += [ground_look.NUMBER[ground_look.look(cls, a[0])] for a in r[attr][cls]]
    for q in own:                                                   # famous squares, over what the map says
        lies = [g.intersection(q.outline) for poly, attr in (("poly_outside", "attr_outside"), ("poly", "attr")) for cls, items in r.get(poly, {}).items() for g, a in zip(items, r[attr][cls]) if q.takes(cls, a[0])]
        lies = [g for g in lies if g.area > 0]
        geo += lies
        look += [ground_look.NUMBER[q.look]] * len(lies)
    m = np.full((FINE, FINE), ground_look.NUMBER["yard"], np.uint8)
    if geo:
        rasterio.features.rasterize(zip(geo, look), out=m, transform=rasterio.transform.from_origin(rx * P.REGION, (rn + 1) * P.REGION, P.REGION / FINE, P.REGION / FINE))
    return COLOURS[m], (m == ground_look.NUMBER["water"]) | (m == ground_look.NUMBER["bed"])


def forest(rx, rn):
    """Height of the forests that the game grows itself (metres), on the grid of the picture: they are not among the single trees."""
    with np.load(P.PACK / "trees" / f"r_{rx}_{rn}.npz") as d:
        return np.repeat(np.repeat(d["tfh"].reshape(128, 128) * 0.5, 2, 0), 2, 1)


def draw(rx, rn, trees, sky):
    """One region -> [256, 256, 4], row 0 in the north, linear colour and alpha."""
    x0, y1 = rx * P.REGION, (rn + 1) * P.REGION
    k = FINE / P.REGION
    img, water = ground(rx, rn)
    small = lambda a, n=4: a.reshape(FINE // n, n, FINE // n, n).mean((1, 3))
    c = np.stack([small(img[..., i]) for i in range(3)], -1)
    w = small(water.astype(np.float32))
    if sky is not None:
        c = c * (0.45 + 0.55 * sky)[:, :, None]
    # crowns: share of each cell that they cover, and their height
    te, tn, th, tr = trees
    m = (te > x0 - 8) & (te < x0 + P.REGION + 8) & (tn > y1 - P.REGION - 8) & (tn < y1 + 8)
    cover, top = Image.new("F", (FINE, FINE), 0), Image.new("F", (FINE, FINE), 0)
    a, b = ImageDraw.Draw(cover), ImageDraw.Draw(top)
    for i in np.flatnonzero(m)[np.argsort(th[m], kind="stable")]:
        x, y, r = (te[i] - x0) * k, (y1 - tn[i]) * k, tr[i] * 0.92 * k
        a.ellipse((x - r, y - r, x + r, y + r), fill=1.0); b.ellipse((x - r, y - r, x + r, y + r), fill=float(th[i]))
    share, high, wood = small(np.asarray(cover)), small(np.asarray(top)), forest(rx, rn)
    share, high = np.maximum(share, WOOD * (wood > 0)), np.maximum(high, wood)
    tone = 0.85 + 0.3 * np.random.default_rng([rx + 100, rn + 100]).random(share.shape)
    c = c * (1 - share[:, :, None]) + np.array(CROWN) * tone[:, :, None] * share[:, :, None]
    alpha = np.where(w > 0.5, 0, 1 + np.clip(high / 24, 0, 0.99) * 254 * (share > 0.35))
    return c, alpha


def save(path, c, alpha, quality=78):
    alpha = np.where(alpha > 1, 1 + np.round((alpha - 1) / 254 * STEPS) / STEPS * 254, alpha)
    a = np.dstack([np.round(srgb(c) * 255), np.round(alpha)]).clip(0, 255).astype(np.uint8)
    Image.fromarray(a, "RGBA").save(path, "WEBP", quality=quality, alpha_quality=100, method=6, exact=True)


def trees():
    o = P.load("objects.pkl")["tree"] if (P.BUILD / "objects.pkl").exists() else None
    if o is None:
        raise FileNotFoundError(f"{P.BUILD / 'objects.pkl'}: run the objects step first")
    r = o["crown"] if "crown" in o.dtype.names else o["r"]
    h = o["height"] if "height" in o.dtype.names else o["h"]
    return o["e"].astype(float), o["n"].astype(float), h.astype(float), r.astype(float)


def main():
    out = common.DATA / "far"
    out.mkdir(parents=True, exist_ok=True)
    part = P.BUILD / "albedo"                                       # the same colours unrounded, for the 16 m map
    part.mkdir(exist_ok=True)
    if sys.argv[1:] == ["base"]:
        return base(out, part)
    todo = P.regions()
    if len(sys.argv) > 1:
        k, n = map(int, sys.argv[1].split("/"))
        todo = todo[k::n]
    tr = trees()
    for rx, rn in todo:
        f = P.PACK / "sky" / f"r_{rx}_{rn}.npz"
        with np.load(f) as d:
            sky = d["sky"].reshape(256, 256) / 255.0
        c, a = draw(rx, rn, tr, sky)
        save(out / f"g_{rx}_{rn}.webp", c, a)
        np.savez(part / f"r_{rx}_{rn}.npz", c=c.astype(np.float32), a=a.astype(np.float32))
        print(f"albedo {rx},{rn}", flush=True)


def halved(a):
    """Means of 2 x 2 cells, from the south-western corner on; the last row and column stand for themselves."""
    a = np.pad(a, [(0, n % 2) for n in a.shape[:2]] + [(0, 0)] * (a.ndim - 2), mode="edge")
    return (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4


def base(out, part):
    """The 16 m map: the core from the region pictures, around it land use, woods and roads from OpenStreetMap."""
    t = P.Terrain()
    ny, nx = (t.h.shape[0] + 1) // 2, (t.h.shape[1] + 1) // 2
    from far_landuse import outer_map
    c, a = outer_map(t.E0 - 8, t.N0 - 8, 16.0, nx, ny)               # rows from south to north, cell centres on the height grid
    for f in sorted(part.glob("r_*.npz")):
        rx, rn = map(int, f.stem.split("_")[1:])
        with np.load(f) as d:
            q, w = d["c"], d["a"]
        # 4 m pixels -> 16 m cells whose centres are the grid points (shifted by half a cell)
        e = rx * P.REGION + 2 + 4 * np.arange(256)
        n = (rn + 1) * P.REGION - 2 - 4 * np.arange(256)
        i, j = np.floor((e - (t.E0 - 8)) / 16).astype(int), np.floor((n - (t.N0 - 8)) / 16).astype(int)
        J, I = np.meshgrid(j, i, indexing="ij")
        ok = (I >= 0) & (I < nx) & (J >= 0) & (J < ny)
        key = (J * nx + I)[ok]
        cnt = np.bincount(key, minlength=nx * ny)
        core = cnt.reshape(ny, nx) >= 8
        for ch in range(3):
            v = np.bincount(key, q[..., ch][ok], minlength=nx * ny) / np.maximum(cnt, 1)
            c[..., ch][core] = v.reshape(ny, nx)[core]
        wet = np.bincount(key, (w == 0)[ok], minlength=nx * ny) / np.maximum(cnt, 1)
        hi = np.bincount(key, w[ok], minlength=nx * ny) / np.maximum(cnt, 1)
        a[core] = np.where(wet > 0.5, 0, np.maximum(hi, 1)).reshape(ny, nx)[core]
    save(out / "ground.webp", c[::-1], a[::-1], 82)
    save(out / "ground_first.webp", halved(c)[::-1], a[::2, ::2][::-1], 75)        # alpha is water and canopy, which have no mean
    print(f"ground.webp {nx} x {ny}: {(out / 'ground.webp').stat().st_size / 1e6:.2f} MB; pictures of regions {sum(f.stat().st_size for f in out.glob('g_*.webp')) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
