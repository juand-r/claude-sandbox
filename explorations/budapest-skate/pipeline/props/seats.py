"""Benches, tables, chairs and parasols.   python props/seats.py [name ...]   |   python props/seats.py preview out.png name [level]

Frame, levels and helpers: props/small.py.  People on a bench look to -y.
"""
import math
import sys

import numpy as np

from small import bar, body, box_edges, disc, keep, leaf, main, panel, ring_edges, rod, strap, top_edges  # noqa: F401  (sets the path to the kit)

KINDS = {}


def prop(name, **options):
    def add(f):
        KINDS[name] = (f, options)
        return f
    return add


def slat(k, length, w, t, y, z, pitch, i, x=0.0):
    """Board number i along x, its upper side at y, z, turned by `pitch` degrees about its length.  Each board gets its own piece of the wood."""
    a = math.radians(pitch)
    off = 0.37 * i
    with keep(k), k.at(x, y - off * math.cos(a), z - off * math.sin(a), pitch=pitch):
        k.box(length, w, t, 0, off, -t, bottom=True)


def bench_edges(length, front, back):
    """Front edge of the seat and top of the back rest, each (y, z)."""
    a = length / 2 - 0.02
    return [[[-a, *front], [a, *front], "bench"], [[-a, *back], [a, *back], "rail"]]


@prop("bench", info={"edges": bench_edges(1.86, (-0.27, 0.45), (0.34, 0.9))})
def bench(k):
    """Park bench: broad slats that run from the seat into the back in a curve, two black cast iron sides with curled feet and arm rests."""
    k.material("wood", "#6e5240", rough=0.7, pattern="planks", size=(2.6, 0.37), vary=0.13, line=0.0, color2="#2e2019")
    k.material("boards", "#684c3b", rough=0.75, pattern="planks", size=(2.6, 0.075), vary=0.13, line=0.014, color2="#1f1611")
    k.material("iron", "#23282a", rough=0.55, metal=0.25, vary=0.05)
    if k.lod == 2:
        with keep(k):
            with k.use("boards"):
                k.box(1.86, 0.46, 0.05, 0, -0.04, 0.40, bottom=True)
                with k.at(0, 0.19, 0.46, pitch=-18):
                    k.box(1.86, 0.045, 0.46)
            with k.use("iron"):
                for x in (-0.74, 0.74):
                    k.box(0.06, 0.4, 0.4, x, 0, 0, top=False)
        return
    seat = [(-0.255, 0.432, 22), (-0.175, 0.448, 4), (-0.09, 0.446, -4), (-0.005, 0.438, -5), (0.08, 0.432, -2), (0.155, 0.445, 24)]
    back = [(0.205, 0.53, 74), (0.235, 0.625, 72), (0.268, 0.72, 70), (0.305, 0.815, 67)]
    if k.lod == 0:
        with k.use("wood"):
            for i, (y, z, p) in enumerate(seat):
                slat(k, 1.86, 0.073, 0.032, y, z, p, i)
            for i, (y, z, p) in enumerate(back):
                slat(k, 1.86, 0.078, 0.028, y, z, p, i + 7)
            slat(k, 1.86, 0.06, 0.03, 0.332, 0.878, 48, 12)
    else:
        with keep(k), k.use("boards"):
            k.box(1.86, 0.45, 0.035, 0, -0.06, 0.41, bottom=True)
            with k.at(0, 0.19, 0.47, pitch=-19):
                k.box(1.86, 0.035, 0.45, bottom=True)
    with keep(k), k.use("iron"):
        for x in (-0.74, 0.74):
            if k.lod == 0:
                strap(k, [(-0.27, 0.0), (-0.285, 0.03), (-0.245, 0.10), (-0.225, 0.22), (-0.235, 0.33), (-0.275, 0.40)], 0.05, 0.028, x)                       # front leg
                strap(k, [(0.27, 0.0), (0.285, 0.03), (0.215, 0.12), (0.15, 0.25), (0.15, 0.38), (0.21, 0.47), (0.272, 0.62), (0.324, 0.78), (0.362, 0.88)], 0.05, 0.026, x)  # rear leg and back
                strap(k, [(-0.275, 0.405), (-0.17, 0.41), (0.05, 0.40), (0.16, 0.425)], 0.05, 0.026, x)                                                              # under the seat
                strap(k, [(-0.225, 0.22), (-0.12, 0.29), (0.02, 0.29), (0.145, 0.25)], 0.03, 0.02, x)                                                                # brace
                with k.nocollide():
                    strap(k, [(-0.24, 0.41), (-0.295, 0.50), (-0.285, 0.60), (-0.22, 0.655), (-0.05, 0.66), (0.12, 0.655), (0.235, 0.68)], 0.042, 0.022, x)          # arm rest
            else:
                k.beam((x, -0.25, 0), (x, -0.24, 0.41), 0.05, 0.05, caps=False), k.beam((x, 0.26, 0), (x, 0.15, 0.42), 0.05, 0.05, caps=False)
                with k.nocollide():
                    k.beam((x, -0.27, 0.42), (x, -0.27, 0.64), 0.045, 0.035, caps=False), k.beam((x, -0.28, 0.65), (x, 0.24, 0.67), 0.045, 0.03, caps=False)


