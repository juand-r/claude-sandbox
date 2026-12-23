"""Duewag TW 6000, the second-hand articulated trams from Hannover, all yellow: 28.28 m, three bodies; lines 24, 28, 37, 51, 52, 62, 69.

Measures: length 28.28 m, width 2.40 m, height 3.31 m, five doors on each side (hu.wikipedia.org/wiki/Duewag_TW_6000, version 29534202).
Doors, windows and the face were read from the photographs tw6000_4 (1562) and tw6000_5 (1511). The first bogie is drawn where they show it.
    python rail_tw6000.py [preview <folder>]
"""
import rail_common as R
from rail_common import Body, End, Polygon, box, disc, rr
from rail_csmg import cover, grille

PROFILE = [(0.40, 0.40, 1.15), (0.80, 0.80, 1.19), (1.35, 1.35, 1.20), (2.30, 2.30, 1.185), (2.78, 2.78, 1.15), (2.90, 2.90, 1.12), (2.99, 2.98, 1.03), (3.10, 3.02, 0.88), (4.0, 3.06, 0.0)]
SLOPE = [(0.40, 0.22), (0.72, 0.10), (0.84, 0.03), (1.10, 0.0), (1.45, 0.03), (2.60, 0.22), (2.86, 0.27), (2.99, 0.36), (3.10, 0.50), (4.0, 0.9)]
PLAN = [(0, 0), (0.45, 0.02), (0.70, 0.05), (0.775, 0.085), (0.82, 0.15), (0.845, 0.23), (1.0, 1.0)]
FLOOR, CEIL = 0.94, 2.82
SILL, TOP = 1.45, 2.50


def look(k, head, tail):
    R.materials(k, "#e59d10", seats="#7b2d2a", poles="#c9a21a", inside="#cfccc2", head=head, tail=tail, extra=[("line", "#7a2f25", 0.5), ("cover", "#8f9495", 0.5), ("flap", "#c4c5c1", 0.45), ("canvas", "#25221f", 0.95)])


def door(k, b, u0, u1):
    R.folding_door(k, b, u0, u1, 0.46, 2.66, "body", "body", 1.0, [(1.12, 2.50)], 2, 0.13)
    if k.lod == 0:
        b.paint("under", box(u0 - 0.02, 0.86, u1 + 0.02, 0.872))
        for u in (u0 - 0.10, u1 + 0.10):
            b.paint("blinker", disc(u, 1.35, 0.028, 8))


def livery(k, b):
    b.band("body", 0, 2.99)
    b.band("roof", 2.99, 9)
    b.band("dark", 0, 0.42, level=1)
    if k.lod == 0:
        b.band("under", 2.86, 2.872)
        b.band("under", 0.80, 0.808)


def inside(k, b, y0, y1, seats, poles, people):
    R.furnish(k, b, y0, y1, FLOOR, CEIL, seats, poles, hw=1.12, lift=0.0, bands=[("grey", 0.90, 1.1), ("inside", 1.1, CEIL)], lights=(0.45,))
    R.crowd(k, FLOOR, people, 0.0)


