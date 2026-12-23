"""Facade pieces of 1920 to today: flats of the 1930s (mod_), socialist realism (soc_), slabs of 1960 (s60_), prefabricated estates (pan_), new flats (new_), offices (off_).

Sizes come from docs/facades.json.  These houses have next to no ornament.  What makes them look real is the order of planes behind the wall face, so every window here
is built from the outside inwards: wall, guide rails and slot of the roller shutter, fixed frame, leaves with frames of their own, glass.

Three rules for pieces that touch their neighbours (window bands, curtain walls, panel joints, slab edges):
  - what crosses the edge of the cell ends exactly at +-cell / 2; the near mesh moves such points to the edge of the field, whatever its width;
  - a post on the edge is drawn as two halves, one in each neighbour;
  - no hole in the wall reaches the edge: the wall shader would show its side as a fin of wall between two fields.  Window bands and curtain walls are therefore not cut
    into the wall, they are built in front of it, and the plates between them stand out further than the glass.
"""
import numpy as np
import shapely
from shapely.geometry.polygon import orient

from kit import kit as K
from kit import rect
from modules.base import module

FRAME = 0.06            # width of a fixed window frame that stays visible, m
LEAF = 0.05             # width of the frame of one leaf
STEP = 0.018            # leaves stand out of the fixed frame by this much
GLASS = 0.03            # glass behind the face of the fixed frame
LIFT = 0.012            # top of a sill above the lower edge of the opening, so that it covers the wall there
SLAT = 0.05             # height of a slat of a roller shutter
JOINT = 0.04            # width of the joint between two concrete panels, half of it in each cell; with the smeared edges of the filler
JOINT_DEEP = 0.022      # its depth


# ---- building blocks ----
def front(k, shape, y, back):
    """A flat shape in x, z with its face at y; its edges reach back to `back`.  Its rear is not drawn, nobody sees it."""
    for p in shapely.get_parts(shape):
        if p.geom_type != "Polygon" or p.area < 1e-5:
            continue
        p = orient(p)
        v, f = K._earcut(p)
        k.mesh(np.column_stack([v[:, 0], np.full(len(v), y), v[:, 1]]), f, uv=v)
        for ring in [p.exterior, *p.interiors]:
            c = np.asarray(ring.coords)
            for a, b in zip(c[:-1], c[1:]):
                k.face([[a[0], y, a[1]], [a[0], back, a[1]], [b[0], back, b[1]], [b[0], y, b[1]]])


def bar(k, x0, x1, z0, z1, y, back):
    """Rectangular bar or plate between x0 and x1, z0 and z1, face at y, reaching back to `back`."""
    front(k, shapely.box(x0, z0, x1, z1), y, back)


def level(k, z, x0, x1, y0, y1, up=True):
    """Level surface at height z (floors and soffits)."""
    p = [[x0, y0, z], [x1, y0, z], [x1, y1, z], [x0, y1, z]]
    k.face(p if up else p[::-1])


def pane(k, x0, x1, z0, z1, y):
    with k.use("glass"):
        k.mesh([[x0, y, z0], [x1, y, z0], [x1, y, z1], [x0, y, z1]], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [x1 - x0, 0], [x1 - x0, z1 - z0], [0, z1 - z0]], aux=0.5)