@prop("bench_modern", info={"edges": bench_edges(1.8, (-0.25, 0.45), (0.30, 0.78))})
def bench_modern(k):
    """Bench of the renewed squares: flat steel frames, weathered hardwood boards, low back."""
    k.material("wood", "#75695a", rough=0.85, pattern="planks", size=(2.6, 0.37), vary=0.14, line=0.0, color2="#3a322a")
    k.material("boards", "#706455", rough=0.85, pattern="planks", size=(2.6, 0.12), vary=0.14, line=0.014, color2="#2a241e")
    k.material("steel", "#40474b", rough=0.5, metal=0.4, vary=0.05)
    if k.lod == 2:
        with keep(k):
            with k.use("boards"):
                k.box(1.8, 0.48, 0.05, 0, -0.01, 0.40, bottom=True), k.box(1.8, 0.04, 0.24, 0, 0.27, 0.54, bottom=True)
            with k.use("steel"):
                for x in (-0.8, 0.8):
                    k.box(0.07, 0.44, 0.4, x, 0, 0, top=False)
        return
    with k.use("wood" if k.lod == 0 else "boards"):
        if k.lod == 0:
            for i, y in enumerate((-0.195, -0.07, 0.055, 0.18)):
                slat(k, 1.8, 0.112, 0.036, y, 0.45, 0, i)
            for i, (y, z) in enumerate(((0.262, 0.60), (0.282, 0.725))):
                slat(k, 1.8, 0.108, 0.03, y, z, 80, i + 5)
        else:
            with keep(k):
                k.box(1.8, 0.49, 0.036, 0, -0.005, 0.414, bottom=True)
                with k.at(0, 0.265, 0.545, pitch=-10):
                    k.box(1.8, 0.03, 0.235, bottom=True)
    with keep(k), k.use("steel"):
        for x in (-0.78, 0.78):
            k.box(0.07, 0.012 if k.lod == 0 else 0.03, 0.41, x, -0.2), k.box(0.07, 0.012 if k.lod == 0 else 0.03, 0.41, x, 0.2)
            if k.lod == 0:
                k.box(0.07, 0.46, 0.014, x, 0, 0.40, bottom=True), k.box(0.07, 0.46, 0.012, x, 0, 0)
                strap(k, [(0.2, 0.41), (0.285, 0.47), (0.308, 0.60), (0.332, 0.76)], 0.05, 0.012, x)
            else:
                k.beam((x, 0.24, 0.42), (x, 0.30, 0.76), 0.05, 0.025, caps=False)


