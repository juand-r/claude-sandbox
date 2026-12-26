"""python tests/ground_level_test.py: pits and humps of the streets (pipeline/terrain_level.py), the ends of raised tram beds (kerbs.py), gangways (decks.py), crowns beside landmarks (in_landmarks.py)."""
import sys
import tempfile
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import decks
import pack_ground_check
import in_landmarks
import kerbs
import packlib as P
import strips
import terrain_level as L


def street(size=80, slope=0.05):
    """A square on a gentle slope, all paved: heights every 2 m."""
    y, x = np.mgrid[:size, :size] * L.CELL
    return 100 + slope * x, x, y


def bowl(x, y, e, n, radius, depth):
    return depth * np.clip(1 - np.hypot(x - e, y - n) / radius, 0, 1)


def test_pit_and_hump():
    plain, x, y = street()
    h = plain - bowl(x, y, 60, 60, 10, 2.0) + bowl(x, y, 110, 100, 8, 1.5)
    found = L.faults(h, np.ones(h.shape, bool))
    assert len(found) == 2, [d for _, d in found]
    for area, _ in found:
        h = L.joined(h, area)
    assert np.abs(h - plain).max() < 0.35, f"{np.abs(h - plain).max():.2f} m are left of 2 m"


def test_what_stays():
    plain, x, y = street()
    assert L.faults(plain, np.ones(plain.shape, bool)) == [], "a slope"
    cutting = plain - 3.0 * np.clip(1 - np.abs(y - 60) / 8, 0, 1)
    assert L.faults(cutting, np.ones(plain.shape, bool)) == [], "a road in a cutting runs out of the picture"
    pit = plain - bowl(x, y, 60, 60, 10, 2.0)
    assert L.faults(pit, np.zeros(plain.shape, bool)) == [], "a hollow in a wood"


def test_stairs_explain_a_hollow():
    place, nothing = shapely.Point(50, 50).buffer(8), shapely.STRtree([shapely.Point(900, 900)])
    part = lambda count: {"poly": {}, "wall": [], "steps": [{"line": np.array([[40.0, 50], [50, 50]]), "count": count}]}
    assert L.explained(place, 2.0, part(12), nothing) and not L.explained(place, 2.0, part(3), nothing)
    assert L.explained(place, 2.0, part(3), shapely.STRtree([shapely.Point(50, 66)])), "under a bridge"


def test_terrain_with_cells():
    """packlib.Level adds what the file says where it lies and nothing elsewhere."""
    class Flat:
        E0, N0, STEP, h = 0.0, 0.0, 8.0, np.zeros((40, 40))
    a = np.zeros((1, 5, 5), np.float32)
    a[0, 1, 2] = 1.0                                               # 2 m north and 4 m east of the corner of the cell
    with tempfile.NamedTemporaryFile(suffix=".npz") as f:
        np.savez(f, cell=np.array([[13, 7]]), add=a)
        f.flush()
        level = P.Level(f.name, Flat())
    h = np.zeros(4)
    level.apply(np.array([108.0, 109.0, 130.0, 20.0]), np.array([58.0, 58.0, 58.0, 20.0]), h)
    assert np.allclose(h, [1.0, 0.5, 0, 0]), h


def test_cells_come_back():
    """What cells() cuts out of the grid of the city lies at the same place when packlib.Level reads it."""
    add = np.zeros((64, 64), np.float32)
    add[10, 16] = 1.0                                              # on the border between two cells of 8 m
    cell, a = L.cells(add)
    class Like:
        E0, N0, STEP, h = P.Terrain.E0, P.Terrain.N0, P.Terrain.STEP, np.zeros((2560, 2688))
    with tempfile.NamedTemporaryFile(suffix=".npz") as f:
        np.savez(f, cell=cell, add=a)
        f.flush()
        level = P.Level(f.name, Like())
    e0, n0 = L.LOW * P.REGION
    h = np.zeros(4)
    level.apply(e0 + np.array([32.0, 31, 33, 40]), n0 + np.array([20.0, 20, 20, 20]), h)
    assert np.allclose(h, [1, 0.5, 0.5, 0]), h


