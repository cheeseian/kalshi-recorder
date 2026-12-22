"""Rotten Tomatoes snapshot for open Kalshi KXRT ladders (read-only research; H140 prospective test).

Each run:
  1. lists open (and recently closed) KXRT events with the public, unauthenticated Kalshi API (1-3 requests);
  2. maps each event to its RT movie page: Kalshi's own settlement_sources URL when it points at /m/..., else RT's search
     page (exact normalized-title match, release year near the close year); ambiguous or unmatched events are flagged
     and an `rt_overrides.txt` line (EVENT_TICKER URL) in this repo always wins;
  3. fetches each mapped page once and parses the embedded media-scorecard JSON (Tomatometer %, liked / not-liked
     counts, review count, average rating, top-critics split, Popcornmeter) and JSON-LD aggregateRating as a cross-check.

Output (JSONL, one line per event per run, plus one `kalshi` line per market with top of book / last / volume):
  OUT/rt_<UTC stamp>.jsonl   and the cumulative mapping   MAP (json).
No key, no orders, ~1 request per event per run with a 1 s pause. Usage: python rt_watch.py OUT_DIR MAP_JSON
"""
import datetime
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

KALSHI = "https://api.elections.kalshi.com/trade-api/v2"
RT = "https://www.rottentomatoes.com"
UA = "kalshi-recorder-research/0.1 (read-only, hourly score snapshot; github.com/cheeseian/kalshi-recorder)"
SERIES = ["KXRT"]
CLOSED_KEEP_S = 3 * 86400   # keep snapshotting closed (unsettled) events this long after close: verifies the settling score
PAUSE = 1.0


def get(url, accept="application/json", tries=4):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(3 * (i + 1)); continue
            return e.code, ""
        except Exception as e:  # network hiccup
            last = e; time.sleep(3 * (i + 1))
    print("fetch failed", url, repr(last), flush=True)
    return None, ""


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = s.replace("&", " and ")
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    return re.sub(r"^the ", "", s)


def film_name(ev):
    """The film's title: sub_title, else the title before ' · ' / ':' Rotten Tomatoes, quotes stripped."""
    t = (ev.get("sub_title") or "").strip()
    if not t:
        t = re.split(r"\s*(?:·|:)?\s*Rotten Tomatoes", ev.get("title") or "")[0]
    return t.strip().strip('"\u201c\u201d').strip()


def kalshi_events():
    evs = []
    for s in SERIES:
        for st in ("open", "closed"):
            cur = ""
            while True:
                q = urllib.parse.urlencode({"series_ticker": s, "status": st, "with_nested_markets": "true", "limit": 200, "cursor": cur})
                code, body = get(f"{KALSHI}/events?{q}")
                if code != 200:
                    print("kalshi events", s, st, code, flush=True); break
                d = json.loads(body); evs += [dict(e, _status=st) for e in d.get("events", [])]
                cur = d.get("cursor") or ""; time.sleep(PAUSE)
                if not cur: break
    now = time.time(); out = []
    for e in evs:
        ms = e.get("markets") or []
        if not ms: continue
        close = max(_ts(m.get("close_time")) for m in ms)
        if e["_status"] == "closed" and now - close > CLOSED_KEEP_S: continue
        e["_close"] = close; out.append(e)
    return out


def _ts(s):
    try: return datetime.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except Exception: return 0.0


def search_rt(name, close_year):
    code, html = get(f"{RT}/search?search={urllib.parse.quote(name)}", accept="text/html"); time.sleep(PAUSE)
    if code != 200: return [], code
    i = html.find('type="movie"'); j = html.find("</search-page-result>", i)
    block = html[i:j] if i >= 0 else ""
    rows = []
    for m in re.finditer(r"<search-page-media-row(.*?)</search-page-media-row>", block, re.S):
        r = m.group(1)
        yr = re.search(r'release-year="(\d*)"', r); href = re.search(r'href="(https://www\.rottentomatoes\.com/m/[^"]+)"', r)
        title = re.search(r'data-qa="info-name"[^>]*>\s*(.*?)\s*</a>', r, re.S)
        if href and title:
            rows.append({"url": href.group(1), "title": re.sub(r"\s+", " ", title.group(1)).strip(), "year": int(yr.group(1)) if yr and yr.group(1) else None})
    return rows, code


def resolve(ev, overrides):
    """-> mapping dict {url, source, flag, note}."""
    et = ev["event_ticker"]; name = film_name(ev); cy = datetime.datetime.fromtimestamp(ev["_close"], datetime.timezone.utc).year
    if et in overrides:
        return {"url": overrides[et], "source": "override", "flag": "", "film": name}
    ks = [s.get("url", "") for s in ev.get("settlement_sources") or [] if "rottentomatoes.com/m/" in s.get("url", "")]
    rows, code = search_rt(name, cy)
    exact = [r for r in rows if norm(r["title"]) == norm(name)]
    near = [r for r in exact if r["year"] is None or cy - 1 <= r["year"] <= cy + 1]
    if ks:
        url = ks[0].rstrip("/"); flag = ""
        if near and url not in [r["url"].rstrip("/") for r in near]:
            flag = "kalshi_url_not_in_search"   # keep Kalshi's URL (it names the settlement page) but flag for review
        return {"url": url, "source": "kalshi", "flag": flag, "film": name, "search": near[:5]}
    if len(near) == 1:
        return {"url": near[0]["url"].rstrip("/"), "source": "search", "flag": "", "film": name}
    flag = "ambiguous" if len(near) > 1 else ("no_exact_match" if rows else f"search_failed_{code}")
    pick = (near or exact or rows or [{}])[0].get("url")
    return {"url": pick.rstrip("/") if pick else None, "source": "search_guess", "flag": flag, "film": name, "search": (near or rows)[:5]}


