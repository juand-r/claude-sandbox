"""Heads, hair, clothes and things that people carry, as soft shapes on the figures of figure.py.

Every function returns a list of pieces: Piece(slot, shape, (triangles at level 0, 1, 2), ...).  A person in the game wears one head, one top, one bottom and
some extras of the same figure; every top covers the waist of every bottom, and every head ends inside every collar.
"""
from dataclasses import dataclass, field

import numpy as np

import shape as S

SLOTS = ["skin", "hair", "top", "bottom", "shoes", "extra", "inner", "sole", "metal"]                     # whose colour: the last two have fixed ones
SLOT = {s: i for i, s in enumerate(SLOTS)}


@dataclass
class Piece:
    slot: str
    shape: object
    count: tuple                                                   # triangles at the three levels
    lo: tuple = (-0.62, -0.01, -0.36)
    hi: tuple = (0.62, 1.95, 0.40)
    step: float = 0.009
    bones: str = "near"                                            # "near", "skirt" or the name of one bone
    hidden: list = field(default_factory=list)                     # shapes under which triangles may be left out
    depth: float = 0.012
    soft: float = 0.006                                            # over which distance normals are measured
    thin: bool = False                                             # falls through the coarse grids of the lower levels
    rim: object = None                                             # cloth: distance along the garment to its nearest hem, cuff or neckline (below 0 beyond it).  None: distance to the other pieces of the part (skin under cloth or hair)


# ---- heads ---------------------------------------------------------------------------------------------------------
def face(g, hair=None):
    y = g.head[0]
    return Piece("skin", S.cut(g.face(), (0, g.neck - 0.028, 0), (0, -1, 0)), (470, 84, 14), (-0.12, g.neck - 0.035, -0.17), (0.12, g.tall + 0.03, 0.15), 0.0045, hidden=[hair] if hair else [], depth=0.006, soft=0.005)


def hair_box(g, low=0.34):
    return dict(lo=(-0.2, g.head[0] - low, -0.2), hi=(0.2, g.tall + 0.09, 0.25), step=0.006, depth=0.008, soft=0.008)


def locks(p, size, amount):
    """Uneven surface of hair, strands from top to bottom."""
    a = np.arctan2(p[:, 0], p[:, 2])
    big = np.sin(a * size + 2.2 * np.sin(p[:, 1] * 21 + 1.3) + 0.9 * np.sin(p[:, 0] * 37))
    return amount * ((1 - 2 * np.abs(big)) * 0.7 + np.sin(a * size * 2.3 + 1.7 + 2 * np.sin(p[:, 1] * 33)) * 0.5)


def crop(g, thick=0.016, front=0.062, side=-0.012, back=-0.075, wave=0.0045, temple=0.006, part=0.0):
    """Short hair: everything above a line that falls from the forehead over the ears to the nape.  It grows out of the skin: thin at that line, `thick` farther in.
    temple: how much higher the line is at the temples than in the middle (negative: lower); part: how much hair that is parted in the middle falls to the sides."""
    skull = lambda p: S.union(p, 0.03, S.ball((0, 0.026, 0.012), (0.076, 0.089, 0.094)), S.ball((0, 0.040, -0.022), (0.060, 0.056, 0.068)), S.ball((0, -0.030, 0.015), (0.063, 0.070, 0.067)))

    def f(p):
        x = np.abs(p[:, 0])
        edge = front + temple * np.exp(-((x - 0.047) / 0.016) ** 2) - part * np.clip(x / 0.07, 0, 1) ** 1.5 + 0.0045 * np.sin(p[:, 0] * 95 + 1 + 1.5 * np.sin(p[:, 0] * 41))
        w = np.interp(p[:, 2], (-0.085, -0.055, -0.03, 0.03, 0.07), (1.0, 0.80, 0.0, 0.0, 0.0))
        ear = w * edge + (1 - w) * np.interp(p[:, 2], (-0.03, 0.03, 0.07), (side, side - 0.012, back))                                 # the hair line
        grown = np.clip((p[:, 1] - ear) / 0.030, 0, 1)
        d = skull(p) - (0.0035 + (thick - 0.0035) * grown * (2 - grown)) * np.clip(0.75 + 4 * (p[:, 1] - side), 0.55, 1.2) + locks(p, 9, wave) * grown
        return S.smax(d, ear - p[:, 1], 0.005)
    return g.head_local(f)


def head_man_short(g):
    h = crop(g)
    return [face(g, h), Piece("hair", h, (330, 40, 10), **hair_box(g))]


def head_man_parted(g):
    base = crop(g, 0.019, 0.066, -0.016, -0.085, 0.006, 0.004)
    top = g.head_local(lambda p: S.union(p, 0.03, S.ball((0.012, 0.090, -0.035), (0.060, 0.030, 0.062)), S.ball((-0.030, 0.082, -0.010), (0.045, 0.030, 0.070))) + locks(p, 7, 0.007))
    h = lambda p: S.smin(base(p), top(p), 0.02)
    return [face(g, h), Piece("hair", h, (350, 44, 10), **hair_box(g))]


def head_man_bald(g):
    """Bald on top with a wreath of short hair."""
    ring = crop(g, 0.009, 0.10, -0.012, -0.085, 0.002)
    h = lambda p: S.smax(ring(p), p[:, 1] - (g.head[0] + 0.048 * g.size), 0.01)
    return [face(g, h), Piece("hair", h, (190, 26, 6), **hair_box(g))]


def head_man_curly(g):
    base = crop(g, 0.026, 0.060, -0.030, -0.095, 0.0)
    h = lambda p: base(p) + 0.006 * (np.sin(p[:, 0] * 95) * np.sin(p[:, 1] * 90 + 1) * np.sin(p[:, 2] * 88 + 2)) * 1.6
    return [face(g, h), Piece("hair", h, (380, 46, 10), **hair_box(g))]


