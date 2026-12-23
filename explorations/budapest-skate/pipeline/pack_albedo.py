"""Stage 2, colours of the ground for the distance: web/data/far/g_<rx>_<rn>.webp (256 x 256, 4 m per pixel) and ground.webp (16 m, the grid of far.bin).

Colour: sRGB, as average of the ground class, darkened where little sky is seen.  Alpha: 0 = open water, 1 = no trees, above: height of the canopy * 255 / 24 m.
Usage: pack_albedo.py k/n   (regions, split over n processes), then pack_albedo.py base
"""
import sys

import numpy as np
import shapely
from PIL import Image, ImageDraw

import common
import packlib as P

FINE = 1024                                                        # pixels per region while drawing (1 m)
# average colour of each class, linear; the materials of the near ground must agree with it (web/src/world/shaders.js)
ALBEDO = {
    "road": (0.105, 0.104, 0.105), "sidewalk": (0.20, 0.195, 0.185), "plaza": (0.26, 0.245, 0.22), "setts": (0.14, 0.135, 0.128), "path": (0.23, 0.205, 0.165), "ballast": (0.15, 0.135, 0.118),
    "tram_paved": (0.15, 0.147, 0.14), "tram_grass": (0.085, 0.105, 0.045), "parking": (0.115, 0.113, 0.112), "concrete": (0.24, 0.235, 0.225), "bridge_deck": (0.11, 0.11, 0.11), "stairs": (0.25, 0.24, 0.22),
    "yard": (0.16, 0.15, 0.125), "grass": (0.075, 0.098, 0.034), "forest": (0.055, 0.060, 0.028), "scrub": (0.075, 0.080, 0.036), "garden": (0.085, 0.100, 0.042), "cemetery": (0.11, 0.115, 0.07),
    "dirt": (0.20, 0.165, 0.12), "sand": (0.34, 0.29, 0.20), "pitch": (0.07, 0.105, 0.035), "playground": (0.18, 0.14, 0.11), "court": (0.19, 0.095, 0.065), "rock": (0.27, 0.25, 0.215),
    "water": (0.03, 0.038, 0.032), "kerb": (0.3, 0.29, 0.27), "quay": (0.24, 0.225, 0.2), "bed": (0.03, 0.038, 0.032),
}
CROWN = (0.040, 0.060, 0.020)                                      # leaves from above in summer


def srgb(a):
    a = np.clip(a, 0, 1)
    return np.where(a > 0.0031308, 1.055 * a ** (1 / 2.4) - 0.055, a * 12.92)


def polygons():
    """All ground polygons with their class, largest first, so that what lies in a hole is drawn later."""
    g = P.load("ground.pkl")
    geo, cls = [], []
    for name, items in g.items():
        if name not in ALBEDO:
            continue
        for it in items:
            p = it[0] if isinstance(it, tuple) else it
            for q in shapely.get_parts(p):
                if q.geom_type == "Polygon" and not q.is_empty:
                    geo.append(q); cls.append(name)
    geo = np.array(geo, dtype=object)
    order = np.argsort(-shapely.area(geo), kind="stable")
    return geo[order], np.array(cls)[order]


def draw(rx, rn, geo, cls, tree, trees, sky):
    """One region -> [256, 256, 4], row 0 in the north, linear colour and alpha."""
    x0, y1 = rx * P.REGION, (rn + 1) * P.REGION
    img = [Image.new("F", (FINE, FINE), v) for v in ALBEDO["yard"]]
    pens = [ImageDraw.Draw(i) for i in img]
    water = Image.new("L", (FINE, FINE), 0)
    wp = ImageDraw.Draw(water)
    k = FINE / P.REGION
    box = shapely.box(x0, y1 - P.REGION, x0 + P.REGION, y1)
    for i in np.sort(tree.query(box)):
        pts = shapely.get_coordinates(geo[i].exterior)
        xy = [tuple(q) for q in np.column_stack([(pts[:, 0] - x0) * k, (y1 - pts[:, 1]) * k])]
        for pen, v in zip(pens, ALBEDO[cls[i]]):
            pen.polygon(xy, fill=v)
        wp.polygon(xy, fill=255 if cls[i] in ("water", "bed") else 0)
    small = lambda a, n=4: a.reshape(FINE // n, n, FINE // n, n).mean((1, 3))
    c = np.stack([small(np.asarray(i)) for i in img], -1)
    w = small(np.asarray(water, float)) / 255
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
    share, high = small(np.asarray(cover)), small(np.asarray(top))
    tone = 0.85 + 0.3 * np.random.default_rng(rx * 1000 + rn).random(share.shape)
    c = c * (1 - share[:, :, None]) + np.array(CROWN) * tone[:, :, None] * share[:, :, None]
    alpha = np.where(w > 0.5, 0, 1 + np.clip(high / 24, 0, 0.99) * 254 * (share > 0.35))
    return c, alpha


def save(path, c, alpha, quality=78):
    a = np.dstack([np.round(srgb(c) * 255), np.round(alpha)]).clip(0, 255).astype(np.uint8)
    Image.fromarray(a, "RGBA").save(path, "WEBP", quality=quality, alpha_quality=70, method=6, exact=True)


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
    part = P.part_dir("albedo_base").parent / "albedo_base"
    if sys.argv[1:] == ["base"]:
        return base(out, part)
    todo = P.regions()
    if len(sys.argv) > 1:
        k, n = map(int, sys.argv[1].split("/"))
        todo = todo[k::n]
    geo, cls = polygons()
    tree, tr = shapely.STRtree(geo), trees()
    for rx, rn in todo:
        f = P.PACK / "sky" / f"r_{rx}_{rn}.npz"
        with np.load(f) as d:
            sky = d["sky"].reshape(256, 256) / 255.0
        c, a = draw(rx, rn, geo, cls, tree, tr, sky)
        save(out / f"g_{rx}_{rn}.webp", c, a)
        np.savez(part / f"r_{rx}_{rn}.npz", c=c.astype(np.float32), a=a.astype(np.float32))
        print(f"albedo {rx},{rn}", flush=True)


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
    print(f"ground.webp {nx} x {ny}: {(out / 'ground.webp').stat().st_size / 1e6:.2f} MB; pictures of regions {sum(f.stat().st_size for f in out.glob('g_*.webp')) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
