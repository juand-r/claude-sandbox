"""Dogs and birds, and the things that move with a person without lying in a hand: pram, umbrella, suitcase.  Frame and pieces as in shape.py and wardrobe.py."""
import numpy as np

import shape as S
from wardrobe import Piece

# Bones of a dog and of a bird use the first numbers of the same table of 23 as people do.
DOG_BONES = ["body", "front", "neck", "head", "tail", "tip", "legA", "pawA", "legB", "pawB", "legC", "pawC", "legD", "pawD"]        # A, B: front left and right, C, D: behind
BIRD_BONES = ["body", "head", "wingL", "tipL", "wingR", "tipR", "legL", "legR"]


def dog_joints(h, long, chest):
    """h: height of the back, long: from the shoulder to the hip, chest: half width between the legs."""
    a, b = -long * 0.5, long * 0.5
    J = {"body": (0, h * 0.86, b * 0.6), "front": (0, h * 0.86, a * 0.2), "neck": (0, h * 0.95, a - 0.02 * h), "head": (0, h * 1.22, a - 0.24 * h), "tail": (0, h * 0.93, b + 0.10 * h), "tip": (0, h * 0.80, b + 0.28 * h)}
    for s, x, z in (("A", -chest, a), ("B", chest, a), ("C", -chest, b), ("D", chest, b)):
        J["leg" + s] = (x, h * 0.66, z + (0.02 if z < 0 else 0.0) * h)
        J["paw" + s] = (x, h * 0.36, z + (0.05 if z < 0 else 0.10) * h)
    return {k: np.array(v, float) for k, v in J.items()}


def dog(h, long, chest, stout=1.0, ear="hang", snout=1.0, tail=1.0):
    J = dog_joints(h, long, chest)
    a, b, w = -long * 0.5, long * 0.5, h * 0.17 * stout
    trunk = S.tube([(0, h * 0.80, a - 0.05 * h), (0, h * 0.77, a + 0.15 * h), (0, h * 0.81, 0.02), (0, h * 0.84, b - 0.02), (0, h * 0.84, b + 0.05 * h)], (w * 0.95, w * 1.12, w * 0.98, w * 0.82, w * 0.72), 1.0)
    neck = S.tube([(0, h * 0.90, a), (0, h * 1.14, a - 0.20 * h)], (w * 0.82, w * 0.56))
    hx = J["head"]
    head = lambda p: S.union(p, 0.05 * h, S.ball(hx + [0, 0.02 * h, -0.03 * h], (0.105 * h, 0.10 * h, 0.13 * h)), S.tube([hx + [0, -0.01 * h, -0.10 * h], hx + [0, -0.035 * h, -0.27 * h * snout]], (0.070 * h, 0.044 * h)))
    if ear == "hang":
        ears = S.both(S.ball(hx + [0.115 * h, -0.02 * h, 0.01 * h], (0.022 * h, 0.105 * h, 0.060 * h)))
    else:
        ears = S.both(S.tube([hx + [0.055 * h, 0.08 * h, 0.03 * h], hx + [0.085 * h, 0.20 * h, 0.03 * h]], (0.045 * h, 0.012 * h), 0.5))
    legs = []
    for s in "BD":
        l, k = J["leg" + s], J["paw" + s]
        foot = np.array([l[0], 0.035 * h, l[2] + (0.03 if s == "B" else 0.07) * h])
        legs.append(S.tube([l + [-0.01, 0.10 * h, 0], l, k, foot], np.array((0.085, 0.080 if s == "D" else 0.065, 0.042, 0.032)) * h))
        legs.append(S.ball(foot + [0, 0, -0.03 * h], (0.040 * h, 0.036 * h, 0.060 * h)))
    all_legs = S.both(lambda p: S.union(p, 0.02 * h, *legs))
    t = S.tube([(0, h * 0.92, b + 0.06 * h), J["tip"] * [0, 1, 1], J["tip"] + np.array([0, -0.14, 0.18]) * h * tail], np.array((0.045, 0.030, 0.012)) * h)
    coat = lambda p: S.smin(S.smin(S.smin(S.union(p, 0.05 * h, trunk, neck), head(p), 0.03 * h), all_legs(p), 0.05 * h), S.smin(t(p), ears(p), 0.001), 0.012 * h)
    nose = S.ball(hx + [0, -0.012 * h, -0.305 * h * snout - 0.004], (0.022 * h, 0.018 * h, 0.018 * h))
    eyes = S.both(S.ball(hx + [0.060 * h, 0.035 * h, -0.115 * h], 0.016 * h))
    q = np.array([0, h * 1.02, a - 0.095 * h])
    axis = np.array([0, 0.77, -0.64])
    band = lambda p: S.smax(neck(p) - 0.012 * h, np.abs((p - q) @ axis) - 0.028 * h, 0.003)
    lo, hi = (-0.24 * h - 0.05, -0.01, a - 0.75 * h), (0.24 * h + 0.05, 1.52 * h, b + 0.65 * h)
    return J, [Piece("hair", coat, (900, 200, 60), lo, hi, h / 75, soft=0.012 * h * 2), Piece("metal", lambda p: np.minimum(nose(p), eyes(p)), (60, 0, 0), lo, hi, h / 160, bones="head"), Piece("extra", band, (70, 16, 0), lo, hi, h / 100, bones="neck")]


