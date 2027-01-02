"""Pieces of facades: a window axis of one storey, a gate, a shop front, a balcony.  Budapest's 100,000 houses are put together from them.

    from modules.base import module

    @module("eclectic_pediment", cell=(3.0, 3.9), role="upper")
    def _(k):
        o = k.window(arched(0, 0.9, 1.2, 2.3), depth=0.22)          # hole in the wall, joinery and glass
        k.surround(o, w=0.2, d=0.09, mat="trim")
        with k.use("trim"), k.at(0, 0, 3.35):
            k.pediment(1.9, 0.4, 0.05)

Frame of a piece: x = 0 is the middle of the axis, y = 0 the face of the wall, -y the street, z = 0 the floor of the storey, z = cell[1] the floor above.
The wall itself is not drawn by the piece; the building has it.  What stands out of it or lies in a hole is.

Every function is called three times:
    k.level == "relief"   as detailed as you like.  Seen straight from the front it becomes a picture (normals, height, openness, materials), which the wall shader
                          uses at every distance and which the near mesh uses for fine ornament;
    k.level == 0          mesh for the first 35 m: silhouettes, holes, joinery.  At most BUDGET[0] triangles.  Ornament flatter than 4 cm belongs in the relief;
    k.level == 1          mesh from 35 m to about 170 m: only what stands out more than 10 cm.  At most BUDGET[1] triangles, holes are left to the shader.
Use `if k.level == "relief":` for ornament and `if k.level == 1: return` for things too small.

Materials are fixed, the building gives the colours:
    wall    rendered or brick wall of the house        frame   painted window joinery           iron   railings, brackets
    trim    surrounds, cornices, stucco                 glass   panes                            wood   gates and shutters
    stone   plinth, steps, stone shop fronts            sign    board with a shop's name         cloth  awnings
    bars    flat panels in which the shader cuts a railing: drawn by k.railing(path, h, z, pattern); names of the patterns: RAILINGS
The relief picture has room for wall, trim, frame, glass and one more (`special`: one of iron, wood, stone, sign, cloth); others are mapped by `slots`.

    python -m modules.base bake [names]        relief and meshes -> BUILD/modules/<name>.npz
    python -m modules.base sheet out.png [names]    contact sheet with real shadows
"""
import argparse
import hashlib
import importlib
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry.polygon import orient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common  # noqa: E402
from kit import Kit  # noqa: E402
from kit import kit as K  # noqa: E402

MATERIALS = {"wall": "#cdb48a", "trim": "#dccfb4", "frame": "#6a4a35", "glass": "#1c2226", "iron": "#26282a", "wood": "#4d3625", "stone": "#a89c86", "sign": "#7a2f2a", "cloth": "#8d3b32", "bars": "#26282a"}
SPECIAL = ("iron", "wood", "stone", "sign", "cloth")
RAILINGS = ("bars", "rings", "scrolls", "lyre", "tubes", "sheet", "whiplash", "volutes", "mesh", "glass", "flats")     # drawn by web/src/world/facade/railings.js, same order there
ROLES = ("upper", "ground", "gate", "shop", "balcony", "attic", "blind", "stair")      # where a piece may stand
PIXELS = (256, 320)                                                # of the relief picture, whatever the size of the cell
BUDGET = (900, 90)                                                 # triangles at level 0 and 1
FILES = ("samples", "eclectic", "secession", "modern", "houses", "ground", "balconies", "offices")          # one file for each author; files that do not exist yet are skipped
OUT = common.BUILD / "modules"
VERSION = 4                                                        # of the baking; a new number bakes everything again
REGISTRY = {}


class Module:
    def __init__(self, name, build, cell, role, slots, special, tags):
        self.name, self.build, self.cell, self.role, self.special, self.tags = name, build, cell, role, special, tags
        self.slots = {"stone": "trim", "iron": "frame", "wood": "frame", "sign": "trim", "cloth": "trim", "bars": "frame", **(slots or {})}
        if special:
            self.slots[special] = "special"


def module(name, cell, role="upper", special=None, slots=None, tags=()):
    """Registers a piece.  cell: width of the axis and height of the storey it was drawn for; buildings stretch it by up to a fifth.
    special: the fifth material of the relief picture.  slots: {"iron": "trim"} maps other materials to the four that are always there.
    tags: words that the choice of pieces for a style can use, such as "eclectic", "rich", "1900s"."""
    if role not in ROLES or special not in (None, *SPECIAL):
        raise ValueError(f"{name}: unknown role or special material")
    def add(f):
        if name in REGISTRY:
            raise ValueError(f"two pieces are called {name}")
        REGISTRY[name] = Module(name, f, cell, role, slots, special, tuple(tags))
        return f
    return add


