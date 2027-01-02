"""python -m pytest tests/facade_designs_test.py   or   python tests/facade_designs_test.py

Houses designed with their photographs open (pipeline/facade_designs.py): what a file may say, which walls a front means, and what the region file gets."""
import contextlib
import json
import re
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
import facade_crowns as C  # noqa: E402
import facade_designs as D  # noqa: E402
import facade_table as T  # noqa: E402

PHOTOS = [{"title": "A house.jpg", "year": 2021}]
# a house of 20 x 12 m, walked counter-clockwise: south front, east yard, north front in two halves of 12 and 8 m, party wall
WALLS = [(0, 0, 20, 0, 0, 15, 0), (20, 0, 20, 12, 0, 15, 1), (20, 12, 8, 12, 0, 15, 0), (8, 12, 0, 12, 0, 15, 0), (0, 12, 0, 0, 0, 15, 2)]


def house(**more):
    return dict(id="w1", style="eclectic", storeys=3, photos=PHOTOS, **more) if "storeys" not in more else dict(id="w1", style="eclectic", photos=PHOTOS, **more)


def design(**more):
    return D.checked(house(**more), "test")


@contextlib.contextmanager
def fails(message):
    try:
        yield
    except ValueError as e:
        assert re.search(message, str(e)), f"{e} instead of {message}"
    else:
        raise AssertionError(f"no error: {message}")


class Choice:
    number = staticmethod(lambda name: D.pieces().index(name))


def row(front):
    b = np.zeros(64, np.uint8)
    for key, v in dict(modGround=10, mod1=11, mod1b=12, mod2=13, modTop=14, balcony=15, pier=25).items():
        T.put(b, key, v)
    return b


def test_mistakes_have_a_clear_message():
    wrong = [
        (dict(look={"wal": "#ffffff"}), "no .*wal"), (dict(look={"mod1": "ecl_hod"}), "no piece 'ecl_hod'"), (dict(look={"wall": "white"}), "colour"), (dict(look={"wide": 2}), "1.0 to 1.4"), (dict(fronts=[{"side": 180, "rows": ["ww", "ww", "ws"]}]), "shopB"), (dict(look={"parapet": "high"}), "parapet is one of"),
        (dict(look={"plaster": "gold"}), "no surface"), (dict(windows=3), "nobody reads"), (dict(fronts=[{"side": 180, "rows": ["ww", "ww"]}]), "needs 3 texts"), (dict(fronts=[{"side": 180, "rows": ["ww", "w", "ww"]}]), "same length"),
        (dict(fronts=[{"side": 180, "rows": ["ww", "wx", "ww"]}]), "unknown letters"), (dict(fronts=[{"side": 180, "rows": ["ww", "wS", "ww"]}]), "last row"), (dict(letters={"w": "ecl_hood"}), "own letter"), (dict(fronts=[{"rows": ["w"] * 3}]), "side"),
    ]
    for more, message in wrong:
        with fails(message):
            design(**more)
    for photos, message in (([], "without its photographs"), ([{"title": "old", "year": 2009}], "2015")):
        with fails(message):
            D.checked({**house(), "photos": photos}, "test")
    h = house()
    del h["photos"]
    with fails("photos missing"):
        D.checked(h, "test")


def test_an_id_that_is_not_in_the_city_or_designed_twice_stops_the_packing():
    with tempfile.TemporaryDirectory() as t:
        a, b = Path(t) / "a.json", Path(t) / "b.json"
        a.write_text(json.dumps({"designer": "a", "houses": [house(also=["w2"])]}))
        b.write_text(json.dumps({"designer": "b", "houses": [{**house(), "id": "w2"}]}))
        with fails("w2 has been designed already"):
            D.read([a, b])
        found, keep = D.read([a]), D.designs
        assert set(found) == {"w1", "w2"} and not found["w2"].fronts
        D.designs = lambda: found
        try:
            D.all_in({"w1", "w2", "w3"})
            with fails("not in the city.*w1"):
                D.all_in({"w2"})
        finally:
            D.designs = keep


def test_sides_and_their_parts():
    assert [(d, round(a), [round(p) for p, _ in parts]) for d, a, parts in D.sides(WALLS)] == [(180, 20, [20]), (0, 20, [12, 8])]
    assert list(D.shared(5, [12.0, 8.0])) == [3, 2] and list(D.shared(4, [12.0, 1.0])) == [4, 0]