def head_woman_long(g):
    cap = crop(g, 0.018, 0.074, 0.010, -0.10, 0.005, 0.0, 0.050)
    fall = g.head_local(lambda p: S.less(S.union_of(0.035, S.ball((0, -0.02, 0.040), (0.088, 0.105, 0.072)), S.tube([(0, -0.03, 0.050), (0, -0.15, 0.062), (0, -0.255, 0.068)], (0.082, 0.086, 0.062), 0.42), S.ball((0.076, -0.055, 0.012), (0.022, 0.095, 0.040)), S.ball((-0.076, -0.055, 0.012), (0.022, 0.095, 0.040))),
                                         S.ball((0, -0.055, -0.040), (0.070, 0.11, 0.075)), 0.02)(p) + locks(p, 9, 0.008))
    h = lambda p: S.smin(cap(p), fall(p), 0.02)
    return [face(g, h), Piece("hair", h, (430, 56, 14), **hair_box(g, 0.36))]


def head_woman_tail(g):
    cap = crop(g, 0.013, 0.068, -0.020, -0.075, 0.0030, 0.0, 0.012)
    tail = g.head_local(lambda p: S.tube([(0, 0.045, 0.100), (0, 0.045, 0.135), (0, -0.02, 0.155), (0, -0.12, 0.140), (0.008, -0.20, 0.125)], (0.014, 0.026, 0.030, 0.025, 0.007))(p) + locks(p, 6, 0.002))
    h = lambda p: S.smin(cap(p), tail(p), 0.012)
    return [face(g, h), Piece("hair", h, (360, 52, 14), **hair_box(g, 0.30))]


def head_woman_bun(g):
    cap = crop(g, 0.015, 0.070, -0.018, -0.070, 0.0036, 0.0, 0.020)
    bun = g.head_local(lambda p: S.ball((0, 0.055, 0.112), (0.038, 0.034, 0.030))(p) + locks(p, 7, 0.003))
    h = lambda p: S.smin(cap(p), bun(p), 0.008)
    return [face(g, h), Piece("hair", h, (340, 48, 12), **hair_box(g))]


def head_woman_bob(g):
    cap = crop(g, 0.021, 0.071, 0.012, -0.10, 0.006, 0.0, 0.052)
    sides = g.head_local(lambda p: S.less(S.union_of(0.03, S.ball((0, -0.012, 0.030), (0.096, 0.100, 0.080)), S.ball((0.070, -0.050, 0.004), (0.026, 0.066, 0.052)), S.ball((-0.070, -0.050, 0.004), (0.026, 0.066, 0.052))), S.ball((0, -0.060, -0.040), (0.068, 0.12, 0.078)), 0.02)(p) + locks(p, 10, 0.007))
    h = lambda p: S.smin(cap(p), S.smax(sides(p), (g.head[0] - 0.105 * g.size) - p[:, 1], 0.012), 0.02)
    return [face(g, h), Piece("hair", h, (390, 52, 12), **hair_box(g))]


def head_woman_curls(g):
    """Short set hair of an elderly lady."""
    base = crop(g, 0.028, 0.058, -0.035, -0.085, 0.0, 0.0)
    h = lambda p: base(p) + 0.005 * np.sin(p[:, 0] * 120 + 2 * np.sin(p[:, 1] * 60)) * np.sin(p[:, 1] * 110) * 1.2
    return [face(g, h), Piece("hair", h, (280, 44, 10), **hair_box(g))]


def folded(g, p, amount, kind):
    """Folds of cloth: rings where elbows, knees and hems push it together, long ones where it hangs."""
    j = g.joint
    if kind == "sleeve":
        x = np.abs(p[:, 0])
        q = np.column_stack([x, p[:, 1], p[:, 2]]) - j["armR"]
        t = q @ g.down                                             # metres along the arm
        a = np.arctan2(p[:, 2], (x - j["armR"][0]) * 0.94 - 0.34 * (j["armR"][1] - p[:, 1]))
        near = np.exp(-((t - g.upper) / 0.07) ** 2) + 0.9 * np.exp(-((t - g.upper - g.fore + 0.03) / 0.05) ** 2) + 0.25
        return amount * near * np.sin(t * 105 / g.tall * 1.78 + 1.6 * np.sin(a * 2 + 1) + 0.9 * np.sin(a + t * 30))
    if kind == "leg":
        a = np.arctan2(p[:, 2], np.abs(p[:, 0]) - g.hip[0])
        y, k = p[:, 1], g.knee
        near = 0.8 * np.exp(-((y - k) / 0.09) ** 2) + 1.3 * np.exp(-((y - 0.09) / 0.07) ** 2) + 0.9 * np.exp(-((y - g.hip[1] + 0.05) / 0.07) ** 2) + 0.2
        return amount * near * np.sin(y * 88 / g.tall * 1.78 + 1.8 * np.sin(a * 2 + 0.6) + np.sin(a * 1 + y * 25))
    a = np.arctan2(p[:, 0], p[:, 2])
    y = p[:, 1]
    if kind == "hang":                                             # skirts and coats below the waist
        low = np.clip((g.hip[1] + 0.12 - y) / 0.35, 0, 1)
        return amount * low * np.sin(a * 9 + 1.2 * np.sin(y * 9) + np.sin(a * 2 + 1))
    waist = np.exp(-((y - g.hip[1] - 0.12) / 0.12) ** 2) + 0.35                                          # shirts
    return amount * waist * np.sin(y * 52 + 2.2 * np.sin(a * 1.5 + 0.7) + 1.4 * np.sin(a * 3 + y * 11))


