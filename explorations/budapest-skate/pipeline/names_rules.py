"""What hangs in front of which kind of shop: form, typeface, colours, words.  Used by pack_names.py; see docs/sources/street.md, section "Lettering".

Shares and colours are estimates from photographs of Budapest streets (quiet, dark or pale boards; few loud ones).  Colours of well-known chains are the ones by which one knows
them in the street; their names stand in a typeface of ours, there are no logos.
"""

# Forms; the numbers are read by web/src/world/names_text.js
PANEL, LIGHTBOX, LETTERS, WOOD, AWNING, VALANCE, BLADE, CROSS, PLATE, STREET, NUMBER, STOP, OVAL = range(13)
FORM_OF = {"panel": PANEL, "lightbox": LIGHTBOX, "letters": LETTERS, "wood": WOOD, "plate": PLATE, "oval": OVAL, "valance": VALANCE}      # as places_own.json calls them; oval: an enamelled sheet flat on the wall, the name in a slight arch, two smaller lines below
FACES = ["plain", "narrow", "serif", "script", "heavy", "plate", "deco", "icon"]
PLAIN, NARROW, SERIF, SCRIPT, HEAVY, PLATE_FACE, DECO, ICON = range(8)
CAPS, HANGING, DARK = 1, 2, 4                                              # flags: capital letters; the board is fixed to a lamp or a post and not to a wall; single letters take the darker of the two colours

# (ground, letters, edge or second colour)
COLOURS = {
    "night": ("#23262a", "#e9e6df", "#3a3e42"), "coal": ("#2f2b28", "#d8c79a", "#4a4037"), "iron": ("#3a3d3f", "#f1efe9", "#55595b"), "white": ("#e4e1d9", "#2a2c2f", "#a9aba9"),
    "pale": ("#ddd8cc", "#5a3b2a", "#8c7a63"), "bottle": ("#2c4335", "#e3d9b8", "#1f3026"), "leaf": ("#3f6847", "#eeeadd", "#2f4f36"), "wine": ("#5a2530", "#e6d6b4", "#3f1a22"),
    "red": ("#96332c", "#f0ece2", "#6f2621"), "blue": ("#27425f", "#ecebe5", "#1b2f45"), "sky": ("#4f7a9c", "#f2f1ec", "#365a77"), "yellow": ("#d2ab3e", "#26262a", "#8f7426"),
    "brown": ("#463225", "#e8dcbf", "#2f2119"), "oak": ("#7a5a3a", "#f0e6cc", "#523b25"), "orange": ("#bd6a34", "#f4efe4", "#8a4b22"), "teal": ("#3a6769", "#ecebe2", "#28494b"),
    "pink": ("#c79aa2", "#4c2c33", "#96666f"), "cream": ("#e6dbbe", "#6a2f27", "#a58f63"), "grey": ("#8d8f8c", "#23262a", "#6b6d6b"), "cream_green": ("#e2dcc6", "#2c4a38", "#7d8a6e"),
    "white_red": ("#e6e3dc", "#9c2f2a", "#b9bbb8"), "white_blue": ("#e4e4e0", "#29507d", "#aeb2b5"), "white_green": ("#e4e5de", "#2f6b46", "#aab3a8"), "violet": ("#5a4a72", "#ecebe5", "#3f3352"),
    "steel": ("#b9bcbb", "#2b2e31", "#8d9190"), "brass": ("#b0955a", "#1a1610", "#7d6838"), "black": ("#1c1d1f", "#cfd1cf", "#3b3d3f"), "gold": ("#24211d", "#c9a75c", "#57492f"),
    "tobacco": ("#4a3227", "#ece6d8", "#35231b"), "enamel_white": ("#e9e8e2", "#191a1c", "#e9e8e2"), "enamel_ivory": ("#e2d6b4", "#33231a", "#3a2a20"), "enamel_blue": ("#2a3f6b", "#e6e7e2", "#dfe1de"),
    "enamel_line": ("#e6e5df", "#1c1d20", "#1c1d20"), "navy": ("#1d2b4a", "#eceded", "#1d2b4a"), "stop_white": ("#e8e8e4", "#1c1d20", "#e8e8e4"), "castle": ("#dccda6", "#2c1f16", "#3a2719"),
    "rent": ("#dcae35", "#8c2620", "#a17e22"), "bank_green": ("#3b6b45", "#f0f0ea", "#2b5033"), "bank_red": ("#e6e4de", "#a3282c", "#b5b7b5"), "bank_yellow": ("#dcc53e", "#1f2022", "#a8962c"),
    "market_blue": ("#28447a", "#e5c63f", "#1d325a"), "market_red": ("#a02d2c", "#f1eee7", "#74211f"), "market_green": ("#e5e5de", "#2d7044", "#b3b8b0"), "burger": ("#3f3a35", "#d9a63a", "#2b2724"),
    "coffee_green": ("#28493b", "#edeae0", "#1b3329"), "post": ("#2f5d3f", "#e6d06a", "#234630"), "parlour": ("#6d4a5d", "#f0e8e4", "#4d3341"), "iron_frame": ("#dde2e1", "#1f2928", "#1d2021"), "on_dark_cloth": ("#2b3036", "#e6dfcd", "#2b3036"), "on_pale_cloth": ("#d9d2c0", "#3a2c26", "#d9d2c0"),
    "tomato": ("#c33a2b", "#f6f1e6", "#ead2c2"), "carved": ("#dedbd4", "#a39e93", "#8f8a7f"),                          # carved: grey letters of stone on a pale wall (Urania)
    "bluish_metal": ("#1c1d1f", "#9fb6c2", "#3b3d3f"),
    "mint": ("#23262a", "#55e0ae", "#23262a"),
}
ON_CLOTH = ("on_dark_cloth", "on_dark_cloth", "on_pale_cloth", "on_dark_cloth")        # letters on the awnings of the houses, in the order of AWNINGS in web/src/world/facade/surfaces.js: red, green, sand, dark grey
NUMBER_OF = {n: i for i, n in enumerate(COLOURS)}

