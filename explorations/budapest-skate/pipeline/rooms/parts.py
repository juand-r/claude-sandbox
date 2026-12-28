"""Pieces that many things share: bottles, glasses, chairs, tables, cushions, goods on a shelf, plants.  Frame: the things look to -y, z is up, metres; the origin of a piece is the middle of its foot."""
import math

import numpy as np

import prints as P

WHITE, CREAM, BLACK, STEEL, BRASS = "#e9e7e1", "#e6dcc2", "#1b1b1d", "#b9bcbe", "#b58a3e"
WRAPS = ["#c62b26", "#e6b52c", "#2d62a3", "#3b8a4a", "#ece8dc", "#dd6f29", "#7c2f5c", "#4aa3b8", "#6b4326", "#f0d77e", "#d98fa0", "#2a3550", "#8fb04a", "#b9b4a8"]
CLOTHES = ["#1f2430", "#3c4a63", "#7b2f36", "#c9b99a", "#ece7dd", "#5d6b4d", "#a3a7ad", "#b5653a", "#d9b65b", "#46637a", "#8d5a75", "#2f3f35", "#c98f8a", "#6b5140"]
COVERS = [P.cover(seed=i) for i in range(12)]
PACKS = [P.pack(seed=i) for i in range(14)]


def soft(k, w, d, h, x=0, y=0, z=0, e=0.35, n=12):
    """A body with rounded edges (superellipsoid): cushions, bread, sacks.  e: 0.1 nearly a box, 1 an ellipsoid; z: its lower side."""
    a, b = np.linspace(-math.pi / 2, math.pi / 2, n + 1), np.linspace(-math.pi, math.pi, 2 * n + 1)
    A, B = np.meshgrid(a, b, indexing="ij")
    p = lambda t, q: np.sign(t) * np.abs(t) ** q
    v = np.column_stack([(w / 2 * p(np.cos(A), e) * p(np.cos(B), e)).ravel() + x, (d / 2 * p(np.cos(A), e) * p(np.sin(B), e)).ravel() + y, (h / 2 * p(np.sin(A), e)).ravel() + z + h / 2])
    m = np.column_stack([(p(np.cos(A), 2 - e) * p(np.cos(B), 2 - e) / w).ravel(), (p(np.cos(A), 2 - e) * p(np.sin(B), 2 - e) / d).ravel(), (p(np.sin(A), 2 - e) / h).ravel()])
    m /= np.maximum(np.linalg.norm(m, axis=1), 1e-9)[:, None]
    i, j = np.meshgrid(np.arange(n), np.arange(2 * n), indexing="ij")
    o = (i * (2 * n + 1) + j).ravel()
    k.mesh(v, np.concatenate([np.column_stack([o, o + 1, o + 2 * n + 2]), np.column_stack([o, o + 2 * n + 2, o + 2 * n + 1])]), n=m)