def leaves(k, box, depth, xs, post=0.1, frame=FRAME, leaf=LEAF, fixed=(), transom=None, mat="frame", edge=(True, True)):
    """Joinery of a rectangular window in the plane y = depth.
    box: x0, z0, x1, z1 of the opening.  xs: middles of the posts between the leaves; post: their width, one number or one for each.
    fixed: numbers of leaves without a frame of their own (they do not open).  transom: height of a cross bar above the lower edge, m.
    edge: False leaves out the frame on the left or right side (the window goes on in the neighbour)."""
    x0, z0, x1, z1 = box
    widths = np.broadcast_to(np.asarray(post, float), len(xs))
    left = [x0 + (frame if edge[0] else 0)] + [x + w / 2 for x, w in zip(xs, widths)]
    right = [x - w / 2 for x, w in zip(xs, widths)] + [x1 - (frame if edge[1] else 0)]
    rows = [(z0 + frame, z1 - frame)] if transom is None else [(z0 + frame, z0 + transom - frame * 0.6), (z0 + transom + frame * 0.6, z1 - frame)]
    lights = [(i, a, b, c, d) for i, (a, b) in enumerate(zip(left, right)) for c, d in rows]
    with k.use(mat):
        front(k, shapely.box(*box).difference(shapely.union_all([shapely.box(a, c, b, d) for _, a, b, c, d in lights])), depth, depth + GLASS)
        for i, a, b, c, d in lights:
            if i not in fixed:
                front(k, shapely.box(a, c, b, d).buffer(0.008, join_style="mitre").difference(shapely.box(a, c, b, d).buffer(-leaf, join_style="mitre")), depth - STEP, depth + GLASS)
    for _, a, b, c, d in lights:
        pane(k, a, b, c, d, depth + GLASS)


def sill(k, w, z, h, out, depth, mat="stone", x=0):
    """Window sill whose top is at z: ears beside the opening, runs back to the window, a drip nose in the relief."""
    with k.use(mat):
        k.box(w, out + depth, h + LIFT, x, (depth - out) / 2, z - h, bottom=True)
        if k.level == "relief" and h >= 0.06:                      # stone sills have a thinner moulding below
            k.box(w - 0.05, out * 0.55, 0.03, x, -out * 0.275, z - h - 0.03, bottom=True)


def slats(k, x0, x1, z0, z1, y, mat, bottom=True):
    """Roller shutter let down from z1 to z0, face at y.  The slats are relief; the near mesh takes them from there."""
    with k.use(mat):
        if k.level == "relief":
            n = max(1, round((z1 - z0) / SLAT))
            h = (z1 - z0) / n
            for i in range(n):
                a = z0 + i * h
                k.face([[x0, y, a + h * 0.15], [x1, y, a + h * 0.15], [x1, y + 0.009, a + h], [x0, y + 0.009, a + h]])
                k.face([[x0, y + 0.012, a], [x1, y + 0.012, a], [x1, y, a + h * 0.15], [x0, y, a + h * 0.15]])
        else:
            bar(k, x0, x1, z0, z1, y, y + 0.02)
        if bottom:
            bar(k, x0, x1, z0 - 0.035, z0, y - 0.008, y + 0.02)     # end bar


def shutter_slot(k, x0, x1, z0, z1, y, depth, groups=1, post=0.1, shown=0.12):
    """Head of a window of the 1930s: the roller shutter comes down in front of the window from a slot under the lintel; its end stays visible.
    y: plane of the shutter; z0: lower edge of the slot, z1: lintel; groups: shutters side by side with a guide post between them."""
    rail, w = 0.035, (x1 - x0 - post * (groups - 1)) / groups
    with k.use("frame"):
        for s, x in ((1, x0), (-1, x1)):
            bar(k, *sorted((x, x + s * rail)), k.sill, z1, y - 0.012, depth)                                        # guide rails
        for g in range(1, groups):
            c = x0 + g * w + (g - 0.5) * post
            bar(k, c - post / 2, c + post / 2, k.sill, z1, y - 0.012, depth)
        for g in range(groups):                                      # lining board behind the shutter closes the box from below
            a = x0 + g * (w + post)
            level(k, z0, a, a + w, y, depth, up=False)
    for g in range(groups):
        a = x0 + g * (w + post)
        with k.use("iron"):                                          # the dark slot itself
            bar(k, a, a + w, z0, z1, y + 0.03, y + 0.04)
        slats(k, a + (0 if g else rail), a + w - (0 if g < groups - 1 else rail), z0 + 0.035, z0 + shown, y, "trim")