# Kinds of docs/sources/objects.md -> (word on the shop, forms, typefaces, colours, share with a small sign at right angles, icon on it, share with an awning)
_shop = ((PANEL, 5), (LIGHTBOX, 4), (LETTERS, 3))
_old = ((WOOD, 4), (PANEL, 3), (LETTERS, 3))
_plate = ((PLATE, 1),)
_quiet = ("night", "coal", "iron", "white", "bottle", "wine", "blue", "grey", "cream", "steel", "gold", "black")
KINDS = {
    "supermarket": ("ÉLELMISZER", ((LIGHTBOX, 5), (PANEL, 2)), (PLAIN, HEAVY), ("white_green", "leaf", "red", "white_red", "blue"), 0.2, None, 0),
    "mall": ("ÜZLETHÁZ", ((LETTERS, 1),), (PLAIN, HEAVY), ("white", "steel", "night"), 0, None, 0),
    "convenience": ("ÉLELMISZER", ((LIGHTBOX, 4), (PANEL, 4)), (PLAIN, HEAVY, NARROW), ("white_green", "leaf", "yellow", "white_red", "red", "blue"), 0.15, None, 0.15),
    "bakery": ("PÉKSÉG", ((PANEL, 4), (LIGHTBOX, 2), (LETTERS, 3), (WOOD, 1)), (SCRIPT, SERIF, PLAIN), ("brown", "cream", "oak", "coal", "orange", "pale"), 0.3, "croissant", 0.3),
    "pastry": ("CUKRÁSZDA", ((PANEL, 3), (LETTERS, 3), (WOOD, 3)), (SCRIPT, SERIF, DECO), ("cream", "pink", "brown", "pale", "wine", "parlour"), 0.35, "cake", 0.45),
    "butcher": ("HÚS – HENTESÁRU", ((PANEL, 4), (LIGHTBOX, 3)), (PLAIN, HEAVY, NARROW), ("red", "white_red", "market_red", "white"), 0.1, None, 0.2),
    "greengrocer": ("ZÖLDSÉG – GYÜMÖLCS", ((PANEL, 5), (LIGHTBOX, 2), (WOOD, 1)), (PLAIN, HEAVY, SCRIPT), ("leaf", "white_green", "cream_green", "yellow", "bottle"), 0.05, None, 0.6),
    "wine": ("BORSZAKÜZLET", _old, (SERIF, NARROW, SCRIPT), ("wine", "coal", "gold", "pale", "night"), 0.35, "wine", 0.1),
    "tobacco": ("NEMZETI DOHÁNYBOLT", ((PANEL, 5), (LIGHTBOX, 2)), (PLAIN,), ("tobacco",), 0.6, None, 0),
    "florist": ("VIRÁG", ((PANEL, 4), (LETTERS, 2), (WOOD, 2)), (SCRIPT, SERIF, PLAIN), ("bottle", "leaf", "cream_green", "pink", "white_green"), 0.25, "tulip", 0.3),
    "clothes": ("DIVATÁRU", ((LETTERS, 5), (PANEL, 4), (LIGHTBOX, 2)), (PLAIN, SERIF, NARROW, DECO), _quiet, 0.12, None, 0.1),
    "shoes": ("CIPŐ", ((LETTERS, 3), (PANEL, 4), (LIGHTBOX, 2)), (PLAIN, NARROW, SERIF), _quiet, 0.25, "shoe", 0.05),
    "jewelry": ("ÉKSZER – ÓRA", ((PANEL, 3), (WOOD, 2), (LETTERS, 4)), (SERIF, PLAIN, DECO), ("gold", "coal", "night", "wine", "white", "bottle"), 0.25, "ring", 0.1),
    "books": ("KÖNYVESBOLT", ((PANEL, 4), (WOOD, 3), (LETTERS, 3)), (SERIF, PLAIN, NARROW), ("bottle", "wine", "coal", "red", "white", "blue"), 0.3, "book", 0.12),
    "gift": ("AJÁNDÉK", _shop, (SCRIPT, PLAIN, SERIF), ("cream", "red", "blue", "teal", "white", "violet"), 0.2, None, 0.15),
    "antiques": ("RÉGISÉG", ((WOOD, 6), (PANEL, 2), (LETTERS, 2)), (SERIF, DECO, SCRIPT), ("coal", "gold", "bottle", "brown", "wine", "cream"), 0.3, "key", 0.15),
    "optician": ("OPTIKA", ((LIGHTBOX, 4), (LETTERS, 3), (PANEL, 2)), (PLAIN, HEAVY), ("white_blue", "blue", "white", "night", "sky"), 0.7, "glasses", 0),
    "drugstore": ("ILLATSZER", ((LIGHTBOX, 4), (PANEL, 3)), (PLAIN, HEAVY), ("white_blue", "white_red", "pink", "blue"), 0.15, None, 0),
    "pharmacy": ("GYÓGYSZERTÁR", ((LETTERS, 4), (LIGHTBOX, 3), (WOOD, 1), (PANEL, 2)), (PLAIN, SERIF, HEAVY), ("white_green", "bank_green", "bottle", "cream_green"), 1.0, "cross", 0),
    "medical_supply": ("GYÓGYÁSZATI BOLT", ((LIGHTBOX, 3), (PANEL, 3)), (PLAIN,), ("white_blue", "white_green", "sky"), 0.1, None, 0),
    "hairdresser": ("FODRÁSZAT", ((PANEL, 5), (LETTERS, 3), (LIGHTBOX, 2)), (PLAIN, NARROW, SCRIPT, SERIF), _quiet, 0.3, "scissors", 0.08),
    "beauty": ("KOZMETIKA", ((PANEL, 4), (LETTERS, 3), (LIGHTBOX, 2)), (SERIF, SCRIPT, PLAIN), ("white", "pink", "parlour", "night", "pale", "violet", "gold"), 0.15, "flower", 0.05),
    "electronics": ("MŰSZAKI ÁRU", _shop, (PLAIN, HEAVY, NARROW), ("white_blue", "blue", "red", "white", "night", "orange", "yellow"), 0.1, None, 0),
    "furniture": ("LAKBERENDEZÉS", _shop, (PLAIN, SERIF, NARROW), _quiet, 0.05, None, 0.05),
    "hardware": ("VAS – MŰSZAKI", ((PANEL, 6), (LIGHTBOX, 2)), (HEAVY, PLAIN, NARROW), ("yellow", "red", "blue", "white", "grey", "orange"), 0.05, None, 0.05),
    "bicycle": ("KERÉKPÁR", _shop, (PLAIN, HEAVY, NARROW), ("night", "yellow", "teal", "red", "white"), 0.4, "bicycle", 0),
    "car": ("AUTÓSZALON", ((LETTERS, 3), (LIGHTBOX, 3)), (PLAIN, HEAVY), ("steel", "night", "blue", "white"), 0, None, 0),
    "car_service": ("AUTÓSZERVIZ", ((PANEL, 6), (LIGHTBOX, 2)), (HEAVY, PLAIN, NARROW), ("yellow", "blue", "white_red", "white", "red"), 0, None, 0),
    "sports": ("SPORT", _shop, (HEAVY, PLAIN, NARROW), ("night", "red", "blue", "white", "orange"), 0.1, None, 0),
    "toys": ("JÁTÉK", _shop, (HEAVY, SCRIPT, PLAIN), ("yellow", "red", "sky", "teal", "orange"), 0.1, None, 0.2),
    "pet": ("ÁLLATELEDEL", _shop, (PLAIN, HEAVY), ("leaf", "yellow", "white_green", "sky", "orange"), 0.25, "paw", 0.05),
    "stationery": ("PAPÍR – ÍRÓSZER", ((PANEL, 5), (LIGHTBOX, 3), (WOOD, 1)), (PLAIN, NARROW, SERIF), ("blue", "white_blue", "red", "yellow", "white"), 0.05, None, 0.1),
    "variety": ("VEGYESKERESKEDÉS", ((PANEL, 6), (LIGHTBOX, 3)), (HEAVY, PLAIN, NARROW), ("yellow", "white_red", "red", "white", "leaf"), 0.05, None, 0.2),
    "lottery": ("LOTTÓZÓ", ((LIGHTBOX, 5), (PANEL, 4)), (HEAVY, PLAIN), ("white_green", "leaf", "yellow"), 0.5, "clover", 0),
    "travel": ("UTAZÁSI IRODA", _shop, (PLAIN, NARROW), ("blue", "white_blue", "sky", "yellow", "white"), 0.1, None, 0.05),
    "pawnbroker": ("ZÁLOGHÁZ", ((LIGHTBOX, 4), (PANEL, 4)), (HEAVY, PLAIN), ("yellow", "blue", "red", "gold"), 0.4, "ring", 0),
    "laundry": ("TISZTÍTÓ – MOSODA", ((PANEL, 4), (LIGHTBOX, 4)), (PLAIN, NARROW), ("white_blue", "sky", "blue", "white"), 0.1, None, 0),
    "repair": ("JAVÍTÁS", ((PANEL, 6), (LIGHTBOX, 2), (WOOD, 1)), (PLAIN, NARROW, HEAVY), ("white", "yellow", "blue", "grey", "cream"), 0.15, "key", 0.05),
    "funeral": ("TEMETKEZÉS", ((PANEL, 3), (LETTERS, 2)), (SERIF,), ("night", "violet", "white", "coal"), 0, None, 0),
    "restaurant": ("ÉTTEREM", ((LETTERS, 4), (WOOD, 3), (PANEL, 4), (LIGHTBOX, 1)), (SERIF, SCRIPT, PLAIN, NARROW, DECO), ("coal", "bottle", "wine", "night", "cream", "brown", "gold", "red", "pale", "teal"), 0.35, "fork", 0.35),
    "cafe": ("KÁVÉZÓ", ((LETTERS, 4), (WOOD, 3), (PANEL, 4)), (SCRIPT, SERIF, PLAIN, NARROW, DECO), ("brown", "coal", "cream", "bottle", "night", "pale", "teal", "oak"), 0.4, "cup", 0.4),
    "fast_food": ("BÜFÉ", ((LIGHTBOX, 6), (PANEL, 4)), (HEAVY, PLAIN, NARROW, SCRIPT), ("red", "yellow", "orange", "white_red", "night", "burger", "leaf"), 0.25, "pizza", 0.2),
    "pub": ("SÖRÖZŐ", ((WOOD, 4), (PANEL, 4), (LIGHTBOX, 2)), (SERIF, NARROW, HEAVY, SCRIPT), ("bottle", "brown", "coal", "wine", "yellow", "oak"), 0.45, "beer", 0.2),
    "bar": ("BÁR", ((LETTERS, 5), (PANEL, 4)), (NARROW, DECO, PLAIN, SCRIPT), ("night", "black", "coal", "wine", "teal", "violet"), 0.35, "wine", 0.1),
    "bank": ("BANK", ((LIGHTBOX, 5), (LETTERS, 3)), (PLAIN, HEAVY), ("blue", "white_blue", "white_red", "white_green", "steel"), 0.5, None, 0),
    "exchange": ("PÉNZVÁLTÓ – CHANGE", ((LIGHTBOX, 6), (PANEL, 3)), (HEAVY, PLAIN), ("yellow", "blue", "red", "white_blue"), 0.6, None, 0),
    "post_office": ("POSTA", ((LETTERS, 2), (LIGHTBOX, 3)), (PLAIN,), ("post",), 0.3, None, 0),
    "theatre": ("SZÍNHÁZ", ((LETTERS, 1),), (DECO, SERIF, PLAIN), ("gold", "white", "wine", "night"), 0.5, "masks", 0),
    "cinema": ("MOZI", ((LETTERS, 1),), (DECO, HEAVY, PLAIN), ("red", "night", "white"), 0.5, None, 0),
    "museum": ("MÚZEUM", ((LETTERS, 1),), (SERIF, PLAIN), ("steel", "white", "night"), 0, None, 0),
    "library": ("KÖNYVTÁR", ((LETTERS, 2), (PLATE, 2)), (PLAIN, SERIF), ("steel", "white", "night", "blue"), 0, None, 0),
    "arts_centre": ("GALÉRIA", ((LETTERS, 3), (PANEL, 2)), (PLAIN, NARROW, SERIF), ("white", "night", "steel", "red"), 0.15, None, 0),
    "hotel": ("HOTEL", ((LETTERS, 4), (PANEL, 1)), (SERIF, PLAIN, DECO, NARROW), ("gold", "white", "night", "steel", "wine"), 0.45, None, 0.2),
    "hostel": ("HOSTEL", ((PANEL, 2), (PLATE, 2)), (PLAIN, HEAVY, NARROW), ("yellow", "teal", "night", "orange", "red"), 0.4, None, 0),
    "school": ("ISKOLA", _plate, (PLAIN, SERIF), ("enamel_line", "brass", "steel"), 0, None, 0),
    "kindergarten": ("ÓVODA", _plate, (PLAIN, SCRIPT), ("enamel_line", "yellow", "sky"), 0, None, 0),
    "university": ("EGYETEM", _plate, (SERIF, PLAIN), ("brass", "steel", "enamel_line"), 0, None, 0),
    "hospital": ("KÓRHÁZ", ((LETTERS, 1), (PLATE, 1)), (PLAIN,), ("white_blue", "blue", "steel"), 0, None, 0),
    "doctor": ("ORVOSI RENDELŐ", _plate, (PLAIN, SERIF), ("enamel_line", "steel", "white_blue"), 0, None, 0),
    "dentist": ("FOGORVOS", ((PLATE, 3), (LIGHTBOX, 1)), (PLAIN,), ("white_blue", "sky", "enamel_line", "steel"), 0.3, "tooth", 0),
    "government": ("HIVATAL", _plate, (PLAIN, SERIF), ("enamel_line", "brass", "steel"), 0, None, 0),
    "police": ("RENDŐRSÉG", ((LETTERS, 1), (LIGHTBOX, 1)), (PLAIN,), ("blue", "white_blue"), 0, None, 0),
    "embassy": ("NAGYKÖVETSÉG", _plate, (SERIF,), ("brass", "steel"), 0, None, 0),
    "church": ("", (), (), (), 0, None, 0),
    "social": ("SZOCIÁLIS SZOLGÁLAT", _plate, (PLAIN,), ("enamel_line", "white_green"), 0, None, 0),
    "gym": ("FITNESS", _shop, (HEAVY, NARROW, PLAIN), ("night", "red", "yellow", "orange", "black"), 0.15, None, 0),
    "bath": ("GYÓGYFÜRDŐ", ((LETTERS, 1),), (SERIF, DECO), ("gold", "white", "blue"), 0, None, 0),
    "office": ("IRODA", ((PANEL, 3), (LETTERS, 2), (PLATE, 3)), (PLAIN, NARROW, SERIF), ("white", "steel", "blue", "white_blue", "night", "grey", "white_green"), 0.05, None, 0),
    "vacant": ("KIADÓ", ((PANEL, 1),), (HEAVY, PLAIN), ("rent", "white_red"), 0, None, 0),
    "other_shop": ("ÜZLET", _shop, (PLAIN, NARROW, SERIF, HEAVY), _quiet, 0.1, None, 0.05),
    "escape": ("SZABADULÓSZOBA", _shop, (HEAVY, NARROW, PLAIN), ("night", "black", "red", "iron"), 0.15, None, 0),
    "coffee_tea": ("KÁVÉ – TEA", _shop, (SERIF, PLAIN, DECO), ("brown", "coal", "bottle", "cream", "night", "gold"), 0.35, "cup", 0.15),
    "fabric": ("MÉTERÁRU – RÖVIDÁRU", _shop, (PLAIN, SERIF, NARROW), ("white", "cream", "wine", "blue", "bottle", "pale"), 0.1, None, 0.1),
    "china": ("PORCELÁN", _shop, (SERIF, SCRIPT, DECO), ("white", "white_blue", "cream", "blue", "gold", "night"), 0.2, None, 0.1),
    "sweets": ("ÉDESSÉGBOLT", _shop, (SCRIPT, SERIF, DECO), ("cream", "pink", "brown", "wine", "night", "gold"), 0.3, "cake", 0.2),
}

