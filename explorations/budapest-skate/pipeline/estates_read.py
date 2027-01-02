"""Turns the descriptions of the housing estates (docs/handover/readings/estates/out_*.json, in words, made from photographs) into numbers for estates.py: facades_ref/estates.json.

    python estates_read.py            writes the file and prints what it understood of each description

Each word for a colour has one value, measured or estimated for painted blocks in daylight.  What cannot be told ("no photograph", "not seen") stays out: such a block gets the habits of its estate.
"""
import collections
import json
import re

import common

READINGS, OUT = common.REPO / "docs/handover/readings/estates", common.REPO / "pipeline/facades_ref/estates.json"
NOT_SEEN = re.compile(r"no (near )?photograph|not seen|seen from near|cannot be told|see(n)? from far|hidden|no photo")
# Earlier lines win where two begin at the same letter.  Estimates of the eye on the photographs listed in docs/sources/estates.md, a little less strong than fresh paint, as all colours of walls here.
COLOURS = [(re.compile(p), c) for p, c in [
    (r"(pale|light) yellow green|lime", "#b9c27f"), (r"yellow green", "#a9ad5c"), (r"(pale|light) (turquoise|mint)( green)?|(pale )?mint( green| white)?|(pale|light) (grey )?green", "#bccab0"), (r"(leaf|grass|strong|stronger|mid) green|green fields", "#6f9f57"),
    (r"(dark|bottle) green", "#3f6149"), (r"(olive|khaki|sage|moss)( green)?|dull green( grey)?", "#8d9069"), (r"green", "#86a873"), (r"(pale|light) (sky )?blue|pale blue grey|bluish", "#b3c6d3"), (r"petrol( blue)?|turquoise|teal|blue green|green blue", "#3f7480"),
    (r"dark (slate )?blue( grey| green)?", "#3c4a60"), (r"(grey|slate) blue|blue grey", "#7d90a0"), (r"(strong )?blue", "#5b87ae"),
    (r"(pale )?(lilac|mauve)", "#bdb0bd"), (r"aubergine|wine red|dark wine red|dark (oxide )?red", "#7a3a36"), (r"brick (pink|salmon)|raspberry|(dusty|rose) red", "#b9706a"), (r"brick red|red brown|brown red|(dark )?red.brown", "#96503f"), (r"(bright |crimson |coral )?red|crimson", "#b0443c"),
    (r"(pale|light|soft|very pale) (rose|pink)|rose white|pale pinkish|pinkish (beige|cream|grey)", "#dcc6bb"), (r"(dusky )?pink|rose", "#d3a8a0"), (r"salmon|coral|terracotta|peach", "#d09a80"), (r"pale peach|pale salmon", "#dfc3ac"),
    (r"brick orange|orange red|dark orange|rust( red| brown)?", "#b2603c"), (r"orange brown|brown orange|amber", "#b27d45"), (r"(ochre|yellow) orange|orange (ochre|yellow)|apricot", "#dba562"), (r"(stronger |strong )?orange", "#cf7f3f"),
    (r"(pale|light|soft) yellow( cream)?|cream yellow|yellow cream", "#e0cf98"), (r"yellow ochre|ochre( yellow)?|mustard|sand yellow|tan", "#c9a055"), (r"(strong |lemon |bright )?yellow", "#dcbe5c"),
    (r"(very )?dark (grey )?brown|nearly black|almost black", "#54443b"), (r"grey.brown|taupe|dark grey.brown|beige brown", "#857668"), (r"(light|pale) brown", "#b0937a"), (r"(terracotta |rose |cocoa |rust )?brown", "#7d5a46"),
    (r"(dark|mid) grey( steel)?|dark steel|graphite", "#63666a"), (r"(pale |light |whitish |sandy |sand )*(grey.beige|beige.grey|grey to beige)", "#b6ab9b"), (r"(pale |light |sand |warm )*(beige|sand)( render)?", "#d2c3a8"),
    (r"cream( white)?|off.white|ivory", "#e0d6bc"), (r"white( to (very )?(pale|light) grey| and grey)?", "#dfdcd5"), (r"silver grey|(pale|light|very light|whitish) grey", "#bdbab4"), (r"grey", "#a29c93")]]