def bird_joints(s):
    return {k: np.array(v, float) * s for k, v in {"body": (0, 0.115, 0.0), "head": (0, 0.155, -0.075), "wingL": (-0.030, 0.140, -0.02), "tipL": (-0.155, 0.142, -0.03), "wingR": (0.030, 0.140, -0.02), "tipR": (0.155, 0.142, -0.03), "legL": (-0.018, 0.075, 0.01), "legR": (0.018, 0.075, 0.01)}.items()}


def bird(s=1.0, flying=False, beak=1.0, span=1.0, narrow=1.0, tail=1.0):
    """A pigeon is s = 1 (0.32 m long)."""
    J = bird_joints(s)
    J["tipL"], J["tipR"] = J["tipL"] * [span, 1, 1], J["tipR"] * [span, 1, 1]
    q = lambda f: lambda p: f(p / s) * s
    trunk = S.ball((0, 0.112, 0.005), (0.047, 0.050, 0.092))
    breast = S.ball((0, 0.118, -0.040), (0.043, 0.046, 0.046))
    fan = lambda p: S.smax(np.abs(p[:, 1] - 0.098 + 0.10 * (p[:, 2] - 0.09)) - 0.0065, np.hypot(p[:, 0] * (1.6 if flying else 2.9), p[:, 2] - 0.085) - 0.085 * tail, 0.004)
    body = q(lambda p: S.smin(S.union(p, 0.03, trunk, breast), fan(p), 0.02))
    head = q(lambda p: S.smin(S.ball((0, 0.186, -0.088), (0.021, 0.021, 0.025))(p), S.tube([(0, 0.135, -0.060), (0, 0.178, -0.080)], (0.034, 0.019))(p), 0.015))
    bill = q(S.tube([(0, 0.184, -0.108), (0, 0.179, -0.108 - 0.026 * beak)], (0.0068, 0.0025)))
    eye = q(S.both(S.ball((0.0185, 0.191, -0.095), 0.0042)))
    feet = q(S.both(lambda p: np.minimum(S.tube([(0.018, 0.075, 0.010), (0.019, 0.006, 0.012)], (0.0045, 0.0035))(p), S.ball((0.019, 0.0035, 0.004), (0.012, 0.0035, 0.020))(p))))
    lo, hi = np.array((-0.09, -0.003, -0.20)) * s, np.array((0.09, 0.22, 0.22)) * s
    out = [Piece("hair", body, (170, 60, 16), tuple(lo), tuple(hi), 0.0045 * s, bones="body", soft=0.006), Piece("extra", head, (90, 26, 8), tuple(lo), tuple(hi), 0.0035 * s, bones="head", soft=0.004), Piece("metal", lambda p: np.minimum(bill(p), eye(p)), (50, 8, 0), tuple(lo), tuple(hi), 0.0022 * s, bones="head", soft=0.002, thin=True)]
    if flying:
        def wing(p):
            x, y, z = np.abs(p[:, 0]) / span, p[:, 1], (p[:, 2] + 0.015) / narrow
            front = np.interp(x, (0.02, 0.10, 0.155, 0.24, 0.335), (-0.045, -0.070, -0.068, -0.035, 0.030))
            back = np.interp(x, (0.02, 0.10, 0.155, 0.24, 0.335), (0.065, 0.062, 0.060, 0.058, 0.042))
            thick = np.interp(x, (0.02, 0.155, 0.335), (0.0065, 0.0050, 0.0040))
            return S.smax(S.smax(np.maximum(front - z, z - back) * 0.8 * narrow, np.abs(y - 0.142 - 0.010 * np.sin(np.clip(x / 0.3, 0, 1) * np.pi)) - thick, 0.004), np.maximum(0.028 - x, x - 0.330) * span, 0.004)
        r = 0.35 * span * s
        out.append(Piece("top", q(wing), (190, 60, 16), (-r, 0.10 * s, -0.13 * s), (r, 0.19 * s, 0.10 * s), 0.0042 * s, bones="wing", soft=0.005, thin=True))
    else:
        folded = q(S.both(lambda p: S.smin(S.ball((0.040, 0.118, 0.020), (0.012, 0.036, 0.085))(p), S.tube([(0.032, 0.112, 0.060), (0.012, 0.100, 0.150)], (0.014, 0.006), 1.0)(p), 0.015)))
        out += [Piece("top", folded, (130, 40, 12), tuple(lo), tuple(hi), 0.004 * s, bones="body", soft=0.005), Piece("shoes", feet, (70, 0, 0), tuple(lo), tuple(hi), 0.0022 * s, bones="leg", soft=0.002)]
    return J, out


