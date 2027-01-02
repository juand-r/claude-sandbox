"""Blocks of flats built of slabs: described ones look as described, the others as their estate (pipeline/estates.py).    python tests/estates_test.py"""
import collections
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import estates as E  # noqa: E402
import estates_read as R  # noqa: E402
import facade_rules as F  # noqa: E402

BARE = [["#a39b90", 1]]


def test_words():
    assert R.colours("pale yellow; green") == [R.colours("pale yellow")[0], R.colours("green")[0]] and len(set(R.colours("pale yellow; green"))) == 2
    assert R.colours("no photograph found") == [] == R.colours("not seen, hidden by trees")
    assert R.pattern("whole columns of loggias") == ("loggias", False) and R.pattern("recess with the staircase windows at the end of a group grey brown over the full height")[0] == "stairs"
    assert R.pattern("gable without windows, one strip over the full height") == ("strips", True) or R.pattern("gable: one strip")[1]
    assert R.pattern("fields between the windows, one above the other, pale yellow")[0] == "strips" and R.pattern("single top storeys white")[0] == "top"


def test_numbers_of_the_game():
    ways, first, gable = E.codes()
    assert set(ways) >= {"parapets", "loggias", "strips", "stairs", "bays", "foot", "top", "bands", "fields"} and max(ways.values()) < first <= gable and E.quoins("fields", True) < 256


def test_described_block():
    id_, b = next((k, b) for k, b in E.data()["blocks"].items() if b["trim"] and not b["raw"] and b["where"] == "loggias")
    o = E.orders(id_, id_, 0, 0, 11, F.Dice, BARE)
    assert (o["wall"], o["trim"], o["surface"]) == (b["wall"], b["trim"], "plaster_smooth") and o["quoins"] & 15 == E.codes()[0]["loggias"]


def test_shares_of_an_estate():
    """Újpalota: 45 % painted, and blocks in one row mostly alike."""
    e = next(e for e in E.data()["estates"] if e["name"] == "Újpalota")
    at = [(e["at"][0] + E.ROW * (k % 20 - 10) * 0.25, e["at"][1] + E.ROW * (k // 20 - 20) * 0.1) for k in range(800)]
    o = [E.orders(f"x{k}", f"x{k}", *p, 11, F.Dice, BARE) for k, p in enumerate(at)]
    assert 0.25 < sum(x["surface"] == "plaster_smooth" for x in o) / len(o) < 0.65
    rows = collections.defaultdict(list)
    for p, x in zip(at, o):
        rows[round(p[0] / E.ROW), round(p[1] / E.ROW)].append(x["wall"])
    same = [collections.Counter(v).most_common(1)[0][1] / len(v) for v in rows.values() if len(v) > 20]
    assert sum(same) / len(same) > E.ALIKE, same


def test_far_from_all_estates():
    assert E.estate_of("nobody", 50000, 0)["name"] == ""


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