def shutter_box(k, x0, x1, z, h, y, depth, mat="frame"):
    """Box of a roller shutter that was added later: white plastic, flush with the wall or a little in front of it, guides on both sides."""
    with k.use(mat):
        bar(k, x0, x1, z, z + h, y, depth)
        if k.level == "relief":
            bar(k, x0 + 0.02, x1 - 0.02, z + h * 0.52, z + h * 0.56, y - 0.004, y)                                # seam of the flap
            bar(k, x0, x1, z, z + 0.018, y - 0.006, y)


def joints(k, w, h, d=JOINT_DEEP, gap=JOINT, holes=()):
    """Concrete panel as large as the cell: it stands out of the wall by the depth of the joint, so that the joint shows around it."""
    if k.level == "relief":
        p = shapely.box(-w / 2 + gap / 2, gap / 2, w / 2 - gap / 2, h - gap / 2)
        with k.use("wall"):
            front(k, p.difference(shapely.union_all(list(holes))) if holes else p, -d, 0)


def opening(k, x, z, w, h, depth):
    """Rectangular hole; gives its outline as (x0, z0, x1, z1) and remembers the height of its lower edge."""
    k.sill = z
    return k.opening(rect(x, z, w, h), depth).bounds


# ---- 1930s: Ujlipotvaros, Attila ut, Bartok Bela ut ----
M30 = 0.17              # the window lies this far behind the wall
SHUT30 = 0.075          # the shutter runs this far behind the wall


@module("mod_four", cell=(4.4, 3.45), role="upper", special="iron", tags=("modern30", "upper", "main", "top"))
def _(k):
    x0, z0, x1, z1 = opening(k, 0, 0.92, 2.9, 1.68, M30)
    if k.level == 1:
        return
    sill(k, 3.08, 0.92, 0.08, 0.09, M30)
    shutter_slot(k, x0, x1, 2.42, z1, SHUT30, M30, groups=2, post=0.12)
    leaves(k, (x0 + 0.03, z0 + LIFT, x1 - 0.03, 2.42), M30, [-0.72, 0, 0.72], post=[0.035, 0.12, 0.035])


@module("mod_three", cell=(3.4, 3.45), role="upper", special="iron", tags=("modern30", "upper", "main", "top"))
def _(k):
    x0, z0, x1, z1 = opening(k, 0, 0.95, 2.1, 1.6, M30)
    if k.level == 1:
        return
    sill(k, 2.26, 0.95, 0.07, 0.08, M30)
    shutter_slot(k, x0, x1, 2.37, z1, SHUT30, M30)
    leaves(k, (x0 + 0.03, z0 + LIFT, x1 - 0.03, 2.37), M30, [-0.34, 0.34], post=0.055)


@module("mod_two", cell=(2.3, 3.45), role="upper", special="iron", tags=("modern30", "upper", "main", "top"))
def _(k):
    x0, z0, x1, z1 = opening(k, 0, 0.9, 1.3, 1.72, M30)
    if k.level == 1:
        return
    if k.level == "relief":
        with k.use("trim"):
            front(k, shapely.box(x0, z0, x1, z1).buffer(0.09, join_style="mitre").difference(shapely.box(x0, z0, x1, z1)), -0.012, 0)
    sill(k, 1.46, 0.9, 0.06, 0.07, M30)
    shutter_slot(k, x0, x1, 2.44, z1, SHUT30, M30)
    leaves(k, (x0 + 0.03, z0 + LIFT, x1 - 0.03, 2.44), M30, [0], post=0.055)


@module("mod_small", cell=(1.9, 3.45), role="upper", tags=("modern30", "socreal", "slab60", "upper", "stair"))
def _(k):
    x0, z0, x1, z1 = opening(k, 0, 1.55, 0.7, 1.0, 0.15)
    if k.level == 1:
        return
    sill(k, 0.8, 1.55, 0.05, 0.05, 0.15)
    leaves(k, (x0, z0 + LIFT, x1, z1), 0.15, [])


