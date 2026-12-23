"""What the test across languages (H6) looks at: 24 meanings and the regions whose places stand for each language.

No word of any language is chosen here. The words come from the translation tables of the English
Wiktionary, as extracted by kaikki.org, for the English words and senses listed below. Two meanings were
merged when ten or more of the languages have a single word listed under both: field with pasture (18 languages),
gorge with valley (12), river with stream (11).
"""

# meaning -> [(page in Wiktionary, senses of that page that count, or None for all noun senses)]
MEANINGS = {
    "hill or mountain": [("hill", ["elevated location"]), ("mountain", ["large mass of earth and rock"])],
    "ridge": [("ridge", ["chain of mountains", "line along which two sloping surfaces meet", "chain of hills"])],
    "valley or gorge": [("valley", None), ("glen", None), ("dale", None), ("ravine", None),
                        ("gorge", ["deep, narrow passage with steep, rocky sides"])],
    "mountain pass": [("mountain_pass", None)],
    "stone or rock": [("stone", ["substance", "small piece of stone"]),
                      ("rock", ["natural mineral aggregate", "large stone or boulder", "mass of projecting rock"])],
    "river or stream": [("river", ["large stream which drains a landmass"]), ("stream", ["small river"]),
                        ("brook", ["a small stream"]), ("creek", ["stream of water"])],
    "spring or well": [("spring", ["water springing from the ground"]), ("well", ["hole sunk into the ground", "spring"])],
    "ford": [("ford", ["crossing"])],
    "bridge": [("bridge", ["construction or natural feature that spans a divide"])],
    "mill": [("mill", ["grinding apparatus", "building housing a grinding apparatus"]), ("watermill", None)],
    "lake": [("lake", ["body of water"])],
    "marsh": [("marsh", None), ("swamp", None), ("bog", None)],
    "island": [("island", ["area of land completely surrounded by water"])],
    "cape": [("cape", ["headland"]), ("headland", ["coastal land that juts into the sea"])],
    "bay": [("bay", ["body of water"]), ("cove", ["small coastal inlet"]), ("creek", ["small inlet or bay"])],
    "beach or shore": [("beach", None), ("shore", None), ("coast", None)],
    "harbour": [("harbor", ["for ships"]), ("port", ["dock or harbour"])],
    "sand": [("sand", ["finely ground rock"])],
    "forest": [("forest", ["dense collection of trees"]), ("wood", ["woodland"]), ("grove", None)],
    "field or pasture": [("field", ["land area free of woodland", "wide, open space used to grow crops"]),
                         ("meadow", None), ("pasture", None)],
    "plain": [("plain", None)],
    "castle or fort": [("castle", ["fortified building"]), ("fort", ["fortified defensive structure"]), ("fortress", ["fortified place"])],
    "church or monastery": [("church", ["house of worship"]), ("chapel", None), ("monastery", None)],
    "village": [("village", None), ("hamlet", ["small village", "village without its own church"])],
}

