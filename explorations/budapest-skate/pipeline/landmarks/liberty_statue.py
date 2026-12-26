"""Liberty Statue (Szabadság-szobor) on Gellert Hill, 1947, by Zsigmond Kisfaludi Strobl: woman of bronze, 13-14 m high, who holds a palm leaf
over her head, on a pedestal of 25 m, with two side groups (man with torch, man fighting the dragon) at the great steps.

Sizes: docs/landmarks.md gives 14 m and 26 m. The air photograph citadella/02, whose camera was solved with the corners of the fortress, gives 24.2 m for
the top of the pedestal and 37.1 m for the leaf above the road behind the statue. Places of the side groups, retaining walls, grass beds, look-out and
the number of the lower steps are from the map. The widths come from photographs 01 (front, close), 07 (front, from Pest) and 12 (back). Guessed: depth of
the blocks of the pedestal and thickness of the parapets.

z = 0 is the landing at the foot of the pedestal, at the level of the road behind it (221.1 m, terrain of 26 December; the laser gave 222.2 before). The terrace in front lies 1.43 m lower.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit.kit import _earcut, export  # noqa: E402
from shared_5 import block, floor, grid_mesh, lamp_post, rail, save_weight, sign  # noqa: E402

E, N, FRONT, GROUND = 589.96, -1240.23, 112.0, 221.1
TERRACE = -1.43                                         # terrace between the lower and the upper steps
STREET = TERRACE - 5 * 0.15                             # place in front of the lower steps
LOOKOUT = STREET - 13 * 0.15                            # platform at the end
TOP = 25.0                                              # feet of the figure
FIGURE = 13.4 / 14                                      # the figure is drawn 14 m high
HAND = Polygon([(-19.5, 3.4), (-17.5, -8), (-13.4, -13.2), (-12.0, -16.7), (-12.6, -22.7), (-13.3, -29.0), (-10.7, -34.7), (-8.3, -37.3), (-6.0, -38.7), (-3.8, -39.6), (-0.3, -39.8), (2.5, -39.3),
                (5.0, -38.6), (9.4, -36.6), (12.6, -31), (13.0, -22), (12.4, -15.5), (15.2, -14), (16.4, -10.5), (15.8, -7), (17.5, 3.4)])          # terrace as mapped
PLINTH = 2.42                                           # pedestals of the side groups above the terrace


def materials(k):
    k.material("ashlar", "#a9a596", pattern="ashlar", size=(1.35, 0.62), strength=0.7, color2="#8f8a7a", vary=0.2, line=0.018)       # limestone slabs of the pedestal
    k.material("blocks", "#a39f91", pattern="ashlar", size=(1.1, 1.7), strength=0.7, color2="#8a8678", vary=0.16, line=0.02)         # low side pedestals
    k.material("trim", "#b1ad9e", color2="#8c8879", vary=0.12)
    k.material("step", "#a8a08c", pattern="ashlar", size=(1.6, 5.0), strength=0.5, color2="#8f8874", vary=0.16, line=0.014)
    k.material("paving", "#a2998a", color2="#8d8576", vary=0.14)                    # sandy ground of the terrace
    k.material("bronze", "#2c3e3a", rough=0.62, metal=0.55, color2="#5f8d7c", vary=0.22)
    k.material("letters", "#4b3a31", rough=0.6, metal=0.4)
    k.material("sheet", "#3c4440", rough=0.6, metal=0.4)                                                                             # metal edge on the stone
    k.material("iron", "#26282a", rough=0.6, metal=0.4)
    k.material("lattice", "#26282a", rough=0.6, metal=0.4, pattern="lattice", size=(0.14, 0.7), line=0.022)
    k.material("lamp", "#fff0cf", kind="light")
    k.material("grass", "#5d7040", color2="#7d7f4c", vary=0.25)


def cap(ax, ay, az, bx, by, bz, r0, r1):
    return ("cap", ax, ay, az, bx, by, bz, r0, r1)


def leaf(k):
    """The palm leaf: arched stem from the right hand (-x, tip) to the left (+x, cut stalk) with pointed leaflets on either side. The front edge is
    a little higher than the back edge, so that one sees the leaf from below as in the photographs."""
    x0, x1 = -4.5, 3.5                                                # tip and end of the blade
    n = (18, 10, 6)[k.lod]
    top = lambda x: 13.72 - 0.066 * (x + 0.2) ** 2
    half = lambda t: 1.12 * math.sin(math.pi * min(1.0, t * 0.84 + 0.16)) ** 0.55
    k.tube([(x, 0.0, top(x)) for x in np.linspace(x0 + 0.3, x1 + 1.05, (9, 6, 3)[k.lod])], 0.14, (7, 5, 3)[k.lod])
    for i in range(n):
        t = (i + 0.5) / n
        x = x0 + (x1 - x0) * t
        for s in (-1, 1):
            w, L = 0.40 * 18 / n, half(t)
            tilt = 0.30 if s < 0 else -0.34                           # front half rises, back half falls
            a = np.array([x + 0.34, 0, top(x + 0.34) + 0.02])         # foot at the stem; the leaflet points to the tip of the leaf (-x)
            tip = np.array([x - 0.72, s * L, top(x - 0.72) + tilt * L - 0.06])
            side = np.array([w * 0.5, s * w * 0.36, 0])
            m = a + (tip - a) * 0.42
            b, c = m + side - [0, 0, 0.05], m - side - [0, 0, 0.05]
            for up in (0.13, -0.09):                                  # closed on both sides, with a middle rib
                r = m + [0, 0, up]
                for q in ((a, b, r), (b, tip, r), (tip, c, r), (c, a, r)):
                    k.face(q if (s > 0) == (up > 0) else (q[0], q[2], q[1]))
    a = np.array([x0 + 0.55, 0, top(x0 + 0.55)])                      # last leaflet: the tip
    b, c, tip = a + [-0.35, -0.34, 0.04], a + [-0.35, 0.34, -0.16], a + [-1.15, 0, -0.52]
    for up in (0.1, -0.12):
        r = a + [-0.4, 0, up - 0.12]
        for q in ((a, c, r), (c, tip, r), (tip, b, r), (b, a, r)):
            k.face(q if up > 0 else (q[0], q[2], q[1]))


def skirt(k):
    """Long skirt from the belt to the plinth: narrow at the feet in front, blown far back below, with deep folds."""
    m, n = ((22, 54), (12, 28), (7, 14))[k.lod]
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)                # 0 = +x, 90 degrees = back (+y)
    g = np.zeros((m, n, 3))
    for i, t in enumerate(np.linspace(0, 1, m)):                      # t = 0 belt, 1 hem
        rx = np.interp(t, (0, 0.12, 0.28, 0.5, 0.8, 1), (1.05, 1.2, 1.32, 1.28, 1.1, 1.04))
        front = np.interp(t, (0, 0.2, 0.45, 0.8, 1), (0.72, 0.95, 0.92, 0.72, 0.62))
        back = np.interp(t, (0, 0.2, 0.5, 0.8, 1), (0.74, 0.98, 1.4, 2.15, 2.7))          # blown back
        s = np.sin(a)
        y = np.where(s < 0, s * front, s * back)
        x = np.cos(a) * rx * (1 - 0.24 * t * np.clip(s, 0, 1))
        fold = (0.02 + 0.10 * t) * (np.sin(9 * a + 2.2 * t) + 0.55 * np.sin(17 * a - 1.4 * t)) * (0.35 + 0.65 * np.clip(s + 0.4, 0, 1))
        legs = -0.24 * math.sin(math.pi * min(1, 0.12 + t * 0.95)) * np.exp(-(np.cos(a) / 0.2) ** 2) * (s < 0)      # hollow between the thighs
        r = 1 + fold + legs
        g[i] = np.column_stack([x * r, 0.05 + 0.2 * t + y * r, np.full(n, 7.2 - 7.12 * t)])
    grid_mesh(k, g[::-1], closed_u=True)
    k.flat(Polygon(g[-1][:, :2]).buffer(0), 0.08, up=False)


def liberty(k):
    """The figure, 14 m with the leaf; feet at z = 0, looking to -y. Heights of belt (7.0), chin (9.9), head (11.6) and hands (12.7) from photographs 07 and 12."""
    body = [(0, -0.05, 8.3, 1.0, 0.72, 1.3), (-0.42, -0.5, 8.85, 0.44, 0.34, 0.42), (0.42, -0.5, 8.85, 0.44, 0.34, 0.42), (0, 0.05, 7.4, 0.98, 0.7, 0.5),
            cap(0, 0.02, 9.2, 0, -0.1, 10.2, 0.38, 0.31),                                                             # neck
            (0, -0.16, 10.78, 0.44, 0.5, 0.6), (0, -0.62, 10.74, 0.09, 0.14, 0.14), (0, -0.5, 10.4, 0.22, 0.2, 0.18),        # head, nose, chin
            (0, 0.2, 10.98, 0.86, 0.66, 0.58), (0, 0.72, 10.72, 0.62, 0.5, 0.46), (-0.62, 0.12, 10.55, 0.32, 0.46, 0.42), (0.62, 0.12, 10.55, 0.32, 0.46, 0.42)]      # thick hair
    for s in (-1, 1):
        body += [cap(s * 0.7, 0.05, 9.05, s * 1.5, 0.05, 9.65, 0.5, 0.46),                                            # shoulder
                 cap(s * 1.5, 0.05, 9.65, s * 2.28, -0.08, 10.65, 0.43, 0.33),                                        # upper arm
                 cap(s * 2.28, -0.08, 10.65, s * 2.36, -0.1, 12.5, 0.34, 0.23), (s * 2.37, -0.1, 12.8, 0.25, 0.3, 0.36)]     # lower arm, hand
    k.blobs(body, 0.085, tris=4200)
    for s in (-1, 1):                                                 # wide sleeves that the wind blows back and down
        k.blobs([cap(s * 1.5, 0.05, 9.7, s * 1.95, 0.25, 9.35, 0.5, 0.52), cap(s * 1.75, 0.3, 9.5, s * 1.9, 0.95, 8.6, 0.52, 0.44), cap(s * 1.45, 0.45, 9.0, s * 1.62, 1.05, 8.1, 0.38, 0.26),
                 cap(s * 1.95, 0.3, 9.8, s * 2.05, 1.6, 9.2, 0.42, 0.28), cap(s * 1.85, 0.95, 8.9, s * 1.8, 1.6, 8.2, 0.34, 0.18)], 0.1, tris=750)
    k.lathe([(1.02, 7.0), (1.12, 7.12), (1.12, 7.3), (1.02, 7.42)], (20, 12, 6)[k.lod], 0, 0.05)      # belt
    skirt(k)
    for s in (-1, 1):
        k.blobs([(s * 0.42, -0.62, 0.16, 0.24, 0.55, 0.2)], 0.08, tris=160)
    leaf(k)


def torch_bearer(k):
    """Man who runs to the front with a torch, 1.9 times life size; the cloth on his hips blows back. Head at 5.0 m, z = 0 is his plinth."""
    spec = [(0, 0.35, 0.18, 0.95, 2.35, 0.26),                        # bronze rock under his feet
            cap(-0.35, -1.15, 0.42, -0.32, -1.2, 1.65, 0.19, 0.24), cap(-0.32, -1.2, 1.65, 0.0, -0.1, 2.35, 0.27, 0.4), (-0.36, -1.45, 0.34, 0.2, 0.42, 0.14),      # front leg
            cap(0.3, 2.35, 0.55, 0.28, 1.35, 1.35, 0.17, 0.24), cap(0.28, 1.35, 1.35, 0.05, 0.1, 2.2, 0.26, 0.4), (0.3, 2.3, 0.3, 0.17, 0.3, 0.2),                      # back leg
            (0.0, 0.0, 2.55, 0.5, 0.42, 0.42), cap(0, -0.05, 2.8, 0.05, -0.12, 3.9, 0.4, 0.52), (0.02, -0.2, 3.85, 0.62, 0.38, 0.4),                                  # trunk
            cap(0.03, -0.2, 4.2, 0.02, -0.32, 4.6, 0.17, 0.16), (0.0, -0.4, 4.86, 0.25, 0.3, 0.33), (0.0, -0.3, 5.05, 0.29, 0.33, 0.24),                               # neck, head, hair
            cap(-0.5, -0.25, 4.08, -0.95, -1.05, 3.95, 0.2, 0.17), cap(-0.95, -1.05, 3.95, -1.1, -1.95, 4.1, 0.17, 0.12), (-1.1, -2.05, 4.12, 0.14, 0.16, 0.16),            # torch arm
            cap(-1.1, -2.1, 3.85, -1.1, -2.2, 4.5, 0.09, 0.13), cap(-1.1, -2.2, 4.6, -1.1, -1.75, 4.78, 0.17, 0.13), cap(-1.1, -1.75, 4.78, -1.1, -1.1, 5.02, 0.12, 0.04),       # torch and flame
            cap(0.55, -0.05, 4.1, 0.85, 0.55, 4.95, 0.2, 0.17), cap(0.85, 0.55, 4.95, 0.85, 0.75, 6.0, 0.16, 0.11), (0.85, 0.82, 6.3, 0.12, 0.12, 0.26)]                    # raised arm
    k.blobs(spec, 0.075, tris=2300)
    k.blobs([cap(0, -0.35, 2.55, 0.1, 0.9, 2.5, 0.5, 0.52), cap(0.1, 0.9, 2.5, 0.2, 2.1, 2.75, 0.5, 0.36), cap(0.1, 0.5, 2.3, 0.25, 1.95, 2.1, 0.36, 0.26), cap(-0.1, 0.3, 2.9, 0.1, 2.0, 3.15, 0.3, 0.2),
             cap(0, -0.7, 2.3, -0.15, -1.0, 1.95, 0.4, 0.3), cap(0.1, 0.2, 2.1, 0.15, 0.6, 0.45, 0.28, 0.32)], 0.08, tris=900)


def dragon_fighter(k):
    """Man with raised fist who kneels on a dragon with three necks and holds one of them; z = 0 is the plinth."""
    man = [(0, 0.2, 0.2, 0.95, 2.4, 0.28),
           cap(-0.1, -0.45, 1.75, -0.2, -0.65, 0.5, 0.26, 0.2), cap(-0.05, 0.55, 2.3, -0.1, -0.45, 1.8, 0.44, 0.3),                                             # bent front leg
           cap(0.2, 0.6, 2.2, 0.35, 1.6, 1.15, 0.42, 0.27), cap(0.35, 1.6, 1.15, 0.4, 2.45, 0.62, 0.25, 0.17), (0.4, 2.55, 0.5, 0.16, 0.2, 0.3),                      # stretched leg
           (0.05, 0.55, 2.55, 0.5, 0.45, 0.42), cap(0.03, 0.45, 2.8, 0, 0.1, 3.8, 0.4, 0.52), (0, 0.0, 3.8, 0.66, 0.4, 0.42),                                      # trunk
           cap(0, -0.08, 4.1, 0.02, -0.25, 4.5, 0.18, 0.17), (0.03, -0.38, 4.78, 0.26, 0.31, 0.34), (0.03, -0.3, 4.98, 0.3, 0.36, 0.24), (0.03, -0.62, 4.6, 0.15, 0.16, 0.16),   # head, hair, beard
           cap(-0.6, 0.05, 4.02, -0.85, 0.35, 4.95, 0.21, 0.19), cap(-0.85, 0.35, 4.95, -0.75, 0.05, 6.0, 0.18, 0.13), (-0.75, 0.0, 6.2, 0.18, 0.2, 0.18),              # raised fist
           cap(0.6, -0.15, 4.0, 0.7, -0.75, 3.35, 0.21, 0.19), cap(0.7, -0.75, 3.35, 0.35, -1.45, 2.65, 0.18, 0.13)]                                            # arm that holds the neck
    k.blobs(man, 0.075, tris=2200)
    beast = [(0.1, -0.55, 0.75, 0.62, 0.95, 0.45), cap(0.1, 0.2, 0.7, 0.55, 1.5, 0.55, 0.42, 0.28), cap(0.55, 1.5, 0.55, 0.75, 2.2, 0.95, 0.24, 0.15), cap(0.75, 2.2, 0.95, 0.9, 2.5, 0.45, 0.14, 0.05),  # body and tail
             cap(0.2, -1.0, 1.0, 0.35, -1.55, 2.2, 0.36, 0.24), cap(0.35, -1.55, 2.2, 0.35, -1.75, 2.95, 0.25, 0.24), cap(0.35, -1.75, 3.1, 0.35, -2.2, 3.55, 0.2, 0.08), cap(0.35, -1.85, 2.95, 0.35, -2.35, 3.05, 0.15, 0.06),  # held neck, jaws
             cap(-0.35, -0.9, 1.0, -0.6, -1.6, 1.35, 0.33, 0.24), cap(-0.6, -1.6, 1.35, -0.6, -1.35, 2.1, 0.23, 0.2), cap(-0.6, -1.35, 2.15, -0.6, -1.75, 2.5, 0.19, 0.08), cap(-0.6, -1.5, 2.1, -0.6, -1.95, 2.15, 0.13, 0.05),
             cap(0.75, -0.9, 0.8, 0.95, -1.75, 0.75, 0.28, 0.2), cap(0.95, -1.75, 0.75, 0.9, -2.2, 1.35, 0.19, 0.17), cap(0.9, -2.2, 1.4, 0.9, -2.0, 1.75, 0.16, 0.07),
             cap(-0.55, -0.6, 0.75, -0.8, -1.35, 0.45, 0.24, 0.16), (-0.82, -1.6, 0.38, 0.2, 0.3, 0.12), cap(0.75, -0.1, 0.7, 1.0, 0.35, 0.42, 0.22, 0.14)]
    k.blobs(beast, 0.075, tris=1800)


def pillar(k, low, high, z0, z1):
    """Block with four leaning faces between two outlines of four corners, with the dark metal strip on its upper edge."""
    for i in range(4):
        j = (i + 1) % 4
        k.face([(*low[i], z0), (*low[j], z0), (*high[j], z1), (*high[i], z1)])
    k.flat(Polygon(high), z1)
    if k.lod < 2:
        with k.use("sheet"):
            k.sweep([(0, 0), (0.05, 0), (0.05, 0.07), (-0.05, 0.075)], high, closed=True, z=z1 - 0.06)


def trapeze(front, back, y0, y1):
    return [(-front / 2, y0), (front / 2, y0), (back / 2, y1), (-back / 2, y1)]


def pedestal(k):
    """Tall pillar (narrower in front than behind), broad block behind it, low front block with the inscription and the cross of 2023."""
    with k.use("ashlar"):
        pillar(k, trapeze(5.0, 6.2, -2.7, 2.6), trapeze(3.6, 4.6, -2.0, 2.0), 0, TOP - 0.3)
        pillar(k, trapeze(8.2, 8.3, -0.1, 3.1), trapeze(7.9, 8.0, 0.0, 3.0), 0, 12.1)
        pillar(k, trapeze(2.75, 3.95, -4.5, -1.6), trapeze(2.62, 3.8, -4.4, -1.6), -0.02, 7.5)
    with k.use("bronze"):
        k.box(3.1, 3.4, 0.3, 0, 0, TOP - 0.3)
    if k.lod < 2:                                                     # raised bronze letters, seven lines
        with k.at(0, -4.45, 0, pitch=-0.75), k.use("letters"):
            for i, t in enumerate(("MINDAZOK EMLÉKÉRE", "AKIK", "ÉLETÜKET ÁLDOZTÁK", "MAGYARORSZÁG", "FÜGGETLENSÉGÉÉRT,", "SZABADSÁGÁÉRT", "ÉS BOLDOGULÁSÁÉRT")):
                sign(k, t, 0.25, 0.04, 0, 6.35 - i * 0.45, -0.02, squeeze=0.76)


def steps(k):
    """Nine steps over the whole width up to the pedestal, two flights beside the front block up to the parapet behind it, five lower steps."""
    n = 9
    with k.use("step"):
        with k.at(0, -11.0, 0):
            k.stairs(17.0, n, -TERRACE / n, 0.33, z=TERRACE)
        k.flat(Polygon([(-8.5, -8.03), (8.5, -8.03), (9.3, -7.0), (11.0, 3.4), (-11.0, 3.4), (-9.3, -7.0)]), 0.0)
        with k.at(0, -21.1, 0):
            k.stairs(17.0, 5, 0.15, 0.36, z=STREET)
        for s in (-1, 1):
            with k.at(s * 4.45, -4.1, 0):
                k.stairs(5.2, 7, 0.157, 0.33)
            k.box(5.6, 4.9, 1.1, s * 4.45, 0.65, 0)
    with k.use("trim"):
        for s in (-1, 1):
            k.box(0.42, 0.5, 1.72, s * 7.25, -4.2, 0)                  # end pillar, then the parapet that climbs with the steps
            with k.at(7.45 if s > 0 else -7.05, 0, 0, yaw=90):
                k.plate(Polygon([(-4.0, 0), (3.1, 0), (3.1, 1.95), (-1.7, 1.95), (-4.0, 0.8)]), 0.4)
            k.box(3.2, 0.4, 1.95, s * 5.75, 2.9, 0)                    # back parapet beside the broad block
            wall = np.array([(s * 9.4, -7.0), (s * 11.3, 3.4)])        # cheek wall between the steps and the lower ground, its top falls to the front
            k.prism(shapely.LineString(wall).buffer(0.24, cap_style="flat"), STREET - 1.5, 0.42)


def side_group(k, s, figure, size):
    """Low pedestal of 1.35 x 3.9 m beside the steps with a bronze group."""
    with k.at(s * 9.2, -9.1, TERRACE, yaw=-s * 8):
        with k.use("blocks"):
            k.box(1.4, 4.0, PLINTH + 0.6, 0, 0, -0.8, top=False)
        with k.use("trim"):
            k.box(1.52, 4.12, 0.24, 0, 0, PLINTH - 0.22, bottom=True)
        with k.at(0, 0, PLINTH, scale=size), k.use("bronze"), k.nocollide():      # the pedestal stops the skater
            figure(k)


RAMP = -8.0                                             # from here the ground beside the steps climbs to the road behind the monument


def climb(y):
    """Height of the terrace beside the steps."""
    return float(np.interp(y, (RAMP, 3.4), (TERRACE, 0.0)))


def terrace(k):
    """Terrace above its retaining wall, grass beds, the look-out platform at the end, railings."""
    rows = {"up": shapely.box(-40, -21.1 + 5 * 0.36, 40, 40), "mid": shapely.box(-40, -33.6, 40, -21.1 + 5 * 0.36), "low": shapely.box(-40, -60, 40, -33.6)}
    beds = {"up": Polygon([(3.7, -12.5), (4.2, -17.3), (-4.2, -17.3), (-4.3, -12.4)]), "mid": Polygon([(-4.0, -27.5), (-4.0, -23.2), (4.7, -23.3), (5.2, -27.5)])}
    inner = Polygon([(-8.5, -11.0), (8.5, -11.0), (9.4, -7.0), (11.3, 3.4), (-11.3, 3.4), (-9.4, -7.0)])
    z = {"up": TERRACE, "mid": STREET, "low": LOOKOUT}
    lower = {"up": inner, "mid": shapely.box(-8.5, -21.1, 8.5, -19.3), "low": shapely.box(4.2, -36.2, 6.4, -33.6)}
    for i, area in rows.items():
        part = HAND.intersection(area).difference(lower[i])
        if i == "up":                                                 # beside the steps the ground climbs
            side = part.intersection(shapely.box(-40, RAMP, 40, 40))
            part = part.difference(shapely.box(-40, RAMP, 40, 40))
            with k.use("paving"):
                for p in shapely.get_parts(side):
                    v, f = _earcut(p)
                    k.mesh(np.column_stack([v, [climb(y) for y in v[:, 1]]]), f, uv=v)
        with k.use("paving"):
            floor(k, part.difference(beds[i]) if i in beds else part, z[i])
        if i in beds:
            with k.use("grass"):
                floor(k, beds[i].buffer(-0.2), z[i] + 0.3)
            with k.use("trim"):
                block(k, beds[i].difference(beds[i].buffer(-0.2)), z[i], z[i] + 0.38)
    with k.use("step"):
        with k.at(5.3, -36.2 + 0.3, 0):
            k.stairs(2.2, 7, (STREET - LOOKOUT) / 7, 0.33, z=LOOKOUT)
        for s in (-1, 1):                                             # beside the lower steps: retaining wall between the two levels
            x = s * (8.5 + 13.3) / 2
            k.box(4.9, 0.4, TERRACE - STREET + 0.45, x, -19.4, STREET)
    with k.use("trim"):
        block(k, HAND.intersection(shapely.box(-40, -33.8, 40, -33.4)).difference(shapely.box(4.2, -34, 6.4, -33)), LOOKOUT, STREET + 0.45)
    edge = np.array(HAND.exterior.coords)[::-1]                       # counter-clockwise or not: the wall is a closed band, only its line matters
    edge = [tuple(p) for p in edge[1:]]                               # from the right end of the road behind the monument round the front to its left end
    assert edge[0][0] > 17 and edge[-1][0] < -19
    line = shapely.LineString(edge)
    with k.use("trim"):
        flat = line.difference(shapely.box(-40, RAMP, 40, 40))
        for i, area in rows.items():
            for part in shapely.get_parts(flat.intersection(area)):
                block(k, part.buffer(0.2, cap_style="flat", join_style="mitre"), LOOKOUT - 3.5, z[i] + 0.42)
                rail(k, [(x, y, z[i] + 0.42) for x, y in part.coords], 0.7, solid="iron")
        for part in shapely.get_parts(line.intersection(shapely.box(-40, RAMP, 40, 40))):          # the wall climbs with the ground
            q = np.array(part.coords)
            for a, b in zip(q[:-1], q[1:]):
                for p, r in ((a, b), (b, a)):                         # both sides
                    with k.along(p, r) as L:
                        k.plate(Polygon([(0, LOOKOUT - 3.5), (L, LOOKOUT - 3.5), (L, climb(r[1]) + 0.42), (0, climb(p[1]) + 0.42)]), 0.2, y=-0.2)
            rail(k, [(x, y, climb(y) + 0.42) for x, y in q], 0.7, solid="iron")


def build(k):
    materials(k)
    pedestal(k)
    with k.at(0, 0.1, TOP, scale=FIGURE), k.use("bronze"), k.nocollide():
        liberty(k)
    steps(k)
    side_group(k, -1, torch_bearer, 0.62)
    side_group(k, 1, dragon_fighter, 0.68)
    terrace(k)
    for s in (-1, 1):
        lamp_post(k, s * 11.4, -12.4, TERRACE, 5.0)
        with k.use("iron"):                                           # mast with six floodlights
            k.lathe([(0.11, STREET), (0.07, 6.2)], 6, s * 12.2, -6.0)
            if k.lod < 2:
                for z in (5.2, 5.8, 6.4):
                    k.box(1.5, 0.08, 0.08, s * 12.2, -6.0, z, bottom=True)
        if k.lod < 2:
            with k.use("lamp"):
                for z in (5.0, 5.6, 6.2):
                    for dx in (-0.6, 0.6):
                        k.box(0.34, 0.26, 0.3, s * 12.2 + dx, -5.85, z, bottom=True)
        k.flood(s * 12.2, -6.0, 6.5, 170, aim=(-s * 0.9, 0.44))
        k.flood(s * 6.5, -8.0, 33.0, 170, aim=(-s * 0.6, 0.8))        # the figure must be the brightest part; these two stand for the far floodlights that reach only her
    k.flood(0, -13, 19.0, 110, aim=(0, 1))


if __name__ == "__main__":
    save_weight()
    export("liberty_statue", build, E, N, FRONT, GROUND, replaces=[], cut=[list(HAND.buffer(-0.3).exterior.coords)], pads=[([(-19.5, 2.6), (17.5, 2.6), (17.5, 7.6), (-19.5, 7.6)], -0.03)],
           info={"name": "Szabadság-szobor", "name_en": "Liberty Statue", "year": "1947", "architect": "Zsigmond Kisfaludi Strobl"}, solid_level=0)