# ---- things --------------------------------------------------------------------------------------------------------
def wheel(c, r, thick=0.018):
    c = np.array(c, float)
    return lambda p: np.minimum(np.hypot(np.hypot(p[:, 1] - c[1], p[:, 2] - c[2]) - r + thick, (p[:, 0] - c[0]) * 0.9) - thick, S.smax(np.hypot(p[:, 1] - c[1], p[:, 2] - c[2]) - 0.035, np.abs(p[:, 0] - c[0]) - 0.022, 0.004))


def pram():
    """Stands in front of the one who pushes it, its handle 0.46 m ahead of the body."""
    z = -0.98
    tub = lambda p: S.smax(S.box((0, 0.72, z), (0.20, 0.17, 0.36), 0.10)(p), p[:, 1] - 0.80, 0.02)
    hood = lambda p: S.smax(S.smax(S.ball((0, 0.80, z + 0.12), (0.215, 0.29, 0.27))(p), 0.785 - p[:, 1], 0.01), -S.ball((0, 0.82, z - 0.20), (0.185, 0.24, 0.30))(p), 0.012)
    frame = lambda p: np.minimum.reduce([S.both(S.tube([(0.23, 1.02, -0.46), (0.225, 0.62, z + 0.15), (0.225, 0.20, z - 0.30)], [0.012] * 3))(p), S.both(S.tube([(0.225, 0.62, z + 0.15), (0.225, 0.22, z + 0.36)], [0.011] * 2))(p), S.tube([(-0.23, 1.02, -0.46), (0.23, 1.02, -0.46)], [0.015] * 2)(p), S.box((0, 0.30, z + 0.04), (0.16, 0.012, 0.22), 0.01)(p)])
    wheels = lambda p: np.minimum(S.both(wheel((0.255, 0.14, z + 0.36), 0.14))(p), S.both(wheel((0.24, 0.10, z - 0.30), 0.10))(p))
    lo, hi = (-0.33, -0.012, -1.50), (0.33, 1.16, -0.40)
    return [Piece("extra", tub, (170, 40, 14), lo, hi, 0.012, bones="root"), Piece("extra", hood, (190, 44, 16), lo, hi, 0.012, bones="root"), Piece("metal", frame, (220, 40, 0), lo, hi, 0.0085, bones="root", thin=True), Piece("sole", wheels, (340, 60, 16), lo, hi, 0.0095, bones="root", thin=True)]


def umbrella():
    """In the frame of the hand that holds it: the grip at the origin, the canopy above."""
    top, r = 0.78, 0.53
    def dome(p):
        a = np.arctan2(p[:, 0], p[:, 2])
        q = np.hypot(p[:, 0], p[:, 2])
        y = top - 0.20 * (q / r) ** 2 - 0.012 * (1 - np.cos(8 * a)) * (q / r)
        rim = r * (0.955 + 0.045 * np.abs(np.cos(4 * a)))
        return S.smax(np.abs(p[:, 1] - y) * 0.85 - 0.006, q - rim, 0.004)
    stick = lambda p: np.minimum(S.tube([(0, -0.02, 0), (0, top + 0.05, 0)], (0.0085, 0.007))(p), S.tube([(0, 0.03, 0), (0, -0.09, 0), (0, -0.12, -0.025), (0, -0.10, -0.05)], [0.013] * 4)(p))
    return [Piece("extra", dome, (190, 60, 18), (-0.58, 0.50, -0.58), (0.58, 0.82, 0.58), 0.0095, bones="held", soft=0.012, thin=True), Piece("metal", stick, (90, 12, 0), (-0.05, -0.16, -0.08), (0.05, 0.86, 0.05), 0.006, bones="held", thin=True)]


def suitcase():
    """Pulled behind on two wheels; bones "root", handle at the right hand."""
    t = S.rot(x=-38.0)
    c = np.array((0.30, 0.42, 0.62))
    case = lambda p: S.box(c, (0.19, 0.27, 0.115), 0.04, t)(p) + 0.004 * np.sin((p[:, 0]) * 95)
    grip = S.join(S.tube([(0.23, 0.62, 0.44), (0.23, 0.80, 0.26)], (0.008, 0.008)), S.tube([(0.37, 0.62, 0.44), (0.37, 0.80, 0.26)], (0.008, 0.008)), S.tube([(0.23, 0.80, 0.26), (0.37, 0.80, 0.26)], (0.012, 0.012)))
    feet = lambda p: np.minimum(wheel((0.15, 0.05, 0.78), 0.05, 0.015)(p), wheel((0.45, 0.05, 0.78), 0.05, 0.015)(p))
    lo, hi = (0.02, -0.01, 0.18), (0.58, 0.90, 0.98)
    return [Piece("extra", case, (140, 40, 14), lo, hi, 0.012, bones="root"), Piece("metal", grip, (80, 14, 0), lo, hi, 0.007, bones="root", thin=True), Piece("sole", feet, (110, 16, 0), lo, hi, 0.008, bones="root", thin=True)]
