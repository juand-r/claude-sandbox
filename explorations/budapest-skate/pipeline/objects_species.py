"""Tree species of Budapest: the code table, how to read a species from tags, and which species grow where.

Sources of the habits: the 150 year book of the city's park authority (Fokert, 2017), tree register statistics of
district XI (thesis, MATE 2025), the species tags in OpenStreetMap. See docs/sources/objects.md.
"""
import hashlib
import re
import unicodedata

import numpy as np

# key: (code, Latin, Hungarian, English, leaf, crown shape, usual height range in m, crown radius / height)
# leaf: broad, needle. shape: round, oval, spreading, column, cone, weeping, globe, vase
SPECIES = {
    "hackberry": (1, "Celtis occidentalis", "ostorfa", "hackberry", "broad", "spreading", (8, 20), 0.36),
    "lime": (2, "Tilia", "hárs", "lime", "broad", "oval", (8, 24), 0.30),
    "plane": (3, "Platanus x hispanica", "platán", "plane", "broad", "spreading", (12, 35), 0.38),
    "chestnut": (4, "Aesculus hippocastanum", "vadgesztenye", "horse chestnut", "broad", "round", (8, 22), 0.36),
    "maple": (5, "Acer platanoides, A. pseudoplatanus", "juhar", "maple", "broad", "round", (7, 20), 0.34),
    "ash": (6, "Fraxinus", "kőris", "ash", "broad", "oval", (7, 24), 0.29),
    "sophora": (7, "Styphnolobium japonicum", "japánakác", "pagoda tree", "broad", "spreading", (7, 20), 0.38),
    "robinia": (8, "Robinia pseudoacacia", "akác", "black locust", "broad", "vase", (8, 22), 0.27),
    "poplar": (9, "Populus alba, P. x canescens, P. nigra", "nyár", "poplar", "broad", "oval", (14, 34), 0.28),
    "lombardy": (10, "Populus nigra 'Italica'", "jegenyenyár", "Lombardy poplar", "broad", "column", (15, 32), 0.11),
    "willow": (11, "Salix", "fűz", "willow", "broad", "weeping", (7, 20), 0.42),
    "pine": (12, "Pinus nigra, P. sylvestris", "feketefenyő", "pine", "needle", "oval", (7, 22), 0.24),
    "spruce": (13, "Picea, Abies", "lucfenyő", "spruce", "needle", "cone", (6, 24), 0.19),
    "oak": (14, "Quercus", "tölgy", "oak", "broad", "round", (9, 26), 0.36),
    "beech": (15, "Fagus sylvatica", "bükk", "beech", "broad", "oval", (12, 30), 0.30),
    "birch": (16, "Betula pendula", "nyír", "birch", "broad", "oval", (6, 18), 0.24),
    "cherry": (17, "Prunus avium, P. serrulata, P. domestica", "cseresznye, szilva", "cherry, plum", "broad", "round",
               (3, 9), 0.42),
    "fruit": (18, "Malus, Pyrus, Cydonia", "alma, körte", "apple, pear", "broad", "round", (3, 8), 0.42),
    "walnut": (19, "Juglans regia", "dió", "walnut", "broad", "round", (6, 15), 0.44),
    "hornbeam": (20, "Carpinus betulus", "gyertyán", "hornbeam", "broad", "oval", (5, 18), 0.28),
    "thuja": (21, "Thuja, Chamaecyparis, Cupressus", "tuja", "arborvitae", "needle", "column", (3, 11), 0.17),
    "yew": (22, "Taxus baccata", "tiszafa", "yew", "needle", "round", (3, 9), 0.36),
    "ailanthus": (23, "Ailanthus altissima", "bálványfa", "tree of heaven", "broad", "vase", (7, 22), 0.32),
    "cedar": (24, "Cedrus", "cédrus", "cedar", "needle", "spreading", (8, 20), 0.32),
    "elm": (25, "Ulmus", "szil", "elm", "broad", "vase", (8, 22), 0.32),
    "pear": (26, "Pyrus calleryana", "díszkörte", "callery pear", "broad", "cone", (5, 11), 0.27),
    "goldenrain": (27, "Koelreuteria paniculata", "csörgőfa", "golden rain tree", "broad", "round", (5, 11), 0.42),
    "hazel": (28, "Corylus colurna", "török mogyoró", "Turkish hazel", "broad", "cone", (6, 16), 0.26),
    "boxelder": (29, "Acer negundo", "zöld juhar", "box elder", "broad", "spreading", (6, 15), 0.42),
    "silvermaple": (30, "Acer saccharinum", "ezüst juhar", "silver maple", "broad", "spreading", (10, 26), 0.36),
    "locust": (31, "Gleditsia triacanthos", "lepényfa", "honey locust", "broad", "spreading", (8, 22), 0.36),
    "purpleplum": (32, "Prunus cerasifera 'Nigra'", "vérszilva", "purple plum", "broad", "round", (3, 8), 0.44),
    "ginkgo": (33, "Ginkgo biloba", "páfrányfenyő", "ginkgo", "broad", "oval", (6, 20), 0.24),
    "mulberry": (34, "Morus", "eperfa", "mulberry", "broad", "round", (4, 12), 0.46),
    "alder": (35, "Alnus", "éger", "alder", "broad", "oval", (8, 20), 0.24),
    "globe": (36, "Acer platanoides 'Globosum', Robinia 'Umbraculifera'", "gömbjuhar, gömbakác", "globe maple", "broad",
              "globe", (4, 7), 0.38),
    "catalpa": (37, "Catalpa bignonioides", "szivarfa", "catalpa", "broad", "spreading", (5, 14), 0.44),
    "magnolia": (38, "Magnolia", "liliomfa", "magnolia", "broad", "round", (3, 7), 0.45),
    "giant": (39, "Sequoiadendron, Metasequoia, Taxodium", "mamutfenyő", "giant sequoia", "needle", "cone", (12, 32), 0.17),
}
CODE = {k: v[0] for k, v in SPECIES.items()}
KEY = {v[0]: k for k, v in SPECIES.items()}
MAX_CODE = max(KEY)
H_LOW, H_HIGH, RATIO = (np.zeros(MAX_CODE + 1) for _ in range(3))
NEEDLE = np.zeros(MAX_CODE + 1, bool)
for _k, _v in SPECIES.items():
    H_LOW[_v[0]], H_HIGH[_v[0]], RATIO[_v[0]], NEEDLE[_v[0]] = _v[6][0], _v[6][1], _v[7], _v[4] == "needle"

