import numpy as np, sys, os, gzip, time, pytest
sys.path.insert(0, os.path.dirname(__file__))
from life import *

def srt(c): return sorted(map(tuple, np.asarray(c).tolist()))

@pytest.mark.parametrize("seed", range(6))
def test_soup_matches_golly(seed, tmp_path):
    rng = np.random.default_rng(seed)
    w, h = int(rng.integers(5, 200)), int(rng.integers(5, 200))
    c = np.argwhere(rng.random((w, h)) < 0.4)
    g = int(rng.integers(1, 700))
    assert srt(evolve(c, g)) == srt(bgolly(c, g, str(tmp_path)))

def test_library_patterns(tmp_path):
    P = "/usr/share/golly/Patterns/Life/"
    for f, g in [("Guns/p59-gun-with-Snark-reflectors.rle", 1000), ("Signal-Circuitry/p30-racetrack.rle", 900)]:
        c = parse_rle(open(P + f).read())
        assert srt(evolve(c, g)) == srt(bgolly(c, g, str(tmp_path)))

def test_rle_roundtrip():
    rng = np.random.default_rng(1)
    c = np.argwhere(rng.random((90, 40)) < 0.3)
    assert srt(parse_rle(to_rle(c))) == srt(c - c.min(axis=0))