class PieceKit(Kit):
    """The modelling kit with holes in the wall behind the piece."""
    def __init__(self, level, seed=1):
        super().__init__(1 if level == 1 else 0, seed)
        self.level, self.openings = level, []
        for name, c in MATERIALS.items():
            self.material(name, c, kind="window" if name == "glass" else "solid", rough=0.1 if name == "glass" else 0.8)
        self.mat = self.names["trim"]

    def opening(self, shape, depth=0.22, reveal="wall"):
        """A hole in the wall with its reveals; the caller fills it at y = depth.  Returns the outline."""
        p = orient(shape[0] if isinstance(shape, tuple) else shape)
        self.openings.append((p, depth))
        if self.level != 1:
            c = np.asarray(p.exterior.coords)
            with self.use(reveal):
                for a, b in zip(c[:-1], c[1:]):
                    self.face([[a[0], 0, a[1]], [b[0], 0, b[1]], [b[0], depth, b[1]], [a[0], depth, a[1]]])
        return p

    def window(self, shape, depth=0.22, sashes=2, transom=0.68, frame=0.075, bar=0.05, panes=0, reveal="wall", mat="frame"):
        """Opening with joinery and glass.  sashes: number of wings side by side; transom: height of the cross bar as a share of the opening (0: none);
        panes: glazing bars across every wing."""
        p = self.opening(shape, depth, reveal)
        if self.level == 1:
            return p
        x0, z0, x1, z1 = p.bounds
        self.joinery(p, depth, [x0 + (x1 - x0) * i / sashes for i in range(1, sashes)], [z0 + (z1 - z0) * transom] if transom else [],
                     [z0 + (z1 - z0) * (transom or 1) * i / (panes + 1) for i in range(1, panes + 1)], frame, bar, mat)
        return p

    def railing(self, path, h=1.0, z=0, pattern="bars"):
        """Railing along a path [(x, y), ...], cut out of a flat panel by the shader (two triangles for each side of each stretch); its handrail is real at level 0."""
        if self.level == "relief":
            return super().fence(path, h, z, step=0.12, bar=0.018)
        n = RAILINGS.index(pattern)
        for a, b in zip(path[:-1], path[1:]):
            with self.along(a, b, z) as L, self.use("bars"):
                q, uv = [[0, 0, 0], [L, 0, 0], [L, 0, h], [0, 0, h]], [[n, 0], [n, 0], [n, 1], [n, 1]]
                self.face(q, uv)
                self.face([q[1], q[0], q[3], q[2]], [uv[1], uv[0], uv[3], uv[2]])
                if self.level == 0:
                    with self.use("iron"):
                        self.beam((0, 0, h - 0.015), (L, 0, h - 0.015), 0.05, 0.03)

    def fence(self, path, h=1.1, z=0, **how):
        return self.railing(path, h, z) if self.level == 1 else super().fence(path, h, z, **how)

    def joinery(self, p, depth, posts, rails, bars, frame=0.075, bar=0.05, mat="frame"):
        """Frame along the outline, posts (x), rails (z) and thin bars (z) in the plane y = depth, glass 5 cm behind."""
        x0, z0, x1, z1 = p.bounds
        wood = [p.difference(p.buffer(-frame, join_style="mitre"))] + [shapely.box(x - frame * 0.7, z0, x + frame * 0.7, z1) for x in posts] + [shapely.box(x0, z - frame * 0.8, x1, z + frame * 0.8) for z in rails]
        wood += [shapely.box(x0, z - bar / 2, x1, z + bar / 2) for z in bars]
        wood = shapely.union_all(wood).intersection(p).buffer(0)
        with self.use(mat):
            for q in K._parts(wood):
                self.plate(q, 0.05, depth)
        with self.use("glass"):
            v, f = K._earcut(p)
            self.mesh(np.column_stack([v[:, 0], np.full(len(v), depth + 0.05), v[:, 1]]), f, uv=v - [x0, z0], aux=0.5)


def load(names=None):
    """All pieces, or those named.  PIECES=eclectic,ground in the environment reads only these files (somebody else's may be in the middle of a change)."""
    here = Path(__file__).resolve().parent
    for f in os.environ["PIECES"].split(",") if os.environ.get("PIECES") else FILES:
        if (here / f"{f}.py").exists():
            importlib.import_module(f"modules.{f}")
    missing = [n for n in names or [] if n not in REGISTRY]
    if missing:
        raise SystemExit(f"unknown pieces: {', '.join(missing)}")
    return [REGISTRY[n] for n in names] if names else list(REGISTRY.values())


def built(m, level):
    k = PieceKit(level)
    m.build(k)
    return k