# Words in tags -> species key, tested in this order on text without accents in lower case.
WORDS = [
    ("jegenyeny|populus nigra.*italica|italica|lombardy|piramis ny", "lombardy"),
    ("globosum|umbraculifera|gomb", "globe"),
    ("cerasifera.*(nigra|pissardii|atropurp)|verszilva", "purpleplum"),
    ("celtis|ostorfa|hackberry", "hackberry"),
    ("aesculus|vadgeszteny|bokretafa|horse.?chestnut", "chestnut"),
    ("castanea|szelidgeszteny|sweet chestnut|gesztenye", "chestnut"),
    ("tilia|hars|linden|lime", "lime"),
    ("platan", "plane"),
    ("negundo|zold juhar|box.?elder", "boxelder"),
    ("saccharinum|ezust juhar|silver maple", "silvermaple"),
    ("acer|juhar|maple", "maple"),
    ("fraxinus|koris|\\bash\\b", "ash"),
    ("sophora|styphnolobium|japanakac|pagoda", "sophora"),
    ("robinia|akac|locust", "robinia"),
    ("gleditsia|lepenyfa", "locust"),
    ("populus|nyarfa|\\bnyar\\b|poplar|topoly", "poplar"),
    ("salix|\\bfuz|szomorufuz|willow", "willow"),
    ("sequoia|metasequoia|taxodium|mamutfeny|mocsarciprus", "giant"),
    ("cedrus|cedrus|cedar", "cedar"),
    ("pinus|feketefeny|erdeifeny|\\bpine", "pine"),
    ("picea|abies|pseudotsuga|luc\\b|lucfeny|ezust.*feny|duglasz|jegenyefeny|spruce|\\bfir\\b", "spruce"),
    ("taxus|tiszafa|\\byew", "yew"),
    ("thuja|tuja|cupress|chamaecyparis|juniperus|boroka|ciprus|cyprus|cypress", "thuja"),
    ("quercus|tolgy|\\boak", "oak"),
    ("fagus|bukk|beech", "beech"),
    ("betula|\\bnyir|birch", "birch"),
    ("pyrus calleryana|diszkorte|vadkorte|callery", "pear"),
    ("juglans|\\bdio|diofa|walnut|pterocarya|szarnyasdio|hikori", "walnut"),
    ("carpinus|gyertyan|hornbeam|ostrya", "hornbeam"),
    ("ailanthus|balvanyfa", "ailanthus"),
    ("ulmus|\\bszil\\b|szilfa|\\belm|zelkova", "elm"),
    ("koelreuteria|csorgofa", "goldenrain"),
    ("corylus|mogyoro|hazel", "hazel"),
    ("ginkgo|pafranyfeny", "ginkgo"),
    ("morus|eperfa|faeper|mulberry|maclura|broussonetia", "mulberry"),
    ("alnus|\\beger|alder", "alder"),
    ("catalpa|szivarfa|paulownia", "catalpa"),
    ("magnolia|liliomfa|liriodendron|tulipanfa", "magnolia"),
    ("malus|pyrus|cydonia|alma|korte|\\bbirs|mespilus|naspolya|sorbus|berkenye|crataegus|galagonya|apple|pear", "fruit"),
    ("prunus|cseresz|meggy|szilva|barack|mandula|cherry|plum|almond|ficus|fuge|cercis|judasfa|\\bfig\\b|"
     "chaenomeles|elaeagnus|ezustfa|ceratonia|olea|diospyros|datolya", "cherry"),
    ("feny", "pine"),
]
WORDS = [(re.compile(a), b) for a, b in WORDS]
SPECIES_TAGS = ("species", "genus", "taxon", "taxon:genus", "species:hu", "genus:hu", "taxon:hu", "species:en", "taxon:en",
                "species:wikipedia", "genus:wikipedia", "taxon:wikipedia", "species:la", "name", "description")


