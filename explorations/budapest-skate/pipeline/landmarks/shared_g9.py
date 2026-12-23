"""Shared parts of group 9 (Heroes' Square and the west side of City Park).

Figures.  `Fig` collects soft bodies (round cones, ellipsoids, boxes, cloth) in groups.  Inside a group the bodies melt into each other, between groups there stays a
crease, as in a cast bronze.  The surface is found by marching cubes, thinned to a number of triangles and kept in BUILD/kit_cache like the blobs of the kit.
Sizes are those of a living person of 1.8 m or a horse of 1.6 m at the withers; the caller scales.  Everything looks towards -y.

Collision.  The skin of a figure is not solid (tens of thousands of triangles); `Fig.draw` puts a few plain boxes inside it that are.

Architecture.  `corinthian` is the column of Schickedanz's three buildings with leaves and volutes, `entablature` a run of architrave, frieze and cornice with dentils.
"""
import contextlib
import hashlib
import json
import math
import os
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common  # noqa: E402

VERSION = 5                                                        # raise it when the mesher changes: old surfaces in the cache are then not used


def _rot(yaw=0, pitch=0, roll=0):
    a, b, c = np.radians([yaw, pitch, roll])
    Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    Ry = np.array([[math.cos(c), 0, -math.sin(c)], [0, 1, 0], [math.sin(c), 0, math.cos(c)]])
    return Rz @ Rx @ Ry


class Fig:
    """Soft bodies in groups: f = Fig(); f.cap(a, b, r0, r1); f.ell(c, r); f.group(0.02); ...; f.draw(k, tris=3000)."""

    def __init__(self, k=0.05):
        self.parts, self.k, self.g, self.M, self.solids, self.gk = [], k, 0, np.eye(4), [], {0: 0.008}

    # ---- frame ----
    @contextlib.contextmanager
    def at(self, x=0, y=0, z=0, yaw=0, pitch=0, roll=0, s=1.0):
        old = self.M
        T = np.eye(4); T[:3, :3] = _rot(yaw, pitch, roll) * s; T[:3, 3] = (x, y, z)
        self.M = old @ T
        yield self
        self.M = old

    def _p(self, p):
        return (self.M @ np.array([*p, 1.0]))[:3]

    def _s(self):
        return float(np.linalg.norm(self.M[:3, 0]))

    def group(self, k=None, crease=0.008):
        """What follows is a new body, joined to the ones before with a crease; k: how softly its own parts melt."""
        self.g += 1
        self.gk[self.g] = crease
        if k is not None:
            self.k = k

    # ---- bodies ----
    def _add(self, kind, lo, hi, **a):
        self.parts.append(dict(kind=kind, g=self.g, k=a.pop("k", None) or self.k * self._s(), lo=np.asarray(lo, float).tolist(), hi=np.asarray(hi, float).tolist(), **a))

    def cap(self, a, b, r0, r1=None, k=None):
        """Round cone from a to b."""
        s = self._s(); a, b, r0, r1 = self._p(a), self._p(b), r0 * s, (r0 if r1 is None else r1) * s
        r = max(r0, r1)
        self._add("cap", np.minimum(a, b) - r, np.maximum(a, b) + r, a=a.tolist(), b=b.tolist(), r0=r0, r1=r1, k=k)

    def chain(self, pts, k=None):
        """Round cones through points (x, y, z, r)."""
        for p, q in zip(pts[:-1], pts[1:]):
            self.cap(p[:3], q[:3], p[3], q[3], k)

    def ell(self, c, r, yaw=0, pitch=0, roll=0, k=None):
        R = self.M[:3, :3] / self._s() @ _rot(yaw, pitch, roll); r = np.asarray(r, float) * self._s(); c = self._p(c)
        m = float(r.max())
        self._add("ell", c - m, c + m, c=c.tolist(), r=r.tolist(), R=R.tolist(), k=k)

    def box(self, c, h, yaw=0, pitch=0, roll=0, round_=0.02, k=None):
        """Box with half sizes h and rounded edges."""
        R = self.M[:3, :3] / self._s() @ _rot(yaw, pitch, roll); h = np.asarray(h, float) * self._s(); c = self._p(c); m = float(np.linalg.norm(h))
        self._add("box", c - m, c + m, c=c.tolist(), h=h.tolist(), R=R.tolist(), round=round_ * self._s(), k=k)

    def cloth(self, a, b, r0, r1, n=11, amp=0.12, thick=0.03, side=0, span=360, flat=1.0, phase=0.0, bulge=0.0, k=None, sharp=1.0):
        """Hanging cloth: a cone from a (radius r0) to b (radius r1) with n folds that get deeper downwards; amp: depth of the folds as a share of the radius.
        side, span: the part of the circle that is covered (degrees around the axis a-b; 0 is -y, 90 is +x), 360 for a closed skirt, which is then solid inside.
        flat: width in x against depth in y.  bulge: the middle blows out by this share."""
        a, b = self._p(a), self._p(b); s = self._s(); r0, r1 = r0 * s, r1 * s; m = max(r0, r1) * (1 + amp + abs(bulge)) * max(1, flat) + thick * s
        R = (self.M[:3, :3] / s)
        self._add("cloth", np.minimum(a, b) - m, np.maximum(a, b) + m, a=a.tolist(), b=b.tolist(), r0=r0, r1=r1, n=n, amp=amp, thick=thick * s, side=side, span=span, flat=flat, phase=phase, bulge=bulge,
                  sharp=sharp, R=R.tolist(), k=k)

    def sheet(self, p, thick=0.03, wave=0.0, n=3, k=None):
        """Thin quadrilateral p[0..3] (corners in order), bent in waves across the way from p0-p1 to p3-p2."""
        P = np.array([self._p(q) for q in p]); s = self._s(); m = thick * s + abs(wave) * s
        self._add("sheet", P.min(0) - m, P.max(0) + m, p=P.tolist(), thick=thick * s, wave=wave * s, n=n, k=k)

    def solid(self, w, d, h, x=0, y=0, z=0, yaw=0):
        """Box inside the figure that stops the skater."""
        q, c = self._p((x, y, z)), self._s()
        self.solids.append((w * c, d * c, h * c, *q, yaw + math.degrees(math.atan2(self.M[1, 0], self.M[0, 0]))))

    # ---- surface ----
    def mesh(self, res, tris):
        spec = json.dumps([VERSION, self.parts, self.gk, res, tris], sort_keys=True, default=float)
        f = common.BUILD / "kit_cache" / f"g9_{hashlib.sha1(spec.encode()).hexdigest()}.npz"
        if f.exists():
            with np.load(f) as d:
                return d["v"], d["f"], d["n"]
        v, t, n = _surface(self.parts, self.gk, res, tris)
        f.parent.mkdir(exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=f.parent, suffix=".npz", delete=False) as q:
            np.savez(q, v=v, f=t, n=n)
        os.replace(q.name, f)
        return v, t, n

    def draw(self, k, tris=3000, res=0.02, lod=(1, 0.13, 0.05), least=60, far=False):
        """Draws the figure in the current frame of the kit k. res: cell size in the figure's own metres. far: also a real figure at the coarsest level."""
        size = np.max([p["hi"] for p in self.parts], 0) - np.min([p["lo"] for p in self.parts], 0)
        if k.small(*size):
            return
        if k.lod == 2 and not far:                                 # from 900 m the boxes inside the figure do
            for w, d, h, x, y, z, yaw in self.solids:
                with k.at(x, y, z, yaw=yaw):
                    k.box(w, d, h, bottom=True)
            return
        want = max(least, int(tris * lod[k.lod])); v, f, n = self.mesh(res * (1, 1.6, 4.0)[k.lod], want)
        for agg in (6, 7, 8, 9, 10):                               # the first, careful pass stops early when only few triangles are wanted
            if len(f) > 1.15 * want:
                v, f, n = _fewer(v, f, want, agg)
        with k.nocollide():
            k.mesh(v, f, n=n)
        if k.lod == 1:                                             # the collision mesh is made from level 1
            for w, d, h, x, y, z, yaw in self.solids:
                with k.at(x, y, z, yaw=yaw):
                    k.box(w, d, h, bottom=True)


