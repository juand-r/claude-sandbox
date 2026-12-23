"""Ganz CSMG-2 (lines 47, 49, 41) and Ganz KCSV-7 (line 2 along the river, 23, 24): the angular yellow and white articulated trams of 1967-1977, 26.9 m, three bodies.

Measures: length 26.90 m, width 2.30 m, height 3.10 m, five doors on each side (hu.wikipedia.org, Ganz CSMG 29470857 and Ganz KCSV-7 29565564).
Doors, windows, mouldings and roof boxes were read from the photographs csmg_1 (KCSV-7 1321) and csmg_2 (CSMG-2 1408). The first bogie is drawn where the photographs show it, 4.2 m behind the front.
    python rail_csmg.py [preview <folder>]
"""
import rail_common as R
from rail_common import Body, End, Polygon, box, disc, rr

PROFILE = [(0.40, 0.40, 1.10), (0.62, 0.62, 1.135), (0.95, 0.95, 1.15), (1.30, 1.30, 1.15), (2.20, 2.20, 1.125), (2.42, 2.42, 1.10), (2.56, 2.55, 1.05), (2.68, 2.65, 0.95), (2.80, 2.73, 0.80), (3.00, 2.79, 0.55), (3.56, 2.83, 0.0)]
SLOPE = [(0.40, 0.09), (0.62, 0.02), (0.95, 0.0), (1.25, 0.01), (2.36, 0.15), (2.50, 0.19), (2.62, 0.26), (2.75, 0.38), (2.90, 0.60), (3.10, 0.85), (3.56, 1.2)]
PLAN = [(0, 0), (0.45, 0.006), (0.70, 0.018), (0.76, 0.03), (0.805, 0.065), (0.83, 0.12), (0.845, 0.17), (1.0, 1.0)]
FLOOR, CEIL = 0.88, 2.62
LINE, SILL, TOP = 1.215, 1.32, 2.22                                # brown line, lower and upper edge of the windows


def look(k, new, head, tail):
    R.materials(k, "#d98f14" if new else "#d59312", "#d9d8d1", seats="#6e3b2c", poles="#c9a21a", inside="#c5bda6", head=head, tail=tail,
                extra=[("line", "#6b2f22", 0.5), ("cover", "#a9adae", 0.5), ("board", "#dcdcd6", 0.5), ("flap", "#c9c9c3", 0.45)])


def window(k, b, u0, u1):
    R.framed(k, b, u0, u1, SILL, TOP, 0.09, 1.86)


def door(k, b, u0, u1, leaves):
    """Folding door: narrow leaves, white above and yellow below, with a tall slit of glass in each and white handrails."""
    R.folding_door(k, b, u0, u1, 0.45, 2.29, "body", "upper", LINE, [(1.31, 2.20)], leaves)
    if k.lod == 0:
        w = (u1 - u0) / leaves
        for i in range(1, leaves, 2):
            b.paint("flap", box(u0 + i * w - 0.03, 0.75, u0 + i * w - 0.012, 2.2), 0.012)


def livery(k, b, new):
    b.band("body", 0, LINE)
    b.band("upper", LINE, 9)
    b.band("line", LINE - 0.02, LINE + 0.025, level=1)
    b.band("dark", 0, 0.43, level=1)
    b.band("roof", 2.84, 9)
    if k.lod == 0:
        b.band("steel", 0.655, 0.668)
        b.band("dark", 0.668, 0.684)
        b.band("steel", 0.684, 0.697)
        b.band("under", 2.44, 2.452)


def cover(k, y0, y1, w, h, z, mat="cover", slope=0.75, split=1.1):
    """Long box on the roof with slanting sides."""
    if k.lod == 2:
        return
    with k.nocollide(), k.use(mat):
        n = max(1, round((y1 - y0) / split)) if k.lod == 0 else 1
        for i in range(n):
            a, c = y0 + (y1 - y0) * i / n + (0.008 if i else 0), y0 + (y1 - y0) * (i + 1) / n - (0.008 if i < n - 1 else 0)
            e0, e1 = (0.22 if i == 0 else 0), (0.22 if i == n - 1 else 0)
            p, q = [(-w, a), (w, a), (w, c), (-w, c)], [(-w * slope, a + e0), (w * slope, a + e0), (w * slope, c - e1), (-w * slope, c - e1)]
            for j in range(4):
                m = (j + 1) % 4
                k.face([(*p[j], z), (*p[m], z), (*q[m], z + h), (*q[j], z + h)])
            k.face([(*s, z + h) for s in q])


