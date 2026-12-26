"""Music Fountain at the south end of Margaret Island (1962, rebuilt 2013) and Bodor's music well at its north end (1936, after a well of 1820-1822 in Transylvania).

Fountain: OpenStreetMap w180740489, round, 35.8 m across.  From photographs 03, 05 and 06 (state after 2013): low pale stone rim, turquoise pool, inner pool of 21 m on two low steps, tall jet in the middle, a ring of thin
jets, six steel frames shaped like goblets that spray water.  Height of the tall jet from photographs 03 and 06 (about as high as half the basin is wide); Wikipedia gives more than 25 m for the best moments.
Well: OpenStreetMap w204319255, round, 9.1 m across.  Proportions from photograph 07 with that width: base 3.9 m, columns to 7.6, ring to 9.3, dome to 11.5, figure of Neptune to 13.5 m.
The jets are thin sheets with a pattern full of holes, a stand-in for particles; their feet and heights are in info["jets"].
Guessed: number of the thin jets, steps of the well's stairs, back side of the well.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit.site import Site  # noqa: E402
import shared_g9 as S  # noqa: E402

E, N, FRONT = 347.62, 2322.30, 185.1
site = Site(E, N, FRONT)
R, INNER = 17.8, 10.4
WELL = site.to_world(384.7, 1873.8)
JETS = [[0.0, 0.0, 0.9, 14.0]] + [[round(4.6 * math.cos(a), 2), round(4.6 * math.sin(a), 2), 0.9, 6.5] for a in np.arange(6) * math.pi / 3] + [[round(8.2 * math.cos(a), 2), round(8.2 * math.sin(a), 2), 0.9, 3.4] for a in (np.arange(12) + 0.5) * math.pi / 6]


def materials(k):
    k.material("rim", "#d6ccb6", rough=0.8, pattern="ashlar", size=(1.4, 0.6), line=0.010, vary=0.09, color2="#a3967c")
    k.material("step", "#a99878", rough=0.8, pattern="ashlar", size=(1.1, 0.4), line=0.012, vary=0.12, color2="#7e7058")
    k.material("water", "#2f8f9d", rough=0.04, kind="glass", vary=0.10)
    k.material("spray", "#eaf1f3", rough=0.5, vary=0.05)
    k.material("steel", "#c9cdd0", rough=0.3, metal=0.9)
    k.material("foam", "#dfeaec", rough=0.8, vary=0.15)


def streaks(k, seed, path, count, spread, length, width):
    """Slivers of falling water, visible from both sides.  path: array of points; spread: radius around it at the start and at the end; length: share of the path that one sliver covers."""
    q = np.random.default_rng(seed); P = np.asarray(path, float); s = np.linspace(0, 1, len(P)); on = lambda t: np.column_stack([np.interp(t, s, P[:, i]) for i in range(3)])
    t = q.uniform(0, 1, count) ** 0.8 * (1 - length); d = length * q.uniform(0.4, 1.0, count); a, b = on(t), on(t + d); turn = q.uniform(0, 2 * math.pi, count); r = np.sqrt(q.uniform(0.05, 1, count))
    o = np.column_stack([np.cos(turn), np.sin(turn), np.zeros(count)]); across = np.column_stack([-o[:, 1], o[:, 0], o[:, 2]]) * (width * q.uniform(0.6, 1.4, count))[:, None] / 2; R = lambda u: (r * (spread[0] + (spread[1] - spread[0]) * u))[:, None]
    a, b = a + o * R(t), b + o * R(t + d); v = np.concatenate([a - across, a + across, b]); i = np.arange(count); n = o * 0.7 + [0, 0, 0.7]
    f = np.column_stack([i, i + count, i + 2 * count]); k.mesh(np.concatenate([v, v - np.tile(o, (3, 1)) * 0.004]), np.concatenate([f, f[:, ::-1] + 3 * count]), n=np.tile(n, (6, 1)))


def jet(k, x, y, z, h, r):
    """Jet: a white core that thickens upwards and slivers of water around it."""
    with k.use("spray"), k.nocollide(), k.at(x, y, z):
        c = 0.03 + 0.17 * r; k.lathe([(0.5 * c, 0), (0.7 * c, 0.3 * h), (1.0 * c, 0.6 * h), (1.15 * c, 0.8 * h), (0.7 * c, 0.93 * h), (0, h)], k.seg(7, 4))
        if k.lod < 2:
            streaks(k, int(100 * h + 7 * x), [(0, 0, 0.02 * h), (0, 0, h)], int((22 if k.lod == 0 else 5) * h * (0.4 + r)), (0.10 * r, r), 0.11, 0.05 if k.lod == 0 else 0.12)
    with k.use("foam"), k.nocollide(), k.at(x, y, z):
        k.lathe([(1.3 * r + 0.1, 0), (0.6 * r, 0.10 + 0.08 * r), (0, 0.14 + 0.12 * r)], k.seg(9, 5))


def goblet(k):
    """Steel frame of the outer pool: stems that bend outwards to a ring with nozzles, water falling from it."""
    with k.use("steel"), k.nocollide():
        for a in k.ring(k.seg(7, 4), 0.0):
            k.tube([(0.10, 0, 0), (0.16, 0, 0.8), (0.42, 0, 1.6), (0.95, 0, 2.3)], 0.028, 4)
        ring = [(0.95 * math.cos(t), 0.95 * math.sin(t), 2.3) for t in np.linspace(0, 2 * math.pi, k.seg(15, 7))]; k.tube(ring, 0.03, 4)
    with k.use("spray"), k.nocollide():
        for i in range(k.seg(10, 5)):
            with k.at(yaw=36.0 * i):
                p = [(0.95, 0, 2.3), (1.25, 0, 2.55), (1.65, 0, 2.2), (1.95, 0, 1.2), (2.05, 0, 0.0)]; k.tube(p, 0.016 if k.lod == 0 else 0.05, 3)
                if k.lod == 0:
                    streaks(k, i, p, 12, (0.02, 0.16), 0.18, 0.04)


def fountain(k):
    materials(k); n = k.seg(64, 20)
    with k.use("rim"):
        k.lathe([(R, -0.9), (R, 0.44), (R - 0.05, 0.50), (R - 0.95, 0.50), (R - 1.0, 0.46), (R - 1.0, -0.2)], n)
        k.lathe([(R + 1.1, -0.6), (R + 1.1, 0.17), (R - 0.02, 0.19)], n)                                          # low step around the rim
        k.lathe([(INNER, 0.0), (INNER, 0.95), (INNER - 0.05, 1.0), (INNER - 0.75, 1.0), (INNER - 0.8, 0.6)], n)
    with k.use("step"):
        k.lathe([(INNER + 1.5, 0.0), (INNER + 1.5, 0.42), (INNER + 0.8, 0.44), (INNER + 0.8, 0.70), (INNER, 0.72)], n)
    with k.use("water"):
        k.cylinder(R - 0.98, 0.34, n=n); k.cylinder(INNER - 0.78, 0.86, n=n)
    if k.lod < 2:
        for x, y, z, h in JETS:
            if k.lod == 0 or h > 5:
                jet(k, x, y, z, h, 0.95 if h > 10 else 0.42 if h > 5 else 0.22)
        for i in range(6):
            a = math.pi / 6 + i * math.pi / 3
            with k.at(14.2 * math.cos(a), 14.2 * math.sin(a), 0.34):
                goblet(k)
    else:
        jet(k, *JETS[0][:3], JETS[0][3], 0.95)
    for i in range(4):                                             # floodlights in the inner pool: the jets shine at night (photograph 05)
        a = math.pi / 4 + i * math.pi / 2; k.flood(6.5 * math.cos(a), 6.5 * math.sin(a), 1.2, 45, (-math.cos(a), -math.sin(a)))
    for i in range(6):
        a = i * math.pi / 3; k.lamp(5.6 * math.cos(a), 5.6 * math.sin(a), 1.25, 22); k.lamp(14.2 * math.cos(a + math.pi / 6), 14.2 * math.sin(a + math.pi / 6), 0.9, 8)


# ---- Bodor's well ---------------------------------------------------------------------------------------------------------------------------

BASE, COLUMNS, RING, DOME = 3.9, 7.6, 9.3, 11.5


def well(k):
    k.material("plaster", "#cfc6b4", rough=0.9, vary=0.10)
    k.material("stone", "#b0917f", rough=0.8, pattern="ashlar", size=(0.9, 0.3), line=0.010, vary=0.14, color2="#7b5a4d")
    k.material("marble", "#8c5a3f", rough=0.35, vary=0.22)
    k.material("cream", "#ddd3ae", rough=0.8, vary=0.07)
    k.material("copper", "#6f8577", rough=0.6, metal=0.2, pattern="seams", size=(0.55, 3.0), color2="#566b5e", vary=0.12)
    k.material("iron", "#26292a", rough=0.6, metal=0.1)
    k.material("bronze", "#3d423c", rough=0.4, metal=0.9)
    r0, r1, r2 = 4.55, 6.05, 6.35; n = k.seg(40, 14); steps = k.seg(22, 11)
    with k.use("plaster"):
        k.lathe([(r0, -0.4), (r0, BASE - 0.25)], n)
    with k.use("stone"):
        k.lathe([(r0, BASE - 0.25), (r0 + 0.16, BASE - 0.18), (r0 + 0.16, BASE), (0, BASE)], n); k.lathe([(5.2, -0.4), (5.2, 0.18), (0, 0.18)], n, 0, -1.9, 0) if k.lod < 2 else None
    for s in k.mirrored("x"):                                      # stairs from the middle of the front up to the side
        ang = lambda t: math.radians(-90 + 14 + 100 * t); at = lambda r, t: (r * math.cos(ang(t)), r * math.sin(ang(t)))
        for i in range(steps):
            a, b, z, zz = i / steps, (i + 1) / steps, BASE * (i + 1) / steps, BASE * i / steps
            with k.use("stone"):
                k.face([[*at(r0, a), z], [*at(r1, a), z], [*at(r1, b), z], [*at(r0, b), z]]); k.face([[*at(r1, a), zz], [*at(r0, a), zz], [*at(r0, a), z], [*at(r1, a), z]][::-1])
            with k.use("plaster"):                                 # string wall outside
                k.face([[*at(r2, a), -0.4], [*at(r2, b), -0.4], [*at(r2, b), z + 0.30], [*at(r2, a), zz + 0.30]]); k.face([[*at(r1, b), zz - 0.2], [*at(r1, a), zz - 0.2], [*at(r1, a), zz + 0.30], [*at(r1, b), z + 0.30]])
            with k.use("stone"):
                k.face([[*at(r1, a), zz + 0.30], [*at(r2, a), zz + 0.30], [*at(r2, b), z + 0.30], [*at(r1, b), z + 0.30]])
        with k.use("stone"):
            k.box(0.55, 0.55, 1.15, *at(6.2, -0.02), 0); k.box(0.70, 0.70, 0.12, *at(6.2, -0.02), 1.15, bottom=True); k.box(0.42, 0.42, 0.85, *at(6.2, 1.02), BASE - 0.3)
            for i in range(k.seg(6, 3)):                           # landing at the top
                a, b = 1 + 0.10 * i / k.seg(6, 3), 1 + 0.10 * (i + 1) / k.seg(6, 3); k.face([[*at(r0, a), BASE], [*at(r2, a), BASE], [*at(r2, b), BASE], [*at(r0, b), BASE]])
        with k.use("plaster"):
            p, q = at(r2, 1.0), at(r2, 1.10); w = at(r0, 1.10); k.face([[*p, -0.4], [*q, -0.4], [*q, BASE], [*p, BASE]]); k.face([[*q, -0.4], [*w, -0.4], [*w, BASE], [*q, BASE]])
        with k.use("iron"):
            for r in (r0 + 0.12, r2 - 0.12):
                for i in range(6):
                    x, y = at(r, i / 5); z = BASE * i / 5 + (0.1 if r < 5 else 0.30); k.box(0.07, 0.07, 0.95, x, y, z)
                k.tube([(*at(r, i / 10), BASE * i / 10 + (1.02 if r < 5 else 1.22) - 0.10 * (i % 2)) for i in range(11)], 0.028, 4)
    if k.lod < 2:                                                  # railing of the terrace, open where the stairs arrive
        for a0, a1 in ((38, 142), (205, 335)):
            m = k.seg(int((a1 - a0) / 5), 6); pts = [(4.42 * math.cos(math.radians(a)), 4.42 * math.sin(math.radians(a))) for a in np.linspace(a0, a1, m)]
            with k.use("iron"):
                if k.lod == 0:
                    k.fence(pts, 0.95, z=BASE, step=0.24, bar=0.02, rail=0.045, post=1.6)
                else:
                    for z in (0.12, 0.93):
                        k.tube([(x, y, BASE + z) for x, y in pts], 0.05, 3)
    with k.use("marble"):
        for i in range(8):
            a = math.radians(22.5 + 45 * i)
            if k.lod == 2:
                x, y = 2.42 * math.cos(a), 2.42 * math.sin(a); k.prism([(x - 0.24, y - 0.24), (x + 0.24, y - 0.24), (x + 0.24, y + 0.24), (x - 0.24, y + 0.24)], BASE, COLUMNS, top=False)
                continue
            with k.at(2.42 * math.cos(a), 2.42 * math.sin(a), BASE):
                k.box(0.62, 0.62, 0.22); k.lathe([(0.27, 0.22), (0.30, 0.30), (0.20, 0.42), (0.21, 1.6), (0.175, 3.35), (0.25, 3.45), (0.25, 3.55)], k.seg(12, 5))
                with k.use("cream"):
                    k.box(0.60, 0.60, 0.16, z=COLUMNS - BASE - 0.16, bottom=True)
    with k.use("cream"):
        k.lathe([(1.0, COLUMNS + 0.45), (2.05, COLUMNS), (2.72, COLUMNS), (2.72, COLUMNS + 0.42), (2.80, COLUMNS + 0.46), (2.70, COLUMNS + 0.62), (2.70, COLUMNS + 1.02), (2.92, COLUMNS + 1.12), (3.05, COLUMNS + 1.30), (3.05, COLUMNS + 1.42), (2.72, COLUMNS + 1.50), (2.66, RING)], k.seg(36, 12))
    with k.use("iron"):
        k.lathe([(0, COLUMNS + 0.42), (1.02, COLUMNS + 0.44)][::-1], k.seg(20, 8))
    with k.use("copper"):
        k.dome(2.70, DOME - RING, z=RING - 0.05, n=k.seg(32, 10), rows=k.seg(6, 3), r_top=0.42, ribs=12, rib=(0.07, 0.05)); k.lathe([(0.46, 0), (0.42, 0.10), (0.42, 0.42), (0.50, 0.46), (0.50, 0.52), (0, 0.54)], k.seg(14, 6), z=DOME - 0.02)
    f = S.Fig(); S.nude(f, 0, 0, 1.0, arms=0, seed=5); S.rod(f, (0.30, -0.12, 0.0), (0.30, -0.12, 1.02), 0.012)
    for d in (-0.07, 0, 0.07):
        S.rod(f, (0.30 + d, -0.12, 1.02), (0.30 + d, -0.12, 1.17), 0.010)
    S.rod(f, (0.23, -0.12, 1.02), (0.37, -0.12, 1.02), 0.012)
    with k.use("bronze"), k.at(0, 0, DOME + 0.52, scale=1.5):
        f.draw(k, 1100, res=0.014)
    for a in (45, 135, 225, 315):
        k.flood(8.4 * math.cos(math.radians(a)), 8.4 * math.sin(math.radians(a)), 0.4, 26, (-math.cos(math.radians(a)), -math.sin(math.radians(a))))
    k.lamp(0, 0, COLUMNS - 0.3, 12)


if __name__ == "__main__":
    S.export("music_fountain", fountain, e=E, n=N, front=FRONT, info={"name": "Zenélő szökőkút", "year": 1962, "jets": JETS})
    S.export("bodor_well", well, e=float(WELL[0]), n=float(WELL[1]), front=FRONT, replaces=["w204319255"], info={"name": "Bodor-kút", "year": 1936})
