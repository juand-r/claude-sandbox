"""Reference photographs of the vehicles, for modelling only. They are not part of the game and are not passed on.

Result: RAW/ref/vehicles/<type>/*.jpg (at most 1280 px wide) and RAW/ref/vehicles/<type>/sources.json with title, author,
licence, date and page of each picture on Wikimedia Commons.
"""
import json
import re

from common import RAW
from transit_web import COMMONS, api, fetch

FOLDER = RAW / "ref" / "vehicles"
WIDTH = 1280
BATCH = 40  # titles per question to the server

PHOTOS = {
    "combino": ["Budapest, Corvin-negyed, villamos, 11.jpg", "Budapest, Corvin-negyed, villamos, 4.jpg",
                "Budapest, Blaha Lujza tér, 4-6 villamos.jpg", "Budapest, Corvin-negyed, villamos, 12.jpg",
                "Budapest, Corvin-negyed, villamos, 5.jpg"],
    "caf": ["1-es villamos (2105).jpg", "19-es villamos (2207) 2.jpg", "17-es villamos (2209).jpg", "3-as villamos (2201).jpg",
            "61A villamos (2208).jpg"],
    "csmg": ["Budapest, Boráros tér, 2-es villamos, 4.jpg", "47-es villamos (1408).jpg", "47-es villamos (1421).jpg",
             "47-es villamos (1366) a Leányka utcai felüljáró felvezető töltésén, 2020 Albertfalva.jpg",
             "7-es busz (PMP-911) és 47-es villamos (1369).jpg"],
    "t5c5": ["56-os villamos (4066-4062).jpg", "14-es villamos (4147).jpg", "CKD Tatra T5C5 (4349) villamos 59-es vonalán.jpg",
             "1-es villamos (4240).jpg", "18-as villamos (4097).jpg"],
    "tw6000": ["51–52-es villamos (1602).jpg", "TW6000 Mester utca 51A.jpg", "Budapest, Határ út, villamos, 23.jpg",
               "62A villamos (1562).jpg", "37A villamos a Kolozsvári utcában.jpg"],
    "hev": ["Budapest, Millenniumtelep, H6 HÉV, 8.jpg", "Budapest, Tímár utca, HÉV, 2.jpg", "Csepeli HÉV, MXA.JPG",
            "11.07.22 Csömör 909 910 (52221339295).jpg", "Budapest, Kén utca, H6 HÉV, 3.jpg"],
    "cog": ["Budapesti fogaskerekű vasút, Városmajor.jpg",
            "20190503 The Budapest Cog-wheel Railway at Széchenyi hegy 1358 2257 DxO.jpg",
            "20190503 The Budapest Cog-wheel Railway at Széchenyi hegy 1358 2255 DxO.jpg"],
    "siklo": ["2022-03 Budapest - Castle Hill Funicular (1).jpg", "Budapest, Clark Ádám tér, sikló, Budavári sikló, 10.jpg",
              "Budapest, Clark Ádám tér, sikló, Budavári sikló, 26.jpg", "BS 2 Gellért, Buda Castle Funicular, 2006 (01).jpg",
              "20190502 Budapest Castle Hill Funicular 1105 2037 DxO.jpg"],
    "children": ["Baureihe Mk45.JPG", "20190503 Gyermekvasút Budapest 1314 2230 DxO.jpg", "Children's railway, Budapest at winter 01.jpg",
                 "Széchenyihegy vasútállomás nagy kilátókocsi.jpg", "Mk45-2005 at Gyermekvasút in Budapest 002.jpg"],
    "citaro": ["157A busz (NGC-158).jpg", "107-es busz (MHU-753).jpg", "237-es busz (LYH-115).jpg", "30-as busz (MHU-770).jpg"],
    "volvo": ["187-es busz (MFW-505).jpg", "168E busz (FJX-193).jpg", "109-es busz (FKU-914).jpg", "122-es busz (FKU-932).jpg"],
    "vanhool": ["85-ös busz (MUT-885).jpg", "85E busz (MUT-896).jpg", "119-es busz (MPW-611).jpg", "185-ös busz (MKL-981).jpg"],
    "modulo": ["7E busz (PMP-915).jpg", "7-es busz (PMP-911) 2.jpg", "Budapest, Szentháromság tér, busz, 1.jpg",
               "16A busz (NLE-863).JPG", "187-es busz (MXJ-010).jpg"],
    "conecto": ["150-es busz (AA-DI-583).jpg", "130-as busz (PKN-613).jpg", "194B busz (AA-DR-702).jpg",
                "23E busz, Budapest (SKR-731, 20230317).jpg"],
    "man": ["Zugló, Hősök tere, Andrássy út felé nézve, 30A busz, MAN Lion's City.jpg", "Budapest, Béla utca, busz.jpg",
            "Thumbnail E915A251-73F3-424C-BE0D-1552222D4048.jpg"],
    "byd": ["BYD eBus B12, Busworld Europe 2023, Brussels (P1140312).jpg", "BYD-B12b KarlskronaHaestoe.jpg",
            "BYD, Busworld Europe 2023, Brussels (P1140311).jpg"],
    "ik412t": ["79-es trolibusz (720).jpg", "83-as trolibusz (711).jpg", "Ikarus412T@Tallinn.jpg"],
    "ik280t": ["Budapest legendája – Ikarus–Ganz 280T a Keleti pályaudvarnál.jpg", "Ikarus 280T trolibusz Budapesten16.jpg",
               "Ikarus 280T trolibusz Budapesten35.jpg", "Ikarus 280T trolibusz Budapesten40.jpg"],
    "solaris12": ["79-es trolibusz (8006).JPG", "73-as trolibusz, Budapest (626, 20260206).jpg", "74-es trolibusz (8000).jpg",
                  "Busbetriebshof, Solaris Trollino (8116), Seitenansicht, 2023 Kőbánya.jpg",
                  "Budapest, Örs vezér tere, 82-es trolibusz.jpg"],
    "solaris18": ["75-ös trolibusz (9003).jpg", "76-os trolibusz, Budapest (9114, 20260206).jpg", "75-ös trolibusz (9104).jpg",
                  "75-ös trolibusz (9007).jpg"],
    "taxi": ["14-05-06-budapest-RalfR-31.jpg", "Budapest Lukoil Gas Station. Bartok B. 105.JPG", "Budapesti taxi 2017-07-27.jpg",
             "Budapest, Inner City, Hungary - panoramio (10).jpg", "73-as trolibusz, Budapest (626, 20260206).jpg"],
    "train": ["Hungary, Budapest, Ferencváros pu., H-START 415 067.JPG", "MÁV-START 815 035.jpg", "Stadler Kiss3 MAV 815 002.jpg",
              "Stadler KISS Version MÁV.jpg"],
}