# ---- tops ----------------------------------------------------------------------------------------------------------
def bust(g):
    if g.name != "woman":
        return None
    return lambda p: np.minimum(S.ball((0.064, 1.215, -0.082), (0.058, 0.060, 0.048))(p), S.ball((-0.064, 1.215, -0.082), (0.058, 0.060, 0.048))(p))


def trunk(g, grow, hem, neckline=0.012, tilt=-0.35, flare=0.0, fold=0.003, folds="shirt", low_rows=None, waist=0.0):
    """Body of a garment, `grow` metres off the skin, from the hem to the neck."""
    sy, hy = g.shoulder[1], g.hip[1]
    rows = [r for r in g.torso if low_rows is None or r[0] > low_rows[0][0]]
    rows = (low_rows[::-1] if low_rows else []) + rows
    w = hy + 0.145
    body = g.torso_shape([(hem, grow + flare), (w, grow * 1.1 - waist), (sy - 0.17, grow), (sy, grow * 0.7), (g.neck + 0.03, grow * 0.45)], rows)
    b = bust(g)
    base = (lambda p: S.smin(body(p), b(p) - grow * 0.7, 0.045)) if b else body
    neck = (0, g.neck + neckline, 0.0)

    def f(p):
        d = base(p) + folded(g, p, fold, folds)
        d = S.smax(d, hem - p[:, 1], 0.010)
        return S.smax(d, (p - neck) @ (np.array([0, 1, tilt]) / np.hypot(1, tilt)), 0.006)
    return f


def ends(g, hem, to=None, neckline=0.012, tilt=-0.35):
    """Distance to the hem, to the end of the sleeves and to the plane of the neckline: every one of them grows evenly over the cloth, so that a coarse mesh keeps it."""
    neck, up = (0, g.neck + neckline, 0.0), np.array([0, 1, tilt]) / np.hypot(1, tilt)
    cuff = None if to is None else (g.arm_at(to) - g.joint["armR"]) @ g.down

    def f(p):
        d = np.minimum(p[:, 1] - hem, (neck - p) @ up)
        if cuff is None:
            return d
        q = np.column_stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]]) - g.joint["armR"]
        t = q @ g.down
        off = np.linalg.norm(q - t[:, None] * g.down, axis=1)
        return np.where((off < 0.105) & (t > 0), np.minimum(cuff - t, (neck - p) @ up), d)
    return f


def sleeves(g, grow, to, loose, fold=0.003):
    a = g.arm_shape(grow, to, loose=loose)
    return lambda p: a(p) + folded(g, p, fold, "sleeve")


def bare_chest(g, top):
    """Skin that shows in a wide neckline."""
    chest = g.torso_shape(0.0)
    return Piece("skin", lambda p: S.smax(S.smax(chest(p), p[:, 1] - g.neck - 0.02, 0.01), g.neck - 0.16 - p[:, 1], 0.01), (110, 20, 4), hidden=[top], depth=0.003)


def bare_arms(g, start=0.35):
    """Skin of the arms below short sleeves, with the hands."""
    a, h = g.arm_shape(0.0, 2.0, start), g.hands()
    return lambda p: S.smin(a(p), h(p), 0.012)


HANDS = (230, 32, 8)


def hands(g, sleeve):
    y = g.joint["handR"][1]
    x = g.joint["handR"][0]
    return Piece("skin", g.hands(), HANDS, (-x - 0.13, y - 0.24, -0.11), (x + 0.13, y + 0.07, 0.10), 0.0055, hidden=[sleeve], depth=0.006, soft=0.004)


def collar(g, grow, high, open_=0.030, thick=0.006, lean=0.012):
    """Ring round the neck, open in front."""
    r = {"man": 0.062, "woman": 0.050, "child": 0.044}[g.name] + grow
    n = g.neck

    def f(p):
        t = np.clip((p[:, 1] - n + 0.02) / (high + 0.02), 0, 1)
        q = np.hypot(p[:, 0], (p[:, 2] - 0.024 + 0.012 * t) * 0.92) - (r + lean * (1 - t))
        d = np.abs(q) - thick * 0.5
        slope = -0.30 * p[:, 2]                                    # higher in the neck than in front
        d = S.smax(d, p[:, 1] - (n + high + slope * 0.4), 0.004)
        d = S.smax(d, (n - 0.035) - p[:, 1], 0.004)
        if open_:
            d = S.smax(d, open_ * np.clip(0.35 + 14 * (p[:, 1] - n + 0.02), 0.1, 1.4) - np.abs(p[:, 0]) - 10 * np.maximum(p[:, 2] + 0.01, 0), 0.004)
        return d
    return f


def hem_of(g, share=0.035):
    return g.hip[1] - share * g.tall / 1.78


def top_tee(g):
    body, arm = trunk(g, 0.013, hem_of(g), flare=0.010, waist=0.003 if g.name == "woman" else -0.006), sleeves(g, 0.013, 0.62, 0.012, 0.002)
    t = lambda p: S.smin(body(p), arm(p), 0.035)
    return [Piece("top", t, (560, 100, 24), rim=ends(g, hem_of(g), 0.62)), Piece("skin", bare_arms(g), (300, 56, 12), step=0.007, hidden=[t], depth=0.006), bare_chest(g, t)]


def top_tank(g):
    """Light top that leaves the arms bare."""
    body, arm = trunk(g, 0.010, hem_of(g, 0.02), -0.022, -0.75, flare=0.006, waist=0.004), sleeves(g, 0.009, 0.16, 0.002, 0.0)
    t = lambda p: S.smin(body(p), arm(p), 0.030)
    return [Piece("top", t, (500, 92, 22), rim=ends(g, hem_of(g, 0.02), 0.16, -0.022, -0.75)), Piece("skin", bare_arms(g, 0.0), (330, 60, 14), step=0.007, hidden=[t], depth=0.006), bare_chest(g, t)]


