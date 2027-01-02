"""python -m pytest tests/facade_rules_test.py   or   python tests/facade_rules_test.py

The fronts that pipeline/facade_rules.py gives to houses, and their bytes (pipeline/facade_table.py).  The tests that need the real city are left out, with a
message, when BUILD/facades.pkl is not there."""
import collections
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import shapely

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
import facade_rules as F  # noqa: E402
import facade_table as T  # noqa: E402
import packlib as P  # noqa: E402

LAYOUT = ROOT / "web/src/world/facade/layout.js"
STYLES = list(F.rules().styles)


def house(k, style="eclectic", levels=4, eave=18.0, width=20.0, zone="side", **more):
    return {"id": f"h{k}", "poly": shapely.box(k * 30, 0, k * 30 + width, 12), "zone": "core", "eave": eave, "min_h": 0, "h_src": "test", "levels": levels, "roof": "gabled", "roof_h": 4.0,
            "roof_mat": "tile_red", "style": style, "year": None, "color": None, "roof_color": None, "use": "apartments", "name": None, "street": "Test utca", "number": str(k),
            "landmark": None, "mast": None, "quarter": zone, **more}


def many(n=240):
    """Houses of all styles with heights and widths from too low to too high."""
    return [house(k, STYLES[k % len(STYLES)], 1 + k % 9, 2.2 + 0.37 * (k * 7 % 83), 3 + k * 5 % 47, ("main", "side", "outer")[k % 3]) for k in range(n)]


def test_same_city_after_every_run():
    a, b = T.rows_of(many())[0], T.rows_of(many())[0]
    assert (a == b).all()
    # a house keeps its shape when others come or go
    one, all_ = F.fronts([many()[50]])[0], F.fronts(many())[50]
    for k in ("type", "levels", "groundH", "floorH", "bay", "mod1", "mod2", "modTop", "door", "balcony", "seed"):
        assert one[k] == all_[k], k


def test_names_exist():
    choice = T.Choice()
    for name, style in F.rules().styles.items():
        lists = [t["pieces"][r] for t in style["types"] for r in t["pieces"]] + [t["balcony"] or [] for t in style["types"]]
        lists += [style["ground_floor"][k] for k in ("shop_pieces", "window_pieces", "gate_pieces")] + [style["yard"]["pieces"], style["balcony"]["pieces"]]
        for piece, _ in sum(lists, []):
            choice.number(piece)
    for _, orders in F.WORDS:
        for k, v in orders.items():
            if k in ("main", "main_b", "upper", "top", "top_b", "ground", "door", "shop", "balcony"):
                assert choice.number(v) > 0, v
    try:
        choice.number("no_such_piece")
    except KeyError:
        return
    raise AssertionError("a name that does not exist must be an error")


def test_storeys_fill_the_wall():
    hs = many()
    for b, f in zip(hs, F.fronts(hs)):
        top = f["groundH"] + (f["levels"] - 1) * f["floorH"] + f["cornice"]
        assert top <= b["eave"] + 0.01, (b["style"], b["eave"], f)
        assert 0 < f["groundH"] <= F.TALLEST and f["floorH"] <= F.TALLEST and f["bay"] <= F.TALLEST
        assert f["levels"] == 1 or f["floorH"] > 1.9, (b["style"], b["eave"], b["levels"], f["floorH"])


def test_trusts_the_height():
    """Four storeys in 11 m cannot be right for a house of about 1900, three can."""
    f = F.fronts([house(1, levels=4, eave=11.0), house(2, levels=4, eave=18.0)])
    assert f[0]["levels"] in (2, 3) and f[1]["levels"] == 4


def test_trusts_who_counted():
    """Where the map gives the number of storeys, the height was made from it (buildings_height.py), so it says nothing against the number."""
    f = F.fronts([house(1, "palace", levels=3, eave=11.0, h_src=src) for src in ("osm_levels", "model")])
    assert f[0]["levels"] == 3 and f[1]["levels"] == 2


