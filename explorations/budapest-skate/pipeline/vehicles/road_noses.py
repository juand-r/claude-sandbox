"""Fronts of the buses, drawn flat on the skin (road_shell.py): s across from the middle of the front, positive on the driver's side, z up, metres."""
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Polygon, box

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vehicles import road_parts as parts  # noqa: E402
from vehicles.road_shell import both, disc, sym  # noqa: E402


def line(points, w=0.009):
    return LineString(points).buffer(w / 2, cap_style="flat", join_style="mitre")


def plate(sh, z, back=False):
    """Number plate, its foot at height z. A blue field at the left end, as one reads it; sh.number: its letters."""
    put = sh.back if back else (lambda q: q)
    side = -1 if back else 1
    sh.paint("plate", put(box(-0.26, z, 0.26, z + 0.11)))
    sh.paint("sign", put(span(side * -0.26, side * -0.222, z, z + 0.11)))
    sh.paint("rubber", put(parts.number(sh.number, side * 0.02, z + 0.017, back=back)))


def span(x0, x1, z0, z1):
    return box(min(x0, x1), z0, max(x0, x1), z1)


def words(sh, t, nose):
    """White letters under the windscreen: the name of the city, and the number of a trolleybus.  Trolleybuses have no number plates in any of the photographs."""
    if nose.city:
        sh.paint("white", parts.number("BUDAPEST", *nose.city, h=0.085, widest=0.62))
    if t.trolley:
        x, z, h = nose.fleet
        sh.paint("white", parts.number(sh.number, x, z, h=h))
    else:
        plate(sh, nose.plate)


