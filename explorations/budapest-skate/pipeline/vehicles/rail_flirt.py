"""Electric trains of the big stations: Stadler FLIRT (MAV class 415, 74 m, low) and KISS (class 815, 156 m, double deck). They stand at the platforms.

Measures: FLIRT 74.08 x 2.88 x 4.28 m, four bodies on shared bogies; KISS 155.88 x 2.80 x 4.60 m, six bodies (docs/sources/transit.md).
The noses, the blue field with its round front end, the yellow doors and the black window bands were read from the photographs train_1 (FLIRT) and train_2 to train_4 (KISS).
Places of the windows of the bodies in the middle are evenly spaced, a guess.
    python rail_flirt.py [preview <folder>]
"""
import numpy as np

import rail_common as R
from rail_common import Body, End, Polygon, box, disc, rr
from rail_csmg import cover

BLUE_LOW, BLUE_HIGH = 1.06, 2.86


def look(k, head, tail, kiss):
    R.materials(k, "#1a57a8" if not kiss else "#1b45b0", "#dcdcd8", seats="#27406e", poles="#c9b21a", inside="#cfcfca", head=head, tail=tail,
                extra=[("yellow", "#e3b900", 0.35), ("cover", "#7d8386", 0.55), ("skirt", "#6b7378", 0.5), ("flap", "#c4c5c1", 0.45), ("shell", "#6f7a80", 0.4)])


def lens(u0, u1, v0, v1, round_front):
    """The blue field: its front end is round (FLIRT) or slanting (KISS)."""
    if not round_front:
        return box(u0, v0, u1, v1)
    t = np.linspace(0, np.pi / 2, 8)
    top = [(u0 + 3.0 * (1 - np.sin(a)), v0 + (v1 - v0) * (np.cos(a)) ** 0.8) for a in t[::-1]]
    return Polygon([(u0 + 0.25, v0)] + top + [(u1, v1), (u1, v0)])


def yellow_door(k, b, u0, u1, v0, v1):
    b.door(u0, u1, v0, v1, "yellow", 2, (0.13, v0 + 0.72, v1 - 0.16), 0.03 if k.lod == 0 else 0, r=0.05)


def doors_info(doors):
    return [[round((p + q) / 2, 2), round(q - p, 2)] for p, q in doors]


# ---- FLIRT ----

F_PROFILE = [(0.42, 0.42, 1.30), (0.80, 0.80, 1.40), (1.40, 1.40, 1.44), (2.40, 2.40, 1.43), (3.00, 3.00, 1.36), (3.32, 3.32, 1.24), (3.62, 3.58, 1.02), (3.80, 3.70, 0.84), (4.7, 3.80, 0.0)]
F_SLOPE = [(0.42, 0.55), (0.80, 0.22), (1.10, 0.05), (1.35, 0.0), (1.60, 0.10), (1.90, 0.38), (2.60, 1.20), (3.20, 1.98), (3.62, 2.75), (3.80, 3.2), (4.7, 4.1)]
F_PLAN = [(0, 0), (0.35, 0.015), (0.60, 0.06), (0.76, 0.14), (0.87, 0.27), (0.94, 0.44), (0.98, 0.68), (1.0, 1.0)]


def flirt_livery(k, b, u0, u1, door, windows, round_front):
    b.band("upper", 0, 3.30)
    b.band("skirt", 0, 0.78)
    b.band("roof", 3.30, 9)
    if k.lod == 0:
        b.band("under", 3.29, 3.30)
    b.paint("body", lens(u0, u1, BLUE_LOW, BLUE_HIGH, round_front), level=2)
    first, last = windows[0][0] - 0.12, windows[-1][1] + 0.12
    b.paint("black", rr(first, 1.62, last, 2.66, 0.08, 2 if k.lod == 0 else 1), level=1)
    for a, z in windows:
        b.pane(rr(a, 1.70, z, 2.58, 0.07, 2 if k.lod == 0 else 1), 0.008, "black")
    yellow_door(k, b, *door, 0.62, 2.74)