def _plain(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html or "")).strip()


def _describe(titles):
    """Title -> facts from Commons. A missing picture is an error."""
    out = {}
    for i in range(0, len(titles), BATCH):
        names = ["File:" + t for t in titles[i:i + BATCH]]
        r = api(COMMONS, action="query", prop="imageinfo", titles="|".join(names), iiprop="url|size|extmetadata",
                iiurlwidth=str(WIDTH), iiextmetadatafilter="LicenseShortName|LicenseUrl|Artist|DateTimeOriginal", redirects="1")
        renamed = {x["to"]: x["from"] for key in ("normalized", "redirects") for x in r["query"].get(key, [])}
        for page in r["query"]["pages"]:
            title = page["title"]
            if "imageinfo" not in page:
                raise ValueError(f"no such picture on Commons: {title}")
            while title in renamed:
                title = renamed[title]
            out[title.removeprefix("File:")] = page["imageinfo"][0]
    return out


def collect():
    facts = _describe([t for titles in PHOTOS.values() for t in titles])
    for kind, titles in PHOTOS.items():
        folder = FOLDER / kind
        folder.mkdir(parents=True, exist_ok=True)
        rows = []
        listed = folder / "sources.json"
        have = {r["file"]: r["title"] for r in json.loads(listed.read_text(encoding="utf8"))} if listed.exists() else {}
        for i, title in enumerate(titles):
            info, meta = facts[title], facts[title]["extmetadata"]
            value = lambda key: _plain(meta.get(key, {}).get("value"))
            path = folder / f"{kind}_{i + 1}.jpg"
            if have.get(path.name) != title or not path.exists():
                path.write_bytes(fetch(info["thumburl"] if info["width"] > WIDTH else info["url"]))
            rows.append(dict(file=path.name, title=title, author=value("Artist"), licence=value("LicenseShortName"),
                             licence_url=value("LicenseUrl"), date=value("DateTimeOriginal"), page=info["descriptionurl"]))
        for name in have.keys() - {r["file"] for r in rows}:  # pictures that were taken off the list
            (folder / name).unlink(missing_ok=True)
        listed.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf8")
        print(f"  {kind}: {len(rows)} pictures", flush=True)


if __name__ == "__main__":
    collect()
