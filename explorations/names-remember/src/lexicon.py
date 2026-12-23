"""The words of the matching test (H5): forms after undoing initial mutation, meaning, class.

Meanings are shortened from the glossary of the Placenames Database of Ireland
(https://www.logainm.ie/en/glossary). Rule for the list: words in that glossary that
name a visible thing (ground, water, plants, farmed land, buildings, monuments), have one
sense or closely related senses, and occur in at least 100 townland names. Left out as
having unrelated senses: corr, ros, beal, port, poll, tuar, cuil, ceann, teach, bun, barr.
"""
import re

import names

MIN_TOWNLANDS = 100
WORDS = {
    # word: (forms, meaning, class)
    "cnoc": ("cnoc cnoic", "hill", "high ground"),
    "cnocan": ("cnocan cnocain", "hillock", "high ground"),
    "tulach": ("tulach tulaigh tulai tulcha", "hillock", "high ground"),
    "droim": ("droim drom droma", "ridge", "high ground"),
    "ard": ("ard aird", "height, high", "high ground"),
    "mullach": ("mullach mullaigh", "hilltop", "high ground"),
    "sliabh": ("sliabh sleibhe", "mountain", "high ground"),
    "leitir": ("leitir leitreach leitri", "hillside", "high ground"),
    "leaca": ("leaca leacain leacan", "hillside", "high ground"),
    "carraig": ("carraig carraige", "rock", "high ground"),
    "cloch": ("cloch cloiche cloich", "stone", "high ground"),
    "gleann": ("gleann gleanna glinn glinne", "glen", "hollow"),
    "clais": ("clais claise", "trench, ravine", "hollow"),
    "log": ("log lag loig laig", "hollow", "hollow"),
    "com": ("com coim cuim", "hollow, coomb", "hollow"),
    "bearna": ("bearna bearnan", "gap", "hollow"),
    "bealach": ("bealach bealaigh", "way, pass", "hollow"),
    "loch": ("loch locha", "lake", "water and wet land"),
    "inis": ("inis inse", "island, river-meadow", "water and wet land"),
    "oilean": ("oilean oileain", "island", "water and wet land"),
    "moin": ("moin mona monaidh", "bogland", "water and wet land"),
    "currach": ("currach curraigh curragh", "marsh", "water and wet land"),
    "eanach": ("eanach eanaigh", "marsh", "water and wet land"),
    "srath": ("srath sraith sratha", "river-meadow", "water and wet land"),
    "ath": ("ath atha", "ford", "water and wet land"),
    "cora": ("cora coraidh", "weir, ford", "water and wet land"),
    "rinn": ("rinn rinne", "point, headland", "water and wet land"),
    "tra": ("tra tragha traigh", "strand, beach", "water and wet land"),
    "muileann": ("muileann muilinn", "mill", "buildings"),
    "coill": ("coill coille coillte coillidh", "wood", "trees"),
    "doire": ("doire doiri", "oak-wood", "trees"),
    "garran": ("garran garrain", "grove", "trees"),
    "muine": ("muine", "thicket", "trees"),
    "sceach": ("sceach sceiche sceacha", "hawthorn", "trees"),
    "cluain": ("cluain cluana cluaine cluainte", "meadow, pasture", "farmland"),
    "gort": ("gort goirt gart", "field", "farmland"),
    "pairc": ("pairc pairce", "field", "farmland"),
    "achadh": ("achadh achaidh", "field", "farmland"),
    "goirtin": ("goirtin", "little field", "farmland"),
    "garrai": ("garrai garraithe", "garden", "farmland"),
    "ceapach": ("ceapach ceapaigh ceapai", "tillage plot", "farmland"),
    "buaile": ("buaile buailidh", "cattle-fold, summer pasture", "farmland"),
    "tamhnach": ("tamhnach tamhnaigh", "arable place", "farmland"),
    "maigh": ("maigh magh mhai", "plain", "farmland"),
    "machaire": ("machaire", "plain", "farmland"),
    "min": ("min mine", "mountain pasture", "farmland"),
    "coimin": ("coimin", "common land", "farmland"),
    "lios": ("lios leasa liosa lis", "ring-fort", "forts"),
    "rath": ("rath ratha raith", "ring-fort", "forts"),
    "raithin": ("raithin", "small ring-fort", "forts"),
    "dun": ("dun duin", "fort", "forts"),
    "cill": ("cill cille cealla", "church", "church"),
    "teampall": ("teampall teampaill", "church", "church"),
    "gleib": ("gleib", "glebe (church land)", "church"),
    "grainseach": ("grainseach grainsi grainsigh", "grange, monastic farm", "church"),
    "caislean": ("caislean caisleain", "castle", "buildings"),
    "graig": ("graig", "hamlet", "buildings"),
    "bothar": ("bothar bothair", "road", "buildings"),
    "crois": ("crois cros croise", "cross, crossroads", "buildings"),
    "tobar": ("tobar tobair", "well", "water and wet land"),
}


def root(word):
    """Undo initial mutation: gcnoc -> cnoc, chnoic -> cnoic, an tsliabh -> sliabh."""
    word = re.sub(r"^bhf", "f", word)
    word = re.sub(r"^(gc|mb|nd|bp|dt)", lambda m: m[0][1], word)
    word = re.sub(r"^ts", "s", word)
    return re.sub(r"^([bcdfgmpst])h", r"\1", word)


def members(irish_names):
    """word -> row numbers of the names that contain it. Words under the minimum are dropped."""
    rows = {w: [] for w in WORDS}
    form = {f: w for w, (forms, _, _) in WORDS.items() for f in forms.split()}
    for i, g in enumerate(irish_names):
        for w in {form[r] for r in map(root, names.plain(g).split()) if r in form}:
            rows[w].append(i)
    return {w: r for w, r in rows.items() if len(r) >= MIN_TOWNLANDS}


if __name__ == "__main__":
    t, *_ = names.load()
    m = members(t.GAEILGE)
    print(len(m), "words:", ", ".join(f"{w} {len(r)}" for w, r in sorted(m.items(), key=lambda x: -len(x[1]))))
    print("under the minimum:", sorted(set(WORDS) - set(m)))
