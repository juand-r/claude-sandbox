"""CKD Tatra T5C5 (T5C5K2), the most common tram of Budapest: single cars of 14.7 m that run in twos and threes; 322 built 1978-1984.

Measures: length of a car 14.70 m, width 2.50 m, height 3.14 m, three doors on each side, bogies 6.7 m apart (hu.wikipedia.org/wiki/Tatra_T5C5, version 29569332).
Doors, windows and colours were read from the photographs t5c5_2, t5c5_4 and t5c5_5: the driver's cab is at one end only, the other end is a plain rounded end with a window.
    python rail_t5c5.py [preview <folder>]
"""
import rail_common as R
from rail_common import Body, End, Polygon, box, disc, rr
from rail_csmg import cover

PROFILE = [(0.32, 0.32, 1.20), (0.60, 0.60, 1.235), (1.30, 1.30, 1.25), (2.10, 2.10, 1.245), (2.62, 2.62, 1.225), (2.74, 2.74, 1.18), (2.84, 2.82, 1.09), (2.98, 2.88, 0.92), (3.90, 2.95, 0.0)]
SLOPE = [(0.32, 0.12), (0.60, 0.07), (0.84, 0.0), (1.30, 0.05), (1.50, 0.08), (2.62, 0.42), (2.72, 0.46), (2.84, 0.50), (2.98, 0.62), (3.90, 1.0)]
REAR = [(0.32, 0.10), (0.60, 0.04), (1.30, 0.0), (2.62, 0.06), (2.74, 0.10), (2.84, 0.18), (2.98, 0.30), (3.90, 0.6)]
PLAN = [(0, 0), (0.45, 0.012), (0.72, 0.035), (0.79, 0.055), (0.835, 0.10), (0.86, 0.17), (1.0, 1.0)]
END = [(0, 0), (0.45, 0.03), (0.75, 0.10), (0.88, 0.20), (0.96, 0.42), (1.0, 1.0)]
FLOOR, CEIL = 0.90, 2.74
LINE, SILL, TOP = 1.30, 1.53, 2.44
DOORS = [(1.98, 3.32), (7.02, 8.34), (12.62, 13.96)]
WINDOWS = [(3.72, 5.18), (5.32, 6.72), (8.66, 10.06), (10.20, 11.62)]


def door(k, b, u0, u1):
    """Folding door, white, with two rows of round-headed slits in each of its four leaves."""
    R.folding_door(k, b, u0, u1, 0.35, 2.50, "upper", "upper", LINE, [(0.62, 1.36), (1.46, 2.32)])
    b.paint("blinker", disc(u1 + 0.10, 1.12, 0.03, 8), level=0)


def window(k, b, u0, u1):
    R.framed(k, b, u0, u1, SILL, TOP, 0.07, 2.02, True)