def low_floor(k, b, y0, y1, seats, people, floor=0.92, ceil=2.76):
    R.furnish(k, b, y0, y1, floor, ceil, seats, [], hw=1.34, lift=0.0, bars=0, bands=[("inside", floor - 0.02, ceil)], lights=(0.5,), step=2.6, power=15.0)
    R.crowd(k, floor, people, 0.0)


def flirt_front(k, head, tail):
    look(k, head, tail, False)
    L, k0 = 21.66, k.lod == 0
    b = Body(k, 0, L - 0.35, F_PROFILE, End(4.4, F_SLOPE, F_PLAN, 1.44))
    F, c = b.fu, b.u0
    door = (9.3, 10.6)
    flirt_livery(k, b, 6.2, L + 1, door, [(7.3, 8.1), (8.2, 9.0)] + [(11.0 + i * 1.72, 12.6 + i * 1.72) for i in range(6)], True)
    # face: grey mask round the windscreen, black side windows of the cab, lamps
    b.paint("shell", Polygon([(c - 1, 1.62), (F(1.0), 1.62), (F(1.26), 1.95), (F(1.33), 2.6), (F(1.36), 3.2), (4.6, 3.75), (4.6, 5), (c - 1, 5)]), level=2)
    b.paint("black", Polygon([(c - 1, 1.92), (F(0.98), 1.92), (F(1.06), 2.02), (F(1.16), 3.0), (F(1.12), 3.10), (c - 1, 3.10)]), level=2)
    b.pane(Polygon([(c - 1, 2.0), (F(0.90), 2.0), (F(0.97), 2.10), (F(1.06), 2.94), (c - 1, 2.94)]), 0.004, "black")
    about = {"edges": b.roof_edges(3.62), "display": [b.display(0.60, 3.18, 3.36, 0.05)], "doors": doors_info([door]), "shows": ["destination"]}
    side = Polygon([(3.15, 1.78), (5.35, 1.78), (5.35, 2.92), (4.4, 2.92), (3.75, 2.55), (3.25, 2.0)])
    b.paint("black", side.buffer(0.05, join_style="mitre"), level=1)
    b.pane(side.intersection(box(0, 0, 4.55, 9)), 0.006, "black")
    b.pane(box(4.66, 1.86, 5.25, 2.84), 0.006, "black")
    lamp = Polygon([(F(0.66), 1.40), (F(1.02), 1.46), (F(1.22), 1.62), (F(1.20), 1.70), (F(0.96), 1.66), (F(0.68), 1.56)])
    b.paint("black", lamp, 0.02 if k0 else 0, rim="black", level=1)
    b.paint("headlight", disc(F(0.84), 1.525, 0.052, 10 if k0 else 5), 0.0, level=1)
    b.paint("taillight", disc(F(1.02), 1.575, 0.050, 10 if k0 else 5), 0.0, level=1)
    b.write_front("white", "415 067", 1.70, 0.11)
    b.write("dark", "BUDAPEST", 5.9, 0.95, 0.08)
    if k0:
        for u in (4.95, 12.0, 17.0):
            b.paint("under", box(u, 0.80, u + 0.006, 3.28))
    b.done()
    k.about = about
    low_floor(k, b, 6.0, L - 0.35, [(s * 0.80, 11.6 + i * 1.72, 180 * (i % 2), True) for i in range(6) for s in (1, -1)] + [(s * 0.8, 7.7, 180, True) for s in (1, -1)],
              [(1.0, 11.6, 0, True), (-0.6, 13.3, 180, True), (-1.0, 15.0, 0, True), (0.6, 16.8, 180, True), (1.0, 18.5, 0, True), (-1.0, 20.2, 180, True), (0.3, 9.9, 90, False)])
    if k0:
        R.cab(k, b, 5.6, 1.20, 2.96)
        R.partition(k, 5.6, 1.34, 1.2, 3.0, [], "inside")
        with k.nocollide(), k.use("dark"):
            k.box(2.0, 0.7, 0.5, 0, 2.2, 1.35)
        R.driver(k, 0.0, 3.2, 1.25)
    roof(k, 4.6, L - 0.5, 3.68)
    R.bogie(k, 6.29, base=2.6, out=1.0, r=0.43)
    buffers(k, 0.0)
    R.bellows(k, L - 0.35, L + 0.05, F_PROFILE, 0.06, 0.09, "rubber")
    y = b.point(F(0.84), 1.525)[0]
    k.about["lights"] = {"head": [[s * 0.84, round(y[1] - 0.05, 2), 1.53] for s in (-1, 1)], "tail": [[s * 1.02, round(y[1], 2), 1.58] for s in (-1, 1)]}