def ball(k, r, x, y, z, squash=1.0, n=10):
    soft(k, 2 * r, 2 * r, 2 * r * squash, x, y, z, 1.0, max(4, n // 2))


# ---- on the table ----
def bottle(k, x, y, z, h=0.31, r=0.038, colour="#1d3a22", label=CREAM, cap="#7a1f1c", tall=0.0):
    with k.ink(colour, rough=0.12):
        k.lathe([(r * 0.92, 0), (r, 0.012), (r, h * (0.58 + tall)), (r * 0.72, h * (0.68 + tall * 0.6)), (r * 0.36, h * (0.78 + tall * 0.4)), (r * 0.34, h * 0.93), (r * 0.42, h * 0.935), (r * 0.42, h)], 12, x, y, z)
    if label:
        with k.ink(label, rough=0.7):
            k.lathe([(r * 1.03, h * 0.14), (r * 1.03, h * 0.46)], 12, x, y, z)
    with k.ink(cap, rough=0.4):
        k.lathe([(r * 0.44, h * 0.9), (r * 0.44, h * 1.005), (0, h * 1.005)], 8, x, y, z)


def wineglass(k, x, y, z, h=0.2, ink="#ffffff"):
    with k.ink(ink, rough=0.02, kind="glass"):
        k.lathe([(0.034, 0), (0.034, 0.003), (0.004, 0.008), (0.0035, h * 0.45), (0.028, h * 0.58), (0.038, h * 0.75), (0.031, h)], 12, x, y, z)


def tumbler(k, x, y, z, h=0.11, ink="#ffffff", drink=None):
    with k.ink(ink, rough=0.02, kind="glass"):
        k.lathe([(0.026, 0), (0.033, h)], 10, x, y, z)
    if drink:
        with k.ink(drink, rough=0.2):
            k.lathe([(0.024, 0.006), (0.029, h * 0.7), (0, h * 0.7)], 10, x, y, z)


def plate(k, x, y, z, r=0.13, ink=WHITE):
    with k.ink(ink, rough=0.2):
        k.lathe([(r * 0.55, 0), (r * 0.62, 0.008), (r, 0.02), (r, 0.024), (r * 0.62, 0.012), (0, 0.011)], 20, x, y, z)


def cup(k, x, y, z, ink=WHITE):
    with k.ink(ink, rough=0.2):
        k.lathe([(0.07, 0), (0.075, 0.01), (0.03, 0.008), (0.028, 0.012), (0.042, 0.06), (0.038, 0.06), (0.03, 0.04)], 14, x, y, z)
        k.tube([(x + 0.04, y, z + 0.05), (x + 0.06, y, z + 0.045), (x + 0.045, y, z + 0.022)], 0.004, 5)


def siphon(k, x, y, z, glass="C0.42", head="C0.75"):
    """Soda siphon: a heavy bottle with a metal head and a spout."""
    with k.ink(glass, rough=0.08):
        k.lathe([(0.043, 0), (0.046, 0.01), (0.046, 0.17), (0.036, 0.215), (0.017, 0.245), (0.017, 0.26)], 14, x, y, z)
    with k.ink(head, rough=0.25):
        k.lathe([(0.021, 0.255), (0.023, 0.27), (0.018, 0.305), (0.012, 0.32), (0, 0.325)], 10, x, y, z)
        k.tube([(x, y, z + 0.29), (x - 0.045, y, z + 0.297), (x - 0.06, y, z + 0.275)], 0.006, 6)
        k.tube([(x, y, z + 0.315), (x + 0.05, y, z + 0.325), (x + 0.068, y, z + 0.285)], 0.005, 6)


def flowers(k, x, y, z, n=9, spread=0.07, h=0.16, colours=("#d9455a", "#f0e4d4", "#e3b23a"), leaf="#3f6b35"):
    for _ in range(n):
        a, r, t = k.between(0, 6.28), k.between(0, spread), k.between(0.7, 1.1) * h
        with k.ink(k.some(*colours), rough=0.8):
            ball(k, k.between(0.014, 0.024), x + r * math.cos(a), y + r * math.sin(a), z + t, 0.7, 8)
        with k.ink(leaf, rough=0.8):
            k.tube([(x, y, z), (x + r * math.cos(a), y + r * math.sin(a), z + t)], 0.0025, 4, False)
            leaves(k, x + 0.6 * r * math.cos(a), y + 0.6 * r * math.sin(a), z + t * 0.55, 2, 0.05, 0.05)


def vase(k, x, y, z, ink=WHITE, **more):
    with k.ink(ink, rough=0.2):
        k.lathe([(0.026, 0), (0.034, 0.03), (0.03, 0.07), (0.016, 0.1), (0.02, 0.11)], 12, x, y, z)
    flowers(k, x, y, z + 0.09, 5, 0.04, 0.09, **more)


def leaves(k, x, y, z, n, size, spread, up=0.3):
    """Pointed leaves in the colour of the ink that is in use, in all directions."""
    for _ in range(n):
        a, b, s = k.between(0, 6.283), k.between(-0.4, 1.2) * up + 0.1, size * k.between(0.7, 1.2)
        o = np.array([x + k.between(-spread, spread) * 0.7, y + k.between(-spread, spread) * 0.7, z + k.between(-spread, spread) * 0.7])
        d, w = np.array([math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)]), np.array([-math.sin(a), math.cos(a), 0]) * s * 0.22
        t = d * s
        k.mesh([o, o + 0.35 * t + w - [0, 0, 0.02 * s], o + t - [0, 0, 0.3 * s * math.cos(b)], o + 0.35 * t - w - [0, 0, 0.02 * s]], [[0, 1, 2], [0, 2, 3]])


def pot_plant(k, x, y, z, h=0.5, pot="#a4563a", green="#3d6b36", kind="bush", r=0.09):
    with k.ink(pot, rough=0.7):
        k.lathe([(r * 0.7, 0), (r, r * 1.7), (r * 1.08, r * 1.7), (r * 1.08, r * 2.0), (r * 0.9, r * 2.0), (0, r * 1.85)], 14, x, y, z)
    top = z + 2 * r
    with k.ink(green, rough=0.55):
        if kind == "palm":                                         # long bent fronds
            k.tube([(x, y, top), (x + 0.01, y, top + h * 0.45)], 0.018, 6)
            for i in range(11):
                a, l = 0.571 * i + k.between(0, 0.3), h * k.between(0.45, 0.65)
                s, w = np.linspace(0, 1, 7), np.array([-math.sin(a), math.cos(a), 0])
                mid = np.column_stack([x + math.cos(a) * l * s, y + math.sin(a) * l * s, top + h * 0.45 + l * (0.95 * s - 1.05 * s * s)])
                wide = 0.075 * np.sin(math.pi * np.clip(s * 0.93 + 0.07, 0, 1))[:, None] * w
                v = np.concatenate([mid - wide - [0, 0, 0.02], mid, mid + wide - [0, 0, 0.02]])
                k.mesh(v, [t for q in range(6) for m in (0, 7) for t in ([m + q, m + q + 1, m + q + 8], [m + q, m + q + 8, m + q + 7])])
        elif kind == "sword":                                      # stiff upright leaves
            for i in range(12):
                a, l, q = k.between(0, 6.28), h * k.between(0.65, 1.0), k.between(0.02, 0.09)
                b = np.array([x + 0.03 * math.cos(a), y + 0.03 * math.sin(a), top])
                w = np.array([-math.sin(a), math.cos(a), 0]) * 0.022
                e = np.array([math.cos(a) * q, math.sin(a) * q, l])
                k.mesh([b - w, b + w, b + 0.6 * e + w * 1.1, b + 0.6 * e - w * 1.1, b + e], [[0, 1, 2], [0, 2, 3], [3, 2, 4]])
        else:
            for _ in range(int(46 * h / 0.5)):
                a, q, t = k.between(0, 6.28), k.between(0, 0.5) * h * 0.6, k.between(0.1, 1.0)
                leaves(k, x + q * math.cos(a) * (1.2 - t * 0.7), y + q * math.sin(a) * (1.2 - t * 0.7), top + t * h, 3, 0.11 * h / 0.5 + 0.02, 0.05)


# ---- chairs and tables.  A chair looks to -y: its back is at +y ----
def bentwood(k, x=0, y=0, yaw=0, wood="B", seat="B0.8", rough=0.35):
    with k.at(x, y, 0, yaw=yaw), k.ink(wood, rough=rough):
        with k.ink(seat, rough=rough):
            k.lathe([(0.19, 0.44), (0.205, 0.448), (0.205, 0.468), (0.19, 0.475), (0, 0.472)], 20)
        for s in (-1, 1):
            k.tube([(s * 0.145, -0.13, 0.45), (s * 0.165, -0.16, 0.2), (s * 0.18, -0.19, 0)], 0.014, 6), k.tube([(s * 0.18, 0.24, 0), (s * 0.165, 0.18, 0.3), (s * 0.155, 0.17, 0.5), (s * 0.165, 0.2, 0.7), (s * 0.13, 0.225, 0.84), (s * 0.05, 0.235, 0.9), (0, 0.236, 0.905)], 0.0145, 6)
            k.tube([(s * 0.09, 0.175, 0.47), (s * 0.1, 0.195, 0.65), (s * 0.06, 0.215, 0.755), (0, 0.22, 0.775)], 0.010, 5)
        a = np.linspace(0, 2 * math.pi, 15)
        k.tube(np.column_stack([0.15 * np.cos(a), 0.15 * np.sin(a), np.full(15, 0.25)]), 0.009, 5)


def plain_chair(k, x=0, y=0, yaw=0, wood="B", seat="B0.75", slats=3, rough=0.5, high=0.9):
    """The wooden chair of old inns and canteens: a board, four legs, a back of slats."""
    with k.at(x, y, 0, yaw=yaw):
        with k.ink(seat, rough=rough):
            soft(k, 0.42, 0.41, 0.045, 0, 0, 0.435, 0.2)
        with k.ink(wood, rough=rough):
            for s in (-1, 1):
                k.beam((s * 0.165, -0.165, 0), (s * 0.165, -0.165, 0.44), 0.034), k.beam((s * 0.172, 0.215, 0), (s * 0.165, 0.18, 0.45), 0.034), k.beam((s * 0.165, 0.18, 0.44), (s * 0.165, 0.245, high), 0.032)
                k.beam((s * 0.165, -0.16, 0.2), (s * 0.168, 0.19, 0.2), 0.02)
            k.beam((-0.165, -0.165, 0.27), (0.165, -0.165, 0.27), 0.02)
            for i in range(slats):
                z = 0.6 + i * (high - 0.64) / max(1, slats - 1)
                k.beam((-0.165, 0.185 + 0.06 * (z - 0.44) / 0.46, z), (0.165, 0.185 + 0.06 * (z - 0.44) / 0.46, z), 0.016, 0.055)


def padded_chair(k, x=0, y=0, yaw=0, cloth="A", legs="B0.6", high=0.95, w=0.44):
    with k.at(x, y, 0, yaw=yaw):
        with k.ink(cloth, rough=0.85):
            soft(k, w, 0.44, 0.1, 0, 0, 0.4, 0.3)
            with k.at(0, 0.2, 0.46, pitch=-8):
                soft(k, w * 0.96, 0.07, high - 0.46, 0, 0, 0, 0.3)
        with k.ink(legs, rough=0.5):
            for s in (-1, 1):
                k.beam((s * 0.18, -0.18, 0), (s * 0.17, -0.17, 0.42), 0.032), k.beam((s * 0.18, 0.21, 0), (s * 0.17, 0.18, 0.42), 0.032)


def shell_chair(k, x=0, y=0, yaw=0, shell="A", legs="C0.55"):
    """A shell of plastic on four thin legs."""
    with k.at(x, y, 0, yaw=yaw):
        s = np.linspace(-1, 1, 11)
        rows = [(-0.21, 0.46, 0.17, 0.0), (-0.17, 0.445, 0.2, 0.02), (0.02, 0.43, 0.215, 0.05), (0.14, 0.45, 0.21, 0.06), (0.205, 0.55, 0.2, 0.05), (0.235, 0.7, 0.2, 0.035), (0.255, 0.8, 0.17, 0.02)]
        v = np.array([[q * w, y + (-c * q * q if z > 0.5 else 0), z + (c * q * q if z < 0.5 else 0)] for y, z, w, c in rows for q in s])
        f = [t for i in range(len(rows) - 1) for j in range(10) for t in ([i * 11 + j, i * 11 + j + 1, i * 11 + j + 12], [i * 11 + j, i * 11 + j + 12, i * 11 + j + 11])]
        with k.ink(shell, rough=0.35):
            k.mesh(v, f), k.mesh(v + [0, 0.012, -0.008], f)
        with k.ink(legs, rough=0.3):
            for a in (-1, 1):
                k.tube([(a * 0.12, -0.1, 0.44), (a * 0.2, -0.2, 0)], 0.011, 6), k.tube([(a * 0.12, 0.1, 0.44), (a * 0.2, 0.22, 0)], 0.011, 6)


def stool(k, x=0, y=0, h=0.75, seat="A", leg="C0.5", back=False):
    with k.ink(leg, rough=0.3):
        k.lathe([(0.19, 0), (0.19, 0.012), (0.03, 0.03), (0.022, 0.05), (0.022, h - 0.06)], 16, x, y)
        a = np.linspace(0, 2 * math.pi, 15)
        k.tube(np.column_stack([x + 0.15 * np.cos(a), y + 0.15 * np.sin(a), np.full(15, h * 0.33)]), 0.009, 5)
    with k.ink(seat, rough=0.6):
        k.lathe([(0.15, h - 0.07), (0.18, h - 0.05), (0.18, h - 0.015), (0.16, h), (0, h)], 18, x, y)
        if back:
            soft(k, 0.34, 0.05, 0.22, x, y + 0.16, h + 0.02, 0.4)


def round_table(k, r=0.35, h=0.74, x=0, y=0, top="B", leg="C0.12", rough=0.35):
    with k.ink(top, rough=rough, pattern="grain_u", size=(1, 1), colour2=top[0] + f"{0.7 * float(top[1:] or 1):.2f}" if top[0] in "ABC" else None):
        k.lathe([(r * 0.97, h - 0.028), (r, h - 0.022), (r, h - 0.006), (r * 0.985, h), (0, h)], 28, x, y)
    with k.ink(leg, rough=0.4):
        k.lathe([(0.21, 0), (0.21, 0.015), (0.05, 0.05), (0.028, 0.09), (0.026, h - 0.06), (0.08, h - 0.028)], 16, x, y)


def square_table(k, w=0.75, d=0.75, h=0.745, x=0, y=0, top="B", legs="B0.8", rough=0.4):
    with k.ink(top, rough=rough):
        k.box(w, d, 0.03, x, y, h - 0.03, bottom=True)
    with k.ink(legs, rough=rough):
        for a in (-1, 1):
            for b in (-1, 1):
                k.box(0.05, 0.05, h - 0.03, x + a * (w / 2 - 0.05), y + b * (d / 2 - 0.05))
            k.box(0.025, d - 0.1, 0.08, x + a * (w / 2 - 0.05), y, h - 0.11, bottom=True)
            k.box(w - 0.1, 0.025, 0.08, x, y + a * (d / 2 - 0.05), h - 0.11, bottom=True)


def cloth(k, w, d, h, drop, x=0, y=0, ink="C0.95", yaw=0, more={}, round_=0.0, wave=0.012, lift=0.0):
    """A table cloth on a table of w x d: it lies flat and hangs over by `drop`, lower and with a deep fold at the corners.  more: pattern of the ink; round_: 1 for a round table."""
    n = 96
    a = np.linspace(0, 2 * math.pi, n, endpoint=False) + 0.01
    e = 1.0 if round_ else 0.16
    p = lambda t: np.sign(t) * np.abs(t) ** e
    X, Y = w / 2 * p(np.cos(a)), d / 2 * p(np.sin(a))
    c = np.zeros(n) if round_ else np.clip((np.minimum(np.abs(X) / w, np.abs(Y) / d) * 2 - 0.72) / 0.28, 0, 1)      # 1 at the corners
    out = np.column_stack([np.cos(a), np.sin(a)]) if round_ else np.column_stack([np.where(np.abs(X) / w >= np.abs(Y) / d - 0.02, np.sign(X), 0), np.where(np.abs(Y) / d >= np.abs(X) / w - 0.02, np.sign(Y), 0)])
    out = out / np.maximum(np.hypot(*out.T), 1e-6)[:, None]
    rows = []
    for t in (0, 0.02, 0.25, 0.6, 1.0):
        q = 0.006 + t * (0.02 + 0.05 * c + wave * np.sin(a * (14 if round_ else 22) + 3 * np.sin(3 * a)) * (1 + round_))
        rows.append(np.column_stack([X + out[:, 0] * q, Y + out[:, 1] * q, h + 0.004 - drop * t * (1 + 0.32 * c * t)]))
    V = np.concatenate(rows)
    F = [t for r in range(4) for i in range(n) for t in ([r * n + (i + 1) % n, r * n + i, (r + 1) * n + i], [r * n + (i + 1) % n, (r + 1) * n + i, (r + 1) * n + (i + 1) % n])]
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.column_stack([X, Y]), axis=0).T))])
    side = np.where(np.abs(out[:, 0]) > np.abs(out[:, 1]), Y, X)
    uv = np.concatenate([np.column_stack([side if not round_ else run, r[:, 2]]) for r in rows])
    fn = np.zeros_like(V)
    tri = V[np.array(F)]
    m = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    np.add.at(fn, np.array(F).ravel(), np.repeat(m, 3, 0))
    fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]
    with k.at(x, y, lift, yaw=yaw), k.ink(ink, rough=0.95, **more):
        k.mesh(V, np.array(F)[:, ::-1] if (fn[n * 4:, :2] * np.column_stack([X, Y])).sum() < 0 else F, uv, fn if (fn[n * 4:, :2] * np.column_stack([X, Y])).sum() > 0 else -fn)
        top = np.column_stack([X, Y, np.full(n, h + 0.004)])
        k.mesh(np.concatenate([top, [[0, 0, h + 0.004]]]), [[i, (i + 1) % n, n] for i in range(n)], uv=np.concatenate([np.column_stack([X, Y]), [[0, 0]]]))