def car(k, lamps):
    head, tail = lamps
    R.materials(k, "#dc9616", "#dedcd3", seats="#8d3423", poles="#cf6a1c", inside="#cfcabb", head=head, tail=tail,
                extra=[("line", "#7a2f25", 0.5), ("cover", "#a9adae", 0.5), ("flap", "#c4c5c1", 0.45), ("canvas", "#25221f", 0.95)])
    L, k0 = 14.7, k.lod == 0
    number = "4147"
    b = Body(k, 0, L, PROFILE, End(1.55, SLOPE, PLAN, 1.25), End(14.05, REAR, END, 1.25))
    F, c = b.fu, b.u0
    G = b.tail.u_of
    b.band("body", 0, LINE)
    b.band("upper", LINE, 2.93)
    b.band("roof", 2.93, 9)
    b.band("line", LINE - 0.035, LINE + 0.035, level=1)
    if k0:
        b.band("under", 2.735, 2.747)
    # skirt: cut out above the bogies, with a step in the paint
    for y in (4.0, 10.7):
        b.paint("under", Polygon([(y - 1.28, 0.0), (y - 1.28, 0.60), (y - 1.20, 0.66), (y + 1.20, 0.66), (y + 1.28, 0.60), (y + 1.28, 0.0)]), 0.10, rim="under", level=1)
    if k0:
        for a, e in ((3.4, 6.95), (8.42, 12.55)):
            b.paint("under", box(a, 0.735, e, 0.745))
        for u in (4.9, 9.1, 11.1):                                 # ventilation slots
            for i in range(5):
                b.paint("line", box(u, 0.90 + i * 0.04, u + 0.20, 0.915 + i * 0.04))
        for i in range(7):
            b.paint("line", box(F(1.17), 0.86 + i * 0.036, F(1.17) + 0.16, 0.875 + i * 0.036))
    for d in DOORS:
        door(k, b, *d)
    for w in WINDOWS:
        window(k, b, *w)
    # cab: a window on the slanting side, the large windscreen that leans back, both framed in black
    s0, s1 = F(1.085), 1.86
    b.paint("black", Polygon([(s0 - 0.05, 1.42), (s1 + 0.04, 1.42), (s1 + 0.04, 2.62), (s0 + 0.0, 2.62)]).buffer(-0.05).buffer(0.05, quad_segs=2))
    b.pane(Polygon([(s0, 1.48), (s1, 1.48), (s1, 2.57), (s0 + 0.03, 2.57)]), 0.012, "rubber")
    if k0:
        for v in (1.60, 2.28):
            b.paint("grey", box(s0, v, s1, v + 0.03), 0.004)
    b.paint("black", Polygon([(c - 1, 1.44), (F(0.95), 1.44), (F(1.03), 1.50), (F(1.035), 2.60), (F(0.98), 2.66), (c - 1, 2.66)]))
    b.pane(Polygon([(c - 1, 1.50), (F(0.94), 1.50), (F(0.97), 1.54), (F(0.97), 2.56), (F(0.93), 2.60), (c - 1, 2.60)]), 0.012, "rubber")
    # face: brown bumper, round lamps, red lamps above them, number
    b.paint("line", box(c - 1, 0.72, F(1.10), 0.835), -0.05 if k0 else 0, rim="line", level=1)
    b.paint("under", box(c - 1, 0.0, F(0.92), 0.72), 0.16 if k0 else 0, rim="under", level=1)
    for x in (0.80,):
        b.paint("steel", disc(F(x), 1.0, 0.105, 16), -0.012, rim="steel", level=0)
        b.paint("headlight", disc(F(x), 1.0, 0.084, 14 if k0 else 6), -0.02 if k0 else 0, level=1)
        b.paint("under", rr(F(0.64), 1.14, F(0.96), 1.225, 0.01, 1), level=0)
        b.paint("taillight", rr(F(0.80), 1.15, F(0.95), 1.215, 0.008, 1), -0.015 if k0 else 0, rim="taillight", level=1)
        b.paint("blinker", rr(F(0.65), 1.15, F(0.79), 1.215, 0.008, 1), -0.015, rim="blinker", level=0)
    b.write_front("line", number, 1.04, 0.115)
    b.write("dark", "BUDAPEST", F(0.50), 1.36, 0.055, side=-1)
    b.write("dark", "BUDAPEST", 2.65, 2.60, 0.10)
    b.write("dark", number, 7.68, 2.60, 0.085)
    # rear: window, lamps, bumper
    e = b.u1
    b.pane(Polygon([(G(0.92), 1.56), (e + 1, 1.56), (e + 1, 2.44), (G(0.92), 2.44)]) if G(0.92) < e else Polygon(), 0.014, "rubber", frame=0.03)
    b.paint("line", box(G(1.10), 0.72, e + 1, 0.835), -0.04 if k0 else 0, rim="line", level=1)
    b.paint("under", box(G(0.92), 0.0, e + 1, 0.72), 0.12 if k0 else 0, rim="under", level=1)
    if k0:
        b.paint("dark", disc(G(0.80), 1.0, 0.09, 12))
        b.paint("red", disc(G(0.80), 1.0, 0.07, 12), -0.01)
    b.done()
    q = []
    lo, hi = b.point(c, 2.24)[0], b.point(c, 2.52)[0]
    d = 0.80
    q = [(-d, lo[1] + 0.09, lo[2]), (d, lo[1] + 0.09, lo[2]), (d, hi[1] + 0.09, hi[2]), (-d, hi[1] + 0.09, hi[2])]
    if k0:
        with k.use("display"), k.nocollide():
            k.face(q)
    y = b.point(F(0.8), 1.0)[0]
    k.about = {"edges": b.roof_edges(2.84), "display": [q], "doors": [[round((a + g) / 2, 2), round(g - a, 2)] for a, g in DOORS],
               "lights": {"head": [[round(s * y[0], 2), round(y[1] - 0.05, 2), 1.0] for s in (-1, 1)], "tail": [[round(s * 0.89, 2), round(y[1] - 0.05, 2), 1.18] for s in (-1, 1)]}}
    seats = [(s * 0.86, y, yaw, False) for y, yaw in ((3.7, 180), (4.5, 180), (5.3, 180), (6.1, 180), (8.9, 180), (9.7, 180), (10.5, 180), (11.3, 180)) for s in (1, -1)]
    R.furnish(k, b, 1.95, L - 0.35, FLOOR, CEIL, seats, [(0.5, 2.2), (-0.5, 3.4), (0.5, 7.0), (-0.5, 7.0), (0.5, 8.4), (-0.5, 8.4), (0.5, 12.4), (-0.5, 12.4)], hw=1.17, lift=0.0, bars=0.62,
              bands=[("grey", 0.88, 1.05), ("inside", 1.05, CEIL)], lights=(0.5,), step=1.9, power=3.0)
    R.crowd(k, FLOOR, [(0.86, 3.7, 180, True), (-0.86, 4.5, 180, True), (0.86, 6.1, 180, True), (-0.86, 8.9, 180, True), (0.86, 9.7, 180, True), (-0.86, 11.3, 180, True), (0.2, 7.5, 120, False), (-0.6, 7.9, -80, False), (0.5, 12.9, 20, False)], 0.0)
    if k0:
        with k.nocollide(), k.use("dark"):
            k.box(1.75, 0.42, 0.42, 0, 0.62, 0.95)
        R.partition(k, 1.93, 1.17, FLOOR, 2.74, [(-0.95, 1.6, -0.42, 2.5), (-0.36, 1.0, 0.36, 2.5), (0.42, 1.6, 0.95, 2.5)], "line")
        R.cab(k, b, 1.93, FLOOR - 0.02, 2.62, "inside")
        R.driver(k, 0.1, 1.30, FLOOR - 0.05)
    R.wiper(k, b, (0.78, 1.47), (0.88, 2.15), 0.75)
    R.wiper(k, b, (-0.88, 1.47), (-0.78, 2.15), 0.75)
    R.mirror(k, (1.20, 1.25, 2.30), (1.52, 1.10, 2.20), 0.17, 0.34, 0.08, "rubber")
    # roof: resistor boxes with walkway rails, pantograph near the front bogie
    cover(k, 6.6, 12.4, 0.66, 0.17, 2.90, "cover", 0.75, 1.45)
    cover(k, 1.6, 2.3, 0.42, 0.18, 2.90, "cover", 0.95, 1.0)
    if k0:
        with k.use("grey"), k.nocollide():
            for s in (1, -1):
                k.tube([(s * 0.86, 2.6, 3.0), (s * 0.86, 13.2, 3.0)], 0.014, 4)
                for i in range(12):
                    k.box(0.03, 0.03, 0.12, s * 0.86, 2.7 + i * 0.94, 2.89)
    R.pantograph_x(k, 4.6, 2.95, half=1.05)
    for y in (4.0, 10.7):
        R.bogie(k, y, base=1.9, out=0.92, r=0.35)
    if k.lod < 2:                                                  # coupler: covered with canvas at the front
        R.coupler(k, 0.30)
        with k.nocollide():
            with k.use("dark"):
                k.beam((0, L - 0.4, 0.52), (0, L + 0.44, 0.52), 0.18, 0.2)


PARTS = {"t5c5": lambda k: car(k, (1.6, 0.0))}


def after():
    R.finish("t5c5_2", [R.unit("t5c5", lamps="head"), R.unit("t5c5", True, "tail")], {})
    R.finish("t5c5_3", [R.unit("t5c5", lamps="head"), R.unit("t5c5", lamps="off"), R.unit("t5c5", True, "tail")], {})


if __name__ == "__main__":
    R.main(PARTS, after)