class Nose:
    city = fleet = None                                            # (middle, foot) of the name of the city, (middle, foot, height) of the number of a trolleybus
    front = [(0.3, 0.05), (0.55, 0.0), (1.0, 0.0), (1.08, 0.015), (2.74, 0.15), (3.0, 0.2)]     # setback at heights: bumper, belly, windscreen
    corner, bulge, inset = (0.28, 0.3), 0.10, 0.28
    side, driver, dash = 0.46, 1.30, 0.72                          # y where the windows of the side begin, length of the driver's window, y of the dashboard
    sill = 0.86                                                    # lower edge of the driver's window
    mask = [(0, 1.0), (0.95, 1.03), (1.2, 1.12), (1.24, 1.25), (1.22, 2.6), (1.16, 2.86), (0, 2.90)]                       # black frame of the windscreen, right half
    pane = [(0, 1.07), (0.92, 1.10), (1.12, 1.18), (1.16, 1.3), (1.14, 2.38), (0, 2.42)]
    sign = (1.72, 2.50, 2.80)                                      # width, lower and upper edge of the display
    mirror, mirror_mat = "hang", "paint"
    plate = 0.46

    def quarter(self, sh, t, side, see, lod):
        """The first window of a side: that of the driver reaches lower."""
        if side < 0:
            return
        a, b = self.side, self.side + self.driver
        sh.paint("black", sh.side_poly(side, [(a, self.sill), (b - 0.25, self.sill), (b, t.waist + 0.02), (b, t.band), (a, t.band)]))
        sh.paint(see, sh.side_poly(side, [(a + 0.07, self.sill + 0.06), (b - 0.3, self.sill + 0.06), (b - 0.05, t.waist + 0.07), (b - 0.05, t.glass_top), (a + 0.14, t.glass_top)]))

    def draw(self, sh, t, see, lod):
        see = "glass_front" if lod == 0 else see
        sh.paint("black", sym(self.mask))
        sh.paint(see, sym(self.pane))
        self.face(sh, t, lod)
        w, z0, z1 = self.sign
        sh.paint("display", box(-w / 2, z0, w / 2, z1))
        if lod == 0:
            words(sh, t, self)
        return ("front", 0.0, (z0 + z1) / 2, w, z1 - z0)

    def lamps(self, sh, shape, discs, lod, house="lamphouse", r=0.07, amber=None):
        sh.paint(house, both(Polygon(shape)))
        if amber and lod == 0:
            sh.paint("amber", both(Polygon(amber)))
        for s, z in discs:
            sh.paint("lamp", both(disc(s, z, r, 12 if lod == 0 else 4)))

    def face(self, sh, t, lod):
        raise NotImplementedError

    def wipers(self, k, sh, feet=((-0.75, 0.05), (0.15, 0.95))):
        if k.lod:
            return
        z0 = self.pane[0][1] - 0.02
        def at(s, z, out):
            p, n = sh.point(np.array([s]), np.array([z]))[0], sh.normal(np.array([s]), np.array([z]))[0]
            return p + n * out
        with k.use("rubber"), k.nocollide():
            for a, b in feet:
                k.tube([at(a, z0, 0.03), at((a + b) / 2, z0 + 0.2, 0.045), at(b, z0 + 0.16, 0.03)], 0.012, 4)
                k.tube([at(b - 0.42, z0 + 0.10, 0.022), at(b + 0.36, z0 + 0.22, 0.022)], 0.012, 4)

    def mirrors(self, k, sh, t):
        W = sh.W / 2
        if k.lod:
            with k.use(self.mirror_mat if self.mirror == "hang" else "rubber"), k.nocollide():
                for s in (-1, 1):
                    k.box(0.2, 0.16, 0.5, s * (W + 0.1), 0.0 if self.mirror == "hang" else -0.13, 1.95 if self.mirror == "hang" else 1.86, bottom=True)
            return
        with k.nocollide():
            for s in (-1, 1):
                # the arm begins on the round corner of the skin
                x0, y0, z0 = [float(v) for v in sh.point(np.array([s * (sh.s_corner + 0.6 * (sh.s_side - sh.s_corner))]), np.array([min(2.64, t.eave - 0.04)]))[0]]
                if self.mirror == "hang":                           # housing in the colour of the body under the upper corner
                    c, d, h = (s * (W + 0.10), 0.02), (0.095, 0.08), (1.98, 2.48)
                    with k.use(self.mirror_mat):
                        parts.loft(k, [(h[0], ring(c, d, 0.75)), (h[0] + 0.08, ring(c, d, 1)), (h[1] - 0.1, ring(c, d, 1)), (h[1], ring(c, d, 0.6))])
                        k.beam((x0 - 0.03 * s, y0 + 0.03, 2.44), (c[0], c[1] + 0.02, 2.46), 0.07, 0.09)
                else:                                               # black arm that reaches forward and down
                    c, d, h = (s * (W + 0.10), -0.13), (0.115, 0.085), (1.86, 2.36)
                    with k.use("rubber"):
                        k.tube([(x0 - 0.03 * s, y0 + 0.03, z0), (s * (W + 0.02), y0 - 0.16, z0 + 0.03), (c[0], c[1], 2.52), (c[0], c[1], h[1])], 0.03, 5)
                        parts.loft(k, [(h[0], ring(c, d, 0.75)), (h[0] + 0.06, ring(c, d, 1)), (h[1] - 0.06, ring(c, d, 1)), (h[1], ring(c, d, 0.7))])

    def extras(self, k, sh, t):
        self.wipers(k, sh)
        if k.lod < 2:
            self.mirrors(k, sh, t)


def ring(c, d, q, n=2):
    return parts.rounded(c[0] - d[0] * q, c[0] + d[0] * q, c[1] - d[1] * q, c[1] + d[1] * q, 0.05 * q, n)


class Citaro(Nose):
    city = (-0.55, 0.69)
    def face(self, sh, t, lod):
        if lod == 0:
            sh.paint("seam", both(line([(0, 0.80), (0.42, 0.815), (0.98, 1.02)])))
            sh.paint("seam", sh.band(0.435, 0.444).intersection(box(-1.35, 0, 1.35, 1)))
            sh.paint("grey", disc(0, 0.885, 0.035, 8))                          # a blank cap: no badges of makers
        self.lamps(sh, [(0.80, 0.49), (1.24, 0.49), (1.38, 0.55), (1.40, 0.72), (1.28, 0.755), (1.06, 0.69)], [(1.10, 0.59)], lod, amber=[(1.31, 0.55), (1.38, 0.565), (1.39, 0.71), (1.32, 0.735)])
        if lod == 0:
            sh.paint("sign", box(-1.02, 0.34, -0.92, 0.42))


