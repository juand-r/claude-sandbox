"""Siemens Combino Supra NF12B, trams of the lines 4 and 6: 54 m, six bodies, 40 trams built 2006-2007.

Measures: length 53.99 m, width 2.40 m, height 3.56 m, eight doors on each side (hu.wikipedia.org/wiki/Siemens_Combino_Supra, version 29490769). Lengths of the bodies as in transit.pkl (estimated there).
Places of doors, bands and windows were read from the photographs combino_1 and combino_2 (docs/sources/street.md); the first two bodies have their doors at the rear, the last ones mirrored.
    python rail_combino.py [preview <folder>]
"""
import rail_common as R
from rail_common import Body, End, Polygon, box, disc, rr, smooth

PROFILE = [(0.20, 0.20, 1.13), (0.40, 0.40, 1.18), (0.95, 0.95, 1.20), (2.70, 2.70, 1.20), (2.98, 2.98, 1.17), (3.14, 3.13, 1.10), (3.28, 3.25, 1.00), (3.42, 3.34, 0.86), (3.60, 3.40, 0.68), (4.28, 3.45, 0.0)]
SLOPE = [(0.20, 0.20), (0.30, 0.10), (0.42, 0.05), (0.66, 0.02), (0.95, 0.0), (1.28, 0.045), (1.8, 0.15), (2.4, 0.31), (2.9, 0.50), (3.14, 0.62), (3.28, 0.74), (3.42, 0.90), (3.60, 1.02), (4.28, 1.10)]
FLOOR, CEIL = 0.36, 2.72


def look(k, head, tail):
    R.materials(k, "#ecaa0c", seats="#2c418f", poles="#1d6f5f", inside="#cbc8be", head=head, tail=tail)


def side(k, b, first, last, doors, panes):
    """Livery of a side: black band with lettering, dark window band, yellow doors."""
    b.band("black", 2.80, 2.965, first, last, level=1)
    b.band("black", 1.20, 2.665, first, last)
    b.band("dark", 0.0, 0.27, level=1)
    for a, c in panes:
        b.pane(rr(a, 1.24, c, 2.63, 0.03, 1), 0.006, "black")
        if k.lod == 0:
            for u in (a + (c - a) * q for q in ((0.5,) if c - a < 2 else (0.32, 0.66))):      # posts behind the glass
                b.paint("black", box(u - 0.035, 1.24, u + 0.035, 2.63))
            m = (a + c) / 2
            b.paint("rubber", rr(m - 0.42, 1.82, m + 0.42, 2.58, 0.04).difference(rr(m - 0.38, 1.86, m + 0.38, 2.54, 0.03)))     # frame of the tilting window
    for a, c in doors:
        b.door(a, c, 0.33, 2.62, "body", glass=(0.15, 0.62, 2.50))
        for s in (1, -1):
            b.paint("blinker", disc((a + c) / 2 - 0.05, 1.3, 0.025, 8), side=s, level=0)
    if k.lod == 0:                                                 # flaps in the skirt
        for a, c in panes:
            if c - a > 1.5:
                b.paint("under", box(a + 0.1, 0.70, c - 0.1, 0.712))
                b.paint("under", box((a + c) / 2, 0.27, (a + c) / 2 + 0.01, 0.70))


def inside(k, b, y0, y1, seats, poles):
    R.furnish(k, b, y0, y1, FLOOR, CEIL, seats, poles, bands=[("grey", 0.33, 0.44), ("inside", 0.44, CEIL)])


def joint(k, y0, y1):
    R.bellows(k, y0, y1, [(v, z, w) for v, z, w in PROFILE if v < 3.7] + [(4.28, 3.38, 0.0)], 0.03)


def roof_box(k, y0, y1, w=0.62, h=0.09, z=3.41):
    """Flat dark cover of the electrical equipment."""
    if k.lod == 2:
        return
    with k.use("dark"), k.nocollide():
        p = rr(-w, y0, w, y1, 0.08, 2) if k.lod == 0 else box(-w, y0, w, y1)
        k.frustum(p, h, 0.96, z)
        if k.lod == 0:
            for i in range(int((y1 - y0 - 0.3) / 0.45)):
                with k.use("grey"):
                    k.flat(box(-w * 0.8, y0 + 0.25 + i * 0.45, w * 0.8, y0 + 0.5 + i * 0.45), z + h + 0.004)


