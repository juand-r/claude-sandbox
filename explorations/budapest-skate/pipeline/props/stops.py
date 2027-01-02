"""Stops of buses, trams, trolleybuses and the suburban railway, shelters, and what stands above the stations of the metro.

    python props/stops.py                     all kinds of this file
    python props/stops.py stop_tram ...       only these
    python props/stops.py preview DIR [names]

Photographs of 2005 to 2024 (docs/sources/street.md) show two kinds of stops side by side, and no round signs:
- a zinc grey post with the square sign of the traffic code (blue frame, white field, black vehicle), white plates below it and a blue framed timetable: here bus and trolleybus;
- a grey post with a tall dark blue panel at its side: the same square sign, the name, yellow plates with the lines, below it a case with the timetable: here the tram.
Platforms of the suburban railway have dark blue name boards on lamp posts.
The ground of the city has no hole below the metro stairs, so their depth is painted: a few steps, then darkness.
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box

from boards import covers, fit, inks, poster_exhibition, poster_jazz, poster_on, poster_theatre  # noqa: F401
from signs import STEP, bar, colours, disc, foot, lay, moved, picture, print_, rim, rnd, run, text, tube, words


# ---- pictograms: 1 long, foot at 0 ----
def tram_side():
    body = Polygon([(0.03, 0.13), (0.0, 0.25), (0.05, 0.415), (0.95, 0.415), (1.0, 0.25), (0.97, 0.13)])
    windows = [box(x, 0.255, x + 0.10, 0.365) for x in np.arange(0.095, 0.86, 0.142)]
    bogies = [box(x, 0.06, x + 0.19, 0.15) for x in (0.13, 0.68)] + [disc(0.05, x, 0.05, 8) for x in (0.165, 0.285, 0.715, 0.835)]
    arm = [bar((0.5, 0.41), (0.41, 0.52), 0.022), bar((0.41, 0.52), (0.5, 0.62), 0.022), bar((0.5, 0.41), (0.59, 0.52), 0.022), bar((0.59, 0.52), (0.5, 0.62), 0.022), box(0.36, 0.61, 0.64, 0.635)]
    return shapely.union_all([body.difference(shapely.union_all(windows)), box(0.25, 0.41, 0.75, 0.44), *bogies, *arm])


def bus_side():
    body = rnd(1.0, 0.40, 0.05, 0.5, 0.30, 2)
    cut = [box(x, 0.29, x + 0.13, 0.43) for x in (0.05, 0.20, 0.35, 0.50, 0.65)] + [box(0.81, 0.27, 0.955, 0.43)] + [disc(0.10, x, 0.09, 12) for x in (0.22, 0.76)]
    return shapely.union_all([body.difference(shapely.union_all(cut)), disc(0.078, 0.22, 0.08, 10), disc(0.078, 0.76, 0.08, 10)])


def trolley_side():
    return shapely.union_all([moved(bus_side(), 0, 0, 0.92, 1.0), bar((0.62, 0.45), (0.10, 0.62), 0.022), bar((0.50, 0.45), (0.0, 0.60), 0.022), box(-0.02, 0.625, 1.02, 0.645)])


def square_sign(k, symbol, s=0.6, light=False):
    """The sign of the traffic code around 0, 0: blue frame, white field, black vehicle from the side."""
    if k.lod == 2:
        return [("blue", box(-s / 2, -s / 2, s / 2, s / 2)), ("white", box(-s * 0.37, -s * 0.37, s * 0.37, s * 0.37)), ("black", box(-s * 0.28, -s * 0.12, s * 0.28, s * 0.09))]
    n = 2 if k.lod == 0 else 1
    out = [("white", rnd(s, s, 0.035, n=n)), ("blue", rnd(s - 0.018, s - 0.018, 0.028, n=n)), ("white", rnd(s * 0.75, s * 0.75, 0.012, n=1)), ("black", moved(symbol, -s * 0.30, -s * 0.19, s * 0.60))]
    return out if k.lod == 0 else out[1:]


def lines(n, w, z, h, seed, x=0.0, mark="black"):
    """A row of plates with the numbers of the lines: -> outlines of the plates, marks on them (too small to read)."""
    r, step = np.random.default_rng(seed), w / n
    plates = [box(x - w / 2 + step * (i + 0.06), z, x - w / 2 + step * (i + 0.94), z + h) for i in range(n)]
    marks = []
    for i in range(n):
        q, m = r.integers(1, 3), x - w / 2 + step * (i + 0.5)
        for j in range(q):
            a = m + (j - (q - 1) / 2) * h * 0.42
            marks += [box(a - h * 0.14, z + h * 0.22, a + h * 0.14, z + h * 0.34), box(a + h * 0.04, z + h * 0.34, a + h * 0.14, z + h * 0.78)] + ([box(a - h * 0.14, z + h * 0.66, a + h * 0.04, z + h * 0.78)] if r.random() < 0.7 else [])
    return MultiPolygon(plates), MultiPolygon(marks)


def table(x0, x1, z0, z1, seed, rows=14):
    """Columns of departure times."""
    r, h, out = np.random.default_rng(seed), (z1 - z0) / rows, []
    for i in range(rows):
        z = z1 - (i + 0.8) * h
        out += [box(x0, z, x0 + 0.02, z + h * 0.6), box(x0 + 0.035, z + h * 0.1, x0 + 0.035 + (x1 - x0 - 0.035) * r.uniform(0.35, 1.0), z + h * 0.5)]
    return MultiPolygon(out)


def timetable(k, w, h, x, z, y, seed, frame="blue", front=True, back=True, t=0.035, notice=None):
    """Flat case with sheets behind glass, middle at x, lower edge at z."""
    shape = box(x - w / 2, z, x + w / 2, z + h)
    if k.lod < 2:
        with k.use(frame):
            rim(k, shape, y - t / 2, y + t / 2)
    for side, on in ((1, front), (-1, back)):
        s = shape if side > 0 else box(-x - w / 2, z, -x + w / 2, z + h)
        with k.at(0, y, 0, yaw=0 if side > 0 else 180):
            x0, x1 = s.bounds[0], s.bounds[2]
            layers = [(frame, s)]
            if on:
                layers.append(("white", box(x0 + 0.025, z + 0.025, x1 - 0.025, z + h - 0.025)))
                m = z + h * (0.42 if notice else 0.03)
                if k.lod == 0:
                    c = (x0 + x1) / 2
                    layers += [("black", MultiPolygon([*table(x0 + 0.045, c - 0.012, m + 0.03, z + h - 0.10, seed).geoms, *table(c + 0.012, x1 - 0.045, m + 0.03, z + h - 0.10, seed + 1).geoms])), (frame, box(x0 + 0.045, z + h - 0.08, x1 - 0.045, z + h - 0.045))]
                    if notice:
                        layers += [(notice, box(x0 + 0.04, z + 0.04, x1 - 0.04, m)), ("black", print_(x0 + 0.06, x1 - 0.06, m - 0.02, z + 0.07, 0.014, 0.034, seed + 2)), ("white", box(x0 + 0.06, z + h * 0.24, x1 - 0.10, z + h * 0.30))]
                elif k.lod == 1:
                    layers += [("grey", MultiPolygon([box(x0 + 0.05, m + 0.03, x1 - 0.05, z + h - 0.10)]))] + ([(notice, box(x0 + 0.04, z + 0.04, x1 - 0.04, m))] if notice else [])
            picture(k, layers, -t / 2)


def bin_on_post(k):
    """The light green plastic bin that hangs on many posts."""
    if k.lod == 2:
        with k.use("bin"):
            k.box(0.40, 0.30, 0.68, 0, 0.19, 0.55, bottom=False) if not k.small(0.40, 0.30, 0.68) else None
        return
    p = lambda e, w, d: [(x * w / 2, y * d / 2) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] if k.lod else list(rnd(w, d, e, n=1).exterior.coords)[:-1]
    rings = [(0.50, 0.28, 0.20), (0.53, 0.32, 0.24), (1.06, 0.40, 0.30), (1.10, 0.44, 0.34), (1.13, 0.44, 0.34), (1.24, 0.34, 0.24)]
    rings = rings if k.lod == 0 else [rings[0], rings[4], rings[5]]
    with k.at(0, 0.20), k.use("bin"):
        q = [np.array([(*c, z) for c in p(0.06, w, d)]) for z, w, d in rings]
        if q[0][:, 0] @ np.roll(q[0][:, 1], -1) - np.roll(q[0][:, 0], -1) @ q[0][:, 1] < 0:
            q = [a[::-1] for a in q]
        for a, b in zip(q, q[1:]):
            for i in range(len(a)):
                j = (i + 1) % len(a)
                k.face([a[i], a[j], b[j], b[i]])
        k.face(q[-1]), k.face(q[0][::-1])
        with k.use("black"):
            for s in (0, 180):
                with k.at(yaw=s):
                    k.face([(-0.13, -0.166, 1.135), (0.13, -0.166, 1.135), (0.11, -0.132, 1.21), (-0.11, -0.132, 1.21)])


# ---- stops ----
def post_stop(k, symbol, plates, lines_on, seed, litter):
    colours(k, "zinc", "alu", "white", "blue", "black", "navy", "grey", "red", "yellow", "plastic")
    k.material("bin", "#6fae3a", rough=0.6, vary=0.10)
    s, z = 0.6, 2.72
    with k.use("zinc"):
        tube(k, 3.05, 0.034)
        foot(k, 0.034)
    y = -0.055
    with k.at(0, 0, z):
        picture(k, square_sign(k, symbol, s), y)
        b = rnd(s, s, 0.035, n=2) if k.lod == 0 else box(-s / 2, -s / 2, s / 2, s / 2)
        with k.use("alu"):
            lay(k, b, y + (0.018 if k.lod == 0 else 0.004), back=True)
            if k.lod == 0:
                rim(k, b, y, y + 0.018)
                for q in (-0.16, 0.16):
                    k.box(0.5, 0.014, 0.03, 0, y + 0.025, q, bottom=True)
    name = box(-0.30, 2.22, 0.30, 2.40)                             # plates: the name of the stop, below it the lines
    low = box(-0.30, 2.05, 0.30, 2.205)
    if k.lod == 2:
        with k.use("white"):
            lay(k, box(-0.30, 2.05, 0.30, 2.40), y), lay(k, box(-0.30, 2.05, 0.30, 2.40), y + 0.004, back=True)
    else:
        a, m = lines(lines_on, 0.56, 2.075, 0.105, seed)
        layers = [("white", MultiPolygon([name, low])), (plates, a)]
        if k.lod == 0:
            layers += [("white" if plates != "yellow" else "black", m), ("navy", box(-0.285, 2.235, -0.165, 2.385)), ("white", box(-0.255, 2.275, -0.195, 2.345)), ("black", MultiPolygon([*words(-0.14, 0.28, 2.325, 0.042, seed, 0.95, (3, 6)).geoms, *words(-0.14, 0.28, 2.255, 0.042, seed + 3, 0.7, (3, 6)).geoms]))]
        picture(k, layers, y)
        with k.use("alu"):
            for p in (name, low):
                lay(k, p, y + (0.012 if k.lod == 0 else 0.004), back=True)
                if k.lod == 0:
                    rim(k, p, y, y + 0.012)
    timetable(k, 0.42, 0.62, 0, 1.28, -0.056, seed, back=False)
    if litter:
        bin_on_post(k)


def stop_bus(k):
    post_stop(k, bus_side(), "blue", 4, 5, True)


def stop_trolley(k):
    post_stop(k, trolley_side(), "red", 3, 9, False)


def panel_stop(k, symbol, plates, seed):
    colours(k, "zinc", "alu", "white", "blue", "black", "navy", "grey", "red", "yellow", "plastic")
    k.material("lime", "#b7bf3a", rough=0.6)
    H, w, h, z = 3.4, 0.50, 1.36, 1.98
    x = -w / 2 - 0.035
    with k.use("alu"):
        tube(k, H, 0.042, n=10)
    if k.lod == 0:
        with k.use("plastic"):                                      # rubber foot
            k.lathe([(0.19, 0), (0.19, 0.02), (0.13, 0.07), (0.055, 0.12), (0.048, 0.16)], 10)
    shape = box(x - w / 2, z, x + w / 2, z + h)
    for side in (1, -1):
        g = shape if side > 0 else box(-x - w / 2, z, -x + w / 2, z + h)
        c = x * side
        with k.at(yaw=0 if side > 0 else 180):
            y = -0.025
            layers = [("navy", g)]
            sq = [(m, moved(q, c, z + h - 0.27)) for m, q in square_sign(k, symbol, 0.40)]
            if k.lod == 2:
                layers += sq[:2]
            else:
                layers += sq
                a, m = lines(3, 0.42, z + 0.42, 0.10, seed, c)
                layers.append((plates, a))
                if k.lod == 0:
                    layers += [("black", m), ("white", MultiPolygon([*words(c - 0.21, c + 0.21, z + 0.72, 0.048, seed, 0.95, (3, 6)).geoms, *words(c - 0.21, c + 0.21, z + 0.63, 0.048, seed + 1, 0.6, (3, 6)).geoms, *print_(c - 0.21, c + 0.21, z + 0.36, z + 0.20, 0.016, 0.036, seed + 2).geoms, box(c - 0.21, z + 0.57, c + 0.21, z + 0.574),
                                                                  *words(c - 0.10, c + 0.21, z + 0.06, 0.032, seed + 4, 1.0, (2, 3)).geoms])), ("yellow", disc(0.03, c - 0.17, z + 0.076, 10))]
            picture(k, layers, y)
    if k.lod == 0:
        with k.use("navy"):
            rim(k, shape, -0.025, 0.025)
        with k.use("alu"):
            for q in (z + 0.12, z + h - 0.12):
                k.box(0.09, 0.075, 0.05, -0.01, 0, q, bottom=True)
    timetable(k, 0.42, 1.02, -0.27 if k.lod < 2 else -0.24, 0.86, 0, seed, "navy", notice="lime", t=0.05)


def stop_tram(k):
    panel_stop(k, tram_side(), "yellow", 7)


def stop_hev(k):
    colours(k, "zinc", "alu", "white", "blue", "black", "navy", "grey", "green", "plastic")
    k.material("lime", "#b7bf3a", rough=0.6)
    with k.use("zinc"):
        tube(k, 3.3, 0.045, n=10)
        foot(k, 0.045)
    train = shapely.union_all([rnd(1.0, 0.40, 0.09, 0.5, 0.28, 2), disc(0.055, 0.18, 0.05, 8), disc(0.055, 0.34, 0.05, 8), disc(0.055, 0.66, 0.05, 8), disc(0.055, 0.82, 0.05, 8), box(0.35, 0.47, 0.65, 0.51)]).difference(MultiPolygon([box(x, 0.28, x + 0.13, 0.41) for x in (0.08, 0.26, 0.44, 0.62, 0.80)]))
    y = -0.055
    name, part = box(-0.62, 2.78, 0.62, 3.10), rnd(0.42, 0.42, 0.03, 0, 2.50, 1)
    for side in (1, -1):
        with k.at(yaw=0 if side > 0 else 180):
            layers = [("navy", name), ("green", part)]
            if k.lod == 0:
                layers += [("white", MultiPolygon([*words(-0.52, 0.55, 2.91, 0.105, 3, 0.95, (3.0, 4.6)).geoms, *words(-0.52, 0.55, 2.825, 0.035, 8, 0.6).geoms])), ("white", rnd(0.38, 0.38, 0.02, 0, 2.50, 1).difference(rnd(0.36, 0.36, 0.015, 0, 2.50, 1))), ("white", moved(train, -0.15, 2.52, 0.30)), ("white", text("HÉV", 0.085, 0, 2.355, "bold", gap=0.06))]
            elif k.lod == 1:
                layers += [("white", box(-0.5, 2.88, 0.45, 2.99)), ("white", MultiPolygon([box(-0.14, 2.55, 0.14, 2.64), box(-0.1, 2.36, 0.1, 2.44)]))]
            picture(k, layers, y if k.lod < 2 else -0.02)
    if k.lod < 2:
        with k.use("alu"):
            rim(k, name, y, -y), rim(k, part, y, -y)
    if k.lod == 0:
        with k.use("zinc"):
            for z in (2.86, 3.0, 2.42, 2.58):
                k.box(0.13, 0.115, 0.025, 0, 0, z)
    timetable(k, 0.44, 0.95, 0, 1.02, -0.075 if k.lod < 2 else -0.06, 11, "blue", back=False, notice="lime")
    if k.lod == 0:
        timetable(k, 0.44, 0.95, 0, 1.02, 0.075, 15, "blue", front=False)


# ---- shelters ----
def shelter_of(k, w, benches):
    k.material("frame", "#23272a", rough=0.5, metal=0.3)
    k.material("roof", "#7d817e", rough=0.8, vary=0.12)
    k.material("under", "#c3c5c1", rough=0.7, vary=0.05)
    k.material("glass", "#8fa3a4", rough=0.06, kind="glass", pattern="lattice", size=(0.0015, 0.0015), line=0.00013)
    k.material("frost", "#cfd5d3", rough=0.5)
    k.material("seat", "#80603f", rough=0.7, pattern="planks", size=(2.4, 0.09), vary=0.12)
    colours(k, "white", "black", "blue", "navy", "grey", "alu")
    k.material("lime", "#b7bf3a", rough=0.6)
    k.material("tube", "#eef0ea", rough=0.5, kind="light", lit=0.7)
    inks(k, 0.32)
    x1, yb, yf = w / 2, 0.68, -0.75                                 # ends, back wall, front edge of the roof
    zr = 2.40
    if k.lod == 2:
        with k.use("frame"):
            k.box(w, yb - yf, 0.12, 0, (yb + yf) / 2, zr, bottom=True)
            for x in (-x1 + 0.05, x1 - 0.05):
                k.face([(x - 0.05, yb, 0), (x + 0.05, yb, 0), (x + 0.05, yb, zr), (x - 0.05, yb, zr)])
        for s in (90, -90):
            with k.at(x1 - 0.08, 0, 0, yaw=s):
                poster_on(k, poster_theatre, 1.2, 1.9, 0, 0.3, -0.06)
        return
    n = max(2, round(w / 2))
    posts = np.linspace(-x1 + 0.05, x1 - 0.05, n + 1)
    with k.use("frame"):
        for x in posts:
            k.box(0.08, 0.10, zr, x, yb - 0.05)
        k.box(w - 0.1, 0.07, 0.09, 0, yb - 0.05, zr - 0.13, bottom=True)                                          # beam below the roof
        if k.lod == 0:
            k.box(w - 0.1, 0.04, 0.05, 0, yb - 0.05, 0.16, bottom=True)
            for x in posts:
                k.beam((x, yb - 0.08, zr - 0.05), (x, yf + 0.12, zr + 0.055), 0.06, 0.09)                           # arms that carry the roof
        # roof: a thin plate that rises to the front; dark edge
        q = [(-x1 - 0.05, yf), (x1 + 0.05, yf), (x1 + 0.05, yb + 0.08), (-x1 - 0.05, yb + 0.08)]
        lift = lambda y: 0.10 * (yb - y) / (yb - yf)
        up, lo = [(*p, zr + 0.06 + lift(p[1])) for p in q], [(*p, zr + lift(p[1])) for p in q]
        for i in range(4):
            j = (i + 1) % 4
            k.face([lo[i], lo[j], up[j], up[i]])
    with k.use("roof"):
        k.face(up)
    with k.use("under"):
        k.face(lo[::-1])
    if k.lod == 0:
        with k.nocollide(), k.use("tube"):
            for i in range(n):
                k.box((posts[i + 1] - posts[i]) * 0.6, 0.06, 0.03, (posts[i] + posts[i + 1]) / 2, 0.15, zr - 0.005, bottom=True)
    for a, b in zip(posts[:-1], posts[1:]):
        k.flood((a + b) / 2, 0.10, zr - 0.10, 0.9)                  # the tubes light the bench, the board and the roof from below
    # glass: one sheet between two posts, held by small clamps, with a band of frosted stripes at the height of the eyes
    sheets = [((posts[i] + 0.05, yb - 0.05), (posts[i + 1] - 0.05, yb - 0.05)) for i in range(n)] + [((-x1 + 0.05, yb - 0.12), (-x1 + 0.05, yf + 0.55))]
    for a, b in sheets:
        L = math.dist(a, b)
        with k.along(a, b):
            if k.lod == 0:
                with k.use("glass"):
                    lay(k, box(0, 0.22, L, 2.25)), lay(k, box(-L, 0.22, 0, 2.25), 0.008, back=True)
                    with k.use("frost"):
                        rim(k, box(0, 0.22, L, 2.25), 0, 0.008)
                with k.nocollide(), k.use("frame"):
                    for z in (0.45, 1.95):
                        for x in (-0.01, L + 0.01):
                            k.box(0.09, 0.03, 0.06, x, 0.004, z, bottom=True)
            with k.nocollide(), k.use("frost"):
                for z in (1.32, 1.42, 1.52) if k.lod == 0 else (1.42,):
                    band = MultiPolygon([box(x, z, min(x + 0.10, L), z + 0.05) for x in np.arange(0, L - 0.03, 0.14)]) if k.lod == 0 else box(0, z, L, z + 0.06)
                    lay(k, band, -0.003), lay(k, shapely.affinity.scale(band, -1, 1, origin=(0, 0)), 0.011, back=True)
    for x, length in benches:
        with k.use("seat"):
            k.box(length, 0.38, 0.045, x, yb - 0.40, 0.435, bottom=True)
            if k.lod == 0:
                for i in range(4):                                  # four backs side by side
                    k.box(length / 4 - 0.06, 0.03, 0.34, x + (i - 1.5) * length / 4, yb - 0.14, 0.58, bottom=True)
        with k.use("frame"):
            for s in (-0.4, 0.4):
                k.box(0.05, 0.30, 0.435, x + s * length, yb - 0.40)
                if k.lod == 0:
                    k.beam((x + s * length, yb - 0.12, 0.40), (x + s * length, yb - 0.12, 0.9), 0.03, 0.03)
    # board with the map of the lines on the back wall
    with k.nocollide():
        timetable(k, 0.80, 1.05, -x1 + 0.75, 0.95, yb - 0.10, 21, "navy", back=False, notice=None)
    # lit case at the right end, one poster on each side
    with k.at(x1 - 0.09, (yb + yf) / 2 + 0.02, 0, yaw=90):
        cw, ch, z = 1.28, 2.0, 0.22
        with k.use("frame"):
            k.box(cw, 0.16, z + ch), k.box(cw + 0.02, 0.18, 0.06) if k.lod == 0 else None
        for s, d in ((0, poster_jazz), (180, poster_exhibition)):
            with k.at(yaw=s), k.nocollide():
                poster_on(k, d, 1.16, 1.75, 0, 0.32, -0.082)


def shelter(k):
    shelter_of(k, 4.0, [(0.25, 1.9)])


def shelter_long(k):
    shelter_of(k, 8.0, [(-1.2, 2.0), (1.55, 2.0)])


# ---- metro ----
def letter_m(w=0.62, h=0.56, t=0.125):
    """The M of the metro: straight strokes, the middle reaches the foot."""
    a, b = w / 2, h / 2
    return Polygon([(-a, -b), (-a, b), (-a + t * 1.05, b), (0, -b + t * 1.35), (a - t * 1.05, b), (a, b), (a, -b), (a - t, -b), (a - t, b - t * 2.0), (t * 0.42, -b), (-t * 0.42, -b), (-a + t, b - t * 2.0), (-a + t, -b)])


def metro_sign(k):
    k.material("post", "#8b9092", rough=0.5, metal=0.35)
    k.material("case", "#2b3a55", rough=0.5, metal=0.2)
    k.material("field", "#1f4f9c", rough=0.35, kind="light", lit=0.45)
    k.material("m", "#ecedea", rough=0.35, kind="light", lit=0.8)
    colours(k, "navy", "white", "plastic")
    s, t, z = 0.90, 0.20, 3.05
    with k.use("post"):
        tube(k, 2.62, 0.055, n=10, cap=None)
        foot(k, 0.055)
    body = rnd(s, s, 0.06, 0, z, 2) if k.lod == 0 else box(-s / 2, z - s / 2, s / 2, z + s / 2)
    with k.use("case"):
        rim(k, body, -t / 2, t / 2)
        if k.lod == 0:
            for f in (-1, 1):
                lay(k, body, f * t / 2, back=f > 0)
    for yaw in (0, 180):
        with k.at(yaw=yaw):
            field = rnd(s - 0.05, s - 0.05, 0.045, 0, z, 2) if k.lod == 0 else body
            picture(k, [("field", field), ("m", moved(letter_m(), 0, z))], -t / 2 - (0.004 if k.lod == 0 else 0), tol=0.001 if k.lod < 2 else 0.01)
            if k.lod < 2:
                plate = box(-0.45, 2.32, 0.45, 2.50)
                picture(k, [("navy", plate)] + ([("white", MultiPolygon(list(words(-0.38, 0.40, 2.375, 0.07, 6, 0.9, (3, 5)).geoms)))] if k.lod == 0 else []), -0.062)
                if k.lod == 0:
                    with k.use("post"):
                        rim(k, plate, -0.062, 0.0)


GRANITE = dict(rough=0.55, pattern="ashlar", size=(1.25, 0.6), line=0.006, vary=0.10)
IN, LONG, THICK, HIGH = 1.5, 5.0, 0.28, 0.92                        # half the width of the stairs, their length, thickness and height of the parapet
KERB, RAILING = 0.24, 1.08                                         # the other kind, round underpasses: height of the stone kerb and of the railing of upright bars on it


def metro_stairs_bars(k):
    """Stairs to an underpass, as at Astoria: a low kerb of stone and on it a railing of close upright bars of dark iron."""
    metro_stairs(k, KERB)
    k.material("bars", "#26292b", rough=0.5, metal=0.4, pattern="lattice", size=(0.115, 4.0), line=0.034)
    k.material("iron", "#26292b", rough=0.5, metal=0.4)
    m = IN + THICK / 2
    for a, b in (((-m, 0), (-m, LONG + THICK / 2)), ((-m, LONG + THICK / 2), (m, LONG + THICK / 2)), ((m, LONG + THICK / 2), (m, 0))):
        with k.along(a, b) as w:
            q, uv = [[0, 0, KERB], [w, 0, KERB], [w, 0, RAILING], [0, 0, RAILING]], [[0, 0], [w, 0], [w, RAILING - KERB], [0, RAILING - KERB]]
            with k.use("bars"):
                k.mesh(q, [[0, 1, 2], [0, 2, 3], [2, 1, 0], [3, 2, 0]], uv)
            if k.lod < 2:
                with k.use("iron"):
                    k.box(w + 0.06, 0.06, 0.045, w / 2, 0, RAILING - 0.045, bottom=True)
                    if k.lod == 0:
                        for x in np.linspace(0, w, 2 + round(w / 1.7)):
                            k.box(0.05, 0.05, RAILING - KERB, x, 0, KERB, top=False)


def metro_stairs_oval(k):
    """Entrance of the first underground railway on Vörösmarty tér: a parapet of pale stone with a row of upright oval openings between piers, and iron lamps with a yellow globe at its corners."""
    metro_stairs(k, HIGH, ("#b5a996", "#c2b8a7"))
    out, o = IN + THICK, 0.05
    k.material("stone", "#bdb19e", rough=0.6, vary=0.06)
    k.material("hole", "#4b443b", rough=0.95)
    k.material("rim", "#8f8371", rough=0.8)
    k.material("iron", "#2f5b47", rough=0.45, metal=0.3)
    k.material("globe", "#e8c061", rough=0.3, kind="light", lit=1.6)
    if k.lod == 2:
        return
    for a, b in (((-out, LONG + THICK), (-out, 0)), ((out, LONG + THICK), (-out, LONG + THICK)), ((out, 0), (out, LONG + THICK))):
        with k.along(a, b) as w:
            fields = max(1, round(w / 1.8)); step = w / fields
            with k.use("stone"):
                k.box(w + 2 * o, o, 0.11, w / 2, -o / 2, 0)
                for i in range(fields + 1):                            # piers between the fields, a whole one at each end
                    k.box(0.3, 0.035, HIGH - 0.11, min(max(i * step, 0.15), w - 0.15), -0.0175, 0.11, top=False)
            holes, rims = [], []
            for i in range(fields):
                n = int((step - 0.5) / 0.2)
                for j in range(n):
                    c = (i + 0.5) * step + (j - (n - 1) / 2) * 0.2
                    slot = lambda r: LineString([(c, 0.37), (c, 0.65)]).buffer(r, quad_segs=3 if k.lod == 0 else 1)
                    holes.append(slot(0.05))
                    rims.append(slot(0.075))
            picture(k, ([("rim", MultiPolygon(rims))] if k.lod == 0 else []) + [("hole", MultiPolygon(holes))], -0.004)
    for x, y in ((-1, 0), (1, 0), (-1, 1), (1, 1)):
        px, py, z = x * (IN + THICK / 2), THICK / 2 + y * LONG, HIGH + 0.08
        with k.use("iron"):
            if k.lod == 0:
                k.cylinder(0.085, 0.16, px, py, z, n=8, r1=0.05)
            k.cylinder(0.032, 0.92, px, py, z, n=6 if k.lod == 0 else 4)
            k.cylinder(0.075, 0.07, px, py, z + 0.92, n=8 if k.lod == 0 else 4)
        with k.use("globe"):
            k.sphere(0.145, px, py, z + 1.12, n=10 if k.lod == 0 else 6)


def metro_stairs(k, high=HIGH, stone=("#8c8880", "#a19d94")):
    """Origin: middle of the upper step; the stairs lead down towards +y.  high: of the parapet; stone: colours of the parapet and of its coping."""
    k.material("granite", stone[0], **GRANITE)
    k.material("coping", stone[1], rough=0.45, vary=0.08)
    k.material("steel", "#b9bdbe", rough=0.25, metal=0.8)
    k.material("edge", "#77746c", rough=0.7)
    for i, c in enumerate(("#57544e", "#42403b", "#302e2b", "#201f1d")):
        k.material(f"step{i}", c, rough=0.9)
    k.material("deep", "#0d0d0d", rough=1.0)
    k.material("glow", "#1a1712", rough=1.0, kind="light", lit=2.0)
    colours(k, "blue", "white")
    out = IN + THICK
    walls = [box(-out, 0, -IN, LONG), box(IN, 0, out, LONG), box(-out, LONG, out, LONG + THICK)]
    with k.use("granite"):
        k.prism(shapely.union_all(walls), 0, high, top=k.lod == 2)
    if k.lod < 2:
        o = 0.03
        with k.use("coping"):
            c = shapely.union_all([box(-out - o, -o, -IN + o, LONG + THICK + o), box(IN - o, -o, out + o, LONG + THICK + o), box(-out - o, LONG - o, out + o, LONG + THICK + o)])
            k.prism(c, high, high + 0.08, bottom=k.lod == 0)
    # the depth: steps that get darker, seen from above as strips that get narrower
    with k.use("deep"):
        k.flat(box(-IN, 0.62 if k.lod < 2 else 0, IN, LONG), 0.012)
    if k.lod < 2:
        y = 0.0
        for i, (a, b) in enumerate(((0.05, 0.15), (0.03, 0.13), (0.025, 0.11), (0.02, 0.105))):
            with k.use("edge"):
                k.flat(box(-IN, y, IN, y + a), 0.012)
            with k.use(f"step{i}"):
                k.flat(box(-IN, y + a, IN, y + a + b), 0.012)
            y += a + b
        with k.use("glow"):
            k.flat(box(-IN + 0.2, 3.2, IN - 0.2, 4.7), 0.016)
        with k.nocollide(), k.use("steel"):                         # handrails on the inner sides
            for s in (-1, 1):
                x = s * (IN - 0.075)
                k.tube([(x, -0.32, 0.60), (x, -0.30, 0.78), (x, 0.0, 0.80), (x, 1.3, 0.78), (x, 2.8, 0.05)], 0.021, 6 if k.lod == 0 else 4)
            if k.lod == 0:
                for yy in (0.0, 1.3):
                    for s in (-1, 1):
                        k.beam((s * (IN - 0.075), yy, 0.76), (s * IN, yy, 0.72), 0.014, 0.014)
        # name board on the wall at the far end, seen when one walks up to the stairs
        with k.at(0, LONG):
            board = box(-0.95, 0.34, 0.95, 0.62)
            picture(k, [("blue", board)] + ([("white", MultiPolygon([*words(-0.52, 0.85, 0.44, 0.08, 4, 0.9, (3, 5)).geoms, *shapely.get_parts(moved(letter_m(0.2, 0.18, 0.042), -0.74, 0.48))]))] if k.lod == 0 else []), -0.006)


def stair_edges():
    z, o = HIGH + 0.08, 0.03
    a, b, c = IN - o, IN + THICK + o, LONG + THICK + o
    return [[[-b, -o, z], [-b, c, z], "ledge"], [[-b, c, z], [b, c, z], "ledge"], [[b, c, z], [b, -o, z], "ledge"], [[-a, -o, z], [-a, LONG - o, z], "ledge"], [[-a, LONG - o, z], [a, LONG - o, z], "ledge"], [[a, LONG - o, z], [a, -o, z], "ledge"]]


def bar_edges():
    m, e = IN + THICK / 2, LONG + THICK / 2
    return [[[-m, 0, RAILING], [-m, e, RAILING], "rail"], [[-m, e, RAILING], [m, e, RAILING], "rail"], [[m, e, RAILING], [m, 0, RAILING], "rail"]]


def metro_lift(k):
    k.material("frame", "#6d7376", rough=0.4, metal=0.5)
    k.material("dark", "#2c3033", rough=0.5, metal=0.3)
    k.material("glass", "#8fa3a4", rough=0.06, kind="glass", pattern="lattice", size=(0.0015, 0.0015), line=0.00015)
    k.material("steel", "#a9adae", rough=0.3, metal=0.7, pattern="seams", size=(0.55, 3.0), line=0.006)
    k.material("inside", "#cfc9ba", rough=0.7, kind="light", lit=0.45)
    k.material("floor", "#8f8c85", rough=0.8)
    k.material("field", "#1f4f9c", rough=0.35, kind="light", lit=0.45)
    k.material("m", "#ecedea", rough=0.35, kind="light", lit=0.8)
    a, h = 1.1, 3.6
    if k.lod == 2:                                                  # open frame round the bright cabin, as from near by
        with k.use("frame"):
            k.box(2 * a + 0.16, 2 * a + 0.16, 0.16, 0, 0, h - 0.16)
            for x in (-a + 0.05, a - 0.05):
                for y in (-a + 0.05, a - 0.05):
                    k.box(0.12, 0.12, h - 0.16, x, y)
        with k.use("inside"):
            k.box(1.45, 1.30, 2.2, 0, 0.12)
        with k.use("steel"):
            lay(k, box(-0.55, 0.12, 0.55, 2.24), -a + 0.03)
        return
    with k.use("floor"):
        k.box(2 * a + 0.1, 2 * a + 0.1, 0.10)
    with k.use("frame"):
        for x in (-a + 0.05, a - 0.05):
            for y in (-a + 0.05, a - 0.05):
                k.box(0.10, 0.10, h - 0.25, x, y, 0.10)
        k.box(2 * a + 0.16, 2 * a + 0.16, 0.16, 0, 0, h - 0.16, bottom=True)
        for z in (0.10, 2.38) if k.lod == 0 else (2.38,):
            for i in range(4):
                with k.at(yaw=90 * i):
                    k.box(2 * a - 0.2, 0.08, 0.09, 0, -a + 0.05, z, bottom=True)
    with k.use("dark"):                                             # the shaft: guides and the cabin that waits on this level
        k.box(1.5, 1.35, 0.1, 0, 0.12, 2.25, bottom=True)
        if k.lod == 0:
            for x in (-0.82, 0.82):
                k.box(0.06, 0.10, h - 0.3, x, 0.12, 0.1)
            k.tube([(0.1, 0.12, 2.35), (0.1, 0.12, 3.44)], 0.012, 4, caps=False), k.tube([(-0.1, 0.12, 2.35), (-0.1, 0.12, 3.44)], 0.012, 4, caps=False)
    with k.use("inside"):
        k.box(1.45, 1.30, 2.12, 0, 0.12, 0.13)
    with k.use("steel"):
        lay(k, box(-0.55, 0.12, 0.55, 2.24), -a + 0.03)
        if k.lod == 0:
            rim(k, box(-0.55, 0.12, 0.55, 2.24), -a + 0.03, -a + 0.09)
    if k.lod == 0:
        with k.use("glass"):
            for i in range(4):
                with k.at(yaw=90 * i):
                    parts = [box(-a + 0.1, 0.19, a - 0.1, 2.38)] if i else [box(-a + 0.1, 0.19, -0.55, 2.38), box(0.55, 0.19, a - 0.1, 2.38)]
                    for g in [*parts, box(-a + 0.1, 2.47, a - 0.1, h - 0.16)]:
                        lay(k, g, -a + 0.04), lay(k, shapely.affinity.scale(g, -1, 1, origin=(0, 0)), -a + 0.05, back=True)
        with k.use("dark"):
            k.box(0.12, 0.03, 0.22, 0.82, -a - 0.0, 1.0, bottom=True)
            lay(k, box(-0.004, 0.14, 0.004, 2.22), -a + 0.028)
    for yaw in (0, 180):
        with k.at(yaw=yaw):
            picture(k, [("field", rnd(0.62, 0.62, 0.04, 0, 2.92, 1)), ("m", moved(letter_m(0.42, 0.38, 0.085), 0, 2.92))], -a - 0.02)
            if k.lod == 0:
                with k.use("dark"):
                    rim(k, rnd(0.62, 0.62, 0.04, 0, 2.92, 1), -a - 0.02, -a + 0.05)


KINDS = {n: globals()[n] for n in ("stop_bus", "stop_tram", "stop_trolley", "stop_hev", "shelter", "shelter_long", "metro_sign", "metro_stairs", "metro_stairs_bars", "metro_stairs_oval", "metro_lift")}


def shelter_edges(w, benches):
    out = []
    for x, length in benches:
        for y in (0.09, 0.47):
            out.append([[x - length / 2, y, 0.48], [x + length / 2, y, 0.48], "bench"])
    a, f, b = w / 2 + 0.05, -0.75, 0.76
    zf, zb = 2.56, 2.40 + 0.06 - 0.10 * 0.08 / 1.43
    return out + [[[-a, f, zf], [a, f, zf], "ledge"], [[a, f, zf], [a, b, zb], "ledge"], [[a, b, zb], [-a, b, zb], "ledge"], [[-a, b, zb], [-a, f, zf], "ledge"]]


INFO = {"shelter": shelter_edges(4.0, [(0.25, 1.9)]), "shelter_long": shelter_edges(8.0, [(-1.2, 2.0), (1.55, 2.0)]), "metro_stairs": stair_edges(), "metro_stairs_bars": bar_edges(), "metro_stairs_oval": stair_edges(),
        ("shelter", "solid"): 0, ("shelter_long", "solid"): 0}        # only level 0 has the sheets of glass


if __name__ == "__main__":
    run(KINDS, INFO)
