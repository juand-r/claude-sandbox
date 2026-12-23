"""Pictures of the terrain for checking by eye: shaded relief, close-ups, west-east profiles.

Usage: python terrain_preview.py      writes the standard set to BUILD/preview/terrain_*.png
"""
import cv2
import numpy as np
import shapely
from scipy import ndimage

from common import BUILD, core
from terrain import CELL, E0, N0, TERRAIN, bilinear
from terrain_dem import model_grid
from terrain_lines import CUTS, edges_in

PREVIEW = BUILD / "preview"
LIGHT = np.array([-1.0, 1.0, 1.3])  # from the north-west, 43 degrees high
# Colours for heights (metres, RGB): river green, plain, hills
RAMP = [(90, (96, 140, 150)), (98, (132, 172, 150)), (105, (176, 200, 150)), (115, (214, 214, 160)),
        (130, (226, 206, 146)), (160, (214, 178, 124)), (220, (190, 146, 104)), (320, (164, 122, 96)),
        (420, (176, 150, 136)), (530, (236, 232, 228))]


def window(h, e0, n0, e1, n1, step, grid_e0=E0, grid_n0=N0, cell=CELL):
    """Resample a node grid to a north-up picture grid with the given pixel size (m)."""
    e = np.arange(e0 + step / 2, e1, step)
    n = np.arange(n1 - step / 2, n0, -step)
    y, x = np.meshgrid((n - grid_n0) / cell, (e - grid_e0) / cell, indexing="ij")
    return ndimage.map_coordinates(h, [y, x], order=1, mode="nearest")


def relief(z, step, exaggerate=1.5, water=None, contour=None):
    """Coloured shaded relief (BGR) of a north-up height picture. contour: distance of contour lines in metres."""
    gy, gx = np.gradient(z * exaggerate, step)
    nrm = np.dstack([-gx, gy, np.ones_like(z)])
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    shade = np.clip(nrm @ (LIGHT / np.linalg.norm(LIGHT)), 0, 1)
    flat = LIGHT[2] / np.linalg.norm(LIGHT)
    hs = [r[0] for r in RAMP]
    col = np.dstack([np.interp(z, hs, [r[1][c] for r in RAMP]) for c in range(3)])
    img = np.clip(col * (0.35 + 0.65 * shade / flat)[..., None], 0, 255)
    if water is not None:
        img[water] = img[water] * 0.3 + np.array([90, 150, 210]) * 0.7
    if contour:
        k = np.floor(z / contour)
        edge = (k != np.roll(k, 1, 0)) | (k != np.roll(k, 1, 1))
        edge[0] = edge[:, 0] = False
        img[edge] = img[edge] * 0.55
    return img[..., ::-1].astype(np.uint8).copy()


def draw(img, geoms, colour, e0, n1, step, thick=1):
    """Draw shapely lines or polygon outlines on a picture whose top left corner is (e0, n1)."""
    for g in geoms:
        parts = shapely.get_parts(g)
        for p in parts:
            rings = [p] if p.geom_type in ("LineString", "LinearRing") else (
                [p.exterior, *p.interiors] if p.geom_type == "Polygon" else [])
            for r in rings:
                a = np.array(r.coords)[:, :2]
                q = np.column_stack([(a[:, 0] - e0) / step, (n1 - a[:, 1]) / step]) * 16
                cv2.polylines(img, [q.astype(np.int32).reshape(-1, 1, 2)], False, colour, thick, cv2.LINE_AA, 4)
    return img


def label(img, text, x, y, size=0.5, colour=(20, 20, 20)):
    cv2.putText(img, text, (int(x), int(y)), cv2.FONT_HERSHEY_SIMPLEX, size, (255, 255, 255), 3, cv2.LINE_AA)
    cv2.putText(img, text, (int(x), int(y)), cv2.FONT_HERSHEY_SIMPLEX, size, colour, 1, cv2.LINE_AA)


def save(name, img):
    PREVIEW.mkdir(parents=True, exist_ok=True)
    f = PREVIEW / f"{name}.png"
    if not cv2.imwrite(str(f), img):
        raise OSError(f"cannot write {f}")
    return f


