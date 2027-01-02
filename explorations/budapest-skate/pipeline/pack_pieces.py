"""Facade pieces (modules/*.py, baked by modules/base.py) -> web/data/pieces/

pieces.json   for each layer: name, role, tags, cell [w, h] in metres, openings [[x, sill, width, height, rise of the arch, depth], ...], triangles at level 0 and 1.
              Layer 0 is the plain wall.
pieces.bin    near meshes, arrays v<layer>_<level> and i<layer>_<level>
a.webp        right and up part of the normal (0.5 = 0), height in front of the wall (-0.5 .. 1.5 m), lossless
b.webp        shares of trim, frame and glass, 16 steps, lossless
c.webp        share of the special material, 16 steps, lossless
d.webp        openness, lossy
Each picture holds COLUMNS pieces in a row, row 0 on top.

The number of a piece is stored in the building table, so it must not change: modules/layers.json keeps the order, new pieces are added at the end.
All pieces of docs/facades.json are in the list from the start; those that are not made yet look like a plain wall.

    python pack_pieces.py
"""
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image

import common
import container
from modules import base

COLUMNS = 8
SIDE = 0.25                                                         # m from the side of the field of a gate in which the light of the plain wall comes back
LAYERS = Path(__file__).resolve().parent / "modules" / "layers.json"
OUT = common.DATA / "pieces"


def sides_open(d):
    """Openness of a gate that reaches that of the plain wall at both sides of its field.  A gate stands alone between other pieces: without this its field was a darker rectangle with sharp edges on the wall.
    Balconies and bands repeat from field to field, so they keep their own light."""
    w = d["open"].shape[1]
    side = (np.minimum(np.arange(w), np.arange(w)[::-1]) + 0.5) * float(d["cell"][0]) / w       # metres to the nearer side
    return 1 - (1 - d["open"]) * np.clip(side / SIDE, 0, 1)


def layers():
    """Name -> layer.  Unknown pieces get the next free number."""
    old = json.loads(LAYERS.read_text()) if LAYERS.exists() else []
    known = list(old)
    for m in base.load():
        if m.name not in known:
            known.append(m.name)
    if len(known) > 255:
        raise ValueError("more than 255 pieces")
    if known != old:                                                # in one step: several processes read this file at the same time
        new = LAYERS.with_suffix(f".{os.getpid()}")
        new.write_text(json.dumps(known, indent=0) + "\n")
        new.replace(LAYERS)
    return {n: i + 1 for i, n in enumerate(known)}


def mesh(v, f):
    """v: [n, 10] x, y, z, normal, openness, material, u, v in the frame of the kit -> int16 [n, 6]: right, up, out (mm) | normal | material | openness, pattern of a railing"""
    p = np.round(np.column_stack([v[:, 0], v[:, 2], -v[:, 1]]) * 1000).astype(np.int64)
    if len(p) and np.abs(p).max() > 32767:
        raise ValueError("piece larger than 32 m")
    n = np.round(np.column_stack([v[:, 3], v[:, 5], -v[:, 4]]) * 127).astype(np.int64) & 255
    rec = np.column_stack([p, n[:, 0] | n[:, 1] << 8, n[:, 2] | v[:, 7].astype(np.int64) << 8, np.round(v[:, 6] * 255).astype(np.int64) | np.where(v[:, 7] == list(base.MATERIALS).index("bars"), np.round(v[:, 8]), 0).astype(np.int64) << 8])
    rec = np.where(rec > 32767, rec - 65536, rec).astype(np.int16)
    u, inv = np.unique(rec, axis=0, return_inverse=True)
    f = inv.reshape(-1)[f]
    return u, f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]


def main(out=OUT, only=None):
    """only: names of the pieces that are needed (tests); the others stay plain, and the pictures are packed quickly instead of tightly."""
    num = layers()
    W, H = base.PIXELS
    rows = -(-(max(num.values()) + 1) // COLUMNS)
    pic = {k: np.zeros((rows * H, COLUMNS * W, 3), np.uint8) for k in "abcd"}
    pic["a"][..., :2], pic["a"][..., 2], pic["d"][:] = 128, 64, 255         # plain wall: normal straight out, height 0, open
    head = [{"name": "plain", "role": "blind", "tags": [], "cell": [3.0, 3.0], "openings": [], "triangles": [0, 0]}] + [None] * max(num.values())
    arrays = {}
    here = {m.name: m for m in base.load()}
    q = lambda a, bits: np.round(np.round(np.clip(a, 0, 1) * (2 ** bits - 1)) / (2 ** bits - 1) * 255).astype(np.uint8)
    for name, layer in num.items():
        if name not in here or only is not None and name not in only:   # a piece that does not exist (yet) keeps its number and looks like a plain wall
            head[layer] = {**head[0], "name": name}
            continue
        d = np.load(base.OUT / f"{name}.npz")
        at = (slice(layer // COLUMNS * H, (layer // COLUMNS + 1) * H), slice(layer % COLUMNS * W, (layer % COLUMNS + 1) * W))
        nr, s = d["normal"], d["share"]
        pic["a"][at] = np.stack([q(nr[..., 0] * 0.5 + 0.5, 7), q(nr[..., 2] * 0.5 + 0.5, 7), q((d["height"] + 0.5) / 2, 8)], -1)
        pic["b"][at] = q(s[..., :3], 4)
        pic["c"][at] = q(s[..., 3:4], 4)
        pic["d"][at] = q(sides_open(d) if str(d["role"]) == "gate" else d["open"], 8)[..., None]
        tri = []
        for level in (0, 1):
            v, f = mesh(d[f"v{level}"], d[f"i{level}"]) if len(d[f"i{level}"]) else (np.zeros((0, 6), np.int16), np.zeros((0, 3), int))
            arrays[f"v{layer}_{level}"], arrays[f"i{layer}_{level}"] = (v, "delta"), f.reshape(-1).astype(np.uint16)
            tri.append(len(f))
        head[layer] = {"name": name, "role": str(d["role"]), "tags": [str(t) for t in d["tags"]], "special": str(d["special"]), "cell": [round(float(c), 3) for c in d["cell"]],
                       "openings": [[round(float(x), 3) for x in o] for o in d["openings"]], "triangles": tri}
    out.mkdir(parents=True, exist_ok=True)
    size = {}
    for k, how in (("a", dict(lossless=True)), ("b", dict(lossless=True)), ("c", dict(lossless=True)), ("d", dict(quality=60))):
        Image.fromarray(pic[k]).save(out / f"{k}.webp", method=6 if only is None else 0, exact=True, **how)
        size[k] = (out / f"{k}.webp").stat().st_size
    size["bin"] = container.write(out / "pieces.bin", {}, arrays)[0]
    (out / "pieces.json").write_text(json.dumps({"pixels": [W, H], "columns": COLUMNS, "materials": list(base.MATERIALS), "pieces": head}, separators=(",", ":")))
    print(f"{len(here)} pieces, {len(head)} layers: " + ", ".join(f"{k} {v / 1024:.0f} KB" for k, v in size.items()))


if __name__ == "__main__":
    main()
