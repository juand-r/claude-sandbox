"""Memorial plaques hang on the wall between the windows, never over glass or a door: the map knows the house and about the place, the game has windows of its own.

    python plaque_places.py            how many plaques of the city are moved, how far, and how many are left out because their wall is all glass
"""
import numpy as np

import names_walls as W
import packlib as P

HALF, LOW, HIGH = 0.35, 1.95, 2.45                                  # half the width of the plate, its lower and upper edge above the pavement (props/figures.py)
AT_WALL, SAME_WAY = 0.6, 0.8                                        # metres from a wall and cosine of the angle at which a plaque belongs to it


class Walls:
    """The walls of one region that have a ground floor."""

    def __init__(self, r):
        self.region = W.Region(r, W.read_fronts(r)["sf"])
        self.walls = [W.Wall(self.region, i) for i in np.flatnonzero(self.region.cells[:, 0])]
        self.a, self.t, self.normal = (np.array([getattr(w, n) for w in self.walls]).reshape(-1, 2) for n in ("a", "t", "normal"))
        self.length = np.array([w.length for w in self.walls])

    def at(self, e, n, direction):
        """-> (wall, metres from its start) of a thing that hangs there and looks in this compass direction, None if there is no wall"""
        if not self.walls:
            return None
        d, looks = np.array([e, n]) - self.a, np.array([np.sin(np.radians(direction)), np.cos(np.radians(direction))])
        u = np.einsum("ij,ij->i", d, self.t)
        off = np.hypot(np.einsum("ij,ij->i", d, self.normal), np.maximum(0, np.maximum(-u, u - self.length)))
        off[self.normal @ looks < SAME_WAY] = np.inf
        k = int(np.argmin(off))
        return (self.walls[k], float(np.clip(u[k], 0, self.length[k]))) if off[k] < AT_WALL else None


def over_opening(wall, u):
    """Does the plate at this place cover a part of a window, a shop window or a door?"""
    return any(abs(u - wall.middle(i)) < HALF + wall.cells[i][3] * wall.scale(i)[0] and wall.lift[i] + wall.cells[i][4] * wall.scale(i)[1] > LOW for i in range(wall.n) if wall.cells[i][3])


def beside_windows(e, n, direction, r):
    """Places (e, n) of the plaques of a region -> the same, moved along their walls to the nearest place without an opening, and for each: hung it over one before, does it now."""
    e, n, state, walls = e.copy(), n.copy(), np.zeros((len(e), 2), bool), Walls(r)
    for k in range(len(e)):
        found = walls.at(e[k], n[k], direction[k])
        if not found:
            continue
        wall, u = found
        state[k, 0] = over_opening(wall, u)
        if state[k, 0]:
            v = wall.free(u, HALF)
            state[k, 1] = over_opening(wall, v)
            move = wall.t * (v - u)
            e[k], n[k] = e[k] + move[0], n[k] + move[1]
    return e, n, state


def main():
    o = P.load("objects.pkl")
    s = o["statue"]
    s = s[s["kind"] == next(k for k, word in o["meta"]["codes"]["statue"]["kind"].items() if word == "plaque")]
    rx, rn = P.region_of(s["e"], s["n"])
    before = after = 0
    moved = []
    for r in P.regions():
        m = s[(rx == r[0]) & (rn == r[1])]
        if len(m):
            e, n, state = beside_windows(m["e"].astype(float), m["n"].astype(float), m["dir"], r)
            before, after = before + state[:, 0].sum(), after + state[:, 1].sum()
            moved += list(np.hypot(e - m["e"], n - m["n"])[state[:, 0]])
    print(f"{len(s)} plaques, {before} over an opening before; {after} find no wall without one and are left out; moved by {np.median(moved):.2f} m (median), {np.max(moved):.2f} m at most")


if __name__ == "__main__":
    main()
