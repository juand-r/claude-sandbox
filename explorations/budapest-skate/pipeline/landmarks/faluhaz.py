"""Faluhaz, the longest block of flats in Budapest, 1970; renovated with coloured panels in 2009.              run: python landmarks/faluhaz.py

Frame of docs/landmarks.md: front looks east (82.3 degrees), z = 0 at 104.3 m above the sea.
Looked up: outline from the map (340.8 m, two straight parts shifted by 3.7 m, 18.8 m deep), ground floor and ten storeys, 15 staircases. Height 33 m (docs/landmarks.md, from photographs).
From photographs 01 to 03: panels of about 3.4 x 2.85 m; green fields that are thick in the lower storeys and thin out upwards, blue-grey and pale violet-grey ones between; loggias in every third
or fourth column; pale joints; pale end walls with four columns of windows; open ground floor on pillars; small pointed hoods in a row on the roof.
Guessed: the arrangement of the colours (drawn by chance with a fixed seed), places of passages, doors and ramps on the back.
"""
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import box

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import export  # noqa: E402
from shared_4 import light_weight  # noqa: E402
from shared_14 import place, sheet  # noqa: E402

GROUND, STOREY, FLOORS = 3.3, 2.85, 10
EAVES = GROUND + STOREY * FLOORS
TOP = EAVES + 0.95
PARTS = [(-170.4, -59.05, -11.15, 7.7, 33), (-59.05, 170.4, -7.5, 11.2, 68)]    # x0, x1, front, back, columns of panels
STAIR = 7                                                            # columns of panels to one staircase
BACK = 1.1                                                           # the ground floor stands back by this much
KINDS = "wwlnnlw"                                                      # wide window, loggia, narrow window
PASSAGES = {0: (12, 26), 1: (12, 33, 54)}                               # columns with a passage through the ground floor
FOOT = -1.2                                                          # the pavement sinks 0.66 m below z = 0 at the south end


def materials(k):
    joint = dict(pattern="panes", size=(3.375, STOREY), line=0.045, rough=0.92)
    k.material("pale", "#a2a3a8", color2="#c9cbc8", vary=0.05, **joint)          # the joints are pale lines in the photographs
    k.material("green", "#61836a", color2="#b9c9bc", vary=0.06, **joint)
    k.material("mint", "#80978a", color2="#c4cfc7", vary=0.06, **joint)
    k.material("blue", "#7d899b", color2="#c0c6cd", vary=0.06, **joint)
    k.material("end", "#a9a9a5", color2="#cbccc8", vary=0.05, **joint)
    k.material("white", "#c2c2be", vary=0.04, rough=0.8)
    k.material("glass", "#2a3138", rough=0.1, kind="window", pattern="panes", size=(0.95, 1.6), color2="#c0c0bb", line=0.07, lit=0.5)
    for i, c in enumerate(("#7f9486", "#8f9b9b", "#a0a3a7")):              # far away: storeys 1 to 3, 4 to 6, 7 to 10
        k.material(f"far{i}", "#2a3138", rough=0.15, kind="window", pattern="panes", size=(3.375, STOREY), color2=c, line=1.55, lit=0.45)
    k.material("dark", "#3c3f43", rough=0.9)
    k.material("shop", "#262c31", rough=0.1, kind="window", pattern="panes", size=(1.7, 2.9), color2="#8b8d8c", line=0.08, lit=0.7)
    k.material("concrete", "#8f8d88", vary=0.12, rough=0.93)
    k.material("roof", "#5c5d5e", vary=0.12, rough=0.95)
    k.material("metal", "#8a8f92", rough=0.45, metal=0.4)


def colours(n, seed):
    """Colour of every panel [storey][column]: green below, thinning out upwards, in fields two columns wide."""
    r = np.random.default_rng(seed)
    out = []
    for s in range(FLOORS):
        p = np.interp(s, [0, 2, 4, 9], [0.9, 0.62, 0.34, 0.06])
        row = []
        while len(row) < n:
            q = r.random()
            c = "green" if q < p * 0.7 else "mint" if q < p else "blue" if q < p + 0.24 else "pale"
            row += [c] * int(r.integers(1, 4))
        out.append(row[:n])
    return out


def window(k, x0, z0, x1, z1, y=-0.055):
    """Pane with a number of its own, which decides about its curtain and its light at night."""
    k.mesh([[x0, y, z0], [x1, y, z0], [x1, y, z1], [x0, y, z1]], [[0, 1, 2], [0, 2, 3]], uv=[[x0, z0], [x1, z0], [x1, z1], [x0, z1]], aux=k.rng.random())


