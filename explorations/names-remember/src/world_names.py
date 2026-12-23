"""Places and words for the test across languages.

    python src/world_names.py places    # data/world/places/<code>.parquet
    python src/world_names.py forms     # results/world_forms.json, the words, from Wiktionary's translation tables
    python src/world_names.py match     # data/world/match.parquet and results/world_counts.csv: which places have which word
"""
import json
import re
import sys
import unicodedata

import numpy as np
import pandas as pd

from common import DATA, RESULTS
from world_lists import LANGUAGES, MEANINGS, MIN_PLACES, PREFIX

W = DATA / "world"
KEEP_MARKS = {"vi", "th", "lo", "km", "my", "ja", "ko", "zh"}        # here the marks are letters or tones, not accents
VOWELS = set("aeiouyàæøœ" + "аеёиоуыэюяіїєь" + "αεηιουω" + "აეიოუ")
ENDING = {"lt": "(as|is|ys|us|e|a)$", "lv": "(is|us|s|a|e)$", "el": "(ος|ης|ας|υς|η|α|ο|ι)$"}


def lower(s, code):
    if code in ("tr", "az"):
        s = s.replace("İ", "i").replace("I", "ı")
    return s.lower()


def fold(s, code):
    """Lower case without accents, so that a name and a dictionary word can be compared."""
    s = lower(s, code)
    if code in KEEP_MARKS:
        return unicodedata.normalize("NFC", s)
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    if code in ("tr", "az"):
        s = s.replace("ı", "i")
    if code in ("ar", "fa"):
        s = re.sub("[أإآٱ]", "ا", s).replace("ـ", "").replace("ي", "ی").replace("ك", "ک").replace("ى", "ی")
    return unicodedata.normalize("NFC", s).replace("ʻ", "").replace("’", "").replace("'", "").replace("ʼ", "")


def letters_only(s):
    """Everything that is not a letter, a mark on a letter or a digit becomes a space."""
    return "".join(c if unicodedata.category(c)[0] in "LMN" else " " for c in s)


def tokens(s, code):
    t = [w for w in letters_only(fold(s, code)).split() if not w.isdigit()]
    if code in ("ar", "fa"):
        t = [w[2:] if w.startswith("ال") and len(w) > 4 else w for w in t]
    return t


def stem(f, code):
    """The word without its nominative ending: one final vowel in words of five letters or more; -as, -os and the like where the language has them."""
    if code in ENDING:
        t = re.sub(ENDING[code], "", f)
        return t if len(t) >= 4 else f
    return f[:-1] if len(f) >= 5 and f[-1] in VOWELS else f


def senses(page, wanted):
    for line in open(W / "dict" / f"{page}.jsonl"):
        d = json.loads(line)
        if d.get("pos") == "noun":
            for x in d.get("translations", []):
                if x.get("word") and (wanted is None or any((x.get("sense") or "").startswith(s) for s in wanted)):
                    yield x.get("code") or x.get("lang_code"), x["word"]


def spellings(word, code):
    """The single words in one dictionary entry; Chinese entries give traditional / simplified characters."""
    if code == "zh":
        return [w for w in re.split(r"[\s/]+", word) if re.fullmatch(r"[\u3400-\u9fff]+", w)]
    t = tokens(word, code)
    return t if len(t) == 1 and not re.search(r"[\s\-/()]", word.strip()) else []


def forms():
    """language -> meaning -> words. A word listed under two meanings is left out of both."""
    out = {c: {} for c in LANGUAGES}
    by_code = {w: c for c, v in LANGUAGES.items() for w in v[3]}
    for m, pages in MEANINGS.items():
        for page, wanted in pages:
            if "_" not in page:
                out["en"].setdefault(m, set()).add(page)
            for wc, word in senses(page, wanted):
                c = by_code.get(wc)
                if c and c != "en":
                    out[c].setdefault(m, set()).update(spellings(word, c))
    out["en"]["harbour"].add("harbour")
    res, dropped = {}, {}
    for c, v in out.items():
        n = {}
        for m, fs in v.items():
            for f in fs:
                n.setdefault(f, []).append(m)
        dropped[c] = {f: ms for f, ms in sorted(n.items()) if len(ms) > 1}
        res[c] = {m: sorted(f for f in v.get(m, ()) if len(n[f]) == 1 and usable(f, c)) for m in MEANINGS}
        res[c] = {m: fs for m, fs in res[c].items() if fs}
    (RESULTS / "world_forms.json").write_text(json.dumps({"words": res, "left out because listed under two meanings": dropped}, ensure_ascii=False, indent=1))
    print({c: sum(map(len, v.values())) for c, v in res.items()})


