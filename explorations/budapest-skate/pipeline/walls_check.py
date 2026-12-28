"""Counts what stands high: every packed fence, wall and railing that rises more than HIGH above the ground beside it.  Reads only the packed lines and the ground, not the rule (wall_heights.py).

    python walls_check.py [kinds, separated by commas: retain,rampart,wall] [how many of the longest to list]        whole city: 60 s; BUDAPEST_REGIONS as everywhere

Garden walls, fences and hedges are 1.4 to 2 m high by nature, noise barriers 3.5 m, the walls of the castle 0.9 m above the walk 4 m inside.  A retaining wall that is listed is a fault.
"""
import collections
import sys

import numpy as np

import lines_panels as LP
import pack_lines as L
import packlib as P

HIGH = 1.3
BESIDE, WIDE = 1.2, 6.0                                            # metres to both sides
NAME = {i: k for k, i in LP.NUMBER.items()}


def lines(rx, rn, kinds):
    """[(kind, height, points every 2 m: e, n, foot)]"""
    with np.load(P.PACK / "lines" / f"r_{rx}_{rn}.npz") as a:
        head, p = a["lh"].astype(int), a["lp"].astype(int)
    first, out = np.r_[0, np.cumsum(head[:, 1])], []
    for i, (kind, n, h, *_) in enumerate(head.tolist()):
        if not NAME[kind & 255].startswith(kinds):
            continue
        q = p[first[i]:first[i] + n]
        c = np.column_stack([(rx + 0.5) * P.REGION + q[:, 0] * 0.02, (rn + 0.5) * P.REGION - q[:, 1] * 0.02, (q[:, 2] & 65535) * 0.01])
        s = L.lengths(c)
        at = np.linspace(0, s[-1], max(int(s[-1] / 2), 1) + 1)
        c = np.column_stack([np.interp(at, s, c[:, k]) for k in range(3)])
        if s[-1] > 0.3:
            out.append((NAME[kind & 255], h / 1000, c))
    return out


def main():
    kinds = tuple(sys.argv[1].split(",")) if len(sys.argv) > 1 else ("retain", "rampart", "wall")
    count, high = collections.defaultdict(lambda: np.zeros(4)), []
    for rx, rn in P.regions():
        todo = lines(rx, rn, kinds)
        if not todo:
            continue
        R = L.Region(rx, rn, None)
        c, nrm = np.concatenate([x[2] for x in todo]), np.concatenate([L.normals(x[2]) for x in todo])
        ground = {d: np.maximum(R.ground(*(c[:, :2] + nrm * d).T), R.ground(*(c[:, :2] - nrm * d).T)) for d in (BESIDE, WIDE)}
        ends = np.cumsum([len(x[2]) for x in todo])[:-1]
        for (kind, h, q), a, b in zip(todo, np.split(ground[BESIDE], ends), np.split(ground[WIDE], ends)):
            size, top = L.lengths(q)[-1], q[:, 2] + h
            over = top - a
            count[kind] += (1, size, size * (over > HIGH + 0.05).mean(), size * (top - np.maximum(a, b) > HIGH + 0.05).mean())
            high.append((size * (over > HIGH + 0.05).mean(), kind, h, float(np.median(over)), *q[len(q) // 2, :2]))
    print(f"kind, lines, km, km more than {HIGH} m above the higher side ({BESIDE} m beside), km more than that above everything {WIDE:.0f} m beside")
    for kind, (n, *km) in sorted(count.items(), key=lambda x: -x[1][2]):
        print(f"{kind:18} {n:6.0f} {km[0] / 1000:8.1f} {km[1] / 1000:8.2f} {km[2] / 1000:8.2f}")
    for size, kind, h, over, e, n in sorted(high, reverse=True)[:int(sys.argv[2]) if len(sys.argv) > 2 else 30]:
        print(f"{size:5.0f} m {kind:16} {h:5.1f} m high, {over:4.1f} m above the higher side   --at {e:.0f},+3,{-n:.0f}")


if __name__ == "__main__":
    main()