def _distance(p, s):
    kind = s["kind"]
    if kind == "cap":
        a, b = np.array(s["a"], np.float32), np.array(s["b"], np.float32); ab = b - a
        t = np.clip(((p - a) @ ab) / max(float(ab @ ab), 1e-9), 0, 1)
        return np.linalg.norm(p - a - t[..., None] * ab, axis=-1) - (s["r0"] + (s["r1"] - s["r0"]) * t)
    if kind == "ell":
        r = np.array(s["r"], np.float32); q = (p - np.array(s["c"], np.float32)) @ np.array(s["R"], np.float32)
        a = np.linalg.norm(q / r, axis=-1); b = np.linalg.norm(q / (r * r), axis=-1)
        return a * (a - 1) / np.maximum(b, 1e-6)
    if kind == "box":
        q = np.abs((p - np.array(s["c"], np.float32)) @ np.array(s["R"], np.float32)) - (np.array(s["h"], np.float32) - s["round"])
        return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - s["round"]
    if kind == "sheet":
        P = np.array(s["p"], np.float32); u, w = P[1] - P[0], P[3] - P[0]; n = np.cross(u, w); n /= np.linalg.norm(n)
        # bilinear place in the sheet, by a few steps of Newton on the plane coordinates
        d = p - P[0]; uu, ww, uw = u @ u, w @ w, u @ w; det = uu * ww - uw * uw
        a = ((d @ u) * ww - (d @ w) * uw) / det; b = ((d @ w) * uu - (d @ u) * uw) / det
        e = P[0] - P[1] + P[2] - P[3]
        for _ in range(3):
            q = P[0] + a[..., None] * u + b[..., None] * w + (a * b)[..., None] * e; rr = p - q; du, dw = u + b[..., None] * e, w + a[..., None] * e
            guu, gww, guw = (du * du).sum(-1), (dw * dw).sum(-1), (du * dw).sum(-1); g = np.maximum(guu * gww - guw * guw, 1e-9); ru, rw = (rr * du).sum(-1), (rr * dw).sum(-1)
            a = np.clip(a + (ru * gww - rw * guw) / g, -0.2, 1.2); b = np.clip(b + (rw * guu - ru * guw) / g, -0.2, 1.2)
        a, b = np.clip(a, 0, 1), np.clip(b, 0, 1)
        q = P[0] + a[..., None] * u + b[..., None] * w + (a * b)[..., None] * e + (s["wave"] * np.sin(a * s["n"] * 2 * math.pi) * (0.35 + 0.65 * b))[..., None] * n
        return (np.linalg.norm(p - q, axis=-1) - s["thick"] / 2) * 0.8
    if kind == "cloth":
        a, b, R = np.array(s["a"], np.float32), np.array(s["b"], np.float32), np.array(s["R"], np.float32); ab = b - a; L = float(np.linalg.norm(ab)); ax = ab / L
        ex = R[:, 0] - ax * (R[:, 0] @ ax); ex /= np.linalg.norm(ex); ey = np.cross(ax, ex)
        if ey @ R[:, 1] < 0:
            ey = -ey
        d = p - a; h = d @ ax; t = np.clip(h / L, 0, 1); x, y = (d @ ex) / s["flat"], d @ ey; rho, phi = np.hypot(x, y), np.arctan2(x, -y)
        rad = (s["r0"] + (s["r1"] - s["r0"]) * t) * (1 + s["bulge"] * 4 * t * (1 - t))
        w = np.cos(s["n"] * phi + s["phase"] + 2.1 * np.sin(phi * 2 + s["phase"]) + 0.9 * t); w = np.sign(w) * np.abs(w) ** s["sharp"]
        r = rad * (1 + s["amp"] * w * (0.25 + 0.75 * t)); dr = (rho - r) * 0.72
        if s["span"] < 360:
            c = math.radians(s["side"]); off = np.abs((phi - c + math.pi) % (2 * math.pi) - math.pi); over = (off - math.radians(s["span"] / 2)) * np.maximum(rho, 1e-3)
            dr = np.maximum(np.abs(dr) - s["thick"] / 2, over)
        cap = np.maximum(-h, h - L)
        return np.where((dr > 0) & (cap > 0), np.hypot(dr, cap), np.maximum(dr, cap))
    raise ValueError(kind)


def _fewer(v, f, tris, agg):
    """Surface with about `tris` triangles, and its normals."""
    import fast_simplification
    v, f = fast_simplification.simplify(np.asarray(v, np.float32), np.asarray(f, np.int32), target_count=int(tris), agg=agg)
    v, f = np.asarray(v, float), np.asarray(f); p = v[f]; fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); n = np.zeros_like(v)
    for i in range(3):
        np.add.at(n, f[:, i], fn)
    l = np.linalg.norm(n, axis=1); lost = l < 1e-12; n[lost], l[lost] = (0, 0, 1), 1.0                   # corners of collapsed triangles
    return v, f, n / l[:, None]


def _surface(parts, gk, res, tris):
    from skimage import measure
    lo, hi = np.min([p["lo"] for p in parts], 0) - 3 * res, np.max([p["hi"] for p in parts], 0) + 3 * res
    dims = np.ceil((hi - lo) / res).astype(int) + 1
    if np.prod(dims) > 4e7:
        raise ValueError(f"figure: grid of {dims} cells is too fine, raise res")
    axes = [lo[i] + res * np.arange(dims[i]) for i in range(3)]
    total = np.full(dims, 1e3, np.float32)

    def box(p, m):
        i0 = np.clip(np.floor((np.array(p["lo"]) - m - lo) / res).astype(int), 0, dims - 1); i1 = np.clip(np.ceil((np.array(p["hi"]) + m - lo) / res).astype(int) + 1, 1, dims)
        return tuple(slice(a, b) for a, b in zip(i0, i1))

    def join(d, sl, q, k):
        a = d[sl]; e = np.clip(0.5 + 0.5 * (a - q) / k, 0, 1); d[sl] = np.where(a > 900, q, a * (1 - e) + q * e - k * e * (1 - e))

    for g in sorted({p["g"] for p in parts}):
        own = [p for p in parts if p["g"] == g]
        d = np.full(dims, 1e3, np.float32)
        for p in own:
            m = 2 * p["k"] + 3 * res; sl = box(p, m)
            q = np.stack(np.meshgrid(*[axes[i][sl[i]] for i in range(3)], indexing="ij"), -1).astype(np.float32)
            join(d, sl, _distance(q, p).astype(np.float32), p["k"])
        e = np.clip(0.5 + 0.5 * (total - d) / max(gk[g], 1e-4), 0, 1); total = np.where(d > 900, total, np.where(total > 900, d, total * (1 - e) + d * e - gk[g] * e * (1 - e)))
    v, f, _, _ = measure.marching_cubes(np.minimum(total, 1.0), 0.0, spacing=(res,) * 3)
    v = v + lo
    p = v[f]
    if (np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]) * p.mean(1)).sum() < 0:       # signed volume: the outside is where the normals look
        f = f[:, ::-1]
    return _fewer(v, f, tris if tris and len(f) > tris else len(f), 4)


def export(name, build, refine=(2.5, 16.0, 0.18, 3), **options):
    """export of the kit with a coarser splitting of faces for the baked light.  With the kit's own values (1.0, 9.0, 0.09, 5) the Museum of Ethnography grew from 9 000 to 37 000 triangles
    and Heroes' Square by a third.  refine: shortest edge that is split, longest that may stay, tolerance of the light, rounds; None: nothing is split."""
    import kit.kit as module
    module.REFINE = [refine, refine and (6.0, 40.0, 0.20, 2), None]
    return module.export(name, build, **options)


# ---- horse ---------------------------------------------------------------------------------------------------------------------------------

