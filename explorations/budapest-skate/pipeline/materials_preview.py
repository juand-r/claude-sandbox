"""Pictures of the finished textures, for looking at them: tiled 3 x 3 under a raking light, and laid on a street seen from the eye of a skater.

Reads what the game reads (the WebP files and materials.json), not the intermediate arrays.
Usage: materials_preview.py [layer ...]  ->  BUILD/preview/tex/
"""
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

import common
import materials
import materials_webp as webp
from materials_lib import N, look_up, lum, shrink, srgb

OUT = common.BUILD / "preview" / "tex"
TEX = common.DATA / "tex"
SUN, SKY = np.array([1.0, 0.95, 0.86], np.float32) * 3.0, np.array([0.55, 0.68, 0.92], np.float32) * 0.62       # late sun, clear sky; irradiance / pi


def direction(elevation, azimuth):
    """Unit vector to the light: x right, y up in the picture, z out of the surface.  Degrees; azimuth 0 = from the right, 90 = from the top."""
    e, a = np.radians(elevation), np.radians(azimuth)
    return np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], np.float32)


def light(albedo, normal, rough, ao, to_light, to_eye=(0.0, 0.0, 1.0), metal=0.0, wet=0.0):
    """Lit colour, linear.  albedo linear; normal x, y; one sun without cast shadows, and a sky that is the same from all sides."""
    if wet:                                                        # a film of water: darker, smoother
        albedo, rough = albedo * (1 - 0.45 * wet), rough * (1 - wet) + 0.12 * wet
    n = np.dstack([normal, np.sqrt(np.clip(1 - (normal ** 2).sum(-1), 0.01, 1))])
    v = np.broadcast_to(np.asarray(to_eye, np.float32), n.shape)
    h = v + to_light
    h = h / np.linalg.norm(h, axis=-1, keepdims=True)
    nl, nv, nh = np.clip(n @ to_light, 0, 1), np.clip((n * v).sum(-1), 0.02, 1), np.clip((n * h).sum(-1), 0, 1)
    vh = np.clip((v * h).sum(-1), 0, 1)
    a = np.clip(rough, 0.05, 1) ** 2
    D = a ** 2 / np.maximum(((nh * a ** 2 - nh) * nh + 1) ** 2, 1e-7)
    V = 0.25 / np.maximum(nl * nv + 0.5 * (nl + nv) * a, 0.02)
    f0 = 0.04 + (albedo - 0.04) * metal
    F = f0 + (1 - f0) * ((1 - vh) ** 5)[..., None]
    diffuse = albedo * (1 - metal)
    sky = SKY * (0.75 + 0.25 * n[..., 1:2])
    return (diffuse + (D * V * 1.0)[..., None] * F) * nl[..., None] * SUN + (diffuse + F * 0.35 * (1 - rough[..., None] * 0.7)) * sky * ao[..., None]


def tone(c, exposure=0.55):
    """Linear light -> 8-bit picture, with a soft shoulder."""
    c = np.maximum(c * exposure, 0)
    return np.uint8(np.round(srgb(c * (1 + c / 2.6) / (1 + c)) * 255))


def read(e):
    """The maps of a layer as the game gets them.  e: entry of the manifest."""
    a, b = [webp.decode((TEX / f"{e['name']}_{k}.webp").read_bytes()) for k in "ab"]
    return materials.unpack(a, b, e)


def tiled(m, reps=3, size=1152, elevation=16, azimuth=140, exposure=1.0, metal=0.0):
    lit = light(m["albedo"], m["normal"], m["rough"], m["ao"], direction(elevation, azimuth), metal=metal)
    big = np.tile(lit, (reps, reps, 1))
    return tone(shrink(big, size) if size < big.shape[0] else big, exposure)


