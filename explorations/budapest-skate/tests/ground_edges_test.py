"""Where a landmark brings its own floor the ground ends; its edge is closed, or one sees the sky under the paving.  python tests/ground_edges_test.py"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import ground_look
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
    ground = pack_ground.Ground()
    v, corner, tiles = ground.region(-1, 0)
    ground.mesher.close()
    v = every = v.astype(np.int64)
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
    # the level paving behind the edge is paving, not the stone of a bank
    faces = (corner.astype(int) + np.repeat(tiles[:, 0], tiles[:, 3])).reshape(-1, 3)
    e, n, look = every[:, 0] * P.XY_UNIT - 0.5 * P.REGION, 0.5 * P.REGION - every[:, 1] * P.XY_UNIT, every[:, 5] & 255
    along, off = (e - p[0]) * d[0] + (n - p[1]) * d[1], np.abs((n - p[1]) * d[0] - (e - p[0]) * d[1])
    near = ((off < 2.0) & (along > -0.5) & (along < long + 0.5) & (kind >> 8 & pack_ground.VERTICAL == 0))[faces].all(1)
    a, b, c = faces[near].T
    size = np.abs((e[b] - e[a]) * (n[c] - n[a]) - (e[c] - e[a]) * (n[b] - n[a])) / 2
    stone = size[look[a] == ground_look.NUMBER["masonry"]].sum()
    assert size.sum() > 5 and stone < 0.2, f"{stone:.1f} of {size.sum():.1f} m2 behind the edge are stone"


def test_level_paving_beside_a_drop_is_not_drawn_as_a_slope():
    """Points 1 m apart: a square, level up to its edge at x = 6; east of a line x = 12 a hillside of 40 percent begins.  The normals of the terrain, taken over 8 m, lean at the edge and beside the hill."""
    i, j = np.meshgrid(np.arange(25), np.arange(7))
    e, n = i.ravel().astype(float), j.ravel().astype(float)
    h = np.maximum(e - 12, 0) * 0.4
    at = lambda x, y: y * 25 + x
    faces = np.array([q for y in range(6) for x in range(24) for q in ([at(x, y), at(x + 1, y), at(x + 1, y + 1)], [at(x, y), at(x + 1, y + 1), at(x, y + 1)])])
    lean = np.where(e < 6, 0.45, np.where(e > 8, -np.clip((e - 4) / 16, 0, 1) * 0.37, 0.0))
    ne, nn = pack_ground.upright(lean, np.zeros(len(e)), np.column_stack([e, n, h]), faces)
    flat = e[faces].max(1) <= 12
    assert np.abs(ne[flat]).max() < 1e-9 and not nn.any(), "level ground, right up to the hill"
    assert (ne[~flat] == lean[faces[~flat]]).all(), "the hill keeps its smooth normals"
    ne, _ = pack_ground.upright(np.full(len(e), 0.03), np.zeros(len(e)), np.column_stack([e, n, h * 0]), faces)
    assert (ne == 0.03).all(), "small differences stay as they are"


def test_slope_of_an_area():
    """Two areas: a level square, and one whose larger half climbs 1 in 1"""
    xyz = np.array([[0.0, 0, 5], [4, 0, 5], [4, 4, 5], [0, 4, 5], [8, 0, 9], [8, 4, 9]])
    s = pack_ground.slopes(xyz, np.array([[0, 1, 2], [0, 2, 3], [1, 4, 5], [1, 5, 2]]), np.array([0, 0, 1, 1]), 3)
    assert np.allclose(s, [0, 2 ** -0.5, 0])


def test_corners_are_shared_only_where_their_normals_are_equal():
    """Two faces with the edge 1-2 in common: with equal normals four corners are stored, with another normal on the second face six"""
    e, n, two = np.array([0.0, 4, 4, 8]), np.array([0.0, 0, 4, 4]), np.array([[0, 1, 2], [1, 3, 2]])
    for lean, corners in ((0.0, 4), (0.3, 6)):
        m = pack_ground.Mesh(0, 0)
        ne = np.array([[0.0] * 3, [lean] * 3])
        m.surface(e, n, np.zeros((2, 3), int), ne, np.zeros((2, 3)), two, np.zeros(2, int), np.zeros(2, int), np.zeros(2, int), np.zeros(2, int))
        v, f, _ = m.finish()
        assert len(v) == corners and len(f) == 6, (len(v), corners)



if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test(); print("ok", name)
