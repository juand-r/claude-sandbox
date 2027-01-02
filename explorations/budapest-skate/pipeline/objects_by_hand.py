"""Last step of objects.py: what somebody saw standing in the wrong place, in front of a landmark or inside it, and what a landmark needs round it.

    python objects_by_hand.py          the same for a finished BUILD/objects.pkl (a second run changes nothing)

Afterwards: pack_trees.py, pack_props.py, pack_lamps.py, pack_albedo.py, pack_walks.py, pack.py all.
"""
import json
import pickle

import numpy as np

import common
import objects_shelters
import squares
from objects_lamps import KINDS, LAMP, SHAPE, TINTS

MAPPED = 0                                                       # tree["source"]: this tree is on the map; all others were placed by a rule or seen in the canopy map
ADDED = 1                                                        # lamp["source"]: not on the map
GONE = [                                                         # array, east, north, radius (m), why
    ("tree", 3111.5, 1515.7, 3.0, "Memorial of 1956: inside the wedge, where the model has its posts"),
    ("tree", 3096.4, 1514.8, 3.0, "Memorial of 1956: on the open paving before the tip"),
    ("tree", 2830.0, 2238.8, 1.5, "gate of the zoo: open forecourt in the photograph"),
    ("tree", 2832.4, 2245.2, 1.5, "gate of the zoo"),
    *[("lamp", e, n, 1.0, "square before the Basilica: its axis is free of lamps (ref/landmarks/st_stephens_basilica/02 and 09)") for e, n in ((925.4, 304.7), (946.2, 307.7), (967.0, 310.7))],
]
AXIS = [                                                         # landmark, side (1: its front, -1: its back), arrays, metres to each side of its middle axis, metres before it
    ("zeneakademia", 1, ("table",), 4.5, 60),
]
VIEW = {                                                         # landmarks that trees hid from the street: the ones that are not on the map go in this strip before the front (half its width, its length)
    "szechenyi_bath": (12, 45), "ethnography_museum": (12, 60), "geological_institute": (9, 30), "varosmajor_church": (8, 45), "st_anne_church": (8, 40),
    "elisabeth_lookout": (8, 40), "kobanya_church": (8, 60), "kobanya_brewery": (8, 50), "athletics_centre": (14, 60), "sote_tower": (8, 60),
}
ROPE = 7.0                                                       # no tree so near to a rope of the chairlift
# Lamps on the squares round Puskas Arena and Papp Laszlo Sportarena, which are not on the map: neutral white, some 9 m high and 33 m apart as in the photographs at night (ref/landmarks/puskas_arena/10
# and 11, papp_laszlo_arena/03 and 12).  East, north; computed once on the paving, 7 m from the arenas, 3 m from trees and 24 m from lamps that were there.
ARENAS = ("puskas_arena", "papp_laszlo_arena")
ARENA_LAMPS = [
    (4188, 458), (4196, 534), (4208, 502), (4208, 566), (4212, 434), (4212, 626), (4220, 470), (4244, 398), (4244, 446), (4268, 422), (4292, 750), (4300, 410), (4316, 774), (4336, 406), (4340, 750),
    (4340, 798), (4348, 834), (4360, 382), (4364, 774), (4372, 414), (4376, 810), (4388, 750), (4404, 382), (4404, 426), (4412, 726), (4444, 382), (4444, 430), (4444, 738), (4456, 462), (4456, 694),
    (4468, 358), (4468, 406), (4468, 494), (4472, 662), (4484, 606), (4488, 434), (4492, 470), (4492, 518), (4492, 566), (4496, 638), (4516, 542), (4516, 590), (4524, 506), (4528, 626), (4540, 566),
    (4548, 482), (4564, 590), (4592, 474), (4600, 586), (4624, 462), (4640, 574), (4660, 454), (4676, 566), (4696, 450), (4712, 558), (4724, 430), (4736, 462), (4744, 498), (4744, 570), (4748, 534),
    (4800, 562), (4824, 334), (4828, 290), (4828, 370), (4828, 418), (4852, 266), (4852, 314), (4852, 394), (4868, 538), (4876, 370), (4904, 342), (4908, 290), (4924, 370), (4940, 310), (4948, 346),
    (4972, 322), (4972, 370), (4996, 394), (5004, 334), (5004, 482), (5020, 370), (5032, 426), (5044, 346), (5044, 394), (5056, 302), (5068, 370),
]
# The square before the Basilica: tall iron masts of the old kind with a crook and sodium lamps on both sides, their arms towards the middle (photograph at dawn, ref/landmarks/st_stephens_basilica/02).  The map has those of the
# north side, without their height; the south side is their mirror image.  Metres beside the axis and before the middle of the Basilica (the frame of squares.py).
BASILICA_MASTS = [(x, y) for x in (-19.5, 18.5) for y in (137.0, 110.1, 85.7)]
STRONG = 3                                                       # these lamps count as three of a street, about 250 W: on the photograph they outshine the sky of the dawn in the middle of the square
# The crossing at Astoria: cast-iron columns 11 m high with four arms.  The first is in the map without its height; the others stand where two photographs solved against the Hotel Astoria see them (Cabeza2000,
# September 2024, and Derbrauni, 16 July 2025), within about 3 m.  Kossuth Lajos utca has plain masts there and no candelabra, as far as the photograph of 2024 looks into it.
ASTORIA, ALONE = [(1488.03, -384.13), (1493.0, -412.5), (1472.4, -386.2), (1495.5, -446.0)], 18.0                # places; metres round them in which the rules put no lamp of their own
KOSSUTH_LAJOS, TOWARDS, AS_FAR, BESIDE = (1475.0, -405.0), 251.5, 170.0, 17.0                                    # the crossing, compass direction of the street, metres along and beside its axis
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