def front(k):
    look(k, 1.6, 0.0)
    L, k0, number = 10.94, k.lod == 0, "1562"
    b = Body(k, 0, L - 0.16, PROFILE, End(1.70, SLOPE, PLAN, 1.20))
    F, c = b.fu, b.u0
    livery(k, b)
    s0, s1 = F(1.02), 1.66
    b.pane(rr(s0, 1.36, s1, 2.58, (0.12, 0.08, 0.08, 0.2), 3 if k0 else 1), 0.014, "rubber", frame=0.035)
    if k0:
        b.paint("grey", box(s0 + 0.02, 1.88, s1, 1.905), 0.006)
    doors, panes = [(1.98, 3.30), (6.62, 7.94)], [(3.62, 4.84), (5.06, 6.28), (8.34, 9.60)]
    for d in doors:
        door(k, b, *d)
    for w in panes:
        R.framed(k, b, *w, SILL, TOP, 0.10, 2.10)
    shield = Polygon([(c - 1, 1.38), (F(0.76), 1.38), (F(0.86), 1.42), (F(0.89), 1.52), (F(0.87), 2.68), (F(0.83), 2.76), (F(0.74), 2.80), (c - 1, 2.80)])
    b.paint("black", shield)
    b.pane(Polygon([(c - 1, 1.44), (F(0.76), 1.44), (F(0.82), 1.52), (F(0.81), 2.48), (c - 1, 2.48)]), 0.006, "black")
    about = {"edges": b.roof_edges(2.99), "display": [b.display(0.70, 2.52, 2.74, 0.06)], "doors": [[round((p + q) / 2, 2), round(q - p, 2)] for p, q in doors]}
    b.paint("under", rr(F(0.52), 0.99, F(0.88), 1.17, 0.03, 2), 0.02 if k0 else 0, rim="under", level=1)
    b.paint("headlight", disc(F(0.79), 1.08, 0.065, 12 if k0 else 5), 0.01, level=1)
    b.paint("taillight", disc(F(0.62), 1.08, 0.055, 12 if k0 else 5), 0.01, level=1)
    if k0:
        b.paint("blinker", disc(F(0.96), 1.08, 0.04, 8), -0.01)
        b.paint("under", box(c - 1, 0.88, F(1.1), 0.888))
    b.write_front("line", number, 1.05, 0.10)
    b.write("white", "BUDAPEST", F(0.42), 1.26, 0.06, side=-1)
    b.write("dark", number, 5.0, 2.70, 0.09)
    b.write("white", "BUDAPEST", 8.9, 2.70, 0.06)
    b.paint("dark", box(c - 1, 0.0, F(0.86), 0.80), 0.14 if k0 else 0, rim="dark", level=1)
    b.done()
    k.about = about
    inside(k, b, 1.75, L - 0.16, [(0.68, 3.9, 180, True), (-0.84, 3.9, 180, False), (0.68, 4.8, 180, True), (-0.84, 4.8, 180, False), (0.68, 5.7, 180, True), (-0.84, 5.7, 180, False), (0.68, 8.6, 0, True), (-0.84, 8.6, 0, False), (0.68, 9.5, 0, True), (-0.84, 9.5, 0, False)],
           [(0.45, 2.05), (-0.45, 3.4), (0.45, 6.4), (-0.45, 6.4), (0.45, 8.1), (-0.45, 8.1)],
           [(0.86, 3.9, 180, True), (-0.84, 4.8, 180, True), (0.5, 5.7, 180, True), (-0.84, 8.6, 0, True), (0.86, 9.5, 0, True), (0.3, 7.2, 90, False), (-0.6, 7.5, 200, False)])
    if k0:
        with k.nocollide(), k.use("dark"):
            k.box(1.6, 0.5, 0.42, 0, 0.55, 0.95)
        R.partition(k, 1.76, 1.12, FLOOR, 2.8, [(-0.9, 1.7, -0.42, 2.55), (-0.36, 1.05, 0.36, 2.55), (0.42, 1.7, 0.9, 2.55)], "inside")
        R.cab(k, b, 1.76, FLOOR - 0.02, 2.66)
        R.driver(k, 0.05, 1.18, FLOOR - 0.05)
    R.wiper(k, b, (0.1, 1.42), (-0.42, 1.95), 0.8)
    R.mirror(k, (1.02, 0.85, 2.45), (1.36, 0.62, 2.30), 0.18, 0.36, 0.09, "rubber")
    cover(k, 2.6, 5.9, 0.62, 0.16, 3.01, "cover", 0.85, 1.6)
    cover(k, 7.2, 9.9, 0.62, 0.16, 3.01, "cover", 0.85, 1.6)
    if k.lod < 2:
        with k.nocollide():
            with k.use("dark"):
                k.beam((0, 0.7, 0.52), (0, 0.02, 0.52), 0.16, 0.16)
    R.coupler(k, 0.32, 0.5)
    R.bogie(k, 4.3, base=1.8, out=0.84)
    R.bellows(k, L - 0.16, L + 0.05, PROFILE, 0.035, 0.06, "rubber")
    y = b.point(F(0.79), 1.08)[0]
    k.about["lights"] = {"head": [[round(s * y[0], 2), round(y[1] - 0.05, 2), 1.08] for s in (-1, 1)], "tail": [[round(s * 0.62, 2), round(y[1] - 0.08, 2), 1.08] for s in (-1, 1)]}


def middle(k):
    look(k, 1.6, 0.0)
    L = 6.4
    b = Body(k, 0.16, L - 0.16, PROFILE)
    livery(k, b)
    for w in ((0.62, 1.84), (4.56, 5.78)):
        R.framed(k, b, *w, SILL, TOP, 0.10, 2.10)
    door(k, b, 2.54, 3.86)
    b.write("white", "BUDAPEST", 2.0, 2.70, 0.06)
    b.done()
    k.about = {"edges": b.roof_edges(2.99), "display": [], "doors": [[3.2, 1.32]]}
    inside(k, b, 0.16, L - 0.16, [(0.68, 1.0, 180, True), (-0.84, 1.0, 180, False), (0.68, 1.9, 180, True), (-0.84, 1.9, 180, False), (0.68, 4.6, 0, True), (-0.84, 4.6, 0, False), (0.68, 5.5, 0, True), (-0.84, 5.5, 0, False)],
           [(0.45, 2.4), (-0.45, 2.4), (0.45, 4.0), (-0.45, 4.0)], [(0.86, 1.0, 180, True), (-0.84, 1.9, 180, True), (0.5, 4.6, 0, True), (-0.84, 5.5, 0, True), (0.2, 3.1, 70, False)])
    R.pantograph_x(k, 1.3, 3.06, half=0.95)                        # close to the first joint, as in the photographs
    cover(k, 2.7, 5.7, 0.62, 0.16, 3.01, "cover", 0.85, 1.6)
    for y in (0.0, L):
        R.bogie(k, y, base=1.8, out=0.84)
    for a, c in ((-0.05, 0.16), (L - 0.16, L + 0.05)):
        R.bellows(k, a, c, PROFILE, 0.055, 0.06, "rubber")


PARTS = {"tw6000_front": front, "tw6000_mid": middle}


def after():
    R.finish("tw6000", [R.unit("tw6000_front", lamps="head"), R.unit("tw6000_mid"), R.unit("tw6000_front", True, "tail")], {})


if __name__ == "__main__":
    R.main(PARTS, after)
