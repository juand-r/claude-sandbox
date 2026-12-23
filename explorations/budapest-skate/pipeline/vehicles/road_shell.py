"""The skin of a bus as a flat drawing that is bent round the body.

A bus is a box with round corners whose windows, doors, lamps and grilles all lie flush in its skin. So the skin is drawn flat, like a sheet of paper: `s` runs round the body in
metres, `z` upwards. s = 0 is the middle of the front, s grows round the driver's side (x > 0) to the middle of the back; negative s is the door side (x < 0, on the right of the vehicle).
What is painted later covers what is there already, so nothing overlaps and nothing flickers. `Shell.build` cuts the drawing where the skin bends and lifts it into space.

    sh = Shell(width, length, profile=[(z, half width), ...], front=[(z, setback), ...], rear=[(z, setback), ...])
    sh.paint("blue", sh.all())
    sh.paint("glass", sh.side(1, 2.0, 3.4, 1.0, 2.4))        # driver's side, y from 2.0 to 3.4, z from 1.0 to 2.4
    sh.build(k)
"""
import math

import mapbox_earcut
import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

FALL = 0.55                                                        # metres behind the front over which its slope runs out, at least; 2.2 times the slope, or the skin would fold


def parts(g):
    return [p for p in shapely.get_parts(g) if p.geom_type == "Polygon" and p.area > 1e-6]


def sym(half):
    """Polygon that is the same left and right of s = 0, from the points of its right half, from the lowest to the highest."""
    return Polygon([*half, *[(-x, z) for x, z in half[::-1] if x > 1e-6]]).buffer(0)


def both(poly):
    return unary_union([poly, affinity.scale(poly, -1, 1, origin=(0, 0))])


def disc(s, z, r, n=10, flat=1.0):
    return Polygon([(s + r * flat * math.cos(a), z + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)])