# Shop windows of the houses to which the map has no shop: words without a name, with the kind whose look they take, and shares; "": an empty board
UNMAPPED = ((("", "vacant"), 16), (("KIADÓ", "vacant"), 6), (("FODRÁSZAT", "hairdresser"), 5), (("BORBÉLY", "hairdresser"), 2), (("ÉLELMISZER", "convenience"), 5), (("VEGYESBOLT", "convenience"), 2), (("CIPŐJAVÍTÁS", "repair"), 3), (("KULCSMÁSOLÁS", "repair"), 3),
            (("RUHAJAVÍTÁS", "laundry"), 3), (("MŰKÖRÖM", "beauty"), 3), (("MASSZÁZS", "beauty"), 2), (("SZOLÁRIUM", "beauty"), 1), (("VIRÁG", "florist"), 3), (("AJÁNDÉK", "gift"), 3), (("HASZNÁLT RUHA", "clothes"), 3), (("INGATLANIRODA", "office"), 3),
            (("KÖNYVELÉS", "office"), 2), (("NYELVISKOLA", "office"), 1), (("FÉNYMÁSOLÁS", "stationery"), 2), (("NYOMTATVÁNY", "stationery"), 1), (("VARRODA", "laundry"), 2), (("TISZTÍTÓ", "laundry"), 1), (("RÉGISÉG", "antiques"), 2), (("KÉPKERETEZÉS", "antiques"), 2),
            (("BÚTOR", "furniture"), 2), (("LÁMPA", "furniture"), 2), (("PAPLAN – PÁRNA", "furniture"), 1), (("KONYHABÚTOR", "furniture"), 1), (("ÓRÁS – ÉKSZERÉSZ", "jewelry"), 2), (("BORKERESKEDÉS", "wine"), 2), (("PÉKSÉG", "bakery"), 2), (("DIVATÁRU", "clothes"), 2),
            (("MÉTERÁRU", "clothes"), 2), (("RÖVIDÁRU", "clothes"), 2), (("FEHÉRNEMŰ", "clothes"), 1), (("BIZOMÁNYI", "antiques"), 1), (("ZÖLDSÉG – GYÜMÖLCS", "greengrocer"), 3), (("HÚSBOLT", "butcher"), 1), (("ÉTKEZDE", "fast_food"), 2), (("KÍNAI BÜFÉ", "fast_food"), 3),
            (("LÁNGOS", "fast_food"), 1), (("BOROZÓ", "pub"), 2), (("PRESSZÓ", "cafe"), 2), (("SZÁMÍTÓGÉP – SZERVIZ", "electronics"), 2), (("MOBILTELEFON – JAVÍTÁS", "electronics"), 2), (("VILLAMOSSÁG", "hardware"), 1), (("FESTÉK – TAPÉTA", "hardware"), 2),
            (("CSAVAR – VASALAT", "hardware"), 1), (("ÜVEGEZÉS", "repair"), 2), (("HÁZTARTÁSI BOLT", "variety"), 2), (("HORGÁSZBOLT", "sports"), 1), (("ÁLLATELEDEL", "pet"), 1), (("GYEREKRUHA", "toys"), 1), (("MATRICA – FELIRAT", "stationery"), 1))