@prop("bench_flat", info={"edges": [[[-0.88, y, 0.45], [0.88, y, 0.45], "bench"] for y in (-0.22, 0.22)]})
def bench_flat(k):
    """Without a back: five boards on two feet of cast iron."""
    k.material("wood", "#725945", rough=0.75, pattern="planks", size=(2.6, 0.37), vary=0.14, line=0.0, color2="#2e2019")
    k.material("boards", "#6c523f", rough=0.8, pattern="planks", size=(2.6, 0.092), vary=0.14, line=0.014, color2="#1f1611")
    k.material("iron", "#2c3230", rough=0.55, metal=0.25, vary=0.05)
    if k.lod == 0:
        with k.use("wood"):
            for i in range(5):
                slat(k, 1.8, 0.08, 0.04, -0.184 + 0.092 * i, 0.45, 0, i)
        with keep(k), k.use("iron"):
            for x in (-0.66, 0.66):
                for s in (-1, 1):
                    strap(k, [(s * 0.21, 0.0), (s * 0.215, 0.025), (s * 0.15, 0.08), (s * 0.11, 0.2), (s * 0.13, 0.32), (s * 0.20, 0.395)], 0.055, 0.03, x)
                k.box(0.055, 0.42, 0.025, x, 0, 0.385, bottom=True), k.box(0.04, 0.22, 0.03, x, 0, 0.19, bottom=True)
        return
    with keep(k):
        with k.use("boards"):
            k.box(1.8, 0.45, 0.045, 0, 0, 0.405, bottom=True)
        with k.use("iron"):
            for x in (-0.66, 0.66):
                k.box(0.055, 0.30, 0.405, x, 0, 0, top=False)


@prop("bench_stone", info={"edges": ring_edges([(-0.98, -0.23, 0.45), (0.98, -0.23, 0.45), (0.98, 0.23, 0.45), (-0.98, 0.23, 0.45)], "ledge")})
def bench_stone(k):
    """Block of pale limestone on a set-back plinth, edges rounded by use."""
    k.material("stone", "#bdb5a4", rough=0.85, vary=0.12)
    k.material("plinth", "#77726a", rough=1.0, vary=0.12)
    with keep(k):
        with k.use("plinth"):
            k.box(1.84, 0.36, 0.09, top=False) if k.lod < 2 else None
        with k.use("stone"):
            if k.lod == 0:
                body(k, 2.0, 0.5, [(0.012, 0.08), (0.0, 0.092), (0.0, 0.43), (0.02, 0.45)], r=0.022, bottom=True)
            else:
                k.box(2.0, 0.5, 0.37 if k.lod == 1 else 0.45, 0, 0, 0.08 if k.lod == 1 else 0, bottom=k.lod == 1)


@prop("picnic_table", info={"edges": [[[-0.88, y, 0.75], [0.88, y, 0.75], "ledge"] for y in (-0.36, 0.36)] + [[[-0.88, y, 0.45], [0.88, y, 0.45], "bench"] for y in (-0.80, 0.80)]})
def picnic_table(k):
    """Heavy softwood table with two fixed benches, as in the parks and in the Buda hills."""
    k.material("wood", "#6f5d49", rough=0.85, pattern="planks", size=(2.6, 0.37), vary=0.15, line=0.0, color2="#3a2d20")
    k.material("boards", "#6a5846", rough=0.85, pattern="planks", size=(2.6, 0.15), vary=0.15, line=0.014, color2="#2a2017")
    k.material("frame", "#5c4b39", rough=0.9, vary=0.12)
    if k.lod == 0:
        with k.use("wood"):
            for i in range(5):
                slat(k, 1.8, 0.14, 0.045, -0.3 + 0.15 * i, 0.75, 0, i)
            for i, y in enumerate((-0.73, -0.59, 0.59, 0.73)):
                slat(k, 1.8, 0.132, 0.045, y, 0.45, 0, i + 6)
        with keep(k), k.use("frame"):
            for x in (-0.62, 0.62):
                for s in (-1, 1):
                    k.beam((x, s * 0.62, 0), (x, s * 0.25, 0.71), 0.045, 0.12)
                k.beam((x + 0.045, -0.78, 0.35), (x + 0.045, 0.78, 0.35), 0.045, 0.11), k.beam((x + 0.045, -0.36, 0.67), (x + 0.045, 0.36, 0.67), 0.045, 0.08)
            for s in (-1, 1):
                k.beam((s * 0.62, 0, 0.36), (s * 0.18, 0, 0.69), 0.045, 0.08, caps=False)
        return
    with keep(k):
        with k.use("boards"):
            k.box(1.8, 0.75, 0.05, 0, 0, 0.70, bottom=True)
            for s in (-1, 1):
                k.box(1.8, 0.28, 0.05, 0, s * 0.66, 0.40, bottom=k.lod == 1)
        with k.use("frame"):
            for x in (-0.62, 0.62):
                if k.lod == 1:
                    for s in (-1, 1):
                        k.beam((x, s * 0.62, 0), (x, s * 0.25, 0.71), 0.05, 0.11, caps=False)
                    k.beam((x, -0.78, 0.35), (x, 0.78, 0.35), 0.05, 0.1, caps=False)
                else:
                    leaf(k, [[x, -0.62, 0], [x, 0.62, 0], [x, 0.25, 0.7], [x, -0.25, 0.7]])