def top_shirt(g, to=1.96, slot="top"):
    body, arm, c = trunk(g, 0.017, hem_of(g, 0.06), 0.0, flare=0.012, fold=0.0042), sleeves(g, 0.013, to, 0.007, 0.0036), collar(g, 0.004, 0.032)
    end = g.arm_at(to - 0.09)
    cuff = S.both(S.tube([end, g.arm_at(to)], (np.interp(to, (1, 1.45, 2), g.arm[2:]) + 0.017,) * 2))
    t = lambda p: S.smin(S.smin(body(p), S.smin(arm(p), S.smax(cuff(p), (np.abs(p @ [1, 0, 0]) * g.down[0] + p[:, 1] * g.down[1]) - g.arm_at(to) @ g.down, 0.003), 0.004), 0.035), c(p), 0.005)
    skin = hands(g, t) if to > 1.8 else Piece("skin", bare_arms(g, to - 0.3), (230, 44, 10), step=0.007, hidden=[t], depth=0.006)
    return [Piece(slot, t, (680, 110, 24), rim=ends(g, hem_of(g, 0.06), to, 0.05)), skin]


def top_rolled(g):
    """Shirt with the sleeves rolled up to the elbow."""
    return top_shirt(g, 1.12)


def top_jumper(g):
    body, arm = trunk(g, 0.022, hem_of(g, 0.03), 0.018, flare=-0.002, fold=0.004), sleeves(g, 0.020, 2.02, 0.004, 0.005)
    c = collar(g, 0.004, 0.022, 0, 0.012)
    t = lambda p: S.smin(S.smin(body(p), arm(p), 0.045), c(p), 0.012)
    return [Piece("top", t, (640, 108, 24), rim=ends(g, hem_of(g, 0.03), 2.02, 0.03)), hands(g, t)]


def top_hoodie(g):
    body, arm = trunk(g, 0.030, hem_of(g, 0.045), 0.012, flare=-0.006, fold=0.006), sleeves(g, 0.026, 2.03, 0.002, 0.006)
    n, u = g.neck, g.tall / 1.78
    hood = lambda p: S.less(S.union_of(0.03, S.ball((0, n + 0.005, 0.085), (0.105 * u, 0.060 * u, 0.055 * u)), S.ball((0.062 * u, n + 0.012, 0.030), (0.036 * u, 0.034 * u, 0.062 * u)), S.ball((-0.062 * u, n + 0.012, 0.030), (0.036 * u, 0.034 * u, 0.062 * u))),
                            S.ball((0, n + 0.065, 0.030), (0.062 * u, 0.062 * u, 0.066 * u)), 0.012)(p)
    t = lambda p: S.smin(S.smin(body(p), arm(p), 0.05), hood(p), 0.014)
    return [Piece("top", t, (720, 116, 24), rim=ends(g, hem_of(g, 0.045), 2.03, 0.10)), hands(g, t)]


def opened(shape, g, button, wide, low, lapel=0.006, band=0.045):
    """Cuts the front of a jacket open: a V above the button, a narrow gap below it.  wide: half width of the V at the neck; low: half width of the gap at the hem."""
    top, hem = g.neck, g.hip[1] - 0.1

    def f(p):
        y = p[:, 1]
        w = np.where(y > button, wide * np.clip((y - button) / (top - button), 0, 1.2), low * np.clip((button - y) / (button - hem), 0, 1.4)) + 0.002
        off = np.abs(p[:, 0]) - w
        front = p[:, 2] < 0.0
        d = shape(p) - np.where(front & (y > button - 0.02), lapel * np.clip(1 - np.abs(off - band * 0.45) / (band * 0.6), 0, 1), 0)
        return np.where(front, S.smax(d, -off, 0.005), d)
    return f


def top_blazer(g):
    hem = g.hip[1] - 0.13 * g.tall / 1.78
    body, arm = trunk(g, 0.027, hem, 0.018, 0.1, flare=0.012, fold=0.0035, waist=0.004), sleeves(g, 0.021, 1.93, 0.004, 0.0032)
    c = collar(g, 0.012, 0.030, 0.052, 0.009)
    j = opened(lambda p: S.smin(S.smin(body(p), arm(p), 0.035), c(p), 0.008), g, g.hip[1] + 0.17, 0.070, 0.035)
    inner, ic = trunk(g, 0.010, g.hip[1] - 0.03, 0.0, fold=0.003), collar(g, 0.003, 0.032, 0.012)
    inside = lambda p: S.smin(inner(p), ic(p), 0.005)
    return [Piece("top", j, (640, 110, 24), rim=ends(g, hem, 1.93, 0.08)), Piece("inner", inside, (260, 40, 8), hidden=[j], depth=0.004), hands(g, j)]


def long_rows(g, hem, wide, deep):
    """Cross sections from the hip down to the hem for skirts and coats."""
    hy = g.torso[1][0]
    _, a, bf, bb, _ = g.torso[1]
    n = 5
    return [(hy + (hem - 0.03 - hy) * t, a + (wide - a) * t, bf + (deep - bf) * t, bb + (deep - bb) * t, 0.0) for t in np.linspace(0, 1, n)]


