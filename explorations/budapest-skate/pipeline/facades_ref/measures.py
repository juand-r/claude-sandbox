"""Positions read off the rectified views by eye, and the sizes in metres that follow from them.

All numbers in FACADES are plane coordinates (u to the right, v down, in units of the camera distance D), read with
the ruler drawn by view.py. Reading error: about 0.003 units, that is 6-9 cm. The scale D comes from the length of
the street front in OpenStreetMap (front.py): D = front / (uR - uL).

rows: (storey, v of the sill, v of the head, width of one window opening in u[, v of the real foot of a french window]).
Storeys: g ground, m mezzanine or raised ground floor, 1.. upper. Width None: opening partly hidden, only used for the storey height.
DIRECT holds facades that were read in metres at once (scale from the street front as well, or a remark if not).
usage: measures.py          prints the table and writes measures.json
"""
import json
from collections import defaultdict

import numpy as np

import commons as C

SILL = 0.88        # m, height of a window sill above the floor (0.83 m measured at balcony doors of Attila út 53)

# short, style, street, number, front in m, (uL, uR), v ground, (v cornice underside at the wall, v top edge), bay in u,
# rows, gate (width in u, v head) or None, length of the cornice / length of the wall or None, storeys seen
FACADES = [
    ("a9", "eclectic", "Andrássy út", "9", 31.2, (-.519, .519), .035, (-.696, -.743), .1079,
     [("g", .035, -.120, .057), ("1", -.2165, -.3177, .0418), ("2", -.395, -.476, .038), ("3", -.556, -.6266, .0354)], (.076, -.129), None),
    ("a17", "eclectic", "Andrássy út", "17", 22.3, (-.478, .4257), .2584, (-.563, -.63), .1172,
     [("g", .2436, .078, .0713), ("1", -.0208, -.1198, .0525), ("2", -.2119, -.302, .0466), ("3", -.391, -.4743, .0436)], (.0782, .075), None),
    ("a31", "eclectic", "Andrássy út", "31", 24.5, (-.504, .456), .294, (-.516, -.551), .1021,
     [("g", .286, .144, .048), ("1", .039, -.054, .044), ("2", -.143, -.223, .040), ("3", -.311, -.389, .036)], (.067, .136), None),
    ("a74", "eclectic", "Andrássy út", "74", 21.5, (-.454, .402), .294, (-.416, -.460), .107,
     [("g", .26, .149, .047), ("1", .052, -.029, .0353), ("2", -.110, -.191, .039), ("3", -.265, -.346, .039)], (.070, .135), 1.017),
    ("t13", "eclectic", "Teréz körút", "13", 23.3, (-.523, .5207), .2244, (-.6085, -.674), .137,
     [("g", .0963, .0159, .0488), ("1", -.0866, -.190, .0634), ("2", -.339, -.440, .0634)], (.101, .017), None),
    ("t27", "eclectic", "Teréz körút", "27", 30.2, (-.727, .514), .144, (-.748, -.794), .126,
     [("1", -.128, -.228, .0472), ("2", -.312, -.405, .0445), ("3", -.495, -.5845, .042)], (.0865, -.037), 1.046),
    ("f12", "eclectic", "Ferenc körút", "12", 19.8, (-.243, .487), .265, (-.536, -.573), None,
     [("g", .265, .118, .083), ("1", .053, -.022, .037), ("2", -.0994, -.183, .038), ("3", -.247, -.328, .040), ("4", -.392, -.465, .037)],
     (.0555, .118), 1.025),
    ("f16", "eclectic", "Ferenc körút", "16", 17.2, (-.135, .487), .271, (-.4425, -.486), .0839,
     [("g", .271, .115, .063), ("1", .036, -.046, .0376), ("2", -.122, -.205, .041), ("3", -.284, -.366, .041)], None, 1.045),
    ("f18", "eclectic", "Ferenc körút", "18", 19.0, (-.401, .36), .281, (-.487, -.560), None,
     [("g", .196, .107, .036), ("1", .0186, -.0746, .036), ("2", -.158, -.251, .036), ("3", -.330, -.419, .0395)], (.0877, .0855), 1.0317),
    ("f28", "eclectic", "Ferenc körút", "28", 21.2, (-.492, .424), .329, (-.428, -.485), .1097,
     [("g", .329, .174, .066), ("1", .074, -.006, .042), ("2", -.098, -.181, .044), ("3", -.263, -.343, .040)], (.080, .169), 1.027),
    ("f32", "eclectic", "Ferenc körút", "32", 20.3, (-.4346, .393), .353, (-.412, -.456), .1105,
     [("g", .353, .198, .070), ("1", .100, -.008, .041), ("2", -.079, -.172, .041), ("3", -.250, -.332, .043)], (.066, .20), 1.0336),
    ("f34", "eclectic", "Ferenc körút", "34", 24.9, (-.499, .425), .276, (-.474, -.508), None,
     [("g", .276, .115, .092), ("1", .032, -.046, .037), ("2", -.136, -.216, .037), ("3", -.303, -.380, .039)], (.082, .12), 1.0277),
    ("b19", "eclectic", "Belgrád rakpart", "19", 30.5, (-.540, .460), .228, (-.4135, -.439), .090,
     [("g", .197, .106, .042), ("1", .0154, -.0606, .033), ("2", -.130, -.204, .033), ("3", -.268, -.336, .032)], (.073, .0915), 1.01),
    ("b34", "eclectic", "Belgrád rakpart", "3-4", 24.5, (-.462, .407), .070, (-.79, None), .0975,
     [("g", .070, -.0387, .055), ("1", -.114, -.2024, .044), ("2", -.272, -.357, .044), ("3", -.4226, -.503, .044), ("4", -.564, -.6206, None)],
     (.066, -.055), None),

    ("b17", "secession", "Belgrád rakpart", "17", 16.1, (-.305, .301), .303, (-.509, -.522), None,
     [("m", .200, .118, .072), ("1", .070, -.030, .087), ("2", -.075, -.178, .087), ("3", -.222, -.313, .087), ("4", -.398, -.443, .087)], None, None),
    ("b26", "secession", "Belgrád rakpart", "26", 34.5, (-.471, .386), .21, (-.49, -.508), .1145,
     [("m", .141, .0945, .048), ("1", .041, -.011, .048), ("2", -.059, -.110, .048), ("3", -.156, -.2055, .048), ("4", -.249, -.299, .048),
      ("5", -.345, -.392, .048), ("6", -.445, -.489, .048)], None, None),
    ("b22", "secession", "Belgrád rakpart", "22", 21.7, (-.438, .263), .048, (-.644, -.6955), .093,
     [("g", .048, -.0855, .048), ("1", -.146, -.219, .0353), ("2", -.2725, -.349, .0353), ("3", -.398, -.470, .0353), ("4", -.5234, -.595, .0353)],
     (.050, -.0855), None),
    ("b1315", "secession", "Belgrád rakpart", "13-15", 26.6, (-.498, .455), .338, (-.50, -.539), .19,
     [("1", .152, .079, .077), ("2", .009, -.064, .077), ("3", -.1305, -.200, .077), ("4", -.266, -.337, .077), ("5", -.397, -.474, .077)],
     None, None),
    ("b16", "secession", "Belgrád rakpart", "16", 17.4, (-.3436, .256), .274, (-.61, -.631), None,
     [("1", .065, -.009, .0705), ("2", -.080, -.157, .0705), ("3", -.224, -.299, .0705), ("4", -.373, -.445, .0705), ("5", -.512, -.5756, .0705)],
     None, None),
    ("bb50", "secession", "Bartók Béla út", "50", 22.7, (-.470, .410), .204, (-.731, -.765), None,
     [("2", -.158, -.2385, .065), ("3", -.308, -.384, .065), ("4", -.458, -.534, .065), ("5", -.607, -.683, .065)], None, None),

    ("fo5", "baroque", "Fortuna utca", "5", 14.0, (-.6286, .6286), .181, (-.462, -.528), .194,
     [("g", .114, -.0537, .1035), ("1", -.236, -.398, .094)], (.2148, -.059), None),
    ("fo13", "baroque", "Fortuna utca", "13", 11.3, (-.424, .5056), .253, (-.28, -.3646), .28,
     [("g", .191, .059, .090), ("1", -.098, -.248, .089)], (.2196, .0255), None),
    ("fo7", "baroque", "Fortuna utca", "7", 10.7, (-.318, .454), .1156, (-.422, -.499), .261,
     [("g", .0137, -.1087, .080), ("1", -.239, -.376, .078)], (.167, -.1167), None),
    ("fo19", "baroque", "Fortuna utca", "19", 7.5, (-.349, .3446), .278, (-.381, -.436), .218,
     [("g", .121, -.038, .0915), ("1", -.194, -.357, .1065)], None, None),
    ("or11", "baroque", "Országház utca", "11", 17.9, (-.396, 1.101), .091, (-.58, -.655), .216,
     [("g", -.021, -.149, .0875), ("1", -.336, -.4975, .0785)], (.2125, -.161), None),
    ("or7", "baroque", "Országház utca", "7", 18.2, (-1.345, .0785), .11, (-.554, -.651), .2229,
     [("g", .067, -.07, .0643), ("1", -.290, -.467, .0914)], (.191, -.124), None),
    ("or8", "baroque", "Országház utca", "8", 17.9, (-.599, .723), .113, (-.721, -.826), .253,
     [("g", .035, -.0915, .089), ("1", -.2476, -.424, .081), ("2", -.564, -.689, .081)], (.215, -.129), None),
    ("ta7", "baroque", "Tárnok utca", "7", 19.6, (-.625, .557), .108, (-.484, None), .209,
     [("g", .023, -.075, .073), ("1", -.257, -.3815, .0728)], (.150, -.152), None),
    ("ur18", "baroque", "Úri utca", "18", 16.5, (-.378, 1.446), .151, (-.617, -.6866), .403,
     [("g", .0216, -.128, .116), ("1", -.30, -.471, .0896)], (.224, -.141), None),

    ("b2", "modern30", "Belgrád rakpart", "2", 23.2, (-.531, .4137), .3115, (None, None), .184,
     [("g", .232, .1645, .1205), ("1", .091, .0215, .1205), ("2", -.048, -.1175, .1205), ("3", -.186, -.255, .1205), ("4", -.325, -.394, .1205),
      ("5", -.466, -.535, .1205), ("6", -.606, -.674, .1205)], (.113, .163), None),
    ("at53", "modern30", "Attila út", "53", 14.7, (-.366, .409), .397, (-.568, -.623), .100,
     [("g", .319, .23, .068), ("1", .138, .048, .068), ("2", -.047, -.139, .068), ("3", -.232, -.321, .068), ("4", -.415, -.507, .068)],
     (.066, .25), None),
    ("at57", "modern30", "Attila út", "57", 17.7, (-.399, .4657), .229, (-.665, -.727), .130,
     [("g", .089, .007, .056), ("1", -.0776, -.164, .056), ("2", -.244, -.331, .056, -.199), ("3", -.4036, -.490, .056, -.3656), ("4", -.575, -.642, .056)],
     (.139, .008), None),
    ("at69", "modern30", "Attila út", "69", 15.5, (-.430, .414), .0885, (None, -1.12), None,
     [("g", .0187, -.067, .095), ("1", -.183, -.263, .147), ("2", -.3766, -.4576, .147), ("3", -.5736, -.652, .147), ("4", -.763, -.8416, .147),
      ("5", -.955, -1.035, .147)], None, None),
    ("bb52", "modern30", "Bartók Béla út", "52", 22.9, (-.249, .5753), .027, (None, -.875), None,
     [("1", -.170, -.249, .073), ("4", -.579, -.6585, .078), ("5", -.716, -.794, .078)], None, None),

    ("va45", "slab60", "Belgrád rakpart", "5", 13.2, (-.228, .366), .286, (None, -.793), None,
     [("1", -.012, -.065, None), ("2", -.142, -.193, None), ("3", -.271, -.322, None), ("4", -.399, -.450, None), ("5", -.527, -.579, None),
      ("6", -.656, -.709, None)], None, None),
]
# id, style, address, front, then what was read: sizes in metres
DIRECT = [
    dict(id="v34", style="villa", address=["Benczúr utca", "34"], front=20.7, storeys=[4.67], window=[("g", 1.43, 2.48), ("1", 1.43, 2.59)], wall=12.3),
    dict(id="v7", style="villa", address=["Fenyő utca", "7"], front=18.1, storeys=[3.50, 3.50], window=[("g", 1.81, 1.60), ("1", 1.50, 1.60)]),
    dict(id="vn47", style="villa", address=["Németvölgyi út", "47"], front=11.8, storeys=[3.26, 3.26], window=[("1", .96, 1.65)]),
    dict(id="vr1", style="villa", address=["Rippl-Rónai utca", "1"], front=13.7, storeys=[], window=[("1", 1.31, 1.64)], wall=6.5),
    dict(id="vf6", style="villa", address=["Városligeti fasor", "6"], front=18.5, storeys=[], window=[("g", 1.03, 2.40)], wall=7.4),
    dict(id="po11", style="slab60", address=["Pöttyös utca", "11"], front=26.4, ground=3.76, storeys=[3.16], window=[("1", 1.50, 1.50)], wall=13.4),
    dict(id="lajos", style="panel", address=["Lajos utca", "142-144"], front=27.8, storeys=[2.75], window=[("1", 1.68, 1.29)], bay=3.03),
]


