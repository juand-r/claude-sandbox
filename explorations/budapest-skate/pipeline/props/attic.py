"""What stands on the roofs of Budapest, 29 kinds (descriptions and sizes: prop_kinds.py).      python props/attic.py [kind ...]

Origin on the surface of the roof under the middle of the thing; everything that stands upright goes on below it, so that it also fits a slope.  Seen at Corvin utca 5, Attila ut 2 and Vorosmarty ter 3
(photographs: docs/sources/street.md): long narrow stacks of weathered brick with a concrete slab, zinc round the foot, thin steel flues put into the old ones, walkways of perforated steel with a
handrail on one side, small rusty hatches.  A stack ends above the ridge, so on a slope it is a tall slender thing (Uri utca 6, Batthyany utca), its head often built anew in other bricks.  The flues end flush in the
slab or in short grey pipes of asbestos cement; rows of red clay pots belong to London, not to Budapest: no photograph in the list shows them.  New boilers have their flues of bright steel, some in towers of
steel rods, where a taller house was built next to the chimney (Baross utca).
  upright, -y looks down the slope    stacks, dormer, walkway
  lying in the slope (tilted copies)  window, hatch, ladder
  on a wall, back in the plane y = 0  air conditioner
"""
import math

from lamps import main

BRICK = dict(color="#8e786b", rough=0.95, pattern="brick", size=(0.27, 0.078), line=0.012, color2="#c9c3b8", strength=0.8, vary=0.27, tint=True)
RENDER = dict(color="#a29c93", rough=0.95, vary=0.20, tint=True)
WHITE = dict(color="#d3cfc6", rough=0.95, vary=0.12)
MORTAR = dict(color="#998e82", rough=0.95, vary=0.25, tint=True)    # what is left of old lime on raw bricks
CONCRETE = dict(color="#97938a", rough=0.95, vary=0.18)
NEW_BRICK = dict(color="#8b6c5b", rough=0.95, pattern="brick", size=(0.27, 0.078), line=0.012, color2="#c4bdb1", strength=0.8, vary=0.2)
CLAY = dict(color="#7d6154", rough=0.95, vary=0.2)
ETERNIT = dict(color="#8d8f8b", rough=0.95, vary=0.18)
STEEL = dict(color="#b4b9bc", rough=0.35, metal=0.7, vary=0.06)
ZINC = dict(color="#73797a", rough=0.7, metal=0.15, vary=0.15)
IRON = dict(color="#4b3c33", rough=0.8, metal=0.2, vary=0.2)        # paint long gone, rust that has turned brown
DARK = dict(color="#17140f", rough=1.0, vary=0.0)

OVER = 0.055                                                       # metres by which the slab of a stack stands out


# ---- parts of a stack: pots and flues stand on height z ----

def pot(k, x, y, z, s=1.0):
    """Clay pot."""
    with k.use("clay"):
        if k.lod:
            k.box(0.2 * s, 0.2 * s, 0.31 * s, x, y, z)
        else:
            k.lathe([(0.13 * s, 0), (0.105 * s, 0.05 * s), (0.10 * s, 0.24 * s), (0.125 * s, 0.26 * s), (0.125 * s, 0.32 * s), (0.09 * s, 0.32 * s), (0.085 * s, 0.2 * s)], 12, x, y, z)
    if not k.lod:
        with k.use("dark"):
            k.cylinder(0.088 * s, 0.012, x, y, z + 0.2 * s, n=12)


def pipe(k, x, y, z, h=0.42, r=0.085):
    """Short pipe of asbestos cement on an old flue."""
    with k.use("eternit"):
        k.box(2 * r, 2 * r, h, x, y, z) if k.lod else k.lathe([(r, 0), (r, h), (r * 0.8, h), (r * 0.8, h - 0.1)], 10, x, y, z)
    if not k.lod:
        with k.use("dark"):
            k.cylinder(r * 0.82, 0.01, x, y, z + h - 0.1, n=8)


def mouth(k, x, y, z):
    """Flue that ends flush with the slab, a rim of mortar round it."""
    if k.lod == 0:
        with k.use("slab"):
            k.frustum([(x - 0.15, y - 0.15), (x + 0.15, y - 0.15), (x + 0.15, y + 0.15), (x - 0.15, y + 0.15)], 0.07, 0.8, z=z)
    with k.use("dark"):
        s, h = (0.095, 0.073) if k.lod == 0 else (0.11, 0.035)
        k.flat([(x - s, y - s), (x + s, y - s), (x + s, y + s), (x - s, y + s)], z + h)


def flue(k, x, y, z, h, r=0.07, hat=True):
    """Tube of stainless steel that lines an old flue, most with a hat against the rain."""
    with k.use("steel"):
        if k.lod:
            k.box(r * 1.8, r * 1.8, h + (0.12 if hat else 0), x, y, z)
            return
        k.lathe([(r * 1.35, 0), (r * 1.35, 0.03), (r, 0.05), (r, h - 0.03), (r * 1.08, h - 0.03), (r * 1.08, h), (r * 0.85, h), (r * 0.85, h - 0.12)], 8, x, y, z)
        if hat:
            for a in (30, 150, 270):
                c, s = math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r
                k.beam((x + c, y + s, z + h - 0.04), (x + c * 1.3, y + s * 1.3, z + h + 0.1), 0.012, 0.004, caps=False)
            k.lathe([(0, h + 0.10), (r * 1.75, h + 0.085), (r * 1.75, h + 0.095), (0, h + 0.155)], 8, x, y, z)
    with k.use("dark"):
        k.cylinder(r * 0.86, 0.01, x, y, z + h - 0.12, n=8)


def rod(k, x, y, z, h=1.5):
    """Lightning rod."""
    if not k.lod:
        with k.use("iron"), k.nocollide():
            k.beam((x, y, z), (x, y, z + h), 0.016)


def bare(k, w, d, z, top, seed, mat="brick"):
    """The upper part of a rendered stack where the render has fallen off: bricks from a ragged line up to height `top`."""
    if k.lod == 2:
        return
    line = lambda x, s: z + (0.15 * math.sin(3.7 * x + seed + s) + 0.07 * math.sin(10.3 * x + 2.1 * seed + s) + 0.04 * math.sin(24.0 * x + s) if k.lod == 0 else 0.0)
    out = 0.004 if k.lod == 0 else 0.008
    with k.use(mat), k.nocollide():
        for turn, a, b in ((0, w, d), (90, d, w), (180, w, d), (270, d, w)):
            with k.at(0, 0, 0, yaw=turn):
                n = max(4, round(a * 9)) if k.lod == 0 else 1
                x = [-a / 2 - out + (a + 2 * out) * i / n for i in range(n + 1)]
                low = [line(u, turn) for u in x[:-1]] + [line(-b / 2 - out, (turn + 90) % 360)]          # meets the line of the next side at the corner
                q = [(x[0], -b / 2 - out, top)] + [(u, -b / 2 - out, v) for u, v in zip(x, low)] + [(x[-1], -b / 2 - out, top)]
                k.face(q, [(x, h) for x, _, h in q])


