"""Writes docs/facades.json: pieces, rules of every style, colours, mouldings, street things and the list of real houses.

usage: build_json.py [output]
"""
import json
import os
import sys

import commons as C
import palettes as PAL
import pieces as PC
import rules as RU
import street as ST

OUT = "/home/user/claude-sandbox/explorations/budapest-skate/docs/facades.json"
ZONES = ("main", "side", "outer")
STOREYS = ("main", "upper", "top")
FILE = dict(ecl="eclectic", sec="secession", bar="houses", mod="modern", soc="modern", s60="modern", pan="modern", new="modern", off="modern", vil="houses", hou="houses", ind="houses",
            chu="houses", pal="eclectic", box="houses", gla="houses", bal="balconies", ori="balconies", pub="offices", yard="houses", gate="ground", door="ground", shop="ground", grd="ground", blank="ground")


def norm(pairs):
    s = sum(w for _, w in pairs)
    return [[n, round(w / s, 3)] for n, w in pairs if w > 0] if s else []


def usage(zones):
    """piece -> style -> zone -> share of the houses of that style that show the piece at least once"""
    use = {}

    def add(piece, style, zone, share):
        d = use.setdefault(piece, {}).setdefault(style, dict.fromkeys(ZONES, 0.0))
        d[zone] = 1 - (1 - d[zone]) * (1 - share)

    for style, s in RU.STYLE.items():
        for z in ZONES:
            total = sum(t["weight"][z] for t in s["types"])
            chance = {}
            for t in s["types"]:
                once = {}
                for k in STOREYS:
                    for n, w in norm(t["pieces"][k]):
                        once[n] = 1 - (1 - once.get(n, 0)) * (1 - w)
                for n, w in once.items():
                    chance[n] = chance.get(n, 0) + w * t["weight"][z] / total
            for n, w in chance.items():
                add(n, style, z, w)
            g = s["ground_floor"]
            for n, w in norm(g["shop_pieces"]):
                add(n, style, z, w * g["shops"][z])
            for n, w in norm(g["window_pieces"]):
                if n in NAMES:
                    add(n, style, z, w * (1 - 0.8 * g["shops"][z]))
            for n, w in norm(g["gate_pieces"]):
                add(n, style, z, w)
            balcony = {}                       # a house has one type, so the shares of the types are added
            for t in s["types"]:
                for n, w in norm(s["balcony"]["pieces"] if t["balcony"] is None else t["balcony"]):
                    balcony[n] = balcony.get(n, 0) + w * t["weight"][z] / total
            for n, w in balcony.items():
                add(n, style, z, w * s["balcony"]["houses"][z])
            for n, w in norm(s["yard"]["pieces"]):
                add(n, style, z, w)
    out = {}
    for n, d in use.items():
        out[n] = {}
        for style, z in d.items():
            c = zones[style]
            whole = sum(z[k] * c[k] for k in ZONES) / max(1, c["total"])
            out[n][style] = dict({k: round(v, 2) for k, v in z.items()}, whole_city=round(whole, 3))
    return out


NAMES = {p["name"] for p in PC.P}
# pieces that no rule chooses: the styles are known, their share was not counted (null in the file)
UNCOUNTED = dict(ecl_attic=["eclectic"], mod_small=["modern30", "socreal", "slab60"], pan_stair=["panel", "slab60"], yard_shaft=["eclectic", "secession"],
                 grd_blank=["eclectic", "modern30", "socreal", "slab60"])


def where(name):
    """Years and places of the house types that use the piece."""
    y, w = [], []
    for style, s in RU.STYLE.items():
        for t in s["types"]:
            if any(n == name for k in STOREYS for n, q in t["pieces"][k] if q > 0):
                y += t["years"]
                w.append(t["where"])
    return ([min(y), max(y)] if y else None), "; ".join(dict.fromkeys(w))