# The same in the quarters full of visitors
VISITORS = ((("", "vacant"), 10), (("AJÁNDÉK – SOUVENIR", "gift"), 5), (("NÉPMŰVÉSZET – FOLK ART", "gift"), 4), (("ÉKSZER", "jewelry"), 4), (("DIVATÁRU", "clothes"), 4), (("BŐRÁRU", "shoes"), 3), (("CIPŐ", "shoes"), 3), (("GALÉRIA", "arts_centre"), 4), (("ANTIKVITÁS", "antiques"), 4),
            (("KÁVÉZÓ", "cafe"), 4), (("CUKRÁSZDA", "pastry"), 3), (("FAGYLALT", "pastry"), 3), (("PORCELÁN", "china"), 3), (("KÉZIMUNKA", "gift"), 2), (("BORSZAKÜZLET", "wine"), 2), (("PAPRIKA – SZALÁMI", "variety"), 1), (("FEHÉRNEMŰ", "clothes"), 2), (("ILLATSZER", "beauty"), 2),
            (("ÓRÁS", "jewelry"), 2), (("FODRÁSZAT", "hairdresser"), 2), (("KIADÓ", "vacant"), 2), (("VIRÁG", "florist"), 2), (("KÖNYVEK", "books"), 2))
# The same in the best-known streets: nobody finds a photocopier, a solarium or a glazier there.  Only words of the two lists above; many empty boards, because a word that is not true is worse than none where people know every shop.
FINE = ((("", "vacant"), 24), (("DIVATÁRU", "clothes"), 5), (("CIPŐ", "shoes"), 4), (("BŐRÁRU", "shoes"), 3), (("FEHÉRNEMŰ", "clothes"), 2), (("ÉKSZER", "jewelry"), 4), (("ÓRÁS – ÉKSZERÉSZ", "jewelry"), 2), (("GALÉRIA", "arts_centre"), 4), (("ANTIKVITÁS", "antiques"), 3),
        (("KÁVÉZÓ", "cafe"), 5), (("CUKRÁSZDA", "pastry"), 2), (("FAGYLALT", "pastry"), 2), (("BORSZAKÜZLET", "wine"), 2), (("ILLATSZER", "beauty"), 3), (("KÖNYVEK", "books"), 3), (("VIRÁG", "florist"), 3), (("LÁMPA", "furniture"), 2), (("PORCELÁN", "china"), 2),
        (("AJÁNDÉK", "gift"), 3), (("FODRÁSZAT", "hairdresser"), 3), (("KIADÓ", "vacant"), 4))