def patch(k, x0, x1, z0, z1, side, seed, mat="brick"):
    """Place where the render has fallen off and the bricks show, or where some of it is left on them; side: y of the wall that it lies on."""
    if k.lod:
        return
    n, out = 17, math.copysign(0.004, side)
    r = [0.74 + 0.15 * math.sin(2 * t + seed) + 0.11 * math.sin(3 * t + 2.3 * seed) + 0.09 * math.sin(5 * t + 4.1 * seed) + 0.07 * math.sin(8 * t + 1.7 * seed) for t in (2 * math.pi * i / n for i in range(n))]
    q = [((x0 + x1) / 2 + math.cos(2 * math.pi * i / n) * r[i] * (x1 - x0) / 2, side + out, (z0 + z1) / 2 + math.sin(2 * math.pi * i / n) * r[i] * (z1 - z0) / 2) for i in range(n)]
    with k.use(mat), k.nocollide():
        k.face(q if side < 0 else q[::-1], [(x, z) for x, _, z in (q if side < 0 else q[::-1])])


def remains(k, w, d, z0, z1, seed):
    """Scattered remains of old lime on the long sides of a brick stack; small and many, because the eye finds one large shape again on the next stack."""
    at = lambda i, a: 0.5 + 0.5 * math.sin(12.9 * i + 7.3 * seed + a)
    for i in range(10):
        x, z, s = (at(i, 0.0) - 0.5) * (w - 0.35), z0 + (z1 - z0) * at(i, 2.1) ** 1.5, 0.06 + 0.17 * at(i, 4.0) ** 2
        s = min(s, w / 2 - abs(x) - 0.02)
        if s > 0.04:
            patch(k, x - s, x + s, z - 0.7 * s, z + 0.7 * s, d / 2 if i % 2 else -d / 2, seed + i, "mortar")


def straps(k, w, d, z0, z1, n):
    """Angle irons at the corners and flat irons round a stack that would fall otherwise."""
    if k.lod:
        return
    with k.use("iron"), k.nocollide():
        for x in (-1, 1):
            for y in (-1, 1):
                k.box(0.06, 0.06, z1 - z0, x * (w / 2 - 0.02), y * (d / 2 - 0.02), z0)
        for i in range(n):
            k.box(w + 0.03, d + 0.03, 0.05, z=z0 + (z1 - z0) * (i + 0.5) / n, bottom=True)


def materials(k):
    for name, m in (("render", RENDER), ("brick", BRICK), ("slab", CONCRETE), ("clay", CLAY), ("eternit", ETERNIT), ("new", NEW_BRICK), ("white", WHITE), ("mortar", MORTAR), ("steel", STEEL), ("zinc", ZINC), ("iron", IRON), ("dark", DARK)):
        k.material(name, **m)


def shaft(k, w, d, h, wall, bury, foot=True, corbel=0, piers=0, head=0.0):
    """Stack of w x d with a slab whose upper side lies at height h.  corbel: courses of brick that stand out under the slab; piers: so many openings on each long side below the slab;
    head: height of a part at the top that was built anew in other bricks, a little wider than the rest."""
    if k.lod == 2:                                                 # ten triangles: this is what most of the thousands in sight are
        with k.use(wall):
            k.box(w, d, h + bury, z=-bury, top=False)
        with k.use("slab"):
            k.flat([(-w / 2 - 0.03, -d / 2 - 0.03), (w / 2 + 0.03, -d / 2 - 0.03), (w / 2 + 0.03, d / 2 + 0.03), (-w / 2 - 0.03, d / 2 + 0.03)], h)
        return
    slab = 0.085
    top = h - slab - (0.24 if piers else 0)                        # where the walls end
    with k.use(wall):
        k.box(w, d, top + bury, z=-bury, top=bool(piers))
        if k.lod == 0:
            for i in range(corbel):
                k.box(w + 0.05 * (i + 1), d + 0.05 * (i + 1), 0.078, z=top - 0.078 * (corbel - i), bottom=True)
        if head:
            with k.use("new"), k.nocollide():
                k.box(w + 0.03, d + 0.03, head, z=top - 0.078 * corbel - head, top=False)
        if piers:
            step = (w - 0.16) / piers
            with k.use("dark"):
                k.box(w - 0.12, d - 0.16, 0.24, z=top, top=False)
            with k.nocollide():                                    # the dark core is solid already
                for i in range(0, piers + 1, 1 if k.lod == 0 else 2):
                    k.box(0.16, d, 0.24, x=-w / 2 + 0.08 + i * step, z=top, top=False)
    with k.use("slab"):
        k.box(w + 2 * OVER + 0.04 * corbel, d + 2 * OVER + 0.04 * corbel, slab, z=h - slab, bottom=k.lod == 0)
        if k.lod == 0 and not piers:                               # a slope of mortar on the slab
            k.frustum([(-w / 2 + 0.03, -d / 2 + 0.03), (w / 2 - 0.03, -d / 2 + 0.03), (w / 2 - 0.03, d / 2 - 0.03), (-w / 2 + 0.03, d / 2 - 0.03)], 0.03, 0.93, z=h)
    if foot:
        with k.use("zinc"), k.nocollide():
            up = 0.17
            k.box(w + 0.03, d + 0.03, up + 0.6, z=-0.6, top=False)
            if k.lod == 0:
                k.sweep([(0.0, 0.0), (0.03, 0.0), (0.0, 0.03)], [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], closed=True, z=up)


def ledges(w, d, h, corbel=0):
    """Edges of the slab to slide along."""
    x, y = w / 2 + OVER + 0.02 * corbel, d / 2 + OVER + 0.02 * corbel
    return {"edges": [[[-x, -y, h], [x, -y, h], "ledge"], [[x, y, h], [-x, y, h], "ledge"]]}