def pyramid(a):
    out = [a]
    while out[-1].shape[0] > 1:
        out.append(shrink(out[-1], out[-1].shape[0] // 2))
    return out


def street(m, metres, size=(960, 540), eye=1.65, pitch=-12.0, fov=62.0, elevation=24, azimuth=50, tint=1.0, wall=False, scale=2):
    """The texture on endless flat ground (or on a wall 6 m to the side), seen in perspective, filtered as a graphics card does it with 8x anisotropy."""
    w, h = size[0] * scale, size[1] * scale
    f = 0.5 * w / np.tan(np.radians(fov) / 2)
    x, y = np.meshgrid((np.arange(w) + 0.5 - w / 2) / f, -(np.arange(h) + 0.5 - h / 2) / f)
    p = np.radians(pitch)
    d = np.dstack([x, y * np.cos(p) + np.sin(p), np.cos(p) - y * np.sin(p)])       # right, up, forwards
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    if wall:                                                       # wall on the right, 3 m away: u along the view, v up
        t = np.where(d[..., 0] > 1e-3, 3.0 / np.maximum(d[..., 0], 1e-3), 1e6)
        u, v = d[..., 2] * t, eye + d[..., 1] * t
        cosine = d[..., 0]
        frame = np.array([[0, 0, 1.0], [0, 1, 0], [-1, 0, 0]])     # u, v, normal in right-up-forward
        ok = (v > 0) & (t < 1e5)
    else:
        t = np.where(d[..., 1] < -1e-3, eye / np.maximum(-d[..., 1], 1e-3), 1e6)
        u, v = d[..., 0] * t, d[..., 2] * t
        cosine = -d[..., 1]
        frame = np.array([[1.0, 0, 0], [0, 0, 1], [0, 1, 0]])
        ok = t < 1e5
    lod = np.log2(np.maximum(t / f / metres * 512 / np.maximum(cosine, 0.125) ** 0.5, 1e-6))
    maps = {"c": np.dstack([m["albedo"], m["rough"]]), "n": np.dstack([m["normal"], m["ao"]])}
    got = {}
    for k, a in maps.items():
        levels, out = pyramid(a), np.zeros(t.shape + (4 if k == "c" else 3,), np.float32)
        l0 = np.clip(np.floor(lod), 0, len(levels) - 2)
        fr = np.clip(lod - l0, 0, 1)
        for i, q in enumerate(levels):
            s = ok & ((l0 == i) | (l0 + 1 == i))
            if not s.any():
                continue
            n = q.shape[0]
            val = look_up(q, u[s] / metres * n - 0.5, -v[s] / metres * n - 0.5).reshape(s.sum(), -1)
            out[s] += val * np.where(l0[s] == i, 1 - fr[s], fr[s])[:, None]
        got[k] = out
    to_sun = np.array([np.cos(np.radians(elevation)) * np.sin(np.radians(azimuth)), np.sin(np.radians(elevation)), np.cos(np.radians(elevation)) * np.cos(np.radians(azimuth))])
    lit = light(got["c"][..., :3] * np.asarray(tint, np.float32), got["n"][..., :2], got["c"][..., 3], got["n"][..., 2], (frame @ to_sun).astype(np.float32), to_eye=-(d @ frame.T).astype(np.float32))
    haze = np.exp(-t / 900.0)[..., None]
    lit = np.where(ok[..., None], lit * haze + np.array([0.75, 0.85, 1.0]) * 1.1 * (1 - haze), np.array([0.62, 0.78, 1.0]) * 1.2)
    return tone(cv2.resize(lit.astype(np.float32), size, interpolation=cv2.INTER_AREA), 0.8)


def label(img, text):
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 8 + 6.2 * len(text), 13), fill=(0, 0, 0))
    d.text((4, 1), text, fill=(255, 255, 255))
    return np.asarray(im)


def grid(pictures, columns):
    h, w = pictures[0].shape[:2]
    rows = []
    for i in range(0, len(pictures), columns):
        row = pictures[i:i + columns]
        rows.append(np.hstack([*row, *[np.full((h, w, 3), 255, np.uint8)] * (columns - len(row))]))
    return np.vstack(rows)


def save(img, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(img).save(path, quality=92) if path.suffix == ".jpg" else Image.fromarray(img).save(path)


SHEET, SIDE = 9, 640                                               # layers on a contact sheet, texels of each


def main(names):
    table = [e for e in materials.read_manifest()["layers"] if not names or e["name"] in names]
    small = []
    for e in table:
        m = read(e)
        picture = tiled(m, size=3 * N, metal=float(e["metal"]))
        text = f"{e['name']}  {e['size']} m, 3 x 3, sun 16 degrees above the surface"
        save(label(picture, text), OUT / f"{e['name']}.jpg")
        small.append(label(cv2.resize(picture, (SIDE, SIDE), interpolation=cv2.INTER_AREA), text))
        print(f"{e['name']:18s} mean {np.round(m['albedo'].mean((0, 1)), 3)}  brightness {lum(m['albedo']).mean():.3f}", flush=True)
    for k in range(0, len(small), SHEET):
        save(grid(small[k:k + SHEET], 3), OUT / f"sheet_{k // SHEET}.jpg")


if __name__ == "__main__":
    main(sys.argv[1:])
