"""python -m pytest tests/test_kit.py   or   python tests/test_kit.py

Every primitive must look outwards: rays from outside may only hit front faces, and closed solids must have the right volume."""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
from kit import Kit, arched, gapped, pointed, rect, round_, segmental  # noqa: E402
from kit.kit import oct_bytes  # noqa: E402

SQ = [(-3, -2), (3, -2), (3, 2), (-3, 2)]
CLOSED = {
    "box": (lambda k: k.box(2, 3, 4, bottom=True), 24),
    "prism": (lambda k: k.prism(SQ, 0, 2, bottom=True), 48),
    "lathe": (lambda k: k.lathe([(0, 0), (1, 0), (1, 2), (0, 2)], 64), 2 * math.pi),
    "sphere": (lambda k: k.sphere(1, n=48), 4 / 3 * math.pi),
    "cone": (lambda k: k.lathe([(0, 0), (1, 0), (0, 3)], 64), math.pi),
    "tube": (lambda k: k.tube([(0, 0, 0), (0, 0, 3)], 0.5, 48), 0.75 * math.pi),
    "beam": (lambda k: k.beam((0, 0, 0), (3, 1, 2), 0.5, 0.4), 0.2 * math.sqrt(14)),
    "plate": (lambda k: k.plate(rect(0, 0, 2, 3)[0].difference(round_(0, 1.5, 0.5, n=64)[0]), 0.5), 0.5 * (6 - math.pi / 4)),
    "round arch": (lambda k: k.arch(2, 3, 0.4, 0.5, n=48), 0.5 * (math.pi / 2 * (1.4 ** 2 - 1) + 2 * 0.4 * 2)),
    "moulding with ends": (lambda k: k.sweep([(0, 0), (1, 0), (1, 2), (0, 2), (0, 0)], [(0, 0), (4, 0), (4, 5)]), 2 * (4 + 5 + 1)),
    "blobs": (lambda k: k.blobs([(0, 0, 1, 1, 1, 1)], 0.06), 4 / 3 * math.pi),
    "mirrored box": (lambda k: [k.box(2, 1, 1, 3, bottom=True) for _ in k.mirrored("x")], 4),
    "stairs": (lambda k: (k.stairs(2, 4, 0.2, 0.3), k.face([[1, 1.2, 0], [-1, 1.2, 0], [-1, 1.2, 0.8], [1, 1.2, 0.8]]), k.flat([(-1, 0), (1, 0), (1, 1.2), (-1, 1.2)], 0, up=False)), 2 * 0.3 * 0.2 * 10),
}
OUTWARD = {                                                         # open shapes: direction in which the sum of the face normals must point
    "wall": (lambda k: k.wall(4, 3, [rect(1, 1, 1, 1), arched(3, 1, 0.8, 1.5)], depth=0), (0, -1, 0)),
    "hip_roof": (lambda k: k.hip_roof(SQ, 2), (0, 0, 1)), "gable_roof": (lambda k: k.gable_roof(4, 6, 2, ends=False), (0, 0, 1)), "pyramid": (lambda k: k.pyramid(SQ, 3), (0, 0, 1)),
    "frustum": (lambda k: k.frustum(SQ, 2, 0.6), (0, 0, 1)), "dome": (lambda k: k.dome(3, ribs=6), (0, 0, 1)), "pediment": (lambda k: k.pediment(6, 2, 3), (0, -0.3, 1)),
}


def volume(k):
    v, n, uv, aux, f, m, s = k.arrays()
    p = v[f]
    return float(np.einsum("ij,ij->i", p[:, 0], np.cross(p[:, 1], p[:, 2])).sum() / 6)


def new():
    k = Kit()
    k.material("a", "#ffffff"); k.material("glass", "#202020", kind="window"); k.material("door", "#503020")
    return k


def test_arches_of_every_kind():
    for kind in ("round", "pointed", "segmental"):
        for w, h in ((2.2, 3.7), (1.0, 1.2), (3.0, 2.0)):
            k = new(); k.arch(w, h, 0.28, 0.07, kind=kind)
            assert len(k.arrays()[4]) > 10, f"{kind} arch {w} x {h} is empty"


def test_volume():
    for name, (f, want) in CLOSED.items():
        k = new(); f(k)
        assert abs(volume(k) / want - 1) < 0.03, f"{name}: volume {volume(k):.3f}, expected {want:.3f}"


def test_normals_agree_with_faces():
    for name, (f, _) in {**CLOSED, **OUTWARD}.items():
        k = new(); f(k)
        v, n, uv, aux, t, m, s = k.arrays()
        p = v[t]
        fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        assert ((fn * n[t].mean(1)).sum(1) > 0).all(), f"{name}: normals and winding disagree"