@module("mod_french", cell=(2.66, 3.4), role="upper", special="iron", tags=("modern30", "upper", "main"))
def _(k):
    x0, z0, x1, z1 = opening(k, 0, 0.15, 1.15, 2.6, 0.16)
    if k.level == 1:
        return
    with k.use("trim"):
        ring = shapely.box(x0, z0, x1, z1).buffer(0.1, join_style="mitre").difference(shapely.box(x0, z0, x1, z1))
        front(k, ring, -0.04, 0)
    sill(k, 1.43, 0.12, 0.08, 0.09, 0)
    leaves(k, (x0, z0, x1, z1), 0.16, [0], post=0.05, transom=2.08)
    with k.use("iron"):
        k.railing([(x0 + 0.02, 0.04), (x1 - 0.02, 0.04)], 0.9, 0.2, "bars")


# ---- socialist realism, 1948 to 1960 ----
def vent(k, x, z, s=0.16):
    """Cover of the air intake below a window, with louvres."""
    with k.use("frame"):
        bar(k, x - s / 2, x + s / 2, z, z + s, -0.02, 0)
        if k.level == "relief":
            for i in range(4):
                bar(k, x - s * 0.38, x + s * 0.38, z + s * (0.16 + 0.19 * i), z + s * (0.24 + 0.19 * i), -0.034, -0.02)


@module("soc_window", cell=(3.3, 3.1), role="upper", tags=("socreal", "upper", "main", "top"))
def _(k):
    x0, z0, x1, z1 = opening(k, 0, 0.9, 1.2, 1.55, 0.14)
    if k.level == 1:
        return
    if k.level == "relief":
        with k.use("trim"):
            front(k, shapely.box(x0, z0, x1, z1).buffer(0.11, join_style="mitre").difference(shapely.box(x0, z0, x1, z1)), -0.02, 0)
    sill(k, 1.44, 0.9, 0.07, 0.07, 0.14, "trim")
    leaves(k, (x0, z0 + LIFT, x1, z1), 0.14, [0], post=0.05)
    vent(k, 0, 0.45)


@module("soc_hood", cell=(3.3, 3.1), role="upper", tags=("socreal", "main", "accent"))
def _(k):
    x0, z0, x1, z1 = opening(k, 0, 0.9, 1.2, 1.6, 0.14)
    with k.use("trim"):
        if k.level == 1:
            bar(k, -0.875, 0.875, 2.62, 2.74, -0.14, 0)
            return
        w, top = 1.75 / 2, 2.6                                       # hood: a plate on a hollow moulding, with ends that return to the wall
        k.sweep([(0.04, -0.07), (0.06, -0.02), (0.09, 0.02), (0.125, 0.045), (0.125, 0.06), (0.14, 0.07), (0.14, 0.115), (0, 0.14)],
                [(-w + 0.14, 0), (-w + 0.14, -0.001), (w - 0.14, -0.001), (w - 0.14, 0)], z=top, caps=False)
        ring = shapely.box(x0 - 0.14, z0, x1 + 0.14, z1 + 0.1).difference(shapely.box(x0, z0, x1, z1))
        front(k, ring, -0.04, 0)
        bar(k, -0.725, 0.725, 0.12, 0.74, -0.03, 0)
        if k.level == "relief":
            f = shapely.box(-0.655, 0.19, 0.655, 0.67)
            front(k, f.difference(f.buffer(-0.025, join_style="mitre")), -0.042, -0.03)
    sill(k, 1.56, 0.9, 0.08, 0.09, 0.14, "trim")
    leaves(k, (x0, z0 + LIFT, x1, z1), 0.14, [0], post=0.05)


