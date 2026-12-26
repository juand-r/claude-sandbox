"""Models of the panels from which web/src/world/lines.js puts together fences, walls, railings, steps and tracks -> web/data/lines/library.bin

A line of the map is cut into panels.  A panel is a model of the kit in this frame: x along the line from the post at x = 0, y across it (-y is the right-hand side), z up, z = 0 the
ground.  The shader fits it between two points:
  - it is `pitch * pitches` long; the shader keeps whole pitches and squeezes what lies beyond into the next post, so bars never get cut or stretched by more than some percent;
  - height and width are scaled by the numbers of the line, the slope of the ground shears it, but everything up to x = `post` stays upright;
  - the ends are cut at half the angle to the next panel, so that walls and rails meet in corners.
`stretch` panels (gates, chains, barriers) are scaled to the length instead.

Two levels: 0 with real bars, 1 a few faces with the pattern "lattice" as a veil.

    python lines_panels.py              writes the library
    python lines_panels.py <kind> out.png [level]      quick picture of one panel
"""
import math
import os
import sys

import numpy as np

import common
import container
from kit import kit as K

UNIT = 0.002                                                       # metres of a unit of the corners: up to 65 m, long enough for a landing of stairs
LEAF, WIRE, IVY = 2.0, 3.0, 4.0                                    # `lit` of a solid material: special surfaces of lines.js
LONG = 1.15                                                        # a panel may be this much longer than its nominal length

# What a line can be painted with; lines.js multiplies the white materials by it.  Colours measured on photographs, sRGB.
TINTS = {"none": "#ffffff", "green": "#2f4a3a", "black": "#26292a", "grey": "#7f8583", "white": "#d4d3cc", "brown": "#4c3527", "moss": "#4a5d45", "anthracite": "#3d4245", "rust": "#5b4437",
         "galvanised": "#9aa09f", "yellow": "#c9a227", "red": "#8f2f2a", "blue": "#2f4f77",
         "plaster_grey": "#b5b0a4", "plaster_yellow": "#cdb98a", "plaster_white": "#d6d2c6", "plaster_ochre": "#b99a6b", "plaster_rose": "#c3a593",
         "wood_brown": "#5e4c3e", "wood_grey": "#857b6e", "wood_honey": "#83694d", "wood_dark": "#43392f"}
TINT = {k: i for i, k in enumerate(TINTS)}


def materials(k):
    k.material("paint", "#ffffff", rough=0.5, tint=True, vary=0.10)
    k.material("steel", "#9ea3a3", rough=0.42, metal=0.7, vary=0.10)
    k.material("rail_head", "#b9b4ac", rough=0.28, metal=0.9, vary=0.05)
    k.material("rail_side", "#5d4534", rough=0.85, vary=0.18)
    k.material("bars", "#ffffff", rough=0.6, tint=True, pattern="lattice", size=(0.125, 400.0), line=0.021)
    k.material("rods", "#ffffff", rough=0.55, tint=True, pattern="lattice", size=(0.05, 0.2), line=0.0055)
    k.material("wire", "#8b908e", rough=0.5, metal=0.4, pattern="lattice", size=(0.055, 0.055), line=0.0045)
    k.material("concrete", "#a29d92", rough=0.92, vary=0.16)
    k.material("concrete_old", "#8e897c", rough=0.95, vary=0.24)
    k.material("ashlar", "#a19b8c", rough=0.92, pattern="ashlar", size=(0.62, 0.31), line=0.014, vary=0.13, color2="#7f7766")
    k.material("rubble", "#938a79", rough=0.95, pattern="ashlar", size=(0.36, 0.19), line=0.022, vary=0.22, color2="#8c8473", lit=IVY)
    k.material("rampart", "#989286", rough=0.95, pattern="ashlar", size=(0.44, 0.21), line=0.016, vary=0.26, color2="#857f73", lit=IVY)
    k.material("coping", "#a5a094", rough=0.9, pattern="paving", size=(1.25, 9.0), line=0.008, vary=0.12)
    k.material("brick", "#8f5745", rough=0.92, pattern="brick", size=(0.26, 0.077), line=0.011, vary=0.16, color2="#a59c8d")
    k.material("plaster", "#ffffff", rough=0.95, tint=True, vary=0.12, lit=IVY)
    k.material("tile", "#8c4c37", rough=0.85, pattern="tiles", size=(0.2, 0.3), vary=0.16)
    k.material("wood", "#ffffff", rough=0.85, tint=True, vary=0.18)
    k.material("sheet", "#ffffff", rough=0.45, tint=True, pattern="corrugated", size=(0.19, 1.0), vary=0.08)
    k.material("leaf", "#4d5f2c", color2="#2c3a1b", color3="#74803f", rough=0.75, lit=LEAF)
    k.material("sleeper", "#918c81", rough=0.95, vary=0.18)
    k.material("sleeper_wood", "#4a3d32", rough=0.95, vary=0.25)
    k.material("step_stone", "#9b978d", rough=0.88, vary=0.12, pattern="paving", size=(1.4, 9.0), line=0.006)
    k.material("step_concrete", "#928f87", rough=0.93, vary=0.17)
    k.material("white", "#dcdbd4", rough=0.5, vary=0.05)
    k.material("red", "#a8302a", rough=0.5, vary=0.05)
    k.material("noise_wall", "#7d8a78", rough=0.9, pattern="paving", size=(4.0, 0.25), line=0.02, vary=0.08)


KINDS = {}