def horse(f, pose="stand", head=0.0, turn=0.0, bridle=True, antlers=False, mane=True, cloth=False):
    """Heavy horse, 1.6 m at the withers, looking towards -y, hooves on z = 0.
    pose: stand, walk (left fore foot lifted), step (right fore foot lifted), pull (both draught horses of the chariots), rear (War's horses, fore legs in the air).
    head: how far the head is bent down (0 proud, 1 bent to the chest); turn: head to the side in degrees."""
    tilt = {"rear": 24.0}.get(pose, 0.0)
    f.group(0.075)
    with f.at(0, 0.72, 1.12, pitch=-tilt), f.at(0, -0.72, -1.12):          # a rearing horse turns about its haunches
        # trunk
        f.ell((0, 0.10, 1.13), (0.295, 0.66, 0.325)); f.ell((0, -0.46, 1.17), (0.275, 0.34, 0.36)); f.ell((0, 0.70, 1.24), (0.285, 0.38, 0.32)); f.ell((0, 0.28, 1.03), (0.29, 0.42, 0.29))
        for s in (-1, 1):
            f.ell((s * 0.165, -0.42, 1.13), (0.135, 0.22, 0.33), pitch=-14); f.ell((s * 0.165, 0.74, 1.12), (0.155, 0.29, 0.33), pitch=10); f.ell((s * 0.10, -0.68, 1.12), (0.12, 0.13, 0.17))
        f.cap((0, -0.38, 1.50), (0, 0.55, 1.50), 0.09, 0.10)                 # withers and back
        # neck and head
        hy, hz = -1.12 - 0.02 * head, 2.10 - 0.20 * head
        f.chain([(0, -0.46, 1.36, 0.25), (0, -0.76, 1.68, 0.19), (0, -0.98 + 0.02 * head, 1.98 - 0.12 * head, 0.145)])
        f.chain([(0, -0.40, 1.52, 0.13), (0, -0.66, 1.84, 0.115), (0, hy + 0.17, hz + 0.02, 0.09)])
        with f.at(0, hy, hz, yaw=turn, pitch=50 + 24 * head), f.at(0, 0, 0):
            f.group(0.045, crease=0.03)
            f.ell((0, -0.10, -0.01), (0.098, 0.20, 0.135)); f.ell((0, -0.06, -0.09), (0.078, 0.15, 0.115)); f.chain([(0, -0.12, 0.02, 0.092), (0, -0.40, 0.00, 0.068), (0, -0.55, -0.02, 0.066)])
            f.ell((0, -0.57, -0.045), (0.062, 0.07, 0.066)); f.cap((0, -0.20, -0.08), (0, -0.50, -0.075), 0.055, 0.038)
            for s in (-1, 1):
                f.ell((s * 0.082, -0.15, 0.035), (0.028, 0.04, 0.03)); f.ell((s * 0.045, -0.60, -0.02), (0.022, 0.028, 0.03))
                f.chain([(s * 0.055, 0.06, 0.09, 0.036), (s * 0.068, 0.075, 0.17, 0.032), (s * 0.07, 0.06, 0.25, 0.010)], k=0.02)
            if bridle:
                f.group(0.01, crease=0.004)
                for s in (-1, 1):
                    f.chain([(s * 0.085, 0.04, 0.06, 0.012), (s * 0.108, -0.16, -0.03, 0.012), (s * 0.074, -0.44, -0.04, 0.012)])
                f.chain([(-0.09, -0.24, -0.05, 0.012), (0, -0.25, 0.09, 0.012), (0.09, -0.24, -0.05, 0.012)]); f.chain([(-0.08, -0.40, -0.03, 0.012), (0, -0.41, 0.075, 0.012), (0.08, -0.40, -0.03, 0.012)])
            if antlers:                                                      # the chamfron with stag's antlers of Huba's horse
                f.group(0.02, crease=0.01)
                for s in (-1, 1):
                    f.chain([(s * 0.05, -0.04, 0.10, 0.028), (s * 0.22, -0.06, 0.22, 0.024), (s * 0.36, -0.02, 0.42, 0.020), (s * 0.34, 0.04, 0.60, 0.010)])
                    for a, b in (((0.22, -0.06, 0.22), (0.26, -0.20, 0.34)), ((0.33, -0.03, 0.34), (0.46, -0.10, 0.46)), ((0.36, -0.02, 0.42), (0.48, 0.05, 0.60))):
                        f.cap((s * a[0], a[1], a[2]), (s * b[0], b[1], b[2]), 0.02, 0.008)
        if mane:
            f.group(0.03, crease=0.015)
            top = [(-0.36, 1.62), (-0.52, 1.80), (-0.68, 1.95), (-0.84, 2.07), (hy + 0.20, hz + 0.10), (hy + 0.06, hz + 0.13)]
            for i, (y, z) in enumerate(top):
                for s, w in ((1, 1.0), (-1, 0.55)):
                    f.chain([(0, y, z, 0.05), (s * 0.13, y - 0.02, z - 0.10 * w, 0.045), (s * (0.19 - 0.012 * i), y + 0.01, z - 0.26 * w, 0.04), (s * (0.20 - 0.012 * i), y - 0.05, z - 0.44 * w, 0.014)])
            f.chain([(0, hy + 0.02, hz + 0.12, 0.05), (0.02, hy - 0.12, hz + 0.06, 0.04), (0.03, hy - 0.20, hz - 0.10, 0.015)])
        # tail
        f.group(0.04, crease=0.03)
        lift = 0.18 if pose in ("rear", "pull") else 0.0
        for dx, r in ((0, 1), (0.06, 0.8), (-0.06, 0.8)):
            f.chain([(0, 1.03, 1.42, 0.06), (dx, 1.20 + lift, 1.30, 0.075 * r), (dx * 1.4, 1.30 + lift, 0.95, 0.085 * r), (dx * 1.7, 1.27 + lift, 0.55, 0.07 * r), (dx * 2, 1.33 + lift, 0.28, 0.02)])
        if pose == "rear":
            f.group(0.05, crease=0.05)
            for s, (kx, ky, kz), (fx, fy, fz) in ((-1, (0.18, -0.98, 1.10), (0.17, -0.98, 0.72)), (1, (0.17, -1.02, 0.86), (0.18, -0.86, 0.52))):
                f.chain([(s * 0.17, -0.50, 1.02, 0.135), (s * kx, ky, kz, 0.072), (s * fx, fy, fz, 0.046)]); f.chain([(s * fx, fy, fz, 0.05), (s * fx, fy + 0.02, fz - 0.10, 0.062), (s * fx, fy + 0.05, fz - 0.15, 0.066)])
    # legs
    f.group(0.05, crease=0.05)
    hoof = lambda x, y, z=0.0, up=0.0: (f.cap((x, y, z + 0.13), (x, y - 0.045, z + 0.035), 0.052, 0.078, k=0.02), f.box((x, y - 0.05, z + 0.025), (0.068, 0.082, 0.025), round_=0.015, k=0.02))

    def fore(s, y=0.0, lifted=False):
        x = s * 0.17
        if lifted:
            f.chain([(x, -0.46, 1.02, 0.135), (x, -0.78, 0.80, 0.075), (x, -0.80, 0.72, 0.066), (x, -0.62, 0.44, 0.046), (x, -0.60, 0.38, 0.056)]); f.chain([(x, -0.60, 0.38, 0.05), (x, -0.50, 0.28, 0.07)], k=0.02)
        else:
            f.chain([(x, -0.44, 1.02, 0.14), (x, -0.50 + y * 0.5, 0.60, 0.072), (x, -0.50 + y * 0.55, 0.50, 0.064), (x, -0.50 + y, 0.18, 0.046), (x, -0.51 + y, 0.13, 0.056)]); hoof(x, -0.53 + y)

    def hind(s, y=0.0):
        x = s * 0.165
        f.chain([(x, 0.76, 1.02, 0.18), (x * 1.08, 0.66 + 0.4 * y, 0.78, 0.125), (x, 0.92 + 0.8 * y, 0.52, 0.066), (x, 0.90 + 0.9 * y, 0.44, 0.058), (x, 0.84 + y, 0.17, 0.047), (x, 0.82 + y, 0.13, 0.057)]); hoof(x, 0.80 + y)

    if pose == "stand":
        fore(-1, -0.03); fore(1, 0.05); hind(-1, 0.10); hind(1, -0.08)
    elif pose in ("walk", "step", "pull"):
        a = -1 if pose == "walk" else 1
        fore(a, lifted=True); fore(-a, 0.02); hind(a, 0.16); hind(-a, -0.26)
    elif pose == "rear":
        hind(-1, -0.10); hind(1, 0.06)
    f.solid(0.5, 1.7, 0.7, 0, 0.1, 0.8); f.solid(0.4, 0.3, 0.8, 0, -0.5, 0.0); f.solid(0.4, 0.3, 0.8, 0, 0.8, 0.0)


# ---- people --------------------------------------------------------------------------------------------------------------------------------