def laid(k, z, seats, glass=True, ink=WHITE, napkin="A0.9"):
    """Plates, napkins and glasses on a table: seats [(x, y, dx, dy)], the direction points to the middle."""
    for x, y, dx, dy in seats:
        plate(k, x, y, z, 0.125, ink)
        with k.ink(napkin, rough=0.9):
            k.lathe([(0.042, 0), (0.028, 0.06), (0.004, 0.13)], 7, x, y, z + 0.012, crease=5)
        if glass:
            wineglass(k, x + dx * 0.17 + dy * 0.09, y + dy * 0.17 - dx * 0.09, z)
            wineglass(k, x + dx * 0.19 + dy * 0.01, y + dy * 0.19 - dx * 0.01, z, 0.16)


# ---- goods ----
def packet(k, w, d, h, x, y, z, i=None):
    """A box with a printed front."""
    p = PACKS[int(k.rng.integers(len(PACKS))) if i is None else i % len(PACKS)]
    with k.ink("#%02x%02x%02x" % tuple(int(v) for v in p[-1, 0]), rough=0.5):
        k.box(w, d, h, x, y, z)
    k.card(w * 0.98, h * 0.98, x, y - d / 2 - 0.0015, z + h * 0.01, p, rough=0.4)


def book(k, x, y, z, w=0.145, h=0.21, t=0.025, yaw=0, lean=12, i=None):
    """A book that stands with its cover to the street, leaning back."""
    p = COVERS[int(k.rng.integers(len(COVERS))) if i is None else i % len(COVERS)]
    with k.at(x, y, z, yaw=yaw), k.at(pitch=-lean):
        with k.ink("#%02x%02x%02x" % tuple(int(v) for v in p[-1, 0]), rough=0.5):
            k.box(w, t, h)
        k.card(w * 0.99, h * 0.99, 0, -t / 2 - 0.001, 0.001, p, rough=0.35)