def panel(name, length, pitch, h, post=0.0, near=42, far=420, tint=None, solid=(), edges=(), stretch=False, w=1.0, stepped=False, shade=1):
    """length: nominal metres of a panel; pitch: metres that repeat; h: height for which it is drawn; post: everything up to this x stays upright and closes the end of a line.
    solid: boxes (x0, x1, y0, y1, z0, z1), x1 None = to the end; edges: (y, z, kind) along the whole panel; shade: last shadow map that shows it, 2 (up to 320 m) for what has no holes."""
    def add(build):
        m = 1 if stretch else math.ceil(length * LONG / pitch - 1e-6)
        KINDS[name] = dict(build=build, length=length, pitch=length if stretch else pitch, most=m, model=length if stretch else m * pitch, h=h, post=post, near=near, far=far, tint=tint, solid=solid, edges=edges,
                           stretch=stretch, w=w, stepped=stepped, shade=shade)
        return build
    return add


# ---- pieces ----
def slab(k, L, a, b, y, h0, h1, top=True, x=0.0):
    """Far away: two sides and the top of a long box between y = a and b."""
    k.face([[x, y + a, h0], [L, y + a, h0], [L, y + a, h1], [x, y + a, h1]])
    k.face([[L, y + b, h0], [x, y + b, h0], [x, y + b, h1], [L, y + b, h1]])
    if top:
        k.face([[x, y + a, h1], [L, y + a, h1], [L, y + b, h1], [x, y + b, h1]])


def bar(k, L, z, d, h, y=0.0, x=0.0):
    if k.lod:
        return slab(k, L, -d / 2, d / 2, y, z, z + h, x=x)
    k.box(L - x, d, h, (L + x) / 2, y, z, bottom=True)


def plinth(k, L, h, d, mat, cap=None, over=0.03, deep=0.6):
    with k.use(mat):
        if k.lod:
            slab(k, L, -d / 2, d / 2, 0, -deep, h, cap is None)
        else:
            k.box(L, d, h + deep, L / 2, 0, -deep, top=cap is None)
    if cap:
        with k.use(cap):
            bar(k, L, h, d + 2 * over, 0.055)


def veil(k, L, z0, z1, mat, y=0.0, turn=False):
    """A sheet with holes, seen from both sides."""
    with k.use(mat), k.nocollide():
        p = np.array([[0, y, z0], [L, y, z0], [L, y, z1], [0, y, z1]], float)
        uv = [[a[0], a[2]] for a in p] if not turn else [[(a[0] + a[2]) * 0.7071, (a[0] - a[2]) * 0.7071] for a in p]
        k.mesh(p, [[0, 1, 2], [0, 2, 3]], uv=uv)
        k.mesh(p, [[0, 2, 1], [0, 3, 2]], uv=uv)


def spear(k, x, z, r=0.02, h=0.13):
    k.lathe([(0.35 * r, z), (r, z + 0.28 * h), (0, z + h)], 4, x, a0=45, a1=405)


def rods(k, n, pitch, z0, z1, d, tips=0.0, first=1):
    for i in range(first, n):
        k.box(d, d, z1 - z0, i * pitch, 0, z0, top=not tips)
        if tips:
            spear(k, i * pitch, z1 - 0.005, 0.021, tips)


def pillar(k, w, h, mat, cap="coping", x=0.0):
    if k.lod:
        with k.use(mat):
            k.box(w, w, h + 0.4, x, 0, -0.3, top=False)
        with k.use(cap):
            return k.box(w + 0.09, w + 0.09, 0.13, x, 0, h)
    with k.use(mat):
        k.box(w, w, h + 0.6, x, 0, -0.6, top=False)
    with k.use(cap):
        k.box(w + 0.09, w + 0.09, 0.07, x, 0, h, bottom=True)
        k.pyramid([(x - w / 2 - 0.02, -w / 2 - 0.02), (x + w / 2 + 0.02, -w / 2 - 0.02), (x + w / 2 + 0.02, w / 2 + 0.02), (x - w / 2 - 0.02, w / 2 + 0.02)], 0.11, h + 0.07)


# ---- fences ----
def iron(L, n, pitch, h, foot, pillars=None):
    """Wrought iron with spear tips between flat bars, diamonds under the top rail."""
    def build(k):
        if foot:
            plinth(k, L, foot, 0.30 if not pillars else 0.32, "ashlar" if not pillars else "rubble", "coping")
        b = foot + (0.10 if foot else 0.12)
        top = h - 0.16
        if k.lod:
            veil(k, L, b, h - 0.04, "bars")
            with k.use("paint"):
                bar(k, L, top - 0.17, 0.02, 0.05)
        else:
            with k.use("paint"), k.nocollide():
                for z in (b, top - 0.17, top - 0.03):
                    bar(k, L, z, 0.014, 0.032)
                rods(k, n, pitch, b - 0.04, top, 0.016, 0.14)
                for i in range(n):                                 # a small diamond in each field below the top rail
                    with k.at((i + 0.5) * pitch, 0, top - 0.085, roll=45):
                        k.box(0.062, 0.010, 0.062, 0, 0, -0.031, bottom=True)
        if pillars:
            pillar(k, 0.42, h + 0.08, pillars)
        elif not k.lod:
            with k.use("paint"):
                k.box(0.055, 0.055, h + 0.10 - foot, 0, 0, foot)
                k.lathe([(0.016, h + 0.10), (0.042, h + 0.145), (0.030, h + 0.185), (0, h + 0.215)], 6)
    return build