def head(f, x=0, y=0, z=1.66, yaw=0, nod=0, hat=None, beard=0.0, hair=0.0, k=0.025):
    """Head whose middle is at (x, y, z). hat: helmet, plume, crown, cap, hat, fur, hood, laurel, horns, crow, wings, None."""
    with f.at(x, y, z, yaw=yaw, pitch=nod):
        f.group(k, crease=0.012)
        f.ell((0, 0.012, 0.02), (0.078, 0.100, 0.105)); f.ell((0, -0.035, -0.055), (0.056, 0.062, 0.062)); f.ell((0, -0.094, -0.012), (0.017, 0.020, 0.030), k=0.012); f.ell((0, -0.082, 0.030), (0.050, 0.018, 0.012), k=0.012)
        if beard:
            f.chain([(0, -0.060, -0.075, 0.056), (0, -0.075, -0.12 - 0.06 * beard, 0.060), (0, -0.065, -0.15 - 0.16 * beard, 0.036)]); f.cap((-0.045, -0.088, -0.045), (0.045, -0.088, -0.045), 0.020)
        if hair:
            for s in (-1, 1):
                f.chain([(s * 0.065, 0.02, 0.03, 0.040), (s * 0.085, 0.035, -0.08, 0.045), (s * 0.095, 0.05, -0.10 - 0.12 * hair, 0.028)])
            f.chain([(0, 0.09, 0.02, 0.05), (0, 0.105, -0.12 - 0.10 * hair, 0.055)])
        f.group(0.02, crease=0.006)
        if hat in ("helmet", "plume", "horns", "crow", "wings"):
            f.chain([(0, 0.012, 0.045, 0.100), (0, 0.012, 0.10, 0.082), (0, 0.012, 0.17, 0.040), (0, 0.012, 0.25, 0.012)]); f.cloth((0, 0.012, 0.075), (0, 0.012, 0.045), 0.106, 0.118, n=0, amp=0, flat=0.86)
            for s in (-1, 1):
                f.ell((s * 0.082, -0.005, -0.03), (0.018, 0.040, 0.055))
            f.ell((0, 0.095, -0.04), (0.07, 0.025, 0.07))
        if hat == "plume":
            f.chain([(0, 0.012, 0.24, 0.012), (0, 0.02, 0.34, 0.026), (0, 0.03, 0.44, 0.022), (0, 0.05, 0.53, 0.006)])
        if hat == "horns":
            for s in (-1, 1):
                f.chain([(s * 0.08, 0.0, 0.09, 0.030), (s * 0.17, 0.0, 0.14, 0.026), (s * 0.22, -0.02, 0.25, 0.010)])
            f.chain([(0, 0.01, 0.2, 0.012), (0, 0.0, 0.33, 0.016), (0, -0.03, 0.42, 0.005)])
        if hat == "crow":                                                    # bird with raised wings on the helmet
            f.ell((0, 0.01, 0.25), (0.035, 0.07, 0.05)); f.cap((0, -0.04, 0.27), (0, -0.09, 0.33), 0.028, 0.02)
            for s in (-1, 1):
                f.chain([(s * 0.03, 0.02, 0.27, 0.022), (s * 0.10, 0.05, 0.36, 0.024), (s * 0.13, 0.07, 0.45, 0.008)])
        if hat == "wings":
            for s in (-1, 1):
                f.chain([(s * 0.09, 0.02, 0.05, 0.022), (s * 0.14, 0.10, 0.15, 0.028), (s * 0.15, 0.20, 0.22, 0.008)])
        if hat == "crown":
            f.cloth((0, 0.012, 0.13), (0, 0.012, 0.06), 0.098, 0.090, n=0, amp=0, flat=0.86)
            for i in range(8):
                t = math.radians(45 * i); f.cap((0.080 * math.sin(t), 0.012 - 0.096 * math.cos(t), 0.12), (0.092 * math.sin(t), 0.012 - 0.108 * math.cos(t), 0.175), 0.014, 0.012, k=0.006)
        if hat == "cap":                                                     # soft cap with a feather
            f.ell((0, 0.02, 0.095), (0.100, 0.118, 0.055)); f.cloth((0, 0.012, 0.085), (0, 0.012, 0.045), 0.100, 0.100, n=0, amp=0, flat=0.86); f.chain([(0.06, -0.05, 0.10, 0.012), (0.08, 0.0, 0.22, 0.022), (0.09, 0.06, 0.32, 0.006)])
        if hat == "fur":
            f.ell((0, 0.012, 0.10), (0.108, 0.125, 0.070)); f.ell((0, 0.012, 0.165), (0.06, 0.07, 0.04))
        if hat == "tall":
            f.chain([(0, 0.012, 0.07, 0.100), (0, 0.012, 0.23, 0.085)]); f.cloth((0, 0.012, 0.09), (0, 0.012, 0.03), 0.108, 0.108, n=0, amp=0, flat=0.9)
        if hat == "hood":
            f.ell((0, 0.035, 0.03), (0.105, 0.12, 0.125)); f.chain([(0, 0.08, -0.03, 0.09), (0, 0.09, -0.16, 0.11)])
        if hat == "laurel":
            for i in range(9):
                t = math.radians(40 * i); f.ell((0.082 * math.sin(t), 0.012 - 0.103 * math.cos(t), 0.075 + 0.012 * (i % 2)), (0.022, 0.022, 0.016), k=0.006)


def torso(f, z=0.95, lean=0, twist=0, wide=1.0, muscles=False, group=True):
    """From the hips (z) to the shoulders (z + 0.47)."""
    if group:
        f.group(0.05, crease=0.012)
    with f.at(0, 0, z, pitch=lean, yaw=twist):
        f.ell((0, 0.0, 0.0), (0.165 * wide, 0.118, 0.12)); f.ell((0, 0.0, 0.14), (0.145 * wide, 0.102, 0.13)); f.ell((0, 0.0, 0.33), (0.182 * wide, 0.122, 0.18)); f.cap((-0.165 * wide, 0.01, 0.455), (0.165 * wide, 0.01, 0.455), 0.070)
        f.cap((0, 0.01, 0.46), (0, 0.0, 0.62), 0.062, 0.052)
        if muscles:
            for s in (-1, 1):
                f.ell((s * 0.078, -0.085, 0.36), (0.082, 0.045, 0.062)); f.ell((s * 0.05, -0.085, 0.15), (0.040, 0.030, 0.10))


def arm(f, shoulder, elbow, hand, r=0.052, sleeve=0.0):
    f.chain([(*shoulder, r * 1.18 + sleeve), (*elbow, r * 0.90 + sleeve), (*hand, r * 0.62)]); f.ell(hand, (r * 0.95, r * 1.05, r * 0.95))


def leg(f, hip, knee, foot, r=0.088, boot=True):
    """foot: the ankle; the toes look towards -y."""
    f.chain([(*hip, r), (*knee, r * 0.72), (foot[0], foot[1] + 0.015, foot[2] + (knee[2] - foot[2]) * 0.55, r * 0.70), (*foot, r * 0.52)])
    f.cap(foot, (foot[0], foot[1] - 0.15, foot[2] - 0.045), r * 0.52, r * 0.40)


def rod(f, a, b, r=0.014, crease=0.004):
    f.group(0.006, crease=crease); f.cap(a, b, r, r)


