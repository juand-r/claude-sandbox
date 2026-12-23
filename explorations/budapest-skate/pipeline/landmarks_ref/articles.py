"""Step 3: read the Wikipedia articles (hu, en, de) of the landmarks and keep the sentences that hold measurements.

Reads  Wikidata (query.wikidata.org) for the article addresses, then the public article pages.
Writes BUILD/landmarks/articles/<key>.txt: plain text, one section for each language, measurement lines first.
Usage: articles.py [key ...]
"""
import html
import json
import re
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common
import polite

OUT = common.BUILD / "landmarks" / "articles"
LANGS = ("hu", "en", "de")

QIDS = {
    "parliament": ["Q11819"], "national_unity_memorial": ["Q98590350"], "palace_of_justice": ["Q16520678"],
    "shoes_danube": ["Q473811"], "st_stephens_basilica": ["Q338665"], "academy_of_sciences": ["Q108929305", "Q265058"],
    "gresham_palace": ["Q854317"], "postal_savings_bank": ["Q1239733"], "szabadsag_ter": ["Q22677355", "Q299975"],
    "vigado": ["Q674032"], "promenade_hotels": ["Q15228738", "Q108811077"], "budapest_eye": ["Q16522986"],
    "inner_city_church": ["Q792586"], "parisi_udvar": ["Q850156"], "klotild_palaces": ["Q1114018"],
    "chain_bridge": ["Q465534"], "liberty_bridge": ["Q915195"], "elisabeth_bridge": ["Q699098"],
    "margaret_bridge": ["Q916120"], "petofi_bridge": ["Q781659"], "rakoczi_bridge": ["Q787108"],
    "southern_railway_bridge": ["Q548354"], "arpad_bridge": ["Q252452"], "k_bridge": ["Q1102977"],
    "northern_railway_bridge": ["Q259220"], "buda_castle": ["Q46313", "Q851307", "Q852424", "Q110411182", "Q6791545"],
    "matthias_church": ["Q493133"], "fishermans_bastion": ["Q493117"], "sandor_palace": ["Q927806"],
    "carmelite_monastery": ["Q109933478"], "riding_hall": ["Q94508486", "Q123703372"],
    "siklo_tunnel": ["Q731939", "Q850862"], "castle_garden_bazaar": ["Q1462038", "Q1462035"],
    "finance_ministry": ["Q21509512", "Q1296916"], "national_archives": ["Q110663228", "Q389475", "Q376279"],
    "magdalene_tower": ["Q784852"], "citadella": ["Q206170"], "liberty_statue": ["Q933182"],
    "gellert_monument": ["Q20829618", "Q577122"], "cave_church": ["Q839142"], "gellert_bath": ["Q1799636", "Q646140"],
    "rudas_bath": ["Q897824"], "st_anne_church": ["Q999637"], "batthyany_market": ["Q3115162"], "kiraly_bath": ["Q195545"],
    "bem_statue": ["Q131319846", "Q136310086"], "szilagyi_church": ["Q16522996"], "gul_baba": ["Q692020"],
    "korszallo": ["Q110872954"], "szell_kalman_ter": ["Q767163", "Q1177279"], "deli_station": ["Q764685"],
    "varosmajor_church": ["Q1415660"], "elisabeth_lookout": ["Q718126"], "chairlift": ["Q960814"], "tv_tower": ["Q16520264"],
    "bme_main": ["Q1186843"], "szent_imre_church": ["Q12354009"], "mol_campus": ["Q60751260"],
    "kelenfold_power_station": ["Q20440045"], "obuda_gasworks": ["Q1471586"],
    "aquincum": ["Q722554", "Q774585", "Q623345"], "military_amphitheatre": ["Q774580"], "faluhaz": ["Q95748698"],
    "opera": ["Q36833"], "house_of_terror": ["Q372376"], "kodaly_korond": ["Q1114896"],
    "zeneakademia": ["Q118495386", "Q847099"], "nyugati_station": ["Q522868"], "keleti_station": ["Q841167"],
    "dohany_synagogue": ["Q754397"], "new_york_palace": ["Q109907076", "Q717739"], "madach_houses": ["Q61365994"],
    "heroes_square": ["Q299973", "Q1177277"], "museum_fine_arts": ["Q840886"], "mucsarnok": ["Q368537"],
    "vajdahunyad": ["Q1092030"], "szechenyi_bath": ["Q194783"],
    "zoo": ["Q922178", "Q110086646", "Q110086698", "Q110208502", "Q110086750"], "ethnography_museum": ["Q636088"],
    "memorial_1956": ["Q141266569"], "house_of_music": ["Q108325313"], "ice_rink": ["Q3074483", "Q61740384"],
    "great_market_hall": ["Q195344"], "corvinus": ["Q65680087", "Q851164"], "metro4_fovam": ["Q3092987"],
    "metro4_gellert": [], "balna": ["Q856202"], "national_museum": ["Q914141"], "applied_arts": ["Q1088467"],
    "ludovika": ["Q592537"], "sote_tower": ["Q112153470"], "groupama_arena": ["Q17394000"], "mupa": ["Q897556"],
    "national_theatre": ["Q1187508"], "athletics_centre": ["Q60761124"], "st_elizabeth_church": ["Q974804"],
    "puskas_arena": ["Q39069592"], "papp_laszlo_arena": ["Q960647"], "geological_institute": ["Q1162605"],
    "kobanya_brewery": ["Q909817", "Q126326008"], "kobanya_church": ["Q651985"], "vigszinhaz": ["Q897802"],
    "szent_istvan_park": ["Q3509681"], "lehel_market": ["Q1128703"], "island_water_tower": ["Q1165066"],
    "music_fountain": ["Q1467191", "Q1467187"],
}
# Articles without a matching Wikidata item in the table above: key -> [(language, title)]
EXTRA = {
    "st_elizabeth_church": [("hu", "Árpád-házi Szent Erzsébet-templom (Budapest VII. kerülete)"), ("hu", "Rózsák tere")],
    "metro4_gellert": [("hu", "Szent Gellért tér – Műegyetem (metróállomás)")],
    "national_archives": [("hu", "Országos Levéltár épülete")],
    "castle_garden_bazaar": [("hu", "Várkert Bazár")],
}
NUMBER = re.compile(r"\d[\d  .,]*\s?(?:m\b|méter|cm\b|meter|metre|Meter|feet|ft\b|fok\b|m²|láb|öl\b|tonn)", re.I)


