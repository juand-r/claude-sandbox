"""Written English -> phonemes with stress, words and phrase breaks. The browser page uses a port of this file."""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "zero ten twenty thirty forty fifty sixty seventy eighty ninety".split()
ABBR = {"mr": "mister", "mrs": "missus", "ms": "miz", "dr": "doctor", "st": "saint", "vs": "versus", "etc": "et cetera", "prof": "professor"}
SYMBOL = {"&": " and ", "%": " percent ", "+": " plus ", "=": " equals ", "@": " at ", "$": " dollars ", "#": " number "}
FUNCTION = set("""a an the and or but nor so yet of in on at to for from by with as into onto upon over under than that this these those
i you he she it we they me him her us them my your his its our their is am are was were be been being do does did have has had
will would shall should can could may might must not no if then there here when where who whom which what while because
though although until till since about after before between through during without within up down out off just""".split())


def number_words(n):
    if n < 0: return "minus " + number_words(-n)
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])
    if n < 1000: return ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " and " + number_words(n % 100))
    for size, name in ((10 ** 9, "billion"), (10 ** 6, "million"), (1000, "thousand")):
        if n >= size:
            return number_words(n // size) + " " + name + ("" if n % size == 0 else " " + number_words(n % size))


def ordinal(n):
    w = number_words(n); irregular = dict(one="first", two="second", three="third", five="fifth", eight="eighth", nine="ninth", twelve="twelfth")
    head, _, last = w.rpartition(" ")
    last = irregular.get(last) or (last[:-1] + "ieth" if last.endswith("y") else last + "th")
    return (head + " " + last).strip()


def expand(text):
    t = text.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", " ").replace("\u201d", " ").replace('"', " ")
    t = re.sub(r"[\u2013\u2014]|--", ", ", t); t = t.lower()
    t = re.sub(r"\b(" + "|".join(ABBR) + r")\.", lambda m: ABBR[m.group(1)], t)
    t = re.sub(r"(\d),(?=\d{3})", r"\1", t)
    t = re.sub(r"\$(\d+)(?:\.(\d\d))?", lambda m: number_words(int(m.group(1))) + (" dollar" if m.group(1) == "1" else " dollars") + (f" and {number_words(int(m.group(2)))} cents" if m.group(2) else ""), t)
    t = re.sub(r"\b(\d+)(?:st|nd|rd|th)\b", lambda m: ordinal(int(m.group(1))), t)
    t = re.sub(r"\b(1[1-9]|20)(\d\d)\b", lambda m: number_words(int(m.group(1))) + (" hundred" if m.group(2) == "00" else " oh " + ONES[int(m.group(2))] if m.group(2)[0] == "0" else " " + number_words(int(m.group(2)))), t)
    t = re.sub(r"(\d+)\.(\d+)", lambda m: number_words(int(m.group(1))) + " point " + " ".join(ONES[int(c)] for c in m.group(2)), t)
    t = re.sub(r"\d+", lambda m: number_words(int(m.group(0))) if len(m.group(0)) < 13 else " ".join(ONES[int(c)] for c in m.group(0)), t)
    for a, b in SYMBOL.items(): t = t.replace(a, b)
    return t


def tokens(text):
    """-> list of (word, break after it: '' | ',' | '.' | '?' | '!')"""
    out = []
    for w, p in re.findall(r"([a-z']+)|([.,;:!?()]+)", expand(text)):
        if w:
            w = w.strip("'") if w.strip("'") and not w.startswith("'") else w
            if w.strip("'"): out.append([w, ""])
        elif out:
            q = "?" if "?" in p else "!" if "!" in p else "." if "." in p else ","
            if out[-1][1] in ("", ","): out[-1][1] = q
    if out and out[-1][1] in ("", ","): out[-1][1] = "."
    return [tuple(x) for x in out]


class Lexicon:
    def __init__(self, path=None, guess=None):
        path = path or os.path.join(HERE, "lexicon.json")
        self.d = json.load(open(path)); self.guess = guess

    def word(self, w, nxt=None):
        if w == "the" and nxt and self.phones(nxt)[0][:2] in ("AA", "AE", "AH", "AO", "AW", "AY", "EH", "ER", "EY", "IH", "IY", "OW", "OY", "UH", "UW"):
            return ["DH", "IY0"]
        return self.phones(w)

    def phones(self, w):
        if w in self.d: return self.d[w].split()
        if w.endswith("'s") and w[:-2] in self.d:
            b = self.d[w[:-2]].split(); return b + (["AH0", "Z"] if b[-1] in ("S", "Z", "SH", "ZH", "CH", "JH") else ["S"] if b[-1] in ("P", "T", "K", "F", "TH") else ["Z"])
        for k in range(len(w) - 3, 2, -1):                             # two known words written as one
            if w[:k] in self.d and w[k:] in self.d and len(w) - k >= 3: return self.d[w[:k]].split() + self.d[w[k:]].split()
        if self.guess: return self.guess(w)
        raise KeyError(w)


def transcribe(text, lex):
    """-> list of words: dict(word, phones, brk, func)"""
    tk = tokens(text)
    return [dict(word=w, phones=lex.word(w, tk[i + 1][0] if i + 1 < len(tk) and not b else None), brk=b, func=w in FUNCTION)
            for i, (w, b) in enumerate(tk)]