FINE_STREETS = ("Andrássy út", "Oktogon", "Kodály körönd", "Deák Ferenc utca", "Bécsi utca", "Vörösmarty tér", "Dorottya utca", "József nádor tér", "Szervita tér", "Szent István tér", "Zrínyi utca", "Sas utca", "Október 6. utca", "Hercegprímás utca",
                "Falk Miksa utca", "Liszt Ferenc tér", "Nagymező utca", "Hajós utca", "Ráday utca", "Király utca", "Kazinczy utca", "Gozsdu udvar", "Petőfi Sándor utca", "Kossuth Lajos utca", "Szent István körút", "Teréz körút", "Pozsonyi út", "Bartók Béla út")
FINE_REACH = 26.0                                                          # metres from the middle line of such a street to a front: half of the ring road and of Andrássy út is 23 m
VISITED = ("Vár", "Belváros")                                              # names of quarters in the map
EMPTY = ("grey", "steel", "white", "coal", "iron", "pale", "brown", "bottle", "blue")

CARVED = ("Lehel Csarnok", "Vígszínház", "New York Café")                 # names that a landmark model has in letters of its own (pipeline/landmarks/): no second sign

# Beginnings of names that have colours of their own: (colour, typeface or None, form or None)
KNOWN = {
    "Nemzeti Dohánybolt": ("tobacco", PLAIN, PANEL), "Spar": ("market_red", HEAVY, LIGHTBOX), "Interspar": ("market_red", HEAVY, LIGHTBOX), "Lidl": ("market_blue", HEAVY, LIGHTBOX), "Aldi": ("blue", HEAVY, LIGHTBOX),
    "Tesco": ("white_red", HEAVY, LIGHTBOX), "Penny": ("market_red", HEAVY, LIGHTBOX), "CBA": ("market_red", HEAVY, LIGHTBOX), "Príma": ("market_green", HEAVY, LIGHTBOX), "Auchan": ("market_red", HEAVY, LIGHTBOX),
    "Reál": ("white_green", HEAVY, LIGHTBOX), "Coop": ("market_red", HEAVY, LIGHTBOX), "Roni ABC": ("white_red", HEAVY, LIGHTBOX), "Manna ABC": ("leaf", HEAVY, LIGHTBOX), "dm": ("white_blue", HEAVY, LIGHTBOX),
    "Rossmann": ("market_red", PLAIN, LIGHTBOX), "Müller": ("orange", PLAIN, LIGHTBOX), "Benu": ("white_green", HEAVY, LIGHTBOX), "Lipóti Pékség": ("brown", SCRIPT, PANEL), "Fornetti": ("red", SCRIPT, LIGHTBOX),
    "OTP": ("bank_green", HEAVY, LIGHTBOX), "K&H": ("white_blue", HEAVY, LIGHTBOX), "MBH": ("orange", HEAVY, LIGHTBOX), "Erste": ("sky", PLAIN, LIGHTBOX), "Raiffeisen": ("bank_yellow", PLAIN, LIGHTBOX),
    "UniCredit": ("bank_red", PLAIN, LIGHTBOX), "CIB": ("orange", HEAVY, LIGHTBOX), "Magyar Posta": ("post", PLAIN, LIGHTBOX), "Lottózó": ("white_green", HEAVY, LIGHTBOX), "McDonald": ("burger", PLAIN, LETTERS),
    "Burger King": ("brown", HEAVY, LIGHTBOX), "KFC": ("market_red", HEAVY, LIGHTBOX), "Starbucks": ("coffee_green", PLAIN, LETTERS), "Costa": ("wine", PLAIN, LETTERS), "Cafe Frei": ("coal", SERIF, LETTERS),
    "Pizza Forte": ("red", HEAVY, LIGHTBOX), "Pizza Me": ("red", HEAVY, LIGHTBOX), "Pepco": ("white_blue", HEAVY, LIGHTBOX), "Háda": ("yellow", HEAVY, LIGHTBOX), "Generali": ("white_red", PLAIN, LIGHTBOX),
    "Fressnapf": ("leaf", HEAVY, LIGHTBOX), "Otthon Centrum": ("white_red", PLAIN, LIGHTBOX), "Duna House": ("blue", PLAIN, LIGHTBOX), "Tecnocasa": ("leaf", PLAIN, LIGHTBOX), "Exclusive Change": ("yellow", HEAVY, LIGHTBOX),
    "Telekom": ("parlour", HEAVY, LIGHTBOX), "Yettel": ("blue", HEAVY, LIGHTBOX), "One": ("red", HEAVY, LIGHTBOX), "Vodafone": ("red", PLAIN, LIGHTBOX),
}