def plain(s):
    """Lower case without accents."""
    return unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode()


def from_tags(t):
    """Species code from the tags of a tree, 0 when they do not say."""
    if t.get("leaf:colour") == "purple" and "prunus" in plain(t.get("genus", "") + t.get("species", "") + t.get("taxon", "")):
        return CODE["purpleplum"]
    for k in SPECIES_TAGS:
        if k in t:
            s = plain(t[k])
            for pattern, key in WORDS:
                if pattern.search(s):
                    return CODE[key]
    return 0


# Shares of the species by the kind of place. They need not add up to one.
MIX = {
    # Register of district XI and of the city: ash 17-19 %, maples 13-25 %, pagoda tree 9 %, hackberry, lime ...
    "street": dict(ash=16, maple=13, sophora=10, hackberry=13, lime=12, chestnut=5, plane=5, robinia=4, pear=6, hazel=4,
                   goldenrain=4, globe=7, cherry=2, purpleplum=5, locust=2, ginkgo=1, birch=1, poplar=1, ailanthus=1),
    "park": dict(maple=15, lime=13, plane=8, chestnut=8, ash=11, hackberry=8, oak=6, sophora=5, robinia=5, poplar=4, pine=4,
                 birch=3, cherry=3, catalpa=1, locust=2, elm=2, boxelder=2, silvermaple=2, spruce=2, yew=1.5, willow=1,
                 hornbeam=2, ginkgo=0.5, cedar=0.7, purpleplum=1.5, goldenrain=2, mulberry=0.6),
    "villa": dict(maple=9, walnut=9, cherry=11, fruit=9, spruce=9, pine=8, thuja=8, lime=5, birch=5, oak=5, robinia=5, ash=5,
                  chestnut=3, hornbeam=3, cedar=2, yew=2, hackberry=3, ailanthus=2, magnolia=1.5, purpleplum=2, mulberry=1,
                  elm=1, plane=1, poplar=1, giant=0.15),
    "house": dict(cherry=16, fruit=14, walnut=13, spruce=8, pine=6, thuja=9, birch=4, maple=6, robinia=4, lime=3, ash=3,
                  ailanthus=3, mulberry=2, purpleplum=2, hackberry=3, boxelder=2, poplar=1),
    "estate": dict(maple=15, ash=12, poplar=8, lombardy=3, lime=8, birch=6, boxelder=6, pine=6, robinia=5, hackberry=6,
                   sophora=4, plane=4, spruce=3, silvermaple=4, cherry=4, purpleplum=4, goldenrain=3, elm=3, willow=2,
                   chestnut=2),
    "court": dict(ailanthus=20, hackberry=14, maple=14, boxelder=8, walnut=6, sophora=6, chestnut=6, robinia=5, ash=5, lime=4,
                  yew=3, thuja=4, cherry=6, birch=2, mulberry=3),
    "cemetery": dict(thuja=16, spruce=10, pine=8, chestnut=9, lime=11, maple=9, plane=4, robinia=8, ash=7, birch=5, yew=4,
                     oak=3, hackberry=3, sophora=2),
    "waste": dict(robinia=28, ailanthus=22, boxelder=14, poplar=11, hackberry=8, elm=6, ash=4, mulberry=4, walnut=3),
    "river": dict(poplar=38, willow=26, boxelder=10, ash=8, elm=7, alder=4, plane=5, maple=3),
    "farm": dict(cherry=24, fruit=26, walnut=18, robinia=8, mulberry=4, poplar=4, spruce=4, thuja=6),
    # Great parks, after the park authority's book.
    "Városliget": dict(plane=17, lime=13, maple=13, chestnut=9, poplar=8, robinia=7, catalpa=4, locust=5, oak=6, ash=6,
                       hackberry=5, sophora=4, pine=1, yew=1, elm=1),
    "Népliget": dict(plane=9, hackberry=11, boxelder=6, ash=13, locust=7, maple=12, lime=10, oak=8, robinia=9, poplar=7,
                     goldenrain=3, chestnut=4, pine=1, elm=1),
    "Margit-sziget": dict(plane=17, maple=13, ash=10, elm=4, hackberry=8, sophora=6, locust=3, lime=10, oak=9, chestnut=9,
                          walnut=2, poplar=4, yew=2, pine=3, spruce=2, giant=0.3, hornbeam=1),
    "Vérmező": dict(maple=17, oak=8, lime=14, chestnut=13, hackberry=9, sophora=8, plane=7, ash=8, hazel=3, poplar=3, birch=3,
                    cherry=2, robinia=2),
    "Városmajor": dict(ash=15, elm=5, willow=5, poplar=8, alder=3, chestnut=14, hackberry=9, maple=13, lime=13, plane=3, oak=3),
    "Tabán": dict(ailanthus=5, mulberry=4, oak=7, maple=15, lime=11, chestnut=7, hackberry=9, sophora=6, plane=5, ash=8,
                  cherry=4, birch=2, pine=3),
    "Gellért-hegy": dict(oak=14, maple=16, lime=12, pine=14, ash=12, robinia=6, ailanthus=5, hackberry=5, cherry=4, yew=2),
    "Feneketlen-tó": dict(maple=13, pine=5, plane=9, willow=6, poplar=7, lime=10, hackberry=6, sophora=5, oak=4, birch=4,
                          cherry=5, ailanthus=3, hazel=4),
    "Óbudai-sziget": dict(poplar=22, boxelder=11, willow=9, alder=3, elm=5, plane=8, maple=9, ash=9, lime=6, robinia=5),
}
GREAT_PARKS = {  # name of an area in OpenStreetMap -> key above
    "Városliget": "Városliget", "Népliget": "Népliget", "Margit-sziget": "Margit-sziget", "Margitsziget": "Margit-sziget",
    "Vérmező": "Vérmező", "Városmajor": "Városmajor", "Tabáni Szabadidőpark": "Tabán", "Jubileumi-park": "Gellért-hegy",
    "Óbudai-sziget": "Óbudai-sziget", "Feneketlen-tó": "Feneketlen-tó",
}

