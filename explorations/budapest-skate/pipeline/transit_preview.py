"""Pictures for looking at the results: the map of all lines, and rails with their overhead wires at a few places."""
import pickle

import numpy as np

import transit_osm
from transit_base import (BUILD, MODE_BUS, MODE_CHILDREN, MODE_COG, MODE_FUNICULAR, MODE_HEV, MODE_TRAM, MODE_TROLLEY)
from transit_draw import Canvas

PREVIEW = BUILD / "preview"
PLACES = {"oktogon": (1693, 860), "kossuth": (640, 1050), "deak_astoria": (1330, -260), "nyugati": (1180, 1370),
          "moricz": (520, -2230), "keleti": (3180, 180), "margit_hid": (330, 1890), "szell_kalman": (-1180, 1020),
          "danube_bank": (610, -180), "blaha": (2330, -120), "gellert": (960, -1560), "orczy": (3700, -900)}
HALF = 110.0             # metres shown to each side of a place
KIND_COLOR = {"tram": (40, 40, 200), "hev": (20, 120, 20), "rail": (90, 90, 90), "cog": (200, 0, 160), "metro": (0, 160, 220),
              "narrow_gauge": (0, 110, 160), "funicular": (160, 60, 0)}
MAST_COLOR = [(0, 0, 0), (0, 140, 255), (255, 0, 140), (200, 0, 0), (0, 200, 200)]  # mapped, centre, side, span, portal
CROSS_COLOR = [(0, 140, 255), (230, 150, 60), (0, 200, 200)]                         # arm, span wire, beam
LINE_COLOR = {MODE_TRAM: (0, 170, 240), MODE_HEV: (60, 140, 0), MODE_COG: (200, 0, 160), MODE_TROLLEY: (40, 40, 210),
              MODE_BUS: (220, 160, 60), MODE_CHILDREN: (90, 30, 150), MODE_FUNICULAR: (0, 0, 0)}


def _near(xy, e, n, r):
    lo, hi = np.min(xy, axis=0), np.max(xy, axis=0)
    return lo[0] < e + r and hi[0] > e - r and lo[1] < n + r and hi[1] > n - r


def overhead_places(rails, half=HALF, size=900):
    houses = [ring for ring, _, _ in transit_osm.walls()]
    corner = np.array([ring[0] for ring in houses])
    over = rails["overhead"]
    for name, (e, n) in PLACES.items():
        c = Canvas(e - half, n - half, e + half, n + half, 2 * half / size)
        for k in np.flatnonzero(np.abs(corner - (e, n)).max(1) < half + 80):
            c.polygon(houses[k], (226, 226, 226))
        for t in rails["tracks"]:
            if _near(t["xy"], e, n, half):
                c.line(t["xy"], KIND_COLOR[t["kind"]] if not t["tunnel"] else (210, 200, 170), 2)
        for w in over["wires"]:
            if _near(w["xyz"][:, :2], e, n, half):
                c.line(w["xyz"][:, :2], (90, 200, 90), 1)
        x = over["cross"]
        for r in x[(abs(x["e0"] - e) < half + 30) & (abs(x["n0"] - n) < half + 30)]:
            c.line(np.array([[r["e0"], r["n0"]], [r["e1"], r["n1"]]]), CROSS_COLOR[r["what"]], 1)
        m = over["masts"]
        for r in m[(abs(m["e"] - e) < half) & (abs(m["n"] - n) < half)]:
            c.dot((r["e"], r["n"]), MAST_COLOR[r["what"]], 4)
        c.label(8, 20, name)
        c.save(PREVIEW / f"transit_wires_{name}.png")


def line_map(paths, patterns, name="transit_lines", box=(-11500, -11000, 11500, 12500), res=11.0):
    c = Canvas(*box, res)
    order = [MODE_BUS, MODE_TROLLEY, MODE_TRAM, MODE_HEV, MODE_COG, MODE_CHILDREN, MODE_FUNICULAR]
    for mode in order:
        for k in sorted({p["path"] for p in patterns if p["mode"] == mode and p.get("source", 0) is not None}):
            c.line(paths[k]["xy"], LINE_COLOR[mode], 2 if mode in (MODE_BUS, MODE_TROLLEY) else 3)
    c.save(PREVIEW / f"{name}.png")


if __name__ == "__main__":
    with open(BUILD / "rails.pkl", "rb") as f:
        overhead_places(pickle.load(f))