class C2(Nose):
    city = (-0.62, 0.84)
    front = [(0.3, 0.04), (0.5, 0.0), (0.95, 0.01), (1.05, 0.03), (2.74, 0.16), (3.0, 0.22)]
    corner, bulge = (0.32, 0.36), 0.11
    mask = [(0, 0.97), (0.98, 1.0), (1.20, 1.12), (1.28, 1.36), (1.26, 2.62), (1.18, 2.86), (0, 2.91)]
    pane = [(0, 1.04), (0.94, 1.07), (1.13, 1.18), (1.20, 1.4), (1.17, 2.40), (0, 2.44)]

    def face(self, sh, t, lod):
        self.lamps(sh, [(0.70, 0.60), (1.05, 0.555), (1.38, 0.66), (1.46, 0.86), (1.30, 0.85), (1.02, 0.73)], [(1.06, 0.645), (1.25, 0.72)], lod, r=0.055)
        if lod == 0:
            sh.paint("seam", both(line([(0, 0.55), (0.62, 0.56), (0.80, 0.44), (1.42, 0.44)])))
            sh.paint("rubber", both(Polygon([(0.74, 0.36), (1.22, 0.36), (1.18, 0.41), (0.80, 0.41)])))
            sh.paint("grey", disc(0, 0.76, 0.035, 8))                          # a blank cap: no badges of makers
            sh.paint("sign", both(box(0.42, 0.62, 0.51, 0.71)).intersection(box(-1, 0, 0, 1)))


class Conecto(Nose):
    city = (-0.50, 0.76)
    front = [(0.3, 0.05), (0.5, 0.0), (0.95, 0.0), (1.06, 0.03), (2.74, 0.15), (3.0, 0.2)]
    corner, bulge, mirror = (0.30, 0.34), 0.10, "arm"
    mask = [(0, 1.07), (0.72, 1.02), (1.08, 1.06), (1.22, 1.2), (1.26, 1.4), (1.25, 2.62), (1.18, 2.86), (0, 2.91)]
    pane = [(0, 1.14), (0.74, 1.10), (1.04, 1.13), (1.15, 1.24), (1.19, 1.42), (1.17, 2.40), (0, 2.44)]

    def face(self, sh, t, lod):
        self.lamps(sh, [(1.06, 0.50), (1.34, 0.53), (1.44, 0.64), (1.47, 0.98), (1.32, 1.0), (1.26, 0.76)], [(1.24, 0.60), (1.37, 0.82)], lod, r=0.055)
        if lod == 0:
            sh.paint("seam", both(line([(0, 0.93), (0.72, 0.90), (1.0, 0.74), (1.08, 0.50)])))
            sh.paint("seam", both(line([(0, 0.60), (0.80, 0.585), (1.04, 0.47)])))
            sh.paint("grey", disc(0, 0.77, 0.035, 8))                          # a blank cap: no badges of makers
            sh.paint("sign", box(-0.62, 0.36, -0.53, 0.45).union(box(-0.76, 0.36, -0.67, 0.45)))
            sh.paint("lamp", both(disc(1.12, 0.41, 0.035, 8)))


class Man(Nose):
    city = (-0.62, 0.862)
    front = [(0.3, 0.05), (0.5, 0.0), (0.92, 0.0), (1.02, 0.03), (2.74, 0.17), (3.0, 0.22)]
    corner, bulge, mirror = (0.30, 0.34), 0.10, "arm"
    mask = [(0, 0.95), (1.0, 0.98), (1.22, 1.08), (1.30, 1.3), (1.28, 2.62), (1.20, 2.86), (0, 2.91)]
    pane = [(0, 1.10), (0.98, 1.12), (1.14, 1.2), (1.21, 1.38), (1.19, 2.38), (0, 2.42)]

    def face(self, sh, t, lod):
        sh.paint("rubber", sym([(0, 0.60), (0.62, 0.60), (0.70, 0.66), (0.86, 0.85), (0, 0.80)]))
        self.lamps(sh, [(0.92, 0.66), (1.34, 0.68), (1.40, 0.84), (1.0, 0.83)], [(1.06, 0.75), (1.24, 0.76)], lod, r=0.056)
        if lod == 0:
            for z in (0.645, 0.70, 0.755):
                sh.paint("grey", sym([(0, z), (0.6 + (z - 0.6) * 0.8, z), (0.6 + (z - 0.6) * 0.8, z + 0.014), (0, z + 0.014)]))
            sh.paint("silver", both(line([(0, 0.815), (0.88, 0.865)], 0.02)))
            sh.paint("seam", both(line([(0.5, 0.43), (0.9, 0.55), (1.42, 0.56)])))
            sh.paint("amber", both(Polygon([(1.02, 0.475), (1.36, 0.49), (1.36, 0.535), (1.02, 0.525)])))
            sh.paint("lamp", both(disc(0.90, 0.46, 0.04, 8)))