for name, L, h, foot, pil, r in (("iron", 2.5, 1.60, 0.30, None, 0.05), ("iron_free", 2.5, 1.45, 0.0, None, 0.05), ("iron_stone", 3.25, 1.75, 0.55, "rubble", 0.28), ("iron_brick", 3.0, 1.70, 0.50, "brick", 0.28), ("iron_plaster", 3.25, 1.75, 0.55, "plaster", 0.28)):
    n = math.ceil(L * LONG / 0.125 - 1e-6)
    panel(name, L, 0.125, h, post=r, tint="green", solid=[(0, None, -0.16, 0.16, -0.5, foot), (0, None, -0.03, 0.03, foot, h)] + ([(-0.21, 0.21, -0.21, 0.21, -0.5, h + 0.15)] if pil else []),
          edges=[(0, foot + 0.05, "ledge")] if foot > 0.4 else [])(iron(n * 0.125, n, 0.125, h, foot, pil))


@panel("frame", 2.4, 0.10, 1.45, post=0.04, tint="brown", solid=[(0, None, -0.1, 0.1, -0.5, 0.32), (0, None, -0.03, 0.03, 0.3, 1.45)])
def frame(k, L=2.8, n=28):
    """The usual fence of family houses: upright square tubes welded into a frame, on a concrete plinth."""
    plinth(k, L, 0.32, 0.20, "concrete_old", over=0)
    if k.lod:
        veil(k, L, 0.42, 1.42, "bars")
        with k.use("paint"):
            bar(k, L, 1.38, 0.035, 0.05); bar(k, L, 0.42, 0.035, 0.04)
        return
    with k.use("paint"):
        k.box(0.06, 0.06, 1.18, 0, 0, 0.32)
        with k.nocollide():
            bar(k, L, 1.38, 0.030, 0.040); bar(k, L, 0.42, 0.030, 0.040)
            rods(k, n, 0.10, 0.46, 1.38, 0.018)


@panel("rod", 2.5, 0.05, 1.60, post=0.04, near=36, tint="moss", solid=[(0, None, -0.03, 0.03, 0, 1.6)])
def rod(k, L=2.9):
    """Panels of welded wire, the fence of schools, estates and offices since about 2000."""
    veil(k, L, 0.06, 1.60, "rods")
    if k.lod:
        return
    with k.use("paint"):
        k.box(0.06, 0.04, 1.68, 0, 0.03, 0)
        with k.nocollide():
            for z in (0.12, 0.62, 1.12, 1.52):
                k.beam((0, -0.012, z), (L, -0.012, z), 0.012, 0.03, caps=False)


@panel("mesh", 2.6, 0.055, 1.50, post=0.06, near=36, tint="none", solid=[(0, None, -0.03, 0.03, 0, 1.5)])
def mesh(k, L=3.025):
    """Wire mesh between concrete posts, everywhere in the outer parts."""
    veil(k, L, 0.03, 1.46, "wire", turn=True)
    with k.use("concrete_old"):
        k.box(0.10, 0.10, 1.62, 0, 0, 0)
    if not k.lod:
        with k.use("steel"), k.nocollide():
            for z in (0.08, 0.75, 1.44):
                k.beam((0, 0, z), (L, 0, z), 0.008, 0.008, caps=False)


@panel("mesh_steel", 2.6, 0.055, 1.50, post=0.04, near=36, tint="green", solid=[(0, None, -0.03, 0.03, 0, 1.5)])
def mesh_steel(k, L=3.025):
    veil(k, L, 0.03, 1.48, "wire", turn=True)
    with k.use("paint"):
        k.cylinder(0.026, 1.56, n=6)
        if not k.lod:
            with k.nocollide():
                k.tube([(0, 0, 1.49), (L, 0, 1.49)], 0.018, 5, caps=False)


@panel("ball", 3.0, 0.055, 4.0, post=0.06, near=48, tint="moss", solid=[(0, None, -0.03, 0.03, 0, 4.0)])
def ball(k, L=3.465):
    """High fence round sports pitches."""
    veil(k, L, 0.05, 3.98, "wire", turn=True)
    with k.use("paint"):
        k.cylinder(0.038, 4.05, n=8 if not k.lod else 5)
        if not k.lod:
            with k.nocollide():
                for z in (0.10, 2.0, 3.98):
                    k.tube([(0, 0, z), (L, 0, z)], 0.021, 5, caps=False)


@panel("wood", 2.4, 0.12, 1.55, post=0.05, tint="wood_brown", shade=2, solid=[(0, None, -0.1, 0.1, -0.5, 0.25), (0, None, -0.04, 0.04, 0, 1.55)])
def wood(k, L=2.76, n=23):
    plinth(k, L, 0.25, 0.20, "concrete_old", over=0)
    if k.lod:
        with k.use("wood"):
            bar(k, L, 0.30, 0.03, 1.24)
        return
    with k.use("wood"):
        for i in range(n):
            j = (i * 7919 % 11 - 5) / 5
            k.box(0.098, 0.021, 1.24 + 0.012 * j, (i + 0.5) * 0.12, -0.03 + 0.003 * j, 0.29, bottom=True)
        with k.nocollide():
            for z in (0.48, 1.26):
                bar(k, L, z, 0.045, 0.07, 0.005)
    with k.use("rail_side"):
        k.box(0.07, 0.07, 1.28, 0, 0.03, 0.25)


@panel("slats", 2.4, 0.05, 1.60, post=0.05, tint="anthracite", shade=2, solid=[(0, None, -0.1, 0.1, -0.5, 0.25), (0, None, -0.04, 0.04, 0, 1.6)])
def slats(k, L=2.8):
    """Level boards with gaps, new houses."""
    plinth(k, L, 0.25, 0.20, "concrete", over=0)
    with k.use("wood"):
        n = 11 if not k.lod else 3
        d = 1.32 / n
        for i in range(n):
            bar(k, L, 0.30 + i * d, 0.022, d * (0.84 if not k.lod else 0.92), -0.02)
    if not k.lod:
        with k.use("paint"):
            k.box(0.07, 0.07, 1.42, 0, 0.03, 0.25)


