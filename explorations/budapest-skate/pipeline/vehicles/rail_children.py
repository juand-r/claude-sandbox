"""Train of the Children's Railway: Mk45 diesel engine with closed and open coaches, gauge 760 mm.

Measures: 57.4 x 2.3 x 3.1 m, five vehicles of 10.8 m (docs/sources/transit.md). The face, the cab and the lines of the paint were read from the photographs children_1 (Mk45-2002) and children_5
(Mk45-2005), the open coach from children_4. The closed coach has the window rhythm of the coaches in children_5; the number of its windows is a reading at a flat angle.
    python rail_children.py [preview <folder>]
"""
import contextlib

import rail_common as R
from rail_common import Body, End, Polygon, box, disc, rr
from rail_csmg import cover

L = 10.8


@contextlib.contextmanager
def narrow():
    """Bogies for 760 mm."""
    old, R.GAUGE = R.GAUGE, 0.76
    yield
    R.GAUGE = old


def look(k, head=0.0):
    R.materials(k, "#b5231f", "#d9d2b8", seats="#8a5a2c", poles="#d8d2bd", inside="#d9d2bd", head=head, tail=0.0,
                extra=[("stripe", "#2f78b4", 0.35), ("deck", "#8d7a63", 0.7), ("cover", "#b4b3ad", 0.5), ("flap", "#c4c5c1", 0.45), ("frame", "#5d6469", 0.55)])


def running_gear(k, y0, y1, r=0.33):
    with narrow():
        for y in (y0, y1):
            R.bogie(k, y, base=1.4, out=0.62, r=r)