def spines(k, x0, x1, y, z, h=0.24, d=0.17, colours=WRAPS + CLOTHES):
    """Books side by side, their backs to the street."""
    x = x0
    while x < x1 - 0.02:
        w, t = k.between(0.018, 0.045), h * k.between(0.72, 1.0)
        if k.rng.random() < 0.05:
            x += 0.05
            continue
        c = k.some(*colours)
        with k.ink(c, rough=0.6):
            k.box(w * 0.94, d, t, x + w / 2, y + k.between(0, 0.015), z)
        with k.ink(k.some(CREAM, "#c9a24a", BLACK, WHITE), rough=0.6):
            k.box(w * 0.6, 0.002, t * 0.12, x + w / 2, y - d / 2 - 0.001, z + t * k.between(0.55, 0.75))
        x += w


def stock(k, x0, x1, y, z, h, kinds=("box", "bottle", "tin", "bag"), d=0.2, gap=0.004):
    """Fills a shelf from x0 to x1 with goods up to the height h: every article stands there several times side by side, as in a shop."""
    x = x0
    while x < x1 - 0.04:
        kind, tone, art = k.some(*kinds), k.some(*WRAPS), int(k.rng.integers(14))
        w = {"box": k.between(0.07, 0.19), "bottle": k.between(0.065, 0.09), "tin": k.between(0.075, 0.1), "bag": k.between(0.12, 0.18), "jar": k.between(0.075, 0.1), "carton": k.between(0.07, 0.1), "big": k.between(0.22, 0.34), "slim": k.between(0.035, 0.06), "roll": k.between(0.12, 0.15)}[kind]
        many = int(k.rng.integers(2, 6)) if w < 0.13 else int(k.rng.integers(1, 4))
        high = h * k.between(0.55, 0.92)
        for _ in range(many):
            if x + w > x1:
                break
            c = x + w / 2
            if kind in ("box", "carton", "big"):
                packet(k, w - gap, d, high, c, y, z, art)
            elif kind == "bottle":
                bottle(k, c, y, z, high, w * 0.46, tone, WRAPS[art], WRAPS[(art + 3) % 14])
            elif kind == "slim":
                bottle(k, c, y, z, high, w * 0.44, tone, None, WRAPS[(art + 3) % 14], 0.12)
            elif kind in ("tin", "jar"):
                tin = min(0.12, h * 0.8) if kind == "tin" else min(0.15, h * 0.8)
                for q in range(max(1, int(h * 0.92 / tin)) if kind == "tin" else 1):
                    with k.ink(tone if kind == "tin" else WRAPS[art], rough=0.3):
                        k.lathe([(w * 0.46, 0.004), (w * 0.46, tin * 0.95)], 12, c, y, z + q * tin)
                    with k.ink("#a8abad" if kind == "tin" else WHITE, rough=0.3):
                        k.lathe([(w * 0.47, 0), (w * 0.47, 0.006)], 12, c, y, z + q * tin), k.lathe([(w * 0.47, tin * (0.95 if kind == "tin" else 0.84)), (w * 0.47, tin), (0, tin)], 12, c, y, z + q * tin)
            elif kind == "roll":
                for q in range(max(1, int(h / 0.12))):
                    with k.ink(tone if q % 2 else WHITE, rough=0.8):
                        k.lathe([(0.055, 0), (0.06, 0.02), (0.06, 0.09), (0.055, 0.11), (0.02, 0.112)], 12, c, y, z + q * 0.112)
            else:
                with k.ink(tone, rough=0.4):
                    soft(k, w - gap, d * 0.8, high, c, y, z, 0.45, 8)
                k.card(w * 0.55, high * 0.4, c, y - d * 0.4 - 0.002, z + high * 0.32, PACKS[art], rough=0.4)
            x += w
        x += k.between(0, 0.02)