# ---- cafe ---------------------------------------------------------------------------------------------------------------------------------

def cafe_materials(k):
    k.material("cane", "#5d4c40", rough=0.7, pattern="paving", size=(0.022, 0.022), vary=0.12, line=0.006, color2="#2c241e")
    k.material("tube", "#4b3b31", rough=0.5, vary=0.05)
    k.material("top", "#8d8478", rough=0.35, vary=0.08)
    k.material("rim", "#4a4744", rough=0.4, metal=0.5)
    k.material("iron", "#25282a", rough=0.55, metal=0.3)


def chair(k):
    """Woven arm chair as on every terrace; the seat looks to -y (towards the table when it is placed there)."""
    if k.lod == 2:
        with k.use("cane"):
            leaf(k, [[-0.22, 0.2, 0.42], [0.22, 0.2, 0.42], [0.22, 0.25, 0.84], [-0.22, 0.25, 0.84]])
            k.mesh([[-0.23, -0.2, 0.44], [0.23, -0.2, 0.44], [0.23, 0.2, 0.44], [-0.23, 0.2, 0.44]], [[0, 1, 2], [0, 2, 3]])
            leaf(k, [[-0.04, -0.04, 0], [0.04, 0.04, 0], [0.04, 0.04, 0.44], [-0.04, -0.04, 0.44]])       # stands for the four legs, askew so that it is seen from everywhere
        return
    with keep(k):
        with k.use("cane"):
            k.box(0.44, 0.42, 0.045, 0, 0, 0.42, bottom=k.lod == 0)
            a = np.radians(np.linspace(-52, 52, 5 if k.lod == 0 else 3))
            low = [[0.30 * math.sin(t), -0.06 + 0.27 * math.cos(t), 0.46] for t in a]
            high = [[0.33 * math.sin(t), -0.05 + 0.32 * math.cos(t), 0.86 - 0.16 * (t / a[-1]) ** 2] for t in a]
            for i in range(len(a) - 1):
                q = [low[i], low[i + 1], high[i + 1], high[i]]
                w = [[0.13 * i, 0], [0.13 * (i + 1), 0], [0.13 * (i + 1), 0.4], [0.13 * i, 0.4]]
                k.mesh(q, [[0, 2, 1], [0, 3, 2]], w), k.mesh(q, [[0, 1, 2], [0, 2, 3]], w)
        with k.use("tube"):
            r = 0.0135 if k.lod == 0 else 0.02
            for s in (-1, 1):
                if k.lod == 0:
                    bar(k, (s * 0.21, -0.2, 0), (s * 0.235, -0.19, 0.64), 2 * r), bar(k, (s * 0.2, 0.22, 0), (s * 0.19, 0.19, 0.44), 2 * r)
                    with k.nocollide():
                        bar(k, (s * 0.24, -0.2, 0.65), (s * 0.262, 0.14, 0.70), 0.04, 0.02, caps=True)
                else:
                    bar(k, (s * 0.21, -0.2, 0), (s * 0.235, -0.19, 0.66), 2 * r)
                    bar(k, (s * 0.2, 0.22, 0), (s * 0.19, 0.19, 0.44), 2 * r)
            if k.lod == 0:
                rod(k, high, 0.015, 4)


