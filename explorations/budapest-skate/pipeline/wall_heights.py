"""How high a wall of the map stands above the ground beside it.  The one place for this rule: pack_lines.py asks it for every retaining wall and every city wall.

`height` in the map counts from the foot to the top, and the foot of a wall that holds ground often lies where nobody sees it: the quays of the Danube are 8 m high from the bed of the river, a ramp
leads down into a garage that the terrain does not know.  So the number alone never says how far a wall stands above the higher side.  Four cases:

    quay          a retaining wall on the edge of the river is the wall that pack_ground.py builds between land and water anyway.  It ends level with the quay, so it gets no line at all.
    holds ground  every other retaining wall, and a city wall with ground behind it.  It ends a little above the higher side: COPING (city wall: BREAST), or where the map says if that is at most PARAPET above it.
    stands free   a city wall with level ground on both sides: the height of the map, else FREE.  Ruins of Roman and medieval walls have been built up again to RUIN.
    no wall       barrier=rampart is a bank of earth, and walls lower than FLUSH are lines in the pavement that show where a wall once stood.

Garden walls (barrier=wall), fences and hedges stand on the ground with their height, on slopes as well.
"""
import functools

import numpy as np
import shapely

import ground_osm
import ground_slopes
import packlib as P
from ground_net import number
from terrain_lines import RUINS

COPING = 0.25                                                      # metres above the higher side: the top course of a retaining wall
BREAST = 0.9                                                       # the walls of the castle: a breastwork above the walk behind them
PARAPET = 1.1                                                      # nobody builds a retaining wall further above the ground that it holds: more means that the foot of the wall is not known here
LEAST = 0.75                                                       # above the lower side: a wall of the map is seen even where the terrain knows no step
FREE, RUIN, FLUSH = 2.2, 0.9, 0.3
LEVEL = 0.6                                                        # both sides differ by less: the wall holds nothing
BANK = 3.5                                                         # metres from the edge of the river: the map draws the quay wall up to this far beside it
SHORTEST = 1.5                                                     # metres: shorter rests of a fence are dropped
BESIDE = {"retaining": 1.2, "city_wall": 4.0}                      # metres from the middle of a wall to the ground beside it


@functools.lru_cache(maxsize=1)
def tags():
    """{id: tags} of all barriers of the map"""
    return {i: t for i, _, t in ground_osm.load("barrier")["barrier"]}


def given(t):
    """Height that the map says, or None."""
    return number(t["height"], None) if "height" in t else None


@functools.lru_cache(maxsize=1)
def river():
    g = ground_slopes.shore()[0]
    shapely.prepare(g)
    return g


def on_bank(line):
    """Does a line run along the edge of the river, or in the river?"""
    at = shapely.line_interpolate_point(line, np.linspace(0, 1, max(int(line.length / 2), 2) + 1), normalized=True)
    return bool(shapely.dwithin(river(), at, BANK).mean() > 0.6)


def no_wall(line, t):
    """Lines of the map that are no wall above the ground."""
    h = given(t)
    return t.get("barrier") == "rampart" or h is not None and h < FLUSH or t.get("barrier") == "retaining_wall" and on_bank(line)


def off_quay(c):
    """The parts of a guessed plot fence that do not stand on the edge of the river: strips of quay without a use on the map count as yards, and 5 km of them had a garden fence or a hedge along the water."""
    line, water = shapely.linestrings(c), river()
    if not shapely.dwithin(line, water, BANK):
        return [c]
    free = shapely.difference(line, shapely.buffer(shapely.intersection(water, shapely.box(*line.bounds).buffer(2 * BANK)), BANK))
    return [shapely.get_coordinates(g) for g in shapely.get_parts(free) if g.length > SHORTEST]


def tops(kind, low, high, t):
    """Height of the top of a wall at its points.  kind: retaining or city_wall; low, high: ground on both sides (BESIDE metres away); t: tags of the map"""
    h = given(t)
    if kind == "city_wall" and np.median(high - low) < LEVEL:
        return low + (min(h, 14.0) if h is not None else RUIN if t.get("ruins", "no") != "no" or any(w in t.get("name", "") for w in RUINS) else FREE)
    top = high + (BREAST if kind == "city_wall" else COPING)
    if h is not None and COPING < np.median(low + h - high) <= PARAPET:
        top = np.clip(low + h, high + COPING, high + PARAPET)      # a parapet, as the map says
    return np.maximum(top, low + LEAST)
