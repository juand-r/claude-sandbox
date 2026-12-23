"""The pictures beside the surface layers: hatching, paper, noise, clouds, water, dirt and leaves -> DATA/tex, and their entries in materials.json.

Usage: materials_extra.py [hatch paper blue clouds water grime leaves]     without names all are made whose code has changed.  Previews go to BUILD/preview/tex/extra_*.png.
Several maps lie side by side in one grey picture (see "maps" in the manifest, row by row): grey WebP is sharper and smaller than maps in red, green and blue.
"""
import gzip
import hashlib
import inspect
import sys

import numpy as np

import common
import materials_hatch as hatch
import materials_leaves as leaves
import materials_lib as lib
import materials_noise as noises
import materials_preview as preview
import materials_webp as webp
from materials import OUT, OWN, bytes_of, read_manifest, write_manifest
from materials_lib import N, from_slopes, seam, srgb

PICTURES = common.BUILD / "preview" / "tex"
CLOUD_STEP = 4                                                     # clouds are kept in 64 steps: half the file, and no difference can be seen
WATER_RANGE = 4.0                                                  # slopes up to 4 standard deviations


def sheet(maps, columns):
    """Maps 0..1 -> one grey picture, uint8 RGB."""
    rows = [np.hstack(maps[i:i + columns]) for i in range(0, len(maps), columns)]
    return np.repeat(bytes_of(np.vstack(rows))[..., None], 3, 2)


def cut(picture, n):
    """The maps of a grey picture again, 0..1."""
    a = picture[..., 1].astype(np.float32) / 255
    return [a[y:y + n, x:x + n] for y in range(0, a.shape[0], n) for x in range(0, a.shape[1], n)]


def save(name, data):
    (OUT / name).write_bytes(data)
    return {"file": name, "bytes": len(data)}


def make_hatch():
    ink, _ = hatch.tones()
    data = webp.encode(sheet(ink, 3), 42)
    back = cut(webp.decode(data), hatch.SIDE)
    preview.save(np.vstack([np.hstack([preview.tone(np.repeat(0.92 * (1 - 0.93 * a[:640, :640])[..., None], 3, 2) ** 2.0, 2.0) for a in back[i:i + 3]]) for i in (0, 3)]), PICTURES / "extra_hatch.png")
    preview.save(shaded(back), PICTURES / "extra_hatch_shaded.png")
    wrong = [float(np.mean(np.maximum(a - b, 0))) for a, b in zip(back[:-1], back[1:])]
    print("hatch: mean ink", [round(float(a.mean()), 3) for a in back], "error", round(float(np.mean([np.abs(a - b).mean() for a, b in zip(ink, back)])), 3),
          "ink that vanishes in the next tone", np.round(wrong, 4), "seam", [round(seam(a), 2) for a in back])
    return dict(save("hatch.webp", data), side=hatch.SIDE, columns=3, maps=[f"ink{k + 1}" for k in range(6)], ink=[round(float(a.mean()), 4) for a in back])


def shaded(tones, size=(1100, 620)):
    """A ball, a block and a gradient in pencil, to judge the tones as the game will use them."""
    w, h = size
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    dark = np.full((h, w), 0.03, np.float32)
    dark[h - 90:h - 20, 30:w - 30] = ((x - 30) / (w - 60))[h - 90:h - 20, 30:w - 30]
    cx, cy, r = 300.0, 250.0, 200.0
    ox, oy = (x - cx) / r, -(y - cy) / r
    z = np.sqrt(np.clip(1 - ox ** 2 - oy ** 2, 0, 1))
    ball = ox ** 2 + oy ** 2 < 1
    dark = np.where(ball, np.clip(0.92 - 0.95 * np.clip(-0.45 * ox + 0.62 * oy + 0.64 * z, 0, 1), 0, 1), dark)
    dark = np.where(~ball & (((x - 380) / 230) ** 2 + ((y - 452) / 34) ** 2 < 1), 0.72, dark)
    dark = np.where((x > 640) & (x < 860) & (y > 110) & (y < 440), 0.30, dark)
    dark = np.where((x >= 860) & (x < 1000) & (y > 110 + 0.35 * (x - 860)) & (y < 440), 0.68, dark)
    ink = shade(tones, dark, x, y)
    paper_ = np.array([0.93, 0.91, 0.86]) - np.array([0.80, 0.79, 0.74]) * ink[..., None]
    return np.uint8(np.clip(paper_, 0, 1) * 255)


def shade(tones, dark, x, y):
    """Ink for a wanted darkness 0..1: blends the two tones between which it lies."""
    levels = np.array([0.0] + [float(t.mean()) for t in tones])
    pos = np.interp(dark * levels[-1], levels, np.arange(7))
    k = np.clip(pos.astype(int), 0, 5)
    n = tones[0].shape[0]
    stack = np.stack([np.zeros_like(tones[0]), *tones])
    i, j = y.astype(int) % n, x.astype(int) % n
    return stack[k, i, j] * (1 - (pos - k)) + stack[k + 1, i, j] * (pos - k)


def make_paper():
    maps = hatch.paper(N)
    preview.save(sheet(maps, 4), PICTURES / "extra_paper.png")
    return dict(save("paper.webp", webp.encode(sheet(maps, 2), 50)), side=N, columns=2, maps=["tooth", "patches", "patches2", "streaks"])