def facade(k, L, n, seed, first):
    """Ten storeys of one long side: x from 0 to L."""
    w = L / n
    if k.lod == 2:
        for i, (a, b) in enumerate(((0, 3), (3, 6), (6, FLOORS))):
            a, b = a * STOREY, b * STOREY
            with k.use(f"far{i}"):
                m = max(1, n // 7)                                     # pieces one storey high and seven panels wide, each with its own light at night
                for x in range(m):
                    for z in np.arange(a, b - 0.1, STOREY):
                        x0, x1, u0, u1 = L * x / m, L * (x + 1) / m, n * 3.375 * x / m, n * 3.375 * (x + 1) / m
                        k.mesh([[x0, 0, GROUND + z], [x1, 0, GROUND + z], [x1, 0, GROUND + z + STOREY], [x0, 0, GROUND + z + STOREY]], [[0, 1, 2], [0, 2, 3]],
                               uv=[[u0, z], [u1, z], [u1, z + STOREY], [u0, z + STOREY]], aux=k.rng.random())
        return
    r = np.random.default_rng(seed + 100)
    for s, row in enumerate(colours(n, seed)):
        z = GROUND + s * STOREY
        i = 0
        while i < n:
            j = i
            while j < n and row[j] == row[i]:
                j += 1
            with k.use(row[i]):
                k.mesh([[i * w, 0, z], [j * w, 0, z], [j * w, 0, z + STOREY], [i * w, 0, z + STOREY]], [[0, 1, 2], [0, 2, 3]],
                       uv=[[i * 3.375, s * STOREY], [j * 3.375, s * STOREY], [j * 3.375, (s + 1) * STOREY], [i * 3.375, (s + 1) * STOREY]])
            i = j
        for i in range(n):
            kind = KINDS[(i + first) % STAIR]
            m = (i + 0.5) * w
            half, low, high = {"w": (1.0, 0.85, 2.3), "n": (0.6, 0.85, 2.3), "l": (1.35, 0.95, 2.45)}[kind]
            if k.lod == 0:
                with k.use("dark" if kind == "l" else "white"):
                    sheet(k, box(m - half - 0.08, z + low - 0.08, m + half + 0.08, z + high + 0.08), -0.03)
            with k.use("glass"):
                window(k, m - half + (0.5 if kind == "l" else 0), z + low, m + half, z + high)
            if k.lod == 0:
                q = r.random()
                if kind != "l" and q < 0.45:                          # shutters, some half down, some closed
                    with k.use("white"):
                        sheet(k, box(m - half, z + high - 0.3 - 2.5 * q, m + half, z + high), -0.075)
                if q > 0.9:                                          # air conditioners
                    with k.use("white"), k.nocollide():
                        k.box(0.8, 0.3, 0.55, m + half + 0.1, -0.18, z + 0.35)


def end(k, D):
    """End wall: five columns of pale panels, a few blue and green ones, four columns of narrower windows (photograph 01)."""
    if k.lod == 2:
        with k.use("end"):
            k.wall(D, TOP - GROUND, z=GROUND)
        return
    w, n = D / 5, 5
    tint = {(1, 0): "blue", (1, 1): "blue", (1, 2): "blue", (0, 2): "blue", (1, 3): "green", (1, 4): "green", (2, 4): "green", (6, 0): "green", (7, 0): "green", (5, 1): "blue", (4, 0): "blue"}
    for s in range(FLOORS):
        z = GROUND + s * STOREY
        for i in range(n):
            with k.use(tint.get((s, i), "end")):
                k.mesh([[i * w, 0, z], [(i + 1) * w, 0, z], [(i + 1) * w, 0, z + STOREY], [i * w, 0, z + STOREY]], [[0, 1, 2], [0, 2, 3]],
                       uv=[[i * 3.375, s * STOREY], [(i + 1) * 3.375, s * STOREY], [(i + 1) * 3.375, (s + 1) * STOREY], [i * 3.375, (s + 1) * STOREY]])
        for x in (D * 0.13, D * 0.37, D * 0.63, D * 0.87):
            with k.use("white"):
                sheet(k, box(x - 0.68, z + 0.8, x + 0.68, z + 2.35), -0.03)
            with k.use("glass"):
                window(k, x - 0.6, z + 0.88, x + 0.6, z + 2.27)
    with k.use("end"):
        k.wall(D, TOP - EAVES, z=EAVES)


def ground_floor(k, i):
    x0, x1, front, back, n = PARTS[i]
    w = (x1 - x0) / n
    open_ = [(x0 + c * w, x0 + (c + 1) * w) for c in PASSAGES[i]]
    edges = [x0 + (BACK if i == 0 else 0.0)] + [q for p in open_ for q in p] + [x1 - (BACK if i else 0.0)]
    y0, y1 = front + BACK, back - BACK
    for a, b in zip(edges[::2], edges[1::2]):
        with k.at(a, y0), k.use("concrete"):
            k.box(b - a, y1 - y0, GROUND - FOOT, (b - a) / 2, (y1 - y0) / 2, FOOT, top=False)
        if k.lod < 2:
            with k.at(a, y0), k.use("shop"):                             # shop windows between the pillars
                m = max(1, round((b - a) / 6.75))
                for q in range(m):
                    sheet(k, box((q + 0.08) * (b - a) / m, 0.45, (q + 0.92) * (b - a) / m, 2.85), -0.03)
    with k.use("white"):                                              # underside of the storeys that stand over it
        k.flat(box(x0, front, x1, back), GROUND, up=False)
    if k.lod < 2:
        with k.use("green"):
            for c in range(0, n + 1, 2):
                x = min(max(x0 + c * w, x0 + 0.25), x1 - 0.25)
                for y in (front + 0.3, back - 0.3):
                    k.box(max(0.45, k.min), max(0.55, k.min), GROUND - FOOT, x, y, FOOT, top=False)      # thinner ones would be missing at level 1, which is also the collision mesh
    for c in PASSAGES[i]:
        k.lamp(x0 + (c + 0.5) * w, (front + back) / 2, 2.9, 7)


def entrances(k, i):
    """Doors of the staircases on the back: canopy, door, three steps and a ramp with a rail."""
    x0, x1, front, back, n = PARTS[i]
    w = (x1 - x0) / n
    for c in range(3, n - 2, STAIR):
        with k.at(x0 + (c + 0.5) * w, back, yaw=180):
            k.lamp(0, -0.6, 2.75, 6)
            if k.lod == 2:
                continue
            with k.use("concrete"):
                k.box(3.6, 1.9 + BACK, 0.18, 0, BACK / 2 - 0.95, 2.95, bottom=True)
                k.box(3.0, 1.5 + BACK, 0.45 - FOOT, 0, BACK / 2 - 0.75, FOOT)
                with k.at(0, -1.5 - 3 * 0.33):
                    k.stairs(3.0, 3, 0.15, 0.33)
                # ramp along the wall
                k.face([(1.5, -1.5, 0.45), (6.6, -1.5, 0.0), (6.6, -0.1, 0.0), (1.5, -0.1, 0.45)])
                k.face([(1.5, -1.5, FOOT), (6.6, -1.5, FOOT), (6.6, -1.5, 0.0), (1.5, -1.5, 0.45)])
                k.face([(6.6, -0.1, FOOT), (1.5, -0.1, FOOT), (1.5, -0.1, 0.45), (6.6, -0.1, 0.0)])
            with k.use("shop"), k.at(0, BACK):
                sheet(k, box(-1.1, 0.45, 1.1, 2.85), -0.05)
            if k.lod == 0:
                with k.use("metal"):
                    k.tube([(1.5, -1.45, 1.4), (6.6, -1.45, 0.95)], 0.025, 4)
                    k.tube([(-1.5, -1.45, 1.4), (-1.5, -0.1, 1.4)], 0.025, 4)
                    for t in (0.0, 0.33, 0.66, 1.0):
                        k.beam((1.5 + 5.1 * t, -1.45, 0.45 - 0.45 * t), (1.5 + 5.1 * t, -1.45, 1.4 - 0.45 * t), 0.035)


def roof(k, i):
    x0, x1, front, back, n = PARTS[i]
    with k.use("roof"):
        k.flat(box(x0, front, x1, back), EAVES + 0.3 if k.lod < 2 else TOP)
    if k.lod == 2:                                                     # the thin parapet would be dropped and leave a slit
        with k.use("end"):
            k.prism(box(x0, front, x1, back), EAVES, TOP, top=False)
    with k.use("end"):
        for y, s in ((front, 1), (back, -1)) if k.lod < 2 else ():       # parapet
            k.box(x1 - x0, 0.25, TOP - EAVES, (x0 + x1) / 2, y + s * 0.125, EAVES)
        for x, s in ((x0, 1), (x1, -1)) if k.lod < 2 else ():
            k.box(0.25, back - front, TOP - EAVES, x + s * 0.125, (front + back) / 2, EAVES)
    w = (x1 - x0) / n
    for c in range(3, n - 2, STAIR):
        x = x0 + (c + 0.5) * w
        with k.use("end"):
            k.box(4.2, 5.0, 2.4, x, (front + back) / 2, EAVES + 0.3)
        if k.lod < 2:
            with k.use("metal"):                                       # pointed hoods behind the front edge
                for d in (-2.0, 2.0):
                    with k.at(x + d, front + 1.5, EAVES + 0.3):
                        P = [(-1.1, 0), (1.1, 0), (0, 1.9)]
                        k.plate(P, 1.6)


def build(k):
    materials(k)
    for i, (x0, x1, front, back, n) in enumerate(PARTS):
        with k.at(x0, front):
            facade(k, x1 - x0, n, 7 + i, 0)
        with k.at(x1, back, yaw=180):
            facade(k, x1 - x0, n, 17 + i, 3)
        for a, b in (((x1, front), (x1, back)), ((x0, back), (x0, front))):
            with k.along(a, b) as D:
                end(k, D)
        ground_floor(k, i)
        entrances(k, i)
        roof(k, i)


if __name__ == "__main__":
    light_weight()
    export("faluhaz", build, **place("faluhaz"), rays=(32, 16, 16), replaces=["w40664437"], info={"name": "Faluhaz", "local": "Faluház", "year": 1970})