def roof(k, y0, y1, z):
    """Low boxes along the middle of the roof."""
    n = max(1, round((y1 - y0) / 4.5))
    for i in range(n):
        a = y0 + (y1 - y0) * i / n
        cover(k, a + 0.1, a + (y1 - y0) / n - 0.1, 0.86, 0.36, z, "cover", 0.80, 2.2)


def buffers(k, y):
    if k.lod == 2:
        return
    k0 = k.lod == 0
    with k.nocollide():
        with k.use("dark"):
            for s in (1, -1):
                k.beam((s * 0.87, y + 0.5, 1.04), (s * 0.87, y - 0.12, 1.04), 0.30, 0.22)
                with k.at(s * 0.87, y - 0.12, 1.04, pitch=90):
                    k.cylinder(0.24, 0.05, n=14 if k0 else 6)
            k.beam((0, y + 0.6, 0.98), (0, y - 0.25, 0.98), 0.26, 0.26)
        with k.use("under"):
            k.frustum(Polygon([(-1.05, y + 0.50), (-0.5, y + 0.38), (0.5, y + 0.38), (1.05, y + 0.50), (1.15, y + 1.3), (-1.15, y + 1.3)]), 0.50, 1.03, 0.14)


def flirt_mid(k, pantograph):
    look(k, 0.0, 0.0, False)
    L = 15.38
    b = Body(k, 0.35, L - 0.35, F_PROFILE)
    door = (7.04, 8.34)
    flirt_livery(k, b, -1, L + 1, door, [(0.95 + i * 1.47, 2.32 + i * 1.47) for i in range(4)] + [(8.72 + i * 1.47, 10.09 + i * 1.47) for i in range(4)], False)
    b.done()
    k.about = {"edges": b.roof_edges(3.62), "display": [], "doors": doors_info([door])}
    low_floor(k, b, 0.35, L - 0.35, [(s * 0.80, y, 180 * (i % 2), True) for i, y in enumerate((1.6, 3.1, 4.6, 6.0, 9.4, 10.9, 12.4, 13.9)) for s in (1, -1)],
              [(1.0, 1.6, 0, True), (-0.6, 3.1, 180, True), (0.6, 6.0, 180, True), (-1.0, 9.4, 0, True), (1.0, 12.4, 0, True), (-0.6, 13.9, 180, True), (-0.3, 7.6, 70, False)])
    if pantograph:
        R.pantograph_z(k, 3.2, 3.74, top=5.9, way=1, arm="dark")
        roof(k, 5.6, L - 0.5, 3.68)
    else:
        roof(k, 0.5, L - 0.5, 3.68)
    R.bogie(k, 0.0, base=2.7, out=1.0, r=0.40)
    if k.lod < 2:
        R.bogie(k, L, base=2.7, out=1.0, r=0.40) if not pantograph else None
    for a, c in ((-0.05, 0.35), (L - 0.35, L + 0.05)):
        R.bellows(k, a, c, F_PROFILE, 0.08, 0.09, "rubber")


# ---- KISS ----

K_PROFILE = [(0.30, 0.30, 1.28), (0.70, 0.70, 1.37), (1.20, 1.20, 1.40), (2.80, 2.80, 1.40), (3.50, 3.50, 1.34), (4.00, 4.00, 1.16), (4.30, 4.24, 0.92), (4.50, 4.36, 0.70), (5.3, 4.46, 0.0)]
K_SLOPE = [(0.30, 0.55), (0.70, 0.20), (1.05, 0.0), (1.45, 0.02), (1.75, 0.22), (2.10, 0.52), (3.00, 1.30), (3.70, 2.10), (4.10, 2.75), (4.30, 3.2), (4.50, 3.8), (5.3, 4.9)]


