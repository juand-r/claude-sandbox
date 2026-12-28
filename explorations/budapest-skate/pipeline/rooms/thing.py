"""One thing that stands in a room behind a shop window: the modelling kit with inks, pictures and people, and the way to its picture (tracer.cpp).

The things look to -y (to the street), z is up, metres.  A thing is a function thing(k) with the decorator @thing(name, ...); sheet.py draws all of them on one sheet.
"""
import contextlib
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import common  # noqa: E402
import container  # noqa: E402
import prints  # noqa: E402
from kit.kit import KINDS, Kit, linear  # noqa: E402

PATTERNS = ["plain", "grain_u", "grain_v", "mottled", "chequer", "stripes", "tiles", "folds"]      # as in tracer.cpp
PAINTS = "ABC"                                                     # an ink "A0.8" has 0.8 of the first paint; which colour that is, the game decides (web/src/world/facade/outfits.js)
THINGS = {}


def thing(name, density, distance=6.0, paint=False, hang=False, glow=0.0, floor=None, eye=1.6, open_only=False, own=False, seed=1):
    """density: texels per metre.  distance, eye: from where the picture is taken.  paint: inks are shares of three paints.  hang: its upper edge hangs at a height, not its foot; glow: how much it shines by itself.
    open_only: only there while the shop is open (people).  own: every one has its own paints (dummies), not the ones of the shop."""
    def add(f):
        if name in THINGS:
            raise ValueError(f"two things are called {name}")
        THINGS[name] = dict(draw=f, density=density, distance=distance, paint=paint, hang=hang, glow=glow, floor=not hang if floor is None else floor, eye=eye, open_only=open_only, own=own, seed=seed)
        return f
    return add


def flat(name, w, h, density, paint=False, glow=0.0):
    """A thing without depth that sticks on the glass: a function f(w, h) of the size in texels that returns a picture [h, w, 4] (0..255, sRGB).  paint: red, green and blue are shares of the paints A, B and C."""
    def add(f):
        if name in THINGS:
            raise ValueError(f"two things are called {name}")
        THINGS[name] = dict(flat=f, size=(w, h), density=density, paint=paint, glow=glow, hang=False, open_only=False, own=False)
        return f
    return add


def _light(c):
    """Colour of an ink, linear: '#rrggbb', or shares of the paints: 'A', 'B0.7', 'C0.4'."""
    if c[0] in PAINTS:
        out = [0.0, 0.0, 0.0]
        out[PAINTS.index(c[0])] = float(c[1:] or 1.0)
        return out
    return linear(c)


