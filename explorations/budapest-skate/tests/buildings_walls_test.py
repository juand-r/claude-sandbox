"""python tests/buildings_walls_test.py      kinds of walls (pipeline/buildings_walls.py), on small invented blocks"""
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import buildings_walls as W  # noqa: E402


def kinds(polys, style="eclectic", street=(), free=()):
    """(house, direction in which the wall looks) -> kind.  street, free: pairs of house and direction"""
    edges = W.Edges(np.array(polys, dtype=object))
    c = W.covers(np.array(polys, dtype=object), edges, np.ones(len(polys), bool))
    covered = np.bincount(c[:, 0].astype(int), c[:, 2] - c[:, 1], len(edges.length))
    way = [(int(i), "ESWN"[int(round(np.degrees(np.arctan2(-r[1], r[0])) / 90)) % 4]) for i, r in zip(edges.owner, edges.right)]
    of = lambda pairs: np.array([w in pairs for w in way])
    return dict(zip(way, W.sides(edges, [{"style": style}] * len(polys), covered, of(street), of(free)).tolist()))


ROW = [shapely.orient_polygons(shapely.box(20 * k, 0, 20 * k + 20, 12)) for k in range(3)]                 # as buildings_geom.py leaves them: the outside is on the right


def test_row_at_a_street():
    k = kinds(ROW, street={(0, "S"), (1, "S"), (2, "S")}, free={(1, "N"), (1, "S")})
    assert k[1, "S"] == W.STREET and k[1, "N"] == W.YARD


def test_row_at_a_square():
    """No street line before the middle house, but open ground: that side is its front, not a courtyard."""
    k = kinds(ROW, street={(0, "S"), (2, "S")}, free={(1, "S")})
    assert k[1, "S"] == W.STREET and k[1, "N"] == W.YARD
    k = kinds(ROW, street={(0, "S"), (2, "S")})
    assert k[1, "S"] == k[1, "N"] == W.YARD                        # a house in the back of a courtyard stays one


def test_side_of_a_gap():
    k = kinds(ROW[:2], street={(0, "S"), (1, "S")}, free={(1, "E")})
    assert k[1, "E"] == W.PARTY and k[1, "N"] == W.YARD


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