def rider(f, hat="plume", beard=0.6, hair=0.6, cloak=1.0, right=None, left=None, prop="", shield=False, look=0, coat=True, quiver=False):
    """Horseman on the saddle of `horse`: hips at z = 1.66. right, left: (elbow, hand) of the arms; the rider's right is at -x (he looks towards -y).
    prop: mace, spear, flag, sword, bow."""
    right = right or ((-0.34, -0.02, 1.86), (-0.20, -0.30, 1.84)); left = left or ((0.33, -0.02, 1.86), (0.14, -0.32, 1.80))
    # saddle, blanket, reins
    f.group(0.04, crease=0.01)
    f.ell((0, 0.08, 1.22), (0.325, 0.36, 0.34)); f.cap((-0.12, -0.20, 1.55), (0.12, -0.20, 1.55), 0.05); f.cap((-0.13, 0.32, 1.56), (0.13, 0.32, 1.56), 0.055)
    f.group(0.01, crease=0.004)
    for s in (-1, 1):
        f.chain([(s * 0.05, -0.32, 1.80, 0.012), (s * 0.19, -0.75, 1.72, 0.012), (s * 0.12, -1.28, 1.72, 0.012)])
    f.chain([(-0.27, -0.42, 1.30, 0.022), (-0.16, -0.76, 1.16, 0.024), (0, -0.84, 1.12, 0.026), (0.16, -0.76, 1.16, 0.024), (0.27, -0.42, 1.30, 0.022)])          # breast strap
    # legs
    f.group(0.05, crease=0.012)
    for s in (-1, 1):
        leg(f, (s * 0.13, 0.04, 1.66), (s * 0.355, -0.27, 1.34), (s * 0.375, -0.10, 0.93), 0.098); f.chain([(s * 0.385, -0.16, 0.85, 0.014), (s * 0.36, -0.06, 1.20, 0.010)], k=0.01)
    torso(f, 1.66, lean=-2)
    arm(f, (-0.20, 0.01, 2.10), *right, sleeve=0.012); arm(f, (0.20, 0.01, 2.10), *left, sleeve=0.012)
    f.group(0.02, crease=0.008); f.cloth((0, 0.0, 1.76), (0, 0.0, 1.70), 0.155, 0.158, n=0, amp=0, flat=1.3)            # belt
    if coat:                                                                 # skirts of the coat over the thighs
        f.group(0.03, crease=0.012)
        for s in (-1, 1):
            f.sheet([(s * 0.08, -0.18, 1.74), (s * 0.16, 0.20, 1.72), (s * 0.43, 0.24, 1.18), (s * 0.44, -0.30, 1.22)], 0.05, wave=0.022, n=2)
    head(f, 0, -0.02, 2.36, yaw=look, hat=hat, beard=beard, hair=hair)
    if cloak:
        f.group(0.03, crease=0.012)
        f.cloth((0, 0.02, 2.20), (0, 0.06, 1.96), 0.10, 0.30, n=7, amp=0.10, thick=0.05, side=180, span=300, flat=1.05)                       # collar
        f.cloth((0, 0.05, 2.10), (0, 0.48, 1.12 - 0.12 * cloak), 0.23, 0.50, n=9, amp=0.17, thick=0.05, side=180, span=212, flat=1.0)
    if shield:
        f.group(0.02, crease=0.01)
        f.ell((0.46, -0.02, 1.62), (0.045, 0.27, 0.40), pitch=6); f.ell((0.50, -0.02, 1.62), (0.035, 0.07, 0.07))
    if quiver:
        f.group(0.02, crease=0.01); f.cap((0.30, 0.34, 1.62), (0.40, 0.10, 1.22), 0.075, 0.055)
    hand = right[1]
    if "mace" in prop:
        rod(f, (hand[0] + 0.03, hand[1] + 0.12, hand[2] - 0.20), (hand[0] - 0.05, hand[1] - 0.18, hand[2] + 0.38), 0.018); f.group(0.01); f.ell((hand[0] - 0.055, hand[1] - 0.19, hand[2] + 0.42), (0.062, 0.062, 0.08))
        for i in range(6):
            t = math.radians(60 * i); f.ell((hand[0] - 0.055 + 0.055 * math.cos(t), hand[1] - 0.19 + 0.055 * math.sin(t), hand[2] + 0.42), (0.022, 0.022, 0.06), k=0.004)
    if "spear" in prop:
        a, b = np.array((hand[0] + 0.16, hand[1] + 0.42, hand[2] - 1.10)), np.array((hand[0] - 0.12, hand[1] - 0.32, hand[2] + 0.85)); rod(f, a, b, 0.027)
        f.group(0.01); f.chain([(*b, 0.02), (*(b + (b - a) * 0.05), 0.045), (*(b + (b - a) * 0.13), 0.006)])
    if "flag" in prop:
        a, b = np.array((hand[0], hand[1] + 0.10, hand[2] - 0.85)), np.array((hand[0] - 0.02, hand[1] - 0.05, hand[2] + 1.05)); rod(f, a, b, 0.027)
        f.group(0.01); f.chain([(*b, 0.03), (b[0], b[1], b[2] + 0.10, 0.045), (b[0], b[1], b[2] + 0.22, 0.006)])
        f.group(0.02, crease=0.006); f.sheet([(b[0], b[1], b[2] - 0.02), (b[0], b[1] + 0.02, b[2] - 0.78), (b[0] + 0.30, b[1] + 1.05, b[2] - 0.95), (b[0] + 0.26, b[1] + 0.86, b[2] - 0.38)], 0.04, wave=0.06, n=1.5)
    if "sword" in prop:
        rod(f, (hand[0] - 0.02, hand[1] - 0.06, hand[2] + 0.02), (hand[0] + 0.24, hand[1] + 0.55, hand[2] - 0.75), 0.018)
    # sabre at the side
    f.group(0.01, crease=0.006); f.chain([(0.30, -0.10, 1.66, 0.022), (0.43, 0.10, 1.36, 0.022), (0.46, 0.38, 1.02, 0.020), (0.44, 0.56, 0.84, 0.014)])
    f.solid(0.4, 0.3, 0.8, 0, 0.05, 1.6)


def king(f, hat="crown", beard=0.6, hair=0.6, dress="robe", cloak=1.0, right=None, left=None, prop="", halo=False, look=0, weight=1):
    """Standing ruler, 1.8 m to the top of the head, looking towards -y. dress: robe (to the feet), coat (to the knees, boots), armour. weight: side of the free leg.
    right (-x) and left arm: (elbow, hand). prop: cross, sword, mace, shield, book, stick."""
    right = right or ((-0.31, 0.0, 1.14), (-0.17, -0.22, 1.12)); left = left or ((0.32, 0.02, 1.15), (0.30, -0.14, 0.94))
    f.group(0.045, crease=0.012)
    s = weight
    leg(f, (-0.09 * s, 0, 0.93), (-0.10 * s, -0.02, 0.50), (-0.11 * s, 0.03, 0.085), 0.092); leg(f, (0.09 * s, 0, 0.93), (0.14 * s, -0.10, 0.51), (0.18 * s, -0.10, 0.085), 0.092)
    torso(f, 0.96, wide=1.05)
    arm(f, (-0.205, 0.01, 1.41), *right, sleeve=0.014); arm(f, (0.205, 0.01, 1.41), *left, sleeve=0.014)
    f.group(0.03, crease=0.012)
    if dress == "robe":
        f.cloth((0, 0.0, 1.10), (0, 0.01, 0.04), 0.150, 0.250, n=11, amp=0.13, flat=1.18)
    elif dress == "coat":
        f.cloth((0, 0.0, 1.10), (0, 0.0, 0.50), 0.150, 0.235, n=9, amp=0.10, flat=1.16)
        f.chain([(0, -0.125, 1.40, 0.018), (0, -0.155, 1.10, 0.018), (0, -0.215, 0.54, 0.018)])
        for i in range(5):
            f.cap((-0.07, -0.128 - 0.004 * i, 1.38 - 0.06 * i), (0.07, -0.128 - 0.004 * i, 1.38 - 0.06 * i), 0.012, k=0.01)
    else:
        f.cloth((0, 0.0, 1.04), (0, 0.0, 0.70), 0.155, 0.215, n=10, amp=0.07, flat=1.15); f.ell((0, -0.03, 1.27), (0.185, 0.125, 0.19))
        for t in (-1, 1):
            f.ell((t * 0.215, 0.01, 1.43), (0.080, 0.080, 0.060)); f.ell((0.14 * t if t == s else 0.10 * t, -0.13 if t == s else -0.06, 0.52), (0.05, 0.04, 0.06))
    f.group(0.02, crease=0.008); f.cloth((0, 0.0, 1.075), (0, 0.0, 1.02), 0.150, 0.155, n=0, amp=0, flat=1.3)
    head(f, 0, -0.01, 1.69, yaw=look, hat=hat, beard=beard, hair=hair)
    if cloak:
        f.group(0.03, crease=0.012)
        f.cloth((0, 0.03, 1.55), (0, 0.04, 1.36), 0.09, 0.255, n=7, amp=0.09, thick=0.045, side=180, span=290, flat=1.05)
        f.cloth((0, 0.05, 1.44), (0, 0.13, 0.03), 0.21, 0.33 * cloak + 0.03, n=10, amp=0.17, thick=0.05, side=180, span=205, flat=1.12)
    h, g = np.array(right[1]), np.array(left[1])
    if "cross" in prop:                                                      # the double cross of Saint Stephen in his left hand
        rod(f, (g[0] + 0.02, g[1] - 0.02, g[2] - 0.16), (g[0] + 0.05, g[1] - 0.06, g[2] + 0.60), 0.016)
        for z, w in ((0.30, 0.13), (0.43, 0.085)):
            f.cap((g[0] + 0.05 - w, g[1] - 0.05, g[2] + z), (g[0] + 0.05 + w, g[1] - 0.05, g[2] + z), 0.014)
    if "sword" in prop:
        rod(f, (h[0], h[1] - 0.02, h[2] + 0.10), (h[0] + 0.02, h[1] - 0.10, 0.04), 0.018); f.cap((h[0] - 0.09, h[1] - 0.03, h[2] - 0.02), (h[0] + 0.09, h[1] - 0.03, h[2] - 0.02), 0.014)
    if "sabre" in prop:
        f.group(0.01, crease=0.006); f.chain([(0.20, -0.10, 0.98, 0.022), (0.30, 0.02, 0.72, 0.022), (0.34, 0.16, 0.44, 0.018), (0.33, 0.24, 0.28, 0.010)])
    if "mace" in prop:
        rod(f, (h[0], h[1], h[2] - 0.10), (h[0] - 0.05, h[1] - 0.08, h[2] + 0.42), 0.017); f.group(0.01); f.ell((h[0] - 0.055, h[1] - 0.09, h[2] + 0.46), (0.055, 0.055, 0.07))
    if "banner" in prop:
        rod(f, (h[0] - 0.03, h[1] - 0.02, 0.03), (h[0] - 0.05, h[1] + 0.02, 1.98), 0.020); f.group(0.02, crease=0.006); f.cloth((h[0] - 0.05, h[1] + 0.05, 1.85), (h[0] - 0.06, h[1] + 0.10, 0.75), 0.03, 0.085, n=5, amp=0.25)
    if "shield" in prop:
        f.group(0.015, crease=0.008); f.box((g[0] - 0.02, g[1] - 0.10, 0.62), (0.155, 0.028, 0.24), round_=0.026); f.chain([(g[0] - 0.02, g[1] - 0.10, 0.44, 0.10), (g[0] - 0.02, g[1] - 0.10, 0.28, 0.02)], k=0.03)
    if "book" in prop:                                                       # lectern with books beside the learned King Coloman
        f.group(0.015, crease=0.008); f.box((-0.33, -0.02, 0.44), (0.12, 0.14, 0.44), round_=0.015); f.box((-0.33, -0.05, 0.92), (0.15, 0.17, 0.05), round_=0.012); f.box((-0.32, -0.06, 1.01), (0.12, 0.13, 0.04), yaw=12, round_=0.01)
    if halo:
        f.group(0.004, crease=0.003)
        pts = [(0.165 * math.cos(t), 0.10, 1.76 + 0.165 * math.sin(t), 0.011) for t in np.linspace(0, 2 * math.pi, 17)]
        f.chain(pts)
    f.solid(0.4, 0.3, 1.7, 0, 0, 0.0)


