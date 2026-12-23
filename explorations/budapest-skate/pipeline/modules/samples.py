"""Three pieces that show how the format is used.  The authors of the real ones replace them."""
from kit import arched, rect
from modules.base import module


@module("sample_pediment", cell=(3.0, 3.9), role="upper", tags=("eclectic", "rich"))
def _(k):
    o = k.window(rect(0, 0.75, 1.15, 2.25))
    k.surround(o, w=0.2, d=0.08, mat="trim")
    with k.use("trim"):
        for s in k.mirrored("x"):
            k.box(0.16, 0.2, 0.34, 0.66, -0.1, 3.02, bottom=True)
        with k.at(0, 0.02, 3.4):
            k.pediment(1.45, 0.34, 0.04, out=0.2, t=0.09)
        k.box(1.7, 0.16, 0.12, 0, -0.08, 0.5, bottom=True)
        if k.level == "relief":
            for i in range(5):
                k.box(0.12, 0.05, 0.3, (i - 2) * 0.3, -0.025, 0.14)


@module("sample_arch", cell=(3.2, 4.4), role="gate", special="wood")
def _(k):
    p = k.opening(arched(0, 0.0, 2.2, 3.7), depth=0.45)
    if k.level != 1:
        k.joinery(p, 0.45, [0], [2.55], [], frame=0.12, mat="wood")
        with k.use("wood"):
            for s in k.mirrored("x"):
                for z, h in ((0.1, 0.9), (1.1, 1.35)):
                    k.box(0.8, 0.05, h, 0.55, 0.45, z, bottom=True)
        with k.use("trim"), k.at(0, -0.07, 0):
            k.arch(2.2, 3.7, 0.28, 0.07)


@module("sample_balcony", cell=(3.0, 3.9), role="balcony", special="iron")
def _(k):
    o = k.window(rect(0, 0.1, 1.2, 2.9), transom=0.76)
    k.surround(o, w=0.16, d=0.06, mat="trim", sill=False)
    with k.use("stone"):
        k.box(2.3, 0.95, 0.16, 0, -0.475, -0.02 + 0.02, bottom=True)
        for s in k.mirrored("x"):
            k.box(0.2, 0.8, 0.02, 0.85, -0.4, 0.0, bottom=True)
    with k.use("iron"):
        path = [(-1.1, 0), (-1.1, -0.9), (1.1, -0.9), (1.1, 0)]
        k.fence(path, 0.95, 0.16, step=0.13 if k.level == "relief" else 0.3, bar=0.02)