# not solid: thin things, and what lies in the slope, because the collision world knows only copies that stand upright
THROUGH = {"roof_rail", "roof_flue", "roof_vent", "roof_window", "roof_hatch", "roof_ladder", "roof_aerial", "roof_dish", "roof_ac"}
STACKS = {}                                                        # kind -> (w, d, h, corbel)


def stack(w, d, h, corbel=0):
    def note(f):
        STACKS[f.__name__] = (w, d, h, corbel)
        return lambda k: f(k, w, d, h)
    return note


def named(f, name):
    """The kind under its name.  Every level of these models says itself what it leaves out, so the kit leaves out nothing."""
    def build(k):
        k.min = 0.0
        k.collide = name not in THROUGH
        f(k)
    build.__name__ = name
    return build


@stack(1.0, 0.56, 1.75)
def roof_stack_2(k, w, d, h):
    materials(k)
    shaft(k, w, d, h, "render", 0.8)
    bare(k, w, d, 1.15, h - 0.085, 1)
    if k.lod < 2:
        with k.nocollide():
            pot(k, -0.24, 0, h, 0.8)
            mouth(k, 0.24, 0, h)


@stack(1.75, 0.58, 1.95)
def roof_stack_4(k, w, d, h):
    materials(k)
    shaft(k, w, d, h, "render", 0.8)
    bare(k, w, d, 1.5, h - 0.085, 4)
    patch(k, -0.8, -0.1, 0.55, 1.15, -d / 2, 3)
    patch(k, 0.0, 0.7, 0.7, 1.3, d / 2, 4)
    if k.lod < 2:
        with k.nocollide():
            mouth(k, -0.63, 0, h)
            flue(k, -0.21, 0, h, 0.55)
            flue(k, 0.21, 0.02, h, 0.38)
            pipe(k, 0.63, 0, h)


@stack(2.6, 0.62, 1.85)
def roof_stack_6(k, w, d, h):
    """The smoke leaves at the sides below the slab; bricks with light piers, as at Vorosmarty ter 3."""
    materials(k)
    shaft(k, w, d, h, "brick", 0.8, piers=6)
    if k.lod < 2:
        remains(k, w, d, 0.35, 1.3, 6)
        rod(k, 1.1, 0, h, 1.6)


@stack(1.75, 0.64, 2.05, 2)
def roof_brick_4(k, w, d, h):
    materials(k)
    shaft(k, w, d, h, "brick", 0.8, corbel=2)
    remains(k, w, d, 0.35, 1.6, 2)
    if k.lod < 2:
        with k.nocollide():
            for i in range(3):
                mouth(k, -0.63 + 0.42 * i, 0, h)
            pipe(k, 0.63, 0, h, 0.5)
        rod(k, 0.84, 0.2, h, 1.4)


@stack(2.9, 0.66, 1.5)
def roof_brick_6(k, w, d, h):
    """The long stack of Attila ut 2."""
    materials(k)
    shaft(k, w, d, h, "brick", 0.8)
    if k.lod < 2:
        with k.nocollide():
            with k.use("iron"):
                k.cylinder(0.05, 0.4, -1.0, 0, h, n=8)
            mouth(k, -0.45, 0, h)
            flue(k, 0.3, 0, h, 0.32)
            flue(k, 0.85, 0.03, h, 0.5)
        if k.lod == 0:                                             # openings of the ventilation flues in the side
            with k.use("dark"), k.nocollide():
                for x in (-1.15, -0.75, 1.15):
                    for s in (-1, 1):
                        k.box(0.16, 0.01, 0.26, x, s * d / 2, h - 0.42)


@stack(2.4, 0.52, 1.95, 1)
def roof_cross(k, w, d, h):
    """Stands across the ridge at a fire wall: no zinc, mortar up the side; long steel flues in the old ones."""
    materials(k)
    shaft(k, w, d, h, "brick", 1.7, foot=False, corbel=1, head=0.45)
    if k.lod < 2:
        with k.nocollide():
            for x, r, t in ((-0.95, 0.07, 0.7), (-0.6, 0.07, 0.85), (-0.25, 0.06, 0.5), (0.95, 0.08, 1.15)):
                flue(k, x, 0, h, t, r)
            mouth(k, 0.3, 0, h)
            if k.lod == 0:                                         # bar that holds the tubes
                with k.use("iron"):
                    k.beam((-1.05, -0.08, h + 0.4), (-0.15, -0.08, h + 0.4), 0.03, 0.03)


@stack(0.62, 0.5, 1.35, 1)
def roof_chimney(k, w, d, h):
    materials(k)
    shaft(k, w, d, h, "brick", 0.8, corbel=1)
    if k.lod < 2:
        with k.nocollide():
            mouth(k, -0.12, 0, h)
            flue(k, 0.16, 0, h, 0.25, 0.055)


@stack(0.60, 0.56, 3.2, 1)
def roof_tall_1(k, w, d, h):
    """One slender flue that has to reach above the ridge, held by irons (Uri utca 6)."""
    materials(k)
    shaft(k, w, d, h, "brick", 0.8, corbel=1, head=0.4)
    straps(k, w, d, 0.4, 2.6, 4)
    if k.lod < 2:
        with k.nocollide():
            pipe(k, 0, 0, h, 0.3, 0.1)


@stack(1.15, 0.60, 3.05, 2)
def roof_tall_2(k, w, d, h):
    """Bricks, their lower half under old mortar (Batthyany utca)."""
    materials(k)
    shaft(k, w, d, h, "render", 0.8, corbel=2, head=0.55)
    bare(k, w, d, 1.35, h - 0.085 - 0.156, 7)
    if k.lod < 2:
        with k.nocollide():
            mouth(k, -0.27, 0, h)
            mouth(k, 0.27, 0, h)


@stack(1.95, 0.64, 2.9, 2)
def roof_tall_4(k, w, d, h):
    materials(k)
    shaft(k, w, d, h, "brick", 0.8, corbel=2, head=0.5)
    remains(k, w, d, 0.4, 2.0, 5)
    if k.lod < 2:
        with k.nocollide():
            for i in range(3):
                mouth(k, -0.69 + 0.46 * i, 0, h)
            flue(k, 0.69, 0, h, 0.6)
        rod(k, -0.93, 0.2, h, 1.3)


