"""python -m pytest tests/shops_test.py   or   python tests/shops_test.py

The table of shop fronts (pipeline/pack_shops.py) and the signs over them (pipeline/pack_names.py).  The tests that need the packed city look at the regions below, about a minute; they are left out, with a message,
when BUILD/shop_fronts is not there."""
import collections
import json
import re
import subprocess
import sys
import types
from pathlib import Path

import numpy as np
import shapely

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
import names_rules as R  # noqa: E402
import names_walls as W  # noqa: E402
import pack_names as N  # noqa: E402
import pack_shops as K  # noqa: E402
import objects_fronts as F  # noqa: E402
import objects_places as S  # noqa: E402
import packlib as P  # noqa: E402
import places_own as O  # noqa: E402
import shops_check as C  # noqa: E402

REGIONS = [(1, 0), (0, -2), (-2, -1)]                               # Erzsébetváros, Újlipótváros with the Margit körút, Buda with its slopes
WITHIN_3_M, WITHIN_1_5_M, WITHOUT_A_SIGN = 0.97, 0.75, 0.03         # shares of the places with a name; wide shops at a corner have the middle of their sign farther away
# Well-known places and the street or square on which people look for them (checked by hand on the map, December 2026).
FAMOUS = {
    "Gerbeaud Cukrászda": "Vörösmarty tér", "New York Café": "Erzsébet körút", "Gundel étterem": "Gundel Károly út", "Ruszwurm Cukrászda": "Szentháromság utca", "Művész Kávéház és Cukrászda": "Andrássy út",
    "Centrál Grand Cafe & Bar 1887": "Károlyi utca", "Szimpla Kert": "Kazinczy utca", "Gettó Gulyás": "Wesselényi utca", "Kádár Étkezde": "Klauzál tér", "Bambi Eszpresszó": "Frankel Leó út",
    "Hotel Memories Budapest": "Wesselényi utca", "Hotel Memories Oldtown": "Bástya utca", "Danubius Hotel Astoria": "Kossuth Lajos utca", "Corinthia Grand Hotel Royal": "Erzsébet körút",
    "Mammut 1": "Lövőház utca", "MOM Park": "Alkotás utca", "Szent Gellért Gyógyfürdő és Uszoda": "Kelenhegyi út",
    "Átrium színház": "Margit körút", "Budapesti Operettszínház": "Nagymező utca", "Thália Színház": "Nagymező utca", "Madách Színház": "Erzsébet körút", "Katona József színház": "Petőfi Sándor utca",
    "Uránia Nemzeti Filmszínház": "Rákóczi út", "Puskin artmozi": "Kossuth Lajos utca", "Művész artmozi": "Teréz körút", "Toldi artmozi": "Bajcsy-Zsilinszky út",
    "Írók Boltja": "Andrássy út", "Központi Antikvárium": "Múzeum körút", "Frőhlich Cukrászda": "Dob utca", "Café Kör": "Sas utca", "Rosenstein": "Mosonyi utca", "Kéhli Vendéglő": "Mókus utca",
}


def ground(n, step=3.0, pier=0.3, taken=()):
    """A wall with n window axes, as place() sees it."""
    wall = types.SimpleNamespace(n=n, step=step, pier=pier, length=n * step + 2 * pier, middle=lambda i: pier + (i + 0.5) * step)
    free = np.ones(n, bool)
    free[list(taken)] = False
    return types.SimpleNamespace(wall=wall, free=free, carries=lambda a, c: bool(free[a:a + c].all()))


def shop(row, at, width=6.0, to=None, step=3.0):
    return K.Place(row, at, at if to is None else to, "clothes", width, step)


def check_fronts(g, shops, fronts):
    axes = [a for f in fronts for a in range(f.first, f.last + 1)]
    assert len(axes) == len(set(axes)) and all(0 <= a < g.wall.n and g.free[a] for a in axes), axes
    of = {p.row: p for p in shops}
    for f in fronts:
        assert of[f.shop].away(f.middle(g.wall), K.ends(g.wall, f.count)) <= K.FAR, (f.shop, f.first, f.count)
    assert [f.first for f in fronts] == sorted(f.first for f in fronts)


def test_a_shop_alone_stands_at_its_place():
    for at in np.arange(2.0, 28.0, 0.7):
        g, p = ground(10), shop(7, at)
        f, = K.place(g, [p])
        check_fronts(g, [p], [f])
        assert p.away(f.middle(g.wall)) <= 1.5 and f.count == 2, (at, f.first, f.count)


