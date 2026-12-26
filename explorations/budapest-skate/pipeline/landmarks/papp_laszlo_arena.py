"""Papp Laszlo Budapest Sportarena (KOZTI, 2003): a flattened pebble of silver sheet metal on a terrace.

Origin: middle of the outline on the map; the front looks to the square in the south (towards -y). z = 0 is the square.
Dimensions
  outline   OpenStreetMap w25266203, 170.9 x 123.6 m (the 44 points of the map are used)
  height    34 m (reference; photograph 02 gives 33 m when the 171 m are taken as measure)
  section   read off the left outline of photograph 02: widest 11 m above the ground, 5 m further in at 20 m, 33 m further in at 31 m
  glass     the shell rises from the ground at x = -38, is highest at x = 36 (about 9.5 m) and comes down again at x = 80 (photograph 02)
  louvres   dark band round the western end, 19.5 to 25 m up (photographs 02, 04, 05), a lower one towards the west (05)
  terrace   photographs 04, 05, 07, 09, 11: on columns on the side of the streets, with broad stairs down to the square
  roof      photograph 01 from the air: the ribs of the two long sides meet in a long curved line (SPINE) like the halves of a coffee bean
  square    photographs 01 and 06: steel and glass wedges (box offices w422419360, sports museum w422419398) and small ones over stairs and shafts; their plans are on the map,
            the heights come from photograph 06 (9.5 m at the tall corner, the doors taken as 3 m) and are guessed for the small ones
Guessed: width (8 m, so that it stays off the road in the west) and height (4.6 m) of the terrace, the hall behind the glass (only a dark glass wall 7 m behind the edge), the roof (only seen from far away in photograph 01).

    python landmarks/papp_laszlo_arena.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit.kit import preview
from kit.site import Site
from landmarks import shared_group8 as s8
from landmarks import shared_group12 as g12
from landmarks.shared_ground import Ground

s8.CLEAR.add("rib")                                             # the corners of the skin lie inside the bars on it: these must not darken them
SITE = Site(4911.02, 457.28, 192.3)
G = Ground(4911.02, 457.28, 192.3, g12.ground("papp_laszlo_arena"))      # height of the ground above the zero level
SECTION = [(-0.6, 5.2), (5.0, 1.5), (11.0, 0.0), (15.5, 1.5), (19.5, 4.6), (25.0, 11.5), (28.0, 19.0), (30.6, 29.5), (32.6, 42.0), (33.8, 54.0)]      # height, distance behind the outline on the short axis
HALF = 61.8                                     # short half axis
TOP = 34.0
PLACES = 44                                     # ribs of the shell
DECK, WIDE = 4.6, 8.0
OUTLINE = np.array(SITE.outline("w25266203").exterior.coords)[:-1]


def materials(k):
    k.material("sheet", "#9a9b9a", rough=0.4, metal=0.45, pattern="corrugated", size=(1.2, 7.0), color2="#5f6160", vary=0.07, line=0.1)
    k.material("top", "#93979a", rough=0.5, metal=0.35, pattern="corrugated", size=(1.2, 12.0), color2="#606467", vary=0.06, line=0.1)
    k.material("rib", "#5f6263", rough=0.45, metal=0.4, vary=0.04)
    k.material("louvre", "#4d5153", rough=0.6, metal=0.2, pattern="bands", size=(0.22, 0.3), color2="#23272a", vary=0.08)
    k.material("glass", "#1c2426", rough=0.08, kind="window", pattern="panes", size=(2.2, 3.0), color2="#767c7e", line=0.08, lit=0.7)
    k.material("soffit", "#8a8e90", rough=0.6, metal=0.2, vary=0.05)
    k.material("concrete", "#a9a498", rough=0.9, pattern="ashlar", size=(4.0, 1.6), color2="#858075", vary=0.1, line=0.012)
    k.material("floor", "#a7a297", rough=0.9, pattern="paving", size=(0.8, 0.8), color2="#87827a", vary=0.08, line=0.012)
    k.material("step", "#b0aca1", rough=0.9, vary=0.08)
    k.material("dark", "#3b3d3c", rough=0.9, vary=0.08)
    k.material("rail", "#8e9496", rough=0.45, metal=0.5, vary=0.04)
    k.material("steel", "#8d8e8f", rough=0.38, metal=0.45, pattern="ashlar", size=(2.2, 1.5), color2="#66686a", vary=0.05, line=0.012)
    k.material("clear", "#4d6068", rough=0.06, kind="window", pattern="panes", size=(1.35, 2.4), color2="#a7adae", line=0.06, lit=0.8)
    k.material("glassroof", "#6e7f87", rough=0.12, metal=0.1, pattern="panes", size=(1.35, 2.6), color2="#a9afb1", line=0.09, vary=0.05)
    k.material("counter", "#c9c8c2", rough=0.7, pattern="ashlar", size=(1.6, 3.0), color2="#9d9c97", vary=0.04, line=0.02)
    k.material("lamp", "#f3ead2", kind="light", lit=0.8)


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def lift(p):
    """Height of the lower edge of the shell above the square at the points p of the outline."""
    x = p[:, 0]
    up = 9.5 * smooth((x + 38) / 74) * smooth((84 - x) / 42)
    return np.where(p[:, 1] < 8, up, 0.0) * smooth((8 - p[:, 1]) / 20)


def spine(p):
    """The point of the ridge line that belongs to each point of the outline: the ridge runs along the building in a flat S."""
    x = p[:, 0] * 0.54
    return np.column_stack([x, -8.0 * np.sin(np.clip(x / 46.0, -1, 1) * math.pi / 2)])


def back(p, d):
    """Points d behind the outline (measured on the short axis): each rib runs from the outline to its point on the ridge line."""
    f = np.broadcast_to(np.asarray(d, float) / HALF, len(p))[:, None]
    return p + (spine(p) - p) * f


def sink(p, z):
    """How much lower the roof lies towards both ends of the ridge."""
    return 3.4 * (p[:, 0] / 85.4) ** 2 * smooth((z - 24.0) / 7.0)


def shell(k):
    n = PLACES * (4, 2, 1)[k.lod]
    i0 = np.argmin(np.hypot(*(OUTLINE - [0, -HALF]).T))
    p = g12.resample(np.roll(OUTLINE, -i0, axis=0), n)
    z0 = lift(p)
    zs, ds = np.array(SECTION).T
    rows = []
    for j, (z, d) in enumerate(SECTION if k.lod < 2 else [SECTION[i] for i in (0, 2, 4, 6, 8)]):
        h = np.where(z0 > 0.01, np.maximum(z, z0 + (z + 0.6) / 11.6 * (11 - z0)), z) if z < 11 else np.full(n, z)
        rows.append(np.column_stack([back(p, np.interp(h, zs, ds)), h - sink(p, h)]))
    run = np.concatenate([[0], np.cumsum(np.hypot(*(np.roll(p, -1, 0) - p).T))])
    g = np.stack(rows)
    dv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(g, axis=0), axis=2).mean(1))])
    uv = np.stack([np.broadcast_to(run, (len(g), n + 1)), np.broadcast_to(dv[:, None], (len(g), n + 1))], -1)
    closed = np.concatenate([g, g[:, :1]], axis=1)
    # where the bands of louvres lie: in the band of rows, on the western part
    ang = np.degrees(np.arctan2(p[:, 1] / HALF, p[:, 0] / 85.4)) % 360
    west, low = (ang > 128) & (ang < 262), (ang > 120) & (ang < 200)
    for j in range(len(g) - 1):
        z = SECTION[j][0] if k.lod < 2 else None
        holes = west if z == 19.5 else low if z == 11.0 else np.zeros(n, bool)
        for on, mat in ((False, "sheet" if j < len(g) - 4 or k.lod == 2 and j < 2 else "top"), (True, "louvre")):
            if k.lod == 2 and on:
                continue
            idx = np.flatnonzero(holes == on)
            if not len(idx):
                continue
            with k.use(mat):
                for part in np.split(idx, np.flatnonzero(np.diff(idx) != 1) + 1):
                    s = np.append(part, part[-1] + 1)
                    q = closed[j:j + 2, s]
                    s8_grid(k, q, uv[j:j + 2, s])
    with k.use("top"):
        ring, top = g[-1], np.column_stack([spine(p), np.full(n, TOP) - sink(p, np.full(n, TOP))])
        wide = np.linalg.norm(np.roll(ring, -1, 0) - ring, axis=1).mean()
        for i in range(n):
            j = (i + 1) % n
            k.mesh([ring[i], ring[j], top[j], top[i]], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [wide, 0], [wide, 8], [0, 8]], n=[[0, 0, 1]] * 4)
    if k.lod < 2:                                                   # ribs, and a level line over the widest part
        with k.use("rib"):
            for i in range(0, n, n // PLACES):
                for a, b in zip(g[:-1, i], g[1:, i]):
                    k.beam(a, b, 0.24, 0.3, caps=False)
            for j in (2, 4, 5):
                for a, b in zip(closed[j, :-1], closed[j, 1:]):
                    k.beam(a, b, 0.2, 0.26, caps=False)
    return p, z0, g[0]


def s8_grid(k, rows, uv):
    """Patch of the shell with smooth normals taken from the shape itself (so that neighbouring patches meet without an edge)."""
    r, c = rows.shape[:2]
    v = rows.reshape(-1, 3)
    n = np.column_stack([v[:, 0] / 85.4 ** 2, v[:, 1] / HALF ** 2, (v[:, 2] - 11) / 23.0 ** 2])
    n /= np.linalg.norm(n, axis=1)[:, None]
    f = []
    for i in range(r - 1):
        for j in range(c - 1):
            a = i * c + j
            f += [[a, a + 1, a + c + 1], [a, a + c + 1, a + c]]
    k.mesh(v, f, uv=uv.reshape(-1, 2), n=n)


def foyer(k, p, z0, edge):
    """Glass wall under the raised edge of the shell, its ceiling, doors, columns."""
    idx = np.flatnonzero(z0 > 0.02)
    order = np.argsort(np.unwrap(np.arctan2(p[idx, 1], p[idx, 0])))
    idx = idx[order]
    e = edge[idx]
    inner = p[idx] * (1 - 13.0 / HALF)
    up = z0[idx]
    a, b = g12.at_height(inner, -0.6), g12.at_height(inner, up + 1.6)
    with k.use("glass"):
        g12.quad_strip(k, a, b)
    with k.use("soffit"):
        g12.quad_strip(k, b, e)
    with k.use("floor"):
        g12.quad_strip(k, g12.at_height(e[:, :2], 0.05), g12.at_height(inner, 0.05))
    if k.lod == 0:
        with k.use("rib"):
            for i in range(3, len(idx) - 3, 3):
                m = (inner[i] + e[i, :2]) / 2
                if up[i] > 2.5:
                    k.lathe([(0.32, 0), (0.32, up[i] + 1.2)], 10, m[0], m[1], 0)


def terrace(k):
    """Walk on columns along the western, northern and eastern side, with a stair down to the square at both ends."""
    n = (96, 48, 24)[k.lod]
    p = g12.resample(OUTLINE, 720)
    ang = np.degrees(np.arctan2(p[:, 1] / HALF, p[:, 0] / 85.4)) % 360
    p = p[np.argsort(ang)]
    ang = np.sort(ang)
    q = p[(ang > 8) & (ang < 196)]
    q = q[np.linspace(0, len(q) - 1, n + 1).astype(int)]
    t = np.gradient(q, axis=0)
    t /= np.hypot(*t.T)[:, None]
    nrm = np.column_stack([t[:, 1], -t[:, 0]])
    o, i = q + nrm * WIDE, q - nrm * 4.5
    with k.use("floor"):
        g12.quad_strip(k, g12.at_height(o, DECK), g12.at_height(i, DECK))
    with k.use("concrete"):
        g12.quad_strip(k, g12.at_height(o, DECK - 1.5), g12.at_height(o, DECK))
        g12.quad_strip(k, g12.at_height(i, DECK - 0.5), g12.at_height(o, DECK - 0.5))        # underside
        m = q + nrm * (WIDE - 0.6)
        g12.quad_strip(k, g12.at_height(m, DECK - 0.5), g12.at_height(m, DECK - 1.5)) if k.lod == 0 else None
    with k.use("dark"):                                             # wall of the lower floor
        w = q - nrm * 1.0
        g12.quad_strip(k, g12.at_height(w, -0.6), g12.at_height(w, DECK - 0.5))
    if k.lod == 2:
        return
    with k.use("concrete"):
        for j in range(1, n, (4, 2)[k.lod]):
            with k.at(*(q[j] + nrm[j] * (WIDE - 1.6)), 0, yaw=math.degrees(math.atan2(t[j][1], t[j][0]))):
                k.box(0.7, 0.7, DECK + 0.1, 0, 0, -0.6, top=False)
        for j, s in ((0, -1), (n, 1)):                              # stairs at the ends, as wide as the terrace
            with k.at(*((o[j] + (q[j] - nrm[j] * 1.0)) / 2), 0, yaw=math.degrees(math.atan2(t[j][1], t[j][0])) + (-90 if s > 0 else 90)):
                w, steps, tread = WIDE + 1.0, 27, 0.34
                run = steps * tread
                with k.use("step"):
                    if k.lod == 0:
                        for c in range(steps):
                            z = DECK - (c + 1) * DECK / steps
                            y = c * tread
                            k.face([[w / 2, y, z], [w / 2, y + tread, z], [-w / 2, y + tread, z], [-w / 2, y, z]])
                            k.face([[w / 2, y, z], [-w / 2, y, z], [-w / 2, y, z + DECK / steps], [w / 2, y, z + DECK / steps]])
                    else:
                        k.face([[w / 2, 0, DECK], [w / 2, run, 0], [-w / 2, run, 0], [-w / 2, 0, DECK]])
                for x in (-w / 2, w / 2):                           # cheeks
                    k.prism([(x - 0.25, 0), (x + 0.25, 0), (x + 0.25, run), (x - 0.25, run)], -0.6, 0.02)
                    v = [(0, 0), (run, 0), (run, 0.5), (0, DECK + 0.5)]
                    for e in (-0.25, 0.25):
                        f = [[x + e, y, z] for y, z in v]
                        k.face(f if e > 0 else f[::-1])
                    k.face([[x - 0.25, 0, DECK + 0.5], [x + 0.25, 0, DECK + 0.5], [x + 0.25, run, 0.5], [x - 0.25, run, 0.5]])
                    k.face([[x - 0.25, run, 0], [x + 0.25, run, 0], [x + 0.25, run, 0.5], [x - 0.25, run, 0.5]][::-1])
                if k.lod == 0:
                    with k.use("rail"):
                        for x in (-w / 2, 0, w / 2):
                            up = 0.5 if x else 0.0
                            k.tube([(x, 0, DECK + up + 0.55), (x, run, up + 0.55)] if x else [(x, 0.2, DECK + 0.85), (x, run, 0.95)], 0.045, 5)
                            for c in range(5):
                                f = c / 4
                                k.box(0.07, 0.07, 0.55 if x else 0.9, x, 0.2 + (run - 0.3) * f, DECK * (1 - f) + up * 0.98, top=False)
    with k.use("concrete"):
        e = o - nrm * 0.3
        g12.quad_strip(k, g12.at_height(o, DECK), g12.at_height(o, DECK + 0.35)); g12.quad_strip(k, g12.at_height(o, DECK + 0.35), g12.at_height(e, DECK + 0.35)); g12.quad_strip(k, g12.at_height(e, DECK + 0.35), g12.at_height(e, DECK))
    if k.lod == 0:
        with k.use("rail"):
            c = o - nrm * 0.15
            for z in (DECK + 0.72, DECK + 1.1):
                for a, b in zip(c[:-1], c[1:]):
                    k.beam([*a, z], [*b, z], 0.06, 0.06, caps=False)
            for a in c:
                k.box(0.07, 0.07, 0.75, a[0], a[1], DECK + 0.35, top=False)
    for j in range(4, n, max(1, n // 12)):                          # lamps on posts
        c = q[j] + nrm[j] * (WIDE - 0.8)
        if k.lod == 0:
            with k.use("rail"):
                k.lathe([(0.09, 0), (0.06, 5.5)], 6, c[0], c[1], DECK)
        with k.use("lamp"):
            k.lathe([(0.0, 5.45), (0.5, 5.6), (0.0, 5.75)], 8, c[0], c[1], DECK)
        k.lamp(c[0], c[1], DECK + 5.2, 26)


# corner points on the map, counter-clockwise, and at each the height of the metal and of the glass above it; the tall corner is the last one
PAVILIONS = {
    "w422419360": ([(124.6, -104.3), (67.9, -138.1), (72.3, -142.2), (125.9, -120.9)], [6.6, 2.0, 2.0, 7.9], [8.2, 4.4, 4.4, 9.5]),
    "w422419398": ([(13.8, -98.3), (-1.6, -105.4), (-12.6, -143.9), (-6.8, -152.3)], [7.9, 6.4, 2.0, 2.0], [9.5, 8.0, 4.4, 4.4])}
WEDGES = {"w422419362": [(37.2, -105.0), (41.4, -107.8), (49.6, -104.7), (47.8, -93.9)], "w422419363": [(82.1, -86.8), (86.0, -89.8), (94.4, -86.7), (92.8, -75.8)],
          "w422419364": [(88.9, -96.1), (92.1, -103.7), (104.6, -90.3)], "w422419365": [(119.1, -71.7), (123.6, -82.3), (130.0, -77.1)], "w422419366": [(41.6, -127.2), (56.9, -122.1), (53.8, -114.0)],
          "w422419367": [(23.3, -156.8), (27.5, -160.0), (35.5, -157.0), (33.7, -146.2)], "w422419371": [(-27.1, -109.2), (-20.8, -124.7), (-18.7, -105.8)],
          "w422419384": [(140.4, 37.8), (146.6, 32.5), (155.1, 39.6), (152.3, 53.8)]}


def upright(k, a, b, za, zb, zc, zd, mat):
    """Wall from a to b, from za, zb below to zc, zd above (heights at a and at b)."""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    v = [[*a, za], [*b, zb], [*b, zd], [*a, zc]]
    with k.use(mat):
        k.mesh(v, [[0, 1, 2], [0, 2, 3]], uv=[[0, za], [L, zb], [L, zd], [0, zc]])


def pavilion(k, foot, metal, glass):
    """Wedge of steel sheets with a strip of glass above and a glass roof; the long side beside the tall corner is cut open under a slanting ceiling, with the box offices at its back."""
    n = len(foot)
    tall = int(np.argmax(glass))
    metal, glass = ([h + G(*f) for h, f in zip(hs, foot)] for hs in (metal, glass))
    for i in range(n):
        j = (i + 1) % n
        a, b = np.array(foot[i]), np.array(foot[j])
        L = float(np.hypot(*(b - a)))
        upright(k, a, b, metal[i], metal[j], glass[i], glass[j], "clear")
        long = L > 35 and tall in (i, j)
        if not long or k.lod == 2:
            upright(k, a, b, -0.8, -0.8, metal[i], metal[j], "steel")
            continue
        t = (b - a) / L if tall == i else (a - b) / L               # along the wall away from the tall corner
        o = np.array([t[1], -t[0]]) if tall == i else np.array([-t[1], t[0]])
        c, hc = a if tall == i else b, metal[tall]
        far = min(metal)
        z0 = max(G(*(c + t * 1.0)), G(*(c + t * 24.0))) + 0.05        # floor under the slanting ceiling
        at = lambda s: hc + (far - hc) * s / L
        P = lambda s, q, z: [*(c + t * s + o * q), z]
        u = np.subtract(foot[(tall + 1) % n if j == tall else tall - 1], c)
        turn = math.acos(float(u @ t) / math.hypot(*u))             # angle of the tall corner: the recess must stay inside it
        s1, deep = 24.0, 4.2
        s0 = 0.5 + max(0.5, deep / math.tan(turn))
        up0, up1, zb = at(s0) - 0.9, z0 + 2.7, z0 + 2.7
        def put(*p, mat="steel", uv=None):
            with k.use(mat):
                k.face(list(p) if tall == i else list(p)[::-1])
        put(P(0, 0, -0.8), P(s0, 0, -0.8), P(s0, 0, at(s0)), P(0, 0, at(0)))
        put(P(s0, 0, up0), P(s1, 0, up1), P(s1, 0, at(s1)), P(s0, 0, at(s0)))
        put(P(s1, 0, -0.8), P(L, 0, -0.8), P(L, 0, at(L)), P(s1, 0, at(s1)))
        put(P(s0, -deep, zb), P(s1, -deep, zb), P(s1, 0, up1), P(s0, 0, up0), mat="soffit")
        put(P(s0, -deep, z0 - 0.2), P(s1, -deep, z0 - 0.2), P(s1, -deep, zb), P(s0, -deep, zb), mat="counter")
        put(P(s1, -deep, z0 - 0.2), P(s1, 0, z0 - 0.2), P(s1, 0, up1), P(s1, -deep, zb), mat="clear")
        put(P(s0, 0, z0 - 0.2), P(s0, -deep, z0 - 0.2), P(s0, -deep, zb), P(s0, 0, up0), mat="clear")
        put(P(s0, 0, z0), P(s1, 0, z0), P(s1, -deep, z0), P(s0, -deep, z0), mat="floor"); put(P(s0, 0, -0.8), P(s1, 0, -0.8), P(s1, 0, z0), P(s0, 0, z0), mat="floor")
        if k.lod == 0:
            for s in np.arange(s0 + 2.5, s1 - 1.5, 2.0):            # windows of the box offices and their counter
                put(P(s, -deep + 0.03, z0 + 1.15), P(s + 0.9, -deep + 0.03, z0 + 1.15), P(s + 0.9, -deep + 0.03, z0 + 2.2), P(s, -deep + 0.03, z0 + 2.2), mat="glass")
            put(P(s0 + 1.5, -deep + 0.35, z0 + 1.05), P(s1 - 1.0, -deep + 0.35, z0 + 1.05), P(s1 - 1.0, -deep, z0 + 1.05), P(s0 + 1.5, -deep, z0 + 1.05), mat="rib")
            put(P(s0 + 1.5, -deep + 0.35, z0 + 0.93), P(s1 - 1.0, -deep + 0.35, z0 + 0.93), P(s1 - 1.0, -deep + 0.35, z0 + 1.05), P(s0 + 1.5, -deep + 0.35, z0 + 1.05), mat="rib")
        q = c + t * 10 - o * 1.5
        k.lamp(q[0], q[1], z0 + 3.4, 14)
    top = [[*f, g] for f, g in zip(foot, glass)]
    roof(k, foot, glass, "glassroof")
    if k.lod == 0:
        with k.use("rib"):
            for i in range(n):
                k.beam(top[i], top[(i + 1) % n], 0.14, 0.14, caps=False)
                k.beam([*foot[i], metal[i]], [*foot[(i + 1) % n], metal[(i + 1) % n]], 0.1, 0.1, caps=False)


def roof(k, foot, z, mat):
    """Glass roof over three or four corners of different heights."""
    p = np.array([[*f, h] for f, h in zip(foot, z)])
    a = p[1] - p[0]
    a /= np.hypot(*a[:2])
    uv = np.column_stack([(p - p[0])[:, :2] @ a[:2], (p - p[0])[:, :2] @ np.array([-a[1], a[0]])])
    with k.use(mat):
        k.mesh(p, [[0, 1, 2], [0, 2, 3]] if len(p) == 4 else [[0, 1, 2]], uv=uv)


def wedge(k, foot):
    """Small wedge of glass over a stair or a shaft: flat at its first corner, tallest at its last one, so that one can ride up on it."""
    top = [0.25, 2.2, 3.6] if len(foot) == 3 else [0.9, 0.35, 2.6, 3.9]
    n = len(foot)
    top = [h + G(*f) for h, f in zip(top, foot)]
    area = sum(foot[i][0] * foot[(i + 1) % n][1] - foot[(i + 1) % n][0] * foot[i][1] for i in range(n))
    assert area > 0, foot                                           # counter-clockwise
    for i in range(n):
        j = (i + 1) % n
        low = [min(G(*foot[q]) + 0.4, top[q]) for q in (i, j)]
        upright(k, foot[i], foot[j], -0.8, -0.8, *low, "steel")
        upright(k, foot[i], foot[j], *low, top[i], top[j], "clear")
        if k.lod == 0:
            with k.use("rib"):
                k.beam([*foot[i], top[i]], [*foot[j], top[j]], 0.14, 0.14, caps=False)
    roof(k, foot, top, "glassroof")


def square(k):
    """What stands on the square before the arena."""
    for foot, metal, glass in PAVILIONS.values():
        pavilion(k, foot, metal, glass)
    for foot in WEDGES.values():
        wedge(k, foot)


def build(k):
    materials(k)
    p, z0, edge = shell(k)
    foyer(k, p, z0, edge)
    terrace(k)
    square(k)
    for i in range(0, 360, 24):
        a = math.radians(i)
        k.flood(98 * math.cos(a), 74 * math.sin(a), 0.6 if math.sin(a) < -0.2 else DECK + 0.6, 60)
    for x in range(-20, 71, 15):
        k.lamp(x, -44, 5.0, 60)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("papp_laszlo_arena", build, smallest=0.4, e=4911.02, n=457.28, front=192.3, ground=g12.ground("papp_laszlo_arena"), replaces=["w25266203", *PAVILIONS, *WEDGES], rays=(56, 32, 24),
                  info={"name": "Papp László Budapest Sportaréna", "name_en": "Papp Laszlo Budapest Sports Arena", "year": 2003, "architect": "KÖZTI"})