@stack(2.1, 0.64, 1.5, 1)
def roof_flues(k, w, d, h):
    """Five bright tubes two metres high on an old stack (Regiposta utca 7)."""
    materials(k)
    shaft(k, w, d, h, "brick", 0.8, corbel=1, head=0.2)
    tubes = ((-0.8, 1.95), (-0.48, 1.9), (-0.16, 1.9), (0.45, 1.85), (0.77, 1.9))
    with k.nocollide():
        if k.lod == 2:
            with k.use("steel"):
                k.box(0.5, 0.12, 1.92, -0.48, 0, h, top=False)     # three thin tubes and the gaps between them
                k.box(0.3, 0.12, 1.88, 0.61, 0, h, top=False)
            return
        for i, (x, t) in enumerate(tubes):
            flue(k, x, 0, h, t, 0.085, hat=i % 2 == 0)
        with k.use("iron"):
            k.beam((-0.95, 0.1, h + 0.95), (0.92, 0.1, h + 0.95), 0.03, 0.03)
            for x in (-0.95, 0.15) if k.lod == 0 else ():
                k.beam((x, 0.1, h), (x, 0.1, h + 0.95), 0.03, 0.03)


@stack(1.25, 1.0, 1.95)
def roof_baroque(k, w, d, h):
    """White stack of the old houses in the Castle, its head wider than the shaft and carried by small brackets (Uri utca 24)."""
    materials(k)
    a, b, z0, z1 = w - 0.36, d - 0.36, h - 0.80, h - 0.42         # shaft; where the head begins to grow and where it has its full width
    ring = lambda x, y: [(-x / 2, -y / 2), (x / 2, -y / 2), (x / 2, y / 2), (-x / 2, y / 2)]
    with k.use("white"):
        k.box(a, b, z0 + 0.8, z=-0.8, top=False)
        k.box(w, d, h - 0.07 - z1, z=z1, top=False, bottom=k.lod < 2)
        if k.lod:
            k.frustum(ring(a, b), z1 - z0, w / a, z=z0)
        else:
            k.box(a + 0.08, b + 0.08, 0.06, z=z0 - 0.35, bottom=True)
            k.box(a + 0.10, b + 0.10, z1 - z0, z=z0, bottom=True)
            for turn, u, v in ((0, w, d), (90, d, w), (180, w, d), (270, d, w)):
                n = 5 if u == w else 4
                with k.at(0, 0, 0, yaw=turn):
                    for i in range(n):                             # the brackets
                        x = (i - (n - 1) / 2) * (u - 0.14) / (n - 1)
                        k.box(0.12, 0.13, 0.24, x, -v / 2 + 0.07, z1 - 0.24, bottom=True)
    with k.use("slab"):
        k.box(w + 2 * OVER, d + 2 * OVER, 0.07, z=h - 0.07, bottom=k.lod < 2)
    if k.lod < 2:
        with k.use("zinc"), k.nocollide():
            k.box(a + 0.03, b + 0.03, 0.9, z=-0.6, top=False)
        with k.nocollide():
            for x in (-0.25, 0.25):
                mouth(k, x, 0, h)


TOWER = 6.2                                                        # metres that the tubes of a tower rise above its stack


@stack(1.7, 0.62, 1.1)
def roof_tower(k, w, d, h):
    """Flues in a tower of steel rods, because the house next door is taller (Baross utca)."""
    materials(k)
    shaft(k, w, d, h, "brick", 0.8)
    a, b, r = 0.62, 0.2, 0.075
    with k.nocollide():
        if k.lod == 2:
            with k.use("steel"):
                for x in (-0.48, 0.0, 0.48):
                    k.box(0.22, 0.16, TOWER, x, 0, h, top=False)
            return
        for i in range(4):
            flue(k, -0.48 + 0.32 * i, 0, h, TOWER + (0.12 if i % 2 else 0.0), r)
        with k.use("zinc"):
            n = 6 if k.lod == 0 else 3
            for x in (-a, a):
                for y in (-b, b):
                    k.beam((x, y, h), (x, y, h + TOWER - 0.4), 0.04, caps=False)
            for i in range(n + 1):
                z = h + 0.25 + (TOWER - 0.9) * i / n
                for y in (-b, b):
                    k.beam((-a, y, z), (a, y, z), 0.03, caps=False)
                    if i < n and k.lod == 0:
                        s = 1 if i % 2 else -1
                        k.beam((-a * s, y, z), (a * s, y, z + (TOWER - 0.9) / n), 0.024, caps=False)
                if k.lod == 0:
                    for x in (-a, a):
                        k.beam((x, -b, z), (x, b, z), 0.03, caps=False)


# ---- pipes ----

def roof_flue(k):
    """Flue of a boiler, straight through the roof."""
    k.material("steel", **STEEL)
    k.material("zinc", **ZINC)
    k.material("dark", **DARK)
    h, r = 1.75, 0.1
    if k.lod == 2:
        with k.use("steel"):
            k.box(0.2, 0.2, h + 0.5, z=-0.5)
        return
    with k.use("steel"):
        k.lathe([(r, -0.5), (r, h - 0.35), (r + 0.012, h - 0.35), (r + 0.012, h - 0.28), (r, h - 0.28), (r, h)] if not k.lod else [(r, -0.5), (r, h)], 12)
        k.lathe([(0, h + 0.10), (0.18, h + 0.08), (0.18, h + 0.095), (0, h + 0.19)] if not k.lod else [(0.17, h + 0.03), (0, h + 0.19)], 12)
        if not k.lod:
            for a in range(3):
                c, s = math.cos(a * 2.094) * r, math.sin(a * 2.094) * r
                k.beam((c, s, h - 0.06), (c * 1.4, s * 1.4, h + 0.09), 0.02, 0.005, caps=False)
            for x in (-0.55, 0.55):                                # two stays
                k.beam((0, 0, 1.05), (x, -0.5, -0.3), 0.018)
    if not k.lod:
        with k.use("zinc"):
            k.lathe([(0.3, -0.35), (0.11, 0.18), (0.10, 0.2)], 12)
        with k.use("dark"):
            k.cylinder(r * 0.95, 0.01, z=h - 0.005, n=12)


def roof_vent(k):
    """Vent pipe of the drains."""
    k.material("zinc", **ZINC)
    h, r = 0.55, 0.06
    if k.lod == 2:
        with k.use("zinc"):
            k.box(0.14, 0.14, h + 0.3, z=-0.2)
        return
    with k.use("zinc"):
        k.lathe([(0.24, -0.25), (r + 0.01, 0.1), (r, 0.12), (r, h)] if not k.lod else [(0.2, -0.2), (r, 0.12), (r, h)], 10)
        k.lathe([(r * 1.9, h - 0.05), (r * 1.95, h - 0.02), (r * 1.5, h + 0.06), (0, h + 0.09)] if not k.lod else [(r * 1.9, h - 0.03), (0, h + 0.09)], 10)