# Close-ups: name, west, south, east, north, metres per pixel, contour distance
CLOSE = [("terrain_castle", -1100, -750, 500, 1250, 1.6, 5.0), ("terrain_gellert", -700, -2300, 1100, -500, 1.5, 5.0),
         ("terrain_quays_pest", 150, -900, 1350, 900, 1.5, 1.0), ("terrain_sas_hegy", -2700, -2600, -900, -900, 1.5, 5.0),
         ("terrain_city_park", 2300, 1200, 4300, 3000, 1.6, 0.5)]
# Profiles from west to east: name, north, west, east, known heights as (east, height, what)
PROFILES = [("terrain_profile_castle", 421, -1500, 900, [(-467, 167.0, "Szentharomsag ter, surveyed"), (200, 96.5, "Danube, normal level")]),
            ("terrain_profile_gellert", -1221, -1200, 1700, [(329, 235.0, "Gellert Hill 235 m"), (1000, 96.4, "Danube, normal level")])]


def close_up(h, water, name, e0, n0, e1, n1, step, contour):
    z = window(h, e0, n0, e1, n1, step)
    wet = window(np.isfinite(water).astype(np.float32), e0, n0, e1, n1, step) > 0.5
    img = relief(z, step, 1.5 if contour > 2 else 5.0, wet, contour)
    draw(img, [g for g, k in edges_in(shapely.box(e0, n0, e1, n1)) if k in CUTS], (40, 40, 200), e0, n1, step)
    label(img, f"{name}: {e1 - e0} x {n1 - n0} m, contours every {contour:g} m, mapped walls and cliffs red", 8, 18, 0.45)
    save(name, img)


def profile(h, water, name, north, west, east, known, size=(1300, 420)):
    """Terrain and the two satellite models along a line, four times higher than wide."""
    e = np.arange(west, east + 1, 2.0)
    n = np.full(len(e), float(north))
    img = np.full((size[1], size[0], 3), 255, np.uint8)
    own = bilinear(h, e, n)
    lo, hi = 85.0, max(own.max(), max(k[1] for k in known)) + 12
    x = lambda v: 50 + (np.asarray(v, float) - west) / (east - west) * (size[0] - 60)
    y = lambda v: size[1] - 25 - (np.asarray(v, float) - lo) / (hi - lo) * (size[1] - 60)
    for v in range(100, int(hi), 20):
        cv2.line(img, (50, int(y(v))), (size[0] - 10, int(y(v))), (225, 225, 225), 1)
        label(img, str(v), 12, y(v) + 4, 0.4)
    j, i = np.rint((n - N0) / CELL).astype(int), np.rint((e - E0) / CELL).astype(int)
    w = water[j, i]
    lines = [(bilinear(model_grid("glo30"), e, n), (180, 180, 180), "GLO-30"), (bilinear(model_grid("gedtm30"), e, n), (90, 170, 240), "GEDTM30"),
             (w, (220, 150, 60), "water"), (own, (30, 30, 30), "terrain.npz")]
    for k, (v, colour, text) in enumerate(lines):
        ok = np.isfinite(v)
        for a, b in zip(np.flatnonzero(ok[:-1] & ok[1:]), np.flatnonzero(ok[:-1] & ok[1:]) + 1):
            cv2.line(img, (int(x(e[a])), int(y(v[a]))), (int(x(e[b])), int(y(v[b]))), colour, 2 if text == "terrain.npz" else 1, cv2.LINE_AA)
        label(img, text, 70 + 130 * k, size[1] - 6, 0.45, colour)
    for ek, zk, text in known:
        cv2.circle(img, (int(x(ek)), int(y(zk))), 4, (40, 40, 220), 2)
        label(img, text, x(ek) + 8, y(zk) - 8, 0.4, (40, 40, 220))
    label(img, f"{name}: north {north} m, east {west} to {east} m", 60, 16, 0.45)
    save(name, img)


def main():
    with np.load(TERRAIN) as d:
        h, water = d["h"], d["water"]
    e0, n0, e1, n1 = core().bounds
    step = 14.0
    z = window(h, e0, n0, e1, n1, step)
    wet = window(np.isfinite(water).astype(np.float32), e0, n0, e1, n1, step) > 0.5
    img = relief(z, step, 3.0, wet)
    draw(img, [core()], (60, 60, 60), e0, n1, step)
    save("terrain_core", img)
    for c in CLOSE:
        close_up(h, water, *c)
    for p in PROFILES:
        profile(h, water, *p)


if __name__ == "__main__":
    main()
