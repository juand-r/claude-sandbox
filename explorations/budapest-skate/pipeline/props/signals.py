"""Traffic lights, 4 kinds (descriptions and sizes: prop_kinds.py).      python props/signals.py [kind ...]

The lights are materials of kind "light" named red, amber, green, in this order (people on foot: red, green).  `tex_scale` of these materials says which light it is
(ASPECT below); the shader does not use that number for anything else, so it can switch the lights by it.  Until something switches them only the red one burns at night
(lit of the others is 0).  Their colours are dark, as a lens that is off looks under its hood; `lit` makes up for that.

Frame: the lights look to -y; somebody who drives towards the signal sees x grow to the right, so the arm over the lane reaches to -x.
"""
import math

import numpy as np

from lamps import bar, curve, far_mast, main, stick

ASPECT = {"red": 11, "amber": 12, "green": 13, "walk_red": 14, "walk_green": 15}
POST = dict(color="#8b9091", rough=0.5, metal=0.3, vary=0.06)
BLACK = dict(color="#1b1d1e", rough=0.55, vary=0.05)
R, PITCH = 0.098, 0.29                                             # radius of a lens, distance between two of them


def materials(k, walk=False):
    k.material("post", **POST)
    k.material("black", **BLACK)
    k.material("edge", "#dcdedb", rough=0.5, vary=0.04)
    a = "walk_" if walk else ""
    k.material("red", "#4c0f0b" if walk else "#5c120c", rough=0.25, kind="light", lit=7.0 if walk else 4.0, tex_scale=ASPECT[a + "red"])
    if not walk:
        k.material("amber", "#5e3c0b", rough=0.25, kind="light", lit=0.0, tex_scale=ASPECT["amber"])
    k.material("green", "#0a3529" if walk else "#0b4634", rough=0.25, kind="light", lit=0.0, tex_scale=ASPECT[a + "green"])


def hood(k, r, top, low, n=8):
    """Visor over a lens, open below, longer above than at the sides; in the frame of the lens: x right, y up, z out."""
    a = np.radians(np.linspace(-28, 208, n + 1))
    out = low + (top - low) * np.clip(np.sin(a) * 0.75 + 0.25, 0, 1)
    p, q = np.column_stack([r * np.cos(a), r * np.sin(a), np.zeros(n + 1)]), np.column_stack([r * np.cos(a), r * np.sin(a), out])
    nn = np.column_stack([np.cos(a), np.sin(a), np.zeros(n + 1)])
    f = np.concatenate([[(i, i + 1, n + 2 + i), (i, n + 2 + i, n + 1 + i)] for i in range(n)])
    k.mesh(np.concatenate([p, q]), f, n=np.concatenate([nn, nn]))
    k.mesh(np.concatenate([p, q]) * [0.96, 0.96, 1], f[:, ::-1], n=-np.concatenate([nn, nn]))


def lens(k, mat, z, y, r=R, top=0.21):
    with k.at(0, y, z, pitch=90):                                  # the axis z of this frame points to -y
        with k.use(mat):
            if k.lod:
                k.face([(r * math.cos(t), r * math.sin(t), 0.004) for t in np.linspace(0, 2 * math.pi, 6, endpoint=False)])
            else:
                k.lathe([(r, 0.004), (r * 0.6, 0.022), (0, 0.03)], 12, crease=80)
        with k.use("black"):
            if k.lod == 0:
                hood(k, r * 1.10, top, 0.08)
            else:
                k.face([(r * 1.1, 0, 0), (r * 0.7, r * 1.1, 0), (r * 0.7, r * 1.1, top), (r * 1.1, 0, 0.1)]); k.face([(-r * 0.7, r * 1.1, 0), (-r * 1.1, 0, 0), (-r * 1.1, 0, 0.1), (-r * 0.7, r * 1.1, top)]); k.face([(r * 0.7, r * 1.1, 0), (-r * 0.7, r * 1.1, 0), (-r * 0.7, r * 1.1, top), (r * 0.7, r * 1.1, top)])


def plate(k, w, h, z0, y, round_=0.09, mat="black", edge=0.035):
    """Back plate with rounded corners: black in front with a white edge, grey behind.  z0: lower side, y: its front."""
    def shape(d):
        a, b, r, m = w / 2 - d, h / 2 - d, max(round_ - d, 0.01), 3 if not k.lod else 1
        pts = []
        for cx, cz, t0 in ((a - r, b - r, 0), (-a + r, b - r, 90), (-a + r, -b + r, 180), (a - r, -b + r, 270)):
            pts += [(cx + r * math.cos(math.radians(t0 + 90 * i / m)), z0 + h / 2 + cz + r * math.sin(math.radians(t0 + 90 * i / m))) for i in range(m + 1)]
        return pts
    big, small = shape(0), shape(edge)
    n = len(big)
    with k.use("edge"):
        for i in range(n):
            j = (i + 1) % n
            k.face([(big[i][0], y, big[i][1]), (big[j][0], y, big[j][1]), (small[j][0], y, small[j][1]), (small[i][0], y, small[i][1])])
    with k.use(mat):
        k.face([(x, y, z) for x, z in small])
        k.face([(x, y + 0.004, z) for x, z in big][::-1])


