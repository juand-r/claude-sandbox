"""Table of all photographs on Wikimedia Commons whose camera stood in a city: title, place, direction, size, licence, maker, date.

    <venv>/bin/python -I docs/another_city/scripts/commons_table.py <out.tsv> <south> <north> <west> <east>
    example (middle of Porto, some seconds):  ... porto.tsv 41.13 41.16 -8.64 -8.59

Asks the public SPARQL service of QLever (https://qlever.dev) five short questions, one after the other; no key, no account.  Rows are sorted by date, the newest
first.  The licence is what Wikidata's structured data say; about one picture in some hundred has none there: read its page before you use it.  A photograph of which
something goes INTO the game needs CC0, public domain or CC BY; for looking every free licence will do (docs/another_city/03_data.md).
Load a picture with pipeline/facades_ref/commons.py:  commons.fetch(title, 960)   (one a second, cached; the thumbnails host refuses faster readers).
"""
import collections
import re
import subprocess
import sys
import urllib.parse

SERVICE, AGENT = "https://qlever.dev/api/wikimedia-commons", "city-game-data/1.0"
PREFIX = """PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX p: <http://www.wikidata.org/prop/>
PREFIX ps: <http://www.wikidata.org/prop/statement/>
PREFIX pq: <http://www.wikidata.org/prop/qualifier/>
PREFIX schema: <http://schema.org/>
PREFIX geof: <http://www.opengis.net/def/function/geosparql/>
"""
LICENCE = {"Q6938433": "CC0", "Q98592850": "public domain (released by the maker)", "Q19652": "public domain", "Q7257361": "public domain",
           "Q20007257": "CC BY 4.0", "Q14947546": "CC BY 3.0", "Q18810333": "CC BY 2.5", "Q19125117": "CC BY 2.0",
           "Q18199165": "CC BY-SA 4.0", "Q14946043": "CC BY-SA 3.0", "Q19113751": "CC BY-SA 2.5", "Q19068220": "CC BY-SA 2.0", "Q50829104": "GFDL"}
QUESTIONS = {
    "file": ("?file ?url ?c ?w ?h", "?file wdt:P1259 ?c . ?file schema:url ?url . ?file schema:width ?w . ?file schema:height ?h ."),
    "licence": ("?file ?x", "?file wdt:P1259 ?c . ?file wdt:P275 ?x ."),
    "date": ("?file ?x", "?file wdt:P1259 ?c . ?file wdt:P571 ?x ."),
    "looks": ("?file ?x", "?file p:P1259 ?s . ?s ps:P1259 ?c . ?s pq:P7787 ?x ."),
    "maker": ("?file ?x", "?file wdt:P1259 ?c . ?file p:P170 ?s . ?s pq:P2093 ?x .")}


def ask(what, box):
    names, body = QUESTIONS[what]
    s, n, w, e = box
    query = f"{PREFIX}SELECT {names} WHERE {{ {body} FILTER(geof:latitude(?c) > {s} && geof:latitude(?c) < {n} && geof:longitude(?c) > {w} && geof:longitude(?c) < {e}) }}"
    r = subprocess.run(["curl", "-sS", "--fail", "-m", "110", "-A", AGENT, "-H", "Accept: text/tab-separated-values", "--data-urlencode", "query=" + query, SERVICE],
                       capture_output=True, text=True, check=True)
    lines = r.stdout.split("\n")
    assert lines[0].startswith("?file"), lines[0][:200]
    return [x.split("\t") for x in lines[1:] if x]


def main(out, *box):
    number = lambda s: float(re.match(r'"?([-\d.eE+]+)', s)[1])
    rows, more = {}, {k: collections.defaultdict(set) for k in QUESTIONS if k != "file"}
    for f, url, c, w, h in ask("file", box):
        lon, lat = re.findall(r"-?[\d.]+(?:[eE]-?\d+)?", c)[:2]
        rows[f] = dict(title=urllib.parse.unquote(url.strip("<>").split("Special:FilePath/")[-1]).replace("_", " "), lat=lat, lon=lon, width=int(number(w)), height=int(number(h)))
    for k in more:
        for f, x in ask(k, box):
            more[k][f].add(x)
    first = lambda k, f: next(iter(sorted(more[k].get(f, ()))), "")
    table = []
    for f, r in rows.items():
        codes = sorted(x.split("/")[-1].strip(">") for x in more["licence"].get(f, ()))
        maker, looks = re.sub(r'^"|"(@\w+|\^\^.*)?$', "", first("maker", f)), first("looks", f)
        table.append((first("date", f).strip('"')[:10], r["title"], r["lat"], r["lon"], str(round(number(looks))) if looks else "", r["width"], r["height"],
                      " or ".join(LICENCE.get(x, x) for x in codes), maker))
    table.sort(reverse=True)
    with open(out, "w", encoding="utf8") as h:
        print("date", "title", "lat", "lon", "looks", "width", "height", "licence", "maker", sep="\t", file=h)
        for t in table:
            print(*t, sep="\t", file=h)
    count = collections.Counter(t[7] or "none given" for t in table)
    print(len(table), "photographs;", sum(t[0] >= "2016" for t in table), "from 2016 on;", count.most_common(12))


if __name__ == "__main__":
    if len(sys.argv) != 6:
        sys.exit(__doc__)
    main(sys.argv[1], *map(float, sys.argv[2:]))