def shelves(k, w, h, d, levels, ink=WHITE, x=0, y=0, z=0, back=True, sides=True, board=0.025, rough=0.5, back_ink=None):
    """An open cupboard; -> heights of the boards."""
    zs = [z + 0.06 + (h - 0.06) * i / levels for i in range(levels + 1)]
    with k.ink(ink, rough=rough):
        for q in zs:
            k.box(w, d, board, x, y, q - board, bottom=True)
        if sides:
            for s in (-1, 1):
                k.box(0.025, d, h, x + s * w / 2, y, z)
        k.box(w, 0.02, 0.05, x, y - d / 2 + 0.03, z)
    if back:
        with k.ink(back_ink or ink, rough=rough):
            k.box(w, 0.012, h, x, y + d / 2, z)
    return zs[:-1]


def crate(k, w=0.5, d=0.36, h=0.16, x=0, y=0, z=0, ink="#b08a56", tilt=0):
    """A box of thin boards, open above."""
    with k.at(x, y, z, pitch=tilt), k.ink(ink, rough=0.85, pattern="grain_u", size=(1, 1), colour2="#7d5c34"):
        for i in range(2):
            t = i * h * 0.52
            for s in (-1, 1):
                k.box(w, 0.012, h * 0.44, 0, s * d / 2, t), k.box(0.012, d, h * 0.44, s * w / 2, 0, t)
        k.box(w, d, 0.01, 0, 0, 0.004)
        for a in (-1, 1):
            for b in (-1, 1):
                k.box(0.03, 0.03, h * 1.08, a * (w / 2 - 0.02), b * (d / 2 - 0.02))