RAW = re.compile(r"\braw\b|panels|gravel|concrete")
PATTERNS = [(k, re.compile(p)) for k, p in [
    ("stairs", r"stair"), ("loggias", r"(columns?|bays?|side walls?|sides|walls?|brackets) (and parapets )?of (the |whole )?(loggia|balcon)|(loggia|balcony) (column|box|side)|loggias? (in|over|from)|loggias orange|balconies in columns|whole loggia|galler"),
    ("foot", r"lower|lowest|foot storey|border|zones|base storey|horizontal zones"), ("top", r"top (and|storey|band)|single top|upper|band (along|under|round)|under the roof edge|top edge"),
    ("fields", r"single (large |square )?(fields?|wall pieces)|scattered|tetris|fields (that|over|on|of)|mosaic|chequer|large free|shapes|one large picture|pieces"),
    ("bands", r"(lying|horizontal) (concrete )?bands?|bands|lines at every|horizontal lines"), ("strips", r"fields? between|strips?|window columns?|upright|full.height|piers"),
    ("bays", r"bays?|sections?|units?|halves|half|parts of the"), ("parapets", r"parapets?|balcon")]]
GABLE = re.compile(r"gable|narrow end|blind end")


def colours(text):
    """The colours that a description names, in its order; none if the house was not seen."""
    text = text.lower()
    if NOT_SEEN.search(text):
        return []
    found, at = [], 0
    while True:
        hits = [(m.start(), -len(m.group()), c) for p, c in COLOURS for m in [p.search(text, at)] if m]
        if not hits:
            return found
        start, length, c = min(hits)
        found.append(c)
        at = start - length


def pattern(text):
    """(way of painting, whether the narrow ends are painted too) of a description; None where it names no place that a wall can show."""
    text = text.lower()
    parts = [p for p in re.split(r"[;,]", text) if not GABLE.search(p)]
    hits = [(m.start(), n, k) for n, (k, p) in enumerate(PATTERNS) for m in [p.search("; ".join(parts))] if m]
    return min(hits)[2] if hits else None, bool(GABLE.search(text))


def shares(pairs, key):
    """[[text, share]] -> {key(text): share of all that were understood}"""
    out = collections.Counter()
    for text, n in pairs:
        k = key(text)
        if k:
            out[k] += n
    total = sum(out.values())
    return [[k, round(v / total, 3)] for k, v in out.most_common()] if total else []


def first(text):
    return next(iter(colours(text)), None)


def main():
    estates, blocks, count = [], {}, collections.Counter()
    for f in sorted(READINGS.glob("out_*.json")):
        d = json.loads(f.read_text())
        raw = first(d["raw"])
        estates.append({"name": d["name"], "at": d["at"], "painted": d["share_painted"], "raw": raw or "#a29c93", "main": shares(d["colours"], first), "accent": shares(d["accents"], first), "where": shares(d["where"], lambda t: pattern(t)[0]),
                        "ends": round(sum(n for t, n in d["where"] if GABLE.search(t.lower())), 2), "ids": []})
        for b in d["blocks"]:
            main_, accent, (where, ends) = colours(b["main"]), colours(b["accent"] or ""), pattern(b["accent_where"] or "")
            for id_ in b.get("ids") or []:
                count["blocks"] += 1
                estates[-1]["ids"].append(id_)
                if not main_:
                    continue
                count["with a colour"] += 1
                second = next((c for c in accent if c != main_[0]), None) or next((c for c in main_ if c != main_[0]), None)
                count[f"{where if second else 'one colour'}"] += 1
                blocks[id_] = {"raw": bool(RAW.search(b["main"].lower())) and "painted" not in b["main"].lower(), "wall": main_[0], "trim": second, "where": where if second else None, "ends": ends and bool(second)}
    OUT.write_text('{"from": "docs/handover/readings/estates by estates_read.py", "estates": [\n' + ",\n".join(json.dumps(e, ensure_ascii=False) for e in estates) + '\n], "blocks": {\n' + ",\n".join(f"{json.dumps(k)}: {json.dumps(v)}" for k, v in sorted(blocks.items())) + "\n}}\n")
    print(dict(count))
    for e in estates:
        print(e["name"][:40], e["painted"], "raw", e["raw"], "main", e["main"][:4], "accent", e["accent"][:4], "where", e["where"], e["ends"])


if __name__ == "__main__":
    main()