def with_wall(k, cell, margin=0.0):
    """Adds the wall of the house behind the piece, with the holes cut out."""
    w, h = cell
    p = shapely.box(-w / 2 - margin, -margin, w / 2 + margin, h + margin)
    if k.openings:
        p = p.difference(shapely.union_all([o for o, _ in k.openings]))
    with k.use("wall"):
        for q in K._parts(p):
            v, f = K._earcut(q)
            k.mesh(np.column_stack([v[:, 0], np.zeros(len(v)), v[:, 1]]), f, uv=v)
    return k


def relief(m, samples=3, rays=24, threads=2):
    """normal [h, w, 3] (x right, y towards the viewer, z up), height in front of the wall (m), openness, shares of trim, frame, glass, special; row 0 on top"""
    k = with_wall(built(m, "relief"), m.cell, 0.4)
    v, n, uv, aux, f, mat, s = k.arrays()
    W, H = PIXELS
    with tempfile.TemporaryDirectory() as t:
        K._write_mesh(f"{t}/in.mesh", v, n, f, mat, k.palette, k.lights)
        subprocess.run([str(K.TOOL), "ortho", f"{t}/in.mesh", f"{t}/o.f32", str(W), str(H), str(-m.cell[0] / 2), str(m.cell[0] / 2), "0", str(m.cell[1]), str(samples), str(rays), str(threads)], check=True)
        o = np.fromfile(f"{t}/o.f32", np.float32).reshape(H, W, 21)
    share = {name: o[..., 5 + i] for i, name in enumerate(MATERIALS)}
    out = np.zeros((H, W, 4), np.float32)
    for name, a in share.items():
        if name == "wall":
            continue
        slot = name if name in ("trim", "frame", "glass") else m.slots[name]
        out[..., ("trim", "frame", "glass", "special").index(slot)] += a
    normal = np.stack([o[..., 0], -o[..., 1], o[..., 2]], -1)
    normal = bevelled(normal, o[..., 3], m.cell[0] / W, m.cell[1] / H)
    return dict(normal=normal, height=o[..., 3], open=o[..., 4], share=out), len(f)


def bevelled(normal, height, dx, dz):
    """Real edges are never sharp: where the height jumps, the surface leans by up to 45 degrees over one pixel on each side, so edges catch the light."""
    p = np.pad(height, 1, mode="edge")
    gx, gz = (p[1:-1, 2:] - p[1:-1, :-2]) / (2 * dx), (p[:-2, 1:-1] - p[2:, 1:-1]) / (2 * dz)
    g = np.hypot(gx, gz)
    k = np.minimum(1, 1 / np.maximum(g, 1e-6)) * (g > 0.25)         # smooth curves already have their own normals
    n = normal - np.stack([gx * k, np.zeros_like(gx), gz * k], -1) * np.maximum(normal[..., 1:2], 0)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def ends(p):
    """Outline of an opening for the shader: centre x, sill z, width, height, rise of the arch (0 for a straight lintel)"""
    x0, z0, x1, z1 = p.bounds
    c = np.asarray(p.exterior.coords)
    side = c[np.abs(c[:, 0] - x0) < 1e-6]
    return [float(x) for x in ((x0 + x1) / 2, z0, x1 - x0, z1 - z0, z1 - side[:, 1].max())]


def inside(v, f, mat):
    """Where the light of the corners is measured (mat: material of each face).  Corners often lie hidden in another part (glass behind the frame, a frieze behind a console), so it is taken on the way from the corner to the middle of its faces."""
    share = np.where(mat == list(MATERIALS).index("glass"), 0.35, 0.2)[:, None]      # glass reaches 7 to 15 cm behind the frame on every side
    to, w, mid = np.zeros((len(v), 3)), np.zeros(len(v)), v[f].mean(1)
    for c in range(3):
        np.add.at(to, f[:, c], (mid - v[f[:, c]]) * share)
        np.add.at(w, f[:, c], 1)
    return v + to / np.maximum(w, 1)[:, None]


