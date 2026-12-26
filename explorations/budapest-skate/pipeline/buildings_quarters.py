"""What is known about the quarters and the housing estates of Budapest, written down by hand.

QUARTERS: how the larger houses of a quarter are spread over five periods, in per cent. It is only the starting point; storeys, form of the
footprint, Urban Atlas and dated neighbours move it (buildings_style.py).
  E before 1920, M 1920-1945, S 1946-1960, L 1961-1990, N after 1990
  kind: b closed blocks, v villas on slopes and in gardens, h family houses, i factories and depots, e housing estate or free-standing flats
The shares are estimates from the general building history of each quarter, not counts.

ESTATES: housing estates with style, first and last year, centre (metres east, north) and radius. Only houses with the form of a
slab, a tower or a row of flats inside the circle are taken. Names and years: Hungarian Wikipedia, "Budapest lakotelepeinek listaja"
(CC BY-SA 4.0, read 23 December 2026). Positions: street and place names in OpenStreetMap.
"""

PERIODS = "EMSLN"

_Q = """
Belváros 72 10 2 8 8 b | Lipótváros 78 11 3 4 4 b | Terézváros 83 7 2 4 4 b | Erzsébetváros 81 8 2 4 5 b | Palotanegyed 89 5 1 2 3 b
Népszínháznegyed 85 7 2 3 3 b | Csarnoknegyed 81 7 2 4 6 b | Magdolnanegyed 81 8 3 4 4 b | Corvinnegyed 58 7 2 5 28 b | Losoncinegyed 55 8 3 26 8 b
Orczynegyed 62 9 4 8 17 b | Ganznegyed 62 14 5 10 9 i | Tisztviselőtelep 68 16 3 9 4 v | Századosnegyed 25 42 10 13 10 i | Kerepesdűlő 48 14 8 12 18 i
Belső-Ferencváros 84 5 2 4 5 b | Középső-Ferencváros 52 8 3 7 30 b | Külső-Ferencváros 18 22 16 26 18 i | József Attila-lakótelep 0 0 25 73 2 e
Újlipótváros 12 72 3 6 7 b | Angyalföld 12 20 17 25 26 i | Vizafogó 6 12 8 40 34 e | Népsziget 20 30 10 30 10 h
Vár 82 6 3 4 5 b | Víziváros 46 26 7 10 11 b | Krisztinaváros 38 39 6 8 9 b | Tabán 62 18 4 6 10 b | Naphegy 10 60 5 12 13 v
Országút 34 44 6 8 8 b | Felhévíz 32 38 8 12 10 b | Rózsadomb 9 38 5 26 22 v | Németvölgy 8 45 9 22 16 v
Szentimreváros 27 53 7 6 7 b | Gellérthegy 5 46 6 22 21 v | Lágymányos 12 34 22 18 14 b | Kelenföld 6 22 9 42 21 e | Nádorkert 5 10 10 20 55 i | Infopark 0 0 0 5 95 i
Újlak 30 15 8 22 25 b | Óbuda 10 8 8 60 14 e | Óbudai-sziget 40 15 5 20 20 i | Aquincum 22 20 10 24 24 i | Kaszásdűlő 8 18 10 40 24 h
Törökőr 22 31 10 20 17 b | Istvánmező 46 25 9 12 8 b | Herminamező 32 28 7 18 15 v | Kiszugló 24 40 10 13 13 b | Alsórákos 8 34 13 23 22 h
Nagyzugló 8 30 10 32 20 e | Rákosfalva 3 18 7 56 16 e | Városliget 70 10 2 8 10 v | Népliget 30 20 10 25 15 h
Óhegy 20 18 14 28 20 h | Ligettelek 30 18 12 24 16 i | Laposdűlő 20 26 18 20 16 i | Gyárdűlő 20 18 18 28 16 i | Téglagyárdűlő 12 24 14 28 22 h
Kúttó 10 12 14 34 30 i | Újhegy 4 14 10 52 20 e | Keresztúridűlő 5 10 12 48 25 i | Felsőrákos 8 22 14 32 24 h | Kőbánya-Kertváros 4 30 16 28 22 h
Albertfalva 6 34 14 28 18 h | Kelenvölgy 3 36 16 25 20 h | Őrmező 2 10 6 62 20 e | Gazdagrét 0 2 2 82 14 e | Kőérberek 1 5 4 25 65 h | Péterhegy 1 10 7 36 46 h
Kamaraerdő 10 20 10 40 20 h | Örsöd 1 10 6 38 45 h | Dobogó 0 10 10 40 40 i | Hosszúrét 0 6 4 30 60 h | Madárhegy 0 2 2 14 82 e | Spanyolrét 0 3 3 24 70 h
Pösingermajor 1 14 6 40 39 h | Sasad 2 16 4 36 42 v | Sashegy 3 32 5 30 30 v | Farkasrét 2 26 5 34 33 v | Farkasvölgy 1 16 6 38 39 h
Orbánhegy 4 30 5 31 30 v | Kissvábhegy 5 32 5 30 28 v | Istenhegy 6 26 4 33 31 v | Mártonhegy 5 26 4 34 31 v | Magasút 2 24 6 38 30 h | Széchenyihegy 8 30 5 32 25 v
Svábhegy 16 26 4 29 25 v | Kútvölgy 5 27 4 34 30 v | Virányos 6 28 4 33 29 v | Zugliget 22 26 4 25 23 v | Budakeszierdő 14 26 12 30 18 h | Csillebérc 1 14 8 45 32 h
Jánoshegy 30 24 6 24 16 h | Törökvész 2 24 4 36 34 v | Pasarét 5 50 4 20 21 v | Vérhalom 3 30 4 32 31 v | Szemlőhegy 3 28 4 33 32 v | Zöldmál 4 32 5 30 29 v
Rézmál 5 37 4 27 27 v | Csatárka 0 10 3 44 43 v | Kurucles 3 31 4 32 30 v | Szépilona 4 33 4 30 29 v | Nyék 5 26 4 30 35 v | Hűvösvölgy 14 28 6 28 24 v
Lipótmező 20 24 5 26 25 v | Hárshegy 18 26 6 30 20 h | Pálvölgy 2 18 5 36 39 v | Szépvölgy 2 14 6 40 38 h | Hármashatárhegy 2 24 14 40 20 h
Óbuda hegyvidéke 2 14 6 37 41 v | Csúcshegy 1 10 8 50 31 h | Aranyhegy-Ürömhegy-Péterhegy 0 8 6 40 46 h | Solymárvölgy 1 8 8 48 35 h
Mocsárosdűlő 2 20 10 40 28 h | Rómaifürdő 5 24 8 30 33 h | Csillaghegy 6 34 10 27 23 h | Békásmegyer 5 18 8 45 24 h | Harsánylejtő 0 0 0 3 97 h
Máriaremete 4 32 10 28 26 h | Budaliget 2 30 12 30 26 h | Széphalom 1 26 12 32 29 h | Remetekertváros 2 34 12 28 24 h | Hársakalja 3 30 10 29 28 h
Pesthidegkút-Ófalu 14 26 10 27 23 h | Erzsébetliget 1 28 12 31 28 h | Erzsébettelek 2 30 12 30 26 h | Adyliget 1 30 14 30 25 h | Petneházyrét 2 14 8 36 40 h
Gercse 4 14 10 40 32 h | Kővár 2 20 10 38 30 h
"""