def cups(k, z, places):
    """What stands on the tables: a cup on a saucer, a glass."""
    for i, (x, y) in enumerate(places):
        with k.use("china"):
            k.lathe([(0.068, 0.012), (0.0, 0.003)], n=9, x=x, y=y, z=z), k.lathe([(0.02, 0.006), (0.038, 0.06), (0.0, 0.045)], n=7, x=x, y=y, z=z)


@prop("table_two", info={"edges": ring_edges([(0.3 * math.cos(a), 0.3 * math.sin(a), 0.742) for a in np.radians(range(22, 382, 45))], "ledge")[::2]})
def table_two(k):
    """Round table with two chairs."""
    cafe_materials(k)
    k.material("china", "#dedbd2", rough=0.25)
    with keep(k):
        with k.use("top"):
            if k.lod == 2:
                k.mesh([[0.3 * math.cos(a), 0.3 * math.sin(a), 0.74] for a in np.radians(range(0, 360, 60))], [[0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 5]])
            else:
                k.lathe([(0, 0.715), (0.29, 0.715), (0.3, 0.722), (0.3, 0.737), (0.29, 0.742), (0, 0.742)] if k.lod == 0 else [(0, 0.71), (0.3, 0.71), (0.3, 0.742), (0, 0.742)], n=18)
        with k.use("iron"):
            if k.lod == 2:
                k.box(0.07, 0.07, 0.72, top=False)
            else:
                k.lathe([(0.22, 0), (0.21, 0.02), (0.05, 0.05), (0.03, 0.08), (0.03, 0.72)] if k.lod == 0 else [(0.2, 0.0), (0.035, 0.06), (0.035, 0.72)], n=12)
        if k.lod == 0:
            cups(k, 0.742, [(-0.13, -0.08), (0.12, 0.09)])
        for a, r in ((8, 0.56), (172, 0.58)):
            with k.at(yaw=a), k.at(0, r):
                chair(k)


@prop("table_four", info={"edges": top_edges(0.72, 0.75, 0.742)[::2]})
def table_four(k):
    """Square table with four chairs, pushed about a little."""
    cafe_materials(k)
    k.material("china", "#dedbd2", rough=0.25)
    with keep(k):
        with k.use("top"):
            if k.lod == 2:
                k.box(0.75, 0.75, 0.03, 0, 0, 0.715)
            elif k.lod == 1:
                k.box(0.75, 0.75, 0.03, 0, 0, 0.715, bottom=True)
            else:
                body(k, 0.75, 0.75, [(0.004, 0.715), (0, 0.72), (0, 0.738), (0.004, 0.742)], r=0.03, bottom=True)
        with k.use("iron"):
            if k.lod == 2:
                k.box(0.07, 0.07, 0.72, top=False)
            else:
                k.box(0.055, 0.055, 0.67, 0, 0, 0.04, top=False)
                for a in (0, 90) if k.lod == 0 else (0,):
                    with k.at(yaw=a + 45):
                        k.box(0.6, 0.05, 0.035)
        if k.lod == 0:
            cups(k, 0.742, [(-0.2, -0.17), (0.18, 0.2)])
            with k.use("iron"):
                k.box(0.1, 0.07, 0.1, 0.02, 0.0, 0.742)
        for a, r, turn in ((4, 0.60, 5), (93, 0.63, -8), (182, 0.58, 3), (267, 0.66, 12)):
            with k.at(yaw=a), k.at(0, r, yaw=turn):
                chair(k)