def parse_page(html):
    out = {}
    m = re.search(r'id="media-scorecard-json"[^>]*>(.*?)</script>', html, re.S)
    if m:
        try:
            d = json.loads(m.group(1)); ov = d.get("overlay") or {}
            def crit(x):
                if not x: return None
                sp = (x.get("scorePercent") or "").rstrip("%")
                return {"score": int(sp) if sp.isdigit() else None, "liked": x.get("likedCount"), "not_liked": x.get("notLikedCount"),
                        "reviews": x.get("reviewCount"), "avg": x.get("averageRating"), "certified": x.get("certified"), "sentiment": x.get("sentiment")}
            out["critics"] = crit(d.get("criticsScore")); out["top"] = crit(ov.get("criticsTop"))
            a = d.get("audienceScore") or {}
            out["audience"] = {"score": a.get("scorePercent"), "count": a.get("bandedRatingCount")}
        except Exception as e:
            out["scorecard_error"] = repr(e)[:200]
    else:
        out["scorecard_error"] = "missing"
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    if m:
        try:
            ld = json.loads(m.group(1)); ar = ld.get("aggregateRating") or {}
            out["ld"] = {"name": ld.get("name"), "date": ld.get("dateCreated"), "rating": ar.get("ratingValue"), "reviews": ar.get("reviewCount")}
        except Exception: pass
    m = re.search(r'id="media-hero-json"[^>]*>(.*?)</script>', html, re.S)
    if m:
        try: out["props"] = (json.loads(m.group(1)).get("content") or {}).get("metadataProps")
        except Exception: pass
    return out


def main(out_dir, map_path):
    os.makedirs(out_dir, exist_ok=True)
    mp = json.load(open(map_path)) if os.path.exists(map_path) else {}
    ov_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rt_overrides.txt"); overrides = {}
    if os.path.exists(ov_path):
        for ln in open(ov_path):
            p = ln.split()
            if len(p) >= 2 and not ln.startswith("#"): overrides[p[0]] = p[1].rstrip("/")
    run_ts = time.time(); stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(run_ts))
    evs = kalshi_events(); lines = []
    for ev in sorted(evs, key=lambda e: e["_close"]):
        et = ev["event_ticker"]
        old = mp.get(et)
        if old is None or (old.get("flag") and old.get("source") != "override") or (et in overrides and old.get("url") != overrides[et]):
            if old is None or time.time() - old.get("resolved_ts", 0) > 6 * 3600 or et in overrides:   # retry flagged ones every 6 h
                new = resolve(ev, overrides); new["resolved_ts"] = int(time.time()); mp[et] = new
                print("map", et, new["film"], "->", new["url"], new["source"], new["flag"], flush=True)
        m = mp[et]; rec = {"type": "rt", "event": et, "film": m.get("film"), "url": m.get("url"), "map_source": m.get("source"),
                           "map_flag": m.get("flag"), "status": ev["_status"], "close_ts": int(ev["_close"])}
        if m.get("url"):
            t0 = time.time(); code, html = get(m["url"], accept="text/html"); time.sleep(PAUSE)
            rec.update({"fetch_ts": round(t0, 3), "http": code}); rec.update(parse_page(html) if code == 200 else {})
        lines.append(rec)
        for mk in ev.get("markets") or []:
            lines.append({"type": "kalshi", "fetch_ts": round(run_ts, 3), "event": et, "ticker": mk["ticker"], "strike": mk.get("floor_strike"),
                          "status": mk.get("status"), "yes_bid": mk.get("yes_bid_dollars"), "yes_ask": mk.get("yes_ask_dollars"),
                          "yes_bid_size": mk.get("yes_bid_size_fp"), "yes_ask_size": mk.get("yes_ask_size_fp"), "last": mk.get("last_price_dollars"),
                          "volume": mk.get("volume_fp"), "volume_24h": mk.get("volume_24h_fp"), "oi": mk.get("open_interest_fp"),
                          "open_time": mk.get("open_time"), "close_time": mk.get("close_time"), "result": mk.get("result")})
    with open(os.path.join(out_dir, f"rt_{stamp}.jsonl"), "w") as f:
        for r in lines: f.write(json.dumps(r, separators=(",", ":")) + "\n")
    with open(map_path, "w") as f: json.dump(mp, f, indent=1, sort_keys=True)
    rts = [r for r in lines if r["type"] == "rt"]
    print(stamp, "events", len(rts), "scored", sum(1 for r in rts if (r.get("critics") or {}).get("reviews")),
          "flagged", sum(1 for r in rts if r.get("map_flag")), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