def front(k, pantograph, head, tail):
    look(k, head, tail)
    L = 9.8
    b = Body(k, 0, L - 0.22, PROFILE, End(1.15, SLOPE, 2.9, 1.2, 9))
    F = b.fu
    c = b.u0
    b.paint("body", b.all())
    side(k, b, 2.55, L, [(2.72, 3.72), (7.42, 8.72)], [(3.88, 7.26), (8.90, 9.46)])
    b.band("black", 2.80, 2.965, 1.05, 2.6, level=1)
    b.pane(Polygon([(1.0, 1.42), (1.42, 1.12), (2.42, 1.0), (2.46, 2.66), (1.02, 2.72)]).buffer(-0.05).buffer(0.05, quad_segs=3), 0.01, "rubber", frame=0.04, frame_mat="black")
    # the face: one black shield from the bonnet to the roof, with the windscreen and the destination in it
    half = [(0, 1.20), (0.55, 1.225), (0.88, 1.30), (1.01, 1.46), (1.085, 2.2), (1.05, 2.86), (0.99, 3.1), (0.86, 3.27), (0.5, 3.35), (0, 3.37)]
    shield = Polygon([(F(x), v) for x, v in half])
    b.paint("black", shield)
    glass = Polygon([(F(x), v) for x, v in [(-0, 1.26), (0.55, 1.29), (0.82, 1.35), (0.92, 1.48), (1.0, 2.2), (0.975, 2.72), (0.93, 2.80), (0, 2.84)]]) if k.lod else \
        Polygon([(c - 0.5, 1.26), (F(0.55), 1.29), (F(0.82), 1.35), (F(0.92), 1.48), (F(1.0), 2.2), (F(0.975), 2.72), (F(0.93), 2.80), (c - 0.5, 2.84)])
    b.pane(glass, 0.0, None)
    k.about = {"edges": b.roof_edges(3.28), "display": [], "doors": [[round((p + q) / 2, 2), round(q - p, 2)] for p, q in [(2.72, 3.72), (7.42, 8.72)]]}
    k.about["display"].append(b.display(0.74, 2.93, 3.20))
    # bonnet: joints, lamps, number, rubber bar, the smile that these trams wear
    if k.lod == 0:
        b.paint("under", box(c, 0.88, c + 0.004, 1.20))
        for x in (0.62,):
            b.paint("under", box(F(x), 0.88, F(x) + 0.007, 1.215))
        b.paint("grey", R.rr(F(0.80), 0.90, F(1.02), 1.22, 0.09, 4), 0.012, rim="under")
    for v, r, m in ((1.12, 0.083, "headlight"), (0.965, 0.062, "taillight")):
        b.paint(m, disc(F(0.915), v, r, 14 if k.lod == 0 else 6), 0.03, rim="steel", level=1)
    b.write("under", "2034", F(0.5), 0.93, 0.105, side=-1)
    b.write("under", "BUDAPEST", F(0.36), 1.10, 0.05, side=-1)
    if k.lod < 2:
        b.paint("rubber", box(c - 1, 0.70, F(1.2) - 0.12, 0.845), -0.045, rim="rubber", level=1)
        b.paint("under", box(c - 1, 0.21, F(0.9), 0.30), level=1)
    a = [R.math.radians(t) for t in range(270, 346, 15)]
    arc = [(F(0.36 * R.math.cos(t)), 0.62 + 0.17 * R.math.sin(t)) for t in a] + [(F(0.27 * R.math.cos(t)), 0.64 + 0.115 * R.math.sin(t)) for t in a[::-1]]
    b.paint("red", Polygon(arc).union(disc(F(0.335), 0.60, 0.035, 8)), level=0)
    for s in (1, -1):
        b.write("white", "BUDAPEST", 8.0, 2.855, 0.055, side=s)
        b.write("white", "2034", 1.75, 2.835, 0.09, side=s)
    b.done()
    inside(k, b, 2.55, L - 0.22, [(0.68, 4.5, 180, True), (-0.68, 4.5, 180, True), (0.68, 5.3, 0, True), (-0.68, 5.3, 0, True), (0.68, 6.1, 180, True), (-0.82, 6.3, 180, False), (0.68, 6.9, 0, True), (-0.82, 7.1, 0, False)],
           [(0.45, 2.85), (-0.45, 3.65), (0.42, 7.5), (-0.42, 8.6), (0.42, 9.3), (-0.42, 5.7), (0.42, 5.7)])
    R.crowd(k, FLOOR, [(0.85, 4.5, 180, True), (-0.85, 5.3, 0, True), (0.5, 6.1, 180, True), (0.85, 6.9, 0, True), (-0.82, 7.1, 0, True), (-0.5, 8.1, 90, False), (0.6, 8.3, -60, False), (0.3, 3.3, 200, False)])
    if k.lod == 0:
        with k.nocollide():
            with k.use("dark"):                                    # cab: desk, rear wall with a door
                k.box(1.9, 0.75, 0.55, 0, 0.98, 0.72)
                k.box(1.0, 0.2, 0.16, 0, 1.2, 1.27)
        R.partition(k, 2.5, 1.15, 0.36, 2.72, [(-0.95, 1.2, -0.42, 2.35), (-0.36, 1.2, 0.36, 2.35), (0.42, 1.2, 0.95, 2.35)])
        R.cab(k, b, 2.5, 0.70, 2.78)
        R.driver(k, 0, 1.72, 0.72)
    R.wiper(k, b, (0.05, 1.33), (-0.55, 1.95), 0.9)
    R.mirror(k, (1.0, 0.95, 2.95), (1.36, 0.62, 2.72), 0.2, 0.50, 0.14)
    if k.lod < 2:
        with k.use("dark"), k.nocollide():                         # black visor on the front edge of the roof
            roof_box(k, 1.35, 3.3)
            roof_box(k, 3.7, 5.6, 0.55, 0.07)
    R.bogie(k, 5.5, frame=False)
    if pantograph:
        R.pantograph_z(k, 8.75, 3.42, way=-1)
    joint(k, L - 0.22, L + 0.06)
    p = b.point(F(0.915), 1.12)[0], b.point(F(0.915), 0.965)[0]
    k.about["lights"] = {"head": [[round(s * p[0][0], 2), round(p[0][1] - 0.05, 2), 1.12] for s in (-1, 1)], "tail": [[round(s * p[1][0], 2), round(p[1][1] - 0.05, 2), 0.97] for s in (-1, 1)]}


