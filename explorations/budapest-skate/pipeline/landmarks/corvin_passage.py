"""Houses on the south side of Corvin koz with the arched passage to Ulloi ut, Budapest (1920s): Ulloi ut 38-44 and Corvin koz 1-3.  Grey plaster, giant flat pillars over three floors, reliefs of children, vases and round balconies.

Looked up: outlines from OpenStreetMap, height of the ground from the terrain of the city.
Measured: the front on Ulloi ut in two photographs of 2021 (openings, pillars, ledges, eaves; one pixel is 3 cm), the arch of the passage and the depth of its vault in one of them.
Seen: the round front on Corvin koz in a photograph of 2010: the same order of bays, its right end.
Guessed: number 40 beyond the first four bays from the passage, number 38 on the ground floor (behind containers in the photograph), middle of the round front with its arch, ground floor on Corvin koz, courts, slope of the roof.
Names of shops are left out (names of today, pipeline/pack_names.py).
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box as sbox
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_known_carved as cv  # noqa: E402
import shared_known_city as city  # noqa: E402
import shared_known_lipot as s  # noqa: E402
from shared_ground import Ground  # noqa: E402
from shared_known_lipot import FOOT, Row, lv  # noqa: E402

E, N, FRONT, GROUND = 2304.4, -1353.14, 207.6, 103.61 + 0.12              # origin on the line of the two wings, before the middle of the passage
LEDGE, UP, ENTABLATURE, TOP_FLOOR, EAVE, RIDGE = 9.6, 9.96, 18.5, 19.25, 22.6, 26.4
MEZZANINE, FIRST, SECOND, THIRD, ATTIC = (6.35, 1.78), (9.98, 1.75), (13.25, 1.68), (16.6, 1.45), (20.0, 1.5)      # sill and height of the windows
WIDE, NARROW, PILLAR = 1.95, 1.05, 0.95                                    # widths
SPAN, SPRING, RISE = 2.95, 6.0, 2.1                                        # passage: half width, where its vault begins, rise
AISLE, LINTEL, DEEP = (4.15, 5.6), 4.7, 1.2                                # openings for people beside it, their height, thickness of the pillars
RECESS, AISLE_END, INNER = 3.91, 7.9, 24.98                                                # fronts of the passage on both sides
WAY = [(-AISLE[1], RECESS), (AISLE[1], RECESS), (AISLE[1], AISLE_END), (SPAN, AISLE_END), (SPAN, INNER), (-SPAN, INNER), (-SPAN, AISLE_END), (-AISLE[1], AISLE_END)]      # floor of the passage: the ground of the city has a hole under every house
COURT = [(-6.09, 9.31), (6.08, 9.29), (6.09, 14.27), (-6.08, 14.28)]
COURT_2 = [(20.27, 11.23), (38.19, 11.22), (36.55, 15.58), (35.77, 15.3), (34.53, 18.6), (35.32, 18.89), (33.27, 24.37), (28.85, 22.55), (29.16, 21.8), (20.3, 18.16)]
STREET = [(-26.46, 0), (-6.12, 0), (-6.12, RECESS), (6.07, RECESS), (6.07, 0), (28.37, 0), (49.4, 0)]
ROUND = [(35.36, 36.57), (11.57, 26.8), (5.91, 25.08), (-5.63, 24.94), (-11.11, 26.44), (-16.22, 28.91), (-20.79, 32.28), (-25.21, 37.28), (-37.59, 32.12)]
BEHIND = [(-37.29, 30.9), (-34.11, 20.88), (-20.53, 20.91), (-20.54, 11.25), (-25.2, 11.23), (-25.2, 5.91), (-26.46, 5.9)]      # neighbours and a court


def materials(k):
    k.material("low", "#a89e94", pattern="rustic", size=(60.0, 0.7), color2="#6f675f", line=0.022, strength=0.7, vary=0.1)
    k.material("wall", "#b7b1ac", vary=0.11)
    k.material("wedge", "#a69c92", pattern="rustic", size=(60.0, 0.62), color2="#6f675f", line=0.022, strength=0.7, vary=0.08)
    k.material("pillar", "#a99a89", vary=0.1)
    k.material("trim", "#aaa29b", vary=0.1)
    k.material("relief", "#a2968a", vary=0.14)
    k.material("line", "#8b847e", vary=0.05)
    k.material("paving", "#8b8884", pattern="paving", size=(0.5, 0.5), color2="#66635f", line=0.012, vary=0.12)
    k.material("vault", "#958c82", vary=0.1)
    k.material("glass", "#2f373b", rough=0.1, kind="window", pattern="panes", size=(0.65, 1.2), color2="#d6d4cf", color3="#b9ad99", line=0.07, lit=0.45, sash="transom", inside="home")
    k.material("blind", "#b3a694", rough=0.6, pattern="rustic", size=(9.0, 0.09), line=0.008, strength=0.8, vary=0.03)
    k.material("shop", "#262b2c", rough=0.08, kind="window", pattern="panes", size=(0.9, 2.7), color2="#4a3b30", line=0.09, lit=0.8, inside="hall")
    k.material("shop green", "#262b2c", rough=0.08, kind="window", pattern="panes", size=(0.9, 2.7), color2="#1f4a39", line=0.16, lit=0.8, inside="hall")
    k.material("door", "#4b3326", rough=0.6, pattern="planks", size=(0.45, 5.0), line=0.03, vary=0.1)
    k.material("roof", "#8c8f8c", rough=0.8, pattern="tiles", size=(0.36, 0.34), vary=0.14)
    k.material("flat", "#85827c", vary=0.1)
    k.material("zinc", "#7d8587", rough=0.55, metal=0.15, vary=0.06)
    k.material("chimney", "#9a8a7c", vary=0.15)
    k.material("yard", "#b0a798", vary=0.12)
    s.rows_material(k, "#b7b1ac")
    s.balusters_material(k, "#b3aaa1", step=0.24, bar=0.14)


# ---- carved parts, each made once -----------------------------------------------------------------------------------------------------------

def capital(k):
    w = PILLAR / 2                                                            # volutes as thick rings with a knob, a bar with two eggs between them, a small garland: 18 m above the street
    cv.carve(k, [*cv.both([*cv.rod([(w - 0.08 + 0.15 * math.cos(t), 0.52 + 0.15 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 7)], 0.085, y=-0.02), (w - 0.08, -0.06, 0.52, 0.07, 0.1, 0.07)]),
                 ("cap", -w, -0.05, 0.72, w, -0.05, 0.72, 0.08, 0.08), (-0.15, -0.04, 0.55, 0.11, 0.1, 0.13), (0.15, -0.04, 0.55, 0.11, 0.1, 0.13), ("cap", -0.3, 0.0, 0.3, 0, -0.03, 0.16, 0.06, 0.08), ("cap", 0.3, 0.0, 0.3, 0, -0.03, 0.16, 0.06, 0.08)], 90, "pillar", res=0.045)


def children(k):
    """Relief between the windows of the second and third floor: two children beside a shield."""
    cv.carve(k, [*cv.both(cv.put(cv.child(), 0.55, -0.1, 0.78, -0.02)), *cv.put(cv.shield(0.5, 0.62), 0, 0.12), *cv.both(cv.put(cv.scroll(0.16, 1.2, 0.05), 0.22, 0.5))], 200, "relief")


def mask(k):
    cv.carve(k, [*cv.put(cv.head(), 0, 0, 0.5), *cv.both(cv.put(cv.leaves(0.16, 3, 100), 0.16, -0.02, turn=-70))], 60, "relief", res=0.03)


def arms(k):
    """Cartouche between the bays."""
    cv.carve(k, [*cv.put(cv.shield(0.85, 1.15), 0, 0), *cv.both([*cv.put(cv.scroll(0.2, 1.3, 0.07), 0.42, 0.52), *cv.put(cv.scroll(0.17, 1.2, 0.06, -1), 0.4, -0.5)]), *cv.put(cv.shell(0.3, 5), 0, 0.72), *cv.put(cv.leaves(0.26, 3, 110), 0, -0.72, turn=180)], 220, "relief")


def vase(k):
    k.lathe([(0.17, 0), (0.17, 0.08), (0.08, 0.16), (0.27, 0.48), (0.29, 0.66), (0.15, 0.82), (0.19, 0.9), (0.0, 1.12)], 6 if k.lod == 0 else 4, crease=45)


def balcony(k):
    """Round balcony of the top floor, 2.6 m wide, on a shallow bowl."""
    n = 9 if k.lod == 0 else 5
    with k.at(0, 0, 0, scale=(1.3, 0.85, 1)):
        with k.use("trim"):
            k.lathe([(0.0, -0.5), (0.7, -0.3), (0.96, -0.08), (1.03, -0.04), (1.03, 0.1), (0.0, 0.1)], n, a0=180, a1=360, crease=50)
            k.lathe([(0.9, 0.86), (1.03, 0.86), (1.03, 1.0), (0.9, 1.0)], n, a0=180, a1=360, crease=40)
        with k.use("balusters"):
            k.lathe([(0.98, 0.1), (0.98, 0.86)], n, a0=180, a1=360, crease=60)
            k.lathe([(0.94, 0.86), (0.94, 0.1)], n, a0=180, a1=360, crease=60)


# ---- bays -----------------------------------------------------------------------------------------------------------------------------------

def frame_line(k, x0, x1, z0, z1, w=0.05):
    """Line that frames a field of the wall."""
    with k.use("line"):
        lv.poly_face(k, sbox(x0, z0, x1, z1).difference(sbox(x0 + w, z0 + w, x1 - w, z1 - w)), -0.012)


def apron(k, x, w):
    """Under a window of the second floor: sill on two brackets and a panel between them."""
    z = SECOND[0]
    with k.use("trim"):
        s.slab(k, x - w / 2 - 0.1, x + w / 2 + 0.1, z - 0.14, z, 0.17)
        for q in (-1, 1):
            s.slab(k, *sorted((x + q * (w / 2 - 0.1), x + q * (w / 2 + 0.05))), z - 0.72, z - 0.14, 0.11, top=False)
        s.slab(k, x - w / 2 + 0.22, x + w / 2 - 0.22, z - 1.12, z - 0.3, 0.05)
        for i in range(3):
            s.slab(k, x - 0.24 + 0.2 * i, x - 0.16 + 0.2 * i, z - 1.26, z - 1.12, 0.05, top=False)


def flat_pillar(k, x):
    """Flat pillar over three floors with the head of an Ionic column."""
    if k.lod == 2:
        return
    with k.use("pillar"):
        if k.lod:
            return lv.poly_face(k, sbox(x - PILLAR / 2, UP, x + PILLAR / 2, ENTABLATURE), -0.08)
        s.slab(k, x - PILLAR / 2 - 0.07, x + PILLAR / 2 + 0.07, UP, UP + 0.38, 0.2, bottom=False)
        s.slab(k, x - PILLAR / 2, x + PILLAR / 2, UP + 0.38, ENTABLATURE - 0.16, 0.14, top=False, bottom=False)
        s.slab(k, x - PILLAR / 2 - 0.16, x + PILLAR / 2 + 0.16, ENTABLATURE - 0.16, ENTABLATURE, 0.3, top=False)
        with k.at(x, -0.12, ENTABLATURE - 1.0):
            lv.stamp(k, capital)


def wide_bay(k, x, pillars=True, open_=True):
    """Bay with windows of three parts, a relief below the uppermost of them and a balcony between vases over it."""
    for q in (-1.6, 1.6) if pillars else ():
        flat_pillar(k, x + q)
    if k.lod == 0:
        apron(k, x, WIDE)
        with k.at(x, 0, THIRD[0] - 0.93, scale=1.3):
            lv.stamp(k, children)
        with k.use("trim"):
            s.slab(k, x - WIDE / 2 - 0.1, x + WIDE / 2 + 0.1, THIRD[0] - 0.12, THIRD[0], 0.13)
    if open_ and k.lod < 2:
        with k.at(x, 0, TOP_FLOOR + 0.05):
            lv.stamp(k, balcony)
        for q in (-1.72, 1.72) if k.lod == 0 else ():
            stand(k, x + q)


def stand(k, x):
    """Vase on a block before the top floor."""
    with k.use("trim"):
        s.slab(k, x - 0.36, x + 0.36, TOP_FLOOR, TOP_FLOOR + 0.72, 0.3, bottom=False)
        with k.at(x, -0.17, TOP_FLOOR + 0.72), k.nocollide():
            lv.stamp(k, vase)


def narrow_bay(k, x, lines=True):
    if k.lod:
        return
    apron(k, x, NARROW)
    with k.at(x, 0, THIRD[0] - 0.85):
        lv.stamp(k, mask)
    with k.use("trim"):
        s.slab(k, x - NARROW / 2 - 0.1, x + NARROW / 2 + 0.1, THIRD[0] - 0.12, THIRD[0], 0.13)
    for q in (-1, 1) if lines else ():
        frame_line(k, *sorted((x + q * 0.72, x + q * 1.32)), UP + 0.35, ENTABLATURE - 0.25)


def segment(k, a, b, bays, shops=(), green=(), doors=(), gates=(), back=None, shut=(), low=None):
    """Piece of a front from a to b.  bays: letter and place of each: W wide bay, w the same without pillars, N narrow bay, n narrow bay without framed fields, P flat pillar, C cartouche, V vase before the top floor;
    shops, green (with a green front), doors: their left and right edges; gates: shapes that stay open, back: depth of their reveals; shut: closed shares of the shutters; low: middles of the windows over the ground floor, all narrow, where they do not stand under those above."""
    at = lambda *q: tuple(x for c, x in bays if c in q)
    wide, narrow = at("W", "w"), at("N", "n")
    even = tuple(np.linspace(min(wide + narrow), max(wide + narrow), len(wide + narrow)).tolist()) if wide + narrow else ()     # from far all windows of a floor are one even row
    with k.along(a, b) as L:
        kinds = ((wide, WIDE, 3), (narrow, NARROW, 2)) if k.lod < 2 else ((even, (WIDE + NARROW) / 2, 2),)
        rows = lambda z, h: [Row(xs, z, w, h, frame=0, sill=0, bars=(n, 0.3, 1), shut=("blind", *(float(v) for v in k.rng.choice(shut, len(xs)))) if shut else ()) for xs, w, n in kinds if xs]
        openings = [Row(((u + v) / 2,), 0.12, v - u, 4.15, glass=m, frame=0, sill=0, bars=(max(2, round((v - u) / 0.9)), 0.3, 1)) for q, m in ((shops, "shop"), (green, "shop green")) for u, v in q]
        openings += [Row(((u + v) / 2,), 0.02, v - u, 3.3, fill="door", frame=0.14, sill=0) for u, v in doors]
        below = rows(*MEZZANINE) if low is None else [Row(tuple(low), MEZZANINE[0], NARROW, MEZZANINE[1], frame=0, sill=0, bars=(2, 0.3, 1))]
        with k.use("low"):
            s.front(k, L, FOOT, LEDGE, below + openings, gates=gates, depth=0.2, back=back)
        with k.use("wall"):
            s.front(k, L, LEDGE, EAVE, [r for z in (FIRST, SECOND, THIRD, ATTIC) for r in rows(*z)], depth=0.18)
        for x in wide:
            wide_bay(k, x, x in at("W"), x in at("W"))
        for x in narrow:
            narrow_bay(k, x, x in at("N"))
        for x in at("P"):
            flat_pillar(k, x)
        if k.lod == 0:
            for x in at("C"):
                with k.at(x, 0, 17.3):
                    lv.stamp(k, arms)
            for x in at("V"):
                stand(k, x)
            for x in (*wide, *narrow) if low is None else low:                # wedge stones over the windows of the mezzanine, drawn as a fan of joints
                w = (WIDE if x in wide and low is None else NARROW) / 2
                with k.use("line"):
                    lv.poly_face(k, unary_union([Polygon([(x + t * w - 0.013, MEZZANINE[0] + MEZZANINE[1]), (x + t * w + 0.013, MEZZANINE[0] + MEZZANINE[1]), (x + t * (w + 0.5) + 0.013, 9.1), (x + t * (w + 0.5) - 0.013, 9.1)]) for t in (-1, -0.5, 0, 0.5, 1)]), -0.01)
                with k.use("trim"):
                    s.slab(k, x - w - 0.08, x + w + 0.08, MEZZANINE[0] - 0.13, MEZZANINE[0], 0.12)
            for (x, c), (y, d) in zip(sorted((x, c) for c, x in bays), sorted((x, c) for c, x in bays)[1:]):         # fields of the top floor between two windows
                if c in "WwNn" and d in "WwNn":
                    u, v = x + (2.25 if c in "Ww" else 0.75), y - (2.25 if d in "Ww" else 0.75)
                    if v - u > 0.5:
                        frame_line(k, u, v, TOP_FLOOR + 0.75, EAVE - 0.75)


def mouldings(k, path):
    """Ledges that run along a whole front: over the mezzanine, over the giant pillars, under the windows of the top floor, under the roof."""
    with k.use("trim"):
        s.mould(k, path, 0.27, 0.36, LEDGE, kind="string")
        s.mould(k, path, 0.5, TOP_FLOOR - ENTABLATURE, ENTABLATURE)
        s.mould(k, path, 0.12, 0.14, ATTIC[0] - 0.16, kind="string")
        s.mould(k, path, 0.6, 0.55, EAVE - 0.5)
    with k.use("zinc"):
        s.mould(k, path, 0.68, 0.16, EAVE + 0.03, kind="string")


# ---- passage ---------------------------------------------------------------------------------------------------------------------------------

def arch(x):
    """Opening of the passage in a wall whose middle is at x; it reaches below the ground so that nothing lies across the way."""
    n = 14
    return Polygon([(x - SPAN, FOOT), (x + SPAN, FOOT), *[(x + SPAN * math.cos(t), SPRING + RISE * math.sin(t)) for t in np.linspace(0, math.pi, n + 1)]])


def passage(k):
    n, y0, y1 = (14, 8, 5)[k.lod], RECESS, INNER
    with k.use("vault"):                                                      # elliptic vault from front to front
        t = np.linspace(0, math.pi, n + 1)
        x, z, m = SPAN * np.cos(t), SPRING + RISE * np.sin(t), np.column_stack([-np.cos(t) / SPAN, np.zeros(n + 1), -np.sin(t) / RISE])
        m /= np.linalg.norm(m, axis=1)[:, None]
        v = np.concatenate([np.column_stack([x, np.full(n + 1, y), z]) for y in (y0, y1)])
        k.mesh(v, [f for i in range(n) for f in ((i, i + 1, i + n + 1), (i + 1, i + n + 2, i + n + 1))], n=np.concatenate([m, m]))
    end, a, b = AISLE_END, *AISLE
    with k.use("low"):
        for q in k.mirrored():
            with k.along((-SPAN, end), (-SPAN, y1)) as L:
                lv.poly_face(k, sbox(0, FOOT, L, SPRING), 0)
            with k.along((-SPAN, y0 + DEEP), (-SPAN, end)) as L:              # over the opening to the aisle
                lv.poly_face(k, sbox(0, LINTEL, L, SPRING), 0)
            with k.along((-b, y0), (-b, end)) as L:
                lv.poly_face(k, sbox(0, FOOT, L, LINTEL), 0)
            with k.along((-b, end), (-SPAN, end)) as L:
                lv.poly_face(k, sbox(0, FOOT, L, LINTEL), 0)
                with k.use("door"):
                    lv.poly_face(k, sbox(0.7, 0.0, 1.9, 2.5), -0.03)
            with k.along((-SPAN, y0 + DEEP), (-a, y0 + DEEP)) as L:          # back of the pillar
                lv.poly_face(k, sbox(0, FOOT, L, LINTEL), 0)
            with k.along((-SPAN, end), (-SPAN, y0 + DEEP)) as L:              # the lintel from the side of the aisle
                lv.poly_face(k, sbox(0, LINTEL - 0.01, L, LINTEL + 0.01), 0)
        with k.use("vault"):
            for q in k.mirrored():
                k.flat([(-b, y0 + 0.01), (-a, y0 + 0.01), (-a, y0 + DEEP), (-SPAN, y0 + DEEP), (-SPAN, end), (-b, end)], LINTEL, up=False)
    if k.lod < 2:
        with k.use("trim"):
            for q in k.mirrored():                                            # ledge at the foot of the vault
                s.mould(k, [(-SPAN, y0 + DEEP), (-SPAN, y1)], 0.22, 0.5, SPRING - 0.5)
    for y in (9.0, 18.5):
        k.lamp(0, y, 5.6, 8)
    s.paved(k, Ground(E, N, FRONT, GROUND), WAY, [], "paving", "paving", [])


def passage_front(k, m, street):
    """What stands round the arch in the frame of its wall; m: middle of the passage."""
    if k.lod == 2:
        return
    s.wedges(k, m, SPRING, SPAN, SPAN + 1.35, 13, -0.02, "wedge", RISE)
    for q in (-1, 1):
        x = m + q * (SPAN + AISLE[0]) / 2
        with k.use("trim"):                                                   # head of the pillar, a vase on it
            for z0, z1, d, e in ((5.3, 5.55, 0.1, 0.02), (5.55, 5.85, 0.2, 0.1), (5.85, 6.08, 0.3, 0.18)):
                s.slab(k, x - 0.6 - e, x + 0.6 + e, z0, z1, d, top=z1 > 6)
            s.slab(k, x - 0.42, x + 0.42, 6.08, 6.3, 0.26, bottom=False)
            if k.lod == 0:
                with k.at(x, -0.16, 6.3, scale=1.12), k.nocollide():
                    lv.stamp(k, vase)
            for u, v in ((AISLE[0] + 0.05, AISLE[1] + 0.5),):
                s.slab(k, *sorted((m + q * (u + 0.15), m + q * v)), 5.45, 5.95, 0.13)
        if k.lod == 0:
            with k.use("pillar"):                                             # smooth panel on the shaft
                s.slab(k, x - 0.45, x + 0.45, 0.5, 5.1, 0.05)
    if k.lod == 0:
        cv.carve(k, [*cv.put(cv.head(), 0, 0.15, 0.95), *cv.both([*cv.put(cv.scroll(0.16, 1.2, 0.07), 0.3, 0.72), ("cap", 0.34, -0.1, 0.55, 0.3, -0.16, -0.5, 0.1, 0.09)]), *cv.put(cv.leaves(0.3, 3, 100), 0, -0.55, turn=180)], 380, "relief", m, 8.75, -0.05)


# ---- the whole --------------------------------------------------------------------------------------------------------------------------------

SHUT = (0, 0, 0, 0, 0, 0, 0.4, 0.55, 0.97)                                  # shutters as in the photographs: most are open


def fronts(k):
    S, R = STREET, ROUND
    segment(k, S[0], S[1], [("W", 3.44), ("N", 7.74), ("C", 10.14), ("N", 12.54), ("W", 16.84)], shops=[(2.2, 4.7), (11.3, 13.8)], green=[(15.6, 18.1)], doors=[(6.9, 8.6)], shut=SHUT)
    for a, b in ((S[1], S[2]), (S[3], S[4])):
        segment(k, a, b, [])
    m = 6.12
    sides = [s.span(m + q * AISLE[0], m + q * AISLE[1], FOOT, LINTEL) for q in (-1, 1)]
    bays = lambda m, w: [("w", m - w), ("P", m - 3.4), ("P", m - 2.2), ("n", m - 1), ("n", m + 1), ("P", m + 2.2), ("P", m + 3.4), ("w", m + w), ("V", m - 2.8), ("V", m + 2.8)]
    segment(k, S[2], S[3], bays(m, 4.95), gates=[arch(m), *sides], back=DEEP, shut=SHUT, low=(m - 4.9, m + 4.9))
    with k.along(S[2], S[3]):
        passage_front(k, m, True)
    segment(k, S[4], S[5], [("W", 3.05), ("N", 7.05), ("C", 9.1), ("N", 11.2), ("W", 15.2), ("N", 19.4)], shops=[(1.93, 4.4), (13.9, 16.5)], green=[(5.95, 8.5), (18.1, 20.6)], doors=[(10.3, 12.1)], shut=SHUT)
    segment(k, S[5], S[6], [("C", 2.1), ("N", 3.7), ("W", 7.55), ("N", 11.55), ("W", 15.05), ("N", 18.45), ("C", 19.95)], shops=[(2.0, 4.65), (17.5, 20.4)], green=[(6.2, 8.8), (10.7, 12.7)], doors=[(14.1, 15.9)], shut=SHUT)
    # round front on Corvin koz, from its east end to the boulevard
    segment(k, R[0], R[1], [("N", 2.9), ("W", 7.0), ("N", 11.1), ("W", 15.2), ("N", 19.3), ("W", 23.3)], shops=[(6.0, 8.0), (14.2, 16.2)], green=[(22.3, 24.3)], doors=[(10.2, 12.0)], shut=SHUT)
    segment(k, R[1], R[2], [("N", 2.95)], shops=[(1.9, 4.0)], shut=SHUT)
    m = 5.9
    segment(k, R[2], R[3], bays(m, 4.7), gates=[arch(m)], back=0.3, shut=SHUT, low=(m - 4.7, m + 4.7))
    with k.along(R[2], R[3]):
        s.wedges(k, m, SPRING, SPAN, SPAN + 1.35, 13, -0.02, "wedge", RISE)
    segment(k, R[3], R[4], [("N", 2.84)], shops=[(1.8, 3.9)], shut=SHUT)
    segment(k, R[4], R[5], [("W", 2.84)], green=[(1.8, 3.9)], shut=SHUT)
    segment(k, R[5], R[6], [("N", 2.84)], doors=[(2.0, 3.7)], shut=SHUT)
    segment(k, R[6], R[7], [("W", 2.3), ("N", 5.3)], shops=[(1.3, 3.3)], shut=SHUT)
    segment(k, R[7], R[8], [("C", 1.3), ("N", 2.9), ("W", 6.7), ("N", 10.5), ("C", 12.1)], shops=[(5.6, 7.8)], doors=[(9.7, 11.3)], shut=SHUT)
    mouldings(k, S); mouldings(k, R)
    for a, b, x in ((S[0], S[1], 19.9), (S[4], S[5], 0.45), (S[5], S[6], 0.15), (S[5], S[6], 20.8), (R[6], R[7], 3.9), (R[0], R[1], 0.3)):
        with k.along(a, b):
            s.downpipe(k, x, 0.3, EAVE - 0.5, r=0.055)


def courts(k):
    """Walls behind, without ornament."""
    rows = [z for z, _ in (FIRST, SECOND, THIRD, ATTIC)]
    for ring, z0, r in ((COURT, LEDGE, rows), (COURT_2, FOOT, [1.2, 6.3, *rows])):
        city.yard(k, ring, RIDGE, r, 3.4, w=1.1, h=1.6, z0=z0)
        with k.use("flat"):
            k.flat(ring, max(z0, 0.0))
    back = [ROUND[-1], *BEHIND, STREET[0]]
    for p, q, n in ((1, 2, 0), (2, 3, 4), (3, 4, 3), (4, 5, 1), (5, 6, 2), (6, 7, 0), (7, 8, 0), (0, 1, 0)):
        city.plain(k, back[p], back[q], EAVE + 0.1, n, [1.2, 6.3, *rows] if n else (), 1.1, 1.6, mat="yard")
    city.plain(k, STREET[-1], (39.34, 26.86), EAVE + 0.1, 0, (), mat="yard"); city.plain(k, (39.34, 26.86), ROUND[0], EAVE + 0.1, 0, (), mat="yard")


def roofs(k):
    ring = [*STREET, (39.34, 26.86), *ROUND, *BEHIND]
    slope = 4.5
    d = [slope] * 6 + [0, 0] + [slope] * 8 + [0] * 8
    assert len(d) == len(ring), (len(d), len(ring))
    city.roof(k, ring, EAVE + 0.1, d, RIDGE, [COURT, COURT_2], "roof", "flat")
    city.chimneys(k, [(-23, 5.6), (-17, 5.4), (-11.6, 6.2), (-3.2, 9.0), (4.2, 9.0), (12.5, 5.4), (18.5, 5.4), (25, 5.4), (30.5, 5.5), (36, 5.4), (43.5, 5.4), (-9.5, 20.2, -12), (7, 20.0, 10), (18, 24.3, 22), (28, 28.4, 22), (-22, 27.5, -45), (-30, 30.5, 22)], RIDGE, 1.3, 0.75, 1.7)


def build(k):
    materials(k)
    fronts(k)
    passage(k)
    courts(k)
    roofs(k)


if __name__ == "__main__":
    s.write("corvin_passage", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["w151664227", "w151664228", "w151664229"], cut=[WAY], ways=[[(0, -3, 0.1), (0, 12, 0.0), (0, 28, -0.2)]],
            info={"name": "Corvin köz, átjáró az Üllői útra", "name_en": "Corvin passage"})