def grille(k, x, y, w, d, z):
    """Resistor box: slats over a dark hole."""
    if k.lod:
        return
    with k.nocollide():
        with k.use("dark"):
            k.box(w, d, 0.16, x, y, z)
        with k.use("cover"):
            for i in range(int(d / 0.09)):
                k.box(w + 0.04, 0.035, 0.05, x, y - d / 2 + 0.05 + i * 0.09, z + 0.14)


def inside(k, b, y0, y1, seats, poles, people):
    R.furnish(k, b, y0, y1, FLOOR, CEIL, seats, poles, hw=1.08, lift=0.0, bands=[("grey", 0.85, 1.05), ("inside", 1.05, CEIL)], lights=(0.45,))
    R.crowd(k, FLOOR, people, 0.0)


def front(k, new, head, tail):
    look(k, new, head, tail)
    L = 10.2
    number = "1321" if new else "1408"
    b = Body(k, 0, L - 0.14, PROFILE, End(1.72, SLOPE, PLAN, 1.15))
    F, c = b.fu, b.u0
    k0 = k.lod == 0
    livery(k, b, new)
    # cab window on the slanting side, doors, windows
    s0, s1 = F(0.99), F(1.15) - 0.12
    b.pane(rr(s0, 1.27, s1, 2.32, (0.07, 0.07, 0.07, 0.16), 3 if k0 else 1), 0.014, "rubber", frame=0.03)
    if k0:
        b.paint("rubber", box(s0, 1.80, s1, 1.83), 0.006)
    door(k, b, 1.76, 3.12, 4)
    for u0, u1 in ((3.28, 4.44), (4.55, 5.71), (5.82, 6.98)):
        window(k, b, u0, u1)
    door(k, b, 7.12, 8.22, 4)
    window(k, b, 8.38, 9.46)
    # face
    w = [(c - 1, 1.27), (F(0.70), 1.27), (F(0.80), 1.30), (F(0.835), 1.38), (F(0.80), 2.25), (F(0.76), 2.33), (F(0.66), 2.36), (c - 1, 2.36)]
    if new:
        b.paint("black", Polygon(w).buffer(0.035, join_style="mitre"), level=1)
    b.pane(Polygon(w), 0.014, "rubber", frame=0.03)
    shows = ["line"]
    k.about = {"edges": b.roof_edges(2.68), "display": [], "doors": [[2.44, 1.36], [7.67, 1.10]]}
    if k0:
        b.paint("body", rr(c - 1, 1.03, F(0.24), 1.19, 0.01), 0.0)
        b.paint("line", rr(c - 1, 1.025, F(0.235), 1.195, 0.01, 1).difference(rr(c - 1, 1.03, F(0.23), 1.19, 0.01, 1)))
        for x, v in ((0.72, 1.10),):
            b.paint("blinker", disc(F(x), v, 0.042, 10), -0.03, rim="blinker")
            b.paint("flap", rr(F(0.55), 1.12, F(0.60), 1.18, 0.01, 1))
        b.paint("dark", rr(F(0.30), 2.47, F(0.70), 2.60, 0.01, 1), 0.02, side=1, rim="dark")                    # air intake above the windscreen
        for i in range(5):
            b.paint("cover", box(F(0.31), 2.482 + i * 0.024, F(0.69), 2.494 + i * 0.024), 0.004, side=1)
    b.write_front("line", number, 1.06, 0.105)
    b.write("white", "BUDAPEST", F(0.42), 0.94, 0.05, side=-1)
    b.write("dark", number, 5.2, 2.29, 0.09)
    b.write("dark", "BUDAPEST", 8.9, 2.33, 0.055)
    b.paint("headlight", disc(c, 0.80, 0.088, 16 if k0 else 6), 0.03, rim="steel", level=1)
    b.paint("taillight", disc(c, 0.575, 0.042, 10 if k0 else 5), 0.0, level=1)
    b.paint("flap", rr(c - 1, 0.42, F(0.74), 0.545, 0.02, 1), -0.035, rim="flap", level=1)
    b.done()
    if k0:
        with k.use("steel"), k.nocollide():                        # chrome ring of the headlight
            y = b.point(c, 0.80)[0][1]
            with k.at(0, y + 0.01, 0.80, pitch=90):
                k.lathe([(0.115, 0.0), (0.112, 0.03), (0.095, 0.045), (0.088, 0.02)], 14)
    # box with the line number on the roof, on the left of the front as one sees it
    y0, y1 = b.point(c, 2.52)[0][1] - 0.02, 0.75
    with k.nocollide():
        x0, x1, z0, z1 = -0.86, -0.42, 2.56, 2.97
        if k.lod < 2:
            with k.use("black" if new else "cover"):
                p = R.orient(rr(x0, z0, x1, z1, 0.05, 2 if k0 else 1))
                e = R.np.asarray(p.exterior.coords)[:-1]
                k.face([(x, y0, z) for x, z in e])
                for (xa, za), (xb, zb) in zip(e, R.np.roll(e, -1, 0)):
                    k.face([(xb, y0, zb), (xa, y0, za), (xa, y1, za), (xb, y1, zb)])
            q = [(x0 + 0.045, y0 - 0.006, z0 + 0.045), (x1 - 0.045, y0 - 0.006, z0 + 0.045), (x1 - 0.045, y0 - 0.006, z1 - 0.045), (x0 + 0.045, y0 - 0.006, z1 - 0.045)]
            with k.use("display"):
                k.face(q)
            k.about["display"].append(q)
            if new:                                                # destination behind the top of the windscreen
                d = 0.62
                lo, hi = b.point(c, 2.10)[0], b.point(c, 2.29)[0]
                q = [(-d, lo[1] + 0.06, lo[2]), (d, lo[1] + 0.06, lo[2]), (d, hi[1] + 0.06, hi[2]), (-d, hi[1] + 0.06, hi[2])]
                if k0:
                    with k.use("display"):
                        k.face(q)
                    k.about["display"].append(q)
                    shows.append("destination")
            elif k0:                                               # board with the termini at the foot of the windscreen
                y = b.point(c, 1.33)[0][1] + 0.03
                q = [(-0.72, y, 1.285), (0.72, y, 1.285), (0.72, y + 0.01, 1.385), (-0.72, y + 0.01, 1.385)]
                with k.use("board"):
                    k.face(q)
                k.about["board"] = q
    k.about.pop("board", None)
    k.about["shows"] = shows
    inside(k, b, 1.70, L - 0.14, [(0.66, 3.75, 180, True), (-0.80, 3.75, 180, False), (0.66, 4.65, 180, True), (-0.80, 4.65, 180, False), (0.66, 5.55, 180, True), (-0.80, 5.55, 180, False), (0.66, 6.45, 180, True), (-0.80, 6.45, 180, False), (0.66, 9.1, 0, True)],
           [(0.45, 1.95), (-0.45, 3.2), (0.42, 5.1), (-0.42, 5.1), (0.42, 7.0), (-0.42, 7.0), (0.0, 7.75), (0.4, 8.5)],
           [(0.85, 3.75, 180, True), (-0.80, 4.65, 180, True), (0.45, 5.55, 180, True), (-0.80, 6.45, 180, True), (0.85, 6.45, 180, True), (0.4, 7.6, 60, False), (-0.45, 8.0, -80, False), (-0.5, 2.6, 180, False)])
    if k0:
        with k.nocollide():
            with k.use("dark"):
                k.box(1.55, 0.42, 0.36, 0, 0.48, 0.88)
            with k.use("grey"):
                k.box(0.5, 0.2, 0.1, -0.3, 0.62, 1.22)
        R.partition(k, 1.72, 1.08, FLOOR, 2.62, [(-0.85, 1.7, -0.36, 2.4), (-0.30, 1.0, 0.30, 2.4), (0.36, 1.7, 0.85, 2.4)], "inside")
        R.cab(k, b, 1.72, FLOOR - 0.02, 2.45, "inside")
        R.driver(k, 0.08, 1.12, FLOOR - 0.06)
    for x in ((0.35, -0.2) if new else (-0.35,)):
        R.wiper(k, b, (x, 2.33), (x + 0.38 if new else x - 0.12, 1.75), 0.8)
    R.mirror(k, (0.93, 0.55, 2.35), (1.30, 0.36, 2.20), 0.19, 0.36, 0.09, "black" if new else "dark")
    # roof
    if new:
        cover(k, 1.5, 9.8, 0.88, 0.27, 2.70, "flap", 0.72, 1.4)
        if k.lod < 2:
            cover(k, 1.9, 4.1, 0.55, 0.17, 2.97, "flap", 0.85, 3)
    else:
        cover(k, 2.0, 9.7, 0.72, 0.21, 2.73, "flap", 0.86, 2.6)
        for y in (3.4, 5.6):
            grille(k, 0.0, y, 0.75, 0.9, 2.94)
    if k.lod < 2:
        with k.nocollide(), k.use("dark"):                         # coupler
            k.beam((0, 0.6, 0.40), (0, -0.0, 0.40), 0.12, 0.10)
            if k0:
                with k.at(0, 0.03, 0.40, pitch=90):
                    k.cylinder(0.13, 0.06, n=10)
    R.bogie(k, 4.2, base=1.8, out=0.80)
    R.bellows(k, L - 0.14, L + 0.05, PROFILE, 0.035, 0.06, "rubber")
    y = b.point(c, 0.8)[0][1]
    k.about["lights"] = {"head": [[0, round(y - 0.05, 2), 0.80]], "tail": [[0, round(y - 0.05, 2), 0.575]]}


