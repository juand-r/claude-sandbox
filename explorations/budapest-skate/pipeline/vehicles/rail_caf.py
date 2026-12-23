"""CAF Urbos 3, the newest trams of Budapest: 34 m with five modules (lines 3, 14, 17, 19, 42, 50, 61 ...) and 56 m with nine (line 1).

Measures: length 34.17 and 55.90 m, width 2.40 m, height 3.60 m (hu.wikipedia.org/wiki/CAF_Urbos_3, version 29620717). Lengths of the modules as in transit.pkl (estimated there).
Doors, glass and lamps were read from the photographs caf_1, caf_3 and caf_5: one door behind each cab, one double door in the middle of each hanging module, none in the modules with a bogie.
Wikipedia counts more doors; the photographs show these.
    python rail_caf.py [preview <folder>]
"""
import math

import rail_common as R
from rail_common import Body, End, Polygon, box, disc, rr, smooth

PROFILE = [(0.18, 0.18, 1.13), (0.35, 0.35, 1.18), (1.0, 1.0, 1.20), (2.60, 2.60, 1.20), (2.93, 2.93, 1.165), (3.08, 3.06, 1.10), (3.20, 3.16, 1.0), (3.32, 3.24, 0.86), (3.50, 3.31, 0.66), (4.16, 3.36, 0.0)]
SLOPE = [(0.18, 0.42), (0.28, 0.24), (0.42, 0.12), (0.60, 0.04), (0.85, 0.0), (1.05, 0.0), (1.3, 0.04), (1.6, 0.11), (2.0, 0.25), (2.4, 0.45), (2.7, 0.64), (2.93, 0.82), (3.08, 0.97), (3.20, 1.12), (3.32, 1.30), (3.50, 1.55), (4.16, 1.7)]
FLOOR, CEIL = 0.35, 2.66
WAIST, HEAD = 1.02, 2.93
EXTRA = [("rooftop", "#b7babb", 0.45), ("cove", "#cf9a1e", 0.5)]


def look(k, head, tail):
    R.materials(k, "#e9a60d", seats="#26282b", poles="#b8bbbd", inside="#d2d2cd", head=head, tail=tail, extra=EXTRA)


def side(k, b, first, last, doors, panes, flaps):
    """Livery: glass from the waist to the roof, yellow skirt and roof edge, light roof."""
    b.band("rooftop", 3.30, 9)
    b.band("black", WAIST, HEAD, first, last)
    b.band("dark", 0.0, 0.24, level=1)
    if k.lod == 0:
        b.paint("grey", box(first, 2.675, last, 2.69))
        for u0, u1 in flaps:                                       # flap over the bogie
            b.paint("under", rr(u0, 0.30, u1, 0.80, 0.03).difference(rr(u0 + 0.012, 0.312, u1 - 0.012, 0.775, 0.02)))
    for a, c in panes:
        n = max(1, round((c - a) / 1.55))
        for i in range(n):
            p, q = a + (c - a) * i / n + (0.012 if i else 0), a + (c - a) * (i + 1) / n - (0.012 if i < n - 1 else 0)
            b.pane(box(p, 1.12, q, 2.65), 0.004, "black")
    for a, c, leaves in doors:
        b.door(a, c, 0.30, 2.66, "black", leaves=leaves, glass=(0.075, 0.50, 2.58), depth=0.012, r=0.02)
        b.paint("blinker", disc((a + c) / 2 + 0.06 if leaves == 2 else a + 0.05, 1.32, 0.03, 8), level=0)


def inside(k, b, y0, y1, seats, poles, people):
    R.furnish(k, b, y0, y1, FLOOR, CEIL, seats, poles, bands=[("inside", 0.33, 2.45), ("cove", 2.45, CEIL)])
    R.crowd(k, FLOOR, people)


def joint(k, y0, y1):
    """Black folds, with a yellow strip on the roof edge that goes on over the joint."""
    R.bellows(k, y0, y1, [(v, z, w) for v, z, w in PROFILE if v <= 2.95], 0.035, mat="rubber", cap=False)
    top = [(v, z, w) for v, z, w in PROFILE if v >= 2.93]
    with k.use("body"), k.nocollide():
        for (v, z, w), (_, z2, w2) in zip(top[:-1], top[1:]):
            for s in (1, -1):
                q = [(s * (w - 0.03), y0, z - 0.02), (s * (w - 0.03), y1, z - 0.02), (s * max(w2 - 0.03, 0), y1, z2 - 0.02), (s * max(w2 - 0.03, 0), y0, z2 - 0.02)]
                k.face(q if s > 0 else q[::-1])