class Thing(Kit):
    def __init__(self, seed=1):
        super().__init__(0, seed)
        self.pictures = []

    @contextlib.contextmanager
    def ink(self, colour, rough=0.6, metal=0.0, kind="solid", pattern="plain", size=(1.0, 1.0), colour2=None, picture=None, bright=1.0):
        """Everything inside is made of this.  picture: an RGB image (array, 0..255) laid on with uv 0..1.  A pattern without colour2 has a darker shade of the same colour."""
        name = f"{colour} {rough} {metal} {kind} {pattern} {size} {colour2} {id(picture) if picture is not None else ''} {bright}"
        if name not in self.names:
            at = -1
            if picture is not None:
                at = len(self.pictures)
                self.pictures.append(np.asarray(picture))
            old = self.mat
            self.material(name, "#808080", rough=rough, metal=metal, kind=kind)
            self.mat = old
            self.palette[self.names[name]].update(light=_light(colour), light2=_light(colour2) if colour2 else [0.7 * c for c in _light(colour)], own=PATTERNS.index(pattern), own_size=size, picture=at, bright=bright)
        with self.use(name):
            yield self

    def some(self, *choices):
        return choices[int(self.rng.integers(len(choices)))]

    def between(self, a, b):
        return float(self.rng.uniform(a, b))

    def card(self, w, h, x=0, y=0, z=0, picture=None, **ink):
        """Upright board that looks to the street, with a picture on it."""
        with self.ink(ink.pop("colour", "#ffffff"), picture=picture, **ink):
            self.mesh([[x - w / 2, y, z], [x + w / 2, y, z], [x + w / 2, y, z + h], [x - w / 2, y, z + h]], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [1, 0], [1, 1], [0, 1]])

    # ---- for the tracer ----
    def write(self, path):
        v, n, uv, _, f, m, _ = self.arrays()
        rows = []
        for e in self.palette:
            own = "light" in e
            c, c2 = (e["light"], e["light2"]) if own else (linear(e["color"]), [0, 0, 0])
            kind = "solid" if KINDS[e["kind"]] == "window" else KINDS[e["kind"]]
            rows.append([*c, e["rough"], e["metal"], KINDS.index(kind), e.get("picture", -1), e.get("bright", 1.0), e.get("own", 0), *e.get("own_size", (1, 1)), *c2, 0, 0])
        with open(path, "wb") as o:
            o.write(np.array([len(v), len(f), len(rows), len(self.pictures)], "<i4").tobytes())
            for a, t in ((v, "<f4"), (n, "<f4"), (uv, "<f4"), (f, "<i4"), (m, "<i4"), (rows, "<f4")):
                o.write(np.asarray(a, t).tobytes())
            for p in self.pictures:
                p = p[..., :3] / 255.0
                o.write(np.array([p.shape[1], p.shape[0]], "<i4").tobytes() + np.where(p > 0.04045, ((p + 0.055) / 1.055) ** 2.4, p / 12.92).astype("<f4").tobytes())
        return v

    def bounds(self, v, distance, eye):
        """The part of the plane y = 0 that the thing covers, seen from there."""
        x = 0.5 * (v[:, 0].min() + v[:, 0].max())
        k = distance / (distance + v[:, 1])
        px, pz = x + (v[:, 0] - x) * k, eye + (v[:, 2] - eye) * k
        return float(px.min()), float(px.max()), float(pz.min()), float(pz.max())


def picture_of(name, samples, tool, threads=4, finer=1.0, cache=None):
    """-> r g b (linear, times the share), share [h, w, 4], the place (x0, x1, z0, z1) in metres, and whether something is written on it.  finer: factor for the density.  cache: folder for pictures that were drawn before from exactly the same model."""
    t, before = THINGS[name], prints.COUNT["words"]
    if "flat" in t:
        w, h = (max(4, int(np.ceil(s * t["density"] * finer / 4)) * 4) for s in t["size"])
        p = np.asarray(t["flat"](w, h), float) / 255.0
        rgb = p[..., :3] if t["paint"] else np.where(p[..., :3] > 0.04045, ((p[..., :3] + 0.055) / 1.055) ** 2.4, p[..., :3] / 12.92)
        return np.dstack([rgb * p[..., 3:], p[..., 3]]).astype("f4"), (-t["size"][0] / 2, t["size"][0] / 2, 0.0, t["size"][1]), prints.COUNT["words"] > before
    k = Thing(t["seed"])
    t["draw"](k)
    with tempfile.TemporaryDirectory() as d:
        v = k.write(f"{d}/in.bin")
        x0, x1, z0, z1 = k.bounds(v, t["distance"], t["eye"])
        if t["floor"]:
            z0 = min(z0, 0.0) - 0.02
        q = t["density"] * finer
        w, h = (max(4, int(np.ceil((b - a) * q / 4 + 0.05)) * 4) for a, b in ((x0, x1), (z0, z1)))
        cx = (x0 + x1) / 2
        x0, x1 = cx - w / q / 2, cx + w / q / 2
        z0, z1 = (z1 - h / q, z1) if t["hang"] else (z0, z0 + h / q)
        how = [str(w), str(h), *(f"{a:.5f}" for a in (x0, x1, z0, z1, t["distance"], t["eye"])), str(int(t["floor"])), str(int(t["paint"])), str(samples)]
        out = Path(d) / "out.f32"
        if cache:
            key = hashlib.sha1(Path(f"{d}/in.bin").read_bytes() + (HERE / "tracer.cpp").read_bytes() + " ".join(how).encode()).hexdigest()
            out = Path(cache) / f"{name}_{key[:16]}.f32"
        if not out.exists():
            part = out.with_suffix(".part")
            subprocess.run([str(tool), f"{d}/in.bin", str(part), *how, str(threads)], check=True)
            part.rename(out)
        return np.fromfile(out, "<f4").reshape(h, w, 4), (x0, x1, z0, z1), prints.COUNT["words"] > before


