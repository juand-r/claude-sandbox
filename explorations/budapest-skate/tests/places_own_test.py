"""python -m pytest tests/places_own_test.py   or   python tests/places_own_test.py

The table of places and houses with a look of their own (pipeline/places_own.json): everything it names exists, and it wins over the rules."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
import facade_table as T  # noqa: E402
import names_rules as R  # noqa: E402
import pack_shops as K  # noqa: E402
import packlib as P  # noqa: E402
import places_own as O  # noqa: E402

TABLE = O.table()


def test_a_word_that_nobody_reads_is_an_error():
    for part, entry in (("houses", {"name": "x", "look": {}, "colour": "red"}), ("places", {"name": "x", "house": "h", "fronts": [{"axis": 0, "trade": "kadar", "wide": 2}], "signs": []})):
        try:
            O.checked({"houses": {}, "places": {}, part: {"x": entry}})
        except ValueError:
            continue
        raise AssertionError(f"{entry} was accepted")


def test_places_name_what_exists():
    numbers = list(K.trades())
    first = numbers.index("kadar")
    for osm, place in TABLE["places"].items():
        axes = [a for f in O.fronts(osm) for a in range(f["axis"], f["axis"] + f.get("axes", 1))]
        assert len(axes) == len(set(axes)), f"{osm}: two fronts in one axis"
        for f in O.fronts(osm):
            assert numbers.index(f["trade"]) >= first, f"{osm}: {f['trade']} is a trade of the rules"
        for q in place["signs"]:
            assert q["form"] in R.FORM_OF and q["colour"] in R.COLOURS, q
            assert q["z"] - q["h"] / 2 > 0.3 and q["w"] > 0 and q["text"], q
            assert "out" not in q or q["z"] - q["h"] / 2 > 2.3 and q["out"] < 2.55, f"{osm}: nobody fits under this canopy, or it reaches farther than a sign can tell"


def test_every_place_of_the_table_is_on_the_map():
    if not (P.BUILD / "objects.pkl").exists():
        return
    shops = P.load("objects.pkl")["shop"]
    at = {o: b for o, b in zip(shops["osm"], shops["building"])}
    for osm, place in TABLE["places"].items():
        assert at.get(osm) == place["house"], f"{place['name']}: the map has it in {at.get(osm)}"


def test_the_table_wins_over_the_rules():
    known = set(T.FIELDS) | {"paintedFoot"}
    for house, entry in TABLE["houses"].items():
        assert set(entry["look"]) <= known, f"{house}: no such field: {set(entry['look']) - known}"
    assert O.look("no such house") == {} and O.place("no such place") is None and O.fronts("no such place") == []


def test_forms_have_the_same_numbers_in_the_game():
    text = (ROOT / "web/src/world/names_text.js").read_text()
    line = next(x for x in text.splitlines() if x.startswith("export const FORM"))
    game = dict((k.strip(), int(v)) for k, v in (x.split(":") for x in line[line.index("{") + 1:line.index("}")].split(",")))
    assert all(game[k] == v for k, v in R.FORM_OF.items())
    assert len(set(game.values())) == len(game) and max(game.values()) < 16, "a form has four bits"


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
