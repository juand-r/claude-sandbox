"""Townlands joined with the monument register, following PREREGISTRATION.md.

Writes data/derived/townlands.pkl (one row per townland) and neighbours.npy
(pairs of touching townlands).
"""
import json
import re
import unicodedata

import numpy as np
import pandas as pd
import shapely
from shapely import STRtree
from shapely.geometry import shape

from common import DATA

RING_CLASS = re.compile(r"^(Ringfort|Enclosure|Hillfort|Hilltop enclosure|Cliff-edge fort|Promontory fort)")
FORT_WORDS = {
    "lios": {"lios", "liosa", "leasa", "lisin", "liosan", "lis", "leasanna", "liosanna", "lisini"},
    "rath": {"rath", "ratha", "raithin", "raithini", "raith", "rathanna"},
    "cathair": {"cathair", "cathrach", "cathracha", "cathairin", "chathair", "chathrach", "chathraigh",
                "caithrin", "chaithrin"},
    "caiseal": {"caiseal", "caisil", "chaiseal", "chaisil", "gcaiseal", "gcaisil"},
    "dun": {"dun", "duin", "duinin", "dhun", "dhuin", "duna", "dunta", "dunaibh", "duinini"},
}
# may or may not be the fort word: left out of both groups (amendment 1)
UNSURE_WORDS = {"dunan", "dunain", "dhunain", "dunog", "liosach", "liosachan", "liosain", "leasan", "leasain",
                "liosar", "raithe", "raithineach", "raithineacha", "rathain", "rathunach", "rathanain"}
ENGLISH_FORT = re.compile(r"^(?:(?P<lios>LIS(?!T))|(?P<rath>RATH|RAHEEN)|(?P<cathair>CAHER|CAHIR)|(?P<caiseal>CASHEL)|(?P<dun>DOON|DUN(?!G)))")
AMBIGUOUS_ENGLISH = re.compile(r"\b(?:FORT|MOAT|MOTE)\b")
QUALIFIER = re.compile(
    r"[\s,(]+(UPPER|LOWER|NORTH|SOUTH|EAST|WEST|MIDDLE|MORE|BEG|BIG|LITTLE|DEMESNE|GLEBE|COMMONS|PART|"
    r"\d+(ST|ND|RD|TH)?|[IVX]+)[).]*$")
NOT_ON_MAP = re.compile(r"^not (indicated|inidcated|marked|shown|depicted)")
TOUCH_M = 5       # generalised boundaries leave slivers, so "touching" allows this gap
NEAR_M = 100      # a ring this close outside the boundary still explains a name


def plain(text):
    """Lower case, no accents, words separated by single spaces."""
    t = unicodedata.normalize("NFD", text or "")
    t = "".join(c for c in t if unicodedata.category(c) != "Mn").lower()
    return " ".join(re.findall(r"[a-z]+", t))


def fort_word(irish, english):
    """Which fort word the name contains, or '' if none. The Irish form decides when present."""
    words = plain(irish).split()
    if words:
        for w in words:
            for key, forms in FORT_WORDS.items():
                if w in forms:
                    return key
        return ""
    m = ENGLISH_FORT.match((english or "").upper().strip())
    return m.lastgroup if m else ""


def is_ambiguous(irish, english):
    """True if the name cannot be put safely in the fort group or the control group."""
    if fort_word(irish, english):
        return False
    e = (english or "").upper().strip()
    return bool(AMBIGUOUS_ENGLISH.search(e) or set(plain(irish).split()) & UNSURE_WORDS
                or (plain(irish) and ENGLISH_FORT.match(e)))


GONE = re.compile(r"\blevell?ed\b|no (?:visible|surface|above-?ground)\b[^.]{0,40}\b(?:trace|remains|evidence|indication)"
                  r"|not (?:now |currently )?visible|crop-?\s?mark|\b(?:destroyed|removed|no longer extant|not extant)\b", re.I)


def says_gone(note):
    """True if the register's note says the monument is levelled, destroyed or not visible on the ground."""
    return bool(GONE.search(note or ""))


def base_name(english):
    """English name without trailing qualifiers such as UPPER or EAST."""
    n = (english or "").upper().strip()
    while True:
        s = QUALIFIER.sub("", n).strip()
        if s == n or not s:
            return n
        n = s


def load_register():
    f = DATA / "register" / "smr_points.pkl"
    if f.exists():
        return pd.read_pickle(f)
    feats = json.loads((DATA / "register" / "smr_points.json").read_text())
    d = pd.DataFrame([{**x["attributes"], "E": (x.get("geometry") or {}).get("x"),
                       "N": (x.get("geometry") or {}).get("y")} for x in feats])
    d.to_pickle(f)
    return d