# ---- people from the library of the streets (people/make.py), in the poses of web/src/world/people_moves.js ----
_PEOPLE = {}


def _library():
    if not _PEOPLE:
        meta, a = container.read(common.DATA / "people" / "people.bin")
        moves = (HERE.parents[1] / "web" / "src" / "world" / "people_moves.js").as_uri()
        with tempfile.TemporaryDirectory() as d:
            Path(f"{d}/meta.json").write_text(json.dumps({"bones": meta["bones"], "figures": meta["figures"]}))
            js = f"import {{ readFileSync, writeFileSync }} from 'fs'; import {{ bake, CENTRE }} from '{moves}'; const t = bake(JSON.parse(readFileSync('{d}/meta.json'))); writeFileSync('{d}/t.f32', Buffer.from(t.data.buffer)); writeFileSync('{d}/t.json', JSON.stringify({{ width: t.width, clips: t.clips, centre: CENTRE }}));"
            subprocess.run(["node", "--input-type=module", "-e", js], check=True)
            t = json.loads(Path(f"{d}/t.json").read_text())
            _PEOPLE.update(meta=meta, v=a["v"], i=a["i"], clips=t["clips"], centre=t["centre"], table=np.fromfile(f"{d}/t.f32", "<f4").reshape(-1, t["width"], 4))
    return _PEOPLE


def _turn(q, v):
    t = np.cross(q[:, :3], v)
    return v + 2 * np.cross(q[:, :3], t + v * q[:, 3:4])


def person(k, who, parts, inks, clip="stand", moment=0.0, x=0, y=0, z=0, yaw=0, pose_of=None, scale=1.0):
    """A person who looks to -y.  parts: names without the figure; inks: {slot: colour} for skin hair top bottom shoes extra inner sole metal; pose_of: the figure whose joints the part has, if another."""
    L = _library()
    meta, c = L["meta"], L["clips"][who][clip]
    row = L["table"][c["row"] + int(round(moment * c["frames"])) % (c["frames"] + 1)]
    for p in parts:
        first, n = meta["parts"][f"{who}/{p}"][0]
        tri = L["i"][first:first + n].reshape(-1, 3)
        use, tri = np.unique(tri, return_inverse=True)
        a, tri = L["v"][use], tri.reshape(-1, 3)
        two = a[:, 3:].astype(np.uint16)
        low, high = two & 255, two >> 8
        slot, bones, share = low[:, 0], np.column_stack([low[:, 3], high[:, 3], low[:, 4], high[:, 4]]), np.column_stack([low[:, 5], high[:, 5], low[:, 6], high[:, 6]]) / 255.0
        signed = lambda b: b.astype(np.uint8).view(np.int8) / 127.0
        pos, nor = a[:, :3] * meta["unit"], np.column_stack([signed(low[:, 1]), signed(high[:, 1]), signed(low[:, 2])])
        P, N = np.zeros_like(pos), np.zeros_like(pos)
        for b in range(4):
            q, at = row[bones[:, b] * 2], row[bones[:, b] * 2 + 1, :3]
            P += share[:, b:b + 1] * (_turn(q, pos - [0, L["centre"], 0]) + at)
            N += share[:, b:b + 1] * _turn(q, nor)
        P[:, 1] += L["centre"]
        P, N = np.column_stack([P[:, 0], P[:, 2], P[:, 1]]), np.column_stack([N[:, 0], N[:, 2], N[:, 1]])           # their frame: y up, -z ahead
        for s in np.unique(slot):
            f = tri[(slot[tri] == s).all(1)]
            if not len(f):
                continue
            with k.at(x, y, z, yaw=yaw, scale=scale), k.ink(inks.get(meta["slots"][s], "#777777"), rough=0.75):
                k.mesh(P, f[:, ::-1], n=N)
