"""Cogwheel train of line 60 (SGP 1973): a motor car below, a control trailer above.

Measures: 28.6 x 2.6 x 3.4 m, two cars of 13.9 m (docs/sources/transit.md). The heights of the lines on the wall were taken from the photographs cog_1 (53, motor car) and cog_2 (64, trailer).
The number of windows between the doors is a reading of cog_2 at a flat angle, the far half of the car was completed by symmetry. y = 0 of the train is its upper end, on the way down the train runs backwards.
    python rail_sgp.py [preview <folder>]
"""
import rail_common as R
from rail_common import Body, End, Polygon, box, disc, rr
from rail_csmg import cover

PROFILE = [(0.80, 0.80, 1.26), (1.10, 1.10, 1.29), (1.80, 1.80, 1.30), (2.60, 2.60, 1.285), (2.82, 2.82, 1.26), (2.93, 2.92, 1.18), (3.03, 2.99, 1.00), (3.9, 3.08, 0.0)]
SLOPE = [(0.80, 0.02), (1.10, 0.0), (1.72, 0.02), (2.72, 0.13), (2.82, 0.16), (2.93, 0.24), (3.03, 0.38), (3.9, 0.8)]
PLAN = [(0, 0), (0.5, 0.03), (0.80, 0.08), (0.90, 0.16), (0.95, 0.28), (0.98, 0.46), (1.0, 1.0)]
FLOOR, CEIL, LINE, SILL, TOP = 1.02, 2.80, 1.70, 1.80, 2.60
DOORS = [(3.72, 5.02), (8.92, 10.22)]
WINDOWS = [(1.36, 2.36), (2.48, 3.48), (5.26, 6.26), (6.40, 7.54), (7.68, 8.68), (10.46, 11.46), (11.58, 12.58)]