def test_stubs():
    way = lambda length, rise, what="street": {"line": np.array([[0.0, 0], [length, 0]]), "z": np.array([100.0, 100 + rise]), "what": what}
    assert strips.stub(way(2.2, -1.5)) and not strips.stub(way(2.2, 0.3)) and not strips.stub(way(20, 7)) and not strips.stub(way(5, 3, "approach"))


def test_bed_runs_out():
    bed = shapely.box(100, 100, 160, 103)
    part = {"poly": {"tram_paved": [bed]}, "attr": {"tram_paved": [("asphalt", kerbs.BED)]}, "rail": [{"line": np.array([[50.0, 101.5], [250, 101.5]])}]}
    k = kerbs.Kerbs(part)
    assert len(k.ends) == 2 and len(k.lines) == 2
    at = np.array([100.0, 101.5, 103.0, 130.0, 160.0])
    height = kerbs.lowered(np.full(5, kerbs.BED), np.zeros(5), k.sink(at, np.full(5, 101.5)))
    assert np.allclose(height, [0, 0.03, 0.06, 0.06, 0]), height
    part["rail"] = [{"line": np.array([[100.0, 101.5], [130, 101.5]])}]
    part["poly"]["tram_paved"] = [shapely.box(0, 100, 160, 103)]
    part["rail"] = [{"line": np.array([[0.0, 101.5], [130, 101.5]])}]
    assert not kerbs.Kerbs(part).ends, "at the border of a region, and where a rail of the map ends inside, the bed goes on"


def test_check_finds_a_gap():
    """Two triangles share an edge on the map; one lies 12 cm higher."""
    road, walk = P.GROUND_CODE["road"], P.GROUND_CODE["sidewalk"]
    ground = np.array([[[0, 0, 0], [100, 0, 0], [0, 100, 0]], [[100, 0, 12], [100, 100, 12], [0, 100, 12]]])
    face = np.array([[[100, 0, 0], [0, 100, 0], [0, 100, 12]]])
    code = np.array([road, walk])
    assert pack_ground_check.steps(ground, code, face).tolist() == [[50, 50, 12, 1, 1]]
    assert pack_ground_check.steps(ground, code, face[:0]).tolist() == [[50, 50, 12, 0, 1]]
    assert len(pack_ground_check.steps(ground * [1, 1, 0], code, face)) == 0


def test_gangways():
    """The footbridge from the quay before the Corvinus University ends a metre above the Danube."""
    d = next(d for d in decks.ground_decks.load()["deck"] if any(str(w["id"]) == "w375465261" for w in d["way"]))
    z = decks.solve(d, P.Terrain())[0]
    assert abs(z[0, 2] - 97.4) < 0.3 and z[-1, 2] > 101 and (np.diff(z[:, 2]) > 0).all(), z[:, 2]


def test_ends_stop_before_another_line():
    """A deck line that ends on the ground 6 m before a ramp of the same bridge is continued only if the ramp lies at its height."""
    line = np.array([[0.0, 0, 100], [20, 0, 100]])
    ramp = lambda z: [np.array([[26.0, -20, z], [26, 20, z]])]
    assert decks.extended(line, (False, True))[-1].tolist() == [20 + decks.BEYOND, 0, 100]
    assert decks.extended(line, (False, True), ramp(100.2))[-1, 0] == 20 + decks.BEYOND
    assert decks.extended(line, (False, True), ramp(103))[-1, 0] == 20


def test_bridges_of_models():
    """A bridge of the map that lies where a landmark brings its own floor is not made; one that only leads to it is."""
    d = [{"outline": shapely.box(0, 0, 20, 3)}, {"outline": shapely.box(-15, 5, 5, 8)}]
    assert decks.modelled(d, [shapely.box(-1, -1, 30, 10)]).tolist() == [True, False]


def test_crowns():
    """A post of 20 m beside three trees: through the middle of the crown, at its edge, far away."""
    a, b, c = (100, 200, 100), (100.1, 200, 120), (100, 200, 120)
    in_landmarks.placed = lambda: [np.array([[a, b, c]], float)]
    free = in_landmarks.room([100.5, 103, 120], [200] * 3, [100] * 3, [12] * 3, [4.0] * 3)
    assert free[0] < 0.2 and 0.7 < free[1] < 0.8 and free[2] == 1, free


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