def test_a_shop_at_the_corner_begins_there():
    g, shops = ground(10), [shop(1, 0.2, 9.0), shop(2, 30.4, 6.0)]
    fronts = K.place(g, shops)
    check_fronts(g, shops, fronts)
    assert [(f.first, f.count) for f in fronts] == [(0, 3), (8, 2)]


def test_neighbours_make_room_for_each_other():
    """Three shops within 4 m: each is there, in their order, and one or two of them are narrower than usual."""
    g, shops = ground(10), [shop(1, 11.0), shop(2, 14.2), shop(3, 15.5)]
    fronts = K.place(g, shops)
    check_fronts(g, shops, fronts)
    assert [f.shop for f in fronts] == [1, 2, 3]


def test_too_many_shops_for_the_wall():
    """Nine shops in one point: those for which there is no room within some 3 m have no window, rather than one in front of somebody else's house."""
    g, shops = ground(12), [shop(k, 18.0 + k * 0.01) for k in range(9)]
    fronts = K.place(g, shops)
    check_fronts(g, shops, fronts)
    assert len(fronts) == 2, [(f.first, f.count) for f in fronts]


def test_doors_stay_free():
    g, shops = ground(9, taken=(4,)), [shop(1, 12.0), shop(2, 15.5)]
    check_fronts(g, shops, K.place(g, shops))
    assert K.nearest_free(g, 4) in (3, 5) and K.nearest_free(ground(3, taken=(0, 1, 2)), 1) is None


def test_an_outline_is_a_place_too():
    """A supermarket mapped as an area of 15 m may stand anywhere in it, a shop in one point beside it keeps its place."""
    g, shops = ground(12), [shop(1, 3.0, 14.0, to=18.0), shop(2, 17.0)]
    fronts = {f.shop: f for f in K.place(g, shops)}
    check_fronts(g, shops, list(fronts.values()))
    assert fronts[1].count >= 4 and shops[1].away(fronts[2].middle(g.wall)) <= 1.5


def test_the_address_finds_the_house_of_a_point_outside_of_it():
    """Two houses side by side: a point just beyond the party wall, one on the pavement before the house, one far away, one without a number, and a pool that touches its house."""
    houses, no_1 = types.SimpleNamespace(polys=np.array([shapely.box(0, 0, 10, 10), shapely.box(10, 0, 20, 10)])), {"addr:street": "Fő utca", "addr:housenumber": "1"}
    places = [((12.0, 5.0), None, no_1, 1, 0), ((5.0, -12.0), None, no_1, -1, 0), ((5.0, -30.0), None, no_1, -1, -1), ((5.0, -12.0), None, {"addr:street": "Fő utca"}, -1, -1), ((5.0, 20.0), shapely.box(0, 10.5, 10, 30), no_1, -1, 0),
              ((5.0, 40.0), shapely.box(0, 30, 10, 50), no_1, -1, -1)]
    house = np.array([was for *_, was, _ in places])
    S.to_next_door(houses, [(np.array(q), g, 0, t, f"n{i}") for i, (q, g, t, *_) in enumerate(places)], house, {("Fő utca", "1"): {0}, ("Fő utca", "2"): {1}})
    assert house.tolist() == [then for *_, then in places]


def test_a_cafe_that_sells_something_is_a_cafe():
    kinds = list(S.KINDS)
    for tags, kind in (("amenity=cafe shop=yes", "cafe"), ("amenity=restaurant shop=antiques", "restaurant"), ("amenity=pharmacy shop=chemist", "pharmacy"), ("amenity=cafe shop=pastry", "pastry"), ("amenity=cafe shop=books", "books"),
                       ("amenity=pub", "pub"), ("shop=clothes", "clothes"), ("amenity=bench", None)):
        k = S.kind_of(dict(x.split("=") for x in tags.split()))
        assert (None if k is None else kinds[k]) == kind, tags