def kiss_livery(k, b, u0, u1, doors, low, high, slanted):
    b.band("upper", 0, 4.02)
    b.band("skirt", 0, 0.66)
    b.band("roof", 4.02, 9)
    b.paint("body", lens(u0, u1, 0.98, 2.72, slanted), level=2)
    for a, z in low:
        b.paint("black", rr(a - 0.08, 1.06, z + 0.08, 1.96, 0.08, 2 if k.lod == 0 else 1), level=1)
    for a, z in low:
        n = max(1, round((z - a) / 1.7))
        for i in range(n):
            b.pane(rr(a + (z - a) * i / n + 0.03, 1.12, a + (z - a) * (i + 1) / n - 0.03, 1.90, 0.05, 1), 0.006, "black")
    for a, z in high:
        b.paint("black", rr(a - 0.15, 2.94, z + 0.15, 3.74, 0.30, 4 if k.lod == 0 else 1), level=1)
        n = max(1, round((z - a) / 1.7))
        for i in range(n):
            b.pane(rr(a + (z - a) * i / n + 0.03, 3.02, a + (z - a) * (i + 1) / n - 0.03, 3.66, 0.05, 1), 0.006, "black")
    for d in doors:
        b.paint("black", box(d[0] - 0.5, 1.96, d[1] + 0.5, 2.62), level=1)
        yellow_door(k, b, *d, 0.56, 2.66)
    if k.lod == 0:
        b.band("under", 4.01, 4.02)


def decks(k, b, y0, y1, seats, empty=()):
    """Two floors. Seats where the windows are."""
    for floor, ceil, hw in ((0.60, 2.40, 1.30), (2.52, 4.10, 1.10)):
        R.furnish(k, b, y0, y1, floor, ceil, [(s * 0.78, y, 180 * (i % 2), True) for i, y in enumerate(seats) for s in (1, -1)], [], hw=hw, lift=0.0, bars=0, bands=[("inside", floor - 0.02, ceil)], lights=(0.45,), step=3.4, power=16.0)
        R.crowd(k, floor, [((1, -1)[i % 2] * (0.98, 0.58)[i % 3 % 2], y, 180 * (i % 2), True) for i, y in enumerate(seats) if i % 3 != 2], 0.0)


def kiss_front(k, head, tail):
    look(k, head, tail, True)
    L, k0 = 26.34, k.lod == 0
    b = Body(k, 0, L - 0.28, K_PROFILE, End(5.0, K_SLOPE, F_PLAN, 1.40))
    F, c = b.fu, b.u0
    doors = [(10.2, 11.5), (18.9, 20.2)]
    kiss_livery(k, b, 7.4, L + 1, doors, [(12.2, 18.2)], [(10.6, 20.6)], True)
    b.paint("black", Polygon([(c - 1, 1.96), (F(0.55), 2.02), (F(0.98), 2.30), (F(1.10), 2.7), (F(1.02), 3.6), (F(0.90), 4.02), (c - 1, 4.02)]), level=2)
    b.paint("body", Polygon([(c - 1, 1.70), (F(0.50), 1.76), (F(1.02), 2.06), (F(1.10), 2.55), (F(1.02), 2.34), (F(0.55), 2.06), (c - 1, 2.0)]), level=1)
    b.pane(Polygon([(c - 1, 2.08), (F(0.52), 2.12), (F(0.90), 2.36), (F(1.0), 2.72), (F(0.94), 3.42), (c - 1, 3.42)]), 0.004, "black")
    about = {"edges": b.roof_edges(4.30), "display": [b.display(0.55, 3.52, 3.72, 0.05)], "doors": doors_info(doors), "shows": ["destination"]}
    side = Polygon([(3.5, 1.96), (6.1, 1.96), (6.1, 2.86), (4.5, 2.86), (3.9, 2.62)])
    b.paint("black", side.buffer(0.04, join_style="mitre"), level=1)
    b.pane(side.intersection(box(0, 0, 5.1, 9)), 0.006, "black")
    b.pane(box(5.22, 2.0, 6.05, 2.82), 0.006, "black")
    b.paint("black", Polygon([(F(0.62), 1.32), (F(1.10), 1.42), (F(1.12), 1.58), (F(0.64), 1.50)]), 0.02 if k0 else 0, rim="black", level=1)
    b.paint("headlight", rr(F(0.68), 1.375, F(0.86), 1.475, 0.03, 2 if k0 else 1), 0.0, level=1)
    b.paint("taillight", rr(F(0.90), 1.42, F(1.05), 1.51, 0.03, 2 if k0 else 1), 0.0, level=1)
    if k0:
        b.paint("flap", box(7.0, 0.9, 7.9, 2.6).difference(box(7.02, 0.92, 7.88, 2.58)))
        b.paint("under", box(6.6, 0.68, 6.606, 4.0))
    b.write_front("dark", "815 002", 1.56, 0.10)
    b.done()
    k.about = about
    decks(k, b, 9.2, L - 0.3, [12.6 + i * 1.7 for i in range(4)])
    if k0:
        R.cab(k, b, 6.4, 1.30, 3.44)
        R.partition(k, 6.4, 1.30, 1.3, 3.5, [], "inside")
        with k.nocollide(), k.use("dark"):
            k.box(1.9, 0.7, 0.55, 0, 2.5, 1.45)
        R.driver(k, 0.0, 3.6, 1.35)
    roof_k(k, 5.4, L - 0.6)
    for y, base in ((5.3, 2.5), (23.14, 2.5)):
        R.bogie(k, y, base=base, out=1.0, r=0.46)
    buffers(k, 0.0)
    R.bellows(k, L - 0.28, L + 0.05, K_PROFILE, 0.10, 0.09, "rubber")
    y = b.point(F(0.77), 1.42)[0]
    k.about["lights"] = {"head": [[s * 0.77, round(y[1] - 0.05, 2), 1.42] for s in (-1, 1)], "tail": [[s * 0.97, round(y[1], 2), 1.46] for s in (-1, 1)]}