def top_coat(g):
    """Wool coat down to the knee, one row of buttons, broad lapels."""
    woman = g.name == "woman"
    hem = g.knee + (0.02 if woman else 0.07) * g.tall / 1.78
    body = trunk(g, 0.032, hem, 0.025, 0.1, flare=0.0, fold=0.006, folds="hang", low_rows=long_rows(g, hem, 0.225 if woman else 0.205, 0.165), waist=0.010 if woman else 0.0)
    arm, c = sleeves(g, 0.027, 1.98, 0.010, 0.0035), collar(g, 0.020, 0.048, 0.050, 0.012, 0.020)
    j = opened(lambda p: S.smin(S.smin(body(p), arm(p), 0.04), c(p), 0.010), g, g.hip[1] + 0.27, 0.058, 0.006, 0.008, 0.06)
    inner = trunk(g, 0.012, g.hip[1] + 0.1, 0.02, fold=0.003)
    pieces = [Piece("top", j, (760, 128, 30), bones="skirt", rim=ends(g, hem, 1.98, 0.10)), Piece("inner", inner, (150, 24, 4), hidden=[j], depth=0.004), hands(g, j)]
    if woman:
        w = g.hip[1] + 0.135
        belt = lambda p: S.smax(np.abs(body(p) + 0.001) - 0.006, np.abs(p[:, 1] - w) - 0.020, 0.004)
        pieces.insert(1, Piece("extra", belt, (90, 16, 0), hidden=[lambda p: body(p) + 0.004], depth=0.0))
    return pieces


def quilt(g, p, amount, along):
    return -amount * (np.abs(np.sin(np.pi * along / 0.075)) ** 0.6 - 0.5)


def top_puffer(g, long=False):
    """Quilted down jacket with a high collar and the hood on the back; long: to above the knee."""
    hem = g.knee + 0.14 if long else hem_of(g, 0.06)
    body = trunk(g, 0.044, hem, 0.03, 0.0, flare=-0.010 if not long else 0.0, fold=0.002, folds="hang", low_rows=long_rows(g, hem, 0.205, 0.165) if long else None, waist=0.012 if long else 0.0)
    arm, c = sleeves(g, 0.034, 2.0, -0.006, 0.001), collar(g, 0.020, 0.062, 0.010, 0.020, 0.014)
    n, u = g.neck, g.tall / 1.78
    hood = lambda p: S.union(p, 0.03, S.ball((0, n + 0.010, 0.092), (0.112 * u, 0.055 * u, 0.050 * u)), S.ball((0.066 * u, n + 0.026, 0.036), (0.032 * u, 0.034 * u, 0.056 * u)), S.ball((-0.066 * u, n + 0.026, 0.036), (0.032 * u, 0.034 * u, 0.056 * u)))

    def f(p):
        t = np.column_stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]]) - g.joint["armR"]
        d = S.smin(body(p) + quilt(g, p, 0.012, p[:, 1]), arm(p) + quilt(g, p, 0.010, t @ g.down), 0.04)
        return S.smin(S.smin(d, c(p), 0.012), hood(p), 0.016)
    return [Piece("top", f, (820, 128, 28), bones="skirt" if long else "near", soft=0.010, rim=ends(g, hem, 2.0, 0.10)), hands(g, f)]


def top_puffer_long(g):
    return top_puffer(g, True)


def top_dress(g):
    """Summer dress to the knee, short sleeves, narrow waist."""
    hem = g.knee - 0.02
    body = trunk(g, 0.009, hem, 0.0, -0.75, fold=0.010, folds="hang", low_rows=long_rows(g, hem, 0.222, 0.190), waist=0.004)
    arm = sleeves(g, 0.012, 0.45, 0.014, 0.002)
    t = lambda p: S.smin(body(p), arm(p), 0.03)
    return [Piece("top", t, (640, 112, 26), bones="skirt", rim=ends(g, hem, 0.45, 0.0, -0.75)), Piece("skin", bare_arms(g, 0.2), (300, 56, 12), step=0.007, hidden=[t], depth=0.006), bare_chest(g, t)]


# ---- bottoms, always with shoes ------------------------------------------------------------------------------------
def shoes(g, kind):
    s = g.foot
    plan, wide = g.foot_plan(0.003 if kind != "boots" else 0.006, 1.0 if kind != "flats" else 0.75), g.foot_plan(0.008)
    sole_high = {"sneakers": 0.030, "leather": 0.014, "boots": 0.024, "flats": 0.010}[kind] * s
    up = lambda p: S.smax(plan(p), sole_high * 0.6 - p[:, 1], 0.003)
    if kind == "boots":
        leg = g.leg_shape([(0.24, g.leg[3] + 0.006, 0.014), (0.10, g.leg[4] + 0.016, 0.012), (0.06, g.leg[4] + 0.012, 0.012)], 0.05, cut=False)
        upper = lambda p: S.smax(S.smin(S.both(up)(p), leg(p), 0.03), p[:, 1] - 0.23 * s, 0.006)
    elif kind == "flats":
        upper = lambda p: S.smax(S.both(up)(p), p[:, 1] - 0.036 * s - 0.35 * np.maximum(p[:, 2], 0), 0.004)
    else:
        upper = lambda p: S.smax(S.both(up)(p), p[:, 1] - (0.075 if kind == "sneakers" else 0.068) * s - 0.18 * p[:, 2], 0.006)
    sole = S.both(lambda p: S.smax(S.smax(wide(p), p[:, 1] - sole_high, 0.004), 0.0005 - p[:, 1], 0.002))
    lo, hi = (-0.24, -0.012, -0.28), (0.24, 0.30, 0.15)
    return [Piece("shoes", upper, (190, 32, 8), lo, hi, 0.0065), Piece("sole", sole, (90, 14, 0), lo, hi, 0.006, hidden=[lambda p: upper(p) + 0.002], thin=True)]


def legs_of(g, radii, hem, fold, waist=0.12, grow=0.010):
    """Trousers: hips and two legs; radii at hip, mid thigh, knee, calf, hem."""
    h, k = g.hip[1], g.knee
    legs = g.leg_shape([(h - 0.03, radii[0], 0.0), (h * 0.6 + k * 0.4, radii[1], -0.006), (k, radii[2], 0.0), (k * 0.6 + 0.05, radii[3], 0.012), (hem, radii[4], 0.010), (hem - 0.03, radii[4], 0.008)], hem)
    hips = g.torso_shape(grow)
    hips2 = lambda p: S.smax(S.smax(hips(p), (h - 0.10) - p[:, 1], 0.04), p[:, 1] - (h + waist * g.tall / 1.78), 0.01)
    return lambda p: S.smin(legs(p), hips2(p), 0.035) + folded(g, p, fold, "leg")


