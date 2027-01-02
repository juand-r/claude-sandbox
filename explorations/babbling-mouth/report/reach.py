"""Can this throat make the vowels of American men at all? A search over the eleven articulators, without any learning.

For each vowel of Peterson and Barney (1952) a population of postures is varied by differential evolution until the first three resonances come as close as
possible to the average of 33 men. The side channel of the tongue stays shut and the nose too. Resonances include the soft walls.
usage: reach.py            -> evaluate/results/reach.json"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + "/../learn", HERE + "/../engine", HERE + "/../listener"]
import numpy as np
import postures
from motor import v

POSTURES, GENERATIONS, CLOSE = 60, 120, .01                            # the search ends when all three resonances are within one percent
free = [i for i, n in enumerate(v.ART) if n not in ("VEL", "TCH")]


def resonances(X):
    P = np.zeros((len(X), 11), np.float32); P[:, free] = X; g = [v.geometry(p) for p in P]
    return v.formants(np.array([q[0] for q in g]), np.array([q[1] for q in g]), np.zeros(len(g)), k=3)


def miss(F, goal):
    return np.nan_to_num(np.abs(np.log(F / goal)), nan=9.).max(1)              # the worst of the three, as a ratio


if __name__ == "__main__":
    out = {}; r = np.random.default_rng(0)
    for name, X in postures.men().items():
        goal = X.mean(0); P = r.uniform(size=(POSTURES, len(free))); e = miss(resonances(P), goal)
        for _ in range(GENERATIONS):
            a, b = P[r.integers(0, POSTURES, POSTURES)], P[r.integers(0, POSTURES, POSTURES)]; Q = P + .6 * (P[e.argmin()] - P) * r.uniform(size=(POSTURES, 1)) + .6 * (a - b); Q = np.where(r.uniform(size=P.shape) < .8, Q, P).clip(0, 1)
            f = miss(resonances(Q), goal); better = f < e; P[better], e[better] = Q[better], f[better]
            if e.min() < CLOSE: break
        F = resonances(P[e.argmin()][None])[0]; off = 100 * (F / goal - 1)
        out[name] = dict(goal=goal.round().tolist(), reached=F.round().tolist(), off_percent=off.round(1).tolist()); print(name, out[name], flush=True)
    print("largest miss of all:", max(abs(x) for o in out.values() for x in o["off_percent"]), "%"); json.dump(out, open(HERE + "/../evaluate/results/reach.json", "w"), indent=1)
