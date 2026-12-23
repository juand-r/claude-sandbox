"""Running times: from whole timetable minutes to seconds, and how the front of a vehicle moves between two stops.

1. For every pair of neighbouring stops the quickest legal run is computed from the speed limits, the curves and the
   acceleration of the vehicle. Its shape is stored as KNOTS+1 distances at equal steps of time.
2. The timetable gives whole minutes. Inside a window of half a minute around each of them the times are moved so that the
   vehicle is as evenly fast as possible from stop to stop (the shortest line through the windows).
3. The vehicle runs at most MAX_STRETCH times slower than the quickest run and stands at the stop for the rest.
"""
import numpy as np

from transit_base import (MODE_BUS, MODE_CHILDREN, MODE_COG, MODE_FUNICULAR, MODE_HEV, MODE_TRAM, MODE_TROLLEY, arc_length,
                          point_at)

KNOTS = 16              # equal time steps per run between two stops
STEP = 0.5              # metres between the points at which the speed is computed
CURVE_BASE = 5.0        # metres; the curve radius is measured over twice this length
ROUNDING = 29.0         # seconds; a printed minute may stand for a time this much earlier or later

MAX_STRETCH = 1.35      # slowest normal run compared with the quickest
MIN_SQUEEZE = 0.90      # fastest run when the timetable is tight
MIN_DWELL = 8.0         # seconds
SLACK_COST = 1.25       # the even pace is measured against a run this much slower than the quickest

# mode: (speed limit without a sign km/h, highest speed km/h, acceleration, braking, sideways acceleration m/s2, normal dwell s)
DRIVE = {
    MODE_TRAM: (50, 60, 1.0, 1.0, 0.65, 20),
    MODE_COG: (25, 30, 0.5, 0.5, 0.65, 25),
    MODE_HEV: (60, 80, 0.7, 0.7, 0.65, 30),
    MODE_TROLLEY: (50, 60, 1.0, 1.0, 1.2, 18),
    MODE_BUS: (50, 70, 1.0, 1.0, 1.2, 18),
    MODE_CHILDREN: (20, 20, 0.3, 0.4, 0.5, 60),
    MODE_FUNICULAR: (5.4, 5.4, 0.1, 0.1, 9.0, 0),
}
WALKING_PACE = 7        # km/h, for the tag maxspeed=walk


def _tagged_speed(tags):
    for key in ("maxspeed", "maxspeed:forward"):
        v = tags.get(key, "")
        if v.replace(".", "", 1).isdigit():
            return float(v)
        if v == "walk":
            return WALKING_PACE
    return None


def speed_limits(path, way_tags, mode, length):
    """Highest speed (m/s) of the front at every STEP along the path."""
    normal, top, _, _, sideways, _ = DRIVE[mode]
    q = np.arange(0.0, path["s"][-1] + STEP, STEP)
    limit = np.full(len(q), float(normal))
    for a, b, way in path["ways"]:
        v = _tagged_speed(way_tags[way])
        if v:
            limit[int(a / STEP):int(np.ceil(b / STEP)) + 1] = v
    limit = np.minimum(limit, top) / 3.6

    p0, p1, p2 = (point_at(path["xy"], path["s"], np.clip(q + d, 0, path["s"][-1])) for d in (-CURVE_BASE, 0, CURVE_BASE))
    a, b, c = (np.hypot(*(y - x).T) for x, y in ((p0, p1), (p1, p2), (p2, p0)))
    area2 = np.abs((p1[:, 0] - p0[:, 0]) * (p2[:, 1] - p0[:, 1]) - (p1[:, 1] - p0[:, 1]) * (p2[:, 0] - p0[:, 0]))
    curvature = 2 * area2 / np.maximum(a * b * c, 1e-6)
    limit = np.minimum(limit, np.sqrt(sideways / np.maximum(curvature, 1e-6)))

    # The limit holds until the rear has passed: running minimum over the length of the vehicle.
    n = int(length / STEP) + 1
    padded = np.concatenate((np.full(n - 1, np.inf), limit))
    return np.lib.stride_tricks.sliding_window_view(padded, n).min(1)