# ---- openings ----

def sheet(k, w, l, z, y=0.0):
    k.box(w, l, 0.05 + z, 0, y, -0.05)


def roof_window(k):
    """Window of a loft, 0.94 x 1.40, lies in the slope."""
    k.material("frame", "#3e4246", rough=0.5, metal=0.2, vary=0.04)
    k.material("glass", "#2a3238", rough=0.06, kind="window", pattern="panes", size=(2.0, 3.0), color2="#3e4246", line=0.02, lit=0.42)
    w, l = 0.94, 1.40
    with k.use("frame"):
        if k.lod == 2:
            k.box(w, l, 0.13, z=-0.05, top=False)
        elif k.lod == 1:
            k.box(w, l, 0.13, z=-0.05)
            k.box(w + 0.24, l + 0.3, 0.065, 0, -0.03, -0.05)
        else:
            sheet(k, w + 0.24, l + 0.3, 0.015, -0.03)
            t = 0.075
            for x in (-1, 1):
                k.box(t, l, 0.14, x * (w - t) / 2, 0, -0.05)
            for y in (-1, 1):
                k.box(w - 2 * t, t, 0.14, 0, y * (l - t) / 2, -0.05)
            k.box(w + 0.03, 0.13, 0.12, 0, l / 2, 0)
    with k.use("glass"):
        q, z = ((w - 0.13) / 2, (l - 0.13) / 2) if k.lod < 2 else (w / 2, l / 2), (0.065, 0.095, 0.08)[k.lod]
        k.mesh([(-q[0], -q[1], z), (q[0], -q[1], z), (q[0], q[1], z), (-q[0], q[1], z)], [[0, 1, 2], [0, 2, 3]], uv=[(-q[0], -q[1]), (q[0], -q[1]), (q[0], q[1]), (-q[0], q[1])], aux=0.0)


def roof_hatch(k):
    """Way out for the chimney sweep: a rusty lid in a frame of zinc, half open; lies in the slope."""
    k.material("zinc", **ZINC)
    k.material("rust", "#6d4431", rough=0.9, vary=0.35)
    k.material("dark", **DARK)
    w, l = 0.62, 0.72
    if k.lod == 2:
        with k.use("rust"):
            k.box(w, l, 0.17, z=-0.05)
        return
    if k.lod == 1:
        with k.use("zinc"):
            k.box(w + 0.26, l + 0.3, 0.07, 0, -0.02, -0.05)
        with k.use("rust"):
            k.box(w + 0.05, l + 0.07, 0.15, 0, 0, -0.03)
        return
    with k.use("zinc"):
        sheet(k, w + 0.26, l + 0.3, 0.012, -0.02)
        for x in (-1, 1):
            k.box(0.03, l, 0.15, x * w / 2, 0, -0.05)
        for y in (-1, 1):
            k.box(w, 0.03, 0.15, 0, y * l / 2, -0.05)
    with k.use("dark"):
        k.box(w - 0.04, l - 0.04, 0.02, z=0.03)
    with k.use("rust"), k.at(0, l / 2 + 0.02, 0.105, pitch=-9):
        k.box(w + 0.05, l + 0.07, 0.02, 0, -l / 2 - 0.02, 0, bottom=True)
        k.box(w + 0.05, 0.015, 0.05, 0, -l - 0.05, -0.04, bottom=True)


def roof_dormer(k):
    """Dormer of a loft: sheet metal, a gable, a window of two sashes.  The front stands on the slope, the body runs 3.4 m back into it."""
    k.material("tin", "#8b8f8f", rough=0.6, metal=0.25, pattern="seams", size=(0.55, 2.0), line=0.02, vary=0.10, tint=True)
    k.material("face", "#b7ae9c", rough=0.9, vary=0.12)
    k.material("frame", "#6b5544", rough=0.6, vary=0.08)
    k.material("glass", "#2a3035", rough=0.06, kind="window", pattern="panes", size=(0.48, 0.60), color2="#6b5544", line=0.07, lit=0.42)
    w, h, top, back = 0.78, 1.45, 1.92, 3.4                        # half the width, height of the eaves and of the ridge
    with k.use("tin"):
        for s in (-1, 1):                                          # cheeks
            q = [(s * w, 0, -0.7), (s * w, back, -0.7), (s * w, back, h), (s * w, 0, h)]
            k.face(q if s > 0 else q[::-1])
        o, f, e = 0.14, -0.2, 0.05                                 # roof with an overhang
        for s in (-1, 1):
            q = [(s * (w + o), f, h - 0.08), (s * (w + o), back, h - 0.08), (0, back, top), (0, f, top)]
            k.face(q if s > 0 else q[::-1])
            if not k.lod:
                k.face([(x, y, z - e) for x, y, z in (q[::-1] if s > 0 else q)])
                a, b = (s * (w + o), f, h - 0.08), (0, f, top)
                q = [(a[0], f, a[2] - e), (b[0], f, b[2] - e), b, a]
                k.face(q if s < 0 else q[::-1])
                q = [(a[0], f, a[2] - e), (a[0], back, a[2] - e), (a[0], back, a[2]), a]
                k.face(q if s > 0 else q[::-1])
    with k.use("face"):
        k.face([(-w, 0, -0.7), (w, 0, -0.7), (w, 0, h), (0, 0, top - 0.03), (-w, 0, h)])
    a, b, z0, z1 = 0.48, 0.0, 0.22, 1.42
    if not k.lod:
        with k.use("frame"):
            for s in (-1, 1):
                k.box(0.08, 0.09, z1 - z0 + 0.1, s * (a + 0.02), -0.02, z0 - 0.05)
            k.box(2 * a + 0.12, 0.09, 0.08, 0, -0.02, z1 - 0.02, bottom=True)
        with k.use("tin"):
            k.box(2 * a + 0.2, 0.18, 0.04, 0, -0.06, z0 - 0.05, bottom=True)
    y = -0.012
    with k.use("glass"):
        k.mesh([(-a, y, z0), (a, y, z0), (a, y, z1), (-a, y, z1)], [[0, 1, 2], [0, 2, 3]], uv=[(-a, 0.3), (a, 0.3), (a, 1.5), (-a, 1.5)], aux=0.3)


# ---- aerials ----

