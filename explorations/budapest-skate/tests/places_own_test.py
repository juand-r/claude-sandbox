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
    for part, entry in (("houses", {"name": "x", "look": {}, "colour": "red"}), ("places", {"name": "x", "house": "h", "fronts": [{"axis": 0, "trade": "kadar", "wide": 2}], "signs": []}),
                        ("landmarks", {"name": "x", "signs": [{"form": "letters", "axis": 2}]})):
        try:
            O.checked({"houses": {}, "places": {}, "landmarks": {}, part: {"x": entry}})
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


def test_signs_of_landmarks():
    """Each stands on a model that exists and uses only forms, colours, typefaces and kinds of light that the game knows; letters of their own are set at equal distances."""
    for model, entry in TABLE["landmarks"].items():
        place = json.loads((ROOT / f"web/data/landmarks/{model}.json").read_text()) if (ROOT / f"web/data/landmarks/{model}.json").exists() else None
        for q in entry["signs"]:
            assert q["form"] in R.FORM_OF and q["colour"] in R.COLOURS and q.get("face", "plain") in R.FACES and q.get("light", "letters") in O.SEEDS and q["text"], q
            assert q["w"] > 0 and q["h"] > 0 and -180 <= q["yaw"] <= 180, q
            if place:
                x, y, z = q["at"]
                low, high = place["min"], place["max"]
                assert low[0] - 1 < x < high[0] + 1 and -high[2] - 1 < y < -low[2] + 1 and 0 < z < high[1] + 1, f"{model}: {q['text']} hangs in the air"      # the file has y upwards and z towards the street
    single = [q for m, q in O.on_models() if m == "hotel_astoria" and len(q["text"]) == 1]
    first = [q["at"][0] for q in single if q["yaw"] == 0][:5]
    gaps = [round(b - a, 3) for a, b in zip(first[:-1], first[1:])]
    assert "".join(q["text"] for q in single if q["yaw"] == 0).startswith("HOTEL") and max(gaps) - min(gaps) < 0.01, gaps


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