def test_rows_become_fields():
    d = design(letters={"P": "ecl_pediment"}, fronts=[{"side": 180, "rows": ["wwwww", "bPwPb", "SwGwS"], "tint": ["-----", "t---t", "bbbbb"]}, {"side": 0, "axes": 5}])
    walls = {k: (n, cells, tints, no) for k, n, _, cells, tints, no in D.planned(d, WALLS, row, Choice)}
    n, cells, tints, no = walls[0]
    p = D.pieces().index("ecl_pediment")
    assert n == 5 and no == 0
    assert cells.tolist() == [[D.SHOP_HERE, 10, D.GATE_HERE, 10, D.SHOP_HERE], [15, p, 11, p, 15], [14, 14, 14, 14, 14]]
    assert tints.tolist() == [[2] * 5, [1, 0, 0, 0, 1], [0] * 5]
    assert [(walls[k][0], walls[k][1]) for k in (2, 3)] == [(3, None), (2, None)]          # only the number of axes: the rules choose the pieces
    assert set(walls) == {0, 2, 3}
    for front, message in (({"side": 90, "axes": 3}, "no wall of the house looks there"), ({"side": 0, "part": 2, "axes": 3}, "no part 2"), ({"side": 180, "axes": 40}, "narrower")):
        with fails(message):
            D.planned(design(fronts=[front]), WALLS, row, Choice)
    with fails("same walls"):
        D.planned(design(fronts=[{"side": 180, "axes": 4}, {"side": 175, "axes": 5}]), WALLS, row, Choice)


def test_a_piece_over_two_axes():
    d = design(look={"door": "gate_arch"}, fronts=[{"side": 180, "rows": ["wwwww", "wwwww", "S>wG>"], "tint": ["-----", "-----", "t----"]}])
    (_, n, _, cells, codes, _), = D.planned(d, WALLS, row, Choice)
    assert cells[0].tolist() == [D.SHOP_HERE, D.SHOP_HERE, 10, D.GATE_HERE, D.GATE_HERE]
    assert (codes[0] >> 4).tolist() == [1, 2, 0, 1, 2] and (codes[0] & 3).tolist() == [1, 1, 0, 0, 0]          # one colour for both axes
    for text in (">wwww", "S>>ww", ".>www"):
        with fails("goes on with the piece on its left"):
            D.planned(design(fronts=[{"side": 180, "rows": ["wwwww", "wwwww", text]}]), WALLS, row, Choice)
    with fails("needs an axis of"):                                                         # twelve wide shop fronts on 20 m
        D.planned(design(letters={"W": "shop_wide"}, fronts=[{"side": 180, "rows": ["w" * 12, "w" * 12, "W" * 12]}]), WALLS, row, Choice)


def test_heights_follow_the_counted_storeys_only_where_nobody_measured():
    b = dict(eave=18.5, levels=4, h_src="osm_levels")
    assert D.raised(design(), b) == (round(4.9 + 2 * 4.1 + 1.3, 2), 3)                      # the formula of buildings_height.py for three storeys
    assert D.raised(design(), {**b, "h_src": "icesat2"}) == (18.5, 3) and D.raised(design(eave=16.2), {**b, "h_src": "icesat2"}) == (16.2, 3)
    assert D.raised(design(storeys=4), b) == (18.5, 4)
    d = design()
    d.copy = True
    assert D.raised(d, b) == (18.5, 4)                                                     # "also": the look, not the number of storeys
    assert "levels" in design().orders() and "levels" not in d.orders()


def test_a_designed_side_is_never_a_courtyard():
    yard = [w if w[6] != 0 else (*w[:6], 1) for w in WALLS]
    assert [w[6] for w in D.opened(design(fronts=[{"side": 180, "axes": 5}]), yard)] == [0, 1, 1, 1, 2]
    assert [s[0] for s in D.sides(yard)] == [180, 0, 90]                                     # a house without any front shows what could be one


def test_crowns():
    with fails("crown is a list of"):
        design(crown=[{"kind": "tower"}])
    with fails("form of a gable"):
        design(crown=[{"kind": "gable", "side": 180, "width": 4, "height": 2, "form": "high"}])
    d = design(crown=[{"kind": "gable", "side": 180, "width": 4, "height": 2, "at": 0.25}, {"kind": "turret", "side": 180, "width": 3, "height": 2, "at": 1.0, "cap_height": 3, "mat": "metal_green"}])
    m = C.added(None, d, WALLS, 15.0)
    v, f, kinds = np.asarray(m["v"]), np.asarray(m["f"]), np.asarray(m["kind"])
    assert f.max() < len(v) and len(kinds) == len(f) and set(kinds) >= {C.TRIM, C.WALL, C.CAP}
    wall = v[np.unique(f[kinds == C.WALL])]
    gable = wall[wall[:, 0] < 8]
    assert abs(gable[:, 0].mean() - 5) < 0.2 and 16.5 < gable[:, 2].max() < 17.01 and v[:, 2].max() > 19.9          # 5 m from the left end; drum and cap on the eave


def test_every_file_of_the_designers_can_be_read():
    assert all(d.photos for d in D.read(D.files()).values())


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
