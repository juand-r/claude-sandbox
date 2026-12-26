"""python -m pytest tests/landmark_levels_test.py   or   python tests/landmark_levels_test.py

Light of corners inside other parts (landmark_light.py) and colours of the coarse levels (landmark_colours.py), on two small models made here."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import landmark_colours  # noqa: E402
import landmark_light  # noqa: E402
from kit import Kit  # noqa: E402
from kit import kit as K  # noqa: E402

UNIT = 0.002


def packed(build, sky=None, lod=0):
    """Corners and triangles of a model as in a file of the kit.  sky: function of the corners (x, y, z; z up) that gives the baked sky visibility, 1 everywhere without it"""
    k = Kit(lod)
    k.material("wall", (0.6, 0.6, 0.6))
    k.material("dark", (0.1, 0.1, 0.1))
    with k.use("wall"):
        build(k)
    model = k.arrays()
    light = np.zeros((len(model[0]), 3))
    light[:, 0] = 1 if sky is None else sky(model[0])
    v, f = K.pack(model, k.palette, UNIT, light)
    return v, f, k


def test_web_of_a_girder():
    """The web of a girder reaches 3 cm into its flanges: its corners get the light of its visible part, the flanges keep theirs"""
    def girder(k):
        k.box(20, 1.0, 0.3, 0, 0, 5.0, bottom=True)
        k.box(20, 0.6, 2.06, 0, 0, 5.27)
        k.box(20, 1.0, 0.3, 0, 0, 7.3, bottom=True)
    inside = lambda p: (np.abs(p[:, 1]) < 0.31)
    v, f, _ = packed(girder, lambda p: np.where(inside(p), 0.0, 0.5))
    web = (np.abs(v[:, 2] * UNIT) < 0.31) & (np.abs(landmark_light.normals(v)[:, 2]) > 0.9)       # its two sides; its top lies in the flange as a whole, and nobody sees it
    new, n = landmark_light.repaired(v, f, UNIT)
    before, after = landmark_light.light_bytes(v)[:, 1], landmark_light.light_bytes(new)[:, 1]
    assert n == web.sum() == 4 * 2 and (before[web] == 0).all(), (n, web.sum())
    assert (after[web] > 40).all(), after[web]                     # a wall that sees half of the sky and the ground has about 0.6 of 255
    assert (after[~web] == before[~web]).all()
    assert (new[:, :6] == v[:, :6]).all()                          # no geometry


def test_dark_corner_of_a_yard_stays_dark():
    """A corner that is dark because walls stand before it, and not because it lies inside one, keeps its light"""
    def yard(k):
        for x, y, w, d in ((-1.5, 0, 1, 4), (1.5, 0, 1, 4), (0, 1.5, 2, 1), (0, -1.5, 2, 1)):
            k.box(w, d, 30, x, y, 0)
    v, f, _ = packed(yard, lambda p: np.where((np.abs(p[:, :2]).max(1) < 1.01) & (p[:, 2] < 1), 0.0, 1.0))
    _, n = landmark_light.repaired(v, f, UNIT)
    assert n == 0


def test_colours_of_the_coarse_level():
    """The fine level has a dark band over half of its walls, the coarse one leaves it out: it must become as dark on the average, with a material of its own, and the fine level must not change"""
    def fine(k):
        k.box(10, 10, 5)
        with k.use("dark"):
            k.box(10.0, 10.0, 5, 0, 0, 5)
    a = {}
    for q, build in enumerate((fine, lambda k: k.box(10, 10, 10), lambda k: k.box(10, 10, 10))):
        a[f"v{q}"], a[f"i{q}"], k = packed(build)
    meta = {"unit": UNIT, "palette": k.palette, "min": [-5, 0, -5], "max": [5, 10, 5]}
    palette, corners, gaps = landmark_colours.matched(meta, a)
    for q in (1, 2):
        mean, worst, now, worst_now = gaps[q]
        assert mean > 10 and now < 5 and worst_now <= worst, gaps    # one colour cannot be right from the street and from the air, where the fine level shows a dark roof
        assert palette[landmark_light.light_bytes(corners[q])[0, 0]]["name"] == f"wall@{q}"
        assert (corners[q][:, :6] == a[f"v{q}"].reshape(-1, 8)[:, :6]).all()
    assert [p["name"] for p in palette[:2]] == ["wall", "dark"] and palette[0]["color"] == k.palette[0]["color"]


def test_lattice_is_no_sheet():
    """The far levels draw the bars of a girder as one sheet with a pattern of holes.  What one sees through the holes counts: as a closed sheet the bars were painted white, to match the bright wall behind them."""
    def girder(k, web):
        k.material("wall", (0.8, 0.8, 0.8))
        k.material("web", (0.2, 0.2, 0.2), pattern="lattice", size=(1.0, 1.0), line=0.1)
        with k.use("wall"):
            k.box(20, 0.2, 10, 0, 1.0, 0)
        with k.use("web"):
            web(k)

    def bars(k):
        for x in np.arange(-10, 10.1, 1.0):                        # as many bars as the pattern has
            k.beam((x, 0, 0), (x, 0, 10), 0.1, 0.1)
        for z in np.arange(0, 10.1, 1.0):
            k.beam((-10, 0, z), (10, 0, z), 0.1, 0.1)

    sheet = lambda k: k.face([(-10, 0, 0), (10, 0, 0), (10, 0, 10), (-10, 0, 10)])
    a = {}
    for q, web in enumerate((bars, sheet, sheet)):
        a[f"v{q}"], a[f"i{q}"], k = packed(lambda k: girder(k, web))
    meta = {"unit": UNIT, "palette": k.palette, "min": [-10, 0, -1.2], "max": [10, 10, 0.2]}
    _, _, gaps = landmark_colours.matched(meta, a)
    for mean, worst, now, _ in gaps.values():
        assert mean < 3 and worst < 10 and now <= mean, gaps       # as a closed sheet 13 and 50 before the correction, 7 after it


def test_landmarks_with_other_floodlight_exist():
    """A wrong name in the list would be ignored without a word."""
    import pack_landmarks
    for name, colour in pack_landmarks.FLOODLIGHT.items():
        assert (Path(pack_landmarks.__file__).parent / "landmarks" / f"{name}.py").exists(), name
        assert colour in ("warm", "gold", "cold"), name


def test_light_of_the_sky():
    """Open level ground has all of it, a wall in the open half; what a wall sees of the ground does not count twice."""
    import landmark_colours as c
    ground = 0.5 * c.GROUND_SHINE
    assert np.allclose(c.sky_light(np.array([1.0, 0.5 + ground, 2 * ground, 0.0]), np.array([1.0, 0.0, -1.0, 0.0])), [1, 0.5, 0, 0])


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
