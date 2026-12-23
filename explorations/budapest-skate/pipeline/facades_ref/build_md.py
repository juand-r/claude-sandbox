"""Writes docs/facades.md: the text below, with tables made from docs/facades.json, so that text and data cannot differ.

usage: build_md.py
"""
import json

import build_json as B

D = json.loads(open(B.OUT).read())
OUT = B.OUT.replace(".json", ".md")
CORNICE = {0: "none", 1: "classic", 2: "simple", 3: "slab", 4: "eaves"}


def num(v, digits=2):
    """2.78 (11) = measured on 11 fronts, 3.2 e = estimated"""
    return f"{v['mean']:.{digits}f} ({v['n']})" if v["how"] == "measured" else f"{v['mean']:g} e"


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(str(c) for c in r) + " |" for r in rows)])


def sizes():
    rows = []
    for s, v in D["styles"].items():
        rows.append([f"`{s}`", v["buildings"]["total"], "-".join(map(str, v["levels"]["side"])), num(v["ground"], 1), num(v["storey"]), num(v["frieze"], 1), num(v["bay"]), num(v["window"][0]) + " x " + num(v["window"][1]), num(v["cornice"]["height"]), num(v["cornice"]["out"])])
    return table(["style", "buildings", "storeys in side streets", "ground floor", "storey", "frieze", "axis", "window", "cornice height", "cornice overhang"], rows)


def types():
    out = []
    for s, v in D["styles"].items():
        rows = []
        for t in v["types"]:
            p = t["pieces"]
            show = lambda k: ", ".join(f"`{n}`" + (f" {w:.0%}" if w < 1 else "") for n, w in p[k]) + (" in turn" if k in t["alternate"] else "")
            w = t["weight"]
            rows.append([t["name"], f"{w['main']} / {w['side']} / {w['outer']}", "-".join(map(str, t["years"])), show("main"), show("upper"), show("top"), t["where"]])
        c = v["cornice"]["kinds"]
        b = v["balcony"]
        g = v["ground_floor"]
        notes = [f"Cornice: {', '.join(f'{CORNICE[k]} {w:.0%}' for k, w in c)}."]
        if b["pieces"]:
            notes.append(f"Balconies on {b['houses']['main']:.0%} / {b['houses']['side']:.0%} / {b['houses']['outer']:.0%} of the houses: {', '.join(f'`{n}` {w:.0%}' for n, w in b['pieces'])}. {b.get('note', '')}")
        if g["shop_pieces"]:
            notes.append(f"Shops on {g['shops']['main']:.0%} / {g['shops']['side']:.0%} / {g['shops']['outer']:.0%} of the ground floor fields.")
        notes.append("Gate: " + ", ".join(f"`{n}`" for n, _ in g["gate_pieces"]) + ".")
        col = sorted(v["colours"].get("wall_classes", {}).items(), key=lambda t: -t[1])[:6]
        if col:
            n = v["colours"]["wall_n"]
            notes.append("Walls: " + ", ".join(f"{k} {w:.0%}" for k, w in col) + (f" (counted on {n} fronts)." if n else " (estimated)."))
        else:
            notes.append("Walls: bare washed concrete 55 %, painted 45 % (estimated).")
        out.append(f"### `{s}`: {v['title']}\n\n" + table(["house type", "weight main / side / outer", "years", "first upper floor", "floors between", "last floor", "where"], rows) + "\n\n" + " ".join(notes))
    return "\n\n".join(out)


def pieces():
    rows = []
    for p in D["pieces"]:
        o = "; ".join(f"{q['w']:g} x {q['h']:g} at {q['sill']:g}" + ("" if q["shape"] == "rect" else f", {q['shape']}") for q in p["openings"][:2]) or "-"
        top = sorted(((v["whole_city"], s) for s, v in p["styles"].items() if v["whole_city"] is not None), reverse=True)[:3]
        rows.append([p["index"], f"`{p['name']}`", p["title"], p["role"], f"{p['cell'][0]:g} x {p['cell'][1]:g}", o, ", ".join(f"{s} {w:.0%}" for w, s in top) or ", ".join(p["styles"]) + " (not counted)", p["author_file"], p["priority"]])
    return table(["no", "name", "what", "role", "cell", "opening: width x height at sill height", "share of the houses of a style", "author file", "priority"], rows)


def colours():
    return table(["letter", "class", "samples", "swatches from dark to light, with weight"], [[c, v["name"], v["n"], ", ".join(f"{h} {w:.0%}" for h, w in v["swatches"])] for c, v in D["colour_classes"].items()])


def streets():
    by = {}
    for h in D["landmark_facades"]:
        by.setdefault(h["street"], []).append(h)
    return table(["street", "houses", "with OSM number", "examples"], [[s, len(v), sum(bool(h["osm"]) for h in v), "; ".join(f"{h['number']}: {h['features']}" for h in v[:2])] for s, v in sorted(by.items(), key=lambda t: -len(t[1]))])


def main():
    text = (B.C.HERE / "scripts" / "facades_text.md").read_text()
    for name, f in dict(SIZES=sizes, TYPES=types, PIECES=pieces, COLOURS=colours, STREETS=streets).items():
        assert text.count(f"<<{name}>>") == 1, name
        text = text.replace(f"<<{name}>>", f())
    text = text.replace("<<N_PIECES>>", str(len(D["pieces"]))).replace("<<N_HOUSES>>", str(len(D["landmark_facades"])))
    assert "<<" not in text
    with open(OUT, "w") as f:
        f.write(text)
    print(OUT, len(text) // 1000, "kB")


if __name__ == "__main__":
    main()
