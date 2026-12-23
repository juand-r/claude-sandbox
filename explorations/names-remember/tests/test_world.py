"""The code behind H6, checked against slow direct calculations."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import world_land as wl
import world_names as wn


def test_box_means_and_extremes_match_direct_windows():
    rng = np.random.default_rng(0)
    g = rng.normal(size=(60, 80)).astype(np.float32)
    r, c = np.array([0, 5, 30, 59]), np.array([0, 40, 79, 12])
    m = wl.Boxes(g).mean(r, c, 3, 5)
    lo, hi = wl.extremes(g, r, c, 3, 5)
    for i in range(4):
        w = g[max(r[i] - 3, 0):r[i] + 4, max(c[i] - 5, 0):c[i] + 6]
        assert np.isclose(m[i], w.mean(), atol=1e-6)
        assert np.isclose(lo[i], w.min()) and np.isclose(hi[i], w.max())


def test_a_hill_reads_as_a_hill():
    y, x = np.mgrid[-600:600, -600:600] * (wl.M_PER_DEG / wl.N)
    g = np.zeros((3 * wl.N + 2 * wl.MARGIN,) * 2, np.float32)
    g[1000:2200, 1000:2200] = 200 * np.exp(-(x ** 2 + y ** 2) / (2 * 800 ** 2))
    lat = 3 - (1600 - wl.MARGIN) / wl.N
    lon = (1600 - wl.MARGIN) / wl.N
    out = wl.terrain_measures(g, 1, 0, 0, np.array([lat, lat - 0.02]), np.array([lon, lon]))
    assert out["height"][0] > 199 and out["above_1km"][0] > 40 and out["under_high_1km"][0] < 1
    assert out["above_3km"][1] < 0 and out["under_high_3km"][1] > 150


def test_cover_shares_split_sea_from_fresh_water():
    cover = np.full((450, 450), 80, np.uint8)
    cover[:, 225:] = 10
    g = np.zeros((3 * wl.N + 2 * wl.MARGIN,) * 2, np.float32)
    g[wl.MARGIN + 1800:, :] = 5                                     # the southern half lies above the sea
    lat, lon = np.array([2.5, 0.5, 0.5]), np.array([0.5, 0.5, 2.5])
    out = wl.cover_measures(cover, g, 1, 0, 0, lat, lon)
    assert np.allclose(out["sea_2km"], [1, 0, 0]) and np.allclose(out["water_2km"], [0, 1, 0])
    assert np.allclose(out["trees_2km"], [0, 0, 1])


def test_ranks_among_neighbours():
    x = np.array([[0.0], [1.0], [1.0], [3.0]], np.float32)
    near = np.array([[1, 2, 3], [0, 2, 3], [0, 1, 3], [0, 1, 2]])
    assert np.allclose(wl.rank_among(x, near)[:, 0], [0, 0.5, 0.5, 1])


def test_names_and_words():
    assert wn.tokens("Szent-György-hegy", "hu") == ["szent", "gyorgy", "hegy"]
    f = wn.matcher({"hill or mountain": ["hegy"], "castle or fort": ["var"], "spring or well": ["kut"]}, "hu")
    assert f("Nagyhegy") == {"hill or mountain"} and f("Szigetvár") == {"castle or fort"} and f("Budapest") == set()
    f = wn.matcher({"island": ["ile"], "forest": ["bois"]}, "fr")
    assert f("La Belle Étoile") == set() and f("Île au Bois") == {"island", "forest"}
    f = wn.matcher({"hill or mountain": ["เขา"], "marsh": ["หนอง"]}, "th")
    assert f("บ้านหนองเขา") == {"marsh"}
    f = wn.matcher({"forest": ["တော"], "hill or mountain": ["တောင်"]}, "my")
    assert f("ရွှေတောင်") == {"hill or mountain"} and f("ပန်းတော") == {"forest"}
    assert wn.stem("kalnas", "lt") == "kaln" and wn.stem("mendi", "eu") == "mend" and wn.stem("tal", "de") == "tal"