def bottom(g, slot_shape, count, shoe, extra=(), hem=0.04):
    waist = [lambda p: g.hip[1] + 0.06 * g.tall / 1.78 - p[:, 1]]   # nobody sees what lies under the hem of a top: above this height nothing is kept
    return [Piece("bottom", slot_shape, count, hidden=waist, depth=0.0, rim=lambda p: p[:, 1] - hem), *extra, *shoes(g, shoe)]


def scaled(g, *r):
    return np.array(r) * {"man": 1.0, "woman": 0.95, "child": 0.70}[g.name]


def bottom_straight(g):
    return bottom(g, legs_of(g, scaled(g, 0.094, 0.086, 0.070, 0.070, 0.072), 0.034, 0.0055), (420, 74, 24), "leather")


def bottom_jeans(g):
    return bottom(g, legs_of(g, scaled(g, 0.092, 0.082, 0.064, 0.063, 0.060), 0.045 * g.foot, 0.0055), (420, 74, 24), "sneakers")


def bottom_slim(g):
    return bottom(g, legs_of(g, scaled(g, 0.090, 0.078, 0.058, 0.057, 0.044), 0.075, 0.0035), (400, 70, 24), "sneakers")


def bottom_boots(g):
    return bottom(g, legs_of(g, scaled(g, 0.090, 0.078, 0.058, 0.056, 0.042), 0.12, 0.003), (340, 60, 20), "boots")


def bottom_wide(g):
    return bottom(g, legs_of(g, scaled(g, 0.096, 0.092, 0.088, 0.094, 0.104), 0.030, 0.007), (420, 74, 24), "leather")


def bottom_shorts(g):
    k = g.knee + (0.24 if g.name == "woman" else 0.045) * g.tall / 1.78              # women wear them short, men to the knee
    s = legs_of(g, scaled(g, 0.096, 0.094, 0.088, 0.088, 0.088), k, 0.004)
    skin = Piece("skin", g.bare_legs(grow=0.0), (200, 40, 12), step=0.008, hidden=[s, lambda p: g.hip[1] - 0.12 - p[:, 1]], depth=0.004)
    return bottom(g, s, (280, 52, 14), "sneakers", [skin], k)


def bottom_bare(g, shoe="flats"):
    """Bare legs under a dress."""
    top = g.knee + 0.16
    skin = Piece("skin", g.bare_legs(), (260, 48, 14), step=0.008, hidden=[lambda p: top - p[:, 1]], depth=0.0)
    foot = Piece("skin", S.both(g.foot_plan(-0.002, 0.95)), (90, 14, 0), (-0.24, -0.012, -0.28), (0.24, 0.2, 0.15), 0.0065)
    return [skin, foot, *shoes(g, shoe)]


def bottom_skirt(g):
    """Skirt to the calf."""
    hem = g.knee - 0.12
    rows = long_rows(g, hem, 0.212, 0.182)[::-1] + list(g.torso[1:5])
    loft = g.torso_shape(0.012, rows)
    s = lambda p: S.smax(S.smax(loft(p) + folded(g, p, 0.012, "hang"), hem - p[:, 1], 0.008), p[:, 1] - g.hip[1] - 0.12, 0.01)
    pieces = bottom_bare(g)
    return [Piece("bottom", s, (380, 64, 20), bones="skirt", rim=lambda p: p[:, 1] - hem, hidden=[lambda p: g.hip[1] + 0.06 - p[:, 1]], depth=0.0), *pieces]


# ---- extras --------------------------------------------------------------------------------------------------------
def scarf(g):
    n, u, r = g.neck, g.tall / 1.78, {"man": 0.076, "woman": 0.066, "child": 0.058}[g.name]
    a = np.linspace(0, 2 * np.pi, 13)
    ring = S.tube([(r * np.sin(t), n + 0.030 * u + 0.012 * np.cos(t) + 0.010 * np.sin(2 * t), 0.012 + r * 1.02 * np.cos(t)) for t in a], [0.026 * u] * 13)
    ring2 = S.tube([(r * 1.05 * np.sin(t + 0.4), n + 0.002 + 0.014 * np.cos(t) - 0.006 * np.sin(2 * t), 0.012 + r * 1.12 * np.cos(t)) for t in a], [0.024 * u] * 13)
    tail = S.tube([(0.03 * u, n + 0.0, -0.090 * u), (0.040 * u, n - 0.10 * u, -0.150 * u), (0.046 * u, n - 0.30 * u, -0.168 * u)], (0.030 * u, 0.036 * u, 0.040 * u), 0.42)
    f = lambda p: S.smax(S.union(p, 0.014, ring, ring2, tail), (n - 0.29 * u) - p[:, 1], 0.004) + 0.002 * np.sin(p[:, 1] * 130 + 4 * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 2))
    return [Piece("extra", f, (240, 40, 8), (-0.2, n - 0.36, -0.26), (0.2, n + 0.12, 0.2), 0.0065, soft=0.007)]


HAT = 1.06                                                         # hats are modelled for the bare skull; hair needs so much more room


def on_hair(g, shape):
    """The shape of a hat, given round the middle of the head, in its place and wide enough for the hair below it."""
    return g.head_local(lambda p: shape(p / HAT) * HAT)