# Fashion houses and chains whose name says enough: single letters on the wall or the board, no word of the trade below and no sign at right angles
NAME_ALONE = ("Aeron|Adidas|BOGGI|Bershka|Bobbi Brown|Bottega|Breitling|Burberry|C&A|COS|Calvin Klein|Calzedonia|Clinique|Coccinelle|Deichmann|Desigual|Douglas|Ecco|Emporium|Estée Lauder|Falconeri|Foot Locker|Furla|Geox|Gucci|Guess|H&M|"
              "Helly Hansen|Hugo Boss|Humanic|Intimissimi|Jimmy Choo|Kazar|L'Occitane|Lacoste|Leica|Levi's|Lindt|Louis Vuitton|Lululemon|Lush|MAC Cosmetics|MAX&Co.|Mango|Massimo Dutti|Max Mara|Michael Kors|Moncler|Nespresso|Nike|Omega|"
              "Oysho|Pandora|Pinko|Pull & Bear|Rolex|Springfield|Swarovski|TAG Heuer|Tezenis|The North Face|Tommy Hilfiger|Tumi|Women'secret|Zara|Zegna|iStyle").split("|")
ALONE_KINDS = {"clothes", "shoes", "jewelry", "drugstore", "sports", "electronics", "furniture", "pastry", "cafe", "coffee_tea", "sweets"}
ALONE_COLOURS = ("night", "coal", "iron", "white")