def map_status(first, latest):
    """'on', 'off' or 'unknown': was the monument drawn on the Ordnance Survey maps?"""
    v = [str(x or "").strip().lower() for x in (first, latest)]
    off = [bool(NOT_ON_MAP.match(x)) for x in v]
    blank = [x in ("", "null", "none", "nan") for x in v]
    if any(not o and not b for o, b in zip(off, blank)):
        return "on"
    return "off" if all(off) else "unknown"


def clusters(names, pairs):
    """Connected groups of touching townlands with the same base name."""
    parent = list(range(len(names)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for a, b in pairs:
        if names[a] == names[b]:
            parent[root(a)] = root(b)
    return np.array([root(i) for i in range(len(names))])


def build():
    out = DATA / "derived"
    out.mkdir(parents=True, exist_ok=True)
    feats = json.loads((DATA / "townlands" / "townlands_2019_20m.geojson").read_text())["features"]
    geom = shapely.make_valid(np.array([shape(f["geometry"]) for f in feats]))
    t = pd.DataFrame([f["properties"] for f in feats])[["TD_ID", "ENGLISH", "GAEILGE", "COUNTY", "LOGAINM_ID"]]
    t["GAEILGE"] = t.GAEILGE.fillna("").str.strip()
    t["ha"] = shapely.area(geom) / 1e4
    c = shapely.centroid(geom)
    t["cx"], t["cy"] = shapely.get_x(c), shapely.get_y(c)
    t["word"] = [fort_word(g, e) for g, e in zip(t.GAEILGE, t.ENGLISH)]
    t["fort"] = t.word != ""
    t["ambiguous"] = [is_ambiguous(g, e) for g, e in zip(t.GAEILGE, t.ENGLISH)]
    t["base"] = [base_name(e) for e in t.ENGLISH]

    tree = STRtree(geom)
    a, b = tree.query(geom, predicate="dwithin", distance=TOUCH_M)
    pairs = np.stack([a[a < b], b[a < b]], 1)
    t["cluster"] = clusters(t.base.values, pairs)

    d = load_register()
    d = d[d.E.notna() & d.N.notna()].reset_index(drop=True)
    d["ring"] = d.MONUMENT_CLASS.fillna("").str.match(RING_CLASS)
    d["drawn"] = [map_status(f, l) for f, l in zip(d.FIRST_EDITION, d.LATEST_EDITION)]
    d["gone"] = [says_gone(n) for n in d.WEB_NOTES]
    r = d[d.ring].reset_index(drop=True)
    rp = STRtree(shapely.points(r.E.values, r.N.values))
    i, j = rp.query(geom, predicate="intersects")
    t["rings"] = np.bincount(i, minlength=len(t))
    for s in ("on", "off", "unknown"):
        t[f"rings_{s}"] = np.bincount(i[(r.drawn.values == s)[j]], minlength=len(t))
    i, _ = rp.query(geom, predicate="dwithin", distance=NEAR_M)
    t["rings_near"] = np.bincount(i, minlength=len(t))
    t["cluster_rings_near"] = t.groupby("cluster").rings_near.transform("sum")
    t["unexplained"] = t.fort & (t.cluster_rings_near == 0)

    t.to_pickle(out / "townlands.pkl")
    np.save(out / "neighbours.npy", pairs)
    np.save(out / "geom.npy", shapely.to_wkb(geom), allow_pickle=True)
    d.to_pickle(out / "register.pkl")
    return t, pairs, d


def load():
    out = DATA / "derived"
    geom = shapely.from_wkb(np.load(out / "geom.npy", allow_pickle=True))
    return pd.read_pickle(out / "townlands.pkl"), np.load(out / "neighbours.npy"), pd.read_pickle(out / "register.pkl"), geom


if __name__ == "__main__":
    t, pairs, d = build()
    print(len(t), "townlands", len(pairs), "touching pairs", int(d.ring.sum()), "ring records", d[d.ring].drawn.value_counts().to_dict())
    g = t[t.fort]
    print("fort-named", len(g), g.word.value_counts().to_dict(), "from Irish form", int((g.GAEILGE != "").sum()))
    print("no ring inside", int((g.rings == 0).sum()), "| unexplained townlands", int(t.unexplained.sum()),
          "| unexplained clusters", t[t.unexplained].cluster.nunique())