@panel("slabs", 2.5, 0.05, 2.0, post=0.08, near=60, tint="none", shade=2, solid=[(0, None, -0.05, 0.05, -0.5, 2.0)])
def slabs(k, L=2.9):
    """Concrete slabs between grooved posts: factories, railways."""
    with k.use("concrete_old"):
        if k.lod:
            k.box(L, 0.05, 2.4, L / 2, 0, -0.4)
        else:
            k.box(L, 0.05, 0.41, L / 2, 0, -0.41, bottom=True)
            for i in range(4):
                k.box(L, 0.05, 0.484, L / 2, 0, i * 0.5 + 0.008, bottom=True)
            with k.nocollide():                                    # raised fields
                for i in range(4):
                    for x in np.arange(0.31, L, 0.62):
                        for y in (-0.03, 0.03):
                            k.box(0.5, 0.012, 0.34, x, y, i * 0.5 + 0.08, bottom=True)
        k.box(0.15, 0.13, 2.65, 0, 0, -0.5)


@panel("sheet", 2.4, 0.19, 1.85, post=0.05, near=50, tint="brown", shade=2, solid=[(0, None, -0.03, 0.03, 0, 1.85)])
def sheet(k, L=2.85):
    with k.use("sheet"):
        k.box(L, 0.012, 1.76, L / 2, 0, 0.05, bottom=True)
    if not k.lod:
        with k.use("paint"):
            k.box(0.06, 0.06, 1.88, 0, 0.035, 0)
            with k.nocollide():
                for z in (0.25, 1.55):
                    bar(k, L, z, 0.03, 0.05, 0.022)


# ---- walls ----
def wall(mat, L, h, d, cap, foot=None, cap_h=0.08, over=0.05):
    def build(k):
        if k.lod and d < 1:                                        # far away: two sides and the coping, no ends
            o = d / 2 + (over if cap != "tile" else 0.07)
            for m, y, a, b in ((mat, d / 2, -0.8, h - cap_h), (cap, o, h - cap_h, h)):
                with k.use(m):
                    k.face([[0, -y, a], [L, -y, a], [L, -y, b], [0, -y, b]]); k.face([[L, y, a], [0, y, a], [0, y, b], [L, y, b]])
            with k.use(cap):
                k.face([[0, -o, h], [L, -o, h], [L, o, h], [0, o, h]])
            return
        with k.use(mat):
            k.box(L, d, h - cap_h + 0.8, L / 2, 0, -0.8, top=False)
        if foot and not k.lod:
            with k.use(foot):
                k.box(L, d + 0.05, 0.42 + 0.8, L / 2, 0, -0.8)
        if cap == "tile":
            with k.use("tile"):
                for s in (1, -1):
                    a, b = s * (d / 2 + 0.07), 0.0
                    p = [[0, -a, h - cap_h - 0.02], [L, -a, h - cap_h - 0.02], [L, b, h + 0.06], [0, b, h + 0.06]]
                    k.face(p if s > 0 else p[::-1])
                    q = [[0, -a, h - cap_h - 0.055], [L, -a, h - cap_h - 0.055], [L, -a, h - cap_h - 0.02], [0, -a, h - cap_h - 0.02]]
                    k.face(q if s > 0 else q[::-1])
                    q = [[0, -a, h - cap_h - 0.055], [0, -s * d / 2, h - cap_h - 0.055], [L, -s * d / 2, h - cap_h - 0.055], [L, -a, h - cap_h - 0.055]]
                    k.face(q if s > 0 else q[::-1])
                for x, s in ((0, 1), (L, -1)):
                    a = d / 2 + 0.07
                    q = [[x, a, h - cap_h - 0.055], [x, -a, h - cap_h - 0.055], [x, -a, h - cap_h - 0.02], [x, 0, h + 0.06], [x, a, h - cap_h - 0.02]]
                    k.face(q if s > 0 else q[::-1])
        else:
            with k.use(cap):
                bar(k, L, h - cap_h, d + 2 * over, cap_h)
    return build


for name, mat, h, d, cap, foot, kw in (
        ("wall_plaster", "plaster", 1.85, 0.25, "tile", "concrete_old", dict(tint="plaster_grey")), ("wall_plaster_flat", "plaster", 1.8, 0.25, "coping", None, dict(tint="plaster_white")),
        ("wall_stone", "rubble", 1.7, 0.42, "coping", None, {}), ("wall_brick", "brick", 1.8, 0.27, "concrete", "concrete_old", {}), ("wall_concrete", "concrete", 1.6, 0.22, "concrete", None, {}),
        ("retain_stone", "rubble", 1.2, 0.50, "coping", None, {}), ("retain_ashlar", "ashlar", 1.2, 0.50, "coping", None, {}), ("retain_concrete", "concrete_old", 1.2, 0.35, "concrete", None, {}),
        ("cheek", "ashlar", 0.30, 0.30, "coping", None, dict(near=50, far=260)), ("rampart", "rampart", 4.5, 1.1, "rampart", None, dict(far=700))):
    ch = 0.08 if name not in ("rampart", "cheek") else 0.05 if name == "cheek" else 0.3
    ov = 0.05 if name != "rampart" else 0.06
    panel(name, 3.0, 0.05, h, shade=2 if h > 1 else 1, near=kw.pop("near", 60), far=kw.pop("far", 520), solid=[(0, None, -d / 2 - ov, d / 2 + ov, -0.8, h)], edges=[(-d / 2 - ov, h, "ledge"), (d / 2 + ov, h, "ledge")] if name != "rampart" else [(-d / 2 - ov, h, "ledge")], **kw)(
        wall(mat, math.ceil(3.0 * LONG / 0.05 - 1e-6) * 0.05, h, d, cap, foot, ch, ov))


