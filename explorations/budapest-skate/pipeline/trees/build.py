"""Builds everything the game loads for its trees: python pipeline/trees/build.py [output directory]

    trees.json    names, sizes and ranges of the shapes, looks of the species
    models.bin    paths of the wood and twig cards of all shapes (container.py)
    layers.webp   grey picture with the planes of all twig and bark pictures (see pictures())
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common
import container
import bark
import grow
import mesh
import species as S
import twigs

LAYER = 512
BARE = list(twigs.STYLES)
LEAVES = list(twigs.KINDS) + ["pine", "spruce", "thuja"]
LAYERS = [("leaf", k) for k in LEAVES] + [("bare", k) for k in BARE] + [("bark", k) for k in S.BARKS]
CACHE = common.BUILD / "trees_cache"
FAR_LOAD = {"twigs": 8, "hanging": 15, "hedge": 7}                 # most near cards that one far card replaces
TIGHT = 0.90                                                       # size of the far cards of a crown in masses: at full size they close the room between the masses, at 0.84 the crown of the light mesh is a tenth smaller than the near one
QUALITY = {"r": 65, "n": 50, "a": 55}


def oct_encode(v):
    v = v / np.abs(v).sum(1, keepdims=True)
    e = np.where((v[:, 1] >= 0)[:, None], v[:, [0, 2]], (1 - np.abs(v[:, [2, 0]])) * np.where(v[:, [0, 2]] >= 0, 1, -1))
    return np.clip(np.round((e * 0.5 + 0.5) * 255), 0, 255).astype(np.uint8)


def cell_side(kind):
    return twigs.KINDS[kind][1] if kind in twigs.KINDS else {"pine": 0.62, "spruce": 0.62, "thuja": 0.62}[kind]


def model(job):
    """One shape -> dict of arrays for both levels."""
    index, name = job
    habit, kind, count, scale, way, opt = S.MODELS[name]
    rnd = np.random.default_rng(100 + index)
    size = cell_side(kind) * scale
    if way == "hedge":
        near = mesh.hedge(rnd, opt["length"], opt["height"], opt["width"], size, count)
        far = mesh.hedge(rnd, opt["length"], opt["height"], opt["width"], size * 1.7, count // 5)
        far.cell[:] = 3
        height, radius, wood, paths = opt["height"], opt["length"] / 2, None, [[], []]
    else:
        wood, crown, _ = grow.grow(habit, 40 + index)
        height, radius = habit.height, habit.radius
        if way == "hanging":
            near = mesh.hanging_cards(wood, crown, rnd, count, size, opt["low"], opt.get("spread", 0.05))
        else:
            near = mesh.twig_cards(wood, crown, rnd, kind, count, size, **{k: v for k, v in opt.items() if k in ("droop", "side")})
        light = mesh.shade(near, wood, crown)
        far, load = mesh.far_cards(near, wood, rnd, FAR_LOAD[way], spread=TIGHT if habit.masses else 1.0, hanging=way == "hanging")
        carries = np.zeros(len(wood.pos), bool)                    # wood of the light level: only what leads to a far card
        carries[far.node] = True
        for i in range(len(wood.pos) - 1, 0, -1):
            carries[wood.parent[i]] |= carries[i]
        paths = [mesh.tubes(wood, 0, height, max(0.0095, 0.00095 * height), 0.0020 * height), mesh.tubes(wood, 1, height, 0.0021 * height, 0.0055 * height, carries)]
    box = 1.12 * max(height, 2 * radius)                           # positions are 16 bit numbers over a cube of this side around the foot (tree_worker.js)
    q = lambda p: np.clip(np.round((p / box + [0.5, 0.06, 0.5]) * 65535), 0, 65535).astype(np.uint16)
    out = {"meta": dict(name=name, height=round(height, 2), radius=round(radius, 2), box=round(box, 4), kind=kind, way=way)}
    if wood is not None:
        dist, limb, trunk = mesh.reach(wood)
        ao, _ = light.at(wood.pos, own=0.25)
    for level, (cards, tubes) in enumerate(((near, paths[0]), (far, paths[1]))):
        n = len(cards.base)
        if wood is not None:
            sway = np.clip(dist[cards.node] / (1.3 * radius), 0, 1)
            phase = (limb[cards.node] * 37 % 251)
        else:
            sway, phase = np.zeros(n), np.zeros(n, int)
        order = np.lexsort((cards.cell,))
        c8 = np.column_stack([oct_encode(cards.along), oct_encode(cards.face), oct_encode(cards.normal), cards.cell,
                              np.clip(np.round(cards.ao * 255), 0, 255), rnd.permutation(n) * 255 // max(n - 1, 1), np.round(sway * 255), phase]).astype(np.uint8)
        if cards.size.max() >= box:
            raise ValueError(f"{name}: a card is larger than the box of the tree")
        out[f"card{level}"] = np.column_stack([q(cards.base), np.round(cards.size / box * 65535).astype(np.uint16)])[order]
        out[f"cinfo{level}"] = c8[order]
        nodes, info, start = [], [], []
        for c, r, sides in tubes:
            start.append((len(c), sides))
            nodes.append(np.column_stack([q(wood.pos[c]), np.clip(np.round(r / box * 65535 * 4), 1, 65535)]))
            info.append(np.column_stack([np.clip(ao[c] * 255, 0, 255), np.clip(dist[c] / (1.3 * radius), 0, 1) * 255, limb[c] * 37 % 251, np.zeros(len(c))]))
        out[f"node{level}"] = np.concatenate(nodes).astype(np.uint16) if nodes else np.zeros((0, 4), np.uint16)
        out[f"ninfo{level}"] = np.concatenate(info).astype(np.uint8) if nodes else np.zeros((0, 4), np.uint8)
        out[f"path{level}"] = np.array(start, np.uint16).reshape(-1, 2)
        out["meta"][f"tris{level}"] = mesh.triangles(tubes) + 2 * n
        out["meta"][f"cards{level}"] = n
    return out


def cover(layer):
    """Share of each cell (0..2 near, 3 far) that is covered by leaves and by wood."""
    half = LAYER // 2
    cells = [layer[half:, :half], layer[half:, half:], layer[:half, :half], layer[:half, half:]]
    return np.array([[(c[..., 3] * (c[..., 0] > 0.25)).mean(), (c[..., 3] * (c[..., 0] <= 0.25)).mean()] for c in cells])


def balance(m, leaf, bare):
    """How much of the far cards may be drawn so that the light level has as many leaves, and in winter as much wood, as the near one.
    Without this a tree changes its density while one comes closer."""
    def area(level):
        c = m[f"card{level}"][:, 3] / 65535 * m["meta"]["box"]
        cell = m[f"cinfo{level}"][:, 6]
        at, wood = 0, 0.0
        for n, _ in m[f"path{level}"]:
            q = m[f"node{level}"][at:at + n].astype(float) / 65535 * m["meta"]["box"]
            r = q[:, 3] / 4
            wood += (np.linalg.norm(np.diff(q[:, :3], axis=0), axis=1) * (r[1:] + r[:-1]) / 2).sum() * np.pi / 2       # mean outline of a tube at a random angle
            at += n
        return (c * c * leaf[cell, 0]).sum(), (c * c * bare[cell].sum(1)).sum() / 2, wood                               # cards at random angles show half their area
    near, far = area(0), area(1)
    ground = np.pi * m["meta"]["radius"] ** 2
    m["meta"]["leafArea"] = round(near[0] / ground, 1)
    m["meta"]["dense"] = [round(min(1.0, near[0] / far[0]), 3), round(float(np.clip((near[1] + near[2] - far[2]) / far[1], 0.05, 1.0)), 3)]


def picture(job):
    """One layer as float [512, 512, 4], from the cache when it is newer than the code that paints it."""
    what, kind = job
    f = CACHE / f"{what}_{kind}.npy"
    code = max(Path(m.__file__).stat().st_mtime for m in ((bark,) if what == "bark" else (twigs, twigs.L)))
    if f.exists() and f.stat().st_mtime > code:
        return np.load(f)
    cv2.setNumThreads(1)
    a = {"leaf": twigs.leaf_layer, "bare": twigs.bare_layer, "bark": bark.layer}[what](kind).astype(np.float32)
    CACHE.mkdir(parents=True, exist_ok=True)
    np.save(f, a)
    return a


def pictures(out, layers):
    """Three grey pictures, each with all layers in rows of eight: brightness; normals (x left half, y right half, half size); coverage."""
    cols, rows = 8, -(-len(layers) // 8)
    total = 0
    for name, take, side in (("r", lambda a: a[..., 0], LAYER), ("n", None, LAYER // 2), ("a", lambda a: a[..., 3], LAYER)):
        planes = [take(a) for a in layers] if take else [np.hstack([cv2.resize(a[..., k], (side, side), interpolation=cv2.INTER_AREA) for k in (1, 2)]) for a in layers]
        w = planes[0].shape[1]
        sheet = np.zeros((rows * side, cols * w), np.float32)
        for i, p in enumerate(planes):
            y, x = (i // cols) * side, (i % cols) * w
            sheet[y:y + side, x:x + w] = p
        f = out / f"layers_{name}.webp"
        Image.fromarray(np.clip(np.round(sheet * 255), 0, 255).astype(np.uint8)).save(f, quality=QUALITY[name], method=6)
        total += f.stat().st_size
    return total


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else common.DATA / "trees"
    out.mkdir(parents=True, exist_ok=True)
    names = list(S.MODELS)
    with ProcessPoolExecutor(2) as pool:
        models = list(pool.map(model, enumerate(names)))
        layers = list(pool.map(picture, LAYERS))
    arrays, meta = {}, []
    keys = ["card0", "cinfo0", "node0", "ninfo0", "path0", "card1", "cinfo1", "node1", "ninfo1", "path1"]
    at = dict.fromkeys(keys, 0)
    shares = {name: cover(a) for name, a in zip(LAYERS, layers) if name[0] != "bark"}
    for m in models:
        info = m["meta"]
        kind = info["kind"]
        balance(m, shares["leaf", kind], shares["bare", twigs.KINDS[kind][2] if kind in twigs.KINDS else "medium"])
        for k in keys:
            info[k] = [at[k], len(m[k])]
            at[k] += len(m[k])
        meta.append(info)
        print(f"{info['name']:12s} {info['height']:5.1f} m  near {info['tris0']:5d} triangles ({info['cards0']} cards)  far {info['tris1']:5d} ({info['cards1']} cards)  leaf area {info['leafArea']:4.1f}  far cards drawn {info['dense']}")
    for k in keys:
        arrays[k] = np.concatenate([m[k] for m in models])
    wire, raw = container.write(out / "models.bin", {}, arrays)
    looks = []
    for code, (key, shapes, k) in S.LOOKS.items():
        style = twigs.KINDS[k["leaf"]][2] if k["leaf"] in twigs.KINDS else "medium"
        looks.append(dict(k, code=code, key=key, shapes=[names.index(s) for s in shapes], leaf=LAYERS.index(("leaf", k["leaf"])), bare=LAYERS.index(("bare", style)), bark=LAYERS.index(("bark", k["bark"]))))
    pix = pictures(out, layers)
    info = dict(models=meta, looks=looks, layers=[f"{a}_{b}" for a, b in LAYERS], layerSize=LAYER)
    (out / "trees.json").write_text(json.dumps(info, separators=(",", ":")))
    print(f"models {wire / 1e3:.0f} kB on the wire ({raw / 1e6:.1f} MB raw), pictures {pix / 1e3:.0f} kB, {len(layers)} layers")


if __name__ == "__main__":
    main()