@prop("parasol")
def parasol(k):
    """Square parasol 3 x 3 m: canopy of four pieces with a hanging edge, ribs, wooden pole, concrete foot."""
    k.material("cloth", "#ffffff", rough=0.9, tint=True, vary=0.07)
    k.material("pole", "#75604a", rough=0.7)
    k.material("rib", "#a99a82", rough=0.7)
    k.material("foot", "#8b8780", rough=0.95, vary=0.1)
    e, z0, z1, hang = 1.5, 2.12, 2.6, 0.2
    c = [(-e, -e), (e, -e), (e, e), (-e, e)]
    with keep(k):
        with k.use("foot"):
            if k.lod == 0:
                body(k, 0.56, 0.56, [(0, 0), (0, 0.06), (0.015, 0.075)], r=0.03)
            else:
                k.box(0.56, 0.56, 0.075)
        with k.use("pole"):
            if k.lod == 0:
                rod(k, [(0, 0, 0.07), (0, 0, 2.58)], 0.026, 8), k.lathe([(0.04, 0.07), (0.04, 0.4), (0.027, 0.42)], n=8), k.sphere(0.035, 0, 0, 2.66, n=8)
            else:
                k.box(0.055, 0.055, 2.55, 0, 0, 0.07, top=False)
        n = {0: 4, 1: 2, 2: 1}[k.lod]
        with k.nocollide():
            for i in range(4):
                (ax, ay), (bx, by) = c[i], c[(i + 1) % 4]
                sag = lambda s, t: z1 + (z0 - z1) * s - 0.10 * math.sin(math.pi * s) * (4 * t * (1 - t)) * 0.8 - 0.06 * (4 * t * (1 - t)) * s                    # the cloth hangs through between the ribs
                p = lambda s, t: [(ax + (bx - ax) * t) * s, (ay + (by - ay) * t) * s, sag(s, t)]
                rows = np.linspace(0, 1, n + 1)
                v = [p(s, t) for s in rows for t in np.linspace(0, 1, n + 1)]
                m = n + 1
                f = [q for a in range(n) for b in range(n) for j in (a * m + b,) for q in (((j, j + m, j + m + 1),) if a == 0 else ((j, j + m, j + m + 1), (j, j + m + 1, j + 1)))]
                v, f = np.array(v), np.array(f)
                nn = np.zeros_like(v)
                g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
                for j in range(3):
                    np.add.at(nn, f[:, j], g)
                nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-9)[:, None]
                nn[np.linalg.norm(nn, axis=1) < 0.5] = (0, 0, 1)
                with k.use("cloth"):
                    k.mesh(v, f, v[:, :2], nn), k.mesh(v, f[:, ::-1], v[:, :2], -nn)
                    edge = v[-m:]
                    for j in range(n):                              # hanging edge
                        a, b = edge[j], edge[j + 1]
                        leaf(k, [[a[0], a[1], a[2] - hang], [b[0], b[1], b[2] - hang], b, a])
            if k.lod == 0:
                with k.use("rib"):
                    for x, y in c:
                        bar(k, (x * 0.02, y * 0.02, z1 - 0.045), (x * 0.985, y * 0.985, z0 - 0.02), 0.018, 0.026)
                        bar(k, (0, 0, 1.75), (x * 0.5, y * 0.5, (z0 + z1) / 2 - 0.04), 0.016, 0.022)
                    k.box(0.09, 0.09, 0.08, 0, 0, 1.70, bottom=True)
    # the canopy is out of reach of a skater, the pole is not


# ---- tables for play -----------------------------------------------------------------------------------------------------------------------