def heap(k, r, w, d, x, y, z, colours, squash=0.92, rough=0.35, up=2, tilt=0):
    """Balls that fill a crate: fruit."""
    with k.at(x, y, z, pitch=tilt):
        nx, ny = max(1, int(w / (2 * r))), max(1, int(d / (2 * r)))
        for q in range(up):
            for i in range(nx - q % 2):
                for j in range(ny - q % 2):
                    with k.ink(k.some(*colours), rough=rough):
                        ball(k, r * k.between(0.9, 1.05), (i + 0.5 + 0.5 * (q % 2)) * w / nx - w / 2 + k.between(-1, 1) * r * 0.15, (j + 0.5 + 0.5 * (q % 2)) * d / ny - d / 2, q * r * 1.25, squash, 8)


def frame(k, w, h, x, y, z, picture, ink="#3a2a1c", t=0.035, mat=None):
    """A picture in a frame on the wall."""
    with k.ink(ink, rough=0.4):
        for s in (-1, 1):
            k.box(t, 0.03, h, x + s * (w - t) / 2, y, z, bottom=True), k.box(w, 0.03, t, x, y, z + (h - t) * (s > 0), bottom=True)
    if mat:
        k.card(w - t, h - t, x, y - 0.002, z + t / 2, colour=mat)
        k.card(w - t * 5, h - t * 5, x, y - 0.006, z + t * 2.5, picture)
    else:
        k.card(w - t, h - t, x, y - 0.002, z + t / 2, picture, rough=0.5)