def test_jointed_walls():
    """Joints of cut stone above the ground floor: on plaster of eclectic houses with three storeys or more, most often on main streets; never on brick."""
    hs = [house(k, zone=("main", "side")[k % 2]) for k in range(1600)] + [house(k, levels=2, eave=9.0) for k in range(2000, 2200)]
    rows, fronts = T.rows_of(hs)
    bit = rows[:, T.FIELDS["rustic"][0]] >= F.ABOVE_TOO
    assert not bit[1600:].any() and not any(b and f["plaster"].startswith("brick") for b, f in zip(bit, fronts))
    assert 0.17 < bit[:1600:2].mean() < 0.27 and 0.07 < bit[1:1600:2].mean() < 0.15, (bit[:1600:2].mean(), bit[1:1600:2].mean())


def node(code, data):
    r = subprocess.run(["node", "--input-type=module", "-e", f"import {{axes, balconies, choose, KIND, FLAG}} from '{LAYOUT.as_uri()}'; const d = JSON.parse(process.argv[1]); {code}", json.dumps(data)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout)


def test_layout_js_agrees():
    """Axes, gate and balconies as the game divides the wall from the bytes, against what the rules wanted."""
    hs = [h for h in many(360) if h["poly"].bounds[2] - h["poly"].bounds[0] > 6]
    rows, fronts = T.rows_of(hs)
    at = lambda name: rows[:, T.FIELDS[name][0]].astype(int)
    seed = at("seed") + 256 * rows[:, T.FIELDS["seed"][0] + 1].astype(int)
    data = [{"len": h["poly"].bounds[2] - h["poly"].bounds[0], "bay": b / 32, "pier": p * 0.02, "share": s / 255, "seed": int(q), "door": 1, "levels": 1, "flags": 0, "groundH": 3, "floorH": 3, "modGround": 0}
            for h, b, p, s, q in zip(hs, at("bay"), at("pier"), at("balconyShare"), seed)]
    got = node("""console.log(JSON.stringify(d.map((h) => { const g = axes(h.len, h), out = new Uint8Array(g.n); choose(h, KIND.street, true, g.n, 0, 3, out, 0);
        return [g.n, [...balconies(g.n, h.share, h.seed)], out.indexOf(1)]; })));""", data)
    wrong = 0
    for h, f, (n, balconies, gate) in zip(hs, fronts, got):
        assert n == f["axes"], (h["style"], h["poly"].bounds, f["bay"], n, f["axes"])
        if f["balcony"] and n:
            wrong += sum(balconies) != round(f["balconyShare"] * n)
            assert balconies == balconies[::-1]
        if n > 2:
            middle = not f["seed"] >> 4 & 1
            assert gate == (n >> 1 if middle else gate) and gate in (0, n >> 1, n - 1)
    assert wrong <= 0.02 * len(hs), wrong


def test_pieces_fit_their_axes():
    """No window, gate or shop is wider than its field (the game stretches pieces to 0.85 at least)."""
    hs = [h for h in many(360) if h["poly"].bounds[2] - h["poly"].bounds[0] > 8]
    for h, f in zip(hs, F.fronts(hs)):
        for k in ("mod2", "modGround", "door", "shop", "shopB", "shut", "balcony"):
            assert f["bay"] + 0.12 >= F.rules().need(f[k]), (h["style"], k, f[k], f["bay"])


def test_neighbours_differ():
    row = [house(k) for k in range(80)]
    f = F.fronts(row)
    painted = [k for k in range(79) if not any(x["plaster"].startswith(("brick", "limestone")) for x in (f[k], f[k + 1]))]
    same = [k for k in painted if F.distance(f[k]["wall"], f[k + 1]["wall"]) < 0.8 * F.NEIGHBOUR_DISTANCE]
    assert not same, same


def same_paint(wall, colour):
    """Is wall the paint colour, as bright and of the same hue, but at most as strong?"""
    (l, a, b), (l0, a0, b0) = F.lab(wall), F.lab(colour)
    c, c0 = math.hypot(a, b), math.hypot(a0, b0)
    return abs(l - l0) < 1.5 and c < c0 + 1 and math.hypot(a - a0 * c / max(c0, 1e-6), b - b0 * c / max(c0, 1e-6)) < 1.5


def test_colour_of_the_map_wins():
    f = F.fronts([house(k, color="#c0a060") for k in range(5)])
    assert all(same_paint(x["wall"], "#c0a060") for x in f)
    assert F.fronts([house(1, "new_office", color="#2050a0")])[0]["wall"] == "#2050a0"
    assert not same_paint("#a0a0a0", "#808080") and not same_paint("#a0b0c0", "#c0a060")
    assert not any(x["plaster"].startswith("brick") for x in f)
    rows, f = T.rows_of([house(3, color="#c0a060")])
    assert rows[0, 16:19].tolist() == T.hex_rgb(f[0]["wall"])


def test_no_heap_of_equal_cornices():
    """Clipping the bell curve once gave one house in six the least cornice.  Measured: 0.30 to 1.19 m, mean 0.76 m."""
    c = [round(x["cornice"], 2) for x in F.fronts([house(k, eave=19.0) for k in range(1000)])]
    assert max(c.count(x) for x in set(c)) < 40 and 0.7 < sum(c) / len(c) < 0.9, (max(c.count(x) for x in set(c)), sum(c) / len(c))


def test_walls_are_as_colourful_as_in_photographs():
    """Mean chroma of 160 fronts looked at closely: 8; of 39 walls picked by hand: 12 (a program found 10 for the same); over 30: 3 to 5 %."""
    f = F.fronts([house(k, zone=("main", "side")[k % 2]) for k in range(1500)])
    c = sorted(F.chroma(x["wall"]) for x in f)
    assert 7.5 < sum(c) / len(c) < 11 and c[750] < 7 and c[1350] < 25 and sum(x > 30 for x in c) < 0.05 * len(c), (sum(c) / len(c), c[750], c[1350], sum(x > 30 for x in c))


def test_seen_houses():
    """A house whose colour was read from its photograph has that colour: Fortuna utca 19 is deep red, Úri utca 43 yellow."""
    seen = F.seen_houses()
    assert len(seen) > 750
    name = {line.split("|")[2]: line.split("|")[0] for line in F.SEEN.read_text().splitlines()[1:]}
    red, yellow = (F.lab(F.fronts([{**house(1, "baroque", 2, 8.0), "id": name[a]}])[0]["wall"]) for a in ("Táncsics Mihály utca 18", "Úri utca 43"))
    assert red[1] > 14 and red[0] < 60 and yellow[2] > 18 and yellow[1] < 12, (red, yellow)


def test_described_houses():
    """Readings in words give style and colour, newer ones before older ones; guesses count for nothing."""
    rows = [x.split("|")[:4] for x in F.DESCRIBED.read_text().splitlines()[1:]]
    seen, old, designed = F.seen_houses(), {x.split("|")[0]: x.split("|")[1] for x in F.SEEN.read_text().splitlines()[1:]}, F.facade_designs.designs()
    assert len(rows) > 1400
    for id_, letters, _, sure in rows:
        want = letters if int(sure) >= F.SURE else old.get(id_)
        if id_ not in designed and want:
            assert (seen[id_]["style"], seen[id_]["paint"]) == (F.SEEN_STYLE[want[0]], F.SEEN_COLOUR[want[1]]), id_
        assert want or id_ in designed or id_ not in seen, id_


def test_listed_houses():
    known = F.known_houses()
    assert len(known) >= 270
    a15 = known["r3478405"]                                         # Andrássy út 15: arched windows on all floors, whole wall jointed
    assert (a15["main"], a15["upper"], a15["top"], a15["rustic"]) == ("ecl_arch_ring",) * 3 + (4,)
    t27 = known["r2184350"]                                         # Teréz körút 27: triangular and segmental pediments in turn
    assert (t27["main"], t27["main_b"]) == ("ecl_pediment", "ecl_segment")
    f = F.fronts([{**house(1, width=24, eave=19), "id": "r3478405"}])[0]
    assert f["mod1"] == f["mod2"] == f["modTop"] == "ecl_arch_ring" and F.nearest_class(f["wall"]) in ("light grey", "white", "cream", "beige") and f["known"]


def test_words_fit_the_style():
    """The words of a listed house put no window, bay or balcony of the time before 1914 on a house of 1920 or later."""
    old = {p["name"] for p in json.loads((F.common.REPO / "docs/facades.json").read_text())["pieces"] if p["years"] and p["years"][1] <= 1914}
    assert len(old) > 20
    for id_, o in F.known_houses().items():
        if o.get("listed") and o["style"] in ("modern30", "socreal", "slab60", "panel", "new_res", "new_office"):
            assert not old & {v for v in o.values() if isinstance(v, str)}, (id_, o)


def test_shares():
    """Types, balconies and shops of 1500 side street houses against docs/facades.json, within three standard errors."""
    n = 1500
    f = F.fronts([house(k, "eclectic", 4, 18.0, 22.0) for k in range(n)])
    style = F.rules().styles["eclectic"]
    count, total = collections.Counter(x["type"] for x in f), sum(t["weight"]["side"] for t in style["types"])
    near = lambda got, want: abs(got - want) < 3 * math.sqrt(want * (1 - want) / n) + 0.003
    for t in style["types"]:
        assert near(count[t["name"]] / n, t["weight"]["side"] / total), (t["name"], count[t["name"]] / n)
    assert near(np.mean([x["shops"] for x in f]), style["ground_floor"]["shops"]["side"])
    assert near(np.mean([x["balcony"] is not None for x in f]), style["balcony"]["houses"]["side"])


def test_offices_have_no_balconies():
    """Offices, schools and shops of 1920 to 1990 are not flats: no balconies, and those of 1957 to 1990 have bands or a grid of windows and storeys of about 3.3 m."""
    of = lambda use, style, n=300: F.fronts([house(k, style, 5, 16.5, 34, ("main", "side", "outer")[k % 3], use=use) for k in range(n)])
    for style in ("modern30", "socreal", "slab60"):
        assert not any(f["balcony"] for f in of("office", style)), style
        assert sum(bool(f["balcony"]) for f in of("apartments", style)) > 150, style
    work, flats, kinds = of("public", "slab60"), of("apartments", "slab60"), {t["name"] for t in F.rules().styles["slab60"]["types"] if t.get("uses")}
    assert len(kinds) == 7, "ways to build an office, docs/sources/houses_kinds.md"
    assert {f["type"] for f in work} == kinds and not {f["type"] for f in flats} & kinds
    assert abs(sum(f["floorH"] for f in work) / len(work) - 3.2) < 0.2, "height of the storeys"


# ---------------------------------------------------------------- the real city

def city():
    if not T.OUT.exists():
        print(f"  left out: {T.OUT} is missing (python facade_table.py)")
        return None
    return [b for b in P.load("buildings.pkl") if b["zone"] == "core"]


def test_city():
    bs = city()
    if bs is None:
        return
    rows = T.table(bs, [100.0] * len(bs), None)
    assert (rows[:, 0].astype(int) + 256 * rows[:, 1].astype(int) == 10000).all()
    of = {b["id"]: k for k, b in enumerate(bs)}
    colour = [k for k, b in enumerate(bs) if b["color"]]
    assert all(same_paint(F.text_of(rows[k, 16:19]), bs[k]["color"]) or bs[k]["id"] in F.known_houses() or bs[k]["id"] in F.estates.data()["blocks"] for k in colour), "colours of the map"
    names = {v: k for k, v in T.Choice().layer.items()}
    a17 = rows[of["r3478408"]]
    assert names[a17[T.FIELDS["mod1"][0]]] == "ecl_arch_ring"
    # shops where the map has them
    import objects_places
    s, kinds = P.load("objects.pkl")["shop"], list(objects_places.KINDS)
    with_shop = {i for i, p, fl, k in zip(s["building"], s["plate"], s["floor"], s["kind"]) if i in of and not p and fl == 0 and kinds[k] not in F.NO_SHOP_WINDOW}
    known = F.known_houses()
    can = [i for i in with_shop if i not in F.facade_designs.designs() and F.rules().styles[known.get(i, bs[of[i]])["style"]]["ground_floor"]["shop_pieces"]]       # designed houses have the ground floor of their photograph
    assert all(rows[of[i], T.FIELDS["flags"][0]] & T.FLAG_SHOPS for i in can), "a shop of the map without a shop front"
    # a changed building is an error, not a silent old front
    try:
        T.table([{**bs[0], "eave": bs[0]["eave"] + 1}], [100.0], None)
    except RuntimeError:
        return
    raise AssertionError("facades.pkl did not notice that a building has changed")


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