def beanie(g):
    f = on_hair(g, lambda p: S.smin(S.smax(S.ball((0, 0.038, 0.012), (0.092, 0.104, 0.112))(p), 0.030 + 0.22 * -(p[:, 2]) * 0.4 - p[:, 1], 0.008), S.smax(np.abs(S.ball((0, 0.030, 0.012), (0.094, 0.110, 0.114))(p)) - 0.005, np.abs(p[:, 1] - 0.036 + 0.09 * p[:, 2]) - 0.020, 0.006), 0.006) + 0.0012 * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 34))
    return [Piece("extra", f, (180, 32, 10), **hair_box(g), bones="head")]


def bobble(g):
    p0 = beanie(g)[0]
    ball = on_hair(g, S.ball((0, 0.158, 0.020), 0.030))
    f0 = p0.shape
    return [Piece("extra", lambda p: S.smin(f0(p), ball(p) + 0.002 * np.sin(p[:, 0] * 200) * np.sin(p[:, 1] * 210), 0.004), (230, 40, 12), (-0.2, g.head[0] - 0.2, -0.2), (0.2, g.tall + 0.14, 0.25), 0.006, bones="head")]


def cap(g):
    """Cap with a peak."""
    crown = lambda p: S.smax(S.ball((0, 0.036, 0.010), (0.090, 0.094, 0.110))(p), 0.040 - 0.10 * p[:, 2] - p[:, 1], 0.005)
    peak = lambda p: S.smax(S.smax(S.ball((0, 0.036, -0.105), (0.074, 0.090, 0.078))(p), np.abs(p[:, 1] - 0.052 - 0.18 * (p[:, 2] + 0.1) + 3.0 * p[:, 0] ** 2) - 0.0035, 0.003), p[:, 2] + 0.07, 0.004)
    f = on_hair(g, lambda p: S.smin(crown(p), peak(p), 0.006))
    return [Piece("extra", f, (190, 34, 10), (-0.2, g.head[0] - 0.1, -0.22), (0.2, g.tall + 0.09, 0.25), 0.005, bones="head")]


def flat_cap(g):
    crown = lambda p: S.smax(S.smin(S.ball((0, 0.070, -0.002), (0.098, 0.040, 0.122))(p), S.ball((0, 0.050, 0.010), (0.088, 0.060, 0.106))(p), 0.03), 0.034 + 0.05 * p[:, 2] * -1 - p[:, 1], 0.006)
    peak = lambda p: S.smax(S.smax(S.ball((0, 0.05, -0.095), (0.070, 0.090, 0.050))(p), np.abs(p[:, 1] - 0.048 - 0.35 * (p[:, 2] + 0.1) + 2.0 * p[:, 0] ** 2) - 0.004, 0.003), p[:, 2] + 0.075, 0.004)
    f = on_hair(g, lambda p: S.smin(crown(p), peak(p), 0.010))
    return [Piece("extra", f, (180, 32, 10), (-0.2, g.head[0] - 0.1, -0.22), (0.2, g.tall + 0.09, 0.25), 0.005, bones="head")]


def felt_hat(g):
    crown = lambda p: S.smax(S.smin(S.tube([(0, 0.04, 0.010), (0, 0.115, 0.012)], (0.093, 0.074), 1.18)(p), S.ball((0, 0.10, 0.012), (0.070, 0.05, 0.088))(p), 0.02), -S.ball((0, 0.178, 0.012), (0.024, 0.024, 0.080))(p), 0.02)
    brim = lambda p: S.smax(np.hypot(p[:, 0], (p[:, 2] - 0.010) * 0.88) - 0.140, np.abs(p[:, 1] - 0.044 - 0.9 * p[:, 0] ** 2 - 0.10 * (p[:, 2])) - 0.004, 0.004)
    f = on_hair(g, lambda p: S.smin(S.smax(crown(p), 0.044 - p[:, 1], 0.004), brim(p), 0.006))
    return [Piece("extra", f, (260, 44, 12), (-0.2, g.head[0] - 0.1, -0.24), (0.2, g.tall + 0.12, 0.26), 0.0055, bones="head")]


def glasses(g):
    rim = lambda x: S.tube([(x + 0.021 * np.sin(t), 0.000 + 0.016 * np.cos(t), -0.0995 + 0.012 * (abs(x + 0.021 * np.sin(t)) / 0.05) ** 2) for t in np.linspace(0, 2 * np.pi, 9)], [0.0022] * 9)
    f = g.head_local(lambda p: S.union(p, 0.002, rim(0.031), rim(-0.031), S.tube([(-0.010, 0.006, -0.101), (0.010, 0.006, -0.101)], (0.002, 0.002)), S.tube([(0.053, 0.005, -0.086), (0.078, 0.002, 0.004)], (0.0018, 0.0018)), S.tube([(-0.053, 0.005, -0.086), (-0.078, 0.002, 0.004)], (0.0018, 0.0018))))
    y = g.head[0]
    return [Piece("metal", f, (150, 0, 0), (-0.1, y - 0.04, -0.14), (0.1, y + 0.04, 0.02), 0.0022, bones="head", soft=0.002)]


def backpack(g):
    u, sy = g.tall / 1.78, g.shoulder[1]
    c = sy - 0.20 * u
    bag = lambda p: S.union(p, 0.03, S.box((0, c, 0.205 * u), (0.140 * u, 0.215 * u, 0.075 * u), 0.05 * u), S.box((0, c - 0.07 * u, 0.275 * u), (0.115 * u, 0.115 * u, 0.045 * u), 0.03 * u)) + 0.003 * np.sin(p[:, 1] * 45 + 2 * np.sin(p[:, 0] * 20))
    strap = S.both(S.tube([(0.085 * u, sy - 0.02 * u, 0.145 * u), (0.092 * u, sy + 0.070 * u, 0.040 * u), (0.098 * u, sy + 0.024 * u, -0.112 * u), (0.108 * u, sy - 0.09 * u, -0.168 * u), (0.122 * u, sy - 0.20 * u, -0.172 * u), (0.176 * u, sy - 0.33 * u, -0.03 * u), (0.12 * u, sy - 0.36 * u, 0.15 * u)], [0.021 * u] * 7))
    return [Piece("extra", bag, (200, 34, 10), (-0.25, c - 0.3, 0.05), (0.25, c + 0.3, 0.42), 0.009, bones="chest"), Piece("extra", strap, (150, 24, 0), (-0.3, c - 0.3, -0.26), (0.3, sy + 0.12, 0.25), 0.007, bones="chest")]