class ManNew(Man):
    """The generation of 2018: edges, a slim lamp, black under the windscreen."""
    city = (-0.50, 0.67)
    front = [(0.3, 0.05), (0.5, 0.0), (0.85, 0.0), (0.95, 0.03), (2.74, 0.16), (3.0, 0.22)]
    mask = [(0, 0.83), (0.86, 0.86), (1.20, 0.99), (1.34, 1.2), (1.32, 2.62), (1.22, 2.86), (0, 2.91)]
    pane = [(0, 1.04), (0.98, 1.08), (1.18, 1.18), (1.24, 1.36), (1.22, 2.40), (0, 2.44)]

    def face(self, sh, t, lod):
        sh.paint("rubber", sym([(0, 0.52), (0.58, 0.52), (0.74, 0.64), (0, 0.62)]))
        self.lamps(sh, [(0.86, 0.64), (1.30, 0.70), (1.46, 0.86), (1.44, 0.92), (1.22, 0.84), (0.90, 0.74)], [(1.02, 0.70), (1.20, 0.755)], lod, r=0.042)
        if lod == 0:
            sh.paint("silver", both(line([(0, 0.79), (0.84, 0.815), (1.30, 0.97)], 0.016)))
            sh.paint("seam", both(line([(0.76, 0.64), (0.86, 0.46), (1.44, 0.46)])))


class Volvo(Nose):
    city = (-0.66, 0.88)
    front = [(0.3, 0.04), (0.5, 0.0), (0.98, 0.0), (1.06, 0.02), (2.44, 0.12), (3.0, 0.17)]
    corner, bulge, mirror, inset = (0.24, 0.26), 0.07, "arm", 0.24
    mask = [(0, 1.02), (1.0, 1.04), (1.12, 1.10), (1.17, 1.2), (1.18, 2.36), (1.12, 2.42), (0, 2.44)]
    pane = [(0, 1.09), (0.98, 1.11), (1.09, 1.2), (1.11, 2.32), (0, 2.36)]
    sign = (1.78, 2.55, 2.83)

    def face(self, sh, t, lod):
        sh.paint("black", sym([(0, 2.51), (0.99, 2.51), (1.03, 2.55), (1.03, 2.83), (0.99, 2.87), (0, 2.87)]))
        sh.paint("rubber", sym([(0, 0.66), (0.40, 0.66), (0.56, 0.82), (0, 0.84)]))
        self.lamps(sh, [(0.66, 0.635), (1.32, 0.635), (1.36, 0.80), (0.72, 0.79)], [(0.86, 0.71), (1.04, 0.71)], lod, house="rubber", r=0.062, amber=[(1.16, 0.645), (1.32, 0.645), (1.355, 0.79), (1.16, 0.785)])
        if lod == 0:
            sh.paint("silver", both(line([(0, 0.80), (0.5, 0.79)], 0.016)))
            sh.paint("seam", both(line([(0, 0.60), (0.60, 0.60), (0.64, 0.61), (1.38, 0.61)])))
            sh.paint("sign", both(box(0.42, 0.40, 0.51, 0.49)).intersection(box(-1, 0, 0, 1)))


