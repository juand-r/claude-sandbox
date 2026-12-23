"""Slow, cached HTTP reader for the Wikimedia sites.

Wikimedia's robot policy (https://wikitech.wikimedia.org/wiki/Robot_policy) asks for: at most 2 parallel media
downloads, standard thumbnail sizes, /wiki/ page addresses without parameters, and respect for Retry-After.
This reader makes ONE request at a time, keeps a pause between requests, and stores every answer on disk,
so that a second run asks for nothing.
"""
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common

CACHE = common.RAW / "ref" / "landmarks" / "_cache"
PAUSE = {"page": 1.0, "api": 7.0, "media": 0.35}   # seconds between two requests of the same kind
TRIES = 12
MAX_WAIT = 90.0
_last = {}


class NotFound(Exception):
    pass


def fetch(url, kind="page", accept_404=False):
    """Bytes behind url. kind chooses the pause. Raises NotFound on 404 and RuntimeError when refused TRIES times."""
    wait = 1.0
    for _ in range(TRIES):
        time.sleep(max(0.0, _last.get(kind, 0.0) + PAUSE[kind] - time.time()))
        try:
            req = urllib.request.Request(url, headers={"User-Agent": common.USER_AGENT})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            _last[kind] = time.time()
            return data
        except urllib.error.HTTPError as err:
            _last[kind] = time.time()
            if err.code == 404:
                raise NotFound(url) from err
            if err.code not in (429, 500, 502, 503, 504):
                raise
            asked = err.headers.get("Retry-After")
            pause = max(wait, float(asked) + 0.3 if asked and asked.isdigit() else 0.0)
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            _last[kind] = time.time()
            pause = wait
        time.sleep(min(pause, MAX_WAIT))
        wait *= 1.6
    raise RuntimeError("refused %d times: %s" % (TRIES, url))


def cached(url, kind="page", suffix=".html"):
    """Like fetch, but stored under RAW/ref/landmarks/_cache."""
    CACHE.mkdir(parents=True, exist_ok=True)
    p = CACHE / (hashlib.sha1(url.encode()).hexdigest()[:20] + suffix)
    if p.exists():
        return p.read_bytes()
    data = fetch(url, kind)
    tmp = p.with_suffix(".part")
    tmp.write_bytes(data)
    tmp.rename(p)
    with open(CACHE / "index.jsonl", "a") as f:
        f.write(json.dumps({"file": p.name, "url": url, "date": time.strftime("%Y-%m-%d")}) + "\n")
    return data
