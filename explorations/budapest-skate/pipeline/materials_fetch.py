"""Downloads surface scans from the two CC0 libraries, ambientCG and Poly Haven, once, into RAW/tex.

load("ph:clean_asphalt") or load("acg:Bricks085") gives the maps of an asset as float arrays 0..1, all of the same size:
  colour [h, w, 3] sRGB, normal [h, w, 3] (OpenGL: green points up in the picture), rough, height, ao [h, w] (None where the asset has none).
Poly Haven offers single files, ambientCG a zip for each size.
"""
import json
import time
import zipfile
from io import BytesIO

import cv2
import numpy as np
import requests

import common

STORE = common.RAW / "tex"
SIZE = "2k"                                                        # twice to four times the final size: shrinking hides the JPEG blocks of the source
PAUSE = 0.3                                                        # seconds between requests
PH_MAPS = {"colour": ("Diffuse", "diff", "Color", "col"), "normal": ("nor_gl",), "rough": ("Rough",), "height": ("Displacement",), "ao": ("AO",)}
ACG_MAPS = {"colour": "_Color.", "normal": "_NormalGL.", "rough": "_Roughness.", "height": "_Displacement.", "ao": "_AmbientOcclusion.", "opacity": "_Opacity.", "metal": "_Metalness."}

_session = requests.Session()
_session.headers["User-Agent"] = common.USER_AGENT


def get(url, tries=4):
    """Bytes of a file; waits and tries again when the server is busy."""
    for k in range(tries):
        try:
            r = _session.get(url, timeout=120)
            r.raise_for_status()
            time.sleep(PAUSE)
            return r.content
        except requests.RequestException:
            if k == tries - 1:
                raise
            time.sleep(3 * (k + 1))


def _poly_haven(name, size):
    folder = STORE / "ph" / name
    folder.mkdir(parents=True, exist_ok=True)
    index = folder / "files.json"
    if not index.exists():
        index.write_bytes(get(f"https://api.polyhaven.com/files/{name}"))
    files, out = json.loads(index.read_text()), {}
    for kind, keys in PH_MAPS.items():
        key = next((k for k in keys if k in files), None)
        if key is None:
            continue
        sizes = files[key]
        at = size if size in sizes else sorted(sizes, key=lambda s: int(s[:-1]))[0]
        form = "png" if kind == "height" and "png" in sizes[at] else "jpg"          # heights need more than 8 bits
        path = folder / f"{kind}_{at}.{form}"
        if not path.exists():
            path.write_bytes(get(sizes[at][form]["url"]))
        out[kind] = path
    return out


def _ambient_cg(name, size):
    folder = STORE / "acg" / f"{name}_{size}"
    if not folder.exists():
        data = get(f"https://ambientcg.com/get?file={name}_{size.upper()}-PNG.zip" if size == "1k" else f"https://ambientcg.com/get?file={name}_{size.upper()}-JPG.zip")
        folder.mkdir(parents=True)
        with zipfile.ZipFile(BytesIO(data)) as z:
            for n in z.namelist():
                if any(m in n for m in ACG_MAPS.values()):
                    (folder / n.rsplit("/", 1)[-1]).write_bytes(z.read(n))
    out = {}
    for kind, mark in ACG_MAPS.items():
        hit = [f for f in folder.iterdir() if mark in f.name]
        if hit:
            out[kind] = hit[0]
    return out


def paths(asset, size=SIZE):
    lib, name = asset.split(":")
    out = {"ph": _poly_haven, "acg": _ambient_cg}[lib](name, size)
    if "colour" not in out:
        raise ValueError(f"{asset}: no colour map among {sorted(out)}")
    return out


def _read(path):
    a = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    if a is None:
        raise ValueError(f"{path} is not a picture")
    top = {np.uint8: 255.0, np.uint16: 65535.0}[a.dtype.type]
    a = a.astype(np.float32) / top
    return a[..., 2::-1] if a.ndim == 3 else a


def load(asset, size=SIZE, maps=("colour", "normal", "rough", "height", "ao")):
    have, out = paths(asset, size), {}
    for kind in maps:
        a = _read(have[kind]) if kind in have else None
        if a is not None and kind not in ("colour", "normal") and a.ndim == 3:
            a = a[..., 0]
        if a is not None and kind in ("colour", "normal") and a.ndim == 2:
            a = np.dstack([a] * 3)
        out[kind] = a
    h, w = out["colour"].shape[:2]
    for kind, a in out.items():
        if a is not None and a.shape[:2] != (h, w):
            out[kind] = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA if a.shape[0] > h else cv2.INTER_CUBIC)
    return out


def page(asset):
    """Address of the asset's page, for the list of sources."""
    lib, name = asset.split(":")
    return f"https://polyhaven.com/a/{name}" if lib == "ph" else f"https://ambientcg.com/a/{name}"