def test_the_window_shows_what_the_name_says():
    """A few tags of the map contradict the name of the shop; then the name counts, but only where it is clear."""
    kinds = list(S.KINDS)
    for name, tag, kind in (("Nemzeti Dohánybolt", "shop=convenience", "tobacco"), ("Joséphine Bakery", "amenity=restaurant", "bakery"), ("Budai Pékség és Speciality Kávézó", "shop=art", "bakery"), ("Dolly kutyakozmetika", "shop=dog", "pet"),
                            ("Café Analóg", "shop=camera", "cafe"), ("Patmos Book & Café", "shop=books", "books"), ("Bike Café", "shop=bicycle", "bicycle"), ("Aranybástya", "amenity=restaurant", "restaurant"), ("Kulcs patika", "amenity=pharmacy", "pharmacy"),
                            ("Pékség", "disused:shop=bakery", "vacant"), ("Gyros + Pékség", "amenity=restaurant", "restaurant"), ("Virág Judit Galéria", "tourism=gallery", "antiques"), ("Escape Zone", "leisure=escape_game", "escape"), ("Nespresso", "shop=coffee", "coffee_tea"),
                            ("42 Coffee Roastery", "shop=coffee", "coffee_tea"), ("Lindt", "shop=chocolate", "sweets"), ("Stühmer Édességbolt", "shop=confectionery", "sweets"), ("Stühmer édességbolt és kávézó", "amenity=cafe", "cafe"),
                            ("Auguszt Cukrászda", "shop=confectionery", "pastry"), ("Zsolnay", "shop=gift", "china"), ("Röltex", "shop=fabric", "fabric"), ("Herendi Porcelán Palota", "shop=art", "china"), ("Zsolnay Kávéház", "amenity=cafe", "cafe"), ("Cukormentes cukrászda", "shop=confectionery", "pastry")):
        k = S.kind_of({"name": name, **dict([tag.split("=")])})
        assert kinds[k] == kind, (name, kinds[k])


def test_words_of_invented_shops_fit_the_street():
    ordinary, fine = {w for (w, _), _ in R.UNMAPPED}, {w for (w, _), _ in R.FINE}
    assert fine <= ordinary | {w for (w, _), _ in R.VISITORS}, "a new word gives all regions another number of the words"
    assert not fine & {"SZOLÁRIUM", "ÜVEGEZÉS", "FÉNYMÁSOLÁS", "KÍNAI BÜFÉ", "HASZNÁLT RUHA", "CSAVAR – VASALAT", "KULCSMÁSOLÁS"}
    if not (P.BUILD / "objects_cache").exists():
        print("  left out: the lines of the map are missing")
        return
    for place, choice in (((1390.0, 445.0), R.FINE), ((870.0, -300.0), R.VISITORS), ((1843.0, 197.0), R.UNMAPPED)):                # Andrássy út by the Opera, Váci utca, Klauzál tér
        assert N.inventions(place) is choice, place


def test_an_invented_shop_does_not_say_what_a_real_one_beside_it_says():
    for name, words in (("Kádár étkezde", ["ÉTKEZDE"]), ("Óra-ékszer Kovács", ["ÉKSZER"]), ("Órás-ékszerész", ["ÓRÁS", "ÓRÁS – ÉKSZERÉSZ"]), ("Virágoskert", []), ("", [])):
        assert sorted(K.said(name)) == words, (name, K.said(name))


def test_fashion_houses_have_their_name_alone():
    rng = np.random.default_rng(1)
    for name, kind, alone in (("Gucci", "clothes", True), ("Omega Boutique", "jewelry", True), ("COS", "clothes", True), ("Costes", "restaurant", False), ("Lushka", "clothes", False), ("Omega3 bisztró", "restaurant", False)):
        assert R.name_alone(name, kind) == alone, name
        assert not alone or N.look_of(None, name, kind, rng)[0] == R.LETTERS


def test_landmarks_that_say_their_name_themselves():
    """Every name of CARVED stands in a call of letters() of a landmark script, and every shop on a landmark whose name stands there is in CARVED."""
    said = {t.lower() for f in (Path(N.__file__).parent / "landmarks").glob("*.py") for t in re.findall(r'letters\("([^"]+)"', f.read_text())}
    assert {n.lower() for n in R.CARVED} == {str(n).lower() for n in P.load("objects.pkl")["shop"]["name"] if str(n).lower() in said}


def test_layout_js_reads_what_python_writes():
    fronts = {3: [K.Front(0, 2, 11, "restaurant", flags=W.AWNED | W.OLD), K.Front(2, 1, -1, "", flags=W.GATE), K.Front(3, 8, -1, "vacant", "KIADÓ", W.CLOSED | W.SECOND)], 40: [K.Front(5, 1, 12, "bath", flags=W.GATE)]}
    sf, rows = K.pack(fronts)
    code = f"""import {{ readFronts }} from '{(ROOT / 'web/src/world/facade/layout.js').as_uri()}'; import {{ TRADES }} from '{(ROOT / 'web/src/world/facade/trades.js').as_uri()}';
        const f = readFronts(new Int16Array(JSON.parse(process.argv[1])), 41, (i) => i >> 3), name = Object.keys(TRADES);
        console.log(JSON.stringify([3, 40].map((w) => f[w].map((x) => [x.first, x.count, name[x.trade], x.closed, x.second, x.awning, x.gate, x.old]))));"""
    got = json.loads(subprocess.run(["node", "--input-type=module", "-e", code, json.dumps(sf.reshape(-1).tolist())], capture_output=True, text=True, check=True).stdout)
    assert got == [[[0, 2, "restaurant", False, False, True, False, True], [2, 1, "empty", False, False, False, True, False], [3, 8, "empty", True, True, False, False, False]], [[5, 1, "lobby", False, False, False, True, False]]], got
    assert [f.shop for f in rows] == [11, -1, -1, 12]