def head(k, lights, z, y, w=0.30, d=0.17, r=R, step=PITCH, back=True):
    """Black box with lights one above the other.  z: middle of the lowest, y: front of the box."""
    n, h = len(lights), step * len(lights)
    if back:
        plate(k, w + 0.30, h + 0.24, z - step / 2 - 0.12, y + d * 0.55)
    with k.use("black"):
        k.box(w * 0.94, d, h, 0, y + d / 2, z - step / 2, bottom=True)
        if not k.lod:
            for i in range(1, n):
                k.box(w * 0.97, d * 1.02, 0.012, 0, y + d / 2, z - step / 2 + step * i, bottom=True)
    for i, m in enumerate(reversed(lights)):
        lens(k, m, z + step * i, y, r)


def far_head(k, lights, z, y, x=0, w=0.42, step=PITCH):
    """Head from afar: a black board and a square for each light."""
    with k.at(x, 0, 0):
        n, h = len(lights), step * len(lights)
        with k.use("black"):
            q = [(-w / 2, y, z - step * 0.75), (w / 2, y, z - step * 0.75), (w / 2, y, z + h - step * 0.25), (-w / 2, y, z + h - step * 0.25)]
            k.face(q); k.face([(a, b + 0.01, c) for a, b, c in q][::-1])
        for i, m in enumerate(reversed(lights)):
            with k.use(m):
                k.face([(-0.09, y - 0.01, z + step * i - 0.09), (0.09, y - 0.01, z + step * i - 0.09), (0.09, y - 0.01, z + step * i + 0.09), (-0.09, y - 0.01, z + step * i + 0.09)])


def post(k, h, r=0.045, foot=0.057):
    with k.use("post"):
        if k.lod:
            k.lathe([(foot, 0), (foot, 0.95), (r, 1.0), (r, h)], 10)
        else:
            k.lathe([(0.12, 0), (0.12, 0.015), (foot, 0.02), (foot, 0.95), (r, 0.99), (r, h), (0, h + 0.012)], 12)
            k.box(0.07, 0.015, 0.24, 0, foot, 0.45, bottom=True)


def clamps(k, heights, y, r=0.045):
    """Brackets that hold a head on the post."""
    if k.lod:
        return
    with k.use("post"):
        for z in heights:
            k.lathe([(r + 0.004, z - 0.02), (r + 0.012, z - 0.018), (r + 0.012, z + 0.018), (r + 0.004, z + 0.02)], 10)
            k.box(0.035, -y, 0.03, 0, y / 2, z - 0.015, bottom=True)


THREE = ("red", "amber", "green")


def signal_vehicle(k):
    materials(k)
    low, y = 2.46, -0.255                                          # middle of the green light, front of the box
    if k.lod == 2:
        far_mast(k, 0.13, 0.11, 3.3, "post")
        return far_head(k, THREE, low, y, w=0.5)
    post(k, 3.4)
    clamps(k, (low - 0.05, low + 0.62), y + 0.17)
    head(k, THREE, low, y)


def signal_arm(k):
    materials(k)
    arm, top, low = 4.0, 5.95, 5.01                                # arm to -x; the three lights between 5.0 and 5.6, their middle at 5.3
    if k.lod == 2:
        far_mast(k, 0.20, 0.15, top, "post")
        with k.use("post"):
            stick(k, (0, 0, top - 0.06), (-arm - 0.2, 0, top + 0.06), 0.12)
        far_head(k, THREE, low, -0.2, -arm, 0.56)
        return far_head(k, THREE, 2.5, -0.28, w=0.42)
    with k.use("post"):
        k.lathe([(0.17, 0), (0.17, 0.02), (0.088, 0.025), (0.088, 1.0), (0.076, 1.05), (0.066, top - 0.5)] if not k.lod else [(0.088, 0), (0.088, 1.0), (0.066, top - 0.5)], 12)
        if not k.lod:
            k.box(0.10, 0.02, 0.38, 0, 0.085, 0.5, bottom=True)
        with k.nocollide():                                        # one bent tube: mast and arm, as on most crossings
            path = [(-x, 0, z) for x, z in curve([(0, top - 0.52), (0.03, top - 0.25), (0.22, top - 0.04), (0.8, top + 0.02), (2.2, top + 0.05), (arm + 0.28, top + 0.08)], 3)]
            bar(k, path, np.linspace(0.066, 0.045, len(path)) if not k.lod else 0.055, 10)
    with k.nocollide(), k.at(-arm, 0, 0):
        if not k.lod:
            with k.use("post"):
                for z in (low + 0.1, low + 0.55):
                    k.box(0.04, 0.10, 0.04, 0, -0.02, z)
                k.box(0.045, 0.045, top - low + 0.08, 0, 0.03, low)
        head(k, THREE, low, -0.20)
    clamps(k, (2.45, 3.12), -0.115, 0.07)
    head(k, THREE, 2.5, -0.285, back=False)


