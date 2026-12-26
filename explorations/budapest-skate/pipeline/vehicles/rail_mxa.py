"""Suburban railway cars LEW MX (1971) and MXA (1975-1983): green with a cream band, three-car units that run in pairs.

Measures: 106.6 x 2.88 x 3.3 m, six cars of 17.55 m (docs/sources/transit.md). Heights of the bands, of the windscreen and of the lamps were taken from the photograph hev_1 (866).
Three double doors on each side of a car follow the count of the Wikipedia article (18 for the train); their places are evenly spaced, a guess, because the photographs show the side only at a flat angle.
MX and MXA look nearly the same from outside, so both use these models.
    python rail_mxa.py [preview <folder>]
"""
import rail_common as R
from rail_common import Body, End, Polygon, box, disc, rr
from rail_csmg import cover, grille

PROFILE = [(0.46, 0.46, 1.40), (0.80, 0.80, 1.43), (1.40, 1.40, 1.44), (2.80, 2.80, 1.42), (3.02, 3.02, 1.38), (3.13, 3.12, 1.28), (3.24, 3.19, 1.08), (4.3, 3.30, 0.0)]
SLOPE = [(0.46, 0.03), (1.06, 0.0), (1.70, 0.02), (2.84, 0.15), (3.02, 0.19), (3.13, 0.28), (3.24, 0.44), (4.3, 0.9)]
PLAN = [(0, 0), (0.5, 0.03), (0.80, 0.09), (0.90, 0.17), (0.95, 0.29), (0.98, 0.47), (1.0, 1.0)]
FLOOR, CEIL, SILL, TOP = 1.06, 2.98, 1.86, 2.78
L = 17.55
DOORS = [(2.62, 3.88), (8.145, 9.405), (13.67, 14.93)]


def look(k, head, tail):
    R.materials(k, "#33695a", "#ddd5ba", seats="#6b3a24", poles="#a9a9a4", inside="#cfc6aa", head=head, tail=tail, extra=[("deck", "#3c4a45", 0.7), ("cover", "#46524e", 0.6), ("flap", "#8f9495", 0.45), ("canvas", "#25221f", 0.95)])


def livery(k, b, windows):
    b.band("body", 0, 9)
    b.band("upper", 1.06, 1.70, level=2)
    b.band("deck", 3.05, 9)
    if k.lod == 0:
        b.band("under", 3.035, 3.05)
    for u0, u1 in DOORS:
        if k.lod == 0:
            b.paint("rubber", box(u0 - 0.02, 0.62, u1 + 0.02, 2.90), 0.03, rim="rubber")
        w = (u1 - u0) / 2
        for i in (0, 1):
            a, z = u0 + i * w + (0.012 if i else 0.0), u0 + (i + 1) * w - (0.0 if i else 0.012)
            if k.lod == 0:
                b.paint("body", box(a, 0.63, z, 2.88), 0.03)
            elif k.lod == 1:
                b.paint("body", box(a, 0.63, z, 1.72))
            b.pane(rr(a + 0.12, 1.80, z - 0.12, 2.74, 0.08, 2 if k.lod == 0 else 1), 0.032, "rubber")
        if k.lod == 0:
            b.paint("steel", box(u0, 0.58, u1, 0.62))
    for u0, u1 in windows:
        R.framed(k, b, u0, u1, SILL, TOP, 0.09, 2.36)
    b.write("dark", "BUDAPEST", 6.0, 2.88, 0.08)


def inside(k, b, y0, y1, people):
    seats = [(s * 0.86, y, yaw, True) for y, yaw in ((4.6, 180), (5.6, 180), (6.6, 180), (7.5, 180), (10.1, 0), (11.1, 0), (12.1, 0), (13.0, 0)) for s in (1, -1)]
    R.furnish(k, b, y0, y1, FLOOR, CEIL, seats, [(s * 0.5, y) for y in (2.5, 4.0, 8.05, 9.5, 13.57, 15.03) for s in (1, -1)], hw=1.36, lift=0.0, bands=[("grey", 1.0, 1.2), ("inside", 1.2, CEIL)], lights=(0.55,), step=2.4, power=14.0)
    R.crowd(k, FLOOR, people, 0.0)


PEOPLE = [(1.05, 4.6, 180, True), (-0.65, 5.6, 180, True), (1.05, 6.6, 180, True), (-1.05, 7.5, 180, True), (0.7, 10.1, 0, True), (-1.05, 11.1, 0, True), (1.05, 12.1, 0, True), (0.3, 8.7, 90, False), (-0.6, 3.3, 200, False), (0.5, 14.3, 30, False)]
WINDOWS = [(4.22, 5.42), (5.54, 6.74), (6.86, 7.98), (9.57, 10.69), (10.81, 12.01), (12.13, 13.33), (15.24, 16.64)]