def car(k, motor, head, tail):
    R.materials(k, "#a02a26", "#ded6bd", seats="#7a5a3a", poles="#c9a21a", inside="#cdbf9c", head=head, tail=tail, extra=[("line", "#96231f", 0.5), ("cover", "#a9adae", 0.5), ("flap", "#c4c5c1", 0.45), ("number", "#d7b32a", 0.5)])
    L, k0, number = 13.9, k.lod == 0, "53" if motor else "63"
    b = Body(k, 0, L, PROFILE, End(0.75, SLOPE, PLAN, 1.30), End(L - 0.55, SLOPE, PLAN, 1.30))
    F, G, c, e = b.fu, b.tail.u_of, b.u0, b.u1
    b.band("body", 0, LINE)
    b.band("upper", LINE, 2.82)
    b.band("roof", 2.82, 9)
    b.band("line", 2.79, 2.84, level=1)
    if k0:
        b.band("under", LINE - 0.006, LINE + 0.004)
    for u0, u1 in DOORS:                                            # double doors with tall round-headed glass
        if k0:
            b.paint("rubber", box(u0 - 0.02, 0.83, u1 + 0.02, 2.74), 0.02, rim="rubber")
        w = (u1 - u0) / 2
        for i in (0, 1):
            a, z = u0 + i * w + (0.012 if i else 0.0), u0 + (i + 1) * w - (0.0 if i else 0.012)
            if k0:
                b.paint("body", box(a, 0.84, z, LINE), 0.02)
                b.paint("upper", box(a, LINE, z, 2.72), 0.02)
            b.pane(rr(a + 0.17, 1.55, z - 0.17, 2.58, 0.13, 2 if k0 else 1), 0.022, "rubber")
    for u0, u1 in WINDOWS:
        R.framed(k, b, u0, u1, SILL, TOP, 0.06, 2.24)
    s0 = F(1.24)
    b.pane(rr(s0, 1.72, s0 + 0.36, 2.60, 0.10, 3 if k0 else 1), 0.014, "rubber", frame=0.02)
    b.pane(rr(F(0.055), 1.78, F(1.09), 2.62, 0.10, 4 if k0 else 1), 0.016, "rubber", frame=0.035)
    b.pane(rr(G(1.02), 1.80, G(0.42), 2.60, 0.08, 3 if k0 else 1), 0.016, "rubber", frame=0.025)
    x = 0.70
    if k0:
        b.paint("line", rr(F(x) - 0.13, 0.93, F(x) + 0.13, 1.40, 0.12, 4), -0.012, rim="line")
        b.paint("black", disc(F(x), 1.26, 0.125, 16), -0.02, rim="black")
        b.paint("steel", disc(F(x), 1.03, 0.078, 12), -0.02)
        b.paint("under", box(c - 1, 0.90, F(0.27), 1.04), -0.04, rim="under")
        b.paint("steel", box(4.0 + 1.6, 1.32, 5.98, 1.42), 0.0)
        for i in range(4):
            b.paint("under", box(5.62, 1.335 + 0.022 * i, 5.96, 1.345 + 0.022 * i))
    b.paint("headlight", disc(F(x), 1.26, 0.088, 14 if k0 else 6), -0.03 if k0 else 0, rim="steel" if k0 else None, level=1)
    b.paint("taillight", disc(F(x), 1.03, 0.058, 10 if k0 else 5), -0.03 if k0 else 0, rim="steel" if k0 else None, level=1)
    b.write_front("number", number, 1.42, 0.13)
    b.write_front("dark", "60", 2.66, 0.115)
    b.write("dark", "VÁROSMAJOR", F(0.42), 2.69, 0.05, side=1)
    b.write("dark", "SZÉCHENYI-HEGY", F(0.47), 2.69, 0.05, side=-1)
    b.write("white", "BUDAPEST", F(0.78), 1.56, 0.07, side=-1)
    b.write("dark", "BUDAPEST", 1.95, 2.68, 0.07)
    b.write("number", number, 6.97, 1.45, 0.11)
    b.done()
    k.about = {"edges": b.roof_edges(2.93), "display": [], "doors": [[round((p + q) / 2, 2), round(q - p, 2)] for p, q in DOORS]}
    seats = [(s * x, y, yaw, True) for y, yaw in ((1.95, 180), (2.95, 180), (5.8, 180), (6.95, 180), (8.2, 180), (10.95, 0), (12.1, 0)) for s, x in ((1, 0.74), (-1, 0.74))]
    R.furnish(k, b, 1.25, L - 0.3, FLOOR, CEIL, seats, [(0.45, 3.65), (-0.45, 3.65), (0.45, 5.1), (-0.45, 5.1), (0.45, 8.85), (-0.45, 8.85), (0.45, 10.3), (-0.45, 10.3)], hw=1.22, lift=0.0,
              bands=[("grey", 0.98, 1.15), ("inside", 1.15, CEIL)], lights=(0.5,), step=1.8, power=13.0)
    R.crowd(k, FLOOR, [(0.95, 1.95, 180, True), (-0.55, 2.95, 180, True), (0.9, 5.8, 180, True), (-0.9, 6.95, 180, True), (0.55, 8.2, 180, True), (-0.9, 10.95, 0, True), (0.95, 12.1, 0, True), (0.3, 4.3, 90, False), (-0.5, 9.6, 200, False)], 0.0)
    if k0:
        with k.nocollide(), k.use("dark"):
            k.box(2.0, 0.42, 0.42, 0, 0.42, 1.18)
        R.partition(k, 1.24, 1.22, FLOOR, 2.82, [(-1.0, 1.75, -0.45, 2.6), (0.45, 1.75, 1.0, 2.6)], "inside")
        R.cab(k, b, 1.24, FLOOR - 0.02, 2.70, "inside")
        R.driver(k, 0.62, 0.86, FLOOR - 0.02)
    for s in (1, -1):                                              # wipers hang from above
        R.wiper(k, b, (s * 0.52, 2.70), (s * 0.80, 2.22), 0.55)
    R.mirror(k, (1.27, 0.42, 2.45), (1.52, 0.25, 2.30), 0.16, 0.36, 0.09, "black")
    if motor:
        cover(k, 6.0, 11.5, 0.6, 0.18, 3.03, "cover", 0.85, 1.8)
        R.pantograph_z(k, 3.0, 3.06, way=1, arm="dark")
    else:
        cover(k, 4.5, 9.5, 0.5, 0.14, 3.03, "cover", 0.85, 2.5)
    if k0:
        with k.use("flap"), k.nocollide():
            for s, y in ((0.45, 0.9), (-0.5, 1.5)):
                k.lathe([(0.09, 0.0), (0.075, 0.26), (0.0, 0.30)], 10, s, y, 2.98)
    for y in (3.2, 10.7):
        R.bogie(k, y, base=2.0, out=0.95, r=0.38)
    if k.lod < 2:                                                  # dark frame with the striped plough
        with k.nocollide():
            with k.use("under"):
                k.box(1.9, L - 1.2, 0.34, 0, L / 2, 0.52, bottom=True)
            for i in range(14 if k0 else 1):
                w = 1.7 / 14 if k0 else 1.7
                with k.use("number" if i % 2 else "dark"):
                    x = -0.85 + (i + 0.5) * w
                    k.beam((x, 0.18 + 0.12 * abs(x), 0.14), (x, 0.40 + 0.12 * abs(x), 0.42), w, 0.03, up=(0, -1, 0), caps=False)
            with k.use("dark"):
                k.box(0.34, 0.36, 0.20, 0, 0.12, 0.60, bottom=k0)
    y = b.point(F(0.70), 1.2)[0]
    k.about["lights"] = {"head": [[round(s * y[0], 2), round(y[1] - 0.05, 2), 1.26] for s in (-1, 1)], "tail": [[round(s * y[0], 2), round(y[1] - 0.05, 2), 1.03] for s in (-1, 1)]}


PARTS = {"sgp_trailer": lambda k: car(k, False, 1.6, 0.0), "sgp_motor": lambda k: car(k, True, 1.6, 0.0)}


def after():
    R.finish("sgp", [R.unit("sgp_trailer", lamps="head"), R.unit("sgp_motor", True, "tail")], {})


if __name__ == "__main__":
    R.main(PARTS, after)