def roof(k, spans, h=0.13):
    """Low dark covers in the middle of the roof."""
    if k.lod == 2:
        return
    with k.nocollide():
        for y0, y1 in spans:
            with k.use("dark"):
                k.frustum(rr(-0.60, y0, 0.60, y1, 0.1, 2) if k.lod == 0 else box(-0.60, y0, 0.60, y1), h, 0.95, 3.31)
            if k.lod == 0:
                with k.use("grey"):
                    for i in range(int((y1 - y0 - 0.2) / 0.6)):
                        k.flat(box(-0.48, y0 + 0.16 + i * 0.6, 0.48, y0 + 0.56 + i * 0.6), 3.315 + h)


def front(k, head, tail):
    look(k, head, tail)
    L = 8.22
    number = "2209"
    b = Body(k, 0, L - 0.10, PROFILE, End(1.9, SLOPE, 2.35, 1.2, 10))
    F, c = b.fu, b.u0
    b.paint("body", b.all())
    side(k, b, 2.6, L, [(2.86, 3.80, 1)], [(3.95, 8.06)], [(4.35, 6.05)])
    cab = [(0.86, 1.02), (0.98, 0.82), (1.26, 0.76), (2.86, 0.76), (2.86, HEAD), (2.36, HEAD), (1.98, 2.82), (1.60, 2.42), (1.22, 1.86), (0.94, 1.36)]
    k_ = k.lod == 0
    b.paint("black", Polygon(cab).buffer(-0.08).buffer(0.08, quad_segs=3 if k_ else 1))
    b.pane(Polygon([(1.06, 1.20), (2.62, 1.12), (2.66, 2.62), (2.04, 2.62), (1.72, 2.36), (1.34, 1.84), (1.08, 1.40)]).buffer(-0.04).buffer(0.04, quad_segs=2), 0.004, "black")
    if k_:
        b.paint("black", box(2.02, 0.9, 2.08, 2.8))
        b.paint("white", rr(1.5, 1.24, 1.96, 1.42, 0.02, 1), side=0)
    # the face: a black shield like a U, windscreen, lamps in its lower part
    half = [(0, 0.50), (0.35, 0.53), (0.60, 0.64), (0.78, 0.83), (0.88, 1.08), (0.95, 1.5), (0.97, 2.0), (0.95, 2.5), (0.90, 2.85), (0.84, 3.10), (0.80, 3.32)]
    b.paint("black", Polygon([(c - 1, 0.50)] + [(F(x), v) for x, v in half] + [(F(0.80), 3.75), (c - 1, 3.75)]))
    b.pane(Polygon([(c - 1, 1.16), (F(0.6), 1.18), (F(0.82), 1.23), (F(0.88), 1.5), (F(0.905), 2.0), (F(0.88), 2.5), (F(0.86), 2.60), (c - 1, 2.62)]), 0.0, None)
    k.about = {"edges": b.roof_edges(3.20), "display": [b.display(0.66, 2.66, 2.965, 0.05)], "doors": [[3.33, 0.94]]}
    for x, v, r, m in ((0.60, 1.045, 0.045, "headlight"), (0.73, 1.05, 0.045, "headlight"), (0.70, 0.93, 0.042, "taillight"), (0.57, 0.915, 0.042, "blinker"), (0.50, 0.66, 0.026, "blinker")):
        b.paint(m, disc(F(x), v, r, 12 if k_ else 5), 0.018, rim="steel", level=1 if m != "blinker" else 0)
    b.write_front("white", number, 0.985, 0.095)
    b.write_front("white", "BUDAPEST", 0.885, 0.05)
    if k_:
        for x in (0.95, 1.02):
            b.paint("under", box(F(0.80), 0.86, F(0.80) + 0.006, 1.0))
        b.paint("under", box(c - 1, 0.19, F(0.72), 0.27))
        b.paint("steel", disc(F(1.08), 0.62, 0.02, 6))
    for s in (1, -1):
        b.write("white", number, 3.35, 2.76, 0.105, side=s)
        b.write("white", "BUDAPEST", 6.2, 2.77, 0.06, side=s)
    b.done()
    inside(k, b, 2.75, L - 0.1, [(0.68, 4.35, 180, True), (-0.68, 4.35, 180, True), (0.68, 5.05, 0, True), (-0.68, 5.05, 0, True), (0.68, 5.95, 180, True), (-0.68, 5.95, 180, True), (0.68, 6.9, 0, True), (-0.82, 7.2, 180, False)],
           [(0.4, 3.0), (-0.4, 3.95), (0.42, 5.5), (-0.42, 6.5), (0.0, 7.6)], [(0.85, 4.35, 180, True), (-0.5, 5.05, 0, True), (0.5, 5.95, 180, True), (-0.85, 5.95, 180, True), (0.85, 6.9, 0, True), (0.2, 3.4, 60, False), (0.0, 7.4, -140, False)])
    if k_:
        with k.nocollide(), k.use("dark"):
            k.box(1.7, 0.85, 0.5, 0, 0.95, 0.62)
            k.box(1.0, 0.25, 0.16, 0, 1.25, 1.12)
        R.partition(k, 2.78, 1.15, 0.35, 2.66, [(-0.4, 1.0, 0.4, 2.3)])
        R.cab(k, b, 2.78, 0.62, 2.64)
        R.driver(k, 0, 2.0, 0.58)
    R.wiper(k, b, (0.5, 1.22), (0.78, 1.95), 0.95)
    if k.lod < 2:
        with k.nocollide(), k.use("black"):                        # cameras in the place of mirrors
            for s in (1, -1):
                if k_:
                    k.sphere(0.115, s * 1.27, 2.62, 2.80, 10, 1.1)
                else:
                    k.box(0.16, 0.2, 0.2, s * 1.27, 2.62, 2.70, bottom=True)
        roof(k, [(2.4, 5.2), (5.4, 7.9)])
    R.bogie(k, 5.0, frame=False)
    joint(k, L - 0.10, L + 0.05)
    p = [b.point(F(x), v)[0] for x, v in ((0.665, 1.045), (0.70, 0.93))]
    k.about["lights"] = {n: [[round(s * q[0], 2), round(q[1] - 0.05, 2), round(q[2], 2)] for s in (-1, 1)] for n, q in zip(("head", "tail"), p)}