# ---- architecture --------------------------------------------------------------------------------------------------------------------------

def arc(cx, cy, r, a0, a1, n):
    """Points on a circle; angles in degrees, counter-clockwise from +x."""
    return [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in np.radians(np.linspace(a0, a1, n + 1))]


def disc(k, c, axis, r, w, n=12):
    """Short cylinder with its axis in any direction (volutes, medallions, hubs)."""
    if k.small(2 * r, 2 * r, w):
        return
    n = k.seg(n, 5); c, a = np.asarray(c, float), np.asarray(axis, float); a = a / np.linalg.norm(a)
    u = np.cross(a, (0, 0, 1.0)); u = u / np.linalg.norm(u) if np.linalg.norm(u) > 1e-6 else np.array([1.0, 0, 0]); v = np.cross(a, u)
    t = np.linspace(0, 2 * math.pi, n, endpoint=False); q = (np.outer(np.cos(t), u) + np.outer(np.sin(t), v)) * r; j = np.arange(n); m = (j + 1) % n
    f = [np.column_stack([j, m, m + n]), np.column_stack([j, m + n, j + n]), np.column_stack([np.full(n - 2, n), j[1:-1] + n, j[2:] + n]), np.column_stack([np.zeros(n - 2, int), j[2:], j[1:-1]])]
    k.mesh(np.concatenate([c - a * w / 2 + q, c + a * w / 2 + q]), np.concatenate(f))


LEAF = ((0.00, 0.00, 0.60), (0.03, 0.40, 0.66), (0.10, 0.74, 0.60), (0.30, 0.96, 0.46), (0.62, 1.00, 0.30), (0.86, 0.84, 0.10))      # acanthus leaf from the side: outwards, upwards, half width


def leaf(k, a, r, z, h, out, w, fine=True):
    """One leaf of a capital at the angle a (radians) on a bell of radius r: rises h, bends outwards by `out`, w wide."""
    side = LEAF if fine == 1 else (LEAF[0], LEAF[2], LEAF[4], LEAF[5]) if fine else (LEAF[0], LEAF[3], LEAF[5])
    e, t = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0]); v = []
    for o, u, b in side:
        m = e * (r + out * o) + [0, 0, z + h * u]
        v += [m - t * w * b, m + e * 0.16 * w, m + t * w * b]
    f = []
    for i in range(len(side) - 1):
        for j in (0, 1):
            q = (3 * i + j, 3 * i + j + 1, 3 * i + j + 4, 3 * i + j + 3); f += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
            if fine == 1 and i > 0:                                # seen from both sides where it stands off the bell
                f += [(q[2], q[1], q[0]), (q[3], q[2], q[0])]
    k.mesh(np.array(v), f)


def hollow_square(a, hollow, cut, n=5):
    """Abacus of a Corinthian capital: square of half width a with sides bent inwards and corners cut off."""
    side = [(t * (a - cut), -a + hollow * (1 - t * t)) for t in np.linspace(-1, 1, n + 1)]; out = []
    for q in range(4):
        c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[q]
        out += [(x * c - y * s, x * s + y * c) for x, y in side]
    return out


def capital(k, r, h, z=0, leaves=8, square=False, fine=False):
    """Corinthian capital on a shaft of radius r (or a pillar of half width r): bell, two rings of leaves, volutes at the corners, hollowed abacus.
    fine: 1 about 1400 triangles, for a capital that is seen by itself; 0.5 about 600 for a portico; 0 about 270;
    None about 150 for rows that are seen from the street only."""
    if k.small(2 * r, 2 * r, h) or k.lod == 2:
        return
    with k.at(0, 0, z):
        if k.lod == 1:
            k.lathe([(r, 0), (r * 1.15, h * 0.45), (r * 1.55, h * 0.88)], 8); k.box(3.1 * r, 3.1 * r, h * 0.12, z=h * 0.88, bottom=True)
            return
        k.lathe([(r * 0.95, 0), (r * 1.10, h * 0.03), (r * 1.10, h * 0.07), (r * 0.98, h * 0.09), (r * 1.03, h * 0.5), (r * 1.30, h * 0.87)] if fine else [(r * 0.95, 0), (r * 1.07, h * 0.04), (r * 1.0, h * 0.09), (r * 1.30, h * 0.87)], (16 if fine == 1 else 12) if fine else 10, crease=40)
        for top, out, off in ((0.46, 0.50, 0.0), (0.74, 0.56, 0.5)) if fine is not None else ((0.60, 0.54, 0.0),):
            for i in range(leaves):
                leaf(k, 2 * math.pi * (i + off) / leaves, r * 1.03, h * 0.07, h * (top - 0.07), r * out, 2 * math.pi * r / leaves * 0.92, fine)
        for i in range(4):
            a = math.radians(45 + 90 * i); e, t = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
            leaf(k, a, r * 1.04, h * 0.45, h * 0.42, r * 0.62, r * 0.34, fine)
            c = e * r * 1.58 + [0, 0, h * 0.755]
            if fine is not None:
                disc(k, c, t, h * 0.125, r * 0.40, 10 if fine else 5)
            if fine == 1:
                disc(k, c, t, h * 0.055, r * 0.50, 8)
        for i in range(4 if fine == 1 else 0):                                         # flower in the middle of each side
            a = math.radians(90 * i); disc(k, (math.cos(a) * r * 1.42, math.sin(a) * r * 1.42, h * 0.93), (math.cos(a), math.sin(a), 0), h * 0.075, r * 0.22, 7)
        for a, b, w in ((0.87, 0.925, 1.62), (0.925, 1.0, 1.72)) if fine == 1 else ((0.88, 1.0, 1.70),):
            k.prism(hollow_square(r * w, r * 0.34, r * 0.16, 5 if fine == 1 else 2), h * a, h * b, bottom=True)


FLUTE = ((0.0, 0.0), (0.12, 0.0), (0.24, 0.75), (0.5, 1.0), (0.76, 0.75), (0.88, 0.0))                 # place in the pitch, depth


ZIGZAG = ((0.0, 0.0), (0.5, 0.85))
FLAT = ((0.0, 0.0), (0.16, 0.0), (0.5, 1.0), (0.84, 0.0))


def shaft(k, h, r0, r1, flutes=24, rings=2, swell=0.02, form=FLUTE):
    """Fluted shaft; the flutes end below and above in a round. form: ZIGZAG for small columns."""
    if k.lod:
        return k.lathe([(r0, 0), (r1, h)] if h < 15 else [(r0, 0), ((r0 + r1) / 2 + swell * r0, h / 2), (r1, h)], 10 if h < 15 else 16, crease=60)
    end = 1.2 * r0 / h * 0.25                                      # rings = 0: flutes from end to end, for small columns
    t = np.concatenate([[0, end], np.linspace(end, 1 - end, rings + 1)[1:-1], [1 - end, 1]]) if rings else np.array([0.0, 1.0]); u = np.array([(i + p) * 2 * math.pi / flutes for i in range(flutes) for p, _ in form]); d = np.tile([q for _, q in form], flutes); m = len(u); v = []
    for j, s in enumerate(t):
        R = r0 + (r1 - r0) * s + swell * r0 * math.sin(math.pi * s); q = R - d * (0 if rings and j in (0, len(t) - 1) else 0.30 * 2 * math.pi * R / flutes); v.append(np.column_stack([q * np.cos(u), q * np.sin(u), np.full(m, h * s)]))
    i = np.arange(m); n = (i + 1) % m; f = []
    for j in range(len(t) - 1):
        f += [np.column_stack([i, n, n + m]) + j * m, np.column_stack([i, n + m, i + m]) + j * m]
    k.mesh(np.concatenate(v), np.concatenate(f))