# Streets whose trees are known (plain lower case name -> species of the row).
STREET_SPECIES = {
    # 95 % of the 691 trees between Nyugati ter and Boraros ter are hackberries (study of the boulevard, 2020)
    "szent istvan korut": "hackberry", "terez korut": "hackberry", "erzsebet korut": "hackberry",
    "jozsef korut": "hackberry", "ferenc korut": "hackberry",
    # the park authority's book
    "margit korut": "hackberry", "ulloi ut": "hackberry", "vamhaz korut": "pear", "karoly korut": "hornbeam",
    "kodaly korond": "plane", "rottenbiller utca": "locust", "bem rakpart": "lime", "toth arpad setany": "chestnut",
    "szilagyi erzsebet fasor": "chestnut", "krisztina korut": "chestnut", "janos pal papa ter": "hackberry",
    # newspapers and city magazines
    "bartok bela ut": "plane", "varosligeti fasor": "chestnut", "stefania ut": "hackberry", "hamvas bela setany": "plane",
    "gitar utca": "plane", "fiumei ut": "hackberry",
    # the city side of Andrassy ut up to Oktogon, and the rest (objects_trees.py makes this difference)
    "andrassy ut 1": "hackberry", "andrassy ut 2": "ash",
}


def street_species(name, evidence=None):
    """Species of the tree row of a street: known, seen in OpenStreetMap (`evidence`: name -> code), or a random pick
    by the city's shares that is the same for every tree of that street."""
    p = plain(name)
    if p in STREET_SPECIES:
        return CODE[STREET_SPECIES[p]]
    if evidence and name in evidence:
        return evidence[name]
    keys = list(MIX["street"])
    share = np.cumsum([MIX["street"][k] for k in keys])
    pick = int(hashlib.sha1(p.encode()).hexdigest()[:8], 16) / 2 ** 32 * share[-1]
    return CODE[keys[int(np.searchsorted(share, pick))]]


def log_likelihood(height, radius):
    """[trees, codes]: how well height and crown fit each species (0 is a perfect fit)."""
    h = np.asarray(height, float)[:, None]
    r = np.asarray(radius, float)[:, None]
    out = np.full((len(h), MAX_CODE + 1), -1e9)
    lo, hi = H_LOW[1:], H_HIGH[1:]
    over = np.maximum(h - hi, 0) / (0.12 * hi)
    under = np.maximum(lo - h, 0) / (0.45 * lo)     # young trees are smaller than the usual range
    spread = np.log(np.maximum(r, 0.5) / (RATIO[1:] * np.maximum(h, 3))) / 0.55
    out[:, 1:] = -0.5 * (over ** 2 + under ** 2 + spread ** 2)
    return out


def table(mix):
    """Log share for each code."""
    out = np.full(MAX_CODE + 1, -1e9)
    total = sum(mix.values())
    for k, v in mix.items():
        out[CODE[k]] = np.log(v / total)
    return out
