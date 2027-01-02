"""python -m pytest tests/landmark_windows_test.py   or   python tests/landmark_windows_test.py

Sizes of windows in the corners of a landmark (pipeline/kit/windows.py), read back as landmarkWindow() in web/src/world/models.js reads them."""
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
from kit import Kit, arched, rect, round_, segmental, windows  # noqa: E402
from kit import kit as K  # noqa: E402

UNIT = 0.002


def made(openings, width=40.0, **glass):
    k = Kit(0)
    k.material("wall", "#d8cdb6")
    k.material("glass", "#20262b", kind="window", pattern="panes", **{"size": (0.6, 0.8), "line": 0.08, **glass})
    with k.use("wall"), k.at(3, 2, 1, yaw=30):
        k.wall(width, 12, openings)
    model = k.arrays()
    light = np.full((len(model[0]), 3), 0.5)
    return (*K.pack(model, k.palette, UNIT, light), k.palette)


def read(v, f, palette):
    """{width, height, head, number, corners in metres} of every window, from the corners alone"""
    b = v[:, 6:].copy().view(np.uint8).reshape(-1, 4).astype(int)
    glass = np.flatnonzero(np.array([p["kind"] == 1 for p in palette])[b[:, 0]])
    c = v[glass, 4:6].astype(int) + 32768
    five, at = c // windows.STEP, (c % windows.STEP - windows.MARGIN) / 100
    w = (b[glass, 2] + 256 * (five[:, 0] % 2)) * windows.UNIT / 100
    h = (five[:, 0] // 2 + 16 * five[:, 1]) * windows.UNIT / 100
    out = {}
    for i in range(len(glass)):
        out.setdefault((round(w[i], 2), round(h[i], 2), b[glass[i], 3] >> 6, b[glass[i], 3] & 63), []).append(tuple(at[i]))
    return out


def test_sizes_and_heads():
    v, f, palette = made([rect(3, 1, 1.45, 2.7), arched(7, 1, 1.52, 2.4, n=6), segmental(11, 1, 1.2, 2.2), round_(15, 5, 0.9), rect(24, 1, 12.0, 8.0)])
    (n,), new = windows.measured([(v, f)], palette, "house")
    assert new[1]["sized"] and new[1]["inside"] == "home" and "sized" not in new[0]
    found = read(n, f, new)
    assert [(w, h, head) for w, h, head, _ in sorted(found)] == [(1.2, 2.2, 1), (1.44, 2.72, 0), (1.52, 2.4, 2), (1.8, 1.8, 3), (12.0, 8.0, 0)]
    for (w, h, head, _), at in found.items():                      # the net starts at the lower left corner and ends where the shader expects the other edges
        at = np.array(at)
        assert np.abs(at.min(0)).max() < 0.011 and np.abs(at.max(0) - (w, h)).max() < 0.03, (w, h, at)
    same = np.r_[0:4]
    assert (n[:, same] == v[:, same]).all() and len(n) == len(v)    # places and normals stay
    wall = v[:, 6].astype(np.int16).view(np.uint16) % 256 == 0
    assert (n[wall] == v[wall]).all()


def test_left_as_they_are():
    wide = [rect(20, 1, 25.0, 4.0)]
    for openings, glass in ((wide, {}), ([rect(3, 1, 1, 2)], {"line": 1.5, "size": (3.3, 2.7)})):
        v, f, palette = made(openings, **glass)
        (n,), new = windows.measured([(v, f)], palette, "house")
        assert (n == v).all() and "sized" not in new[1]
    v, f, palette = made([rect(3, 1, 1, 2)])                        # a window too large at one level keeps the material as it was at all levels
    w, g, _ = made(wide)
    (n, m), new = windows.measured([(v, f), (w, g)], palette, "house")
    assert (n == v).all() and (m == w).all() and "sized" not in new[1]


def test_inside():
    say = lambda name, **p: windows.inside({"name": "glass", "size": [0.7, 0.9], "lit": 0.4, **p}, name)
    assert say("house") == "home" and say("house", lit=0.9) == "hall" and say("some_church") == "plain" and say("house", size=[0.3, 0.3]) == "plain" and say("some_church", inside="home") == "home"


def test_carved():
    """Motifs of the pattern "carved": the same number and the same mean tones in the kit, in the colours of the coarse levels and in the shader; whole pieces on a wall"""
    import landmark_colours
    from landmarks import shared_known_city as city
    js = (Path(__file__).resolve().parents[1] / "web" / "src" / "world" / "models.js").read_text()
    shader = [float(q) for q in re.search(r"CARVED\[\d+\] = float\[\d+\]\((.*?)\);", js)[1].split(",")]
    assert shader == landmark_colours.CARVED and len(shader) == len(K.MOTIFS)
    k = Kit(0)
    k.material("frieze", "#d8cdb6", pattern="carved", motif="garland", size=(1.9, 1.0))
    city.carved(k, [(0, 0), (10, 0), (10, 0.3)], 4, 0.5, "frieze")
    uv = np.concatenate(k.uv)
    assert len(uv) == 6 and np.allclose(uv.max(0), (11 * 1.9, 1.0))   # 10 m hold eleven pieces of 0.95 m; the short side has none
    for wrong in (dict(pattern="carved"), dict(pattern="ashlar", motif="key")):
        try:
            k.material("wrong", "#ffffff", **wrong)
        except ValueError:
            continue
        raise AssertionError(wrong)


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print(name, "ok")
