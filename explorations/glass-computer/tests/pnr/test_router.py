"""The router alone, on small random grids, against a plain shortest-path search written here.

The check of the whole chip cannot see a detour, because a detour is legal. This one can.
"""
import heapq
import os
import random
import subprocess
import sys

import numpy as np
import pytest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, os.path.join(ROOT, "pnr"))
from route import compile_router  # noqa: E402

LAYERS, VIA = 4, 4                       # m2 to m5; a via costs as much as four steps
FREE, CLOSED = -1, -2


@pytest.fixture(scope="module")
def router(tmp_path_factory):
    return compile_router(str(tmp_path_factory.mktemp("router")))


def run(router, folder, own, nets):
    """nets: {id: [terminals], terminal = [(layer or -1 for m1, x, y), ...]}. Returns (exit code, {id: (segs, vias)})."""
    path = os.path.join(folder, "own.bin")
    with open(path, "wb") as f:
        own.astype(np.int32).tofile(f)
        np.zeros_like(own, np.float32).tofile(f)
    lines = [f"grid {own.shape[2]} {own.shape[1]} {path}"]
    for n, terms in nets.items():
        lines.append(f"net {n} {len(terms)}")
        lines += [f"{len(t)} " + " ".join(f"{l} {x} {y}" for l, x, y in t) for t in terms]
        lines.append("0")
    done = subprocess.run([router], input="\n".join(lines) + "\n", text=True, capture_output=True)
    out = {}
    for line in done.stdout.splitlines():
        word, *v = line.split()
        v = [int(k) for k in v]
        if word == "net":
            segs, vias = out[v[0]] = [], []
        elif word == "seg":
            segs.append(v)
        elif word == "via":
            vias.append(v)
    return done.returncode, out


def cost(segs, vias):
    return sum(x1 - x0 + y1 - y0 for _, x0, y0, x1, y1 in segs) + VIA * len(vias)


def shortest(own, a, b):
    """Cost of the best way from m1 at a to m1 at b, or None."""
    todo, best = [(VIA, (0, *a))], {}
    while todo:
        d, (l, x, y) = heapq.heappop(todo)
        if (l, x, y) in best:
            continue
        best[l, x, y] = d
        if (l, x, y) == (0, *b):
            return d + VIA
        steps = [(l + 1, x, y, VIA), (l - 1, x, y, VIA)]
        steps += [(l, x + 1, y, 1), (l, x - 1, y, 1)] if l % 2 else [(l, x, y + 1, 1), (l, x, y - 1, 1)]
        for l2, x2, y2, c in steps:
            if 0 <= l2 < LAYERS and 0 <= x2 < own.shape[2] and 0 <= y2 < own.shape[1] and own[l2, y2, x2] == FREE:
                heapq.heappush(todo, (d + c, (l2, x2, y2)))
    return None


@pytest.mark.parametrize("seed", range(40))
def test_one_net_takes_the_shortest_way(router, tmp_path, seed):
    rng = random.Random(seed)
    nx, ny = rng.randrange(20, 60), rng.randrange(20, 60)
    own = np.where(np.random.default_rng(seed).random((LAYERS, ny, nx)) < rng.choice([0, 0.2, 0.3, 0.4]), CLOSED, FREE)
    a, b = (rng.randrange(nx // 3), rng.randrange(ny)), (rng.randrange(2 * nx // 3, nx), rng.randrange(ny))
    for x, y in (a, b):
        own[0, y, x] = FREE
    best = shortest(own, a, b)
    code, out = run(router, tmp_path, own, {7: [[(-1, *a)], [(-1, *b)]]})
    if best is None:
        assert code == 3                 # says that the pin is walled in, and stops
    else:
        assert code == 0 and best <= cost(*out[7]) <= best * 1.005


@pytest.mark.parametrize("seed", range(10))
def test_nets_make_room_for_each_other(router, tmp_path, seed):
    """Bundles that want the same tracks: many nets cross a wall through a gap that is just wide enough."""
    rng = random.Random(100 + seed)
    n, nx, ny = 12, 60, 40
    own = np.full((LAYERS, ny, nx), FREE)
    own[:, :, 30] = CLOSED
    own[(1, 3), 10:10 + n // 2, 30] = FREE       # n / 2 tracks on m3 and as many on m5: exactly n ways
    left, right = [rng.sample(range(ny), n) for _ in range(2)]
    nets = {k: [[(-1, 5 + k, left[k])], [(-1, 40 + k, right[k])]] for k in range(n)}
    code, out = run(router, tmp_path, own, nets)
    assert code == 0
    points = [(l, x, y) for segs, _ in out.values() for l, x0, y0, x1, y1 in segs
              for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]
    points_of_net = {k: {(l, x, y) for l, x0, y0, x1, y1 in segs for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
                     for k, (segs, _) in out.items()}
    assert sum(len(p) for p in points_of_net.values()) == len(set(points))          # nothing is shared
    assert all(own[l, y, x] == FREE for l, x, y in points)


def test_a_long_push_ends_a_fight_for_one_point(router, tmp_path):
    """Three tracks on m3. Net 1 must cross the middle of track 10. Net 0 can leave track 10 only by taking all of
    track 14 from net 2, which has a track of its own in reserve. If the router adds the history of a point to its
    price instead of multiplying, pushing net 2 away stays 34 times as dear as sharing, for more rounds than it has."""
    own = np.full((LAYERS, 30, 40), CLOSED)
    m2, m3 = 0, 1
    own[m3, (10, 14), 2:38] = FREE
    own[m2, 10:15, (2, 37)] = FREE               # net 0 can go from track 10 to track 14 at both ends
    own[m2, 5:11, 20] = FREE                     # the way of net 1 to its pin on track 10
    own[m3, 20, 3:37] = 2                        # the reserve of net 2
    own[m2, 14:21, (3, 36)] = 2
    nets = {0: [[(-1, 2, 10)], [(-1, 37, 10)]], 1: [[(-1, 20, 5)], [(m3, 20, 10)]], 2: [[(-1, 3, 14)], [(-1, 36, 14)]]}
    code, out = run(router, tmp_path, own, nets)
    assert code == 0
    assert [y for l, _, y, x1, _ in out[0][0] if l == m3] == [14]
    assert [y for l, _, y, x1, _ in out[2][0] if l == m3] == [20]