def middle(k, pantograph):
    look(k, 1.6, 0.0)
    L = 8.6
    b = Body(k, 0.22, L - 0.22, PROFILE)
    b.paint("body", b.all())
    side(k, b, 0, L, [(6.42, 7.72)], [(0.42, 6.24), (7.88, 8.30)])
    for s in (1, -1):
        b.write("white", "BUDAPEST", 5.6, 2.855, 0.055, side=s)
    b.done()
    seats = [(0.68, 0.9, 180, True), (-0.68, 0.9, 180, True), (0.68, 1.7, 0, True), (-0.82, 1.7, 0, False), (0.68, 3.0, 180, True), (-0.68, 3.0, 180, True), (0.68, 3.9, 0, True), (-0.68, 3.9, 0, True),
             (0.68, 4.7, 180, True), (-0.68, 4.7, 180, True), (0.68, 5.6, 0, True), (-0.82, 5.8, 0, False)]
    inside(k, b, 0.22, L - 0.22, seats, [(0.42, 0.5), (-0.42, 2.3), (0.42, 2.3), (0.42, 6.5), (-0.42, 7.6), (0.0, 7.1), (0.42, 4.3), (-0.42, 4.3)])
    R.crowd(k, FLOOR, [(-0.5, 0.9, 180, True), (0.85, 1.7, 0, True), (-0.85, 3.0, 180, True), (0.5, 3.9, 0, True), (0.85, 4.7, 180, True), (-0.82, 5.8, 0, True), (0.2, 6.9, 70, False), (-0.6, 7.2, -100, False), (0.55, 7.7, 10, False)])
    if k.lod < 2:
        roof_box(k, 0.6, 3.4)
        roof_box(k, 3.8, 6.6, 0.55, 0.07)
    R.bogie(k, 4.3, frame=False)
    if pantograph:
        R.pantograph_z(k, 7.55, 3.42, way=-1)
    joint(k, -0.04, 0.22)
    joint(k, L - 0.22, L + 0.04)
    k.about = {"edges": b.roof_edges(3.28), "display": [], "doors": [[7.07, 1.3]]}


PARTS = {"combino_front": lambda k: front(k, True, 1.6, 0.0), "combino_rear": lambda k: front(k, False, 1.6, 0.0), "combino_mid": lambda k: middle(k, False), "combino_pan": lambda k: middle(k, True)}


def after():
    R.finish("combino", [R.unit("combino_front", lamps="head"), R.unit("combino_mid"), R.unit("combino_pan"), R.unit("combino_mid", True), R.unit("combino_mid", True), R.unit("combino_rear", True, "tail")], {})


if __name__ == "__main__":
    R.main(PARTS, after)
