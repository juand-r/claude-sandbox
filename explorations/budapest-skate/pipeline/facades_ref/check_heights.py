"""Independent check of the heights: laser heights of roofs (ICESat-2, prepared by the building model) against our rule, storey by storey.

For every style and number of storeys (OpenStreetMap) it prints the middle values of the 10 %, 50 % and 90 % points of the laser heights on these
buildings, and the eave height that the mean values of rules.py give. On a flat roof our eave should lie at the 50 % point or a little above it (parapet).
On a pitched roof it should lie clearly below the 90 % point. The 10 % point often lies on low wings and in yards.

An earlier version compared only the slope of height over storeys. That says little: the range of the slope is up to 1.3 m wide, and it moves when
the building model gives buildings another style.

Reads BUILD/buildings_cache/{laser,guess,style}, written by the building model; writes check_heights.json: style -> storeys -> values.
"""
import json
import pickle

import numpy as np

import commons as C
import rules as RU

CACHE = C.HERE.parents[2] / "budapest-build" / "buildings_cache"
STYLES = ("eclectic", "secession", "baroque", "modern30", "socreal", "slab60", "panel", "new_res", "new_office", "villa", "house")
LEAST = 6          # buildings needed for a line
MOST_STOREYS = 12


def main():
    las, guess = np.load(CACHE / "laser.npz"), np.load(CACHE / "guess.npz")
    with open(CACHE / "style.pkl", "rb") as f:
        style = np.array(pickle.load(f)["style"])
    out = {}
    for s in STYLES:
        of_style = (style == s) & (las["good"] == 1) & (guess["known"] > 0)
        out[s] = {}
        for levels in range(1, MOST_STOREYS + 1):
            k = of_style & (guess["levels"] == levels)
            if k.sum() < LEAST:
                continue
            p10, p50, p90 = (round(float(np.median(las[h][k])), 1) for h in ("h10", "h50", "h90"))
            out[s][str(levels)] = dict(n=int(k.sum()), laser_10=p10, laser_50=p50, laser_90=p90, our_eave=round(RU.eave(s, levels), 1))
            print(f"{s:12s}{levels:3d} storeys  n {k.sum():4d}   laser {p10:5.1f} {p50:5.1f} {p90:5.1f}   our eave {out[s][str(levels)]['our_eave']:5.1f}")
    (C.HERE / "check_heights.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