def name_alone(name, kind):
    return kind in ALONE_KINDS and any(name.startswith(n) and not name[len(n):len(n) + 1].isalpha() for n in NAME_ALONE)

# Name of a district beside its number, as on the plates.  Districts whose plates carry the name of the quarter instead, and quarters that the plates write in another way than the map
DISTRICT = {1: "Várkerület", 3: "Óbuda-Békásmegyer", 4: "Újpest", 5: "Belváros-Lipótváros", 6: "Terézváros", 7: "Erzsébetváros", 8: "Józsefváros", 9: "Ferencváros", 10: "Kőbánya", 11: "Újbuda", 12: "Hegyvidék", 14: "Zugló",
            19: "Kispest", 20: "Pesterzsébet"}
WITH_QUARTER = (1, 2, 5, 11, 12, 13, 14)
QUARTER = {f"{x}negyed": f"{x} negyed" for x in ("Csarnok", "Corvin", "Orczy", "Magdolna", "Losonci", "Népszínház", "Ganz", "Százados")}
ROMAN = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV", "XVI", "XVII", "XVIII", "XIX", "XX", "XXI", "XXII", "XXIII"]
# Generations of plates and their shares: old ivory enamel with a dark frame (inner districts), the white ones of today without a frame, dark blue ones
OLD_CENTRE = (("enamel_ivory", 6), ("enamel_white", 4))
PLATES = {1: (("castle", 9), ("enamel_white", 1)), 5: OLD_CENTRE, 6: OLD_CENTRE, 7: OLD_CENTRE, 8: (("enamel_white", 7), ("enamel_ivory", 3)), 9: (("enamel_white", 6), ("enamel_ivory", 4)),
          13: (("enamel_white", 7), ("enamel_ivory", 3))}
PLATES_OF_QUARTER = {"Belváros": (("iron_frame", 8), ("enamel_white", 1), ("enamel_ivory", 1))}          # white, dark letters, black cast-iron frame with a square at each corner
PLATES_ELSEWHERE = (("enamel_white", 88), ("enamel_ivory", 7), ("enamel_blue", 5))
HOUSE_NUMBERS = (("enamel_ivory", 30), ("enamel_line", 34), ("enamel_blue", 26), ("brass", 4), ("black", 6))
