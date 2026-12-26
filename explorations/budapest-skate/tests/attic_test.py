"""Do the things on the roofs stand on the roofs that the game draws, with their whole foot, and do the chimneys end above them?  Compares pack/attic with pack/buildings of the same regions.
    python tests/attic_test.py [rx,rn ...]          without regions: four of the inner city, Buda and an estate"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import pack_attic as A
import packlib as P
import prop_kinds as K

FIRST = K.NUMBER["roof_stack_2"]
FLOATS, SUNK = 6, 25                                               # cm; the feet reach at least 30 cm into the roof, and on a crest the drawn face can be some cm higher than the one in roofs.pkl


def roof_heights(x, y, pe, pn):
    """Height of the highest roof face above each place (2 cm units of the region) in cm, -1 where there is none."""
    corners, side = [], P.REGION / P.XY_UNIT
    for i, j in np.ndindex(3, 3):                                  # a house at the border may stand in the file of the next region
        f = P.PACK / "buildings" / f"r_{x + i - 1}_{y + j - 1}.npz"
        if f.exists():
            with np.load(f) as d:
                rv, ri, tiles = d["rv"], d["ri"].astype(int).reshape(-1, 3), d["tiles"]
            t = np.concatenate([ri[t[4] // 3:(t[4] + t[5]) // 3] + t[2] for t in tiles])
            v = np.column_stack([rv[:, 0].astype(float) + (i - 1) * side, rv[:, 1].astype(float) - (j - 1) * side, rv[:, 2].view(np.uint16).astype(float)])[t]
            corners.append(v[(np.abs(v[:, :, :2]).min(1) < 0.55 * side).all(1)])
    p, out = np.concatenate(corners), np.full(len(pe), -1.0)
    d = (p[:, 1, 0] - p[:, 0, 0]) * (p[:, 2, 1] - p[:, 0, 1]) - (p[:, 1, 1] - p[:, 0, 1]) * (p[:, 2, 0] - p[:, 0, 0])
    p, d = p[np.abs(d) > 1], d[np.abs(d) > 1]
    order = np.argsort(pe)
    lo, hi = np.searchsorted(pe[order], p[:, :, 0].min(1) - 1), np.searchsorted(pe[order], p[:, :, 0].max(1) + 1)
    for k in range(len(p)):
        i = order[lo[k]:hi[k]]
        if not len(i):
            continue
        a, b, c = p[k]
        s = ((pe[i] - a[0]) * (c[1] - a[1]) - (pn[i] - a[1]) * (c[0] - a[0])) / d[k]
        t = ((pn[i] - a[1]) * (b[0] - a[0]) - (pe[i] - a[0]) * (b[1] - a[1])) / d[k]
        ok = (s > -0.01) & (t > -0.01) & (s + t < 1.01)
        out[i[ok]] = np.maximum(out[i[ok]], a[2] + s[ok] * (b[2] - a[2]) + t[ok] * (c[2] - a[2]))
    return out


def hangs(x, y, m):
    """Things that stand upright and show their lower end at one of the corners."""
    size = np.array([A.SIZE.get(n, (0, 0, 9)) for n in K.NAMES])[m[:, 3] & 255] * ((m[:, 7] & 255) / 128)[:, None]
    upright = np.flatnonzero((m[:, 5] == 0) & (size[:, 2] < 5))
    m, size, out = m[upright], size[upright] / P.XY_UNIT, np.zeros(len(m), bool)
    yaw = m[:, 4].astype(float) * np.pi / 32768                    # of the game: x' = x cos + z sin, z' = -x sin + z cos
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        u, w = a * size[:, 0], b * size[:, 1]
        h = roof_heights(x, y, m[:, 0].view(np.int16) + u * np.cos(yaw) + w * np.sin(yaw), m[:, 1].view(np.int16) - u * np.sin(yaw) + w * np.cos(yaw))
        out[upright] |= h < m[:, 2] - size[:, 2] * 2 - 8            # cm; size is in units of 2 cm
    print(f"    {out.sum()} of {len(m)} that stand upright hang over an edge")
    return out


def low_stacks(x, y, m):
    """-> how many stacks end below the highest roof within 4.5 m, and how many stacks there are.  Some always do: beside a taller house, a tower or a lift house."""
    height = np.array([A.HEIGHT.get(n, 0.0) for n in K.NAMES])[m[:, 3] & 255]
    height[(m[:, 3] & 255) == K.NUMBER["roof_flues"]] = 1.5        # of the bricks, without the tubes
    m, height = m[height > 0], height[height > 0]
    e, n, top = m[:, 0].view(np.int16).astype(float), m[:, 1].view(np.int16).astype(float), m[:, 2] + 100 * height * (m[:, 7] & 255) / 128
    high = np.max([roof_heights(x, y, e + d * np.cos(a) / P.XY_UNIT, n + d * np.sin(a) / P.XY_UNIT) for a in np.arange(8) * np.pi / 4 for d in (1.5, 3.0, 4.5)], axis=0)
    return int((top < high).sum()), len(m)


def main():
    bad = total = low = stacks = 0
    for r in sys.argv[1:] or ["1,0", "1,-1", "-1,0", "2,-1"]:
        x, y = map(int, r.split(","))
        with np.load(P.PACK / "attic" / f"r_{x}_{y}.npz") as d:
            pa, tiles = d["pa"], d["tiles"]
        kind = pa[:, 3] & 255
        assert (kind >= FIRST).all() and tiles[:, 1].sum() == len(pa), "wrong kinds or tiles"
        m = pa[(kind != K.NUMBER["roof_ac"]) & (kind != K.NUMBER["roof_walkway"])]                                # those have other rules
        h = roof_heights(x, y, m[:, 0].view(np.int16).astype(float), m[:, 1].view(np.int16).astype(float))
        off = m[:, 2] - h                                          # cm, positive: in the air
        far = (off > FLOATS) | (off < -SUNK)
        print(f"{r}: {len(pa)} things, {len(m)} on roofs, {(off > FLOATS).sum()} float by more than {FLOATS} cm, {(off < -SUNK).sum()} sunk by more than {SUNK} cm, {((off < -FLOATS) & ~far).sum()} sunk by {FLOATS} to {SUNK} cm; {(h < 0).sum()} without a roof")
        for i in np.argsort(-np.abs(off))[:3]:
            print("   ", K.NAMES[m[i, 3] & 255], "at", round((x + 0.5) * 1024 + m[i, 0].view(np.int16) * 0.02, 1), round((y + 0.5) * 1024 - m[i, 1].view(np.int16) * 0.02, 1), "is", int(m[i, 2]), "roof", int(h[i]))
        far[~far] |= hangs(x, y, m[~far])
        a, b = low_stacks(x, y, m)
        low, stacks = low + a, stacks + b
        bad, total = bad + far.sum(), total + len(m)
    print(f"{low} of {stacks} stacks end below a roof within 4.5 m")
    print(f"{bad} of {total} wrong")
    if low > 0.2 * stacks:
        raise SystemExit("too many stacks are too low")
    if bad > 0.002 * total:
        raise SystemExit("too many: were pack_attic.py and pack_buildings.py run on the same roofs.pkl and terrain?")


if __name__ == "__main__":
    main()