def engine(k):
    look(k, 1.6)
    k0 = k.lod == 0
    profile = [(1.02, 1.02, 1.10), (2.60, 2.60, 1.09), (2.78, 2.78, 1.02), (2.90, 2.88, 0.86), (3.8, 3.0, 0.0)]
    slope = [(1.02, 0.42), (2.60, 0.46), (2.78, 0.50), (2.90, 0.62), (3.8, 0.8)]
    plan = [(0, 0), (0.68, 0.03), (0.80, 0.10), (0.92, 0.42), (0.97, 0.66), (1.0, 1.0)]
    b = Body(k, 0, L, profile, End(1.05, slope, plan, 1.10), End(L - 1.05, slope, plan, 1.10))
    F, G, c, e = b.fu, b.tail.u_of, b.u0, b.u1
    b.band("body", 0, 1.86)
    b.band("upper", 1.86, 2.74)
    b.band("cover", 2.74, 9)
    for a, z in ((1.80, 1.87), (1.93, 2.00)):                      # blue lines that fall to a point in the middle of the face
        b.band("stripe", a, z, F(0.95), G(0.95), level=1)
    for m, g in ((c, F), (e, G)):
        d = 0.16
        for a, z in ((1.80, 1.87), (1.93, 2.00)):
            b.paint("stripe", Polygon([(m, a - d - 0.02), (g(0.95), a), (g(0.95), z), (m, z - d)]) if m == c else Polygon([(g(0.95), a), (m, a - d - 0.02), (m, z - d), (g(0.95), z)]), level=1)
    # cab near the front: windows, door; behind it grilles
    for u0, u1, v0, v1 in ((2.05, 2.62, 2.06, 2.66), (3.62, 4.12, 2.06, 2.62), (2.92, 3.38, 2.02, 2.62)):
        b.pane(rr(u0, v0, u1, v1, 0.10, 3 if k0 else 1), 0.014, "rubber", frame=0.025)
    if k0:
        b.paint("under", box(2.84, 1.06, 3.46, 2.72).difference(box(2.855, 1.07, 3.445, 2.71)))
        for u in (4.5, 5.9, 7.9):
            b.paint("dark", box(u, 2.14, u + 0.9, 2.62), 0.03, rim="dark")
            for i in range(8):
                b.paint("cover", box(u + 0.01, 2.15 + i * 0.06, u + 0.89, 2.18 + i * 0.06), 0.012)
        b.paint("dark", box(9.0, 1.2, 9.62, 2.62), 0.04, rim="dark")
        for i in range(9):
            b.paint("grey", box(9.02 + i * 0.067, 1.21, 9.05 + i * 0.067, 2.61), 0.01)
        for u in (4.6, 6.0, 7.4):
            b.paint("under", box(u, 1.10, u + 1.2, 1.78).difference(box(u + 0.008, 1.108, u + 1.192, 1.772)))
        b.paint("under", box(c - 1, 1.10, F(0.46), 2.56).difference(box(c - 1, 1.108, F(0.452), 2.552)))
    for m, g in ((c, F), (e, G)):
        if k0:
            b.paint("steel", disc(g(0.72), 1.30, 0.115, 14), -0.03, rim="steel")
        b.paint("headlight" if m == c else "taillight", disc(g(0.72), 1.30, 0.088, 12 if k0 else 6), -0.04 if k0 else 0, rim="steel" if k0 else None, level=1)
    if k0:
        b.paint("white", rr(c - 1, 1.17, F(0.42), 1.35, 0.03, 2))
        b.paint("body", rr(c - 1, 1.18, F(0.41), 1.34, 0.025, 2))
    b.write_front("white", "Mk45-2002", 1.222, 0.075)
    b.write("white", "Mk45 2002", 5.3, 1.60, 0.12)
    b.done()
    y = b.point(F(0.72), 1.30)[0]
    k.about = {"edges": b.roof_edges(2.90), "display": [], "doors": [], "lights": {"head": [[-0.72, round(y[1] - 0.06, 2), 1.30], [0.72, round(y[1] - 0.06, 2), 1.30], [0.0, 0.38, 2.78]], "tail": []}}
    if k0:
        R.partition(k, 1.9, 1.02, 1.02, 2.75, [], "inside")
        R.partition(k, 4.35, 1.02, 1.02, 2.75, [], "inside")
        b.lining(1.9, 4.35, [("inside", 1.4, 2.7)])
        with k.nocollide():
            with k.use("floor"):
                k.flat(box(-1.02, 1.9, 1.02, 4.35), 1.30)
            with k.use("inside"):
                k.flat(box(-1.02, 1.9, 1.02, 4.35), 2.72, up=False)
        R.driver(k, 0.62, 2.75, 1.30)
        with k.nocollide(), k.use("dark"), k.at(0, 0.50, 2.70, pitch=90):   # large lamp at the top of the face
            k.lathe([(0.0, -0.1), (0.17, -0.1), (0.20, 0.0), (0.20, 0.08), (0.155, 0.09)], 16)
    if k.lod < 2:
        with k.nocollide(), k.use("headlight"):
            k.face([(0.155 * R.math.cos(a), 0.415, 2.70 + 0.155 * R.math.sin(a)) for a in R.np.arange(12) * R.math.pi / 6])
    # frame with the wide bumper, steps and hoses
    with k.use("frame"):
        for y0, y1, w, z0, z1 in ((0.95, L - 0.95, 1.08, 0.48, 1.02),) if k.lod < 2 else ((0.1, L - 0.1, 1.1, 0.4, 1.02),):
            k.box(2 * w, y1 - y0, z1 - z0, 0, (y0 + y1) / 2, z0, bottom=True)
        if k.lod < 2:
            for y, s in ((0.08, 1), (L - 0.08, -1)):
                k.box(2.26, 0.12, 0.56, 0, y + 0.02 * s, 0.50, bottom=True)
                k.box(2.20, 0.86, 0.05, 0, y + 0.46 * s, 0.98, bottom=True)
                k.beam((0, y + 0.05 * s, 0.32), (0, y + 0.05 * s, 0.50), 2.0, 0.05, up=(0, 1, 0), caps=False)
    if k0:
        with k.nocollide():
            for y, s in ((0.03, 1), (L - 0.03, -1)):
                with k.use("dark"):
                    k.box(0.5, 0.10, 0.26, 0, y, 0.60, bottom=True)
                    for x in (0.62, -0.62):
                        k.tube([(x, y, 0.86), (x * 1.05, y - 0.10 * s, 0.70), (x * 1.0, y - 0.08 * s, 0.46), (x * 0.9, y, 0.40)], 0.022, 5)
                for x, m in ((0.62, "blinker"), (-0.62, "red")):
                    with k.use(m):
                        k.box(0.10, 0.08, 0.08, x, y - 0.02 * s, 0.84, bottom=True)
                with k.use("pole"):
                    for x in (1.06, -1.06):
                        R.bar(k, (x, y + 0.1 * s, 1.03), (x, y + 0.1 * s, 1.75), 0.015)
    cover(k, 1.7, 4.5, 0.78, 0.12, 2.92, "cover", 0.86, 3)
    cover(k, 5.2, 9.2, 0.42, 0.14, 2.94, "cover", 0.8, 1.4)
    running_gear(k, 2.1, 8.7, 0.38)


