"""Bark: photographs of real bark from Poly Haven (CC0), turned into brightness and normal; birch is painted.

The colour comes later from two colours for each species (dark and light bark), mixed by the brightness of the picture.
"""
import json
import sys
import urllib.request
from pathlib import Path

import cv2
import numpy as np

import common

SIZE = 512
RAW = common.RAW / "trees"
# layer: (asset on polyhaven.com, metres shown by the picture, contrast)
ASSETS = {
    "plane": ("japanese_sycamore", 1.1, 1.0), "hackberry": ("japanese_hackberry_bark", 1.9, 0.8), "furrowed": ("tree_bark_03", 1.0, 0.9),
    "deep": ("bark_willow_02", 2.15, 1.0), "smooth": ("chinese_hackberry_bark", 1.8, 0.8), "pine": ("pine_bark", 2.0, 1.0),
}


def _get(url):
    r = urllib.request.Request(url, headers={"User-Agent": common.USER_AGENT})
    with urllib.request.urlopen(r, timeout=120) as f:
        return f.read()


def fetch(asset):
    """Colour and normal picture of an asset at 1k, downloaded once."""
    RAW.mkdir(parents=True, exist_ok=True)
    out = []
    files = None
    for kind, key in (("diff", "Diffuse"), ("nor", "nor_gl")):
        f = RAW / f"{asset}_{kind}_1k.jpg"
        if not f.exists():
            files = files or json.loads(_get(f"https://api.polyhaven.com/files/{asset}"))
            f.write_bytes(_get(files[key]["1k"]["jpg"]["url"]))
        img = cv2.imread(str(f), cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError(f"{f} is not a picture")
        out.append(img[..., ::-1].astype(np.float32) / 255)
    return out


def _square(img):
    """A tall picture shows more of the trunk than a square one: take its lower half."""
    h, w = img.shape[:2]
    return img if h <= w * 1.2 else img[h - w:]


def layer(kind):
    if kind == "birch":
        return birch()
    asset, _, contrast = ASSETS[kind]
    colour, normal = [cv2.resize(_square(a), (SIZE, SIZE), interpolation=cv2.INTER_AREA) for a in fetch(asset)]
    l = (colour ** 2.2) @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    l = np.sqrt(l)
    big = np.tile(l, (3, 3))
    slow = cv2.GaussianBlur(big, (0, 0), SIZE / 5)[SIZE:2 * SIZE, SIZE:2 * SIZE]   # large shades of the photograph would repeat visibly
    d = (l - slow * 0.75) / max(l.std(), 1e-3)
    shade = np.clip(0.5 + (d - d.mean()) * 0.21 * contrast, 0, 1)
    return np.dstack([shade, normal[..., 0], normal[..., 1], np.ones_like(shade)]).astype(np.float32)


def _tiled_noise(rnd, cells_x, cells_y):
    a = rnd.random((cells_y, cells_x)).astype(np.float32)
    big = cv2.resize(np.tile(a, (3, 3)), (3 * SIZE, 3 * SIZE), interpolation=cv2.INTER_CUBIC)
    return big[SIZE:2 * SIZE, SIZE:2 * SIZE]


def birch():
    """White bark with dark cross lines and a few black scars."""
    rnd = np.random.default_rng(5)
    s = 0.86 + 0.10 * (_tiled_noise(rnd, 5, 9) - 0.5) + 0.10 * (_tiled_noise(rnd, 6, 90) - 0.5)
    h = np.zeros((3 * SIZE, 3 * SIZE), np.float32)

    def mark(x, y, w, t, dark):
        for ox in (0, SIZE):
            for oy in (0, SIZE):
                cv2.ellipse(h, (int(x + ox + SIZE / 2), int(y + oy + SIZE / 2)), (max(1, int(w)), max(1, int(t))), rnd.normal(0, 3), 0, 360, float(dark), -1, cv2.LINE_AA)
    for _ in range(150):
        mark(rnd.uniform(0, SIZE), rnd.uniform(0, SIZE), rnd.uniform(6, 46), rnd.uniform(1, 2.6), rnd.uniform(0.3, 0.75))
    for _ in range(5):
        x, y = rnd.uniform(0, SIZE, 2)
        for _ in range(9):
            mark(x + rnd.normal(0, 16), y + rnd.normal(0, 9), rnd.uniform(10, 34), rnd.uniform(3, 11), rnd.uniform(0.75, 1.0))
    h = h[SIZE // 2 + SIZE // 2:SIZE // 2 + SIZE // 2 + SIZE, SIZE:2 * SIZE]
    h = cv2.GaussianBlur(h, (0, 0), 0.8)
    s = np.clip(s * (1 - h * 0.95), 0.02, 1)
    gy, gx = np.gradient(cv2.GaussianBlur(-h, (0, 0), 1.5) * 3)
    return np.dstack([s, np.clip(0.5 - gx * 0.8, 0, 1), np.clip(0.5 + gy * 0.8, 0, 1), np.ones_like(s)]).astype(np.float32)


def sources():
    return {k: v[0] for k, v in ASSETS.items()}


if __name__ == "__main__":
    names = list(ASSETS) + ["birch"]
    sheet = np.hstack([layer(k)[..., 0] for k in names])
    cv2.imwrite(sys.argv[1], np.uint8(sheet * 255))