def hanging(k):
    look(k, 1.6, 0.0)
    L = 6.86
    b = Body(k, 0.10, L - 0.10, PROFILE)
    b.paint("body", b.all())
    side(k, b, 0, L, [(2.78, 4.08, 2)], [(0.18, 2.64), (4.22, 6.68)], [])
    q = R.side_display(k, b, 4.75, 5.35, 2.36, 2.58, 1.17)
    for s in (1, -1):
        b.write("white", "BUDAPEST", 2.2, 2.77, 0.06, side=s)
    b.done()
    k.about = {"edges": b.roof_edges(3.20), "display": q, "shows": ["side", "side"], "doors": [[3.43, 1.3]]}
    inside(k, b, 0.1, L - 0.1, [(0.68, 0.7, 180, True), (-0.82, 0.7, 180, False), (0.68, 1.6, 0, True), (-0.82, 1.6, 0, False), (0.68, 5.3, 180, True), (-0.82, 5.3, 180, False), (0.68, 6.2, 0, True), (-0.82, 6.2, 0, False)],
           [(0.42, 2.7), (-0.42, 2.7), (0.42, 4.2), (-0.42, 4.2), (0.0, 3.43)],
           [(0.85, 0.7, 180, True), (-0.82, 1.6, 0, True), (0.5, 5.3, 180, True), (-0.82, 6.2, 0, True), (0.5, 3.1, 100, False), (-0.55, 3.8, -40, False), (0.1, 4.7, 180, False)])
    if k.lod < 2:
        roof(k, [(0.5, 3.1), (3.5, 6.4)])
    for a, c in ((-0.05, 0.10), (L - 0.10, L + 0.05)):
        joint(k, a, c)


def bogie(k, pantograph):
    look(k, 1.6, 0.0)
    L = 4.0
    b = Body(k, 0.10, L - 0.10, PROFILE)
    b.paint("body", b.all())
    side(k, b, 0, L, [], [(0.18, 3.82)], [(1.05, 2.95)])
    for s in (1, -1):
        b.write("white", "BUDAPEST", 2.0, 2.77, 0.06, side=s)
    b.done()
    k.about = {"edges": b.roof_edges(3.20), "display": [], "doors": []}
    inside(k, b, 0.1, L - 0.1, [(0.68, 0.75, 180, True), (-0.68, 0.75, 180, True), (0.68, 1.55, 0, True), (-0.68, 1.55, 0, True), (0.68, 2.45, 180, True), (-0.68, 2.45, 180, True), (0.68, 3.25, 0, True), (-0.68, 3.25, 0, True)],
           [(0.42, 2.0), (-0.42, 2.0)], [(0.85, 0.75, 180, True), (-0.5, 1.55, 0, True), (0.5, 2.45, 180, True), (-0.85, 3.25, 0, True)])
    if k.lod < 2 and not pantograph:
        roof(k, [(0.4, 3.6)])
    R.bogie(k, 2.0, frame=False)
    if pantograph:
        R.pantograph_z(k, 1.9, 3.34, way=1)
    for a, c in ((-0.05, 0.10), (L - 0.10, L + 0.05)):
        joint(k, a, c)


PARTS = {"caf_front": lambda k: front(k, 1.6, 0.0), "caf_hanging": hanging, "caf_bogie": lambda k: bogie(k, False), "caf_pan": lambda k: bogie(k, True)}


def after():
    one = lambda m, *a: R.unit("caf_" + m, *a)
    R.finish("caf5", [one("front", False, "head"), one("hanging"), one("pan"), one("hanging", True), one("front", True, "tail")], {})
    R.finish("caf9", [one("front", False, "head"), one("hanging"), one("pan"), one("hanging"), one("bogie"), one("hanging", True), one("pan", True), one("hanging", True), one("front", True, "tail")], {})


if __name__ == "__main__":
    R.main(PARTS, after)
