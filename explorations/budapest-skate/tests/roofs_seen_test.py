"""python tests/roofs_seen_test.py

What the program reads in the aerial photograph (pipeline/roofs_seen.py) against 200 roofs read by eye that it has never learned from, and the rules by which buildings.py uses it (pipeline/roofs_table.py).
Needs BUILD/roofs_seen.npz and BUILD/buildings.pkl."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import buildings_roof as R  # noqa: E402
import packlib as P  # noqa: E402
import roofs_seen as S  # noqa: E402
import roofs_table as T  # noqa: E402

# Share of the kept roofs that have to be right.  Measured on 2 January 2027 on two runs of the program: 83.8 and 85.1 % of 148; 92.2 % of 180 both times.  With so few roofs chance alone moves these by 3 and 2 points, so the limits lie twice as far below.
# The first limit for the form, 85 %, was the value of an earlier table and was missed by one of the two; nothing was tuned on the kept roofs.
LEAST_FORM, LEAST_COVERING = 0.78, 0.88
ROOF = np.array([170, 145, 130])                           # a tiled roof in the photograph
KEPT = [r for r in S.readings() if r[1] == "test"]


def rgb(text):
    return np.array([int(text[i:i + 2], 16) for i in (1, 3, 5)])


def kept():
    """The kept roofs that the program has seen: (number in the table of the test, form, coverings)."""
    seen = T.Seen([r[0] for r in KEPT])
    return seen, [(k, form, words) for k, (_, _, form, words) in enumerate(KEPT) if seen.knows(k) and seen.of("source", k) != S.SOURCES.index("a neighbour") and words[0] != "none"]


def test_flat_or_pitched():
    seen, rows = kept()
    right = [(seen.of("flat", k) > 0.5) == (form == "flat") for k, form, _ in rows if form != "unknown"]
    print(f"flat or pitched: {np.mean(right):.1%} of {len(right)} roofs")
    assert np.mean(right) >= LEAST_FORM


def test_covering():
    """Right is one of the coverings between which the eye could not decide.  The form that the eye saw is taken, so that only the covering is tested."""
    seen, rows = kept()
    right = []
    for k, form, words in rows:
        if words[0] != "unknown":
            flat = form == "flat" if form != "unknown" else seen.of("flat", k) > 0.5
            right.append(seen.covering(k, flat) in {(S.ON_FLAT if flat else S.ON_SLOPE).get(w, w) for w in words})
    print(f"covering: {np.mean(right):.1%} of {len(right)} roofs")
    assert np.mean(right) >= LEAST_COVERING


def test_a_covering_that_cannot_be_is_not_taken():
    names, said = ["bitumen", "tile_brown", "tile_grey"], np.array([[0.0, 0.7, 0.3], [0.1, 0.6, 0.3]])
    assert [P.ROOF_MATS[i] for i in S.best(names, said, S.ON_FLAT, S.NEVER_FLAT, S.USUAL_FLAT)] == ["bitumen", "bitumen"]
    assert [P.ROOF_MATS[i] for i in S.best(names, said, S.ON_SLOPE, S.NEVER_SLOPE, S.USUAL_SLOPE)] == ["tile_brown", "tile_brown"]


def test_no_tiles_on_flat_roofs():
    b = P.load("buildings.pkl")
    assert not [x["id"] for x in b if x["roof"] == "flat" and x["roof_mat"] in R.TILED and not x["landmark"]]


def test_clean_colour_ages_to_the_photograph():
    """What the shader makes of the clean colour is again the colour in the photograph, as far as the steps of the table go."""
    for covering, flat in (("tile_red", False), ("tile_grey", False), ("metal_grey", False), ("bitumen", True)):
        stays, added = T.AGED[covering]
        surface = stays * T.linear(rgb(T.clean(T.linear(ROOF / 255), covering, flat)) / 255) + added
        sun, haze = T.LIGHT["flat" if flat else "slope"]
        again = 255 * T.to_screen((surface * sun + haze) / T.EXPOSURE)
        assert np.abs(again - ROOF).max() <= T.STEP, (covering, again)


def test_a_roof_looks_afar_as_it_does_nearby():
    for covering, colour in (("tile_red", (150, 90, 65)), ("tile_grey", (60, 60, 62)), ("slate", (30, 30, 30)), ("gravel", (150, 138, 120)), ("bitumen", (90, 90, 90)), ("metal_grey", (200, 200, 200))):
        stays, added = T.AGED[covering]
        c = T.linear(T.afar(np.array([colour]), [P.ROOF_MATS.index(covering)])[0] / 255)
        share, dust, redder = T.AFAR
        far = c * share + dust if c[0] > redder * c[2] else c        # roofAfar() in web/src/world/shaders.js
        near = stays * T.linear(np.array(colour) / 255) + added
        assert np.abs(255 * (T.to_screen(far) - T.to_screen(near))).max() < 8, (covering, T.to_screen(far) * 255, T.to_screen(near) * 255)


class Photograph(T.Seen):
    """A table of one house."""

    def __init__(self, **table):
        usual = dict(flat=0.01, shape="", on_flat=P.ROOF_MATS.index("bitumen"), on_slope=P.ROOF_MATS.index("tile_brown"), light=(0.3, 0.2, 0.15), warm=0.9, source=1, plain=True)
        self.ids, self.at, self.overruled, self.table = ["w1"], np.array([0]), [], {k: np.array([v]) for k, v in {**usual, **table}.items()}


def form(tag, seen):
    s = dict(area=[150.0], inradius=[5.0], length=[14.0], width=[10.0], fill=[0.95], yard=[0.0], contact=[0.0])
    return R.shape_of({}, {"roof:shape": tag} if tag else {}, "house", "outline", 0, s, "L", 0.5, seen)


def test_a_tag_wins_unless_plainly_contradicted():
    assert form("flat", Photograph(flat=0.2)) == ("flat", True), "the photograph is not sure"
    assert form("flat", Photograph(flat=0.01, plain=False)) == ("flat", True), "too little of the roof is seen"
    assert form("hipped", Photograph(flat=0.2)) == ("hipped", True)
    seen = Photograph(flat=0.01, shape="gabled")
    assert form("flat", seen) == ("gabled", False) and len(seen.overruled) == 1
    assert form("gabled", Photograph(flat=0.99)) == ("flat", False)
    assert form("mansard", Photograph(flat=0.99)) == ("mansard", True), "the top of a mansard is nearly flat"


def test_without_a_tag_the_photograph_decides():
    assert form(None, Photograph(flat=0.6)) == ("flat", False)
    assert form(None, Photograph(flat=0.4, shape="hipped")) == ("hipped", False)
    assert form(None, Photograph(flat=0.4))[0] != "flat", "it slopes, so the shares of the sloping forms decide"


def covering(seen, flat=False, **own):
    return R.material_of({}, {k.replace("_", ":"): v for k, v in own.items()}, "flat" if flat else "gabled", "house", 0.5, 150.0, seen, 0)


def test_tags_of_covering_and_colour():
    assert covering(Photograph()) == ("tile_brown", T.clean((0.3, 0.2, 0.15), "tile_brown", False))
    assert covering(Photograph(), roof_colour="red")[1] == T.clean((0.3, 0.2, 0.15), "tile_brown", False), "the mapper says red, the photograph knows which red"
    seen = Photograph(warm=0.0, light=(0.2, 0.2, 0.2), on_slope=P.ROOF_MATS.index("tile_grey"))
    assert covering(seen, roof_colour="red") == ("tile_grey", T.clean((0.2, 0.2, 0.2), "tile_grey", False)) and len(seen.overruled) == 1
    assert covering(Photograph(warm=0.3), roof_colour="red")[1] == R.colour("red", "roof"), "neither is sure: the tag"
    assert covering(Photograph(), flat=True, roof_material="roof_tiles")[0] == "bitumen", "no tiles on a flat roof"
    assert covering(Photograph(), roof_material="slate")[0] == "slate"


def test_no_table_no_city():
    there, T.TABLE = T.TABLE, Path("/nowhere/roofs_seen.npz")
    try:
        T.Seen(["w1"])
    except SystemExit as stop:
        assert "roofs_seen.py" in str(stop) and "buildings.py first" in str(stop)
    else:
        raise AssertionError("buildings.py would go on without the photographs")
    finally:
        T.TABLE = there


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