def make_blue():
    a = noises.blue_noise(1)
    data = webp.encode(sheet([a], 1), lossless=True)
    if not np.array_equal(webp.decode(data)[..., 0], bytes_of(a)):
        raise RuntimeError("the blue noise is not stored exactly")
    power = np.abs(np.fft.fft2(a - 0.5)) ** 2
    k = np.hypot(*np.meshgrid(np.fft.fftfreq(noises.BLUE), np.fft.fftfreq(noises.BLUE)))
    print("blue noise: power of slow changes", round(float(power[(k > 0) & (k < 0.1)].mean() / power.mean()), 5), "of the average")
    return dict(save("blue.webp", data), side=noises.BLUE, columns=1, maps=["value"])


def make_clouds():
    a = noises.clouds() // CLOUD_STEP * CLOUD_STEP + CLOUD_STEP // 2
    d = a.astype(np.float32)
    jump = [np.abs(d - np.roll(d, 1, k)).mean((0, 1, 2)[:k] + (0, 1, 2)[k + 1:]) for k in range(3)]
    print("clouds: change across the seam against inside", [round(float(j[0] / j[1:].mean()), 2) for j in jump])
    preview.save(np.hstack([np.repeat(np.tile(a[z], (2, 2))[..., None], 3, 2) for z in (0, 20, 40)] + [np.repeat(np.tile(a[:, 64], (4, 2))[..., None], 3, 2)]), PICTURES / "extra_clouds.png")
    return dict(save("clouds.bin.gz", gzip.compress(a.astype(np.uint8).tobytes(), 9, mtime=0)), shape=list(a.shape), order="z, y, x; one byte")


def make_water():
    maps, sizes, lit = [], {}, []
    for k, kind in enumerate(noises.WATER):
        gx, gy, metres = noises.water(kind, 421 + k)
        maps += [0.5 + 0.5 * g / WATER_RANGE for g in (gx, gy)]
        sizes[kind] = metres
        m = {"albedo": np.full((N, N, 3), 0.03, np.float32), "normal": from_slopes(gx * 0.14, gy * 0.14), "rough": np.full((N, N), 0.12, np.float32), "ao": np.ones((N, N), np.float32)}
        lit.append(preview.tiled(m, 2, 700, elevation=30, azimuth=100, exposure=2.5))
        print(f"water {kind}: seam {seam(np.dstack([gx, gy])):.2f}")
    preview.save(np.hstack(lit), PICTURES / "extra_water.png")
    return dict(save("water.webp", webp.encode(sheet(maps, 2), 60)), side=N, columns=2, maps=["swell_x", "swell_y", "ripple_x", "ripple_y"], range=WATER_RANGE, size=sizes)


def make_grime():
    maps = noises.grime(N)
    wall = np.array([0.55, 0.47, 0.33], np.float32)
    preview.save(np.hstack([preview.tone((wall * (1 - m[..., None] * (0.80, 0.78, 0.72))).astype(np.float32), 1.8) for m in maps]), PICTURES / "extra_grime.png")
    return dict(save("grime.webp", webp.encode(sheet(maps, 2), 60)), side=N, columns=2, maps=["streaks", "splash", "blotches", "leaks"])


def make_leaves():
    colour, alpha, normal = leaves.atlas()
    a = webp.encode(np.dstack([bytes_of(srgb(colour)), bytes_of(alpha)]), 78, 90)
    b = webp.encode(sheet([0.5 + 0.5 * normal[..., k] for k in (0, 1)], 2), 55)
    one = np.ones(alpha.shape, np.float32)
    lit = preview.light(colour, normal, one * 0.55, one, preview.direction(40, 125))
    preview.save(preview.tone(lit * alpha[..., None] + np.array([0.55, 0.62, 0.70], np.float32) * (1 - alpha[..., None]), 1.6), PICTURES / "extra_leaves.png")
    names = [f"{k}_leaf" for k in leaves.ORDER] + ["bare_twig"] + [f"{k}_twig" for k in leaves.ORDER] + [""]
    first, second = save("leaves_a.webp", a), save("leaves_b.webp", b)
    return {"file": first["file"], "normals": second["file"], "bytes": first["bytes"] + second["bytes"], "side": alpha.shape[0], "cell": leaves.CELL, "columns": leaves.GRID, "maps": names,
            "albedo": [round(float(v), 4) for v in (colour * alpha[..., None]).sum((0, 1)) / alpha.sum()]}


MAKERS = {"hatch": (make_hatch, hatch), "paper": (make_paper, hatch), "blue": (make_blue, noises), "clouds": (make_clouds, noises), "water": (make_water, noises), "grime": (make_grime, noises),
          "leaves": (make_leaves, leaves)}


def recipe(name):
    """Changes when the code changes that draws a picture."""
    return hashlib.sha256("".join(inspect.getsource(x) for x in (*MAKERS[name], sheet, webp, lib)).encode()).hexdigest()[:16]


def main(names):
    old = read_manifest().get("extras", {})
    for name in names or [k for k in MAKERS if old.get(k, {}).get("recipe") != recipe(k)]:
        made = dict(MAKERS[name][0](), source=["made by code"], licence=OWN, recipe=recipe(name))
        write_manifest("extras", {name: made})
        print(f"{name}: {made['bytes'] / 1000:.0f} KB", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
