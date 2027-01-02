"""Facade pieces for offices, schools, clinics and other public buildings of 1957 to 1990 (pub_).

Drawn after photographs of such houses in Budapest (docs/sources/houses_kinds.md names them).  Four ways to build a front came up again and again:
  pub_band    window bands over the whole length, and between them smooth parapets in the colour and stuff of the wall: plaster, washed concrete, brick, tiles
  pub_panel   a light curtain of aluminium posts: window above, coloured sheet (trim) below
  pub_grid    a concrete grid that stands out of the front, with a large window in each field
  pub_ribs    upright ribs over the whole height, narrow windows and dark fields between them
s60_ribbon (modern.py) is the same band with slabs of stone, off_punched and s60_three are the single windows of these years.

All four touch their neighbours; the three rules for that stand at the head of modern.py.
"""
from modules.base import module
from modules.modern import GLASS, bar, leaves

PUBLIC = ("slab60", "upper", "main", "top", "office")
HIGH = 3.3              # storey of an office


@module("pub_band", cell=(3.2, HIGH), role="upper", tags=PUBLIC)
def _(k):
    if k.level == 1:
        return
    w, z0, z1, out, glass = 1.6, 1.0, 2.55, 0.1, -0.02
    leaves(k, (-w, z0, w, z1), glass - GLASS, [-0.8, 0, 0.8], post=[0.05, 0.09, 0.05], frame=0.05)
    with k.use("wall"):
        bar(k, -w, w, 0, z0 - 0.03, -out, 0)
        bar(k, -w, w, z1, HIGH, -out, 0)
    with k.use("frame"):                                             # sill of bent sheet
        bar(k, -w, w, z0 - 0.03, z0, -out - 0.03, 0)


@module("pub_panel", cell=(3.0, HIGH), role="upper", tags=PUBLIC)
def _(k):
    if k.level == 1:
        return
    w, z0, z1, face, cap, post = 1.5, 0.98, 2.72, -0.03, -0.09, 0.03
    leaves(k, (-w, z0, w, z1), face - GLASS, [-0.48, 0, 1.02], post=[0.04, 2 * post, 0.04], frame=0.04, leaf=0.045, fixed=(1, 2))
    with k.use("trim"):                                              # coloured sheets
        for a, b in ((-w + post, -post), (post, w - post)):
            bar(k, a, b, 0.06, z0 - 0.05, face, 0)
            bar(k, a, b, z1 + 0.05, HIGH, face, 0)
    with k.use("frame"):
        for a, b in ((-w, -w + post), (-post, post), (w - post, w)):
            bar(k, a, b, 0, HIGH, cap, 0)
        for a, b in ((0, 0.06), (z0 - 0.05, z0), (z1, z1 + 0.05)):
            bar(k, -w, w, a, b, cap + 0.02, 0)


@module("pub_grid", cell=(3.6, HIGH), role="upper", tags=PUBLIC)
def _(k):
    w, half, slab, out, face = 1.8, 0.15, 0.3, 0.32, -0.02
    with k.use("wall"):
        for a, b in ((-w, -w + half), (w - half, w)):
            bar(k, a, b, 0, HIGH, -out, 0)
        bar(k, -w + half, w - half, 0, slab, -out, 0)
    if k.level == 1:
        return
    a, low = w - half, 1.05
    with k.use("trim"):                                              # field below the window
        bar(k, -a, a, slab, low - 0.05, face, 0)
    leaves(k, (-a, low - 0.05, a, 2.62), face - GLASS, [-a / 2, 0, a / 2], post=[0.05, 0.08, 0.05], frame=0.05)
    leaves(k, (-a, 2.62, a, HIGH), face - GLASS, [0], post=0.08, frame=0.05, leaf=0.03, fixed=(0, 1))      # top lights


@module("pub_ribs", cell=(3.0, HIGH), role="upper", tags=PUBLIC)
def _(k):
    w, half, out, face, z0, z1 = 1.5, 0.08, 0.3, -0.02, 0.95, 2.6
    with k.use("wall"):
        for a, b in ((-w, -w + half), (-half, half), (w - half, w)):
            bar(k, a, b, 0, HIGH, -out, 0)
    if k.level == 1:
        return
    for a, b in ((-w + half, -half), (half, w - half)):
        with k.use("trim"):
            bar(k, a, b, 0, z0 - 0.03, face - 0.02, 0)
            bar(k, a, b, z1, HIGH, face - 0.02, 0)
        leaves(k, (a, z0, b, z1), face - GLASS, [], frame=0.06, leaf=0.05)
        with k.use("frame"):
            bar(k, a, b, z0 - 0.03, z0, face - 0.05, 0)