def cab(k, number, head, tail):
    look(k, head, tail)
    k0 = k.lod == 0
    b = Body(k, 0, L, PROFILE, End(0.80, SLOPE, PLAN, 1.44))
    F, c = b.fu, b.u0
    livery(k, b, WINDOWS)
    s0 = F(1.37)
    b.pane(rr(s0 + 0.05, 1.82, s0 + 0.62, 2.72, 0.08, 3 if k0 else 1), 0.014, "rubber", frame=0.02)
    if k0:
        b.paint("rubber", box(s0 + 0.78, 0.72, s0 + 1.42, 2.84).difference(box(s0 + 0.79, 0.73, s0 + 1.41, 2.83)))
    b.pane(rr(s0 + 0.88, 1.84, s0 + 1.32, 2.70, 0.08, 3 if k0 else 1), 0.014, "rubber", frame=0.012)
    b.pane(rr(c - 1, 1.85, F(1.17), 2.86, 0.14, 4 if k0 else 1), 0.02, "black", frame=0.045, frame_mat="black")
    if k0:
        b.paint("black", box(F(0.64), 1.86, F(0.68), 2.85), 0.008)
        b.paint("flap", box(c - 1, 2.36, F(0.36), 2.38), 0.004)
        b.paint("flap", box(F(0.35), 2.38, F(0.37), 2.85), 0.004)
    about = {"edges": b.roof_edges(3.13), "display": [b.display(0.47, 2.935, 3.045, 0.02)], "doors": [[round((p + q) / 2, 2), round(q - p, 2)] for p, q in DOORS], "shows": ["destination"]}
    for x, m in ((0.86, "headlight"), (1.13, "taillight")):
        if k0:
            b.paint("steel", disc(F(x), 1.38, 0.115, 16), -0.015, rim="steel")
            b.paint("dark", disc(F(x), 1.38, 0.095, 14), -0.005, rim="steel")
        b.paint(m, disc(F(x), 1.38, 0.088, 14 if k0 else 6), -0.012 if k0 else 0, level=1)
    b.write_front("body", number, 1.12, 0.14)
    if k0:                                                         # winged wheel, drawn freely in place of the emblem
        for s in (1, -1):
            b.paint("body", Polygon([(c - 0.01, 1.40), (F(0.40), 1.50), (F(0.36), 1.44), (F(0.30), 1.42), (F(0.26), 1.39), (F(0.18), 1.37), (F(0.05), 1.335), (c - 0.01, 1.335)]), side=s)
        b.paint("body", disc(c, 1.52, 0.055, 14).difference(disc(c, 1.52, 0.035, 12)))
        b.paint("body", box(c - 1, 1.30, F(0.02), 1.47))
    b.paint("under", Polygon([(c - 1, 0.0), (F(0.60), 0.0), (F(0.60), 0.76), (F(0.32), 0.80), (F(0.30), 0.86), (c - 1, 0.86)]), 0.16 if k0 else 0, rim="under", level=1)
    b.done()
    k.about = about
    inside(k, b, 1.55, L - 0.05, PEOPLE)
    if k0:
        with k.nocollide(), k.use("dark"):
            k.box(2.3, 0.45, 0.45, 0, 0.44, 1.22)
        R.partition(k, 1.53, 1.36, FLOOR, 3.0, [(-1.1, 1.85, -0.45, 2.7), (0.45, 1.85, 1.1, 2.7)], "inside")
        R.cab(k, b, 1.53, FLOOR - 0.02, 2.90, "inside")
        R.driver(k, -0.1, 0.95, FLOOR - 0.02)
    R.wiper(k, b, (0.05, 1.84), (0.45, 2.22), 0.6)
    R.mirror(k, (1.40, 0.42, 2.70), (1.60, 0.30, 2.62), 0.18, 0.40, 0.09, "black")
    # roof: box with sloping sides at the front, pantograph behind it, resistors
    cover(k, 0.85, 2.0, 0.46, 0.24, 3.24, "cover", 0.62, 2.0)
    cover(k, 6.4, 9.0, 0.62, 0.22, 3.20, "cover", 0.85, 1.3)
    cover(k, 9.6, 12.2, 0.62, 0.22, 3.20, "cover", 0.85, 1.3)
    R.pantograph_x(k, 4.0, 3.26, half=0.92, arm="dark")
    under(k)
    if k.lod < 2:
        with k.nocollide():
            with k.use("dark"):
                k.beam((0, 0.2, 0.62), (0, 0.9, 0.62), 0.2, 0.2)
    R.coupler(k, 0.42, 0.56)
    y = b.point(F(0.86), 1.38)[0]
    k.about["lights"] = {"head": [[s * 0.86, round(y[1] - 0.05, 2), 1.38] for s in (-1, 1)], "tail": [[s * 1.13, round(y[1] - 0.03, 2), 1.38] for s in (-1, 1)]}


def under(k):
    for y in (3.88, 13.68):
        R.bogie(k, y, base=2.3, out=1.0, r=0.45)
    if k.lod < 2:
        with k.nocollide(), k.use("under"):
            for y, w in ((7.2, 1.6), (9.2, 1.2), (10.7, 0.8)):
                k.box(2.3, w, 0.42, 0, y, 0.24, bottom=True)
            k.beam((0, L - 0.4, 0.62), (0, L + 0.26, 0.62), 0.2, 0.2)


def middle(k):
    look(k, 0.0, 0.0)
    b = Body(k, 0, L, PROFILE)
    livery(k, b, [(0.91, 2.31)] + WINDOWS)
    b.done()
    k.about = {"edges": b.roof_edges(3.13), "display": [], "doors": [[round((p + q) / 2, 2), round(q - p, 2)] for p, q in DOORS]}
    inside(k, b, 0.05, L - 0.05, PEOPLE)
    for y in (3.0, 7.5, 12.0):
        cover(k, y, y + 2.4, 0.5, 0.16, 3.20, "cover", 0.85, 1.3)
    under(k)


PARTS = {"mxa_front": lambda k: cab(k, "866", 1.6, 0.0), "mxa_mid": middle}


def after():
    one = lambda p, *a: R.unit(f"mxa_{p}", *a)
    for t in ("mxa", "mx"):
        R.finish(t, [one("front", False, "head"), one("mid"), one("front", True, "off"), one("front", False, "off"), one("mid"), one("front", True, "tail")], {})


if __name__ == "__main__":
    R.main(PARTS, after)