def yagi(k, z, length, n, way=0, first=0.75):
    """Television aerial: a boom with bars across it, looks to -y; way: turns it."""
    with k.at(0, 0, z, yaw=way):
        k.beam((0, 0.3, 0), (0, -length, 0), 0.022, caps=not k.lod)
        for i in range(n):
            t = i / (n - 1)
            half = (first * (1 - t) + 0.25 * t) / 2
            y = 0.25 - (length + 0.2) * t
            k.beam((-half, y, 0.012), (half, y, 0.012), 0.013 if not k.lod else 0.02, caps=not k.lod)


def roof_aerial(k):
    """Old television aerials on one pole; nobody has taken them down."""
    k.material("steel", "#8a8f91", rough=0.5, metal=0.5, vary=0.15)
    k.material("iron", **IRON)
    h = 3.1
    with k.nocollide():
        with k.use("iron"):
            k.beam((0, 0, -0.4), (0, 0, h), 0.045 if k.lod else 0.04, caps=not k.lod)
        with k.use("steel"):
            if k.lod == 2:
                k.beam((0, 0.2, h - 0.12), (0, -1.1, h - 0.12), 0.05, caps=False)
                k.beam((-0.35, 0.1, h - 0.12), (0.35, 0.1, h - 0.12), 0.05, caps=False)
                return
            yagi(k, h - 0.12, 1.25, 11 if not k.lod else 3)
            yagi(k, h - 0.75, 0.75, 5 if not k.lod else 2, 25, 1.35)
            if not k.lod:
                k.box(0.10, 0.06, 0.14, 0, 0.05, h - 1.2, bottom=True)


def roof_dish(k):
    """Satellite dish 0.85 on a pole.  The satellites of Hungary stand in the south, about 35 degrees high."""
    k.material("dish", "#b9bab5", rough=0.6, vary=0.10, tint=True)
    k.material("iron", "#6f7476", rough=0.6, metal=0.4, vary=0.1)
    k.material("dark", "#33363a", rough=0.7)
    r, z = 0.43, 0.95
    with k.nocollide():
        with k.use("iron"):
            k.beam((0, 0.06, -0.4), (0, 0.06, z), 0.05)
        with k.at(0, 0, z, pitch=-25):                               # offset dish: it looks lower than it receives
            with k.at(0, 0, 0, pitch=90):                          # its axis to -y
                pr = [(0, 0), (0.45 * r, 0.025), (0.8 * r, 0.075), (r, 0.12)]
                with k.use("dish"):
                    if k.lod == 2:
                        k.lathe([(0, 0.05), (r, 0.10), (0, 0.06)], 17)
                    else:
                        k.lathe(pr + [(r, 0.135)] + [(a, b + 0.012) for a, b in pr[2::-1]] if not k.lod else [(0, 0.0), (0.7 * r, 0.05), (r, 0.12), (0, 0.02)], 20 if not k.lod else 9)
            if k.lod < 2:
                with k.use("iron"):
                    k.beam((0, -0.06, -r * 0.95), (0, -0.52, -0.12), 0.022)
                with k.use("dark"):
                    k.box(0.07, 0.12, 0.07, 0, -0.55, -0.13, bottom=True)


# ---- ways of the chimney sweep ----

WALK, DECK = 3.0, 0.42                                             # length of a piece, height of its boards above the roof


def roof_walkway(k):
    """Three metres of the way along the ridge: perforated steel 0.36 wide on bent bars, handrail on the side that looks down."""
    k.material("deck", "#4a3f38", rough=0.75, metal=0.2, pattern="paving", size=(0.05, 0.05), line=0.012, color2="#241d19", vary=0.12)
    k.material("iron", **IRON)
    w, rail = 0.36, DECK + 1.0
    with k.use("deck"):
        k.box(WALK, w, 0.045, 0, 0, DECK - 0.045, bottom=k.lod < 2)
    if k.lod == 2:
        return
    y = -w / 2 - 0.03
    with k.use("iron"), k.nocollide():
        for x in (-0.95, 0.95):
            r = 0.028 if not k.lod else 0.04
            k.beam((x, y, -0.6), (x, y, rail), r, caps=False)
            k.beam((x, w / 2, -0.35), (x, w / 2, DECK - 0.05), r, caps=False)
            if not k.lod:
                k.beam((x, y, DECK - 0.06), (x, w / 2, DECK - 0.06), 0.03)
        k.beam((-WALK / 2, y, rail), (WALK / 2, y, rail), 0.032 if not k.lod else 0.042, caps=not k.lod)


def roof_ladder(k):
    """Ladder of three metres that lies in the slope."""
    k.material("iron", **IRON)
    l, w, z = 3.0, 0.38, 0.12
    with k.use("iron"), k.nocollide():
        if k.lod == 2:
            for s in (-1, 1):
                k.box(0.05, l, 0.05, s * w / 2, 0, z - 0.05)
            return
        for s in (-1, 1):
            k.beam((s * w / 2, -l / 2, z), (s * w / 2, l / 2, z), 0.035, caps=not k.lod)
        n = 11 if not k.lod else 8
        for i in range(n):
            y = -l / 2 + (i + 0.5) * l / n
            k.beam((-w / 2, y, z), (w / 2, y, z), 0.022 if not k.lod else 0.035, caps=False)
        if not k.lod:
            for y in (-1.1, 1.1):
                for s in (-1, 1):
                    k.beam((s * w / 2, y, z), (s * w / 2, y, -0.05), 0.03, caps=False)


RAIL, RAIL_H = 3.0, 1.05                                           # length and height of a piece of the railing


def roof_rail(k):
    """Three metres of the railing round a flat roof: painted steel tubes, two rails and a flat iron at the foot; the outer side looks to -y."""
    k.material("steel", "#7f8583", rough=0.55, metal=0.25, vary=0.12, tint=True)
    with k.use("steel"), k.nocollide():
        k.beam((-RAIL / 2, 0, RAIL_H), (RAIL / 2, 0, RAIL_H), (0.045, 0.055, 0.07)[k.lod], caps=False)
        if k.lod == 2:
            k.beam((0, 0, 0), (0, 0, RAIL_H), 0.06, caps=False)
            return
        for z in (0.38, 0.72):
            k.beam((-RAIL / 2, 0, z), (RAIL / 2, 0, z), 0.025 if not k.lod else 0.035, caps=False)
        for x in (-0.75, 0.75):
            k.beam((x, 0, -0.05), (x, 0, RAIL_H), 0.04 if not k.lod else 0.05, caps=False)
            if not k.lod:
                k.beam((x, 0, 0.55), (x, 0.42, 0.0), 0.025, caps=False)
                k.box(0.14, 0.14, 0.02, x, 0, 0)