def test_open_shapes_look_outwards():
    for name, (f, want) in OUTWARD.items():
        k = new(); f(k)
        v, n, uv, aux, t, m, s = k.arrays()
        p = v[t]
        d = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]).sum(0)
        assert d @ np.array(want) > 0.8 * np.linalg.norm(d) * np.linalg.norm(want), f"{name}: looks towards {d}"


def test_reveals_look_into_the_opening():
    for o in (rect(0, 1, 2, 2), arched(0, 1, 2, 3), pointed(0, 1, 2, 3), segmental(0, 1, 2, 2), round_(0, 2, 1)):
        k = new(); k.wall(6, 5, [o], depth=0.5, x=-3)
        v, n, uv, aux, t, m, s = k.arrays()
        p = v[t]; c = p.mean(1); fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        side = np.ptp(p[:, :, 1], axis=1) > 0.1
        mid = np.array([0, 0, o[0].centroid.y])
        assert side.any() and ((fn[side] * (mid - c[side]))[:, [0, 2]].sum(1) > 0).all()


def test_no_sheet_where_an_opening_goes_on():
    """A door through a plinth and the wall above it: at the border between the two walls nothing lies across the opening."""
    k = new()
    door = [arched(2, 0.2, 1.6, 3.0, "door")]
    k.wall(4, 1.5, door); k.wall(4, 4, door, z=1.5)
    v, n, uv, aux, f, m, s = k.arrays()
    p = v[f]
    level = np.ptp(p[..., 2], axis=1) < 1e-6
    assert level.any() and not (level & (np.abs(p[:, 0, 2] - 1.5) < 1e-6)).any(), "only the threshold is level"


def test_plinth_stops_at_doors():
    wall = [(0, 0), (10, 0), (10, 6)]
    left = gapped(wall, [(4, 0, 2), (10, 3, 1)])
    ends = sorted(tuple(round(float(c), 1) for c in p) for q in left for p in (q[0], q[-1]))
    assert ends == [(0, 0), (3, 0), (5, 0), (10, 2.5), (10, 3.5), (10, 6)]
    ring = gapped([(0, 0), (4, 0), (4, 4), (0, 4)], [(2, 0, 1)], closed=True)
    assert len(ring) == 1 and len(ring[0]) == 6                    # goes on round the corner where the ring begins
    a, b = np.diff(np.array(ring[0]), axis=0)[:2]
    assert a[0] * b[1] - a[1] * b[0] > 0                           # in the direction of the wall, so that it stands outside


def test_railing_goes_round_a_corner():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline" / "landmarks"))
    from shared_group2 import _bend
    p = np.array([[0, 0], [8, 0], [8, -6]], float)                 # right turn: the railing on the left (outside) goes on past the corner by its distance, the one on the right stops before it
    assert abs(_bend(p, 1) + 1) < 1e-9 and abs(_bend(p[::-1], 1) - 1) < 1e-9
    assert abs(_bend(np.array([[0, 0], [4, 0], [9, 0]], float), 1)) < 1e-9


def test_level_place_returns_to_the_ground():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline" / "landmarks"))
    from shapely.geometry import box
    from shared_palace import eased
    z = [eased(box(0, 0, 2, 2), 10.0, 3.0, 1.0, 2 + d, 1) for d in (-1, 0, 5, 10, 12)]
    assert np.allclose(z, [3, 3, 2, 1, 1])


def test_octahedral_normals():
    r = np.random.default_rng(0).normal(size=(2000, 3)); r /= np.linalg.norm(r, axis=1)[:, None]
    e = oct_bytes(r).astype(float) / 127
    n = np.column_stack([e[:, 0], 1 - np.abs(e).sum(1), e[:, 1]]); t = np.maximum(-n[:, 1], 0)
    n[:, 0] -= np.where(n[:, 0] >= 0, t, -t); n[:, 2] -= np.where(n[:, 2] >= 0, t, -t); n /= np.linalg.norm(n, axis=1)[:, None]
    assert (n * r).sum(1).min() > math.cos(math.radians(1.5))


def test_split_keeps_area_and_orientation():
    from kit.kit import lit
    k = new()
    k.wall(30, 12, [rect(8, 2, 3, 5), arched(20, 1, 4, 8)]); k.box(4, 6, 5, 15, -5); k.flood(5, -8, 1, 80)
    a = k.arrays()
    b, light = lit(k, 0, 32)
    area = lambda q: np.cross(q[0][q[4][:, 1]] - q[0][q[4][:, 0]], q[0][q[4][:, 2]] - q[0][q[4][:, 0]])
    x, y = area(a), area(b)
    assert len(y) > len(x) and len(light) == len(b[0])
    assert np.allclose(x.sum(0), y.sum(0)) and abs(np.linalg.norm(x, axis=1).sum() / np.linalg.norm(y, axis=1).sum() - 1) < 1e-9
    n = b[1][b[4]].mean(1)
    assert ((y * n).sum(1) > 0).all()


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f(); print("ok", name)
