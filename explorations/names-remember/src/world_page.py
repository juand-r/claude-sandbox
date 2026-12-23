"""Data for the world part of the page: atlas/world.json. Every case with its words, some of its places, its land and the reader's answers.

    python src/world_page.py
"""
import json
import re

import duckdb
import numpy as np
import pandas as pd

from common import DATA, RESULTS, ROOT
from world_land import MEASURES
from world_lists import DEVELOPMENT, LANGUAGES, MEANINGS, MIN_PLACES
from world_names import senses, spellings
from world_read import ORDER, load, read, arrays

W = DATA / "world"
SEED = 7
SHOWN = 60                     # places on the map for each case, drawn at random
LONGEST_NAME = 26
BASE_STEP = 0.5                # the pale map of the world: one place in every cell of this many degrees
DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"


def dictionary():
    """(language, folded form) -> (the word as the dictionary writes it, its transliteration)."""
    by_code = {w: (c, i) for c, v in LANGUAGES.items() for i, w in enumerate(v[3])}      # i: Mandarin before Cantonese, and so on
    out = {}
    for pages in MEANINGS.values():
        for page, wanted in pages:
            for line in open(W / "dict" / f"{page}.jsonl"):
                d = json.loads(line)
                for x in d.get("translations", []) if d.get("pos") == "noun" else []:
                    c, i = by_code.get(x.get("code") or x.get("lang_code"), ("", 0))
                    i -= 100 * ("Mandarin" in x.get("lang", ""))
                    if c and x.get("word"):
                        for f in spellings(x["word"], c):
                            new = (i, f if c == "zh" else x["word"].strip(), re.split(r"[,;/]", x.get("roman") or "")[0].strip())
                            if (c, f) not in out or i < out[c, f][0]:
                                out[c, f] = new
    return {k: v[1:] for k, v in out.items()}


def place_code(lon, lat):
    """Four digits to base 62 for each place: tenths of a degree east of 180 W, then south of 90 N."""
    a, b = np.round((np.asarray(lon) + 180) * 10).astype(int) % 3600, np.round((90 - np.asarray(lat)) * 10).astype(int)
    return "".join(DIGITS[i // 62] + DIGITS[i % 62] + DIGITS[j // 62] + DIGITS[j % 62] for i, j in zip(a, b))


def base_map():
    """One settlement of any language from every cell that has one."""
    q = duckdb.sql(f"""select floor((bbox.xmin + 180) / {BASE_STEP}) a, floor((bbox.ymin + 90) / {BASE_STEP}) b, min_by(bbox.xmin, id) lon, min_by(bbox.ymin, id) lat
                       from '{W / "division.parquet"}' where subtype = 'locality' group by a, b order by a, b""").df()
    return place_code(q.lon, q.lat)


def main():
    d = load()
    p = read(*arrays(d))
    m = pd.read_parquet(W / "match.parquet")
    words = dictionary()
    rng = np.random.default_rng(SEED)
    langs = {}
    for code, (name, family, *_), in LANGUAGES.items():
        places = pd.read_parquet(W / "places" / f"{code}.parquet")
        q = m[m.lang == code]
        cases = []
        for i in np.flatnonzero(d.lang.values == code):
            g = q[q.meaning == d.meaning[i]]
            top = g.form.value_counts()
            forms = []
            for f, n in top.head(4).items():
                shown, roman = words.get((code, f), (f, ""))
                forms.append([shown, roman, int(n)])
            q0 = places.iloc[pd.unique(g.row)]
            q0 = q0[q0.name.str.len() <= LONGEST_NAME] if (q0.name.str.len() <= LONGEST_NAME).any() else q0
            q0 = q0.iloc[rng.permutation(len(q0))[:SHOWN]]
            best = np.argsort(-p[i])[:3]
            cases.append({"m": ORDER.index(d.meaning[i]), "n": int(d.places[i]), "f": forms, "names": q0.name.tolist(), "at": place_code(q0.lon, q0.lat),
                          "r": [int(round(100 * v)) for v in d.loc[i, MEASURES]], "a": [int(b) for b in best], "p": round(float(p[i, best[0]]), 2)})
        langs[code] = {"name": name, "family": family, "places": len(places), "dev": code in DEVELOPMENT, "cases": cases}
    out = {"base": base_map(), "meanings": ORDER, "measures": MEASURES, "min_places": MIN_PLACES, "langs": langs}
    f = ROOT / "atlas" / "world.json"
    f.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    print(f, f.stat().st_size // 1024, "kB")


if __name__ == "__main__":
    main()
