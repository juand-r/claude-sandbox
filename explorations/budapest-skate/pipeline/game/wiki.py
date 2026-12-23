"""Read Wikipedia articles as plain text, to check what the texts of the tasks say about the places.

    python game/wiki.py hu:Gozsdu-udvar en:"Millennium Underground"      fetch and print the size
    python game/wiki.py hu:Gozsdu-udvar --find udvar 1901                print the sentences with these words

One request at a time with a pause; every page is stored in BUILD/game/pages with its address and date, so a second run asks for nothing.
"""
import html
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import BUILD, USER_AGENT

PAGES = BUILD / "game" / "pages"
PAUSE = 1.0
_last = 0.0


def fetch(url):
    global _last
    for wait in (0, 3, 10, 30):
        time.sleep(max(wait, _last + PAUSE - time.time(), 0))
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": USER_AGENT}), timeout=60) as r:
                _last = time.time()
                return r.geturl(), r.read()
        except urllib.error.HTTPError as e:
            _last = time.time()
            if e.code == 404:
                return None, None
            if e.code not in (429, 500, 502, 503, 504):
                raise
    raise RuntimeError("refused: " + url)


def text_of(page):
    i = page.find('id="mw-content-text"')
    page = page[i:page.find('id="catlinks"')] if i >= 0 else page
    page = re.sub(r"<(style|script|sup)[^>]*>.*?</\1>", "", page, flags=re.S)
    page = re.sub(r"</(td|th)>", " ; ", page)
    page = re.sub(r"</(p|li|tr|h\d|div|dd|caption)>|<br ?/?>", "\n", page)
    lines = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", x))).strip() for x in page.split("\n")]
    return "\n".join(x for x in lines if len(x) > 2)


def article(lang, title):
    """Text of an article, None when there is none."""
    PAGES.mkdir(parents=True, exist_ok=True)
    key = re.sub(r"[^\w.-]+", "_", f"{lang}_{title}")[:120]
    path = PAGES / (key + ".txt")
    if not path.exists():
        url, data = fetch(f"https://{lang}.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_")))
        if data is None:
            return None
        path.write_text(text_of(data.decode("utf-8")))
        with open(PAGES / "index.jsonl", "a") as f:
            f.write(json.dumps({"file": path.name, "url": urllib.parse.unquote(url), "date": time.strftime("%Y-%m-%d")}, ensure_ascii=False) + "\n")
    return path.read_text()


def find(text, words):
    sentences = [s for x in text.split("\n") for s in re.split(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÖŐÚÜŰ0-9])", x)]
    return [s for s in sentences if any(re.search(w, s, re.I) for w in words)]


if __name__ == "__main__":
    args = sys.argv[1:]
    words = args[args.index("--find") + 1:] if "--find" in args else None
    for a in args[:args.index("--find")] if words else args:
        lang, title = a.split(":", 1)
        t = article(lang, title)
        print(f"== {a}: {'no such article' if t is None else str(len(t)) + ' characters'}")
        if t and words:
            for s in find(t, words)[:40]:
                print(" -", s[:600])