def bake(m, force=False, threads=2):
    path = OUT / f"{m.name}.npz"
    mesh, mark = {}, hashlib.sha1(repr((VERSION, PIXELS, m.cell, m.role, m.special, sorted(m.slots.items()), m.tags)).encode())
    ks = {level: built(m, level) for level in ("relief", 0, 1)}
    for k in ks.values():
        for part in (*k.v, *k.f, *k.m):
            mark.update(np.ascontiguousarray(part).tobytes())
        mark.update(repr([(o.wkt, d) for o, d in k.openings]).encode())
    mark = mark.hexdigest()
    if path.exists() and not force and str(np.load(path)["mark"]) == mark:
        return f"{m.name}: unchanged"
    w, h = m.cell
    for o, _ in ks[0].openings:
        if not shapely.box(-w / 2, 0, w / 2, h).buffer(1e-6).contains(o):
            raise ValueError(f"{m.name}: an opening sticks out of its cell")
    note = []
    for level in (0, 1):
        k = ks[level]
        if not k.f:
            mesh[f"v{level}"], mesh[f"i{level}"] = np.zeros((0, 10), np.float32), np.zeros((0, 3), np.int32)
            note.append("0")
            continue
        v, n, uv, aux, f, mat, s = k.arrays()
        if len(f) > BUDGET[level]:
            raise ValueError(f"{m.name}: {len(f)} triangles at level {level}, allowed are {BUDGET[level]}")
        scene = with_wall(built(m, 0), m.cell, 1.0)                 # the light is that of the full piece on its wall
        sv, sn, _, _, sf, sm, _ = scene.arrays()
        first = len(sv)
        light = K.bake(np.concatenate([sv, inside(v, f, mat) + n * 0.01]), np.concatenate([sn, n]), sf, sm, k.palette, k.lights, 48, threads, first)[:, 0]
        free = 0.5 * (1 + n[:, 2]) + 0.16 * (1 - n[:, 2])
        openness = np.clip(light / np.maximum(free * (0.5 - 0.5 * np.minimum(n[:, 1], 0) + 0.25), 1e-3), 0, 1)
        m_v = np.zeros(len(v), np.int32)
        m_v[f.reshape(-1)] = np.repeat(mat, 3)
        bars = m_v == list(MATERIALS).index("bars")
        openness[bars] = uv[bars, 1]                                # height within the panel; the pattern stays in uv[0]
        rec = np.column_stack([v, n, openness, m_v, uv]).astype(np.float32)
        u, inv = np.unique(np.round(rec, 4), axis=0, return_inverse=True)
        mesh[f"v{level}"], mesh[f"i{level}"] = u, inv.reshape(-1)[f].astype(np.int32)
        note.append(f"{len(f)}")
    pic, tris = relief(m, threads=threads)
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, mark=mark, cell=np.array(m.cell, np.float32), role=m.role, special=m.special or "", tags=np.array(m.tags, dtype=str),
                        openings=np.array([[*ends(o), d] for o, d in ks["relief"].openings], np.float32).reshape(-1, 6), **mesh, **pic)
    return f"{m.name}: triangles {note[0]} and {note[1]}, relief from {tris}"


def sheet(mods, path, size=(420, 420), columns=6, sun=(140, 42)):
    """Each piece three times in a row on its wall, seen from the pavement on the other side of the street and drawn with real shadows."""
    from PIL import Image, ImageDraw
    def draw(m):
        k = PieceKit("relief")
        w, h = m.cell
        holes = []
        for i in (-1, 0, 1):
            with k.at(i * w, 0, 0):
                k.openings = []
                m.build(k)
                holes += [shapely.affinity.translate(o, i * w, 0) for o, _ in k.openings]
        k.openings = [(o, 0) for o in holes]
        with_wall(k, (w * 3, h), 0.5)
        v, n, uv, aux, f, mat, s = k.arrays()
        v = v + [0, 0, 1.0]
        with tempfile.TemporaryDirectory() as t:
            K._write_mesh(f"{t}/in.mesh", v, n, f, mat, k.palette, [])
            eye, at = (-w * 0.9, -w * 1.75, 1.0 + h * 0.42), (0.0, 0.0, 1.0 + h * 0.5)
            subprocess.run([str(K.TOOL), "render", f"{t}/in.mesh", f"{t}/o.ppm", str(size[0]), str(size[1]), *map(str, eye), *map(str, at), "52", str(sun[0]), str(sun[1]), "0", "1"], check=True)
            im = Image.open(f"{t}/o.ppm").convert("RGB")
        ImageDraw.Draw(im).text((6, 5), f"{m.name}  {w:g} x {h:g}", fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
        return im
    with ThreadPoolExecutor(2) as ex:
        ims = list(ex.map(draw, mods))
    rows = -(-len(ims) // columns)
    out = Image.new("RGB", (size[0] * min(columns, len(ims)), size[1] * rows))
    for i, im in enumerate(ims):
        out.paste(im, (size[0] * (i % columns), size[1] * (i // columns)))
    out.save(path)


if __name__ == "__main__":
    # the module must exist only once, or the decorator would fill a second registry
    from modules import base
    a = argparse.ArgumentParser()
    a.add_argument("what", choices=["bake", "sheet"])
    a.add_argument("args", nargs="*")
    a.add_argument("--force", action="store_true")
    a = a.parse_args()
    t0 = time.time()
    if a.what == "bake":
        for m in base.load(a.args):
            print(base.bake(m, a.force), flush=True)
    else:
        base.sheet(base.load(a.args[1:]), a.args[0])
    print(f"{time.time() - t0:.0f} s")