def column(k, h, r, x=0, y=0, z=0, cap=None, flutes=0, leaves=8, taper=0.86, cap_mat=None, square=False, fine=False, form=FLUTE):
    """Corinthian column (or square pillar) with an Attic base; h is the whole height."""
    if k.small(2 * r, 2 * r, h):
        return
    cap = cap or 2.2 * r; r1 = r * (1 if square else taper); b = 0.95 * r
    with k.at(x, y, z):
        if k.lod == 2:
            return k.box(2 * r, 2 * r, h, top=False) if square else k.lathe([(r, 0), (r1, h)], 5)
        k.box(2.8 * r, 2.8 * r, 0.26 * r)
        if square:
            k.box(2.45 * r, 2.45 * r, 0.40 * r, z=0.26 * r); k.box(2 * r, 2 * r, h - cap - 0.6 * r, z=0.6 * r, top=False)
        else:
            k.lathe([(1.36 * r, 0.26 * r), (r, b)] if k.lod else [(1.38 * r, 0.26 * r), (1.42 * r, 0.38 * r), (1.36 * r, 0.52 * r), (1.16 * r, 0.56 * r), (1.14 * r, 0.66 * r), (1.24 * r, 0.72 * r), (1.25 * r, 0.80 * r), (1.08 * r, 0.88 * r), (r, b)] if fine
                    else [(1.39 * r, 0.26 * r), (1.38 * r, 0.52 * r), (1.12 * r, 0.60 * r), (1.24 * r, 0.80 * r), (r, b)] if fine is not None else [(1.40 * r, 0.26 * r), (1.10 * r, 0.62 * r), (r, b)], (14 if fine else 10) if k.lod == 0 else 8, crease=50)
            with k.at(0, 0, b):
                if flutes:
                    shaft(k, h - cap - b, r, r1, flutes, 1 if fine == 1 else 0, form=form)
                else:
                    k.lathe([(r, 0), (r * 0.985, (h - cap - b) * 0.45), (r1, h - cap - b)] if k.lod == 0 else [(r, 0), (r1, h - cap - b)], 14 if k.lod == 0 else 10, crease=60)
        with k.use(cap_mat) if cap_mat else contextlib.nullcontext():
            capital(k, r1, cap, h - cap, leaves, square, fine)


def dentils(k, path, z, out=0.0, w=0.19, d=0.16, h=0.17, step=0.36, closed=False):
    """Row of small blocks under a cornice. They stand out by d from a face that lies `out` to the right of the path."""
    if k.lod:
        return
    P = [np.asarray(p, float) for p in path] + ([np.asarray(path[0], float)] if closed else []); V, F = [], []
    for a, b in zip(P[:-1], P[1:]):
        L = np.linalg.norm(b - a); e = (b - a) / L; o = np.array([e[1], -e[0]]); n = max(1, round(L / step))
        for i in range(n):
            c = a + e * L * (i + 0.5) / n + o * out; l, r = c - e * w / 2, c + e * w / 2; m = len(V)
            V += [[*l, z], [*(l + o * d), z], [*(r + o * d), z], [*r, z], [*l, z + h], [*(l + o * d), z + h], [*(r + o * d), z + h], [*r, z + h]]
            for q in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 2, 1, 0)):
                F += [(m + q[0], m + q[1], m + q[2]), (m + q[0], m + q[2], m + q[3])]
    with k.nocollide():
        k.mesh(np.array(V), F)


def paved(k, height, outline, parts, base, far, cell=12.0, skirt=0.7, up=True):
    """Patterned floor that follows the terrain. height(x, y): surface; parts: [(material, geometry), ...], later ones lie over earlier ones; base: material of the rest;
    far: material of the whole at the coarsest level.  All edges are shared by both neighbours, so nothing gapes.  A skirt closes the edge of the city's ground (0: none).  up=False: a ceiling, seen from below."""
    from shapely import ops
    from kit.kit import _earcut
    import shapely
    if k.lod == 2:
        parts, base, cell = [], far, 45.0
    x0, y0, x1, y1 = outline.bounds
    lines = [outline.boundary] + [g.intersection(outline).boundary for _, g in parts]
    lines += [shapely.LineString([(x, y0 - 1), (x, y1 + 1)]).intersection(outline) for x in np.arange(math.ceil(x0 / cell) * cell, x1, cell)] + [shapely.LineString([(x0 - 1, y), (x1 + 1, y)]).intersection(outline) for y in np.arange(math.ceil(y0 / cell) * cell, y1, cell)]
    faces = list(ops.polygonize(shapely.unary_union(shapely.set_precision(shapely.GeometryCollection([shapely.line_merge(shapely.unary_union(g)) for g in lines if not g.is_empty]), 0.01), grid_size=0.01)))
    c = np.array([q.representative_point().coords[0] for q in faces]); inside = shapely.contains_xy(outline.buffer(0.02), c[:, 0], c[:, 1]); own = np.zeros(len(faces), int)
    for j, (_, g) in enumerate(parts):
        shapely.prepare(g); own[shapely.contains_xy(g, c[:, 0], c[:, 1])] = j + 1
    names = [base] + [m for m, _ in parts]; edges = {}
    for j, name in enumerate(names):
        V, F, m = [], [], 0
        for q in (faces[i] for i in np.flatnonzero(inside & (own == j))):
            v, f = _earcut(q)
            if len(f):
                V.append(v); F.append(f + m); m += len(v)
            r = np.round(np.asarray(shapely.geometry.polygon.orient(q).exterior.coords) * 100).astype(int)
            for a, b in zip(map(tuple, r[:-1]), map(tuple, r[1:])):
                edges[(a, b)] = 1
        if V:
            v = np.concatenate(V)
            with k.use(name):
                k.mesh(np.column_stack([v, height(v[:, 0], v[:, 1])]), np.concatenate(F)[:, :: 1 if up else -1])
    if not skirt:
        return
    rim = np.array([(a, b) for a, b in edges if (b, a) not in edges], float) / 100
    with k.use(base):
        za, zb = height(rim[:, 0, 0], rim[:, 0, 1]), height(rim[:, 1, 0], rim[:, 1, 1]); n = len(rim); i = np.arange(n)
        v = np.concatenate([np.column_stack([rim[:, 0], za - skirt]), np.column_stack([rim[:, 1], zb - skirt]), np.column_stack([rim[:, 1], zb]), np.column_stack([rim[:, 0], za])])
        k.mesh(v, np.concatenate([np.column_stack([i, i + n, i + 2 * n]), np.column_stack([i, i + 2 * n, i + 3 * n])]))


# ---- temple fronts and lettering -----------------------------------------------------------------------------------------------------------

GLYPHS = {
    "A": (0.70, [[(0, 0), (.35, 1), (.70, 0)], [(.13, .35), (.57, .35)]]), "C": (0.65, [[(.65, .85), (.45, 1), (.20, .95), (0, .65), (0, .35), (.20, .05), (.45, 0), (.65, .15)]]),
    "E": (0.55, [[(.55, 0), (0, 0), (0, 1), (.55, 1)], [(0, .52), (.45, .52)]]), "I": (0.02, [[(0, 0), (0, 1)]]), "K": (0.62, [[(0, 0), (0, 1)], [(.60, 1), (0, .42)], [(.20, .58), (.62, 0)]]),
    "M": (0.84, [[(0, 0), (.08, 1), (.42, .20), (.76, 1), (.84, 0)]]), "N": (0.62, [[(0, 0), (0, 1), (.62, 0), (.62, 1)]]),
    "O": (0.70, [[(.35, 1), (.10, .87), (0, .5), (.10, .13), (.35, 0), (.60, .13), (.70, .5), (.60, .87), (.35, 1)]]), "P": (0.58, [[(0, 0), (0, 1), (.40, 1), (.58, .85), (.58, .65), (.40, .5), (0, .5)]]),
    "R": (0.62, [[(0, 0), (0, 1), (.40, 1), (.58, .85), (.58, .65), (.40, .5), (0, .5)], [(.30, .5), (.62, 0)]]), "S": (0.55, [[(.55, .85), (.35, 1), (.10, .93), (.04, .72), (.30, .52), (.55, .30), (.50, .07), (.25, 0), (0, .14)]]),
    "D": (0.64, [[(0, 0), (0, 1), (.36, 1), (.64, .72), (.64, .28), (.36, 0), (0, 0)]]), "G": (0.68, [[(.65, .85), (.45, 1), (.20, .95), (0, .65), (0, .35), (.20, .05), (.45, 0), (.66, .12), (.66, .45), (.42, .45)]]),
    "X": (0.62, [[(0, 0), (.62, 1)], [(0, 1), (.62, 0)]]), "Y": (0.64, [[(0, 1), (.32, .48), (.64, 1)], [(.32, .48), (.32, 0)]]),
    "T": (0.66, [[(0, 1), (.66, 1)], [(.33, 1), (.33, 0)]]), "U": (0.64, [[(0, 1), (0, .30), (.12, .05), (.32, 0), (.52, .05), (.64, .30), (.64, 1)]]), "V": (0.68, [[(0, 1), (.34, 0), (.68, 1)]]),
    "Z": (0.62, [[(.02, 1), (.60, 1), (0, 0), (.62, 0)]]), " ": (0.35, []),
}
ACCENTS = {"É": ("E", [[(.22, 1.12), (.38, 1.32)]]), "Ú": ("U", [[(.26, 1.12), (.42, 1.32)]]), "Ű": ("U", [[(.16, 1.12), (.28, 1.30)], [(.38, 1.12), (.50, 1.30)]]), "Ő": ("O", [[(.20, 1.12), (.32, 1.30)], [(.42, 1.12), (.54, 1.30)]])}