# ---- slabs of the 1960s ----
@module("s60_ribbon", cell=(3.2, 2.9), role="upper", special="stone", tags=("slab60", "new_office", "upper", "office"))
def _(k):
    if k.level == 1:
        return
    w, h, z0, z1, out, glass, g = 1.6, 2.9, 0.95, 2.13, 0.1, -0.02, 0.008    # everything stands in front of the wall, see the head of the file; g: half a joint
    leaves(k, (-w, z0, w, z1), glass - GLASS, [-0.8, 0, 0.8], post=[0.045, 0.08, 0.045], frame=0.05)
    for mat, a, b in (("stone", 0, z0 - 0.04), ("wall", z1, h)):     # plates below and above the glass, 1.6 m wide
        with k.use(mat):
            bar(k, -w, w, a, b, -out, 0)
            if k.level == "relief":
                for c in (-w, 0):
                    bar(k, c + g, c + w - g, a + g, b - (g if mat == "wall" else 0), -out - 0.012, -out)
    with k.use("frame"):                                             # sill of bent sheet
        bar(k, -w, w, z0 - 0.04, z0, -out - 0.035, 0)


@module("s60_three", cell=(3.3, 2.9), role="upper", tags=("slab60", "upper", "main", "top"))
def _(k):
    x0, z0, x1, z1 = opening(k, 0, 0.9, 2.1, 1.45, 0.1)
    if k.level == 1:
        return
    if k.level == "relief":
        with k.use("trim"):
            bar(k, -1.1, 1.1, 0, 0.86, -0.012, 0)
    sill(k, 2.18, 0.9, 0.04, 0.04, 0.1, "frame")
    leaves(k, (x0, z0 + LIFT, x1, z1), 0.1, [-0.35, 0.35], post=0.05)


@module("s60_two", cell=(2.8, 2.9), role="upper", tags=("slab60", "socreal", "house", "upper", "main", "top"))
def _(k):
    x0, z0, x1, z1 = opening(k, 0, 0.9, 1.5, 1.45, 0.1)
    if k.level == 1:
        return
    sill(k, 1.58, 0.9, 0.04, 0.04, 0.1, "frame")
    leaves(k, (x0, z0 + LIFT, x1, z1), 0.1, [0], post=0.04, frame=0.07, leaf=0.06)


# ---- prefabricated estates ----
PANEL = 0.08            # recess of the window in a bare panel


def panel_window(k, w, h, ow, xs, post, fixed=()):
    x0, z0, x1, z1 = opening(k, 0, 0.85, ow, 1.35, PANEL)
    if k.level == 1:
        return
    joints(k, w, h, holes=[shapely.box(x0, z0, x1, z1)])
    sill(k, ow + 0.06, 0.85, 0.03, 0.04, PANEL, "frame")
    leaves(k, (x0, z0 + LIFT, x1, z1), PANEL, xs, post=post, frame=0.055, leaf=0.055, fixed=fixed)


@module("pan_two", cell=(3.0, 2.75), role="upper", tags=("panel", "upper", "main", "top"))
def _(k):
    panel_window(k, 3.0, 2.75, 1.68, [-0.84 + 1.68 * 0.62], 0.05)


@module("pan_three", cell=(3.4, 2.75), role="upper", tags=("panel", "upper", "main", "top"))
def _(k):
    panel_window(k, 3.4, 2.75, 2.1, [-0.45, 0.45], 0.05, fixed=(1,))


@module("pan_small", cell=(2.4, 2.75), role="upper", tags=("panel", "upper", "main", "top"))
def _(k):
    panel_window(k, 2.4, 2.75, 0.9, [], 0)


@module("pan_blank", cell=(3.0, 2.75), role="blind", tags=("panel", "blind"))
def _(k):
    joints(k, 3.0, 2.75)


def loggia_parapet(k, w, z0=0.1, z1=1.1):
    """Steel frame with a coloured sheet in front of the slab."""
    if k.level == 1:
        return
    a = w / 2
    with k.use("trim"):
        bar(k, -a, a, z0 + 0.05, z1 - 0.02, -0.02, 0)
    with k.use("iron"):
        for x in (-a + 0.02, -a / 3, a / 3, a - 0.02):
            bar(k, x - 0.02, x + 0.02, z0, z1, -0.045, 0)
        bar(k, -a, a, z0, z0 + 0.04, -0.045, 0)