STRAP = {1: 0.042, -1: 0.049}                                      # m from the skin to the middle of a strap at the back and in front, where jackets are thicker: it lies on a coat, a finger above a T-shirt and half in a puffer jacket


def depth(g, x, y, side):
    """How far the skin of the trunk lies behind (side 1) or in front (-1) of the middle of the body."""
    z = np.linspace(0, 0.3, 301)
    return float(z[g.torso_shape()(np.column_stack([np.full(301, x), np.full(301, y), side * z])) < 0].max())


def shoulder_bag(g):
    """Bag on the left hip, its strap over the right shoulder."""
    u, sy, hy = g.tall / 1.78, g.shoulder[1], g.hip[1]
    c = (-0.205 * u - 0.02, hy + 0.0, 0.03)
    bag = lambda p: S.box(c, (0.045 * u, 0.105 * u, 0.140 * u), 0.03 * u)(p) + 0.002 * np.sin(p[:, 2] * 40)
    # over the bust the depth is given, because the skin of the trunk does not know it
    over = lambda x, y, side: (x, y, side * (depth(g, x, y, side) + STRAP[side]))
    strap = S.tube([(-0.205 * u, hy + 0.10, -0.03), over(-0.10 * u, hy + 0.25, -1), (0.03 * u, sy - 0.10, -0.174 * u), (0.075 * u, sy - 0.015, -0.128 * u), (0.095 * u, sy + 0.050, -0.055), (0.095 * u, sy + 0.066, 0.030), over(0.05 * u, sy - 0.08, 1), over(-0.10 * u, hy + 0.24, 1), (-0.205 * u, hy + 0.10, 0.07)], [0.012] * 9)
    return [Piece("extra", bag, (110, 20, 8), (-0.36, hy - 0.16, -0.16), (0.0, hy + 0.16, 0.22), 0.008, bones="pelvis"), Piece("extra", strap, (130, 18, 0), (-0.32, hy, -0.24), (0.25, sy + 0.1, 0.24), 0.007)]


def in_hand(g, side):
    """Middle of the grip of a hand in the pose of the model."""
    m = np.array([1.0 if side == "R" else -1.0, 1, 1])
    return (g.joint["handR"] + g.down * 0.085 * g.hand) * m


def tote(g):
    """Shopping bag that hangs from the left hand."""
    c = in_hand(g, "L")
    bag = lambda p: S.box(c + [0, -0.33, 0], (0.055, 0.17, 0.15), 0.03)(p) + 0.004 * np.sin(p[:, 1] * 30 + 3 * np.sin(p[:, 2] * 12))
    grip = S.tube([c + [0.0, -0.18, -0.08], c + [0, -0.02, -0.03], c + [0, -0.01, 0.03], c + [0.0, -0.18, 0.08]], [0.007] * 4)
    lo, hi = c - [0.14, 0.56, 0.24], c + [0.14, 0.06, 0.24]
    return [Piece("extra", bag, (120, 24, 8), tuple(lo), tuple(hi), 0.010, bones="handL"), Piece("extra", grip, (50, 0, 0), tuple(lo), tuple(hi), 0.006, bones="handL")]


def phone(g):
    """Lies in the right hand; seen from the pose of the model it stands along the arm in the palm."""
    c = in_hand(g, "R")
    turn = S.rot(z=20.0)
    f = S.box(c + [-0.026, -0.016, -0.004], (0.0045, 0.073, 0.035), 0.004, turn)
    return [Piece("metal", f, (28, 12, 0), tuple(c - 0.12), tuple(c + 0.12), 0.0035, bones="handR", soft=0.002, thin=True)]


# ---- lists ---------------------------------------------------------------------------------------------------------
HEADS = {"man": ["short", "parted", "bald", "curly"], "woman": ["long", "tail", "bun", "bob", "curls"], "child": ["short", "tail"]}
TOPS = {"man": ["tee", "rolled", "shirt", "jumper", "hoodie", "blazer", "coat", "puffer"], "woman": ["tee", "tank", "shirt", "jumper", "blazer", "coat", "puffer", "puffer_long", "dress"], "child": ["tee", "hoodie", "puffer"]}
BOTTOMS = {"man": ["straight", "jeans", "shorts"], "woman": ["slim", "boots", "wide", "skirt", "bare", "shorts"], "child": ["jeans", "shorts"]}
EXTRAS = {"man": ["scarf", "beanie", "cap", "flat_cap", "felt_hat", "glasses", "backpack", "tote", "phone"], "woman": ["scarf", "beanie", "bobble", "glasses", "backpack", "shoulder_bag", "tote", "phone"], "child": ["scarf", "bobble", "cap", "backpack"]}


def parts(g):
    """-> {name: pieces} of everything that this figure can wear."""
    me = globals()
    out = {}
    for h in HEADS[g.name]:
        out["head_" + h] = me[f"head_{'woman' if h == 'tail' else g.name if g.name != 'child' else 'man'}_{h}"](g)
    for t in TOPS[g.name]:
        out["top_" + t] = me["top_" + t](g)
    for b in BOTTOMS[g.name]:
        out["bottom_" + b] = me["bottom_" + b](g)
    for x in EXTRAS[g.name]:
        out[x] = me[x](g)
    return out