def disc(k, x, z, r, y, n=8):
    k.face([(x + r * math.cos(t), y, z + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)])


def signal_pedestrian(k):
    """Two lights with the standing and the walking figure, and the yellow box with the button."""
    materials(k, walk=True)
    k.material("button", "#d8a818", rough=0.5, vary=0.04)
    low, y, step = 2.22, -0.23, 0.27
    if k.lod == 2:
        far_mast(k, 0.12, 0.11, 2.9, "post")
        return far_head(k, ("red", "green"), low, y, w=0.34, step=step)
    post(k, 2.9)
    clamps(k, (low - 0.02, low + 0.30), y + 0.15)
    with k.use("black"):
        k.box(0.27, 0.15, step * 2, 0, y + 0.075, low - step / 2, bottom=True)
        for i in (0, 1):
            with k.at(0, y, low + step * i, pitch=90):
                if not k.lod:
                    hood(k, 0.112, 0.19, 0.08)
    f = y - 0.006
    figure = {                                                     # outlines of body and legs: x, z in metres from the middle of the light, anticlockwise
        "red": ([(-0.030, 0.030), (-0.026, -0.085), (-0.004, -0.085), (0.004, -0.085), (0.026, -0.085), (0.030, 0.030), (0.022, 0.044), (-0.022, 0.044)],),
        "green": ([(-0.018, 0.044), (-0.052, -0.012), (-0.042, -0.02), (-0.018, 0.012), (-0.016, -0.03), (0.018, -0.03), (0.018, 0.012), (0.046, -0.008), (0.054, 0.002), (0.02, 0.044)],
                  [(-0.016, -0.028), (-0.046, -0.085), (-0.024, -0.085), (0.0, -0.045), (0.028, -0.085), (0.05, -0.085), (0.018, -0.028)])}
    for m, z in (("green", low), ("red", low + step)):
        with k.use(m):
            if k.lod:
                k.face([(-0.04, f, z - 0.085), (0.04, f, z - 0.085), (0.04, f, z + 0.085), (-0.04, f, z + 0.085)])
                continue
            for part in figure[m]:
                k.face([(x, f, z + q) for x, q in part])
            disc(k, 0, z + 0.066, 0.019, f)
    if not k.lod:
        with k.use("button"):
            k.box(0.085, 0.06, 0.15, 0, -0.085, 1.02, bottom=True)
        with k.use("black"):
            k.box(0.045, 0.012, 0.045, 0, -0.118, 1.05, bottom=True)


def signal_tram(k):
    """White bars on black: level = stop, dot = the light is about to change, upright = go.  The plate has the round ends of the Budapest tram signals."""
    k.material("post", **POST)
    k.material("black", **BLACK)
    k.material("edge", "#dcdedb", rough=0.5, vary=0.04)
    for name, lit in (("red", 2.0), ("amber", 0.0), ("green", 0.0)):
        k.material(name, "#b9bbb6", rough=0.25, kind="light", lit=lit, tex_scale=ASPECT[name])
    low, y, step, r = 2.42, -0.17, 0.20, 0.072
    if k.lod == 2:
        far_mast(k, 0.12, 0.11, 3.0, "post")
        with k.use("edge"):
            k.box(0.40, 0.02, 0.92, 0, -0.06, low - 0.26)
        with k.use("black"):
            k.box(0.33, 0.02, 0.85, 0, -0.075, low - 0.225)
        return far_head(k, THREE, low, -0.095, w=0.17, step=step)
    post(k, 3.05)
    clamps(k, (low, low + 0.4), y + 0.12)
    plate(k, 0.40, 0.92, low - 0.26, y + 0.09, round_=0.195, edge=0.04)
    with k.use("black"):
        k.box(0.17, 0.10, step * 3, 0, y + 0.05, low - step / 2, bottom=True)
        for i in range(3):
            with k.at(0, y, low + step * i, pitch=90):
                if not k.lod:
                    hood(k, r * 1.12, 0.15, 0.06, 6)
    f = y - 0.006
    bars = {"green": (0.016, 0.052), "red": (0.052, 0.016)}
    for m, z in (("green", low), ("amber", low + step), ("red", low + 2 * step)):
        with k.use(m):
            if m == "amber":
                disc(k, 0, z, 0.024, f, 8 if not k.lod else 4)
            else:
                a, b = bars[m]
                k.face([(-a, f, z - b), (a, f, z - b), (a, f, z + b), (-a, f, z + b)])


KINDS = [signal_pedestrian, signal_vehicle, signal_arm, signal_tram]
INFO = {"signal_arm": {"edges": [[[-0.5, 0, 6.02], [-4.25, 0, 6.08], "rail"]]}}

if __name__ == "__main__":
    main(KINDS, INFO)
