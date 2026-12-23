"""Public, unauthenticated Kalshi trade-api v2 GETs for the watchers (standard library only, never orders).
Polite: a pause between requests and exponential backoff on 429/5xx."""
import json, time, urllib.error, urllib.parse, urllib.request

BASE = "https://api.elections.kalshi.com/trade-api/v2"
UA = "kalshi-recorder-research/0.1 (read-only hourly listing/rewards watch; github.com/cheeseian/kalshi-recorder)"
PAUSE = 0.6
_last = [0.0]


def get(path, params=None, tries=6):
    url = BASE + path + ("?" + urllib.parse.urlencode(params) if params else "")
    err = None
    for i in range(tries):
        wait = PAUSE - (time.time() - _last[0])
        if wait > 0: time.sleep(wait)
        _last[0] = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            err = e
            if e.code not in (429, 500, 502, 503, 504): raise
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            err = e
        print(f"retry {i + 1} {path}: {err!r}", flush=True); time.sleep(min(60, 4 * 2 ** i))
    raise RuntimeError(f"GET {path} failed after {tries} tries: {err!r}")


def paged(path, key, params, max_pages=50):
    """All rows of a cursor-paged list endpoint (`cursor` or `next_cursor`)."""
    out, cur = [], None
    for _ in range(max_pages):
        p = dict(params)
        if cur: p["cursor"] = cur
        d = get(path, p); rows = d.get(key) or []; out += rows
        cur = d.get("next_cursor") or d.get("cursor")
        if not cur or not rows: break
    return out
