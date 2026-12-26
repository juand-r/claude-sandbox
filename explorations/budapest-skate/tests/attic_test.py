"""Do the things on the roofs stand on the roofs that the game draws?  Compares pack/attic with pack/buildings of the same regions.
    python tests/attic_test.py [rx,rn ...]          without regions: four of the inner city, Buda and an estate"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import packlib as P
import prop_kinds as K

FIRST = K.NUMBER["roof_stack_2"]


def roof_heights(x, y, pe, pn):
    """Height of the highest roof face above each place (2 cm units of the region) in cm, -1 where there is none."""
    with np.load(P.PACK / "buildings" / f"r_{x}_{y}.npz") as d:
        rv, ri, tiles = d["rv"], d["ri"].astype(int).reshape(-1, 3), d["tiles"]
    f = np.concatenate([ri[t[4] // 3:(t[4] + t[5]) // 3] + t[2] for t in tiles])
    v = np.column_stack([rv[:, 0].astype(float), rv[:, 1].astype(float), rv[:, 2].view(np.uint16).astype(float)])
    p, out = v[f], np.full(len(pe), -1.0)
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


def main():
    bad = total = 0
    for r in sys.argv[1:] or ["1,0", "1,-1", "-1,0", "2,-1"]:
        x, y = map(int, r.split(","))
        with np.load(P.PACK / "attic" / f"r_{x}_{y}.npz") as d:
            pa, tiles = d["pa"], d["tiles"]
        kind = pa[:, 3] & 255
        assert (kind >= FIRST).all() and tiles[:, 1].sum() == len(pa), "wrong kinds or tiles"
        m = pa[(kind != K.NUMBER["roof_ac"]) & (kind != K.NUMBER["roof_walkway"])]                                # those have other rules
        h = roof_heights(x, y, m[:, 0].view(np.int16).astype(float), m[:, 1].view(np.int16).astype(float))
        off = np.abs(h - m[:, 2])
        far = off > 6
        print(f"{r}: {len(pa)} things, {len(m)} on roofs, {far.sum()} of them more than 6 cm off the roof, largest {off.max():.0f} cm")
        for i in np.argsort(-off)[:3]:
            print("   ", K.NAMES[m[i, 3] & 255], "at", round((x + 0.5) * 1024 + m[i, 0].view(np.int16) * 0.02, 1), round((y + 0.5) * 1024 - m[i, 1].view(np.int16) * 0.02, 1), "is", int(m[i, 2]), "roof", int(h[i]))
        bad, total = bad + far.sum(), total + len(m)
    print(f"{bad} of {total} wrong")
    if bad > 0.002 * total:
        raise SystemExit("too many: were pack_attic.py and pack_buildings.py run on the same roofs.pkl and terrain?")


if __name__ == "__main__":
    main()
