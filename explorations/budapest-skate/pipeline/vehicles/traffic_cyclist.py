"""Somebody on a bicycle who rides, for web/src/world/traffic_draw.js.  Writes web/data/vehicles/cyclist.bin

    python vehicles/traffic_cyclist.py [preview <picture.png>]

The legs are seven stiff parts, each with a material of its own, the first seven of the palette.  They are modelled for one place of the pedals (info.rider.angle); the browser works out
hip, knee and foot for every other one.  Frame of the kit: front towards -y, z up.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np

from kit import export
from kit.kit import preview
from props.small import bar, cycle_materials, disc, handlebar, hoop_band, keep, rod, saddle, wheel

R, FRONT, BACK = 0.34, -0.52, 0.52                                 # wheels: radius, axles
HIP, HUB, CRANK = (0.21, 0.985), (0.09, 0.29), 0.17                # y, z
THIGH, SHIN, ANKLE = 0.43, 0.43, (0.045, 0.075)                    # the ankle, seen from the pedal
ANGLE, WIDE, STANCE = 90.0, 0.10, 0.09                             # of the left pedal, from the top forwards; half the distance of the feet, of the hips
PARTS = ("thigh_l", "shin_l", "shoe_l", "thigh_r", "shin_r", "shoe_r", "crank")


def leg(angle):
    """-> knee, ankle, pedal as (y, z)"""
    a = math.radians(angle)
    pedal = np.array([HUB[0] - CRANK * math.sin(a), HUB[1] + CRANK * math.cos(a)])
    ankle = pedal + ANKLE
    d = ankle - HIP
    far = min(np.hypot(*d), THIGH + SHIN - 0.001)
    b = math.acos((THIGH ** 2 + far ** 2 - SHIN ** 2) / (2 * THIGH * far))
    u = d / np.hypot(*d)
    knee = np.array(HIP) + THIGH * np.array([u[0] * math.cos(b) + u[1] * math.sin(b), -u[0] * math.sin(b) + u[1] * math.cos(b)])
    return knee, ankle, pedal


def bicycle(k):
    t, n = (1.0, 6) if k.lod == 0 else (1.5, 4)
    bb, st, ht, hb = (0, *HUB), (0, 0.215, 0.78), (0, -0.335, 0.85), (0, -0.383, 0.71)
    wheel(k, BACK, R), wheel(k, FRONT, R)
    with k.use("frame"):
        for a, b, r in (((0, -0.35, 0.815), (0, 0.205, 0.755), 0.0145), ((0, -0.375, 0.735), bb, 0.0175), (bb, st, 0.0155), (hb, ht, 0.019)):
            rod(k, [a, b], r * t, n)
        for s in (-1, 1) if k.lod < 2 else (0.5,):
            rod(k, [(s * 0.03, 0.11, 0.29), (s * 0.055, BACK, R)], 0.0095 * t, 4)
            rod(k, [(s * 0.02, 0.2, 0.73), (s * 0.055, BACK, R)], 0.008 * t, 4)
            rod(k, [(s * 0.028, -0.39, 0.70), (s * 0.05, FRONT, R)], 0.0115 * t, 4)
    with k.use("black"):
        rod(k, [st, (0, 0.245, 0.93)], 0.013 * t, n)
        rod(k, [ht, (0, -0.318, 0.95), (0, -0.365, 0.985)], 0.013 * t, n)
        handlebar(k, -0.37, 0.985)
        if k.lod < 2:
            for y, a0, a1 in ((BACK, -8, 150), (FRONT, -20, 112)):
                for side in (1, -1):
                    with k.at(0, y, R):
                        hoop_band(k, [(-0.026, R + 0.016), (0, R + 0.026), (0.026, R + 0.016)][::side], 8 if k.lod == 0 else 4, a0, a1)
            bar(k, (0, 0.27, 0.735), (0, 0.72, 0.725), 0.1, 0.014)
            with k.at(-0.045, *HUB, yaw=-90):
                disc(k, 0.09, 0, 0, 0, 12, both=True)
    with k.use("saddle"):
        saddle(k, 0.25, 0.965)
    with k.use("head"):
        k.box(0.05, 0.03, 0.05, 0, -0.45, 0.78, bottom=True)
    with k.use("tail"):
        k.box(0.05, 0.02, 0.04, 0, 0.745, 0.69, bottom=True)


def soft(k, spec, res, tris):
    """k.blobs for things this small: the coarse levels need finer cells than those of a statue."""
    k.blobs(spec, res / (1, 1.5, 3)[k.lod], tris=tris)


def build(k):
    for p in PARTS:
        k.material(p, "#23252b" if "shoe" in p else "#1f2021" if p == "crank" else "#2e3a4e", rough=0.85, vary=0.08)
    cycle_materials(k)
    k.material("jacket", "#c9c9c9", rough=0.8, vary=0.06, tint=True)
    k.material("trousers", "#2e3a4e", rough=0.85)
    k.material("skin", "#b98a6c", rough=0.6)
    k.material("hair", "#33261c", rough=0.9)
    k.material("helmet", "#26282b", rough=0.4)
    k.material("bag", "#4a4b3a", rough=0.85)
    k.material("head", "#f4f0e2", rough=0.2, kind="light", lit=1.0)
    k.material("tail", "#c01a14", rough=0.3, kind="light", lit=1.0)
    with k.nocollide(), keep(k):
        bicycle(k)
        cap = lambda a, b, r0, r1: ("cap", *a, *b, r0, r1)
        tris = lambda n: n if k.lod == 0 else max(int(n * 1.3), 60)
        for name, s in (("l", 1), ("r", -1)):                      # kit: x is to the right of somebody who looks at the front, so to the left of the rider
            knee, ankle, pedal = leg(ANGLE if s > 0 else ANGLE + 180)
            hip, kn, an = (s * STANCE, *HIP), (s * STANCE * 1.15, *knee), (s * WIDE, *ankle)
            with k.use("thigh_" + name):
                soft(k, [cap(hip, kn, 0.092, 0.06)], 0.03, tris=tris(220))
            with k.use("shin_" + name):
                soft(k, [cap(kn, an, 0.06, 0.042)], 0.025, tris=tris(180))
            with k.use("shoe_" + name):
                soft(k, [cap((s * WIDE, ankle[0] + 0.02, ankle[1] - 0.045), (s * WIDE, ankle[0] - 0.15, ankle[1] - 0.055), 0.04, 0.034)], 0.02, tris=tris(120))
            with k.use("crank"):
                bar(k, (s * 0.06, *HUB), (s * 0.075, *pedal), 0.018, 0.024)
                k.box(0.085, 0.09, 0.02, s * 0.12, pedal[0], pedal[1] - 0.01, bottom=True)
        with k.use("trousers"):
            soft(k, [(0, 0.225, 1.0, 0.15, 0.115, 0.115)], 0.03, tris=tris(160))
        with k.use("jacket"):
            arms = [c for s in (-1, 1) for c in (cap((s * 0.17, -0.02, 1.43), (s * 0.27, -0.10, 1.20), 0.055, 0.045), cap((s * 0.27, -0.10, 1.20), (s * 0.25, -0.25, 1.06), 0.045, 0.034))]
            soft(k, [(0, 0.17, 1.08, 0.145, 0.105, 0.14), (0, 0.09, 1.27, 0.165, 0.115, 0.19, 0, 18, 0), cap((-0.12, 0.0, 1.42), (0.12, 0.0, 1.42), 0.075, 0.075), *arms], 0.03, tris=tris(900))
        with k.use("skin"):
            soft(k, [cap((0, -0.005, 1.45), (0, -0.045, 1.58), 0.046, 0.044)], 0.02, tris=tris(90))
            ears = [(s * 0.073, -0.052, 1.632, 0.011, 0.02, 0.03) for s in (-1, 1)] if k.lod == 0 else []
            soft(k, [(0, -0.055, 1.66, 0.071, 0.088, 0.09), (0, -0.092, 1.595, 0.05, 0.048, 0.045), (0, -0.152, 1.628, 0.012, 0.017, 0.022), *ears], 0.013, tris=tris(520))
            for s in (-1, 1):
                soft(k, [(s * 0.25, -0.27, 1.045, 0.035, 0.05, 0.035)], 0.02, tris=tris(60))
        with k.use("hair"):
            soft(k, [(0, -0.018, 1.632, 0.073, 0.068, 0.058)], 0.018, tris=tris(110))
        with k.use("helmet"):
            soft(k, [(0, -0.052, 1.712, 0.086, 0.122, 0.074)], 0.018, tris=tris(220))
        with k.use("bag"):
            soft(k, [(0, 0.235, 1.30, 0.125, 0.075, 0.18, 0, 18, 0)], 0.03, tris=tris(160))


RIDER = {"hip": HIP, "hub": HUB, "crank": CRANK, "thigh": THIGH, "shin": SHIN, "ankle": ANKLE, "angle": ANGLE}

if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2], [((-1.8, -2.2, 1.5), (0, 0, 0.85), 40), ((2.6, 0.2, 1.2), (0, 0, 0.85), 40), ((0.6, 3.0, 1.6), (0, 0, 0.85), 40), ((-0.7, -0.9, 1.7), (0, -0.05, 1.55), 40)])
    else:
        export("cyclist", build, group="vehicles", rays=(48, 24, 16), info={"length": 1.8, "width": 0.62, "rider": RIDER})
