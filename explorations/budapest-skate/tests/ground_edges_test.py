"""Where a landmark brings its own floor the ground ends; its edge is closed, or one sees the sky under the paving.  python tests/ground_edges_test.py"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import pack_ground
import packlib as P

GATE = (-29.29, 14.18), (-32.5, 3.21)                              # edge of the square at the gate of the Fisherman's Bastion, in the frame of the model (landmarks/fishermans_bastion.py)
PLACE, YAW = (-403.22, 491.09), 111                                # of the model


def test_the_lower_side_lies_on_the_right():
    """Two triangles over the edge 0-1: the first lies on its left (n > 0), the second on its right."""
    at, faces = np.array([[0, 0], [1, 0], [0, 1], [0, -1]]), np.array([[0, 1, 2], [1, 0, 3]])
    a, b, edge, _, _ = pack_ground.pairs(faces, 4)
    for upper in (0, 1):
        high = np.arange(2) == upper
        p, q, land = pack_ground.ends(high, ~high, a, b, edge)
        d, to = (at[q] - at[p])[0], at[faces[1 - upper]].mean(0) - at[p][0]
        assert len(p) == 1 and land[0] == upper and d[0] * to[1] - d[1] * to[0] < 0, (upper, d, to)


def test_no_gap_under_the_square_at_the_gate_of_the_bastion():
    v = pack_ground.Ground().region(-1, 0)[0].astype(np.int64)
    kind = v[:, 4] & 65535
    v = v[(kind & 255 == P.GROUND_CODE["kerb"]) & (kind >> 8 & pack_ground.VERTICAL > 0)].reshape(-1, 4, 6)      # corners of each upright face: low p, low q, high q, high p
    e, n, h = v[..., 0] * P.XY_UNIT - 0.5 * P.REGION, 0.5 * P.REGION - v[..., 1] * P.XY_UNIT, (v[..., 2] & 65535) * P.Y_UNIT
    c, s = np.cos(np.radians(YAW)), np.sin(np.radians(YAW))
    p, q = (np.array([PLACE[0] + x * c - y * s, PLACE[1] + x * s + y * c]) for x, y in GATE)
    long = np.hypot(*(q - p))
    d = (q - p) / long
    along, off = (e - p[0]) * d[0] + (n - p[1]) * d[1], np.abs((n - p[1]) * d[0] - (e - p[0]) * d[1])
    k = ((off < 0.05) & (along > -0.05) & (along < long + 0.05)).all(1)
    closed = np.abs(along[k, 1] - along[k, 0]).sum()
    assert closed > long - 0.1, f"only {closed:.1f} of {long:.1f} m of the edge are closed"
    assert (h[k, 3] - h[k, 0] > pack_ground.EDGE - 0.02).all()


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test(); print("ok", name)