class VanHool(Nose):
    city = (-0.66, 0.82)
    front = [(0.3, 0.05), (0.5, 0.0), (0.9, 0.01), (1.1, 0.05), (1.8, 0.10), (2.5, 0.20), (3.0, 0.34)]
    corner, bulge, mirror, inset = (0.40, 0.44), 0.15, "arm", 0.34
    side = 0.62
    mask = [(0, 0.95), (0.75, 0.97), (1.02, 1.06), (1.18, 1.28), (1.22, 1.7), (1.18, 2.4), (1.06, 2.66), (0.86, 2.78), (0, 2.82)]
    pane = [(0, 1.02), (0.74, 1.05), (0.98, 1.13), (1.11, 1.32), (1.15, 1.7), (1.12, 2.3), (0, 2.40)]
    sign = (1.55, 2.44, 2.70)

    def face(self, sh, t, lod):
        self.lamps(sh, [(1.0, 0.64), (1.42, 0.64), (1.50, 1.02), (1.36, 0.96)], [(1.20, 0.71), (1.36, 0.80)], lod, r=0.052)
        if lod == 0:
            sh.paint("rubber", sh.band(0.585, 0.61).intersection(box(-1.55, 0, 1.55, 1)))
            sh.paint("silver", both(line([(0, 0.76), (0.2, 0.765)], 0.03)))
            sh.paint("lamp", both(disc(1.05, 0.47, 0.04, 8)))
            sh.paint("sign", box(-0.62, 0.42, -0.53, 0.51).union(box(-0.76, 0.42, -0.67, 0.51)))


class Modulo(Nose):
    city = (-0.36, 0.735)
    front = [(0.3, 0.06), (0.5, 0.0), (0.85, 0.0), (1.0, 0.03), (2.74, 0.17), (3.0, 0.22)]
    corner, bulge, mirror = (0.28, 0.32), 0.12, "arm"
    mask = [(0, 0.90), (0.62, 0.88), (0.86, 0.97), (1.20, 1.0), (1.32, 1.2), (1.30, 2.62), (1.22, 2.86), (0, 2.91)]
    pane = [(0, 1.08), (1.0, 1.10), (1.17, 1.18), (1.24, 1.36), (1.22, 2.40), (0, 2.44)]

    def face(self, sh, t, lod):
        self.lamps(sh, [(0.88, 0.58), (1.06, 0.50), (1.46, 0.70), (1.48, 0.90), (1.34, 0.86)], [(1.08, 0.60), (1.20, 0.68), (1.32, 0.76)], lod, house="rubber", r=0.043)
        if lod == 0:
            sh.paint("seam", both(line([(0, 0.56), (0.56, 0.56), (0.70, 0.46), (1.02, 0.44)], 0.014)))
            sh.paint("seam", both(line([(0, 0.70), (0.52, 0.70), (0.84, 0.60)], 0.012)))
            sh.paint("grey", disc(0, 0.79, 0.035, 8))                          # a blank cap: no badges of makers
            sh.paint("sign", box(-0.80, 0.74, -0.70, 0.84).union(box(-0.94, 0.75, -0.84, 0.85)))


class Byd(Nose):
    city = (-0.66, 0.85)
    front = [(0.3, 0.05), (0.5, 0.0), (0.9, 0.0), (1.0, 0.02), (2.74, 0.12), (3.3, 0.2)]
    corner, bulge, mirror, inset = (0.24, 0.27), 0.08, "arm", 0.26
    mask = [(0, 0.98), (1.18, 0.98), (1.30, 1.06), (1.33, 1.2), (1.31, 2.74), (1.22, 2.93), (0, 2.96)]
    pane = [(0, 1.07), (1.12, 1.07), (1.22, 1.14), (1.25, 1.28), (1.23, 2.42), (0, 2.46)]
    sign = (1.80, 2.53, 2.86)

    def face(self, sh, t, lod):
        sh.paint("black", both(Polygon([(1.12, 0.50), (1.42, 0.50), (1.42, 0.92), (1.12, 0.92)])))
        for a, b in ((1.16, 1.185), (1.34, 1.365)):
            sh.paint("lamp", both(box(a, 0.56, b, 0.88)))
        sh.paint("lamp", both(disc(1.26, 0.63, 0.05, 10 if lod == 0 else 5)))
        if lod == 0:
            sh.paint("lamphouse", both(disc(1.26, 0.77, 0.045, 10)))
            sh.paint("seam", both(line([(0, 0.60), (0.9, 0.60), (1.10, 0.46)])))
            for i in range(3):
                sh.paint("sign", disc(-0.95 + 0.17 * i, 0.74, 0.06, 10))


