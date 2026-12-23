"""Slow, polite and cached web requests to Wikimedia for vehicle facts and reference photographs.

Wikimedia limits requests by address, and several programs share ours. So: one request at a time, a pause after each, and
a longer pause after a refusal. Every answer is kept in BUILD/cache/transit/web, so a rerun asks for nothing twice.
"""
import hashlib
import json
import time

import requests

from common import USER_AGENT
from transit_base import CACHE

PAUSE = 1.6          # seconds between requests
MAX_TRIES = 12
COMMONS = "https://commons.wikimedia.org/w/api.php"
HU_WIKI = "https://hu.wikipedia.org/w/api.php"
EN_WIKI = "https://en.wikipedia.org/w/api.php"

_session = requests.Session()
_session.headers["User-Agent"] = USER_AGENT
_last = [0.0]


def fetch(url, params=None):
    """Bytes of an address, from the cache or the net. Raises after MAX_TRIES refusals."""
    key = hashlib.sha1((url + json.dumps(params or {}, sort_keys=True)).encode()).hexdigest()
    path = CACHE / "web" / key
    if path.exists():
        return path.read_bytes()
    path.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(MAX_TRIES):
        time.sleep(max(0.0, _last[0] + PAUSE - time.time()))
        r = _session.get(url, params=params, timeout=60)
        _last[0] = time.time()
        if r.status_code == 200:
            path.write_bytes(r.content)
            return r.content
        if r.status_code not in (429, 500, 502, 503, 504):
            r.raise_for_status()
        time.sleep(min(60.0, float(r.headers.get("retry-after", 5)) + 4.0 * attempt))
    raise RuntimeError(f"{url} refused {MAX_TRIES} times, last status {r.status_code}")


def api(site, **params):
    return json.loads(fetch(site, dict(params, format="json", formatversion="2")))


def wikitext(site, title):
    """(source text, revision id) of a Wikipedia page."""
    page = api(site, action="query", prop="revisions", rvprop="content|ids", rvslots="main", titles=title,
               redirects="1")["query"]["pages"][0]
    if "missing" in page:
        raise KeyError(f"no page {title!r}")
    rev = page["revisions"][0]
    return rev["slots"]["main"]["content"], rev["revid"]