def quickest_run(limit, a, b, mode, start_moving=False, end_moving=False):
    """Quickest run of the front from distance a to b: (seconds, distances from a at KNOTS+1 equal steps of time)."""
    _, _, up, down, _, _ = DRIVE[mode]
    n = max(4, int(round((b - a) / STEP)))
    s = np.linspace(a, b, n + 1)
    v2 = np.interp(s, np.arange(len(limit)) * STEP, limit) ** 2
    if not start_moving:
        v2[0] = 0.0
    if not end_moving:
        v2[-1] = 0.0
    v2 = np.minimum.accumulate(v2 - 2 * up * s) + 2 * up * s
    v2 = (np.minimum.accumulate((v2 + 2 * down * s)[::-1]) - 2 * down * s[::-1])[::-1]
    v = np.sqrt(np.maximum(v2, 0.0))
    t = np.concatenate(([0.0], np.cumsum(2 * np.diff(s) / np.maximum(v[1:] + v[:-1], 1e-3))))
    return float(t[-1]), np.interp(np.linspace(0, t[-1], KNOTS + 1), t, s) - a


def even_pace(x, low, high, y0, y1):
    """Shortest line from (x[0], y0) to (x[-1], y1) that stays between low and high: its height at every x."""
    n = len(x)
    low, high = low.copy(), high.copy()
    low[-1] = high[-1] = y1
    y = np.empty(n)
    y[0] = y0
    i = 0
    while i < n - 1:
        flat, steep, at_flat, at_steep, stop = -np.inf, np.inf, i, i, n - 1
        value = y1
        for j in range(i + 1, n):
            lo, hi = (low[j] - y[i]) / (x[j] - x[i]), (high[j] - y[i]) / (x[j] - x[i])
            if lo > steep:
                stop, value = at_steep, high[at_steep]
                break
            if hi < flat:
                stop, value = at_flat, low[at_flat]
                break
            if lo >= flat:
                flat, at_flat = lo, j
            if hi <= steep:
                steep, at_steep = hi, j
        y[i:stop + 1] = np.interp(x[i:stop + 1], [x[i], x[stop]], [y[i], value])
        i = stop
    return y


def seconds(quick, arrive, depart, mode):
    """Running and standing times in seconds for one timetable profile.

    quick: quickest run of each of the n-1 sections; arrive, depart: whole minutes in seconds from the first departure.
    Returns run [n-1] and dwell [n-1], the latter at the stop that ends each section (0 at the last stop).
    """
    n = len(depart)
    normal = np.full(n, float(DRIVE[mode][5]))
    waits = depart - arrive
    normal = np.maximum(normal, waits)
    normal[[0, -1]] = 0.0
    x = np.concatenate(([0.0], np.cumsum(quick * SLACK_COST + normal[1:])))
    y = even_pace(x, depart - ROUNDING, depart + ROUNDING, 0.0, float(max(depart[-1], quick.sum() * MIN_SQUEEZE)))
    available = np.maximum(np.diff(y), 1.0)
    run = np.clip(available - normal[1:], quick * MIN_SQUEEZE, quick * MAX_STRETCH)
    dwell = available - run
    short = dwell < np.minimum(MIN_DWELL, normal[1:])
    run[short] = np.maximum(available[short] - np.minimum(MIN_DWELL, normal[1:])[short], quick[short] * MIN_SQUEEZE)
    dwell = np.maximum(available - run, 0.0)
    dwell[:-1] = np.maximum(dwell[:-1], MIN_DWELL * 0.6)
    dwell[-1] = 0.0  # the trip ends on arrival, which may be a little before the printed time
    return run, dwell


def test():
    """Checks with known answers."""
    limit = np.full(4001, 10.0)
    t, k = quickest_run(limit, 0.0, 1000.0, MODE_TRAM)
    assert abs(t - 110.0) < 0.2, t                    # 10 s up, 900 m at 10 m/s, 10 s down
    assert k[0] == 0 and abs(k[-1] - 1000) < 1e-9 and (np.diff(k) > 0).all()
    x = np.array([0.0, 1, 2, 3, 4])
    y = even_pace(x, np.array([0.0, 0, 5, 5, 8]) - 1, np.array([0.0, 0, 5, 5, 8]) + 1, 0.0, 8.0)
    assert np.allclose(y, [0, 1, 4, 6, 8]), y         # bends only at the walls of the corridor
    run, dwell = seconds(np.array([60.0, 60.0]), np.array([0, 120, 240.0]), np.array([0, 120, 240.0]), MODE_TRAM)
    assert run.max() <= 60 * MAX_STRETCH + 1e-9 and 200 < (run + dwell).sum() <= 240 and dwell[0] >= MIN_DWELL
    print("transit_times: tests passed")


if __name__ == "__main__":
    test()