# ---- flat roofs ----

def roof_vent_block(k):
    """Head of the ventilation shaft of a block of flats: concrete, louvres on all sides, a slab on top."""
    k.material("concrete", "#a5a196", rough=0.95, vary=0.18, tint=True)
    k.material("slab", **CONCRETE)
    k.material("dark", "#24221f", rough=1.0)
    w, d, h = 1.6, 0.95, 1.15
    with k.use("concrete"):
        k.box(w, d, h - 0.1 + 0.2, z=-0.2, top=False)
    with k.use("slab"):
        k.box(w + 0.24, d + 0.24, 0.1, z=h - 0.1, bottom=k.lod < 2)
    if k.lod == 2:
        return
    with k.nocollide():
        for turn, a, b in ((0, w, d), (180, w, d), (90, d, w), (270, d, w)):
            with k.at(0, 0, 0, yaw=turn):
                n = 3 if a > 1.2 else 2
                for i in range(n):
                    x, s = (i - (n - 1) / 2) * a / n, a / n - 0.14
                    with k.use("dark"):
                        k.box(s, 0.012, 0.42, x, -b / 2, 0.52)
                    if not k.lod:
                        with k.use("concrete"):
                            for j in range(3):
                                with k.at(x, -b / 2 - 0.02, 0.59 + 0.13 * j, pitch=-35):
                                    k.box(s, 0.10, 0.015, bottom=True)


def roof_fan(k):
    """Fan of a kitchen or a stair well: a mushroom of aluminium on a kerb."""
    k.material("zinc", "#a3a8aa", rough=0.5, metal=0.4, vary=0.10)
    k.material("base", "#6c6a66", rough=0.95, vary=0.15)
    k.material("dark", **DARK)
    if k.lod == 2:
        with k.use("base"):
            k.box(0.6, 0.6, 0.45, z=-0.1, top=False)
        with k.use("zinc"):
            k.box(0.85, 0.85, 0.3, z=0.35)
        return
    with k.use("base"):
        k.box(0.72, 0.72, 0.45, z=-0.15)
    with k.use("dark"):
        k.cylinder(0.3, 0.16, z=0.3, n=14)
    with k.use("zinc"):
        k.lathe([(0.34, 0.36), (0.46, 0.37), (0.47, 0.5), (0.43, 0.6), (0.26, 0.68), (0.25, 0.74), (0, 0.75)] if not k.lod else [(0.3, 0.38), (0.47, 0.38), (0.45, 0.58), (0.25, 0.7), (0, 0.74)], 20)


LIFT = (3.3, 4.6, 2.75)


def roof_lift_house(k):
    """Room above the lift and the stairs of a block of flats, steel door, vents and a ladder; the door looks to -y."""
    k.material("wall", "#b4aea2", rough=0.95, vary=0.14, tint=True)
    k.material("roof", "#4b4b4b", rough=0.95, vary=0.15)
    k.material("trim", "#8f9496", rough=0.5, metal=0.3)
    k.material("door", "#6a7277", rough=0.6, vary=0.08)
    k.material("dark", **DARK)
    k.material("iron", **IRON)
    w, d, h = LIFT
    with k.use("wall"):
        k.box(w, d, h + 0.3, z=-0.3, top=False)
    if k.lod == 2:
        with k.use("roof"):
            k.flat([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], h)
        return
    with k.use("roof"):
        k.flat([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], h)
    with k.use("trim"):                                            # edge of sheet metal
        p = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
        k.sweep([(0, -0.14), (0.05, -0.14), (0.05, 0.03), (-0.06, 0.03), (-0.06, 0.0)] if not k.lod else [(0, -0.14), (0.05, -0.14), (0.05, 0.0), (0, 0.0)], p, closed=True, z=h)
    with k.nocollide():
        with k.use("door"):
            k.box(0.92, 0.05, 2.0, 0.6, -d / 2, 0.1)
        with k.use("trim"):
            if not k.lod:
                for x in (0.12, 1.08):
                    k.box(0.05, 0.08, 2.06, x, -d / 2, 0.1)
                k.box(1.01, 0.08, 0.05, 0.6, -d / 2, 2.1, bottom=True)
                k.box(0.03, 0.12, 0.12, 0.95, -d / 2, 1.05, bottom=True)
        with k.use("dark"):
            for s in (-1, 1):
                k.box(0.02, 0.9, 0.5, s * w / 2, 0.8, 1.75)
        if not k.lod:
            with k.use("trim"):
                for s in (-1, 1):
                    for j in range(5):
                        with k.at(s * w / 2, 0.8, 1.79 + 0.1 * j, yaw=90 * s, pitch=-35):
                            k.box(0.92, 0.09, 0.012, bottom=True)
        with k.use("iron"):                                        # ladder at the back
            for x in (-0.2, 0.2):
                k.beam((x - 0.8, d / 2 + 0.12, 0.2), (x - 0.8, d / 2 + 0.12, h + 0.7), 0.035)
            for j in range(9 if not k.lod else 0):
                k.beam((-1.0, d / 2 + 0.12, 0.35 + 0.29 * j), (-0.6, d / 2 + 0.12, 0.35 + 0.29 * j), 0.02, caps=False)
        with k.use("trim"):                                        # vent on the roof
            k.box(0.6, 0.6, 0.35, -0.7, 1.2, h)
            if not k.lod:
                k.cylinder(0.05, 0.6, 0.9, 1.6, h, n=8)
    rod(k, w / 2 - 0.15, -d / 2 + 0.15, h, 1.8)


CHILLER = (2.4, 1.1, 1.45)