def sitelinks(qids):
    q = ("SELECT ?item ?lang ?title WHERE { VALUES ?item { %s } ?a schema:about ?item; schema:name ?title; "
         "schema:isPartOf ?w; schema:inLanguage ?lang. FILTER(?lang IN (%s) && CONTAINS(STR(?w),'wikipedia')) }"
         % (" ".join("wd:" + x for x in sorted(qids)), ",".join('"%s"' % x for x in LANGS)))
    url = "https://query.wikidata.org/sparql?format=json&query=" + urllib.parse.quote(q)
    rows = json.loads(polite.cached(url, "page", ".json"))["results"]["bindings"]
    out = {}
    for r in rows:
        out.setdefault(r["item"]["value"].rsplit("/", 1)[1], []).append((r["lang"]["value"], r["title"]["value"]))
    return out


def text_of(page):
    i = page.find('id="mw-content-text"')
    page = page[i:page.find('id="catlinks"')] if i >= 0 else page
    page = re.sub(r"<(style|script|sup)[^>]*>.*?</\1>", "", page, flags=re.S)
    page = re.sub(r"</(td|th)>", " ; ", page)
    page = re.sub(r"</(p|li|tr|h\d|div|dd|caption)>|<br ?/?>", "\n", page)
    lines = [re.sub(r"[ \t ]+", " ", html.unescape(re.sub(r"<[^>]+>", "", x))).strip() for x in page.split("\n")]
    return [x for x in lines if len(x) > 2]


def main(keys):
    OUT.mkdir(parents=True, exist_ok=True)
    links = sitelinks({q for v in QIDS.values() for q in v})
    for key in keys:
        path = OUT / (key + ".txt")
        if path.exists():
            continue
        pages = [p for q in QIDS[key] for p in links.get(q, [])] + EXTRA.get(key, [])
        parts = []
        for lang, title in sorted(set(pages), key=lambda p: (LANGS.index(p[0]), p[1])):
            url = "https://%s.wikipedia.org/wiki/%s" % (lang, urllib.parse.quote(title.replace(" ", "_")))
            try:
                lines = text_of(polite.cached(url, "page").decode("utf-8"))
            except polite.NotFound:
                print("MISSING", key, lang, title, flush=True)
                continue
            sentences = [s for x in lines for s in re.split(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÖŐÚÜŰ])", x)]
            hits = [s for s in sentences if NUMBER.search(s) and len(s) < 700]
            parts.append("===== %s %s\n--- measurements\n%s\n--- text\n%s\n" % (lang, title, "\n".join(hits), "\n".join(lines)))
        path.write_text("\n".join(parts))
        print(key, len(pages), "articles", sum(map(len, parts)), "characters", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:] or list(QIDS))