@module("pan_loggia", cell=(3.0, 2.75), role="balcony", special="iron", tags=("panel", "balcony"))
def _(k):
    deep, a = 1.2, 1.3
    x0, z0, x1, z1 = opening(k, 0, 1.12, 2 * a, 1.48, deep)          # only the part above the parapet is a hole
    loggia_parapet(k, 2 * a)
    if k.level == 1:
        return
    joints(k, 3.0, 2.75, holes=[shapely.box(-a, 0.1, a, z1)])
    with k.use("iron"):
        bar(k, -a, a, 1.1, 1.15, -0.05, 0.02)
    with k.use("wall"):
        level(k, 0.1, -a, a, 0, deep)
        for s in k.mirrored("x"):
            k.face([[a, 0, 0.1], [a, 0, z0], [a, deep, z0], [a, deep, 0.1]])
        back = shapely.box(-a, 0.1, a, z1).difference(shapely.union_all([shapely.box(-1.2, 0.85, 0.1, 2.25), shapely.box(0.35, 0.1, 1.15, 2.25)]))
        front(k, back, deep, deep + 0.06)
    leaves(k, (-1.2, 0.85, 0.1, 2.25), deep + 0.05, [-0.4], post=0.05)
    leaves(k, (0.35, 0.1, 1.15, 2.25), deep + 0.05, [])


@module("pan_loggia_glazed", cell=(3.0, 2.75), role="balcony", special="iron", tags=("panel", "slab60", "balcony"))
def _(k):
    x0, z0, x1, z1 = opening(k, 0, 1.12, 2.6, 1.4, 0.06)
    loggia_parapet(k, 2.6)
    if k.level == 1:
        return
    joints(k, 3.0, 2.75, holes=[shapely.box(-1.3, 0.1, 1.3, z1)])
    leaves(k, (x0, z0, x1, z1), 0.06, [-0.65, 0, 0.65], post=0.05, frame=0.05)


@module("pan_stair", cell=(3.0, 2.75), role="stair", tags=("panel", "slab60", "stair"))
def _(k):
    x0, z0, x1, z1 = opening(k, 0, 0.2, 1.4, 2.35, 0.08)
    if k.level == 1:
        return
    f, b = 0.05, 0.03
    lights = [shapely.box(x0 + (0.7 * i if i else f) + (b / 2 if i else 0), z0 + (h0 if h0 else f) + (b / 2 if h0 else 0), x0 + (0.7 - b / 2 if i == 0 else 1.4 - f), z0 + (h1 - b / 2 if h1 < 2.3 else 2.35 - f))
              for i in (0, 1) for h0, h1 in ((0, 0.6), (0.6, 1.2), (1.2, 1.8), (1.8, 2.35))]
    with k.use("frame"):
        front(k, shapely.box(x0, z0, x1, z1).difference(shapely.union_all(lights)), 0.08, 0.11)
    pane(k, x0, x1, z0, z1, 0.11)


# ---- flats after 1990 ----
@module("new_two", cell=(3.4, 2.95), role="upper", tags=("new_res", "upper", "main", "top"))
def _(k):
    x0, z0, x1, z1 = opening(k, 0, 0.85, 1.7, 1.45, 0.14)
    if k.level == 1:
        return
    sill(k, 1.76, 0.85, 0.03, 0.04, 0.14, "frame")
    leaves(k, (x0, z0 + LIFT, x1, z1), 0.14, [0], post=0.03, frame=0.05, leaf=0.05)


@module("new_french", cell=(2.6, 2.95), role="upper", special="iron", tags=("new_res", "upper", "main", "top"))
def _(k):
    x0, z0, x1, z1 = opening(k, 0, 0.08, 1.1, 2.35, 0.16)
    if k.level == 1:
        return
    sill(k, 1.16, 0.08, 0.03, 0.04, 0.16, "frame")
    leaves(k, (x0, z0 + LIFT, x1, z1), 0.16, [])
    with k.use("iron"):
        k.railing([(-0.58, -0.03), (0.58, -0.03)], 1.0, 0.12, "bars")