class Solaris(Nose):
    """Trollino of the third generation: a windscreen that hangs lower on the door side, four round lamps over a silver strip."""
    city, fleet = (-0.45, 0.80), (0.32, 0.88, 0.11)
    front = [(0.3, 0.05), (0.5, 0.0), (0.72, 0.0), (1.0, 0.05), (2.74, 0.24), (3.0, 0.3)]
    corner, bulge, mirror, inset = (0.34, 0.38), 0.14, "arm", 0.26
    side, dash = 0.56, 0.78
    mask = pane = None
    sign = (1.70, 2.50, 2.80)

    def draw(self, sh, t, see, lod):
        see = "glass_front" if lod == 0 else see
        sh.paint("black", Polygon([(-1.36, 0.94), (-1.0, 0.90), (-0.5, 0.95), (0.0, 1.04), (0.6, 1.08), (1.12, 1.06), (1.32, 1.12), (1.33, 2.62), (1.2, 2.86), (0, 2.91), (-1.2, 2.86), (-1.33, 2.62)]))
        sh.paint(see, Polygon([(-1.24, 1.06), (-0.96, 1.0), (-0.48, 1.05), (0.02, 1.13), (0.6, 1.16), (1.08, 1.14), (1.22, 1.24), (1.23, 2.38), (0, 2.42), (-1.23, 2.38)]))
        self.pane = [(0, 1.13)]
        self.face(sh, t, lod)
        w, z0, z1 = self.sign
        sh.paint("display", box(-w / 2, z0, w / 2, z1))
        if lod == 0:
            words(sh, t, self)
        return ("front", 0.0, (z0 + z1) / 2, w, z1 - z0)

    def face(self, sh, t, lod):
        sh.paint("silver", both(Polygon([(0, 0.56), (0.8, 0.585), (1.48, 0.66), (1.48, 0.72), (0.8, 0.645), (0, 0.62)])))
        if lod == 0:
            sh.paint("seam", both(line([(0, 0.55), (0.8, 0.575), (1.48, 0.65)])))
        if lod:                                                      # one strip for the four lamps
            sh.paint("lamphouse", both(Polygon([(0.74, 0.67), (1.33, 0.735), (1.33, 0.86), (0.74, 0.80)])))
            sh.paint("lamp", both(box(0.78, 0.71, 0.88, 0.77)))
            return
        for i, (s, z) in enumerate(((0.80, 0.735), (0.955, 0.75), (1.11, 0.77), (1.265, 0.80))):
            sh.paint("lamphouse", both(disc(s, z, 0.073, 12 if lod == 0 else 5)))
            sh.paint("amber" if i == 3 else "lamp", both(disc(s, z, 0.05, 10 if lod == 0 else 5)))
        if lod == 0:
            sh.paint("sign", disc(-0.62, 0.44, 0.055, 10).union(disc(-0.48, 0.43, 0.055, 10)))


class Solaris4(Solaris):
    """The fourth generation: straight lines, slim lamps, the edge between black and red runs down to the side."""
    city, fleet = (-0.52, 0.80), (0.32, 0.80, 0.10)
    corner, bulge = (0.28, 0.32), 0.10

    def draw(self, sh, t, see, lod):
        see = "glass_front" if lod == 0 else see
        sh.paint("black", sym([(0, 1.02), (0.55, 0.99), (1.10, 0.86), (1.34, 0.98), (1.34, 2.62), (1.22, 2.86), (0, 2.91)]))
        sh.paint(see, sym([(0, 1.10), (0.6, 1.08), (1.06, 1.03), (1.24, 1.14), (1.24, 2.38), (0, 2.42)]))
        self.pane = [(0, 1.10)]
        self.face(sh, t, lod)
        w, z0, z1 = self.sign
        sh.paint("display", box(-w / 2, z0, w / 2, z1))
        if lod == 0:
            words(sh, t, self)
        return ("front", 0.0, (z0 + z1) / 2, w, z1 - z0)

    def face(self, sh, t, lod):
        self.lamps(sh, [(0.80, 0.60), (1.28, 0.62), (1.44, 0.80), (1.42, 0.86), (1.20, 0.73), (0.84, 0.70)], [(0.96, 0.65), (1.13, 0.665)], lod, house="rubber", r=0.036)
        sh.paint("lamp", both(Polygon([(1.22, 0.655), (1.28, 0.655), (1.42, 0.81), (1.40, 0.835)])))
        if lod == 0:
            sh.paint("seam", both(line([(0, 0.60), (0.74, 0.60), (0.84, 0.48), (1.42, 0.48)])))
            sh.paint("grey", disc(0, 0.79, 0.035, 8))                          # a blank cap: no badges of makers
            sh.paint("sign", disc(-0.62, 0.50, 0.055, 10).union(disc(-0.48, 0.50, 0.055, 10)))