@panel("noise", 4.0, 0.25, 3.5, post=0.12, near=60, far=700, shade=2, solid=[(0, None, -0.08, 0.08, -0.5, 3.5)])
def noise(k, L=4.75):
    with k.use("noise_wall"):
        k.box(L, 0.14, 3.2, L / 2, 0, 0.3)
    with k.use("concrete"):
        k.box(L, 0.16, 0.9, L / 2, 0, -0.6)
    with k.use("steel"):
        k.box(0.2, 0.2, 3.62, 0, 0, 0)


@panel("jersey", 4.0, 0.25, 0.8, near=60, far=420, solid=[(0, None, -0.12, 0.12, 0.25, 0.8), (0, None, -0.28, 0.28, -0.2, 0.25)], edges=[(-0.09, 0.8, "ledge"), (0.09, 0.8, "ledge")])
def jersey(k, L=4.75):
    with k.use("concrete"):
        k.sweep([(-0.30, -0.2), (0.30, -0.2), (0.30, 0.07), (0.17, 0.25), (0.09, 0.8), (-0.09, 0.8), (-0.17, 0.25), (-0.30, 0.07), (-0.30, -0.2)], [(0, 0), (L, 0)], caps=True)


# ---- plants ----
def hedge(L, h, d, n):
    """The shader makes the surface uneven and puts leaves on it."""
    def build(k):
        prof = [(-0.42, 0.02), (-0.5, 0.25), (-0.49, 0.75), (-0.36, 0.96), (0, 1.0), (0.36, 0.96), (0.49, 0.75), (0.5, 0.25), (0.42, 0.02)]
        if k.lod:
            prof = prof[::2]
        c = np.array([(a * d, b * h) for a, b in prof])
        s = np.linspace(0, L, (n if not k.lod else 3) + 1)
        t = np.gradient(c, axis=0)
        nn = np.column_stack([-t[:, 1], t[:, 0]]) / np.hypot(*t.T)[:, None]            # outwards for a profile that runs over the top from left to right
        run = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
        v = [[x, a, b] for x in s for a, b in c]
        N = [[0, a, b] for _ in s for a, b in nn]
        uv = [[x, r] for x in s for r in run]
        m, f = len(c), []
        for i in range(len(s) - 1):
            for j in range(m - 1):
                a = i * m + j
                f += [[a, a + m, a + m + 1], [a, a + m + 1, a + 1]]
        with k.use("leaf"):
            k.mesh(v, f, uv, N)
            for x, sg in ((0.0, 1), (L, -1)):
                p = [[x, a, b] for a, b in c]
                k.face(p if sg > 0 else p[::-1])
    return build


panel("hedge", 2.0, 0.25, 1.3, near=45, far=420, shade=2, solid=[(0, None, -0.32, 0.32, 0, 1.15)])(hedge(2.5, 1.3, 0.8, 10))
panel("ivy", 2.0, 0.25, 1.0, near=45, far=420)(hedge(2.5, 1.0, 0.75, 10))


# ---- railings ----
@panel("tube", 2.0, 0.05, 1.0, post=0.03, near=60, far=260, tint="grey", solid=[(0, None, -0.03, 0.03, 0.42, 1.0)], edges=[(0, 1.0, "rail")])
def tube(k, L=2.3):
    """Steel tubes: the barrier at crossings and stops."""
    n = 8 if not k.lod else 4
    with k.use("paint"):
        k.tube([(0, 0, -0.1), (0, 0, 0.975)], 0.026, n, caps=False)
        k.tube([(0, 0, 0.975), (L, 0, 0.975)], 0.026, n, caps=False)
        k.tube([(0, 0, 0.52), (L, 0, 0.52)], 0.020, n if not k.lod else 3, caps=False)
        if not k.lod:
            k.sphere(0.028, 0, 0, 0.975, n=8)
            k.box(0.12, 0.12, 0.012, 0, 0, 0)


def railing(L, n, pitch, h, posts=True):
    def build(k):
        if k.lod:
            veil(k, L, 0.10, h - 0.05, "bars")
            with k.use("paint"):
                bar(k, L, h - 0.05, 0.045, 0.05)
            return
        with k.use("paint"):
            bar(k, L, h - 0.045, 0.05, 0.045)
            k.box(0.045, 0.045, h + 0.05, 0, 0, -0.1)
            with k.nocollide():
                bar(k, L, 0.09, 0.03, 0.025)
                rods(k, n, pitch, 0.115, h - 0.045, 0.014)
    return build


panel("rail_bars", 2.0, 0.115, 1.0, post=0.03, near=42, far=320, tint="grey", solid=[(0, None, -0.03, 0.03, 0, 1.0)], edges=[(0, 1.0, "rail")])(railing(21 * 0.115, 21, 0.115, 1.0))


