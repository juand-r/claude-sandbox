"""Polite, cached reader for the public pages of Wikimedia Commons and for its thumbnails.

The web API refuses the shared address of this machine (429), so category, search and file pages are read as
ordinary HTML pages. One request at a time, with a pause, and Retry-After is obeyed. Every answer is kept on
disk, so a rerun makes no request.
"""
import fcntl
import gzip
import hashlib
import re
import time
from html import unescape
from pathlib import Path
from urllib.parse import quote, unquote

import requests

HERE = Path(__file__).resolve().parents[1]          # RAW/ref/facades
CACHE = HERE / "cache"
IMG = HERE / "img"
SITE = "https://commons.wikimedia.org"
MEDIA = "https://upload.wikimedia.org/wikipedia/commons"
THUMBS = "https://thumb.wikimedia.org/wikipedia/commons/thumb"   # the host that the pages of Commons use now
USER_AGENT = "budapest-game-data/1.0"
PAUSE = {"html": 2.0, "img": 0.8}                    # seconds between two requests; faster pauses were answered with 429
MAX_TRIES = 8
THUMB = 960                                          # a standard Wikimedia thumbnail width, below our limit of 1024

_session = requests.Session()
_session.headers["User-Agent"] = USER_AGENT


def _get(url, kind):
    """One request with pauses, over all processes that use this module. Raises after MAX_TRIES refusals."""
    CACHE.mkdir(parents=True, exist_ok=True)
    with open(CACHE / f"lock_{kind}", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        for attempt in range(MAX_TRIES):
            time.sleep(PAUSE[kind])
            r = _session.get(url, timeout=90)
            if r.status_code in (429, 503):
                delay = int(r.headers.get("retry-after", 30)) + 1 + 4 * attempt
                print(f"  {kind} {r.status_code}, waiting {delay} s", flush=True)
                time.sleep(delay)
                continue
            r.raise_for_status()
            return r
    raise RuntimeError(f"refused {MAX_TRIES} times: {url}")


def html(url):
    """Cached HTML page."""
    f = CACHE / "html" / (hashlib.sha1(url.encode()).hexdigest()[:20] + ".gz")
    if f.exists():
        return gzip.decompress(f.read_bytes()).decode()
    f.parent.mkdir(parents=True, exist_ok=True)
    text = _get(url, "html").text
    f.write_bytes(gzip.compress(text.encode()))
    return text


def wiki_url(title):
    return f"{SITE}/wiki/" + quote(title.replace(" ", "_"), safe=":/(),'!*")


_FILE = re.compile(r'<a href="/wiki/File:([^"]+)"')
_SUB = re.compile(r'<bdi dir="ltr"><a href="/wiki/Category:([^"]+)"')
_NEXT = re.compile(r'<a href="([^"]+)" title="Category:[^"]*">next page</a>')


def _name(href):
    return unquote(unescape(href)).replace("_", " ")


def category(cat, max_pages=1):
    """(sub-categories, files) of a category, both as plain names.

    Only the first page (200 names) is read. Further pages have addresses that robots.txt asks robots to avoid, so
    max_pages > 1 is kept for the few long lists of houses by district.
    """
    subs, files, url = [], [], wiki_url("Category:" + cat)
    for _ in range(max_pages):
        text = html(url)
        body = text.split('id="mw-subcategories"')[-1] if 'id="mw-subcategories"' in text else ""
        subs += [_name(h) for h in _SUB.findall(body.split('id="mw-category-media"')[0])]
        if 'id="mw-category-media"' in text:
            files += [_name(h) for h in _FILE.findall(text.split('id="mw-category-media"')[1])]
        m = _NEXT.search(text)
        if not m:
            break
        url = SITE + unescape(m.group(1))
    return list(dict.fromkeys(subs)), list(dict.fromkeys(files))


def thumb_url(name, width=THUMB):
    n = name.replace(" ", "_")
    h = hashlib.md5(n.encode()).hexdigest()
    q = quote(n, safe="(),'!*")
    return f"{THUMBS}/{h[0]}/{h[:2]}/{q}/{width}px-{q}"


def original_url(name):
    n = name.replace(" ", "_")
    h = hashlib.md5(n.encode()).hexdigest()
    return f"{MEDIA}/{h[0]}/{h[:2]}/" + quote(n, safe="(),'!*")


def key(name):
    """Short id of a picture, used as its file name on disk."""
    return hashlib.sha1(name.encode()).hexdigest()[:10]


def fetch(name, width=THUMB):
    """Download a thumbnail once, return its path (None if Commons has no such thumbnail)."""
    f = (IMG if width == THUMB else CACHE / f"small{width}") / (key(name) + ".jpg")
    f.parent.mkdir(parents=True, exist_ok=True)
    if not f.exists():
        try:
            f.write_bytes(_get(thumb_url(name, width), "img").content)
        except requests.HTTPError as err:
            if err.response.status_code in (400, 404):     # the original is smaller than the thumbnail or was renamed
                print("  no thumbnail:", name, err.response.status_code, flush=True)
                return None
            raise
    return f


def _strip(h):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", h or ""))).strip()


def _first(pattern, text):
    m = re.search(pattern, text, re.S)
    return m.group(1) if m else None


def info(name):
    """Author, licence, date, description, categories and position from the file page."""
    t = html(wiki_url("File:" + name)).replace("&#95;", "_")          # underscores of class names are escaped
    cats = t.split('id="mw-normal-catlinks"')[-1].split("</div>")[0] if 'id="mw-normal-catlinks"' in t else ""
    lat = _first(r'class="geo"[^>]*>\s*([-\d.]+);', t) or _first(r'data-lat="([-\d.]+)"', t)
    lon = _first(r'class="geo"[^>]*>\s*[-\d.]+;\s*([-\d.]+)', t) or _first(r'data-lon="([-\d.]+)"', t)
    return dict(
        title=name, page=wiki_url("File:" + name), key=key(name),
        author=_strip(_first(r'id="fileinfotpl_aut"[^>]*>.*?</td>\s*<td[^>]*>(.*?)</td>', t))[:160] or None,
        licence=_strip(_first(r'class="licensetpl_short"[^>]*>(.*?)</span>', t)) or None,
        licence_url=_strip(_first(r'class="licensetpl_link"[^>]*>(.*?)</span>', t)) or None,
        date=_strip(_first(r'id="fileinfotpl_date"[^>]*>.*?</td>\s*<td[^>]*>(.*?)</td>', t))[:40] or None,
        text=_strip(_first(r'<td class="description">(.*?)</td>', t))[:400] or None,
        lat=float(lat) if lat else None, lon=float(lon) if lon else None,
        categories=[_name(h) for h in re.findall(r'href="/wiki/Category:([^"]+)"', cats)])