def usable(f, code):
    if code in ("ja", "ko", "zh"):
        return True
    return len(f) >= (2 if LANGUAGES[code][4] == "token" else 3)


def places():
    import duckdb
    c = duckdb.connect()
    c.execute("set threads=2; set memory_limit='3GB'")
    f = W / "division.parquet"
    (W / "places").mkdir(exist_ok=True)
    for code, (_, _, where, _, _) in LANGUAGES.items():
        if where == "townlands":
            import names
            t = names.load()[0]
            from rasterio.warp import transform
            k = (t.GAEILGE != "").values
            lon, lat = transform("EPSG:2157", "EPSG:4326", t.cx.values[k], t.cy.values[k])
            d = pd.DataFrame({"name": t.GAEILGE.values[k], "lon": lon, "lat": lat})
        else:
            sub = "subtype = 'locality'" if code != "ja" else "subtype in ('locality','neighborhood','microhood') and names.\"primary\" not like '%丁目%'"
            d = c.execute(f"select names.\"primary\" as name, (bbox.xmin + bbox.xmax) / 2 as lon, (bbox.ymin + bbox.ymax) / 2 as lat from '{f}' "
                          f"where {sub} and ({where}) and names.\"primary\" is not null").fetchdf()
        d = d.dropna().drop_duplicates(["name", "lon", "lat"]).sort_values(["lon", "lat", "name"]).reset_index(drop=True)
        d.to_parquet(W / "places" / f"{code}.parquet")
        print(code, len(d), flush=True)


def closes(s, j):
    """Is position j of a name in an unspaced script the end of a syllable, as far as its marks tell?"""
    if j >= len(s):
        return True
    if unicodedata.category(s[j])[0] == "M":
        return False
    return not (j + 1 < len(s) and s[j + 1] in "\u103a\u1039")          # Burmese: a consonant that closes the syllable before it


def matcher(words, code, with_forms=False):
    """name -> set of meanings, or with_forms -> {meaning: dictionary form found}.

    Longer forms are tried first, and a word of a name has one meaning at most."""
    how = LANGUAGES[code][4]
    flat = sorted(((f, m) for m, fs in words.items() for f in fs), key=lambda x: (-len(x[0]), x[0]))
    cache = {}

    def one_word(t):
        for f, m in flat:
            if t == f or how == "last" and t.endswith(f) or how != "token" and len(stem(f, code)) >= 4 and t.startswith(stem(f, code)):
                return m, f
        return None

    def inside(name):
        s, out = fold(name, code), {}
        for f, m in flat:                       # matched letters are used up
            i = s.find(f)
            while i >= 0:
                if closes(s, i + len(f)):
                    out.setdefault(m, f)
                    s = s[:i] + " " * len(f) + s[i + len(f):]
                i = s.find(f, i + 1)
        return out

    def start(name):
        s = fold(name, code).strip()
        s = s.removeprefix(PREFIX.get(code, "")).strip()
        return next(({m: f} for f, m in flat if s.startswith(f) and closes(s, len(f))), {})

    def by_word(name):
        out = {}
        for t in tokens(name, code):
            if t not in cache:
                cache[t] = one_word(t)
            if cache[t]:
                out.setdefault(*cache[t])
        return out
    find = {"inside": inside, "start": start}.get(how, by_word)
    return find if with_forms else lambda name: set(find(name))


def match():
    words = json.loads((RESULTS / "world_forms.json").read_text())["words"]
    rows, counts = [], {}
    for code in LANGUAGES:
        d = pd.read_parquet(W / "places" / f"{code}.parquet")
        f = matcher(words[code], code, with_forms=True)
        for i, n in enumerate(d.name.values):
            rows += [(code, i, m, w) for m, w in f(n).items()]
        k = pd.Series([r[2] for r in rows if r[0] == code]).value_counts()
        counts[code] = k
        print(code, len(d), "places,", int((k >= MIN_PLACES).sum()), "meanings with enough places", flush=True)
    pd.DataFrame(rows, columns=["lang", "row", "meaning", "form"]).to_parquet(W / "match.parquet")
    pd.DataFrame(counts).reindex(MEANINGS).fillna(0).astype(int).T.to_csv(RESULTS / "world_counts.csv")


if __name__ == "__main__":
    globals()[sys.argv[1]]()
