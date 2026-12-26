"""Elisabeth Lookout on the Janos hill, 1908-1910 by Frigyes Schulek.              run: python landmarks/elisabeth_lookout.py

Frame: origin = middle of the tower, front looks east (85.4 degrees), z = 0 at the paving round it: the middle height of the hilltop 14 m from the tower.
Looked up: height 23.5 m (Wikipedia), radii 8.6, 4.0, 2.6 and 1.2 m of the four steps (map). From photograph 01 (scaled with the lowest width): terraces at 8.7, 15.6 and 19.9 m, parapets 1.1 m,
six flat buttresses with pinnacles, groups of three windows, 8 piers with three corbelled arches between each two, gallery of open arches with round holes above, round lantern with a low dome;
photograph 05: the lantern with its corbel table and the iron winding stair beside it. Photographs 01 and 04 show the same outer stair and round steps on opposite sides, so the plan is
turned by half a circle for the back: a guess for the side that no photograph shows.
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import export  # noqa: E402
from kit.kit import arched, rect, round_  # noqa: E402
from shared_4 import light_weight  # noqa: E402
from shared_14 import arcs, on, place, relief, sheet  # noqa: E402
from shared_ground import Ground  # noqa: E402

R1, R2, R3, R4 = 8.35, 3.6, 2.72, 1.12                               # radii of the four steps
T1, T2, T3, TOP = 8.7, 15.6, 19.9, 23.4                              # floors of the terraces, top of the dome
DOOR = 3.6                                                           # floor of the upper storey, reached by the outer stairs
FOOT = -1.0


def materials(k):
    k.material("smooth", "#a8a396", pattern="ashlar", size=(1.0, 0.48), line=0.01, color2="#7b7669", vary=0.16, rough=0.92)
    k.material("trim", "#aeaa9d", vary=0.1, rough=0.9)
    k.material("rock", "#8d877a", pattern="rustic", size=(0.95, 0.5), line=0.03, color2="#6b665a", color3="#867868", vary=0.42, rough=0.95)
    k.material("rough", "#827d71", pattern="rustic", size=(0.75, 0.62), line=0.05, color2="#625d52", color3="#776a5b", vary=0.5, rough=0.96)
    k.material("paving", "#96918a", pattern="paving", size=(0.8, 0.8), line=0.012, color2="#847e70", vary=0.14, rough=0.95)
    k.material("shade", "#6e695e", vary=0.1, rough=0.95)
    k.material("glass", "#2a3036", rough=0.12, kind="window", pattern="panes", size=(0.8, 1.0), color2="#3f3128", line=0.05, lit=0.35)
    k.material("frame", "#43352b", rough=0.6)
    k.material("door", "#5a4230", pattern="planks", size=(0.16, 3.0), line=0.012, color2="#35261b", vary=0.12, rough=0.75)
    k.material("iron", "#33332f", rough=0.5, metal=0.6)
    k.material("fence", "#33332f", pattern="lattice", size=(1.0, 1.0), line=0.2, rough=0.5, metal=0.4)
    k.material("flag", "#a8a49c", rough=0.9)
    k.material("flag_red", "#96352f", rough=0.9)
    k.material("flag_green", "#3c6a4c", rough=0.9)


def parapet(k, r, z, h, n, hole, thick=0.28, start=0.0, sweep=360.0, square=False):
    """Round parapet with a hole in every piece; coping and foot run through."""
    a0, a1 = start, start + sweep
    if k.lod == 2:
        with k.use("trim"):
            k.lathe([(r, z - 0.1), (r, z + h), (r - thick, z + h), (r - thick, z)], 14, a0=a0, a1=a1, crease=20)
        return
    with k.use("trim"):
        m = n if k.lod == 0 else n // 2
        for i, L in arcs(k, r, start, sweep, m):
            holes = [round_(L / 2, z + h * 0.47, hole, n=8, fill="open")] if k.lod == 0 else []
            k.wall(L, h, holes, thick, z=z)
            slip = thick * math.tan(math.radians(sweep / m / 2))           # the pieces of the inner side are shorter
            face = box(slip, z, L - slip, z + h)
            if k.lod == 0:
                p = holes[0][0]
                sheet(k, face.difference(p), thick, back=True)
                if square:
                    q = 0.36
                    relief(k, Polygon([(L / 2 - q, z + h * 0.47 - q), (L / 2 + q, z + h * 0.47 - q), (L / 2 + q, z + h * 0.47 + q), (L / 2 - q, z + h * 0.47 + q)]).difference(p.buffer(0.1, join_style="mitre")), 0.05)
                else:
                    relief(k, p.buffer(0.11, join_style="mitre").difference(p), 0.05)
            else:
                sheet(k, face, thick, back=True)
        k.lathe([(r + 0.0, z + h - 0.02), (r + 0.07, z + h + 0.03), (r + 0.07, z + h + 0.12), (r - thick / 2, z + h + 0.2), (r - thick - 0.07, z + h + 0.12), (r - thick - 0.07, z + h + 0.03), (r - thick, z + h - 0.02)], m, a0=a0, a1=a1, crease=20)


def ring_cornice(k, r, z, out, h, n, teeth=0):
    with k.use("trim"):
        if k.lod == 2:
            k.lathe([(r, z), (r + out, z + h)], 14)
            return
        k.lathe([(r - 0.4, z), (r, z), (r + out * 0.35, z + h * 0.22), (r + out * 0.35, z + h * 0.45), (r + out, z + h * 0.7), (r + out, z + h), (r - 0.05, z + h + 0.03)], n, crease=25)
        if teeth and k.lod == 0:
            for _ in k.ring(teeth, r + out * 0.35):
                with k.nocollide():
                    k.box(0.12, out * 0.4, h * 0.22, 0, -out * 0.18, z + h * 0.47)


def pinnacle(k, z):
    """Small tower above a buttress: square foot, pointed roof with a bud."""
    with k.use("trim"):
        k.box(0.95, 0.72, 1.45, 0, 0.12, z - 0.15)
        if k.lod < 2:
            k.box(0.6, 0.6, 0.62, 0, 0.12, z + 1.3)
            k.box(0.78, 0.78, 0.12, 0, 0.12, z + 1.92, bottom=True)
        k.pyramid([(-0.34, -0.22), (0.34, -0.22), (0.34, 0.46), (-0.34, 0.46)], 1.25, z + (2.04 if k.lod < 2 else 1.3))
        if k.lod == 0:
            k.sphere(0.13, 0, 0.12, z + 3.2, n=6)
            k.sphere(0.075, 0, 0.12, z + 3.4, n=5)


def lowest(k):
    """First step: six bays of 60 degrees, a flat buttress between each two. Bay 0 looks to the front, bay 5 (to the left of it) has the door and the stair; bays 3 and 2 repeat them at the back."""
    fine = k.lod == 0
    for b in range(6):
        entrance = b in (2, 5)
        a0 = -120 + 60 * b
        L = 2 * R1 * math.sin(math.radians(30))
        # the bay in three flat pieces: 18, 24 and 18 degrees
        for (u, v), mid in (((0, 18), False), ((18, 42), True), ((42, 60), False)):
            with k.along(on(R1, a0 + u), on(R1, a0 + v)) as w:
                low, high = [], []
                if mid and not entrance:
                    low = [rect(w / 2 + d, 1.15, 0.66, 1.35) for d in (-1.08, 0, 1.08)]
                    high = [arched(w / 2 + d, 4.25, 0.82, 2.25, n=8) for d in (-1.04, 0, 1.04)]
                if mid and entrance:
                    high = [arched(w / 2, DOOR + 0.02, 1.35, 3.1, n=10, fill="door")]
                with k.use("rough"):
                    k.wall(w, DOOR - 0.35 - FOOT, low, 0.35, z=FOOT, frame="iron", bars=(4, 1), bar=0.03, reveal="trim")
                with k.use("rock"):
                    k.wall(w, 7.95 - DOOR + 0.35, high, 0.4, z=DOOR - 0.35, frame="frame", bars=(1, 2), bar=0.07, reveal="trim")
                if mid and fine:
                    with k.use("trim"):
                        if entrance:
                            o = high[0][0]
                            relief(k, o.buffer(0.42, join_style="mitre").difference(o).intersection(box(0, DOOR, w, 9)), 0.12)
                            for s in (-1, 1):
                                k.column(2.1, 0.11, w / 2 + s * 0.86, -0.18, DOOR, order="corinthian", n=8)
                        else:
                            g = high[0][0].union(high[1][0]).union(high[2][0])
                            relief(k, g.buffer(0.2, join_style="mitre").difference(g).intersection(box(0, 4.24, w, 9)), 0.07)
                            k.box(3.6, 0.2, 0.16, w / 2, -0.08, 4.08, bottom=True)
                            k.box(3.3, 0.16, 0.3, w / 2, -0.05, 2.5, bottom=True)
                            for d in (-0.52, 0.52):
                                k.lathe([(0.12, 4.25), (0.085, 4.4), (0.08, 5.55), (0.13, 5.8), (0.14, 5.88)], 8, w / 2 + d, 0.06)
        with k.use("rock"), k.at(*on(R1, a0), yaw=a0 + 90):               # buttress
            for wd, d, z0, z1 in ((1.5, 0.42, FOOT, DOOR - 0.35), (1.28, 0.3, DOOR - 0.35, 7.15)):
                with k.use("rough" if z0 < 0 else "rock"):
                    k.box(wd, d + 0.3, z1 - z0, 0, 0.15 - d / 2, z0)
            with k.use("trim"):
                if k.lod < 2:
                    k.frustum([(-0.7, -0.36), (0.7, -0.36), (0.7, 0.3), (-0.7, 0.3)], 0.35, 0.72, 7.14)
                    k.box(0.9, 0.4, 0.9, 0, 0.05, 7.4)
        with k.at(*on(R1, a0), yaw=a0 + 90):
            pinnacle(k, T1)
            if fine and b in (1, 2, 4, 5):                             # water spouts beside the buttresses
                with k.use("trim"), k.nocollide():
                    k.beam((0, 0.2, 8.05), (0, -1.05, 8.25), 0.2)
    with k.use("trim"):                                              # thin course between the storeys
        if k.lod < 2:
            k.lathe([(R1, 7.0), (R1 + 0.06, 7.03), (R1 + 0.06, 7.12), (R1, 7.15)], 30)
    ring_cornice(k, R1 - 0.02, 7.93, 0.24, 0.72, 48, 96)
    for b in range(6):
        gap = 3.4
        parapet(k, R1 + 0.1, T1, 1.02, 8, 0.25, 0.3, -120 + 60 * b + gap, 60 - 2 * gap)
    with k.use("paving"):
        k.flat(Polygon([on(R1 + 0.02, a) for a in np.arange(0, 360, 6 if k.lod < 2 else 24)]), T1)


def stairs(k):
    """Outer flight along the wall of bay 5, from the front buttress up to the door; its outer wall carries a sloping stone rail. Then the round steps before the front."""
    inner, outer, wall = R1 - 0.05, R1 + 1.75, 0.34
    a_foot, a_top, a_end = -122.0, -141.0, -166.0                       # directions of the first step, the last step and the end of the landing
    z0 = 0.62
    n = {0: 18, 1: 6, 2: 1}[k.lod]
    P = lambda r, a, z: (*on(r, a), z)
    with k.use("trim"):
        for i in range(n):
            a, b = (a_foot + (a_top - a_foot) * t / n for t in (i, i + 1))
            z, y = (z0 + (DOOR - z0) * t / n for t in (i, i + 1))
            if k.lod == 2:
                k.face([P(outer, a, z), P(inner, a, z), P(inner, b, y), P(outer, b, y)])
            else:
                k.face([P(inner, a, z), P(inner, a, y), P(outer, a, y), P(outer, a, z)])
                k.face([P(inner, a, y), P(inner, b, y), P(outer, b, y), P(outer, a, y)])
    m = {0: 8, 1: 4, 2: 2}[k.lod]
    c = np.linspace(a_top, a_end, m)
    with k.use("paving"):
        for a, b in zip(c[:-1], c[1:]):
            k.face([P(inner, a, DOOR), P(inner, b, DOOR), P(outer, b, DOOR), P(outer, a, DOOR)])
    # outer wall with its rail, and the wall at the end of the landing
    q = np.concatenate([np.linspace(a_foot + 1, a_top, m), c[1:]])
    top = np.interp(-q, [-a_foot - 1, -a_top, -a_end], [z0 + 1.0, DOOR + 1.0, DOOR + 1.0])
    ring = [on(outer + wall, a) for a in q], [on(outer, a) for a in q]
    ends = [on(inner, a_end), on(inner, a_end)]
    A = np.array(ring[0] + [on(inner, a_end - 2.0)]); B = np.array(ring[1] + [on(inner, a_end)]); t = np.append(top, DOOR + 1.0)
    B[len(q) - 1] = on(outer, a_end); A[len(q) - 1] = on(outer + wall, a_end - 2.0)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(A, axis=0).T))])
    out = lambda p, d: p * (1 + d / np.hypot(*p))
    for i in range(len(A) - 1):
        with k.use("rock"):
            k.mesh([[*A[i + 1], FOOT], [*A[i], FOOT], [*A[i], t[i]], [*A[i + 1], t[i + 1]]], [[0, 1, 2], [0, 2, 3]], uv=[[run[i + 1], FOOT], [run[i], FOOT], [run[i], t[i]], [run[i + 1], t[i + 1]]])
        with k.use("trim"):
            low = max(0.0, t[i] - 1.35), max(0.0, t[i + 1] - 1.35)
            k.face([(*B[i], low[0]), (*B[i + 1], low[1]), (*B[i + 1], t[i + 1]), (*B[i], t[i])])
            a, b, c1, d = out(A[i], 0.07), out(A[i + 1], 0.07), out(B[i + 1], -0.07), out(B[i], -0.07)
            for (p, u, zp), (r, v, zr) in (((a, b, 0.0), (a, b, 0.17)), ((a, b, 0.17), (d, c1, 0.17)), ((d, c1, 0.17), (d, c1, 0.0)), ((d, c1, 0.0), (a, b, 0.0))):
                k.face([(*u, t[i + 1] + zp), (*p, t[i] + zp), (*r, t[i] + zr), (*v, t[i + 1] + zr)])
    with k.use("trim"):                                              # block at the foot of the rail
        a = a_foot + 1.0
        with k.at(*on(outer + wall / 2, a), yaw=a + 90):
            k.box(0.55, 0.55, z0 + 1.5, 0, 0, -0.3)
        # round steps before the front
        steps = 5
        for i in range(steps if k.lod < 2 else 2):
            j = i if k.lod < 2 else i * 3
            r, z = 4.7 - 0.36 * j, 0.155 * (j + 1)
            s = np.radians(np.linspace(180, 360, {0: 25, 1: 13, 2: 7}[k.lod]))
            C = [(r * 1.0 * math.cos(u), -7.75 + r * 0.62 * math.sin(u)) for u in s]
            k.prism(C, z - 0.155 if i else FOOT, z)


def shaft(k):
    """Second step: 8 flat piers, three arches on corbels between each two, that carry the second terrace."""
    fine = k.lod == 0
    out = 0.55
    arch_z, crown = 13.5, 14.35                                       # feet of the arches (measured in photograph 01), crown
    with k.use("smooth"):
        k.lathe([(R2, T1 - 0.05), (R2, 14.75)], (48, 24, 12)[k.lod])
        k.lathe([(R2 + 0.22, T1), (R2 + 0.2, T1 + 0.35), (R2, T1 + 0.42)], (48, 24, 12)[k.lod])
    if k.lod == 2:
        with k.use("smooth"):
            k.lathe([(R2, 12.6), (R2 + out, 13.6), (R2 + out, 14.9)], 14)
    else:
        for b in range(8):
            a0 = -90 - 22.5 + 45 * b
            with k.use("smooth"), k.at(*on(R2, a0), yaw=a0 + 90):
                k.box(0.86, out + 0.25, arch_z - T1 + 0.02, 0, 0.12 - out / 2, T1 - 0.02)
                with k.use("trim"):
                    if fine:
                        k.box(0.98, out + 0.34, 0.2, 0, 0.12 - out / 2, arch_z - 0.2, bottom=True)
            r = R2 + out
            half = math.degrees(0.43 / r)
            for i, L in arcs(k, r, a0 + half, 45 - 2 * half, 3):        # each arch is a flat piece of its own
                w = L - 0.2
                o = arched(L / 2, arch_z - 2, w, crown - arch_z + 2, n=8)[0]
                with k.use("smooth"):
                    p = box(0, arch_z, L, 14.9).difference(o)
                    sheet(k, p)
                    if fine:
                        relief(k, o.buffer(0.09, join_style="mitre").difference(o).intersection(box(0, arch_z, L, 15)), 0.04)
                    c = [(L / 2 + w / 2 * math.cos(t), crown - w / 2 + w / 2 * math.sin(t)) for t in np.linspace(0, math.pi, 9 if fine else 5)]
                    c = [(L / 2 + w / 2, arch_z), *c, (L / 2 - w / 2, arch_z)]
                    for (x0, z0), (x1, z1) in zip(c[:-1], c[1:]):       # soffit of the arch
                        k.face([(x0, 0, z0), (x0, out + 0.05, z0), (x1, out + 0.05, z1), (x1, 0, z1)][::-1])
                if i < 2:                                            # corbel of three rolls under the foot of two arches
                    with k.use("trim"), k.at(L, 0.0):
                        for j in range(3 if fine else 1):
                            d = out * (1 - j / 3)
                            k.box(0.27, d + 0.1, 0.43 if fine else 1.2, 0, out + 0.05 - d / 2 - 0.02, arch_z - 0.43 * (j + 1) if fine else arch_z - 1.2, bottom=True)
            with k.at(*on(r, a0), yaw=a0 + 90), k.use("smooth"):        # face above the pier
                k.box(0.9, 0.3, 14.9 - arch_z, 0, 0.13, arch_z)
            if fine:                                                 # narrow windows, higher from bay to bay like the stair inside
                with k.at(*on(R2, a0 + 22.5), yaw=a0 + 22.5 + 90):
                    z = 9.3 + (b % 4) * 0.65                               # their tops stay below the corbels
                    with k.use("trim"):
                        relief(k, box(-0.27, z - 0.12, 0.27, z + 0.98).difference(box(-0.16, z, 0.16, z + 0.86)), 0.06)
                    with k.use("glass"):
                        sheet(k, box(-0.16, z, 0.16, z + 0.86), -0.02)
    ring_cornice(k, R2 + out, 14.88, 0.26, 0.72, 40, 48)
    with k.use("paving"):
        k.flat(Polygon([on(R2 + out + 0.05, a) for a in np.arange(0, 360, 9 if k.lod < 2 else 24)]), T2)
    parapet(k, R2 + out + 0.12, T2, 1.0, 24, 0.14, 0.28, square=True)


def gallery(k):
    """Third step: open arches all round, round holes above every second pier, a core with the stair inside."""
    top = 19.2
    n = 16
    if k.lod == 2:
        with k.use("smooth"):
            k.lathe([(R3, T2), (R3, top)], 12)
    else:
        with k.use("shade"):
            k.lathe([(1.25, T2), (1.25, top)], 12)
            k.flat(Polygon([on(R3 - 0.2, a) for a in np.arange(0, 360, 22.5)]), top - 0.25, up=False)
        with k.use("smooth"):
            for i, L in arcs(k, R3, -90 - 11.25, 360, n):
                holes = [arched(L / 2, T2 + (0.9 if i % 4 else 0.02), 0.76, 1.15 if i % 4 else 2.03, n=8, fill="open")]
                if i % 2:
                    holes.append(round_(L / 2, 18.45, 0.33, n=10, fill="open"))
                k.wall(L, top - T2, holes, 0.42, z=T2, reveal="trim")
                if k.lod == 0:
                    slip = 0.42 * math.tan(math.radians(180 / n))
                    p = box(slip, T2, L - slip, top)
                    for h, _ in holes:
                        p = p.difference(h)
                        with k.use("trim"):
                            relief(k, h.buffer(0.09, join_style="mitre").difference(h).intersection(box(0, T2, L, top)), 0.045)
                    with k.use("shade"):
                        sheet(k, p, 0.42, back=True)
    ring_cornice(k, R3 - 0.02, top - 0.02, 0.26, 0.7, 32, 36)
    with k.use("paving"):
        k.flat(Polygon([on(R3 + 0.03, a) for a in np.arange(0, 360, 11.25 if k.lod < 2 else 30)]), T3)
    parapet(k, R3 + 0.12, T3, 0.98, 20, 0.15, 0.24)
    for a in (-60, 30, 120, 210):
        if k.lod == 0:
            with k.at(*on(R3 + 0.2, a), yaw=a + 90), k.use("trim"), k.nocollide():
                k.beam((0, 0.2, top + 0.1), (0, -0.75, top + 0.2), 0.16)


def lantern(k):
    """The round turret on the top terrace with its winding iron stair, and two flags."""
    n = (24, 14, 8)[k.lod]
    z = T3
    with k.use("smooth"):
        k.lathe([(R4 + 0.35, z), (R4 + 0.35, z + 0.42), (R4, z + 0.5), (R4, z + 1.85)], n, crease=30)
    with k.use("trim"):
        k.lathe([(R4, z + 1.85), (R4 + 0.16, z + 2.0), (R4 + 0.16, z + 2.12), (R4 + 0.24, z + 2.2), (R4 + 0.24, z + 2.3), (R4, z + 2.36)], n, crease=30)
        if k.lod == 0:
            for _ in k.ring(20, R4):
                with k.nocollide():
                    k.box(0.1, 0.12, 0.2, 0, -0.05, z + 1.72, bottom=True)
        for i, L in arcs(k, R4, 0, 360, 12 if k.lod < 2 else 1) if k.lod < 2 else ():
            k.wall(L, 0.78, [arched(L / 2, z + 2.42, 0.34, 0.56, n=6, fill="open")] if k.lod == 0 else [], 0.2, z=z + 2.34)
            if k.lod == 0:
                slip = 0.2 * math.tan(math.radians(15))
                sheet(k, box(slip, z + 2.34, L - slip, z + 3.12).difference(arched(L / 2, z + 2.42, 0.34, 0.56, n=6)[0]), 0.2, back=True)
        if k.lod == 2:
            k.lathe([(R4, z + 2.3), (R4, z + 3.1)], n)
        k.lathe([(R4, z + 3.1), (R4 + 0.09, z + 3.14), (R4 + 0.09, z + 3.22), (0.8, z + 3.42), (0.0, TOP + 0.08)], n, crease=40)
    with k.use("shade"):
        if k.lod < 2:
            k.lathe([(R4 - 0.4, z + 2.3), (R4 - 0.4, z + 3.2)], 10)
    if k.lod < 2:                                                    # winding stair on its right side
        m = 14 if k.lod == 0 else 5
        a = np.linspace(-75, 95, m + 1)
        zz = z + np.linspace(0.12, 2.35, m + 1)
        ri, ro = R4 - 0.02, R4 + 0.78
        P = lambda r, q, h: (*on(r, q), h)
        for i in range(m):
            with k.use("trim"):
                k.face([P(ri, a[i], zz[i]), P(ro, a[i], zz[i]), P(ro, a[i], zz[i + 1]), P(ri, a[i], zz[i + 1])])
                k.face([P(ri, a[i], zz[i + 1]), P(ro, a[i], zz[i + 1]), P(ro, a[i + 1], zz[i + 1]), P(ri, a[i + 1], zz[i + 1])])
                k.face([P(ro, a[i], max(z, zz[i] - 0.35)), P(ro, a[i + 1], max(z, zz[i + 1] - 0.35)), P(ro, a[i + 1], zz[i + 1]), P(ro, a[i], zz[i + 1])])
                k.face([P(ri, a[i], max(z, zz[i] - 0.35)), P(ri, a[i + 1], max(z, zz[i + 1] - 0.35)), P(ro, a[i + 1], max(z, zz[i + 1] - 0.35)), P(ro, a[i], max(z, zz[i] - 0.35))])
        with k.use("iron"):
            k.tube([P(ro - 0.04, q, h + 0.95) for q, h in zip(a, zz)], 0.03, 5 if k.lod == 0 else 3)
            if k.lod == 0:
                for q, h in zip(a, zz):
                    k.beam(P(ro - 0.04, q, h), P(ro - 0.04, q, h + 0.95), 0.028)
    with k.nocollide():
        for x, y, h, stripes in ((-2.75, -0.7, 5.6, ("flag",)), (2.6, 1.1, 4.4, ("flag_red", "flag", "flag_green"))):       # a white one and the national one
            if k.lod < 2:
                with k.use("iron"):
                    k.lathe([(0.045, T3 - 0.4), (0.025, T3 + h - 1.2)], 5, x, y)
            for i, m in enumerate(stripes):
                t, e = T3 + h - 1.3 - 0.9 * i / len(stripes), 0.9 / len(stripes)
                with k.use(m):
                    F = [(x, y, t - e), (x + 1.35, y + 0.35, t - e - 0.15), (x + 1.35, y + 0.35, t - 0.15), (x, y, t)]
                    k.face(F); k.face([(p[0], p[1] + 0.012, p[2]) for p in F[::-1]])


def build(k):
    materials(k)
    lowest(k)
    for _ in (0, 1):
        with k.at(yaw=180 * _):
            stairs(k)
    shaft(k)
    gallery(k)
    lantern(k)
    for a in range(6):                                              # golden light from below on every step
        q = -90 + 60 * a
        k.flood(*on(R1 + 6.0, q + 30), 0.6, 95, aim=tuple(-v for v in on(1, q + 30)))
        k.lamp(*on(6.3, q), T1 + 0.35, 14)
    for a in range(4):
        k.lamp(*on(R2 + 0.35, 45 + 90 * a), T2 + 1.3, 5)
        k.lamp(*on(1.9, 90 * a), T2 + 0.7, 4)
        k.lamp(*on(1.95, 45 + 90 * a), T3 + 0.4, 3.5)


if __name__ == "__main__":
    light_weight()
    ring = lambda r, n: [(r * math.cos(a), r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n + 1)[:-1]]
    at = place("elisabeth_lookout")
    at["ground"] = round(at["ground"] + Ground(**at).level(ring(14.5, 24)), 2)
    export("elisabeth_lookout", build, **at, rays=(64, 32, 24), replaces=["w270298735"], pads=[(ring(13.0, 24), -0.12)],
           info={"name": "Elisabeth Lookout", "local": "Erzsébet-kilátó", "year": 1910})