def roof_k(k, y0, y1):
    n = max(1, round((y1 - y0) / 5))
    for i in range(n):
        a = y0 + (y1 - y0) * i / n
        cover(k, a + 0.15, a + (y1 - y0) / n - 0.15, 0.74, 0.14, 4.36, "cover", 0.9, 2.4)


def kiss_mid(k, pantograph):
    look(k, 0.0, 0.0, True)
    L = 25.8
    b = Body(k, 0.28, L - 0.28, K_PROFILE)
    doors = [(6.0, 7.3), (18.5, 19.8)]
    kiss_livery(k, b, -1, L + 1, doors, [(7.9, 17.9)], [(6.2, 19.6)], False)
    b.done()
    k.about = {"edges": b.roof_edges(4.30), "display": [], "doors": doors_info(doors)}
    decks(k, b, 5.5, 20.3, [8.6 + i * 1.7 for i in range(6)])
    if pantograph:
        R.pantograph_z(k, 2.6, 4.42, top=5.9, way=1, arm="dark")
    roof_k(k, 4.6 if pantograph else 0.6, L - 0.6)
    for y in (3.2, 22.6):
        R.bogie(k, y, base=2.5, out=1.0, r=0.43)
    for a, c in ((-0.05, 0.28), (L - 0.28, L + 0.05)):
        R.bellows(k, a, c, K_PROFILE, 0.12, 0.09, "rubber")


PARTS = {"flirt_front": lambda k: flirt_front(k, 1.6, 0.0), "flirt_mid": lambda k: flirt_mid(k, False), "flirt_pan": lambda k: flirt_mid(k, True),
         "kiss_front": lambda k: kiss_front(k, 1.6, 0.0), "kiss_mid": lambda k: kiss_mid(k, False), "kiss_pan": lambda k: kiss_mid(k, True)}


def after():
    R.finish("flirt", [R.unit("flirt_front", lamps="head"), R.unit("flirt_pan"), R.unit("flirt_mid"), R.unit("flirt_front", True, "tail")], {})
    R.finish("kiss", [R.unit("kiss_front", lamps="head"), R.unit("kiss_pan"), R.unit("kiss_mid"), R.unit("kiss_mid", True), R.unit("kiss_pan", True), R.unit("kiss_front", True, "tail")], {})


if __name__ == "__main__":
    R.main(PARTS, after)