def roof_chiller(k):
    """Air conditioning of an office house: a cabinet with fins on both sides and two fans on top."""
    k.material("case", "#b3b4ae", rough=0.5, metal=0.1, vary=0.06, tint=True)
    k.material("fins", "#6d7274", rough=0.6, metal=0.4, pattern="corrugated", size=(0.035, 1.0), vary=0.06)
    k.material("dark", "#26282a", rough=0.8)
    k.material("iron", "#6f7476", rough=0.6, metal=0.4)
    w, d, h = CHILLER
    if k.lod == 2:
        with k.use("case"):
            k.box(w, d, h + 0.1, z=-0.1)
        return
    with k.use("iron"):
        for y in (-0.4, 0.4):
            k.box(w + 0.2, 0.1, 0.22, 0, y, -0.1)
    with k.use("case"):
        k.box(w, d, h - 0.12, z=0.12, bottom=True)
    with k.nocollide():
        with k.use("fins"):
            for s in (-1, 1):
                for x in (-0.6, 0.6):
                    k.box(1.05, 0.02, h - 0.5, x, s * d / 2, 0.3)
        for x in (-0.6, 0.6):
            with k.use("dark"):
                k.cylinder(0.42, 0.03, x, 0, h - 0.005, n=20)
            if not k.lod:
                with k.use("iron"):
                    k.lathe([(0.47, 0), (0.47, 0.09), (0.42, 0.09), (0.42, 0.03)], 20, x, 0, h)
                    for a in range(4):
                        c, s = math.cos(a * math.pi / 4) * 0.42, math.sin(a * math.pi / 4) * 0.42
                        k.beam((x - c, -s, h + 0.075), (x + c, s, h + 0.075), 0.012, caps=False)
                    k.cylinder(0.12, 0.05, x, 0, h + 0.04, n=10)


def roof_ac(k):
    """Outdoor unit of an air conditioner on two brackets at a wall."""
    k.material("case", "#c6c5bc", rough=0.6, vary=0.08)
    k.material("dark", "#3a3c3e", rough=0.7)
    k.material("iron", "#b0b1ac", rough=0.6, metal=0.2)
    w, d, h, y = 0.82, 0.3, 0.58, -0.24
    with k.nocollide():
        with k.use("case"):
            k.box(w, d, h, 0, y, 0.02, bottom=True)
        if k.lod == 2:
            return
        with k.use("dark"):
            with k.at(-0.1, y - d / 2, 0.31, pitch=90):
                k.cylinder(0.225, 0.006, n=16)
        with k.use("iron"):
            for x in (-0.28, 0.28):
                k.beam((x, 0, 0), (x, y - d / 2, 0), 0.035)
                if not k.lod:
                    k.beam((x, 0, -0.26), (x, y - 0.08, -0.01), 0.025)
            if not k.lod:
                with k.at(-0.1, y - d / 2 - 0.012, 0.31, pitch=90):
                    k.lathe([(0.25, -0.004), (0.25, 0.012), (0.225, 0.012), (0.225, 0.0)], 16)
                for i in range(7):
                    z = 0.31 + (i - 3) * 0.066
                    r = math.sqrt(max(0.225 ** 2 - (z - 0.31) ** 2, 0))
                    k.beam((-0.1 - r, y - d / 2 - 0.014, z), (-0.1 + r, y - d / 2 - 0.014, z), 0.009, caps=False)
        if not k.lod:
            with k.use("case"):
                k.tube([(0.3, -0.06, 0.2), (0.36, -0.05, 0.12), (0.37, -0.03, -0.4), (0.37, 0.05, -0.5)], 0.028, 6)


def roof_antennas(k):
    """Mast of the mobile telephone networks with three panels, on a frame weighed down with slabs."""
    k.material("steel", "#9a9fa1", rough=0.5, metal=0.4, vary=0.06)
    k.material("panel", "#c2c3be", rough=0.5, vary=0.04)
    k.material("slab", **CONCRETE)
    k.material("dark", "#303336", rough=0.7)
    h = 4.6
    if k.lod == 2:
        with k.use("steel"):
            k.box(0.12, 0.12, h + 0.2, z=-0.2)
        with k.use("panel"):
            for a in k.ring(3, 0.3, start=-90):
                k.box(0.3, 0.14, 1.9, z=h - 2.0)
        return
    with k.use("steel"):
        k.cylinder(0.055, h + 0.2, z=-0.2, n=10)
        with k.nocollide():
            for a in k.ring(3, 0.0, start=-90):
                k.beam((0, 0, 0.06), (0, -1.0, 0.06), 0.08)
                k.beam((0, -0.95, 0.08), (0, -0.04, 1.6), 0.045)
                for z in (h - 1.75, h - 0.45):
                    k.beam((0, 0, z), (0, -0.28, z), 0.05)
    with k.use("slab"):
        for a in k.ring(3, 0.9, start=-90):
            k.box(0.5, 0.4, 0.16, 0, 0, 0.02)
    with k.nocollide():
        for a in k.ring(3, 0.34, start=-90):
            with k.use("panel"):
                k.box(0.29, 0.13, 1.95, 0, 0, h - 2.05, bottom=True)
            if not k.lod:
                with k.use("dark"):
                    for x in (-0.07, 0.07):
                        k.tube([(x, 0, h - 2.05), (x, 0.08, h - 2.3), (x, 0.26, h - 2.6)], 0.016, 5)
        with k.use("panel"):
            k.box(0.38, 0.22, 0.5, 0, 0.15, 1.7, bottom=True)


KINDS = [named(globals()[n], n) for n in (*STACKS, "roof_rail", "roof_flue", "roof_vent", "roof_window", "roof_hatch", "roof_dormer", "roof_aerial", "roof_dish", "roof_walkway", "roof_ladder", "roof_vent_block", "roof_fan",
                                          "roof_lift_house", "roof_chiller", "roof_ac", "roof_antennas")]


def top_edges(w, d, h, kind="ledge"):
    """The four upper edges of a box."""
    p = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    return {"edges": [[[*a, h], [*b, h], kind] for a, b in zip(p, p[1:] + p[:1])]}


INFOS = {n: ledges(*v) for n, v in STACKS.items()} | {
    "roof_rail": {"edges": [[[-RAIL / 2, 0, RAIL_H + 0.02], [RAIL / 2, 0, RAIL_H + 0.02], "rail"]]},
    "roof_walkway": {"edges": [[[-WALK / 2, -0.18, DECK], [WALK / 2, -0.18, DECK], "ledge"], [[WALK / 2, 0.18, DECK], [-WALK / 2, 0.18, DECK], "ledge"], [[-WALK / 2, -0.21, DECK + 1.016], [WALK / 2, -0.21, DECK + 1.016], "rail"]]},
    "roof_vent_block": top_edges(1.84, 1.19, 1.15), "roof_lift_house": top_edges(LIFT[0] + 0.1, LIFT[1] + 0.1, LIFT[2]), "roof_chiller": top_edges(*CHILLER)}

for n, (w, d, h, _) in STACKS.items():                             # the levels of detail go by the size of the bricks: lightning rods and tubes would keep the fine model on far too long
    INFOS[n]["detail"] = 5.0 if n == "roof_tower" else round(math.hypot(w, d, h + 0.8), 2)

if __name__ == "__main__":
    main(KINDS, INFOS, refine=False)
