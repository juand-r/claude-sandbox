"""python -m pytest tests/test_tree_shapes.py   or   python tests/test_tree_shapes.py

The shapes of the trees (pipeline/trees): crowns in masses are no balls, all leaves hang on wood, and the light mesh has the outline of the near one."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1] / "pipeline"
sys.path[:0] = [str(ROOT), str(ROOT / "trees")]
import build  # noqa: E402
import species as S  # noqa: E402
import twigs  # noqa: E402

SHAPES = ["maple_s", "small_s", "vase_s", "lime_m", "oak_l"]        # the commonest ones, and one of each size
CELL = 48                                                          # cells over the height of a tree in the outlines below
MODELS = {}


def model(name):
    if name not in MODELS:
        MODELS[name] = build.model((list(S.MODELS).index(name), name))
    return MODELS[name]


def places(m, level):
    """Middles and sizes of the cards in metres, the foot of the tree at the origin."""
    c, box = m[f"card{level}"].astype(float), m["meta"]["box"]
    e = m[f"cinfo{level}"][:, :2] / 127.5 - 1
    y = 1 - np.abs(e).sum(1)
    e = e + np.where(e >= 0, -1, 1) * np.maximum(-y, 0)[:, None]
    along = np.column_stack([e[:, 0], y, e[:, 1]])
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    size = c[:, 3] / 65535 * box
    base = (c[:, :3] / 65535 - [0.5, 0.06, 0.5]) * box
    return base, base + along * (size * 0.5)[:, None], size


def outline(m, level, turn):
    """The crown from one side as cells that are covered (discs instead of twigs)."""
    _, p, size = places(m, level)
    unit = m["meta"]["height"] / CELL
    at = np.column_stack([p[:, 0] * np.cos(turn) + p[:, 2] * np.sin(turn), p[:, 1]]) / unit + [CELL, 4]
    x, y = np.meshgrid(np.arange(2 * CELL) + 0.5, np.arange(CELL + 8) + 0.5)
    seen = np.zeros(x.shape, bool)
    for (u, v), r in zip(at, size / unit * 0.36):
        seen |= (x - u) ** 2 + (y - v) ** 2 < r * r
    return seen


def test_crowns_are_no_balls():
    for name in SHAPES:
        share = []
        for turn in np.arange(4) * np.pi / 4:
            seen = outline(model(name), 0, turn)
            y, x = np.nonzero(seen)
            v, u = np.mgrid[: seen.shape[0], : seen.shape[1]]
            ball = ((u - (x.min() + x.max()) / 2) / (np.ptp(x) / 2)) ** 2 + ((v - (y.min() + y.max()) / 2) / (np.ptp(y) / 2)) ** 2 <= 1
            share.append((ball & seen).sum() / (ball | seen).sum())
        assert np.mean(share) < 0.82, (name, share)               # closed crowns, as they were at first, have 0.86 to 0.93
        assert np.ptp(share) > 0.01, (name, share)                # and it does not look the same from all sides


def test_the_light_mesh_has_the_same_outline():
    for name in SHAPES:
        for turn in (0.3, 1.9):
            a, b = (outline(model(name), level, turn) for level in (0, 1))
            assert (a & b).sum() / (a | b).sum() > 0.80, name


def test_leaves_hang_on_wood_that_is_drawn():
    for name in SHAPES:
        m = model(name)
        base, _, size = places(m, 0)
        node, box, at, wood = m["node0"].astype(float), m["meta"]["box"], 0, []
        for n, _ in m["path0"]:
            q = (node[at:at + n, :3] / 65535 - [0.5, 0.06, 0.5]) * box
            wood += [q[:-1] + (q[1:] - q[:-1]) * t for t in np.linspace(0, 1, 9)]
            at += n
        wood = np.concatenate(wood)
        far = np.array([np.sqrt(((wood - p) ** 2).sum(1).min()) for p in base])
        assert (far > 2.5 * size.mean()).mean() < 0.01, (name, np.sort(far)[-20:])          # twigs thinner than a centimetre are part of the card


def test_no_twig_of_the_light_mesh_hangs_in_the_air():
    """In winter one sees it: the boughs of large trees ended up to 11 m before their twigs."""
    for name in SHAPES + ["plane_l", "poplar_l"]:
        m = model(name)
        base, _, size = places(m, 1)
        node, box, at, wood = m["node1"].astype(float), m["meta"]["box"], 0, []
        for n, _ in m["path1"]:
            q = (node[at:at + n, :3] / 65535 - [0.5, 0.06, 0.5]) * box
            wood += [q[:-1] + (q[1:] - q[:-1]) * t for t in np.linspace(0, 1, 9)]
            at += n
        wood = np.concatenate(wood)
        far = np.array([np.sqrt(((wood - p) ** 2).sum(1).min()) for p in base])
        assert far.max() < 0.9 * size.mean(), (name, far.max(), size.mean())                # mesh.LOOSE along the wood, and the bends that are left out
        assert m["meta"]["tris1"] < 2200, (name, m["meta"]["tris1"])


def test_a_far_twig_is_as_bright_as_near_ones():
    for kind in ("maple", "willow"):                                # one built from a branch, one from a curtain
        p = twigs.leaf_layer(kind)
        half, light = len(p) // 2, []
        for cell in (p[half:, :half], p[half:, half:], p[:half, :half], p[:half, half:]):
            leaf = (cell[..., 3] > 0.5) & (cell[..., 0] > twigs.WOOD_MAX)
            light.append((cell[..., 0][leaf] - twigs.LEAF_MIN).mean())
        assert abs(light[3] / np.mean(light[:3]) - 1) < 0.05, (kind, light)              # with 0.88 trees turned darker where the light mesh took over


def test_a_shape_has_the_height_and_width_it_is_scaled_by():
    for name in SHAPES:
        habit, m = S.MODELS[name][0], model(name)
        _, p, _ = places(m, 0)
        assert 0.90 < p[:, 1].max() / habit.height < 1.08, (name, p[:, 1].max())
        reach = np.sqrt((p[:, 0] ** 2 + p[:, 2] ** 2).mean()) / habit.radius                 # a disc of the crown's radius has 0.71
        assert 0.62 < reach < 0.84, (name, reach)


def test_every_species_has_a_shape():
    for code, (key, shapes, _) in S.LOOKS.items():
        assert shapes and len(set(shapes)) == len(shapes) and all(s in S.MODELS for s in shapes), (code, key)
    assert {s for _, shapes, _ in S.LOOKS.values() for s in shapes} == set(S.MODELS), "a shape that nobody uses costs bytes"


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
