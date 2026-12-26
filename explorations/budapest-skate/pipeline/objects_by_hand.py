"""Last step of objects.py: what somebody saw standing in the wrong place, in front of a landmark or inside it, and what a landmark needs round it.

    python objects_by_hand.py          the same for a finished BUILD/objects.pkl (a second run changes nothing)

Afterwards: pack_trees.py, pack_props.py, pack_lamps.py, pack_albedo.py, pack_walks.py, pack.py all.
"""
import json
import pickle

import numpy as np

import common

MAPPED = 0                                                       # tree["source"]: this tree is on the map; all others were placed by a rule or seen in the canopy map
GONE = [                                                         # array, east, north, radius (m), why
    ("tree", 3111.5, 1515.7, 3.0, "Memorial of 1956: inside the wedge, where the model has its posts"),
    ("tree", 3096.4, 1514.8, 3.0, "Memorial of 1956: on the open paving before the tip"),
    ("tree", 2830.0, 2238.8, 1.5, "gate of the zoo: open forecourt in the photograph"),
    ("tree", 2832.4, 2245.2, 1.5, "gate of the zoo"),
]
AXIS = [                                                         # landmark, side (1: its front, -1: its back), arrays, metres to each side of its middle axis, metres before it
    ("zeneakademia", 1, ("table",), 4.5, 60),
]
VIEW = {                                                         # landmarks that trees hid from the street: the ones that are not on the map go in this strip before the front (half its width, its length)
    "szechenyi_bath": (12, 45), "ethnography_museum": (12, 60), "geological_institute": (9, 30), "varosmajor_church": (8, 45), "st_anne_church": (8, 40),
    "elisabeth_lookout": (8, 40), "kobanya_church": (8, 60), "kobanya_brewery": (8, 50), "athletics_centre": (14, 60), "sote_tower": (8, 60),
}
ROPE = 7.0                                                       # no tree so near to a rope of the chairlift
OAK, PLANTED = 20.0, 5.0                                         # trees that the House of Music needs in the holes of its roof: height, radius of the crown


def model(name):
    return json.loads((common.DATA / "landmarks" / f"{name}.json").read_text())


def before(v, name, side, half, length):
    """Which records of v stand in the strip before the front (side 1) or the back (-1) of a landmark."""
    m = model(name)
    a, de, dz = np.radians(m["place"]["yaw"]), v["e"] - m["place"]["x"], -v["n"] - m["place"]["z"]
    across, out = de * np.cos(a) - dz * np.sin(a), (de * np.sin(a) + dz * np.cos(a)) * side
    edge = m["max"][2] if side > 0 else -m["min"][2]
    return (np.abs(across) < half) & (out > edge - 2) & (out < edge + length)


def near_rope(t):
    out = np.zeros(len(t), bool)
    for rope in model("chairlift")["info"]["cable"]:
        p = np.array(rope)[:, :2]
        for a, b in zip(p[:-1], p[1:]):
            s = np.clip(((t["e"] - a[0]) * (b - a)[0] + (t["n"] - a[1]) * (b - a)[1]) / ((b - a) ** 2).sum(), 0, 1)
            out |= np.hypot(t["e"] - a[0] - s * (b - a)[0], t["n"] - a[1] - s * (b - a)[1]) < ROPE
    return out


def change(d):
    """d: the arrays of objects.pkl; changes them in place."""
    for array, e, n, r, why in GONE:
        off = np.hypot(d[array]["e"] - e, d[array]["n"] - n) < r
        print(f"{array}: {off.sum()} gone, {why}")
        d[array] = d[array][~off]
    for name, side, arrays, half, length in AXIS:
        for array in arrays:
            off = before(d[array], name, side, half, length)
            print(f"{array}: {off.sum()} gone from the axis of {name}")
            d[array] = d[array][~off]
    t = d["tree"]
    off = near_rope(t)
    print(f"tree: {off.sum()} gone under the chairlift")
    for name, (half, length) in VIEW.items():
        hides = before(t, name, 1, half, length) & (t["source"] != MAPPED)
        print(f"tree: {hides.sum()} gone before {name}")
        off |= hides
    t = t[~off]
    holes = np.array(model("house_of_music")["info"]["trees"])
    new = [p for p in holes if np.hypot(t["e"] - p[0], t["n"] - p[1]).min() > 0.5]
    if new:
        like = t[np.hypot(t["e"] - holes[0, 0], t["n"] - holes[0, 1]).argmin()]
        add = np.repeat(like[None], len(new))
        add["e"], add["n"] = np.array(new).T
        add["h"], add["r"], add["pit"] = OAK, PLANTED, 0
        t = np.concatenate([t, add])
    print(f"tree: {len(new)} new in the holes of the roof of the House of Music")
    d["tree"] = t


if __name__ == "__main__":
    path = common.BUILD / "objects.pkl"
    with open(path, "rb") as f:
        d = pickle.load(f)
    change(d)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "wb") as f:
        pickle.dump(d, f, protocol=5)
    tmp.rename(path)