class Ikarus280(Nose):
    """The box of 1967: two flat panes, round lamps in a black grille, a grey bumper."""
    city, fleet = None, (0.45, 1.03, 0.13)
    front = [(0.3, 0.02), (0.55, 0.0), (1.2, 0.0), (1.24, 0.012), (2.74, 0.10), (3.1, 0.12)]
    corner, bulge, mirror, inset = (0.17, 0.17), 0.05, "arm", 0.20
    side, driver, dash, sill = 0.30, 1.0, 0.62, 1.16
    mask = [(0, 1.22), (1.10, 1.22), (1.17, 1.28), (1.17, 2.72), (1.10, 2.80), (0, 2.80)]
    pane = [(0.035, 1.28), (1.05, 1.28), (1.10, 1.33), (1.10, 2.64), (1.05, 2.72), (0.035, 2.72)]
    sign = (1.30, 2.42, 2.66)

    def draw(self, sh, t, see, lod):
        see = "glass_front" if lod == 0 else see
        sh.paint("rubber", sym(self.mask))
        sh.paint(see, both(Polygon(self.pane)))
        sh.paint("rubber", sym([(0, 0.62), (1.14, 0.62), (1.17, 0.66), (1.17, 0.92), (1.14, 0.95), (0, 0.95)]))
        for s in (0.93,):
            sh.paint("silver", both(disc(s, 0.785, 0.125, 16 if lod == 0 else 6)))
            sh.paint("lamp", both(disc(s, 0.785, 0.105, 16 if lod == 0 else 6)))
        if lod == 0:
            for z in (0.70, 0.76, 0.82, 0.88):
                sh.paint("grey", box(-0.78, z, 0.78, z + 0.012))
            sh.paint("amber", both(box(0.80, 1.04, 0.98, 1.10)))
            sh.paint("seam", box(-1.3, 0.985, 1.3, 0.994))
            words(sh, t, self)
        w, z0, z1 = self.sign
        sh.paint("display", box(-w / 2, z0, w / 2, z1))
        return ("front", 0.0, (z0 + z1) / 2, w, z1 - z0)

    def extras(self, k, sh, t):
        self.wipers(k, sh, ((-0.62, -0.62 + 0.55), (0.12, 0.67)))
        with k.use("grey"):                                          # bumper
            W = sh.W / 2 - 0.02
            o = np.array([(-W, 0.35), (-W, 0.02), (-W + 0.14, -0.09), (W - 0.14, -0.09), (W, 0.02), (W, 0.35)])
            parts.loft(k, [(0.40, o * [0.985, 1] + [0, 0.02]), (0.43, o), (0.57, o), (0.60, o * [0.985, 1] + [0, 0.02])], crease=30)
        if k.lod < 2:
            self.mirrors(k, sh, t)


class Ikarus412(Nose):
    """White above, red below, a silver strip with square lamps."""
    city, fleet = (-0.68, 0.92), (0.66, 0.91, 0.12)
    front = [(0.3, 0.03), (0.5, 0.0), (1.06, 0.0), (1.12, 0.02), (2.46, 0.14), (3.0, 0.17)]
    corner, bulge, mirror, inset = (0.17, 0.18), 0.05, "arm", 0.20
    side, driver = 0.32, 1.1
    mask = [(0, 1.08), (1.02, 1.08), (1.13, 1.16), (1.16, 2.40), (1.12, 2.46), (0, 2.46)]
    pane = [(0.03, 1.14), (1.0, 1.14), (1.08, 1.2), (1.09, 2.36), (0.03, 2.38)]
    sign = (1.86, 2.55, 2.84)

    def draw(self, sh, t, see, lod):
        see = "glass_front" if lod == 0 else see
        sh.paint("black", sym(self.mask))
        sh.paint(see, both(Polygon(self.pane)))
        sh.paint("black", sym([(0, 2.50), (1.05, 2.50), (1.09, 2.54), (1.09, 2.86), (1.05, 2.90), (0, 2.90)]))
        sh.paint("silver", sym([(0, 0.72), (0.86, 0.72), (0.86, 0.86), (0, 0.86)]))
        sh.paint("lamp", both(box(0.88, 0.71, 1.10, 0.87)))
        sh.paint("amber", both(box(1.11, 0.71, 1.24, 0.87)))
        if lod == 0:
            sh.paint("seam", box(-1.3, 0.60, 1.3, 0.609))
            sh.paint("rubber", box(-0.32, 0.93, 0.32, 1.03))
            sh.paint("lamphouse", both(box(0.78, 0.44, 0.98, 0.54)))
            sh.paint("sign", box(-0.60, 0.44, -0.50, 0.54).union(box(-0.46, 0.44, -0.36, 0.54)))
            words(sh, t, self)
        w, z0, z1 = self.sign
        sh.paint("display", box(-w / 2, z0, w / 2, z1))
        return ("front", 0.0, (z0 + z1) / 2, w, z1 - z0)

    def extras(self, k, sh, t):
        self.wipers(k, sh, ((-0.70, -0.70 + 0.55), (0.70, 0.18)))
        self.mirrors(k, sh, t)