def garment(k, x, y, z, w=0.42, l=0.7, colour="#334", sleeve=0.45, turn=0.0, wide=1.15, neck=True, stripes=None):
    """A shirt, jacket or dress on a hanger that looks to the street; z: height of the shoulders."""
    a = np.linspace(-1, 1, 15)
    rows = []
    for t in (0, 0.06, 0.3, 0.65, 1.0):
        half = w / 2 * (0.86 + 0.14 * min(1, t * 12)) * (1 + (wide - 1) * t)
        rows.append(np.column_stack([a * half, -0.07 * np.sqrt(np.clip(1 - a * a, 0, 1)) - 0.012 * np.sin(a * 9 + t * 2) * t, -l * t - 0.045 * a * a * (1 - min(1, t * 6))]))
    v = np.concatenate(rows)
    f = np.array([q for r in range(4) for i in range(14) for q in ([r * 15 + i, (r + 1) * 15 + i, (r + 1) * 15 + i + 1], [r * 15 + i, (r + 1) * 15 + i + 1, r * 15 + i + 1])])
    more = dict(pattern="stripes", size=(0.03, 1), colour2=stripes) if stripes else {}
    with k.at(x, y, z, yaw=turn):
        with k.ink(colour, rough=0.9, **more):
            k.mesh(v, f), k.mesh(v * [1, -1, 1], f[:, ::-1])
            if sleeve:
                for s in (-1, 1):
                    k.tube([(s * w * 0.42, 0, -0.03), (s * w * 0.56, -0.01, -0.12), (s * w * 0.62, -0.02, -sleeve)], [0.062, 0.058, 0.045], 8)
        if neck:
            with k.ink("#cfcac0", rough=0.8):
                k.lathe([(0.06, 0), (0.045, 0.012)], 10, 0, 0, -0.005)
        with k.ink(STEEL, rough=0.3):
            k.tube([(0, 0, 0), (0, 0, 0.05), (0.02, 0, 0.075), (0, 0, 0.095)], 0.003, 5)