def build():
    zones = json.loads((C.HERE / "zones.json").read_text())
    use = usage(zones)
    pieces = []
    for p in PC.P:
        years, places = where(p["name"])
        styles = use.get(p["name"]) or {s: dict.fromkeys(ZONES + ("whole_city",)) for s in UNCOUNTED.get(p["name"], [])}
        if not years and styles:
            ys = [RU.STYLE[s]["years"] for s in styles]
            years, places = [min(y[0] for y in ys), max(y[1] for y in ys)], ""
        pieces.append(dict({k: p[k] for k in ("index", "name", "title", "role")}, author_file=FILE[p["name"].split("_")[0]], priority=p["priority"], years=years, styles=styles, where=places or PC.WHERE.get(p["name"], ""),
                           cell=p["cell"], openings=p["openings"], parts=p["parts"], colours=PAL.of_piece(p), note=p["note"], tags=p["tags"], special=p["special"], seen_at=p["seen_at"], depths_from=p["depths_from"],
                           **{k: p[k] for k in p if k not in ("index", "name", "title", "role", "cell", "priority", "tags", "special", "openings", "parts", "note", "seen_at", "depths_from")}))
    styles = {}
    for s, d in RU.STYLE.items():
        d = json.loads(json.dumps(d))
        d["buildings"] = zones[s]
        d["colours"] = PAL.of_style(s, d["colours"])
        for t in d["types"]:
            t["pieces"] = {k: norm(v) for k, v in t["pieces"].items()}
        styles[s] = d
    return dict(meta=ST.META, frame=ST.FRAME, pieces=pieces, styles=styles, colour_classes=PAL.classes(), profiles=dict(cornice_kinds={"0": "none", "1": "classic", "2": "simple", "3": "slab", "4": "eaves"}, courses={"1": "above the ground floor", "2": "at every floor", "4": "below the last storey"},
                rustic=RU.RUSTIC, quoins=RU.QUOINS, parapet=RU.PARAPET, **ST.PROFILES), roofs=ST.ROOFS, courtyard=ST.COURTYARD, fire_walls=ST.FIRE_WALLS, ground_floor_things=ST.GROUND_THINGS, plates=ST.PLATES, street=ST.STREET, cars=ST.CARS,
                landmark_facades=ST.houses(), evidence=ST.evidence())


def check(d):
    """Stops when the file could mislead: unknown names, openings outside their cell, weights that do not add up, colours that are none."""
    pieces = {p["name"]: p for p in d["pieces"]}
    assert len(pieces) == len(d["pieces"]) and [p["index"] for p in d["pieces"]] == list(range(len(d["pieces"])))
    bad = []
    for p in d["pieces"]:
        w, h = p["cell"]
        if not (p["years"] and p["styles"] and p["where"]):
            bad.append(f"{p['name']}: no years, styles or place")
        for o in p["openings"]:
            if abs(o["x"]) + o["w"] / 2 > w / 2 + 1e-6 or o["sill"] < -1e-6 or o["sill"] + o["h"] > h + 1e-6:
                bad.append(f"{p['name']}: opening outside the cell")
        for q in p["parts"]:
            if abs(q["x"]) + q["w"] / 2 > w / 2 + 0.03:
                bad.append(f"{p['name']}: {q['what']} is wider than the cell")
    def names(pairs, where):
        for n, w in pairs:
            if n not in pieces:
                bad.append(f"{where}: unknown piece {n}")
        if pairs and abs(sum(w for _, w in pairs) - 1) > 0.02:
            bad.append(f"{where}: weights add up to {sum(w for _, w in pairs):.2f}")
    for s, v in d["styles"].items():
        for t in v["types"]:
            for k, pairs in t["pieces"].items():
                names(pairs, f"{s}, {t['name']}, {k}")
            names(t["balcony"] or [], f"{s}, {t['name']}, balcony")
        names(v["balcony"]["pieces"], f"{s}, balcony")
        for k in ("shop_pieces", "window_pieces", "gate_pieces"):
            names(v["ground_floor"][k], f"{s}, {k}")
        for k in ("wall", "frame"):
            t = sum(w for _, w in v["colours"][k])
            if abs(t - 1) > 0.02 or any(len(h) != 7 or h[0] != "#" for h, _ in v["colours"][k]):
                bad.append(f"{s}, colours of {k}: weights add up to {t:.2f}")
    return bad


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else OUT
    d = build()
    for line in check(d):
        print("CHECK", line)
    text = json.dumps(d, ensure_ascii=False, indent=1, allow_nan=False)
    with open(out + ".part", "w") as f:
        f.write(text)
    os.replace(out + ".part", out)             # others may read the file at this moment
    print(out, len(text) // 1000, "kB,", len(d["pieces"]), "pieces,", len(d["styles"]), "styles,", len(d["landmark_facades"]), "houses")