QUARTERS = {}
for line in _Q.strip().replace("\n", "|").split("|"):
    *name, e, m, s, l, n, kind = line.split()
    QUARTERS[" ".join(name)] = (tuple(int(x) for x in (e, m, s, l, n)), kind)
DEFAULT = ((8, 26, 12, 31, 23), "h")          # quarters outside the core

# Quarters where low houses without a year in the closed street front are from the 18th or early 19th century, and the storeys below which this holds.  In Pest such houses are not in the list:
# on photographs 23 of 27 are classicist or early eclectic.
OLD_LOW = {"Vár": 3.7, "Óbuda": 2.8, "Víziváros": 2.6, "Tabán": 2.6, "Újlak": 2.6, "Krisztinaváros": 2.6, "Pesthidegkút-Ófalu": 2.6, "Békásmegyer": 2.6}
# Here this holds whatever period the surroundings suggest: 67 of 74 on photographs.  In the other quarters only where the house is taken for one from before 1920; too few of them have been seen.
OLD_LOW_ALWAYS = {"Vár", "Óbuda"}

# Quarters of closed blocks that have streets of villas too: outer Andrássy út, Benczúr utca, Városligeti fasor.
VILLA_BLOCKS = {"Terézváros"}

# Factories in these quarters are often brick buildings from before 1945.
OLD_INDUSTRY = {"Ganznegyed", "Ligettelek", "Óhegy", "Gyárdűlő", "Középső-Ferencváros", "Külső-Ferencváros", "Angyalföld", "Kerepesdűlő", "Aquincum", "Laposdűlő",
                "Óbudai-sziget", "Istvánmező", "Kelenföld", "Tisztviselőtelep", "Századosnegyed", "Téglagyárdűlő"}