def packed():
    there = [r for r in REGIONS if (W.FRONTS / f"r_{r[0]}_{r[1]}.npz").exists() and (P.PACK / "names" / f"r_{r[0]}_{r[1]}.npz").exists()]
    if len(there) < len(REGIONS):
        print(f"  left out: {W.FRONTS} is missing (python pack_shops.py, python pack_names.py)")
        return []
    return there


def test_signs_hang_at_their_places():
    regions = packed()
    if not regions:
        return
    rows = [r for r in C.measure(regions, P.PACK / "names") if r[2] != "upper floor"]
    d = np.array([r[0] for r in rows])
    has = d[~np.isnan(d)]
    assert (has <= 3.0).mean() >= WITHIN_3_M and (has <= 1.5).mean() >= WITHIN_1_5_M, ((has <= 1.5).mean(), (has <= 3.0).mean())
    assert np.isnan(d).mean() <= WITHOUT_A_SIGN, f"{np.isnan(d).sum()} of {len(d)} places have no sign"
    pairs, many = C.covered(regions, P.PACK / "names")
    assert not pairs, pairs[:5]
    behind, many = C.doors(regions, P.PACK / "names")
    assert many > 500 and not behind, (many, behind[:5])


def test_famous_places_look_at_their_streets():
    file = P.BUILD / "objects.pkl"
    if not file.exists():
        print(f"  left out: {file} is missing (python objects.py)")
        return
    shops, fronts, wrong = N.objects()["shop"], F.Fronts(), []
    row = {i: k for k, i in enumerate(fronts.ids.tolist())}
    for name, street in FAMOUS.items():
        k = np.flatnonzero(shops["name"] == name)
        assert len(k), f"{name}: not in objects.pkl"
        for j in k:
            seen = fronts.looks_at(row[shops["building"][j]], street)
            if len(seen) and np.hypot(*(fronts.xy[seen] - (shops["e"][j], shops["n"][j])).T).min() < F.STEP:
                break
        else:
            wrong.append(f"{name}: not on {street}")
    assert not wrong, wrong


def test_fronts_of_the_city():
    """No axis belongs to two fronts, no shop of the map has two (a place of its own as many as places_own.json says), only vacant ones are closed, and every house with a door piece has a door."""
    for r in packed():
        d = W.read_fronts(r)
        sf = d["sf"].astype(np.int64) & 65535
        assert int(d["check"][0]) == N.shops_check(), "the fronts belong to other shops: python pack_shops.py"
        used, region = collections.Counter(), W.Region(r, d["sf"])
        for wall, axes, _ in sf:
            used.update((wall, a) for a in range(axes & 255, (axes & 255) + (axes >> 8) + 1))
        assert max(used.values()) == 1
        for k, n in collections.Counter(d["shop"][d["shop"] >= 0].tolist()).items():
            own = O.place(N.objects()["shop"]["osm"][k])
            assert n == (len(own["fronts"]) if own else 1), (N.objects()["shop"]["name"][k], n)
        kinds, table = N.code("shop"), N.objects()["shop"]
        closed = (sf[:, 2] >> 8 & W.CLOSED) > 0
        assert all((kinds[table["kind"][k]] if k >= 0 else kind) == "vacant" for k, kind in zip(d["shop"][closed], d["kind"][closed]))
        doors, needs = collections.Counter(), set()
        for i in np.flatnonzero(region.cells[:, 0]):
            wall = W.Wall(region, i)
            house = int(region.src[i, 6])
            doors[house] += sum(c[0].startswith((*N.DOORS, "grd_garage", "ind_door")) for c in wall.cells)       # a garage and a workshop have only theirs
            if wall.gate != W.NO_GATE and K.Ground(wall).doors:
                needs.add(house)
        without = [h for h in needs if not doors[h]]
        assert len(without) <= 0.01 * len(needs), f"{len(without)} of {len(needs)} houses have no door"


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