@module("new_colour", cell=(3.4, 2.95), role="upper", tags=("new_res", "upper", "main", "top"))
def _(k):
    x0, z0, x1, z1 = opening(k, -0.45, 0.85, 1.4, 1.45, 0.14)
    if k.level == 1:
        return
    sill(k, 2.46, 0.85, 0.03, 0.04, 0.0, "frame", x=0.05)
    sill(k, 1.4, 0.85, 0.03, 0.0, 0.14, "frame", x=-0.45)
    leaves(k, (x0, z0 + LIFT, x1, z1), 0.14, [-0.45], post=0.03, frame=0.05, leaf=0.05)
    if k.level == "relief":
        with k.use("trim"):
            bar(k, 0.27, 1.25, 0.87, 2.28, -0.012, 0)


@module("new_loggia", cell=(3.4, 2.95), role="balcony", special="iron", tags=("new_res", "balcony"))
def _(k):
    deep, a, edge = 1.5, 1.55, 1.7
    x0, z0, x1, z1 = opening(k, 0, 1.05, 2 * a, 1.58, deep)          # above the parapet
    if k.level == 1:
        return
    with k.use("trim"):                                              # edges of the slabs below and above
        bar(k, -edge, edge, 0, 0.08, -0.02, 0)
        bar(k, -edge, edge, 2.73, 2.95, -0.02, 0)
    pane(k, -a, a, 0.12, 1.02, -0.012)
    with k.use("iron"):
        bar(k, -a, a, 1.02, 1.06, -0.03, 0.02)
        bar(k, -a, a, 0.09, 0.12, -0.03, 0)
    with k.use("wall"):
        level(k, 0.08, -a, a, 0, deep)
        for s in k.mirrored("x"):
            k.face([[a, 0, 0.08], [a, 0, z0], [a, deep, z0], [a, deep, 0.08]])
        front(k, shapely.box(-a, 0.08, a, z1).difference(shapely.box(-1.2, 0.1, 1.2, 2.35)), deep, deep + 0.06)
    leaves(k, (-1.2, 0.1, 1.2, 2.35), deep + 0.05, [0], post=0.03, frame=0.05)


# ---- offices ----
@module("off_curtain", cell=(3.0, 3.5), role="upper", tags=("new_office", "upper", "main", "top", "ground"))
def _(k):
    if k.level == 1:
        return
    w, h, glass, cap = 1.5, 3.5, -0.02, -0.07
    pane(k, -w, w, 0.94, h, glass)
    with k.use("frame"):
        bar(k, -w, w, 0, 0.94, glass, 0)
        for a, b in ((-w, -w + 0.025), (-0.025, 0.025), (w - 0.025, w)):
            bar(k, a, b, 0, h, cap, 0)
        for z in (0.0, 0.915, h - 0.025):
            bar(k, -w, w, z, z + (0.05 if z else 0.025) if z < 3 else h, cap + 0.03, 0)


@module("off_punched", cell=(2.7, 3.5), role="upper", tags=("new_office", "new_res", "upper", "main", "top"))
def _(k):
    x0, z0, x1, z1 = opening(k, 0, 0.8, 1.5, 1.9, 0.22)
    if k.level == 1:
        return
    if k.level == "relief":
        g = 0.006
        with k.use("wall"):
            for a, b, c, d in ((-1.35, 1.35, 0, 0.8), (-1.35, 1.35, 2.7, 3.5)):
                for u, v in ((a, x0), (x0, x1), (x1, b)):
                    bar(k, u + g, v - g, c + g, d - g, -0.01, 0)
            for u, v in ((-1.35, x0), (x1, 1.35)):
                for c, d in ((0.8, 1.75), (1.75, 2.7)):
                    bar(k, u + g, v - (g if v > 1 else 0), c + g, d - g, -0.01, 0)
    sill(k, 1.5, 0.8, 0.03, 0.03, 0.22, "frame")
    leaves(k, (x0, z0 + LIFT, x1, z1), 0.22, [-0.75 + 1.5 * 0.7], post=0.05, frame=0.05, fixed=(0,))