def sizes(rec):
    short, style, street, number, front, (ul, ur), vg, (vc, vt), bay, rows, gate, ratio = rec
    d = front / (ur - ul)
    out = dict(id=short, style=style, address=[street, number], front=front, distance=round(d, 2))
    up = [r for r in rows if r[0] not in "gm"]
    first = min(up, key=lambda r: r[0])
    if first[0] == "1":
        out["ground"] = (vg - first[1]) * d - SILL                       # pavement to the first upper floor
    out["storeys"] = [(a[1] - b[1]) * d for a, b in zip(up, up[1:]) if int(b[0]) == int(a[0]) + 1]
    if vc is not None:
        out["top"] = (up[-1][1] - vc) * d + SILL                         # last floor to the underside of the cornice
        out["wall"] = (vg - vc) * d
    out["window"] = [(r[0], r[3] * d, ((r[4] if len(r) > 4 else r[1]) - r[2]) * d) for r in rows if r[3]]
    if bay:
        out["bay"] = bay * d
    if gate:
        out["gate"] = (gate[0] * d, (vg - gate[1]) * d)
    if ratio:
        out["cornice"] = d * (1 - 1 / ratio)
    return out


def summary(recs):
    """style -> name -> (n, mean, sd, min, max)"""
    pool = defaultdict(lambda: defaultdict(list))
    for r in recs:
        p = pool[r["style"]]
        for k in ("ground", "top", "wall", "bay", "cornice"):
            if k in r:
                p[k].append(r[k])
        p["storey"] += r["storeys"]
        if r["storeys"] and "distance" in r:
            p["main storey"].append(r["storeys"][0])
        for s, w, h in r["window"]:
            ground = s in "gm" and r["style"] != "villa"
            p["ground opening width" if ground else "window width"].append(w)
            p["ground opening height" if ground else "window height"].append(h)
        if "gate" in r:
            p["gate width"].append(r["gate"][0])
            p["gate height"].append(r["gate"][1])
    return {s: {k: (len(v), *(round(float(f(v)), 2) for f in (np.mean, np.std, np.min, np.max))) for k, v in p.items()} for s, p in pool.items()}


def main():
    recs = [sizes(r) for r in FACADES] + DIRECT
    for r in recs[:len(FACADES)]:
        print(f"{r['id']:6s}{r['style']:10s} D {r['distance']:5.1f}  g {r.get('ground', float('nan')):4.2f}  storeys",
              " ".join(f"{h:.2f}" for h in r["storeys"]), f" top {r.get('top', float('nan')):.2f} wall {r.get('wall', float('nan')):.1f}",
              f"bay {r.get('bay', float('nan')):.2f} win", " ".join(f"{s}:{w:.2f}x{h:.2f}" for s, w, h in r["window"]),
              "gate", " x ".join(f"{x:.2f}" for x in r.get("gate", ())), f"corn {r.get('cornice', float('nan')):.2f}")
    s = summary(recs)
    for style, p in s.items():
        print(style)
        for k, v in p.items():
            print(f"   {k:22s} n {v[0]:3d} mean {v[1]:5.2f} sd {v[2]:.2f} min {v[3]:.2f} max {v[4]:.2f}")
    clean = json.loads(json.dumps(dict(facades=recs, summary=s), default=float))
    (C.HERE / "measures.json").write_text(json.dumps(clean, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