@prop("table_tennis", info={"edges": ring_edges([(-1.36, -0.75, 0.76), (1.36, -0.75, 0.76), (1.36, 0.75, 0.76), (-1.36, 0.75, 0.76)], "ledge")})
def table_tennis(k):
    """Concrete table with a net of sheet steel, 2.74 x 1.525 x 0.76, the long side along x."""
    k.material("top", "#6f8076", rough=0.6, vary=0.1)
    k.material("concrete", "#a8a49a", rough=0.95, vary=0.14)
    k.material("line", "#d8d8d2", rough=0.6)
    k.material("steel", "#7c8284", rough=0.5, metal=0.6, pattern="lattice", size=(0.03, 0.03), line=0.016)
    k.material("rail", "#7c8284", rough=0.5, metal=0.6)
    with keep(k):
        with k.use("concrete"):
            if k.lod == 0:
                body(k, 2.74, 1.525, [(0.03, 0.66), (0, 0.68), (0, 0.752), (0.008, 0.76)], r=0.04, seg=2, bottom=True, top=False)
                for x in (-0.8, 0.8):
                    k.plate([(x - 0.17, 0), (x + 0.17, 0), (x + 0.12, 0.67), (x - 0.12, 0.67)], 1.1, -0.55)
            else:
                k.box(2.74, 1.525, 0.1, 0, 0, 0.66, bottom=True)
                for x in (-0.8, 0.8):
                    k.box(0.3, 1.1, 0.66, x, 0, 0, top=False)
        with k.use("top"):
            k.box(2.72 if k.lod == 0 else 2.7, 1.505 if k.lod == 0 else 1.48, 0.003, 0, 0, 0.76)
        with k.use("line"):
            if k.lod < 2:
                w = 0.02 if k.lod == 0 else 0.035
                for y in (-0.735, 0, 0.735):
                    k.box(2.70, w, 0.002, 0, y, 0.7635)
                for x in (-1.345, 1.345):
                    k.box(w, 1.48, 0.002, x, 0, 0.7635)
        with k.nocollide():
            with k.use("rail"):
                k.box(0.02, 1.62, 0.02, 0, 0, 0.90, bottom=True)
                for s in (-1, 1):
                    k.box(0.03, 0.03, 0.2, 0, s * 0.8, 0.72)
            with k.use("steel" if k.lod == 0 else "rail"):
                leaf(k, [[0, -0.8, 0.765], [0, 0.8, 0.765], [0, 0.8, 0.90], [0, -0.8, 0.90]], [[0, 0], [1.6, 0], [1.6, 0.135], [0, 0.135]])


@prop("chess_table", info={"edges": ring_edges([(-0.38, -0.38, 0.75), (0.38, -0.38, 0.75), (0.38, 0.38, 0.75), (-0.38, 0.38, 0.75)], "ledge")})
def chess_table(k):
    """Concrete table with a board let into it, a stool on both sides."""
    k.material("concrete", "#a8a49a", rough=0.95, vary=0.14)
    k.material("dark", "#4a4640", rough=0.7)
    k.material("light", "#d2cbb9", rough=0.7)
    k.material("wood", "#75624d", rough=0.8, pattern="planks", size=(1.0, 0.1), line=0.008, color2="#3a2d20")
    with keep(k):
        with k.use("concrete"):
            if k.lod == 0:
                body(k, 0.8, 0.8, [(0.02, 0.66), (0, 0.68), (0, 0.735), (0.015, 0.75)], r=0.04, bottom=True), k.lathe([(0.2, 0), (0.13, 0.12), (0.11, 0.4), (0.16, 0.67)], n=12)
            else:
                k.box(0.8, 0.8, 0.09, 0, 0, 0.66, bottom=k.lod == 1), k.box(0.26, 0.26, 0.66, top=False)
        for s in (-1, 1):
            with k.use("concrete"):
                k.lathe([(0.16, 0), (0.13, 0.05), (0.13, 0.36), (0.18, 0.41)] if k.lod == 0 else [(0.17, 0), (0.17, 0.41)], n=12, y=s * 0.72)
            with k.use("wood"):
                k.lathe([(0.19, 0.41), (0.19, 0.45), (0, 0.45)], n=12, y=s * 0.72)
        with k.use("light"):
            k.box(0.46, 0.46, 0.002, 0, 0, 0.75)
        if k.lod == 0:
            with k.use("dark"):
                q = 0.055
                for i in range(8):
                    for j in range(i % 2, 8, 2):
                        x, y = (i - 4) * q, (j - 4) * q
                        k.mesh([[x, y, 0.7535], [x + q, y, 0.7535], [x + q, y + q, 0.7535], [x, y + q, 0.7535]], [[0, 1, 2], [0, 2, 3]])
        elif k.lod == 1:
            with k.use("dark"):
                k.box(0.3, 0.3, 0.002, 0, 0, 0.753)


if __name__ == "__main__":
    main(KINDS, sys.argv[1:])