@panel("rail_cast", 2.4, 0.16, 1.05, post=0.07, near=45, far=360, tint="green", solid=[(0, None, -0.05, 0.05, 0, 1.05)], edges=[(0, 1.05, "rail")])
def rail_cast(k, L=2.88, n=18):
    """Cast iron balusters of the quays."""
    if k.lod:
        veil(k, L, 0.08, 1.0, "bars")
        with k.use("paint"):
            bar(k, L, 0.99, 0.10, 0.06); bar(k, L, 0.03, 0.08, 0.06); k.box(0.13, 0.13, 1.1, 0, 0, 0)
        return
    with k.use("paint"):
        k.sweep([(-0.05, 0.99), (0.05, 0.99), (0.055, 1.02), (0.03, 1.05), (-0.03, 1.05), (-0.055, 1.02), (-0.05, 0.99)], [(0, 0), (L, 0)], caps=False)
        bar(k, L, 0.05, 0.07, 0.045)
        k.lathe([(0.075, -0.1), (0.075, 0.12), (0.05, 0.16), (0.045, 0.75), (0.065, 0.82), (0.05, 0.88), (0.075, 0.95), (0.075, 1.08), (0.05, 1.12), (0, 1.15)], 8)
        with k.nocollide():
            for i in range(1, n):
                k.lathe([(0.013, 0.09), (0.013, 0.24), (0.030, 0.33), (0.034, 0.42), (0.013, 0.56), (0.011, 0.82), (0.026, 0.88), (0.013, 0.99)], 5, i * 0.16, crease=80)
            for i in range(n):                                     # arches between the heads
                k.beam((i * 0.16 + 0.012, 0, 0.86), (i * 0.16 + 0.08, 0, 0.955), 0.012, 0.014, caps=False); k.beam((i * 0.16 + 0.08, 0, 0.955), (i * 0.16 + 0.148, 0, 0.86), 0.012, 0.014, caps=False)


@panel("handrail", 1.5, 0.05, 0.95, post=0.025, near=55, far=240, tint="anthracite", solid=[(0, None, -0.025, 0.025, 0.86, 0.95)], edges=[(0, 0.95, "rail")])
def handrail(k, L=1.75):
    n = 7 if not k.lod else 4
    with k.use("paint"):
        k.tube([(0, 0, 0.928), (L, 0, 0.928)], 0.022, n, caps=False)
        k.box(0.034, 0.034, 1.10, 0, 0, -0.19, top=False)
        if not k.lod:
            with k.nocollide():
                k.tube([(0, 0, 0.48), (L, 0, 0.48)], 0.013, 5, caps=False)


@panel("handrail_iron", 1.5, 0.15, 0.95, post=0.025, near=45, far=240, tint="black", solid=[(0, None, -0.025, 0.025, 0.86, 0.95)], edges=[(0, 0.95, "rail")])
def handrail_iron(k, L=1.80, n=12):
    """Old stairs of the Castle Hill: flat rail, thin square bars, a bigger one with a knob at the posts."""
    if k.lod:
        with k.use("paint"):
            bar(k, L, 0.90, 0.05, 0.05); k.box(0.034, 0.034, 1.1, 0, 0, -0.19, top=False)
        return veil(k, L, 0.05, 0.9, "bars")
    with k.use("paint"):
        k.sweep([(-0.028, 0.918), (0.028, 0.918), (0.026, 0.94), (0, 0.95), (-0.026, 0.94), (-0.028, 0.918)], [(0, 0), (L, 0)], caps=False)
        k.box(0.030, 0.030, 1.12, 0, 0, -0.19, top=False)
        with k.nocollide():
            bar(k, L, 0.10, 0.012, 0.028); bar(k, L, 0.80, 0.012, 0.022)
            rods(k, n, 0.15, 0.10, 0.92, 0.013)
            for i in range(n):
                with k.at((i + 0.5) * 0.15, 0, 0.862, roll=45):
                    k.box(0.046, 0.008, 0.046, 0, 0, -0.023, bottom=True)


@panel("hoop", 1.6, 0.8, 0.42, post=0.02, near=45, far=140, tint="green", solid=[(0, None, -0.02, 0.02, 0.34, 0.42)], edges=[(0, 0.42, "rail")])
def hoop(k, L=2.4):
    """Knee-high rail round lawns."""
    with k.use("paint"):
        k.tube([(0, 0, 0.40), (L, 0, 0.40)], 0.021, 6 if not k.lod else 3, caps=False)
        for i in range(4):
            k.tube([(i * 0.8, 0, -0.1), (i * 0.8, 0, 0.40)], 0.021, 6 if not k.lod else 3, caps=False)


@panel("guard", 2.0, 0.05, 0.75, post=0.06, near=60, far=420, tint="none", solid=[(0, None, -0.08, 0.04, 0.40, 0.75)], edges=[(-0.05, 0.75, "rail")])
def guard(k, L=2.3):
    """Crash barrier: steel band with two waves on posts."""
    with k.use("steel"):
        p = [(0.075, 0.44), (0.045, 0.46), (0.045, 0.52), (0.085, 0.555), (0.085, 0.575), (0.045, 0.61), (0.045, 0.67), (0.075, 0.69), (0.085, 0.75)] if not k.lod else [(0.06, 0.44), (0.06, 0.75)]
        k.sweep(p, [(0, 0), (L, 0)], caps=False)
        k.sweep([(a - 0.004, b) for a, b in p[::-1]], [(0, 0), (L, 0)], caps=False)
        k.box(0.055, 0.10, 0.90, 0, 0.01, -0.2)


@panel("chain", 2.2, 0, 0.85, post=0.05, near=45, far=160, tint="black", stretch=True, solid=[(-0.05, 0.05, -0.05, 0.05, 0, 0.85), (0, None, -0.02, 0.02, 0.5, 0.62)])
def chain(k, L=2.2):
    with k.use("paint"):
        k.lathe([(0.075, 0), (0.075, 0.08), (0.045, 0.12), (0.040, 0.74), (0.06, 0.77), (0.055, 0.82), (0.03, 0.86), (0, 0.88)], 8)
        with k.nocollide():
            k.cable((0, 0, 0.72), (L, 0, 0.72), 0.20, 0.014, 8 if not k.lod else 4, 4 if not k.lod else 3)