class Shell:
    def __init__(self, width, length, profile, front, rear, z0=0.3, eave=2.78, top=3.0, inset=0.28, rf=0.28, rr=0.18, bulge=0.1, rbulge=0.03, detail=0, rf_deep=None, edges=None):
        self.W, self.L, self.z0, self.eave, self.top, self.inset, self.detail = width, length, z0, eave, top, inset, detail
        self.profile, self.front, self.rear, self.rf, self.rr = profile, front, rear, rf, rr
        deep = rf_deep or rf                                        # how far the corner reaches back
        half = width / 2
        n = 24
        x = np.linspace(0, half - rf, n)
        a = np.linspace(0, math.pi / 2, n)[1:]
        nose = np.column_stack([x, bulge * (x / (half - rf)) ** 2]) if rf < half else np.zeros((0, 2))
        slope = 2 * bulge / (half - rf)                             # the corner goes on in the direction of the front
        turn = math.atan(slope)
        b = turn + (math.pi / 2 - turn) * a / (math.pi / 2)
        cx = np.sin(b) - math.sin(turn)
        cy = math.cos(turn) - np.cos(b)
        corner = np.column_stack([half - rf + rf * cx / cx[-1], bulge + (deep - 0.0) * cy / cy[-1]])
        self.y_front = bulge + deep
        a2 = np.linspace(0, math.pi / 2, n)
        back = np.column_stack([half - rr + rr * np.cos(a2), length - rbulge - rr + rr * np.sin(a2)])
        tail_x = np.linspace(half - rr, 0, 8)[1:]
        tail = np.column_stack([tail_x, length - rbulge * (tail_x / (half - rr)) ** 2])
        c = np.concatenate([nose, corner, back, tail])
        self.outline = c
        self.t = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))])
        self.T = float(self.t[-1])
        i0, i1 = len(nose) - 1, len(nose) + len(corner) - 1
        self.s_corner, self.s_side = float(self.t[i0]), float(self.t[i1])            # the front corner lies between these
        self.y_back = length - rbulge - rr
        self.s_back, self.s_tail = float(self.t[i1 + 1]), float(self.t[i1 + n])
        self.layers, self.edges = [], edges
        self.fall = [max(FALL, 2.2 * (max(v for _, v in q) + inset)) for q in (front, rear)]

    # ---- places in the drawing ----
    def S(self, y):
        """s of a point of the side at y."""
        return np.interp(y, [self.y_front, self.y_back], [self.s_side, self.s_back]) + min(0.0, y - self.y_front) + max(0.0, y - self.y_back)

    def side(self, which, y0, y1, z0, z1):
        a, b = self.S(y0), self.S(y1)
        return box(a, z0, b, z1) if which > 0 else box(-b, z0, -a, z1)

    def side_poly(self, which, points):
        """points: (y, z)"""
        return Polygon([(which * self.S(y), z) for y, z in points]).buffer(0)

    def back(self, poly):
        """A polygon in (x, z) of the back; x > 0 is the driver's side."""
        a, b = box(0, -9, 9, 9), box(-9, -9, 0, 9)
        r = [affinity.affine_transform(poly.intersection(a), [-1, 0, 0, 1, self.T, 0]), affinity.affine_transform(poly.intersection(b), [-1, 0, 0, 1, -self.T, 0])]
        return unary_union(r)

    def all(self, z0=None, z1=None):
        return box(-self.T, self.z0 if z0 is None else z0, self.T, self.top if z1 is None else z1)

    def band(self, z0, z1):
        return self.all(z0, z1)

    def paint(self, mat, poly):
        if not poly.is_empty:
            self.layers.append((mat, poly))

    def hole(self, poly):
        self.layers.append((None, poly))

    # ---- lifting into space ----
    def point(self, s, z):
        s, z = np.asarray(s, float), np.asarray(z, float)
        t = np.abs(s)
        x, y = np.interp(t, self.t, self.outline[:, 0]), np.interp(t, self.t, self.outline[:, 1])
        beyond = np.maximum(t - self.T, 0)                          # only for derivatives at the seam in the middle of the back
        x = x - beyond
        pz, pw = np.array(self.profile).T
        w = np.interp(z, pz, pw) / (self.W / 2)
        fz, fv = np.array(self.front).T
        rz, rv = np.array(self.rear).T
        f, r = np.interp(z, fz, fv), np.interp(z, rz, rv)
        u = np.clip((z - self.eave) / (self.top - self.eave), 0, 1)
        d = self.inset * (1 - np.sqrt(1 - u * u))
        g = (1 - np.clip(y / self.fall[0], 0, 1)) ** 2 if self.fall[0] > FALL else 1 - np.clip(y / FALL, 0, 1) ** 2
        h = (1 - np.clip((self.L - y) / self.fall[1], 0, 1)) ** 2 if self.fall[1] > FALL else 1 - np.clip((self.L - y) / FALL, 0, 1) ** 2
        return np.column_stack([np.where(s < 0, -1.0, 1.0) * x * (w - d / (self.W / 2)), y + (f + d) * g - (r + d) * h, z])

    def normal(self, s, z, e=0.004):
        ds = self.point(s + e, z) - self.point(s - e, z)
        z1, z0 = np.minimum(z + e, self.top - 1e-4), np.maximum(z - e, self.z0)
        dz = self.point(s, z1) - self.point(s, np.minimum(z0, z1 - e))
        n = np.cross(ds, dz)
        return n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]

    def cuts(self):
        """Lines at which the drawing is cut because the skin bends there."""
        n_corner, n_front, n_edge = [(5, 2, 4), (2, 1, 1), (2, 1, 1)][self.detail]
        n_edge = self.edges or n_edge
        s = list(np.linspace(0, self.s_corner, n_front + 1)) + list(np.linspace(self.s_corner, self.s_side, n_corner + 1)) + [self.S(v) for v in (self.fall[0] / 3, self.fall[0]) if v > self.y_front]
        s += list(np.linspace(self.s_back, self.s_tail, [3, 2, 1][self.detail] + 1)) + [self.S(self.L - v) for v in (self.fall[1] / 3, self.fall[1]) if self.L - v < self.y_back] + [self.T]
        s = np.unique(np.round(s, 6))
        z = [self.z0, self.eave, *[p[0] for q in (self.profile, self.front, self.rear) for p in q]]
        z += [self.eave + (self.top - self.eave) * math.sin(a) for a in np.linspace(0, math.pi / 2, n_edge + 1)]
        z = [v for v in np.unique(np.round(z, 6)) if self.z0 <= v <= self.top]
        return np.unique(np.concatenate([-s, s])), np.array(z)

    def regions(self):
        """The drawing without overlaps: [(material, area), ...] in the order of painting."""
        covered, out = None, []
        sheet = self.all()
        for mat, poly in self.layers[::-1]:
            free = poly.intersection(sheet)
            if covered is not None:
                free = free.difference(covered)
                covered = shapely.set_precision(covered.union(poly), 1e-5)
            else:
                covered = poly
            if mat is not None and not free.is_empty:
                out.append((mat, free))
        return out[::-1]

    def lift(self, k, area, inside=0.0, cuts=None):
        """An area of the drawing as triangles. inside > 0: the lining, that many metres within the skin, seen from inside."""
        S, Z = cuts or self.cuts()
        V, F, count = [], [], 0
        for s0, s1 in zip(S[:-1], S[1:]):
            strip = shapely.clip_by_rect(area, s0, self.z0 - 1, s1, self.top + 1)
            if strip.is_empty:
                continue
            for z0, z1 in zip(Z[:-1], Z[1:]):
                for p in parts(shapely.clip_by_rect(strip, s0, z0, s1, z1)):
                    p = orient(p)
                    rings = [np.asarray(r.coords)[:-1] for r in (p.exterior, *p.interiors)]
                    v = np.concatenate(rings)
                    f = mapbox_earcut.triangulate_float64(v, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3).astype(int)
                    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
                    area2 = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
                    f[area2 < 0] = f[area2 < 0][:, ::-1]
                    f = f[np.abs(area2) > 1e-9]
                    V.append(v), F.append(f + count)
                    count += len(v)
        if not V:
            return
        v, f = np.concatenate(V), np.concatenate(F)
        p, n = self.point(v[:, 0], v[:, 1]), self.normal(v[:, 0], v[:, 1])
        if inside:
            p, n, f = p - n * inside, -n, f[:, ::-1]
        k.mesh(p, f, v, n)

    def build(self, k):
        for mat, area in self.regions():
            with k.use(mat):
                self.lift(k, area)

    def ring(self, z, inside=0.0):
        """Outline of the body at height z, counter-clockwise."""
        S, _ = self.cuts()
        S = S[:-1]
        p = self.point(S, np.full(len(S), z))
        if inside:
            p = p - self.normal(S, np.full(len(S), z)) * inside
        return p[:, :2]