def folded(k, x, y, z, n, w=0.32, d=0.26, colours=CLOTHES):
    """A pile of folded clothes."""
    for i in range(n):
        with k.ink(k.some(*colours), rough=0.95):
            soft(k, w * k.between(0.95, 1.03), d, 0.048, x + k.between(-0.008, 0.008), y, z + i * 0.045, 0.25, 6)


def pane(k, w, h, x=0, y=0, z=0, ink="#eaf2f0"):
    with k.ink(ink, rough=0.02, kind="glass"):
        k.mesh([[x - w / 2, y, z], [x + w / 2, y, z], [x + w / 2, y, z + h], [x - w / 2, y, z + h]], [[0, 1, 2], [0, 2, 3]])


def glass_counter(k, w=1.5, h=1.28, d=0.75, body="B", inside="#f3efe4", light=2.2, base=0.55):
    """A counter with a lit glass case: -> (height of the lower board, height of the upper board, y of the front of the boards)."""
    with k.ink(body, rough=0.5):
        k.box(w, d, base - 0.06, 0, 0, 0.06, bottom=True)
    with k.ink("#2a2a2c", rough=0.6):
        k.box(w, d - 0.08, 0.06, 0, 0.02, 0)
    with k.ink(inside, rough=0.5):
        k.box(w - 0.03, 0.02, h - base, 0, d / 2 - 0.02, base), k.box(w - 0.04, d * 0.72, 0.012, 0, 0.05, base + 0.4, bottom=True)
    with k.ink(STEEL, rough=0.3):
        k.box(w, d * 0.8, 0.02, 0, 0.06, h - 0.02, bottom=True)
        for s in (-1, 1):
            k.beam((s * (w / 2 - 0.01), -d / 2 + 0.05, base), (s * (w / 2 - 0.01), -d / 2 + 0.14, h - 0.02), 0.016)
        k.box(w, 0.02, 0.03, 0, -d / 2 + 0.03, base, bottom=True)
    with k.ink("#fff4dc", kind="light", bright=light):
        k.box(w - 0.06, 0.03, 0.015, 0, -d / 2 + 0.17, h - 0.04, bottom=True)
    pane(k, w - 0.03, h - base - 0.03, 0, -d / 2 + 0.05, base + 0.01)
    return base + 0.012, base + 0.412, -d / 2 + 0.12