# ---- gates and barriers ----
def leaves(style, L, count, h):
    def build(k):
        w = L / count
        for i in range(count):
            x = i * w
            with k.use("paint"):
                for z in (0.12, h - 0.22):
                    k.box(w - 0.06, 0.03, 0.045, x + w / 2, 0, z, bottom=True)
                for q in (x + 0.04, x + w - 0.04):
                    k.box(0.045, 0.045, h - 0.2, q, 0, 0.10, bottom=True)
            if style == "sheet":
                with k.use("sheet"):
                    k.box(w - 0.10, 0.014, h - 0.38, x + w / 2, 0, 0.16, bottom=True)
            elif k.lod:
                with k.at(x):
                    veil(k, w, 0.12, h - 0.1, "bars")
            else:
                with k.use("paint"), k.nocollide():
                    m = round((w - 0.08) / 0.125)
                    for j in range(1, m):
                        q = x + 0.04 + (w - 0.08) * j / m
                        t = h - 0.10 + 0.14 * math.sin(math.pi * (q / L)) if count > 1 else h - 0.08
                        k.box(0.016, 0.016, t - 0.14, q, 0, 0.14, top=False); spear(k, q, t - 0.004, 0.02, 0.12)
        for x in (0, L):
            if style == "sheet" or k.lod:
                with k.use("concrete_old" if style == "sheet" else "paint"):
                    k.box(0.12, 0.12, h + 0.35, x, 0, -0.3)
            else:
                with k.use("paint"):
                    k.box(0.08, 0.08, h + 0.35, x, 0, -0.3); k.lathe([(0.02, h + 0.05), (0.055, h + 0.10), (0.04, h + 0.15), (0, h + 0.18)], 6, x)
    return build


for name, style, L, c in (("gate_iron", "iron", 1.1, 1), ("gate_iron_wide", "iron", 3.6, 2), ("gate_sheet", "sheet", 1.1, 1), ("gate_sheet_wide", "sheet", 3.6, 2)):
    panel(name, L, 0, 1.7, post=0, near=45, far=360, tint="green", stretch=True, solid=[(0, None, -0.04, 0.04, 0, 1.7)])(leaves(style, L, c, 1.7))


@panel("boom", 4.0, 0, 1.0, post=0, near=80, far=300, tint="yellow", stretch=True, solid=[(0, None, -0.04, 0.04, 0.92, 1.02), (-0.15, 0.15, -0.15, 0.15, 0, 1.05)], edges=[(0, 1.02, "rail")])
def boom(k, L=4.0):
    with k.use("paint"):
        k.box(0.30, 0.28, 1.02, 0, 0.12, 0)
    for i in range(8):
        with k.use("white" if i % 2 else "red"):
            k.box(L / 8, 0.05, 0.09, (i + 0.5) * L / 8, -0.06, 0.93, bottom=True)
    with k.use("steel"):
        k.box(0.06, 0.06, 0.95, L, -0.06, 0)


# ---- tracks ----
@panel("rail", 2.4, 0.05, 0.13, near=28, far=85, shade=0, edges=[(0, 0.13, "track")], solid=[(0, None, -0.036, 0.036, -0.02, 0.13)])
def rail(k, L=2.8):
    """Rail on sleepers; its foot lies on the sleeper 2 cm above the gravel."""
    if k.lod:
        for m, p in (("rail_side", [(0.068, 0.01), (0.034, 0.098), (0.036, 0.13)]), ("rail_head", [(0.036, 0.13), (-0.036, 0.13)]), ("rail_side", [(-0.036, 0.13), (-0.034, 0.098), (-0.068, 0.01)])):
            with k.use(m):
                k.sweep(p, [(0, 0), (L, 0)], caps=False)
        return
    for m, p in (("rail_side", [(0.068, 0.0), (0.068, 0.020), (0.012, 0.034), (0.010, 0.085), (0.034, 0.098), (0.036, 0.125)]), ("rail_head", [(0.036, 0.125), (0.026, 0.13), (-0.026, 0.13), (-0.036, 0.125)]),
                 ("rail_side", [(-0.036, 0.125), (-0.034, 0.098), (-0.010, 0.085), (-0.012, 0.034), (-0.068, 0.020), (-0.068, 0.0)])):
        with k.use(m):
            k.sweep(p, [(0, 0), (L, 0)], caps=False)


def sleepers(mat, w, h):
    def build(k):
        if k.lod:                                                  # top and the two long sides
            with k.use(mat):
                for i in range(5):
                    a, b = 0.3 + i * 0.6 - w / 2, 0.3 + i * 0.6 + w / 2
                    for p in ([[a, -1.28, h], [b, -1.28, h], [b, 1.28, h], [a, 1.28, h]], [[a, 1.28, -0.05], [a, -1.28, -0.05], [a, -1.28, h], [a, 1.28, h]], [[b, -1.28, -0.05], [b, 1.28, -0.05], [b, 1.28, h], [b, -1.28, h]]):
                        k.face(p)
            return
        for i in range(5):
            x = 0.3 + i * 0.6
            with k.use(mat):
                if mat == "sleeper":                               # concrete: high under the rails, low in the middle
                    for s in (1, -1):
                        k.box(w, 0.9, 0.1 + h, x, s * 0.83, -0.1)
                    k.box(w - 0.04, 0.76, 0.1 + h - 0.03, x, 0, -0.1)
                else:
                    k.box(w, 2.56, 0.1 + h, x, 0, -0.1)
            with k.use("rail_side"), k.nocollide():                # clips
                for s in (1, -1):
                    for q in (0.095, -0.095):
                        k.box(0.09, 0.055, 0.035, x, s * 0.7525 + q, h)
    return build