# name, style, first year, last year, east, north, radius
ESTATES = [
    # III
    ("Óbuda-Városközpont", "panel", 1968, 1984, -150, 5000, 650), ("Óbuda-Városközpont, north", "panel", 1968, 1984, -60, 5550, 420),
    ("Lajos utca", "panel", 1968, 1984, 230, 4150, 420), ("Békásmegyer", "panel", 1971, 1983, 1330, 11130, 1050), ("Kaszásdűlő", "panel", 1981, 1990, 200, 6420, 480),
    ("Pók utca", "panel", 1984, 1989, 1150, 7800, 480), ("Óbudai kísérleti lakótelep", "slab60", 1958, 1964, -548, 4992, 230),
    ("Hévízi út", "slab60", 1954, 1972, -330, 5800, 380), ("Gyógyszergyár utca", "panel", 1988, 1989, -995, 6757, 220),
    ("Folyóka utca", "panel", 1971, 1975, -708, 3729, 160), ("Toboz utca", "panel", 1973, 1982, -1159, 4121, 230), ("Palicsi utca", "slab60", 1968, 1970, 1032, 8263, 180),
    # II, XII
    ("Zöldlomb utca", "panel", 1976, 1980, -2052, 3519, 300), ("Őzgida utca", "panel", 1977, 1983, -1972, 3059, 280), ("Csatárka", "panel", 1972, 1989, -2620, 3560, 330),
    ("Kelemen László utca", "slab60", 1961, 1970, -3637, 2787, 180), ("Thomán István utca", "panel", 1971, 1980, -3064, -206, 260),
    ("Böszörményi út", "slab60", 1961, 1965, -1500, -450, 190), ("Nárcisz utca", "slab60", 1961, 1970, -2325, -392, 160), ("Abos utca", "panel", 1971, 1975, -2137, 200, 150),
    ("Fülemile út", "panel", 1976, 1984, -4811, 48, 260),
    # VIII, IX
    ("Szigony utca", "panel", 1968, 1980, 3000, -1330, 360), ("Százados út", "panel", 1989, 1991, 5056, -480, 230),
    ("József Attila-lakótelep", "slab60", 1957, 1967, 5626, -3650, 850), ("Vágóhíd utca", "slab60", 1966, 1970, 3300, -2750, 330),
    ("Mihálkovics utca", "panel", 1977, 1981, 3447, -2132, 170), ("Telepy utca", "slab60", 1963, 1987, 3213, -2178, 200), ("Aszódi út", "socreal", 1948, 1955, 4495, -3738, 230),
    # X
    ("Gyakorló utca", "panel", 1975, 1986, 7850, 480, 520), ("Kőbánya-Városközpont", "panel", 1976, 1980, 6950, -1300, 620), ("Harmat utca", "slab60", 1964, 1975, 8250, -2500, 330),
    ("Óhegy", "panel", 1970, 1990, 8550, -2850, 560), ("Újhegy", "panel", 1971, 1978, 9250, -3230, 680), ("Hungária körút", "slab60", 1961, 1985, 5295, -665, 330),
    ("Gyárdűlő", "slab60", 1955, 1986, 6050, -2650, 420), ("Pongrác út", "modern30", 1939, 1941, 5990, -880, 230),
    # XI
    ("Kelenföld-Városközpont", "panel", 1965, 1983, -500, -3650, 780), ("Kelenföld, Fehérvári út", "panel", 1965, 1983, 200, -3800, 420),
    ("Fehérvári út, south", "panel", 1974, 1979, -350, -4950, 520), ("Albertfalva", "panel", 1973, 1978, -450, -5750, 600),
    ("Lágymányos", "socreal", 1954, 1960, 1000, -2350, 380), ("Gazdagrét", "panel", 1983, 1989, -3130, -3130, 700), ("Őrmező", "panel", 1972, 1984, -1880, -4060, 520),
    ("Dayka Gábor utca", "panel", 1976, 1980, -2000, -2350, 380), ("Allende park", "panel", 1970, 1974, -649, -4813, 240), ("Hengermalom út", "slab60", 1963, 1983, 650, -4000, 400),
    ("Mohai köz", "panel", 1966, 1970, -93, -3247, 160), ("Nagyszeben út", "slab60", 1965, 1980, -2389, -3519, 200), ("Rahó utca", "slab60", 1961, 1975, -1727, -3040, 200),
    ("Muskétás utca", "slab60", 1975, 1985, -4084, -5808, 260),
    # XIII
    ("Kárpát utca", "panel", 1976, 1983, 1180, 2900, 420), ("Vizafogó", "panel", 1981, 1989, 1600, 3850, 520), ("Dagály utca", "slab60", 1961, 1970, 1857, 4386, 330),
    ("Fiastyúk utca", "socreal", 1951, 1960, 2979, 5048, 420), ("Gyöngyösi utca", "panel", 1977, 1986, 3270, 5560, 560), ("Tatai út", "panel", 1986, 1991, 3700, 5650, 330),
    ("Országbíró utca", "panel", 1979, 1985, 2783, 3770, 330), ("Csángó utca", "panel", 1972, 1974, 2135, 2990, 220), ("Gidófalvy utca", "panel", 1976, 1977, 2334, 3310, 200),
    ("Dunyov István utca", "panel", 1982, 1989, 2045, 3473, 230), ("Gogol utca", "slab60", 1961, 1980, 1244, 2526, 140),
    # XIV
    ("Kacsóh Pongrác út", "slab60", 1963, 1975, 4700, 3950, 560), ("Csáktornya park", "panel", 1966, 1970, 5031, 4294, 200), ("Nagy Lajos király útja", "panel", 1971, 1983, 6560, 1460, 480),
    ("Füredi utca", "panel", 1967, 1978, 7850, 1350, 700), ("Kerepesi út", "socreal", 1953, 1961, 6950, 330, 380), ("Pillangó utca", "slab60", 1962, 1970, 5757, 700, 330),
    ("Mogyoródi út", "slab60", 1966, 1970, 6250, 1950, 330), ("Mogyoródi-Jerney", "panel", 1986, 1990, 6517, 2044, 230), ("Egressy út", "slab60", 1961, 1975, 6065, 1749, 230),
    ("Kassai utca", "slab60", 1961, 1975, 4846, 3358, 230), ("Paskál köz", "slab60", 1961, 1975, 6622, 2405, 130), ("Laky Adolf utca", "slab60", 1956, 1975, 4414, 2338, 200),
    ("Huszt utca", "slab60", 1965, 1980, 5987, 3542, 220), ("Örs vezér tere", "panel", 1970, 1978, 7763, 897, 330), ("Álmos vezér park", "panel", 1984, 1984, 7451, 1238, 150),
]