def coach(k, open_sides):
    look(k)
    k0 = k.lod == 0
    profile = [(0.66, 0.66, 1.08), (1.60, 1.60, 1.10), (2.56, 2.56, 1.08), (2.70, 2.70, 1.02), (2.84, 2.80, 0.82), (3.8, 2.98, 0.0)]
    slope = [(0.66, 0.0), (2.56, 0.0), (2.70, 0.03), (2.84, 0.14), (3.8, 0.4)]
    b = Body(k, 0, L, profile, End(0.30, slope, 5.0, 1.10, 6), End(L - 0.30, slope, 5.0, 1.10, 6))
    b.band("body", 0, 1.56)
    b.band("upper", 1.56, 2.60)
    b.band("deck", 2.60, 9)
    b.band("stripe", 1.56, 1.65, level=1)
    if k0:
        b.band("under", 2.59, 2.60)
    floor, mid = 0.98, L / 2
    c, e = b.u0, b.u1
    if open_sides:                                                  # posts with openings between them, vertical bars in the lower half, two doors in the middle
        doors = [(mid - 1.42, mid - 0.62), (mid + 0.62, mid + 1.42)]
        bays = [(0.36 + i * 0.93, 0.36 + i * 0.93 + 0.83) for i in range(4)]
        bays += [(L - z, L - a) for a, z in bays] + [(mid - 0.55, mid + 0.55)]
        for u0, u1 in bays + doors:
            hole = rr(u0, 1.72, u1, 2.48, 0.10, 2) if k0 else box(u0, 1.72, u1, 2.48)
            b.paint(None if k.lod < 2 else "dark", hole, 0.05, rim="upper", level=1)
            b.panes.append((hole, 0))
        for u0, u1 in bays[:-1]:
            hole = box(u0, 1.00, u1, 1.52)
            if k0:
                b.paint(None, hole, 0.04, rim="body")
                b.panes.append((hole, 0))
        for u0, u1 in doors:
            if k0:
                b.paint("under", box(u0 - 0.05, 0.70, u1 + 0.05, 2.54).difference(box(u0 - 0.035, 0.71, u1 + 0.035, 2.53)))
        ends = [(-1.0, -0.42), (-0.32, 0.32), (0.42, 1.0)]
    else:
        doors = [(0.34, 0.98), (L - 0.98, L - 0.34)]
        for i in range(8):
            u = 1.28 + i * 1.045
            R.framed(k, b, u, u + 0.86, 1.74, 2.46, 0.07, 2.2)
        for u0, u1 in doors:
            if k0:
                b.paint("under", box(u0, 0.70, u1, 2.54).difference(box(u0 + 0.012, 0.71, u1 - 0.012, 2.53)))
            b.pane(rr(u0 + 0.14, 1.74, u1 - 0.14, 2.42, 0.06, 2 if k0 else 1), 0.012, "rubber")
    if k0:
        b.paint("dark", rr(c - 1, 0.95, b.fu(0.36), 2.44, 0.05, 2), 0.02, rim="rubber")
        b.paint("dark", rr(b.tail.u_of(0.36), 0.95, e + 1, 2.44, 0.05, 2), 0.02, rim="rubber")
        b.paint("white", rr(mid - 0.5, 1.16, mid + 0.5, 1.36, 0.02, 1)) if not open_sides else None
        b.write("white", "2", doors[1][0] - 0.25, 1.24, 0.15)
        b.write("white", "2", doors[0][1] + 0.25, 1.24, 0.15)
    b.done()
    k.about = {"edges": b.roof_edges(2.84), "display": [], "doors": [[round((p + q) / 2, 2), round(q - p, 2)] for p, q in doors]}
    seats = [(s * 0.62, y, yaw, False) for y, yaw in ((1.7, 180), (2.5, 0), (3.5, 180), (4.3 if not open_sides else 3.0, 0), (6.6, 180), (7.4, 0), (8.4, 180), (9.2, 0)) for s in (1, -1)]
    R.furnish(k, b, 0.12, L - 0.12, floor, 2.62, seats, [], hw=1.02, bars=0, lift=0.0, bands=[("inside" if not open_sides else "upper", 0.98, 2.62)], lights=(0.0,), step=2.7, power=0.8 if open_sides else 2.2)
    R.crowd(k, floor, [(0.62, 1.7, 180, True), (-0.62, 2.5, 0, True), (0.62, 3.5, 180, True), (-0.62, 6.6, 180, True), (0.62, 7.4, 0, True), (0.62, 9.2, 0, True), (-0.62, 8.4, 180, True)], 0.0)
    if open_sides and k0:
        with k.nocollide(), k.use("body"):                         # bars
            for s in (1, -1):
                for u0, u1 in bays[:-1]:
                    for i in range(1, 7):
                        y = u0 + (u1 - u0) * i / 7
                        k.beam((s * 1.07, y, 1.0), (s * 1.07, y, 1.56), 0.02, 0.02, caps=False)
    running_gear(k, 2.1, 8.7)
    if k.lod < 2:
        with k.nocollide(), k.use("under"):
            k.box(1.5, L - 0.6, 0.22, 0, mid, 0.46, bottom=True)
            k.box(1.7, 1.6, 0.3, 0, mid, 0.34, bottom=True)
            k.beam((0, L - 0.3, 0.62), (0, L + 0.85, 0.62), 0.12, 0.16)
        if k0:
            with k.nocollide(), k.use("dark"):
                for y0, y1 in ((-0.42, 0.05), (L - 0.05, L + 0.42)):   # gangway
                    k.box(0.72, y1 - y0, 0.05, 0, (y0 + y1) / 2, 0.95, bottom=True)
                    for s in (1, -1):
                        R.bar(k, (s * 0.36, (y0 if y0 < 0 else y1), 0.97), (s * 0.36, (y0 if y0 < 0 else y1), 1.9), 0.02)


PARTS = {"children_engine": engine, "children_open": lambda k: coach(k, True), "children_coach": lambda k: coach(k, False)}


def after():
    one = lambda p, *a: R.unit(f"children_{p}", *a)
    R.finish("children", [one("engine"), one("coach"), one("open"), one("coach", True), one("open", True)], {})


if __name__ == "__main__":
    R.main(PARTS, after)