def middle(k, new):
    look(k, new, 1.6, 0.0)
    L = 6.5
    b = Body(k, 0.14, L - 0.14, PROFILE)
    livery(k, b, new)
    window(k, b, 0.62, 1.82)
    door(k, b, 2.60, 3.90, 4)
    window(k, b, 4.68, 5.88)
    b.write("dark", "BUDAPEST", 2.1, 2.33, 0.055)
    b.done()
    k.about = {"edges": b.roof_edges(2.68), "display": [], "doors": [[3.25, 1.3]]}
    inside(k, b, 0.14, L - 0.14, [(0.66, 1.0, 180, True), (-0.80, 1.0, 180, False), (0.66, 1.9, 180, True), (-0.80, 1.9, 180, False), (0.66, 4.7, 0, True), (-0.80, 4.7, 0, False), (0.66, 5.6, 0, True), (-0.80, 5.6, 0, False)],
           [(0.42, 2.5), (-0.42, 2.5), (0.42, 4.0), (-0.42, 4.0)], [(0.85, 1.0, 180, True), (-0.80, 1.9, 180, True), (0.45, 4.7, 0, True), (-0.80, 5.6, 0, True), (0.3, 3.0, 40, False), (-0.4, 3.5, 190, False)])
    if new:
        cover(k, 0.35, 1.7, 0.88, 0.27, 2.70, "flap", 0.72, 1.4)
        cover(k, 4.8, 6.15, 0.88, 0.27, 2.70, "flap", 0.72, 1.4)
        R.pantograph_z(k, 3.2, 2.84, way=1, arm="cover")
    else:
        cover(k, 0.4, 1.7, 0.72, 0.20, 2.73, "flap", 0.8, 2.0)
        cover(k, 4.8, 6.1, 0.72, 0.20, 2.73, "flap", 0.8, 2.0)
        R.pantograph_x(k, 3.25, 2.84)
    for y in (0.0, L):
        R.bogie(k, y, base=1.8, out=0.80)
    for a, c in ((-0.05, 0.14), (L - 0.14, L + 0.05)):
        R.bellows(k, a, c, PROFILE, 0.055, 0.06, "rubber")


PARTS = {f"{t}_{p}": (lambda k, n=n, p=p: middle(k, n) if p == "mid" else front(k, n, 1.6, 0.0)) for t, n in (("csmg", False), ("kcsv7", True)) for p in ("front", "mid")}


def after():
    for t in ("csmg", "kcsv7"):
        R.finish(t, [R.unit(f"{t}_front", lamps="head"), R.unit(f"{t}_mid"), R.unit(f"{t}_front", True, "tail")], {})


if __name__ == "__main__":
    R.main(PARTS, after)
