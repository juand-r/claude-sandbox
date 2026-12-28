"""Tests for pipeline/terrain_paved.py on small made-up streets.   python tests/ground_paved_test.py

A street runs from south to north through a field of 200 x 200 m; rows of the grids go north, columns east, 2 m apart."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import terrain_paved as T

N = 101
EAST = np.arange(N) * T.CELL - 100                                 # metres from the middle of the street
NONE = np.zeros((N, N), bool)


def street(height, paved, more=()):
    """Heights and codes: height(e) of the ground for each column, paved: (from, to) metres, more: [(bit, from, to)]"""
    h = np.tile(np.asarray(height, float), (N, 1))
    code = np.full((N, N), T.KNOWN, np.uint16)
    between = lambda a, b: (EAST >= a) & (EAST < b)
    code[:, between(*paved)] |= T.PAVEMENT | T.INSIDE
    code[:, ~between(*paved)] |= T.OPEN
    code[:, np.abs(EAST) <= 4] |= T.MIDDLE                         # the carriageway has its exact height
    for bit, a, b in more:
        code[:, between(a, b)] |= bit
    return h, code


def across(h, u):
    """New heights along a line across the street in the middle of the field"""
    return (h + u)[N // 2]


def at(line, e):
    return line[np.argmin(np.abs(EAST - e))]


def test_a_pavement_beside_a_slope_is_level_with_its_street():
    """The slope begins at the kerb and is 3 m high behind the pavement; its foot rises and falls by 0.4 m along the street."""
    ground = 100 + np.clip((EAST - 4) * 0.25, 0, 3)
    h, code = street(ground, (-8, 10))
    h += 0.4 * np.sin(np.arange(N) * T.CELL / 12 * 2 * np.pi)[:, None] * ((EAST > 4) & (EAST < 14))
    before, now = h[:, 53], (h + T.even(h, code, NONE))[:, 53]    # 6 m from the middle
    wave = lambda z: np.abs(z[2:-2] - (z[4:] + z[:-4]) / 2)[20:-20].max()
    assert wave(before) > 0.3 and wave(now) < 0.05, (wave(before), wave(now))
    assert np.abs(now[30:-30] - 100).max() < 0.25, now[30:-30]


def test_the_street_keeps_its_height():
    h, code = street(100 + 0.03 * EAST + np.clip((EAST - 4) * 0.3, 0, 3), (-10, 10))
    u = T.even(h, code, NONE)
    assert np.abs(u[30:-30, np.abs(EAST) <= 2]).max() < 0.03


def test_two_levels_with_a_wall_between_them_stay():
    """A path 8 m from the street lies 2 m higher, with a wall on the map between them."""
    ground = np.where(EAST > 7, 102.0, 100.0)
    h, code = street(ground, (-8, 14), [(T.FOOT, 8, 11)])
    code[:, np.flatnonzero(EAST == 6)[0]] |= T.CUT_EAST | T.WALL
    line = across(h, T.even(h, code, NONE))
    assert abs(at(line, 10) - 102) < 0.05 and abs(at(line, 4) - 100) < 0.05, line[48:60]


def test_a_quay_is_as_high_as_its_street():
    """The ground measured beside the river mixes land and water: a path on the quay lies 0.9 m too low.  With the river beside it, it takes the height of the street."""
    ground = 102 - 0.9 * np.clip((EAST - 5) / 4, 0, 1)
    more = [(T.FOOT, 10, 13)]
    h, code = street(ground, (-8, 16), more)
    park = across(h, T.even(h, code, NONE))
    h, code = street(ground, (-8, 16), more + [(T.RIVER | T.WET, 16, 101)])
    quay = across(h, T.even(h, code, NONE))
    assert at(park, 12) < 101.3 and np.abs(quay[(EAST > -8) & (EAST < 15)] - 102).max() < 0.1, quay[44:60]


def test_the_lower_quay_does_not_take_the_height_of_the_upper_one():
    h, code = street(np.where(EAST > 8, 101.8, 105.0), (-8, 20), [(T.FOOT, 12, 15), (T.RIVER | T.WET, 20, 101)])
    line = across(h, T.even(h, code, NONE))
    assert abs(at(line, 14) - 101.8) < 0.1, line[50:62]


def test_places_that_must_stay_keep_their_height():
    h, code = street(100 + np.clip((EAST - 4) * 0.25, 0, 3), (-8, 10))
    code[:20, 53:55] |= T.FIXED                                    # a landmark on the pavement in the south, a place with new waves in the middle
    stay = NONE.copy()
    stay[40:50, 52:56] = True
    u = T.even(h, code, stay)
    assert (u[stay] == 0).all() and (u[code & T.FIXED > 0] == 0).all() and np.abs(u).max() > 0.2


def hill(top, foot=100.0):
    """A street in the west at the height `foot`, one in the east at the height `top`, both with a pavement; between them, from 8 to 28 m, a bank of grass with a flight of stairs 3 m wide,
    beside which paved ground lies at both ends, as at the way up to the Castle at Hunyadi János út.  -> heights, codes, flights"""
    ground = foot + (top - foot) * np.clip((EAST - 8) / 20, 0, 1)
    h, code = street(ground, (-8, 12))
    code[:, (EAST >= 24) & (EAST < 40)] = T.KNOWN | T.PAVEMENT | T.INSIDE
    code[:, (EAST >= 30) & (EAST <= 34)] |= T.MIDDLE
    line = T.shapely.LineString([(54, 50), (64, 50)])              # in steps of the grid: from 8 to 28 m
    j, i = np.nonzero((np.abs(np.arange(N) - 50) <= 1.75)[:, None] & (EAST >= 8) & (EAST <= 28))
    code[j, i] |= T.FLIGHT
    return h, code, [(line, (j, i))]


def test_a_flight_of_stairs_keeps_its_slope():
    """The pavements at its foot and its top once met in the middle of the flight, in a step of 8 m."""
    h, code, flights = hill(110)
    u = T.even(h, code, NONE, flights=flights)
    rise = np.diff((h + u)[50, (EAST >= 6) & (EAST <= 30)])
    assert np.abs(u[flights[0][1]]).max() < 0.6 and rise.max() < 1.4, ((h + u)[50, 50:68], np.abs(u[flights[0][1]]).max())


def test_stairs_go_with_the_pavement_at_their_foot():
    """The pavement at the foot was measured 0.8 m too low; it is lifted to its street, and the first step with it."""
    h, code, flights = hill(110)
    h -= 0.8 * np.clip((EAST - 4) / 2, 0, 1) * np.clip((14 - EAST) / 6, 0, 1)
    new = (h + T.even(h, code, NONE, flights=flights))[50]
    assert abs(at(new, 6) - 100) < 0.2 and abs(at(new, 8) - at(new, 6)) < 0.35, new[50:62]


def test_the_top_of_the_stairs_to_a_footbridge_stays():
    """The stairs end 7 m above a square, where a footbridge begins; the terrain knows only the ridge along the stairs."""
    h, code = street(np.full(N, 100.0), (-8, 60))
    line, middle = T.shapely.LineString([(54, 50), (64, 50)]), np.abs(np.arange(N) - 50)[:, None] * T.CELL
    h += np.where((EAST >= 8) & (EAST <= 28), (EAST - 8) * 0.35, np.clip(7 - 7 * (EAST - 28) / 3, 0, 7) * (EAST > 28)) * np.clip(1 - (middle - 1.5) / 3, 0, 1)
    j, i = np.nonzero((middle <= 3.5) & (EAST >= 8) & (EAST <= 28))
    code[j, i] |= T.FLIGHT
    for heads, top in ((np.zeros((0, 2)), None), (np.array([[64.0, 50.0]]), 107)):
        u = T.even(h, code, NONE, flights=[(line, (j, i))], heads=heads)
        new = h + u
        assert top is None or abs(new[50, 64] - top) < 0.05 and abs(new[50, 59] - 103.5) < 0.1, new[50, 50:70]
        assert top is None or not u[49:52, 63:66].any(), "the points around the end of the bridge keep exactly their height"
        assert np.abs(new[50, EAST >= 34] - 100).max() < 0.15 and np.abs(new[56:, 54:66] - 100).max() < 0.15, new[50, 50:70]


def test_a_railway_bank_beside_the_pavement_stays():
    """Beside a pavement that is lifted or lowered runs a railway on ballast, 5 m higher."""
    h, code = street(100 + np.clip((EAST - 6) * 0.6, 0, 5), (-8, 12), [(T.MIDDLE, 18, 21)])
    u = T.even(h, code, NONE)[N // 2]
    assert np.abs(u[(EAST >= 18) & (EAST <= 60)]).max() < 1e-6 and u.min() < -1, u[50:70]


def test_the_ground_beside_the_plate_returns_to_its_old_height():
    ground = 100 + np.clip((EAST - 4) * 0.25, 0, 6)
    h, code = street(ground, (-8, 10))
    u = T.even(h, code, NONE)[N // 2]
    assert np.abs(u[EAST > 10 + 2 * T.CELL + T.FADE_MOST * T.CELL + 2]).max() < 1e-6 and np.abs(np.diff(u)).max() < 1.0


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