def letters(k, text, h, width, x=0, z=0, w=0.13):
    """Capital letters of height h in the plane y = 0, centred on x and spread over `width`; feet at z."""
    if k.lod:
        return
    glyph = [(GLYPHS[c][0], GLYPHS[c][1]) if c in GLYPHS else (GLYPHS[ACCENTS[c][0]][0], GLYPHS[ACCENTS[c][0]][1] + ACCENTS[c][1]) for c in text]
    gap = (width - h * sum(q for q, _ in glyph)) / (len(text) - 1); u = x - width / 2; V, F = [], []
    for q, lines in glyph:
        for line in lines:
            p = np.asarray(line, float) * h + [u, z]
            for a, b in zip(p[:-1], p[1:]):
                d = (b - a) / np.linalg.norm(b - a) * w * h / 2; n = np.array([-d[1], d[0]]); m = len(V)
                V += [[c[0], 0, c[1]] for c in (a - d - n, b + d - n, b + d + n, a - d + n)]; F += [(m, m + 1, m + 2), (m, m + 2, m + 3)]
        u += q * h + gap
    with k.nocollide():
        k.mesh(np.array(V), F)


CORNICE = [(0, 0), (0, 0.12), (0.10, 0.14), (0.10, 0.30), (0.24, 0.33), (0.30, 0.40), (0.86, 0.46), (0.86, 0.70), (0.93, 0.78), (1.0, 0.95), (1.0, 1.0), (0, 1.06)]


def cornice(k, path, out, h, z, closed=False, teeth=0.0):
    """Main cornice with room for dentils: out: projection, h: height, teeth: distance of the dentils (0 for none)."""
    k.sweep([(a * out, b * h) for a, b in (CORNICE if k.lod == 0 else [(0, 0), (0.3, 0.4), (1.0, 0.55), (1.0, 1.0), (0, 1.06)])], path, closed, z)
    if teeth:
        dentils(k, path, z + 0.14 * h, 0.10 * out, teeth * 0.55, 0.14 * out, 0.17 * h, teeth, closed)


def entablature(k, path, z, h, out, closed=False, teeth=0.4, frieze=None):
    """Architrave with three bands, frieze (material `frieze`), cornice. path: line of the architrave's face; h: whole height."""
    a, b, c = 0.33 * h, 0.62 * h, 0.38 * h
    k.sweep([(0, 0), (0, a * 0.32), (0.03 * h, a * 0.34), (0.03 * h, a * 0.68), (0.06 * h, a * 0.70), (0.06 * h, a * 0.92), (0.10 * h, a * 0.94), (0.10 * h, a)] if k.lod == 0 else [(0, 0), (0.08 * h, a)], path, closed, z)
    with k.use(frieze) if frieze else contextlib.nullcontext():
        k.sweep([(0.10 * h, a), (0.03 * h, a + 0.01 * h), (0.03 * h, b)], path, closed, z)
    cornice(k, path, out, c, z + b, closed, teeth)


def gable(k, half, y, z, rise, t, out, back, roof, tympanum=None):
    """Pediment over an entablature. half: half width with the cornice; y: front edge of the cornice; z: its top; t: thickness of the sloping cornice; out: how far it stands before the tympanum;
    back: y where the roof ends, closed with a wall; roof: material."""
    import shapely
    big = shapely.Polygon([(-half, z), (half, z), (0, z + rise)]); L = math.hypot(half, rise)
    def inner(d):                                                  # triangle whose slopes lie d below the outer ones
        v = d * L / half; w = half * (1 - v / rise); return shapely.Polygon([(-w, z), (w, z), (0, z + rise - v)])
    if k.lod < 2:
        k.plate(big.difference(inner(t)), out, y); k.plate(inner(t).difference(inner(t * 1.75)), out * 0.55, y + out * 0.45)
    else:
        k.face([[-half, y, z], [half, y, z], [0, y, z + rise]])
    with k.use(tympanum) if tympanum else contextlib.nullcontext():
        k.face([[-half, y + out, z], [half, y + out, z], [0, y + out, z + rise]])
    with k.use(roof):
        e = 0.05
        for a, b in (((-half, z), (0, z + rise)), ((0, z + rise), (half, z))):                               # front edge of the sheets
            k.face([[a[0], y, a[1] - 0.02], [b[0], y, b[1] - 0.02], [b[0], y, b[1] + e], [a[0], y, a[1] + e]])
        k.face([[0, back, z + rise + e], [-half, back, z + e], [-half, y, z + e], [0, y, z + rise + e]]); k.face([[half, y, z + e], [half, back, z + e], [0, back, z + rise + e], [0, y, z + rise + e]])
        k.face([[half, y, z - 0.02], [half, back, z - 0.02], [half, back, z + e], [half, y, z + e]]); k.face([[-half, back, z - 0.02], [-half, y, z - 0.02], [-half, y, z + e], [-half, back, z + e]])          # eaves
    k.face([[half, back, z], [-half, back, z], [0, back, z + rise + e]])


def parapet(k, path, h, z, step=0.5, post=3.6, w=0.30, closed=False, bars=True):
    """Light stone railing: two rails, posts and square balusters; bars=False: a wall with posts, for railings that nobody comes near."""
    P = list(path) + ([path[0]] if closed else [])
    for a, b in zip(P[:-1], P[1:]):
        with k.along(a, b, z) as L:
            if k.lod or not bars:
                k.box(L, w * 0.6, h, L / 2)
            else:
                k.box(L, w, h * 0.18, L / 2); k.box(L, w, h * 0.16, L / 2, 0, h * 0.84, bottom=True); n = max(1, int(L / step)); t = min(0.17, step * 0.42)
                with k.nocollide():
                    for i in range(n):
                        k.box(t, t, h * 0.68, L * (i + 0.5) / n, 0, h * 0.18, top=False)
            if k.lod == 0:
                m = max(1, round(L / post))
                for i in range(m + 1):
                    k.box(w * 1.7, w * 1.15, h * 1.05, L * i / m)


def nude(f, x, z, h, lean=0.0, arms=0, sit=0.0, yaw=0.0, seed=0):
    """Plain figure of a gable group: h tall (standing), sit 0..1 kneeling to crouching."""
    q = np.random.default_rng(seed); j = lambda a: float(q.uniform(-a, a))
    with f.at(x, 0, z - sit * 0.42 * h, yaw=yaw, roll=lean, s=h / 1.8):
        f.group(0.045, crease=0.02)
        for s in (-1, 1):
            leg(f, (s * 0.09, 0, 0.93), (s * (0.14 + 0.08 * sit), -0.10 - 0.36 * sit, 0.52 + 0.30 * sit), (s * 0.15, 0.04 + 0.1 * sit, 0.09 + 0.38 * sit), 0.10)
        torso(f, 0.96, muscles=False, wide=1.05)
        a = [((0.38, -0.05, 1.18), (0.30, -0.20, 0.98)), ((0.46, -0.08, 1.48), (0.62, -0.12, 1.72)), ((0.36, -0.12, 1.56), (0.12, -0.10, 1.84)), ((0.40, -0.16, 1.30), (0.62, -0.22, 1.24))]
        for s in (-1, 1):
            e, p = a[(arms + (s > 0) * int(q.integers(0, 3))) % 4]; arm(f, (s * 0.205, 0, 1.42), (s * e[0], e[1], e[2] + j(0.05)), (s * p[0], p[1], p[2] + j(0.05)), 0.056)
        head(f, 0, -0.02, 1.69, yaw=j(50), nod=j(15), hair=0.3)
