"""The strap of a shoulder bag lies on the clothes: no loop in the air at the back or the belly, and not lost inside a thick jacket.  python tests/test_people_straps.py"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "pipeline/people"), str(ROOT / "pipeline")]
import wardrobe as W
from figure import Figure

GAP = 0.025                                                        # m of air that may be between the strap and the thinnest top
STEPS = np.linspace(0, 0.3, 301)


def outside(shape, x, y, side):
    """How far a shape reaches from the middle of the body to the back (side 1) or the front (-1), inner and outer end; None where it is not."""
    z = STEPS[shape(np.column_stack([np.full(301, x), np.full(301, y), side * STEPS])) < 0]
    return (z.min(), z.max()) if len(z) else None


def test_the_strap_lies_on_the_clothes():
    g = Figure("woman")
    u, hip = g.tall / 1.78, g.hip[1]
    strap = W.shoulder_bag(g)[1].shape
    for side in (1, -1):
        inner, outer = outside(strap, -0.10 * u, hip + 0.245, side)
        for top in ("tee", "jumper", "coat", "puffer"):
            cloth = outside(getattr(W, "top_" + top)(g)[0].shape, -0.10 * u, hip + 0.245, side)[1]
            print(f"{top}, {'back' if side > 0 else 'front'}: air {100 * (inner - cloth):.1f} cm, seen {100 * (outer - cloth):.1f} cm")
            assert inner - cloth < GAP, f"{top}: the strap hangs {100 * (inner - cloth):.1f} cm in the air"
            assert outer - cloth > 0, f"{top}: the strap is inside the cloth"


if __name__ == "__main__":
    test_the_strap_lies_on_the_clothes()
    print("ok")
