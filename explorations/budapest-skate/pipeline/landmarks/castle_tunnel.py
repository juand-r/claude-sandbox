"""The tube of the Castle Hill Tunnel (Budavari alagut, Adam Clark, 1853-1857) between its two gates, which belong to siklo_tunnel.py.

Looked up (Wikipedia): 350 m long, 9.5 m wide, 7.83 m high.  The two ends, the shape of the opening and the materials come from siklo_tunnel.py, in whose frame this model stands
(x to the north, y uphill to the west).  Lined with light tiles, as on photographs after the repair of 1973; two lanes of 3.2 m, a raised footway on each side, two rows of lamps: guessed from
photographs, not measured.
"""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import numpy as np

import siklo_tunnel as S
from kit.kit import export

A = np.array([35.5, -41.9 + 10.4, S.ROAD])                         # inner ends of the two mouths
B = np.array([36.1, 308.1 - 6.9, S.WEST])
WIDTH, HIGH, FOOT, KERB = 9.5, 7.83, 1.45, 0.2
RING = 12.0                                                        # metres between ribs and lamps


def build(k):
    k.material("tile", "#d8d2c2", rough=0.32, pattern="ashlar", size=(0.3, 0.15), line=0.006, color2="#9a927f", vary=0.05)
    k.material("base", "#8d8574", rough=0.45, pattern="ashlar", size=(0.3, 0.15), line=0.006, color2="#5f594c", vary=0.08)
    k.material("asphalt", "#434345", rough=0.9, vary=0.08)
    k.material("coping", "#b9b2a2", rough=0.8, pattern="ashlar", size=(1.1, 0.5), line=0.012, vary=0.1)
    k.material("paint", "#d9d8d2", rough=0.7)
    k.material("lamp", "#ffe2b0", rough=0.4, kind="light", lit=1.4)
    k.material("steel", "#5c6062", rough=0.5, metal=0.4)
    line = S.arch_line(WIDTH, HIGH, (14, 7, 4)[k.lod])
    c = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    n = int(round((B[1] - A[1]) / RING))
    at = lambda t: A + (B - A) * t
    t = np.linspace(0, 1, n + 1) if k.lod < 2 else np.array([0.0, 1.0])
    long = np.hypot(*(B - A)[1:])
    for i in range(len(line) - 1):                                 # the vault, seen from inside
        p, q = line[i], line[i + 1]
        v, f, uv = [], [], []
        for u in t:
            o = at(u)
            v += [o + [q[0], 0, q[1]], o + [p[0], 0, p[1]]]
            uv += [[u * long, c[i + 1]], [u * long, c[i]]]
        for j in range(len(t) - 1):
            f += [[2 * j, 2 * j + 2, 2 * j + 3], [2 * j, 2 * j + 3, 2 * j + 1]]
        with k.use("base" if max(p[1], q[1]) < 1.7 else "tile"):
            k.mesh(np.array(v), np.array(f), uv=np.array(uv))
    half = WIDTH / 2

    def strip(x0, x1, z, mat):
        v = np.array([at(u) + [x, 0, z] for u in t for x in (x0, x1)])
        f = [g for j in range(len(t) - 1) for g in ([2 * j, 2 * j + 1, 2 * j + 3], [2 * j, 2 * j + 3, 2 * j + 2])]
        with k.use(mat):
            k.mesh(v, np.array(f), uv=np.array([[x, u * long] for u in t for x in (x0, x1)]))

    def rise(x, side, z0, z1, mat):                                # side: 1 looks to +x
        v = np.array([at(u) + [x, 0, z] for u in t for z in (z0, z1)])
        f = np.array([g for j in range(len(t) - 1) for g in ([2 * j, 2 * j + 2, 2 * j + 3], [2 * j, 2 * j + 3, 2 * j + 1])])
        with k.use(mat):
            k.mesh(v, f if side > 0 else f[:, ::-1], uv=np.array([[u * long, z] for u in t for z in (z0, z1)]))

    inner = half - FOOT
    strip(-inner, inner, 0.0, "asphalt")
    strip(-half, -inner, KERB, "coping"), strip(inner, half, KERB, "coping")
    rise(-inner, 1, 0.0, KERB, "coping"), rise(inner, -1, 0.0, KERB, "coping")
    if k.lod == 2:
        return
    with k.nocollide():
        for j in range(int(long // 4.5)):                          # broken line in the middle
            u = (j + 0.3) * 4.5 / long
            o = at(u)
            with k.use("paint"):
                k.box(0.12, 1.6, 0.012, o[0], o[1], o[2], bottom=False)
        for j in range(n * 2):
            u = (j + 0.5) / (n * 2)
            o = at(u)
            for s in (-1, 1):
                x, z = s * 2.35, 6.35
                with k.use("steel"):
                    k.box(0.3, 1.3, 0.12, o[0] + x, o[1], o[2] + z + 0.06, bottom=False)
                with k.use("lamp"):
                    k.box(0.22, 1.2, 0.06, o[0] + x, o[1], o[2] + z, bottom=True)
            if j % 2 == 0:
                k.lamp(o[0], o[1], o[2] + 5.9, 26)


if __name__ == "__main__":
    export("castle_tunnel", build, S.E, S.N, S.FRONT, ground=S.GROUND, rays=(48, 24, 16),
           info={"name": "Castle Hill Tunnel", "hu": "Budavári alagút", "year": "1857", "architect": "Adam Clark", "text": "350 m under Castle Hill, from the Chain Bridge to Krisztinaváros."})