IE = "Indo-European"
# code -> (language, top-level family in Glottolog, where in the Overture file, codes in Wiktionary, how words are found)
# How a dictionary word is found in a name:
#   last    languages that build closed compounds with the general word last (Tegern-see, Sziget-vár): a word of the name
#           ends with the form, or begins with its stem
#   first   the other languages with spaces between words: a word of the name begins with the stem
#   token   a word of the name is the form
#   start   no spaces between words, general word first: the name begins with the form
#   inside  no spaces between words: the form occurs anywhere in the name
LANGUAGES = {
    "de": ("German", IE, "country in ('DE','AT','LI')", ["de"], "last"),
    "nl": ("Dutch", IE, "country = 'NL' or region = 'BE-VLG'", ["nl"], "last"),
    "da": ("Danish", IE, "country = 'DK'", ["da"], "last"),
    "sv": ("Swedish", IE, "country = 'SE'", ["sv"], "last"),
    "no": ("Norwegian", IE, "country = 'NO'", ["nb", "nn", "no"], "last"),
    "en": ("English", IE, "region = 'GB-ENG'", ["en"], "last"),
    "cy": ("Welsh", IE, "region = 'GB-WLS'", ["cy"], "first"),
    "br": ("Breton", IE, "region = 'FR-BRE'", ["br"], "first"),
    "ga": ("Irish", IE, "townlands", ["ga"], "first"),
    "fr": ("French", IE, "country = 'FR' and region not in ('FR-BRE','FR-20R') or region = 'BE-WAL'", ["fr"], "first"),
    "es": ("Spanish", IE, "country = 'ES' and region not in ('ES-PV','ES-NC','ES-GA','ES-CT','ES-IB','ES-VC','ES-AS')", ["es"], "first"),
    "gl": ("Galician", IE, "region = 'ES-GA'", ["gl"], "first"),
    "ca": ("Catalan", IE, "region in ('ES-CT','ES-IB','ES-VC') or country = 'AD'", ["ca"], "first"),
    "pt": ("Portuguese", IE, "country = 'PT'", ["pt"], "first"),
    "it": ("Italian", IE, "country = 'IT' and region <> 'IT-32'", ["it"], "first"),
    "ro": ("Romanian", IE, "country in ('RO','MD')", ["ro"], "first"),
    "pl": ("Polish", IE, "country = 'PL'", ["pl"], "first"),
    "cs": ("Czech", IE, "country = 'CZ'", ["cs"], "first"),
    "sk": ("Slovak", IE, "country = 'SK'", ["sk"], "first"),
    "sl": ("Slovene", IE, "country = 'SI'", ["sl"], "first"),
    "sh": ("Serbo-Croatian", IE, "country in ('HR','BA','RS','ME')", ["sh"], "first"),
    "bg": ("Bulgarian", IE, "country = 'BG'", ["bg"], "first"),
    "mk": ("Macedonian", IE, "country = 'MK'", ["mk"], "first"),
    "ru": ("Russian", IE, "country = 'RU'", ["ru"], "first"),
    "uk": ("Ukrainian", IE, "country = 'UA'", ["uk"], "first"),
    "be": ("Belarusian", IE, "country = 'BY'", ["be"], "first"),
    "lt": ("Lithuanian", IE, "country = 'LT'", ["lt"], "last"),
    "lv": ("Latvian", IE, "country = 'LV'", ["lv"], "last"),
    "el": ("Greek", IE, "country in ('GR','CY')", ["el"], "last"),
    "sq": ("Albanian", IE, "country in ('AL','XK')", ["sq"], "first"),
    "hy": ("Armenian", IE, "country = 'AM'", ["hy"], "last"),
    "fa": ("Persian", IE, "country = 'IR'", ["fa"], "last"),
    "fi": ("Finnish", "Uralic", "country = 'FI'", ["fi"], "last"),
    "et": ("Estonian", "Uralic", "country = 'EE'", ["et"], "last"),
    "hu": ("Hungarian", "Uralic", "country = 'HU'", ["hu"], "last"),
    "tr": ("Turkish", "Turkic", "country = 'TR'", ["tr"], "last"),
    "az": ("Azerbaijani", "Turkic", "country = 'AZ'", ["az"], "last"),
    "kk": ("Kazakh", "Turkic", "country = 'KZ'", ["kk"], "last"),
    "uz": ("Uzbek", "Turkic", "country = 'UZ'", ["uz"], "last"),
    "ky": ("Kyrgyz", "Turkic", "country = 'KG'", ["ky"], "last"),
    "ka": ("Georgian", "Kartvelian", "country = 'GE'", ["ka"], "last"),
    "eu": ("Basque", "Basque", "region in ('ES-PV','ES-NC')", ["eu"], "last"),
    "ar": ("Arabic", "Afro-Asiatic", "country in ('YE','SA','SY','IQ','EG','JO','LB','OM','AE','TN','KW','QA','BH')", ["ar"], "first"),
    "he": ("Hebrew", "Afro-Asiatic", "country = 'IL'", ["he"], "first"),
    "ja": ("Japanese", "Japonic", "country = 'JP'", ["ja"], "inside"),
    "ko": ("Korean", "Koreanic", "country in ('KR','KP')", ["ko"], "inside"),
    "zh": ("Chinese", "Sino-Tibetan", "country in ('CN','TW')", ["cmn", "zh", "yue", "wuu", "hak", "gan", "hsn", "cdo", "nan-hbl", "mnp", "cjy"], "inside"),
    "my": ("Burmese", "Sino-Tibetan", "country = 'MM'", ["my"], "inside"),
    "th": ("Thai", "Tai-Kadai", "country = 'TH'", ["th"], "start"),
    "lo": ("Lao", "Tai-Kadai", "country = 'LA'", ["lo"], "start"),
    "vi": ("Vietnamese", "Austroasiatic", "country = 'VN'", ["vi"], "token"),
    "km": ("Khmer", "Austroasiatic", "country = 'KH'", ["km"], "start"),
    "id": ("Indonesian", "Austronesian", "country = 'ID'", ["id"], "first"),
    "mg": ("Malagasy", "Austronesian", "country = 'MG'", ["mg"], "first"),
    "mi": ("Maori", "Austronesian", "country = 'NZ'", ["mi"], "first"),
}
# said before nearly every name of a settlement, so taken off first
PREFIX = {"th": "บ้าน", "lo": "ບ້ານ"}
# used to build and debug the method; they train the decoder but are never counted as test cases
DEVELOPMENT = ["de", "fi", "ga"]
MIN_PLACES = 25          # a word needs this many places to be measured