class Medio(Nose):
    """The small electric bus of the Castle Hill."""
    city = (-0.22, 0.81)
    front = [(0.3, 0.06), (0.5, 0.0), (0.85, 0.0), (1.0, 0.04), (2.6, 0.22), (3.0, 0.3)]
    corner, bulge, mirror = (0.28, 0.32), 0.12, "arm"
    side, driver, sill = 0.50, 1.10, 0.98
    mask = [(0, 0.94), (0.86, 0.96), (1.10, 1.04), (1.20, 1.22), (1.18, 2.56), (1.10, 2.78), (0, 2.82)]
    pane = [(0, 1.02), (0.84, 1.04), (1.03, 1.11), (1.12, 1.26), (1.10, 2.34), (0, 2.38)]
    sign = (1.50, 2.44, 2.70)

    def face(self, sh, t, lod):
        self.lamps(sh, [(0.82, 0.60), (1.18, 0.60), (1.30, 0.66), (1.34, 0.76), (1.24, 0.80), (0.92, 0.77), (0.80, 0.70)], [(0.94, 0.69), (1.12, 0.70)], lod, house="rubber", r=0.055)
        if lod == 0:
            sh.paint("seam", both(line([(0, 0.545), (0.7, 0.55), (1.34, 0.56)])))
            sh.paint("sign", box(-0.80, 0.80, -0.71, 0.89).union(box(-0.66, 0.80, -0.57, 0.89)))
            sh.paint("lamp", both(disc(0.86, 0.43, 0.04, 8)))
            sh.paint("grey", disc(0, 0.72, 0.035, 8))                          # a blank cap: no badges of makers


class Atak(Medio):
    city = (-0.62, 0.87)
    corner, bulge = (0.32, 0.36), 0.14
    mask = [(0, 1.0), (0.80, 1.02), (1.04, 1.10), (1.18, 1.3), (1.16, 2.5), (1.06, 2.74), (0, 2.80)]
    pane = [(0, 1.08), (0.78, 1.10), (0.98, 1.17), (1.10, 1.34), (1.08, 2.30), (0, 2.34)]
    sign = (1.40, 2.41, 2.66)

    def face(self, sh, t, lod):
        sh.paint("rubber", sym([(0, 0.62), (0.45, 0.62), (0.55, 0.74), (0, 0.76)]))
        self.lamps(sh, [(0.78, 0.62), (1.14, 0.62), (1.34, 0.74), (1.42, 0.94), (1.22, 0.86), (0.88, 0.76)], [(0.98, 0.69), (1.18, 0.76)], lod, r=0.052)
        if lod == 0:
            sh.paint("seam", both(line([(0, 0.55), (0.62, 0.55), (0.76, 0.48), (1.38, 0.48)])))
            sh.paint("lamp", both(disc(0.98, 0.42, 0.04, 8)))


NOSES = dict(citaro=Citaro(), c2=C2(), conecto=Conecto(), man=Man(), man_new=ManNew(), volvo=Volvo(), vanhool=VanHool(), modulo=Modulo(), byd=Byd(), solaris=Solaris(), solaris4=Solaris4(),
             ik280=Ikarus280(), ik412=Ikarus412(), medio=Medio(), atak=Atak())