panel("sleepers", 2.4, 0.6, 0.02, near=22, far=85, shade=0)(sleepers("sleeper", 0.26, 0.02))
panel("sleepers_wood", 2.4, 0.6, 0.02, near=22, far=85, shade=0)(sleepers("sleeper_wood", 0.24, 0.02))


# ---- steps ----
LANDING = 24.0                                                     # longest tread, metres


def step(mat, nose):
    """One step: x = 0 is its front edge, z = 0 its top, the riser goes down by the height of the line (z = -1), the sides go deeper.  Width 1 m."""
    def build(k):
        L = LANDING
        with k.use(mat):
            f = lambda pts: k.face(pts)
            if k.lod or not nose:
                f([[0, .5, -1.0], [0, -.5, -1.0], [0, -.5, 0], [0, .5, 0]])
                f([[0, -.5, 0], [L, -.5, 0], [L, .5, 0], [0, .5, 0]])
            else:
                a, b = 0.022, 0.018                                # nosing: a round edge that sticks out over the riser
                t = 0.12                                           # its underside, share of the height of a step
                f([[a, .5, -1.0], [a, -.5, -1.0], [a, -.5, -t * 2.2], [a, .5, -t * 2.2]])
                f([[a, .5, -t * 2.2], [a, -.5, -t * 2.2], [0, -.5, -t * 2.0], [0, .5, -t * 2.0]])
                f([[0, .5, -t * 2.0], [0, -.5, -t * 2.0], [0, -.5, -t * .5], [0, .5, -t * .5]])
                f([[0, .5, -t * .5], [0, -.5, -t * .5], [b, -.5, 0], [b, .5, 0]])
                f([[b, -.5, 0], [L, -.5, 0], [L, .5, 0], [b, .5, 0]])
            for y in (-.5, .5):
                p = [[0, y, -20.0], [L, y, -20.0], [L, y, 0], [0, y, 0]]
                f(p if y < 0 else p[::-1])
    return build


for name, mat, nose in (("step_stone", "step_stone", True), ("step_concrete", "step_concrete", False)):
    panel(name, LANDING, 0.01, 1.0, near=38, far=260, stepped=True, solid=[(0, None, -0.5, 0.5, -1.6, 0)])(step(mat, nose))
KINDS["step_stone"]["most"] = KINDS["step_concrete"]["most"] = int(LANDING * 100)
KINDS["step_stone"]["model"] = KINDS["step_concrete"]["model"] = LANDING

NUMBER = {k: i for i, k in enumerate(KINDS)}


def built(name, lod):
    k = K.Kit(lod)
    k.min = 0.0                                                    # each panel says itself what its far level leaves out
    materials(k)
    KINDS[name]["build"](k)
    return k


def main():
    kinds, v, f, nv, nf, palette = [], [], [], 0, 0, None
    for name, d in KINDS.items():
        levels = []
        for lod in (0, 1):
            k = built(name, lod)
            palette = k.palette
            if d["stepped"]:                                       # its light depends on the step above: none is baked
                q = k.arrays()
                model, light = q, np.tile([0.92, 0, 0], (len(q[0]), 1))
            else:
                model, light = K.lit(k, 2, 48)
            w, t = K.pack(model, k.palette, UNIT, light)
            levels.append([nf, t.size])
            v.append(w)
            f.append(t.reshape(-1) + nv)
            nv, nf = nv + len(w), nf + t.size
        g = lambda x: None if x is None else round(float(x), 4)
        kinds.append({"name": name, "levels": levels, **{q: d[q] for q in ("length", "pitch", "most", "h", "post", "near", "far", "stretch", "stepped", "shade")}, "tint": TINT[d["tint"] or "none"],
                      "solid": [[g(x0), g(x1), g(z0), g(z1), g(-y1), g(-y0)] for x0, x1, y0, y1, z0, z1 in d["solid"]], "edges": [[g(z), g(-y), kind] for y, z, kind in d["edges"]]})       # game axes: x, up, right
        print(f"{name:18s} {levels[0][1] // 3:5d} {levels[1][1] // 3:4d}  model {d['model']:.2f} m")
    tints = [[round(float(c) / 2, 5) for c in K.linear(t)] for t in TINTS.values()]       # half of the linear colour, as models.js multiplies by two
    out = common.DATA / "lines"
    out.mkdir(parents=True, exist_ok=True)
    new = out / f"library.{os.getpid()}"
    size, _ = container.write(new, {"unit": UNIT, "kinds": kinds, "palette": palette, "tints": tints}, {"v": (np.concatenate(v), "delta"), "i": np.concatenate(f).astype(np.uint16 if nv < 65536 else np.uint32)})
    new.replace(out / "library.bin")
    print(f"library.bin: {len(kinds)} kinds, {nv} corners, {nf // 3} triangles, {size / 1024:.0f} KB")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        name = sys.argv[1]
        d = KINDS[name]
        L, h = min(d["model"], 4.0), d["h"]
        K.preview(lambda k: (materials(k), KINDS[name]["build"](k)), sys.argv[2], lod=int(sys.argv[3]) if len(sys.argv) > 3 else 0, size=(560, 380),
                  views=[((L * 0.5, -max(L, h) * 1.3, h * 0.8), (L / 2, 0, h * 0.5), 55), ((-0.8, -1.4, h + 0.5), (L * 0.35, 0, h * 0.6), 55)])
    else:
        main()