def masts(lamps, places, aims, tint, finished, strength=1, kind="mast"):
    """The lamps with a mast at each place [n, 2] whose arm points to its aim [n, 2]; a lamp that stands there already becomes the mast.  strength: 1 is the lamp of a street.
    finished: directions are compass bearings already; objects.py turns them only after this step, from angles in radians."""
    lamps = lamps[(np.hypot(lamps["e"][:, None] - places[:, 0], lamps["n"][:, None] - places[:, 1]) > 1.0).all(1)]
    add, to = np.zeros(len(places), LAMP), aims - places
    add["e"], add["n"] = places.T
    add["dir"] = np.degrees(np.arctan2(to[:, 0], to[:, 1])) % 360 if finished else np.arctan2(to[:, 1], to[:, 0])
    add["h"], add["arm"], one = SHAPE[KINDS[kind]]
    add["lights"] = one * strength
    add["kind"], add["tint"], add["source"], add["a"], add["b"] = KINDS[kind], TINTS[tint], ADDED, places, places
    return np.concatenate([lamps, add])


def arena_lamps(lamps, finished):
    new = np.array([p for p in ARENA_LAMPS if np.hypot(lamps["e"] - p[0], lamps["n"] - p[1]).min() > 1.0], float).reshape(-1, 2)
    print(f"lamp: {len(new)} new round the two arenas")
    at = np.array([[m["place"]["x"], -m["place"]["z"]] for m in map(model, ARENAS)])
    return masts(lamps, new, at[np.hypot(*(at[None] - new[:, None]).transpose(2, 0, 1)).argmin(1)], "led_neutral", finished)


def basilica_lamps(lamps, finished):
    frame = squares.frame("basilica")
    return masts(lamps, np.array(squares.turned(*frame, BASILICA_MASTS)), np.array(squares.turned(*frame, [(0.0, y) for _, y in BASILICA_MASTS])), "sodium", finished, STRONG, "ornate_mast")


def astoria_lamps(lamps, finished):
    at, a = np.array(ASTORIA), np.radians(TOWARDS)
    far = np.hypot(lamps["e"][:, None] - at[:, 0], lamps["n"][:, None] - at[:, 1]).min(1)
    lamps = lamps[(far > ALONE) | (lamps["source"] != ADDED) | (lamps["kind"] == KINDS["large_candelabra"])].copy()
    de, dn = lamps["e"] - KOSSUTH_LAJOS[0], lamps["n"] - KOSSUTH_LAJOS[1]
    along, beside = de * np.sin(a) + dn * np.cos(a), de * np.cos(a) - dn * np.sin(a)
    plain = (lamps["kind"] == KINDS["large_candelabra"]) & (along > -20) & (along < AS_FAR) & (np.abs(beside) < BESIDE)
    lamps["kind"][plain], (lamps["h"][plain], lamps["arm"][plain], lamps["lights"][plain]) = KINDS["mast"], SHAPE[KINDS["mast"]]
    print(f"lamp: {plain.sum()} candelabra of Kossuth Lajos utca are masts, {len(at)} columns with four arms at Astoria")
    return masts(lamps, at, at + (np.sin(a), np.cos(a)), "led_warm", finished, 1, "four_arms")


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
    if "meta" in d:
        d["meta"]["codes"]["lamp"]["kind"] = {v: k for k, v in KINDS.items()}      # a finished file may be older than a kind of lamp
    d["lamp"] = astoria_lamps(basilica_lamps(arena_lamps(d["lamp"], "meta" in d), "meta" in d), "meta" in d)
    d["shelter"] = objects_shelters.add(d["shelter"], "meta" in d)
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
